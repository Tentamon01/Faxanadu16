#include "core/application.h"

#include <format>

#include "core/log.h"
#include "core/scene_stack.h"
#include "core/timing.h"
#include "gfx/image.h"
#include "input/input_state.h"
#include "platform/interfaces/platform.h"
#include "resources/image_io.h"

namespace fax {

Application::Application(const EngineConfig& config, Platform& platform)
    : config_(config), platform_(platform) {}

int Application::run(std::unique_ptr<Scene> initial_scene, const RunOptions& options) {
    SceneStack stack;
    stack.push(std::move(initial_scene));
    if (stack.empty()) {
        log::error("no initial scene given");
        return 1;
    }

    Image framebuffer(config_.render.internal_width, config_.render.internal_height);
    FixedStepClock clock(config_.timing.logic_hz, config_.timing.max_catchup_steps);
    InputTracker input;
    double last_time = platform_.now_seconds();
    int frames = 0;
    bool quit = false;
    long long logic_ticks = 0;
    double fps = 0.0;
    double fps_window_start = last_time;
    int fps_window_frames = 0;

    log::info(std::format("running: {}x{} internal, {} Hz logic",
                          config_.render.internal_width, config_.render.internal_height,
                          config_.timing.logic_hz));

    while (!quit && !stack.empty()) {
        if (!platform_.pump_events()) break;

        const double now = platform_.now_seconds();
        const double elapsed = now - last_time;
        last_time = now;

        input.sample(platform_.held_actions());

        const int steps = clock.advance(elapsed);
        for (int i = 0; i < steps && !stack.empty(); ++i) {
            SceneCommands commands;
            stack.top()->update(input.consume_update(), commands);
            ++logic_ticks;
            if (stack.apply(commands)) {
                quit = true;
                break;
            }
        }
        if (quit || stack.empty()) break;

        framebuffer.fill(Color{0, 0, 0, 255});
        stack.top()->render(framebuffer, FrameInfo{fps, logic_ticks});
        platform_.present(framebuffer);

        ++frames;
        ++fps_window_frames;
        const double window = now - fps_window_start;
        if (window >= 0.5) {
            fps = fps_window_frames / window;
            fps_window_frames = 0;
            fps_window_start = now;
        }
        if (options.max_frames > 0 && frames >= options.max_frames) break;
    }

    if (!options.screenshot_path.empty()) {
        std::string error;
        if (!save_png(options.screenshot_path, framebuffer, error)) {
            log::error(error);
            return 1;
        }
        log::info(std::format("screenshot written: {}", options.screenshot_path));
    }

    log::info(std::format("stopped after {} frames", frames));
    return 0;
}

}  // namespace fax
