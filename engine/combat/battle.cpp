#include "combat/battle.h"

#include <algorithm>

#include "physics/tile_move.h"

namespace fax {

namespace {
constexpr math::Coord kPlayerKnockX = 48;
constexpr math::Coord kPlayerKnockY = -40;
constexpr math::Coord kMeleeKnockX = 32;
constexpr math::Coord kMeleeKnockY = -32;
}  // namespace

math::Rect Battle::hero_body(const PlayerController& player) {
    const math::Rect box = player.box();
    return math::Rect{box.x, box.bottom() - kHeroHeight, box.w, kHeroHeight};
}

math::Rect Battle::sword_box(const PlayerController& player, int reach) {
    const math::Rect box = player.box();
    return math::Rect{player.facing_left() ? box.x - reach : box.right(), box.bottom() - 30, reach, 20};
}

void Battle::enter(const std::string& map_path, const MapAsset& map, const math::Rect* screen) {
    map_path_ = map_path;
    safe_ = map.safe;
    enemies_.clear();
    projectiles_.clear();
    enemy_shots_.clear();
    pickups_.clear();
    events_.clear();
    melee_ = {};
    invuln_ = {};
    hurt_ticks_ = 0;
    cast_ticks_ = -1;
    spawn(map, screen);
}

void Battle::enter_screen(const MapAsset& map, const math::Rect& screen) {
    projectiles_.clear();
    enemy_shots_.clear();
    pickups_.clear();
    spawn(map, &screen);
}

void Battle::spawn(const MapAsset& map, const math::Rect* screen) {
    enemies_.clear();
    has_screen_ = screen != nullptr;
    if (screen) screen_ = *screen;
    for (const EnemySpawn& at : map.enemies) {
        if (screen && !screen->contains(at.x, at.y)) continue;
        if (at.enemy.boss && defeated_bosses_.count(map_path_ + "/" + at.enemy.name)) continue;
        // Never at the edge of a screen, where the hero arrives: it would be struck at once.
        int x = at.x;
        if (screen) {
            const BoxShape& box = at.enemy.box;  // the margin is kept by the collision box, not its origin
            const int lo = screen->x + kScreenEdgeMargin - box.offset_x;
            const int hi = screen->right() - kScreenEdgeMargin - box.offset_x - box.width;
            if (lo <= hi) x = std::clamp(x, lo, hi);
        }
        enemies_.emplace_back(at.enemy, x, at.y);
    }
    swing_hit_.assign(enemies_.size(), false);
}

void Battle::hurt(Character& hero, const RpgData& rpg, PlayerController& player, int damage, math::Coord kx,
                  math::Coord ky) {
    if (invuln_.active() || !hero.hp.alive()) return;
    hero.hp.take(compute_damage(damage, hero.stats(rpg).defence));
    invuln_.start(kPlayerInvulnTicks);
    hurt_ticks_ = kHurtPoseTicks;
    cast_ticks_ = -1;  // a blow breaks the spell off
    player.apply_knockback(kx, ky);
    const math::Rect body = player.box();
    events_.push_back(BattleEvent{BattleEventKind::HeroHurt, body.x + body.w / 2, body.y + body.h / 3});
}

void Battle::reward(std::size_t index, Character& hero) {
    const Enemy& enemy = enemies_[index];
    if (enemy.alive()) return;
    const math::Rect body = enemy.box();
    events_.push_back(BattleEvent{BattleEventKind::EnemyDefeated, body.x + body.w / 2, body.y + body.h / 2,
                                  static_cast<int>(index)});
    hero.gain_experience(enemy.tuning().experience);
    if (enemy.tuning().boss) defeated_bosses_.insert(map_path_ + "/" + enemy.tuning().name);
    const math::Rect b = enemy.box();
    const auto leave = [&](PickupKind kind, int amount, int dx) {
        Pickup pickup;
        pickup.pos.x = math::pixels_to_coord(b.x + b.w / 2 - 4 + dx);
        pickup.pos.y = math::pixels_to_coord(b.bottom() - 8);
        pickup.kind = kind;
        pickup.amount = amount;
        pickups_.push_back(pickup);
    };
    const bool bread = enemy.tuning().bread_chance_pct > 0 && rng_.range(1, 100) <= enemy.tuning().bread_chance_pct;
    if (enemy.tuning().gold > 0) leave(PickupKind::Coin, enemy.tuning().gold, bread ? -6 : 0);
    if (bread) leave(PickupKind::Bread, rng_.range(kBreadMinPct, kBreadMaxPct), enemy.tuning().gold > 0 ? 6 : 0);
}

void Battle::update(const InputState& input, const Tilemap& map, PlayerController& player, Character& hero,
                    const RpgData& rpg, int reach) {
    events_.clear();
    invuln_.tick();
    melee_.tick();
    if (hurt_ticks_ > 0) --hurt_ticks_;
    ++swing_ticks_;

    // sword
    if (!safe_ && input.just_pressed(Action::Attack) && !melee_.in_progress() && !casting()) {
        melee_.start(kMeleeDuration, kMeleeActiveFrom, kMeleeActiveTo);
        swing_hit_.assign(enemies_.size(), false);
        swing_ticks_ = 0;
    }
    sword_rect_.reset();
    if (melee_.active_now()) {
        sword_rect_ = sword_box(player, reach);
        const bool left = player.facing_left();
        Hitbox hit;
        hit.rect = sword_box(player, reach);
        hit.damage = hero.stats(rpg).attack;
        hit.knockback_x = left ? -kMeleeKnockX : kMeleeKnockX;
        hit.knockback_y = kMeleeKnockY;
        for (std::size_t i = 0; i < enemies_.size(); ++i) {
            if (swing_hit_[i] || !enemies_[i].alive()) continue;
            const math::Rect contact = hit.rect.intersection(enemies_[i].body());
            if (enemies_[i].take_hit(hit)) {
                swing_hit_[i] = true;
                events_.push_back(BattleEvent{BattleEventKind::EnemyHit, contact.x + contact.w / 2,
                                              contact.y + contact.h / 2, static_cast<int>(i)});
                reward(i, hero);
            }
        }
    }

    // magic
    if (hero.mana.current < hero.mana.max) {
        if (++mana_regen_ >= kManaRegenTicks) {
            mana_regen_ = 0;
            ++hero.mana.current;
        }
    } else {
        mana_regen_ = 0;
    }
    const Stats stats = hero.stats(rpg);
    if (casting() && ++cast_ticks_ >= kCastDuration) cast_ticks_ = -1;
    if (input.just_pressed(Action::Magic) && !casting() && !melee_.in_progress() && stats.spell_power > 0 &&
        hero.mana.current >= stats.spell_cost) {
        hero.mana.current -= stats.spell_cost;
        cast_ticks_ = 0;
    }
    if (cast_ticks_ == kCastRelease) {
        const math::Rect pb = player.box();
        Projectile p;
        p.shape = BoxShape{0, 0, 8, 6};
        p.pos.x = math::pixels_to_coord(player.facing_left() ? pb.x - 10 : pb.right() + 2);
        p.pos.y = math::pixels_to_coord(pb.bottom() - 25);  // from the outstretched hand
        p.vx = player.facing_left() ? -kMagicSpeed : kMagicSpeed;
        p.damage = stats.spell_power;
        p.ticks_left = kMagicTicks;
        p.alive = true;
        const ItemDef* spell = rpg.find(hero.equipped(ItemCategory::Magic));
        p.shot = spell ? spell->shot : 0;
        projectiles_.push_back(p);
    }

    // enemies
    for (Enemy& e : enemies_) {
        if (!e.alive()) continue;
        e.update(map, player.box());
        if (has_screen_) e.confine(screen_);
        const math::Rect pb = hero_body(player);
        if (e.melee_active()) {
            const Hitbox hit = e.attack_hitbox();
            if (hitbox_overlaps(hit, pb)) hurt(hero, rpg, player, hit.damage, hit.knockback_x, hit.knockback_y);
        } else if (e.tuning().contact_damage > 0 && e.body().intersects(pb)) {
            const math::Rect eb = e.box();
            const bool from_right = (pb.x + pb.w / 2) < (eb.x + eb.w / 2);
            hurt(hero, rpg, player, e.tuning().contact_damage, from_right ? -kPlayerKnockX : kPlayerKnockX,
                 kPlayerKnockY);
        }
    }

    // shots from the enemies: they hurt the hero, and stop at a wall
    int summons = 0;
    const EnemyTuning* minion = nullptr;
    math::Rect summoner{};
    for (Enemy& e : enemies_) {
        while (auto shot = e.take_shot()) enemy_shots_.push_back(*shot);
        const int called = e.take_summons();
        if (called > 0 && e.tuning().minion) {
            int alive = 0;
            for (const Enemy& other : enemies_) {
                if (other.alive() && other.tuning().name == e.tuning().minion->name) ++alive;
            }
            summons = std::min(called, e.tuning().max_minions - alive);
            minion = e.tuning().minion.get();
            summoner = e.box();
        }
    }
    for (int i = 0; i < summons; ++i) {  // they appear on either side of the summoner
        const int side = (i % 2 == 0) ? 1 : -1;
        int x = summoner.x + summoner.w / 2 + side * (summoner.w / 2 + 14 + 14 * (i / 2)) - minion->box.width / 2;
        if (has_screen_) x = std::clamp(x, screen_.x + 8, screen_.right() - 8 - minion->box.width);
        enemies_.emplace_back(*minion, x - minion->box.offset_x, summoner.bottom() - minion->box.height - minion->box.offset_y);
    }
    if (summons > 0) swing_hit_.resize(enemies_.size(), false);
    for (EnemyShot& shot : enemy_shots_) {
        shot.update(map);
        if (!shot.alive) continue;
        const math::Rect hero_box = hero_body(player);
        if (shot.rect().intersects(hero_box)) {
            const bool from_right = (hero_box.x + hero_box.w / 2) < (shot.rect().x + shot.rect().w / 2);
            hurt(hero, rpg, player, shot.damage, from_right ? -kPlayerKnockX : kPlayerKnockX, kPlayerKnockY);
            shot.alive = false;
        }
    }
    std::erase_if(enemy_shots_, [](const EnemyShot& shot) { return !shot.alive; });

    for (Projectile& p : projectiles_) {
        p.update(map);
        const math::Rect r = p.rect();
        const BattleEvent impact{BattleEventKind::SpellImpact, p.vx > 0 ? r.right() : r.x, r.y + r.h / 2, -1, p.shot};
        if (!p.alive) {  // met a wall or ran out
            events_.push_back(impact);
            continue;
        }
        for (std::size_t i = 0; i < enemies_.size(); ++i) {
            if (enemies_[i].take_hit(p.hitbox())) {
                p.alive = false;
                events_.push_back(BattleEvent{BattleEventKind::EnemyHit, impact.x, impact.y, static_cast<int>(i)});
                events_.push_back(impact);
                reward(i, hero);
                break;
            }
        }
    }
    std::erase_if(projectiles_, [](const Projectile& p) { return !p.alive; });

    if (input.just_pressed(Action::Item)) {
        for (const ItemStack& stack : hero.inventory.stacks()) {
            const std::string id = stack.id;
            if (hero.use(rpg, id)) break;  // `stack` is no longer valid after a use
        }
    }

    // coins and bread fall, and are taken on touch: coins add to the gold, bread restores health at once
    const BoxShape shape{0, 0, 8, 8};
    for (Pickup& p : pickups_) {
        ++p.age;
        p.vy = std::min(p.vy + 8, 160);
        if (move_box(map, p.pos, shape, 0, p.vy, false).blocked_y) p.vy = 0;
    }
    std::erase_if(pickups_, [&](const Pickup& p) {
        if (p.age >= kPickupLife) return true;
        if (!box_at(p.pos, shape).intersects(player.box())) return false;
        const math::Rect at = box_at(p.pos, shape);
        BattleEvent event{BattleEventKind::PickupTaken, at.x + at.w / 2, at.y + at.h / 2, -1, 0};
        if (p.kind == PickupKind::Coin) {
            hero.gold += p.amount;
            event.item = "coin";
            event.amount = p.amount;
        } else {
            const int before = hero.hp.current;
            hero.hp.current = std::min(hero.hp.max, hero.hp.current + std::max(1, hero.hp.max * p.amount / 100));
            event.item = "bread";
            event.amount = hero.hp.current - before;
        }
        events_.push_back(std::move(event));
        return true;
    });
}

}  // namespace fax
