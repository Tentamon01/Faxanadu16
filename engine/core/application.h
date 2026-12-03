#pragma once

#include <memory>
#include <string>

#include "core/config.h"
#include "core/scene.h"

namespace fax {

class Platform;

struct RunOptions {
    // If non-empty, the internal framebuffer is saved here when the run ends.
    std::string screenshot_path;
    // Stop after this many displayed frames. 0 means run until quit.
    int max_frames = 0;
};

// Owns the main loop: fixed-rate logic, then one render and present per frame.
class Application {
public:
    Application(const EngineConfig& config, Platform& platform);

    // Runs until a scene requests quit, the platform requests quit, the stack
    // empties, or max_frames is reached. Returns a process exit code.
    int run(std::unique_ptr<Scene> initial_scene, const RunOptions& options);

private:
    EngineConfig config_;
    Platform& platform_;
};

}  // namespace fax
