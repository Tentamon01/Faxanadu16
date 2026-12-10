// Renders pictures of the world scene without a window, driving it with a script of key presses.
// Used to check art and screens. Run from the folder that holds content/.
//
//   faxanadu_shots <map.json> <step>...
//
// Steps, applied in order:
//   u d l r z x c v e s   press once: up, down, left, right, jump, attack, magic, item, enter, F2 (controls)
//   U30 D30 L30 R30 J30   hold up, down, left, right or jump for that many ticks
//   _20                   wait 20 ticks
//   >picture.png          save what is on screen
#include <format>
#include <memory>
#include <optional>
#include <stdexcept>
#include <string>
#include <utility>

#include "core/log.h"
#include "core/scene_stack.h"
#include "gfx/image.h"
#include "input/editor_input.h"
#include "input/key_bindings.h"
#include "resources/image_io.h"
#include "scenes/world_scene.h"

namespace {

constexpr int kWidth = 384;
constexpr int kHeight = 216;

// Stands in for the keyboard, so that the controls screen can be pictured. Keys show as numbers.
class NoKeyboard final : public fax::KeyboardSetup {
public:
    NoKeyboard() {
        for (int a = 0; a < fax::KeyBindings::kRebindable; ++a) {
            bindings_.set_default(static_cast<fax::Action>(a), 2 * a + 1, 2 * a + 2);
        }
    }
    const fax::KeyBindings& bindings() const override { return bindings_; }
    bool assign(fax::Action action, int slot, int key) override { return bindings_.assign(action, slot, key); }
    void reset_bindings() override {}
    void begin_capture() override {}
    std::optional<int> take_capture() override { return std::nullopt; }
    std::string key_name(int key) const override { return std::to_string(key); }

private:
    fax::KeyBindings bindings_;
};

fax::Action action_for(char key) {
    switch (key) {
        case 'u': case 'U': return fax::Action::Up;
        case 'd': case 'D': return fax::Action::Down;
        case 'l': case 'L': return fax::Action::Left;
        case 'r': case 'R': return fax::Action::Right;
        case 'z': case 'J': return fax::Action::Jump;
        case 'x': return fax::Action::Attack;
        case 'c': return fax::Action::Magic;
        case 'v': return fax::Action::Item;
        case 'e': return fax::Action::Start;
        case 'f': return fax::Action::Debug;
        case 's': return fax::Action::Setup;
        default: throw std::runtime_error(std::format("unknown key '{}'", key));
    }
}

// Stands in for the mouse: a step "@x,y" clicks there.
class Mouse final : public fax::EditorDevice {
public:
    void set_editing(bool) override {}
    fax::EditorInput take_editor_input() override { return std::exchange(next, {}); }
    fax::EditorInput next;
};

}  // namespace

int main(int argc, char** argv) {
    if (argc < 3) {
        fax::log::error("usage: faxanadu_shots <map.json> [--save <file>] <step>...");
        return 2;
    }
    // "--save <file>" right after the map lets the church write and read a book, to try saving.
    std::string save_path;
    int first_step = 2;
    if (std::string_view{argv[2]} == "--save" && argc > 3) {
        save_path = argv[3];
        first_step = 4;
    }
    try {
        NoKeyboard keyboard;
        Mouse mouse;
        fax::SceneStack stack;
        stack.push(std::make_unique<fax::game::WorldScene>(kWidth, kHeight, argv[1], &keyboard, &mouse, std::string{},
                                                          save_path));
        long long ticks = 0;
        const auto tick = [&](std::uint32_t held, std::uint32_t pressed) {
            fax::SceneCommands commands;
            stack.top()->update(fax::InputState{held, pressed}, commands);
            stack.apply(commands);
            ++ticks;
        };
        for (int i = first_step; i < argc; ++i) {
            const std::string step = argv[i];
            if (step.empty()) continue;
            if (step[0] == '>') {
                fax::Image picture(kWidth, kHeight);
                picture.fill(fax::Color{0, 0, 0, 255});
                stack.top()->render(picture, fax::FrameInfo{0.0, ticks});
                std::string error;
                if (!fax::save_png(step.substr(1), picture, error)) throw std::runtime_error(error);
            } else if (step[0] == '@') {
                const std::size_t comma = step.find(',');
                mouse.next = {.x = std::atoi(step.c_str() + 1),
                              .y = std::atoi(step.c_str() + comma + 1),
                              .clicked = true};
                tick(0, 0);
            } else if (step == "E") {
                tick(fax::action_bit(fax::Action::Editor), fax::action_bit(fax::Action::Editor));
                tick(0, 0);
            } else if (step[0] == '_') {
                for (int n = std::atoi(step.c_str() + 1); n > 0; --n) tick(0, 0);
            } else if (step.size() > 1) {
                const std::uint32_t bit = fax::action_bit(action_for(step[0]));
                const int length = std::atoi(step.c_str() + 1);
                for (int n = 0; n < length; ++n) tick(bit, n == 0 ? bit : 0);
                tick(0, 0);
            } else {
                const std::uint32_t bit = fax::action_bit(action_for(step[0]));
                tick(bit, bit);
                tick(0, 0);
            }
        }
        return 0;
    } catch (const std::exception& e) {
        fax::log::error(e.what());
        return 1;
    }
}
