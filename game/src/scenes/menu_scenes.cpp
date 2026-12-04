#include "scenes/menu_scenes.h"

#include <algorithm>
#include <format>

#include "gfx/draw.h"
#include "gfx/image.h"

namespace fax::game {

namespace {

constexpr Color kText{236, 236, 244, 255};
constexpr Color kGold{240, 208, 128, 255};
constexpr Color kDim{148, 152, 188, 255};
constexpr Color kShort{232, 116, 120, 255};  // a price the hero cannot pay
constexpr Color kFrame{196, 160, 96, 255};
constexpr Color kSelected{72, 80, 150, 255};
constexpr Color kRule{112, 84, 56, 255};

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

void text(Image& target, int x, int y, const std::string& line, Color color = kText) {
    ui::draw_text(target, x, y, line, color);
}

void text_right(Image& target, int right, int y, const std::string& line, Color color = kText) {
    ui::draw_text(target, right - ui::text_width(line), y, line, color);
}

void text_centred(Image& target, int centre, int y, const std::string& line, Color color = kText) {
    ui::draw_text(target, centre - ui::text_width(line) / 2, y, line, color);
}

// Darkens the world behind a menu.
void dim(Image& target) {
    std::uint8_t* pixel = target.data();
    for (std::size_t i = 0; i < target.byte_size(); i += 4) {
        for (int c = 0; c < 3; ++c) pixel[i + c] = static_cast<std::uint8_t>(pixel[i + c] * 5 / 8);
    }
}

// A framed dark well, for portraits, equipment slots and the chosen tab.
void well(Image& target, const math::Rect& rect) {
    draw::fill_rect(target, rect, kFrame);
    ui::gradient(target, math::Rect{rect.x + 1, rect.y + 1, rect.w - 2, rect.h - 2}, Color{62, 66, 118, 255},
                 Color{24, 20, 46, 255});
}

// What an item does, in a few words.
std::string describe(const ItemDef& item) {
    switch (item.category) {
        case ItemCategory::Weapon: return std::format("Attack +{}", item.attack);
        case ItemCategory::Armor:
        case ItemCategory::Shield: return std::format("Defence +{}", item.defence);
        case ItemCategory::Magic:
            return std::format("Spell, power {}, costs {} MP", item.power, item.mana_cost);
        case ItemCategory::Consumable: break;
    }
    if (item.heal > 0 && item.restore > 0) return std::format("Restores {} HP and {} MP", item.heal, item.restore);
    if (item.heal > 0) return std::format("Restores {} HP", item.heal);
    return std::format("Restores {} MP", item.restore);
}

// The item's name in gold followed by what it does.
void item_line(Image& target, int x, int y, const ItemDef& item) {
    const std::string heading = item.name + ":";
    text(target, x, y, heading, kGold);
    text(target, x + ui::text_width(heading) + 6, y, describe(item));
}

}  // namespace

void draw_portrait(Image& target, const MapNpc& npc, int x, int y) {
    // The top of the head in the first standing picture.
    int head = 0;
    while (head < npc.sheet.height() - 1) {
        bool empty = true;
        for (int column = 0; column < 32; ++column) empty = empty && npc.sheet.get(column, head).a < 128;
        if (!empty) break;
        ++head;
    }
    well(target, math::Rect{x, y, 50, 46});
    draw::blit_region(target, npc.sheet, math::Rect{4, std::max(0, head - 1), 24, 22}, x + 1, y + 1, 2);
}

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
        message_ = character_.use(data_, id) ? "Used." : "No effect now.";
    } else {
        message_ = character_.equip(data_, id) ? "Equipped." : "Cannot equip.";
    }
    move_cursor(InputState{}, static_cast<int>(character_.inventory.stacks().size()), cursor_);
}

void StatusScene::render(Image& target, const FrameInfo& info) {
    below_.render(target, info);
    dim(target);
    ui::panel(target, math::Rect{8, 6, 368, 204}, art_);

    // The hero as they look now, twice the size.
    const math::Rect preview{16, 14, 106, 106};
    well(target, preview);
    Image figure(hero_.cell_width(), hero_.cell_height());
    hero_.draw_cell(figure, 0, 0, 0);
    draw::blit_region(target, figure, math::Rect{std::max(0, anchor_x_ - 26), 0, 52, 52}, preview.x + 1,
                      preview.y + 1, 2);

    const Stats stats = character_.stats(data_);
    const std::size_t rank = character_.rank_index(data_);
    text_centred(target, 69, 126, data_.ranks[rank].name, kGold);
    const std::string experience =
        rank + 1 < data_.ranks.size()
            ? std::format("Exp {} / {}", character_.experience, data_.ranks[rank + 1].experience)
            : std::format("Exp {}", character_.experience);
    text_centred(target, 69, 138, experience, kDim);

    ui::icon(target, art_, ui::Icon::Attack, 22, 149);
    text(target, 41, 154, std::to_string(stats.attack));
    ui::icon(target, art_, ui::Icon::Defence, 72, 149);
    text(target, 91, 154, std::to_string(stats.defence));
    ui::mini_icon(target, art_, ui::Mini::Heart, 24, 171);
    text(target, 41, 173, std::format("{}/{}", character_.hp.current, character_.hp.max));
    ui::mini_icon(target, art_, ui::Mini::Drop, 74, 171);
    text(target, 91, 173, std::format("{}/{}", character_.mana.current, character_.mana.max));
    ui::mini_icon(target, art_, ui::Mini::Coin, 24, 187);
    text(target, 41, 189, std::to_string(character_.gold), kGold);

    // What is worn and wielded.
    text(target, 132, 16, "Equipment", kGold);
    const struct {
        ItemCategory category;
        const char* label;
    } slots[] = {{ItemCategory::Weapon, "Weapon"},
                 {ItemCategory::Armor, "Armor"},
                 {ItemCategory::Shield, "Shield"},
                 {ItemCategory::Magic, "Magic"}};
    int y = 30;
    for (const auto& slot : slots) {
        well(target, math::Rect{132, y, 22, 22});
        const ItemDef* item = data_.find(character_.equipped(slot.category));
        if (item) ui::icon(target, art_, item->icon, 135, y + 3);
        text(target, 160, y + 3, slot.label, kDim);
        text(target, 160, y + 13, item ? item->name : "None", item ? kText : kDim);
        y += 26;
    }

    // The pack.
    text(target, 268, 16, "Items", kGold);
    const auto& stacks = character_.inventory.stacks();
    if (stacks.empty()) text(target, 268, 35, "Nothing carried.", kDim);
    for (std::size_t i = 0; i < stacks.size(); ++i) {
        const ItemDef* item = data_.find(stacks[i].id);
        const int row_y = 30 + static_cast<int>(i) * 18;
        if (static_cast<int>(i) == cursor_) {
            draw::fill_rect(target, math::Rect{266, row_y - 1, 104, 18}, kSelected);
            ui::icon(target, art_, ui::Icon::Pointer, 250, row_y);
        }
        if (item) ui::icon(target, art_, item->icon, 268, row_y);
        text(target, 288, row_y + 5, item ? item->name : stacks[i].id);
        if (stacks[i].count > 1) text_right(target, 368, row_y + 5, std::format("x{}", stacks[i].count), kGold);
    }

    draw::fill_rect(target, math::Rect{132, 178, 236, 1}, kRule);
    if (!stacks.empty()) {
        if (const ItemDef* item = data_.find(stacks[static_cast<std::size_t>(cursor_)].id)) {
            item_line(target, 132, 184, *item);
        }
    }
    text(target, 132, 196, message_, kGold);
    text_right(target, 368, 196, "Z use   C close", kDim);
}

int ShopScene::row_count() const {
    return static_cast<int>(selling_ ? character_.inventory.stacks().size() : stock_.size());
}

std::string ShopScene::row_id(int row) const {
    const auto i = static_cast<std::size_t>(row);
    return selling_ ? character_.inventory.stacks()[i].id : stock_[i];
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

    const std::string id = row_id(cursor_);
    const TradeResult result = selling_ ? character_.sell(data_, id) : character_.buy(data_, id);
    switch (result) {
        case TradeResult::Ok: message_ = selling_ ? "Sold." : "Bought."; break;
        case TradeResult::NotEnoughGold: message_ = "Not enough gold."; break;
        case TradeResult::NoRoom: message_ = "No room to carry it."; break;
        case TradeResult::NotOwned: message_ = "You do not have that."; break;
    }
    move_cursor(InputState{}, row_count(), cursor_);
}

void ShopScene::render(Image& target, const FrameInfo& info) {
    below_.render(target, info);
    dim(target);
    ui::panel(target, math::Rect{24, 8, 336, 200}, art_);

    if (keeper_) {
        draw_portrait(target, *keeper_, 40, 18);
        text_centred(target, 65, 68, keeper_->title, kGold);
    }

    const auto tab = [&](int x, const char* label, bool active) {
        if (active) well(target, math::Rect{x - 7, 14, ui::text_width(label) + 14, 15});
        text(target, x, 18, label, active ? kText : kDim);
    };
    tab(123, "Buy", !selling_);
    tab(163, "Sell", selling_);
    const std::string gold = std::to_string(character_.gold);
    text_right(target, 348, 18, gold, kGold);
    ui::mini_icon(target, art_, ui::Mini::Coin, 334 - ui::text_width(gold), 16);

    if (row_count() == 0) text(target, 122, 42, "Nothing to sell.", kDim);
    for (int i = 0; i < row_count(); ++i) {
        const std::string id = row_id(i);
        const ItemDef* item = data_.find(id);
        if (!item) continue;
        const int y = 36 + i * 18;
        if (i == cursor_) {
            draw::fill_rect(target, math::Rect{118, y - 1, 234, 18}, kSelected);
            ui::icon(target, art_, ui::Icon::Pointer, 102, y);
        }
        ui::icon(target, art_, item->icon, 120, y);
        text(target, 140, y + 5, item->name);

        const bool worn = item->category != ItemCategory::Consumable && character_.equipped(item->category) == id;
        const int carried = character_.inventory.count(id);
        if (selling_) {
            if (carried > 1) text(target, 226, y + 5, std::format("x{}", carried), kDim);
        } else if (worn) {
            text(target, 226, y + 5, "Equipped", kDim);
        } else if (carried > 0) {
            text(target, 226, y + 5, std::format("Have {}", carried), kDim);
        }
        const int price = selling_ ? sell_price(data_, *item) : item->price;
        const std::string cost = std::to_string(price);
        text_right(target, 348, y + 5, cost, selling_ || price <= character_.gold ? kGold : kShort);
        ui::mini_icon(target, art_, ui::Mini::Coin, 334 - ui::text_width(cost), y + 3);
    }

    draw::fill_rect(target, math::Rect{40, 180, 308, 1}, kRule);
    if (row_count() > 0) {
        if (const ItemDef* item = data_.find(row_id(cursor_))) item_line(target, 40, 185, *item);
    }
    text(target, 40, 196, message_, kGold);
    text_right(target, 348, 196, "Left/Right buy or sell   C leave", kDim);
}

void HealScene::update(const InputState& input, SceneCommands& commands) {
    if (cancel(input) || (!message_.empty() && confirm(input))) {
        commands.pop();
        return;
    }
    if (!message_.empty()) return;
    if (input.just_pressed(Action::Left) || input.just_pressed(Action::Right)) no_ = !no_;
    if (!confirm(input)) return;
    if (no_) {
        commands.pop();
        return;
    }
    switch (character_.pay_for_healing(data_, healer_.fee)) {
        case HealResult::Healed: message_ = "You feel whole again."; break;
        case HealResult::NotEnoughGold: message_ = "Not enough gold."; break;
        case HealResult::NotNeeded: message_ = "You are not hurt. Keep your gold."; break;
    }
}

void HealScene::render(Image& target, const FrameInfo& info) {
    below_.render(target, info);
    dim(target);
    ui::panel(target, math::Rect{48, 52, 288, 102}, art_);

    draw_portrait(target, healer_, 58, 62);
    text_centred(target, 83, 113, healer_.title, kGold);

    ui::mini_icon(target, art_, ui::Mini::Heart, 124, 62);
    text(target, 138, 64, std::format("{}/{}", character_.hp.current, character_.hp.max));
    ui::mini_icon(target, art_, ui::Mini::Drop, 178, 62);
    text(target, 192, 64, std::format("{}/{}", character_.mana.current, character_.mana.max));
    const std::string gold = std::to_string(character_.gold);
    text_right(target, 324, 64, gold, kGold);
    ui::mini_icon(target, art_, ui::Mini::Coin, 310 - ui::text_width(gold), 62);
    draw::fill_rect(target, math::Rect{122, 77, 204, 1}, kRule);

    if (!message_.empty()) {
        text(target, 124, 92, message_, kGold);
        text_right(target, 324, 138, "Z close", kDim);
        return;
    }
    text(target, 124, 86, std::format("Heal fully for {} gold?", healer_.fee));
    const auto option = [&](int x, const char* label, bool chosen) {
        if (chosen) {
            well(target, math::Rect{x - 7, 105, ui::text_width(label) + 14, 15});
            ui::icon(target, art_, ui::Icon::Pointer, x - 24, 104);
        }
        text(target, x, 109, label, chosen ? kText : kDim);
    };
    option(150, "Yes", !no_);
    option(214, "No", no_);
    text_right(target, 324, 138, "Z choose   C leave", kDim);
}

}  // namespace fax::game
