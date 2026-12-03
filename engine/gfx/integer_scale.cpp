#include "gfx/integer_scale.h"

#include <algorithm>

namespace fax {

Viewport compute_integer_viewport(int window_width, int window_height, int source_width, int source_height) {
    if (window_width <= 0 || window_height <= 0 || source_width <= 0 || source_height <= 0) {
        return Viewport{};
    }

    const int fit_x = window_width / source_width;
    const int fit_y = window_height / source_height;
    const int scale = std::max(1, std::min(fit_x, fit_y));

    Viewport vp;
    vp.scale = scale;
    vp.w = source_width * scale;
    vp.h = source_height * scale;
    vp.x = (window_width - vp.w) / 2;
    vp.y = (window_height - vp.h) / 2;
    return vp;
}

}  // namespace fax
