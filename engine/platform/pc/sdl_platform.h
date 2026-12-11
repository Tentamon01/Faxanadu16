#pragma once

#include <optional>
#include <string>

#include <SDL3/SDL.h>

#include "input/editor_input.h"
#include "input/key_bindings.h"
#include "platform/interfaces/platform.h"

namespace fax {

// PC implementation of Platform using SDL3 for the window, keyboard, and
// presentation. The only engine-side file that includes SDL headers.
class SdlPlatform final : public Platform, public KeyboardSetup, public EditorDevice {
public:
    struct Options {
        std::string title;
        int window_width = 1280;
        int window_height = 720;
        bool resizable = true;
        bool fullscreen = false;
        int source_width = 384;   // internal framebuffer size
        int source_height = 224;
        std::string bindings_path;  // where changed keys are kept; empty: nowhere
    };

    // Throws std::runtime_error if SDL cannot initialise or create the window.
    explicit SdlPlatform(const Options& options);
    ~SdlPlatform() override;

    SdlPlatform(const SdlPlatform&) = delete;
    SdlPlatform& operator=(const SdlPlatform&) = delete;

    bool pump_events() override;
    std::uint32_t held_actions() const override;
    double now_seconds() const override;
    void present(const Image& frame) override;
    void set_fullscreen(bool enabled) override;
    bool fullscreen() const override;

    const KeyBindings& bindings() const override { return bindings_; }
    bool assign(Action action, int slot, int key) override;
    void reset_bindings() override;
    void begin_capture() override;
    std::optional<int> take_capture() override;
    std::string key_name(int key) const override;

    void set_editing(bool editing) override;
    EditorInput take_editor_input() override;

private:
    void save_bindings() const;
    void point(float window_x, float window_y);  // moves the editor's pointer

    bool editing_ = false;
    EditorInput editor_;

    KeyBindings bindings_;
    std::string bindings_path_;
    bool capturing_ = false;
    std::optional<int> captured_;
    double last_sync_ = 0.0;  // web build: when browser storage was last written
    int swallowed_ = 0;  // the captured key, ignored until it is let go
    SDL_Window* window_ = nullptr;
    SDL_Renderer* renderer_ = nullptr;
    SDL_Texture* texture_ = nullptr;
    int source_width_ = 0;
    int source_height_ = 0;
};

}  // namespace fax
