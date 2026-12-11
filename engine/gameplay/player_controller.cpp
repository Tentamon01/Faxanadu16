#include "gameplay/player_controller.h"

#include <algorithm>

namespace fax {

namespace {

math::Coord approach(math::Coord value, math::Coord target, math::Coord step) {
    if (value < target) return std::min(value + step, target);
    if (value > target) return std::max(value - step, target);
    return value;
}

// Floor division for the ladder cell under a pixel position.
int floor_div(int value, int divisor) {
    return value >= 0 ? value / divisor : -((-value + divisor - 1) / divisor);
}

}  // namespace

PlayerController::PlayerController(PlayerTuning tuning) : tuning_(tuning) {}

void PlayerController::place(int x, int y) {
    pos_.x = math::pixels_to_coord(x);
    pos_.y = math::pixels_to_coord(y);
    vx_ = 0;
    vy_ = 0;
    air_vx_ = 0;
    stride_ = 0;
    stride_ticks_ = 0;
    idle_ticks_ = 0;
    hang_left_ = 0;
    on_ground_ = false;
    climbing_ = false;
    landed_ = false;
    hazard_ = false;
    coyote_ticks_left_ = 0;
    buffer_ticks_left_ = 0;
    drop_ticks_left_ = 0;
    landing_ticks_left_ = 0;
    state_ = PlayerState::Fall;
}

void PlayerController::apply_knockback(math::Coord vx, math::Coord vy) {
    vx_ = vx;
    vy_ = vy;
    air_vx_ = vx;
    stride_ = 0;
    stride_ticks_ = 0;
    idle_ticks_ = 0;
    hang_left_ = 0;
    on_ground_ = false;
    climbing_ = false;
    coyote_ticks_left_ = 0;
    buffer_ticks_left_ = 0;
}

void PlayerController::update_horizontal(int direction) {
    if (climbing_) {
        if (direction != 0) facing_left_ = direction < 0;
        vx_ = 0;
        stride_ = 0;
        stride_ticks_ = 0;
        return;
    }
    if (!on_ground_) {
        vx_ = air_vx_;  // committed: neither the speed nor the way faced changes until landing
        return;
    }
    if (direction != 0) facing_left_ = direction < 0;
    // A quick turn keeps the run: only letting go of every way for longer than the grace sends it back to a walk.
    if (direction == 0) {
        if (++idle_ticks_ > tuning_.turn_grace_ticks) stride_ticks_ = 0;
    } else {
        if (direction != stride_ && tuning_.turn_grace_ticks <= 0) stride_ticks_ = 0;  // no grace: every turn restarts
        idle_ticks_ = 0;
    }
    stride_ = direction != 0 ? direction : stride_;
    if (direction != 0) {
        const bool running = stride_ticks_ >= tuning_.run_delay_ticks;
        if (!running) ++stride_ticks_;
        const int speed = running ? tuning_.run_speed : std::min(tuning_.walk_speed, tuning_.run_speed);
        vx_ = approach(vx_, direction * speed, tuning_.ground_accel);
    } else {
        vx_ = approach(vx_, 0, tuning_.ground_friction);
    }
}

void PlayerController::update_ladder(const InputState& input, const Tilemap& map, bool up, bool down_held) {
    const bool on_ladder = map.any_cell_with(box(), CollisionType::Ladder);

    if (climbing_) {
        if (input.just_pressed(Action::Jump)) {
            // Jump off the ladder.
            climbing_ = false;
            vy_ = -tuning_.jump_speed;
            buffer_ticks_left_ = 0;
            coyote_ticks_left_ = 0;
            on_ground_ = false;
            const int way = (input.down(Action::Right) ? 1 : 0) - (input.down(Action::Left) ? 1 : 0);
            air_vx_ = way * tuning_.walk_speed;
            if (way != 0) facing_left_ = way < 0;
        } else if (!on_ladder || (on_ground_ && !up)) {
            climbing_ = false;
        } else {
            vx_ = 0;
            vy_ = up ? -tuning_.climb_speed : (down_held ? tuning_.climb_speed : 0);
        }
        return;
    }

    // Start climbing: Up, or Down while in the air, once the middle of the box is over a ladder. Taking hold
    // by an edge would snap the hero to the empty column beside it, and let go again, over and over.
    const math::Rect b = box();
    const int center_x = b.x + b.w / 2;
    if (map.any_cell_with(math::Rect{center_x, b.y, 1, b.h}, CollisionType::Ladder) &&
        (up || (down_held && !on_ground_))) {
        const int tile = map.tile_size();
        const int ladder_column = floor_div(center_x, tile);
        // Snap the box to the centre of the ladder column.
        const int box_x = ladder_column * tile + tile / 2 - tuning_.box.width / 2;
        pos_.x = math::pixels_to_coord(box_x - tuning_.box.offset_x);
        climbing_ = true;
        vx_ = 0;
        vy_ = 0;
        buffer_ticks_left_ = 0;
    }
}

void PlayerController::update(const InputState& input, const Tilemap& map) {
    landed_ = false;
    const bool was_on_ground = on_ground_;

    const bool up = input.down(Action::Up);
    const bool down_held = input.down(Action::Down);
    const int direction = (input.down(Action::Right) ? 1 : 0) - (input.down(Action::Left) ? 1 : 0);

    if (input.just_pressed(Action::Jump)) buffer_ticks_left_ = tuning_.jump_buffer_ticks;

    update_ladder(input, map, up, down_held);
    update_horizontal(direction);

    if (!climbing_) {
        // Drop through a one-way platform: Down + Jump while standing.
        if (on_ground_ && down_held && input.just_pressed(Action::Jump)) {
            drop_ticks_left_ = tuning_.drop_through_ticks;
            buffer_ticks_left_ = 0;
            vy_ = 0;
            on_ground_ = false;
            vx_ = 0;
            air_vx_ = 0;
        }
        // Jump: from the ground, or within the coyote window after leaving a ledge.
        if (buffer_ticks_left_ > 0 && drop_ticks_left_ == 0 && (on_ground_ || coyote_ticks_left_ > 0)) {
            // The way held at takeoff is the way the jump goes, at no less than a walk.
            if (direction == 0) {
                air_vx_ = 0;
            } else {
                const bool going = vx_ * direction > tuning_.walk_speed;
                air_vx_ = going ? vx_ : direction * tuning_.walk_speed;
                facing_left_ = direction < 0;
            }
            vx_ = air_vx_;
            vy_ = -tuning_.jump_speed;
            buffer_ticks_left_ = 0;
            coyote_ticks_left_ = 0;
            on_ground_ = false;
        }
        // Releasing jump early shortens the jump.
        if (vy_ < 0 && !input.down(Action::Jump) && vy_ < -tuning_.jump_cut_speed) {
            vy_ = -tuning_.jump_cut_speed;
        }
        // Gravity, except for the hang at the peak of a jump.
        if (hang_left_ > 0) {
            --hang_left_;
            vy_ = 0;
        } else {
            const bool rising = vy_ < 0;
            vy_ = std::min(vy_ + tuning_.gravity, tuning_.max_fall_speed);
            if (rising && vy_ >= 0 && tuning_.hang_ticks > 0) {
                vy_ = 0;
                hang_left_ = tuning_.hang_ticks - 1;
            }
        }
    }

    const bool drop_through = climbing_ || drop_ticks_left_ > 0;
    const MoveResult move = move_box(map, pos_, tuning_.box, vx_, vy_, drop_through);
    if (move.blocked_x) {
        vx_ = 0;  // a jump's commitment stays, so that it carries on once clear of the obstacle
        if (on_ground_) stride_ticks_ = 0;
    }
    if (move.blocked_y) vy_ = 0;

    if (drop_ticks_left_ > 0) --drop_ticks_left_;

    on_ground_ = is_standing(map, pos_, tuning_.box, drop_through);
    if (on_ground_ || climbing_) hang_left_ = 0;
    // Walking off a ledge carries the speed with it.
    if (was_on_ground && !on_ground_ && vy_ >= 0 && drop_ticks_left_ == 0) air_vx_ = vx_;
    if (on_ground_ && !was_on_ground && !climbing_) {
        landed_ = true;
        landing_ticks_left_ = tuning_.landing_ticks;
    }
    if (on_ground_) {
        coyote_ticks_left_ = tuning_.coyote_ticks;
        if (landing_ticks_left_ > 0) --landing_ticks_left_;
    } else {
        if (coyote_ticks_left_ > 0) --coyote_ticks_left_;
        landing_ticks_left_ = 0;
    }
    if (buffer_ticks_left_ > 0) --buffer_ticks_left_;

    hazard_ = map.any_cell_with(box(), CollisionType::Hazard);

    if (climbing_) {
        state_ = PlayerState::Climb;
    } else if (!on_ground_) {
        state_ = vy_ < 0 || hang_left_ > 0 ? PlayerState::Jump : PlayerState::Fall;
    } else if (landing_ticks_left_ > 0) {
        state_ = PlayerState::Land;
    } else if (vx_ != 0) {
        state_ = PlayerState::Run;
    } else {
        state_ = PlayerState::Idle;
    }
}

}  // namespace fax
