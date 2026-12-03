#pragma once

#include <string_view>

#include "gfx/image.h"
#include "math/rect.h"

// Game interface drawing: a 5x7 font with a drop shadow, shaded bars and windows.
// The debug overlay keeps its own 3x5 font (debug/debug_text.h).
namespace fax::ui {

constexpr int kAdvance = 6;      // 5 pixels wide plus one gap
constexpr int kTextHeight = 7;

int text_width(std::string_view text);

// Supports A-Z (lower case draws as upper), 0-9, space and : . , - / +.
// The top of each letter takes `color`; the lower rows are slightly darker.
void draw_text(Image& target, int x, int y, std::string_view text, Color color);

// Vertical blend from `top` to `bottom`.
void gradient(Image& target, const math::Rect& rect, Color top, Color bottom);

// A framed bar filled to value / max.
void bar(Image& target, const math::Rect& rect, int value, int max, Color fill);

// A blue window with a bevelled gold frame.
void window(Image& target, const math::Rect& rect);

}  // namespace fax::ui
