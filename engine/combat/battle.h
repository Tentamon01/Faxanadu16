#pragma once

#include <cstdint>
#include <set>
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

// A dropped item lying in the world.
struct Pickup {
    Pos pos;
    math::Coord vy = 0;
    std::string item;
};

// Something that happened during the last update, for the view to show.
enum class BattleEventKind : std::uint8_t { EnemyHit, EnemyDefeated, SpellImpact, HeroHurt, PickupTaken };

struct BattleEvent {
    BattleEventKind kind = BattleEventKind::EnemyHit;
    int x = 0;       // world pixels
    int y = 0;
    int enemy = -1;  // EnemyHit and EnemyDefeated: index in enemies()
    int shot = 0;    // SpellImpact: which spell picture
    std::string item;  // PickupTaken: what was taken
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

    // What can be struck: as wide as the walking box, as tall as the picture.
    static math::Rect hero_body(const PlayerController& player);
    static math::Rect sword_box(const PlayerController& player, int reach);

    void enter(const std::string& map_path, const MapAsset& map);

    // One tick, after the player has moved. `reach` is the equipped weapon's reach in pixels.
    // Attack swings (not in a safe map, where the weapon stays sheathed), Magic casts, Item drinks the first
    // useful potion.
    void update(const InputState& input, const Tilemap& map, PlayerController& player, Character& hero,
                const RpgData& rpg, int reach);

    const std::vector<Enemy>& enemies() const { return enemies_; }
    const std::vector<Projectile>& projectiles() const { return projectiles_; }
    const std::vector<Pickup>& pickups() const { return pickups_; }
    const std::vector<BattleEvent>& events() const { return events_; }  // from the last update
    bool swinging() const { return melee_.in_progress(); }
    bool casting() const { return cast_ticks_ >= 0; }
    int cast_ticks() const { return cast_ticks_; }  // since the cast started
    int swing_ticks() const { return swing_ticks_; }  // since the swing started
    int hurt_ticks() const { return hurt_ticks_; }    // left in the hurt pose
    bool invulnerable() const { return invuln_.active(); }

private:
    void hurt(Character& hero, const RpgData& rpg, PlayerController& player, int damage, math::Coord kx,
              math::Coord ky);
    // Pays for the enemy at this index if it has just been defeated.
    void reward(std::size_t enemy, Character& hero);

    std::string map_path_;
    bool safe_ = false;  // the map's own
    std::vector<Enemy> enemies_;
    std::vector<bool> swing_hit_;
    std::vector<Projectile> projectiles_;
    std::vector<Pickup> pickups_;
    std::vector<BattleEvent> events_;
    std::set<std::string> defeated_bosses_;  // "<map path>/<enemy name>"
    MeleeAttack melee_;
    Timer invuln_;
    math::Rng rng_{20261203u};
    int swing_ticks_ = 0;
    int hurt_ticks_ = 0;
    int mana_regen_ = 0;
    int cast_ticks_ = -1;  // not casting
};

}  // namespace fax
