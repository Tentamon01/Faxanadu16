#include <memory>
#include <algorithm>
#include <cstdlib>
#include <cstdint>
#include <utility>
#include <vector>

#include "combat/combat.h"
#include "gameplay/enemy.h"
#include "math/fixed.h"
#include "test_framework.h"
#include "world/tilemap.h"

using namespace fax;

namespace {

constexpr int kTile = 16;

using CellList = std::vector<std::pair<std::pair<int, int>, CollisionType>>;

Tilemap make_map(int width, int height, const CellList& cells) {
    std::vector<std::uint16_t> tiles(static_cast<std::size_t>(width) * height, 0);
    std::vector<std::uint8_t> collision(static_cast<std::size_t>(width) * height, 0);
    for (const auto& [cell, type] : cells) {
        collision[static_cast<std::size_t>(cell.second) * width + cell.first] = static_cast<std::uint8_t>(type);
    }
    return Tilemap(width, height, kTile, std::move(tiles), std::move(collision));
}

CellList row(int y, int first_x, int last_x, CollisionType type) {
    CellList cells;
    for (int x = first_x; x <= last_x; ++x) cells.push_back({{x, y}, type});
    return cells;
}

// 40 x 12 cells with solid ground in row 10 (pixels 160..175). Standing sprites have y = 146 (grunt) or 132 (boss).
Tilemap ground_map(const CellList& extra = {}) {
    CellList cells = row(10, 0, 39, CollisionType::Solid);
    cells.insert(cells.end(), extra.begin(), extra.end());
    return make_map(40, 12, cells);
}

constexpr int kGruntStandingY = 146;

EnemyTuning grunt() {
    EnemyTuning t;  // defaults match content/test/enemies/grunt.json
    t.name = "Grunt";
    t.box = BoxShape{0, 0, 12, 14};
    t.hitbox = BoxShape{10, 2, 10, 10};
    t.max_hp = 3;
    return t;
}

EnemyTuning boss() {
    EnemyTuning t;
    t.name = "Guardian";
    t.box = BoxShape{0, 0, 24, 28};
    t.hitbox = BoxShape{20, 6, 20, 18};
    t.max_hp = 24;
    t.attack_power = 6;
    t.defence = 2;
    t.boss = true;
    t.phase2_hp = 12;
    t.phase2_speed_pct = 150;
    t.phase2_attack_bonus = 2;
    return t;
}

// A player box (pixels) standing on the ground with its left edge at x.
math::Rect player_at(int x) {
    return math::Rect{x, kGruntStandingY, 12, 20};
}

Hitbox hit_at(int x, int y, int damage, math::Coord knock_x = 40) {
    return Hitbox{math::Rect{x, y, 4, 4}, damage, knock_x, -48};
}

}  // namespace

FAX_TEST(enemy_patrols_and_turns_at_a_wall) {
    // Solid wall at cell x=12 (pixels 192..207), row 9 (pixels 144..159), which the enemy's box touches.
    const Tilemap map = ground_map(row(9, 12, 12, CollisionType::Solid));
    Enemy e(grunt(), 100, kGruntStandingY);
    const math::Rect far_player{600, 0, 12, 20};
    bool turned = false;
    for (int i = 0; i < 300; ++i) {
        e.update(map, far_player);
        if (e.facing_left()) turned = true;
        FAX_CHECK(e.box().right() <= 192);
    }
    FAX_CHECK(turned);
    FAX_CHECK(e.alive());
}

FAX_TEST(enemy_turns_at_a_ledge_and_stays_on_the_ground) {
    // Ground only on the left: cells 0..4 (pixels 0..79).
    const Tilemap map = make_map(40, 12, row(10, 0, 4, CollisionType::Solid));
    Enemy e(grunt(), 40, kGruntStandingY);
    const math::Rect far_player{600, 0, 12, 20};
    int widest_right = 0;
    for (int i = 0; i < 300; ++i) {
        e.update(map, far_player);
        if (e.box().right() > widest_right) widest_right = e.box().right();
        FAX_CHECK(e.box().x >= 0);
    }
    FAX_CHECK(widest_right <= 80);
}

FAX_TEST(enemy_chases_when_the_player_is_within_aggro_range) {
    const Tilemap map = ground_map();
    Enemy e(grunt(), 40, kGruntStandingY);
    e.update(map, player_at(400));
    FAX_CHECK(e.state() == EnemyState::Patrol);
    e.update(map, player_at(120));  // 80 px away, aggro range is 96
    FAX_CHECK(e.state() == EnemyState::Chase);
    FAX_CHECK(!e.facing_left());
}

FAX_TEST(enemy_winds_up_and_its_attack_hits_the_player) {
    const Tilemap map = ground_map();
    Enemy e(grunt(), 40, kGruntStandingY);
    const math::Rect player = player_at(58);  // close enough to start an attack
    e.update(map, player);
    FAX_CHECK(e.state() == EnemyState::Windup);

    bool attacked = false;
    bool hit_player = false;
    for (int i = 0; i < 40 && !attacked; ++i) {
        e.update(map, player);
        if (e.attack_active()) {
            attacked = true;
            hit_player = hitbox_overlaps(e.attack_hitbox(), player);
        }
    }
    FAX_CHECK(attacked);
    FAX_CHECK(hit_player);
}

FAX_TEST(enemy_recovers_after_an_attack) {
    const Tilemap map = ground_map();
    Enemy e(grunt(), 40, kGruntStandingY);
    const math::Rect player = player_at(58);
    bool saw_recover = false;
    for (int i = 0; i < 200; ++i) {
        e.update(map, player);
        if (e.state() == EnemyState::Recover) saw_recover = true;
    }
    FAX_CHECK(saw_recover);
    FAX_CHECK(e.alive());
}

FAX_TEST(hit_damages_knocks_back_and_grants_invulnerability) {
    const Tilemap map = ground_map();
    Enemy e(grunt(), 40, kGruntStandingY);
    const math::Coord before = e.position().x;
    FAX_CHECK(e.take_hit(hit_at(44, kGruntStandingY + 2, 1)));
    FAX_CHECK(e.health().current == 2);
    FAX_CHECK(e.state() == EnemyState::Hurt);
    FAX_CHECK(e.invulnerable());

    // A second hit during invulnerability does nothing.
    FAX_CHECK(!e.take_hit(hit_at(44, kGruntStandingY + 2, 1)));
    FAX_CHECK(e.health().current == 2);

    e.update(map, player_at(600));
    FAX_CHECK(e.position().x > before);  // pushed away to the right
}

FAX_TEST(state_age_counts_updates_since_the_state_began) {
    const Tilemap map = ground_map();
    Enemy e(grunt(), 40, kGruntStandingY);
    for (int i = 0; i < 3; ++i) e.update(map, player_at(600));
    FAX_CHECK(e.state() == EnemyState::Patrol);
    FAX_CHECK(e.state_age() == 3);

    FAX_CHECK(e.take_hit(hit_at(e.box().x + 4, kGruntStandingY + 2, 1)));
    FAX_CHECK(e.state_age() == 0);  // a hit starts the hurt pose from its first frame
    e.update(map, player_at(600));
    FAX_CHECK(e.state() == EnemyState::Hurt);
    FAX_CHECK(e.state_age() == 1);
}

FAX_TEST(hit_that_misses_does_nothing) {
    Enemy e(grunt(), 40, kGruntStandingY);
    FAX_CHECK(!e.take_hit(hit_at(300, 20, 3)));
    FAX_CHECK(e.health().current == 3);
}

FAX_TEST(enemy_dies_at_zero_hit_points_and_ignores_later_hits) {
    Enemy e(grunt(), 40, kGruntStandingY);
    FAX_CHECK(e.take_hit(hit_at(44, kGruntStandingY + 2, 5)));
    FAX_CHECK(e.state() == EnemyState::Dead);
    FAX_CHECK(!e.alive());
    FAX_CHECK(!e.take_hit(hit_at(44, kGruntStandingY + 2, 5)));
}

FAX_TEST(hurt_state_ends_after_its_timer) {
    const Tilemap map = ground_map();
    Enemy e(grunt(), 40, kGruntStandingY);
    e.take_hit(hit_at(44, kGruntStandingY + 2, 1));
    for (int i = 0; i < 20; ++i) e.update(map, player_at(600));
    FAX_CHECK(e.state() != EnemyState::Hurt);
}

FAX_TEST(boss_enters_phase_two_at_its_threshold) {
    Enemy b(boss(), 100, 132);
    // Damage 14 minus defence 2 = 12 taken: 24 -> 12, which is the phase 2 threshold.
    FAX_CHECK(b.take_hit(Hitbox{math::Rect{104, 140, 4, 4}, 14, 28, -40}));
    FAX_CHECK(b.health().current == 12);
    FAX_CHECK(b.phase2());
    FAX_CHECK(b.attack_hitbox().damage == 6 + 2);  // attack power plus the phase 2 bonus
}

FAX_TEST(boss_stays_in_phase_one_above_the_threshold) {
    Enemy b(boss(), 100, 132);
    FAX_CHECK(b.take_hit(Hitbox{math::Rect{104, 140, 4, 4}, 6, 28, -40}));  // 4 taken
    FAX_CHECK(!b.phase2());
}

FAX_TEST(non_boss_enemy_never_enters_phase_two) {
    EnemyTuning t = grunt();
    t.phase2_hp = 2;  // ignored: not a boss
    Enemy e(t, 40, kGruntStandingY);
    FAX_CHECK(e.take_hit(hit_at(44, kGruntStandingY + 2, 1)));
    FAX_CHECK(!e.phase2());
}

FAX_TEST(flying_enemy_ignores_gravity) {
    const Tilemap map = make_map(40, 12, {});
    EnemyTuning t = grunt();
    t.gravity = 0;
    Enemy e(t, 40, 100);
    const math::Coord y = e.position().y;
    for (int i = 0; i < 30; ++i) e.update(map, math::Rect{600, 0, 12, 20});
    FAX_CHECK(e.position().y == y);
}

FAX_TEST(enemy_that_falls_out_of_the_map_is_removed) {
    const Tilemap map = make_map(40, 12, {});
    Enemy e(grunt(), 40, 400);  // map is 192 px tall
    e.update(map, math::Rect{600, 0, 12, 20});
    FAX_CHECK(!e.alive());
}

// Behaviours: the same states, a different way of moving and striking.

namespace {

// Runs an enemy against a player standing still, noting which states it passes through.
struct Run {
    bool windup = false, attack = false, recover = false;
    int shots = 0;
    int min_y = 100000, max_y = -100000, min_x = 100000, max_x = -100000;
};

Run run(Enemy& e, const Tilemap& map, const math::Rect& player, int ticks) {
    Run out;
    for (int i = 0; i < ticks; ++i) {
        e.update(map, player);
        out.windup = out.windup || e.state() == EnemyState::Windup;
        out.attack = out.attack || e.state() == EnemyState::Attack;
        out.recover = out.recover || e.state() == EnemyState::Recover;
        if (e.take_shot()) ++out.shots;
        out.min_y = std::min(out.min_y, e.box().y);
        out.max_y = std::max(out.max_y, e.box().y);
        out.min_x = std::min(out.min_x, e.box().x);
        out.max_x = std::max(out.max_x, e.box().x);
    }
    return out;
}

}  // namespace

FAX_TEST(charger_winds_up_then_rushes_until_a_wall) {
    const Tilemap map = ground_map({{{22, 9}, CollisionType::Solid}, {{22, 8}, CollisionType::Solid}});
    EnemyTuning t = grunt();
    t.behaviour = Behaviour::Charger;
    t.aggro_range = 300;
    t.attack_range = 120;
    t.windup_ticks = 20;
    t.attack_ticks = 90;
    t.charge_speed = 64;
    Enemy e(t, 40, kGruntStandingY);
    const int start = e.box().x;
    const Run r = run(e, map, player_at(260), 260);
    FAX_CHECK(r.windup && r.attack);
    FAX_CHECK(r.max_x > start + 150);              // it rushed a good way
    FAX_CHECK(e.box().right() <= 22 * kTile);      // and stopped at the wall
    FAX_CHECK(r.recover);                          // it was stunned by the wall, not still rushing
}

FAX_TEST(hopper_leaves_the_ground_toward_the_hero_and_never_winds_up) {
    const Tilemap map = ground_map();
    EnemyTuning t = grunt();
    t.behaviour = Behaviour::Hopper;
    t.hop_speed = 112;
    t.hop_ticks = 30;
    Enemy e(t, 40, kGruntStandingY);
    const Run r = run(e, map, player_at(160), 200);
    FAX_CHECK(!r.windup && !r.attack);
    FAX_CHECK(r.min_y < kGruntStandingY - 10);     // it left the ground
    FAX_CHECK(e.box().x > 60);                     // toward the hero
}

FAX_TEST(swooper_dives_at_the_hero_and_climbs_back_to_its_height) {
    const Tilemap map = ground_map();
    EnemyTuning t = grunt();
    t.behaviour = Behaviour::Swooper;
    t.gravity = 0;
    t.aggro_range = 200;
    t.attack_range = 60;
    t.windup_ticks = 20;
    t.attack_ticks = 40;
    t.swoop_speed = 56;
    t.recover_ticks = 30;
    Enemy e(t, 150, 70);
    const int home = e.box().y;
    const Run r = run(e, map, player_at(150), 150);
    FAX_CHECK(r.windup && r.attack && r.recover);
    FAX_CHECK(r.max_y > home + 40);                // it came down
    FAX_CHECK(std::abs(e.box().y - home) < 30);    // and is back up near its height
}

FAX_TEST(shooter_fires_once_per_cycle_and_backs_away_from_a_close_hero) {
    const Tilemap map = ground_map();
    EnemyTuning t = grunt();
    t.behaviour = Behaviour::Shooter;
    t.attack_range = 140;
    t.aggro_range = 200;
    t.windup_ticks = 20;
    t.attack_ticks = 6;
    t.recover_ticks = 60;
    t.keep_distance = 0;
    Enemy e(t, 40, kGruntStandingY);
    const Run r = run(e, map, player_at(160), 200);
    FAX_CHECK(r.windup && r.shots >= 2 && r.shots <= 3);   // about one every 90 ticks
    EnemyTuning timid = t;
    timid.keep_distance = 100;
    Enemy c(timid, 140, kGruntStandingY);
    const Run back = run(c, map, player_at(180), 40);
    FAX_CHECK(back.min_x < 140);                   // it moved away from the hero
}

FAX_TEST(enemy_shot_flies_straight_or_in_an_arc_and_dies_on_a_wall) {
    const Tilemap map = ground_map({{{20, 9}, CollisionType::Solid}});
    EnemyShot straight;
    straight.pos.x = math::pixels_to_coord(100);
    straight.pos.y = math::pixels_to_coord(140);
    straight.vx = 48;
    straight.ticks_left = 300;
    straight.alive = true;
    for (int i = 0; i < 200 && straight.alive; ++i) straight.update(map);
    FAX_CHECK(!straight.alive && straight.rect().x < 20 * kTile);
    EnemyShot lob = straight;
    lob.pos.x = math::pixels_to_coord(100);
    lob.pos.y = math::pixels_to_coord(100);
    lob.vx = 24;
    lob.vy = -80;
    lob.gravity = 6;
    lob.alive = true;
    lob.ticks_left = 300;
    int top = lob.rect().y;
    for (int i = 0; i < 200 && lob.alive; ++i) {
        lob.update(map);
        top = std::min(top, lob.rect().y);
    }
    FAX_CHECK(top < 100 && !lob.alive);            // up, then down into the ground
}

// Boss moves.

namespace {

EnemyTuning mover(std::vector<BossMove> moves) {
    EnemyTuning t = boss();
    t.phase2_hp = 0;
    t.aggro_range = 300;
    t.shot_speed = 40;
    t.shot_ticks = 100;
    t.moves = std::move(moves);
    return t;
}

BossMove move(MoveKind kind, int windup = 10, int active = 20, int recover = 10) {
    BossMove m;
    m.kind = kind;
    m.windup = windup;
    m.active = active;
    m.recover = recover;
    return m;
}

constexpr int kBossStandingY = 132;

}  // namespace

FAX_TEST(boss_move_runs_windup_then_active_then_recover) {
    const Tilemap map = ground_map();
    Enemy e(mover({move(MoveKind::Strike)}), 100, kBossStandingY);
    const Run r = run(e, map, math::Rect{120, kGruntStandingY, 12, 20}, 80);
    FAX_CHECK(r.windup && r.attack && r.recover);
}

FAX_TEST(boss_picks_moves_by_range_and_phase_and_rotates) {
    const Tilemap map = ground_map();
    BossMove close = move(MoveKind::Strike);
    close.name = "close";
    close.max_range = 40;
    BossMove far = move(MoveKind::Charge);
    far.name = "far";
    far.min_range = 100;
    BossMove late = move(MoveKind::Fire);
    late.name = "late";
    late.phase = 2;
    Enemy e(mover({close, far, late}), 40, kBossStandingY);
    for (int i = 0; i < 400 && e.current_move() == nullptr; ++i) e.update(map, math::Rect{250, kGruntStandingY, 12, 20});
    FAX_REQUIRE(e.current_move() != nullptr);
    FAX_CHECK(e.current_move()->name == "far");     // too far for "close"; "late" is not for phase one
}

FAX_TEST(boss_charge_rushes_and_leap_comes_down_again) {
    const Tilemap map = ground_map({{{30, 9}, CollisionType::Solid}, {{30, 8}, CollisionType::Solid}});
    BossMove charge = move(MoveKind::Charge, 10, 90, 10);
    charge.speed = 80;
    Enemy c(mover({charge}), 40, kBossStandingY);
    const Run rc = run(c, map, math::Rect{300, kGruntStandingY, 12, 20}, 200);
    FAX_CHECK(rc.attack && rc.max_x > 200);
    BossMove leap = move(MoveKind::Leap, 10, 90, 10);
    leap.lift = 130;
    leap.speed = 50;
    Enemy l(mover({leap}), 40, kBossStandingY);
    const Run rl = run(l, map, math::Rect{150, kGruntStandingY, 12, 20}, 100);
    FAX_CHECK(rl.attack && rl.min_y < kBossStandingY - 20);   // it went up
    FAX_CHECK(l.box().bottom() <= 10 * kTile);                // and is not through the floor
}

FAX_TEST(boss_fire_makes_a_fan_wave_runs_on_the_floor_and_summon_asks_for_minions) {
    const Tilemap map = ground_map();
    BossMove fire = move(MoveKind::Fire);
    fire.count = 3;
    Enemy f(mover({fire}), 40, kBossStandingY);
    int shots = 0;
    for (int i = 0; i < 35; ++i) {
        f.update(map, math::Rect{150, kGruntStandingY, 12, 20});
        while (f.take_shot()) ++shots;
    }
    FAX_CHECK(shots == 3);
    BossMove wave = move(MoveKind::Wave);
    wave.count = 2;
    Enemy w(mover({wave}), 100, kBossStandingY);
    std::vector<EnemyShot> waves;
    for (int i = 0; i < 35; ++i) {
        w.update(map, math::Rect{250, kGruntStandingY, 12, 20});
        while (auto s = w.take_shot()) waves.push_back(*s);
    }
    FAX_REQUIRE(waves.size() == 2);
    FAX_CHECK(waves[0].vx * waves[1].vx < 0);                       // one each way
    FAX_CHECK(waves[0].rect().bottom() >= 10 * kTile - 1);          // along the floor
    EnemyTuning t = mover({move(MoveKind::Summon)});
    t.minion = std::make_shared<EnemyTuning>(grunt());
    Enemy s(t, 100, kBossStandingY);
    int called = 0;
    for (int i = 0; i < 35; ++i) {
        s.update(map, math::Rect{150, kGruntStandingY, 12, 20});
        called += s.take_summons();
    }
    FAX_CHECK(called == 1);
}

FAX_TEST(armoured_enemy_loses_health_but_is_never_staggered) {
    EnemyTuning t = grunt();
    t.armoured = true;
    t.max_hp = 10;
    Enemy e(t, 40, kGruntStandingY);
    FAX_CHECK(e.take_hit(hit_at(44, kGruntStandingY + 2, 3)));
    FAX_CHECK(e.health().current == 7);
    FAX_CHECK(e.state() != EnemyState::Hurt);
}
