#pragma once

#include <cstdint>

// Fixed-point world coordinates.
//
// All positions and velocities in gameplay code are stored as integers in
// 1/16 pixel units ("Coord"). This keeps simulation deterministic and maps
// directly onto SNES-sized arithmetic. See docs/TECHNICAL_DECISIONS.md (D5).
namespace fax::math {

using Coord = std::int32_t;

inline constexpr int kSubpixelBits = 4;
inline constexpr int kSubpixelScale = 1 << kSubpixelBits;  // 16 units per pixel

constexpr Coord pixels_to_coord(int pixels) {
    return static_cast<Coord>(pixels) * kSubpixelScale;
}

// Floors toward negative infinity (arithmetic shift), so -1/16 px maps to -1 px.
constexpr int coord_to_pixels(Coord coord) {
    return coord >> kSubpixelBits;
}

}  // namespace fax::math
