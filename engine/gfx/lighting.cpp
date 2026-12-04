#include "gfx/lighting.h"

#include <algorithm>
#include <cstddef>
#include <cstdint>

namespace fax {

namespace {

constexpr int kBayer[4][4] = {{0, 8, 2, 10}, {12, 4, 14, 6}, {3, 11, 1, 9}, {15, 7, 13, 5}};
constexpr int kFull = 256;  // light level that leaves a pixel unchanged
constexpr int kMost = 320;  // brightest a light can push a pixel
constexpr int kStep = 24;   // width of one visible brightness band

// 0..256: strength of a light at squared distance d2 from a light of radius r.
int falloff(int d2, int r) {
    const int r2 = r * r;
    if (d2 >= r2 || r2 == 0) return 0;
    const int k = kFull - d2 * kFull / r2;  // 1 - (d/r)^2
    return k * k / kFull;
}

}  // namespace

int flickering_radius(const Light& light, long long ticks) {
    if (light.flicker <= 0) return light.radius;
    // A cheap repeatable noise: the radius jumps every few ticks, differently for each light.
    const auto seed = static_cast<std::uint32_t>(ticks / 5 + light.x * 7 + light.y * 13);
    const std::uint32_t mixed = (seed * 2654435761u) >> 24;  // 0..255
    const int swing = light.radius * std::min(light.flicker, 100) / 400;
    return light.radius - swing + static_cast<int>(mixed) * (2 * swing) / 255;
}

void apply_lighting(Image& target, Color ambient, const std::vector<Light>& lights, int camera_x, int camera_y,
                    long long ticks) {
    const bool dark = ambient.r < 255 || ambient.g < 255 || ambient.b < 255;
    if (!dark) return;  // full daylight: lights would change nothing visible

    const int w = target.width();
    const int h = target.height();
    std::vector<std::uint16_t> level(static_cast<std::size_t>(w) * h * 3);
    const int base[3] = {ambient.r * kFull / 255, ambient.g * kFull / 255, ambient.b * kFull / 255};
    for (std::size_t i = 0; i < level.size(); i += 3) {
        for (int c = 0; c < 3; ++c) level[i + c] = static_cast<std::uint16_t>(base[c]);
    }

    for (const Light& light : lights) {
        const int r = flickering_radius(light, ticks);
        const int cx = light.x - camera_x;
        const int cy = light.y - camera_y;
        const int tint[3] = {light.color.r, light.color.g, light.color.b};
        for (int y = std::max(0, cy - r); y < std::min(h, cy + r + 1); ++y) {
            for (int x = std::max(0, cx - r); x < std::min(w, cx + r + 1); ++x) {
                const int strength = falloff((x - cx) * (x - cx) + (y - cy) * (y - cy), r);
                if (strength == 0) continue;
                std::uint16_t* at = &level[(static_cast<std::size_t>(y) * w + x) * 3];
                for (int c = 0; c < 3; ++c) {
                    at[c] = static_cast<std::uint16_t>(std::min(kMost, at[c] + tint[c] * strength / 255));
                }
            }
        }
    }

    std::uint8_t* pixel = target.data();
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            const std::size_t i = static_cast<std::size_t>(y) * w + x;
            const int dither = kBayer[y % 4][x % 4] * kStep / 16;
            for (int c = 0; c < 3; ++c) {
                const int banded = std::min(kMost, (level[i * 3 + c] + dither) / kStep * kStep);
                pixel[i * 4 + c] = static_cast<std::uint8_t>(std::min(255, pixel[i * 4 + c] * banded / kFull));
            }
        }
    }
}

void add_light_pixel(Image& target, int x, int y, Color color, int amount) {
    if (x < 0 || y < 0 || x >= target.width() || y >= target.height() || amount <= 0) return;
    std::uint8_t* p = target.data() + (static_cast<std::size_t>(y) * target.width() + x) * 4;
    p[0] = static_cast<std::uint8_t>(std::min(255, p[0] + color.r * amount / 255));
    p[1] = static_cast<std::uint8_t>(std::min(255, p[1] + color.g * amount / 255));
    p[2] = static_cast<std::uint8_t>(std::min(255, p[2] + color.b * amount / 255));
}

void apply_glows(Image& target, const std::vector<Light>& lights, int camera_x, int camera_y, long long ticks) {
    for (const Light& light : lights) {
        if (light.glow <= 0) continue;
        const int r = flickering_radius(light, ticks) / 2;
        const int cx = light.x - camera_x;
        const int cy = light.y - camera_y;
        for (int y = std::max(0, cy - r); y < std::min(target.height(), cy + r + 1); ++y) {
            for (int x = std::max(0, cx - r); x < std::min(target.width(), cx + r + 1); ++x) {
                const int strength = falloff((x - cx) * (x - cx) + (y - cy) * (y - cy), r);
                const int dither = kBayer[y % 4][x % 4];
                // Three rings of fading light, dithered where they meet.
                const int ring = (strength * 3 * 16 / kFull + dither) / 16;
                add_light_pixel(target, x, y, light.color, light.glow * ring / 6);
            }
        }
    }
}

}  // namespace fax
