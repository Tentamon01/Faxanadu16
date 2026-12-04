#pragma once

#include <array>
#include <optional>
#include <string>

#include "input/input_state.h"

namespace fax {

// Which keys drive which action. A key is the platform's own number for it (0: none); an action has up to
// two. The player may change the first kRebindable actions; Select, Debug and Setup keep their keys.
class KeyBindings {
public:
    static constexpr int kSlots = 2;
    static constexpr int kRebindable = static_cast<int>(Action::Select);

    int key(Action action, int slot) const { return keys_[index(action)][static_cast<std::size_t>(slot)]; }
    void set_default(Action action, int first, int second) { keys_[index(action)] = {first, second}; }

    // Gives `key` to a slot of a rebindable action. Whatever held the key before takes the slot's old one.
    // Returns false, changing nothing, if that would leave an action without keys or the key is fixed.
    bool assign(Action action, int slot, int key);

    // The rebindable actions as lines of "name first second".
    std::string to_text() const;
    // Applies such lines. Returns false, changing nothing, if any is malformed or an action ends up unusable.
    bool from_text(const std::string& text);

private:
    static std::size_t index(Action action) { return static_cast<std::size_t>(action); }

    std::array<std::array<int, kSlots>, static_cast<std::size_t>(Action::Count)> keys_{};
};

// What a controls screen needs from the platform.
class KeyboardSetup {
public:
    virtual ~KeyboardSetup() = default;

    virtual const KeyBindings& bindings() const = 0;
    virtual bool assign(Action action, int slot, int key) = 0;  // and remembers it
    virtual void reset_bindings() = 0;                          // back to the defaults, and remembers that

    // After begin_capture() the next key pressed is held back from the game and handed out once by
    // take_capture(); 0 means the player backed out.
    virtual void begin_capture() = 0;
    virtual std::optional<int> take_capture() = 0;

    virtual std::string key_name(int key) const = 0;
};

}  // namespace fax
