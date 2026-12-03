#include "world/area_walker.h"

#include <cstdlib>
#include <format>
#include <utility>

namespace fax {

AreaWalker::AreaWalker(PlayerTuning tuning) : player_(tuning) {}

bool AreaWalker::start(const std::string& map_path, std::string& error, const std::string& door) {
    return enter(map_path, door, error);
}

bool AreaWalker::enter(const std::string& map_path, const std::string& door_name, std::string& error) {
    MapAsset next;
    if (!load_map_asset(map_path, next, error)) return false;

    int x = next.spawn_x;
    int y = next.spawn_y;
    if (!door_name.empty()) {
        const MapDoor* door = next.find_door(door_name);
        if (!door) {
            error = std::format("{}: no door named \"{}\"", map_path, door_name);
            return false;
        }
        // Feet on the bottom of the doorway, centred.
        const BoxShape& shape = player_.tuning().box;
        x = door->area.x + door->area.w / 2 - shape.offset_x - shape.width / 2;
        y = door->area.bottom() - shape.offset_y - shape.height;
    }

    speaker_ = nullptr;
    service_ = nullptr;
    map_ = std::move(next);
    path_ = map_path;
    arrival_x_ = x;
    arrival_y_ = y;
    return_to_arrival();
    ++changes_;
    return true;
}

void AreaWalker::return_to_arrival() {
    player_.place(arrival_x_, arrival_y_);
}

const MapDoor* AreaWalker::door_here() const {
    const math::Rect box = player_.box();
    const int centre = box.x + box.w / 2;
    for (const MapDoor& door : map_.doors) {
        if (centre >= door.area.x && centre < door.area.right() && box.bottom() > door.area.y &&
            box.bottom() <= door.area.bottom()) {
            return &door;
        }
    }
    return nullptr;
}

const MapNpc* AreaWalker::npc_here() const {
    const math::Rect box = player_.box();
    for (const MapNpc& npc : map_.npcs) {
        if (std::abs(box.x + box.w / 2 - npc.x) <= 24 && std::abs(box.bottom() - npc.floor) <= 2) return &npc;
    }
    return nullptr;
}

const std::string& AreaWalker::speech() const {
    static const std::string kNothing;
    return speaker_ ? (*pages_)[page_] : kNothing;
}

bool AreaWalker::update(const InputState& input, std::string& error) {
    if (!next_path_.empty()) {  // fading out
        if (++fade_ < kFadeTicks) return true;
        const std::string path = std::exchange(next_path_, {});
        return enter(path, next_door_, error);
    }
    if (fade_ > 0) {  // fading in
        --fade_;
        return true;
    }

    if (speaker_) {
        if (input.just_pressed(Action::Up) || input.just_pressed(Action::Jump) || input.just_pressed(Action::Attack)) {
            if (++page_ >= pages_->size()) {
                spoken_.insert(path_ + "/" + speaker_->name);
                if (!speaker_->service.empty()) service_ = speaker_;
                speaker_ = nullptr;
            }
        }
        return true;
    }

    if (input.just_pressed(Action::Up) && player_.on_ground() && !player_.climbing()) {
        if (const MapNpc* npc = npc_here()) {
            speaker_ = npc;
            page_ = 0;
            const bool met = spoken_.count(path_ + "/" + npc->name) != 0;
            pages_ = met && !npc->again.empty() ? &npc->again : &npc->first;
            return true;
        }
        if (const MapDoor* door = door_here()) {
            next_path_ = door->target;
            next_door_ = door->target_door;
            return true;
        }
    }

    player_.update(input, map_.tilemap);

    const math::Rect box = player_.box();
    if (player_.hazard_contact() || box.x < 0 || box.y < 0 || box.right() > map_.tilemap.pixel_width() ||
        box.bottom() > map_.tilemap.pixel_height()) {
        return_to_arrival();
    }
    return true;
}

}  // namespace fax
