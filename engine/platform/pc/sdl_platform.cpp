#include "platform/pc/sdl_platform.h"

#ifdef __EMSCRIPTEN__
#include <emscripten.h>
#endif

#include <format>
#include <fstream>
#include <sstream>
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
    {Action::Setup,  {SDL_SCANCODE_F2,     SDL_SCANCODE_UNKNOWN}},
    {Action::Editor, {SDL_SCANCODE_F3,     SDL_SCANCODE_UNKNOWN}},
};

KeyBindings default_bindings() {
    KeyBindings bindings;
    for (const KeyBinding& binding : kKeyBindings) {
        bindings.set_default(binding.action, binding.keys[0], binding.keys[1]);
    }
    return bindings;
}

}  // namespace

SdlPlatform::SdlPlatform(const Options& options)
    : bindings_(default_bindings()),
      bindings_path_(options.bindings_path),
      source_width_(options.source_width),
      source_height_(options.source_height) {
    if (std::ifstream file{bindings_path_}) {
        std::ostringstream text;
        text << file.rdbuf();
        if (!bindings_.from_text(text.str())) log::error(bindings_path_ + " is not valid; using the default keys");
    }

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
#ifdef __EMSCRIPTEN__
    // The browser only runs its own work (drawing, input, storage) while this
    // program is suspended, so hand control back once per frame ...
    emscripten_sleep(0);
    // ... and write the saved game and key bindings to the browser's storage.
    const double seconds = now_seconds();
    if (seconds - last_sync_ >= 3.0) {
        last_sync_ = seconds;
        EM_ASM(if (Module.saveStorage) Module.saveStorage(););
    }
#endif
    SDL_Event event;
    while (SDL_PollEvent(&event)) {
        switch (event.type) {
            case SDL_EVENT_QUIT:
                keep_running = false;
                break;
            case SDL_EVENT_MOUSE_MOTION:
                point(event.motion.x, event.motion.y);
                break;
            case SDL_EVENT_MOUSE_BUTTON_DOWN:
            case SDL_EVENT_MOUSE_BUTTON_UP:
                point(event.button.x, event.button.y);
                if (event.button.button == SDL_BUTTON_LEFT) {
                    editor_.left_down = event.button.down;
                    editor_.clicked = editor_.clicked || event.button.down;
                } else if (event.button.button == SDL_BUTTON_RIGHT) {
                    editor_.right_clicked = editor_.right_clicked || event.button.down;
                }
                break;
            case SDL_EVENT_MOUSE_WHEEL:
                editor_.wheel += static_cast<int>(event.wheel.y);
                break;
            case SDL_EVENT_TEXT_INPUT:
                for (const char* c = event.text.text; editing_ && *c; ++c) {
                    if (*c >= 32 && *c < 127) editor_.typed += *c;
                }
                break;
            case SDL_EVENT_KEY_UP:
                if (event.key.scancode == swallowed_) swallowed_ = 0;
                break;
            case SDL_EVENT_KEY_DOWN:
                if (editing_) {
                    const SDL_Scancode key = event.key.scancode;
                    if (key == SDL_SCANCODE_BACKSPACE) editor_.backspace = true;
                    if (key == SDL_SCANCODE_RETURN || key == SDL_SCANCODE_KP_ENTER) editor_.enter = true;
                    if (!event.key.repeat) {
                        if (key == SDL_SCANCODE_ESCAPE || key == SDL_SCANCODE_F3) {
                            editor_.escape = true;
                            swallowed_ = static_cast<int>(key);  // closing must not open it again
                        }
                        if (key == SDL_SCANCODE_F11) set_fullscreen(!fullscreen());
                    }
                    break;
                }
                if (event.key.repeat) break;
                if (capturing_ && event.key.scancode != SDL_SCANCODE_F11) {
                    const bool back = event.key.scancode == SDL_SCANCODE_ESCAPE;
                    captured_ = back ? 0 : static_cast<int>(event.key.scancode);
                    swallowed_ = static_cast<int>(event.key.scancode);
                    capturing_ = false;
                } else if (event.key.scancode == SDL_SCANCODE_F11) {
                    set_fullscreen(!fullscreen());
                } else if (event.key.scancode == SDL_SCANCODE_ESCAPE) {
#ifndef __EMSCRIPTEN__
                    keep_running = false;   // a web page has nothing to close
#endif
                }
                break;
            default:
                break;
        }
    }
    return keep_running;
}

std::uint32_t SdlPlatform::held_actions() const {
    if (capturing_ || editing_) return 0;
    const bool* keys = SDL_GetKeyboardState(nullptr);
    std::uint32_t held = 0;
    for (const KeyBinding& binding : kKeyBindings) {
        for (int slot = 0; slot < KeyBindings::kSlots; ++slot) {
            const int key = bindings_.key(binding.action, slot);
            if (key != 0 && key != swallowed_ && keys[key]) held |= action_bit(binding.action);
        }
    }
    return held;
}

bool SdlPlatform::assign(Action action, int slot, int key) {
    // Keys the program itself answers to cannot be given away.
    if (key == SDL_SCANCODE_ESCAPE || key == SDL_SCANCODE_F11) return false;
    if (!bindings_.assign(action, slot, key)) return false;
    save_bindings();
    return true;
}

void SdlPlatform::reset_bindings() {
    bindings_ = default_bindings();
    save_bindings();
}

void SdlPlatform::begin_capture() {
    capturing_ = true;
    captured_.reset();
}

std::optional<int> SdlPlatform::take_capture() {
    const std::optional<int> key = captured_;
    captured_.reset();
    return key;
}

std::string SdlPlatform::key_name(int key) const {
    // The game's font has no brackets, backslash or backquote.
    switch (key) {
        case SDL_SCANCODE_LEFTBRACKET: return "Left bracket";
        case SDL_SCANCODE_RIGHTBRACKET: return "Right bracket";
        case SDL_SCANCODE_BACKSLASH: return "Backslash";
        case SDL_SCANCODE_GRAVE: return "Backquote";
        default: break;
    }
    const char* name = SDL_GetScancodeName(static_cast<SDL_Scancode>(key));
    return key != 0 && name && *name ? name : "-";
}

void SdlPlatform::save_bindings() const {
    if (bindings_path_.empty()) return;
    std::ofstream file(bindings_path_);
    file << bindings_.to_text();
    if (!file) log::error("could not save " + bindings_path_);
}

void SdlPlatform::set_editing(bool editing) {
    editing_ = editing;
    editor_ = EditorInput{.x = editor_.x, .y = editor_.y};
    if (editing) {
        SDL_StartTextInput(window_);
    } else {
        SDL_StopTextInput(window_);
    }
}

EditorInput SdlPlatform::take_editor_input() {
    EditorInput out = editor_;
    editor_ = EditorInput{.x = out.x, .y = out.y, .left_down = out.left_down};
    return out;
}

void SdlPlatform::point(float window_x, float window_y) {
    int width = 0;
    int height = 0;
    int pixels_w = 0;
    int pixels_h = 0;
    SDL_GetWindowSize(window_, &width, &height);
    SDL_GetWindowSizeInPixels(window_, &pixels_w, &pixels_h);
    const Viewport vp = compute_integer_viewport(pixels_w, pixels_h, source_width_, source_height_);
    if (width <= 0 || height <= 0 || vp.w <= 0 || vp.h <= 0) return;
    const float px = window_x * static_cast<float>(pixels_w) / static_cast<float>(width) - static_cast<float>(vp.x);
    const float py = window_y * static_cast<float>(pixels_h) / static_cast<float>(height) - static_cast<float>(vp.y);
    editor_.x = static_cast<int>(px * static_cast<float>(source_width_) / static_cast<float>(vp.w));
    editor_.y = static_cast<int>(py * static_cast<float>(source_height_) / static_cast<float>(vp.h));
    if (px < 0) editor_.x = -1;
    if (py < 0) editor_.y = -1;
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
