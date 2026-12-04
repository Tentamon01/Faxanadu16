#include <string>
#include <vector>

#include "gfx/image.h"
#include "gfx/palette.h"
#include "resources/content_loader.h"
#include "resources/image_io.h"
#include "test_framework.h"

using namespace fax;

namespace {

bool same_cell(const SpriteSheet& a, const SpriteSheet& b, int cell) {
    Image first(a.cell_width(), a.cell_height());
    Image second(a.cell_width(), a.cell_height());
    a.draw_cell(first, cell, 0, 0);
    b.draw_cell(second, cell, 0, 0);
    for (int y = 0; y < first.height(); ++y) {
        for (int x = 0; x < first.width(); ++x) {
            if (!(first.get(x, y) == second.get(x, y))) return false;
        }
    }
    return true;
}

bool blank(const SpriteSheet& sheet, int cell) {
    Image drawn(sheet.cell_width(), sheet.cell_height());
    const Image empty = drawn;
    sheet.draw_cell(drawn, cell, 0, 0);
    for (int y = 0; y < drawn.height(); ++y) {
        for (int x = 0; x < drawn.width(); ++x) {
            if (!(drawn.get(x, y) == empty.get(x, y))) return false;
        }
    }
    return true;
}

}  // namespace

// The candidate art must obey the same limits as production art.

FAX_TEST(showcase_images_stay_within_fifteen_colours) {
    for (const char* name : {"hero", "enemy", "building", "ground", "sky", "clouds", "peaks", "ridge", "woods",
                             "front", "hero_proportions", "brazier",
                             "layers/cloak",
                             "layers/arm_back_plate",
                             "layers/arm_back_leather",
                             "layers/body_plate",
                             "layers/body_leather",
                             "layers/head",
                             "layers/collar",
                             "layers/weapon_short_sword",
                             "layers/weapon_long_sword",
                             "layers/arm_front_plate",
                             "layers/arm_front_leather"}) {
        Image rgba;
        IndexedImage indexed;
        Palette palette;
        std::string error;
        FAX_CHECK(load_png(std::string("content/showcase/") + name + ".png", rgba, error));
        FAX_CHECK(indexed_from_rgba(rgba, indexed, palette, error));
    }
}

FAX_TEST(every_equipment_combination_composes_into_the_hero_sheet) {
    HeroLook look;
    std::string error;
    FAX_REQUIRE(load_hero_look("content/test/player/hero_look.json", look, error));
    for (const char* clip : {"idle", "run", "rise", "fall", "land", "climb", "attack", "hurt"}) {
        FAX_CHECK(look.base.animations.find(clip) != nullptr);
    }
    for (const char* weapon : {"short_sword", "long_sword"}) {
        for (const char* armor : {"", "leather_armor"}) {
            SpriteSheet sheet;
            FAX_REQUIRE(compose_hero_sheet(look, weapon, armor, sheet, error));
            FAX_CHECK(sheet.cell_count() == look.base.sheet.cell_count());
        }
    }
    FAX_CHECK(look.weapon("long_sword").reach > look.weapon("short_sword").reach);
    FAX_CHECK(look.armor_art("") == "plate");
}

FAX_TEST(world_hero_composes_every_equipment_combination_with_and_without_a_shield) {
    HeroLook look;
    std::string error;
    FAX_REQUIRE(load_hero_look("content/world/player/hero_look.json", look, error));
    for (const char* clip : {"idle", "run", "rise", "fall", "land", "climb", "attack", "hurt"}) {
        FAX_CHECK(look.base.animations.find(clip) != nullptr);
    }
    for (const char* weapon : {"short_sword", "long_sword"}) {
        for (const char* armor : {"", "leather_armor"}) {
            for (const char* shield : {"", "wood_shield"}) {
                SpriteSheet sheet;
                FAX_REQUIRE(compose_hero_sheet(look, weapon, armor, sheet, error, shield));
                FAX_CHECK(sheet.cell_count() == look.base.sheet.cell_count());
            }
        }
    }
    FAX_CHECK(look.armor_art("") == "tunic" && look.armor_art("leather_armor") == "leather");
    FAX_CHECK(look.anchor_y == look.base.sheet.cell_height() - 1);  // the soles stand on the floor
}

// The world hero holds the sword in the left hand: on the far side facing right, on the near side facing left.
FAX_TEST(world_hero_keeps_the_sword_in_the_same_hand_whichever_way_the_hero_faces) {
    HeroLook look;
    std::string error;
    FAX_REQUIRE(load_hero_look("content/world/player/hero_look.json", look, error));
    const auto place = [](const std::vector<std::string>& layers, const std::string& part) {
        for (std::size_t i = 0; i < layers.size(); ++i) {
            if (layers[i].find(part) != std::string::npos) return static_cast<int>(i);
        }
        return -1;
    };
    FAX_CHECK(place(look.layers, "weapon_") >= 0);
    FAX_CHECK(place(look.layers, "weapon_") < place(look.layers, "body_"));  // behind the body
    FAX_CHECK(place(look.layers_facing_left, "weapon_") > place(look.layers_facing_left, "body_"));

    for (const char* weapon : {"short_sword", "long_sword"}) {
        for (const char* armor : {"", "leather_armor"}) {
            SpriteSheet right;
            SpriteSheet left;
            FAX_REQUIRE(compose_hero_sheet(look, weapon, armor, right, error));
            FAX_REQUIRE(compose_hero_sheet(look, weapon, armor, left, error, {}, {.facing_left = true}));
            FAX_CHECK(left.cell_count() == right.cell_count());
            FAX_CHECK(!same_cell(right, left, 0));
        }
    }
}

// Put away, no weapon is in the hand, and each weapon still looks like itself on the body.
FAX_TEST(world_hero_sheathes_every_weapon_whichever_way_the_hero_faces) {
    HeroLook look;
    std::string error;
    FAX_REQUIRE(load_hero_look("content/world/player/hero_look.json", look, error));
    for (const auto* layers : {&look.layers_sheathed, &look.layers_sheathed_facing_left}) {
        FAX_CHECK(!layers->empty());
        for (const std::string& layer : *layers) FAX_CHECK(layer.find("weapon_") == std::string::npos);
    }
    for (const bool facing_left : {false, true}) {
        SpriteSheet drawn;
        SpriteSheet short_sword;
        SpriteSheet long_sword;
        const HeroView away{.facing_left = facing_left, .sheathed = true};
        FAX_REQUIRE(compose_hero_sheet(look, "short_sword", "", drawn, error, {}, {.facing_left = facing_left}));
        FAX_REQUIRE(compose_hero_sheet(look, "short_sword", "", short_sword, error, {}, away));
        FAX_REQUIRE(compose_hero_sheet(look, "long_sword", "leather_armor", long_sword, error, {}, away));
        FAX_REQUIRE(compose_hero_sheet(look, "long_sword", "", long_sword, error, {}, away));
        FAX_CHECK(short_sword.cell_count() == drawn.cell_count() && long_sword.cell_count() == drawn.cell_count());
        FAX_CHECK(!same_cell(drawn, short_sword, 0));
        FAX_CHECK(!same_cell(short_sword, long_sword, 0));
    }
}

// Slung on the back, a shield is not shown: carrying one does not change the picture.
FAX_TEST(world_hero_does_not_show_a_shield_slung_on_the_back) {
    HeroLook look;
    std::string error;
    FAX_REQUIRE(load_hero_look("content/world/player/hero_look.json", look, error));
    for (const HeroView view : {HeroView{}, HeroView{.facing_left = true}, HeroView{.sheathed = true},
                                HeroView{.facing_left = true, .sheathed = true},
                                HeroView{.sheathed = true, .from_behind = true}}) {
        SpriteSheet without;
        SpriteSheet with;
        FAX_REQUIRE(compose_hero_sheet(look, "short_sword", "", without, error, {}, view));
        FAX_REQUIRE(compose_hero_sheet(look, "short_sword", "", with, error, "wood_shield", view));
        for (int cell = 0; cell < without.cell_count(); ++cell) FAX_CHECK(same_cell(without, with, cell));
    }
}

// A ladder is part of the background, so the climbing hero is seen from behind: one view, whichever way
// the hero had been facing, that still shows what is worn.
FAX_TEST(world_hero_is_seen_from_behind_on_a_ladder) {
    HeroLook look;
    std::string error;
    FAX_REQUIRE(load_hero_look("content/world/player/hero_look.json", look, error));
    FAX_CHECK(!look.layers_from_behind.empty());
    const AnimationClip* climb = look.base.animations.find("climb");
    FAX_REQUIRE(climb != nullptr);
    FAX_CHECK(climb->frames.size() == 4);

    const HeroView behind{.sheathed = true, .from_behind = true};
    const HeroView behind_left{.facing_left = true, .sheathed = true, .from_behind = true};
    SpriteSheet short_sword;
    SpriteSheet turned;
    SpriteSheet long_sword;
    SpriteSheet leather;
    FAX_REQUIRE(compose_hero_sheet(look, "short_sword", "", short_sword, error, {}, behind));
    FAX_REQUIRE(compose_hero_sheet(look, "short_sword", "", turned, error, {}, behind_left));
    FAX_REQUIRE(compose_hero_sheet(look, "long_sword", "", long_sword, error, {}, behind));
    FAX_REQUIRE(compose_hero_sheet(look, "short_sword", "leather_armor", leather, error, {}, behind));
    FAX_CHECK(short_sword.cell_count() == look.base.sheet.cell_count());
    for (const auto& frame : climb->frames) {
        FAX_CHECK(!blank(short_sword, frame.cell));
        FAX_CHECK(same_cell(short_sword, turned, frame.cell));
        FAX_CHECK(!same_cell(short_sword, long_sword, frame.cell));
        FAX_CHECK(!same_cell(short_sword, leather, frame.cell));
    }
}

FAX_TEST(a_hero_without_art_of_its_own_for_a_view_looks_the_same_in_it) {
    HeroLook look;
    std::string error;
    FAX_REQUIRE(load_hero_look("content/test/player/hero_look.json", look, error));
    FAX_CHECK(look.layers_facing_left.empty() && look.layers_sheathed.empty() && look.layers_from_behind.empty());
    SpriteSheet drawn;
    FAX_REQUIRE(compose_hero_sheet(look, "short_sword", "", drawn, error));
    for (const HeroView view : {HeroView{.facing_left = true}, HeroView{.sheathed = true},
                                HeroView{.facing_left = true, .sheathed = true}, HeroView{.from_behind = true}}) {
        SpriteSheet other;
        FAX_REQUIRE(compose_hero_sheet(look, "short_sword", "", other, error, {}, view));
        for (int cell = 0; cell < drawn.cell_count(); ++cell) FAX_CHECK(same_cell(drawn, other, cell));
    }
}

FAX_TEST(showcase_sheets_have_the_expected_animations) {
    struct Expected {
        const char* sheet;
        const char* clip;
        std::size_t frames;
    };
    for (const Expected& e : {Expected{"hero", "idle", 4}, Expected{"hero", "walk", 8}, Expected{"hero", "attack", 6},
                              Expected{"hero", "hurt", 3}, Expected{"hero", "run", 8}, Expected{"hero", "jump", 3},
                              Expected{"enemy", "idle", 4}, Expected{"enemy", "walk", 6},
                              Expected{"enemy", "attack", 5}, Expected{"enemy", "hurt", 2},
                              Expected{"brazier", "burn", 8}}) {
        SpriteSheetAsset asset;
        std::string error;
        FAX_REQUIRE(load_spritesheet_asset(std::string("content/showcase/") + e.sheet + ".json", asset, error));
        const AnimationClip* clip = asset.animations.find(e.clip);
        FAX_REQUIRE(clip != nullptr);
        FAX_CHECK(clip->frames.size() == e.frames);
    }
}
