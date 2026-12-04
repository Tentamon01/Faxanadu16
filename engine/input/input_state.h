#pragma once

#include <cstdint>

namespace fax {

// Logical game actions. Physical keys and buttons are mapped to these by the
// platform layer, so game code never reads a keyboard or pad directly.
enum class Action : std::uint8_t {
    Up,
    Down,
    Left,
    Right,
    Jump,
    Attack,
    Magic,
    Item,
    Start,
    Select,
    Debug,   // toggles the debug overlay (development builds)
    Setup,   // opens the controls screen
    Editor,  // opens the editor
    Count
};

constexpr std::uint32_t action_bit(Action action) {
    return 1u << static_cast<unsigned>(action);
}

// What one fixed logic update sees.
struct InputState {
    std::uint32_t held = 0;     // actions held down during this update
    std::uint32_t pressed = 0;  // actions that went down since the previous update

    bool down(Action action) const { return (held & action_bit(action)) != 0; }
    bool just_pressed(Action action) const { return (pressed & action_bit(action)) != 0; }
};

// Turns per-frame "held" samples into per-update input.
// Presses are kept until a fixed update consumes them, so a press that starts
// and ends between two updates (possible at high display refresh rates) is not lost.
class InputTracker {
public:
    // Call once per displayed frame with the actions held right now.
    void sample(std::uint32_t held) {
        pending_pressed_ |= held & ~previous_held_;
        previous_held_ = held;
        held_ = held;
    }

    // Call once per fixed logic update. Consumes pending presses.
    InputState consume_update() {
        InputState state{held_, pending_pressed_};
        pending_pressed_ = 0;
        return state;
    }

private:
    std::uint32_t held_ = 0;
    std::uint32_t previous_held_ = 0;
    std::uint32_t pending_pressed_ = 0;
};

}  // namespace fax
