#include "platform/pc/sdl_platform.h"

#include <format>
#include <stdexcept>

#include "core/log.h"
#include "gfx/image.h"
#include "gfx/integer_scale.h"
#include "input/input_state.h"

namespace fax {

namespace {

// Default keyboard bindings. Gamepad mapping comes with the input milestone.
struct KeyBinding {
    Action action;
    SDL_Scancode keys[2];
};

constexpr KeyBinding kKeyBindings[] = {
    {Action::Up,     {SDL_SCANCODE_UP,     SDL_SCANCODE_W}},
    {Action::Down,   {SDL_SCANCODE_DOWN,   SDL_SCANCODE_S}},
    {Action::Left,   {SDL_SCANCODE_LEFT,   SDL_SCANCODE_A}},
    {Action::Right,  {SDL_SCANCODE_RIGHT,  SDL_SCANCODE_D}},
    {Action::Jump,   {SDL_SCANCODE_Z,      SDL_SCANCODE_SPACE}},
    {Action::Attack, {SDL_SCANCODE_X,      SDL_SCANCODE_J}},
    {Action::Magic,  {SDL_SCANCODE_C,      SDL_SCANCODE_K}},
    {Action::Item,   {SDL_SCANCODE_V,      SDL_SCANCODE_L}},
    {Action::Start,  {SDL_SCANCODE_RETURN, SDL_SCANCODE_KP_ENTER}},
    {Action::Select, {SDL_SCANCODE_TAB,    SDL_SCANCODE_BACKSPACE}},
    {Action::Debug,  {SDL_SCANCODE_F1,     SDL_SCANCODE_GRAVE}},
};

}  // namespace

SdlPlatform::SdlPlatform(const Options& options)
    : source_width_(options.source_width), source_height_(options.source_height) {
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_EVENTS)) {
        throw std::runtime_error(std::format("SDL_Init failed: {}", SDL_GetError()));
    }

    SDL_WindowFlags flags = 0;
    if (options.resizable) flags |= SDL_WINDOW_RESIZABLE;
    window_ = SDL_CreateWindow(options.title.c_str(), options.window_width, options.window_height, flags);
    if (!window_) {
        const std::string message = std::format("SDL_CreateWindow failed: {}", SDL_GetError());
        SDL_Quit();
        throw std::runtime_error(message);
    }

    renderer_ = SDL_CreateRenderer(window_, nullptr);
    if (!renderer_) {
        const std::string message = std::format("SDL_CreateRenderer failed: {}", SDL_GetError());
        SDL_DestroyWindow(window_);
        SDL_Quit();
        throw std::runtime_error(message);
    }
    SDL_SetRenderVSync(renderer_, 1);

    // RGBA32 is byte order R, G, B, A in memory on any platform.
    texture_ = SDL_CreateTexture(renderer_, SDL_PIXELFORMAT_RGBA32, SDL_TEXTUREACCESS_STREAMING,
                                 source_width_, source_height_);
    if (!texture_) {
        const std::string message = std::format("SDL_CreateTexture failed: {}", SDL_GetError());
        SDL_DestroyRenderer(renderer_);
        SDL_DestroyWindow(window_);
        SDL_Quit();
        throw std::runtime_error(message);
    }
    // Nearest-neighbour sampling: pixel art must stay crisp.
    SDL_SetTextureScaleMode(texture_, SDL_SCALEMODE_NEAREST);

    if (options.fullscreen) set_fullscreen(true);

    log::info(std::format("SDL3 {} initialised", SDL_GetRevision()));
}

SdlPlatform::~SdlPlatform() {
    if (texture_) SDL_DestroyTexture(texture_);
    if (renderer_) SDL_DestroyRenderer(renderer_);
    if (window_) SDL_DestroyWindow(window_);
    SDL_Quit();
}

bool SdlPlatform::pump_events() {
    bool keep_running = true;
    SDL_Event event;
    while (SDL_PollEvent(&event)) {
        switch (event.type) {
            case SDL_EVENT_QUIT:
                keep_running = false;
                break;
            case SDL_EVENT_KEY_DOWN:
                if (event.key.repeat) break;
                if (event.key.scancode == SDL_SCANCODE_F11) {
                    set_fullscreen(!fullscreen());
                } else if (event.key.scancode == SDL_SCANCODE_ESCAPE) {
                    keep_running = false;
                }
                break;
            default:
                break;
        }
    }
    return keep_running;
}

std::uint32_t SdlPlatform::held_actions() const {
    const bool* keys = SDL_GetKeyboardState(nullptr);
    std::uint32_t held = 0;
    for (const KeyBinding& binding : kKeyBindings) {
        for (SDL_Scancode key : binding.keys) {
            if (keys[key]) {
                held |= action_bit(binding.action);
                break;
            }
        }
    }
    return held;
}

double SdlPlatform::now_seconds() const {
    return static_cast<double>(SDL_GetPerformanceCounter()) /
           static_cast<double>(SDL_GetPerformanceFrequency());
}

void SdlPlatform::present(const Image& frame) {
    if (frame.width() != source_width_ || frame.height() != source_height_) {
        log::error(std::format("present: frame is {}x{}, expected {}x{}", frame.width(), frame.height(),
                               source_width_, source_height_));
        return;
    }

    SDL_UpdateTexture(texture_, nullptr, frame.data(), frame.stride_bytes());

    int window_width = 0;
    int window_height = 0;
    SDL_GetWindowSizeInPixels(window_, &window_width, &window_height);
    const Viewport vp = compute_integer_viewport(window_width, window_height, source_width_, source_height_);

    SDL_SetRenderDrawColor(renderer_, 0, 0, 0, 255);
    SDL_RenderClear(renderer_);

    const SDL_FRect destination{static_cast<float>(vp.x), static_cast<float>(vp.y),
                                static_cast<float>(vp.w), static_cast<float>(vp.h)};
    SDL_RenderTexture(renderer_, texture_, nullptr, &destination);
    SDL_RenderPresent(renderer_);
}

void SdlPlatform::set_fullscreen(bool enabled) {
    SDL_SetWindowFullscreen(window_, enabled);
}

bool SdlPlatform::fullscreen() const {
    return (SDL_GetWindowFlags(window_) & SDL_WINDOW_FULLSCREEN) != 0;
}

}  // namespace fax
