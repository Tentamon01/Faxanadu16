#pragma once

#include <cstdint>
#include <memory>
#include <optional>
#include <string>
#include <vector>

#include "combat/combat.h"
#include "physics/tile_move.h"
#include "world/tilemap.h"

namespace fax {

// How an enemy moves and strikes. Every kind uses the same states (patrol, chase, windup as the tell, attack,
// recover); what differs is what it does in them.
//   walker   patrols, chases, then strikes in melee (a flyer if gravity is 0)
//   charger  winds up, then rushes in a line until a wall or the end of the rush
//   hopper   jumps at the hero in arcs; hurts by touch only
//   swooper  hovers at its height, then dives at where the hero was and climbs back
//   shooter  keeps its distance and fires shots (straight, aimed or lobbed)
enum class Behaviour : std::uint8_t { Walker, Charger, Hopper, Swooper, Shooter };

// One thing a boss (or any enemy with a `moves` list) can do. It picks a move that fits the phase and the distance
// to the hero, shows its windup, does it, then recovers.
//   strike  swings the hitbox where it stands
//   charge  rushes forward at `speed`, swinging, until a wall or the end of `active`
//   leap    jumps toward the hero (`lift` up, `speed` across) and swings on the way; ends when it lands
//   fire    fires `count` shots in a fan (the shot_* settings of the enemy)
//   wave    sends a shockwave along the floor, both ways if `count` is 2 or more
//   summon  calls `count` of the enemy's `minion`
enum class MoveKind : std::uint8_t { Strike, Charge, Leap, Fire, Wave, Summon };

struct BossMove {
    std::string name = "move";
    MoveKind kind = MoveKind::Strike;
    int phase = 0;          // 0 any phase, 1 only before phase 2, 2 only in phase 2
    int windup = 30;        // ticks of warning
    int active = 12;        // ticks it lasts (a leap ends when it lands)
    int recover = 30;       // ticks of rest afterwards
    int min_range = 0;      // chosen only when the hero is at least this far away sideways (pixels)...
    int max_range = 9999;   // ...and at most this far
    int speed = 60;         // charge, leap and wave speed
    int lift = 120;         // leap takeoff speed
    int damage_bonus = 0;   // added to attack_power
    int count = 1;          // shots, waves or minions
};

// Enemy values from a faxanadu.enemy file. Speeds are 1/16 px per tick; times are logic ticks;
// ranges are whole pixels. `hitbox` offsets are relative to the collision box's top-left corner
// and mirror when the enemy faces left.
struct EnemyTuning {
    std::string name = "enemy";
    std::string sprite;  // sprite sheet path with "move" and "attack" clips; empty = no art
    BoxShape box{0, 0, 12, 14};
    BoxShape hitbox{12, 2, 10, 10};
    int body_width = 0;   // what blows and the hero meet, standing on the middle of the box's floor;
    int body_height = 0;  // 0: the box itself
    int max_hp = 3;
    int experience = 0;       // awarded to the player on defeat
    int gold = 0;
    std::string drop;         // the combat test scene only: an item left behind
    int drop_chance_pct = 0;  // ...with this chance
    int bread_chance_pct = 0; // the world: a loaf of bread is left beside the coins with this chance
    int defence = 0;
    int attack_power = 2;
    int contact_damage = 1;   // damage when the player's box touches this enemy
    int patrol_speed = 12;
    int chase_speed = 24;
    int gravity = 10;         // 0 means a flying enemy
    int max_fall_speed = 200;
    int aggro_range = 96;     // starts chasing when the player is this close (both axes)
    int attack_range = 18;    // gap between the boxes that starts an attack
    int windup_ticks = 20;
    int attack_ticks = 8;     // the hitbox is active for this long
    int recover_ticks = 30;
    int hurt_ticks = 12;
    int invuln_ticks = 18;    // ignores hits for this long after being hit
    int knockback_x = 40;
    int knockback_y = -48;
    bool boss = false;
    int phase2_hp = 0;        // boss: phase 2 starts at or below this hit point total (0 = none)
    int phase2_speed_pct = 100;
    int phase2_attack_bonus = 0;

    Behaviour behaviour = Behaviour::Walker;
    int charge_speed = 64;   // charger: speed of the rush
    int hop_speed = 112;     // hopper: takeoff speed (the jump rises v * v / (2 * gravity) in 1/16 px)
    int hop_ticks = 50;      // hopper: rest between hops
    int swoop_speed = 56;    // swooper: speed of the dive
    int keep_distance = 0;   // shooter: backs away when the hero is nearer than this
    int shot_speed = 40;     // shooter: speed of its shots
    int shot_ticks = 120;    // ...how long they fly
    int shot_lift = 0;       // ...upward speed at the start (a lob)
    int shot_gravity = 0;    // ...pull on the shot each tick (a lob)
    bool shot_aim = false;   // ...fired at the hero rather than straight ahead
    int shot_size = 6;       // ...width and height in pixels

    std::vector<BossMove> moves;                 // when not empty, the enemy fights with these instead of its behaviour
    bool armoured = false;                       // hits hurt but never stagger or push it
    std::shared_ptr<const EnemyTuning> minion;   // what a summon move calls
    int max_minions = 3;                         // a summon does nothing while this many are alive
};

enum class EnemyState : std::uint8_t { Patrol, Chase, Windup, Attack, Recover, Hurt, Dead };

// One enemy: patrols until the player is near, chases, winds up, swings, recovers.
// Logic only. The scene draws it and decides what contact means.
class Enemy {
public:
    Enemy(EnemyTuning tuning, int x_px, int y_px);

    // One logic tick. `player` is the player's collision box in pixels.
    void update(const Tilemap& map, const math::Rect& player);

    // Keeps the collision box inside `area` (a patroller turns back at the edge).
    void confine(const math::Rect& area);

    // Applies a hit if it overlaps and the enemy is not invulnerable. Returns true if it landed.
    bool take_hit(const Hitbox& hit);
    math::Rect body() const;  // the part that can be struck, sized to the picture

    bool alive() const { return state_ != EnemyState::Dead; }
    bool attack_active() const { return state_ == EnemyState::Attack; }
    // The blow that strikes in melee. A shooter's attack is its shot, which flies on its own.
    bool melee_active() const;
    std::optional<EnemyShot> take_shot();  // shots fired this tick, one per call, until none
    int take_summons();                    // minions called this tick, once
    const BossMove* current_move() const;  // the move in progress, or null
    Hitbox attack_hitbox() const;  // meaningful while attack_active()
    math::Rect box() const { return box_at(pos_, tuning_.box); }

    const EnemyTuning& tuning() const { return tuning_; }
    const Health& health() const { return health_; }
    EnemyState state() const { return state_; }
    int state_age() const { return state_age_; }  // updates since the state began, for animation
    Pos position() const { return pos_; }
    bool facing_left() const { return facing_left_; }
    bool phase2() const { return phase2_; }
    bool invulnerable() const { return invuln_.active(); }

private:
    void advance_timed_state(bool aggro);
    void enter(EnemyState next);

    EnemyTuning tuning_;
    Pos pos_;
    Health health_;
    EnemyState state_ = EnemyState::Patrol;
    int state_age_ = 0;
    Timer timer_;
    Timer invuln_;
    math::Coord vx_ = 0;
    math::Coord vy_ = 0;
    math::Coord home_y_ = 0;      // swooper: the height it hovers at
    math::Coord hop_vx_ = 0;      // hopper: sideways speed of the hop in the air
    math::Coord dive_vx_ = 0;     // swooper: the dive, fixed when it begins
    math::Coord dive_vy_ = 0;
    int hop_wait_ = 0;
    int aim_dx_ = 0;              // where the hero was when the windup began
    int aim_dy_ = 0;
    bool fired_ = false;
    bool retreat_blocked_ = false;
    std::vector<EnemyShot> shots_;
    int summons_ = 0;
    int move_ = -1;               // index in tuning_.moves of the move in progress
    int last_move_ = -1;
    int windup_len() const;
    int pick_move(int distance) const;
    bool facing_left_ = false;
    bool on_ground_ = false;
    bool phase2_ = false;
};

}  // namespace fax
