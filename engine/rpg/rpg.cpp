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
        rank_ = static_cast<std::size_t>(data.start_level - 1);
        experience = data.ranks[rank_].experience;
    }
    if (!data.ranks.empty()) gold = data.ranks[rank_index(data)].gold;
    restore_all(data);
}

const std::string& Character::equipped(ItemCategory slot) const {
    return equipment_[static_cast<std::size_t>(slot)];
}

std::size_t Character::rank_index(const RpgData& data) const {
    return data.ranks.empty() ? 0 : std::min(rank_, data.ranks.size() - 1);
}

bool Character::can_rank_up(const RpgData& data) const {
    const std::size_t next = rank_index(data) + 1;
    return next < data.ranks.size() && experience >= data.ranks[next].experience;
}

bool Character::rank_up(const RpgData& data) {
    if (!can_rank_up(data)) return false;
    const int old_hp = hp.max;
    const int old_mana = mana.max;
    while (can_rank_up(data)) rank_ = rank_index(data) + 1;
    refresh_maximums(data);
    hp.current = std::min(hp.max, hp.current + std::max(0, hp.max - old_hp));
    mana.current = std::min(mana.max, mana.current + std::max(0, mana.max - old_mana));
    return true;
}

void Character::restore(const RpgData& data, std::size_t rank, int saved_experience, int saved_gold,
                        const std::array<std::string, kEquipSlots>& worn, const std::vector<ItemStack>& stacks) {
    rank_ = data.ranks.empty() ? 0 : std::min(rank, data.ranks.size() - 1);
    experience = saved_experience;
    gold = saved_gold;
    equipment_ = {};
    for (const std::string& id : worn) {
        const ItemDef* item = data.find(id);
        if (item && item->category != ItemCategory::Consumable) {
            equipment_[static_cast<std::size_t>(item->category)] = id;
        }
    }
    inventory = Inventory{};
    for (const ItemStack& stack : stacks) {
        const ItemDef* item = data.find(stack.id);
        if (!item) continue;
        for (int i = 0; i < stack.count; ++i) {
            if (!inventory.add(*item)) break;
        }
    }
    refresh_maximums(data);
}

void Character::revive(const RpgData& data) {
    if (!data.ranks.empty()) gold = data.ranks[rank_index(data)].gold;
    restore_all(data);
}

Stats Character::stats(const RpgData& data) const {
    Stats out;
    if (!data.ranks.empty()) {
        const Rank& rank = data.ranks[rank_index(data)];
        out.max_hp = rank.max_hp;
        out.max_mana = rank.max_mana;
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

void Character::gain_experience(int amount) { experience += std::max(0, amount); }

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
