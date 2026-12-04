#pragma once

#include <string>

namespace fax {

// What the mouse and keyboard did since last asked, for the editor. Positions are framebuffer pixels.
struct EditorInput {
    int x = -1;
    int y = -1;
    bool left_down = false;
    bool clicked = false;
    bool right_clicked = false;
    int wheel = 0;      // notches; positive away from the user
    std::string typed;  // characters, ASCII only
    bool backspace = false;
    bool enter = false;
    bool escape = false;  // Escape or F3
};

// While editing, Escape no longer quits and typing is reported.
class EditorDevice {
public:
    virtual ~EditorDevice() = default;
    virtual void set_editing(bool editing) = 0;
    virtual EditorInput take_editor_input() = 0;
};

}  // namespace fax
