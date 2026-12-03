#pragma once

#include "gfx/image.h"
#include "math/rect.h"

namespace fax::draw {

// Fills the rectangle, clipped to the image bounds.
void fill_rect(Image& target, const math::Rect& rect, Color color);

// Copies `source` onto `target` with its top-left at (x, y). Clipped. No blending.
void blit(Image& target, const Image& source, int x, int y);

// Two-colour checkerboard with square cells of `cell_size` pixels.
void checkerboard(Image& target, int cell_size, Color first, Color second);

// One-pixel outline along the image edges.
void outline(Image& target, Color color);

}  // namespace fax::draw
