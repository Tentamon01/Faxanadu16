// The game interface: font, wrapping, panels, icons and the pictures items point at.
#include <string>
#include <vector>

#include "combat/battle.h"
#include "gfx/draw.h"
#include "gfx/ui.h"
#include "resources/content_loader.h"
#include "test_framework.h"
#include "world/area_walker.h"

using namespace fax;

namespace {

constexpr const char* kUi = "content/world/ui";

bool any_opaque(const Image& image, const math::Rect& area) {
    for (int y = area.y; y < area.bottom(); ++y) {
        for (int x = area.x; x < area.right(); ++x) {
            if (image.get(x, y).a >= 128) return true;
        }
    }
    return false;
}

}  // namespace

FAX_TEST(ui_text_is_as_wide_as_its_letters) {
    FAX_CHECK(ui::text_width("") == 0);
    FAX_CHECK(ui::text_width("A") == 5);
    FAX_CHECK(ui::text_width("l") == 2);
    FAX_CHECK(ui::text_width("AA") == 11);  // one pixel between letters
    FAX_CHECK(ui::text_width("A A") == 15);
    FAX_CHECK(ui::text_width("il") < ui::text_width("MW"));
}

FAX_TEST(ui_every_letter_and_sign_used_in_speech_has_a_shape) {
    const std::string characters =
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,:;!?'\"-+=/()%<>";
    for (const char c : characters) {
        Image image(8, 12);
        ui::draw_text(image, 0, 0, std::string(1, c), Color{255, 255, 255, 255});
        FAX_CHECK(any_opaque(image, math::Rect{0, 0, image.width(), image.height()}));
    }
}

FAX_TEST(ui_text_has_a_drop_shadow) {
    Image image(8, 12);
    ui::draw_text(image, 0, 0, "I", Color{200, 100, 50, 255});
    FAX_CHECK((image.get(0, 0) == Color{200, 100, 50, 255}));
    FAX_CHECK((image.get(3, 1) == Color{8, 6, 16, 255}));  // below and right of the top stroke
    FAX_CHECK(image.get(5, 5).a == 0);
}

FAX_TEST(ui_wrap_keeps_to_the_width_and_loses_nothing) {
    const std::string text = "Take the forest path to the root caves. Find what fouls the water.";
    const std::vector<std::string> lines = ui::wrap(text, 90);
    FAX_CHECK(lines.size() >= 3);
    std::string joined;
    for (const std::string& line : lines) {
        FAX_CHECK(ui::text_width(line) <= 90);
        joined += joined.empty() ? line : " " + line;
    }
    FAX_CHECK(joined == text);

    const std::vector<std::string> long_word = ui::wrap("WWWWWWWWWWWW", 30);
    FAX_CHECK(long_word.size() == 3);
    FAX_CHECK(long_word.front() == "WWWWW");
}

FAX_TEST(draw_blit_region_scales_mirrors_and_skips_see_through_pixels) {
    Image source(2, 1);
    source.set(0, 0, Color{10, 0, 0, 255});  // the second pixel stays transparent
    Image target(8, 4);
    target.fill(Color{1, 1, 1, 255});
    draw::blit_region(target, source, math::Rect{0, 0, 2, 1}, 0, 0, 2);
    FAX_CHECK(target.get(0, 0).r == 10 && target.get(1, 1).r == 10);
    FAX_CHECK(target.get(2, 0).r == 1);
    draw::blit_region(target, source, math::Rect{0, 0, 2, 1}, 4, 2, 1, true);
    FAX_CHECK(target.get(4, 2).r == 1 && target.get(5, 2).r == 10);
}

FAX_TEST(ui_art_loads_and_every_item_has_a_picture) {
    ui::Art art;
    std::string error;
    FAX_REQUIRE(load_ui_art(kUi, art, error));
    const int icons = art.icons.width() / ui::kIconSize;
    const int spells = art.spells.height() / ui::kSpellHeight;
    for (const char* path : {"content/world/rpg.json", "content/test/rpg/rpg.json"}) {
        RpgData rpg;
        FAX_REQUIRE(load_rpg_data(path, rpg, error));
        for (const ItemDef& item : rpg.items) {
            FAX_CHECK(item.icon != static_cast<int>(ui::Icon::Bag));  // the stand-in for "no picture"
            FAX_REQUIRE(item.icon < icons);
            FAX_CHECK(any_opaque(art.icons, math::Rect{item.icon * ui::kIconSize, 0, ui::kIconSize, ui::kIconSize}));
            if (item.category == ItemCategory::Magic) FAX_CHECK(item.shot < spells);
        }
    }
}

FAX_TEST(ui_art_reports_a_missing_picture) {
    ui::Art art;
    std::string error;
    FAX_CHECK(!load_ui_art("content/world/no_such_folder", art, error));
    FAX_CHECK(error.find("frame.png") != std::string::npos);
}

FAX_TEST(ui_panel_fills_its_rectangle_and_nothing_else) {
    ui::Art art;
    std::string error;
    FAX_REQUIRE(load_ui_art(kUi, art, error));
    Image target(80, 48);
    ui::panel(target, math::Rect{10, 8, 53, 30}, art);
    FAX_CHECK(target.get(36, 23).a == 255);  // the field
    FAX_CHECK(any_opaque(target, math::Rect{10, 8, 8, 8}) && any_opaque(target, math::Rect{55, 30, 8, 8}));
    FAX_CHECK(!any_opaque(target, math::Rect{0, 0, 80, 8}));
    FAX_CHECK(!any_opaque(target, math::Rect{63, 0, 17, 48}));
    FAX_CHECK(!any_opaque(target, math::Rect{0, 38, 80, 10}));
}

FAX_TEST(ui_fade_in_goes_from_nothing_to_the_whole_picture) {
    Image overlay(2, 1);
    overlay.set(0, 0, Color{200, 200, 200, 255});  // the second pixel stays transparent
    Image target(2, 1);
    target.fill(Color{100, 100, 100, 255});
    ui::fade_in(target, overlay, 0, 0, 0);
    FAX_CHECK(target.get(0, 0).r == 100);
    ui::fade_in(target, overlay, 0, 0, 128);
    FAX_CHECK(target.get(0, 0).r == 150);
    ui::fade_in(target, overlay, 0, 0, 256);
    FAX_CHECK(target.get(0, 0).r == 200 && target.get(1, 0).r == 100);
}

FAX_TEST(battle_a_spell_takes_its_picture_from_the_equipped_magic) {
    RpgData rpg;
    AreaWalker walker{PlayerTuning{}};
    std::string error;
    FAX_REQUIRE(load_rpg_data("content/world/rpg.json", rpg, error));
    FAX_REQUIRE(walker.start("content/world/maps/town.json", error));
    Character hero(rpg);
    hero.gold = 1000;
    FAX_REQUIRE(hero.buy(rpg, "flame") == TradeResult::Ok);
    FAX_REQUIRE(hero.equip(rpg, "flame"));
    Battle battle;
    battle.enter(walker.map_path(), walker.map());
    battle.update(InputState{action_bit(Action::Magic), action_bit(Action::Magic)}, walker.map().tilemap,
                  walker.mutable_player(), hero, rpg, 24);
    for (int i = 0; i < Battle::kCastRelease; ++i) {  // the spell leaves the hand partway into the cast
        battle.update(InputState{}, walker.map().tilemap, walker.mutable_player(), hero, rpg, 24);
    }
    FAX_REQUIRE(battle.projectiles().size() == 1);
    FAX_CHECK(battle.projectiles().front().shot == rpg.find("flame")->shot);
    FAX_CHECK(rpg.find("flame")->shot != rpg.find("spark")->shot);
}
