#pragma once

#include <memory>
#include <vector>

#include "core/scene.h"

namespace fax {

class SceneStack {
public:
    // Applies the queued commands in order. Returns true if the commands
    // requested a quit (the caller should stop running).
    bool apply(SceneCommands& commands);

    Scene* top() const { return stack_.empty() ? nullptr : stack_.back().get(); }
    bool empty() const { return stack_.empty(); }
    std::size_t depth() const { return stack_.size(); }

    // Pushes a scene directly, without going through SceneCommands. Used to set up the first scene.
    void push(std::unique_ptr<Scene> scene);

private:
    void pop_top();

    std::vector<std::unique_ptr<Scene>> stack_;
};

}  // namespace fax
