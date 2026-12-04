#include "scenes/editor_scene.h"

#include <algorithm>
#include <charconv>
#include <format>

#include "gfx/draw.h"
#include "gfx/image.h"

namespace fax::game {

namespace {

constexpr Color kText{236, 236, 244, 255};
constexpr Color kGold{240, 208, 128, 255};
constexpr Color kDim{148, 152, 188, 255};
constexpr Color kField{30, 28, 60, 255};
constexpr Color kSelected{72, 80, 150, 255};
constexpr Color kBar{96, 150, 214, 255};
constexpr int kRows = 9;
constexpr std::size_t kNameLength = 14;
constexpr std::size_t kHistory = 64;
constexpr math::Rect kGraph{20, 52, 344, 112};

constexpr const char* kStatNames[] = {"EXP", "HP", "MP", "Attack", "Defence"};

// Characters the game's font can draw.
bool printable(char c) {
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') ||
           std::string_view(" .,:;!?'-+=/()%<>").find(c) != std::string_view::npos;
}

bool inside(const math::Rect& r, int x, int y) { return x >= r.x && y >= r.y && x < r.x + r.w && y < r.y + r.h; }

// The choice `by` places after `current`, wrapping.
std::string next_choice(const std::vector<std::string>& choices, const std::string& current, int by) {
    const auto at = std::find(choices.begin(), choices.end(), current);
    const int n = static_cast<int>(choices.size());
    const int i = at == choices.end() ? 0 : static_cast<int>(at - choices.begin());
    return choices[static_cast<std::size_t>((i + by + n) % n)];
}

}  // namespace

EditorScene::EditorScene(Scene& below, const ui::Art& art, const std::vector<ItemDef>& items, HeroSheet sheet,
                         EditorDevice& device, Save save)
    : below_(below),
      art_(art),
      items_(items),
      sheet_(std::move(sheet)),
      device_(device),
      save_(std::move(save)) {
    layout();
}

std::string EditorScene::item_name(const std::string& id) const {
    for (const ItemDef& item : items_) {
        if (item.id == id) return item.name;
    }
    return "-";
}

void EditorScene::remember() {
    if (history_.size() >= kHistory) history_.erase(history_.begin());
    history_.push_back(sheet_);
    dirty_ = true;
    close_asked_ = false;
}

void EditorScene::save(bool restart) {
    std::string error;
    if (!save_(sheet_, restart, error)) {
        message_ = error;
        return;
    }
    dirty_ = false;
    message_ = restart ? "Saved. The hero starts afresh." : "Saved.";
}

void EditorScene::close() {
    if (dirty_ && !close_asked_) {
        close_asked_ = true;
        message_ = "Not saved. Close again to discard.";
        return;
    }
    closing_ = true;
}

void EditorScene::button(math::Rect rect, std::string text, std::function<void()> click, bool active) {
    Widget w;
    w.rect = rect;
    w.text = std::move(text);
    w.active = active;
    w.click = std::move(click);
    widgets_.push_back(std::move(w));
}

void EditorScene::number(math::Rect rect, std::string id, int value, std::function<void(int)> set, int low,
                         int high) {
    Widget w;
    w.rect = rect;
    w.id = std::move(id);
    w.text = std::to_string(value);
    w.set = [this, set, value, low, high](int wanted) {
        const int next = std::clamp(wanted, low, std::max(low, high));
        if (next == value) return;
        remember();
        set(next);
    };
    w.change = [apply = w.set, value](int by) { apply(value + by); };
    widgets_.push_back(std::move(w));
}

void EditorScene::name_field(math::Rect rect, std::string id, const std::string& value,
                             std::function<void(const std::string&)> rename) {
    Widget w;
    w.rect = rect;
    w.id = std::move(id);
    w.text = value;
    w.rename = std::move(rename);
    widgets_.push_back(std::move(w));
}

void EditorScene::layout() {
    widgets_.clear();
    labels_.clear();
    const char* tabs[] = {"Hero", "Levels", "Curves", "Movement"};
    for (int i = 0; i < 4; ++i) {
        button({12 + i * 58, 8, 56, 15}, tabs[i],
               [this, i] {
                   tab_ = static_cast<Tab>(i);
                   selected_.clear();
               },
               static_cast<int>(tab_) == i);
    }
    button({254, 8, 36, 15}, "Undo", [this] {
        if (history_.empty()) return;
        sheet_ = history_.back();
        history_.pop_back();
        dirty_ = true;
    });
    button({292, 8, 36, 15}, "Save", [this] { save(false); });
    button({330, 8, 42, 15}, "Close", [this] { close(); });

    switch (tab_) {
        case Tab::Hero: layout_hero(); break;
        case Tab::Levels: layout_levels(); break;
        case Tab::Curves: layout_curves(); break;
        case Tab::Movement: layout_movement(); break;
    }

    const Widget* chosen = selected();
    if (chosen && chosen->change) {
        const int steps[] = {-100, -10, -1, 1, 10, 100};
        for (int i = 0; i < 6; ++i) {
            const int by = steps[i];
            button({188 + i * 31, 178, 29, 14}, std::format("{}{}", by > 0 ? "+" : "", by), [this, by] {
                if (Widget* w = selected()) w->change(by);
            });
        }
    }
}

void EditorScene::layout_hero() {
    labels_.push_back({20, 34, "Name", false});
    name_field({96, 30, 110, 14}, "name", sheet_.name, [this](const std::string& s) { sheet_.name = s; });
    labels_.push_back({20, 50, "Start level", false});
    number({96, 46, 50, 14}, "level", sheet_.start_level, [this](int v) { sheet_.start_level = v; }, 1,
           static_cast<int>(sheet_.levels.size()));
    labels_.push_back({20, 66, "Gold", false});
    number({96, 62, 50, 14}, "gold", sheet_.gold, [this](int v) { sheet_.gold = v; }, 0, 9999999);

    const char* slots[] = {"Weapon", "Armor", "Shield", "Magic"};
    for (std::size_t s = 0; s < kEquipSlots; ++s) {
        const int y = 82 + static_cast<int>(s) * 16;
        labels_.push_back({20, y + 4, slots[s], false});
        const auto cycle = [this, s](int by) {
            std::vector<std::string> choices{""};
            for (const ItemDef& item : items_) {
                if (static_cast<std::size_t>(item.category) == s) choices.push_back(item.id);
            }
            const std::string next = next_choice(choices, sheet_.equipment[s], by);
            remember();
            sheet_.equipment[s] = next;
        };
        button({96, y, 110, 14}, item_name(sheet_.equipment[s]), [cycle] { cycle(1); });
        widgets_.back().right_click = [cycle] { cycle(-1); };
    }

    // The pack at the start: click a slot to go through the items.
    labels_.push_back({226, 32, "Items carried", true});
    for (std::size_t slot = 0; slot < Inventory::kSlots; ++slot) {
        const std::string here = slot < sheet_.items.size() ? sheet_.items[slot] : std::string();
        const auto cycle = [this, slot, here](int by) {
            std::vector<std::string> choices{""};
            for (const ItemDef& item : items_) choices.push_back(item.id);
            const std::string next = next_choice(choices, here, by);
            remember();
            if (slot >= sheet_.items.size()) {
                if (!next.empty()) sheet_.items.push_back(next);
            } else if (next.empty()) {
                sheet_.items.erase(sheet_.items.begin() + static_cast<std::ptrdiff_t>(slot));
            } else {
                sheet_.items[slot] = next;
            }
        };
        button({226, 43 + static_cast<int>(slot) * 15, 130, 14}, item_name(here), [cycle] { cycle(1); });
        widgets_.back().right_click = [cycle] { cycle(-1); };
    }

    button({20, 156, 150, 15}, "Save and restart hero", [this] { save(true); });
}

void EditorScene::layout_levels() {
    const int count = static_cast<int>(sheet_.levels.size());
    scroll_ = std::clamp(scroll_, 0, std::max(0, count - kRows));
    const char* heads[] = {"Lv", "Title", "EXP", "HP", "MP", "ATK", "DEF"};
    const int xs[] = {14, 34, 136, 194, 234, 274, 314};
    for (int i = 0; i < 7; ++i) labels_.push_back({xs[i] + 2, 29, heads[i], true});
    for (int row = 0; row < std::min(kRows, count - scroll_); ++row) {
        const auto level = static_cast<std::size_t>(scroll_ + row);
        const int y = 39 + row * 14;
        labels_.push_back({16, y + 3, std::to_string(level + 1), false});
        name_field({34, y, 100, 13}, std::format("title{}", level), sheet_.levels[level].name,
                   [this, level](const std::string& s) { sheet_.levels[level].name = s; });
        for (int s = 0; s < 5; ++s) {
            const auto stat = static_cast<LevelStat>(s);
            number({xs[2 + s], y, s == 0 ? 56 : 38, 13}, std::format("{}:{}", s, level),
                   stat_of(sheet_.levels[level], stat),
                   [this, level, stat](int v) { set_stat(sheet_, level, stat, v); }, stat_minimum(stat),
                   stat_maximum(stat));
        }
    }
    button({14, 178, 62, 14}, "Add level", [this] {
        if (static_cast<int>(sheet_.levels.size()) >= kMaxLevels) return;
        remember();
        add_level(sheet_);
        scroll_ = static_cast<int>(sheet_.levels.size());
    });
    button({80, 178, 78, 14}, "Remove last", [this] {
        if (sheet_.levels.size() <= 1) return;
        remember();
        remove_level(sheet_);
    });
    button({356, 39, 16, 14}, "<", [this] { scroll_ -= kRows; });
    button({356, 151, 16, 14}, ">", [this] { scroll_ += kRows; });
}

void EditorScene::layout_curves() {
    for (int s = 0; s < 5; ++s) {
        button({20 + s * 54, 30, 52, 15}, kStatNames[s], [this, s] { curve_ = static_cast<LevelStat>(s); },
               static_cast<int>(curve_) == s);
    }
    const struct {
        const char* label;
        double bend;
    } shapes[] = {{"Even", 1.0}, {"Early", 0.6}, {"Late", 1.8}};
    for (int i = 0; i < 3; ++i) {
        const double bend = shapes[i].bend;
        button({20 + i * 42, 178, 40, 14}, shapes[i].label, [this, bend] {
            remember();
            shape_curve(sheet_, curve_, bend);
        });
    }
}

void EditorScene::layout_movement() {
    PlayerTuning& m = sheet_.movement;
    const struct {
        const char* label;
        int* value;
        int low;
        int high;
    } rows[] = {{"Run speed", &m.run_speed, 0, 1024},
                {"Ground accel.", &m.ground_accel, 1, 1024},
                {"Air accel.", &m.air_accel, 1, 1024},
                {"Friction", &m.ground_friction, 1, 1024},
                {"Gravity", &m.gravity, 0, 1024},
                {"Fastest fall", &m.max_fall_speed, 1, 4096},
                {"Jump strength", &m.jump_speed, 1, 4096},
                {"Short hop", &m.jump_cut_speed, 0, m.jump_speed},
                {"Climb speed", &m.climb_speed, 1, 1024},
                {"Ledge grace", &m.coyote_ticks, 0, 600},
                {"Early jump", &m.jump_buffer_ticks, 0, 600}};
    int i = 0;
    for (const auto& row : rows) {
        const int x = i < 6 ? 20 : 204;
        const int y = 34 + (i % 6) * 18;
        labels_.push_back({x, y + 4, row.label, false});
        int* value = row.value;
        number({x + 104, y, 48, 14}, std::format("move{}", i), *value,
               [this, value](int v) {
                   *value = v;
                   sheet_.movement.jump_cut_speed =
                       std::min(sheet_.movement.jump_cut_speed, sheet_.movement.jump_speed);
               },
               row.low, row.high);
        ++i;
    }
    labels_.push_back({20, 148, "Speeds are in 1/16 pixel per tick.", false});
    labels_.push_back({20, 160, "There are 60 ticks a second.", false});
}

EditorScene::Widget* EditorScene::selected() {
    if (selected_.empty()) return nullptr;
    for (Widget& w : widgets_) {
        if (w.id == selected_) return &w;
    }
    return nullptr;
}

void EditorScene::finish_typing() {
    if (!is_typing_) return;
    is_typing_ = false;
    Widget* w = selected();
    if (!w || typing_.empty()) return;
    if (w->rename) {
        if (typing_ == w->text) return;
        remember();
        w->rename(typing_);
    } else if (w->set) {
        int number = 0;
        if (std::from_chars(typing_.data(), typing_.data() + typing_.size(), number).ec == std::errc{}) {
            w->set(number);
        }
    }
    layout();
}

int EditorScene::graph_top() const {
    int top = 8;
    for (const Rank& rank : sheet_.levels) top = std::max(top, stat_of(rank, curve_));
    return top + top / 4;  // headroom, so that a curve can be drawn higher than it already reaches
}

bool EditorScene::step(const EditorInput& input) {
    layout();
    if (Widget* w = selected(); w && (!input.typed.empty() || input.backspace)) {
        if (!is_typing_) {
            is_typing_ = true;
            // Typing replaces a number or a name; Backspace edits the name that is there.
            typing_ = input.backspace && w->rename ? w->text : std::string();
        }
        if (input.backspace && !typing_.empty()) typing_.pop_back();
        for (const char c : input.typed) {
            const bool fits = w->rename ? printable(c) && typing_.size() < kNameLength
                                        : c >= '0' && c <= '9' && typing_.size() < 7;
            if (fits) typing_ += c;
        }
    }
    if (input.enter) finish_typing();
    if (input.escape) {
        if (!selected_.empty()) {
            is_typing_ = false;
            selected_.clear();
        } else {
            close();
        }
    }

    layout();
    if (input.wheel != 0 && tab_ == Tab::Levels) scroll_ -= input.wheel * 3;

    if (input.clicked || input.right_clicked) {
        finish_typing();
        layout();
        message_.clear();
        const Widget* hit = nullptr;
        for (const Widget& w : widgets_) {
            if (inside(w.rect, input.x, input.y)) hit = &w;
        }
        painting_ = input.clicked && !hit && tab_ == Tab::Curves && inside(kGraph, input.x, input.y);
        if (painting_) {
            paint_top_ = graph_top();
            remember();
        }
        if (hit) {
            const Widget chosen = *hit;  // its action rebuilds the list
            if (!chosen.id.empty()) selected_ = chosen.id;
            if (input.clicked && chosen.click) chosen.click();
            if (input.right_clicked && chosen.right_click) chosen.right_click();
        } else {
            selected_.clear();
        }
    }
    if (painting_) {
        const int count = static_cast<int>(sheet_.levels.size());
        const int level = std::clamp((input.x - kGraph.x) * count / kGraph.w, 0, count - 1);
        const int height = std::clamp(kGraph.y + kGraph.h - input.y, 0, kGraph.h);
        set_stat(sheet_, static_cast<std::size_t>(level), curve_, height * paint_top_ / kGraph.h);
        painting_ = input.left_down;
    }
    layout();
    return !closing_;
}

void EditorScene::update(const InputState&, SceneCommands& commands) {
    if (!step(device_.take_editor_input())) commands.pop();
}

void EditorScene::render(Image& target, const FrameInfo& info) {
    below_.render(target, info);
    ui::panel(target, math::Rect{2, 2, 380, 212}, art_);
    layout();

    if (tab_ == Tab::Curves) {
        draw::fill_rect(target, kGraph, kField);
        const int count = static_cast<int>(sheet_.levels.size());
        const int scale = painting_ ? paint_top_ : graph_top();
        for (int i = 0; i < count; ++i) {
            const int left = kGraph.x + i * kGraph.w / count;
            const int width = std::max(1, kGraph.x + (i + 1) * kGraph.w / count - left - 1);
            const int height =
                std::min(kGraph.h, stat_of(sheet_.levels[static_cast<std::size_t>(i)], curve_) * kGraph.h / scale);
            draw::fill_rect(target, math::Rect{left, kGraph.y + kGraph.h - height, width, height}, kBar);
        }
        ui::draw_text(target, 20, 167,
                      std::format("Level 1: {}    Level {}: {}", stat_of(sheet_.levels.front(), curve_), count,
                                  stat_of(sheet_.levels.back(), curve_)),
                      kDim);
        ui::draw_text(target, 160, 182, "Draw on the graph.", kDim);
    }

    for (const Widget& w : widgets_) {
        const bool chosen = !w.id.empty() && w.id == selected_;
        draw::fill_rect(target, w.rect, chosen || w.active ? kSelected : kField);
        const std::string text = chosen && is_typing_ ? typing_ + "-" : w.text;
        ui::draw_text(target, w.rect.x + 3, w.rect.y + (w.rect.h - ui::kTextHeight) / 2, text, kText);
    }
    for (const Label& label : labels_) {
        ui::draw_text(target, label.x, label.y, label.text, label.gold ? kGold : kDim);
    }

    ui::draw_text(target, 14, 198, message_.empty() ? "Click a value, then type it and press Enter." : message_,
                  message_.empty() ? kDim : kGold);
}

}  // namespace fax::game
