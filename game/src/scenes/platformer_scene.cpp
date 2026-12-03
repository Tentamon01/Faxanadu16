#include "scenes/platformer_scene.h"

#include <algorithm>
#include <format>
#include <stdexcept>

#include "debug/debug_text.h"
#include "gfx/draw.h"
#include "gfx/image.h"
#include "scenes/scroll_scene.h"
#include "world/background.h"

namespace fax::game {

namespace {

constexpr const char* kMapPath = "content/test/maps/test_field.json";
constexpr const char* kHeroPath = "content/test/player/hero_look.json";
constexpr const char* kTuningPath = "content/test/player/tuning.json";

void draw_frame(Image& target, const math::Rect& r, Color color) {
    draw::fill_rect(target, math::Rect{r.x, r.y, r.w, 1}, color);
    draw::fill_rect(target, math::Rect{r.x, r.bottom() - 1, r.w, 1}, color);
    draw::fill_rect(target, math::Rect{r.x, r.y, 1, r.h}, color);
    draw::fill_rect(target, math::Rect{r.right() - 1, r.y, 1, r.h}, color);
}

PlayerTuning load_tuning_or_throw() {
    PlayerTuning tuning;
    std::string error;
    if (!load_player_tuning(kTuningPath, tuning, error)) throw std::runtime_error(error);
    return tuning;
}

}  // namespace

PlatformerScene::PlatformerScene(int view_width, int view_height, bool start_with_debug)
    : view_width_(view_width),
      view_height_(view_height),
      player_(load_tuning_or_throw()),
      debug_on_(start_with_debug) {
    std::string error;
    if (!load_map_asset(kMapPath, map_, error)) throw std::runtime_error(error);
    if (!load_hero_look(kHeroPath, look_, error)) throw std::runtime_error(error);

    const struct {
        PlayerState state;
        const char* clip;
    } mapping[] = {
        {PlayerState::Idle, "idle"}, {PlayerState::Run, "run"},   {PlayerState::Jump, "rise"},
        {PlayerState::Fall, "fall"}, {PlayerState::Land, "land"}, {PlayerState::Climb, "climb"},
    };
    for (const auto& entry : mapping) {
        const AnimationClip* clip = look_.base.animations.find(entry.clip);
        if (!clip) {
            throw std::runtime_error(std::format("{}: animations must include \"{}\"", kHeroPath, entry.clip));
        }
        clips_[static_cast<std::size_t>(entry.state)] = clip;
    }

    spawn_x_ = map_.spawn_x;
    spawn_y_ = map_.spawn_y;
    player_.place(spawn_x_, spawn_y_);
    anim_.play(clip_for(player_.state()));

    camera_.set_view_size(view_width_, view_height_);
    camera_.set_world_size(map_.tilemap.pixel_width(), map_.tilemap.pixel_height());
    // Dead zone: a 96x64 box in the middle of the view.
    camera_.set_dead_zone(math::Rect{view_width_ / 2 - 48, view_height_ / 2 - 32, 96, 64});
    const math::Rect box = player_.box();
    camera_.snap_to(box.x + box.w / 2, box.y + box.h / 2);
}

void PlatformerScene::respawn() {
    player_.place(spawn_x_, spawn_y_);
    ++respawns_;
}

const AnimationClip* PlatformerScene::clip_for(PlayerState state) const {
    return clips_[static_cast<std::size_t>(state)];
}

void PlatformerScene::update(const InputState& input, SceneCommands& commands) {
    ++ticks_;

    if (input.just_pressed(Action::Start)) {
        commands.request_quit();
        return;
    }
    if (input.just_pressed(Action::Select)) {
        commands.replace(std::make_unique<ScrollScene>(view_width_, view_height_, debug_on_));
        return;
    }
    if (input.just_pressed(Action::Debug)) debug_on_ = !debug_on_;

    player_.update(input, map_.tilemap);

    const math::Rect box = player_.box();
    const bool outside_map = box.x < 0 || box.y < 0 || box.right() > map_.tilemap.pixel_width() ||
                             box.bottom() > map_.tilemap.pixel_height();
    if (player_.hazard_contact() || outside_map) {
        respawn();
    }

    anim_.play(clip_for(player_.state()));
    anim_.update();

    const math::Rect current = player_.box();
    camera_.follow(current.x + current.w / 2, current.y + current.h / 2);
}

void PlatformerScene::render(Image& target, const FrameInfo& info) {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();

    for (const BackgroundLayer& layer : map_.backgrounds) {
        draw_background(target, layer, cam_x);
    }
    map_.tilemap.draw(target, map_.tileset, cam_x, cam_y, ticks_);

    const math::Rect body = player_.box();
    const bool left = player_.facing_left();
    const SpriteSheet& sheet = look_.base.sheet;  // the default equipment
    const int anchor = left ? sheet.cell_width() - look_.anchor_x : look_.anchor_x;
    sheet.draw_cell(target, anim_.cell(), body.x + body.w / 2 - anchor - cam_x,
                    body.bottom() - look_.anchor_y - cam_y, left);

    if (debug_on_) draw_debug(target, info);
}

void PlatformerScene::draw_debug(Image& target, const FrameInfo& info) const {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();
    const int tile = map_.tilemap.tile_size();

    // Collision cells in view: solid red, one-way blue, ladder yellow, hazard orange.
    const int first_cx = std::max(0, cam_x / tile);
    const int first_cy = std::max(0, cam_y / tile);
    const int last_cx = std::min(map_.tilemap.width() - 1, (cam_x + target.width() - 1) / tile);
    const int last_cy = std::min(map_.tilemap.height() - 1, (cam_y + target.height() - 1) / tile);
    for (int cy = first_cy; cy <= last_cy; ++cy) {
        for (int cx = first_cx; cx <= last_cx; ++cx) {
            Color color{};
            switch (map_.tilemap.collision_at(cx, cy)) {
                case CollisionType::Solid: color = Color{255, 80, 80, 255}; break;
                case CollisionType::OneWayUp: color = Color{80, 160, 255, 255}; break;
                case CollisionType::Ladder: color = Color{255, 230, 90, 255}; break;
                case CollisionType::Hazard: color = Color{255, 140, 40, 255}; break;
                case CollisionType::None: continue;
            }
            draw_frame(target, math::Rect{cx * tile - cam_x, cy * tile - cam_y, tile, tile}, color);
        }
    }

    // Player collision box in green.
    const math::Rect box = player_.box();
    draw_frame(target, math::Rect{box.x - cam_x, box.y - cam_y, box.w, box.h}, Color{80, 255, 120, 255});

    const char* state_name = "IDLE";
    switch (player_.state()) {
        case PlayerState::Idle: state_name = "IDLE"; break;
        case PlayerState::Run: state_name = "RUN"; break;
        case PlayerState::Jump: state_name = "JUMP"; break;
        case PlayerState::Fall: state_name = "FALL"; break;
        case PlayerState::Land: state_name = "LAND"; break;
        case PlayerState::Climb: state_name = "CLIMB"; break;
    }

    // Text lines with a black shadow.
    const std::string lines[] = {
        std::format("FPS {:.0f}", info.fps),
        std::format("STATE {} GROUND {}", state_name, player_.on_ground() ? 1 : 0),
        std::format("POS {} {}", box.x, box.y),
        std::format("VEL {} {}", player_.vx(), player_.vy()),
        std::format("CAM {} {}", cam_x, cam_y),
        std::format("RESPAWN {}", respawns_),
        std::format("TICK {}", ticks_),
    };
    const Color shadow{0, 0, 0, 255};
    const Color text{255, 230, 90, 255};
    int line_y = 4;
    for (const std::string& line : lines) {
        debug::draw_text(target, 5, line_y + 1, line, shadow);
        debug::draw_text(target, 4, line_y, line, text);
        line_y += 7;
    }
}

}  // namespace fax::game
