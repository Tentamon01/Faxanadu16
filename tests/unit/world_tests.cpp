#include <cstdio>
#include <set>
#include <string>
#include <vector>

#include "gfx/ui.h"
#include "test_framework.h"
#include "world/area_walker.h"

using namespace fax;

namespace {

constexpr const char* kTown = "content/world/maps/town.json";

InputState press(Action action) {
    return InputState{action_bit(action), action_bit(action)};
}

// Lets the player settle on the ground and any fade finish.
bool idle(AreaWalker& walker, int ticks) {
    std::string error;
    for (int i = 0; i < ticks; ++i) {
        if (!walker.update(InputState{}, error)) return false;
    }
    return true;
}

}  // namespace

FAX_TEST(world_every_door_leads_somewhere_and_back) {
    std::vector<std::string> open{kTown};
    std::set<std::string> seen{kTown};
    while (!open.empty()) {
        const std::string path = open.back();
        open.pop_back();
        MapAsset map;
        std::string error;
        const bool ok = load_map_asset(path, map, error);
        if (!ok) std::printf("      %s\n", error.c_str());
        FAX_REQUIRE(ok);
        for (const MapDoor& door : map.doors) {
            MapAsset other;
            FAX_REQUIRE(load_map_asset(door.target, other, error));
            const MapDoor* back = other.find_door(door.target_door);
            FAX_REQUIRE(back != nullptr);
            FAX_CHECK(back->target == path && back->target_door == door.name);
            if (seen.insert(door.target).second) open.push_back(door.target);
        }
    }
    FAX_CHECK(seen.size() == 12);  // town, nine buildings, forest, caves
}

FAX_TEST(world_arriving_at_any_door_stands_on_the_ground_in_that_door) {
    AreaWalker town{PlayerTuning{}};
    std::string error;
    FAX_REQUIRE(town.start(kTown, error));
    std::vector<std::string> maps{kTown};
    for (const MapDoor& door : town.map().doors) maps.push_back(door.target);
    maps.push_back("content/world/maps/root_caves.json");
    for (const std::string& path : maps) {
        MapAsset map;
        FAX_REQUIRE(load_map_asset(path, map, error));
        for (const MapDoor& door : map.doors) {
            AreaWalker walker{PlayerTuning{}};
            FAX_REQUIRE(walker.start(path, error, door.name));
            const int y = walker.player().box().y;
            FAX_CHECK(idle(walker, 30));
            FAX_CHECK(walker.player().on_ground());
            FAX_CHECK(walker.player().box().y == y);
            FAX_CHECK(walker.door_here() != nullptr && walker.door_here()->name == door.name);
        }
    }
}

FAX_TEST(world_up_in_a_doorway_changes_map_and_returns) {
    AreaWalker walker{PlayerTuning{}};
    std::string error;
    FAX_REQUIRE(walker.start("content/world/maps/inn.json", error));
    FAX_CHECK(idle(walker, 10));
    FAX_CHECK(walker.door_here() == nullptr);  // the spawn point is beside the door, not in it
    for (int i = 0; i < 200 && !walker.door_here(); ++i) {
        FAX_REQUIRE(walker.update(InputState{action_bit(Action::Left), 0}, error));
    }
    FAX_REQUIRE(walker.door_here() != nullptr);
    FAX_CHECK(idle(walker, 20));
    FAX_REQUIRE(walker.door_here() != nullptr);

    FAX_REQUIRE(walker.update(press(Action::Up), error));
    FAX_CHECK(idle(walker, AreaWalker::kFadeTicks * 2 + 5));
    FAX_CHECK(walker.map().name == "ROOT TOWN");
    FAX_CHECK(walker.fade() == 0);
    FAX_REQUIRE(walker.door_here() != nullptr);
    FAX_CHECK(walker.door_here()->name == "inn");

    FAX_REQUIRE(walker.update(press(Action::Up), error));
    FAX_CHECK(idle(walker, AreaWalker::kFadeTicks * 2 + 5));
    FAX_CHECK(walker.map().name == "INN");
}

FAX_TEST(world_missing_start_map_is_reported) {
    AreaWalker walker{PlayerTuning{}};
    std::string error;
    FAX_CHECK(!walker.start("content/world/maps/nowhere.json", error));
    FAX_CHECK(!error.empty());
}

FAX_TEST(world_talking_turns_pages_holds_the_player_still_and_remembers) {
    AreaWalker walker{PlayerTuning{}};
    std::string error;
    FAX_REQUIRE(walker.start("content/world/maps/elder_house.json", error));
    FAX_CHECK(idle(walker, 30));
    for (int i = 0; i < 300 && !walker.npc_here(); ++i) {
        FAX_REQUIRE(walker.update(InputState{action_bit(Action::Right), 0}, error));
    }
    FAX_REQUIRE(walker.npc_here() != nullptr);
    FAX_CHECK(idle(walker, 20));
    const MapNpc elder = *walker.npc_here();
    FAX_CHECK(elder.first.size() == 3);

    FAX_REQUIRE(walker.update(press(Action::Up), error));
    FAX_REQUIRE(walker.speaker() != nullptr);
    const int x = walker.player().box().x;
    for (const std::string& page : elder.first) {
        FAX_CHECK(walker.speech() == page);
        FAX_REQUIRE(walker.update(InputState{action_bit(Action::Left), 0}, error));
        FAX_CHECK(walker.player().box().x == x);
        FAX_REQUIRE(walker.update(press(Action::Jump), error));
    }
    FAX_CHECK(walker.speaker() == nullptr);

    FAX_REQUIRE(walker.update(press(Action::Up), error));
    FAX_CHECK(walker.speech() == elder.again.front());
}

FAX_TEST(world_every_speech_fits_the_dialogue_box) {
    AreaWalker town{PlayerTuning{}};
    std::string error;
    FAX_REQUIRE(town.start(kTown, error));
    std::vector<std::string> maps{kTown};
    for (const MapDoor& door : town.map().doors) maps.push_back(door.target);
    int people = 0;
    for (const std::string& path : maps) {
        MapAsset map;
        FAX_REQUIRE(load_map_asset(path, map, error));
        for (const MapNpc& npc : map.npcs) {
            ++people;
            for (const MapDoor& door : map.doors) {  // Up must never be ambiguous between talking and entering
                FAX_CHECK(npc.x + 24 < door.area.x || npc.x - 24 >= door.area.right());
            }
            for (const auto* pages : {&npc.first, &npc.again}) {
                for (const std::string& page : *pages) {
                    FAX_CHECK(ui::wrap(page, 58).size() <= 3);
                    FAX_CHECK(page.find_first_of(";\"()") == std::string::npos);  // not in the font
                }
            }
        }
    }
    FAX_CHECK(people == 12);
}
