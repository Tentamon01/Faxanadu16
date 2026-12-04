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

void Battle::enter(const std::string& map_path, const MapAsset& map) {
    map_path_ = map_path;
    enemies_.clear();
    projectiles_.clear();
    pickups_.clear();
    melee_ = {};
    invuln_ = {};
    hurt_ticks_ = 0;
    for (const EnemySpawn& spawn : map.enemies) {
        if (spawn.enemy.boss && defeated_bosses_.count(map_path + "/" + spawn.enemy.name)) continue;
        enemies_.emplace_back(spawn.enemy, spawn.x, spawn.y);
    }
    swing_hit_.assign(enemies_.size(), false);
}

void Battle::hurt(Character& hero, const RpgData& rpg, PlayerController& player, int damage, math::Coord kx,
                  math::Coord ky) {
    if (invuln_.active() || !hero.hp.alive()) return;
    hero.hp.take(compute_damage(damage, hero.stats(rpg).defence));
    invuln_.start(kPlayerInvulnTicks);
    hurt_ticks_ = kHurtPoseTicks;
    player.apply_knockback(kx, ky);
}

void Battle::reward(const Enemy& enemy, Character& hero, const RpgData& rpg) {
    if (enemy.alive()) return;
    hero.gain_experience(rpg, enemy.tuning().experience);
    hero.gold += enemy.tuning().gold;
    if (enemy.tuning().boss) defeated_bosses_.insert(map_path_ + "/" + enemy.tuning().name);
    if (!enemy.tuning().drop.empty() && rng_.range(1, 100) <= enemy.tuning().drop_chance_pct) {
        const math::Rect b = enemy.box();
        Pickup pickup;
        pickup.pos.x = math::pixels_to_coord(b.x + b.w / 2 - 4);
        pickup.pos.y = math::pixels_to_coord(b.bottom() - 8);
        pickup.item = enemy.tuning().drop;
        pickups_.push_back(std::move(pickup));
    }
}

void Battle::update(const InputState& input, const Tilemap& map, PlayerController& player, Character& hero,
                    const RpgData& rpg, int reach) {
    invuln_.tick();
    melee_.tick();
    if (hurt_ticks_ > 0) --hurt_ticks_;
    ++swing_ticks_;

    // sword
    if (input.just_pressed(Action::Attack) && !melee_.in_progress()) {
        melee_.start(kMeleeDuration, kMeleeActiveFrom, kMeleeActiveTo);
        swing_hit_.assign(enemies_.size(), false);
        swing_ticks_ = 0;
    }
    if (melee_.active_now()) {
        const math::Rect pb = player.box();
        const bool left = player.facing_left();
        Hitbox hit;
        hit.rect = math::Rect{left ? pb.x - reach : pb.right(), pb.bottom() - 20, reach, 12};
        hit.damage = hero.stats(rpg).attack;
        hit.knockback_x = left ? -kMeleeKnockX : kMeleeKnockX;
        hit.knockback_y = kMeleeKnockY;
        for (std::size_t i = 0; i < enemies_.size(); ++i) {
            if (swing_hit_[i] || !enemies_[i].alive()) continue;
            if (enemies_[i].take_hit(hit)) {
                swing_hit_[i] = true;
                reward(enemies_[i], hero, rpg);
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
    if (input.just_pressed(Action::Magic) && stats.spell_power > 0 && hero.mana.current >= stats.spell_cost) {
        hero.mana.current -= stats.spell_cost;
        const math::Rect pb = player.box();
        Projectile p;
        p.shape = BoxShape{0, 0, 8, 6};
        p.pos.x = math::pixels_to_coord(pb.x + pb.w / 2 - 4);
        p.pos.y = math::pixels_to_coord(pb.y + pb.h / 3);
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
        const math::Rect pb = player.box();
        e.update(map, pb);
        if (e.attack_active()) {
            const Hitbox hit = e.attack_hitbox();
            if (hitbox_overlaps(hit, pb)) hurt(hero, rpg, player, hit.damage, hit.knockback_x, hit.knockback_y);
        } else if (e.tuning().contact_damage > 0 && e.box().intersects(pb)) {
            const math::Rect eb = e.box();
            const bool from_right = (pb.x + pb.w / 2) < (eb.x + eb.w / 2);
            hurt(hero, rpg, player, e.tuning().contact_damage, from_right ? -kPlayerKnockX : kPlayerKnockX,
                 kPlayerKnockY);
        }
    }

    for (Projectile& p : projectiles_) {
        p.update(map);
        if (!p.alive) continue;
        for (Enemy& e : enemies_) {
            if (e.take_hit(p.hitbox())) {
                p.alive = false;
                reward(e, hero, rpg);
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

    // drops fall and are collected on touch, if there is room
    const BoxShape shape{0, 0, 8, 8};
    for (Pickup& p : pickups_) {
        p.vy = std::min(p.vy + 8, 160);
        if (move_box(map, p.pos, shape, 0, p.vy, false).blocked_y) p.vy = 0;
    }
    std::erase_if(pickups_, [&](const Pickup& p) {
        if (!box_at(p.pos, shape).intersects(player.box())) return false;
        const ItemDef* item = rpg.find(p.item);
        return item && hero.inventory.add(*item);
    });
}

}  // namespace fax
