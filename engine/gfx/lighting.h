#pragma once

#include <vector>

#include "gfx/image.h"

namespace fax {

// A point of light in a map, in world pixels. On a SNES this maps to colour addition and subtraction.
struct Light {
    int x = 0;
    int y = 0;
    int radius = 48;
    Color color{255, 196, 120, 255};
    int flicker = 0;  // 0..100: how much the light wavers
    int glow = 0;     // 0..255: how strongly it also adds a halo on top of the picture
};

// Darkens the picture to `ambient` (white leaves it unchanged) and lets each light bring its surroundings
// back, tinted. Brightness moves in a few dithered steps, for a 16-bit look.
void apply_lighting(Image& target, Color ambient, const std::vector<Light>& lights, int camera_x, int camera_y,
                    long long ticks);

// Adds the halos of lights that have one.
void apply_glows(Image& target, const std::vector<Light>& lights, int camera_x, int camera_y, long long ticks);

// Adds `color` scaled by amount/255 to one pixel, saturating.
void add_light_pixel(Image& target, int x, int y, Color color, int amount);

// The light's radius at this tick, including flicker.
int flickering_radius(const Light& light, long long ticks);

}  // namespace fax
