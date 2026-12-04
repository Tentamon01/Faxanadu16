#pragma once

#include <functional>
#include <string>
#include <vector>

#include "core/scene.h"
#include "gfx/ui.h"
#include "input/editor_input.h"
#include "math/rect.h"
#include "rpg/hero_edit.h"

namespace fax::game {

// The hero editor, worked with the mouse. Tabs: the hero's start, a table of levels, each stat as a curve,
// and movement. Click a value, then type it (Enter) or use the step buttons at the bottom. Names are typed,
// equipment cycles with left and right click, curves are drawn with the button held.
class EditorScene final : public Scene {
public:
    // `save` writes the sheet and puts it into the running game, restarting the hero if asked; it returns
    // false with a reason. `items` must outlive the editor.
    using Save = std::function<bool(const HeroSheet&, bool restart, std::string& error)>;
    EditorScene(Scene& below, const ui::Art& art, const std::vector<ItemDef>& items, HeroSheet sheet,
                EditorDevice& device, Save save);

    const char* name() const override { return "editor"; }
    void on_enter() override { device_.set_editing(true); }
    void on_exit() override { device_.set_editing(false); }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

    // One step of editing with the given mouse and keys. Returns false when the editor should close.
    bool step(const EditorInput& input);

private:
    enum class Tab { Hero, Levels, Curves, Movement };

    // A clickable value or button, rebuilt every time from the sheet.
    struct Widget {
        math::Rect rect;
        std::string text;
        std::string id;       // set for values that can be selected
        bool active = false;  // drawn as chosen
        std::function<void()> click;
        std::function<void()> right_click;
        std::function<void(int)> change;                 // a number: step it
        std::function<void(int)> set;                    // a number: replace it
        std::function<void(const std::string&)> rename;  // a name
    };
    struct Label {
        int x;
        int y;
        std::string text;
        bool gold;
    };

    void layout();
    void layout_hero();
    void layout_levels();
    void layout_curves();
    void layout_movement();
    void button(math::Rect rect, std::string text, std::function<void()> click, bool active = false);
    void number(math::Rect rect, std::string id, int value, std::function<void(int)> set, int low, int high);
    void name_field(math::Rect rect, std::string id, const std::string& value,
                    std::function<void(const std::string&)> rename);
    void remember();  // before a change, for Undo
    void save(bool restart);
    void close();
    Widget* selected();
    void finish_typing();
    int graph_top() const;  // the value at the top of the curve graph
    std::string item_name(const std::string& id) const;

    Scene& below_;
    const ui::Art& art_;
    const std::vector<ItemDef>& items_;
    HeroSheet sheet_;
    EditorDevice& device_;
    Save save_;
    std::vector<HeroSheet> history_;
    std::vector<Widget> widgets_;
    std::vector<Label> labels_;
    Tab tab_ = Tab::Hero;
    LevelStat curve_ = LevelStat::Hp;
    std::string selected_;
    std::string typing_;
    bool is_typing_ = false;
    bool painting_ = false;
    int paint_top_ = 0;  // the graph's scale, held still while drawing
    bool dirty_ = false;
    bool close_asked_ = false;
    bool closing_ = false;
    int scroll_ = 0;
    std::string message_;
};

}  // namespace fax::game
