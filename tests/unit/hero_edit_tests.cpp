#include <filesystem>

#include "resources/content_loader.h"
#include "rpg/hero_edit.h"
#include "test_framework.h"

using namespace fax;

namespace {

HeroSheet world_sheet() {
    RpgData data;
    PlayerTuning tuning;
    std::string error;
    load_rpg_data("content/world/rpg.json", data, error);
    load_player_tuning("content/world/player/tuning.json", tuning, error);
    return hero_sheet(data, tuning);
}

bool ascending(const HeroSheet& sheet) {
    if (sheet.levels.front().experience != 0) return false;
    for (std::size_t i = 1; i < sheet.levels.size(); ++i) {
        if (sheet.levels[i].experience <= sheet.levels[i - 1].experience) return false;
    }
    return sheet.levels.back().experience <= kMaxExperience;
}

}  // namespace

FAX_TEST(levels_can_be_added_up_to_99_and_experience_always_rises) {
    HeroSheet sheet = world_sheet();
    while (add_level(sheet)) {}
    FAX_CHECK(sheet.levels.size() == kMaxLevels && ascending(sheet));
    set_stat(sheet, 1, LevelStat::Experience, kMaxExperience);
    FAX_CHECK(ascending(sheet));
    set_stat(sheet, 0, LevelStat::Experience, 50);
    set_stat(sheet, 0, LevelStat::Hp, 0);
    FAX_CHECK(sheet.levels[0].experience == 0 && sheet.levels[0].max_hp == 1);
    shape_curve(sheet, LevelStat::Experience, 1.8);
    FAX_CHECK(ascending(sheet));
    sheet.start_level = 99;
    while (remove_level(sheet)) {}
    FAX_CHECK(sheet.levels.size() == 1 && sheet.start_level == 1);
}

FAX_TEST(a_curve_runs_from_the_first_level_to_the_last) {
    HeroSheet sheet = world_sheet();
    while (sheet.levels.size() < 5) add_level(sheet);
    while (sheet.levels.size() > 5) remove_level(sheet);
    set_stat(sheet, 0, LevelStat::Hp, 10);
    set_stat(sheet, 4, LevelStat::Hp, 50);
    shape_curve(sheet, LevelStat::Hp, 1.0);
    FAX_CHECK(sheet.levels[2].max_hp == 30);
}

FAX_TEST(a_saved_hero_loads_back_and_starts_at_the_chosen_level) {
    namespace fs = std::filesystem;
    const fs::path folder = fs::temp_directory_path() / "fax_hero_edit";
    fs::create_directories(folder);
    const std::string rpg = (folder / "rpg.json").string();
    const std::string tuning = (folder / "tuning.json").string();
    fs::copy_file("content/world/rpg.json", rpg, fs::copy_options::overwrite_existing);
    fs::copy_file("content/world/player/tuning.json", tuning, fs::copy_options::overwrite_existing);

    HeroSheet sheet = world_sheet();
    sheet.name = "Aren";
    sheet.start_level = 3;
    set_stat(sheet, 2, LevelStat::Gold, 777);
    sheet.movement.run_speed = 40;
    set_stat(sheet, 2, LevelStat::Hp, 33);
    std::string error;
    FAX_REQUIRE(save_hero(sheet, rpg, tuning, error));

    RpgData data;
    PlayerTuning moved;
    FAX_REQUIRE(load_rpg_data(rpg, data, error));
    FAX_REQUIRE(load_player_tuning(tuning, moved, error));
    FAX_CHECK(data.hero_name == "Aren" && data.ranks[2].gold == 777 && moved.run_speed == 40);
    FAX_CHECK(!data.shops.empty());  // the rest of the file is kept
    const Character hero(data);
    FAX_CHECK(hero.rank_index(data) == 2 && hero.hp.max == 33 && hero.hp.current == 33);

    // A sheet that would not load changes nothing.
    sheet.start_level = 50;
    FAX_CHECK(!save_hero(sheet, rpg, tuning, error));
    FAX_REQUIRE(load_rpg_data(rpg, data, error));
    FAX_CHECK(data.start_level == 3);
    fs::remove_all(folder);
}
