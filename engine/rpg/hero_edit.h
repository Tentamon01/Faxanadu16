#pragma once

#include <array>
#include <string>
#include <vector>

#include "gameplay/player_controller.h"
#include "rpg/rpg.h"

// Everything about the hero that the editor changes, and the rules for changing and saving it.
namespace fax {

constexpr int kMaxLevels = 99;
constexpr int kMaxExperience = 999999;

enum class LevelStat { Experience, Hp, Mana, Attack, Defence };

struct HeroSheet {
    std::string name;
    int start_level = 1;
    int gold = 0;
    std::array<std::string, kEquipSlots> equipment;  // by ItemCategory; empty: nothing
    std::vector<std::string> items;                  // carried at the start, one entry each
    std::vector<Rank> levels;
    PlayerTuning movement;
};

HeroSheet hero_sheet(const RpgData& data, const PlayerTuning& movement);

int stat_of(const Rank& level, LevelStat stat);
int stat_minimum(LevelStat stat);
int stat_maximum(LevelStat stat);
// Sets one level's value, kept within its limits. Experience stays 0 at level 1 and rises from level to
// level; later levels are pushed up if need be.
void set_stat(HeroSheet& sheet, std::size_t level, LevelStat stat, int value);

// A new last level, continuing the last step. Returns false at kMaxLevels.
bool add_level(HeroSheet& sheet);
// Takes the last level away. Returns false if only one is left.
bool remove_level(HeroSheet& sheet);
// Evens out a stat between the first and last level. `bend` above 1 makes it rise late, below 1 early.
void shape_curve(HeroSheet& sheet, LevelStat stat, double bend);

// Writes the sheet into an RPG data file and a movement file, leaving the rest of each as it is. Nothing is
// replaced unless both results load.
bool save_hero(const HeroSheet& sheet, const std::string& rpg_path, const std::string& tuning_path,
               std::string& error);

}  // namespace fax
