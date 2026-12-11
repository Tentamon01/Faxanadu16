#include "world/world_state.h"

namespace fax {

namespace {

void open_wall(MapAsset& map, const MapSecretWall& wall) {
    for (int cy = wall.y; cy < wall.y + wall.h; ++cy) {
        for (int cx = wall.x; cx < wall.x + wall.w; ++cx) map.tilemap.set_cell(cx, cy, 0, CollisionType::None);
    }
}

}  // namespace

void WorldState::apply(const std::string& map_path, MapAsset& map) const {
    for (const MapSecretWall& wall : map.secret_walls) {
        if (has(wall_flag(map_path, wall.id))) open_wall(map, wall);
    }
}

const MapChest* WorldState::chest_near(const std::string& map_path, const MapAsset& map,
                                       const math::Rect& player) const {
    for (const MapChest& chest : map.chests) {
        if (chest_open(map_path, chest)) continue;
        const math::Rect reach{chest.x - 14, chest.floor - 16, 28, 18};
        if (reach.intersects(player)) return &chest;
    }
    return nullptr;
}

WorldState::ChestResult WorldState::open_chest(const std::string& map_path, const MapChest& chest,
                                               const RpgData& rpg, Character& hero, std::string& what) {
    const ItemDef* item = chest.item.empty() ? nullptr : rpg.find(chest.item);
    if (item && !hero.inventory.can_add(*item)) return ChestResult::PackFull;
    if (item) hero.inventory.add(*item);
    hero.gold += chest.gold;
    set(chest_flag(map_path, chest.id));
    what.clear();
    if (item) what = item->name;
    if (chest.gold > 0) what += (what.empty() ? "" : " and ") + std::to_string(chest.gold) + " gold";
    return ChestResult::Opened;
}

std::optional<std::string> WorldState::strike(const std::string& map_path, MapAsset& map, const math::Rect& blow) {
    const int tile = map.tilemap.tile_size();
    for (const MapSecretWall& wall : map.secret_walls) {
        if (has(wall_flag(map_path, wall.id))) continue;
        const math::Rect area{wall.x * tile, wall.y * tile, wall.w * tile, wall.h * tile};
        if (!area.intersects(blow)) continue;
        set(wall_flag(map_path, wall.id));
        open_wall(map, wall);
        return wall.id;
    }
    return std::nullopt;
}

}  // namespace fax
