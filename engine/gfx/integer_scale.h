#pragma once

namespace fax {

// Where the internal framebuffer is drawn inside the window.
struct Viewport {
    int x = 0;
    int y = 0;
    int w = 0;
    int h = 0;
    int scale = 1;
};

// Largest whole-number scale that fits the source inside the window, centred
// with black bars around it. Never returns a fractional scale: pixel art must
// stay crisp. If the window is smaller than the source, scale is 1 and the
// viewport is centred and may extend past the window edges.
Viewport compute_integer_viewport(int window_width, int window_height, int source_width, int source_height);

}  // namespace fax
