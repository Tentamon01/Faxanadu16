#include "rpg/hero_edit.h"

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>

#include <nlohmann/json.hpp>

#include "resources/content_loader.h"

namespace fax {

namespace {

using Json = nlohmann::ordered_json;
namespace fs = std::filesystem;

int& field(Rank& level, LevelStat stat) {
    switch (stat) {
        case LevelStat::Experience: return level.experience;
        case LevelStat::Hp: return level.max_hp;
        case LevelStat::Mana: return level.max_mana;
        case LevelStat::Gold: return level.gold;
        case LevelStat::RunDelay: break;
    }
    return level.run_delay;
}

// Experience must start at 0 and rise, and still leave room for the levels above.
void order_experience(std::vector<Rank>& levels) {
    const int count = static_cast<int>(levels.size());
    for (int i = 0; i < count; ++i) {
        int& value = levels[static_cast<std::size_t>(i)].experience;
        const int low = i == 0 ? 0 : levels[static_cast<std::size_t>(i - 1)].experience + 1;
        const int high = i == 0 ? 0 : kMaxExperience - (count - 1 - i);
        value = std::clamp(value, low, high);
    }
}

bool read_json(const std::string& path, Json& out, std::string& error) {
    std::ifstream file{fs::path(path), std::ios::binary};
    if (!file) {
        error = path + ": cannot open file";
        return false;
    }
    out = Json::parse(file, nullptr, false);
    if (out.is_discarded() || !out.is_object()) {
        error = path + ": invalid JSON";
        return false;
    }
    return true;
}

bool write_json(const std::string& path, const Json& doc, std::string& error) {
    std::ofstream file{fs::path(path), std::ios::binary};
    file << doc.dump(2) << '\n';
    file.close();
    if (!file) {
        error = path + ": cannot write";
        return false;
    }
    return true;
}

}  // namespace

HeroSheet hero_sheet(const RpgData& data, const PlayerTuning& movement) {
    HeroSheet sheet;
    sheet.name = data.hero_name;
    sheet.start_level = data.start_level;
    for (const std::string& id : data.start_equipment) {
        const ItemDef* item = data.find(id);
        if (item && item->category != ItemCategory::Consumable) {
            sheet.equipment[static_cast<std::size_t>(item->category)] = id;
        }
    }
    sheet.items = data.start_items;
    sheet.levels = data.ranks;
    sheet.movement = movement;
    return sheet;
}

int stat_of(const Rank& level, LevelStat stat) {
    Rank copy = level;
    return field(copy, stat);
}

int stat_minimum(LevelStat stat) { return stat == LevelStat::Hp ? 1 : 0; }

int stat_maximum(LevelStat stat) {
    if (stat == LevelStat::Experience) return kMaxExperience;
    if (stat == LevelStat::Gold) return 9999999;
    return stat == LevelStat::RunDelay ? 600 : 999;
}

void set_stat(HeroSheet& sheet, std::size_t level, LevelStat stat, int value) {
    if (level >= sheet.levels.size()) return;
    field(sheet.levels[level], stat) = std::clamp(value, stat_minimum(stat), stat_maximum(stat));
    if (stat == LevelStat::Experience) order_experience(sheet.levels);
}

bool add_level(HeroSheet& sheet) {
    if (sheet.levels.empty() || sheet.levels.size() >= kMaxLevels) return false;
    const Rank last = sheet.levels.back();
    const Rank before = sheet.levels.size() > 1 ? sheet.levels[sheet.levels.size() - 2] : last;
    Rank next = last;
    for (const LevelStat stat : {LevelStat::Experience, LevelStat::Hp, LevelStat::Mana, LevelStat::Gold,
                                 LevelStat::RunDelay}) {
        int step = stat_of(last, stat) - stat_of(before, stat);
        if (stat != LevelStat::RunDelay) step = std::max(0, step);  // the walk before a run gets shorter
        if (stat == LevelStat::Experience && step == 0) step = 100;
        field(next, stat) = std::clamp(stat_of(last, stat) + step, stat_minimum(stat), stat_maximum(stat));
    }
    sheet.levels.push_back(next);
    order_experience(sheet.levels);
    return true;
}

bool remove_level(HeroSheet& sheet) {
    if (sheet.levels.size() <= 1) return false;
    sheet.levels.pop_back();
    sheet.start_level = std::min(sheet.start_level, static_cast<int>(sheet.levels.size()));
    return true;
}

void shape_curve(HeroSheet& sheet, LevelStat stat, double bend) {
    const std::size_t count = sheet.levels.size();
    if (count < 3) return;
    const int first = stat_of(sheet.levels.front(), stat);
    const int last = stat_of(sheet.levels.back(), stat);
    for (std::size_t i = 1; i + 1 < count; ++i) {
        const double t = std::pow(static_cast<double>(i) / static_cast<double>(count - 1), bend);
        field(sheet.levels[i], stat) = static_cast<int>(std::lround(first + (last - first) * t));
    }
    if (stat == LevelStat::Experience) order_experience(sheet.levels);
}

bool save_hero(const HeroSheet& sheet, const std::string& rpg_path, const std::string& tuning_path,
               std::string& error) {
    Json rpg;
    Json tuning;
    if (!read_json(rpg_path, rpg, error) || !read_json(tuning_path, tuning, error)) return false;

    rpg["hero_name"] = sheet.name.empty() ? std::string("Hero") : sheet.name;
    Json levels = Json::array();
    for (const Rank& level : sheet.levels) {
        levels.push_back({{"name", level.name.empty() ? std::string("-") : level.name},
                          {"experience", level.experience},
                          {"max_hp", level.max_hp},
                          {"max_mana", level.max_mana},
                          {"gold", level.gold},
                          {"run_delay", level.run_delay}});
    }
    rpg["ranks"] = levels;
    Json equipment = Json::array();
    for (const std::string& id : sheet.equipment) {
        if (!id.empty()) equipment.push_back(id);
    }
    rpg["start"]["level"] = sheet.start_level;
    rpg["start"]["equipment"] = equipment;
    rpg["start"]["items"] = sheet.items;

    const PlayerTuning& m = sheet.movement;
    tuning["run_speed"] = m.run_speed;
    tuning["walk_speed"] = m.walk_speed;
    tuning["ground_accel"] = m.ground_accel;
    tuning["air_accel"] = m.air_accel;
    tuning["ground_friction"] = m.ground_friction;
    tuning["gravity"] = m.gravity;
    tuning["max_fall_speed"] = m.max_fall_speed;
    tuning["jump_speed"] = m.jump_speed;
    tuning["jump_cut_speed"] = m.jump_cut_speed;
    tuning["coyote_ticks"] = m.coyote_ticks;
    tuning["jump_buffer_ticks"] = m.jump_buffer_ticks;
    tuning["climb_speed"] = m.climb_speed;

    const std::string new_rpg = rpg_path + ".new";
    const std::string new_tuning = tuning_path + ".new";
    RpgData check_rpg;
    PlayerTuning check_tuning;
    const bool good = write_json(new_rpg, rpg, error) && write_json(new_tuning, tuning, error) &&
                      load_rpg_data(new_rpg, check_rpg, error) &&
                      load_player_tuning(new_tuning, check_tuning, error);
    std::error_code failed;
    if (good) {
        fs::rename(new_rpg, rpg_path, failed);
        if (!failed) fs::rename(new_tuning, tuning_path, failed);
        if (failed) error = "cannot replace the data files: " + failed.message();
    }
    std::error_code ignored;
    fs::remove(new_rpg, ignored);
    fs::remove(new_tuning, ignored);
    return good && !failed;
}

}  // namespace fax
