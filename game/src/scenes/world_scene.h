#pragma once

#include <map>

#include "anim/animation.h"
#include "combat/battle.h"
#include "core/scene.h"
#include "gfx/camera.h"
#include "gfx/particles.h"
#include "gfx/ui.h"
#include "input/editor_input.h"
#include "input/key_bindings.h"
#include "math/rng.h"
#include "resources/content_loader.h"
#include "rpg/hero_edit.h"
#include "rpg/rpg.h"
#include "rpg/save_game.h"
#include "world/world_state.h"
#include "world/area_walker.h"

namespace fax::game {

// Walking the first playable section: content/world/maps, starting in the town.
// Arrows move, Z jumps, Up in a doorway goes through it, Up beside a person talks, Escape quits.
// X swings, C casts, V drinks a potion. A defeated hero wakes at the start map, restored, keeping gold and items.
// In safe maps (the town and its houses) the weapon is sheathed and X does nothing; it is also put away on
// ladders, where the hero is seen from behind and the climbing moves only while the hero does.
// Enter opens items and equipment, F2 the controls, F3 the hero editor. Shopkeepers and the healer offer their service when their talk ends.
// Town doors have house fronts; other doors are placeholder frames with a sign above them.
// A new place shows its name for a moment; talk appears in a box at the top with the speaker's portrait.
// Fighting throws sparks: struck bodies flash, defeated ones dissolve, spells trail and burst, and a boss
// has a health bar of its own and glows red in its second phase.
//
// Throws std::runtime_error if content fails to load.
class WorldScene final : public Scene {
public:
    WorldScene(int view_width, int view_height, const std::string& start_map = "content/world/maps/town.json",
               KeyboardSetup* keyboard = nullptr,  // without one the keys cannot be changed
               EditorDevice* editor = nullptr,    // without one there is no editor
               std::string source_dir = {},       // the project folder, so that edits outlive a rebuild
               std::string save_path = {},        // where the church writes the book; empty: no saving
               bool continue_game = true);        // wake at the saved church when there is a save

    const char* name() const override { return "world"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    // The small fireball where an enemy was defeated.
    struct Blast {
        int x = 0;  // world pixels, the middle
        int y = 0;
        int radius = 6;
        int age = 0;
        int life = 12;
    };

    // A word rising from where something was gained.
    struct Floating {
        std::string text;
        int x = 0;  // world pixels, the middle of the words
        int y = 0;
        int age = 0;
    };

    void reset_camera();
    void follow_player();
    void enter_screen();  // the view has flipped: this screen's enemies appear afresh
    void open_editor(SceneCommands& commands);
    bool save_hero_sheet(const HeroSheet& sheet, bool restart, std::string& error);
    void refresh_hero_art();
    void load_enemy_art();
    void draw_pickups(Image& target) const;
    void draw_enemies(Image& target, bool flying) const;  // flying ones are drawn over the hero
    void draw_shots(Image& target) const;
    void draw_status(Image& target) const;
    void draw_boxes(Image& target) const;  // F1: what can strike and be struck
    void meet_priest();
    void draw_banner(Image& target, const std::string& text, int y, int alpha) const;
    void draw_speech(Image& target, const MapNpc& speaker) const;
    void draw_prompt(Image& target, const std::string& label) const;
    void start_ambience();
    void draw_props(Image& target, bool front) const;
    void draw_light(Image& target) const;
    void show_events();   // sparks and the like for what the battle did this tick
    void age_effects();   // spell trails, a boss's embers, dissolving bodies
    void draw_boss_bar(Image& target) const;
    void draw_floating(Image& target) const;
    void draw_blasts(Image& target) const;
    void draw_enemy_shots(Image& target) const;
    void draw_chests(Image& target) const;
    void use_secrets(const InputState& input);
    Color spell_light(int shot) const;

    int view_width_;
    int view_height_;
    KeyboardSetup* keyboard_;
    EditorDevice* editor_;
    std::string source_dir_;
    HeroLook look_;
    ui::Art art_;
    std::vector<Color> shot_light_;  // by spell picture row
    RpgData rpg_;
    Character character_;
    SpriteSheet hero_sheet_;       // layers for the current equipment, facing right
    SpriteSheet hero_sheet_left_;  // the same facing left, still to be mirrored
    SpriteSheet hero_sheathed_;       // both again with the weapon put away
    SpriteSheet hero_sheathed_left_;
    SpriteSheet hero_behind_;  // on a ladder; never mirrored
    std::string worn_;
    std::string start_map_;
    std::string save_path_;
    std::string saved_map_;  // the church that last wrote the book; empty: none yet
    Battle battle_;
    std::map<std::string, SpriteSheetAsset> enemy_art_;  // by sheet path
    std::vector<Floating> floating_;
    std::vector<Blast> blasts_;
    math::Rng effects_rng_{9001};  // for looks only, never the game's dice
    bool show_boxes_ = false;
    bool boss_raged_ = false;      // the second phase has been announced
    WorldState world_;             // chests opened, walls broken
    std::string notice_;           // a message under the place name
    int notice_ticks_ = 0;
    int arrival_ticks_ = 0;                              // the place name is showing
    bool menu_open_ = false;                             // a menu covers the screen: no HUD under it
    AreaWalker walker_;
    AnimationPlayer anim_;
    Camera camera_;
    Particles particles_;
    Ambience ambience_;
    int seen_changes_ = 0;
    long long ticks_ = 0;
};

}  // namespace fax::game
