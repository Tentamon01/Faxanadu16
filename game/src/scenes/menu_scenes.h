#pragma once

#include <string>
#include <vector>

#include "core/scene.h"
#include "gfx/spritesheet.h"
#include "gfx/ui.h"
#include "input/key_bindings.h"
#include "resources/content_loader.h"
#include "rpg/rpg.h"

namespace fax::game {

// A framed head and shoulders of a person, 50 x 46 pixels with its top-left at (x, y).
void draw_portrait(Image& target, const MapNpc& npc, int x, int y);

// Menus drawn over the game. Each is pushed on the scene stack, so the scene below is paused.
// Everything passed by reference must outlive the menu; the stack guarantees that for the scene underneath.
//
// Up/Down choose, Jump or Attack confirms, Magic or Start closes. The hints name the keys bound to these;
// without a keyboard they name the default ones.
class StatusScene final : public Scene {
public:
    // `hero` is the hero's sheet for the current equipment; its first cell is shown, `anchor_x` being the
    // pixel under the hero's middle.
    StatusScene(Scene& below, const RpgData& data, Character& character, const ui::Art& art, const SpriteSheet& hero,
                int anchor_x, KeyboardSetup* keyboard = nullptr)
        : below_(below),
          data_(data),
          character_(character),
          art_(art),
          hero_(hero),
          anchor_x_(anchor_x),
          keyboard_(keyboard) {}

    const char* name() const override { return "status"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    Scene& below_;
    const RpgData& data_;
    Character& character_;
    const ui::Art& art_;
    const SpriteSheet& hero_;
    int anchor_x_;
    KeyboardSetup* keyboard_;
    int cursor_ = 0;
    std::string message_;
};

// Left/Right switches between buying and selling.
class ShopScene final : public Scene {
public:
    // `stock` is what is for sale. Without a `keeper` (the test room) no portrait is drawn.
    ShopScene(Scene& below, const RpgData& data, Character& character, const ui::Art& art, const MapNpc* keeper,
              const std::vector<std::string>& stock, const KeyboardSetup* keyboard = nullptr)
        : below_(below),
          data_(data),
          character_(character),
          art_(art),
          keeper_(keeper),
          stock_(stock),
          keyboard_(keyboard) {}

    const char* name() const override { return "shop"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    int row_count() const;
    std::string row_id(int row) const;

    Scene& below_;
    const RpgData& data_;
    Character& character_;
    const ui::Art& art_;
    const MapNpc* keeper_;
    const std::vector<std::string>& stock_;
    const KeyboardSetup* keyboard_;
    bool selling_ = false;
    int cursor_ = 0;
    std::string message_;
};

// A healer's offer: full health for the healer's fee. Left/Right choose, Jump or Attack confirms.
class HealScene final : public Scene {
public:
    HealScene(Scene& below, const RpgData& data, Character& character, const ui::Art& art, const MapNpc& healer,
              const KeyboardSetup* keyboard = nullptr)
        : below_(below), data_(data), character_(character), art_(art), healer_(healer), keyboard_(keyboard) {}

    const char* name() const override { return "heal"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    Scene& below_;
    const RpgData& data_;
    Character& character_;
    const ui::Art& art_;
    const MapNpc& healer_;
    const KeyboardSetup* keyboard_;
    bool no_ = false;
    std::string message_;  // set once answered; the next confirm closes
};

// Changing the keys. Up/Down choose an action, Left/Right one of its two keys; Jump or Attack then waits
// for the new key (Escape backs out). A key in use elsewhere changes places with the old one.
// Magic, Start or F2 closes.
class ControlsScene final : public Scene {
public:
    ControlsScene(Scene& below, const ui::Art& art, KeyboardSetup& keyboard)
        : below_(below), art_(art), keyboard_(keyboard) {}

    const char* name() const override { return "controls"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    Scene& below_;
    const ui::Art& art_;
    KeyboardSetup& keyboard_;
    int cursor_ = 0;  // one past the actions: back to the defaults
    int slot_ = 0;
    bool waiting_ = false;
    std::string message_;
};

}  // namespace fax::game
