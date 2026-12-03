#include "world/background.h"

namespace fax {

namespace {

// Floor modulo: result is always in [0, m).
int wrap(long long value, int m) {
    const long long r = value % m;
    return static_cast<int>(r < 0 ? r + m : r);
}

}  // namespace

void draw_background(Image& target, const BackgroundLayer& layer, int camera_x) {
    if (layer.image.empty() || layer.parallax_den < 1 || layer.parallax_num < 0) return;

    const long long offset = static_cast<long long>(camera_x) * layer.parallax_num / layer.parallax_den;
    const int image_w = layer.image.width();

    for (int ty = 0; ty < layer.image.height(); ++ty) {
        const int screen_y = layer.y + ty;
        if (screen_y < 0 || screen_y >= target.height()) continue;

        for (int sx = 0; sx < target.width(); ++sx) {
            int src_x;
            if (layer.repeat_x) {
                src_x = wrap(sx + offset, image_w);
            } else {
                const long long candidate = sx + offset;
                if (candidate < 0 || candidate >= image_w) continue;
                src_x = static_cast<int>(candidate);
            }
            const Color c = layer.image.get(src_x, ty);
            if (c.a != 0) target.set(sx, screen_y, c);
        }
    }
}

}  // namespace fax
