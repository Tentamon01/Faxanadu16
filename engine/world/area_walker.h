#pragma once

#include <string>

#include "gameplay/player_controller.h"
#include "input/input_state.h"
#include "resources/content_loader.h"

namespace fax {

// The player moving between maps through doors. Logic only: no drawing.
// Standing in a doorway and pressing Up fades out, loads the target map, puts the player
// at the target door and fades back in. The player does not move during a fade.
class AreaWalker {
public:
    static constexpr int kFadeTicks = 14;

    explicit AreaWalker(PlayerTuning tuning);

    // Loads the first map and places the player at its spawn point, or in the named door.
    bool start(const std::string& map_path, std::string& error, const std::string& door = "");

    // One logic tick. Returns false (with `error`) if a door leads somewhere that cannot be loaded.
    bool update(const InputState& input, std::string& error);

    const MapAsset& map() const { return map_; }
    const std::string& map_path() const { return path_; }
    const PlayerController& player() const { return player_; }
    // The door the player could use right now, or nullptr.
    const MapDoor* door_here() const;
    // 0 = clear view, kFadeTicks = black.
    int fade() const { return fade_; }
    // Counts map loads, so a view knows when to reset its camera.
    int map_changes() const { return changes_; }

private:
    bool enter(const std::string& map_path, const std::string& door_name, std::string& error);
    void return_to_arrival();

    PlayerController player_;
    MapAsset map_;
    std::string path_;
    std::string next_path_;
    std::string next_door_;
    int arrival_x_ = 0;
    int arrival_y_ = 0;
    int fade_ = 0;
    int changes_ = 0;
};

}  // namespace fax
