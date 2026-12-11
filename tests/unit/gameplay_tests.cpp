#include <algorithm>
#include <cstdint>
#include <utility>
#include <vector>

#include "gameplay/player_controller.h"
#include "input/input_state.h"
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

CellList concat(CellList a, const CellList& b) {
    a.insert(a.end(), b.begin(), b.end());
    return a;
}

// Level used by most tests: 40 x 12 cells, solid ground in row 10 (pixels 160..175).
// Standing on it puts the sprite's top-left at y = 136 (box bottom at 160).
Tilemap ground_map(const CellList& extra = {}) {
    return make_map(40, 12, concat(row(10, 0, 39, CollisionType::Solid), extra));
}

constexpr int kStandingY = 136;

InputState input(std::uint32_t held, std::uint32_t pressed = 0) {
    return InputState{held, pressed};
}

std::uint32_t bit(Action action) {
    return action_bit(action);
}

// Places the controller on the ground at (x, standing) and runs idle ticks until it lands.
void stand_on_ground(PlayerController& c, const Tilemap& map, int x) {
    c.place(x, kStandingY - 20);
    for (int i = 0; i < 60 && !c.on_ground(); ++i) c.update(input(0), map);
}

}  // namespace

// ---- Ground and jumping ----------------------------------------------------

FAX_TEST(controller_lands_on_solid_ground) {
    const Tilemap map = ground_map();
    PlayerController c;
    c.place(32, 100);
    for (int i = 0; i < 60; ++i) c.update(input(0), map);
    FAX_CHECK(c.on_ground());
    FAX_CHECK(math::coord_to_pixels(c.position().y) == kStandingY);
    FAX_CHECK(c.state() == PlayerState::Idle);
}

FAX_TEST(controller_reports_landing_once) {
    const Tilemap map = ground_map();
    PlayerController c;
    c.place(32, 120);
    int landings = 0;
    for (int i = 0; i < 60; ++i) {
        c.update(input(0), map);
        if (c.landed_this_tick()) ++landings;
    }
    FAX_CHECK(landings == 1);
}

FAX_TEST(jump_apex_is_between_30_and_45_pixels) {
    const Tilemap map = ground_map();
    PlayerController c;
    stand_on_ground(c, map, 32);
    FAX_REQUIRE(c.on_ground());

    const math::Coord start = c.position().y;
    math::Coord highest = start;
    c.update(input(bit(Action::Jump), bit(Action::Jump)), map);  // press
    highest = std::min(highest, c.position().y);
    for (int i = 0; i < 40; ++i) {
        c.update(input(bit(Action::Jump)), map);  // hold to the top
        highest = std::min(highest, c.position().y);
    }
    const int rise = math::coord_to_pixels(start - highest);
    FAX_CHECK(rise >= 30);
    FAX_CHECK(rise <= 45);
}

FAX_TEST(releasing_jump_early_gives_a_lower_jump) {
    const Tilemap map = ground_map();

    auto apex_rise = [&](bool release_early) {
        PlayerController c;
        stand_on_ground(c, map, 32);
        const math::Coord start = c.position().y;
        math::Coord highest = start;
        c.update(input(bit(Action::Jump), bit(Action::Jump)), map);
        for (int i = 0; i < 40; ++i) {
            // Releasing after two ticks: the cut applies on the first tick without Jump held.
            const std::uint32_t held = (release_early && i >= 1) ? 0 : bit(Action::Jump);
            c.update(input(held), map);
            highest = std::min(highest, c.position().y);
        }
        return math::coord_to_pixels(start - highest);
    };

    const int full = apex_rise(false);
    const int cut = apex_rise(true);
    FAX_CHECK(cut < full);
    FAX_CHECK(cut >= 1);
}

FAX_TEST(jump_is_not_possible_in_mid_air_without_coyote_time) {
    const Tilemap map = make_map(40, 12, {});  // no ground at all
    PlayerController c;
    c.place(32, 40);
    for (int i = 0; i < 30; ++i) c.update(input(0), map);  // fall for a while
    FAX_REQUIRE(!c.on_ground());
    c.update(input(bit(Action::Jump), bit(Action::Jump)), map);
    FAX_CHECK(c.vy() > 0);  // still falling
}

FAX_TEST(coyote_time_allows_a_jump_just_after_leaving_a_ledge) {
    // Ground only on the left part of the map: cells 0..5 (pixels 0..95).
    const Tilemap map = make_map(40, 12, row(10, 0, 5, CollisionType::Solid));
    PlayerController c;
    c.place(60, kStandingY);
    for (int i = 0; i < 10 && !c.on_ground(); ++i) c.update(input(0), map);
    FAX_REQUIRE(c.on_ground());

    // Walk right until the box leaves the ledge.
    for (int i = 0; i < 200 && c.on_ground(); ++i) c.update(input(bit(Action::Right)), map);
    FAX_REQUIRE(!c.on_ground());

    c.update(input(bit(Action::Jump), bit(Action::Jump)), map);
    FAX_CHECK(c.vy() < 0);
    FAX_CHECK(c.state() == PlayerState::Jump);
}

FAX_TEST(coyote_time_expires) {
    const Tilemap map = make_map(40, 12, row(10, 0, 5, CollisionType::Solid));
    PlayerController c;
    c.place(60, kStandingY);
    for (int i = 0; i < 10 && !c.on_ground(); ++i) c.update(input(0), map);
    for (int i = 0; i < 200 && c.on_ground(); ++i) c.update(input(bit(Action::Right)), map);
    FAX_REQUIRE(!c.on_ground());

    // Wait out the coyote window (6 ticks), then press Jump.
    for (int i = 0; i < 10; ++i) c.update(input(bit(Action::Right)), map);
    c.update(input(bit(Action::Jump), bit(Action::Jump)), map);
    FAX_CHECK(c.vy() > 0);
}

FAX_TEST(jump_buffer_jumps_on_landing) {
    const Tilemap map = ground_map();
    PlayerController c;
    c.place(32, 128);  // lands after about 3 ticks
    c.update(input(bit(Action::Jump), bit(Action::Jump)), map);  // press just before landing
    bool jumped = false;
    for (int i = 0; i < 10; ++i) {
        c.update(input(0), map);
        if (c.vy() < 0) jumped = true;
    }
    FAX_CHECK(jumped);
}

FAX_TEST(gravity_is_capped_at_max_fall_speed) {
    const Tilemap map = make_map(40, 12, {});
    PlayerController c;
    c.place(32, 0);
    for (int i = 0; i < 40; ++i) c.update(input(0), map);
    FAX_CHECK(c.vy() == c.tuning().max_fall_speed);
}

FAX_TEST(horizontal_speed_is_capped_at_run_speed) {
    const Tilemap map = ground_map();
    PlayerController c;
    stand_on_ground(c, map, 32);
    for (int i = 0; i < 30; ++i) c.update(input(bit(Action::Right)), map);
    FAX_CHECK(c.vx() == c.tuning().run_speed);
    FAX_CHECK(c.facing_left() == false);
}

FAX_TEST(walking_into_a_wall_stops_the_player) {
    const Tilemap map = ground_map(row(9, 10, 10, CollisionType::Solid));  // wall at x=160..175
    PlayerController c;
    stand_on_ground(c, map, 100);
    for (int i = 0; i < 60; ++i) c.update(input(bit(Action::Right)), map);
    // Box right edge (pos + 18) must not pass the wall at x=160.
    FAX_CHECK(math::coord_to_pixels(c.position().x) + 18 <= 160);
    FAX_CHECK(c.vx() == 0);
}

// ---- Ledges and one-way platforms -----------------------------------------

FAX_TEST(one_way_platform_can_be_landed_on_and_stood_on) {
    // One-way platform at row 7 (pixels 112..127), cells 4..9. Box bottom 112 -> y = 88.
    const Tilemap map = ground_map(row(7, 4, 9, CollisionType::OneWayUp));
    PlayerController c;
    c.place(64, 80);
    for (int i = 0; i < 60; ++i) c.update(input(0), map);
    FAX_CHECK(c.on_ground());
    FAX_CHECK(math::coord_to_pixels(c.position().y) == 88);
}

FAX_TEST(down_and_jump_drops_through_a_one_way_platform) {
    const Tilemap map = ground_map(row(7, 4, 9, CollisionType::OneWayUp));
    PlayerController c;
    c.place(64, 80);
    for (int i = 0; i < 60; ++i) c.update(input(0), map);
    FAX_REQUIRE(math::coord_to_pixels(c.position().y) == 88);

    c.update(input(bit(Action::Down) | bit(Action::Jump), bit(Action::Jump)), map);
    for (int i = 0; i < 60; ++i) c.update(input(0), map);
    FAX_CHECK(math::coord_to_pixels(c.position().y) == kStandingY);  // came down on the ground
    FAX_CHECK(c.on_ground());
}

FAX_TEST(walking_off_a_ledge_starts_a_fall) {
    const Tilemap map = make_map(40, 12, row(10, 0, 5, CollisionType::Solid));
    PlayerController c;
    c.place(60, kStandingY);
    for (int i = 0; i < 10 && !c.on_ground(); ++i) c.update(input(0), map);
    for (int i = 0; i < 200 && c.on_ground(); ++i) c.update(input(bit(Action::Right)), map);
    for (int i = 0; i < 5; ++i) c.update(input(0), map);
    FAX_CHECK(!c.on_ground());
    FAX_CHECK(c.vy() > 0);
    FAX_CHECK(c.state() == PlayerState::Fall);
}

// ---- Ladders ---------------------------------------------------------------

namespace {

// Ladder in column 5 (pixels 80..95), rows 4..9, next to open air.
CellList ladder_cells() {
    CellList cells;
    for (int y = 4; y <= 9; ++y) cells.push_back({{5, y}, CollisionType::Ladder});
    return cells;
}

}  // namespace

FAX_TEST(up_on_a_ladder_starts_climbing) {
    const Tilemap map = ground_map(ladder_cells());
    PlayerController c;
    c.place(76, 100);  // box x 82..94 overlaps the ladder column
    c.update(input(bit(Action::Up), bit(Action::Up)), map);
    FAX_CHECK(c.climbing());
    FAX_CHECK(c.state() == PlayerState::Climb);
}

FAX_TEST(up_away_from_a_ladder_does_not_climb) {
    const Tilemap map = ground_map(ladder_cells());
    PlayerController c;
    c.place(20, 100);
    c.update(input(bit(Action::Up), bit(Action::Up)), map);
    FAX_CHECK(!c.climbing());
}

FAX_TEST(climbing_moves_up_and_down_without_gravity) {
    const Tilemap map = ground_map(ladder_cells());
    PlayerController c;
    c.place(76, 100);
    c.update(input(bit(Action::Up), bit(Action::Up)), map);
    const math::Coord start = c.position().y;
    for (int i = 0; i < 10; ++i) c.update(input(bit(Action::Up)), map);
    FAX_CHECK(c.climbing());
    FAX_CHECK(c.position().y < start);

    const math::Coord top = c.position().y;
    for (int i = 0; i < 5; ++i) c.update(input(bit(Action::Down)), map);
    FAX_CHECK(c.climbing());
    FAX_CHECK(c.position().y > top);
}

FAX_TEST(ladder_entry_snaps_to_the_column_centre) {
    const Tilemap map = ground_map(ladder_cells());
    PlayerController c;
    c.place(78, 100);  // box x 84..96: centre 90 is in column 5, but off-centre
    c.update(input(bit(Action::Up), bit(Action::Up)), map);
    FAX_REQUIRE(c.climbing());
    // Column centre is x=88; box width 12 centred there gives box x 82, so pos.x = 76.
    FAX_CHECK(math::coord_to_pixels(c.position().x) == 76);
}

// Walking into a ladder with Up held: the hero takes hold once, when the middle is over it, and climbs.
FAX_TEST(walking_into_a_ladder_with_up_held_takes_hold_once_from_either_side) {
    const Tilemap map = ground_map(ladder_cells());
    for (const Action way : {Action::Right, Action::Left}) {
        PlayerController c;
        c.place(way == Action::Right ? 50 : 106, 124);
        for (int i = 0; i < 30; ++i) c.update(input(0), map);
        FAX_REQUIRE(c.on_ground());
        int grabs = 0;
        for (int i = 0; i < 60; ++i) {
            const bool before = c.climbing();
            c.update(input(bit(Action::Up) | bit(way)), map);
            if (!before && c.climbing()) ++grabs;
            if (grabs > 0 && !c.climbing()) break;  // over the top
        }
        FAX_CHECK(grabs == 1);
        FAX_CHECK(c.box().bottom() < 120);  // well on the way up
    }
}

FAX_TEST(the_hero_walks_for_a_while_before_running_and_turning_starts_again) {
    const Tilemap map = ground_map({});
    PlayerTuning tuning;
    tuning.run_delay_ticks = 20;
    PlayerController c(tuning);
    c.place(40, 124);
    for (int i = 0; i < 30; ++i) c.update(input(0), map);
    for (int i = 0; i < 18; ++i) c.update(input(bit(Action::Right)), map);
    FAX_CHECK(c.vx() == tuning.walk_speed);
    for (int i = 0; i < 10; ++i) c.update(input(bit(Action::Right)), map);
    FAX_CHECK(c.vx() == tuning.run_speed);
    for (int i = 0; i < 8; ++i) c.update(input(bit(Action::Left)), map);
    FAX_CHECK(c.vx() == -tuning.walk_speed);
}

FAX_TEST(a_jump_cannot_be_steered) {
    const Tilemap map = ground_map({});
    PlayerController c;
    c.place(60, 124);
    for (int i = 0; i < 30; ++i) c.update(input(0), map);
    c.update(input(bit(Action::Right) | bit(Action::Jump), bit(Action::Jump)), map);
    const math::Coord committed = c.vx();
    FAX_CHECK(committed > 0);
    for (int i = 0; i < 8; ++i) c.update(input(bit(Action::Left) | bit(Action::Jump)), map);
    FAX_CHECK(c.vx() == committed && !c.facing_left() && !c.on_ground());
}

FAX_TEST(jump_leaves_the_ladder) {
    const Tilemap map = ground_map(ladder_cells());
    PlayerController c;
    c.place(76, 100);
    c.update(input(bit(Action::Up), bit(Action::Up)), map);
    FAX_REQUIRE(c.climbing());
    c.update(input(bit(Action::Up) | bit(Action::Jump), bit(Action::Jump)), map);
    FAX_CHECK(!c.climbing());
    FAX_CHECK(c.vy() < 0);
}

FAX_TEST(leaving_the_ladder_area_ends_climbing) {
    const Tilemap map = ground_map(ladder_cells());
    PlayerController c;
    c.place(76, 100);
    c.update(input(bit(Action::Up), bit(Action::Up)), map);
    FAX_REQUIRE(c.climbing());
    // Climb up past the top of the ladder (row 4 starts at y=64).
    for (int i = 0; i < 200 && c.climbing(); ++i) c.update(input(bit(Action::Up)), map);
    FAX_CHECK(!c.climbing());
}

// ---- Hazards ---------------------------------------------------------------

FAX_TEST(hazard_contact_is_reported_when_overlapping_a_hazard) {
    const Tilemap map = ground_map({{{3, 9}, CollisionType::Hazard}});
    PlayerController c;
    c.place(48, 128);  // box 54..66 x 132..152 overlaps cell (3, 9) at pixels 48..63 x 144..159
    c.update(input(0), map);
    FAX_CHECK(c.hazard_contact());
}

FAX_TEST(no_hazard_contact_away_from_hazard_cells) {
    const Tilemap map = ground_map({{{3, 9}, CollisionType::Hazard}});
    PlayerController c;
    c.place(100, 128);
    c.update(input(0), map);
    FAX_CHECK(!c.hazard_contact());
}

// ---- Tuning and placement --------------------------------------------------

FAX_TEST(default_tuning_matches_documented_values) {
    const PlayerTuning t;
    FAX_CHECK(t.jump_speed == 112);
    FAX_CHECK(t.gravity == 10);
    FAX_CHECK(t.box.width == 12);
    FAX_CHECK(t.box.height == 20);
}

FAX_TEST(place_clears_velocity_and_state) {
    const Tilemap map = ground_map();
    PlayerController c;
    stand_on_ground(c, map, 32);
    c.update(input(bit(Action::Jump), bit(Action::Jump)), map);
    FAX_REQUIRE(c.vy() < 0);
    c.place(32, 0);
    FAX_CHECK(c.vx() == 0);
    FAX_CHECK(c.vy() == 0);
    FAX_CHECK(!c.on_ground());
    FAX_CHECK(c.state() == PlayerState::Fall);
}

FAX_TEST(a_quick_turn_keeps_the_run_but_a_slow_one_restarts_the_walk) {
    const Tilemap map = ground_map();
    PlayerTuning tuning;
    tuning.run_delay_ticks = 20;
    tuning.turn_grace_ticks = 6;
    PlayerController c(tuning);
    stand_on_ground(c, map, 400);
    for (int i = 0; i < 60; ++i) c.update(input(bit(Action::Right)), map);
    FAX_CHECK(c.vx() == tuning.run_speed);
    // Left at once: the run speed is kept, in the other direction.
    for (int i = 0; i < 20; ++i) c.update(input(bit(Action::Left)), map);
    FAX_CHECK(c.vx() == -tuning.run_speed);
    // A brief let-go (under 0.1 s), then right again: still running.
    for (int i = 0; i < 4; ++i) c.update(input(0), map);
    for (int i = 0; i < 20; ++i) c.update(input(bit(Action::Right)), map);
    FAX_CHECK(c.vx() == tuning.run_speed);
    // Let go for longer, then press again: a walk first.
    for (int i = 0; i < 12; ++i) c.update(input(0), map);
    for (int i = 0; i < 10; ++i) c.update(input(bit(Action::Left)), map);
    FAX_CHECK(c.vx() == -tuning.walk_speed);
}

FAX_TEST(a_jump_hangs_at_its_peak_for_the_set_time_and_then_falls) {
    const Tilemap map = ground_map();
    PlayerTuning tuning;
    tuning.hang_ticks = 12;
    PlayerController c(tuning);
    stand_on_ground(c, map, 64);
    c.update(input(bit(Action::Jump), bit(Action::Jump)), map);
    int top = c.position().y, still = 0;
    for (int i = 0; i < 120 && !c.on_ground(); ++i) {
        c.update(input(bit(Action::Jump)), map);
        top = std::min(top, static_cast<int>(c.position().y));
        if (c.vy() == 0 && !c.on_ground()) ++still;
    }
    FAX_CHECK(still == 12);
    // Without the hang the same jump rises to the same peak.
    PlayerController plain;
    stand_on_ground(plain, map, 64);
    plain.update(input(bit(Action::Jump), bit(Action::Jump)), map);
    int plain_top = plain.position().y;
    for (int i = 0; i < 120 && !plain.on_ground(); ++i) {
        plain.update(input(bit(Action::Jump)), map);
        plain_top = std::min(plain_top, static_cast<int>(plain.position().y));
    }
    FAX_CHECK(top == plain_top);
}
