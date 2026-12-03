#pragma once

#include <cstdint>

namespace fax::math {

// Small deterministic PRNG (xorshift32). Same seed gives the same sequence on
// every platform, which the save system and golden tests rely on.
class Rng {
public:
    explicit Rng(std::uint32_t seed) : state_(seed != 0 ? seed : 0x9E3779B9u) {}

    std::uint32_t next() {
        std::uint32_t x = state_;
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        state_ = x;
        return x;
    }

    // Uniform integer in [min, max] inclusive. Requires min <= max.
    int range(int min, int max) {
        const auto span = static_cast<std::uint32_t>(max - min) + 1u;
        return min + static_cast<int>(next() % span);
    }

    std::uint32_t state() const { return state_; }

private:
    std::uint32_t state_;
};

}  // namespace fax::math
