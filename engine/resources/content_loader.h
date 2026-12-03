#pragma once

#include <string>
#include <vector>

#include "anim/animation.h"
#include "gameplay/player_controller.h"
#include "gfx/spritesheet.h"
#include "gfx/tileset.h"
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
};

struct MapAsset {
    Tileset tileset;
    Tilemap tilemap;
    std::vector<BackgroundLayer> backgrounds;
    int spawn_x = 0;  // pixels
    int spawn_y = 0;
};

bool load_tileset_asset(const std::string& path, Tileset& out, std::string& error);
bool load_spritesheet_asset(const std::string& path, SpriteSheetAsset& out, std::string& error);
bool load_map_asset(const std::string& path, MapAsset& out, std::string& error);
bool load_player_tuning(const std::string& path, PlayerTuning& out, std::string& error);

}  // namespace fax
