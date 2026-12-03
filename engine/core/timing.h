#pragma once

namespace fax {

// Turns real elapsed time into a count of fixed-size logic updates.
// Logic always runs at a fixed rate; rendering can run at any rate.
class FixedStepClock {
public:
    FixedStepClock(int updates_per_second, int max_steps_per_call);

    // Adds elapsed wall-clock seconds and returns how many fixed updates to run now.
    // Very large elapsed values (window dragging, breakpoints) are clamped, and any
    // backlog beyond max_steps_per_call is discarded rather than replayed.
    int advance(double elapsed_seconds);

    double step_seconds() const { return step_seconds_; }
    int max_steps_per_call() const { return max_steps_; }

private:
    double step_seconds_;
    int max_steps_;
    double accumulator_ = 0.0;
};

}  // namespace fax
