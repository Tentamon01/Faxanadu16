#pragma once

#include "anim/animation.h"
#include "core/scene.h"
#include "gfx/camera.h"
#include "resources/content_loader.h"
#include "world/area_walker.h"

namespace fax::game {

// Walking the first playable section: content/world/maps, starting in the town.
// Arrows move, Z jumps, Up in a doorway goes through it, Up beside a person talks, Escape quits.
// Town doors have house fronts; other doors are placeholder frames with a sign above them.
//
// Throws std::runtime_error if content fails to load.
class WorldScene final : public Scene {
public:
    WorldScene(int view_width, int view_height, const std::string& start_map = "content/world/maps/town.json");

    const char* name() const override { return "world"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    void reset_camera();
    void follow_player();

    int view_width_;
    int view_height_;
    HeroLook look_;
    AreaWalker walker_;
    AnimationPlayer anim_;
    Camera camera_;
    int seen_changes_ = 0;
    long long ticks_ = 0;
};

}  // namespace fax::game
