#include <cstdint>
#include <vector>

#include "math/fixed.h"
#include "physics/tile_move.h"
#include "test_framework.h"
#include "world/tilemap.h"

using namespace fax;

namespace {

constexpr int kTile = 16;

// Map of `width` x `height` cells, all empty except the cells set by the caller.
Tilemap make_map(int width, int height, const std::vector<std::pair<std::pair<int, int>, CollisionType>>& cells) {
    std::vector<std::uint16_t> tiles(static_cast<std::size_t>(width) * height, 0);
    std::vector<std::uint8_t> collision(static_cast<std::size_t>(width) * height, 0);
    for (const auto& [cell, type] : cells) {
        collision[static_cast<std::size_t>(cell.second) * width + cell.first] = static_cast<std::uint8_t>(type);
    }
    return Tilemap(width, height, kTile, std::move(tiles), std::move(collision));
}

// Fill a whole row of cells with one collision type.
std::vector<std::pair<std::pair<int, int>, CollisionType>> row(int y, int first_x, int last_x, CollisionType type) {
    std::vector<std::pair<std::pair<int, int>, CollisionType>> cells;
    for (int x = first_x; x <= last_x; ++x) cells.push_back({{x, y}, type});
    return cells;
}

// Box: 8 px wide, 8 px tall, anchored at the sprite's top-left corner.
const BoxShape kBox{0, 0, 8, 8};

Pos at_px(int x, int y) {
    Pos p;
    p.x = math::pixels_to_coord(x);
    p.y = math::pixels_to_coord(y);
    return p;
}

}  // namespace

FAX_TEST(box_at_applies_offset_and_position) {
    const BoxShape shape{6, 4, 12, 20};
    const math::Rect r = box_at(at_px(10, 20), shape);
    FAX_CHECK((r == math::Rect{16, 24, 12, 20}));
}

FAX_TEST(solid_wall_stops_horizontal_movement) {
    // Solid column at cell x=3 (pixels 48..63), rows 0..3.
    Tilemap map = make_map(8, 4, row(0, 3, 3, CollisionType::Solid));
    Pos p = at_px(0, 0);
    const MoveResult r = move_box(map, p, kBox, math::pixels_to_coord(100), 0, false);
    FAX_CHECK(r.blocked_x);
    FAX_CHECK(!r.blocked_y);
    FAX_CHECK(math::coord_to_pixels(p.x) == 40);  // box right edge touches the wall at x=48
}

FAX_TEST(solid_wall_stops_horizontal_movement_to_the_left) {
    Tilemap map = make_map(8, 4, row(0, 1, 1, CollisionType::Solid));  // wall at pixels 16..31
    Pos p = at_px(40, 0);
    const MoveResult r = move_box(map, p, kBox, -math::pixels_to_coord(100), 0, false);
    FAX_CHECK(r.blocked_x);
    FAX_CHECK(math::coord_to_pixels(p.x) == 32);
}

FAX_TEST(falling_box_lands_on_solid_floor) {
    // Solid floor at cell row 3 (pixels 48..63).
    Tilemap map = make_map(8, 6, row(3, 0, 7, CollisionType::Solid));
    Pos p = at_px(20, 0);
    const MoveResult r = move_box(map, p, kBox, 0, math::pixels_to_coord(100), false);
    FAX_CHECK(r.blocked_y);
    FAX_CHECK(r.landed);
    FAX_CHECK(math::coord_to_pixels(p.y) == 40);  // box bottom sits on y=48
    FAX_CHECK(is_standing(map, p, kBox, false));
}

FAX_TEST(rising_box_hits_solid_ceiling) {
    Tilemap map = make_map(8, 6, row(0, 0, 7, CollisionType::Solid));  // ceiling pixels 0..15
    Pos p = at_px(20, 40);
    const MoveResult r = move_box(map, p, kBox, 0, -math::pixels_to_coord(100), false);
    FAX_CHECK(r.blocked_y);
    FAX_CHECK(r.ceiling);
    FAX_CHECK(!r.landed);
    FAX_CHECK(math::coord_to_pixels(p.y) == 16);
}

FAX_TEST(one_way_platform_catches_a_falling_box_from_above) {
    Tilemap map = make_map(8, 6, row(3, 0, 7, CollisionType::OneWayUp));
    Pos p = at_px(20, 0);
    const MoveResult r = move_box(map, p, kBox, 0, math::pixels_to_coord(100), false);
    FAX_CHECK(r.landed);
    FAX_CHECK(math::coord_to_pixels(p.y) == 40);
}

FAX_TEST(one_way_platform_does_not_block_a_rising_box) {
    // One-way platform at row 2 (pixels 32..47). Box starts below it and rises through it.
    Tilemap map = make_map(8, 6, row(2, 0, 7, CollisionType::OneWayUp));
    Pos p = at_px(20, 50);
    const MoveResult r = move_box(map, p, kBox, 0, -math::pixels_to_coord(30), false);
    FAX_CHECK(!r.blocked_y);
    FAX_CHECK(math::coord_to_pixels(p.y) == 20);
}

FAX_TEST(one_way_platform_is_not_standable_with_drop_through) {
    Tilemap map = make_map(8, 6, row(3, 0, 7, CollisionType::OneWayUp));
    Pos p = at_px(20, 40);
    FAX_CHECK(is_standing(map, p, kBox, false));
    FAX_CHECK(!is_standing(map, p, kBox, true));
}

FAX_TEST(drop_through_lets_a_box_fall_through_a_one_way_platform) {
    Tilemap map = make_map(8, 6, row(3, 0, 7, CollisionType::OneWayUp));
    Pos p = at_px(20, 40);
    const MoveResult r = move_box(map, p, kBox, 0, math::pixels_to_coord(20), true);
    FAX_CHECK(!r.blocked_y);
    FAX_CHECK(math::coord_to_pixels(p.y) == 60);
}

FAX_TEST(one_way_platform_only_catches_from_above_its_top_edge) {
    // A box whose bottom is already below the platform's top edge is not caught.
    Tilemap map = make_map(8, 6, row(2, 0, 7, CollisionType::OneWayUp));  // top edge y=32
    Pos p = at_px(20, 30);  // bottom edge at y=38, already below 32
    const MoveResult r = move_box(map, p, kBox, 0, math::pixels_to_coord(4), false);
    FAX_CHECK(!r.blocked_y);
    FAX_CHECK(math::coord_to_pixels(p.y) == 34);
}

FAX_TEST(movement_is_checked_one_pixel_at_a_time) {
    // A large single move into a wall must not pass through it.
    Tilemap map = make_map(8, 4, row(0, 2, 2, CollisionType::Solid));  // wall pixels 32..47
    Pos p = at_px(0, 0);
    const MoveResult r = move_box(map, p, kBox, math::pixels_to_coord(60), 0, false);
    FAX_CHECK(r.blocked_x);
    FAX_CHECK(math::coord_to_pixels(p.x) == 24);
}

FAX_TEST(is_standing_is_false_in_open_air) {
    Tilemap map = make_map(8, 6, {});
    FAX_CHECK(!is_standing(map, at_px(20, 40), kBox, false));
}
