#include "scenes/world_scene.h"

#include <algorithm>
#include <format>
#include <stdexcept>

#include "gfx/draw.h"
#include "gfx/image.h"
#include "gfx/lighting.h"
#include "gfx/ui.h"
#include "scenes/menu_scenes.h"
#include "world/background.h"

namespace fax::game {

namespace {

constexpr const char* kHeroPath = "content/world/player/hero_look.json";
constexpr const char* kTuningPath = "content/test/player/tuning.json";

PlayerTuning load_tuning_or_throw() {
    PlayerTuning tuning;
    std::string error;
    if (!load_player_tuning(kTuningPath, tuning, error)) throw std::runtime_error(error);
    return tuning;
}

// The clip for what an enemy is doing. "windup" and "hurt" are optional; without them the enemy
// flickers its attack pose as a warning and keeps walking when hit.
const AnimationClip* enemy_clip(const AnimationSet& clips, const Enemy& enemy, long long ticks) {
    const AnimationClip* clip = nullptr;
    if (enemy.state() == EnemyState::Attack) {
        clip = clips.find("attack");
    } else if (enemy.state() == EnemyState::Windup) {
        clip = clips.find("windup");
        if (!clip && (ticks / 4) % 2 == 0) clip = clips.find("attack");
    } else if (enemy.state() == EnemyState::Hurt) {
        clip = clips.find("hurt");
    }
    return clip ? clip : clips.find("move");
}

// The frame `tick` updates into a clip: a looping clip wraps, others hold their last frame.
int cell_at(const AnimationClip& clip, long long tick) {
    long long length = 0;
    for (const AnimationFrame& frame : clip.frames) length += frame.ticks;
    if (clip.loop) tick %= length;
    for (const AnimationFrame& frame : clip.frames) {
        if (tick < frame.ticks) return frame.cell;
        tick -= frame.ticks;
    }
    return clip.frames.back().cell;
}

const char* clip_name(PlayerState state) {
    switch (state) {
        case PlayerState::Idle: return "idle";
        case PlayerState::Run: return "run";
        case PlayerState::Jump: return "rise";
        case PlayerState::Fall: return "fall";
        case PlayerState::Land: return "land";
        case PlayerState::Climb: return "climb";
    }
    return "idle";
}

}  // namespace

WorldScene::WorldScene(int view_width, int view_height, const std::string& start_map)
    : view_width_(view_width), view_height_(view_height), walker_(load_tuning_or_throw()) {
    start_map_ = start_map;
    std::string error;
    if (!load_hero_look(kHeroPath, look_, error)) throw std::runtime_error(error);
    for (int i = 0; i <= static_cast<int>(PlayerState::Climb); ++i) {
        const char* clip = clip_name(static_cast<PlayerState>(i));
        if (!look_.base.animations.find(clip)) {
            throw std::runtime_error(std::format("{}: animations must include \"{}\"", kHeroPath, clip));
        }
    }
    if (!walker_.start(start_map, error)) throw std::runtime_error(error);
    if (!load_rpg_data("content/world/rpg.json", rpg_, error)) throw std::runtime_error(error);
    character_ = Character(rpg_);
    refresh_hero_art();
    anim_.play(look_.base.animations.find("idle"));
    reset_camera();
}

void WorldScene::refresh_hero_art() {
    const std::string& weapon = character_.equipped(ItemCategory::Weapon);
    const std::string& armor = character_.equipped(ItemCategory::Armor);
    const std::string& shield = character_.equipped(ItemCategory::Shield);
    const std::string worn = weapon + "|" + armor + "|" + shield;
    if (worn == worn_) return;
    std::string error;
    if (!compose_hero_sheet(look_, weapon, armor, hero_sheet_, error, shield)) throw std::runtime_error(error);
    worn_ = worn;
}

void WorldScene::load_enemy_art() {
    for (const EnemySpawn& spawn : walker_.map().enemies) {
        const std::string& path = spawn.enemy.sprite;
        if (path.empty() || enemy_art_.count(path)) continue;
        SpriteSheetAsset art;
        std::string error;
        if (!load_spritesheet_asset(path, art, error)) throw std::runtime_error(error);
        if (!art.animations.find("move") || !art.animations.find("attack")) {
            throw std::runtime_error(path + ": animations must include \"move\" and \"attack\"");
        }
        enemy_art_.emplace(path, std::move(art));
    }
}

void WorldScene::draw_enemies(Image& target, bool flying) const {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();
    for (const Enemy& e : battle_.enemies()) {
        if (!e.alive() || (e.tuning().gravity == 0) != flying) continue;
        const math::Rect b = e.box();
        const bool blink = e.invulnerable() && (ticks_ / 3) % 2 == 0;
        int top = b.y;
        const auto art = enemy_art_.find(e.tuning().sprite);
        if (art != enemy_art_.end()) {
            const AnimationClip* clip = enemy_clip(art->second.animations, e, ticks_);
            // Walking runs on the world clock; the other poses start with the state that shows them.
            const bool walking = clip == art->second.animations.find("move");
            const int cell = cell_at(*clip, walking ? ticks_ : e.state_age());
            const math::Rect size = art->second.sheet.cell_rect(cell);
            top = b.bottom() - size.h;
            if (!blink) {
                art->second.sheet.draw_cell(target, cell, b.x + b.w / 2 - size.w / 2 - cam_x, top - cam_y,
                                            e.facing_left());
            }
        }
        if (e.health().current < e.health().max) {
            const int width = std::max(1, b.w * e.health().current / e.health().max);
            draw::fill_rect(target, math::Rect{b.x - cam_x, top - 3 - cam_y, width, 2}, Color{255, 230, 90, 255});
        }
    }
}

void WorldScene::draw_shots(Image& target) const {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();
    for (const Projectile& p : battle_.projectiles()) {
        const math::Rect r = p.rect();
        draw::fill_rect(target, math::Rect{r.x - cam_x - 1, r.y - cam_y, r.w + 2, r.h}, Color{48, 90, 200, 255});
        draw::fill_rect(target, math::Rect{r.x - cam_x, r.y - cam_y, r.w, r.h}, Color{90, 200, 255, 255});
        draw::fill_rect(target, math::Rect{r.x - cam_x + 1, r.y - cam_y + 1, r.w - 2, r.h - 2},
                        Color{236, 252, 255, 255});
    }
}

void WorldScene::draw_pickups(Image& target) const {
    for (const Pickup& p : battle_.pickups()) {
        const int x = math::coord_to_pixels(p.pos.x) - camera_.x();
        const int y = math::coord_to_pixels(p.pos.y) - camera_.y();
        draw::fill_rect(target, math::Rect{x + 3, y, 2, 3}, Color{180, 128, 72, 255});
        draw::fill_rect(target, math::Rect{x + 1, y + 3, 6, 5}, Color{190, 36, 76, 255});
        draw::fill_rect(target, math::Rect{x + 2, y + 4, 1, 2}, Color{255, 190, 200, 255});
    }
}

// Place name, hit points, mana and gold, over a dark strip.
void WorldScene::draw_status(Image& target) const {
    const Color gold{236, 214, 150, 255};
    ui::draw_text(target, 6, 4, "HP", gold);
    ui::bar(target, math::Rect{22, 3, 80, 9}, character_.hp.current, character_.hp.max, Color{200, 48, 80, 255});
    ui::draw_text(target, 6, 15, "MP", gold);
    ui::bar(target, math::Rect{22, 14, 80, 9}, character_.mana.current, std::max(1, character_.mana.max),
            Color{48, 150, 200, 255});
    const std::string& name = walker_.map().name;
    ui::draw_text(target, view_width_ / 2 - ui::text_width(name) / 2, 4, name, gold);
    const std::string money = std::format("GOLD {}", character_.gold);
    ui::draw_text(target, view_width_ - 6 - ui::text_width(money), 4, money, gold);
}

void WorldScene::reset_camera() {
    camera_.set_view_size(view_width_, view_height_);
    camera_.set_world_size(walker_.map().tilemap.pixel_width(), walker_.map().tilemap.pixel_height());
    camera_.set_dead_zone(math::Rect{view_width_ / 2 - 48, view_height_ / 2 - 32, 96, 64});
    const math::Rect box = walker_.player().box();
    camera_.snap_to(box.x + box.w / 2, box.y + box.h / 2);
    seen_changes_ = walker_.map_changes();
    load_enemy_art();
    battle_.enter(walker_.map_path(), walker_.map());
    start_ambience();
}

void WorldScene::start_ambience() {
    std::uint32_t seed = 2166136261u;  // the same map always gets the same drift of leaves and fireflies
    for (const char c : walker_.map_path()) seed = (seed ^ static_cast<unsigned char>(c)) * 16777619u;
    particles_.clear();
    ambience_.start(walker_.map().weather, walker_.map().emitters, seed);
    const math::Rect view{camera_.x(), camera_.y(), view_width_, view_height_};
    for (int i = 0; i < 360; ++i) {  // already in the air when the hero arrives
        ambience_.update(particles_, view);
        particles_.update();
    }
}

void WorldScene::draw_props(Image& target, bool front) const {
    for (const MapProp& prop : walker_.map().props) {
        if (prop.front != front) continue;
        const int width = prop.image.width() / prop.frames;
        const int frame = static_cast<int>((ticks_ / prop.ticks + prop.x / 16) % prop.frames);
        const int left = prop.x - width / 2 - camera_.x();
        const int top = prop.floor - prop.image.height() - camera_.y();
        if (left >= view_width_ || left + width <= 0 || top >= view_height_) continue;
        for (int y = 0; y < prop.image.height(); ++y) {
            for (int x = 0; x < width; ++x) {
                const Color pixel = prop.image.get(frame * width + x, y);
                if (pixel.a >= 128) target.set(left + x, top + y, pixel);
            }
        }
    }
}

void WorldScene::draw_light(Image& target) const {
    const MapAsset& map = walker_.map();
    std::vector<Light> lights = map.lights;
    if (map.ambient.r + map.ambient.g + map.ambient.b < 600) {  // in a dark place the hero carries a faint light
        const math::Rect body = walker_.player().box();
        lights.push_back(Light{body.x + body.w / 2, body.y + body.h / 2, 84, Color{150, 140, 130, 255}, 12, 0});
    }
    for (const Enemy& e : battle_.enemies()) {
        const auto art = enemy_art_.find(e.tuning().sprite);
        if (!e.alive() || art == enemy_art_.end() || !art->second.light) continue;
        const math::Rect b = e.box();
        const int width = art->second.sheet.cell_width();
        Light light = *art->second.light;
        light.x = b.x + b.w / 2 - width / 2 + (e.facing_left() ? width - light.x : light.x);
        light.y += b.bottom() - art->second.sheet.cell_height();
        lights.push_back(light);
    }
    for (const Projectile& p : battle_.projectiles()) {
        const math::Rect r = p.rect();
        lights.push_back(Light{r.x + r.w / 2, r.y + r.h / 2, 44, Color{110, 190, 255, 255}, 40, 110});
    }
    apply_lighting(target, map.ambient, lights, camera_.x(), camera_.y(), ticks_);
    apply_glows(target, lights, camera_.x(), camera_.y(), ticks_);
}

void WorldScene::follow_player() {
    const math::Rect box = walker_.player().box();
    camera_.follow(box.x + box.w / 2, box.y + box.h / 2);
}

void WorldScene::update(const InputState& input, SceneCommands& commands) {
    ++ticks_;
    refresh_hero_art();  // a menu may have changed what is worn
    if (input.just_pressed(Action::Start) && !walker_.speaker()) {
        commands.push(std::make_unique<StatusScene>(*this, rpg_, character_));
        return;
    }
    std::string error;
    const bool was_talking = walker_.speaker() != nullptr;
    if (wake_ticks_ > 0) --wake_ticks_;
    if (!walker_.update(input, error)) throw std::runtime_error(error);
    if (walker_.map_changes() != seen_changes_) reset_camera();
    if (const MapNpc* npc = walker_.take_service()) {
        if (npc->service == "heal") {
            commands.push(std::make_unique<HealScene>(*this, rpg_, character_, npc->fee));
        } else {
            const auto stock = rpg_.shops.find(npc->service.substr(5));
            if (stock == rpg_.shops.end()) throw std::runtime_error("no shop stock named " + npc->service.substr(5));
            commands.push(std::make_unique<ShopScene>(*this, rpg_, character_, stock->second));
        }
        return;
    }

    // Time stands still for a fight while talking or passing through a door.
    if (!was_talking && !walker_.speaker() && walker_.fade() == 0) {
        const int reach = look_.weapon(character_.equipped(ItemCategory::Weapon)).reach;
        battle_.update(input, walker_.map().tilemap, walker_.mutable_player(), character_, rpg_, reach);
        if (!character_.hp.alive()) {
            character_.restore_all(rpg_);
            if (!walker_.start(start_map_, error)) throw std::runtime_error(error);
            reset_camera();
            wake_ticks_ = 180;
        }
    }

    const PlayerState pose = walker_.speaker() ? PlayerState::Idle : walker_.player().state();
    anim_.play(look_.base.animations.find(clip_name(pose)));
    anim_.update();
    follow_player();
    ambience_.update(particles_, math::Rect{camera_.x(), camera_.y(), view_width_, view_height_});
    particles_.update();
}

void WorldScene::render(Image& target, const FrameInfo&) {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();
    const MapAsset& map = walker_.map();

    target.fill(Color{24, 20, 34, 255});
    for (const BackgroundLayer& layer : map.backgrounds) {
        if (!layer.front) draw_background(target, layer, cam_x, cam_y, ticks_);
    }
    map.tilemap.draw(target, map.tileset, cam_x, cam_y, ticks_);

    const Color sign{236, 214, 150, 255};
    for (const MapDoor& door : map.doors) {
        if (!door.facade.empty()) {
            // Pixels with zero alpha are the sky around the building.
            const int left = door.area.x + door.area.w / 2 - door.facade.width() / 2 - cam_x;
            const int top = door.area.bottom() - door.facade.height() - cam_y;
            for (int y = 0; y < door.facade.height(); ++y) {
                for (int x = 0; x < door.facade.width(); ++x) {
                    const Color pixel = door.facade.get(x, y);
                    if (pixel.a >= 128) target.set(left + x, top + y, pixel);
                }
            }
            continue;
        }
        const math::Rect r{door.area.x - cam_x, door.area.y - cam_y, door.area.w, door.area.h};
        draw::fill_rect(target, r, Color{120, 90, 60, 255});
        draw::fill_rect(target, math::Rect{r.x + 3, r.y + 3, r.w - 6, r.h - 3}, Color{34, 24, 22, 255});
        ui::draw_text(target, r.x + r.w / 2 - ui::text_width(door.label) / 2, r.y - 10, door.label, sign);
    }

    draw_props(target, false);

    for (const MapNpc& npc : map.npcs) {
        const int frames = npc.sheet.width() / 32;
        const int frame = static_cast<int>((ticks_ / 36 + npc.x / 16) % frames);
        const int left = npc.x - 16 - cam_x;
        const int top = npc.floor - 48 - cam_y;
        for (int y = 0; y < 48; ++y) {
            for (int x = 0; x < 32; ++x) {
                const Color pixel = npc.sheet.get(frame * 32 + x, y);
                if (pixel.a >= 128) target.set(left + x, top + y, pixel);
            }
        }
    }

    draw_pickups(target);
    draw_enemies(target, false);
    draw_shots(target);

    const math::Rect body = walker_.player().box();
    const bool left = walker_.player().facing_left();
    const SpriteSheet& sheet = hero_sheet_;
    const int anchor = left ? sheet.cell_width() - look_.anchor_x : look_.anchor_x;
    // The swing and hurt poses replace the movement pose; the hero blinks while safe from further hits.
    int cell = anim_.cell();
    const auto pose_at = [&](const char* name, int tick) {
        const AnimationClip* clip = look_.base.animations.find(name);
        if (!clip) return cell;
        for (const auto& frame : clip->frames) {
            if (tick < frame.ticks) return frame.cell;
            tick -= frame.ticks;
        }
        return clip->frames.back().cell;
    };
    if (battle_.hurt_ticks() > 0) {
        cell = pose_at("hurt", Battle::kHurtPoseTicks - battle_.hurt_ticks());
    } else if (battle_.swinging()) {
        cell = pose_at("attack", battle_.swing_ticks());
    }
    const bool blink = battle_.invulnerable() && battle_.hurt_ticks() == 0 && (ticks_ / 3) % 2 == 0;
    if (!blink) sheet.draw_cell(target, cell, body.x + body.w / 2 - anchor - cam_x,
                    body.bottom() - look_.anchor_y - cam_y, left);
    draw_enemies(target, true);

    draw_props(target, true);
    for (const BackgroundLayer& layer : map.backgrounds) {
        if (layer.front) draw_background(target, layer, cam_x, cam_y, ticks_);
    }
    particles_.draw(target, cam_x, cam_y, false);
    draw_light(target);
    particles_.draw(target, cam_x, cam_y, true);

    draw_status(target);
    if (wake_ticks_ > 0) {
        const char* text = "YOU FELL. YOU WAKE IN TOWN.";
        ui::draw_text(target, view_width_ / 2 - ui::text_width(text) / 2, 40, text, sign);
    }
    const MapNpc* near = walker_.npc_here();
    const MapDoor* door = walker_.door_here();
    if (const MapNpc* speaker = walker_.speaker()) {
        const math::Rect box{8, view_height_ - 60, view_width_ - 16, 54};
        ui::window(target, box);
        ui::draw_text(target, box.x + 10, box.y + 8, speaker->title, sign);
        int line_y = box.y + 20;
        for (const std::string& line : ui::wrap(walker_.speech(), (box.w - 20) / ui::kAdvance)) {
            ui::draw_text(target, box.x + 10, line_y, line, Color{236, 236, 244, 255});
            line_y += 10;
        }
    } else if (near || door) {
        const std::string hint = near ? "UP: TALK" : "UP: " + door->label;
        ui::draw_text(target, view_width_ / 2 - ui::text_width(hint) / 2, view_height_ - 14, hint, sign);
    }

    if (walker_.fade() > 0) {
        const int keep = 256 - 256 * walker_.fade() / AreaWalker::kFadeTicks;
        std::uint8_t* pixel = target.data();
        for (std::size_t i = 0; i < target.byte_size(); i += 4) {
            for (int c = 0; c < 3; ++c) pixel[i + c] = static_cast<std::uint8_t>(pixel[i + c] * keep / 256);
        }
    }
}

}  // namespace fax::game
