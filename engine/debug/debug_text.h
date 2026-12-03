#pragma once

#include <string_view>

#include "gfx/image.h"

namespace fax::debug {

// Built-in 3x5 pixel font for debug overlays only. Not used for game text.
// Supports A-Z, 0-9, space, and : . , - / +. Lower case is drawn as upper case.
// Each glyph advances 4 pixels (3 wide plus one gap).

int text_width(std::string_view text);
// `scale` draws each font pixel as a scale x scale block.
void draw_text(Image& target, int x, int y, std::string_view text, Color color, int scale = 1);

}  // namespace fax::debug
