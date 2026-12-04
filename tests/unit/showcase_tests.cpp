#include <string>

#include "gfx/palette.h"
#include "resources/content_loader.h"
#include "resources/image_io.h"
#include "test_framework.h"

using namespace fax;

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
