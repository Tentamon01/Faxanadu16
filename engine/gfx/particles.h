#pragma once

#include <cstdint>
#include <vector>

#include "gfx/image.h"
#include "math/fixed.h"
#include "math/rect.h"
#include "math/rng.h"

namespace fax {

// Small moving specks: ambient air effects and combat sparks. Drawing only, never game logic.

struct Particle {
    math::Coord x = 0;
    math::Coord y = 0;
    math::Coord vx = 0;
    math::Coord vy = 0;
    int gravity = 0;     // added to vy each tick
    int sway = 0;        // sideways wander, in 1/16 px
    int life = 60;       // ticks
    int age = 0;
    Color color{255, 255, 255, 255};
    Color late{255, 255, 255, 255};  // colour over the last third of its life
    int size = 1;        // square of this many pixels
    bool glow = false;   // adds light instead of covering; drawn after the map's lighting
    int pulse = 0;       // glowing specks blink with this period in ticks
};

class Particles {
public:
    static constexpr std::size_t kLimit = 400;

    void clear() { items_.clear(); }
    void emit(const Particle& particle);
    void update();
    // Draws either the glowing specks or the solid ones.
    void draw(Image& target, int camera_x, int camera_y, bool glowing) const;
    std::size_t count() const { return items_.size(); }
    const std::vector<Particle>& items() const { return items_; }

private:
    std::vector<Particle> items_;
};

// Air effects a map can ask for.
enum class Weather : std::uint8_t { Fireflies, Leaves, Spores, Dust, Snow, Rain, Gusts, Motes };

// A fixed source in a map.
enum class EmitterKind : std::uint8_t { Smoke, Drip, Embers };

struct Emitter {
    EmitterKind kind = EmitterKind::Smoke;
    int x = 0;      // world pixels
    int y = 0;
    int length = 0;  // drips: how far they fall
};

// Feeds a map's weather and emitters into a particle set.
class Ambience {
public:
    void start(std::vector<Weather> weather, std::vector<Emitter> emitters, std::uint32_t seed);
    // One tick. `view` is the camera rectangle in world pixels.
    void update(Particles& particles, const math::Rect& view);

private:
    std::vector<Weather> weather_;
    std::vector<Emitter> emitters_;
    math::Rng rng_{1};
    long long ticks_ = 0;
};

// A burst of sparks, for hits and defeats.
void burst(Particles& particles, math::Rng& rng, int x, int y, int amount, Color color, Color late, bool glow);

}  // namespace fax
