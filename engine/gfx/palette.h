#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

#include "gfx/image.h"
#include "math/rect.h"

namespace fax {

// Indexed-colour art: each pixel is an index into a palette of up to 16 colours.
// Index 0 is always transparent. This matches SNES 4bpp sprite and tile rules,
// so PC art stays convertible to the SNES build (see docs/ARCHITECTURE.md, section 5).
inline constexpr int kPaletteSize = 16;
inline constexpr int kMaxOpaqueColors = kPaletteSize - 1;

struct Palette {
    std::array<Color, kPaletteSize> colors{};
};

class IndexedImage {
public:
    IndexedImage() = default;
    IndexedImage(int width, int height);

    int width() const { return width_; }
    int height() const { return height_; }
    bool empty() const { return width_ <= 0 || height_ <= 0; }

    // Returns 0 (transparent) outside the image.
    std::uint8_t index_at(int x, int y) const;
    void set_index(int x, int y, std::uint8_t index);

private:
    int width_ = 0;
    int height_ = 0;
    std::vector<std::uint8_t> indices_;
};

// Converts an RGBA image to indexed form. Alpha below 128 becomes transparent (index 0).
// Every other distinct RGB value becomes one palette entry. More than 15 distinct
// opaque colours is an error, reported with the count found.
bool indexed_from_rgba(const Image& source, IndexedImage& out, Palette& palette, std::string& error);

// Draws the part of `source` inside `from` at (x, y), with palette lookup and
// transparency. Index 0 is skipped. Nearest-neighbour: no filtering, no blending.
void draw_indexed(Image& target, const IndexedImage& source, const Palette& palette,
                  int x, int y, const math::Rect& from, bool flip_x = false);

}  // namespace fax
