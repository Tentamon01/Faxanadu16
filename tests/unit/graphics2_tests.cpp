#include <string>

#include "anim/animation.h"
#include "debug/debug_text.h"
#include "gfx/camera.h"
#include "gfx/palette.h"
#include "gfx/spritesheet.h"
#include "gfx/tileset.h"
#include "test_framework.h"
#include "world/background.h"
#include "world/tilemap.h"

using namespace fax;

namespace {

// 2x2 RGBA image: red, green / transparent, blue.
Image make_quad() {
    Image image(2, 2);
    image.set(0, 0, Color{255, 0, 0, 255});
    image.set(1, 0, Color{0, 255, 0, 255});
    image.set(0, 1, Color{0, 0, 0, 0});
    image.set(1, 1, Color{0, 0, 255, 255});
    return image;
}

}  // namespace

// ---- Palette and indexed images -------------------------------------------

FAX_TEST(palette_maps_colours_and_transparency) {
    IndexedImage indexed;
    Palette palette;
    std::string error;
    FAX_CHECK(indexed_from_rgba(make_quad(), indexed, palette, error));
    FAX_CHECK(indexed.index_at(0, 0) == 1);
    FAX_CHECK(indexed.index_at(1, 0) == 2);
    FAX_CHECK(indexed.index_at(0, 1) == 0);  // transparent
    FAX_CHECK(indexed.index_at(1, 1) == 3);
    FAX_CHECK((palette.colors[1] == Color{255, 0, 0, 255}));
    FAX_CHECK((palette.colors[3] == Color{0, 0, 255, 255}));
}

FAX_TEST(palette_reuses_entries_for_repeated_colours) {
    Image image(4, 1);
    image.fill(Color{10, 20, 30, 255});
    IndexedImage indexed;
    Palette palette;
    std::string error;
    FAX_CHECK(indexed_from_rgba(image, indexed, palette, error));
    FAX_CHECK(indexed.index_at(3, 0) == 1);
    FAX_CHECK(indexed.index_at(0, 0) == 1);
}

FAX_TEST(palette_rejects_more_than_fifteen_opaque_colours) {
    Image image(16, 1);
    for (int x = 0; x < 16; ++x) {
        image.set(x, 0, Color{static_cast<std::uint8_t>(x * 10), 0, 0, 255});
    }
    IndexedImage indexed;
    Palette palette;
    std::string error;
    FAX_CHECK(!indexed_from_rgba(image, indexed, palette, error));
    FAX_CHECK(error.find("more than 15 opaque colours") != std::string::npos);
}

// ---- Sprite sheets ----------------------------------------------------------

FAX_TEST(spritesheet_cells_are_numbered_row_major) {
    IndexedImage indexed(8, 4);  // 2 x 2 cells of 4x2 pixels
    SpriteSheet sheet(indexed, Palette{}, 4, 2);
    FAX_CHECK(sheet.columns() == 2 && sheet.rows() == 2);
    FAX_CHECK(sheet.cell_count() == 4);
    FAX_CHECK((sheet.cell_rect(0) == math::Rect{0, 0, 4, 2}));
    FAX_CHECK((sheet.cell_rect(1) == math::Rect{4, 0, 4, 2}));
    FAX_CHECK((sheet.cell_rect(2) == math::Rect{0, 2, 4, 2}));
    FAX_CHECK(sheet.cell_rect(4).empty());
    FAX_CHECK(sheet.cell_rect(-1).empty());
}

FAX_TEST(spritesheet_draws_cell_with_transparency_and_flip) {
    IndexedImage indexed;
    Palette palette;
    std::string error;
    FAX_CHECK(indexed_from_rgba(make_quad(), indexed, palette, error));
    SpriteSheet sheet(indexed, palette, 2, 2);

    Image target(4, 4);
    sheet.draw_cell(target, 0, 1, 1);
    FAX_CHECK((target.get(1, 1) == Color{255, 0, 0, 255}));
    FAX_CHECK((target.get(2, 1) == Color{0, 255, 0, 255}));
    FAX_CHECK((target.get(1, 2) == Color{0, 0, 0, 0}));  // transparent pixel left alone

    Image flipped(4, 4);
    sheet.draw_cell(flipped, 0, 0, 0, true);
    FAX_CHECK((flipped.get(0, 0) == Color{0, 255, 0, 255}));
    FAX_CHECK((flipped.get(1, 0) == Color{255, 0, 0, 255}));
}

FAX_TEST(spritesheet_can_flash_mirror_and_dissolve_a_cell) {
    IndexedImage indexed(4, 4);
    for (int y = 0; y < 4; ++y) {
        for (int x = 0; x < 4; ++x) indexed.set_index(x, y, 1);
    }
    indexed.set_index(0, 0, 2);
    Palette palette;
    palette.colors[1] = Color{100, 0, 0, 255};
    palette.colors[2] = Color{0, 100, 0, 255};
    SpriteSheet sheet(indexed, palette, 4, 4);

    Image target(4, 4);
    sheet.draw_cell_styled(target, 0, 0, 0, true, CellStyle{});  // plain, mirrored
    FAX_CHECK((target.get(3, 0) == Color{0, 100, 0, 255}));
    FAX_CHECK((target.get(0, 0) == Color{100, 0, 0, 255}));

    CellStyle flash;
    flash.mix = 256;
    sheet.draw_cell_styled(target, 0, 0, 0, false, flash);
    FAX_CHECK((target.get(0, 0) == Color{255, 255, 255, 255}));

    for (const int hidden : {0, 8, 16}) {
        Image dissolved(4, 4);
        CellStyle style;
        style.hidden = hidden;
        sheet.draw_cell_styled(dissolved, 0, 0, 0, false, style);
        int drawn = 0;
        for (int y = 0; y < 4; ++y) {
            for (int x = 0; x < 4; ++x) drawn += dissolved.get(x, y).a != 0 ? 1 : 0;
        }
        FAX_CHECK(drawn == 16 - hidden);
    }
}

// ---- Tilesets and animated tiles -------------------------------------------

FAX_TEST(tileset_resolves_animation_by_tick) {
    Tileset tileset(IndexedImage(32, 32), Palette{}, 16);
    TileAnimation water;
    water.tile = 5;
    water.frames = {5, 6, 7};
    water.ticks_per_frame = 10;
    tileset.add_animation(water);

    FAX_CHECK(tileset.resolve(5, 0) == 5);
    FAX_CHECK(tileset.resolve(5, 9) == 5);
    FAX_CHECK(tileset.resolve(5, 10) == 6);
    FAX_CHECK(tileset.resolve(5, 25) == 7);
    FAX_CHECK(tileset.resolve(5, 30) == 5);  // wraps
    FAX_CHECK(tileset.resolve(9, 30) == 9);  // not animated
}

FAX_TEST(tileset_tile_zero_draws_nothing) {
    IndexedImage indexed;
    Palette palette;
    std::string error;
    FAX_CHECK(indexed_from_rgba(make_quad(), indexed, palette, error));
    Tileset tileset(indexed, palette, 2);
    FAX_CHECK(tileset.tile_count() == 1);

    Image target(2, 2);
    tileset.draw_tile(target, 0, 0, 0);
    FAX_CHECK((target.get(0, 0) == Color{0, 0, 0, 0}));
}

// ---- Tilemap ----------------------------------------------------------------

namespace {
// 4x3 map of 16-pixel cells: solid floor on the bottom row, hazard at (1,1).
Tilemap make_small_map() {
    std::vector<std::uint16_t> tiles(12, 1);
    std::vector<std::uint8_t> collision(12, 0);
    for (int x = 0; x < 4; ++x) collision[2 * 4 + x] = static_cast<std::uint8_t>(CollisionType::Solid);
    collision[1 * 4 + 1] = static_cast<std::uint8_t>(CollisionType::Hazard);
    return Tilemap(4, 3, 16, tiles, collision);
}
}  // namespace

FAX_TEST(tilemap_collision_lookup_by_cell_and_pixel) {
    const Tilemap map = make_small_map();
    FAX_CHECK(map.collision_at(0, 2) == CollisionType::Solid);
    FAX_CHECK(map.collision_at(1, 1) == CollisionType::Hazard);
    FAX_CHECK(map.collision_at(9, 9) == CollisionType::None);   // outside the map
    FAX_CHECK(map.collision_at_pixel(17, 33) == CollisionType::Solid);
    FAX_CHECK(map.collision_at_pixel(-1, 0) == CollisionType::None);  // cell -1 is outside
}

FAX_TEST(tilemap_any_cell_with_covers_every_overlapped_cell) {
    const Tilemap map = make_small_map();
    // Box spanning the boundary between the hazard cell and the floor row.
    FAX_CHECK(map.any_cell_with(math::Rect{20, 30, 8, 8}, CollisionType::Solid));
    FAX_CHECK(!map.any_cell_with(math::Rect{0, 0, 8, 8}, CollisionType::Solid));
    FAX_CHECK(map.any_cell_with(math::Rect{20, 20, 4, 4}, CollisionType::Hazard));
    // Exactly touching the next cell does not overlap it.
    FAX_CHECK(!map.any_cell_with(math::Rect{0, 0, 16, 16}, CollisionType::Solid));
    FAX_CHECK(!map.any_cell_with(math::Rect{-20, 0, 8, 8}, CollisionType::Solid));
}

FAX_TEST(tilemap_draw_skips_tiles_outside_the_tileset) {
    // The map uses tile id 1, but this tileset holds only tile 0, so nothing is drawn.
    const Tilemap map = make_small_map();
    IndexedImage indexed(16, 16);
    indexed.set_index(0, 0, 1);
    Palette palette;
    palette.colors[1] = Color{200, 100, 50, 255};
    Tileset tileset(indexed, palette, 16);
    Image target(20, 20);
    map.draw(target, tileset, 0, 0, 0);
    FAX_CHECK((target.get(0, 0) == Color{0, 0, 0, 0}));
}

// ---- Camera -------------------------------------------------------------------

FAX_TEST(camera_dead_zone_holds_still_inside_the_zone) {
    Camera camera;
    camera.set_view_size(100, 100);
    camera.set_world_size(1000, 1000);
    camera.set_dead_zone(math::Rect{40, 40, 20, 20});
    camera.snap_to(200, 200);  // view x = 150, y = 150
    const int x0 = camera.x();
    camera.follow(200 + 5, 200 + 5);  // target at view (55, 55): inside the zone
    FAX_CHECK(camera.x() == x0);
}

FAX_TEST(camera_follows_when_target_leaves_the_zone) {
    Camera camera;
    camera.set_view_size(100, 100);
    camera.set_world_size(1000, 1000);
    camera.set_dead_zone(math::Rect{40, 40, 20, 20});
    camera.snap_to(200, 200);  // view origin (150, 150)
    camera.follow(150 + 90, 200);  // right of the zone (view x 90, zone ends at 59)
    FAX_CHECK(camera.x() == 150 + 90 - 59);
}

FAX_TEST(camera_clamps_to_world_edges) {
    Camera camera;
    camera.set_view_size(100, 100);
    camera.set_world_size(300, 200);
    camera.set_dead_zone(math::Rect{40, 40, 20, 20});
    camera.snap_to(0, 0);
    FAX_CHECK(camera.x() == 0 && camera.y() == 0);
    camera.follow(10000, 10000);
    FAX_CHECK(camera.x() == 200);  // 300 - 100
    FAX_CHECK(camera.y() == 100);  // 200 - 100
}

FAX_TEST(camera_pins_to_origin_when_world_is_smaller_than_view) {
    Camera camera;
    camera.set_view_size(384, 216);
    camera.set_world_size(100, 50);
    camera.snap_to(500, 500);
    FAX_CHECK(camera.x() == 0 && camera.y() == 0);
}

// ---- Animation ------------------------------------------------------------------

namespace {
AnimationClip make_clip(bool loop) {
    AnimationClip clip;
    clip.name = "test";
    clip.loop = loop;
    clip.frames = {AnimationFrame{0, 2}, AnimationFrame{1, 3}};
    return clip;
}
}  // namespace

FAX_TEST(animation_player_steps_through_frames_by_tick_counts) {
    AnimationSet set;
    set.add(make_clip(true));
    const AnimationClip* clip = set.find("test");
    FAX_CHECK(clip != nullptr);

    AnimationPlayer player;
    player.play(clip);
    FAX_CHECK(player.cell() == 0);
    player.update();
    FAX_CHECK(player.cell() == 0);
    player.update();
    FAX_CHECK(player.cell() == 1);  // frame 0 lasted 2 ticks
    player.update();
    player.update();
    FAX_CHECK(player.cell() == 1);
    player.update();
    FAX_CHECK(player.cell() == 0);  // looped after 3 more ticks
    FAX_CHECK(!player.finished());
}

FAX_TEST(animation_player_non_looping_clip_finishes_on_last_frame) {
    const AnimationClip clip = make_clip(false);
    AnimationPlayer player;
    player.play(&clip);
    for (int i = 0; i < 20; ++i) player.update();
    FAX_CHECK(player.finished());
    FAX_CHECK(player.cell() == 1);
}

FAX_TEST(animation_player_keeps_phase_when_the_same_clip_is_requested_again) {
    const AnimationClip clip = make_clip(true);
    AnimationPlayer player;
    player.play(&clip);
    player.update();
    player.update();  // now on frame 1
    player.play(&clip);
    FAX_CHECK(player.cell() == 1);
}

FAX_TEST(animation_player_without_clip_has_no_cell) {
    AnimationPlayer player;
    FAX_CHECK(player.cell() == -1);
    player.update();  // must not crash
}

// ---- Background parallax -----------------------------------------------------

FAX_TEST(background_wraps_horizontally_and_scrolls_at_parallax_rate) {
    BackgroundLayer layer;
    layer.image = Image(4, 1);
    layer.image.set(0, 0, Color{1, 0, 0, 255});
    layer.image.set(1, 0, Color{2, 0, 0, 255});
    layer.image.set(2, 0, Color{3, 0, 0, 255});
    layer.image.set(3, 0, Color{4, 0, 0, 255});
    layer.parallax_num = 1;
    layer.parallax_den = 2;  // half speed

    Image target(4, 1);
    draw_background(target, layer, 4);  // offset = 2
    FAX_CHECK(target.get(0, 0).r == 3);
    FAX_CHECK(target.get(1, 0).r == 4);
    FAX_CHECK(target.get(2, 0).r == 1);  // wrapped
}

FAX_TEST(background_transparent_pixels_keep_the_target) {
    BackgroundLayer layer;
    layer.image = Image(2, 1);
    layer.image.set(0, 0, Color{9, 9, 9, 255});
    layer.parallax_num = 0;  // fixed to the screen
    layer.repeat_x = false;

    Image target(4, 1);
    target.fill(Color{5, 5, 5, 255});
    draw_background(target, layer, 100);
    FAX_CHECK((target.get(0, 0) == Color{9, 9, 9, 255}));
    FAX_CHECK((target.get(1, 0) == Color{5, 5, 5, 255}));  // transparent image pixel keeps the target
}

// ---- Debug text -----------------------------------------------------------------

FAX_TEST(debug_text_width_and_drawing) {
    FAX_CHECK(debug::text_width("AB") == 8);
    Image target(10, 10);
    debug::draw_text(target, 0, 0, "I", Color{255, 255, 255, 255});
    // Top row of 'I' is "###".
    FAX_CHECK((target.get(0, 0) == Color{255, 255, 255, 255}));
    FAX_CHECK((target.get(1, 0) == Color{255, 255, 255, 255}));
    FAX_CHECK((target.get(1, 1) == Color{255, 255, 255, 255}));
    FAX_CHECK((target.get(0, 1) == Color{0, 0, 0, 0}));
}

FAX_TEST(camera_flips_a_whole_screen_when_the_target_leaves_it) {
    Camera camera;
    camera.set_view_size(100, 60);
    camera.set_world_size(450, 60);
    camera.snap_to_screen(30, 30);
    FAX_CHECK(camera.x() == 0);
    FAX_CHECK(!camera.flip_to(99, 30) && camera.x() == 0);   // still inside: nothing moves
    FAX_CHECK(camera.flip_to(100, 30) && camera.x() == 100);  // out at the right: the next screen, at once
    FAX_CHECK(!camera.flip_to(100, 30));
    FAX_CHECK(camera.flip_to(99, 30) && camera.x() == 0);     // and back
    camera.snap_to_screen(430, 30);
    FAX_CHECK(camera.x() == 350);                             // the last screen holds the end of the world
    FAX_CHECK(camera.flip_to(349, 30) && camera.x() == 250);
}

FAX_TEST(camera_pages_up_and_down_only_in_a_world_clearly_taller_than_the_view) {
    Camera low;
    low.set_view_size(100, 60);
    low.set_world_size(100, 70);  // hardly taller: shows the bottom and stays
    low.snap_to_screen(50, 30);
    FAX_CHECK(low.y() == 10 && !low.flip_to(50, 5) && low.y() == 10);
    Camera tall;
    tall.set_view_size(100, 60);
    tall.set_world_size(100, 200);
    tall.snap_to_screen(50, 30);
    FAX_CHECK(tall.y() == 0);
    FAX_CHECK(tall.flip_to(50, 60) && tall.y() == 60);
    FAX_CHECK(tall.flip_to(50, 59) && tall.y() == 0);
}

FAX_TEST(camera_can_glide_to_the_next_screen) {
    Camera camera;
    camera.set_view_size(100, 60);
    camera.set_world_size(450, 60);
    camera.snap_to_screen(30, 30);
    FAX_CHECK(camera.flip_to(100, 30, 10));
    FAX_CHECK(camera.sliding() && camera.x() == 0);          // starts where it was
    FAX_CHECK(camera.screen_rect().x == 100);                // heads for the next screen
    FAX_CHECK(!camera.flip_to(200, 30, 10));                 // no second flip while gliding
    for (int i = 0; i < 5; ++i) camera.tick();
    FAX_CHECK(camera.x() > 0 && camera.x() < 100);
    for (int i = 0; i < 5; ++i) camera.tick();
    FAX_CHECK(!camera.sliding() && camera.x() == 100);
}
