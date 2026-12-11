#include "rpg/save_game.h"

#include <algorithm>
#include <filesystem>
#include <fstream>
#include <sstream>

#include <nlohmann/json.hpp>

namespace fax {

namespace {

using Json = nlohmann::ordered_json;
constexpr const char* kSchema = "faxanadu.save";

bool read_int(const Json& doc, const char* key, int& out, int low, int high, std::string& error) {
    if (!doc.contains(key) || !doc[key].is_number_integer()) {
        error = std::string("save: \"") + key + "\" must be a whole number";
        return false;
    }
    out = std::clamp(doc[key].get<int>(), low, high);
    return true;
}

}  // namespace

SaveGame capture_save(const Character& hero, const RpgData& data, const std::string& map) {
    SaveGame save;
    save.map = map;
    save.rank = static_cast<int>(hero.rank_index(data));
    save.experience = hero.experience;
    save.gold = hero.gold;
    save.hp = hero.hp.current;
    save.mana = hero.mana.current;
    for (std::size_t slot = 0; slot < kEquipSlots; ++slot) {
        save.equipment[slot] = hero.equipped(static_cast<ItemCategory>(slot));
    }
    save.items = hero.inventory.stacks();
    return save;
}

void apply_save(const SaveGame& save, const RpgData& data, Character& hero) {
    hero = Character(data);  // a clean start, then what was written
    hero.restore(data, static_cast<std::size_t>(std::max(0, save.rank)), save.experience, save.gold,
                 save.equipment, save.items);
    hero.restore_all(data);
}

bool write_save(const std::string& path, const SaveGame& save, std::string& error) {
    Json doc;
    doc["schema"] = kSchema;
    doc["version"] = 1;
    doc["map"] = save.map;
    doc["rank"] = save.rank;
    doc["experience"] = save.experience;
    doc["gold"] = save.gold;
    doc["hp"] = save.hp;
    doc["mana"] = save.mana;
    doc["equipment"] = Json::array();
    for (const std::string& id : save.equipment) {
        if (!id.empty()) doc["equipment"].push_back(id);
    }
    doc["flags"] = Json::array();
    for (const std::string& flag : save.flags) doc["flags"].push_back(flag);
    doc["items"] = Json::array();
    for (const ItemStack& stack : save.items) doc["items"].push_back({{"id", stack.id}, {"count", stack.count}});

    std::error_code ignored;
    std::filesystem::create_directories(std::filesystem::path(path).parent_path(), ignored);
    // Written beside, then moved over: a crash half way must not destroy the book.
    const std::string temp = path + ".tmp";
    {
        std::ofstream file{std::filesystem::path(temp), std::ios::binary};
        if (!file) {
            error = "cannot write " + path;
            return false;
        }
        file << doc.dump(2) << '\n';
        if (!file) {
            error = "cannot write " + path;
            return false;
        }
    }
    std::error_code moved;
    std::filesystem::rename(temp, path, moved);
    if (moved) {
        error = "cannot replace " + path + ": " + moved.message();
        return false;
    }
    return true;
}

bool read_save(const std::string& path, SaveGame& out, std::string& error) {
    std::ifstream file{std::filesystem::path(path), std::ios::binary};
    if (!file) {
        error = "no save at " + path;
        return false;
    }
    std::stringstream text;
    text << file.rdbuf();
    Json doc = Json::parse(text.str(), nullptr, false);
    if (doc.is_discarded() || !doc.is_object() || doc.value("schema", "") != kSchema) {
        error = path + ": not a Faxanadu save";
        return false;
    }
    SaveGame save;
    if (!doc.contains("map") || !doc["map"].is_string() || doc["map"].get<std::string>().empty()) {
        error = "save: \"map\" must be text";
        return false;
    }
    save.map = doc["map"].get<std::string>();
    if (!read_int(doc, "rank", save.rank, 0, 99, error) ||
        !read_int(doc, "experience", save.experience, 0, 99999999, error) ||
        !read_int(doc, "gold", save.gold, 0, 99999999, error) || !read_int(doc, "hp", save.hp, 0, 9999, error) ||
        !read_int(doc, "mana", save.mana, 0, 9999, error)) {
        return false;
    }
    if (doc.contains("equipment") && doc["equipment"].is_array()) {
        std::size_t next = 0;
        for (const Json& id : doc["equipment"]) {
            if (id.is_string() && next < kEquipSlots) save.equipment[next++] = id.get<std::string>();
        }
    }
    if (doc.contains("flags") && doc["flags"].is_array()) {
        for (const Json& flag : doc["flags"]) {
            if (flag.is_string()) save.flags.push_back(flag.get<std::string>());
        }
    }
    if (doc.contains("items") && doc["items"].is_array()) {
        for (const Json& item : doc["items"]) {
            if (!item.is_object() || !item.contains("id") || !item["id"].is_string()) continue;
            save.items.push_back(ItemStack{item["id"].get<std::string>(), std::clamp(item.value("count", 1), 1, 99)});
        }
    }
    out = std::move(save);
    return true;
}

}  // namespace fax
