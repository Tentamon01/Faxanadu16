#pragma once

#include <array>
#include <string>
#include <vector>

#include "rpg/rpg.h"

// The church's book: what is written down when the hero speaks with the priest, and what is read back to
// continue. Saved as a small JSON file (faxanadu.save). Logic only.
namespace fax {

struct SaveGame {
    std::string map;  // where the hero wakes: the church that wrote it
    int rank = 0;     // index into the ranks
    int experience = 0;
    int gold = 0;
    int hp = 1;
    int mana = 0;
    std::array<std::string, kEquipSlots> equipment;
    std::vector<ItemStack> items;
    std::vector<std::string> flags;  // what the hero has done to the world (see world_state.h)
};

SaveGame capture_save(const Character& hero, const RpgData& data, const std::string& map);

// Puts the saved state into `hero`, whole again. Items and equipment the data does not know are dropped,
// and a rank past the end is clamped, so a save survives edits to the game's data.
void apply_save(const SaveGame& save, const RpgData& data, Character& hero);

bool write_save(const std::string& path, const SaveGame& save, std::string& error);
// False with a reason if the file is missing, unreadable or not a save.
bool read_save(const std::string& path, SaveGame& out, std::string& error);

}  // namespace fax
