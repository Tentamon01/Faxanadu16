#pragma once

#include <string>
#include <vector>

#include "anim/animation.h"
#include "core/scene.h"
#include "gfx/image.h"
#include "resources/content_loader.h"

namespace fax::game {

// Art comparison scene, not gameplay. One composition drawn with the candidate art
// (content/showcase) or the current production art (content/test); Tab switches.
// Left/Right walk, X attack, C hero damage, Z enemy attack, V enemy damage, Escape quits.
class ShowcaseScene final : public Scene {
public:
    explicit ShowcaseScene(bool start_with_old_art);

    const char* name() const override { return "showcase"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    struct Layer {
        Image image;
        int parallax_num = 0;
        int parallax_den = 1;
        int y = 0;
        int drift_ticks = 0;  // 0: still; otherwise one pixel of drift every this many ticks
    };
    struct Actor {
        SpriteSheetAsset art;
        AnimationPlayer anim;
        int half_width = 0;  // from the cell's left edge to the body centre, facing right
        void play(const char* clip, const char* fallback);
    };
    struct ArtSet {
        std::vector<Layer> layers;
        Layer front;  // drawn over the actors; may be empty
        Image building;
        Image ground;
        Image object;
        int object_frame_width = 0;
        Actor hero;
        Actor enemy;
    };

    static void load_set(ArtSet& set, bool old_art);
    void draw_ground(Image& target, const ArtSet& set) const;

    ArtSet new_;
    ArtSet old_;
    bool show_old_ = false;
    int hero_x_ = 262;
    bool hero_left_ = false;
    long long ticks_ = 0;
};

}  // namespace fax::game
