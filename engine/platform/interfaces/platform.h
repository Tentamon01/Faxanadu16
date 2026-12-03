#pragma once

#include <cstdint>

namespace fax {

class Image;

// Everything the engine needs from the operating system. Engine code depends
// only on this interface. Implementations live under engine/platform/<target>/.
// Only the PC implementation exists so far; the SNES implementation will be a
// separate 65816 program (see docs/ARCHITECTURE.md section 8).
class Platform {
public:
    virtual ~Platform() = default;

    // Handles OS events (window close, fullscreen toggle, etc.).
    // Returns false when the user has asked to quit.
    virtual bool pump_events() = 0;

    // Logical actions held right now, as a bitmask of action_bit() values.
    virtual std::uint32_t held_actions() const = 0;

    // Monotonic clock in seconds.
    virtual double now_seconds() const = 0;

    // Shows one internal framebuffer, scaled to the window with no filtering.
    virtual void present(const Image& frame) = 0;

    virtual void set_fullscreen(bool enabled) = 0;
    virtual bool fullscreen() const = 0;
};

}  // namespace fax
