#pragma once

#include "gfx/image.h"

namespace fax {

// A background (or foreground) image with parallax scrolling.
struct BackgroundLayer {
    Image image;
    int parallax_num = 1;   // 0 = fixed to the screen, 1 = moves with the world
    int parallax_den = 1;   // must be >= 1
    bool repeat_x = true;   // wrap horizontally; otherwise the layer is drawn once
    int y = 0;              // screen row where the image's top edge is drawn (before vertical parallax)
    int parallax_y_num = 0;  // vertical scroll as a share of the camera's; 0 keeps the layer at `y`
    int parallax_y_den = 1;  // must be >= 1
    bool repeat_y = false;   // wrap vertically
    int drift = 0;           // pixels per 64 ticks the layer slides on its own (clouds, mist)
    bool front = false;      // drawn in front of the characters
    bool add = false;        // adds its colour to what is behind instead of covering it (mist, light shafts)
};

// Draws the layer. Transparent image pixels show what is already in `target`; an `add` layer brightens it.
void draw_background(Image& target, const BackgroundLayer& layer, int camera_x, int camera_y = 0,
                     long long ticks = 0);

}  // namespace fax
