#pragma once

#include <string>

#include "core/scene.h"
#include "rpg/rpg.h"

namespace fax::game {

// Menus drawn over the game. Each is pushed on the scene stack, so the scene below is paused.
// `below` and `character` must outlive the menu; the stack guarantees that for the scene underneath.
//
// Up/Down choose, Jump (Z) or Attack (X) confirms, Magic (C) or Enter closes.
class StatusScene final : public Scene {
public:
    StatusScene(Scene& below, const RpgData& data, Character& character)
        : below_(below), data_(data), character_(character) {}

    const char* name() const override { return "status"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    Scene& below_;
    const RpgData& data_;
    Character& character_;
    int cursor_ = 0;
    std::string message_;
};

// Left/Right switches between buying and selling.
class ShopScene final : public Scene {
public:
    ShopScene(Scene& below, const RpgData& data, Character& character)
        : below_(below), data_(data), character_(character) {}

    const char* name() const override { return "shop"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    int row_count() const;

    Scene& below_;
    const RpgData& data_;
    Character& character_;
    bool selling_ = false;
    int cursor_ = 0;
    std::string message_;
};

}  // namespace fax::game
