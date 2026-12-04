#include "gfx/spritesheet.h"

#include <algorithm>

namespace fax {

namespace {

// The order in which pixels of a 4 x 4 square drop out.
constexpr int kPattern[4][4] = {{0, 8, 2, 10}, {12, 4, 14, 6}, {3, 11, 1, 9}, {15, 7, 13, 5}};

}  // namespace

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

void SpriteSheet::draw_cell_styled(Image& target, int cell, int x, int y, bool flip_x, const CellStyle& style) const {
    const math::Rect from = cell_rect(cell);
    const int mix = std::clamp(style.mix, 0, 256);
    const auto channel = [mix](int own, int tint) {
        return static_cast<std::uint8_t>((own * (256 - mix) + tint * mix) / 256);
    };
    for (int row = 0; row < from.h; ++row) {
        for (int column = 0; column < from.w; ++column) {
            const std::uint8_t index =
                image_.index_at(from.x + (flip_x ? from.w - 1 - column : column), from.y + row);
            if (index == 0 || kPattern[(y + row) & 3][(x + column) & 3] < style.hidden) continue;
            const Color own = palette_.colors[index];
            target.set(x + column, y + row,
                       Color{channel(own.r, style.tint.r), channel(own.g, style.tint.g), channel(own.b, style.tint.b), 255});
        }
    }
}

}  // namespace fax
