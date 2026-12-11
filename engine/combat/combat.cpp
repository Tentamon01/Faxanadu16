#include "combat/combat.h"

#include <algorithm>

namespace fax {

int compute_damage(int attack, int defence) {
    return std::max(1, attack - defence);
}

bool hitbox_overlaps(const Hitbox& hit, const math::Rect& target) {
    return hit.damage > 0 && hit.rect.intersects(target);
}

void MeleeAttack::start(int duration, int active_from, int active_to) {
    duration_ = std::max(1, duration);
    active_from_ = std::max(0, active_from);
    active_to_ = std::min(duration_, active_to);
    elapsed_ = 0;
    running_ = true;
}

void MeleeAttack::tick() {
    if (!running_) return;
    ++elapsed_;
    if (elapsed_ >= duration_) {
        running_ = false;
        elapsed_ = 0;
    }
}

void Projectile::update(const Tilemap& map) {
    if (!alive) return;
    if (--ticks_left <= 0) {
        alive = false;
        return;
    }
    const MoveResult result = move_box(map, pos, shape, vx, 0, true);
    if (result.blocked_x) alive = false;
}

void EnemyShot::update(const Tilemap& map) {
    if (!alive) return;
    if (--ticks_left <= 0) {
        alive = false;
        return;
    }
    vy += gravity;
    const MoveResult result = move_box(map, pos, shape, vx, vy, true);
    if (result.blocked_x || result.blocked_y) alive = false;
}

}  // namespace fax
