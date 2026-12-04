#pragma once

#include <map>

#include "anim/animation.h"
#include "combat/battle.h"
#include "core/scene.h"
#include "gfx/camera.h"
#include "gfx/particles.h"
#include "resources/content_loader.h"
#include "rpg/rpg.h"
#include "world/area_walker.h"

namespace fax::game {

// Walking the first playable section: content/world/maps, starting in the town.
// Arrows move, Z jumps, Up in a doorway goes through it, Up beside a person talks, Escape quits.
// X swings, C casts, V drinks a potion. A defeated hero wakes at the start map, restored, keeping gold and items.
// Enter opens items and equipment. Shopkeepers and the healer offer their service when their talk ends.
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
    void refresh_hero_art();
    void load_enemy_art();
    void draw_pickups(Image& target) const;
    void draw_enemies(Image& target, bool flying) const;  // flying ones are drawn over the hero
    void draw_shots(Image& target) const;
    void draw_status(Image& target) const;
    void start_ambience();
    void draw_props(Image& target, bool front) const;
    void draw_light(Image& target) const;

    int view_width_;
    int view_height_;
    HeroLook look_;
    RpgData rpg_;
    Character character_;
    SpriteSheet hero_sheet_;  // layers for the current equipment
    std::string worn_;
    std::string start_map_;
    Battle battle_;
    std::map<std::string, SpriteSheetAsset> enemy_art_;  // by sheet path
    int wake_ticks_ = 0;                                 // message after being defeated
    AreaWalker walker_;
    AnimationPlayer anim_;
    Camera camera_;
    Particles particles_;
    Ambience ambience_;
    int seen_changes_ = 0;
    long long ticks_ = 0;
};

}  // namespace fax::game
