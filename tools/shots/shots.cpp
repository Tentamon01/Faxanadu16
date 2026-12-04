// Renders pictures of the world scene without a window, driving it with a script of key presses.
// Used to check art and screens. Run from the folder that holds content/.
//
//   faxanadu_shots <map.json> <step>...
//
// Steps, applied in order:
//   u d l r z x c v e     press once: up, down, left, right, jump, attack, magic, item, enter
//   U30 D30 L30 R30 J30   hold up, down, left, right or jump for that many ticks
//   _20                   wait 20 ticks
//   >picture.png          save what is on screen
#include <cstdlib>
#include <format>
#include <memory>
#include <stdexcept>
#include <string>

#include "core/log.h"
#include "core/scene_stack.h"
#include "gfx/image.h"
#include "resources/image_io.h"
#include "scenes/world_scene.h"

namespace {

constexpr int kWidth = 384;
constexpr int kHeight = 216;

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
        default: throw std::runtime_error(std::format("unknown key '{}'", key));
    }
}

}  // namespace

int main(int argc, char** argv) {
    if (argc < 3) {
        fax::log::error("usage: faxanadu_shots <map.json> <step>...");
        return 2;
    }
    try {
        fax::SceneStack stack;
        stack.push(std::make_unique<fax::game::WorldScene>(kWidth, kHeight, argv[1]));
        long long ticks = 0;
        const auto tick = [&](std::uint32_t held, std::uint32_t pressed) {
            fax::SceneCommands commands;
            stack.top()->update(fax::InputState{held, pressed}, commands);
            stack.apply(commands);
            ++ticks;
        };
        for (int i = 2; i < argc; ++i) {
            const std::string step = argv[i];
            if (step.empty()) continue;
            if (step[0] == '>') {
                fax::Image picture(kWidth, kHeight);
                picture.fill(fax::Color{0, 0, 0, 255});
                stack.top()->render(picture, fax::FrameInfo{0.0, ticks});
                std::string error;
                if (!fax::save_png(step.substr(1), picture, error)) throw std::runtime_error(error);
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
