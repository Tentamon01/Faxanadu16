// Scenery: vertical parallax, lighting, particles and the map fields that ask for them.
#include <filesystem>
#include <fstream>
#include <string>

#include "gfx/lighting.h"
#include "gfx/particles.h"
#include "resources/content_loader.h"
#include "test_framework.h"
#include "world/background.h"

using namespace fax;
namespace fs = std::filesystem;

namespace {

// 1x4 image whose rows have red = 1..4.
Image column() {
    Image image(1, 4);
    for (int y = 0; y < 4; ++y) image.set(0, y, Color{static_cast<std::uint8_t>(y + 1), 0, 0, 255});
    return image;
}

std::string map_with(const std::string& extra) {
    const std::string tileset = fs::absolute("content/test/tilesets/field.json").generic_string();
    const std::string path = (fs::temp_directory_path() / "faxanadu_scenery.json").string();
    std::ofstream(path, std::ios::binary)
        << R"({"schema":"faxanadu.map","version":1,"tileset":")" << tileset
        << R"(","width":2,"height":1,"tiles":[1,1],"collision":[1,1])" << extra << "}";
    return path;
}

}  // namespace

FAX_TEST(background_scrolls_and_repeats_vertically_when_asked) {
    BackgroundLayer layer;
    layer.image = column();
    layer.parallax_y_num = 1;
    layer.parallax_y_den = 2;
    layer.repeat_y = true;

    Image target(1, 6);
    draw_background(target, layer, 0, 4);  // rises by 2
    FAX_CHECK(target.get(0, 0).r == 3);
    FAX_CHECK(target.get(0, 1).r == 4);
    FAX_CHECK(target.get(0, 2).r == 1);  // wrapped
    FAX_CHECK(target.get(0, 5).r == 4);
}

FAX_TEST(background_drifts_with_time) {
    BackgroundLayer layer;
    layer.image = Image(4, 1);
    for (int x = 0; x < 4; ++x) layer.image.set(x, 0, Color{static_cast<std::uint8_t>(x + 1), 0, 0, 255});
    layer.drift = 64;  // one pixel a tick

    Image target(4, 1);
    draw_background(target, layer, 0, 0, 1);
    FAX_CHECK(target.get(0, 0).r == 2);
}

FAX_TEST(an_adding_layer_brightens_what_is_behind_and_stops_at_white) {
    BackgroundLayer layer;
    layer.image = Image(3, 1);
    layer.image.set(0, 0, Color{10, 20, 30, 255});
    layer.image.set(1, 0, Color{200, 200, 200, 255});  // the third pixel stays transparent
    layer.repeat_x = false;
    layer.add = true;

    Image target(3, 1);
    target.fill(Color{100, 100, 100, 255});
    draw_background(target, layer, 0);
    FAX_CHECK(target.get(0, 0).r == 110);
    FAX_CHECK(target.get(0, 0).b == 130);
    FAX_CHECK(target.get(1, 0).g == 255);
    FAX_CHECK(target.get(2, 0).r == 100);
}

FAX_TEST(darkness_dims_the_picture_and_light_restores_it) {
    Image target(64, 8);
    target.fill(Color{100, 100, 100, 255});
    const std::vector<Light> lights{Light{4, 4, 24, Color{255, 255, 255, 255}, 0, 0}};
    apply_lighting(target, Color{64, 64, 64, 255}, lights, 0, 0, 0);
    FAX_CHECK(target.get(4, 4).r >= 100);  // under the light
    FAX_CHECK(target.get(63, 4).r < 40);   // far from it
    FAX_CHECK(target.get(63, 4).a == 255);
}

FAX_TEST(full_daylight_leaves_the_picture_alone) {
    Image target(8, 8);
    target.fill(Color{90, 60, 30, 255});
    apply_lighting(target, Color{255, 255, 255, 255}, {Light{4, 4, 8, Color{255, 0, 0, 255}, 0, 0}}, 0, 0, 0);
    FAX_CHECK((target.get(4, 4) == Color{90, 60, 30, 255}));
}

FAX_TEST(a_light_flickers_the_same_way_every_run) {
    const Light light{10, 20, 80, Color{255, 200, 100, 255}, 60, 0};
    bool changed = false;
    for (int t = 0; t < 200; ++t) {
        const int r = flickering_radius(light, t);
        FAX_CHECK(r >= 68 && r <= 92);
        FAX_CHECK(r == flickering_radius(light, t));
        changed = changed || r != 80;
    }
    FAX_CHECK(changed);
}

FAX_TEST(particles_expire_and_stay_within_their_limit) {
    Particles particles;
    math::Rng rng(7);
    burst(particles, rng, 10, 10, 1000, Color{255, 255, 255, 255}, Color{0, 0, 0, 255}, false);
    FAX_CHECK(particles.count() == Particles::kLimit);
    for (int i = 0; i < 40; ++i) particles.update();
    FAX_CHECK(particles.count() == 0);
}

FAX_TEST(ambience_fills_the_view_and_is_repeatable) {
    const auto run = [] {
        Ambience ambience;
        Particles particles;
        ambience.start({Weather::Fireflies, Weather::Leaves}, {Emitter{EmitterKind::Smoke, 50, 50, 0}}, 3);
        for (int i = 0; i < 200; ++i) {
            ambience.update(particles, math::Rect{0, 0, 384, 216});
            particles.update();
        }
        return particles.items();
    };
    const std::vector<Particle> first = run();
    const std::vector<Particle> second = run();
    FAX_CHECK(!first.empty());
    FAX_CHECK(first.size() == second.size());
    FAX_CHECK(first.back().x == second.back().x && first.back().y == second.back().y);
}

FAX_TEST(map_reads_its_scenery) {
    const std::string prop = fs::absolute("content/test/assets/campfire.png").generic_string();
    const std::string path = map_with(
        R"(,"ambient":[40,50,60],"lights":[{"x":8,"y":8,"radius":30,"color":[1,2,3],"flicker":10,"glow":20}])"
        R"(,"weather":["spores","dust"],"emitters":[{"kind":"drip","x":4,"y":0,"length":12}])"
        R"(,"props":[{"image":")" +
        prop + R"(","x":16,"floor":16,"frames":4,"ticks":6,"front":true}])");
    MapAsset map;
    std::string error;
    FAX_CHECK(load_map_asset(path, map, error));
    FAX_CHECK(map.ambient.g == 50);
    FAX_CHECK(map.lights.size() == 1 && map.lights[0].glow == 20 && map.lights[0].color.b == 3);
    FAX_CHECK(map.weather.size() == 2 && map.weather[1] == Weather::Dust);
    FAX_CHECK(map.emitters.size() == 1 && map.emitters[0].kind == EmitterKind::Drip);
    FAX_CHECK(map.props.size() == 1 && map.props[0].frames == 4 && map.props[0].front);
}

FAX_TEST(map_layers_may_ask_to_add_their_light) {
    const std::string image = fs::absolute("content/test/assets/campfire.png").generic_string();
    const auto layers = [&image](const char* blend) {
        return std::string(R"(,"backgrounds":[{"image":")") + image +
               R"(","parallax_num":1,"parallax_den":2,"blend":")" + blend + R"("}])";
    };
    MapAsset map;
    std::string error;
    FAX_CHECK(load_map_asset(map_with(layers("add")), map, error));
    FAX_CHECK(map.backgrounds.size() == 1 && map.backgrounds[0].add);
    MapAsset other;
    FAX_CHECK(!load_map_asset(map_with(layers("screen")), other, error));
    FAX_CHECK(error.find("backgrounds[0].blend") != std::string::npos);
}

FAX_TEST(map_rejects_broken_scenery) {
    const auto message = [](const std::string& extra) {
        MapAsset map;
        std::string error;
        FAX_CHECK(!load_map_asset(map_with(extra), map, error));
        return error;
    };
    FAX_CHECK(message(R"(,"ambient":[1,2])").find("ambient") != std::string::npos);
    FAX_CHECK(message(R"(,"weather":["hail"])").find("weather[0]") != std::string::npos);
    FAX_CHECK(message(R"(,"emitters":[{"kind":"fog","x":0,"y":0}])").find("emitters[0].kind") != std::string::npos);
    FAX_CHECK(message(R"(,"lights":[{"x":0,"y":0}])").find("lights[0]") != std::string::npos);
}

FAX_TEST(every_kind_of_weather_fills_the_view_with_specks) {
    for (const Weather kind : {Weather::Fireflies, Weather::Leaves, Weather::Spores, Weather::Dust, Weather::Snow,
                               Weather::Rain, Weather::Gusts, Weather::Motes}) {
        Ambience ambience;
        Particles particles;
        ambience.start({kind}, {}, 5);
        for (int i = 0; i < 240; ++i) {
            ambience.update(particles, math::Rect{0, 0, 384, 224});
            particles.update();
        }
        FAX_CHECK(particles.count() > 0);
    }
}
