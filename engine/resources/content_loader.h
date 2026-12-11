#pragma once

#include <map>
#include <optional>
#include <string>
#include <vector>

#include "anim/animation.h"
#include "gameplay/enemy.h"
#include "gameplay/player_controller.h"
#include "gfx/lighting.h"
#include "gfx/particles.h"
#include "gfx/spritesheet.h"
#include "gfx/tileset.h"
#include "gfx/ui.h"
#include "rpg/rpg.h"
#include "world/background.h"
#include "world/tilemap.h"

namespace fax {

// Loaders for the JSON content formats (see docs/CONTENT_FORMAT.md).
// Every loader validates the whole file before returning anything. On failure
// it returns false and `error` has the form "<file>: <field path>: <problem>",
// for example "content/test/maps/x.json: tiles[12]: tile 300 is not in the tileset (has 128)".
// Image paths inside a file are relative to that file's folder.

struct SpriteSheetAsset {
    SpriteSheet sheet;
    AnimationSet animations;
    std::optional<Light> light;  // carried by the sprite; x and y are from a cell's top-left, facing right
};

// The hero drawn as stacked layer sheets chosen by equipment: faxanadu.hero_look.
struct HeroWeaponLook {
    std::string art;
    int reach = 0;  // pixels the blade reaches in front of the collision box
};

struct HeroLook {
    SpriteSheetAsset base;     // cell size and animations; its pixels are the default combination
    std::string layer_folder;  // resolved path
    std::vector<std::string> layers;  // back to front; "{armor}", "{weapon}" and "{shield}" are replaced
    // The layers for facing left, drawn facing right and mirrored like the rest, for a hero who is not the
    // same both ways (a sword held in one hand). Empty: `layers` is mirrored.
    std::vector<std::string> layers_facing_left;
    // The same two with the weapon put away. Empty: the hero looks the same either way; an empty list for
    // facing left mirrors `layers_sheathed`.
    std::vector<std::string> layers_sheathed;
    std::vector<std::string> layers_sheathed_facing_left;
    // Seen from behind, as on a ladder, with the weapon put away. Never mirrored. Empty: there is no such view.
    std::vector<std::string> layers_from_behind;
    int anchor_x = 0;  // cell pixel that sits at the bottom centre of the collision box
    int anchor_y = 0;
    std::string default_armor;
    std::string default_weapon;                    // item id
    std::map<std::string, std::string> armor;      // item id -> art name
    std::map<std::string, std::string> shields;    // item id -> art name; a shield not listed draws nothing
    std::map<std::string, HeroWeaponLook> weapons;  // item id -> art and reach

    // Unknown or empty ids fall back to the defaults.
    const std::string& armor_art(const std::string& item) const;
    const HeroWeaponLook& weapon(const std::string& item) const;
};

// Which sheet of the hero is wanted. The one for facing left is the one to mirror.
struct HeroView {
    bool facing_left = false;
    bool sheathed = false;     // the weapon put away
    bool from_behind = false;  // not to be mirrored; the other two count only for a look without this view
};

bool load_hero_look(const std::string& path, HeroLook& out, std::string& error);
// Stacks the layers for this equipment into one sheet with the same cells as `look.base`.
// A "{shield}" layer is left out when `shield_item` has no art.
bool compose_hero_sheet(const HeroLook& look, const std::string& weapon_item, const std::string& armor_item,
                        SpriteSheet& out, std::string& error, const std::string& shield_item = {},
                        HeroView view = {});

// A doorway in a map: faxanadu.map "doors". `target` is a map path, `target_door` a door in it.
struct MapDoor {
    std::string name;
    std::string label;  // sign text, may be empty
    math::Rect area{};  // pixels
    std::string target;  // resolved path
    std::string target_door;
    Image facade;  // optional picture of the building: centred on the door, standing on its bottom edge
};

// A chest standing in a map: faxanadu.map "chests". Opened once; the world remembers it.
struct MapChest {
    std::string id;    // unique in the map
    int x = 0;         // pixel at the middle of the chest
    int floor = 0;     // pixel row it stands on
    std::string item;  // an item id, or empty
    int gold = 0;      // coins inside, 0 for none
};

// A wall that looks like the rock around it until the sword breaks it: faxanadu.map "secret_walls".
struct MapSecretWall {
    std::string id;  // unique in the map
    int x = 0;       // cells
    int y = 0;
    int w = 1;
    int h = 1;
};

// A person in a map: faxanadu.map "npcs". `first` is said the first time, `again` afterwards.
struct MapNpc {
    std::string name;   // unique in the map
    std::string title;  // shown above the words
    int x = 0;          // pixel at the middle of the figure
    int floor = 0;      // pixel row the feet stand on
    Image sheet;        // 32x48 idle frames side by side, facing the viewer
    Image portrait;     // optional 48x44 face for speech and shops; empty: the sprite's head is used
    std::vector<std::string> first;
    std::vector<std::string> again;  // empty: repeats `first`
    std::string service;             // empty, "heal" or "shop:<stock name>": offered when the talk ends
    int fee = 0;                     // gold, for "heal"
};

// An enemy placed in a map: faxanadu.map "enemies". x and y are the sprite's top-left, pixels.
struct EnemySpawn {
    EnemyTuning enemy;
    int x = 0;
    int y = 0;
};

// A piece of scenery in a map: faxanadu.map "props". Drawn centred on `x`, standing on `floor`.
struct MapProp {
    Image image;      // `frames` pictures side by side
    int x = 0;        // pixel at the middle
    int floor = 0;    // pixel row below the picture
    int frames = 1;
    int ticks = 8;    // per frame
    bool front = false;  // drawn in front of the characters
};

struct MapAsset {
    std::vector<EnemySpawn> enemies;
    std::vector<MapNpc> npcs;
    std::string name;  // shown to the player, may be empty
    bool safe = false;  // a town or a house: the hero keeps the weapon sheathed
    std::vector<MapDoor> doors;
    std::vector<MapChest> chests;
    std::vector<MapSecretWall> secret_walls;
    const MapDoor* find_door(const std::string& door) const;
    Tileset tileset;
    Tilemap tilemap;
    std::vector<BackgroundLayer> backgrounds;
    std::vector<MapProp> props;
    Color ambient{255, 255, 255, 255};  // the map's own light; darker values let the lights matter
    std::vector<Light> lights;
    std::vector<Weather> weather;
    std::vector<Emitter> emitters;
    int spawn_x = 0;  // pixels
    int spawn_y = 0;
};

bool load_tileset_asset(const std::string& path, Tileset& out, std::string& error);
bool load_spritesheet_asset(const std::string& path, SpriteSheetAsset& out, std::string& error);
bool load_map_asset(const std::string& path, MapAsset& out, std::string& error);
bool load_player_tuning(const std::string& path, PlayerTuning& out, std::string& error);

// An enemy type: faxanadu.enemy (see docs/CONTENT_FORMAT.md).
bool load_enemy_tuning(const std::string& path, EnemyTuning& out, std::string& error);

// An encounter: a map plus enemies placed on it. faxanadu.encounter; paths are relative to the file.
struct EncounterSpawn {
    EnemyTuning enemy;
    int x = 0;  // sprite top-left, pixels
    int y = 0;
};

struct EncounterAsset {
    std::string map_path;  // load with load_map_asset
    std::vector<EncounterSpawn> spawns;
};

bool load_encounter(const std::string& path, EncounterAsset& out, std::string& error);

// Items, ranks, shop stock and starting kit: faxanadu.rpg. Every id used must be a listed item.
bool load_rpg_data(const std::string& path, RpgData& out, std::string& error);

// The interface pictures in a folder: frame.png, icons.png, mini.png and spells.png, in the sizes ui::Art describes.
bool load_ui_art(const std::string& folder, ui::Art& out, std::string& error);

}  // namespace fax
