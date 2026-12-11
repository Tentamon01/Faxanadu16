#include "scenes/world_scene.h"

#include <cmath>
#include <algorithm>
#include <filesystem>
#include <format>
#include <stdexcept>

#include "gfx/draw.h"
#include "gfx/image.h"
#include "gfx/lighting.h"
#include "gfx/ui.h"
#include "scenes/editor_scene.h"
#include "scenes/menu_scenes.h"
#include "world/background.h"

namespace fax::game {

namespace {

constexpr const char* kHeroPath = "content/world/player/hero_look.json";
constexpr const char* kTuningPath = "content/world/player/tuning.json";
constexpr const char* kRpgPath = "content/world/rpg.json";
constexpr const char* kUiPath = "content/world/ui";
constexpr int kArrivalTicks = 150;
constexpr int kFloatTicks = 60;
constexpr int kScreenSlideTicks = 36;  // the view glides to the next screen in a little over half a second
constexpr Color kGold{240, 208, 128, 255};
constexpr Color kText{236, 236, 244, 255};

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

// The light a spell sheds: the average of the bright pixels in its row of pictures.
Color light_of(const Image& spells, int row) {
    int r = 0, g = 0, b = 0, count = 0;
    for (int y = row * ui::kSpellHeight; y < (row + 1) * ui::kSpellHeight; ++y) {
        for (int x = 0; x < spells.width(); ++x) {
            const Color pixel = spells.get(x, y);
            if (pixel.a < 128 || std::max({pixel.r, pixel.g, pixel.b}) < 160) continue;
            r += pixel.r;
            g += pixel.g;
            b += pixel.b;
            ++count;
        }
    }
    if (count == 0) return Color{255, 255, 255, 255};
    return Color{static_cast<std::uint8_t>(r / count), static_cast<std::uint8_t>(g / count),
                 static_cast<std::uint8_t>(b / count), 255};
}

Color darker(Color c) {
    return Color{static_cast<std::uint8_t>(c.r / 2), static_cast<std::uint8_t>(c.g / 2),
                 static_cast<std::uint8_t>(c.b / 2), 255};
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

WorldScene::WorldScene(int view_width, int view_height, const std::string& start_map,
                       KeyboardSetup* keyboard, EditorDevice* editor, std::string source_dir,
                       std::string save_path, bool continue_game)
    : view_width_(view_width),
      view_height_(view_height),
      keyboard_(keyboard),
      editor_(editor),
      source_dir_(std::move(source_dir)),
      save_path_(std::move(save_path)),
      walker_(load_tuning_or_throw()) {
    start_map_ = start_map;
    std::string error;
    if (!load_hero_look(kHeroPath, look_, error)) throw std::runtime_error(error);
    if (!load_ui_art(kUiPath, art_, error)) throw std::runtime_error(error);
    for (int row = 0; row < art_.spells.height() / ui::kSpellHeight; ++row) {
        shot_light_.push_back(light_of(art_.spells, row));
    }
    for (int i = 0; i <= static_cast<int>(PlayerState::Climb); ++i) {
        const char* clip = clip_name(static_cast<PlayerState>(i));
        if (!look_.base.animations.find(clip)) {
            throw std::runtime_error(std::format("{}: animations must include \"{}\"", kHeroPath, clip));
        }
    }
    if (!walker_.start(start_map, error)) throw std::runtime_error(error);
    if (!load_rpg_data(kRpgPath, rpg_, error)) throw std::runtime_error(error);
    character_ = Character(rpg_);
    if (continue_game && !save_path_.empty()) {
        SaveGame saved;
        std::string unused;
        if (read_save(save_path_, saved, unused) && walker_.start(saved.map, unused)) {
            apply_save(saved, rpg_, character_);
            world_.restore(saved.flags);
            saved_map_ = saved.map;
        } else if (!walker_.start(start_map, error)) {  // a failed start may have left the walker half set
            throw std::runtime_error(error);
        }
    }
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
    const auto compose = [&](SpriteSheet& into, HeroView view) {
        return compose_hero_sheet(look_, weapon, armor, into, error, shield, view);
    };
    if (!compose(hero_sheet_, {}) || !compose(hero_sheet_left_, {.facing_left = true}) ||
        !compose(hero_sheathed_, {.sheathed = true}) ||
        !compose(hero_sheathed_left_, {.facing_left = true, .sheathed = true}) ||
        !compose(hero_behind_, {.sheathed = true, .from_behind = true})) {
        throw std::runtime_error(error);
    }
    worn_ = worn;
}

void WorldScene::load_enemy_art() {
    std::vector<std::string> paths;
    for (const EnemySpawn& spawn : walker_.map().enemies) {
        paths.push_back(spawn.enemy.sprite);
        if (spawn.enemy.minion) paths.push_back(spawn.enemy.minion->sprite);
    }
    for (const std::string& path : paths) {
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
            const bool struck = e.state() == EnemyState::Hurt && e.state_age() < 6;
            CellStyle style;
            if (struck) {
                style.mix = 224;  // a white flash
            } else if (e.phase2()) {
                const int wave = static_cast<int>(ticks_ / 3 % 16);
                style.tint = Color{255, 56, 40, 255};
                style.mix = 20 + (wave < 8 ? wave : 15 - wave) * 8;  // a slow pulse
            }
            if (!blink || struck) {
                art->second.sheet.draw_cell_styled(target, cell, b.x + b.w / 2 - size.w / 2 - cam_x, top - cam_y,
                                                   e.facing_left(), style);
            }
        }
        if (e.health().current < e.health().max && !e.tuning().boss) {
            const int width = std::clamp(b.w, 16, 48);
            const math::Rect frame{b.x + b.w / 2 - width / 2 - cam_x, top - 6 - cam_y, width, 4};
            const int filled = std::max(1, (width - 2) * e.health().current / e.health().max);
            draw::fill_rect(target, frame, Color{16, 10, 24, 255});
            draw::fill_rect(target, math::Rect{frame.x + 1, frame.y + 1, filled, 1}, Color{248, 112, 128, 255});
            draw::fill_rect(target, math::Rect{frame.x + 1, frame.y + 2, filled, 1}, Color{176, 40, 72, 255});
        }
    }
}

void WorldScene::draw_shots(Image& target) const {
    const int rows = art_.spells.height() / ui::kSpellHeight;
    for (const Projectile& p : battle_.projectiles()) {
        const math::Rect r = p.rect();
        const int row = std::clamp(p.shot, 0, rows - 1);
        const int frame = static_cast<int>(ticks_ / 3 % ui::kSpellFrames);
        const math::Rect from{frame * ui::kSpellWidth, row * ui::kSpellHeight, ui::kSpellWidth, ui::kSpellHeight};
        // The picture's head leads the way: it overlaps the front of the shot and the tail trails behind.
        const bool left = p.vx < 0;
        const int x = left ? r.x - 2 : r.right() + 2 - ui::kSpellWidth;
        draw::blit_region(target, art_.spells, from, x - camera_.x(),
                          r.y + r.h / 2 - ui::kSpellHeight / 2 - camera_.y(), 1, left);
    }
}

// What the enemies fire: a small glowing orb with a dark rim, pulsing.
void WorldScene::draw_enemy_shots(Image& target) const {
    for (const EnemyShot& shot : battle_.enemy_shots()) {
        const math::Rect r = shot.rect();
        const double cx = r.x + r.w / 2.0 - 0.5 - camera_.x();
        const double cy = r.y + r.h / 2.0 - 0.5 - camera_.y();
        const double radius = r.w / 2.0 + 1.2 + ((ticks_ / 4) % 2 ? 0.4 : 0.0);
        const int reach = static_cast<int>(radius) + 1;
        for (int dy = -reach; dy <= reach; ++dy) {
            for (int dx = -reach; dx <= reach; ++dx) {
                const double d = std::sqrt(static_cast<double>(dx * dx + dy * dy));
                if (d > radius) continue;
                const Color colour = d < radius * 0.45   ? Color{255, 246, 214, 255}
                                     : d < radius * 0.8  ? Color{255, 142, 64, 255}
                                                         : Color{70, 24, 52, 255};
                target.set(static_cast<int>(std::lround(cx)) + dx, static_cast<int>(std::lround(cy)) + dy, colour);
            }
        }
    }
}

void WorldScene::draw_pickups(Image& target) const {
    // A loaf of bread, 10 x 6: o outline, c crust, h lit crust, s a score mark.
    static const char* const kLoaf[6] = {"..oooooo..", ".ohhhcsco.", "ohhcscscco", "occcccccco", ".occcccco.", "..oooooo.."};
    const auto loaf_colour = [](char key) {
        switch (key) {
            case 'o': return Color{82, 46, 34, 255};
            case 'h': return Color{244, 196, 112, 255};
            case 's': return Color{140, 80, 42, 255};
            default: return Color{204, 136, 66, 255};
        }
    };
    for (const Pickup& p : battle_.pickups()) {
        if (p.age > Battle::kPickupLife - 120 && p.age / 6 % 2 == 0) continue;  // blinks before it goes
        const int bob = static_cast<int>((ticks_ / 16 + math::coord_to_pixels(p.pos.x) / 8) % 4);
        const int lift = bob == 3 ? 1 : bob;  // 0 1 2 1
        const int x = math::coord_to_pixels(p.pos.x) + 4 - camera_.x();
        const int y = math::coord_to_pixels(p.pos.y) + 8 - lift - camera_.y();
        if (p.kind == PickupKind::Coin) {
            ui::mini_icon(target, art_, ui::Mini::Coin, x - ui::kMiniSize / 2, y - ui::kMiniSize);
            continue;
        }
        for (int row = 0; row < 6; ++row) {
            for (int column = 0; column < 10; ++column) {
                if (kLoaf[row][column] == '.') continue;
                target.set(x - 5 + column, y - 6 + row, loaf_colour(kLoaf[row][column]));
            }
        }
    }
}

// Hit points and mana at the top left, gold at the top right.
void WorldScene::draw_status(Image& target) const {
    ui::panel(target, math::Rect{3, 3, 83, 32}, art_);
    const auto row = [&](int y, ui::Mini icon, const Health& value, Color fill) {
        ui::mini_icon(target, art_, icon, 8, y);
        ui::bar(target, math::Rect{22, y + 2, 58, 7}, value.current, std::max(1, value.max), fill);
    };
    row(7, ui::Mini::Heart, character_.hp, Color{212, 52, 82, 255});
    row(19, ui::Mini::Drop, character_.mana, Color{54, 142, 214, 255});

    const std::string money = std::to_string(character_.gold);
    const int width = ui::text_width(money) + 28;
    const math::Rect box{view_width_ - 3 - width, 3, width, 20};
    ui::panel(target, box, art_);
    ui::mini_icon(target, art_, ui::Mini::Coin, box.x + 6, box.y + 4);
    ui::draw_text(target, box.x + 20, box.y + 6, money, kGold);
}

// A small centred sign, faded in and out by `alpha` (0 to 256).
void WorldScene::draw_banner(Image& target, const std::string& text, int y, int alpha) const {
    Image banner(ui::text_width(text) + 24, 20);
    ui::panel(banner, math::Rect{0, 0, banner.width(), banner.height()}, art_);
    ui::draw_text(banner, 12, 6, text, kGold);
    ui::fade_in(target, banner, view_width_ / 2 - banner.width() / 2, y, alpha);
}

// What a person says, at the top of the screen so that the people stay in view.
void WorldScene::draw_speech(Image& target, const MapNpc& speaker) const {
    const math::Rect box{8, 6, view_width_ - 16, 60};
    ui::panel(target, box, art_);

    draw_portrait(target, speaker, box.x + 7, box.y + 7);

    const int text_x = box.x + 66;
    ui::draw_text(target, text_x, box.y + 9, speaker.title, kGold);
    int line_y = box.y + 23;
    for (const std::string& line : ui::wrap(walker_.speech(), ui::kSpeechWidth)) {
        ui::draw_text(target, text_x, line_y, line, kText);
        line_y += ui::kLineHeight;
    }
    if (ticks_ / 20 % 2 == 0) ui::icon(target, art_, ui::Icon::Down, box.right() - 21, box.bottom() - 18);
}

// "Up: ..." above the hero's head: talk to a person or go through a door.
void WorldScene::draw_prompt(Image& target, const std::string& label) const {
    const math::Rect body = walker_.player().box();
    const int width = ui::text_width(label) + 32;
    const int x = std::clamp(body.x + body.w / 2 - camera_.x() - width / 2, 2, view_width_ - width - 2);
    const int y = std::max(38, body.bottom() - look_.anchor_y - camera_.y() - 20);  // clear of the head
    ui::panel(target, math::Rect{x, y, width, 22}, art_);
    ui::icon(target, art_, ui::Icon::Up, x + 5, y + 3);
    ui::draw_text(target, x + 24, y + 8, label, kText);
}

void WorldScene::reset_camera() {
    world_.apply(walker_.map_path(), walker_.mutable_map());
    camera_.set_view_size(view_width_, view_height_);
    camera_.set_world_size(walker_.map().tilemap.pixel_width(), walker_.map().tilemap.pixel_height());
    camera_.set_dead_zone(math::Rect{view_width_ / 2 - 48, view_height_ / 2 - 32, 96, 64});
    const math::Rect box = walker_.player().box();
    camera_.snap_to_screen(box.x + box.w / 2, box.y + box.h / 2);
    seen_changes_ = walker_.map_changes();
    arrival_ticks_ = kArrivalTicks;
    notice_ticks_ = 0;
    floating_.clear();
    boss_raged_ = false;
    load_enemy_art();
    const math::Rect screen = camera_.screen_rect();
    battle_.enter(walker_.map_path(), walker_.map(), &screen);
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

// Chests open with Up; a swing of the sword that reaches a secret wall breaks it.
void WorldScene::use_secrets(const InputState& input) {
    const std::string& path = walker_.map_path();
    if (const auto& blow = battle_.sword_rect()) {
        if (world_.strike(path, walker_.mutable_map(), *blow)) {
            notice_ = "The rock gives way.";
            notice_ticks_ = 150;
        }
    }
    if (input.just_pressed(Action::Up) && !walker_.npc_here() && !walker_.door_here()) {
        if (const MapChest* chest = world_.chest_near(path, walker_.map(), walker_.player().box())) {
            std::string what;
            if (world_.open_chest(path, *chest, rpg_, character_, what) == WorldState::ChestResult::Opened) {
                notice_ = "Found " + what + ".";
            } else {
                notice_ = "Your pack is full.";
            }
            notice_ticks_ = 200;
        }
    }
}

// A small chest, drawn in code: shut with a gold band, or standing open and empty.
void WorldScene::draw_chests(Image& target) const {
    const Color wood{116, 72, 44, 255}, dark{62, 38, 30, 255}, band{236, 188, 72, 255}, light{168, 112, 66, 255};
    for (const MapChest& chest : walker_.map().chests) {
        const bool open = world_.chest_open(walker_.map_path(), chest);
        const int x = chest.x - 8 - camera_.x();
        const int y = chest.floor - 12 - camera_.y();
        draw::fill_rect(target, math::Rect{x, y + 5, 16, 7}, wood);
        draw::fill_rect(target, math::Rect{x, y + 11, 16, 1}, dark);
        draw::fill_rect(target, math::Rect{x + 7, y + 5, 2, 7}, band);
        if (open) {
            draw::fill_rect(target, math::Rect{x + 1, y + 5, 14, 2}, dark);                // the empty inside
            draw::fill_rect(target, math::Rect{x - 1, y, 16, 3}, wood);                    // the lid, thrown back
            draw::fill_rect(target, math::Rect{x - 1, y, 16, 1}, light);
        } else {
            draw::fill_rect(target, math::Rect{x, y + 1, 16, 5}, light);
            draw::fill_rect(target, math::Rect{x, y + 5, 16, 1}, dark);
            draw::fill_rect(target, math::Rect{x + 7, y + 1, 2, 5}, band);
            draw::fill_rect(target, math::Rect{x + 7, y + 5, 2, 2}, dark);
            if ((ticks_ / 30) % 4 == 0) draw::fill_rect(target, math::Rect{x + 12, y + 2, 1, 1}, Color{255, 246, 214, 255});
        }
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
    for (const Enemy& e : battle_.enemies()) {  // a boss in its second phase glows
        if (!e.alive() || !e.phase2()) continue;
        const math::Rect b = e.box();
        lights.push_back(Light{b.x + b.w / 2, b.y + b.h / 2, 88, Color{255, 84, 56, 255}, 30, 30});
    }
    for (const Projectile& p : battle_.projectiles()) {
        const math::Rect r = p.rect();
        lights.push_back(Light{r.x + r.w / 2, r.y + r.h / 2, 44, spell_light(p.shot), 40, 64});
    }
    for (const Pickup& p : battle_.pickups()) {  // drops glint so they are not missed
        lights.push_back(Light{math::coord_to_pixels(p.pos.x) + 4, math::coord_to_pixels(p.pos.y), 24,
                               Color{190, 164, 112, 255}, 0, 56});
    }
    apply_lighting(target, map.ambient, lights, camera_.x(), camera_.y(), ticks_);
    apply_glows(target, lights, camera_.x(), camera_.y(), ticks_);
}

Color WorldScene::spell_light(int shot) const {
    return shot_light_[static_cast<std::size_t>(std::clamp(shot, 0, static_cast<int>(shot_light_.size()) - 1))];
}

void WorldScene::show_events() {
    const auto spray = [&](int x, int y, int amount, Color color, Color late, bool glow = true) {
        burst(particles_, effects_rng_, x, y, amount, color, late, glow);
    };
    for (const BattleEvent& event : battle_.events()) {
        switch (event.kind) {
            case BattleEventKind::EnemyHit:
                spray(event.x, event.y, 10, Color{255, 250, 214, 255}, Color{255, 164, 56, 255});
                break;
            case BattleEventKind::EnemyDefeated: {
                // A small blast where it stood: a flash, embers, a puff of smoke. A boss goes up in a larger one.
                const Enemy& enemy = battle_.enemies()[static_cast<std::size_t>(event.enemy)];
                const bool boss = enemy.tuning().boss;
                blasts_.push_back(Blast{event.x, event.y, boss ? 16 : 7, 0, boss ? 22 : 12});
                spray(event.x, event.y, boss ? 70 : 8, Color{255, 248, 214, 255}, Color{226, 88, 36, 255});
                spray(event.x, event.y, boss ? 24 : 4, Color{120, 110, 118, 255}, Color{56, 50, 62, 255}, false);
                break;
            }
            case BattleEventKind::SpellImpact:
                spray(event.x, event.y, 24, spell_light(event.shot), darker(spell_light(event.shot)));
                break;
            case BattleEventKind::HeroHurt:
                spray(event.x, event.y, 12, Color{255, 128, 120, 255}, Color{156, 24, 52, 255});
                break;
            case BattleEventKind::PickupTaken: {
                const bool bread = event.item == "bread";
                if (bread ? event.amount > 0 : true) {
                    floating_.push_back(Floating{bread ? std::format("+{} HP", event.amount)
                                                       : std::format("+{} gold", event.amount),
                                                 event.x, event.y - 14});
                }
                const Color glint = bread ? Color{255, 168, 120, 255} : Color{255, 226, 140, 255};
                for (int i = 0; i < 8; ++i) {  // twinkles drifting up
                    Particle p;
                    p.x = math::pixels_to_coord(event.x + effects_rng_.range(-6, 6));
                    p.y = math::pixels_to_coord(event.y + effects_rng_.range(-8, 4));
                    p.vy = effects_rng_.range(-12, -5);
                    p.life = effects_rng_.range(20, 32);
                    p.color = p.late = glint;
                    p.glow = true;
                    p.pulse = effects_rng_.range(10, 18);
                    particles_.emit(p);
                }
                break;
            }
        }
    }
}

void WorldScene::age_effects() {
    for (Floating& f : floating_) ++f.age;
    std::erase_if(floating_, [](const Floating& f) { return f.age >= kFloatTicks; });
    for (Blast& b : blasts_) ++b.age;
    std::erase_if(blasts_, [](const Blast& b) { return b.age >= b.life; });
    const auto speck = [&](int x, int y, math::Coord vx, math::Coord vy, int life, Color color) {
        Particle p;
        p.x = math::pixels_to_coord(x);
        p.y = math::pixels_to_coord(y);
        p.vx = vx;
        p.vy = vy;
        p.life = life;
        p.color = color;
        p.late = darker(color);
        p.glow = true;
        particles_.emit(p);
    };
    if (ticks_ % 2 == 0) {  // spells leave a trail
        for (const Projectile& p : battle_.projectiles()) {
            const math::Rect r = p.rect();
            speck(p.vx > 0 ? r.x - 4 : r.right() + 4, r.y + r.h / 2 + effects_rng_.range(-3, 3), -p.vx / 8,
                  effects_rng_.range(-4, 4), effects_rng_.range(10, 18), spell_light(p.shot));
        }
    }
    for (const Enemy& e : battle_.enemies()) {  // a boss in its second phase sheds embers
        if (!e.alive() || !e.phase2()) continue;
        const math::Rect b = e.box();
        if (!boss_raged_) {
            boss_raged_ = true;
            burst(particles_, effects_rng_, b.x + b.w / 2, b.y + b.h / 2, 60, Color{255, 150, 90, 255},
                  Color{150, 24, 36, 255}, true);
        }
        if (ticks_ % 3 == 0) {
            speck(effects_rng_.range(b.x - 6, b.right() + 6), effects_rng_.range(b.y - 8, b.bottom()),
                  effects_rng_.range(-3, 3), effects_rng_.range(-10, -4), effects_rng_.range(24, 44),
                  Color{255, 124, 64, 255});
        }
    }
}

// A round flash that swells, burns orange and thins to a ring of dark red: a pixel disc per frame.
void WorldScene::draw_blasts(Image& target) const {
    for (const Blast& b : blasts_) {
        const double t = static_cast<double>(b.age) / b.life;
        const double radius = b.radius * (0.35 + 0.95 * std::sqrt(t)) * (1.0 - 0.25 * t);
        const int reach = static_cast<int>(radius) + 1;
        for (int dy = -reach; dy <= reach; ++dy) {
            for (int dx = -reach; dx <= reach; ++dx) {
                const double d = std::sqrt(static_cast<double>(dx * dx + dy * dy));
                if (d > radius) continue;
                const double edge = d / radius;  // 0 in the middle, 1 at the rim
                Color colour;
                if (t < 0.2) {
                    colour = edge < 0.6 ? Color{255, 252, 230, 255} : Color{255, 222, 120, 255};
                } else if (t < 0.5) {
                    colour = edge < 0.4 ? Color{255, 236, 150, 255} : edge < 0.8 ? Color{255, 150, 56, 255}
                                                                                 : Color{214, 74, 40, 255};
                } else {
                    if (edge < 0.55 && (dx + dy) % 2 == 0) continue;  // thinning from the middle, like smoke
                    colour = edge < 0.8 ? Color{176, 66, 44, 255} : Color{96, 44, 52, 255};
                    if (t > 0.8 && (dx + dy + b.age) % 3 != 0) continue;
                }
                target.set(b.x + dx - camera_.x(), b.y + dy - camera_.y(), colour);
            }
        }
    }
}

void WorldScene::draw_floating(Image& target) const {
    for (const Floating& f : floating_) {
        Image words(ui::text_width(f.text) + 2, 12);
        ui::draw_text(words, 0, 1, f.text, kGold);
        ui::fade_in(target, words, f.x - words.width() / 2 - camera_.x(), f.y - f.age / 3 - camera_.y(),
                    std::min((kFloatTicks - f.age) * 16, 256));
    }
}

// The name and health of a boss that is in sight, along the bottom of the screen.
void WorldScene::draw_boss_bar(Image& target) const {
    for (const Enemy& e : battle_.enemies()) {
        const math::Rect b = e.box();
        if (!e.alive() || !e.tuning().boss || b.right() < camera_.x() || b.x > camera_.x() + view_width_ ||
            b.bottom() < camera_.y() || b.y > camera_.y() + view_height_) {
            continue;
        }
        const math::Rect box{view_width_ / 2 - 100, view_height_ - 27, 200, 24};
        ui::panel(target, box, art_);
        ui::draw_text(target, box.x + 9, box.y + 9, e.tuning().name, kGold);
        const int left = box.x + 16 + ui::text_width(e.tuning().name);
        ui::bar(target, math::Rect{left, box.y + 8, box.right() - 8 - left, 9}, e.health().current, e.health().max,
                e.phase2() ? Color{236, 92, 40, 255} : Color{188, 40, 80, 255});
        return;
    }
}

// The view stays on its screen until the hero leaves it, then flips to the next, as in the first Zelda.
void WorldScene::follow_player() {
    const math::Rect box = walker_.player().box();
    if (camera_.flip_to(box.x + box.w / 2, box.y + box.h / 2, kScreenSlideTicks)) enter_screen();
}

// What the screen holds is created afresh each time it is entered, so that its enemies are back.
void WorldScene::enter_screen() {
    floating_.clear();
    blasts_.clear();
    boss_raged_ = false;
    const math::Rect screen = camera_.screen_rect();
    battle_.enter_screen(walker_.map(), screen);
}

void WorldScene::open_editor(SceneCommands& commands) {
    menu_open_ = true;
    commands.push(std::make_unique<EditorScene>(
        *this, art_, rpg_.items, hero_sheet(rpg_, walker_.player().tuning()), *editor_,
        [this](const HeroSheet& sheet, bool restart, std::string& error) {
            return save_hero_sheet(sheet, restart, error);
        }));
}

// Writes into the project first, so that a rebuild cannot undo it, then into the copy the game reads.
bool WorldScene::save_hero_sheet(const HeroSheet& sheet, bool restart, std::string& error) {
    if (!source_dir_.empty() && std::filesystem::exists(source_dir_ + "/" + kRpgPath) &&
        !save_hero(sheet, source_dir_ + "/" + kRpgPath, source_dir_ + "/" + kTuningPath, error)) {
        return false;
    }
    RpgData data;
    PlayerTuning tuning;
    if (!save_hero(sheet, kRpgPath, kTuningPath, error) || !load_rpg_data(kRpgPath, data, error) ||
        !load_player_tuning(kTuningPath, tuning, error)) {
        return false;
    }
    // Item definitions are unchanged, and the editor holds a reference to them, so they stay where they are.
    rpg_.ranks = data.ranks;
    rpg_.start_level = data.start_level;
    rpg_.start_equipment = data.start_equipment;
    rpg_.start_items = data.start_items;
    rpg_.hero_name = data.hero_name;
    walker_.set_tuning(tuning);
    if (restart) {
        character_ = Character(rpg_);
    } else {
        character_.restore_all(rpg_);  // new maximums apply at once
    }
    refresh_hero_art();
    return true;
}

void WorldScene::meet_priest() {
    if (character_.rank_up(rpg_)) {
        notice_ = std::format("You are now a {}.", rpg_.ranks[character_.rank_index(rpg_)].name);
    } else {
        const std::size_t next = character_.rank_index(rpg_) + 1;
        notice_ = next < rpg_.ranks.size()
                      ? std::format("{} more experience is needed.", rpg_.ranks[next].experience - character_.experience)
                      : std::string("There is no higher rank.");
    }
    if (!save_path_.empty()) {
        std::string error;
        SaveGame book = capture_save(character_, rpg_, walker_.map_path());
        book.flags.assign(world_.flags().begin(), world_.flags().end());
        if (write_save(save_path_, book, error)) {
            saved_map_ = walker_.map_path();
            notice_ = "Your journey is written. " + notice_;
        } else {
            notice_ = "The book could not be written.";
        }
    }
    notice_ticks_ = 240;
}

void WorldScene::draw_boxes(Image& target) const {
    const auto outline = [&](const math::Rect& r, Color color) {
        const int x = r.x - camera_.x();
        const int y = r.y - camera_.y();
        draw::fill_rect(target, math::Rect{x, y, r.w, 1}, color);
        draw::fill_rect(target, math::Rect{x, y + r.h - 1, r.w, 1}, color);
        draw::fill_rect(target, math::Rect{x, y, 1, r.h}, color);
        draw::fill_rect(target, math::Rect{x + r.w - 1, y, 1, r.h}, color);
    };
    outline(Battle::hero_body(walker_.player()), Color{80, 255, 120, 255});
    if (battle_.swinging()) {
        const int reach = look_.weapon(character_.equipped(ItemCategory::Weapon)).reach;
        outline(Battle::sword_box(walker_.player(), reach), Color{255, 230, 80, 255});
    }
    for (const Enemy& e : battle_.enemies()) {
        if (!e.alive()) continue;
        outline(e.body(), Color{255, 80, 80, 255});
        if (e.attack_active()) outline(e.attack_hitbox().rect, Color{255, 230, 80, 255});
    }
    for (const Projectile& p : battle_.projectiles()) outline(p.rect(), Color{255, 230, 80, 255});
}

void WorldScene::update(const InputState& input, SceneCommands& commands) {
    ++ticks_;
    menu_open_ = false;  // only the top scene is updated
    refresh_hero_art();  // a menu may have changed what is worn
    if (editor_ && input.just_pressed(Action::Editor) && !walker_.speaker()) {
        open_editor(commands);
        return;
    }
    if (keyboard_ && input.just_pressed(Action::Setup) && !walker_.speaker()) {
        menu_open_ = true;
        commands.push(std::make_unique<ControlsScene>(*this, art_, *keyboard_));
        return;
    }
    if (input.just_pressed(Action::Start) && !walker_.speaker()) {
        menu_open_ = true;
        commands.push(std::make_unique<StatusScene>(*this, rpg_, character_, art_, hero_sheet_,
                                                     look_.anchor_x, keyboard_));
        return;
    }
    if (camera_.sliding()) {  // the view glides to the next screen: everything else holds still
        camera_.tick();
        age_effects();
        ambience_.update(particles_, camera_.view_rect());
        particles_.update();
        return;
    }
    std::string error;
    const bool was_talking = walker_.speaker() != nullptr;
    if (notice_ticks_ > 0) --notice_ticks_;
    if (arrival_ticks_ > 0) --arrival_ticks_;
    InputState walking = input;
    if ((battle_.casting() || battle_.swinging()) && walker_.player().on_ground()) {  // planted while striking
        walking.held &= ~(action_bit(Action::Left) | action_bit(Action::Right) | action_bit(Action::Jump));
        walking.pressed &= ~action_bit(Action::Jump);
    }
    if (!walker_.update(walking, error)) throw std::runtime_error(error);
    if (walker_.map_changes() != seen_changes_) reset_camera();
    if (const MapNpc* npc = walker_.take_service()) {
        menu_open_ = true;
        if (npc->service == "rank") {
            menu_open_ = false;
            meet_priest();
        } else if (npc->service == "heal") {
            commands.push(std::make_unique<HealScene>(*this, rpg_, character_, art_, *npc, keyboard_));
        } else {
            const auto stock = rpg_.shops.find(npc->service.substr(5));
            if (stock == rpg_.shops.end()) throw std::runtime_error("no shop stock named " + npc->service.substr(5));
            commands.push(std::make_unique<ShopScene>(*this, rpg_, character_, art_, npc, stock->second, keyboard_));
        }
        return;
    }
    if (input.just_pressed(Action::Debug)) show_boxes_ = !show_boxes_;
    walker_.mutable_player().set_run_delay(rpg_.ranks[character_.rank_index(rpg_)].run_delay);

    // Time stands still for a fight while talking or passing through a door.
    if (!was_talking && !walker_.speaker() && walker_.fade() == 0) {
        const int reach = look_.weapon(character_.equipped(ItemCategory::Weapon)).reach;
        battle_.update(input, walker_.map().tilemap, walker_.mutable_player(), character_, rpg_, reach);
        show_events();
        use_secrets(input);
        if (!character_.hp.alive()) {
            character_.revive(rpg_);
            if (!walker_.start(saved_map_.empty() ? start_map_ : saved_map_, error)) throw std::runtime_error(error);
            reset_camera();
            notice_ = saved_map_.empty() ? "You fell. You wake in town." : "You fell. You wake in the church.";
            notice_ticks_ = 180;
        }
    }

    const PlayerState pose = walker_.speaker() ? PlayerState::Idle : walker_.player().state();
    const bool strolling = pose == PlayerState::Run &&
                           std::abs(walker_.player().vx()) <= walker_.player().tuning().walk_speed &&
                           look_.base.animations.find("walk");
    anim_.play(look_.base.animations.find(strolling ? "walk" : clip_name(pose)));
    // Hanging still on a ladder, the hero holds the pose.
    if (pose != PlayerState::Climb || walker_.player().vy() != 0) anim_.update();
    follow_player();
    age_effects();
    ambience_.update(particles_, math::Rect{camera_.x(), camera_.y(), view_width_, view_height_});
    particles_.update();
}

void WorldScene::render(Image& target, const FrameInfo&) {
    refresh_hero_art();  // a menu on top may have just changed what is worn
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
    draw_chests(target);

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
    draw_blasts(target);
    draw_shots(target);
    draw_enemy_shots(target);

    const math::Rect body = walker_.player().box();
    // On a ladder the hero faces it and is seen from behind, whichever way they faced; a swing turns them side on.
    const bool behind = walker_.player().climbing() && !battle_.swinging() && !battle_.casting() &&
                        !look_.layers_from_behind.empty();
    const bool left = walker_.player().facing_left() && !behind;
    // The weapon is put away in safe places and on ladders, but a swing always shows it.
    const bool sheathed = (map.safe || walker_.player().climbing()) && !battle_.swinging();
    const SpriteSheet& sheet = behind     ? hero_behind_
                               : sheathed ? (left ? hero_sheathed_left_ : hero_sheathed_)
                                          : (left ? hero_sheet_left_ : hero_sheet_);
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
    if (battle_.hurt_ticks() > 0 && !behind) {  // only climbing is drawn from behind: there the flash must do
        cell = pose_at("hurt", Battle::kHurtPoseTicks - battle_.hurt_ticks());
    } else if (battle_.swinging()) {
        cell = pose_at("attack", battle_.swing_ticks());
    } else if (battle_.casting() && !behind) {
        cell = pose_at("cast", battle_.cast_ticks());
    }
    const bool blink = battle_.invulnerable() && battle_.hurt_ticks() == 0 && (ticks_ / 3) % 2 == 0;
    CellStyle hero_style;
    if (battle_.hurt_ticks() > Battle::kHurtPoseTicks - 6) {  // a red flash as the blow lands
        hero_style.tint = Color{255, 96, 88, 255};
        hero_style.mix = 144;
    }
    if (!blink) {
        sheet.draw_cell_styled(target, cell, body.x + body.w / 2 - anchor - cam_x,
                               body.bottom() - look_.anchor_y - cam_y, left, hero_style);
    }
    draw_enemies(target, true);
    // Light gathers in the free hand until the spell leaves it.
    if (battle_.casting() && battle_.cast_ticks() < Battle::kCastRelease) {
        const int x = body.x + body.w / 2 + (walker_.player().facing_left() ? -3 : 3) - cam_x;
        const int y = body.bottom() - 25 - cam_y;
        const int size = 1 + battle_.cast_ticks() / 2;
        draw::fill_rect(target, math::Rect{x - size, y, size * 2 + 1, 1}, Color{190, 225, 255, 255});
        draw::fill_rect(target, math::Rect{x, y - size, 1, size * 2 + 1}, Color{190, 225, 255, 255});
        draw::fill_rect(target, math::Rect{x - 1, y - 1, 3, 3}, Color{255, 255, 255, 255});
    }
    if (show_boxes_) draw_boxes(target);

    draw_props(target, true);
    for (const BackgroundLayer& layer : map.backgrounds) {
        if (layer.front) draw_background(target, layer, cam_x, cam_y, ticks_);
    }
    particles_.draw(target, cam_x, cam_y, false);
    draw_light(target);
    particles_.draw(target, cam_x, cam_y, true);
    draw_floating(target);

    if (menu_open_) {
        // the menu draws what it needs
    } else if (const MapNpc* speaker = walker_.speaker()) {
        draw_speech(target, *speaker);
    } else {
        draw_status(target);
        if (arrival_ticks_ > 0 && !map.name.empty()) {
            const int alpha = std::min((kArrivalTicks - arrival_ticks_) * 16, arrival_ticks_ * 8);
            draw_banner(target, map.name, 5, std::min(alpha, 256));
        }
        if (notice_ticks_ > 0) draw_banner(target, notice_, 40, std::min(notice_ticks_ * 8, 256));
        draw_boss_bar(target);
        if (walker_.npc_here()) {
            draw_prompt(target, "Talk");
        } else if (!walker_.door_here() &&
                   world_.chest_near(walker_.map_path(), map, walker_.player().box())) {
            draw_prompt(target, "Open");
        } else if (const MapDoor* door = walker_.door_here()) {
            draw_prompt(target, door->label.empty() ? std::string("Enter") : door->label);
        }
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
