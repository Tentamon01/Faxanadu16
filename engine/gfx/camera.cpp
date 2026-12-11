#include "gfx/camera.h"

#include <algorithm>

namespace fax {

void Camera::set_view_size(int width, int height) {
    view_width_ = std::max(width, 0);
    view_height_ = std::max(height, 0);
    clamp();
}

void Camera::set_world_size(int width, int height) {
    world_width_ = std::max(width, 0);
    world_height_ = std::max(height, 0);
    clamp();
}

void Camera::set_dead_zone(const math::Rect& zone) {
    dead_zone_ = zone;
}

void Camera::snap_to(int target_x, int target_y) {
    x_ = target_x - view_width_ / 2;
    y_ = target_y - view_height_ / 2;
    clamp();
}

void Camera::snap_to_screen(int target_x, int target_y) {
    slide_left_ = 0;
    x_ = view_width_ > 0 ? target_x / view_width_ * view_width_ : 0;
    const bool paged = world_height_ - view_height_ > kSlack;
    y_ = paged && view_height_ > 0 ? target_y / view_height_ * view_height_ : world_height_;
    clamp();
}

int Camera::x() const {
    if (slide_left_ <= 0) return x_;
    const double t = 1.0 - static_cast<double>(slide_left_) / slide_length_;
    return from_x_ + static_cast<int>((x_ - from_x_) * (t * t * (3.0 - 2.0 * t)));
}

int Camera::y() const {
    if (slide_left_ <= 0) return y_;
    const double t = 1.0 - static_cast<double>(slide_left_) / slide_length_;
    return from_y_ + static_cast<int>((y_ - from_y_) * (t * t * (3.0 - 2.0 * t)));
}

void Camera::tick() {
    if (slide_left_ > 0) --slide_left_;
}

bool Camera::flip_to(int target_x, int target_y, int slide_ticks) {
    if (slide_left_ > 0) return false;
    const int old_x = x_;
    const int old_y = y_;
    if (target_x < x_) {
        x_ -= view_width_;
    } else if (target_x >= x_ + view_width_) {
        x_ += view_width_;
    }
    if (world_height_ - view_height_ > kSlack) {
        if (target_y < y_) {
            y_ -= view_height_;
        } else if (target_y >= y_ + view_height_) {
            y_ += view_height_;
        }
    }
    clamp();
    const bool moved = x_ != old_x || y_ != old_y;
    if (moved && slide_ticks > 0) {
        from_x_ = old_x;
        from_y_ = old_y;
        slide_length_ = slide_left_ = slide_ticks;
    }
    return moved;
}

void Camera::follow(int target_x, int target_y) {
    // Target position relative to the view.
    const int rel_x = target_x - x_;
    const int rel_y = target_y - y_;

    if (rel_x < dead_zone_.x) {
        x_ -= dead_zone_.x - rel_x;
    } else if (rel_x >= dead_zone_.right()) {
        x_ += rel_x - (dead_zone_.right() - 1);
    }

    if (rel_y < dead_zone_.y) {
        y_ -= dead_zone_.y - rel_y;
    } else if (rel_y >= dead_zone_.bottom()) {
        y_ += rel_y - (dead_zone_.bottom() - 1);
    }

    clamp();
}

void Camera::clamp() {
    const int max_x = std::max(0, world_width_ - view_width_);
    const int max_y = std::max(0, world_height_ - view_height_);
    x_ = std::clamp(x_, 0, max_x);
    y_ = std::clamp(y_, 0, max_y);
}

}  // namespace fax
