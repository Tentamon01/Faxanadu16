#pragma once

#include "core/scene.h"

namespace fax::game {

// Rendering check: checkerboard, colour bars and a moving marker. Start quits;
// Select switches to BoxScene.
class PatternScene final : public Scene {
public:
    const char* name() const override { return "pattern"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    int ticks_ = 0;
};

}  // namespace fax::game
