#include "gfx/ui.h"

#include <algorithm>
#include <cctype>

#include "gfx/draw.h"

namespace fax::ui {

namespace {

// Each row is 5 bits, the leftmost pixel in the highest bit.
struct Glyph {
    char character;
    unsigned char rows[7];
};

constexpr Glyph kGlyphs[] = {
    {'!', {4, 4, 4, 4, 4, 0, 4}},         {'?', {14, 17, 1, 2, 4, 0, 4}},
    {'\'', {4, 4, 8, 0, 0, 0, 0}},
    {'.', {0, 0, 0, 0, 0, 12, 12}},       {',', {0, 0, 0, 0, 12, 4, 8}},
    {':', {0, 12, 12, 0, 12, 12, 0}},     {'-', {0, 0, 0, 31, 0, 0, 0}},
    {'+', {0, 4, 4, 31, 4, 4, 0}},        {'/', {1, 1, 2, 4, 8, 16, 16}},
    {'0', {14, 17, 19, 21, 25, 17, 14}},  {'1', {4, 12, 4, 4, 4, 4, 14}},
    {'2', {14, 17, 1, 2, 4, 8, 31}},      {'3', {30, 1, 1, 14, 1, 1, 30}},
    {'4', {2, 6, 10, 18, 31, 2, 2}},      {'5', {31, 16, 30, 1, 1, 17, 14}},
    {'6', {6, 8, 16, 30, 17, 17, 14}},    {'7', {31, 1, 2, 4, 8, 8, 8}},
    {'8', {14, 17, 17, 14, 17, 17, 14}},  {'9', {14, 17, 17, 15, 1, 2, 12}},
    {'A', {14, 17, 17, 31, 17, 17, 17}},  {'B', {30, 17, 17, 30, 17, 17, 30}},
    {'C', {14, 17, 16, 16, 16, 17, 14}},  {'D', {28, 18, 17, 17, 17, 18, 28}},
    {'E', {31, 16, 16, 30, 16, 16, 31}},  {'F', {31, 16, 16, 30, 16, 16, 16}},
    {'G', {14, 17, 16, 23, 17, 17, 15}},  {'H', {17, 17, 17, 31, 17, 17, 17}},
    {'I', {14, 4, 4, 4, 4, 4, 14}},       {'J', {7, 2, 2, 2, 2, 18, 12}},
    {'K', {17, 18, 20, 24, 20, 18, 17}},  {'L', {16, 16, 16, 16, 16, 16, 31}},
    {'M', {17, 27, 21, 21, 17, 17, 17}},  {'N', {17, 25, 25, 21, 19, 19, 17}},
    {'O', {14, 17, 17, 17, 17, 17, 14}},  {'P', {30, 17, 17, 30, 16, 16, 16}},
    {'Q', {14, 17, 17, 17, 21, 18, 13}},  {'R', {30, 17, 17, 30, 20, 18, 17}},
    {'S', {15, 16, 16, 14, 1, 1, 30}},    {'T', {31, 4, 4, 4, 4, 4, 4}},
    {'U', {17, 17, 17, 17, 17, 17, 14}},  {'V', {17, 17, 17, 17, 17, 10, 4}},
    {'W', {17, 17, 17, 21, 21, 27, 17}},  {'X', {17, 17, 10, 4, 10, 17, 17}},
    {'Y', {17, 17, 10, 4, 4, 4, 4}},      {'Z', {31, 1, 2, 4, 8, 16, 31}},
};

Color scale(Color c, int percent) {
    const auto channel = [percent](unsigned char v) {
        return static_cast<unsigned char>(std::min(255, v * percent / 100));
    };
    return Color{channel(c.r), channel(c.g), channel(c.b), c.a};
}

void glyph_pixels(Image& target, int x, int y, const Glyph& glyph, Color top, Color bottom) {
    for (int row = 0; row < kTextHeight; ++row) {
        for (int col = 0; col < 5; ++col) {
            if (glyph.rows[row] & (16 >> col)) target.set(x + col, y + row, row < 4 ? top : bottom);
        }
    }
}

}  // namespace

int text_width(std::string_view text) {
    return static_cast<int>(text.size()) * kAdvance;
}

void draw_text(Image& target, int x, int y, std::string_view text, Color color) {
    const Color shadow{8, 6, 16, 255};
    for (char c : text) {
        const char upper = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
        for (const Glyph& glyph : kGlyphs) {
            if (glyph.character != upper) continue;
            glyph_pixels(target, x + 1, y + 1, glyph, shadow, shadow);
            glyph_pixels(target, x, y, glyph, color, scale(color, 78));
            break;
        }
        x += kAdvance;
    }
}

std::vector<std::string> wrap(std::string_view text, int max_characters) {
    std::vector<std::string> lines;
    const auto limit = static_cast<std::size_t>(std::max(1, max_characters));
    while (!text.empty()) {
        std::size_t cut = text.size();
        if (cut > limit) {
            cut = text.rfind(' ', limit);
            if (cut == std::string_view::npos || cut == 0) cut = limit;
        }
        lines.emplace_back(text.substr(0, cut));
        text.remove_prefix(cut);
        while (!text.empty() && text.front() == ' ') text.remove_prefix(1);
    }
    return lines;
}

void gradient(Image& target, const math::Rect& rect, Color top, Color bottom) {
    const int steps = std::max(1, rect.h - 1);
    const auto mix = [steps](unsigned char a, unsigned char b, int i) {
        return static_cast<unsigned char>(a + (b - a) * i / steps);
    };
    for (int i = 0; i < rect.h; ++i) {
        draw::fill_rect(target, math::Rect{rect.x, rect.y + i, rect.w, 1},
                        Color{mix(top.r, bottom.r, i), mix(top.g, bottom.g, i), mix(top.b, bottom.b, i), 255});
    }
}

void bar(Image& target, const math::Rect& rect, int value, int max, Color fill) {
    draw::fill_rect(target, rect, Color{196, 176, 128, 255});
    draw::fill_rect(target, math::Rect{rect.x + 1, rect.y + 1, rect.w - 2, rect.h - 2},
                    Color{20, 14, 28, 255});
    const int inner = rect.w - 4;
    const int width = max > 0 ? std::clamp(inner * value / max, 0, inner) : 0;
    const math::Rect filled{rect.x + 2, rect.y + 2, width, rect.h - 4};
    gradient(target, filled, scale(fill, 130), scale(fill, 60));
    draw::fill_rect(target, math::Rect{filled.x, filled.y, filled.w, 1}, scale(fill, 170));
}

void window(Image& target, const math::Rect& rect) {
    const auto inset = [&rect](int n) {
        return math::Rect{rect.x + n, rect.y + n, rect.w - 2 * n, rect.h - 2 * n};
    };
    draw::fill_rect(target, rect, Color{16, 10, 24, 255});
    gradient(target, inset(1), Color{252, 228, 160, 255}, Color{128, 84, 40, 255});
    draw::fill_rect(target, inset(3), Color{16, 10, 24, 255});
    gradient(target, inset(4), Color{48, 62, 132, 255}, Color{14, 14, 44, 255});
}

}  // namespace fax::ui
