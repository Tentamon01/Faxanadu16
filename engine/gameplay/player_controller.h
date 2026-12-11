#pragma once

#include <cstdint>

#include "input/input_state.h"
#include "math/fixed.h"
#include "math/rect.h"
#include "physics/tile_move.h"
#include "world/tilemap.h"

namespace fax {

// Tunable player movement values. They come from content/*/player/tuning.json, not code.
// Distances and speeds are in 1/16 pixel units; times are logic ticks (60 per second).
struct PlayerTuning {
    BoxShape box{6, 4, 12, 20};
    int run_speed = 32;          // max horizontal speed
    int walk_speed = 16;         // speed until the run begins
    int run_delay_ticks = 0;     // ticks of walking one way before running; the hero's rank sets it
    int ground_accel = 8;        // change in speed per tick on the ground
    int air_accel = 4;           // unused: a jump cannot be steered
    int ground_friction = 8;     // slow-down per tick on the ground with no input
    int gravity = 10;            // added to fall speed per tick
    int max_fall_speed = 200;
    int jump_speed = 112;        // upward speed at takeoff (apex about 39 px)
    int jump_cut_speed = 40;     // releasing jump early limits upward speed to this
    int coyote_ticks = 6;        // ticks after leaving a ledge during which a jump still works
    int jump_buffer_ticks = 6;   // ticks a jump press is remembered before landing
    int climb_speed = 24;        // vertical speed on a ladder
    int drop_through_ticks = 10; // time spent falling through a one-way platform
    int landing_ticks = 6;       // ticks the landing pose is shown
    int hang_ticks = 0;          // a jump hangs still at its peak for this long before the fall
    int turn_grace_ticks = 0;    // letting go of the way for no longer than this keeps a run (a quick turn)
};

enum class PlayerState : std::uint8_t { Idle, Run, Jump, Fall, Land, Climb };

// Platformer movement for one character. Logic only: no drawing, no sprite.
// Call update() once per fixed logic tick with the current input and map.
class PlayerController {
public:
    explicit PlayerController(PlayerTuning tuning = PlayerTuning{});

    // Puts the sprite's top-left corner at (x, y) pixels and clears velocity and state.
    void place(int x, int y);

    void update(const InputState& input, const Tilemap& map);

    // Pushes the player (used when hit). Leaves any ladder and clears ground contact.
    void apply_knockback(math::Coord vx, math::Coord vy);

    const PlayerTuning& tuning() const { return tuning_; }
    void set_tuning(const PlayerTuning& tuning) { tuning_ = tuning; }
    void set_run_delay(int ticks) { tuning_.run_delay_ticks = ticks; }
    Pos position() const { return pos_; }
    math::Rect box() const { return box_at(pos_, tuning_.box); }
    math::Coord vx() const { return vx_; }
    math::Coord vy() const { return vy_; }
    bool on_ground() const { return on_ground_; }
    bool climbing() const { return climbing_; }
    bool facing_left() const { return facing_left_; }
    bool landed_this_tick() const { return landed_; }
    bool hazard_contact() const { return hazard_; }
    PlayerState state() const { return state_; }

private:
    void update_ladder(const InputState& input, const Tilemap& map, bool up, bool down_held);
    void update_horizontal(int direction);

    PlayerTuning tuning_;
    Pos pos_;
    math::Coord vx_ = 0;
    math::Coord vy_ = 0;
    math::Coord air_vx_ = 0;  // sideways speed fixed at takeoff
    int stride_ = 0;          // the way walked: -1, 0 or 1
    int stride_ticks_ = 0;
    int idle_ticks_ = 0;      // ticks since a way was last held on the ground
    int hang_left_ = 0;       // ticks of hanging at the peak still to go
    bool on_ground_ = false;
    bool climbing_ = false;
    bool facing_left_ = false;
    bool landed_ = false;
    bool hazard_ = false;
    int coyote_ticks_left_ = 0;
    int buffer_ticks_left_ = 0;
    int drop_ticks_left_ = 0;
    int landing_ticks_left_ = 0;
    PlayerState state_ = PlayerState::Idle;
};

}  // namespace fax
