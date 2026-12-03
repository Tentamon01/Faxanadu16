#include "scenes/combat_scene.h"

#include <algorithm>
#include <format>
#include <stdexcept>

#include "debug/debug_text.h"
#include "gfx/draw.h"
#include "gfx/image.h"
#include "scenes/platformer_scene.h"
#include "world/background.h"

namespace fax::game {

namespace {

constexpr const char* kEncounterPath = "content/test/encounters/combat_test.json";
constexpr const char* kHeroPath = "content/test/spritesheets/hero.json";
constexpr const char* kTuningPath = "content/test/player/tuning.json";

void draw_frame(Image& target, const math::Rect& r, Color color) {
    draw::fill_rect(target, math::Rect{r.x, r.y, r.w, 1}, color);
    draw::fill_rect(target, math::Rect{r.x, r.bottom() - 1, r.w, 1}, color);
    draw::fill_rect(target, math::Rect{r.x, r.y, 1, r.h}, color);
    draw::fill_rect(target, math::Rect{r.right() - 1, r.y, 1, r.h}, color);
}

PlayerTuning load_tuning_or_throw() {
    PlayerTuning tuning;
    std::string error;
    if (!load_player_tuning(kTuningPath, tuning, error)) throw std::runtime_error(error);
    return tuning;
}

// Placeholder colours until enemies have sprites: boss red, bat purple, brute orange, others green.
Color enemy_colour(const EnemyTuning& tuning) {
    if (tuning.boss) return Color{200, 40, 40, 255};
    if (tuning.name == "Bat") return Color{160, 90, 220, 255};
    if (tuning.name == "Brute") return Color{230, 140, 40, 255};
    return Color{90, 200, 90, 255};
}

}  // namespace

CombatScene::CombatScene(int view_width, int view_height, bool start_with_debug)
    : view_width_(view_width),
      view_height_(view_height),
      player_(load_tuning_or_throw()),
      debug_on_(start_with_debug) {
    std::string error;
    if (!load_encounter(kEncounterPath, encounter_, error)) throw std::runtime_error(error);
    if (!load_map_asset(encounter_.map_path, map_, error)) throw std::runtime_error(error);
    if (!load_spritesheet_asset(kHeroPath, hero_, error)) throw std::runtime_error(error);

    const struct {
        PlayerState state;
        const char* clip;
    } mapping[] = {
        {PlayerState::Idle, "idle"}, {PlayerState::Run, "walk"},  {PlayerState::Jump, "jump"},
        {PlayerState::Fall, "fall"}, {PlayerState::Land, "land"}, {PlayerState::Climb, "climb"},
    };
    for (const auto& entry : mapping) {
        const AnimationClip* clip = hero_.animations.find(entry.clip);
        if (!clip) {
            throw std::runtime_error(std::format("{}: animations must include \"{}\"", kHeroPath, entry.clip));
        }
        clips_[static_cast<std::size_t>(entry.state)] = clip;
    }

    spawn_x_ = map_.spawn_x;
    spawn_y_ = map_.spawn_y;
    for (const EncounterSpawn& spawn : encounter_.spawns) {
        enemies_.emplace_back(spawn.enemy, spawn.x, spawn.y);
    }
    swing_hit_.assign(enemies_.size(), false);

    player_hp_.max = kPlayerMaxHp;
    player_hp_.reset();
    player_.place(spawn_x_, spawn_y_);
    anim_.play(clip_for(player_.state()));

    camera_.set_view_size(view_width_, view_height_);
    camera_.set_world_size(map_.tilemap.pixel_width(), map_.tilemap.pixel_height());
    camera_.set_dead_zone(math::Rect{view_width_ / 2 - 48, view_height_ / 2 - 32, 96, 64});
    const math::Rect box = player_.box();
    camera_.snap_to(box.x + box.w / 2, box.y + box.h / 2);
}

int CombatScene::enemies_alive() const {
    return static_cast<int>(std::count_if(enemies_.begin(), enemies_.end(),
                                          [](const Enemy& e) { return e.alive(); }));
}

const AnimationClip* CombatScene::clip_for(PlayerState state) const {
    return clips_[static_cast<std::size_t>(state)];
}

// Restores the hero to the spawn point. A hazard or fall costs one hit point and grants invulnerability.
// When hit points are gone the hero is restored to full.
void CombatScene::respawn(bool costs_hit_point) {
    if (costs_hit_point && !player_invuln_.active()) {
        player_hp_.take(1);
        player_invuln_.start(kPlayerInvulnTicks);
    }
    if (!player_hp_.alive()) player_hp_.reset();
    player_.place(spawn_x_, spawn_y_);
    projectiles_.clear();
    ++respawns_;
}

void CombatScene::hurt_player(int damage, math::Coord knock_x, math::Coord knock_y) {
    if (player_invuln_.active() || !player_hp_.alive()) return;
    player_hp_.take(damage);
    if (!player_hp_.alive()) {
        respawn(false);
        return;
    }
    player_invuln_.start(kPlayerInvulnTicks);
    player_.apply_knockback(knock_x, knock_y);
}

void CombatScene::resolve_melee(const InputState& input) {
    if (input.just_pressed(Action::Attack) && !melee_.in_progress()) {
        melee_.start(kMeleeDuration, kMeleeActiveFrom, kMeleeActiveTo);
        swing_hit_.assign(enemies_.size(), false);
    }
    if (!melee_.active_now()) return;

    const math::Rect pb = player_.box();
    const bool left = player_.facing_left();
    Hitbox hit;
    hit.rect = math::Rect{left ? pb.x - 14 : pb.right(), pb.y + 3, 14, 14};
    hit.damage = kMeleeDamage;
    hit.knockback_x = left ? -kMeleeKnockX : kMeleeKnockX;
    hit.knockback_y = kMeleeKnockY;

    for (std::size_t i = 0; i < enemies_.size(); ++i) {
        if (swing_hit_[i] || !enemies_[i].alive()) continue;
        if (enemies_[i].take_hit(hit)) swing_hit_[i] = true;
    }
}

void CombatScene::resolve_magic(const InputState& input) {
    if (mana_ < kMaxMana) {
        if (++mana_regen_ >= kManaRegenTicks) {
            mana_regen_ = 0;
            ++mana_;
        }
    } else {
        mana_regen_ = 0;
    }
    if (!input.just_pressed(Action::Magic) || mana_ <= 0) return;

    --mana_;
    const math::Rect pb = player_.box();
    Projectile p;
    p.shape = BoxShape{0, 0, 8, 6};
    p.pos.x = math::pixels_to_coord(pb.x + pb.w / 2 - 4);
    p.pos.y = math::pixels_to_coord(pb.y + pb.h / 3);
    p.vx = player_.facing_left() ? -kMagicSpeed : kMagicSpeed;
    p.damage = kMagicDamage;
    p.ticks_left = kMagicTicks;
    p.alive = true;
    projectiles_.push_back(p);
}

void CombatScene::update_enemies() {
    const math::Rect pb = player_.box();
    for (Enemy& e : enemies_) {
        if (!e.alive()) continue;
        e.update(map_.tilemap, pb);
        if (e.attack_active()) {
            const Hitbox hit = e.attack_hitbox();
            if (hitbox_overlaps(hit, pb)) hurt_player(hit.damage, hit.knockback_x, hit.knockback_y);
        } else if (e.tuning().contact_damage > 0 && e.box().intersects(pb)) {
            const math::Rect eb = e.box();
            const int dx = (pb.x + pb.w / 2) - (eb.x + eb.w / 2);
            hurt_player(e.tuning().contact_damage, dx < 0 ? -kPlayerKnockX : kPlayerKnockX, kPlayerKnockY);
        }
    }
}

void CombatScene::update_projectiles() {
    for (Projectile& p : projectiles_) {
        p.update(map_.tilemap);
        if (!p.alive) continue;
        for (Enemy& e : enemies_) {
            if (e.take_hit(p.hitbox())) {
                p.alive = false;
                break;
            }
        }
    }
    std::erase_if(projectiles_, [](const Projectile& p) { return !p.alive; });
}

void CombatScene::update(const InputState& input, SceneCommands& commands) {
    ++ticks_;

    if (input.just_pressed(Action::Start)) {
        commands.request_quit();
        return;
    }
    if (input.just_pressed(Action::Select)) {
        commands.replace(std::make_unique<PlatformerScene>(view_width_, view_height_, debug_on_));
        return;
    }
    if (input.just_pressed(Action::Debug)) debug_on_ = !debug_on_;

    player_invuln_.tick();
    melee_.tick();
    player_.update(input, map_.tilemap);

    const math::Rect box = player_.box();
    const bool outside_map = box.x < 0 || box.y < 0 || box.right() > map_.tilemap.pixel_width() ||
                             box.bottom() > map_.tilemap.pixel_height();
    if (player_.hazard_contact() || outside_map) respawn(true);

    resolve_melee(input);
    resolve_magic(input);
    update_enemies();
    update_projectiles();

    anim_.play(clip_for(player_.state()));
    anim_.update();

    const math::Rect current = player_.box();
    camera_.follow(current.x + current.w / 2, current.y + current.h / 2);
}

void CombatScene::render(Image& target, const FrameInfo& info) {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();

    for (const BackgroundLayer& layer : map_.backgrounds) {
        draw_background(target, layer, cam_x);
    }
    map_.tilemap.draw(target, map_.tileset, cam_x, cam_y, ticks_);

    for (const Enemy& e : enemies_) {
        if (!e.alive()) continue;
        const math::Rect b = e.box();
        const Color body = e.invulnerable() ? Color{255, 255, 255, 255} : enemy_colour(e.tuning());
        draw::fill_rect(target, math::Rect{b.x - cam_x, b.y - cam_y, b.w, b.h}, body);
        // Eye on the side it faces.
        const int eye_x = e.facing_left() ? b.x + 1 : b.right() - 3;
        draw::fill_rect(target, math::Rect{eye_x - cam_x, b.y + 2 - cam_y, 2, 2}, Color{20, 20, 20, 255});
        // Health bar above the enemy.
        const int bar_w = std::max(1, b.w * e.health().current / e.health().max);
        draw::fill_rect(target, math::Rect{b.x - cam_x, b.y - 4 - cam_y, bar_w, 2}, Color{255, 230, 90, 255});
        if (e.attack_active()) {
            const math::Rect hb = e.attack_hitbox().rect;
            draw::fill_rect(target, math::Rect{hb.x - cam_x, hb.y - cam_y, hb.w, hb.h}, Color{255, 80, 80, 255});
        }
    }

    for (const Projectile& p : projectiles_) {
        const math::Rect r = p.rect();
        draw::fill_rect(target, math::Rect{r.x - cam_x, r.y - cam_y, r.w, r.h}, Color{80, 220, 255, 255});
    }

    if (melee_.active_now()) {
        const math::Rect pb = player_.box();
        const math::Rect r = player_.facing_left() ? math::Rect{pb.x - 14, pb.y + 3, 14, 14}
                                                   : math::Rect{pb.right(), pb.y + 3, 14, 14};
        draw::fill_rect(target, math::Rect{r.x - cam_x, r.y - cam_y, r.w, r.h}, Color{255, 250, 180, 255});
    }

    // Hero: blinks while invulnerable.
    const bool blink = player_invuln_.active() && (ticks_ / 3) % 2 == 0;
    if (!blink) {
        const Pos pos = player_.position();
        hero_.sheet.draw_cell(target, anim_.cell(), math::coord_to_pixels(pos.x) - cam_x,
                              math::coord_to_pixels(pos.y) - cam_y, player_.facing_left());
    }

    if (debug_on_) draw_debug(target, info);
}

void CombatScene::draw_debug(Image& target, const FrameInfo& info) const {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();

    for (const Enemy& e : enemies_) {
        if (!e.alive()) continue;
        const math::Rect b = e.box();
        draw_frame(target, math::Rect{b.x - cam_x, b.y - cam_y, b.w, b.h}, Color{80, 255, 120, 255});
    }
    const math::Rect box = player_.box();
    draw_frame(target, math::Rect{box.x - cam_x, box.y - cam_y, box.w, box.h}, Color{120, 200, 255, 255});

    const char* state_name = "IDLE";
    switch (player_.state()) {
        case PlayerState::Idle: state_name = "IDLE"; break;
        case PlayerState::Run: state_name = "RUN"; break;
        case PlayerState::Jump: state_name = "JUMP"; break;
        case PlayerState::Fall: state_name = "FALL"; break;
        case PlayerState::Land: state_name = "LAND"; break;
        case PlayerState::Climb: state_name = "CLIMB"; break;
    }

    std::string boss_line = "BOSS NONE";
    for (const Enemy& e : enemies_) {
        if (!e.tuning().boss) continue;
        boss_line = e.alive() ? std::format("BOSS {}/{}{}", e.health().current, e.health().max,
                                            e.phase2() ? " P2" : "")
                              : std::string("BOSS DEFEATED");
    }

    const std::string lines[] = {
        std::format("FPS {:.0f}", info.fps),
        std::format("HP {}/{} MANA {}/{}", player_hp_.current, player_hp_.max, mana_, kMaxMana),
        std::format("STATE {} GROUND {}", state_name, player_.on_ground() ? 1 : 0),
        std::format("ENEMIES {}/{}", enemies_alive(), enemies_.size()),
        boss_line,
        std::format("RESPAWN {}", respawns_),
        std::format("TICK {}", ticks_),
    };
    const Color shadow{0, 0, 0, 255};
    const Color text{255, 230, 90, 255};
    int line_y = 4;
    for (const std::string& line : lines) {
        debug::draw_text(target, 5, line_y + 1, line, shadow);
        debug::draw_text(target, 4, line_y, line, text);
        line_y += 7;
    }
}

}  // namespace fax::game
