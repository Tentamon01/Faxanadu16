#pragma once

#include <cstdint>
#include <vector>

#include "gfx/image.h"
#include "gfx/tileset.h"
#include "math/rect.h"

namespace fax {

// Collision classes stored per map cell. Values are part of the content format.
enum class CollisionType : std::uint8_t {
    None = 0,
    Solid = 1,      // blocks movement from all sides
    OneWayUp = 2,   // solid only when landing from above (player logic lands in Milestone 3)
    Ladder = 3,     // climbable
    Hazard = 4,     // hurts the player on contact
};

inline constexpr int kCollisionTypeCount = 5;

// A grid of tile ids plus one collision class per cell. Cell (x, y) is stored
// at index y * width + x. The map is independent of the tileset that draws it.
class Tilemap {
public:
    Tilemap() = default;
    // Sizes must match: tiles and collision each hold width * height entries.
    Tilemap(int width, int height, int tile_size, std::vector<std::uint16_t> tiles,
            std::vector<std::uint8_t> collision);

    int width() const { return width_; }
    int height() const { return height_; }
    int tile_size() const { return tile_size_; }
    int pixel_width() const { return width_ * tile_size_; }
    int pixel_height() const { return height_ * tile_size_; }

    // Out-of-range cells are empty (tile 0, no collision).
    int tile_at(int cell_x, int cell_y) const;
    CollisionType collision_at(int cell_x, int cell_y) const;
    CollisionType collision_at_pixel(int px, int py) const;
    // Changes one cell (a secret wall crumbling). Cells outside the map are ignored.
    void set_cell(int cell_x, int cell_y, int tile, CollisionType collision);

    // True if any cell under the pixel rectangle has the given collision type.
    bool any_cell_with(const math::Rect& box, CollisionType type) const;

    // Inclusive range of cell coordinates a pixel rectangle covers. Cells may lie outside the map.
    struct CellRange {
        int first_x = 0;
        int first_y = 0;
        int last_x = -1;   // last_x < first_x means no cells
        int last_y = -1;
    };
    CellRange cells_overlapping(const math::Rect& box) const;

    // Draws the visible cells. `camera_x/y` are the top-left pixel of the view.
    // Animated tiles resolve through the tileset using `ticks`.
    void draw(Image& target, const Tileset& tileset, int camera_x, int camera_y, long long ticks) const;

private:
    int width_ = 0;
    int height_ = 0;
    int tile_size_ = 0;
    std::vector<std::uint16_t> tiles_;
    std::vector<std::uint8_t> collision_;
};

}  // namespace fax
