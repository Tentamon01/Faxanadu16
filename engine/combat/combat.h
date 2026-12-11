#pragma once

#include <algorithm>

#include "math/fixed.h"
#include "math/rect.h"
#include "physics/tile_move.h"
#include "world/tilemap.h"

namespace fax {

// Hit points for a player or an enemy.
struct Health {
    int max = 1;
    int current = 1;

    bool alive() const { return current > 0; }
    void reset() { current = max; }
    // Removes up to `amount` hit points and returns how many were actually removed.
    int take(int amount) {
        if (!alive() || amount <= 0) return 0;
        const int taken = std::min(amount, current);
        current -= taken;
        return taken;
    }
};

// Damage for a connecting hit: attack minus defence, never less than 1.
int compute_damage(int attack, int defence);

// Counts down in logic ticks. Used for invulnerability and hurt states.
class Timer {
public:
    void start(int ticks) { left_ = ticks < 0 ? 0 : ticks; }
    void tick() {
        if (left_ > 0) --left_;
    }
    bool active() const { return left_ > 0; }
    int left() const { return left_; }

private:
    int left_ = 0;
};

// Something that can hurt: a melee swing or a projectile body.
// Knockback is signed: the sign points away from the attacker.
struct Hitbox {
    math::Rect rect;
    int damage = 0;
    math::Coord knockback_x = 0;  // 1/16 px per tick
    math::Coord knockback_y = 0;
};

bool hitbox_overlaps(const Hitbox& hit, const math::Rect& target);

// A melee swing that is active for ticks [active_from, active_to) of `duration` ticks.
class MeleeAttack {
public:
    void start(int duration, int active_from, int active_to);
    void tick();
    bool in_progress() const { return running_; }
    bool active_now() const { return running_ && elapsed_ >= active_from_ && elapsed_ < active_to_; }

private:
    int duration_ = 0;
    int active_from_ = 0;
    int active_to_ = 0;
    int elapsed_ = 0;
    bool running_ = false;
};

// A flying attack body (magic). Moves horizontally and disappears on a wall or when its time runs out.
struct Projectile {
    Pos pos;
    BoxShape shape{0, 0, 8, 6};
    math::Coord vx = 0;
    int damage = 0;
    int ticks_left = 0;
    bool alive = false;
    int shot = 0;  // which spell picture shows it

    void update(const Tilemap& map);
    math::Rect rect() const { return box_at(pos, shape); }
    Hitbox hitbox() const { return Hitbox{rect(), damage, vx > 0 ? 32 : -32, 0}; }
};

// A shot fired by an enemy: it flies (straight, or in an arc if it has gravity) until it meets a wall, the hero or
// the end of its life.
struct EnemyShot {
    Pos pos;
    BoxShape shape{0, 0, 6, 6};
    math::Coord vx = 0;
    math::Coord vy = 0;
    int gravity = 0;
    int damage = 0;
    int ticks_left = 0;
    bool alive = false;

    void update(const Tilemap& map);
    math::Rect rect() const { return box_at(pos, shape); }
};

}  // namespace fax
