#include "scenes/box_scene.h"

#include <algorithm>

#include "gfx/draw.h"
#include "gfx/image.h"
#include "scenes/pattern_scene.h"

namespace fax::game {

void BoxScene::update(const InputState& input, SceneCommands& commands) {
    if (input.just_pressed(Action::Select)) {
        commands.replace(std::make_unique<PatternScene>());
        return;
    }
    if (input.just_pressed(Action::Start)) {
        commands.request_quit();
        return;
    }

    const math::Coord speed = math::pixels_to_coord(kSpeedPixelsPerUpdate);
    if (input.down(Action::Left)) x_ -= speed;
    if (input.down(Action::Right)) x_ += speed;
    if (input.down(Action::Up)) y_ -= speed;
    if (input.down(Action::Down)) y_ += speed;

    // Clamp to the screen. The screen size is learned during render.
    if (screen_width_ > 0) {
        const math::Coord max_x = math::pixels_to_coord(screen_width_ - kBoxSize);
        const math::Coord max_y = math::pixels_to_coord(screen_height_ - kBoxSize);
        x_ = std::clamp(x_, math::Coord{0}, max_x);
        y_ = std::clamp(y_, math::Coord{0}, max_y);
    }
}

void BoxScene::render(Image& target, const FrameInfo&) {
    screen_width_ = target.width();
    screen_height_ = target.height();

    draw::checkerboard(target, 8, Color{24, 24, 36, 255}, Color{32, 32, 48, 255});
    draw::fill_rect(target,
                    math::Rect{math::coord_to_pixels(x_), math::coord_to_pixels(y_), kBoxSize, kBoxSize},
                    Color{120, 200, 255, 255});
    draw::outline(target, Color{255, 255, 255, 255});
}

}  // namespace fax::game
