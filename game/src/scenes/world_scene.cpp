#include "scenes/world_scene.h"

#include <format>
#include <stdexcept>

#include "gfx/draw.h"
#include "gfx/image.h"
#include "gfx/ui.h"
#include "scenes/menu_scenes.h"
#include "world/background.h"

namespace fax::game {

namespace {

constexpr const char* kHeroPath = "content/test/player/hero_look.json";
constexpr const char* kTuningPath = "content/test/player/tuning.json";

PlayerTuning load_tuning_or_throw() {
    PlayerTuning tuning;
    std::string error;
    if (!load_player_tuning(kTuningPath, tuning, error)) throw std::runtime_error(error);
    return tuning;
}

const char* clip_name(PlayerState state) {
    switch (state) {
        case PlayerState::Idle: return "idle";
        case PlayerState::Run: return "run";
        case PlayerState::Jump: return "rise";
        case PlayerState::Fall: return "fall";
        case PlayerState::Land: return "land";
        case PlayerState::Climb: return "climb";
    }
    return "idle";
}

}  // namespace

WorldScene::WorldScene(int view_width, int view_height, const std::string& start_map)
    : view_width_(view_width), view_height_(view_height), walker_(load_tuning_or_throw()) {
    std::string error;
    if (!load_hero_look(kHeroPath, look_, error)) throw std::runtime_error(error);
    for (int i = 0; i <= static_cast<int>(PlayerState::Climb); ++i) {
        const char* clip = clip_name(static_cast<PlayerState>(i));
        if (!look_.base.animations.find(clip)) {
            throw std::runtime_error(std::format("{}: animations must include \"{}\"", kHeroPath, clip));
        }
    }
    if (!walker_.start(start_map, error)) throw std::runtime_error(error);
    if (!load_rpg_data("content/world/rpg.json", rpg_, error)) throw std::runtime_error(error);
    character_ = Character(rpg_);
    refresh_hero_art();
    anim_.play(look_.base.animations.find("idle"));
    reset_camera();
}

void WorldScene::refresh_hero_art() {
    const std::string& weapon = character_.equipped(ItemCategory::Weapon);
    const std::string& armor = character_.equipped(ItemCategory::Armor);
    const std::string worn = weapon + "|" + armor;
    if (worn == worn_) return;
    std::string error;
    if (!compose_hero_sheet(look_, weapon, armor, hero_sheet_, error)) throw std::runtime_error(error);
    worn_ = worn;
}

void WorldScene::reset_camera() {
    camera_.set_view_size(view_width_, view_height_);
    camera_.set_world_size(walker_.map().tilemap.pixel_width(), walker_.map().tilemap.pixel_height());
    camera_.set_dead_zone(math::Rect{view_width_ / 2 - 48, view_height_ / 2 - 32, 96, 64});
    const math::Rect box = walker_.player().box();
    camera_.snap_to(box.x + box.w / 2, box.y + box.h / 2);
    seen_changes_ = walker_.map_changes();
}

void WorldScene::follow_player() {
    const math::Rect box = walker_.player().box();
    camera_.follow(box.x + box.w / 2, box.y + box.h / 2);
}

void WorldScene::update(const InputState& input, SceneCommands& commands) {
    ++ticks_;
    refresh_hero_art();  // a menu may have changed what is worn
    if (input.just_pressed(Action::Start) && !walker_.speaker()) {
        commands.push(std::make_unique<StatusScene>(*this, rpg_, character_));
        return;
    }
    std::string error;
    if (!walker_.update(input, error)) throw std::runtime_error(error);
    if (walker_.map_changes() != seen_changes_) reset_camera();
    if (const MapNpc* npc = walker_.take_service()) {
        if (npc->service == "heal") {
            commands.push(std::make_unique<HealScene>(*this, rpg_, character_, npc->fee));
        } else {
            const auto stock = rpg_.shops.find(npc->service.substr(5));
            if (stock == rpg_.shops.end()) throw std::runtime_error("no shop stock named " + npc->service.substr(5));
            commands.push(std::make_unique<ShopScene>(*this, rpg_, character_, stock->second));
        }
        return;
    }

    const PlayerState pose = walker_.speaker() ? PlayerState::Idle : walker_.player().state();
    anim_.play(look_.base.animations.find(clip_name(pose)));
    anim_.update();
    follow_player();
}

void WorldScene::render(Image& target, const FrameInfo&) {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();
    const MapAsset& map = walker_.map();

    target.fill(Color{24, 20, 34, 255});
    for (const BackgroundLayer& layer : map.backgrounds) draw_background(target, layer, cam_x);
    map.tilemap.draw(target, map.tileset, cam_x, cam_y, ticks_);

    const Color sign{236, 214, 150, 255};
    for (const MapDoor& door : map.doors) {
        if (!door.facade.empty()) {
            // Pixels with zero alpha are the sky around the building.
            const int left = door.area.x + door.area.w / 2 - door.facade.width() / 2 - cam_x;
            const int top = door.area.bottom() - door.facade.height() - cam_y;
            for (int y = 0; y < door.facade.height(); ++y) {
                for (int x = 0; x < door.facade.width(); ++x) {
                    const Color pixel = door.facade.get(x, y);
                    if (pixel.a >= 128) target.set(left + x, top + y, pixel);
                }
            }
            continue;
        }
        const math::Rect r{door.area.x - cam_x, door.area.y - cam_y, door.area.w, door.area.h};
        draw::fill_rect(target, r, Color{120, 90, 60, 255});
        draw::fill_rect(target, math::Rect{r.x + 3, r.y + 3, r.w - 6, r.h - 3}, Color{34, 24, 22, 255});
        ui::draw_text(target, r.x + r.w / 2 - ui::text_width(door.label) / 2, r.y - 10, door.label, sign);
    }

    for (const MapNpc& npc : map.npcs) {
        const int frames = npc.sheet.width() / 32;
        const int frame = static_cast<int>((ticks_ / 36 + npc.x / 16) % frames);
        const int left = npc.x - 16 - cam_x;
        const int top = npc.floor - 48 - cam_y;
        for (int y = 0; y < 48; ++y) {
            for (int x = 0; x < 32; ++x) {
                const Color pixel = npc.sheet.get(frame * 32 + x, y);
                if (pixel.a >= 128) target.set(left + x, top + y, pixel);
            }
        }
    }

    const math::Rect body = walker_.player().box();
    const bool left = walker_.player().facing_left();
    const SpriteSheet& sheet = hero_sheet_;
    const int anchor = left ? sheet.cell_width() - look_.anchor_x : look_.anchor_x;
    sheet.draw_cell(target, anim_.cell(), body.x + body.w / 2 - anchor - cam_x,
                    body.bottom() - look_.anchor_y - cam_y, left);

    ui::draw_text(target, 6, 6, map.name, sign);
    const std::string gold = std::format("GOLD {}", character_.gold);
    ui::draw_text(target, view_width_ - 6 - ui::text_width(gold), 6, gold, sign);
    const MapNpc* near = walker_.npc_here();
    const MapDoor* door = walker_.door_here();
    if (const MapNpc* speaker = walker_.speaker()) {
        const math::Rect box{8, view_height_ - 60, view_width_ - 16, 54};
        ui::window(target, box);
        ui::draw_text(target, box.x + 10, box.y + 8, speaker->title, sign);
        int line_y = box.y + 20;
        for (const std::string& line : ui::wrap(walker_.speech(), (box.w - 20) / ui::kAdvance)) {
            ui::draw_text(target, box.x + 10, line_y, line, Color{236, 236, 244, 255});
            line_y += 10;
        }
    } else if (near || door) {
        const std::string hint = near ? "UP: TALK" : "UP: " + door->label;
        ui::draw_text(target, view_width_ / 2 - ui::text_width(hint) / 2, view_height_ - 14, hint, sign);
    }

    if (walker_.fade() > 0) {
        const int keep = 256 - 256 * walker_.fade() / AreaWalker::kFadeTicks;
        std::uint8_t* pixel = target.data();
        for (std::size_t i = 0; i < target.byte_size(); i += 4) {
            for (int c = 0; c < 3; ++c) pixel[i + c] = static_cast<std::uint8_t>(pixel[i + c] * keep / 256);
        }
    }
}

}  // namespace fax::game
