#include "gameplay/enemy.h"

#include <algorithm>
#include <cstdlib>
#include <utility>

namespace fax {

namespace {

int sign_of(int value) {
    return (value > 0) - (value < 0);
}

math::Coord approach(math::Coord value, math::Coord target, math::Coord step) {
    if (value < target) return std::min(value + step, target);
    if (value > target) return std::max(value - step, target);
    return value;
}

}  // namespace

Enemy::Enemy(EnemyTuning tuning, int x_px, int y_px) : tuning_(std::move(tuning)) {
    pos_.x = math::pixels_to_coord(x_px);
    pos_.y = math::pixels_to_coord(y_px);
    health_.max = tuning_.max_hp;
    health_.reset();
}

Hitbox Enemy::attack_hitbox() const {
    const math::Rect me = box();
    const BoxShape& hb = tuning_.hitbox;
    Hitbox out;
    out.rect.x = facing_left_ ? me.x + me.w - hb.offset_x - hb.width : me.x + hb.offset_x;
    out.rect.y = me.y + hb.offset_y;
    out.rect.w = hb.width;
    out.rect.h = hb.height;
    out.damage = tuning_.attack_power + (phase2_ ? tuning_.phase2_attack_bonus : 0);
    out.knockback_x = facing_left_ ? -tuning_.knockback_x : tuning_.knockback_x;
    out.knockback_y = tuning_.knockback_y;
    return out;
}

void Enemy::enter(EnemyState next) {
    state_ = next;
    state_age_ = 0;
}

math::Rect Enemy::body() const {
    const math::Rect me = box();
    const int w = tuning_.body_width > 0 ? tuning_.body_width : me.w;
    const int h = tuning_.body_height > 0 ? tuning_.body_height : me.h;
    return math::Rect{me.x + (me.w - w) / 2, me.y + me.h - h, w, h};
}

void Enemy::confine(const math::Rect& area) {
    if (!alive()) return;
    const math::Rect b = box();
    int dx = 0, dy = 0;
    if (b.x < area.x) dx = area.x - b.x;
    if (b.right() > area.right()) dx = area.right() - b.right();
    if (b.y < area.y) dy = area.y - b.y;
    if (b.bottom() > area.bottom()) dy = area.bottom() - b.bottom();
    if (dx == 0 && dy == 0) return;
    pos_.x += math::pixels_to_coord(dx);
    pos_.y += math::pixels_to_coord(dy);
    if (dx != 0) {
        vx_ = 0;
        if (state_ == EnemyState::Patrol) facing_left_ = dx < 0;  // turn back from the edge
    }
    if (dy != 0) vy_ = 0;
}

bool Enemy::take_hit(const Hitbox& hit) {
    if (!alive() || invuln_.active() || !hitbox_overlaps(hit, body())) return false;

    health_.take(compute_damage(hit.damage, tuning_.defence));
    invuln_.start(tuning_.invuln_ticks);
    if (!health_.alive()) {
        enter(EnemyState::Dead);
        return true;
    }
    if (tuning_.boss && tuning_.phase2_hp > 0 && health_.current <= tuning_.phase2_hp) phase2_ = true;

    enter(EnemyState::Hurt);
    timer_.start(tuning_.hurt_ticks);
    vx_ = hit.knockback_x;
    vy_ = hit.knockback_y;
    on_ground_ = false;
    return true;
}

// Ends a timed state (windup, attack, recover, hurt) when its timer runs out.
void Enemy::advance_timed_state(bool aggro) {
    switch (state_) {
        case EnemyState::Windup:
            enter(EnemyState::Attack);
            timer_.start(tuning_.attack_ticks);
            break;
        case EnemyState::Attack:
            enter(EnemyState::Recover);
            timer_.start(tuning_.recover_ticks);
            break;
        case EnemyState::Recover:
        case EnemyState::Hurt:
            enter(aggro ? EnemyState::Chase : EnemyState::Patrol);
            break;
        default:
            break;
    }
}

void Enemy::update(const Tilemap& map, const math::Rect& player) {
    if (!alive()) return;
    invuln_.tick();
    ++state_age_;

    const math::Rect me = box();
    const int dx = (player.x + player.w / 2) - (me.x + me.w / 2);
    const int dy = (player.y + player.h / 2) - (me.y + me.h / 2);
    const bool flying = tuning_.gravity == 0;
    const bool aggro = std::abs(dx) <= tuning_.aggro_range && std::abs(dy) <= tuning_.aggro_range;
    const int speed_pct = phase2_ ? tuning_.phase2_speed_pct : 100;

    if (state_ == EnemyState::Patrol && aggro) enter(EnemyState::Chase);
    if (state_ == EnemyState::Chase && !aggro) enter(EnemyState::Patrol);

    if (state_ == EnemyState::Windup || state_ == EnemyState::Attack || state_ == EnemyState::Recover ||
        state_ == EnemyState::Hurt) {
        timer_.tick();
        if (!timer_.active()) advance_timed_state(aggro);
    }

    math::Coord target_vx = 0;
    math::Coord target_vy = 0;
    bool steer_y = false;

    switch (state_) {
        case EnemyState::Patrol:
            target_vx = (facing_left_ ? -1 : 1) * tuning_.patrol_speed;
            break;
        case EnemyState::Chase: {
            if (dx != 0) facing_left_ = dx < 0;
            const int gap = std::abs(dx) - (me.w + player.w) / 2;
            if (gap <= tuning_.attack_range && std::abs(dy) <= 24) {
                enter(EnemyState::Windup);
                timer_.start(tuning_.windup_ticks);
                break;
            }
            target_vx = sign_of(dx) * tuning_.chase_speed * speed_pct / 100;
            if (flying) {
                steer_y = true;
                target_vy = (std::abs(dy) > 4 ? sign_of(dy) : 0) * tuning_.chase_speed * speed_pct / 200;
            }
            break;
        }
        case EnemyState::Windup:
            if (dx != 0) facing_left_ = dx < 0;
            break;
        case EnemyState::Attack:
        case EnemyState::Recover:
        case EnemyState::Hurt:
        case EnemyState::Dead:
            break;
    }

    if (state_ == EnemyState::Hurt) {
        vx_ = approach(vx_, 0, 2);
    } else {
        vx_ = target_vx;
    }

    if (flying) {
        if (state_ == EnemyState::Hurt) {
            vy_ = approach(vy_, 0, 2);
        } else if (steer_y) {
            vy_ = target_vy;
        } else {
            vy_ = approach(vy_, 0, 4);
        }
    } else {
        vy_ = std::min(vy_ + tuning_.gravity, tuning_.max_fall_speed);
    }

    const MoveResult move = move_box(map, pos_, tuning_.box, vx_, vy_, false);
    if (move.blocked_x) {
        if (state_ == EnemyState::Patrol) facing_left_ = !facing_left_;  // turn around at a wall
        vx_ = 0;
    }
    if (move.blocked_y) vy_ = 0;
    on_ground_ = is_standing(map, pos_, tuning_.box, false);

    // Patrolling ground enemies turn around at a ledge.
    if (state_ == EnemyState::Patrol && on_ground_ && !flying) {
        Pos ahead = pos_;
        ahead.x += math::pixels_to_coord((facing_left_ ? -1 : 1) * tuning_.box.width);
        if (!is_standing(map, ahead, tuning_.box, false)) facing_left_ = !facing_left_;
    }

    // Anything that falls out of the map is gone.
    if (box().y > map.pixel_height() + 64) {
        health_.current = 0;
        enter(EnemyState::Dead);
    }
}

}  // namespace fax
