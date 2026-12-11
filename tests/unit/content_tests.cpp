#include <algorithm>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>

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
    FAX_CHECK(map.backgrounds.size() == 4);
    FAX_CHECK(map.spawn_x == 32 && map.spawn_y == 160);
    // Ground is solid at the start and the pit is hazard.
    FAX_CHECK(map.tilemap.collision_at(5, 12) == CollisionType::Solid);
    FAX_CHECK(map.tilemap.collision_at(42, 14) == CollisionType::Hazard);
    FAX_CHECK(map.tilemap.collision_at(22, 10) == CollisionType::OneWayUp);
    FAX_CHECK(map.tilemap.collision_at(84, 8) == CollisionType::Ladder);
}

FAX_TEST(real_hero_sheet_loads_with_idle_and_walk) {
    SpriteSheetAsset hero;
    std::string error;
    const bool ok = load_spritesheet_asset("content/test/spritesheets/hero.json", hero, error);
    FAX_CHECK(ok);
    if (!ok) std::printf("      %s\n", error.c_str());
    if (!ok) return;
    FAX_CHECK(hero.sheet.cell_count() == 12);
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
                         R"(","cell":[32,32],"animations":{"run":{"frames":[{"cell":12,"ticks":4}]}}})");
    SpriteSheetAsset asset;
    std::string error;
    FAX_CHECK(!load_spritesheet_asset(path.string(), asset, error));
    FAX_CHECK(contains(error, "animations.run.frames[0].cell: 12 is outside the allowed range 0..11"));
}

FAX_TEST(spritesheet_rejects_zero_frame_ticks) {
    const fs::path path = scratch_dir() / "hero_zero_ticks.json";
    const std::string image = fs::absolute("content/test/assets/hero.png").generic_string();
    write_text(path, std::string(R"({"schema":"faxanadu.spritesheet","version":1,"image":")") + image +
                         R"(","cell":[32,32],"animations":{"idle":{"frames":[{"cell":0,"ticks":0}]}}})");
    SpriteSheetAsset asset;
    std::string error;
    FAX_CHECK(!load_spritesheet_asset(path.string(), asset, error));
    FAX_CHECK(contains(error, "frames[0].ticks: 0 is outside the allowed range 1..600"));
}

// ---- Player tuning ----------------------------------------------------------

namespace {

// A complete player tuning document; `jump_speed` and `jump_cut` are inserted as raw JSON values.
std::string tuning_doc(const std::string& jump_speed, const std::string& jump_cut) {
    return std::string(R"({"schema":"faxanadu.player_tuning","version":1,)") +
           R"("box":{"offset_x":6,"offset_y":4,"width":12,"height":20},)" +
           R"("run_speed":32,"ground_accel":8,"air_accel":4,"ground_friction":8,"gravity":10,)" +
           R"("max_fall_speed":200,"jump_speed":)" + jump_speed + R"(,"jump_cut_speed":)" + jump_cut + R"(,)" +
           R"("coyote_ticks":6,"jump_buffer_ticks":6,"climb_speed":24,"drop_through_ticks":10,"landing_ticks":6})";
}

}  // namespace

FAX_TEST(real_player_tuning_loads) {
    PlayerTuning tuning;
    std::string error;
    FAX_CHECK(load_player_tuning("content/test/player/tuning.json", tuning, error));
    FAX_CHECK(error.empty());
    FAX_CHECK(tuning.jump_speed == 112);
    FAX_CHECK(tuning.box.width == 12);
    FAX_CHECK(tuning.coyote_ticks == 6);
}

FAX_TEST(player_tuning_accepts_a_complete_document) {
    const fs::path path = scratch_dir() / "tuning_ok.json";
    write_text(path, tuning_doc("100", "30"));
    PlayerTuning tuning;
    std::string error;
    FAX_CHECK(load_player_tuning(path.string(), tuning, error));
    FAX_CHECK(tuning.jump_speed == 100);
    FAX_CHECK(tuning.jump_cut_speed == 30);
}

FAX_TEST(player_tuning_rejects_wrong_schema) {
    const fs::path path = scratch_dir() / "tuning_schema.json";
    write_text(path, R"({"schema":"faxanadu.map","version":1})");
    PlayerTuning tuning;
    std::string error;
    FAX_CHECK(!load_player_tuning(path.string(), tuning, error));
    FAX_CHECK(contains(error, "schema must be \"faxanadu.player_tuning\""));
}

FAX_TEST(player_tuning_reports_out_of_range_value_with_field_name) {
    const fs::path path = scratch_dir() / "tuning_range.json";
    write_text(path, tuning_doc("0", "0"));
    PlayerTuning tuning;
    std::string error;
    FAX_CHECK(!load_player_tuning(path.string(), tuning, error));
    FAX_CHECK(contains(error, "jump_speed: 0 is outside the allowed range 1..4096"));
}

FAX_TEST(player_tuning_rejects_cut_speed_above_jump_speed) {
    const fs::path path = scratch_dir() / "tuning_cut.json";
    write_text(path, tuning_doc("50", "80"));
    PlayerTuning tuning;
    std::string error;
    FAX_CHECK(!load_player_tuning(path.string(), tuning, error));
    FAX_CHECK(contains(error, "jump_cut_speed: must not exceed jump_speed (50)"));
}

// ---- Enemies and encounters -------------------------------------------------

FAX_TEST(real_enemy_files_load) {
    EnemyTuning grunt;
    std::string error;
    FAX_CHECK(load_enemy_tuning("content/test/enemies/grunt.json", grunt, error));
    FAX_CHECK(grunt.name == "Grunt");
    FAX_CHECK(grunt.max_hp == 3);

    EnemyTuning boss;
    FAX_CHECK(load_enemy_tuning("content/test/enemies/boss.json", boss, error));
    FAX_CHECK(boss.boss);
    FAX_CHECK(boss.phase2_hp == 12);
    FAX_CHECK(boss.phase2_speed_pct == 150);
}

FAX_TEST(world_enemies_have_a_body_fitted_to_their_picture) {
    EnemyTuning grunt;
    std::string error;
    FAX_REQUIRE(load_enemy_tuning("content/world/enemies/grunt.json", grunt, error));
    FAX_CHECK(grunt.body_width == 16 && grunt.body_height == 30);
}

FAX_TEST(real_encounter_loads_map_and_four_spawns) {
    EncounterAsset encounter;
    std::string error;
    FAX_CHECK(load_encounter("content/test/encounters/combat_test.json", encounter, error));
    FAX_CHECK(encounter.spawns.size() == 4);
    FAX_CHECK(encounter.map_path == "content/test/maps/test_field.json");
    if (encounter.spawns.size() == 4) {
        FAX_CHECK(encounter.spawns[2].enemy.name == "Bat");
        FAX_CHECK(encounter.spawns[2].enemy.gravity == 0);
        FAX_CHECK(encounter.spawns[3].enemy.boss);
    }
}

// The real grunt file with one field replaced (or added), so the only problem is the one under test.
std::string grunt_with(const std::string& from, const std::string& to) {
    std::ifstream file("content/test/enemies/grunt.json", std::ios::binary);
    std::string text((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    if (from.empty()) {
        text.insert(text.rfind('}'), to);  // add fields before the closing brace
    } else {
        const std::size_t at = text.find(from);
        if (at != std::string::npos) text.replace(at, from.size(), to);
    }
    return text;
}

FAX_TEST(enemy_rejects_phase_two_without_boss_flag) {
    const fs::path path = scratch_dir() / "enemy_phase.json";
    write_text(path, grunt_with("", ",\"phase2_hp\":2"));
    EnemyTuning t;
    std::string error;
    FAX_CHECK(!load_enemy_tuning(path.string(), t, error));
    FAX_CHECK(contains(error, "phase2_hp: only a boss can have a second phase"));
}

FAX_TEST(every_encounter_enemy_has_a_loadable_sprite_with_move_and_attack) {
    EncounterAsset encounter;
    std::string error;
    FAX_REQUIRE(load_encounter("content/test/encounters/combat_test.json", encounter, error));
    for (const EncounterSpawn& spawn : encounter.spawns) {
        SpriteSheetAsset sheet;
        FAX_CHECK(!spawn.enemy.sprite.empty());
        FAX_CHECK(load_spritesheet_asset(spawn.enemy.sprite, sheet, error));
        FAX_CHECK(sheet.animations.find("move") != nullptr);
        FAX_CHECK(sheet.animations.find("attack") != nullptr);
        FAX_CHECK(sheet.sheet.cell_count() == 3);
    }
}

FAX_TEST(world_enemies_have_all_four_poses_and_the_guardian_carries_a_light) {
    for (const char* name : {"grunt", "bat", "brute", "boss"}) {
        EnemyTuning tuning;
        std::string error;
        FAX_REQUIRE(load_enemy_tuning(std::string("content/world/enemies/") + name + ".json", tuning, error));
        SpriteSheetAsset sheet;
        FAX_REQUIRE(load_spritesheet_asset(tuning.sprite, sheet, error));
        for (const char* clip : {"move", "windup", "attack", "hurt"}) {
            FAX_CHECK(sheet.animations.find(clip) != nullptr);
        }
        FAX_CHECK(sheet.light.has_value() == tuning.boss);
        if (sheet.light) FAX_CHECK(sheet.light->radius == 62 && sheet.light->color.g > sheet.light->color.r);
    }
}

FAX_TEST(enemy_reports_out_of_range_field) {
    const fs::path path = scratch_dir() / "enemy_range.json";
    write_text(path, grunt_with("\"max_hp\": 3", "\"max_hp\": 0"));
    EnemyTuning t;
    std::string error;
    FAX_CHECK(!load_enemy_tuning(path.string(), t, error));
    FAX_CHECK(contains(error, "max_hp: 0 is outside the allowed range 1..999"));
}

FAX_TEST(encounter_reports_missing_enemy_file) {
    const fs::path path = scratch_dir() / "encounter_missing.json";
    write_text(path, R"({"schema":"faxanadu.encounter","version":1,"map":"x.json","spawns":[{"enemy":"nope.json","x":1,"y":1}]})");
    EncounterAsset e;
    std::string error;
    FAX_CHECK(!load_encounter(path.string(), e, error));
    FAX_CHECK(contains(error, "nope.json: cannot open file"));
}

FAX_TEST(player_tuning_reports_missing_box) {
    const fs::path path = scratch_dir() / "tuning_nobox.json";
    write_text(path, R"({"schema":"faxanadu.player_tuning","version":1})");
    PlayerTuning tuning;
    std::string error;
    FAX_CHECK(!load_player_tuning(path.string(), tuning, error));
    FAX_CHECK(contains(error, "box: missing required field"));
}

// A small valid rpg document with one fragment replaced.
std::string rpg_with(const std::string& from, const std::string& to) {
    std::string text =
        R"({"schema":"faxanadu.rpg","version":1,)"
        R"("items":[{"id":"stick","name":"Stick","category":"weapon","price":10,"attack":1}],)"
        R"("ranks":[{"name":"A","experience":0,"max_hp":5,"max_mana":1,"attack":0,"defence":0}],)"
        R"("shop":["stick"],"sell_percent":50,"start":{"gold":0,"equipment":["stick"],"items":[]}})";
    const std::size_t at = text.find(from);
    if (at != std::string::npos) text.replace(at, from.size(), to);
    return text;
}

std::string rpg_error(const std::string& from, const std::string& to) {
    const fs::path path = scratch_dir() / "rpg_bad.json";
    write_text(path, rpg_with(from, to));
    RpgData data;
    std::string error;
    return load_rpg_data(path.string(), data, error) ? std::string() : error;
}

FAX_TEST(rpg_loader_accepts_the_minimal_document) {
    FAX_CHECK(rpg_error("stick", "stick").empty());
}

FAX_TEST(rpg_loader_rejects_bad_documents) {
    FAX_CHECK(contains(rpg_error(R"("shop":["stick"])", R"("shop":["rock"])"),
                       "is not the id of a listed item"));
    FAX_CHECK(contains(rpg_error(R"("category":"weapon")", R"("category":"hat")"),
                       "items[0].category: must be weapon"));
    FAX_CHECK(contains(rpg_error(R"("experience":0)", R"("experience":5)"),
                       "the first rank is 0"));
}

FAX_TEST(enemy_behaviour_is_read_and_unknown_ones_are_refused) {
    const fs::path path = scratch_dir() / "enemy_behaviour.json";
    EnemyTuning t;
    std::string error;
    write_text(path, grunt_with("", ",\"behaviour\":\"shooter\",\"shot_speed\":55,\"shot_aim\":true,\"keep_distance\":90"));
    FAX_REQUIRE(load_enemy_tuning(path.string(), t, error));
    FAX_CHECK(t.behaviour == Behaviour::Shooter && t.shot_speed == 55 && t.shot_aim && t.keep_distance == 90);
    write_text(path, grunt_with("", ",\"behaviour\":\"teleporter\""));
    FAX_CHECK(!load_enemy_tuning(path.string(), t, error));
    FAX_CHECK(contains(error, "behaviour: unknown behaviour 'teleporter'"));
}

FAX_TEST(enemy_moves_are_read_and_bad_ones_are_refused) {
    const fs::path path = scratch_dir() / "enemy_moves.json";
    EnemyTuning t;
    std::string error;
    write_text(path, grunt_with("", ",\"moves\":[{\"name\":\"dash\",\"kind\":\"charge\",\"speed\":90,\"min_range\":60,\"phase\":1}]"));
    FAX_REQUIRE(load_enemy_tuning(path.string(), t, error));
    FAX_REQUIRE(t.moves.size() == 1);
    FAX_CHECK(t.moves[0].kind == MoveKind::Charge && t.moves[0].speed == 90 && t.moves[0].min_range == 60);
    write_text(path, grunt_with("", ",\"moves\":[{\"name\":\"x\",\"kind\":\"teleport\"}]"));
    FAX_CHECK(!load_enemy_tuning(path.string(), t, error));
    FAX_CHECK(contains(error, "unknown move kind 'teleport'"));
    write_text(path, grunt_with("", ",\"moves\":[{\"name\":\"x\",\"kind\":\"summon\"}]"));
    FAX_CHECK(!load_enemy_tuning(path.string(), t, error));
    FAX_CHECK(contains(error, "needs the enemy to name a \"minion\""));
}

FAX_TEST(the_guardian_fights_with_moves_and_a_minion) {
    EnemyTuning t;
    std::string error;
    FAX_REQUIRE(load_enemy_tuning("content/world/enemies/boss.json", t, error));
    FAX_CHECK(t.moves.size() >= 5 && t.armoured && t.minion);
    bool phase_two_only = false;
    for (const BossMove& m : t.moves) phase_two_only = phase_two_only || m.phase == 2;
    FAX_CHECK(phase_two_only);
}

// The bestiary rules: every enemy file in the world is checked, so a new enemy cannot slip in broken or unfair.
FAX_TEST(every_world_enemy_passes_the_bestiary_rules) {
    int checked = 0;
    std::vector<std::string> names;
    for (const auto& item : fs::directory_iterator("content/world/enemies")) {
        if (item.path().extension() != ".json" || item.path().filename().string()[0] == '_') continue;
        const std::string path = item.path().generic_string();
        EnemyTuning t;
        std::string error;
        FAX_REQUIRE(load_enemy_tuning(path, t, error));
        ++checked;
        // a name of its own
        FAX_CHECK(std::find(names.begin(), names.end(), t.name) == names.end());
        names.push_back(t.name);
        // art with the clips the game plays
        SpriteSheetAsset sheet;
        FAX_CHECK(load_spritesheet_asset(t.sprite, sheet, error));
        FAX_CHECK(sheet.animations.find("move") && sheet.animations.find("attack"));
        // numbers in the band: ordinary enemies are quick fights, bosses are long ones
        if (t.boss) {
            FAX_CHECK(t.max_hp >= 20 && t.max_hp <= 400);
            FAX_CHECK(t.moves.size() >= 3 && t.phase2_hp > 0 && t.armoured);
        } else {
            FAX_CHECK(t.max_hp >= 1 && t.max_hp <= 60);
            FAX_CHECK(t.attack_power <= 8 && t.contact_damage <= 4);
        }
        // every attack gives a tell: a windup the player can see and react to
        if (t.moves.empty()) {
            if (t.behaviour != Behaviour::Hopper) FAX_CHECK(t.windup_ticks >= 12);
        } else {
            for (const BossMove& m : t.moves) FAX_CHECK(m.windup >= 20);
        }
        // a mobile enemy must be able to move
        if (t.behaviour == Behaviour::Charger) FAX_CHECK(t.charge_speed > t.chase_speed);
        if (t.behaviour == Behaviour::Shooter) FAX_CHECK(t.shot_speed > 0 && t.shot_ticks > 0);
        if (t.minion) FAX_CHECK(t.minion->moves.empty() && !t.minion->boss);
    }
    FAX_CHECK(checked >= 4);
}
