#include <cstdint>
#include <utility>
#include <vector>

#include "combat/combat.h"
#include "math/fixed.h"
#include "test_framework.h"
#include "world/tilemap.h"

using namespace fax;

namespace {

Tilemap open_map(int width, int height) {
    return Tilemap(width, height, 16, std::vector<std::uint16_t>(static_cast<std::size_t>(width) * height, 0),
                   std::vector<std::uint8_t>(static_cast<std::size_t>(width) * height, 0));
}

}  // namespace

FAX_TEST(damage_is_attack_minus_defence_with_a_floor_of_one) {
    FAX_CHECK(compute_damage(5, 2) == 3);
    FAX_CHECK(compute_damage(2, 2) == 1);
    FAX_CHECK(compute_damage(1, 9) == 1);
}

FAX_TEST(health_takes_damage_and_clamps_at_zero) {
    Health h;
    h.max = 5;
    h.reset();
    FAX_CHECK(h.take(2) == 2);
    FAX_CHECK(h.current == 3);
    FAX_CHECK(h.take(10) == 3);
    FAX_CHECK(h.current == 0);
    FAX_CHECK(!h.alive());
    FAX_CHECK(h.take(1) == 0);
}

FAX_TEST(timer_counts_down_to_inactive) {
    Timer t;
    FAX_CHECK(!t.active());
    t.start(2);
    FAX_CHECK(t.active());
    t.tick();
    FAX_CHECK(t.left() == 1);
    t.tick();
    FAX_CHECK(!t.active());
    t.tick();  // stays at zero
    FAX_CHECK(t.left() == 0);
}

FAX_TEST(hitbox_needs_damage_and_overlap) {
    const math::Rect target{10, 10, 8, 8};
    FAX_CHECK(hitbox_overlaps(Hitbox{math::Rect{12, 12, 4, 4}, 1, 0, 0}, target));
    FAX_CHECK(!hitbox_overlaps(Hitbox{math::Rect{30, 30, 4, 4}, 1, 0, 0}, target));
    FAX_CHECK(!hitbox_overlaps(Hitbox{math::Rect{12, 12, 4, 4}, 0, 0, 0}, target));
}

FAX_TEST(melee_attack_is_active_only_in_its_window) {
    MeleeAttack m;
    FAX_CHECK(!m.in_progress());
    m.start(16, 4, 10);
    int active_ticks = 0;
    int frames = 0;
    while (m.in_progress() && frames < 100) {
        if (m.active_now()) ++active_ticks;
        m.tick();
        ++frames;
    }
    FAX_CHECK(active_ticks == 6);
    FAX_CHECK(frames == 16);
    FAX_CHECK(!m.in_progress());
}

FAX_TEST(projectile_flies_until_its_time_runs_out) {
    const Tilemap map = open_map(40, 4);
    Projectile p;
    p.pos.x = math::pixels_to_coord(20);
    p.pos.y = math::pixels_to_coord(20);
    p.vx = math::pixels_to_coord(3);
    p.damage = 5;
    p.ticks_left = 4;
    p.alive = true;
    for (int i = 0; i < 3; ++i) p.update(map);
    FAX_CHECK(p.alive);
    FAX_CHECK(math::coord_to_pixels(p.pos.x) == 29);
    p.update(map);
    FAX_CHECK(!p.alive);
}

FAX_TEST(projectile_stops_at_a_wall) {
    // Solid cell at x=2 (pixels 32..47) in row 0, which the projectile's box (y 0..6) covers.
    std::vector<std::uint16_t> tiles(40 * 4, 0);
    std::vector<std::uint8_t> collision(40 * 4, 0);
    collision[2] = static_cast<std::uint8_t>(CollisionType::Solid);
    const Tilemap map(40, 4, 16, tiles, collision);

    Projectile p;
    p.pos.x = math::pixels_to_coord(10);
    p.pos.y = math::pixels_to_coord(0);
    p.vx = math::pixels_to_coord(3);
    p.damage = 5;
    p.ticks_left = 60;
    p.alive = true;
    for (int i = 0; i < 30 && p.alive; ++i) p.update(map);
    FAX_CHECK(!p.alive);
    FAX_CHECK(math::coord_to_pixels(p.pos.x) + p.shape.width <= 32);
}

FAX_TEST(projectile_hitbox_points_away_from_the_caster) {
    Projectile p;
    p.pos.x = math::pixels_to_coord(0);
    p.pos.y = math::pixels_to_coord(0);
    p.vx = math::pixels_to_coord(3);
    p.damage = 5;
    FAX_CHECK(p.hitbox().knockback_x > 0);
    p.vx = -p.vx;
    FAX_CHECK(p.hitbox().knockback_x < 0);
}
