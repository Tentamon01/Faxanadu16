#pragma once

#include "gfx/image.h"

namespace fax {

// A full-screen background image drawn behind the tiles.
// Parallax: the image scrolls horizontally at parallax_num / parallax_den of the camera speed.
// Horizontal scrolling only in Milestone 2; vertical position is fixed (layer.y).
struct BackgroundLayer {
    Image image;
    int parallax_num = 1;   // 0 = fixed to the screen, 1 = moves with the world
    int parallax_den = 1;   // must be >= 1
    bool repeat_x = true;   // wrap horizontally; otherwise the layer is drawn once
    int y = 0;              // screen row where the image's top edge is drawn
};

// Draws the layer. Transparent image pixels show what is already in `target`.
void draw_background(Image& target, const BackgroundLayer& layer, int camera_x);

}  // namespace fax
