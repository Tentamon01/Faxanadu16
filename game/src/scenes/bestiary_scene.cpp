#include "scenes/bestiary_scene.h"

#include <algorithm>
#include <filesystem>
#include <format>

#include "gfx/draw.h"
#include "gfx/image.h"
#include "gfx/ui.h"
#include "input/input_state.h"

namespace fax::game {

namespace {

namespace fs = std::filesystem;

constexpr int kTile = 16;
constexpr int kFloorRow = 12;
constexpr int kFloorY = kFloorRow * kTile;
constexpr int kHeroWidth = 12;
constexpr int kHeroHeight = 20;
constexpr const char* kEnemyDir = "content/world/enemies";

Tilemap make_arena() {
    constexpr int w = 24, h = 14;
    std::vector<std::uint16_t> tiles(static_cast<std::size_t>(w) * h, 0);
    std::vector<std::uint8_t> collision(static_cast<std::size_t>(w) * h, 0);
    for (int x = 0; x < w; ++x) {
        collision[static_cast<std::size_t>(kFloorRow) * w + x] = static_cast<std::uint8_t>(CollisionType::Solid);
        collision[static_cast<std::size_t>(h - 1) * w + x] = static_cast<std::uint8_t>(CollisionType::Solid);
    }
    for (int y = 0; y < h; ++y) {
        collision[static_cast<std::size_t>(y) * w] = static_cast<std::uint8_t>(CollisionType::Solid);
        collision[static_cast<std::size_t>(y) * w + w - 1] = static_cast<std::uint8_t>(CollisionType::Solid);
    }
    return Tilemap(w, h, kTile, std::move(tiles), std::move(collision));
}

const char* behaviour_name(const EnemyTuning& t) {
    if (!t.moves.empty()) return "moves";
    switch (t.behaviour) {
        case Behaviour::Walker: return t.gravity == 0 ? "flyer" : "walker";
        case Behaviour::Charger: return "charger";
        case Behaviour::Hopper: return "hopper";
        case Behaviour::Swooper: return "swooper";
        case Behaviour::Shooter: return "shooter";
    }
    return "?";
}

const char* state_name(EnemyState s) {
    switch (s) {
        case EnemyState::Patrol: return "patrol";
        case EnemyState::Chase: return "chase";
        case EnemyState::Windup: return "windup";
        case EnemyState::Attack: return "attack";
        case EnemyState::Recover: return "recover";
        case EnemyState::Hurt: return "hurt";
        case EnemyState::Dead: return "dead";
    }
    return "?";
}

const AnimationClip* clip_for(const AnimationSet& clips, const Enemy& e, long long ticks) {
    const AnimationClip* clip = nullptr;
    if (e.state() == EnemyState::Attack) {
        clip = clips.find("attack");
    } else if (e.state() == EnemyState::Windup) {
        clip = clips.find("windup");
        if (!clip && (ticks / 4) % 2 == 0) clip = clips.find("attack");
    } else if (e.state() == EnemyState::Hurt) {
        clip = clips.find("hurt");
    }
    return clip ? clip : clips.find("move");
}

int cell_at(const AnimationClip& clip, long long tick) {
    long long length = 0;
    for (const AnimationFrame& frame : clip.frames) length += frame.ticks;
    if (clip.loop && length > 0) tick %= length;
    for (const AnimationFrame& frame : clip.frames) {
        if (tick < frame.ticks) return frame.cell;
        tick -= frame.ticks;
    }
    return clip.frames.back().cell;
}

void frame(Image& target, const math::Rect& r, Color c) {
    draw::fill_rect(target, math::Rect{r.x, r.y, r.w, 1}, c);
    draw::fill_rect(target, math::Rect{r.x, r.bottom() - 1, r.w, 1}, c);
    draw::fill_rect(target, math::Rect{r.x, r.y, 1, r.h}, c);
    draw::fill_rect(target, math::Rect{r.right() - 1, r.y, 1, r.h}, c);
}

}  // namespace

BestiaryScene::BestiaryScene() : map_(make_arena()) {
    std::vector<std::string> files;
    for (const auto& item : fs::directory_iterator(kEnemyDir)) {
        const std::string file = item.path().filename().string();
        if (item.path().extension() == ".json" && file[0] != '_') files.push_back(item.path().generic_string());
    }
    std::sort(files.begin(), files.end());
    for (const std::string& path : files) {
        Entry entry;
        entry.path = path;
        std::string error;
        if (!load_enemy_tuning(path, entry.tuning, error)) continue;  // a broken file is the validator's to report
        load_art(entry.tuning.sprite);
        if (entry.tuning.minion) load_art(entry.tuning.minion->sprite);
        entries_.push_back(std::move(entry));
    }
    select(0);
}

void BestiaryScene::load_art(const std::string& sprite) {
    if (sprite.empty() || art_.count(sprite)) return;
    SpriteSheetAsset art;
    std::string error;
    if (load_spritesheet_asset(sprite, art, error) && art.animations.find("move")) art_.emplace(sprite, std::move(art));
}

void BestiaryScene::select(int index) {
    enemies_.clear();
    shots_.clear();
    if (entries_.empty()) return;
    index_ = (index + count()) % count();
    const EnemyTuning& t = entries_[static_cast<std::size_t>(index_)].tuning;
    const int y = t.gravity == 0 ? 110 : kFloorY - t.box.height - t.box.offset_y;
    enemies_.emplace_back(t, 280, y);
}

void BestiaryScene::update(const InputState& input, SceneCommands& commands) {
    if (input.just_pressed(Action::Start)) {
        commands.request_quit();
        return;
    }
    ++ticks_;
    if (entries_.empty()) return;
    if (input.just_pressed(Action::Jump)) select(index_ + 1);
    if (input.just_pressed(Action::Item)) select(index_ - 1);
    if (input.just_pressed(Action::Magic)) select(index_);
    if (input.just_pressed(Action::Up)) show_boxes_ = !show_boxes_;
    if (input.down(Action::Left)) hero_x_ -= 2;
    if (input.down(Action::Right)) hero_x_ += 2;
    hero_x_ = std::clamp(hero_x_, kTile, 24 * kTile - kTile - kHeroWidth);
    const math::Rect hero{hero_x_, kFloorY - kHeroHeight, kHeroWidth, kHeroHeight};

    if (input.just_pressed(Action::Attack) && !enemies_.empty()) {
        const bool left = enemies_.front().box().x < hero_x_;
        const Hitbox blow{math::Rect{left ? hero.x - 24 : hero.right(), hero.y + 2, 24, 14}, 3, left ? -28 : 28, -40};
        for (Enemy& e : enemies_) e.take_hit(blow);
    }

    for (Enemy& e : enemies_) {
        if (!e.alive()) continue;
        e.update(map_, hero);
        e.confine(math::Rect{kTile, 0, 22 * kTile, 14 * kTile});
    }
    int called = 0;
    for (Enemy& e : enemies_) {
        while (auto shot = e.take_shot()) shots_.push_back(*shot);
        called += e.take_summons();
    }
    const Enemy& boss = enemies_.front();
    if (boss.tuning().minion && called > 0) {
        int alive = static_cast<int>(enemies_.size()) - 1;
        for (int i = 0; i < called && alive < boss.tuning().max_minions; ++i, ++alive) {
            const math::Rect b = boss.box();
            const int x = b.x + b.w / 2 + (i % 2 ? -1 : 1) * (b.w / 2 + 20) - boss.tuning().minion->box.width / 2;
            enemies_.emplace_back(*boss.tuning().minion, std::clamp(x, 2 * kTile, 21 * kTile),
                                  kFloorY - boss.tuning().minion->box.height);
        }
    }
    for (EnemyShot& s : shots_) s.update(map_);
    std::erase_if(shots_, [](const EnemyShot& s) { return !s.alive; });
    // the enemy is put back a moment after it falls, so its moves can be watched again
    if (!enemies_.empty() && !enemies_.front().alive()) select(index_);
}

void BestiaryScene::render(Image& target, const FrameInfo&) {
    draw::fill_rect(target, math::Rect{0, 0, target.width(), target.height()}, Color{18, 22, 40, 255});
    draw::fill_rect(target, math::Rect{0, kFloorY, target.width(), target.height() - kFloorY}, Color{44, 52, 78, 255});
    draw::fill_rect(target, math::Rect{0, kFloorY, target.width(), 2}, Color{90, 104, 150, 255});

    if (entries_.empty()) {
        ui::draw_text(target, 8, 8, "NO ENEMY FILES FOUND", Color{255, 255, 255, 255});
        return;
    }
    for (const Enemy& e : enemies_) {
        if (!e.alive()) continue;
        const math::Rect b = e.box();
        const auto art = art_.find(e.tuning().sprite);
        if (art != art_.end()) {
            const AnimationClip* clip = clip_for(art->second.animations, e, ticks_);
            const bool walking = clip == art->second.animations.find("move");
            const int cell = cell_at(*clip, walking ? ticks_ : e.state_age());
            const math::Rect size = art->second.sheet.cell_rect(cell);
            CellStyle style;
            if (e.state() == EnemyState::Hurt && e.state_age() < 6) style.mix = 224;
            else if (e.phase2()) { style.tint = Color{255, 56, 40, 255}; style.mix = 60; }
            art->second.sheet.draw_cell_styled(target, cell, b.x + b.w / 2 - size.w / 2, b.bottom() - size.h,
                                               e.facing_left(), style);
        } else {
            draw::fill_rect(target, b, Color{160, 60, 160, 255});
        }
        if (show_boxes_) {
            frame(target, b, Color{80, 255, 120, 255});
            frame(target, e.body(), Color{255, 230, 80, 255});
            if (e.attack_active()) frame(target, e.attack_hitbox().rect, Color{255, 70, 70, 255});
        }
    }
    for (const EnemyShot& s : shots_) {
        draw::fill_rect(target, math::Rect{s.rect().x - 1, s.rect().y - 1, s.rect().w + 2, s.rect().h + 2}, Color{70, 24, 52, 255});
        draw::fill_rect(target, s.rect(), Color{255, 160, 70, 255});
    }
    const math::Rect hero{hero_x_, kFloorY - kHeroHeight, kHeroWidth, kHeroHeight};
    draw::fill_rect(target, hero, Color{80, 130, 220, 255});
    draw::fill_rect(target, math::Rect{hero.x + 2, hero.y + 2, hero.w - 4, 5}, Color{240, 200, 160, 255});

    const Enemy& e = enemies_.front();
    const EnemyTuning& t = e.tuning();
    const Color white{255, 255, 255, 255}, gold{255, 214, 120, 255}, dim{150, 160, 190, 255};
    ui::draw_text(target, 8, 6, std::format("{}/{}  {}", index_ + 1, count(), t.name), gold);
    ui::draw_text(target, 8, 17, std::format("{}  HP {}/{}  DEF {}  ATK {}", behaviour_name(t), e.health().current, e.health().max, t.defence, t.attack_power), white);
    const BossMove* mv = e.current_move();
    ui::draw_text(target, 8, 28, std::format("{}{}{}", state_name(e.state()), mv ? "  move: " + mv->name : "", e.phase2() ? "  PHASE 2" : ""), dim);
    ui::draw_text(target, 8, 206, "LEFT RIGHT walk   Z next   C prev   X strike   V reset   UP boxes", dim);
}

}  // namespace fax::game
