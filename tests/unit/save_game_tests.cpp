#include <fstream>
#include <filesystem>
#include <string>

#include "resources/content_loader.h"
#include "rpg/save_game.h"
#include "test_framework.h"

using namespace fax;

namespace {

RpgData data() {
    RpgData rpg;
    std::string error;
    load_rpg_data("content/test/rpg/rpg.json", rpg, error);
    return rpg;
}

std::string temp_save(const char* name) {
    const auto folder = std::filesystem::temp_directory_path() / "fax_save_tests";
    std::filesystem::create_directories(folder);
    return (folder / name).string();
}

}  // namespace

FAX_TEST(a_saved_hero_comes_back_as_written) {
    const RpgData rpg = data();
    Character hero(rpg);
    hero.gain_experience(400);
    hero.rank_up(rpg);
    hero.gold = 1000;
    FAX_REQUIRE(hero.buy(rpg, "long_sword") == TradeResult::Ok);
    FAX_REQUIRE(hero.equip(rpg, "long_sword"));
    hero.gold = 321;
    hero.hp.take(2);
    const std::string path = temp_save("round_trip.json");
    std::string error;
    FAX_REQUIRE(write_save(path, capture_save(hero, rpg, "content/world/maps/church.json"), error));

    SaveGame loaded;
    FAX_REQUIRE(read_save(path, loaded, error));
    FAX_CHECK(loaded.map == "content/world/maps/church.json");
    Character back(rpg);
    apply_save(loaded, rpg, back);
    FAX_CHECK(back.rank_index(rpg) == hero.rank_index(rpg));
    FAX_CHECK(back.experience == hero.experience && back.gold == hero.gold);
    FAX_CHECK(back.equipped(ItemCategory::Weapon) == "long_sword");
    FAX_CHECK(back.inventory.stacks().size() == hero.inventory.stacks().size());
    FAX_CHECK(back.hp.current == back.hp.max);  // the church heals
}

FAX_TEST(a_save_survives_changes_to_the_game_data) {
    const RpgData rpg = data();
    SaveGame save;
    save.map = "content/world/maps/church.json";
    save.rank = 40;  // more ranks than there are
    save.gold = 9;
    save.equipment[0] = "sword_that_was_removed";
    save.items = {{"red_potion", 2}, {"gone", 3}};
    Character hero;
    apply_save(save, rpg, hero);
    FAX_CHECK(hero.rank_index(rpg) == rpg.ranks.size() - 1);
    FAX_CHECK(hero.equipped(ItemCategory::Weapon).empty());
    FAX_CHECK(hero.inventory.count("red_potion") == 2 && hero.inventory.count("gone") == 0);
}

FAX_TEST(a_missing_or_broken_save_is_refused_with_a_reason) {
    std::string error;
    SaveGame out;
    FAX_CHECK(!read_save(temp_save("does_not_exist.json"), out, error) && !error.empty());
    const std::string path = temp_save("broken.json");
    {
        std::ofstream file{path};
        file << "{ \"schema\": \"something.else\" }";
    }
    FAX_CHECK(!read_save(path, out, error) && error.find("not a Faxanadu save") != std::string::npos);
}
