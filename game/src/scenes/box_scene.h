#pragma once

#include "core/scene.h"
#include "math/fixed.h"

namespace fax::game {

// Movement check: a box moved with the arrow keys in fixed-point coordinates,
// clamped to the screen. Select switches to PatternScene; Start quits.
class BoxScene final : public Scene {
public:
    static constexpr int kBoxSize = 16;
    static constexpr int kSpeedPixelsPerUpdate = 2;

    const char* name() const override { return "box"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

    // Position of the box's top-left corner in 1/16 px units.
    math::Coord x() const { return x_; }
    math::Coord y() const { return y_; }

private:
    math::Coord x_ = math::pixels_to_coord(20);
    math::Coord y_ = math::pixels_to_coord(20);
    int screen_width_ = 0;
    int screen_height_ = 0;
};

}  // namespace fax::game
