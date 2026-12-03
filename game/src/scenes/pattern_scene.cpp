#include "scenes/pattern_scene.h"

#include "gfx/draw.h"
#include "gfx/image.h"
#include "math/rect.h"
#include "scenes/box_scene.h"

namespace fax::game {

void PatternScene::update(const InputState& input, SceneCommands& commands) {
    ++ticks_;
    if (input.just_pressed(Action::Select)) {
        commands.replace(std::make_unique<BoxScene>());
    } else if (input.just_pressed(Action::Start)) {
        commands.request_quit();
    }
}

void PatternScene::render(Image& target, const FrameInfo&) {
    const int w = target.width();
    const int h = target.height();

    draw::checkerboard(target, 16, Color{40, 28, 60, 255}, Color{70, 52, 96, 255});

    // Colour bars across the top third: the rendered colours must be exact.
    const Color bars[] = {
        {255, 0, 0, 255}, {0, 255, 0, 255}, {0, 0, 255, 255}, {255, 255, 0, 255},
        {0, 255, 255, 255}, {255, 0, 255, 255}, {255, 255, 255, 255}, {0, 0, 0, 255},
    };
    const int bar_width = w / 8;
    for (int i = 0; i < 8; ++i) {
        draw::fill_rect(target, math::Rect{i * bar_width, 0, bar_width, h / 3}, bars[i]);
    }

    // Marker sweeps left to right once every 4 seconds (240 updates at 60 Hz).
    const int travel = w - 8;
    const int marker_x = (ticks_ % 240) * travel / 240;
    draw::fill_rect(target, math::Rect{marker_x, h - 12, 8, 8}, Color{255, 220, 80, 255});

    // Frame edge: if this is missing or offset in a screenshot, the scaling is wrong.
    draw::outline(target, Color{255, 255, 255, 255});
}

}  // namespace fax::game
