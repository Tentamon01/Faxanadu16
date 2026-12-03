#pragma once

#include <string>
#include <vector>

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
    // `stock` is what is for sale; it must outlive the menu.
    ShopScene(Scene& below, const RpgData& data, Character& character, const std::vector<std::string>& stock)
        : below_(below), data_(data), character_(character), stock_(stock) {}

    const char* name() const override { return "shop"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    int row_count() const;

    Scene& below_;
    const RpgData& data_;
    Character& character_;
    const std::vector<std::string>& stock_;
    bool selling_ = false;
    int cursor_ = 0;
    std::string message_;
};

// A healer's offer: full health for a fee. Left/Right choose, Jump or Attack confirms.
class HealScene final : public Scene {
public:
    HealScene(Scene& below, const RpgData& data, Character& character, int fee)
        : below_(below), data_(data), character_(character), fee_(fee) {}

    const char* name() const override { return "heal"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    Scene& below_;
    const RpgData& data_;
    Character& character_;
    int fee_;
    bool no_ = false;
    std::string message_;  // set once answered; the next confirm closes
};

}  // namespace fax::game
