#pragma once

#include <string>

#include <SDL3/SDL.h>

#include "platform/interfaces/platform.h"

namespace fax {

// PC implementation of Platform using SDL3 for the window, keyboard, and
// presentation. The only engine-side file that includes SDL headers.
class SdlPlatform final : public Platform {
public:
    struct Options {
        std::string title;
        int window_width = 1280;
        int window_height = 720;
        bool resizable = true;
        bool fullscreen = false;
        int source_width = 384;   // internal framebuffer size
        int source_height = 216;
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

private:
    SDL_Window* window_ = nullptr;
    SDL_Renderer* renderer_ = nullptr;
    SDL_Texture* texture_ = nullptr;
    int source_width_ = 0;
    int source_height_ = 0;
};

}  // namespace fax
