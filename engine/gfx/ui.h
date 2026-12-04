#pragma once

#include <string>
#include <string_view>
#include <vector>

#include "gfx/image.h"
#include "math/rect.h"

// Game interface drawing: a proportional font with a drop shadow, bars, windows and icons.
// The debug overlay keeps its own 3x5 font (debug/debug_text.h).
namespace fax::ui {

constexpr int kTextHeight = 7;  // capital letters; descenders reach two rows lower
constexpr int kLineHeight = 11;

// The dialogue box of the world scene: a page of speech must wrap to at most kSpeechLines lines of this width.
constexpr int kSpeechWidth = 280;
constexpr int kSpeechLines = 3;

// The interface pictures (content/world/ui, painted by tools/art/build_ui.py).
struct Art {
    Image frame;   // 24 x 24: a window border in nine 8 x 8 slices with an empty middle
    Image icons;   // 16 x 16 cells in one row; the fixed ones are named by Icon
    Image mini;    // 11 x 11 cells in one row: heart, mana drop, coin
    Image spells;  // 16 x 12 cells: a row of four frames per spell, flying to the right
};

constexpr int kIconSize = 16;
constexpr int kMiniSize = 11;
constexpr int kSpellWidth = 16;
constexpr int kSpellHeight = 12;
constexpr int kSpellFrames = 4;

// Cells of Art::icons that the program asks for. Items name their own cells in the RPG data.
enum class Icon : int { Heart, Drop, Coin, Star, Attack, Defence, Pointer, Up, Bag, Down = 17, Left = 18, Right = 19 };
enum class Mini : int { Heart, Drop, Coin };

// Width in pixels of the text as draw_text() draws it.
int text_width(std::string_view text);

// Draws text with a one pixel drop shadow; (x, y) is the top-left of a capital letter. Supports A-Z, a-z,
// 0-9, space and . , : ; ! ? ' " - + = / ( ) % < >. Anything else leaves a space. The top of each letter
// takes `color`; the lower rows are slightly darker.
void draw_text(Image& target, int x, int y, std::string_view text, Color color);

// Splits text at spaces into lines no wider than `max_width` pixels; a longer word is cut.
std::vector<std::string> wrap(std::string_view text, int max_width);

// Vertical blend from `top` to `bottom`.
void gradient(Image& target, const math::Rect& rect, Color top, Color bottom);

// A framed bar filled to value / max.
void bar(Image& target, const math::Rect& rect, int value, int max, Color fill);

// A blue window with a bevelled gold frame (the test scenes).
void window(Image& target, const math::Rect& rect);

// A window of the game: a dark blue field inside the carved border. At least 16 x 16.
void panel(Image& target, const math::Rect& rect, const Art& art);

// Cell `index` of the icons, `scale` times its size. Cells outside the picture draw nothing.
void icon(Image& target, const Art& art, int index, int x, int y, int scale = 1);
inline void icon(Image& target, const Art& art, Icon which, int x, int y, int scale = 1) {
    icon(target, art, static_cast<int>(which), x, y, scale);
}
void mini_icon(Image& target, const Art& art, Mini which, int x, int y);

// Mixes the opaque pixels of `overlay`, placed at (x, y), into the picture: alpha 0 leaves it, 256 covers it.
void fade_in(Image& target, const Image& overlay, int x, int y, int alpha);

}  // namespace fax::ui
