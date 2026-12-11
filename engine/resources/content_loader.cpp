#include "resources/content_loader.h"

#include <algorithm>
#include <filesystem>
#include <format>
#include <fstream>
#include <iterator>
#include <memory>

#include <nlohmann/json.hpp>

#include "resources/image_io.h"

namespace fax {

namespace {

using nlohmann::json;
namespace fs = std::filesystem;

// Where we are in a document, for error messages.
struct Loc {
    std::string file;
    std::string path;  // e.g. "animations[0].frames[2].ticks"; empty at the root

    Loc child(const std::string& key) const {
        return Loc{file, path.empty() ? key : path + "." + key};
    }
    Loc index(std::size_t i) const {
        return Loc{file, path + "[" + std::to_string(i) + "]"};
    }
    std::string error(const std::string& message) const {
        return path.empty() ? std::format("{}: {}", file, message)
                            : std::format("{}: {}: {}", file, path, message);
    }
};

std::string resolve_relative(const std::string& base_file, const std::string& relative) {
    return (fs::path(base_file).parent_path() / relative).lexically_normal().generic_string();
}

// Reads a JSON document and checks its "schema" and "version" header.
bool read_document(const std::string& path, const char* expected_schema, json& doc, std::string& error) {
    std::ifstream file{fs::path(path), std::ios::binary};
    if (!file) {
        error = std::format("{}: cannot open file", path);
        return false;
    }
    const std::string text((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());

    try {
        doc = json::parse(text);
    } catch (const json::exception& e) {
        error = std::format("{}: invalid JSON: {}", path, e.what());
        return false;
    }
    const Loc root{path, ""};
    if (!doc.is_object()) {
        error = root.error("top level must be a JSON object");
        return false;
    }
    if (doc.value("schema", std::string()) != expected_schema) {
        error = root.error(std::format("schema must be \"{}\"", expected_schema));
        return false;
    }
    if (!doc.contains("version") || doc["version"] != 1) {
        error = root.error("unsupported or missing version (this engine reads version 1)");
        return false;
    }
    return true;
}

bool get_int(const json& obj, const char* key, int min, int max, int& out, const Loc& at, std::string& error) {
    const Loc field = at.child(key);
    const auto it = obj.find(key);
    if (it == obj.end()) {
        error = field.error("missing required field");
        return false;
    }
    if (!it->is_number_integer()) {
        error = field.error("expected an integer");
        return false;
    }
    const long long value = it->get<long long>();
    if (value < min || value > max) {
        error = field.error(std::format("{} is outside the allowed range {}..{}", value, min, max));
        return false;
    }
    out = static_cast<int>(value);
    return true;
}

bool get_int_or(const json& obj, const char* key, int min, int max, int fallback, int& out,
                const Loc& at, std::string& error) {
    if (!obj.contains(key)) {
        out = fallback;
        return true;
    }
    return get_int(obj, key, min, max, out, at, error);
}

bool get_bool_or(const json& obj, const char* key, bool fallback, bool& out, const Loc& at, std::string& error) {
    const auto it = obj.find(key);
    if (it == obj.end()) {
        out = fallback;
        return true;
    }
    if (!it->is_boolean()) {
        error = at.child(key).error("expected true or false");
        return false;
    }
    out = it->get<bool>();
    return true;
}

bool get_string(const json& obj, const char* key, std::string& out, const Loc& at, std::string& error) {
    const auto it = obj.find(key);
    if (it == obj.end()) {
        error = at.child(key).error("missing required field");
        return false;
    }
    if (!it->is_string() || it->get<std::string>().empty()) {
        error = at.child(key).error("expected a non-empty string");
        return false;
    }
    out = it->get<std::string>();
    return true;
}

bool get_array(const json& obj, const char* key, const json*& out, const Loc& at, std::string& error) {
    const auto it = obj.find(key);
    if (it == obj.end()) {
        error = at.child(key).error("missing required field");
        return false;
    }
    if (!it->is_array()) {
        error = at.child(key).error("expected an array");
        return false;
    }
    out = &*it;
    return true;
}

bool get_object(const json& obj, const char* key, const json*& out, const Loc& at, std::string& error) {
    const auto it = obj.find(key);
    if (it == obj.end()) {
        error = at.child(key).error("missing required field");
        return false;
    }
    if (!it->is_object()) {
        error = at.child(key).error("expected an object");
        return false;
    }
    out = &*it;
    return true;
}

// Loads an image referenced by a file, converted to indexed form with its own palette.
bool load_indexed_image(const std::string& image_path, const Loc& at, IndexedImage& out, Palette& palette,
                        std::string& error) {
    Image rgba;
    std::string png_error;
    if (!load_png(image_path, rgba, png_error)) {
        error = at.error(png_error);
        return false;
    }
    std::string convert_error;
    if (!indexed_from_rgba(rgba, out, palette, convert_error)) {
        error = at.error(std::format("{}: {}", image_path, convert_error));
        return false;
    }
    return true;
}

// "frames" array of {"cell": n, "ticks": n} objects for animations.
bool load_frames(const json& clip, int cell_count, AnimationClip& out, const Loc& at, std::string& error) {
    const json* frames = nullptr;
    if (!get_array(clip, "frames", frames, at, error)) return false;
    if (frames->empty()) {
        error = at.child("frames").error("must contain at least one frame");
        return false;
    }
    for (std::size_t i = 0; i < frames->size(); ++i) {
        const json& item = (*frames)[i];
        const Loc frame_at = at.child("frames").index(i);
        if (!item.is_object()) {
            error = frame_at.error("expected an object");
            return false;
        }
        AnimationFrame frame;
        if (!get_int(item, "cell", 0, cell_count - 1, frame.cell, frame_at, error)) return false;
        if (!get_int(item, "ticks", 1, 600, frame.ticks, frame_at, error)) return false;
        out.frames.push_back(frame);
    }
    return true;
}

// A [r, g, b] array.
bool get_color(const json& obj, const char* key, Color& out, const Loc& at, std::string& error) {
    const json* parts = nullptr;
    if (!get_array(obj, key, parts, at, error)) return false;
    const bool valid = parts->size() == 3 && std::all_of(parts->begin(), parts->end(), [](const json& v) {
                           return v.is_number_integer() && v.get<long long>() >= 0 && v.get<long long>() <= 255;
                       });
    if (!valid) {
        error = at.child(key).error("expected [red, green, blue], each 0 to 255");
        return false;
    }
    out = Color{(*parts)[0].get<std::uint8_t>(), (*parts)[1].get<std::uint8_t>(), (*parts)[2].get<std::uint8_t>(), 255};
    return true;
}

constexpr int kMaxCollisionValue = 4;

}  // namespace

bool load_tileset_asset(const std::string& path, Tileset& out, std::string& error) {
    json doc;
    if (!read_document(path, "faxanadu.tileset", doc, error)) return false;
    const Loc root{path, ""};

    std::string image_name;
    int tile_size = 0;
    if (!get_string(doc, "image", image_name, root, error)) return false;
    if (!get_int(doc, "tile_size", 1, 256, tile_size, root, error)) return false;

    IndexedImage image;
    Palette palette;
    if (!load_indexed_image(resolve_relative(path, image_name), root.child("image"), image, palette, error)) {
        return false;
    }
    if (image.width() % tile_size != 0 || image.height() % tile_size != 0) {
        error = root.child("tile_size").error(std::format("image {}x{} is not a whole number of {}-pixel tiles",
                                                          image.width(), image.height(), tile_size));
        return false;
    }

    Tileset tileset(std::move(image), palette, tile_size);
    if (doc.contains("animations")) {
        const json* animations = nullptr;
        if (!get_array(doc, "animations", animations, root, error)) return false;
        for (std::size_t i = 0; i < animations->size(); ++i) {
            const json& item = (*animations)[i];
            const Loc at = root.child("animations").index(i);
            if (!item.is_object()) {
                error = at.error("expected an object");
                return false;
            }
            TileAnimation animation;
            if (!get_int(item, "tile", 0, tileset.tile_count() - 1, animation.tile, at, error)) return false;
            if (!get_int(item, "ticks_per_frame", 1, 600, animation.ticks_per_frame, at, error)) return false;

            const json* frames = nullptr;
            if (!get_array(item, "frames", frames, at, error)) return false;
            if (frames->empty()) {
                error = at.child("frames").error("must contain at least one tile id");
                return false;
            }
            for (std::size_t f = 0; f < frames->size(); ++f) {
                const Loc frame_at = at.child("frames").index(f);
                if (!(*frames)[f].is_number_integer()) {
                    error = frame_at.error("expected a tile id");
                    return false;
                }
                const auto id = (*frames)[f].get<long long>();
                if (id < 0 || id >= tileset.tile_count()) {
                    error = frame_at.error(std::format("tile {} is not in the tileset (has {})", id,
                                                       tileset.tile_count()));
                    return false;
                }
                animation.frames.push_back(static_cast<int>(id));
            }
            tileset.add_animation(std::move(animation));
        }
    }

    out = std::move(tileset);
    return true;
}

bool load_spritesheet_asset(const std::string& path, SpriteSheetAsset& out, std::string& error) {
    json doc;
    if (!read_document(path, "faxanadu.spritesheet", doc, error)) return false;
    const Loc root{path, ""};

    std::string image_name;
    if (!get_string(doc, "image", image_name, root, error)) return false;

    const json* cell = nullptr;
    if (!get_array(doc, "cell", cell, root, error)) return false;
    if (cell->size() != 2 || !(*cell)[0].is_number_integer() || !(*cell)[1].is_number_integer()) {
        error = root.child("cell").error("expected [width, height] as two integers");
        return false;
    }
    const auto cell_w = (*cell)[0].get<long long>();
    const auto cell_h = (*cell)[1].get<long long>();
    if (cell_w < 1 || cell_h < 1 || cell_w > 512 || cell_h > 512) {
        error = root.child("cell").error("width and height must be 1..512");
        return false;
    }

    IndexedImage image;
    Palette palette;
    if (!load_indexed_image(resolve_relative(path, image_name), root.child("image"), image, palette, error)) {
        return false;
    }
    if (image.width() % cell_w != 0 || image.height() % cell_h != 0) {
        error = root.child("cell").error(std::format("image {}x{} is not a whole number of {}x{} cells",
                                                     image.width(), image.height(), cell_w, cell_h));
        return false;
    }

    SpriteSheet sheet(std::move(image), palette, static_cast<int>(cell_w), static_cast<int>(cell_h));
    AnimationSet animations;

    const json* clips = nullptr;
    if (!get_object(doc, "animations", clips, root, error)) return false;
    for (const auto& [name, value] : clips->items()) {
        const Loc at = root.child("animations").child(name);
        if (!value.is_object()) {
            error = at.error("expected an object");
            return false;
        }
        AnimationClip clip;
        clip.name = name;
        if (!get_bool_or(value, "loop", true, clip.loop, at, error)) return false;
        if (!load_frames(value, sheet.cell_count(), clip, at, error)) return false;
        animations.add(std::move(clip));
    }

    std::optional<Light> light;
    if (doc.contains("light")) {
        const json* item = nullptr;
        if (!get_object(doc, "light", item, root, error)) return false;
        const Loc at = root.child("light");
        Light l;
        if (!get_int(*item, "x", 0, static_cast<int>(cell_w), l.x, at, error)) return false;
        if (!get_int(*item, "y", 0, static_cast<int>(cell_h), l.y, at, error)) return false;
        if (!get_int(*item, "radius", 1, 512, l.radius, at, error)) return false;
        if (item->contains("color") && !get_color(*item, "color", l.color, at, error)) return false;
        if (!get_int_or(*item, "flicker", 0, 100, 0, l.flicker, at, error)) return false;
        if (!get_int_or(*item, "glow", 0, 255, 0, l.glow, at, error)) return false;
        light = l;
    }

    out.sheet = std::move(sheet);
    out.animations = std::move(animations);
    out.light = light;
    return true;
}

const std::string& HeroLook::armor_art(const std::string& item) const {
    const auto found = armor.find(item);
    return found != armor.end() ? found->second : default_armor;
}

const HeroWeaponLook& HeroLook::weapon(const std::string& item) const {
    const auto found = weapons.find(item);
    return found != weapons.end() ? found->second : weapons.at(default_weapon);
}

bool load_hero_look(const std::string& path, HeroLook& out, std::string& error) {
    json doc;
    if (!read_document(path, "faxanadu.hero_look", doc, error)) return false;
    const Loc root{path, ""};
    HeroLook look;
    std::string sheet;
    std::string folder;
    if (!get_string(doc, "sheet", sheet, root, error) || !get_string(doc, "layer_folder", folder, root, error) ||
        !get_string(doc, "default_armor", look.default_armor, root, error) ||
        !get_string(doc, "default_weapon", look.default_weapon, root, error)) {
        return false;
    }
    try {
        for (const json& layer : doc.at("layers")) look.layers.push_back(layer.get<std::string>());
        const auto optional_layers = [&](const char* key, std::vector<std::string>& into) {
            if (!doc.contains(key)) return;
            for (const json& layer : doc.at(key)) into.push_back(layer.get<std::string>());
        };
        optional_layers("layers_facing_left", look.layers_facing_left);
        optional_layers("layers_sheathed", look.layers_sheathed);
        optional_layers("layers_sheathed_facing_left", look.layers_sheathed_facing_left);
        optional_layers("layers_from_behind", look.layers_from_behind);
        look.anchor_x = doc.at("anchor").at(0).get<int>();
        look.anchor_y = doc.at("anchor").at(1).get<int>();
        for (const auto& [item, art] : doc.at("armor").items()) look.armor[item] = art.get<std::string>();
        if (doc.contains("shields")) {
            for (const auto& [item, art] : doc.at("shields").items()) look.shields[item] = art.get<std::string>();
        }
        for (const auto& [item, value] : doc.at("weapons").items()) {
            look.weapons[item] = HeroWeaponLook{value.at("art").get<std::string>(), value.at("reach").get<int>()};
        }
    } catch (const json::exception& e) {
        error = root.error(e.what());
        return false;
    }
    if (look.layers.empty() || !look.weapons.contains(look.default_weapon)) {
        error = root.error("needs at least one layer and a default_weapon listed in weapons");
        return false;
    }
    look.layer_folder = resolve_relative(path, folder);
    if (!load_spritesheet_asset(resolve_relative(path, sheet), look.base, error)) return false;
    out = std::move(look);
    return true;
}

bool compose_hero_sheet(const HeroLook& look, const std::string& weapon_item, const std::string& armor_item,
                        SpriteSheet& out, std::string& error, const std::string& shield_item, HeroView view) {
    const auto replace = [](std::string text, const std::string& token, const std::string& value) {
        const auto at = text.find(token);
        if (at != std::string::npos) text.replace(at, token.size(), value);
        return text;
    };
    Image stacked;
    const auto shield = look.shields.find(shield_item);
    const bool put_away = view.sheathed && !look.layers_sheathed.empty();
    const std::vector<std::string>& right_side = put_away ? look.layers_sheathed : look.layers;
    const std::vector<std::string>& left_side = put_away ? look.layers_sheathed_facing_left : look.layers_facing_left;
    const std::vector<std::string>& side_on = view.facing_left && !left_side.empty() ? left_side : right_side;
    for (const std::string& name :
         view.from_behind && !look.layers_from_behind.empty() ? look.layers_from_behind : side_on) {
        std::string file = replace(replace(name, "{armor}", look.armor_art(armor_item)), "{weapon}",
                                   look.weapon(weapon_item).art);
        if (file.find("{shield}") != std::string::npos) {
            if (shield == look.shields.end()) continue;
            file = replace(file, "{shield}", shield->second);
        }
        const std::string path = look.layer_folder + "/" + file + ".png";
        Image layer;
        if (!load_png(path, layer, error)) return false;
        if (stacked.empty()) {
            stacked = std::move(layer);
            continue;
        }
        if (layer.width() != stacked.width() || layer.height() != stacked.height()) {
            error = path + ": size differs from the layers below it";
            return false;
        }
        for (int y = 0; y < layer.height(); ++y) {
            for (int x = 0; x < layer.width(); ++x) {
                const Color c = layer.get(x, y);
                if (c.a >= 128) stacked.set(x, y, c);
            }
        }
    }
    IndexedImage indexed;
    Palette palette;
    if (!indexed_from_rgba(stacked, indexed, palette, error)) return false;
    const int w = look.base.sheet.cell_width();
    const int h = look.base.sheet.cell_height();
    if (indexed.width() != w * look.base.sheet.cell_count() || indexed.height() != h) {
        error = look.layer_folder + ": layers do not have the same cells as the hero sheet";
        return false;
    }
    out = SpriteSheet(std::move(indexed), palette, w, h);
    return true;
}

namespace {

// The optional parts of a map that only change how it looks: props, light and air effects.
bool load_map_scenery(const json& doc, const std::string& path, MapAsset& asset, std::string& error) {
    const Loc root{path, ""};
    const int pixel_width = asset.tilemap.pixel_width();
    const int pixel_height = asset.tilemap.pixel_height();
    const auto objects = [&](const char* key, const auto& each) {
        if (!doc.contains(key)) return true;
        const json* list = nullptr;
        if (!get_array(doc, key, list, root, error)) return false;
        for (std::size_t i = 0; i < list->size(); ++i) {
            const Loc at = root.child(key).index(i);
            if (!(*list)[i].is_object()) {
                error = at.error("expected an object");
                return false;
            }
            if (!each((*list)[i], at)) return false;
        }
        return true;
    };

    const bool props = objects("props", [&](const json& item, const Loc& at) {
        MapProp prop;
        std::string image;
        std::string png_error;
        if (!get_string(item, "image", image, at, error)) return false;
        if (!get_int(item, "x", -256, pixel_width + 256, prop.x, at, error)) return false;
        if (!get_int(item, "floor", 0, pixel_height + 256, prop.floor, at, error)) return false;
        if (!get_int_or(item, "frames", 1, 64, 1, prop.frames, at, error)) return false;
        if (!get_int_or(item, "ticks", 1, 600, 8, prop.ticks, at, error)) return false;
        if (!get_bool_or(item, "front", false, prop.front, at, error)) return false;
        if (!load_png(resolve_relative(path, image), prop.image, png_error)) {
            error = at.child("image").error(png_error);
            return false;
        }
        if (prop.image.width() % prop.frames != 0) {
            error = at.child("frames").error(std::format("{} does not divide the image width {}", prop.frames,
                                                         prop.image.width()));
            return false;
        }
        asset.props.push_back(std::move(prop));
        return true;
    });
    if (!props) return false;

    if (doc.contains("ambient") && !get_color(doc, "ambient", asset.ambient, root, error)) return false;

    const bool lights = objects("lights", [&](const json& item, const Loc& at) {
        Light light;
        if (!get_int(item, "x", -256, pixel_width + 256, light.x, at, error)) return false;
        if (!get_int(item, "y", -256, pixel_height + 256, light.y, at, error)) return false;
        if (!get_int(item, "radius", 1, 512, light.radius, at, error)) return false;
        if (item.contains("color") && !get_color(item, "color", light.color, at, error)) return false;
        if (!get_int_or(item, "flicker", 0, 100, 0, light.flicker, at, error)) return false;
        if (!get_int_or(item, "glow", 0, 255, 0, light.glow, at, error)) return false;
        asset.lights.push_back(light);
        return true;
    });
    if (!lights) return false;

    if (doc.contains("weather")) {
        const json* list = nullptr;
        if (!get_array(doc, "weather", list, root, error)) return false;
        for (std::size_t i = 0; i < list->size(); ++i) {
            const std::string kind = (*list)[i].is_string() ? (*list)[i].get<std::string>() : std::string();
            if (kind == "fireflies") asset.weather.push_back(Weather::Fireflies);
            else if (kind == "leaves") asset.weather.push_back(Weather::Leaves);
            else if (kind == "spores") asset.weather.push_back(Weather::Spores);
            else if (kind == "dust") asset.weather.push_back(Weather::Dust);
            else if (kind == "snow") asset.weather.push_back(Weather::Snow);
            else if (kind == "rain") asset.weather.push_back(Weather::Rain);
            else if (kind == "gusts") asset.weather.push_back(Weather::Gusts);
            else if (kind == "motes") asset.weather.push_back(Weather::Motes);
            else {
                error = root.child("weather").index(i).error("must be fireflies, leaves, spores, dust, snow, rain, gusts or motes");
                return false;
            }
        }
    }

    return objects("emitters", [&](const json& item, const Loc& at) {
        Emitter emitter;
        std::string kind;
        if (!get_string(item, "kind", kind, at, error)) return false;
        if (kind == "smoke") emitter.kind = EmitterKind::Smoke;
        else if (kind == "drip") emitter.kind = EmitterKind::Drip;
        else if (kind == "embers") emitter.kind = EmitterKind::Embers;
        else {
            error = at.child("kind").error("must be smoke, drip or embers");
            return false;
        }
        if (!get_int(item, "x", 0, pixel_width, emitter.x, at, error)) return false;
        if (!get_int(item, "y", 0, pixel_height, emitter.y, at, error)) return false;
        if (!get_int_or(item, "length", 0, 1024, 0, emitter.length, at, error)) return false;
        asset.emitters.push_back(emitter);
        return true;
    });
}

}  // namespace

bool load_map_asset(const std::string& path, MapAsset& out, std::string& error) {
    json doc;
    if (!read_document(path, "faxanadu.map", doc, error)) return false;
    const Loc root{path, ""};

    std::string tileset_name;
    int width = 0;
    int height = 0;
    if (!get_string(doc, "tileset", tileset_name, root, error)) return false;
    if (!get_int(doc, "width", 1, 4096, width, root, error)) return false;
    if (!get_int(doc, "height", 1, 4096, height, root, error)) return false;

    MapAsset asset;
    if (!load_tileset_asset(resolve_relative(path, tileset_name), asset.tileset, error)) return false;

    const auto cell_total = static_cast<std::size_t>(width) * static_cast<std::size_t>(height);

    const json* tiles = nullptr;
    if (!get_array(doc, "tiles", tiles, root, error)) return false;
    if (tiles->size() != cell_total) {
        error = root.child("tiles").error(std::format("expected {} entries (width * height), got {}",
                                                      cell_total, tiles->size()));
        return false;
    }
    std::vector<std::uint16_t> tile_ids(cell_total, 0);
    for (std::size_t i = 0; i < cell_total; ++i) {
        const Loc at = root.child("tiles").index(i);
        if (!(*tiles)[i].is_number_integer()) {
            error = at.error("expected a tile id");
            return false;
        }
        const auto id = (*tiles)[i].get<long long>();
        if (id < 0 || id >= asset.tileset.tile_count()) {
            error = at.error(std::format("tile {} is not in the tileset (has {})", id, asset.tileset.tile_count()));
            return false;
        }
        tile_ids[i] = static_cast<std::uint16_t>(id);
    }

    const json* collision = nullptr;
    if (!get_array(doc, "collision", collision, root, error)) return false;
    if (collision->size() != cell_total) {
        error = root.child("collision").error(std::format("expected {} entries (width * height), got {}",
                                                          cell_total, collision->size()));
        return false;
    }
    std::vector<std::uint8_t> collision_values(cell_total, 0);
    for (std::size_t i = 0; i < cell_total; ++i) {
        const Loc at = root.child("collision").index(i);
        if (!(*collision)[i].is_number_integer()) {
            error = at.error("expected a collision value");
            return false;
        }
        const auto value = (*collision)[i].get<long long>();
        if (value < 0 || value > kMaxCollisionValue) {
            error = at.error(std::format("collision value {} is outside 0..{} (0 none, 1 solid, 2 one-way up, 3 ladder, 4 hazard)",
                                         value, kMaxCollisionValue));
            return false;
        }
        collision_values[i] = static_cast<std::uint8_t>(value);
    }

    asset.tilemap = Tilemap(width, height, asset.tileset.tile_size(), std::move(tile_ids), std::move(collision_values));

    if (doc.contains("backgrounds")) {
        const json* layers = nullptr;
        if (!get_array(doc, "backgrounds", layers, root, error)) return false;
        for (std::size_t i = 0; i < layers->size(); ++i) {
            const json& item = (*layers)[i];
            const Loc at = root.child("backgrounds").index(i);
            if (!item.is_object()) {
                error = at.error("expected an object");
                return false;
            }
            BackgroundLayer layer;
            std::string image_name;
            if (!get_string(item, "image", image_name, at, error)) return false;
            if (!get_int(item, "parallax_num", 0, 64, layer.parallax_num, at, error)) return false;
            if (!get_int(item, "parallax_den", 1, 64, layer.parallax_den, at, error)) return false;
            if (!get_int_or(item, "y", -4096, 4096, 0, layer.y, at, error)) return false;
            if (!get_bool_or(item, "repeat_x", true, layer.repeat_x, at, error)) return false;
            if (!get_int_or(item, "parallax_y_num", 0, 64, 0, layer.parallax_y_num, at, error)) return false;
            if (!get_int_or(item, "parallax_y_den", 1, 64, 1, layer.parallax_y_den, at, error)) return false;
            if (!get_bool_or(item, "repeat_y", false, layer.repeat_y, at, error)) return false;
            if (!get_int_or(item, "drift", -256, 256, 0, layer.drift, at, error)) return false;
            if (!get_bool_or(item, "front", false, layer.front, at, error)) return false;
            if (item.contains("blend")) {
                std::string blend;
                if (!get_string(item, "blend", blend, at, error)) return false;
                if (blend != "normal" && blend != "add") {
                    error = at.child("blend").error("must be normal or add");
                    return false;
                }
                layer.add = blend == "add";
            }

            std::string png_error;
            if (!load_png(resolve_relative(path, image_name), layer.image, png_error)) {
                error = at.child("image").error(png_error);
                return false;
            }
            asset.backgrounds.push_back(std::move(layer));
        }
    }

    if (doc.contains("spawn")) {
        const json* spawn = nullptr;
        if (!get_object(doc, "spawn", spawn, root, error)) return false;
        const Loc at = root.child("spawn");
        if (!get_int(*spawn, "x", 0, width * asset.tileset.tile_size(), asset.spawn_x, at, error)) return false;
        if (!get_int(*spawn, "y", 0, height * asset.tileset.tile_size(), asset.spawn_y, at, error)) return false;
    }

    if (doc.contains("name")) {
        if (!get_string(doc, "name", asset.name, root, error)) return false;
    }

    if (!get_bool_or(doc, "safe", false, asset.safe, root, error)) return false;

    if (doc.contains("doors")) {
        const json* doors = nullptr;
        if (!get_array(doc, "doors", doors, root, error)) return false;
        const int pixel_width = asset.tilemap.pixel_width();
        const int pixel_height = asset.tilemap.pixel_height();
        for (std::size_t i = 0; i < doors->size(); ++i) {
            const json& item = (*doors)[i];
            const Loc at = root.child("doors").index(i);
            if (!item.is_object()) {
                error = at.error("expected an object");
                return false;
            }
            MapDoor door;
            std::string target;
            if (!get_string(item, "name", door.name, at, error)) return false;
            if (!get_string(item, "target", target, at, error)) return false;
            if (!get_string(item, "target_door", door.target_door, at, error)) return false;
            if (item.contains("label") && !get_string(item, "label", door.label, at, error)) return false;
            if (!get_int(item, "width", 1, pixel_width, door.area.w, at, error)) return false;
            if (!get_int(item, "height", 1, pixel_height, door.area.h, at, error)) return false;
            if (!get_int(item, "x", 0, pixel_width - door.area.w, door.area.x, at, error)) return false;
            if (!get_int(item, "y", 0, pixel_height - door.area.h, door.area.y, at, error)) return false;
            if (asset.find_door(door.name)) {
                error = at.child("name").error(std::format("another door is already named \"{}\"", door.name));
                return false;
            }
            door.target = resolve_relative(path, target);
            if (item.contains("facade")) {
                std::string facade;
                std::string png_error;
                if (!get_string(item, "facade", facade, at, error)) return false;
                if (!load_png(resolve_relative(path, facade), door.facade, png_error)) {
                    error = at.child("facade").error(png_error);
                    return false;
                }
            }
            asset.doors.push_back(std::move(door));
        }
    }

    if (doc.contains("chests")) {
        const json* chests = nullptr;
        if (!get_array(doc, "chests", chests, root, error)) return false;
        for (std::size_t i = 0; i < chests->size(); ++i) {
            const json& item = (*chests)[i];
            const Loc at = root.child("chests").index(i);
            MapChest chest;
            if (!get_string(item, "id", chest.id, at, error)) return false;
            if (!get_int(item, "x", 0, asset.tilemap.pixel_width(), chest.x, at, error)) return false;
            if (!get_int(item, "floor", 0, asset.tilemap.pixel_height(), chest.floor, at, error)) return false;
            if (item.contains("item") && !get_string(item, "item", chest.item, at, error)) return false;
            if (!get_int_or(item, "gold", 0, 99999, 0, chest.gold, at, error)) return false;
            if (chest.item.empty() && chest.gold == 0) {
                error = at.error("a chest needs an \"item\" or some \"gold\"");
                return false;
            }
            for (const MapChest& other : asset.chests) {
                if (other.id == chest.id) {
                    error = at.child("id").error("duplicate chest id '" + chest.id + "'");
                    return false;
                }
            }
            asset.chests.push_back(std::move(chest));
        }
    }
    if (doc.contains("secret_walls")) {
        const json* walls = nullptr;
        if (!get_array(doc, "secret_walls", walls, root, error)) return false;
        for (std::size_t i = 0; i < walls->size(); ++i) {
            const json& item = (*walls)[i];
            const Loc at = root.child("secret_walls").index(i);
            MapSecretWall wall;
            if (!get_string(item, "id", wall.id, at, error)) return false;
            if (!get_int(item, "x", 0, asset.tilemap.width() - 1, wall.x, at, error)) return false;
            if (!get_int(item, "y", 0, asset.tilemap.height() - 1, wall.y, at, error)) return false;
            if (!get_int(item, "w", 1, 16, wall.w, at, error)) return false;
            if (!get_int(item, "h", 1, 16, wall.h, at, error)) return false;
            if (wall.x + wall.w > asset.tilemap.width() || wall.y + wall.h > asset.tilemap.height()) {
                error = at.error("the wall reaches outside the map");
                return false;
            }
            for (int cy = wall.y; cy < wall.y + wall.h; ++cy) {
                for (int cx = wall.x; cx < wall.x + wall.w; ++cx) {
                    if (asset.tilemap.collision_at(cx, cy) != CollisionType::Solid) {
                        error = at.error("every cell of a secret wall must be solid");
                        return false;
                    }
                }
            }
            for (const MapSecretWall& other : asset.secret_walls) {
                if (other.id == wall.id) {
                    error = at.child("id").error("duplicate secret wall id '" + wall.id + "'");
                    return false;
                }
            }
            asset.secret_walls.push_back(std::move(wall));
        }
    }

    if (doc.contains("npcs")) {
        const json* npcs = nullptr;
        if (!get_array(doc, "npcs", npcs, root, error)) return false;
        for (std::size_t i = 0; i < npcs->size(); ++i) {
            const json& item = (*npcs)[i];
            const Loc at = root.child("npcs").index(i);
            if (!item.is_object()) {
                error = at.error("expected an object");
                return false;
            }
            MapNpc npc;
            std::string sprite;
            std::string png_error;
            if (!get_string(item, "name", npc.name, at, error)) return false;
            if (!get_string(item, "title", npc.title, at, error)) return false;
            if (!get_string(item, "sprite", sprite, at, error)) return false;
            if (!get_int(item, "x", 0, asset.tilemap.pixel_width(), npc.x, at, error)) return false;
            if (!get_int(item, "floor", 0, asset.tilemap.pixel_height(), npc.floor, at, error)) return false;
            if (!load_png(resolve_relative(path, sprite), npc.sheet, png_error)) {
                error = at.child("sprite").error(png_error);
                return false;
            }
            if (npc.sheet.width() % 32 != 0 || npc.sheet.height() != 48) {
                error = at.child("sprite").error("expected 32x48 frames side by side");
                return false;
            }
            if (item.contains("portrait")) {
                std::string face;
                if (!get_string(item, "portrait", face, at, error)) return false;
                if (!load_png(resolve_relative(path, face), npc.portrait, png_error)) {
                    error = at.child("portrait").error(png_error);
                    return false;
                }
                if (npc.portrait.width() != 48 || npc.portrait.height() != 44) {
                    error = at.child("portrait").error("expected a 48x44 picture");
                    return false;
                }
            }
            const auto pages = [&](const char* key, std::vector<std::string>& into) {
                const json* list = nullptr;
                if (!get_array(item, key, list, at, error)) return false;
                for (std::size_t p = 0; p < list->size(); ++p) {
                    const json& page = (*list)[p];
                    if (!page.is_string() || page.get<std::string>().empty() || page.get<std::string>().size() > 150) {
                        error = at.child(key).index(p).error("expected text of 1 to 150 characters");
                        return false;
                    }
                    into.push_back(page.get<std::string>());
                }
                return true;
            };
            if (!pages("dialogue", npc.first)) return false;
            if (item.contains("again") && !pages("again", npc.again)) return false;
            if (item.contains("service")) {
                if (!get_string(item, "service", npc.service, at, error)) return false;
                if (npc.service != "heal" && npc.service != "rank" && npc.service.rfind("shop:", 0) != 0) {
                    error = at.child("service").error("must be \"heal\", \"rank\" or \"shop:<name>\"");
                    return false;
                }
            }
            if (!get_int_or(item, "fee", 0, 99999, 0, npc.fee, at, error)) return false;
            if (npc.first.empty()) {
                error = at.child("dialogue").error("needs at least one page");
                return false;
            }
            for (const MapNpc& other : asset.npcs) {
                if (other.name == npc.name) {
                    error = at.child("name").error(std::format("another person is already named \"{}\"", npc.name));
                    return false;
                }
            }
            asset.npcs.push_back(std::move(npc));
        }
    }

    if (doc.contains("enemies")) {
        const json* enemies = nullptr;
        if (!get_array(doc, "enemies", enemies, root, error)) return false;
        for (std::size_t i = 0; i < enemies->size(); ++i) {
            const json& item = (*enemies)[i];
            const Loc at = root.child("enemies").index(i);
            if (!item.is_object()) {
                error = at.error("expected an object");
                return false;
            }
            EnemySpawn spawn;
            std::string file;
            if (!get_string(item, "enemy", file, at, error)) return false;
            if (!get_int(item, "x", 0, asset.tilemap.pixel_width(), spawn.x, at, error)) return false;
            if (!get_int(item, "y", 0, asset.tilemap.pixel_height(), spawn.y, at, error)) return false;
            if (!load_enemy_tuning(resolve_relative(path, file), spawn.enemy, error)) return false;
            asset.enemies.push_back(std::move(spawn));
        }
    }

    if (!load_map_scenery(doc, path, asset, error)) return false;

    out = std::move(asset);
    return true;
}

const MapDoor* MapAsset::find_door(const std::string& door) const {
    for (const MapDoor& candidate : doors) {
        if (candidate.name == door) return &candidate;
    }
    return nullptr;
}

bool load_player_tuning(const std::string& path, PlayerTuning& out, std::string& error) {
    json doc;
    if (!read_document(path, "faxanadu.player_tuning", doc, error)) return false;
    const Loc root{path, ""};

    PlayerTuning t;
    const json* box = nullptr;
    if (!get_object(doc, "box", box, root, error)) return false;
    const Loc box_at{path, "box"};
    if (!get_int(*box, "offset_x", 0, 256, t.box.offset_x, box_at, error)) return false;
    if (!get_int(*box, "offset_y", 0, 256, t.box.offset_y, box_at, error)) return false;
    if (!get_int(*box, "width", 1, 256, t.box.width, box_at, error)) return false;
    if (!get_int(*box, "height", 1, 256, t.box.height, box_at, error)) return false;

    if (!get_int(doc, "run_speed", 0, 1024, t.run_speed, root, error)) return false;
    if (!get_int(doc, "ground_accel", 1, 1024, t.ground_accel, root, error)) return false;
    if (!get_int(doc, "air_accel", 1, 1024, t.air_accel, root, error)) return false;
    if (!get_int(doc, "ground_friction", 1, 1024, t.ground_friction, root, error)) return false;
    if (!get_int(doc, "gravity", 0, 1024, t.gravity, root, error)) return false;
    if (!get_int(doc, "max_fall_speed", 1, 4096, t.max_fall_speed, root, error)) return false;
    if (!get_int(doc, "jump_speed", 1, 4096, t.jump_speed, root, error)) return false;
    if (!get_int(doc, "jump_cut_speed", 0, 4096, t.jump_cut_speed, root, error)) return false;
    if (!get_int(doc, "coyote_ticks", 0, 600, t.coyote_ticks, root, error)) return false;
    if (!get_int(doc, "jump_buffer_ticks", 0, 600, t.jump_buffer_ticks, root, error)) return false;
    if (!get_int(doc, "climb_speed", 1, 1024, t.climb_speed, root, error)) return false;
    if (!get_int(doc, "drop_through_ticks", 1, 600, t.drop_through_ticks, root, error)) return false;
    if (!get_int(doc, "landing_ticks", 0, 600, t.landing_ticks, root, error)) return false;
    if (!get_int_or(doc, "hang_ticks", 0, 600, 0, t.hang_ticks, root, error)) return false;
    if (!get_int_or(doc, "turn_grace_ticks", 0, 600, 0, t.turn_grace_ticks, root, error)) return false;
    if (!get_int_or(doc, "walk_speed", 1, 1024, t.run_speed / 2, t.walk_speed, root, error)) return false;

    if (t.jump_cut_speed > t.jump_speed) {
        error = root.child("jump_cut_speed").error(std::format("must not exceed jump_speed ({})", t.jump_speed));
        return false;
    }

    out = t;
    return true;
}

namespace {

// A {"offset_x", "offset_y", "width", "height"} object.
bool get_box(const json& obj, const char* key, BoxShape& out, const Loc& at, std::string& error) {
    const json* box = nullptr;
    if (!get_object(obj, key, box, at, error)) return false;
    const Loc box_at = at.child(key);
    return get_int(*box, "offset_x", 0, 256, out.offset_x, box_at, error) &&
           get_int(*box, "offset_y", 0, 256, out.offset_y, box_at, error) &&
           get_int(*box, "width", 1, 256, out.width, box_at, error) &&
           get_int(*box, "height", 1, 256, out.height, box_at, error);
}

}  // namespace

bool load_enemy_tuning(const std::string& path, EnemyTuning& out, std::string& error) {
    json doc;
    if (!read_document(path, "faxanadu.enemy", doc, error)) return false;
    const Loc root{path, ""};

    EnemyTuning t;
    if (!get_string(doc, "name", t.name, root, error)) return false;
    if (doc.contains("sprite")) {
        std::string sprite_name;
        if (!get_string(doc, "sprite", sprite_name, root, error)) return false;
        t.sprite = resolve_relative(path, sprite_name);
    }
    if (!get_box(doc, "box", t.box, root, error)) return false;
    if (!get_box(doc, "hitbox", t.hitbox, root, error)) return false;

    if (!get_int(doc, "max_hp", 1, 999, t.max_hp, root, error)) return false;
    if (!get_int(doc, "defence", 0, 99, t.defence, root, error)) return false;
    if (!get_int(doc, "attack_power", 0, 999, t.attack_power, root, error)) return false;
    if (!get_int(doc, "contact_damage", 0, 999, t.contact_damage, root, error)) return false;
    if (!get_int(doc, "patrol_speed", 0, 1024, t.patrol_speed, root, error)) return false;
    if (!get_int(doc, "chase_speed", 0, 1024, t.chase_speed, root, error)) return false;
    if (!get_int(doc, "gravity", 0, 1024, t.gravity, root, error)) return false;
    if (!get_int(doc, "max_fall_speed", 1, 4096, t.max_fall_speed, root, error)) return false;
    if (!get_int(doc, "aggro_range", 0, 1024, t.aggro_range, root, error)) return false;
    if (!get_int(doc, "attack_range", 0, 256, t.attack_range, root, error)) return false;
    if (!get_int(doc, "windup_ticks", 0, 600, t.windup_ticks, root, error)) return false;
    if (!get_int(doc, "attack_ticks", 1, 600, t.attack_ticks, root, error)) return false;
    if (!get_int(doc, "recover_ticks", 0, 600, t.recover_ticks, root, error)) return false;
    if (!get_int(doc, "hurt_ticks", 1, 600, t.hurt_ticks, root, error)) return false;
    if (!get_int(doc, "invuln_ticks", 0, 600, t.invuln_ticks, root, error)) return false;
    if (!get_int(doc, "knockback_x", -1024, 1024, t.knockback_x, root, error)) return false;
    if (!get_int(doc, "knockback_y", -4096, 4096, t.knockback_y, root, error)) return false;

    if (!get_int_or(doc, "body_width", 0, 256, 0, t.body_width, root, error)) return false;
    if (!get_int_or(doc, "body_height", 0, 256, 0, t.body_height, root, error)) return false;
    if (!get_int_or(doc, "experience", 0, 99999, 0, t.experience, root, error)) return false;
    if (!get_int_or(doc, "gold", 0, 99999, 0, t.gold, root, error)) return false;
    if (doc.contains("drop") && !get_string(doc, "drop", t.drop, root, error)) return false;
    if (!get_int_or(doc, "drop_chance_pct", 0, 100, 0, t.drop_chance_pct, root, error)) return false;
    if (!get_int_or(doc, "bread_chance_pct", 0, 100, 0, t.bread_chance_pct, root, error)) return false;
    if (!get_bool_or(doc, "boss", false, t.boss, root, error)) return false;
    if (!get_int_or(doc, "phase2_hp", 0, 999, 0, t.phase2_hp, root, error)) return false;
    if (!get_int_or(doc, "phase2_speed_pct", 1, 1000, 100, t.phase2_speed_pct, root, error)) return false;
    if (!get_int_or(doc, "phase2_attack_bonus", 0, 999, 0, t.phase2_attack_bonus, root, error)) return false;
    if (doc.contains("behaviour")) {
        std::string kind;
        if (!get_string(doc, "behaviour", kind, root, error)) return false;
        if (kind == "walker") t.behaviour = Behaviour::Walker;
        else if (kind == "charger") t.behaviour = Behaviour::Charger;
        else if (kind == "hopper") t.behaviour = Behaviour::Hopper;
        else if (kind == "swooper") t.behaviour = Behaviour::Swooper;
        else if (kind == "shooter") t.behaviour = Behaviour::Shooter;
        else {
            error = root.child("behaviour").error("unknown behaviour '" + kind +
                                                  "' (use walker, charger, hopper, swooper or shooter)");
            return false;
        }
    }
    if (!get_int_or(doc, "charge_speed", 1, 1024, 64, t.charge_speed, root, error)) return false;
    if (!get_int_or(doc, "hop_speed", 1, 1024, 112, t.hop_speed, root, error)) return false;
    if (!get_int_or(doc, "hop_ticks", 1, 600, 50, t.hop_ticks, root, error)) return false;
    if (!get_int_or(doc, "swoop_speed", 1, 1024, 56, t.swoop_speed, root, error)) return false;
    if (!get_int_or(doc, "keep_distance", 0, 512, 0, t.keep_distance, root, error)) return false;
    if (!get_int_or(doc, "shot_speed", 1, 1024, 40, t.shot_speed, root, error)) return false;
    if (!get_int_or(doc, "shot_ticks", 1, 600, 120, t.shot_ticks, root, error)) return false;
    if (!get_int_or(doc, "shot_lift", 0, 1024, 0, t.shot_lift, root, error)) return false;
    if (!get_int_or(doc, "shot_gravity", 0, 256, 0, t.shot_gravity, root, error)) return false;
    if (!get_bool_or(doc, "shot_aim", false, t.shot_aim, root, error)) return false;
    if (!get_int_or(doc, "shot_size", 2, 32, 6, t.shot_size, root, error)) return false;
    if (!get_bool_or(doc, "armoured", false, t.armoured, root, error)) return false;
    if (!get_int_or(doc, "max_minions", 0, 16, 3, t.max_minions, root, error)) return false;
    if (doc.contains("minion")) {
        std::string minion_name;
        if (!get_string(doc, "minion", minion_name, root, error)) return false;
        auto minion = std::make_shared<EnemyTuning>();
        if (!load_enemy_tuning(resolve_relative(path, minion_name), *minion, error)) return false;
        if (!minion->moves.empty() || minion->minion) {
            error = root.child("minion").error("a minion cannot have moves or minions of its own");
            return false;
        }
        t.minion = std::move(minion);
    }
    if (doc.contains("moves")) {
        const json* moves = nullptr;
        if (!get_array(doc, "moves", moves, root, error)) return false;
        for (std::size_t i = 0; i < moves->size(); ++i) {
            const json& item = (*moves)[i];
            const Loc at = root.child("moves").index(i);
            BossMove m;
            if (!get_string(item, "name", m.name, at, error)) return false;
            std::string kind;
            if (!get_string(item, "kind", kind, at, error)) return false;
            if (kind == "strike") m.kind = MoveKind::Strike;
            else if (kind == "charge") m.kind = MoveKind::Charge;
            else if (kind == "leap") m.kind = MoveKind::Leap;
            else if (kind == "fire") m.kind = MoveKind::Fire;
            else if (kind == "wave") m.kind = MoveKind::Wave;
            else if (kind == "summon") m.kind = MoveKind::Summon;
            else {
                error = at.child("kind").error("unknown move kind '" + kind +
                                               "' (use strike, charge, leap, fire, wave or summon)");
                return false;
            }
            if (!get_int_or(item, "phase", 0, 2, 0, m.phase, at, error)) return false;
            if (!get_int_or(item, "windup", 0, 600, 30, m.windup, at, error)) return false;
            if (!get_int_or(item, "active", 1, 600, 12, m.active, at, error)) return false;
            if (!get_int_or(item, "recover", 0, 600, 30, m.recover, at, error)) return false;
            if (!get_int_or(item, "min_range", 0, 9999, 0, m.min_range, at, error)) return false;
            if (!get_int_or(item, "max_range", 0, 9999, 9999, m.max_range, at, error)) return false;
            if (!get_int_or(item, "speed", 1, 1024, 60, m.speed, at, error)) return false;
            if (!get_int_or(item, "lift", 1, 1024, 120, m.lift, at, error)) return false;
            if (!get_int_or(item, "damage_bonus", 0, 999, 0, m.damage_bonus, at, error)) return false;
            if (!get_int_or(item, "count", 1, 9, 1, m.count, at, error)) return false;
            if (m.kind == MoveKind::Summon && !t.minion) {
                error = at.child("kind").error("a summon move needs the enemy to name a \"minion\"");
                return false;
            }
            t.moves.push_back(std::move(m));
        }
        if (t.moves.empty()) {
            error = root.child("moves").error("at least one move is needed (leave it out for none)");
            return false;
        }
    }
    if (t.phase2_hp > 0 && !t.boss) {
        error = root.child("phase2_hp").error("only a boss can have a second phase (set \"boss\": true)");
        return false;
    }

    out = t;
    return true;
}

bool load_encounter(const std::string& path, EncounterAsset& out, std::string& error) {
    json doc;
    if (!read_document(path, "faxanadu.encounter", doc, error)) return false;
    const Loc root{path, ""};

    EncounterAsset asset;
    std::string map_name;
    if (!get_string(doc, "map", map_name, root, error)) return false;
    asset.map_path = resolve_relative(path, map_name);

    const json* spawns = nullptr;
    if (!get_array(doc, "spawns", spawns, root, error)) return false;
    for (std::size_t i = 0; i < spawns->size(); ++i) {
        const json& item = (*spawns)[i];
        const Loc at = root.child("spawns").index(i);
        if (!item.is_object()) {
            error = at.error("expected an object");
            return false;
        }
        std::string enemy_name;
        if (!get_string(item, "enemy", enemy_name, at, error)) return false;
        EncounterSpawn spawn;
        if (!load_enemy_tuning(resolve_relative(path, enemy_name), spawn.enemy, error)) return false;
        if (!get_int(item, "x", 0, 4096, spawn.x, at, error)) return false;
        if (!get_int(item, "y", -4096, 4096, spawn.y, at, error)) return false;
        asset.spawns.push_back(std::move(spawn));
    }

    out = std::move(asset);
    return true;
}

namespace {

// An array of item ids, each of which must exist in `data.items`.
bool get_item_ids(const json& obj, const char* key, const RpgData& data, std::vector<std::string>& out,
                  const Loc& at, std::string& error) {
    const json* ids = nullptr;
    if (!get_array(obj, key, ids, at, error)) return false;
    for (std::size_t i = 0; i < ids->size(); ++i) {
        const json& value = (*ids)[i];
        if (!value.is_string() || !data.find(value.get<std::string>())) {
            error = at.child(key).index(i).error("is not the id of a listed item");
            return false;
        }
        out.push_back(value.get<std::string>());
    }
    return true;
}

}  // namespace

bool load_rpg_data(const std::string& path, RpgData& out, std::string& error) {
    json doc;
    if (!read_document(path, "faxanadu.rpg", doc, error)) return false;
    const Loc root{path, ""};
    RpgData data;

    const json* items = nullptr;
    if (!get_array(doc, "items", items, root, error)) return false;
    for (std::size_t i = 0; i < items->size(); ++i) {
        const json& v = (*items)[i];
        const Loc at = root.child("items").index(i);
        if (!v.is_object()) {
            error = at.error("expected an object");
            return false;
        }
        ItemDef item;
        std::string category;
        if (!get_string(v, "id", item.id, at, error) || !get_string(v, "name", item.name, at, error) ||
            !get_string(v, "category", category, at, error)) {
            return false;
        }
        if (category == "weapon") item.category = ItemCategory::Weapon;
        else if (category == "armor") item.category = ItemCategory::Armor;
        else if (category == "shield") item.category = ItemCategory::Shield;
        else if (category == "magic") item.category = ItemCategory::Magic;
        else if (category == "consumable") item.category = ItemCategory::Consumable;
        else {
            error = at.child("category").error("must be weapon, armor, shield, magic or consumable");
            return false;
        }
        if (data.find(item.id)) {
            error = at.child("id").error("is used by an earlier item");
            return false;
        }
        if (!get_int(v, "price", 0, 99999, item.price, at, error) ||
            !get_int_or(v, "attack", 0, 999, 0, item.attack, at, error) ||
            !get_int_or(v, "defence", 0, 99, 0, item.defence, at, error) ||
            !get_int_or(v, "power", 0, 999, 0, item.power, at, error) ||
            !get_int_or(v, "mana_cost", 0, 99, 0, item.mana_cost, at, error) ||
            !get_int_or(v, "heal", 0, 999, 0, item.heal, at, error) ||
            !get_int_or(v, "restore", 0, 999, 0, item.restore, at, error) ||
            !get_int_or(v, "max_stack", 1, 99, 1, item.max_stack, at, error) ||
            !get_int_or(v, "icon", 0, 255, 8, item.icon, at, error) ||
            !get_int_or(v, "shot", 0, 31, 0, item.shot, at, error)) {
            return false;
        }
        data.items.push_back(std::move(item));
    }

    const json* ranks = nullptr;
    if (!get_array(doc, "ranks", ranks, root, error)) return false;
    for (std::size_t i = 0; i < ranks->size(); ++i) {
        const json& v = (*ranks)[i];
        const Loc at = root.child("ranks").index(i);
        if (!v.is_object()) {
            error = at.error("expected an object");
            return false;
        }
        Rank rank;
        if (!get_string(v, "name", rank.name, at, error) ||
            !get_int(v, "experience", 0, 999999, rank.experience, at, error) ||
            !get_int(v, "max_hp", 1, 999, rank.max_hp, at, error) ||
            !get_int(v, "max_mana", 0, 999, rank.max_mana, at, error) ||
            !get_int_or(v, "gold", 0, 9999999, 0, rank.gold, at, error) ||
            !get_int_or(v, "run_delay", 0, 600, 72, rank.run_delay, at, error)) {
            return false;
        }
        const bool ordered = data.ranks.empty() ? rank.experience == 0
                                                : rank.experience > data.ranks.back().experience;
        if (!ordered) {
            error = at.child("experience").error("the first rank is 0 and each later rank is higher");
            return false;
        }
        data.ranks.push_back(std::move(rank));
    }
    if (data.ranks.empty()) {
        error = root.child("ranks").error("needs at least one rank");
        return false;
    }

    if (!get_item_ids(doc, "shop", data, data.shop, root, error)) return false;
    if (doc.contains("shops")) {
        const json* shops = nullptr;
        if (!get_object(doc, "shops", shops, root, error)) return false;
        for (const auto& entry : shops->items()) {
            if (!get_item_ids(*shops, entry.key().c_str(), data, data.shops[entry.key()], root.child("shops"), error)) {
                return false;
            }
        }
    }
    if (!get_int(doc, "sell_percent", 0, 100, data.sell_percent, root, error)) return false;
    const json* start = nullptr;
    if (!get_object(doc, "start", start, root, error)) return false;
    const Loc at = root.child("start");
    if (!get_item_ids(*start, "equipment", data, data.start_equipment, at, error) ||
        !get_item_ids(*start, "items", data, data.start_items, at, error)) {
        return false;
    }
    if (!get_int_or(*start, "level", 1, static_cast<int>(data.ranks.size()), 1, data.start_level, at, error)) {
        return false;
    }
    if (doc.contains("hero_name") && !get_string(doc, "hero_name", data.hero_name, root, error)) return false;

    out = std::move(data);
    return true;
}

bool load_ui_art(const std::string& folder, ui::Art& out, std::string& error) {
    ui::Art art;
    const auto read = [&](const char* name, Image& image, const char* expected, auto&& fits) {
        const std::string path = (fs::path(folder) / name).generic_string();
        if (!load_png(path, image, error)) return false;
        if (!fits(image)) {
            error = path + ": expected " + expected;
            return false;
        }
        return true;
    };
    if (!read("frame.png", art.frame, "a 24 x 24 picture",
              [](const Image& i) { return i.width() == 24 && i.height() == 24; }) ||
        !read("icons.png", art.icons, "a row of 16 x 16 icons, at least 20 of them",
              [](const Image& i) {
                  return i.height() == ui::kIconSize && i.width() % ui::kIconSize == 0 &&
                         i.width() > static_cast<int>(ui::Icon::Right) * ui::kIconSize;
              }) ||
        !read("mini.png", art.mini, "three 11 x 11 icons in a row",
              [](const Image& i) { return i.width() == 3 * ui::kMiniSize && i.height() == ui::kMiniSize; }) ||
        !read("spells.png", art.spells, "rows of four 16 x 12 frames",
              [](const Image& i) {
                  return i.width() == ui::kSpellFrames * ui::kSpellWidth && i.height() >= ui::kSpellHeight &&
                         i.height() % ui::kSpellHeight == 0;
              })) {
        return false;
    }
    out = std::move(art);
    return true;
}

}  // namespace fax
