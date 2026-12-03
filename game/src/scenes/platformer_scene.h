#pragma once

#include <array>

#include "anim/animation.h"
#include "core/scene.h"
#include "gameplay/player_controller.h"
#include "gfx/camera.h"
#include "math/rect.h"
#include "resources/content_loader.h"

namespace fax::game {

// Milestone 3 test environment: a platformer character on content/test/maps/test_field.json.
// Controls: arrows move, Z (or Space) jumps, Down+Z drops through one-way platforms,
// Up on a ladder climbs, Jump while climbing jumps off. Falling into a hazard or out of
// the map respawns the character at the spawn point.
//
// Throws std::runtime_error if the content fails to load (the message names the file and field).
class PlatformerScene final : public Scene {
public:
    // `start_with_debug` turns the overlay on from the first frame (the --debug option).
    PlatformerScene(int view_width, int view_height, bool start_with_debug = false);

    const char* name() const override { return "platformer"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

    // Read-only state, used by tests.
    const PlayerController& player() const { return player_; }
    const Camera& camera() const { return camera_; }
    int respawn_count() const { return respawns_; }

private:
    void respawn();
    const AnimationClip* clip_for(PlayerState state) const;
    void draw_debug(Image& target, const FrameInfo& info) const;

    int view_width_;
    int view_height_;
    MapAsset map_;
    SpriteSheetAsset hero_;
    PlayerController player_;
    std::array<const AnimationClip*, 6> clips_{};  // indexed by PlayerState
    AnimationPlayer anim_;
    Camera camera_;

    int spawn_x_ = 0;
    int spawn_y_ = 0;
    bool debug_on_ = false;
    int respawns_ = 0;
    long long ticks_ = 0;
};

}  // namespace fax::game
