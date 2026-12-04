#include "gfx/draw.h"

namespace fax::draw {

void fill_rect(Image& target, const math::Rect& rect, Color color) {
    const math::Rect clipped = rect.intersection(math::Rect{0, 0, target.width(), target.height()});
    for (int y = clipped.y; y < clipped.bottom(); ++y) {
        for (int x = clipped.x; x < clipped.right(); ++x) {
            target.set(x, y, color);
        }
    }
}

void blit(Image& target, const Image& source, int x, int y) {
    const math::Rect area = math::Rect{x, y, source.width(), source.height()}
                                .intersection(math::Rect{0, 0, target.width(), target.height()});
    for (int ty = area.y; ty < area.bottom(); ++ty) {
        for (int tx = area.x; tx < area.right(); ++tx) {
            target.set(tx, ty, source.get(tx - x, ty - y));
        }
    }
}

void blit_region(Image& target, const Image& source, const math::Rect& from, int x, int y, int scale, bool flip_x) {
    if (scale < 1) return;
    for (int row = 0; row < from.h; ++row) {
        for (int column = 0; column < from.w; ++column) {
            const Color pixel = source.get(from.x + (flip_x ? from.w - 1 - column : column), from.y + row);
            if (pixel.a < 128) continue;
            fill_rect(target, math::Rect{x + column * scale, y + row * scale, scale, scale}, pixel);
        }
    }
}

void checkerboard(Image& target, int cell_size, Color first, Color second) {
    if (cell_size <= 0) return;
    for (int y = 0; y < target.height(); ++y) {
        for (int x = 0; x < target.width(); ++x) {
            const bool odd = ((x / cell_size) + (y / cell_size)) % 2 != 0;
            target.set(x, y, odd ? second : first);
        }
    }
}

void outline(Image& target, Color color) {
    const int w = target.width();
    const int h = target.height();
    for (int x = 0; x < w; ++x) {
        target.set(x, 0, color);
        target.set(x, h - 1, color);
    }
    for (int y = 0; y < h; ++y) {
        target.set(0, y, color);
        target.set(w - 1, y, color);
    }
}

}  // namespace fax::draw
