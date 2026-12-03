#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

namespace fax {

struct Color {
    std::uint8_t r = 0;
    std::uint8_t g = 0;
    std::uint8_t b = 0;
    std::uint8_t a = 255;

    friend constexpr bool operator==(const Color&, const Color&) = default;
};

// CPU-side RGBA8 pixel buffer. Used both as the internal framebuffer (the
// logical game resolution) and as decoded image data.
// Pixels are stored top-left origin, row-major, 4 bytes per pixel (R, G, B, A).
class Image {
public:
    Image() = default;
    Image(int width, int height);

    int width() const { return width_; }
    int height() const { return height_; }
    bool empty() const { return width_ <= 0 || height_ <= 0; }

    // Out-of-range coordinates are ignored on write and return transparent black on read.
    void set(int x, int y, Color color);
    Color get(int x, int y) const;

    void fill(Color color);

    const std::uint8_t* data() const { return pixels_.data(); }
    std::uint8_t* data() { return pixels_.data(); }
    std::size_t byte_size() const { return pixels_.size(); }
    int stride_bytes() const { return width_ * 4; }

private:
    int width_ = 0;
    int height_ = 0;
    std::vector<std::uint8_t> pixels_;
};

}  // namespace fax
