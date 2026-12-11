#include "world/tilemap.h"

#include <algorithm>

namespace fax {

namespace {
// Floor division: -1 / 16 is -1, not 0.
int floor_div(int value, int divisor) {
    return value >= 0 ? value / divisor : -((-value + divisor - 1) / divisor);
}
}  // namespace

Tilemap::Tilemap(int width, int height, int tile_size, std::vector<std::uint16_t> tiles,
                 std::vector<std::uint8_t> collision)
    : width_(width), height_(height), tile_size_(tile_size),
      tiles_(std::move(tiles)), collision_(std::move(collision)) {}

int Tilemap::tile_at(int cell_x, int cell_y) const {
    if (cell_x < 0 || cell_y < 0 || cell_x >= width_ || cell_y >= height_) return 0;
    return tiles_[static_cast<std::size_t>(cell_y) * width_ + cell_x];
}

CollisionType Tilemap::collision_at(int cell_x, int cell_y) const {
    if (cell_x < 0 || cell_y < 0 || cell_x >= width_ || cell_y >= height_) return CollisionType::None;
    return static_cast<CollisionType>(collision_[static_cast<std::size_t>(cell_y) * width_ + cell_x]);
}

void Tilemap::set_cell(int cell_x, int cell_y, int tile, CollisionType collision) {
    if (cell_x < 0 || cell_y < 0 || cell_x >= width_ || cell_y >= height_) return;
    const std::size_t at = static_cast<std::size_t>(cell_y) * width_ + cell_x;
    tiles_[at] = static_cast<std::uint16_t>(tile);
    collision_[at] = static_cast<std::uint8_t>(collision);
}

CollisionType Tilemap::collision_at_pixel(int px, int py) const {
    if (tile_size_ <= 0) return CollisionType::None;
    return collision_at(floor_div(px, tile_size_), floor_div(py, tile_size_));
}

Tilemap::CellRange Tilemap::cells_overlapping(const math::Rect& box) const {
    CellRange range;
    if (box.empty() || tile_size_ <= 0) return range;
    range.first_x = floor_div(box.x, tile_size_);
    range.first_y = floor_div(box.y, tile_size_);
    range.last_x = floor_div(box.right() - 1, tile_size_);
    range.last_y = floor_div(box.bottom() - 1, tile_size_);
    return range;
}

bool Tilemap::any_cell_with(const math::Rect& box, CollisionType type) const {
    const CellRange range = cells_overlapping(box);
    for (int cy = range.first_y; cy <= range.last_y; ++cy) {
        for (int cx = range.first_x; cx <= range.last_x; ++cx) {
            if (collision_at(cx, cy) == type) return true;
        }
    }
    return false;
}

void Tilemap::draw(Image& target, const Tileset& tileset, int camera_x, int camera_y, long long ticks) const {
    if (tile_size_ <= 0 || tileset.tile_size() != tile_size_) return;

    const int first_x = std::max(0, camera_x / tile_size_);
    const int first_y = std::max(0, camera_y / tile_size_);
    const int last_x = std::min(width_ - 1, (camera_x + target.width() - 1) / tile_size_);
    const int last_y = std::min(height_ - 1, (camera_y + target.height() - 1) / tile_size_);

    for (int cy = first_y; cy <= last_y; ++cy) {
        for (int cx = first_x; cx <= last_x; ++cx) {
            const int tile = tileset.resolve(tile_at(cx, cy), ticks);
            tileset.draw_tile(target, tile, cx * tile_size_ - camera_x, cy * tile_size_ - camera_y);
        }
    }
}

}  // namespace fax
