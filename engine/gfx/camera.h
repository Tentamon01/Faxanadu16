#pragma once

#include "math/rect.h"

namespace fax {

// Scrolls a view over a world measured in whole pixels.
//
// Follow uses a dead zone: the camera does not move while the target stays
// inside the zone, which keeps the picture steady during small movements.
// The camera never shows space outside the world, unless the world is smaller
// than the view, in which case it is pinned to the top-left corner.
class Camera {
public:
    Camera() = default;

    void set_view_size(int width, int height);
    void set_world_size(int width, int height);

    // Dead zone in view coordinates (0,0 = top-left of the view).
    void set_dead_zone(const math::Rect& zone);

    // Centres the view on the target (clamped) without the dead zone. Use at scene start.
    void snap_to(int target_x, int target_y);

    // Moves the view just enough to keep the target inside the dead zone, then clamps.
    void follow(int target_x, int target_y);

    // Screen by screen, as in the first Zelda and Faxanadu: the view stays where it is until the target
    // leaves it, then moves by a whole screen towards it, at once. Where the world is hardly taller than the
    // view (up to kSlack more), it is not moved up and down at all and shows the bottom.
    static constexpr int kSlack = 24;
    void snap_to_screen(int target_x, int target_y);  // the screen of the grid that holds the target
    // True if the view moved. With `slide_ticks`, the view glides there over that many ticks (eased) instead of
    // jumping; x() and y() show the glide, screen_rect() the screen it is heading for. While it glides, no
    // further flip is taken.
    bool flip_to(int target_x, int target_y, int slide_ticks = 0);
    void tick();                                      // advances a glide
    bool sliding() const { return slide_left_ > 0; }

    int x() const;
    int y() const;
    math::Rect view_rect() const { return math::Rect{x(), y(), view_width_, view_height_}; }
    math::Rect screen_rect() const { return math::Rect{x_, y_, view_width_, view_height_}; }

private:
    void clamp();

    int x_ = 0;
    int y_ = 0;
    int from_x_ = 0;       // where a glide began
    int from_y_ = 0;
    int slide_left_ = 0;   // ticks of the glide to go
    int slide_length_ = 1;
    int view_width_ = 0;
    int view_height_ = 0;
    int world_width_ = 0;
    int world_height_ = 0;
    math::Rect dead_zone_{};
};

}  // namespace fax
