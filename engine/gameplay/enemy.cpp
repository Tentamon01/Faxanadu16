#include "gameplay/enemy.h"

#include <algorithm>
#include <cmath>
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
    home_y_ = pos_.y;
    hop_wait_ = tuning_.hop_ticks / 2;  // the first hop does not wait for a whole rest
}

std::optional<EnemyShot> Enemy::take_shot() {
    std::optional<EnemyShot> out;
    out.swap(shot_);
    return out;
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
    if (next != EnemyState::Attack) dive_vx_ = dive_vy_ = 0;
    if (next == EnemyState::Windup) fired_ = false;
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

    const Behaviour kind = tuning_.behaviour;
    const math::Rect me = box();
    const int dx = (player.x + player.w / 2) - (me.x + me.w / 2);
    const int dy = (player.y + player.h / 2) - (me.y + me.h / 2);
    const bool flying = tuning_.gravity == 0 || kind == Behaviour::Swooper;
    const bool aggro = std::abs(dx) <= tuning_.aggro_range && std::abs(dy) <= tuning_.aggro_range;
    const int speed_pct = phase2_ ? tuning_.phase2_speed_pct : 100;
    const auto normalised = [](int x, int y, int speed, math::Coord& out_x, math::Coord& out_y) {
        const int length = std::max(1, static_cast<int>(std::sqrt(static_cast<double>(x * x + y * y))));
        out_x = x * speed / length;
        out_y = y * speed / length;
    };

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
    const auto begin_windup = [&] {
        enter(EnemyState::Windup);
        timer_.start(tuning_.windup_ticks);
        aim_dx_ = dx;
        aim_dy_ = dy;
    };

    switch (state_) {
        case EnemyState::Patrol:
            target_vx = (facing_left_ ? -1 : 1) * tuning_.patrol_speed;
            break;
        case EnemyState::Chase: {
            if (dx != 0) facing_left_ = dx < 0;
            const int gap = std::abs(dx) - (me.w + player.w) / 2;
            if (kind == Behaviour::Hopper) {
                target_vx = 0;  // hops, set below
            } else if (kind == Behaviour::Swooper) {
                if (std::abs(dx) <= tuning_.attack_range && dy > 8) {
                    begin_windup();
                    break;
                }
                target_vx = sign_of(dx) * tuning_.chase_speed * speed_pct / 100;
            } else if (kind == Behaviour::Shooter) {
                if (std::abs(dx) < tuning_.keep_distance && !retreat_blocked_) {
                    target_vx = -sign_of(dx) * tuning_.chase_speed * speed_pct / 100;  // backs away
                } else if (gap <= tuning_.attack_range && std::abs(dy) <= 48) {
                    begin_windup();
                    break;
                } else {
                    target_vx = sign_of(dx) * tuning_.chase_speed * speed_pct / 100;
                }
                if (std::abs(dx) >= tuning_.keep_distance) retreat_blocked_ = false;
            } else {
                if (gap <= tuning_.attack_range && std::abs(dy) <= 24) {
                    begin_windup();
                    break;
                }
                target_vx = sign_of(dx) * tuning_.chase_speed * speed_pct / 100;
            }
            if (flying && kind != Behaviour::Swooper) {
                steer_y = true;
                target_vy = (std::abs(dy) > 4 ? sign_of(dy) : 0) * tuning_.chase_speed * speed_pct / 200;
            }
            break;
        }
        case EnemyState::Windup:
            if (dx != 0) facing_left_ = dx < 0;
            break;
        case EnemyState::Attack:
            if (kind == Behaviour::Charger) {
                target_vx = (facing_left_ ? -1 : 1) * tuning_.charge_speed * speed_pct / 100;
            } else if (kind == Behaviour::Swooper) {
                if (dive_vx_ == 0 && dive_vy_ == 0) {
                    normalised(aim_dx_, std::max(aim_dy_, 8), tuning_.swoop_speed * speed_pct / 100, dive_vx_, dive_vy_);
                }
                target_vx = dive_vx_;
                target_vy = dive_vy_;
                steer_y = true;
            } else if (kind == Behaviour::Shooter && !fired_) {
                fired_ = true;
                EnemyShot shot;
                const int size = std::max(2, tuning_.shot_size);
                shot.shape = BoxShape{0, 0, size, size};
                const int muzzle_x = facing_left_ ? me.x - 1 : me.right() + 1;
                const int muzzle_y = me.y + tuning_.hitbox.offset_y + tuning_.hitbox.height / 2;
                shot.pos.x = math::pixels_to_coord(muzzle_x - size / 2);
                shot.pos.y = math::pixels_to_coord(muzzle_y - size / 2);
                if (tuning_.shot_aim) {
                    normalised(dx, dy, tuning_.shot_speed, shot.vx, shot.vy);
                } else {
                    shot.vx = (facing_left_ ? -1 : 1) * tuning_.shot_speed;
                    shot.vy = -tuning_.shot_lift;
                }
                shot.gravity = tuning_.shot_gravity;
                shot.damage = tuning_.attack_power + (phase2_ ? tuning_.phase2_attack_bonus : 0);
                shot.ticks_left = tuning_.shot_ticks;
                shot.alive = true;
                shot_ = shot;
            }
            break;
        case EnemyState::Recover:
        case EnemyState::Hurt:
        case EnemyState::Dead:
            break;
    }

    // A swooper holds its height: it drifts back to it from a dive, and climbs fast after one.
    if (kind == Behaviour::Swooper && state_ != EnemyState::Attack && state_ != EnemyState::Hurt) {
        const int off = math::coord_to_pixels(home_y_ - pos_.y);
        if (std::abs(off) > 2) {
            steer_y = true;
            target_vy = sign_of(off) * (state_ == EnemyState::Recover ? tuning_.swoop_speed / 2 : 12);
        }
    }

    // A hopper rests on the ground, then jumps; in the air it keeps the sideways speed of the jump.
    if (kind == Behaviour::Hopper && (state_ == EnemyState::Patrol || state_ == EnemyState::Chase)) {
        if (on_ground_) {
            target_vx = 0;
            if (--hop_wait_ <= 0) {
                const bool chasing = state_ == EnemyState::Chase;
                const int way = chasing ? (dx != 0 ? sign_of(dx) : 1) : (facing_left_ ? -1 : 1);
                hop_vx_ = way * (chasing ? tuning_.chase_speed : tuning_.patrol_speed) * speed_pct / 100;
                vy_ = -tuning_.hop_speed;
                hop_wait_ = tuning_.hop_ticks;
                on_ground_ = false;
                target_vx = hop_vx_;
            }
        } else {
            target_vx = hop_vx_;
        }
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
        if (state_ == EnemyState::Attack && kind == Behaviour::Charger) {  // a charge ends against a wall
            enter(EnemyState::Recover);
            timer_.start(tuning_.recover_ticks);
        }
        if (state_ == EnemyState::Chase && kind == Behaviour::Shooter) retreat_blocked_ = true;
        if (kind != Behaviour::Hopper || on_ground_) vx_ = 0;
        else hop_vx_ = 0;
    }
    if (move.blocked_y) {
        if (state_ == EnemyState::Attack && kind == Behaviour::Swooper) {  // a dive ends against the ground
            enter(EnemyState::Recover);
            timer_.start(tuning_.recover_ticks);
        }
        vy_ = 0;
    }
    on_ground_ = is_standing(map, pos_, tuning_.box, false);

    // Patrolling ground enemies turn around at a ledge (a hopper jumps off it).
    if (state_ == EnemyState::Patrol && on_ground_ && !flying && kind != Behaviour::Hopper) {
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
