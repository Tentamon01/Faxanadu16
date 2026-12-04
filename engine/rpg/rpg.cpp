#include "rpg/rpg.h"

#include <algorithm>

namespace fax {

const ItemDef* RpgData::find(std::string_view id) const {
    for (const ItemDef& item : items) {
        if (item.id == id) return &item;
    }
    return nullptr;
}

bool Inventory::can_add(const ItemDef& item) const {
    for (const ItemStack& stack : stacks_) {
        if (stack.id == item.id && stack.count < item.max_stack) return true;
    }
    return stacks_.size() < kSlots;
}

bool Inventory::add(const ItemDef& item) {
    for (ItemStack& stack : stacks_) {
        if (stack.id == item.id && stack.count < item.max_stack) {
            ++stack.count;
            return true;
        }
    }
    if (stacks_.size() >= kSlots) return false;
    stacks_.push_back(ItemStack{item.id, 1});
    return true;
}

bool Inventory::remove(std::string_view id) {
    // Take from the last stack of this item, so earlier stacks stay full.
    for (std::size_t i = stacks_.size(); i-- > 0;) {
        if (stacks_[i].id != id) continue;
        if (--stacks_[i].count <= 0) stacks_.erase(stacks_.begin() + static_cast<std::ptrdiff_t>(i));
        return true;
    }
    return false;
}

int Inventory::count(std::string_view id) const {
    int total = 0;
    for (const ItemStack& stack : stacks_) {
        if (stack.id == id) total += stack.count;
    }
    return total;
}

Character::Character(const RpgData& data) {
    gold = data.start_gold;
    for (const std::string& id : data.start_equipment) {
        const ItemDef* item = data.find(id);
        if (item && item->category != ItemCategory::Consumable) {
            equipment_[static_cast<std::size_t>(item->category)] = id;
        }
    }
    for (const std::string& id : data.start_items) {
        if (const ItemDef* item = data.find(id)) inventory.add(*item);
    }
    if (data.start_level > 1 && static_cast<std::size_t>(data.start_level) <= data.ranks.size()) {
        experience = data.ranks[static_cast<std::size_t>(data.start_level - 1)].experience;
    }
    restore_all(data);
}

const std::string& Character::equipped(ItemCategory slot) const {
    return equipment_[static_cast<std::size_t>(slot)];
}

std::size_t Character::rank_index(const RpgData& data) const {
    std::size_t index = 0;
    for (std::size_t i = 0; i < data.ranks.size(); ++i) {
        if (experience >= data.ranks[i].experience) index = i;
    }
    return index;
}

Stats Character::stats(const RpgData& data) const {
    Stats out;
    if (!data.ranks.empty()) {
        const Rank& rank = data.ranks[rank_index(data)];
        out.max_hp = rank.max_hp;
        out.max_mana = rank.max_mana;
        out.attack = rank.attack;
        out.defence = rank.defence;
    }
    for (const std::string& id : equipment_) {
        const ItemDef* item = data.find(id);
        if (!item) continue;
        out.attack += item->attack;
        out.defence += item->defence;
        if (item->category == ItemCategory::Magic) {
            out.spell_power = item->power;
            out.spell_cost = item->mana_cost;
        }
    }
    return out;
}

void Character::refresh_maximums(const RpgData& data) {
    const Stats now = stats(data);
    hp.max = now.max_hp;
    mana.max = now.max_mana;
    hp.current = std::min(hp.current, hp.max);
    mana.current = std::min(mana.current, mana.max);
}

void Character::restore_all(const RpgData& data) {
    refresh_maximums(data);
    hp.reset();
    mana.reset();
}

HealResult Character::pay_for_healing(const RpgData& data, int fee) {
    if (hp.current >= hp.max && mana.current >= mana.max) return HealResult::NotNeeded;
    if (gold < fee) return HealResult::NotEnoughGold;
    gold -= fee;
    restore_all(data);
    return HealResult::Healed;
}

bool Character::gain_experience(const RpgData& data, int amount) {
    const std::size_t before = rank_index(data);
    experience += std::max(0, amount);
    if (rank_index(data) == before) return false;
    const int old_hp = hp.max;
    const int old_mana = mana.max;
    refresh_maximums(data);
    hp.current = std::min(hp.max, hp.current + std::max(0, hp.max - old_hp));
    mana.current = std::min(mana.max, mana.current + std::max(0, mana.max - old_mana));
    return true;
}

bool Character::equip(const RpgData& data, std::string_view id) {
    const ItemDef* item = data.find(id);
    if (!item || item->category == ItemCategory::Consumable || inventory.count(id) == 0) return false;
    std::string& slot = equipment_[static_cast<std::size_t>(item->category)];
    const std::string previous = slot;
    const std::string chosen = item->id;  // copied: `id` may refer into the inventory
    inventory.remove(chosen);             // frees room for the item coming out of the slot
    slot = chosen;
    if (const ItemDef* old = data.find(previous)) inventory.add(*old);
    refresh_maximums(data);
    return true;
}

bool Character::use(const RpgData& data, std::string_view id) {
    const ItemDef* item = data.find(id);
    if (!item || item->category != ItemCategory::Consumable || inventory.count(id) == 0) return false;
    const bool heals = item->heal > 0 && hp.current < hp.max;
    const bool restores = item->restore > 0 && mana.current < mana.max;
    if (!heals && !restores) return false;
    hp.current = std::min(hp.max, hp.current + item->heal);
    mana.current = std::min(mana.max, mana.current + item->restore);
    inventory.remove(item->id);
    return true;
}

TradeResult Character::buy(const RpgData& data, std::string_view id) {
    const ItemDef* item = data.find(id);
    if (!item) return TradeResult::NotOwned;
    if (gold < item->price) return TradeResult::NotEnoughGold;
    if (!inventory.add(*item)) return TradeResult::NoRoom;
    gold -= item->price;
    return TradeResult::Ok;
}

int sell_price(const RpgData& data, const ItemDef& item) {
    return item.price * data.sell_percent / 100;
}

TradeResult Character::sell(const RpgData& data, std::string_view id) {
    const ItemDef* item = data.find(id);
    if (!item || !inventory.remove(item->id)) return TradeResult::NotOwned;
    gold += sell_price(data, *item);
    return TradeResult::Ok;
}

}  // namespace fax
