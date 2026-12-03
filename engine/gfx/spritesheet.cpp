#include "gfx/spritesheet.h"

namespace fax {

SpriteSheet::SpriteSheet(IndexedImage image, Palette palette, int cell_width, int cell_height)
    : image_(std::move(image)), palette_(palette), cell_width_(cell_width), cell_height_(cell_height) {
    if (cell_width_ > 0 && cell_height_ > 0) {
        columns_ = image_.width() / cell_width_;
        rows_ = image_.height() / cell_height_;
    }
}

math::Rect SpriteSheet::cell_rect(int cell) const {
    if (cell < 0 || cell >= cell_count()) return math::Rect{};
    return math::Rect{(cell % columns_) * cell_width_, (cell / columns_) * cell_height_,
                      cell_width_, cell_height_};
}

void SpriteSheet::draw_cell(Image& target, int cell, int x, int y, bool flip_x) const {
    const math::Rect from = cell_rect(cell);
    draw_indexed(target, image_, palette_, x, y, from, flip_x);
}

}  // namespace fax
