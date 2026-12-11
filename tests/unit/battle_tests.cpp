#include <cstdio>
#include <filesystem>
#include <string>

#include "combat/battle.h"
#include "test_framework.h"
#include "world/area_walker.h"

using namespace fax;

namespace {

struct Setup {
    AreaWalker walker{PlayerTuning{}};
    RpgData rpg;
    Character hero;
    Battle battle;
    std::string error;

    bool start(const std::string& map) {
        if (!load_rpg_data("content/world/rpg.json", rpg, error) || !walker.start(map, error)) return false;
        hero = Character(rpg);
        battle.enter(walker.map_path(), walker.map());
        return true;
    }
    void tick(const InputState& input) {
        walker.update(input, error);
        battle.update(input, walker.map().tilemap, walker.mutable_player(), hero, rpg, 24);
    }
};

}  // namespace

FAX_TEST(battle_world_enemies_stand_where_they_are_placed) {
    for (const char* name : {"content/world/maps/forest.json", "content/world/maps/root_caves.json"}) {
        Setup s;
        FAX_REQUIRE(s.start(name));
        FAX_CHECK(s.battle.enemies().size() >= 5);
        for (int i = 0; i < 60; ++i) s.tick(InputState{});
        for (const Enemy& e : s.battle.enemies()) {
            const math::Rect b = e.box();
            const Tilemap& map = s.walker.map().tilemap;
            FAX_CHECK(!map.any_cell_with(b, CollisionType::Solid));
            FAX_CHECK(b.bottom() <= map.pixel_height() && b.x >= 0);
            if (e.tuning().gravity > 0 && e.tuning().behaviour != Behaviour::Hopper) {  // hoppers may be mid-jump
                FAX_CHECK(map.collision_at_pixel(b.x + b.w / 2, b.bottom()) != CollisionType::None);
            }
        }
        FAX_CHECK(s.hero.hp.current == s.hero.hp.max);  // nothing reaches the entrance
    }
}

FAX_TEST(battle_defeating_an_enemy_pays_and_it_returns_on_reentry_but_a_boss_does_not) {
    Setup s;
    FAX_REQUIRE(s.start("content/world/maps/root_caves.json"));
    MapAsset map = s.walker.map();
    // One grunt and the boss, each placed right in front of the hero, one at a time.
    for (const EnemySpawn& spawn : s.walker.map().enemies) {
        if (spawn.enemy.name != "Grunt" && !spawn.enemy.boss) continue;
        MapAsset single = map;
        single.enemies = {spawn};
        single.enemies[0].enemy.contact_damage = 0;
        single.enemies[0].enemy.attack_power = 0;
        single.enemies[0].enemy.attack_range = 0;
        single.enemies[0].enemy.aggro_range = 0;
        single.enemies[0].enemy.patrol_speed = 0;
        single.enemies[0].enemy.knockback_x = 0;
        single.enemies[0].enemy.defence = 0;
        single.enemies[0].enemy.max_hp = 1;  // one hit: knockback would otherwise carry it out of reach
        const math::Rect pb = s.walker.player().box();
        single.enemies[0].x = pb.right() + 2;
        single.enemies[0].y = pb.bottom() - 32;
        s.battle.enter("test/" + spawn.enemy.name, single);
        const int gold = s.hero.gold;
        for (int i = 0; i < 4000 && s.battle.enemies()[0].alive(); ++i) {
            const bool press = i % 40 == 30;
            s.tick(press ? InputState{action_bit(Action::Attack), action_bit(Action::Attack)} : InputState{});
        }
        FAX_CHECK(!s.battle.enemies()[0].alive());
        // The kill leaves coins beside the hero, who takes them on the way: the gold arrives from them.
        for (int i = 0; i < 90; ++i) s.tick(InputState{action_bit(Action::Right), 0});
        FAX_CHECK(s.hero.gold == gold + spawn.enemy.gold);
        s.battle.enter("test/" + spawn.enemy.name, single);
        FAX_CHECK(s.battle.enemies().size() == (spawn.enemy.boss ? 0u : 1u));
    }
}

namespace {

bool happened(const Battle& battle, BattleEventKind kind) {
    for (const BattleEvent& event : battle.events()) {
        if (event.kind == kind) return true;
    }
    return false;
}

InputState press(Action action) { return InputState{action_bit(action), action_bit(action)}; }

}  // namespace

FAX_TEST(battle_leaves_the_sword_sheathed_in_town_and_in_houses) {
    for (const char* name : {"town", "inn", "weapon_smith", "church", "forest", "root_caves"}) {
        Setup s;
        FAX_REQUIRE(s.start(std::string("content/world/maps/") + name + ".json"));
        const bool wild = std::string(name) == "forest" || std::string(name) == "root_caves";
        FAX_CHECK(s.walker.map().safe == !wild);
        s.tick(press(Action::Attack));
        FAX_CHECK(s.battle.swinging() == wild);
    }
}

FAX_TEST(battle_reports_the_blow_the_defeat_the_coins_and_bread_taken_and_keeps_the_rank) {
    Setup s;
    FAX_REQUIRE(s.start("content/world/maps/forest.json"));
    MapAsset single = s.walker.map();
    single.enemies = {single.enemies.front()};
    EnemyTuning& tuning = single.enemies[0].enemy;
    tuning.max_hp = 1;
    tuning.contact_damage = tuning.attack_power = tuning.aggro_range = tuning.patrol_speed = 0;
    tuning.experience = 100000;  // enough for a higher rank, which only a priest bestows
    tuning.gold = 30;
    tuning.bread_chance_pct = 100;
    s.hero.hp.take(4);
    const int gold_before = s.hero.gold;
    const math::Rect pb = s.walker.player().box();
    single.enemies[0].x = pb.right() + 2;
    single.enemies[0].y = pb.bottom() - tuning.box.height;
    s.battle.enter("test/report", single);

    int coins = 0, loaves = 0, healed = 0;
    const auto note_pickups = [&] {
        for (const BattleEvent& event : s.battle.events()) {
            if (event.kind != BattleEventKind::PickupTaken) continue;
            coins += event.item == "coin";
            loaves += event.item == "bread";
            if (event.item == "bread") healed = event.amount;
        }
    };
    bool hit = false, defeated = false;
    for (int i = 0; i < 200 && !defeated; ++i) {
        s.tick(i % 40 == 30 ? press(Action::Attack) : InputState{});
        note_pickups();
        hit = hit || happened(s.battle, BattleEventKind::EnemyHit);
        for (const BattleEvent& event : s.battle.events()) {
            if (event.kind != BattleEventKind::EnemyDefeated) continue;
            defeated = true;
            FAX_CHECK(event.enemy == 0);
            FAX_CHECK(s.battle.enemies()[0].box().contains(event.x, event.y));
        }
    }
    FAX_CHECK(hit && defeated);
    FAX_CHECK(s.hero.experience >= 100000);
    s.tick(InputState{});
    FAX_CHECK(!happened(s.battle, BattleEventKind::EnemyDefeated));  // said once

    const int hurt_at = 4 > s.hero.hp.max ? 0 : s.hero.hp.max - 4;
    for (int i = 0; i < 160; ++i) {
        s.tick(InputState{action_bit(Action::Right), 0});
        note_pickups();
    }
    FAX_CHECK(coins == 1 && loaves == 1 && s.hero.gold == gold_before + 30);
    FAX_CHECK(healed >= 1 && s.hero.hp.current == hurt_at + healed);
    FAX_CHECK(healed <= s.hero.hp.max * Battle::kBreadMaxPct / 100 + 1);
}

FAX_TEST(battle_reports_a_spell_ending_and_the_hero_hurt) {
    Setup s;
    FAX_REQUIRE(s.start("content/world/maps/forest.json"));
    MapAsset single = s.walker.map();
    single.enemies = {single.enemies.front()};
    single.enemies[0].x = single.tilemap.pixel_width() - 200;  // far away
    s.battle.enter("test/spell", single);
    s.hero.gold = 1000;
    s.hero.buy(s.rpg, "spark");  // the game data may or may not start the hero with it
    FAX_REQUIRE(s.hero.equip(s.rpg, "spark"));
    s.tick(press(Action::Magic));
    FAX_CHECK(s.battle.casting() && s.battle.projectiles().empty());
    for (int i = 0; i < Battle::kCastRelease; ++i) s.tick(InputState{});
    FAX_REQUIRE(s.battle.projectiles().size() == 1);
    int impacts = 0;
    for (int i = 0; i < Battle::kMagicTicks + 5; ++i) {
        s.tick(InputState{});
        for (const BattleEvent& event : s.battle.events()) {
            if (event.kind == BattleEventKind::SpellImpact) ++impacts;
        }
    }
    FAX_CHECK(impacts == 1);
    FAX_CHECK(s.battle.projectiles().empty());

    // An enemy standing on the hero hurts them once, and says so.
    const math::Rect pb = s.walker.player().box();
    single.enemies[0].x = pb.x;
    single.enemies[0].y = pb.y;
    single.enemies[0].enemy.contact_damage = 1;
    s.battle.enter("test/hurt", single);
    s.tick(InputState{});
    FAX_CHECK(happened(s.battle, BattleEventKind::HeroHurt));
    s.tick(InputState{});
    FAX_CHECK(!happened(s.battle, BattleEventKind::HeroHurt));  // safe for a moment
}

FAX_TEST(battle_a_screen_holds_only_the_enemies_that_start_on_it_and_they_come_back) {
    Setup s;
    FAX_REQUIRE(s.start("content/world/maps/forest.json"));
    const MapAsset& forest = s.walker.map();
    const math::Rect first{0, 0, 384, 224};
    const math::Rect second{384, 0, 384, 224};
    // Which enemies are placed on the second screen of the top row (a sprite's left edge inside it).
    std::size_t expected_first = 0, expected_second = 0;
    for (const EnemySpawn& at : forest.enemies) {
        const bool top_row = at.y < 224;
        if (top_row && at.x < 384) ++expected_first;
        if (top_row && at.x >= 384 && at.x < 768) ++expected_second;
    }
    FAX_REQUIRE(expected_second >= 1);
    s.battle.enter("test/screens", forest, &first);
    FAX_CHECK(s.battle.enemies().size() == expected_first);
    s.battle.enter_screen(forest, second);
    FAX_REQUIRE(s.battle.enemies().size() == expected_second);
    for (const Enemy& enemy : s.battle.enemies()) {  // none starts at a screen's side, where the hero arrives
        FAX_CHECK(enemy.box().x >= second.x + Battle::kScreenEdgeMargin);
        FAX_CHECK(enemy.box().right() <= second.right() - Battle::kScreenEdgeMargin);
    }
    // Leave and return: they are back.
    s.battle.enter_screen(forest, first);
    s.battle.enter_screen(forest, second);
    FAX_CHECK(s.battle.enemies().size() == expected_second && s.battle.enemies().front().alive());
}

FAX_TEST(battle_enemies_cannot_leave_their_screen) {
    Setup s;
    FAX_REQUIRE(s.start("content/world/maps/forest.json"));
    MapAsset map = s.walker.map();
    const math::Rect screen{384, 0, 384, 224};
    map.enemies = {map.enemies.front()};
    map.enemies[0].enemy.aggro_range = 0;
    map.enemies[0].enemy.patrol_speed = 40;
    map.enemies[0].x = 420;  // near the left side of the second screen
    s.battle.enter("test/confine", map, &screen);
    for (int i = 0; i < 1200; ++i) {
        s.tick(InputState{});
        for (const Enemy& e : s.battle.enemies()) {
            FAX_REQUIRE(e.box().x >= screen.x && e.box().right() <= screen.right());
        }
    }
}

// A screen is 24 x 14 tiles, 384 x 224 pixels, and the view is exactly that. Every zone is a whole number of
// screens, so that the view always lands on the same grid and nothing is ever cut off at a flip.
FAX_TEST(world_every_zone_is_a_whole_number_of_screens) {
    int seen = 0;
    for (const auto& entry : std::filesystem::directory_iterator("content/world/maps")) {
        if (entry.path().extension() != ".json") continue;
        Setup s;
        FAX_REQUIRE(s.start(entry.path().generic_string()));
        const Tilemap& tiles = s.walker.map().tilemap;
        FAX_CHECK(tiles.pixel_width() % 384 == 0);
        FAX_CHECK(tiles.pixel_height() % 224 == 0);
        ++seen;
    }
    FAX_CHECK(seen >= 12);
}

FAX_TEST(battle_a_shooters_shot_flies_hurts_the_hero_and_is_gone) {
    Setup s;
    FAX_REQUIRE(s.start("content/world/maps/forest.json"));
    MapAsset map = s.walker.map();
    map.enemies = {map.enemies.front()};
    EnemyTuning& t = map.enemies[0].enemy;
    t.behaviour = Behaviour::Shooter;
    t.contact_damage = 0;
    t.attack_power = 2;
    t.aggro_range = 300;
    t.attack_range = 200;
    t.windup_ticks = 10;
    t.recover_ticks = 40;
    t.shot_speed = 48;
    const math::Rect pb = s.walker.player().box();
    map.enemies[0].x = pb.right() + 120;
    map.enemies[0].y = pb.bottom() - t.box.height;
    s.battle.enter("test/shooter", map);
    const int hp = s.hero.hp.current;
    bool saw_shot = false, hurt = false;
    for (int i = 0; i < 240 && !hurt; ++i) {
        s.tick(InputState{});
        saw_shot = saw_shot || !s.battle.enemy_shots().empty();
        hurt = hurt || happened(s.battle, BattleEventKind::HeroHurt);
    }
    FAX_CHECK(saw_shot && hurt);
    FAX_CHECK(s.hero.hp.current < hp);
    FAX_CHECK(s.battle.enemy_shots().empty());     // the shot that hit is gone
}
