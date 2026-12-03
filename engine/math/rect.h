#pragma once

namespace fax::math {

// Integer rectangle in pixels. Right and bottom edges are exclusive.
struct Rect {
    int x = 0;
    int y = 0;
    int w = 0;
    int h = 0;

    constexpr int right() const { return x + w; }
    constexpr int bottom() const { return y + h; }
    constexpr bool empty() const { return w <= 0 || h <= 0; }

    friend constexpr bool operator==(const Rect&, const Rect&) = default;

    constexpr bool contains(int px, int py) const {
        return px >= x && py >= y && px < right() && py < bottom();
    }

    constexpr bool intersects(const Rect& other) const {
        return !empty() && !other.empty() && x < other.right() && other.x < right() &&
               y < other.bottom() && other.y < bottom();
    }

    // Returns the overlap of the two rectangles (empty if none).
    constexpr Rect intersection(const Rect& other) const {
        const int nx = x > other.x ? x : other.x;
        const int ny = y > other.y ? y : other.y;
        const int nr = right() < other.right() ? right() : other.right();
        const int nb = bottom() < other.bottom() ? bottom() : other.bottom();
        if (nr <= nx || nb <= ny) return Rect{nx, ny, 0, 0};
        return Rect{nx, ny, nr - nx, nb - ny};
    }
};

}  // namespace fax::math
