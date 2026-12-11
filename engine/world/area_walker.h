#pragma once

#include <set>
#include <string>
#include <utility>
#include <vector>

#include "gameplay/player_controller.h"
#include "input/input_state.h"
#include "resources/content_loader.h"

namespace fax {

// The player moving between maps through doors. Logic only: no drawing.
// Standing in a doorway and pressing Up fades out, loads the target map, puts the player
// at the target door and fades back in. The player does not move during a fade.
// Pressing Up beside a person starts a conversation; Up, Jump or Attack turns the page. The player stands still
// until it ends. Who has been spoken to is remembered, so they can say something else next time.
class AreaWalker {
public:
    static constexpr int kFadeTicks = 14;

    explicit AreaWalker(PlayerTuning tuning);

    // Changes how the player moves; position and state are kept.
    void set_tuning(const PlayerTuning& tuning) { player_.set_tuning(tuning); }

    // Loads the first map and places the player at its spawn point, or in the named door.
    bool start(const std::string& map_path, std::string& error, const std::string& door = "");

    // One logic tick. Returns false (with `error`) if a door leads somewhere that cannot be loaded.
    bool update(const InputState& input, std::string& error);

    const MapAsset& map() const { return map_; }
    MapAsset& mutable_map() { return map_; }  // for a wall that breaks
    const std::string& map_path() const { return path_; }
    const PlayerController& player() const { return player_; }
    PlayerController& mutable_player() { return player_; }  // for combat knockback
    // The door the player could use right now, or nullptr.
    const MapDoor* door_here() const;
    // The person the player could talk to right now, or nullptr.
    const MapNpc* npc_here() const;
    // The person being talked to and the current page, or nullptr.
    const MapNpc* speaker() const { return speaker_; }
    const std::string& speech() const;
    // The person whose service should open now that their talk has ended, once; otherwise nullptr.
    const MapNpc* take_service() { return std::exchange(service_, nullptr); }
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
    const MapNpc* speaker_ = nullptr;  // points into map_
    const std::vector<std::string>* pages_ = nullptr;
    std::size_t page_ = 0;
    const MapNpc* service_ = nullptr;
    std::set<std::string> spoken_;  // "<map path>/<name>"
};

}  // namespace fax
