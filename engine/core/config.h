#pragma once

#include <string>
#include <string_view>

namespace fax {

// Engine-level settings read from config/engine.json. Game-specific settings
// belong in their own content files, not here.
struct WindowConfig {
    int width = 1280;
    int height = 720;
    std::string title = "Faxanadu Enhanced";
    bool fullscreen = false;
    bool resizable = true;
};

struct RenderConfig {
    // Logical resolution of the framebuffer. Independent of the window size.
    int internal_width = 384;
    int internal_height = 224;   // 14 tiles: one screen of the world is 24 x 14 tiles
};

struct TimingConfig {
    int logic_hz = 60;
    // Upper bound on fixed updates per displayed frame (avoids a "spiral of death").
    int max_catchup_steps = 5;
};

struct DebugConfig {
    bool show_fps = false;
};

struct EngineConfig {
    WindowConfig window;
    RenderConfig render;
    TimingConfig timing;
    DebugConfig debug;
};

// Parses and validates engine.json text. On failure returns false and sets
// `error` to a message naming the offending field, e.g. "window.width: expected an integer".
bool parse_engine_config(std::string_view json_text, EngineConfig& out, std::string& error);

// Reads `path` and parses it. Errors include the file path.
bool load_engine_config(const std::string& path, EngineConfig& out, std::string& error);

}  // namespace fax
