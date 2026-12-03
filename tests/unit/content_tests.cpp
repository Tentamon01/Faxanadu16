#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>

#include "resources/content_loader.h"
#include "test_framework.h"

using namespace fax;
namespace fs = std::filesystem;

// These tests read the real test content (copied next to the test executable by CMake),
// and write small broken documents to a temporary folder to check the error messages.

namespace {

void write_text(const fs::path& path, const std::string& text) {
    fs::create_directories(path.parent_path());
    std::ofstream file(path, std::ios::binary | std::ios::trunc);
    file << text;
}

fs::path scratch_dir() {
    const fs::path dir = fs::temp_directory_path() / "faxanadu_content_tests";
    fs::create_directories(dir);
    return dir;
}

// A map that references the real tileset (absolute path) and the real background-free setup.
std::string map_json(const std::string& tiles, const std::string& collision, int width = 2, int height = 1) {
    const std::string tileset = (fs::absolute("content/test/tilesets/field.json")).generic_string();
    return std::string(R"({"schema":"faxanadu.map","version":1,"tileset":")") + tileset +
           R"(","width":)" + std::to_string(width) + R"(,"height":)" + std::to_string(height) +
           R"(,"tiles":)" + tiles + R"(,"collision":)" + collision + "}";
}

bool contains(const std::string& text, const std::string& part) {
    return text.find(part) != std::string::npos;
}

}  // namespace

FAX_TEST(real_test_map_loads_with_expected_shape) {
    MapAsset map;
    std::string error;
    const bool ok = load_map_asset("content/test/maps/test_field.json", map, error);
    FAX_CHECK(ok);
    if (!ok) std::printf("      %s\n", error.c_str());
    if (!ok) return;
    FAX_CHECK(map.tilemap.width() == 96 && map.tilemap.height() == 16);
    FAX_CHECK(map.tileset.tile_size() == 16);
    FAX_CHECK(map.tileset.tile_count() == 32);
    FAX_CHECK(map.backgrounds.size() == 2);
    FAX_CHECK(map.spawn_x == 32 && map.spawn_y == 160);
    // Ground is solid at the start and the pit is hazard.
    FAX_CHECK(map.tilemap.collision_at(5, 12) == CollisionType::Solid);
    FAX_CHECK(map.tilemap.collision_at(42, 14) == CollisionType::Hazard);
    FAX_CHECK(map.tilemap.collision_at(22, 9) == CollisionType::OneWayUp);
}

FAX_TEST(real_hero_sheet_loads_with_idle_and_walk) {
    SpriteSheetAsset hero;
    std::string error;
    const bool ok = load_spritesheet_asset("content/test/spritesheets/hero.json", hero, error);
    FAX_CHECK(ok);
    if (!ok) std::printf("      %s\n", error.c_str());
    if (!ok) return;
    FAX_CHECK(hero.sheet.cell_count() == 6);
    const AnimationClip* walk = hero.animations.find("walk");
    FAX_CHECK(walk != nullptr && walk->frames.size() == 4);
    FAX_CHECK(hero.animations.find("idle") != nullptr);
    FAX_CHECK(hero.animations.find("missing") == nullptr);
}

FAX_TEST(map_rejects_wrong_schema) {
    const fs::path path = scratch_dir() / "wrong_schema.json";
    write_text(path, R"({"schema":"faxanadu.tileset","version":1})");
    MapAsset map;
    std::string error;
    FAX_CHECK(!load_map_asset(path.string(), map, error));
    FAX_CHECK(contains(error, "schema must be \"faxanadu.map\""));
}

FAX_TEST(map_rejects_unsupported_version) {
    const fs::path path = scratch_dir() / "future_version.json";
    write_text(path, R"({"schema":"faxanadu.map","version":2})");
    MapAsset map;
    std::string error;
    FAX_CHECK(!load_map_asset(path.string(), map, error));
    FAX_CHECK(contains(error, "unsupported or missing version"));
}

FAX_TEST(map_reports_tile_count_mismatch) {
    const fs::path path = scratch_dir() / "short_tiles.json";
    write_text(path, map_json("[1]", "[0,0]"));
    MapAsset map;
    std::string error;
    FAX_CHECK(!load_map_asset(path.string(), map, error));
    FAX_CHECK(contains(error, "tiles: expected 2 entries (width * height), got 1"));
}

FAX_TEST(map_reports_tile_outside_the_tileset_with_its_index) {
    const fs::path path = scratch_dir() / "bad_tile.json";
    write_text(path, map_json("[1,99]", "[0,0]"));
    MapAsset map;
    std::string error;
    FAX_CHECK(!load_map_asset(path.string(), map, error));
    FAX_CHECK(contains(error, "tiles[1]: tile 99 is not in the tileset (has 32)"));
}

FAX_TEST(map_reports_bad_collision_value) {
    const fs::path path = scratch_dir() / "bad_collision.json";
    write_text(path, map_json("[1,1]", "[0,9]"));
    MapAsset map;
    std::string error;
    FAX_CHECK(!load_map_asset(path.string(), map, error));
    FAX_CHECK(contains(error, "collision[1]: collision value 9 is outside 0..4"));
}

FAX_TEST(map_reports_missing_required_field_with_file_name) {
    const fs::path path = scratch_dir() / "no_width.json";
    write_text(path, R"({"schema":"faxanadu.map","version":1,"tileset":"x.json","height":1,"tiles":[],"collision":[]})");
    MapAsset map;
    std::string error;
    FAX_CHECK(!load_map_asset(path.string(), map, error));
    FAX_CHECK(contains(error, "no_width.json: width: missing required field"));
}

FAX_TEST(map_reports_invalid_json_with_file_name) {
    const fs::path path = scratch_dir() / "broken.json";
    write_text(path, "{ this is not json");
    MapAsset map;
    std::string error;
    FAX_CHECK(!load_map_asset(path.string(), map, error));
    FAX_CHECK(contains(error, "broken.json: invalid JSON"));
}

FAX_TEST(tileset_reports_animation_with_unknown_tile) {
    const fs::path path = scratch_dir() / "anim_bad.json";
    const std::string image = fs::absolute("content/test/assets/tiles.png").generic_string();
    write_text(path, std::string(R"({"schema":"faxanadu.tileset","version":1,"image":")") + image +
                         R"(","tile_size":16,"animations":[{"tile":0,"ticks_per_frame":2,"frames":[0,500]}]})");
    Tileset tileset;
    std::string error;
    FAX_CHECK(!load_tileset_asset(path.string(), tileset, error));
    FAX_CHECK(contains(error, "animations[0].frames[1]: tile 500 is not in the tileset"));
}

FAX_TEST(spritesheet_reports_animation_cell_out_of_range) {
    const fs::path path = scratch_dir() / "hero_bad.json";
    const std::string image = fs::absolute("content/test/assets/hero.png").generic_string();
    write_text(path, std::string(R"({"schema":"faxanadu.spritesheet","version":1,"image":")") + image +
                         R"(","cell":[24,24],"animations":{"run":{"frames":[{"cell":9,"ticks":4}]}}})");
    SpriteSheetAsset asset;
    std::string error;
    FAX_CHECK(!load_spritesheet_asset(path.string(), asset, error));
    FAX_CHECK(contains(error, "animations.run.frames[0].cell: 9 is outside the allowed range 0..5"));
}

FAX_TEST(spritesheet_rejects_zero_frame_ticks) {
    const fs::path path = scratch_dir() / "hero_zero_ticks.json";
    const std::string image = fs::absolute("content/test/assets/hero.png").generic_string();
    write_text(path, std::string(R"({"schema":"faxanadu.spritesheet","version":1,"image":")") + image +
                         R"(","cell":[24,24],"animations":{"idle":{"frames":[{"cell":0,"ticks":0}]}}})");
    SpriteSheetAsset asset;
    std::string error;
    FAX_CHECK(!load_spritesheet_asset(path.string(), asset, error));
    FAX_CHECK(contains(error, "frames[0].ticks: 0 is outside the allowed range 1..600"));
}
