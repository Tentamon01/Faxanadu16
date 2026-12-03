#pragma once

#include "anim/animation.h"
#include "core/scene.h"
#include "gfx/camera.h"
#include "math/fixed.h"
#include "math/rect.h"
#include "resources/content_loader.h"

namespace fax::game {

// Milestone 2 test environment: loads a map and a sprite sheet from content/test,
// scrolls a camera with a dead zone, draws parallax backgrounds and animated tiles,
// and shows a debug overlay (F1). The hero moves freely with the arrow keys and is
// stopped by solid tiles. Hazard tiles send it back to the spawn point.
//
// Throws std::runtime_error if the content fails to load (the message names the file and field).
class ScrollScene final : public Scene {
public:
    static constexpr int kHeroCellSize = 24;
    static constexpr int kHeroBoxX = 6;     // collision box offset inside the cell
    static constexpr int kHeroBoxY = 4;
    static constexpr int kHeroBoxW = 12;
    static constexpr int kHeroBoxH = 20;
    static constexpr int kSpeedPixelsPerUpdate = 2;

    // `start_with_debug` turns the overlay on from the first frame (the --debug option).
    ScrollScene(int view_width, int view_height, bool start_with_debug = false);

    const char* name() const override { return "scroll"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

    // Read-only state, used by tests.
    math::Rect hero_box() const;
    int hazard_hits() const { return hazard_hits_; }
    const Camera& camera() const { return camera_; }

private:
    void clamp_to_world();
    void reset_to_spawn();
    void draw_debug(Image& target, const FrameInfo& info) const;

    MapAsset map_;
    SpriteSheetAsset hero_;
    const AnimationClip* idle_ = nullptr;
    const AnimationClip* walk_ = nullptr;
    AnimationPlayer player_;
    Camera camera_;

    math::Coord x_ = 0;
    math::Coord y_ = 0;
    int spawn_x_ = 0;
    int spawn_y_ = 0;
    bool facing_left_ = false;
    bool debug_on_ = false;
    int hazard_hits_ = 0;
    long long ticks_ = 0;
};

}  // namespace fax::game
