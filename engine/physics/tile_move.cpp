#include "physics/tile_move.h"

#include <algorithm>

namespace fax {

namespace {

// Largest movement checked in one step: one pixel.
constexpr math::Coord kMaxStep = math::kSubpixelScale;

// True if a falling box with bottom edge `previous_bottom` hits `box` from above.
bool blocks_downward(const Tilemap& map, const math::Rect& box, int previous_bottom, bool drop_through) {
    const Tilemap::CellRange range = map.cells_overlapping(box);
    for (int cy = range.first_y; cy <= range.last_y; ++cy) {
        const int cell_top = cy * map.tile_size();
        for (int cx = range.first_x; cx <= range.last_x; ++cx) {
            const CollisionType type = map.collision_at(cx, cy);
            if (type == CollisionType::Solid) return true;
            if (type == CollisionType::OneWayUp && !drop_through && previous_bottom <= cell_top) return true;
        }
    }
    return false;
}

bool blocks_solid(const Tilemap& map, const math::Rect& box) {
    return map.any_cell_with(box, CollisionType::Solid);
}

}  // namespace

math::Rect box_at(const Pos& pos, const BoxShape& shape) {
    return math::Rect{math::coord_to_pixels(pos.x) + shape.offset_x,
                      math::coord_to_pixels(pos.y) + shape.offset_y, shape.width, shape.height};
}

MoveResult move_box(const Tilemap& map, Pos& pos, const BoxShape& shape,
                    math::Coord dx, math::Coord dy, bool drop_through) {
    MoveResult result;

    while (dx != 0) {
        const math::Coord step = std::clamp(dx, -kMaxStep, kMaxStep);
        Pos next = pos;
        next.x += step;
        if (blocks_solid(map, box_at(next, shape))) {
            result.blocked_x = true;
            break;
        }
        pos = next;
        dx -= step;
    }

    while (dy != 0) {
        const math::Coord step = std::clamp(dy, -kMaxStep, kMaxStep);
        Pos next = pos;
        next.y += step;
        const math::Rect next_box = box_at(next, shape);
        if (step > 0) {
            const int previous_bottom = box_at(pos, shape).bottom();
            if (blocks_downward(map, next_box, previous_bottom, drop_through)) {
                result.blocked_y = true;
                result.landed = true;
                break;
            }
        } else if (blocks_solid(map, next_box)) {
            result.blocked_y = true;
            result.ceiling = true;
            break;
        }
        pos = next;
        dy -= step;
    }

    return result;
}

bool is_standing(const Tilemap& map, const Pos& pos, const BoxShape& shape, bool drop_through) {
    Pos below = pos;
    below.y += kMaxStep;
    return blocks_downward(map, box_at(below, shape), box_at(pos, shape).bottom(), drop_through);
}

}  // namespace fax
