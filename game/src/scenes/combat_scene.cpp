#include "scenes/combat_scene.h"

#include <algorithm>
#include <format>
#include <stdexcept>

#include "debug/debug_text.h"
#include "gfx/draw.h"
#include "gfx/ui.h"
#include "resources/image_io.h"
#include "gfx/image.h"
#include "scenes/menu_scenes.h"
#include "scenes/platformer_scene.h"
#include "world/background.h"

namespace fax::game {

namespace {

constexpr const char* kEncounterPath = "content/test/encounters/combat_test.json";
constexpr const char* kHeroPath = "content/test/player/hero_look.json";
constexpr const char* kRpgPath = "content/test/rpg/rpg.json";
constexpr math::Rect kShopDoor{96, 160, 20, 32};  // on the floor near the start
constexpr const char* kShopPath = "content/test/assets/shop.png";
constexpr const char* kCampfirePath = "content/test/assets/campfire.png";
constexpr int kCampfireFrame = 24;      // width of one frame
constexpr int kCampfireX = 200;         // world pixels, centre
constexpr int kCampfireFloor = 192;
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

// Draws part of an image, skipping transparent pixels.
void draw_cutout(Image& target, const Image& image, const math::Rect& source, int x, int y) {
    for (int row = 0; row < source.h; ++row) {
        for (int col = 0; col < source.w; ++col) {
            const Color c = image.get(source.x + col, source.y + row);
            const int tx = x + col;
            const int ty = y + row;
            if (c.a != 0 && tx >= 0 && tx < target.width() && ty >= 0 && ty < target.height()) target.set(tx, ty, c);
        }
    }
}

// Warms the pixels around a light, in three flat rings so it stays pixel art.
void warm_glow(Image& target, int cx, int cy, int radius) {
    for (int y = std::max(0, cy - radius); y < std::min(target.height(), cy + radius); ++y) {
        for (int x = std::max(0, cx - radius); x < std::min(target.width(), cx + radius); ++x) {
            const int dx = x - cx;
            const int dy = (y - cy) * 3 / 2;  // flattened: the light pools along the ground
            const int d = dx * dx + dy * dy;
            if (d >= radius * radius) continue;
            const int step = d < radius * radius / 6 ? 3 : (d < radius * radius / 2 ? 2 : 1);
            Color c = target.get(x, y);
            c.r = static_cast<unsigned char>(std::min(255, c.r + step * 18));
            c.g = static_cast<unsigned char>(std::min(255, c.g + step * 7));
            target.set(x, y, c);
        }
    }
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
    if (!load_hero_look(kHeroPath, look_, error)) throw std::runtime_error(error);
    if (!load_png(kShopPath, shop_, error)) throw std::runtime_error(error);
    if (!load_png(kCampfirePath, campfire_, error)) throw std::runtime_error(error);
    for (const char* required : {"attack", "hurt"}) {
        if (!look_.base.animations.find(required)) {
            throw std::runtime_error(std::format("{}: animations must include \"{}\"", kHeroPath, required));
        }
    }

    const struct {
        PlayerState state;
        const char* clip;
    } mapping[] = {
        {PlayerState::Idle, "idle"}, {PlayerState::Run, "run"},   {PlayerState::Jump, "rise"},
        {PlayerState::Fall, "fall"}, {PlayerState::Land, "land"}, {PlayerState::Climb, "climb"},
    };
    for (const auto& entry : mapping) {
        const AnimationClip* clip = look_.base.animations.find(entry.clip);
        if (!clip) {
            throw std::runtime_error(std::format("{}: animations must include \"{}\"", kHeroPath, entry.clip));
        }
        clips_[static_cast<std::size_t>(entry.state)] = clip;
    }

    spawn_x_ = map_.spawn_x;
    spawn_y_ = map_.spawn_y;
    for (const EncounterSpawn& spawn : encounter_.spawns) {
        enemies_.emplace_back(spawn.enemy, spawn.x, spawn.y);
        SpriteSheetAsset sheet;
        const std::string& path = spawn.enemy.sprite;
        if (!path.empty()) {
            if (!load_spritesheet_asset(path, sheet, error)) throw std::runtime_error(error);
            if (!sheet.animations.find("move") || !sheet.animations.find("attack")) {
                throw std::runtime_error(std::format("{}: animations must include \"move\" and \"attack\"", path));
            }
        }
        enemy_sheets_.push_back(std::move(sheet));
    }
    swing_hit_.assign(enemies_.size(), false);

    if (!load_rpg_data(kRpgPath, rpg_, error)) throw std::runtime_error(error);
    if (!load_ui_art("content/world/ui", art_, error)) throw std::runtime_error(error);
    for (const EncounterSpawn& spawn : encounter_.spawns) {
        if (!spawn.enemy.drop.empty() && !rpg_.find(spawn.enemy.drop)) {
            throw std::runtime_error(std::format("{}: enemy {} drops unknown item {}", kEncounterPath,
                                                 spawn.enemy.name, spawn.enemy.drop));
        }
    }
    character_ = Character(rpg_);
    refresh_hero_art();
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
        character_.hp.take(1);
        player_invuln_.start(kPlayerInvulnTicks);
    }
    if (!character_.hp.alive()) character_.restore_all(rpg_);
    player_.place(spawn_x_, spawn_y_);
    projectiles_.clear();
    ++respawns_;
}

void CombatScene::hurt_player(int damage, math::Coord knock_x, math::Coord knock_y) {
    if (player_invuln_.active() || !character_.hp.alive()) return;
    character_.hp.take(compute_damage(damage, character_.stats(rpg_).defence));
    if (!character_.hp.alive()) {
        respawn(false);
        return;
    }
    player_invuln_.start(kPlayerInvulnTicks);
    hurt_ticks_ = kHurtPoseTicks;
    hurt_anim_ = {};
    hurt_anim_.play(look_.base.animations.find("hurt"));
    player_.apply_knockback(knock_x, knock_y);
}

// The swing in front of the hero, from the shoulder down to the thrust. Longer weapons reach further.
math::Rect CombatScene::melee_rect() const {
    const math::Rect pb = player_.box();
    const int reach = look_.weapon(character_.equipped(ItemCategory::Weapon)).reach;
    return math::Rect{player_.facing_left() ? pb.x - reach : pb.right(), pb.bottom() - 20, reach, 12};
}

// Rebuilds the hero's sheet when the equipped weapon or armor has changed.
void CombatScene::refresh_hero_art() {
    const std::string& weapon = character_.equipped(ItemCategory::Weapon);
    const std::string& armor = character_.equipped(ItemCategory::Armor);
    const std::string worn = weapon + "|" + armor;
    if (worn == worn_) return;
    std::string error;
    if (!compose_hero_sheet(look_, weapon, armor, hero_sheet_, error)) throw std::runtime_error(error);
    worn_ = worn;
}

void CombatScene::reward_if_defeated(const Enemy& enemy) {
    if (enemy.alive()) return;
    character_.gain_experience(rpg_, enemy.tuning().experience);
    character_.gold += enemy.tuning().gold;
    if (!enemy.tuning().drop.empty() && rng_.range(1, 100) <= enemy.tuning().drop_chance_pct) {
        const math::Rect b = enemy.box();
        Pickup pickup;
        pickup.pos.x = math::pixels_to_coord(b.x + b.w / 2 - 4);
        pickup.pos.y = math::pixels_to_coord(b.bottom() - 8);
        pickup.item = enemy.tuning().drop;
        pickups_.push_back(std::move(pickup));
    }
}

// Dropped items fall to the floor and are collected on touch, if there is room.
void CombatScene::update_pickups() {
    const BoxShape shape{0, 0, 8, 8};
    for (Pickup& p : pickups_) {
        p.vy = std::min(p.vy + 8, 160);
        if (move_box(map_.tilemap, p.pos, shape, 0, p.vy, false).blocked_y) p.vy = 0;
    }
    std::erase_if(pickups_, [&](const Pickup& p) {
        if (!box_at(p.pos, shape).intersects(player_.box())) return false;
        const ItemDef* item = rpg_.find(p.item);
        return item && character_.inventory.add(*item);
    });
}

bool CombatScene::at_shop() const {
    return player_.on_ground() && player_.box().intersects(kShopDoor);
}

void CombatScene::use_first_consumable() {
    for (const ItemStack& stack : character_.inventory.stacks()) {
        const std::string id = stack.id;
        if (character_.use(rpg_, id)) return;  // `stack` is no longer valid after a use
    }
}

void CombatScene::resolve_melee(const InputState& input) {
    if (input.just_pressed(Action::Attack) && !melee_.in_progress()) {
        melee_.start(kMeleeDuration, kMeleeActiveFrom, kMeleeActiveTo);
        swing_hit_.assign(enemies_.size(), false);
        attack_anim_ = {};
        attack_anim_.play(look_.base.animations.find("attack"));
    }
    if (!melee_.active_now()) return;

    const bool left = player_.facing_left();
    Hitbox hit;
    hit.rect = melee_rect();
    hit.damage = character_.stats(rpg_).attack;
    hit.knockback_x = left ? -kMeleeKnockX : kMeleeKnockX;
    hit.knockback_y = kMeleeKnockY;

    for (std::size_t i = 0; i < enemies_.size(); ++i) {
        if (swing_hit_[i] || !enemies_[i].alive()) continue;
        if (enemies_[i].take_hit(hit)) {
            swing_hit_[i] = true;
            reward_if_defeated(enemies_[i]);
        }
    }
}

void CombatScene::resolve_magic(const InputState& input) {
    Health& mana = character_.mana;
    if (mana.current < mana.max) {
        if (++mana_regen_ >= kManaRegenTicks) {
            mana_regen_ = 0;
            ++mana.current;
        }
    } else {
        mana_regen_ = 0;
    }
    const Stats stats = character_.stats(rpg_);
    if (!input.just_pressed(Action::Magic) || stats.spell_power <= 0 || mana.current < stats.spell_cost) return;

    mana.current -= stats.spell_cost;
    const math::Rect pb = player_.box();
    Projectile p;
    p.shape = BoxShape{0, 0, 8, 6};
    p.pos.x = math::pixels_to_coord(pb.x + pb.w / 2 - 4);
    p.pos.y = math::pixels_to_coord(pb.y + pb.h / 3);
    p.vx = player_.facing_left() ? -kMagicSpeed : kMagicSpeed;
    p.damage = stats.spell_power;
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
                reward_if_defeated(e);
                break;
            }
        }
    }
    std::erase_if(projectiles_, [](const Projectile& p) { return !p.alive; });
}

void CombatScene::update(const InputState& input, SceneCommands& commands) {
    ++ticks_;

    if (input.just_pressed(Action::Start)) {
        commands.push(std::make_unique<StatusScene>(*this, rpg_, character_, art_, hero_sheet_,
                                                     look_.anchor_x));
        return;
    }
    if (input.just_pressed(Action::Up) && at_shop()) {
        commands.push(std::make_unique<ShopScene>(*this, rpg_, character_, art_, nullptr, rpg_.shop));
        return;
    }
    if (input.just_pressed(Action::Select)) {
        commands.replace(std::make_unique<PlatformerScene>(view_width_, view_height_, debug_on_));
        return;
    }
    if (input.just_pressed(Action::Debug)) debug_on_ = !debug_on_;

    refresh_hero_art();
    player_invuln_.tick();
    if (hurt_ticks_ > 0) --hurt_ticks_;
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
    if (input.just_pressed(Action::Item)) use_first_consumable();
    update_pickups();

    anim_.play(clip_for(player_.state()));
    anim_.update();
    attack_anim_.update();
    hurt_anim_.update();

    const math::Rect current = player_.box();
    camera_.follow(current.x + current.w / 2, current.y + current.h / 2);
}

void CombatScene::draw_enemy(Image& target, std::size_t index) const {
    const Enemy& e = enemies_[index];
    const SpriteSheetAsset& art = enemy_sheets_[index];
    const math::Rect b = e.box();
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();
    int top = b.y;

    // Blinks while invulnerable after a hit.
    const bool blink = e.invulnerable() && (ticks_ / 3) % 2 == 0;

    if (e.tuning().sprite.empty()) {
        if (!blink) draw::fill_rect(target, math::Rect{b.x - cam_x, b.y - cam_y, b.w, b.h}, Color{200, 80, 200, 255});
    } else {
        // The attack pose also shows during windup, flickering as a warning.
        const bool warning = e.state() == EnemyState::Windup && (ticks_ / 4) % 2 == 0;
        const AnimationClip* clip = art.animations.find((e.attack_active() || warning) ? "attack" : "move");
        const auto step = static_cast<std::size_t>(ticks_ / clip->frames.front().ticks);
        const int cell = clip->frames[step % clip->frames.size()].cell;

        // Centred on the collision box, bottom edges aligned.
        const math::Rect size = art.sheet.cell_rect(cell);
        const int x = b.x + b.w / 2 - size.w / 2;
        top = b.bottom() - size.h;
        if (!blink) art.sheet.draw_cell(target, cell, x - cam_x, top - cam_y, e.facing_left());
    }

    // Health bar, only once the enemy has been hurt.
    if (e.health().current < e.health().max) {
        const int bar_w = std::max(1, b.w * e.health().current / e.health().max);
        draw::fill_rect(target, math::Rect{b.x - cam_x, top - 3 - cam_y, bar_w, 2}, Color{255, 230, 90, 255});
    }
}

// Status bar: M magic, P hit points, E experience, G gold, and the first potion in the item slot.
void CombatScene::draw_hud(Image& target) const {
    const Color white{240, 240, 240, 255};
    const Color gold{255, 214, 110, 255};
    ui::gradient(target, math::Rect{0, 0, target.width(), 25}, Color{44, 40, 76, 255}, Color{14, 12, 30, 255});
    draw::fill_rect(target, math::Rect{0, 25, target.width(), 1}, Color{196, 176, 128, 255});

    ui::draw_text(target, 8, 4, "M", gold);
    ui::bar(target, math::Rect{18, 3, 104, 9}, character_.mana.current, std::max(1, character_.mana.max),
            Color{48, 150, 200, 255});
    ui::draw_text(target, 8, 15, "P", gold);
    ui::bar(target, math::Rect{18, 14, 104, 9}, character_.hp.current, character_.hp.max,
            Color{200, 48, 80, 255});

    ui::draw_text(target, 136, 4, "EXP", gold);
    ui::draw_text(target, 166, 4, std::format("{:05}", character_.experience), white);
    ui::draw_text(target, 136, 15, "GOLD", gold);
    ui::draw_text(target, 166, 15, std::format("{:05}", character_.gold), white);

    ui::window(target, math::Rect{214, 2, 92, 21});
    for (const ItemStack& stack : character_.inventory.stacks()) {
        const ItemDef* item = rpg_.find(stack.id);
        if (!item || item->category != ItemCategory::Consumable) continue;
        ui::draw_text(target, 220, 9, item->heal > 0 ? "HEAL" : "MANA", white);
        ui::draw_text(target, 280, 9, std::format("X{}", stack.count), gold);
        break;
    }
}

void CombatScene::render(Image& target, const FrameInfo& info) {
    refresh_hero_art();  // a menu on top may have just changed what is worn
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();

    for (const BackgroundLayer& layer : map_.backgrounds) {
        draw_background(target, layer, cam_x);
    }
    // The shop building: its door is centred on the interaction area and it stands on the floor.
    const int shop_x = kShopDoor.x + kShopDoor.w / 2 - shop_.width() / 2 - cam_x;
    const int shop_y = kShopDoor.bottom() - shop_.height() - cam_y;
    draw_cutout(target, shop_, math::Rect{0, 0, shop_.width(), shop_.height()}, shop_x, shop_y);
    map_.tilemap.draw(target, map_.tileset, cam_x, cam_y, ticks_);

    // Campfire: its light flickers between two sizes.
    const int fire_x = kCampfireX - cam_x;
    const int fire_y = kCampfireFloor - cam_y;
    warm_glow(target, fire_x, fire_y - 6, (ticks_ / 9) % 2 == 0 ? 46 : 43);
    const int frame = static_cast<int>((ticks_ / 7) % (campfire_.width() / kCampfireFrame));
    draw_cutout(target, campfire_, math::Rect{frame * kCampfireFrame, 0, kCampfireFrame, campfire_.height()},
                fire_x - kCampfireFrame / 2, fire_y - campfire_.height());

    // Potions: a round flask with a cork and a glint.
    for (const Pickup& p : pickups_) {
        const int x = math::coord_to_pixels(p.pos.x) - cam_x;
        const int y = math::coord_to_pixels(p.pos.y) - cam_y;
        draw::fill_rect(target, math::Rect{x + 3, y, 2, 2}, Color{180, 128, 72, 255});
        draw::fill_rect(target, math::Rect{x + 2, y + 2, 4, 1}, Color{200, 220, 230, 255});
        draw::fill_rect(target, math::Rect{x + 1, y + 3, 6, 5}, Color{190, 36, 76, 255});
        draw::fill_rect(target, math::Rect{x, y + 4, 8, 3}, Color{190, 36, 76, 255});
        draw::fill_rect(target, math::Rect{x + 2, y + 4, 1, 2}, Color{255, 190, 200, 255});
    }

    for (std::size_t i = 0; i < enemies_.size(); ++i) {
        if (enemies_[i].alive()) draw_enemy(target, i);
    }

    for (const Projectile& p : projectiles_) {
        const math::Rect r = p.rect();
        // Magic bolt: a soft blue halo around a bright core.
        const int x = r.x - cam_x;
        const int y = r.y - cam_y;
        draw::fill_rect(target, math::Rect{x - 1, y, r.w + 2, r.h}, Color{48, 90, 200, 255});
        draw::fill_rect(target, math::Rect{x, y - 1, r.w, r.h + 2}, Color{48, 90, 200, 255});
        draw::fill_rect(target, math::Rect{x, y, r.w, r.h}, Color{90, 200, 255, 255});
        draw::fill_rect(target, math::Rect{x + 1, y + 1, r.w - 2, r.h - 2}, Color{236, 252, 255, 255});
    }

    // Hero: blinks while invulnerable, after the damage pose.
    const bool blink = player_invuln_.active() && (ticks_ / 3) % 2 == 0;
    if (!blink || hurt_ticks_ > 0) {
        const math::Rect box = player_.box();
        const bool left = player_.facing_left();
        const int anchor = left ? hero_sheet_.cell_width() - look_.anchor_x : look_.anchor_x;
        int cell = anim_.cell();
        if (hurt_ticks_ > 0) {
            cell = hurt_anim_.cell();
        } else if (melee_.in_progress()) {
            cell = attack_anim_.cell();
        }
        hero_sheet_.draw_cell(target, cell, box.x + box.w / 2 - anchor - cam_x,
                              box.bottom() - look_.anchor_y - cam_y, left);
    }

    draw_hud(target);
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
        std::format("HP {}/{} MANA {}/{}", character_.hp.current, character_.hp.max, character_.mana.current,
                    character_.mana.max),
        std::format("STATE {} GROUND {}", state_name, player_.on_ground() ? 1 : 0),
        std::format("ENEMIES {}/{}", enemies_alive(), enemies_.size()),
        boss_line,
        std::format("RESPAWN {}", respawns_),
        std::format("TICK {}", ticks_),
    };
    const Color shadow{0, 0, 0, 255};
    const Color text{255, 230, 90, 255};
    int line_y = 30;  // below the status bar
    for (const std::string& line : lines) {
        debug::draw_text(target, 5, line_y + 1, line, shadow);
        debug::draw_text(target, 4, line_y, line, text);
        line_y += 7;
    }
}

}  // namespace fax::game
