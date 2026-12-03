#include "scenes/scroll_scene.h"

#include <algorithm>
#include <format>
#include <stdexcept>

#include "debug/debug_text.h"
#include "gfx/draw.h"
#include "gfx/image.h"
#include "scenes/pattern_scene.h"
#include "world/background.h"

namespace fax::game {

namespace {

constexpr const char* kMapPath = "content/test/maps/test_field.json";
constexpr const char* kHeroPath = "content/test/spritesheets/hero.json";

void draw_frame(Image& target, const math::Rect& r, Color color) {
    draw::fill_rect(target, math::Rect{r.x, r.y, r.w, 1}, color);
    draw::fill_rect(target, math::Rect{r.x, r.bottom() - 1, r.w, 1}, color);
    draw::fill_rect(target, math::Rect{r.x, r.y, 1, r.h}, color);
    draw::fill_rect(target, math::Rect{r.right() - 1, r.y, 1, r.h}, color);
}

}  // namespace

ScrollScene::ScrollScene(int view_width, int view_height, bool start_with_debug)
    : debug_on_(start_with_debug) {
    std::string error;
    if (!load_map_asset(kMapPath, map_, error)) throw std::runtime_error(error);
    if (!load_spritesheet_asset(kHeroPath, hero_, error)) throw std::runtime_error(error);

    idle_ = hero_.animations.find("idle");
    walk_ = hero_.animations.find("walk");
    if (!idle_ || !walk_) {
        throw std::runtime_error(std::format("{}: animations must include \"idle\" and \"walk\"", kHeroPath));
    }

    spawn_x_ = map_.spawn_x;
    spawn_y_ = map_.spawn_y;
    x_ = math::pixels_to_coord(spawn_x_);
    y_ = math::pixels_to_coord(spawn_y_);

    camera_.set_view_size(view_width, view_height);
    camera_.set_world_size(map_.tilemap.pixel_width(), map_.tilemap.pixel_height());
    // Dead zone: a 96x64 box in the middle of the view.
    camera_.set_dead_zone(math::Rect{view_width / 2 - 48, view_height / 2 - 32, 96, 64});
    const math::Rect box = hero_box();
    camera_.snap_to(box.x + box.w / 2, box.y + box.h / 2);

    player_.play(idle_);
}

math::Rect ScrollScene::hero_box() const {
    return math::Rect{math::coord_to_pixels(x_) + kHeroBoxX, math::coord_to_pixels(y_) + kHeroBoxY,
                      kHeroBoxW, kHeroBoxH};
}

void ScrollScene::clamp_to_world() {
    const int max_x = std::max(0, map_.tilemap.pixel_width() - kHeroCellSize);
    const int max_y = std::max(0, map_.tilemap.pixel_height() - kHeroCellSize);
    x_ = std::clamp(x_, math::Coord{0}, math::pixels_to_coord(max_x));
    y_ = std::clamp(y_, math::Coord{0}, math::pixels_to_coord(max_y));
}

void ScrollScene::reset_to_spawn() {
    x_ = math::pixels_to_coord(spawn_x_);
    y_ = math::pixels_to_coord(spawn_y_);
}

void ScrollScene::update(const InputState& input, SceneCommands& commands) {
    ++ticks_;

    if (input.just_pressed(Action::Start)) {
        commands.request_quit();
        return;
    }
    if (input.just_pressed(Action::Select)) {
        commands.replace(std::make_unique<PatternScene>());
        return;
    }
    if (input.just_pressed(Action::Debug)) debug_on_ = !debug_on_;

    const int dx = (input.down(Action::Right) ? 1 : 0) - (input.down(Action::Left) ? 1 : 0);
    const int dy = (input.down(Action::Down) ? 1 : 0) - (input.down(Action::Up) ? 1 : 0);
    if (dx != 0) facing_left_ = dx < 0;

    const math::Coord speed = math::pixels_to_coord(kSpeedPixelsPerUpdate);

    // Move one axis at a time; a move that ends inside solid tiles is undone.
    if (dx != 0) {
        const math::Coord previous = x_;
        x_ += dx * speed;
        clamp_to_world();
        if (map_.tilemap.any_cell_with(hero_box(), CollisionType::Solid)) x_ = previous;
    }
    if (dy != 0) {
        const math::Coord previous = y_;
        y_ += dy * speed;
        clamp_to_world();
        if (map_.tilemap.any_cell_with(hero_box(), CollisionType::Solid)) y_ = previous;
    }

    if (map_.tilemap.any_cell_with(hero_box(), CollisionType::Hazard)) {
        ++hazard_hits_;
        reset_to_spawn();
    }

    player_.play((dx != 0 || dy != 0) ? walk_ : idle_);
    player_.update();

    const math::Rect box = hero_box();
    camera_.follow(box.x + box.w / 2, box.y + box.h / 2);
}

void ScrollScene::render(Image& target, const FrameInfo& info) {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();

    for (const BackgroundLayer& layer : map_.backgrounds) {
        draw_background(target, layer, cam_x);
    }
    map_.tilemap.draw(target, map_.tileset, cam_x, cam_y, ticks_);

    hero_.sheet.draw_cell(target, player_.cell(), math::coord_to_pixels(x_) - cam_x,
                          math::coord_to_pixels(y_) - cam_y, facing_left_);

    if (debug_on_) draw_debug(target, info);
}

void ScrollScene::draw_debug(Image& target, const FrameInfo& info) const {
    const int cam_x = camera_.x();
    const int cam_y = camera_.y();
    const int tile = map_.tilemap.tile_size();

    // Solid cells in view, outlined in red.
    const Color solid_outline{255, 80, 80, 255};
    const int first_cx = std::max(0, cam_x / tile);
    const int first_cy = std::max(0, cam_y / tile);
    const int last_cx = std::min(map_.tilemap.width() - 1, (cam_x + target.width() - 1) / tile);
    const int last_cy = std::min(map_.tilemap.height() - 1, (cam_y + target.height() - 1) / tile);
    for (int cy = first_cy; cy <= last_cy; ++cy) {
        for (int cx = first_cx; cx <= last_cx; ++cx) {
            if (map_.tilemap.collision_at(cx, cy) == CollisionType::Solid) {
                draw_frame(target, math::Rect{cx * tile - cam_x, cy * tile - cam_y, tile, tile}, solid_outline);
            }
        }
    }

    // Hero collision box in green.
    const math::Rect box = hero_box();
    draw_frame(target, math::Rect{box.x - cam_x, box.y - cam_y, box.w, box.h}, Color{80, 255, 120, 255});

    // Text lines with a black shadow.
    const std::string lines[] = {
        std::format("FPS {:.0f}", info.fps),
        std::format("HERO {} {}", box.x, box.y),
        std::format("CAM {} {}", cam_x, cam_y),
        std::format("TICK {}", ticks_),
        std::format("HAZARD {}", hazard_hits_),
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
