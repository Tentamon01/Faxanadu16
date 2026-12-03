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
            if (e.tuning().gravity > 0) {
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
        FAX_CHECK(s.hero.gold == gold + spawn.enemy.gold);
        s.battle.enter("test/" + spawn.enemy.name, single);
        FAX_CHECK(s.battle.enemies().size() == (spawn.enemy.boss ? 0u : 1u));
    }
}
