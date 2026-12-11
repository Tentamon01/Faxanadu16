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
    if (shots_.empty()) return std::nullopt;
    EnemyShot out = shots_.front();
    shots_.erase(shots_.begin());
    return out;
}

int Enemy::take_summons() {
    const int n = summons_;
    summons_ = 0;
    return n;
}

const BossMove* Enemy::current_move() const {
    if (move_ < 0 || move_ >= static_cast<int>(tuning_.moves.size())) return nullptr;
    return &tuning_.moves[static_cast<std::size_t>(move_)];
}

bool Enemy::melee_active() const {
    if (state_ != EnemyState::Attack) return false;
    if (const BossMove* m = current_move()) {
        return m->kind == MoveKind::Strike || m->kind == MoveKind::Charge || m->kind == MoveKind::Leap;
    }
    return tuning_.behaviour != Behaviour::Shooter;
}

int Enemy::windup_len() const {
    const BossMove* m = current_move();
    return m ? m->windup : tuning_.windup_ticks;
}

// The next move that fits the phase and the distance, rotating through the list so that it varies.
int Enemy::pick_move(int distance) const {
    const int n = static_cast<int>(tuning_.moves.size());
    for (int i = 1; i <= n; ++i) {
        const int index = (last_move_ + i + n) % n;
        const BossMove& m = tuning_.moves[static_cast<std::size_t>(index)];
        if (m.phase != 0 && m.phase != (phase2_ ? 2 : 1)) continue;
        if (distance < m.min_range || distance > m.max_range) continue;
        if (m.kind == MoveKind::Summon && (!tuning_.minion || summons_ > 0)) continue;
        return index;
    }
    return -1;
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
    if (const BossMove* m = current_move()) out.damage += m->damage_bonus;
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

    if (tuning_.armoured) return true;  // it feels the blow but carries on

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
            timer_.start(current_move() ? current_move()->active : tuning_.attack_ticks);
            break;
        case EnemyState::Attack:
            enter(EnemyState::Recover);
            timer_.start(current_move() ? current_move()->recover : tuning_.recover_ticks);
            break;
        case EnemyState::Recover:
        case EnemyState::Hurt:
            move_ = -1;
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
        timer_.start(windup_len());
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
            if (!tuning_.moves.empty()) {
                const int pick = pick_move(std::abs(dx));
                if (pick >= 0) {
                    move_ = last_move_ = pick;
                    begin_windup();
                    break;
                }
                target_vx = sign_of(dx) * tuning_.chase_speed * speed_pct / 100;
            } else if (kind == Behaviour::Hopper) {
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
            if (const BossMove* mv = current_move()) {
                const int way = facing_left_ ? -1 : 1;
                const int damage = tuning_.attack_power + (phase2_ ? tuning_.phase2_attack_bonus : 0) + mv->damage_bonus;
                const int size = std::max(2, tuning_.shot_size);
                const auto make_shot = [&](math::Coord vx, math::Coord vy, int px, int py, int gravity) {
                    EnemyShot shot;
                    shot.shape = BoxShape{0, 0, size, size};
                    shot.pos.x = math::pixels_to_coord(px - size / 2);
                    shot.pos.y = math::pixels_to_coord(py - size / 2);
                    shot.vx = vx;
                    shot.vy = vy;
                    shot.gravity = gravity;
                    shot.damage = damage;
                    shot.ticks_left = tuning_.shot_ticks;
                    shot.alive = true;
                    shots_.push_back(shot);
                };
                if (mv->kind == MoveKind::Charge) {
                    target_vx = way * mv->speed * speed_pct / 100;
                } else if (mv->kind == MoveKind::Leap) {
                    if (!fired_) {
                        fired_ = true;
                        vy_ = -mv->lift;
                        hop_vx_ = way * mv->speed * speed_pct / 100;
                        on_ground_ = false;
                    }
                    target_vx = hop_vx_;
                } else if (!fired_) {
                    fired_ = true;
                    const int muzzle_x = facing_left_ ? me.x - 1 : me.right() + 1;
                    const int muzzle_y = me.y + tuning_.hitbox.offset_y + tuning_.hitbox.height / 2;
                    if (mv->kind == MoveKind::Fire) {
                        math::Coord bx = way * tuning_.shot_speed, by = 0;
                        if (tuning_.shot_aim) normalised(dx, dy, tuning_.shot_speed, bx, by);
                        const int n = std::max(1, mv->count);
                        for (int i = 0; i < n; ++i) {
                            const double angle = (i - (n - 1) / 2.0) * 0.28;
                            const double c = std::cos(angle), sn = std::sin(angle);
                            make_shot(static_cast<math::Coord>(bx * c - by * sn),
                                      static_cast<math::Coord>(bx * sn + by * c) - tuning_.shot_lift, muzzle_x, muzzle_y,
                                      tuning_.shot_gravity);
                        }
                    } else if (mv->kind == MoveKind::Wave) {
                        const int floor_y = me.bottom() - size / 2;
                        const int cx = me.x + me.w / 2;
                        make_shot(way * mv->speed, 0, cx, floor_y, 0);
                        if (mv->count >= 2) make_shot(-way * mv->speed, 0, cx, floor_y, 0);
                    } else if (mv->kind == MoveKind::Summon) {
                        summons_ = std::max(1, mv->count);
                    }
                }
            } else if (kind == Behaviour::Charger) {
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
                shots_.push_back(shot);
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
        const BossMove* mv = current_move();
        const bool charging = mv ? mv->kind == MoveKind::Charge : kind == Behaviour::Charger;
        if (state_ == EnemyState::Attack && charging) {  // a charge ends against a wall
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
    if (state_ == EnemyState::Attack && state_age_ > 3 && on_ground_) {  // a leap ends when it lands
        const BossMove* mv = current_move();
        if (mv && mv->kind == MoveKind::Leap) {
            enter(EnemyState::Recover);
            timer_.start(mv->recover);
        }
    }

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
