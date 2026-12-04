#include <string>

#include "resources/content_loader.h"
#include "rpg/rpg.h"
#include "test_framework.h"

using namespace fax;

namespace {

// The shipped data: these tests also guard its starting kit and prices.
RpgData real_data() {
    RpgData data;
    std::string error;
    load_rpg_data("content/test/rpg/rpg.json", data, error);
    return data;
}

}  // namespace

FAX_TEST(rpg_data_file_loads) {
    const RpgData data = real_data();
    FAX_CHECK(data.items.size() == 8);
    FAX_CHECK(data.ranks.size() == 4);
    FAX_CHECK(data.shop.size() == 6);
    FAX_CHECK(data.find("long_sword") != nullptr);
    FAX_CHECK(data.find("nothing") == nullptr);
}

FAX_TEST(new_character_has_the_starting_kit_and_stats) {
    const RpgData data = real_data();
    FAX_REQUIRE(!data.items.empty());
    const Character c(data);
    const Stats s = c.stats(data);
    FAX_CHECK(c.gold == 100);
    FAX_CHECK(c.equipped(ItemCategory::Weapon) == "short_sword");
    FAX_CHECK(c.inventory.count("red_potion") == 1);
    FAX_CHECK(c.hp.current == 6 && c.mana.current == 5);
    FAX_CHECK(s.attack == 4 && s.defence == 0);
    FAX_CHECK(s.spell_power == 5 && s.spell_cost == 1);
}

FAX_TEST(inventory_stacks_up_to_the_limit_then_uses_a_new_slot) {
    const RpgData data = real_data();
    FAX_REQUIRE(data.find("red_potion") != nullptr);
    Inventory bag;
    for (int i = 0; i < 6; ++i) FAX_CHECK(bag.add(*data.find("red_potion")));
    FAX_CHECK(bag.stacks().size() == 2);
    FAX_CHECK(bag.count("red_potion") == 6);
    FAX_CHECK(bag.remove("red_potion"));
    FAX_CHECK(bag.stacks().size() == 1);
    FAX_CHECK(!bag.remove("blue_potion"));
}

FAX_TEST(inventory_refuses_when_every_slot_is_full) {
    const RpgData data = real_data();
    FAX_REQUIRE(data.find("long_sword") != nullptr);
    Inventory bag;
    for (std::size_t i = 0; i < Inventory::kSlots; ++i) FAX_CHECK(bag.add(*data.find("long_sword")));
    FAX_CHECK(!bag.can_add(*data.find("long_sword")));
    FAX_CHECK(!bag.add(*data.find("red_potion")));
}

FAX_TEST(buying_takes_gold_and_refuses_without_enough) {
    const RpgData data = real_data();
    FAX_REQUIRE(!data.items.empty());
    Character c(data);
    FAX_CHECK(c.buy(data, "long_sword") == TradeResult::NotEnoughGold);
    FAX_CHECK(c.gold == 100);
    FAX_CHECK(c.buy(data, "red_potion") == TradeResult::Ok);
    FAX_CHECK(c.gold == 20);
    FAX_CHECK(c.inventory.count("red_potion") == 2);
}

FAX_TEST(buying_with_a_full_bag_keeps_the_gold) {
    const RpgData data = real_data();
    FAX_REQUIRE(data.find("long_sword") != nullptr);
    Character c(data);
    c.gold = 10000;
    while (c.buy(data, "long_sword") == TradeResult::Ok) {}
    const int gold = c.gold;
    FAX_CHECK(c.buy(data, "long_sword") == TradeResult::NoRoom);
    FAX_CHECK(c.gold == gold);
}

FAX_TEST(selling_pays_a_percentage_and_cannot_sell_what_is_equipped) {
    const RpgData data = real_data();
    FAX_REQUIRE(!data.items.empty());
    Character c(data);
    FAX_CHECK(c.sell(data, "short_sword") == TradeResult::NotOwned);  // equipped, not in the bag
    FAX_CHECK(c.sell(data, "red_potion") == TradeResult::Ok);
    FAX_CHECK(c.gold == 140);
}

FAX_TEST(equipping_swaps_with_the_slot_and_changes_stats) {
    const RpgData data = real_data();
    FAX_REQUIRE(!data.items.empty());
    Character c(data);
    c.gold = 1000;
    FAX_CHECK(c.buy(data, "long_sword") == TradeResult::Ok);
    FAX_CHECK(c.equip(data, "long_sword"));
    FAX_CHECK(c.stats(data).attack == 7);
    FAX_CHECK(c.inventory.count("short_sword") == 1);
    FAX_CHECK(c.inventory.count("long_sword") == 0);
    FAX_CHECK(!c.equip(data, "red_potion"));
    FAX_CHECK(!c.equip(data, "wood_shield"));  // not owned
}

FAX_TEST(potions_heal_and_are_not_wasted_at_full_health) {
    const RpgData data = real_data();
    FAX_REQUIRE(!data.items.empty());
    Character c(data);
    FAX_CHECK(!c.use(data, "red_potion"));
    FAX_CHECK(c.inventory.count("red_potion") == 1);
    c.hp.take(5);
    FAX_CHECK(c.use(data, "red_potion"));
    FAX_CHECK(c.hp.current == 5);
    FAX_CHECK(c.inventory.count("red_potion") == 0);
}

FAX_TEST(a_rank_is_taken_from_the_priest_not_earned_on_the_spot) {
    const RpgData data = real_data();
    FAX_REQUIRE(data.ranks.size() == 4);
    Character c(data);
    c.hp.take(3);
    c.gain_experience(299);
    FAX_CHECK(!c.can_rank_up(data) && !c.rank_up(data));
    c.gain_experience(1);
    FAX_CHECK(c.rank_index(data) == 0 && c.can_rank_up(data));
    const Stats before = c.stats(data);
    FAX_CHECK(c.rank_up(data));
    FAX_CHECK(c.rank_index(data) == 1 && c.hp.max == 8);
    FAX_CHECK(c.hp.current == 5);  // 3 left plus the 2 gained
    FAX_CHECK(c.stats(data).attack == before.attack && c.stats(data).defence == before.defence);
    c.gain_experience(100000);
    FAX_CHECK(c.rank_up(data) && c.rank_index(data) == 3 && !c.rank_up(data));
    c.gold = 3;
    c.hp.take(100);
    c.revive(data);
    FAX_CHECK(c.gold == data.ranks[3].gold && c.hp.current == c.hp.max);
}

FAX_TEST(enemy_drops_name_real_items) {
    const RpgData data = real_data();
    EncounterAsset encounter;
    std::string error;
    FAX_REQUIRE(load_encounter("content/test/encounters/combat_test.json", encounter, error));
    for (const EncounterSpawn& spawn : encounter.spawns) {
        FAX_CHECK(data.find(spawn.enemy.drop) != nullptr);
        FAX_CHECK(spawn.enemy.drop_chance_pct > 0);
    }
}
