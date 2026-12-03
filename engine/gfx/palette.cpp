#include "gfx/palette.h"

#include <format>
#include <map>

namespace fax {

IndexedImage::IndexedImage(int width, int height)
    : width_(width > 0 ? width : 0),
      height_(height > 0 ? height : 0),
      indices_(static_cast<std::size_t>(width_) * static_cast<std::size_t>(height_), 0) {}

std::uint8_t IndexedImage::index_at(int x, int y) const {
    if (x < 0 || y < 0 || x >= width_ || y >= height_) return 0;
    return indices_[static_cast<std::size_t>(y) * width_ + x];
}

void IndexedImage::set_index(int x, int y, std::uint8_t index) {
    if (x < 0 || y < 0 || x >= width_ || y >= height_) return;
    indices_[static_cast<std::size_t>(y) * width_ + x] = index;
}

bool indexed_from_rgba(const Image& source, IndexedImage& out, Palette& palette, std::string& error) {
    if (source.empty()) {
        error = "image is empty";
        return false;
    }

    IndexedImage result(source.width(), source.height());
    Palette new_palette{};
    std::map<std::uint32_t, std::uint8_t> entries;  // packed RGB -> palette index

    for (int y = 0; y < source.height(); ++y) {
        for (int x = 0; x < source.width(); ++x) {
            const Color c = source.get(x, y);
            if (c.a < 128) continue;  // transparent: index 0

            const std::uint32_t key = (static_cast<std::uint32_t>(c.r) << 16) |
                                      (static_cast<std::uint32_t>(c.g) << 8) | c.b;
            auto found = entries.find(key);
            if (found == entries.end()) {
                if (static_cast<int>(entries.size()) >= kMaxOpaqueColors) {
                    error = std::format("more than {} opaque colours (found at least {})",
                                        kMaxOpaqueColors, entries.size() + 1);
                    return false;
                }
                const auto index = static_cast<std::uint8_t>(entries.size() + 1);
                found = entries.emplace(key, index).first;
                new_palette.colors[index] = Color{c.r, c.g, c.b, 255};
            }
            result.set_index(x, y, found->second);
        }
    }

    out = std::move(result);
    palette = new_palette;
    return true;
}

void draw_indexed(Image& target, const IndexedImage& source, const Palette& palette,
                  int x, int y, const math::Rect& from, bool flip_x) {
    if (from.empty()) return;
    for (int dy = 0; dy < from.h; ++dy) {
        const int ty = y + dy;
        if (ty < 0 || ty >= target.height()) continue;
        for (int dx = 0; dx < from.w; ++dx) {
            const int tx = x + dx;
            if (tx < 0 || tx >= target.width()) continue;
            const int sx = flip_x ? from.x + from.w - 1 - dx : from.x + dx;
            const std::uint8_t index = source.index_at(sx, from.y + dy);
            if (index != 0) target.set(tx, ty, palette.colors[index]);
        }
    }
}

}  // namespace fax
