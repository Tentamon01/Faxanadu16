#pragma once

#include <string>
#include <vector>

#include "core/scene.h"
#include "gfx/spritesheet.h"
#include "gfx/ui.h"
#include "resources/content_loader.h"
#include "rpg/rpg.h"

namespace fax::game {

// A framed head and shoulders of a person, 50 x 46 pixels with its top-left at (x, y).
void draw_portrait(Image& target, const MapNpc& npc, int x, int y);

// Menus drawn over the game. Each is pushed on the scene stack, so the scene below is paused.
// Everything passed by reference must outlive the menu; the stack guarantees that for the scene underneath.
//
// Up/Down choose, Jump (Z) or Attack (X) confirms, Magic (C) or Enter closes.
class StatusScene final : public Scene {
public:
    // `hero` is the hero's sheet for the current equipment; its first cell is shown, `anchor_x` being the
    // pixel under the hero's middle.
    StatusScene(Scene& below, const RpgData& data, Character& character, const ui::Art& art, const SpriteSheet& hero,
                int anchor_x)
        : below_(below), data_(data), character_(character), art_(art), hero_(hero), anchor_x_(anchor_x) {}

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
    int cursor_ = 0;
    std::string message_;
};

// Left/Right switches between buying and selling.
class ShopScene final : public Scene {
public:
    // `stock` is what is for sale. Without a `keeper` (the test room) no portrait is drawn.
    ShopScene(Scene& below, const RpgData& data, Character& character, const ui::Art& art, const MapNpc* keeper,
              const std::vector<std::string>& stock)
        : below_(below), data_(data), character_(character), art_(art), keeper_(keeper), stock_(stock) {}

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
    bool selling_ = false;
    int cursor_ = 0;
    std::string message_;
};

// A healer's offer: full health for the healer's fee. Left/Right choose, Jump or Attack confirms.
class HealScene final : public Scene {
public:
    HealScene(Scene& below, const RpgData& data, Character& character, const ui::Art& art, const MapNpc& healer)
        : below_(below), data_(data), character_(character), art_(art), healer_(healer) {}

    const char* name() const override { return "heal"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

private:
    Scene& below_;
    const RpgData& data_;
    Character& character_;
    const ui::Art& art_;
    const MapNpc& healer_;
    bool no_ = false;
    std::string message_;  // set once answered; the next confirm closes
};

}  // namespace fax::game
