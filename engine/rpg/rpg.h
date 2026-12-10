#pragma once

#include <array>
#include <cstdint>
#include <map>
#include <string>
#include <string_view>
#include <vector>

#include "combat/combat.h"

// Items, inventory, equipment, levels and shop rules. Logic only; values come from a faxanadu.rpg file.
namespace fax {

// The first four categories are also the equipment slots, in this order.
enum class ItemCategory : std::uint8_t { Weapon, Armor, Shield, Magic, Consumable };
constexpr std::size_t kEquipSlots = 4;

struct ItemDef {
    std::string id;
    std::string name;
    ItemCategory category = ItemCategory::Consumable;
    int price = 0;
    int attack = 0;       // weapon
    int defence = 0;      // armour, shield
    int power = 0;        // magic: spell damage
    int mana_cost = 0;    // magic: mana per cast
    int heal = 0;         // consumable: hit points restored
    int restore = 0;      // consumable: mana restored
    int max_stack = 1;
    int icon = 8;         // cell of the interface icons (content/world/ui/icons.png); 8 is a bag
    int shot = 0;         // magic: row of the spell pictures (content/world/ui/spells.png)
};

// A title a priest bestows once enough experience is gathered. It does not change attack or defence: those
// come from equipment alone. It shortens the walk before the hero breaks into a run, and sets the gold the
// hero starts with and wakes with after falling.
struct Rank {
    std::string name;
    int experience = 0;
    int max_hp = 1;
    int max_mana = 0;
    int gold = 0;
    int run_delay = 72;  // ticks of walking before running
};

struct RpgData {
    std::vector<ItemDef> items;
    std::vector<Rank> ranks;  // ascending experience; the first starts at 0
    std::vector<std::string> shop;
    std::map<std::string, std::vector<std::string>> shops;  // named stocks, for places with several shops
    int sell_percent = 50;
    int start_level = 1;              // ranks are the levels: level 1 is the first
    std::string hero_name = "Hero";
    std::vector<std::string> start_equipment;
    std::vector<std::string> start_items;

    const ItemDef* find(std::string_view id) const;
};

struct ItemStack {
    std::string id;
    int count = 0;
};

// A fixed number of slots; each slot holds one kind of item up to its max_stack.
class Inventory {
public:
    static constexpr std::size_t kSlots = 8;

    bool can_add(const ItemDef& item) const;
    bool add(const ItemDef& item);
    bool remove(std::string_view id);  // removes one
    int count(std::string_view id) const;
    const std::vector<ItemStack>& stacks() const { return stacks_; }

private:
    std::vector<ItemStack> stacks_;
};

struct Stats {
    int max_hp = 1;
    int max_mana = 0;
    int attack = 0;
    int defence = 0;
    int spell_power = 0;  // 0 when no magic is equipped
    int spell_cost = 0;
};

enum class TradeResult : std::uint8_t { Ok, NotEnoughGold, NoRoom, NotOwned };
enum class HealResult : std::uint8_t { Healed, NotEnoughGold, NotNeeded };

// The player's progress: hit points, mana, experience, gold, items and equipment.
class Character {
public:
    Character() = default;
    // Applies the starting gold, equipment and items. Unknown ids are ignored (the loader rejects them).
    explicit Character(const RpgData& data);

    Health hp;
    Health mana;
    int experience = 0;
    int gold = 0;
    Inventory inventory;

    const std::string& equipped(ItemCategory slot) const;  // empty = nothing; slot must not be Consumable
    std::size_t rank_index(const RpgData& data) const;
    // True once there is experience enough for a higher rank than the hero holds.
    bool can_rank_up(const RpgData& data) const;
    // Takes the highest rank the experience allows. Returns false if that is the one already held.
    bool rank_up(const RpgData& data);
    // Waking after a fall: whole again, with the gold of the rank. Items and experience are kept.
    void revive(const RpgData& data);
    Stats stats(const RpgData& data) const;

    // Puts back saved progress in place of the starting kit. Unknown items are skipped; equipment goes to its
    // slot by category, in whatever order it is given; a rank past the end is clamped.
    void restore(const RpgData& data, std::size_t rank, int saved_experience, int saved_gold,
                 const std::array<std::string, kEquipSlots>& worn, const std::vector<ItemStack>& stacks);

    void gain_experience(int amount);
    void restore_all(const RpgData& data);
    // Full hit points and mana for `fee` gold. Nothing is charged if nothing is missing.
    HealResult pay_for_healing(const RpgData& data, int fee);

    // Moves an item from the inventory into its slot; what was there returns to the inventory.
    bool equip(const RpgData& data, std::string_view id);
    // Uses a consumable. Refused (and not consumed) if it would have no effect.
    bool use(const RpgData& data, std::string_view id);

    TradeResult buy(const RpgData& data, std::string_view id);
    // Sells one unequipped item from the inventory for sell_percent of its price.
    TradeResult sell(const RpgData& data, std::string_view id);

private:
    void refresh_maximums(const RpgData& data);

    std::array<std::string, kEquipSlots> equipment_;
    std::size_t rank_ = 0;
};

int sell_price(const RpgData& data, const ItemDef& item);

}  // namespace fax
