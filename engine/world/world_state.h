#pragma once

#include <optional>
#include <set>
#include <string>
#include <vector>

#include "math/rect.h"
#include "resources/content_loader.h"
#include "rpg/rpg.h"

namespace fax {

// What the hero has done to the world: chests opened, secret walls broken, and any other fact worth
// remembering. Plain named flags, saved with the game. Logic only.
class WorldState {
public:
    bool has(const std::string& flag) const { return flags_.count(flag) != 0; }
    void set(const std::string& flag) { flags_.insert(flag); }
    const std::set<std::string>& flags() const { return flags_; }
    void restore(const std::vector<std::string>& flags) { flags_ = std::set<std::string>(flags.begin(), flags.end()); }
    void clear() { flags_.clear(); }

    static std::string chest_flag(const std::string& map, const std::string& id) { return "chest:" + map + ":" + id; }
    static std::string wall_flag(const std::string& map, const std::string& id) { return "wall:" + map + ":" + id; }

    // Makes a map just entered match what has been done: broken walls are open passages again.
    void apply(const std::string& map_path, MapAsset& map) const;

    // The closed chest within reach of the box (pixels), or null.
    const MapChest* chest_near(const std::string& map_path, const MapAsset& map, const math::Rect& player) const;
    // Every chest on the map that is still shut.
    bool chest_open(const std::string& map_path, const MapChest& chest) const {
        return has(chest_flag(map_path, chest.id));
    }

    enum class ChestResult { Opened, PackFull };
    // Opens the chest: the gold and the item go to the hero. A full pack leaves it shut. `what` says what was found.
    ChestResult open_chest(const std::string& map_path, const MapChest& chest, const RpgData& rpg, Character& hero,
                           std::string& what);

    // Breaks the first secret wall the blow touches. Returns its id, or nothing.
    std::optional<std::string> strike(const std::string& map_path, MapAsset& map, const math::Rect& blow);

private:
    std::set<std::string> flags_;
};

}  // namespace fax
