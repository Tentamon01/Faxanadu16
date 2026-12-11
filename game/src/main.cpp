// Faxanadu Enhanced – PC entry point (Milestone 1).
//
// Usage:
//   faxanadu.exe [--new] [--config <path>] [--map <map json>] [--screenshot <png path>] [--frames <n>]
//
// --screenshot with --frames runs a fixed number of frames, saves the internal
// framebuffer as a PNG, and exits. This is how rendering is verified without a display.

#include <cstdlib>
#include <format>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>

#include "core/application.h"
#include "core/config.h"
#include "core/log.h"
#include "platform/pc/sdl_platform.h"
#include "scenes/bestiary_scene.h"
#include "scenes/box_scene.h"
#include "scenes/combat_scene.h"
#include "scenes/pattern_scene.h"
#include "scenes/platformer_scene.h"
#include "scenes/scroll_scene.h"
#include "scenes/showcase_scene.h"
#include "scenes/world_scene.h"

namespace {

#ifdef __EMSCRIPTEN__
constexpr const char* kSavePath = "saves/save.json";   // "saves" is kept in the browser's storage
#else
constexpr const char* kSavePath = "config/save.json";
#endif

struct CommandLine {
    std::string config_path = "config/engine.json";
    std::string start_scene = "world";   // world | combat | platformer | scroll | pattern | box | bestiary | showcase[-old]
    std::string map = "content/world/maps/town.json";  // --map: where the world scene starts
    bool debug_overlay = false;          // --debug: start with the F1 overlay on
    bool new_game = false;               // --new: ignore the saved game (the church still writes a new one)
    fax::RunOptions run;
};

bool parse_arguments(int argc, char** argv, CommandLine& out) {
    for (int i = 1; i < argc; ++i) {
        const std::string_view arg = argv[i];
        const bool has_value = i + 1 < argc;
        if (arg == "--config" && has_value) {
            out.config_path = argv[++i];
        } else if (arg == "--scene" && has_value) {
            out.start_scene = argv[++i];
        } else if (arg == "--map" && has_value) {
            out.map = argv[++i];
        } else if (arg == "--new") {
            out.new_game = true;
        } else if (arg == "--debug") {
            out.debug_overlay = true;
        } else if (arg == "--screenshot" && has_value) {
            out.run.screenshot_path = argv[++i];
        } else if (arg == "--frames" && has_value) {
            out.run.max_frames = std::atoi(argv[++i]);
        } else {
            fax::log::error(std::format("unknown or incomplete argument: {}", arg));
            return false;
        }
    }
    return true;
}

}  // namespace

int main(int argc, char** argv) {
    CommandLine cli;
    if (!parse_arguments(argc, argv, cli)) {
        return 2;
    }

    fax::EngineConfig config;
    std::string error;
    if (!fax::load_engine_config(cli.config_path, config, error)) {
        fax::log::error(error);
        return 1;
    }

    try {
        fax::SdlPlatform::Options platform_options;
        platform_options.title = config.window.title;
        platform_options.window_width = config.window.width;
        platform_options.window_height = config.window.height;
        platform_options.resizable = config.window.resizable;
        platform_options.fullscreen = config.window.fullscreen;
        platform_options.source_width = config.render.internal_width;
        platform_options.source_height = config.render.internal_height;

#ifdef __EMSCRIPTEN__
        platform_options.bindings_path = "saves/keys.txt";   // "saves" is kept in the browser's storage
#else
        platform_options.bindings_path = "config/keys.txt";
#endif
        fax::SdlPlatform platform(platform_options);

        std::unique_ptr<fax::Scene> scene;
        if (cli.start_scene == "combat") {
            scene = std::make_unique<fax::game::CombatScene>(config.render.internal_width,
                                                             config.render.internal_height,
                                                             cli.debug_overlay);
        } else if (cli.start_scene == "platformer") {
            scene = std::make_unique<fax::game::PlatformerScene>(config.render.internal_width,
                                                                 config.render.internal_height,
                                                                 cli.debug_overlay);
        } else if (cli.start_scene == "scroll") {
            scene = std::make_unique<fax::game::ScrollScene>(config.render.internal_width,
                                                             config.render.internal_height,
                                                             cli.debug_overlay);
        } else if (cli.start_scene == "showcase" || cli.start_scene == "showcase-old") {
            scene = std::make_unique<fax::game::ShowcaseScene>(cli.start_scene == "showcase-old");
        } else if (cli.start_scene == "world") {
            scene = std::make_unique<fax::game::WorldScene>(config.render.internal_width,
                                                            config.render.internal_height, cli.map, &platform, &platform,
                                                            FAX_SOURCE_DIR, kSavePath, !cli.new_game);
        } else if (cli.start_scene == "bestiary") {
            scene = std::make_unique<fax::game::BestiaryScene>();
        } else if (cli.start_scene == "pattern") {
            scene = std::make_unique<fax::game::PatternScene>();
        } else if (cli.start_scene == "box") {
            scene = std::make_unique<fax::game::BoxScene>();
        } else {
            fax::log::error(std::format("unknown scene '{}' (use world, combat, platformer, scroll, pattern, box, bestiary, showcase or showcase-old)", cli.start_scene));
            return 2;
        }

        fax::Application app(config, platform);
        return app.run(std::move(scene), cli.run);
    } catch (const std::exception& e) {
        fax::log::error(e.what());
        return 1;
    }
}
