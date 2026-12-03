#include "core/timing.h"

#include <cmath>

namespace fax {

namespace {
// Longest real time we accept in one call. Anything longer is treated as a stall.
constexpr double kMaxElapsedSeconds = 0.25;
// Absorbs floating-point error so that 60 frames of 1/60 s give exactly 60 steps.
constexpr double kEpsilon = 1e-9;
}  // namespace

FixedStepClock::FixedStepClock(int updates_per_second, int max_steps_per_call)
    : step_seconds_(1.0 / updates_per_second), max_steps_(max_steps_per_call) {}

int FixedStepClock::advance(double elapsed_seconds) {
    if (elapsed_seconds < 0.0) elapsed_seconds = 0.0;
    if (elapsed_seconds > kMaxElapsedSeconds) elapsed_seconds = kMaxElapsedSeconds;

    accumulator_ += elapsed_seconds;
    const auto steps = static_cast<int>(std::floor(accumulator_ / step_seconds_ + kEpsilon));

    if (steps > max_steps_) {
        accumulator_ = 0.0;  // drop the backlog instead of replaying it
        return max_steps_;
    }
    accumulator_ -= steps * step_seconds_;
    if (accumulator_ < 0.0) accumulator_ = 0.0;
    return steps;
}

}  // namespace fax
