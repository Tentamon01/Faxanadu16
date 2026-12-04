#include "world/background.h"

#include <algorithm>
#include <cstddef>
#include <cstring>

namespace fax {

namespace {

// Floor modulo: result is always in [0, m).
int wrap(long long value, int m) {
    const long long r = value % m;
    return static_cast<int>(r < 0 ? r + m : r);
}

}  // namespace

void draw_background(Image& target, const BackgroundLayer& layer, int camera_x, int camera_y, long long ticks) {
    if (layer.image.empty() || layer.parallax_den < 1 || layer.parallax_num < 0 || layer.parallax_y_den < 1) return;

    const long long offset =
        static_cast<long long>(camera_x) * layer.parallax_num / layer.parallax_den + ticks * layer.drift / 64;
    const long long rise = static_cast<long long>(camera_y) * layer.parallax_y_num / layer.parallax_y_den;
    const int image_w = layer.image.width();
    const int image_h = layer.image.height();
    const int width = target.width();

    for (int screen_y = 0; screen_y < target.height(); ++screen_y) {
        long long row = screen_y - layer.y + rise;
        if (layer.repeat_y) {
            row = wrap(row, image_h);
        } else if (row < 0 || row >= image_h) {
            continue;
        }
        const std::uint8_t* from = layer.image.data() + static_cast<std::size_t>(row) * image_w * 4;
        std::uint8_t* to = target.data() + static_cast<std::size_t>(screen_y) * width * 4;

        int sx = 0;
        long long src_x = offset;
        if (layer.repeat_x) {
            src_x = wrap(offset, image_w);
        } else if (offset < 0) {
            sx = static_cast<int>(-offset < width ? -offset : width);
            src_x = offset + sx;
        }
        for (; sx < width; ++sx, ++src_x) {
            if (src_x >= image_w) {
                if (!layer.repeat_x) break;
                src_x = 0;
            }
            const std::uint8_t* pixel = from + src_x * 4;
            if (pixel[3] == 0) continue;
            std::uint8_t* out = to + sx * 4;
            if (layer.add) {
                for (int c = 0; c < 3; ++c) out[c] = static_cast<std::uint8_t>(std::min(255, out[c] + pixel[c]));
            } else {
                std::memcpy(out, pixel, 4);
            }
        }
    }
}

}  // namespace fax
