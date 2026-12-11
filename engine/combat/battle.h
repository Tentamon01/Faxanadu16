#pragma once

#include <cstdint>
#include <set>
#include <optional>
#include <string>
#include <vector>

#include "combat/combat.h"
#include "gameplay/enemy.h"
#include "gameplay/player_controller.h"
#include "input/input_state.h"
#include "math/rng.h"
#include "resources/content_loader.h"
#include "rpg/rpg.h"

namespace fax {

// What a defeated enemy leaves: coins (the enemy's gold) and, from some, a loaf of bread. Nothing else.
enum class PickupKind : std::uint8_t { Coin, Bread };

struct Pickup {
    Pos pos;
    math::Coord vy = 0;
    PickupKind kind = PickupKind::Coin;
    int amount = 0;  // Coin: gold. Bread: percent of the hit point maximum it restores
    int age = 0;     // ticks lying there; it is gone after kLife
};

// Something that happened during the last update, for the view to show.
enum class BattleEventKind : std::uint8_t { EnemyHit, EnemyDefeated, SpellImpact, HeroHurt, PickupTaken };

struct BattleEvent {
    BattleEventKind kind = BattleEventKind::EnemyHit;
    int x = 0;       // world pixels
    int y = 0;
    int enemy = -1;  // EnemyHit and EnemyDefeated: index in enemies()
    int shot = 0;    // SpellImpact: which spell picture
    std::string item;  // PickupTaken: "coin" or "bread"
    int amount = 0;    // PickupTaken: gold gained, or hit points restored
};

// Fighting on one map of the world: the map's enemies, the hero's sword and magic, damage, drops and rewards.
// Logic only. Enemies return each time a map is entered, except a defeated boss.
//
// The combat test scene (game/src/scenes/combat_scene.cpp) still has its own copy of these rules, with the
// same numbers; change both, or move that scene onto this class.
class Battle {
public:
    static constexpr int kPlayerInvulnTicks = 60;
    static constexpr int kHurtPoseTicks = 24;
    static constexpr int kMeleeDuration = 16;
    static constexpr int kMeleeActiveFrom = 4;
    static constexpr int kMeleeActiveTo = 10;
    static constexpr int kManaRegenTicks = 120;
    static constexpr int kMagicSpeed = 48;
    static constexpr int kMagicTicks = 60;
    static constexpr int kCastDuration = 20;
    static constexpr int kCastRelease = 8;  // the spell leaves the hand this far into the cast
    static constexpr int kHeroHeight = 44;  // of the hero as drawn; the box that walks is shorter
    static constexpr int kPickupLife = 600;     // a coin or loaf is gone after ten seconds
    static constexpr int kScreenEdgeMargin = 120;  // enemies start at least this far in from a screen's sides
    static constexpr int kBreadMinPct = 10;     // a loaf restores 10 to 15 percent of the maximum
    static constexpr int kBreadMaxPct = 15;

    // What can be struck: as wide as the walking box, as tall as the picture.
    static math::Rect hero_body(const PlayerController& player);
    static math::Rect sword_box(const PlayerController& player, int reach);

    // Enters a map. With a `screen`, only the enemies that start inside it appear.
    void enter(const std::string& map_path, const MapAsset& map, const math::Rect* screen = nullptr);
    // The view has moved to another screen of the same map: the enemies there appear afresh (a defeated boss
    // stays away), and what lay on the old screen, and shots in flight, are gone.
    void enter_screen(const MapAsset& map, const math::Rect& screen);

    // One tick, after the player has moved. `reach` is the equipped weapon's reach in pixels.
    // Attack swings (not in a safe map, where the weapon stays sheathed), Magic casts, Item drinks the first
    // useful potion.
    void update(const InputState& input, const Tilemap& map, PlayerController& player, Character& hero,
                const RpgData& rpg, int reach);

    const std::vector<Enemy>& enemies() const { return enemies_; }
    const std::vector<Projectile>& projectiles() const { return projectiles_; }
    const std::vector<EnemyShot>& enemy_shots() const { return enemy_shots_; }
    const std::vector<Pickup>& pickups() const { return pickups_; }
    const std::vector<BattleEvent>& events() const { return events_; }  // from the last update
    bool swinging() const { return melee_.in_progress(); }
    // The sword's reach while it can strike, this tick.
    const std::optional<math::Rect>& sword_rect() const { return sword_rect_; }
    bool casting() const { return cast_ticks_ >= 0; }
    int cast_ticks() const { return cast_ticks_; }  // since the cast started
    int swing_ticks() const { return swing_ticks_; }  // since the swing started
    int hurt_ticks() const { return hurt_ticks_; }    // left in the hurt pose
    bool invulnerable() const { return invuln_.active(); }

private:
    void hurt(Character& hero, const RpgData& rpg, PlayerController& player, int damage, math::Coord kx,
              math::Coord ky);
    // Pays for the enemy at this index if it has just been defeated: experience now, coins and bread to pick up.
    void reward(std::size_t enemy, Character& hero);
    void spawn(const MapAsset& map, const math::Rect* screen);

    std::string map_path_;
    bool safe_ = false;  // the map's own
    std::vector<Enemy> enemies_;
    std::vector<bool> swing_hit_;
    std::vector<Projectile> projectiles_;
    std::vector<EnemyShot> enemy_shots_;
    std::vector<Pickup> pickups_;
    std::vector<BattleEvent> events_;
    std::set<std::string> defeated_bosses_;  // "<map path>/<enemy name>"
    MeleeAttack melee_;
    std::optional<math::Rect> sword_rect_;
    Timer invuln_;
    math::Rng rng_{20261203u};
    int swing_ticks_ = 0;
    int hurt_ticks_ = 0;
    int mana_regen_ = 0;
    int cast_ticks_ = -1;  // not casting
    bool has_screen_ = false;  // enemies stay on the screen they belong to
    math::Rect screen_{};
};

}  // namespace fax
