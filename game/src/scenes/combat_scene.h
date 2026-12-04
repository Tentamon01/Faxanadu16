#pragma once

#include <array>
#include <vector>

#include "anim/animation.h"
#include "combat/combat.h"
#include "core/scene.h"
#include "gameplay/enemy.h"
#include "gameplay/player_controller.h"
#include "gfx/camera.h"
#include "gfx/image.h"
#include "gfx/ui.h"
#include "math/rng.h"
#include "resources/content_loader.h"
#include "rpg/rpg.h"

namespace fax::game {

// Milestone 4 test room: the platformer hero against three enemy types and a boss.
// Controls: as the platformer, plus X (or J) for a melee swing and C (or K) for magic.
// Hit points, mana, attack and defence come from rank and equipment (content/test/rpg/rpg.json).
// Enter opens the status screen, V uses the first potion, Up at the shop door opens the shop.
// Mana returns one point every 2 seconds. Falling into a hazard or off the map costs
// a hit point and respawns the hero at the spawn point. When hit points reach zero the hero
// is restored to full at the spawn point. Enemies that are killed stay gone.
//
// Throws std::runtime_error if the content fails to load (the message names the file and field).
class CombatScene final : public Scene {
public:
    static constexpr int kPlayerInvulnTicks = 60;
    static constexpr int kHurtPoseTicks = 24;
    static constexpr int kPlayerKnockX = 48;
    static constexpr int kPlayerKnockY = -40;
    static constexpr int kManaRegenTicks = 120;
    static constexpr int kMeleeDuration = 16;
    static constexpr int kMeleeActiveFrom = 4;
    static constexpr int kMeleeActiveTo = 10;
    static constexpr int kMeleeKnockX = 32;
    static constexpr int kMeleeKnockY = -32;
    static constexpr int kMagicSpeed = 48;  // 1/16 px per tick (3 px)
    static constexpr int kMagicTicks = 60;

    // `start_with_debug` turns the overlay on from the first frame (the --debug option).
    CombatScene(int view_width, int view_height, bool start_with_debug = false);

    const char* name() const override { return "combat"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

    // Read-only state, used by tests.
    const PlayerController& player() const { return player_; }
    const Character& character() const { return character_; }
    const std::vector<Enemy>& enemies() const { return enemies_; }
    const std::vector<Projectile>& projectiles() const { return projectiles_; }
    int respawn_count() const { return respawns_; }
    int enemies_alive() const;

private:
    void respawn(bool costs_hit_point);
    void hurt_player(int damage, math::Coord knock_x, math::Coord knock_y);
    void resolve_melee(const InputState& input);
    void resolve_magic(const InputState& input);
    void update_enemies();
    void update_projectiles();
    void draw_enemy(Image& target, std::size_t index) const;
    void draw_hud(Image& target) const;
    math::Rect melee_rect() const;  // the sword's reach, in front of the hero
    void refresh_hero_art();
    void reward_if_defeated(const Enemy& enemy);
    void update_pickups();
    bool at_shop() const;
    void use_first_consumable();
    const AnimationClip* clip_for(PlayerState state) const;
    void draw_debug(Image& target, const FrameInfo& info) const;

    int view_width_;
    int view_height_;
    // A dropped item lying in the world.
    struct Pickup {
        Pos pos;
        math::Coord vy = 0;
        std::string item;
    };

    RpgData rpg_;
    ui::Art art_;  // for the menus
    Character character_;
    std::vector<Pickup> pickups_;
    math::Rng rng_{20261203u};
    EncounterAsset encounter_;
    MapAsset map_;
    HeroLook look_;
    SpriteSheet hero_sheet_;  // layers for the current equipment
    std::string worn_;
    AnimationPlayer attack_anim_;
    AnimationPlayer hurt_anim_;
    int hurt_ticks_ = 0;
    Image shop_;  // the building around the shop door
    Image campfire_;  // frames side by side
    PlayerController player_;
    std::array<const AnimationClip*, 6> clips_{};
    AnimationPlayer anim_;
    Camera camera_;

    std::vector<Enemy> enemies_;
    std::vector<SpriteSheetAsset> enemy_sheets_;  // parallel to enemies_
    std::vector<bool> swing_hit_;  // enemies already hit by the current swing
    std::vector<Projectile> projectiles_;
    MeleeAttack melee_;

    Timer player_invuln_;
    int mana_regen_ = 0;

    int spawn_x_ = 0;
    int spawn_y_ = 0;
    bool debug_on_ = false;
    int respawns_ = 0;
    long long ticks_ = 0;
};

}  // namespace fax::game
