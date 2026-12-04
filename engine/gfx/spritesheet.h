#pragma once

#include "gfx/palette.h"
#include "math/rect.h"

namespace fax {

// How a cell is drawn: every opaque pixel mixed towards `tint` by mix / 256, and `hidden` of every 16 pixels
// left out in a regular pattern (0 draws them all, 16 none), for dissolving.
struct CellStyle {
    Color tint{255, 255, 255, 255};
    int mix = 0;
    int hidden = 0;
};

// A grid of equally sized sprite cells in one indexed image.
// Cells are numbered left to right, top to bottom, starting at 0.
class SpriteSheet {
public:
    SpriteSheet() = default;
    // Requires cell sizes > 0 and an image whose size is a whole number of cells.
    SpriteSheet(IndexedImage image, Palette palette, int cell_width, int cell_height);

    int cell_width() const { return cell_width_; }
    int cell_height() const { return cell_height_; }
    int columns() const { return columns_; }
    int rows() const { return rows_; }
    int cell_count() const { return columns_ * rows_; }

    // Empty rectangle if `cell` is out of range.
    math::Rect cell_rect(int cell) const;

    // Draws `cell` with its top-left at (x, y). Invalid cells draw nothing.
    void draw_cell(Image& target, int cell, int x, int y, bool flip_x = false) const;
    void draw_cell_styled(Image& target, int cell, int x, int y, bool flip_x, const CellStyle& style) const;

private:
    IndexedImage image_;
    Palette palette_;
    int cell_width_ = 0;
    int cell_height_ = 0;
    int columns_ = 0;
    int rows_ = 0;
};

}  // namespace fax
