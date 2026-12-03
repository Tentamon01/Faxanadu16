#pragma once

#include <vector>

#include "gfx/palette.h"

namespace fax {

// A tile whose appearance cycles through a list of tile ids over time.
// Frame changes are driven by the logic tick counter, so animation is deterministic.
struct TileAnimation {
    int tile = 0;                 // the tile id used in maps
    std::vector<int> frames;      // tile ids shown in order, then repeated
    int ticks_per_frame = 1;      // logic updates each frame stays on screen
};

// Square tiles cut from one indexed image, numbered left to right, top to bottom.
// Tile 0 is reserved as "empty" and is never drawn.
class Tileset {
public:
    Tileset() = default;
    Tileset(IndexedImage image, Palette palette, int tile_size);

    int tile_size() const { return tile_size_; }
    int columns() const { return columns_; }
    int tile_count() const { return columns_ * rows_; }

    // Adds an animation. The loader checks ids and timing before calling this.
    void add_animation(TileAnimation animation);

    // The tile id to show for `tile` at logic tick `ticks`. Non-animated tiles return themselves.
    int resolve(int tile, long long ticks) const;

    // Draws tile `tile` (after animation resolve is the caller's job) at (x, y). Tile 0 draws nothing.
    void draw_tile(Image& target, int tile, int x, int y) const;

private:
    IndexedImage image_;
    Palette palette_;
    int tile_size_ = 0;
    int columns_ = 0;
    int rows_ = 0;
    std::vector<TileAnimation> animations_;
};

}  // namespace fax
