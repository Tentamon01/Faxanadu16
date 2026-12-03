#pragma once

#include "math/fixed.h"
#include "math/rect.h"
#include "world/tilemap.h"

namespace fax {

// Position of a sprite's top-left corner, in 1/16 pixel units.
struct Pos {
    math::Coord x = 0;
    math::Coord y = 0;
};

// The collision box, relative to the sprite's top-left corner, in whole pixels.
struct BoxShape {
    int offset_x = 0;
    int offset_y = 0;
    int width = 1;
    int height = 1;
};

// Pixel rectangle of the collision box for a position.
math::Rect box_at(const Pos& pos, const BoxShape& shape);

struct MoveResult {
    bool blocked_x = false;  // a wall stopped horizontal movement
    bool blocked_y = false;  // a floor or ceiling stopped vertical movement
    bool landed = false;     // blocked while falling (a floor)
    bool ceiling = false;    // blocked while rising (a ceiling)
};

// Moves the box by (dx, dy), in 1/16 pixel units, one axis at a time (X then Y).
//
// Movement is checked one pixel at a time, so a box cannot pass through a
// one-pixel-thick wall at high speed. Solid cells block on all sides.
// One-way cells (CollisionType::OneWayUp) block only a box that is falling and
// whose bottom edge was at or above the cell's top edge. With `drop_through`
// set, one-way cells never block.
MoveResult move_box(const Tilemap& map, Pos& pos, const BoxShape& shape,
                    math::Coord dx, math::Coord dy, bool drop_through);

// True if the box rests on ground: a solid cell or a one-way cell (unless drop_through)
// directly below its bottom edge.
bool is_standing(const Tilemap& map, const Pos& pos, const BoxShape& shape, bool drop_through);

}  // namespace fax
