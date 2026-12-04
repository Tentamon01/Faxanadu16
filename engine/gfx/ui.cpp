#include "gfx/ui.h"

#include <algorithm>

#include "gfx/draw.h"

namespace fax::ui {

namespace {

// Rows from the top, separated by '/'. Capitals are seven rows; descenders add two more.
struct Glyph {
    char character;
    const char* rows;
};

constexpr Glyph kGlyphs[] = {
    {'A', ".###./#...#/#...#/#####/#...#/#...#/#...#"},
    {'B', "####./#...#/#...#/####./#...#/#...#/####."},
    {'C', ".###./#...#/#..../#..../#..../#...#/.###."},
    {'D', "###../#..#./#...#/#...#/#...#/#..#./###.."},
    {'E', "#####/#..../#..../####./#..../#..../#####"},
    {'F', "#####/#..../#..../####./#..../#..../#...."},
    {'G', ".###./#...#/#..../#.###/#...#/#...#/.####"},
    {'H', "#...#/#...#/#...#/#####/#...#/#...#/#...#"},
    {'I', "###/.#./.#./.#./.#./.#./###"},
    {'J', "..###/...#./...#./...#./...#./#..#./.##.."},
    {'K', "#...#/#..#./#.#../##.../#.#../#..#./#...#"},
    {'L', "#..../#..../#..../#..../#..../#..../#####"},
    {'M', "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#"},
    {'N', "#...#/##..#/##..#/#.#.#/#..##/#..##/#...#"},
    {'O', ".###./#...#/#...#/#...#/#...#/#...#/.###."},
    {'P', "####./#...#/#...#/####./#..../#..../#...."},
    {'Q', ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#"},
    {'R', "####./#...#/#...#/####./#.#../#..#./#...#"},
    {'S', ".####/#..../#..../.###./....#/....#/####."},
    {'T', "#####/..#../..#../..#../..#../..#../..#.."},
    {'U', "#...#/#...#/#...#/#...#/#...#/#...#/.###."},
    {'V', "#...#/#...#/#...#/#...#/#...#/.#.#./..#.."},
    {'W', "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#"},
    {'X', "#...#/#...#/.#.#./..#../.#.#./#...#/#...#"},
    {'Y', "#...#/#...#/.#.#./..#../..#../..#../..#.."},
    {'Z', "#####/....#/...#./..#../.#.../#..../#####"},
    {'a', "..../..../.##./...#/.###/#..#/.###"},
    {'b', "#.../#.../###./#..#/#..#/#..#/###."},
    {'c', "..../..../.###/#.../#.../#.../.###"},
    {'d', "...#/...#/.###/#..#/#..#/#..#/.###"},
    {'e', "..../..../.##./#..#/####/#.../.###"},
    {'f', ".##/#../###/#../#../#../#.."},
    {'g', "..../..../.###/#..#/#..#/#..#/.###/...#/.##."},
    {'h', "#.../#.../###./#..#/#..#/#..#/#..#"},
    {'i', "#/./#/#/#/#/#"},
    {'j', ".#/../.#/.#/.#/.#/.#/.#/#."},
    {'k', "#.../#.../#..#/#.#./##../#.#./#..#"},
    {'l', "#./#./#./#./#./#./.#"},
    {'m', "...../...../##.#./#.#.#/#.#.#/#.#.#/#.#.#"},
    {'n', "..../..../###./#..#/#..#/#..#/#..#"},
    {'o', "..../..../.##./#..#/#..#/#..#/.##."},
    {'p', "..../..../###./#..#/#..#/#..#/###./#.../#..."},
    {'q', "..../..../.###/#..#/#..#/#..#/.###/...#/...#"},
    {'r', ".../.../#.#/##./#../#../#.."},
    {'s', "..../..../.###/#.../.##./...#/###."},
    {'t', ".#./.#./###/.#./.#./.#./..#"},
    {'u', "..../..../#..#/#..#/#..#/#..#/.###"},
    {'v', "...../...../#...#/#...#/.#.#./.#.#./..#.."},
    {'w', "...../...../#...#/#.#.#/#.#.#/#.#.#/.#.#."},
    {'x', "..../..../#..#/#..#/.##./#..#/#..#"},
    {'y', "..../..../#..#/#..#/#..#/#..#/.###/...#/.##."},
    {'z', "..../..../####/...#/.##./#.../####"},
    {'0', ".###./#...#/#..##/#.#.#/##..#/#...#/.###."},
    {'1', "..#../.##../..#../..#../..#../..#../.###."},
    {'2', ".###./#...#/....#/...#./..#../.#.../#####"},
    {'3', "####./....#/....#/.###./....#/....#/####."},
    {'4', "...#./..##./.#.#./#..#./#####/...#./...#."},
    {'5', "#####/#..../####./....#/....#/#...#/.###."},
    {'6', "..##./.#.../#..../####./#...#/#...#/.###."},
    {'7', "#####/....#/...#./..#../.#.../.#.../.#..."},
    {'8', ".###./#...#/#...#/.###./#...#/#...#/.###."},
    {'9', ".###./#...#/#...#/.####/....#/...#./.##.."},
    {'.', "../../../../../##/##"},
    {',', "../../../../../##/.#/#."},
    {':', "../##/##/../##/##/.."},
    {';', "../##/##/../../##/.#/#."},
    {'!', "#/#/#/#/#/./#"},
    {'?', ".###./#...#/....#/...#./..#../...../..#.."},
    {'\'', "#/#/."},
    {'"', "#.#/#.#/..."},
    {'-', ".../.../.../###"},
    {'+', "...../..#../..#../#####/..#../..#.."},
    {'=', "..../..../####/..../####"},
    {'/', "....#/...#./...#./..#../.#.../.#.../#...."},
    {'(', ".#/#./#./#./#./#./.#"},
    {')', "#./.#/.#/.#/.#/.#/#."},
    {'%', "##..#/##.#./...#./..#../.#.../.#.##/#..##"},
    {'<', ".../..#/.#./#../.#./..#"},
    {'>', ".../#../.#./..#/.#./#.."},
};

constexpr int kSpaceAdvance = 4;

const char* rows_of(char character) {
    for (const Glyph& glyph : kGlyphs) {
        if (glyph.character == character) return glyph.rows;
    }
    return nullptr;
}

// Pixels from the start of this character to the start of the next.
int advance(char character) {
    const char* rows = rows_of(character);
    if (!rows) return kSpaceAdvance;
    int width = 0;
    while (rows[width] != '\0' && rows[width] != '/') ++width;
    return width + 1;
}

Color scale(Color c, int percent) {
    const auto channel = [percent](unsigned char v) {
        return static_cast<unsigned char>(std::min(255, v * percent / 100));
    };
    return Color{channel(c.r), channel(c.g), channel(c.b), c.a};
}

void glyph_pixels(Image& target, int x, int y, const char* rows, Color top, Color bottom) {
    int row = 0;
    int column = 0;
    for (const char* c = rows; *c != '\0'; ++c) {
        if (*c == '/') {
            ++row;
            column = 0;
            continue;
        }
        if (*c == '#') target.set(x + column, y + row, row < 4 ? top : bottom);
        ++column;
    }
}

}  // namespace

int text_width(std::string_view text) {
    int width = 0;
    for (const char c : text) width += advance(c);
    return text.empty() ? 0 : width - 1;
}

void draw_text(Image& target, int x, int y, std::string_view text, Color color) {
    const Color shadow{8, 6, 16, 255};
    for (const char c : text) {
        if (const char* rows = rows_of(c)) {
            glyph_pixels(target, x + 1, y + 1, rows, shadow, shadow);
            glyph_pixels(target, x, y, rows, color, scale(color, 80));
        }
        x += advance(c);
    }
}

std::vector<std::string> wrap(std::string_view text, int max_width) {
    std::vector<std::string> lines;
    while (!text.empty()) {
        std::size_t fits = 0;
        int width = -1;  // no gap after the last letter
        while (fits < text.size() && width + advance(text[fits]) <= max_width) width += advance(text[fits++]);
        std::size_t cut = fits;
        if (fits < text.size()) {
            const std::size_t space = text.rfind(' ', fits);
            if (space != std::string_view::npos && space > 0) cut = space;
            cut = std::max<std::size_t>(cut, 1);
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

void panel(Image& target, const math::Rect& rect, const Art& art) {
    const int s = art.frame.width() / 3;
    gradient(target, math::Rect{rect.x + 4, rect.y + 4, rect.w - 8, rect.h - 8}, Color{44, 50, 98, 255},
             Color{18, 16, 38, 255});
    // The edges repeat between the corners.
    for (int x = s; x < rect.w - s; x += s) {
        const int w = std::min(s, rect.w - s - x);
        draw::blit_region(target, art.frame, math::Rect{s, 0, w, s}, rect.x + x, rect.y);
        draw::blit_region(target, art.frame, math::Rect{s, 2 * s, w, s}, rect.x + x, rect.bottom() - s);
    }
    for (int y = s; y < rect.h - s; y += s) {
        const int h = std::min(s, rect.h - s - y);
        draw::blit_region(target, art.frame, math::Rect{0, s, s, h}, rect.x, rect.y + y);
        draw::blit_region(target, art.frame, math::Rect{2 * s, s, s, h}, rect.right() - s, rect.y + y);
    }
    for (int cy = 0; cy < 2; ++cy) {
        for (int cx = 0; cx < 2; ++cx) {
            draw::blit_region(target, art.frame, math::Rect{cx * 2 * s, cy * 2 * s, s, s},
                              cx == 0 ? rect.x : rect.right() - s, cy == 0 ? rect.y : rect.bottom() - s);
        }
    }
}

void icon(Image& target, const Art& art, int index, int x, int y, int scale_by) {
    if (index < 0 || (index + 1) * kIconSize > art.icons.width()) return;
    draw::blit_region(target, art.icons, math::Rect{index * kIconSize, 0, kIconSize, kIconSize}, x, y, scale_by);
}

void mini_icon(Image& target, const Art& art, Mini which, int x, int y) {
    const int index = static_cast<int>(which);
    draw::blit_region(target, art.mini, math::Rect{index * kMiniSize, 0, kMiniSize, kMiniSize}, x, y);
}

void fade_in(Image& target, const Image& overlay, int x, int y, int alpha) {
    alpha = std::clamp(alpha, 0, 256);
    for (int row = 0; row < overlay.height(); ++row) {
        for (int column = 0; column < overlay.width(); ++column) {
            const Color over = overlay.get(column, row);
            if (over.a < 128) continue;
            const Color under = target.get(x + column, y + row);
            const auto mix = [alpha](int a, int b) { return static_cast<std::uint8_t>((a * alpha + b * (256 - alpha)) / 256); };
            target.set(x + column, y + row, Color{mix(over.r, under.r), mix(over.g, under.g), mix(over.b, under.b), 255});
        }
    }
}

}  // namespace fax::ui
