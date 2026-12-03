// Faxanadu Enhanced – PC entry point (Milestone 1).
//
// Usage:
//   faxanadu.exe [--config <path>] [--screenshot <png path>] [--frames <n>]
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
#include "scenes/pattern_scene.h"

namespace {

struct CommandLine {
    std::string config_path = "config/engine.json";
    fax::RunOptions run;
};

bool parse_arguments(int argc, char** argv, CommandLine& out) {
    for (int i = 1; i < argc; ++i) {
        const std::string_view arg = argv[i];
        const bool has_value = i + 1 < argc;
        if (arg == "--config" && has_value) {
            out.config_path = argv[++i];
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

        fax::SdlPlatform platform(platform_options);
        fax::Application app(config, platform);
        return app.run(std::make_unique<fax::game::PatternScene>(), cli.run);
    } catch (const std::exception& e) {
        fax::log::error(e.what());
        return 1;
    }
}
