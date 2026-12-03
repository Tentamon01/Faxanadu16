#include "scenes/showcase_scene.h"

#include <algorithm>
#include <initializer_list>
#include <stdexcept>

#include "gfx/ui.h"
#include "resources/image_io.h"
#include "world/background.h"

namespace fax::game {

namespace {

constexpr int kGround = 184;  // screen row of the floor surface
constexpr int kBuildingX = 6;
constexpr int kObjectX = 230;  // centre
constexpr int kEnemyX = 340;   // centre
constexpr int kTile = 16;

Image load_image(const std::string& path) {
    Image image;
    std::string error;
    if (!load_png(path, image, error)) throw std::runtime_error(error);
    return image;
}

void load_sheet(const std::string& path, SpriteSheetAsset& out) {
    std::string error;
    if (!load_spritesheet_asset(path, out, error)) throw std::runtime_error(error);
}

// Draws part of an image, skipping transparent pixels.
void cutout(Image& target, const Image& image, const math::Rect& source, int x, int y) {
    for (int row = 0; row < source.h; ++row) {
        for (int col = 0; col < source.w; ++col) {
            const Color c = image.get(source.x + col, source.y + row);
            if (c.a != 0) target.set(x + col, y + row, c);
        }
    }
}

}  // namespace

void ShowcaseScene::Actor::play(const char* clip, const char* fallback) {
    const AnimationClip* found = art.animations.find(clip);
    anim.play(found ? found : art.animations.find(fallback));
}

void ShowcaseScene::load_set(ArtSet& set, bool old_art) {
    const std::string root = old_art ? "content/test/assets/" : "content/showcase/";
    const auto layer = [&root](const char* file, int num, int den, int y, int drift = 0) {
        return Layer{load_image(root + file), num, den, y, drift};
    };
    if (old_art) {
        // The map's layer heights, moved down so the floor matches this scene.
        set.layers = {layer("sky.png", 0, 1, 0), layer("mountains.png", 1, 8, 72),
                      layer("forest.png", 1, 5, 120), layer("hills.png", 1, 3, 56)};
        set.building = load_image(root + "shop.png");
        set.ground = load_image(root + "tiles.png");
        set.object = load_image(root + "campfire.png");
        set.object_frame_width = 24;
        load_sheet("content/test/spritesheets/hero.json", set.hero.art);
        load_sheet("content/test/spritesheets/grunt.json", set.enemy.art);
        set.hero.half_width = 16;
        set.enemy.half_width = 12;
    } else {
        set.layers = {layer("sky.png", 0, 1, 0),       layer("clouds.png", 1, 16, 14, 10),
                      layer("peaks.png", 1, 10, 62),   layer("ridge.png", 1, 6, 72),
                      layer("woods.png", 1, 3, 106)};
        set.front = layer("front.png", 5, 4, 192);
        set.building = load_image(root + "building.png");
        set.ground = load_image(root + "ground.png");
        set.object = load_image(root + "brazier.png");
        set.object_frame_width = 32;
        load_sheet(root + "hero.json", set.hero.art);
        load_sheet(root + "enemy.json", set.enemy.art);
        set.hero.half_width = 26;
        set.enemy.half_width = 22;
    }
    set.hero.play("idle", "idle");
    set.enemy.play("idle", "move");
}

ShowcaseScene::ShowcaseScene(bool start_with_old_art) : show_old_(start_with_old_art) {
    load_set(new_, false);
    load_set(old_, true);
}

void ShowcaseScene::update(const InputState& input, SceneCommands&) {
    ++ticks_;
    if (input.just_pressed(Action::Select)) show_old_ = !show_old_;

    const int direction = (input.down(Action::Right) ? 1 : 0) - (input.down(Action::Left) ? 1 : 0);

    for (ArtSet* set : {&new_, &old_}) {
        // One-shot clips run to their end before idle or walk can take over.
        const auto busy = [](const Actor& a) {
            return a.anim.clip() && !a.anim.clip()->loop && !a.anim.finished();
        };
        Actor& hero = set->hero;
        if (input.just_pressed(Action::Magic)) {
            hero.play("hurt", "idle");
        } else if (input.just_pressed(Action::Attack) && !busy(hero)) {
            hero.play("attack", "idle");
        } else if (!busy(hero)) {
            hero.play(direction != 0 ? "walk" : "idle", "idle");
        }
        Actor& enemy = set->enemy;
        if (input.just_pressed(Action::Item)) {
            enemy.play("hurt", "attack");
        } else if (input.just_pressed(Action::Jump) && !busy(enemy)) {
            enemy.play("attack", "move");
        } else if (!busy(enemy)) {
            enemy.play("idle", "move");
        }
        hero.anim.update();
        enemy.anim.update();
    }

    if (direction != 0) {
        hero_left_ = direction < 0;
        hero_x_ = std::clamp(hero_x_ + direction, 60, 520);
    }
}

void ShowcaseScene::draw_ground(Image& target, const ArtSet& set) const {
    const int camera = std::max(0, hero_x_ - 262);
    const bool old_art = &set == &old_;
    for (int column = camera / kTile; column * kTile - camera < target.width(); ++column) {
        const int x = column * kTile - camera;
        for (int row = 0; kGround + row * kTile < target.height(); ++row) {
            int tile;
            if (old_art) {
                tile = row == 0 ? 1 : 2;
            } else if (row == 0) {
                tile = (column * 7 / 3) % 4;  // surface variants
            } else {
                tile = 4 + ((row - 1) % 2) * 2 + column % 2;  // 2x2 rubble block
            }
            const int per_row = set.ground.width() / kTile;
            cutout(target, set.ground,
                   math::Rect{(tile % per_row) * kTile, (tile / per_row) * kTile, kTile, kTile}, x,
                   kGround + row * kTile);
        }
    }
}

void ShowcaseScene::render(Image& target, const FrameInfo&) {
    const ArtSet& set = show_old_ ? old_ : new_;
    const int camera = std::max(0, hero_x_ - 262);

    const auto draw_layer = [&](const Layer& l) {
        if (l.image.empty()) return;
        const long long offset = static_cast<long long>(camera) * l.parallax_num / l.parallax_den +
                                 (l.drift_ticks > 0 ? ticks_ / l.drift_ticks : 0);
        draw_background(target, BackgroundLayer{l.image, 1, 1, true, l.y}, static_cast<int>(offset));
    };
    for (const Layer& l : set.layers) draw_layer(l);

    cutout(target, set.building, math::Rect{0, 0, set.building.width(), set.building.height()},
           kBuildingX - camera, kGround - set.building.height());
    draw_ground(target, set);

    const int frames = set.object.width() / set.object_frame_width;
    const int frame = static_cast<int>((ticks_ / (show_old_ ? 7 : 6)) % frames);
    cutout(target, set.object,
           math::Rect{frame * set.object_frame_width, 0, set.object_frame_width, set.object.height()},
           kObjectX - set.object_frame_width / 2 - camera, kGround - set.object.height());

    const auto draw_actor = [&](const Actor& a, int centre, bool left) {
        const int w = a.art.sheet.cell_width();
        const int x = centre - (left ? w - a.half_width : a.half_width) - camera;
        a.art.sheet.draw_cell(target, a.anim.cell(), x, kGround - a.art.sheet.cell_height(), left);
    };
    draw_actor(set.enemy, kEnemyX, true);
    draw_actor(set.hero, hero_x_, hero_left_);

    draw_layer(set.front);
    ui::draw_text(target, 6, 5, show_old_ ? "CURRENT ART" : "TEST ART", Color{255, 214, 110, 255});
}

}  // namespace fax::game
