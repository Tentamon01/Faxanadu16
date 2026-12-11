#include <cstdio>
#include <set>
#include <string>
#include <vector>

#include "gfx/ui.h"
#include <filesystem>
#include <fstream>
#include <iterator>
#include "rpg/save_game.h"
#include "world/world_state.h"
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
    // town, nine buildings, forest, caves, mossy hollow, the Wayhall, the Arena, five dungeons, eight biome rooms
    FAX_CHECK(seen.size() == 28);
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
    FAX_CHECK(walker.map().name == "Root Town");
    FAX_CHECK(walker.fade() == 0);
    FAX_REQUIRE(walker.door_here() != nullptr);
    FAX_CHECK(walker.door_here()->name == "inn");

    FAX_REQUIRE(walker.update(press(Action::Up), error));
    FAX_CHECK(idle(walker, AreaWalker::kFadeTicks * 2 + 5));
    FAX_CHECK(walker.map().name == "Inn");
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
                    FAX_CHECK(ui::wrap(page, ui::kSpeechWidth).size() <= ui::kSpeechLines);
                }
            }
        }
    }
    FAX_CHECK(people == 13);
}

FAX_TEST(world_every_service_has_what_it_needs) {
    RpgData rpg;
    std::string error;
    FAX_REQUIRE(load_rpg_data("content/world/rpg.json", rpg, error));
    AreaWalker town{PlayerTuning{}};
    FAX_REQUIRE(town.start(kTown, error));
    std::set<std::string> offered;
    for (const MapDoor& door : town.map().doors) {
        MapAsset map;
        FAX_REQUIRE(load_map_asset(door.target, map, error));
        for (const MapNpc& npc : map.npcs) {
            if (npc.service.empty()) continue;
            offered.insert(npc.service);
            if (npc.service == "heal") FAX_CHECK(npc.fee > 0);
            else if (npc.service != "rank") FAX_CHECK(rpg.shops.count(npc.service.substr(5)) == 1 && !rpg.shops[npc.service.substr(5)].empty());
        }
    }
    FAX_CHECK((offered == std::set<std::string>{"heal", "rank", "shop:general", "shop:weapons", "shop:armor", "shop:magic"}));
}

FAX_TEST(world_a_shopkeeper_offers_the_shop_once_when_the_talk_ends) {
    AreaWalker walker{PlayerTuning{}};
    std::string error;
    FAX_REQUIRE(walker.start("content/world/maps/general_store.json", error));
    FAX_CHECK(idle(walker, 30));
    for (int i = 0; i < 300 && !walker.npc_here(); ++i) {
        FAX_REQUIRE(walker.update(InputState{action_bit(Action::Right), 0}, error));
    }
    FAX_CHECK(idle(walker, 20));
    FAX_REQUIRE(walker.update(press(Action::Up), error));
    FAX_REQUIRE(walker.speaker() != nullptr);
    for (int i = 0; i < 5 && walker.speaker(); ++i) {
        FAX_CHECK(walker.take_service() == nullptr);
        FAX_REQUIRE(walker.update(press(Action::Jump), error));
    }
    const MapNpc* offer = walker.take_service();
    FAX_REQUIRE(offer != nullptr);
    FAX_CHECK(offer->service == "shop:general");
    FAX_CHECK(walker.take_service() == nullptr);
}

FAX_TEST(healing_costs_gold_only_when_something_is_missing) {
    RpgData rpg;
    std::string error;
    FAX_REQUIRE(load_rpg_data("content/world/rpg.json", rpg, error));
    Character hero(rpg);
    hero.gold = 50;
    FAX_CHECK(hero.pay_for_healing(rpg, 30) == HealResult::NotNeeded && hero.gold == 50);
    hero.hp.take(3);
    FAX_CHECK(hero.pay_for_healing(rpg, 60) == HealResult::NotEnoughGold && hero.gold == 50);
    FAX_CHECK(hero.pay_for_healing(rpg, 30) == HealResult::Healed && hero.gold == 20);
    FAX_CHECK(hero.hp.current == hero.hp.max);
}

// Chests, secret walls and what the world remembers.

namespace {

MapAsset secret_room() {
    MapAsset map;
    std::vector<std::uint16_t> tiles(10 * 6, 1);
    std::vector<std::uint8_t> collision(10 * 6, 1);
    for (int y = 0; y < 4; ++y) {
        for (int x = 1; x < 9; ++x) {
            tiles[y * 10 + x] = 0;
            collision[y * 10 + x] = 0;
        }
    }
    for (int y = 1; y < 4; ++y) collision[y * 10 + 5] = 1;   // the wall: column 5, rows 1..3
    map.tilemap = Tilemap(10, 6, 16, tiles, collision);
    map.secret_walls.push_back(MapSecretWall{"crack", 5, 1, 1, 3});
    map.chests.push_back(MapChest{"coins", 40, 64, "", 50});
    map.chests.push_back(MapChest{"tonic", 100, 64, "red_potion", 0});
    return map;
}

RpgData test_rpg() {
    RpgData rpg;
    std::string error;
    load_rpg_data("content/test/rpg/rpg.json", rpg, error);
    return rpg;
}

}  // namespace

FAX_TEST(world_a_sword_blow_breaks_a_secret_wall_once_and_it_stays_open) {
    MapAsset map = secret_room();
    WorldState world;
    FAX_CHECK(!world.strike("m", map, math::Rect{20, 20, 8, 8}));          // not touching it
    FAX_CHECK(map.tilemap.collision_at(5, 2) == CollisionType::Solid);
    const auto broken = world.strike("m", map, math::Rect{76, 30, 8, 8});
    FAX_REQUIRE(broken.has_value());
    FAX_CHECK(*broken == "crack");
    FAX_CHECK(map.tilemap.collision_at(5, 2) == CollisionType::None);
    FAX_CHECK(!world.strike("m", map, math::Rect{76, 30, 8, 8}));          // already gone
    MapAsset again = secret_room();                                        // the map is loaded afresh later
    world.apply("m", again);
    FAX_CHECK(again.tilemap.collision_at(5, 2) == CollisionType::None);
    MapAsset other = secret_room();                                        // a wall on another map is not touched
    world.apply("other", other);
    FAX_CHECK(other.tilemap.collision_at(5, 2) == CollisionType::Solid);
}

FAX_TEST(world_a_chest_gives_its_gold_and_item_once_and_a_full_pack_keeps_it_shut) {
    const RpgData rpg = test_rpg();
    Character hero(rpg);
    MapAsset map = secret_room();
    WorldState world;
    const math::Rect beside_coins{36, 44, 12, 20};
    const MapChest* chest = world.chest_near("m", map, beside_coins);
    FAX_REQUIRE(chest != nullptr);
    FAX_CHECK(chest->id == "coins");
    const int before = hero.gold;
    std::string what;
    FAX_CHECK(world.open_chest("m", *chest, rpg, hero, what) == WorldState::ChestResult::Opened);
    FAX_CHECK(hero.gold == before + 50 && what == "50 gold");
    FAX_CHECK(world.chest_near("m", map, beside_coins) == nullptr);        // shut chests only
    const MapChest& tonic = map.chests[1];
    const ItemDef* potion = rpg.find("red_potion");
    FAX_REQUIRE(potion != nullptr);
    while (hero.inventory.can_add(*potion)) hero.inventory.add(*potion);
    FAX_CHECK(world.open_chest("m", tonic, rpg, hero, what) == WorldState::ChestResult::PackFull);
    FAX_CHECK(!world.chest_open("m", tonic));                              // still shut, nothing lost
}

FAX_TEST(world_flags_are_saved_with_the_game) {
    const RpgData rpg = test_rpg();
    Character hero(rpg);
    SaveGame book = capture_save(hero, rpg, "content/world/maps/church.json");
    book.flags = {"wall:m:crack", "chest:m:coins"};
    const std::string path = (std::filesystem::temp_directory_path() / "fax_flags_save.json").string();
    std::string error;
    FAX_REQUIRE(write_save(path, book, error));
    SaveGame loaded;
    FAX_REQUIRE(read_save(path, loaded, error));
    WorldState world;
    world.restore(loaded.flags);
    FAX_CHECK(world.has("wall:m:crack") && world.has("chest:m:coins") && !world.has("chest:m:other"));
}

FAX_TEST(world_maps_reject_a_secret_wall_that_is_not_solid_and_an_empty_chest) {
    namespace fs = std::filesystem;
    const fs::path dir = "content/world/maps";  // beside the real maps, so their relative paths work
    fs::create_directories(dir);
    std::ifstream in("content/world/maps/mossy_hollow.json", std::ios::binary);
    std::string text((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
    const std::size_t close = text.rfind('}');
    std::string bad_wall = text;
    bad_wall.insert(close, ",\"secret_walls\":[{\"id\":\"w\",\"x\":4,\"y\":4,\"w\":1,\"h\":1}]");
    std::string bad_chest = text;
    bad_chest.insert(close, ",\"chests\":[{\"id\":\"c\",\"x\":100,\"floor\":192}]");
    const auto write = [&](const char* name, const std::string& body) {
        std::ofstream out(dir / name, std::ios::binary);
        out << body;
    };
    write("_bad_a.json", bad_wall);
    write("_bad_b.json", bad_chest);
    MapAsset map;
    std::string error;
    FAX_CHECK(!load_map_asset((dir / "_bad_a.json").string(), map, error));
    FAX_CHECK(error.find("must be solid") != std::string::npos);
    FAX_CHECK(!load_map_asset((dir / "_bad_b.json").string(), map, error));
    FAX_CHECK(error.find("needs an \"item\" or some \"gold\"") != std::string::npos);
    fs::remove(dir / "_bad_a.json");
    fs::remove(dir / "_bad_b.json");
}

FAX_TEST(world_every_secret_wall_has_a_clue_and_every_chest_stands_on_ground_with_a_real_reward) {
    const RpgData rpg = test_rpg();
    int walls = 0, chests = 0;
    for (const auto& entry : std::filesystem::directory_iterator("content/world/maps")) {
        if (entry.path().extension() != ".json") continue;
        MapAsset map;
        std::string error;
        FAX_REQUIRE(load_map_asset(entry.path().generic_string(), map, error));
        for (const MapSecretWall& wall : map.secret_walls) {
            ++walls;
            const int cx = wall.x * 16 + wall.w * 8, cy = wall.y * 16 + wall.h * 8;
            bool clue = false;
            for (const Light& light : map.lights) {
                clue = clue || (std::abs(light.x - cx) <= 48 && std::abs(light.y - cy) <= 48);
            }
            FAX_CHECK(clue);   // a faint glow beside the wall, so a careful player can find it
        }
        for (const MapChest& chest : map.chests) {
            ++chests;
            FAX_CHECK(map.tilemap.collision_at_pixel(chest.x, chest.floor) == CollisionType::Solid);
            FAX_CHECK(map.tilemap.collision_at_pixel(chest.x, chest.floor - 1) == CollisionType::None);
            if (!chest.item.empty()) FAX_CHECK(rpg.find(chest.item) != nullptr);
        }
    }
    FAX_CHECK(walls >= 1 && chests >= 2);
}
