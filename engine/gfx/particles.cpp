#include "gfx/particles.h"

#include <algorithm>

#include "gfx/draw.h"
#include "gfx/lighting.h"

namespace fax {

namespace {

constexpr int kWave[16] = {0, 6, 11, 15, 16, 15, 11, 6, 0, -6, -11, -15, -16, -15, -11, -6};

math::Coord px(int pixels) { return math::pixels_to_coord(pixels); }

}  // namespace

void Particles::emit(const Particle& particle) {
    if (items_.size() < kLimit && particle.life > 0) items_.push_back(particle);
}

void Particles::update() {
    for (Particle& p : items_) {
        p.vy += p.gravity;
        p.x += p.vx + p.sway * kWave[(p.age / 6 + (p.life % 7) * 2) % 16] / 16;
        p.y += p.vy;
        ++p.age;
    }
    std::erase_if(items_, [](const Particle& p) { return p.age >= p.life; });
}

void Particles::draw(Image& target, int camera_x, int camera_y, bool glowing) const {
    for (const Particle& p : items_) {
        if (p.glow != glowing) continue;
        const int x = math::coord_to_pixels(p.x) - camera_x;
        const int y = math::coord_to_pixels(p.y) - camera_y;
        const Color color = p.age * 3 >= p.life * 2 ? p.late : p.color;
        if (!p.glow) {
            draw::fill_rect(target, math::Rect{x, y, p.size, p.size}, color);
            continue;
        }
        // Glowing specks fade in and out, and may blink.
        int strength = 255;
        strength = std::min(strength, p.age * 32);
        strength = std::min(strength, (p.life - p.age) * 12);
        if (p.pulse > 0) {
            const int phase = (p.age % p.pulse) * 16 / p.pulse;
            strength = strength * (160 + kWave[phase] * 6) / 256;
        }
        for (int dy = -1; dy <= p.size; ++dy) {
            for (int dx = -1; dx <= p.size; ++dx) {
                const bool core = dx >= 0 && dy >= 0 && dx < p.size && dy < p.size;
                const bool corner = (dx < 0 || dx >= p.size) && (dy < 0 || dy >= p.size);
                if (corner) continue;
                add_light_pixel(target, x + dx, y + dy, color, core ? strength : strength / 4);
            }
        }
    }
}

void Ambience::start(std::vector<Weather> weather, std::vector<Emitter> emitters, std::uint32_t seed) {
    weather_ = std::move(weather);
    emitters_ = std::move(emitters);
    rng_ = math::Rng{seed};
    ticks_ = 0;
}

void Ambience::update(Particles& particles, const math::Rect& view) {
    ++ticks_;
    // Weather appears around the view, so it is there wherever the hero walks.
    const auto anywhere_x = [&]() { return px(rng_.range(view.x - 32, view.right() + 32)); };
    for (const Weather kind : weather_) {
        Particle p;
        switch (kind) {
            case Weather::Fireflies:
                if (ticks_ % 14 != 0) continue;
                p.x = anywhere_x();
                p.y = px(rng_.range(view.y + view.h / 3, view.bottom() - 40));
                p.vx = rng_.range(-3, 3);
                p.vy = rng_.range(-2, 2);
                p.sway = 5;
                p.life = rng_.range(180, 320);
                p.color = p.late = Color{170, 230, 110, 255};
                p.glow = true;
                p.pulse = rng_.range(50, 90);
                break;
            case Weather::Leaves:
                if (ticks_ % 22 != 0) continue;
                p.x = anywhere_x();
                p.y = px(view.y - 4);
                p.vx = rng_.range(-6, 2);
                p.vy = rng_.range(5, 8);
                p.sway = rng_.range(6, 12);
                p.life = rng_.range(260, 380);
                p.color = rng_.range(0, 3) == 0 ? Color{178, 122, 60, 255} : Color{74, 128, 82, 255};
                p.late = p.color;
                p.size = 2;
                break;
            case Weather::Spores:
                if (ticks_ % 9 != 0) continue;
                p.x = anywhere_x();
                p.y = px(rng_.range(view.y, view.bottom()));
                p.vx = rng_.range(-2, 2);
                p.vy = rng_.range(-3, -1);
                p.sway = 3;
                p.life = rng_.range(160, 300);
                p.color = rng_.range(0, 2) == 0 ? Color{180, 140, 255, 255} : Color{90, 200, 220, 255};
                p.late = p.color;
                p.glow = true;
                p.pulse = rng_.range(70, 130);
                break;
            case Weather::Dust:
                if (ticks_ % 16 != 0) continue;
                p.x = anywhere_x();
                p.y = px(rng_.range(view.y + 20, view.bottom() - 30));
                p.vx = rng_.range(-1, 1);
                p.vy = rng_.range(-1, 1);
                p.sway = 2;
                p.life = rng_.range(200, 320);
                p.color = p.late = Color{120, 96, 60, 255};
                p.glow = true;
                break;
            case Weather::Snow:  // slow flakes that wander as they fall
                if (ticks_ % 5 != 0) continue;
                p.x = anywhere_x();
                p.y = px(view.y - 4);
                p.vx = rng_.range(-3, 1);
                p.vy = rng_.range(6, 11);
                p.sway = rng_.range(4, 9);
                p.life = rng_.range(220, 340);
                p.color = p.late = rng_.range(0, 2) == 0 ? Color{200, 220, 244, 255} : Color{244, 248, 255, 255};
                p.size = rng_.range(1, 2);
                break;
            case Weather::Rain:  // fast, thin and steep
                if (ticks_ % 2 != 0) continue;
                p.x = anywhere_x();
                p.y = px(view.y - 8);
                p.vx = rng_.range(-6, -3);
                p.vy = rng_.range(44, 60);
                p.life = rng_.range(14, 24);
                p.color = Color{140, 170, 220, 255};
                p.late = Color{92, 116, 168, 255};
                break;
            case Weather::Gusts:  // pale streaks blown across the view
                if (ticks_ % 18 != 0) continue;
                p.x = px(view.x - 24);
                p.y = px(rng_.range(view.y + 10, view.bottom() - 20));
                p.vx = rng_.range(30, 52);
                p.vy = rng_.range(-2, 2);
                p.life = rng_.range(70, 110);
                p.color = Color{214, 196, 170, 255};
                p.late = Color{120, 104, 96, 255};
                p.size = 1;
                break;
            case Weather::Motes:  // slow golden light rising
                if (ticks_ % 10 != 0) continue;
                p.x = anywhere_x();
                p.y = px(rng_.range(view.y + view.h / 2, view.bottom()));
                p.vx = rng_.range(-2, 2);
                p.vy = rng_.range(-5, -2);
                p.sway = 4;
                p.life = rng_.range(200, 340);
                p.color = p.late = rng_.range(0, 2) == 0 ? Color{255, 214, 120, 255} : Color{255, 160, 190, 255};
                p.glow = true;
                p.pulse = rng_.range(60, 110);
                break;
        }
        particles.emit(p);
    }

    for (std::size_t i = 0; i < emitters_.size(); ++i) {
        const Emitter& e = emitters_[i];
        // Sources far from the view stay quiet.
        if (e.x < view.x - 64 || e.x > view.right() + 64 || e.y < view.y - 64 - e.length || e.y > view.bottom() + 64) {
            continue;
        }
        const long long beat = ticks_ + static_cast<long long>(i) * 37;
        Particle p;
        p.x = px(e.x);
        p.y = px(e.y);
        switch (e.kind) {
            case EmitterKind::Smoke:
                if (beat % 16 != 0) continue;
                p.x += px(rng_.range(-2, 2));
                p.vx = rng_.range(1, 3);
                p.vy = rng_.range(-6, -4);
                p.sway = 3;
                p.life = rng_.range(110, 150);
                p.color = Color{96, 100, 132, 255};
                p.late = Color{58, 62, 98, 255};
                p.size = rng_.range(2, 3);
                break;
            case EmitterKind::Drip:
                if (beat % 110 != 0) continue;
                p.gravity = 3;
                // Lives just long enough to fall `length` pixels from rest.
                p.life = 4;
                while (3 * p.life * (p.life + 1) / 2 < px(e.length)) ++p.life;
                p.color = p.late = Color{120, 180, 230, 255};
                p.size = 1;
                break;
            case EmitterKind::Embers:
                if (beat % 7 != 0) continue;
                p.x += px(rng_.range(-6, 6));
                p.vx = rng_.range(-3, 3);
                p.vy = rng_.range(-9, -5);
                p.sway = 3;
                p.life = rng_.range(30, 60);
                p.color = Color{255, 190, 80, 255};
                p.late = Color{200, 80, 40, 255};
                p.glow = true;
                break;
        }
        particles.emit(p);
    }
}

void burst(Particles& particles, math::Rng& rng, int x, int y, int amount, Color color, Color late, bool glow) {
    for (int i = 0; i < amount; ++i) {
        Particle p;
        p.x = px(x) + rng.range(-32, 32);
        p.y = px(y) + rng.range(-32, 32);
        p.vx = rng.range(-28, 28);
        p.vy = rng.range(-34, 14);
        p.gravity = 2;
        p.life = rng.range(14, 30);
        p.color = color;
        p.late = late;
        p.size = rng.range(1, 2);
        p.glow = glow;
        particles.emit(p);
    }
}

}  // namespace fax
