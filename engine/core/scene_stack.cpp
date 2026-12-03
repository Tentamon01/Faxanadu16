#include "core/scene_stack.h"

namespace fax {

void SceneCommands::push(std::unique_ptr<Scene> scene) {
    commands_.push_back(Command{Kind::Push, std::move(scene)});
}

void SceneCommands::pop() {
    commands_.push_back(Command{Kind::Pop, nullptr});
}

void SceneCommands::replace(std::unique_ptr<Scene> scene) {
    commands_.push_back(Command{Kind::Replace, std::move(scene)});
}

bool SceneStack::apply(SceneCommands& commands) {
    for (SceneCommands::Command& command : commands.commands_) {
        switch (command.kind) {
            case SceneCommands::Kind::Push:
                if (command.scene) push(std::move(command.scene));
                break;
            case SceneCommands::Kind::Pop:
                pop_top();
                break;
            case SceneCommands::Kind::Replace:
                pop_top();
                if (command.scene) push(std::move(command.scene));
                break;
        }
    }
    commands.commands_.clear();
    return commands.quit_requested();
}

void SceneStack::push(std::unique_ptr<Scene> scene) {
    if (!scene) return;
    stack_.push_back(std::move(scene));
    stack_.back()->on_enter();
}

void SceneStack::pop_top() {
    if (stack_.empty()) return;
    stack_.back()->on_exit();
    stack_.pop_back();
}

}  // namespace fax
