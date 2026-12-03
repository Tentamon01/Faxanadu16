#include "scenes/menu_scenes.h"

#include <format>

#include "gfx/draw.h"
#include "gfx/image.h"
#include "gfx/ui.h"

namespace fax::game {

namespace {

constexpr Color kWhite{240, 240, 240, 255};
constexpr Color kGold{240, 192, 64, 255};

bool confirm(const InputState& input) {
    return input.just_pressed(Action::Jump) || input.just_pressed(Action::Attack);
}

bool cancel(const InputState& input) {
    return input.just_pressed(Action::Magic) || input.just_pressed(Action::Start);
}

// Moves a cursor with Up/Down, wrapping, and keeps it valid when the list shrinks.
void move_cursor(const InputState& input, int count, int& cursor) {
    if (count <= 0) {
        cursor = 0;
        return;
    }
    if (input.just_pressed(Action::Up)) --cursor;
    if (input.just_pressed(Action::Down)) ++cursor;
    cursor = (cursor % count + count) % count;
}

void text(Image& target, int x, int y, const std::string& line, Color color = kWhite) {
    ui::draw_text(target, x, y, line, color);
}

// Small arrow marking the selected row.
void marker(Image& target, int x, int y) {
    for (int i = 0; i < 4; ++i) {
        draw::fill_rect(target, math::Rect{x + i * 2, y + i, 2, 7 - i * 2}, kGold);
    }
}

}  // namespace

void StatusScene::update(const InputState& input, SceneCommands& commands) {
    if (cancel(input)) {
        commands.pop();
        return;
    }
    const auto& stacks = character_.inventory.stacks();
    move_cursor(input, static_cast<int>(stacks.size()), cursor_);
    if (!confirm(input) || stacks.empty()) return;

    const std::string id = stacks[static_cast<std::size_t>(cursor_)].id;  // the list changes below
    const ItemDef* item = data_.find(id);
    if (!item) return;
    if (item->category == ItemCategory::Consumable) {
        message_ = character_.use(data_, id) ? "USED" : "NO EFFECT";
    } else {
        message_ = character_.equip(data_, id) ? "EQUIPPED" : "CANNOT EQUIP";
    }
    move_cursor(InputState{}, static_cast<int>(character_.inventory.stacks().size()), cursor_);
}

void StatusScene::render(Image& target, const FrameInfo& info) {
    below_.render(target, info);
    ui::window(target, math::Rect{8, 28, 368, 182});

    const Stats stats = character_.stats(data_);
    const std::size_t rank = character_.rank_index(data_);
    const std::string next = rank + 1 < data_.ranks.size()
                                 ? std::to_string(data_.ranks[rank + 1].experience)
                                 : std::string("-");
    const auto name_of = [&](ItemCategory slot) {
        const ItemDef* item = data_.find(character_.equipped(slot));
        return item ? item->name : std::string("-");
    };
    const std::string lines[] = {
        "RANK: " + data_.ranks[rank].name,
        "NEXT EXP: " + next,
        "WEAPON: " + name_of(ItemCategory::Weapon),
        "ARMOR:  " + name_of(ItemCategory::Armor),
        "SHIELD: " + name_of(ItemCategory::Shield),
        "MAGIC:  " + name_of(ItemCategory::Magic),
        std::format("ATTACK: {}", stats.attack),
        std::format("DEFENCE: {}", stats.defence),
    };
    int y = 38;
    for (const std::string& line : lines) {
        text(target, 18, y, line);
        y += 15;
    }

    text(target, 220, 38, "ITEMS", kGold);
    const auto& stacks = character_.inventory.stacks();
    for (std::size_t i = 0; i < stacks.size(); ++i) {
        const ItemDef* item = data_.find(stacks[i].id);
        const int row_y = 56 + static_cast<int>(i) * 15;
        if (static_cast<int>(i) == cursor_) marker(target, 208, row_y);
        const std::string name = item ? item->name : stacks[i].id;
        text(target, 220, row_y,
             stacks[i].count > 1 ? std::format("{} X{}", name, stacks[i].count) : name);
    }
    text(target, 18, 190, message_, kGold);
}

int ShopScene::row_count() const {
    return static_cast<int>(selling_ ? character_.inventory.stacks().size() : data_.shop.size());
}

void ShopScene::update(const InputState& input, SceneCommands& commands) {
    if (cancel(input)) {
        commands.pop();
        return;
    }
    if (input.just_pressed(Action::Left) || input.just_pressed(Action::Right)) {
        selling_ = !selling_;
        cursor_ = 0;
        message_.clear();
    }
    move_cursor(input, row_count(), cursor_);
    if (!confirm(input) || row_count() == 0) return;

    const auto row = static_cast<std::size_t>(cursor_);
    const std::string id = selling_ ? character_.inventory.stacks()[row].id : data_.shop[row];
    const TradeResult result = selling_ ? character_.sell(data_, id) : character_.buy(data_, id);
    switch (result) {
        case TradeResult::Ok: message_ = selling_ ? "SOLD" : "BOUGHT"; break;
        case TradeResult::NotEnoughGold: message_ = "NOT ENOUGH GOLD"; break;
        case TradeResult::NoRoom: message_ = "NO ROOM"; break;
        case TradeResult::NotOwned: message_ = "NOT OWNED"; break;
    }
    move_cursor(InputState{}, row_count(), cursor_);
}

void ShopScene::render(Image& target, const FrameInfo& info) {
    below_.render(target, info);
    ui::window(target, math::Rect{64, 32, 256, 176});

    text(target, 80, 42, selling_ ? "SELL" : "BUY", kGold);
    text(target, 192, 42, std::format("G:{}", character_.gold));

    for (int i = 0; i < row_count(); ++i) {
        const auto row = static_cast<std::size_t>(i);
        const std::string id = selling_ ? character_.inventory.stacks()[row].id : data_.shop[row];
        const ItemDef* item = data_.find(id);
        if (!item) continue;
        const int y = 60 + i * 15;
        if (i == cursor_) marker(target, 72, y);
        const int count = selling_ ? character_.inventory.stacks()[row].count : 1;
        text(target, 84, y, count > 1 ? std::format("{} X{}", item->name, count) : item->name);
        text(target, 268, y, std::to_string(selling_ ? sell_price(data_, *item) : item->price));
    }
    text(target, 80, 190, message_, kGold);
}

}  // namespace fax::game
