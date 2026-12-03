#pragma once

#include <memory>
#include <vector>

#include "input/input_state.h"

namespace fax {

class Image;
class Scene;

// Per-frame information passed to render().
struct FrameInfo {
    double fps = 0.0;          // displayed frames per second, averaged over about half a second
    long long logic_ticks = 0; // fixed logic updates run so far
};

// Scene changes requested during an update. They are applied by SceneStack
// after the update returns, never in the middle of it.
class SceneCommands {
public:
    void push(std::unique_ptr<Scene> scene);
    void pop();
    void replace(std::unique_ptr<Scene> scene);
    void request_quit() { quit_requested_ = true; }

    bool quit_requested() const { return quit_requested_; }

private:
    friend class SceneStack;

    enum class Kind { Push, Pop, Replace };
    struct Command {
        Kind kind;
        std::unique_ptr<Scene> scene;
    };

    std::vector<Command> commands_;
    bool quit_requested_ = false;
};

class Scene {
public:
    virtual ~Scene() = default;

    virtual const char* name() const = 0;

    // Called when the scene becomes the active top of the stack.
    virtual void on_enter() {}
    // Called when the scene leaves the stack.
    virtual void on_exit() {}

    // Fixed-rate logic update (60 Hz by default).
    virtual void update(const InputState& input, SceneCommands& commands) = 0;

    // Draws into the internal framebuffer. Called once per displayed frame.
    virtual void render(Image& target, const FrameInfo& info) = 0;
};

}  // namespace fax
