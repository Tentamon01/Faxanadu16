#include "input/key_bindings.h"

#include <sstream>

namespace fax {

namespace {

constexpr const char* kNames[KeyBindings::kRebindable] = {"up",     "down",  "left", "right", "jump",
                                                          "attack", "magic", "item", "start"};
constexpr int kKeyLimit = 512;

}  // namespace

bool KeyBindings::assign(Action action, int slot, int key) {
    if (static_cast<int>(index(action)) >= kRebindable || slot < 0 || slot >= kSlots) return false;
    if (key <= 0 || key >= kKeyLimit) return false;
    auto next = keys_;
    const int old = next[index(action)][static_cast<std::size_t>(slot)];
    for (std::size_t a = 0; a < next.size(); ++a) {
        for (int& held : next[a]) {
            if (held != key) continue;
            if (static_cast<int>(a) >= kRebindable) return false;
            held = old;
        }
    }
    next[index(action)][static_cast<std::size_t>(slot)] = key;
    for (int a = 0; a < kRebindable; ++a) {
        const auto& pair = next[static_cast<std::size_t>(a)];
        if (pair[0] == 0 && pair[1] == 0) return false;
    }
    keys_ = next;
    return true;
}

std::string KeyBindings::to_text() const {
    std::ostringstream out;
    for (int a = 0; a < kRebindable; ++a) {
        const auto& pair = keys_[static_cast<std::size_t>(a)];
        out << kNames[a] << ' ' << pair[0] << ' ' << pair[1] << '\n';
    }
    return out.str();
}

bool KeyBindings::from_text(const std::string& text) {
    auto next = keys_;
    std::istringstream lines(text);
    std::string line;
    while (std::getline(lines, line)) {
        std::istringstream words(line);
        std::string name;
        if (!(words >> name)) continue;
        int a = 0;
        while (a < kRebindable && name != kNames[a]) ++a;
        int first = 0;
        int second = 0;
        if (a == kRebindable || !(words >> first >> second)) return false;
        if (first < 0 || first >= kKeyLimit || second < 0 || second >= kKeyLimit) return false;
        next[static_cast<std::size_t>(a)] = {first, second};
    }
    // Every action needs a key, and no key may do two things.
    std::array<bool, kKeyLimit> used{};
    for (std::size_t a = 0; a < next.size(); ++a) {
        if (static_cast<int>(a) < kRebindable && next[a][0] == 0 && next[a][1] == 0) return false;
        for (const int key : next[a]) {
            if (key == 0) continue;
            if (used[static_cast<std::size_t>(key)]) return false;
            used[static_cast<std::size_t>(key)] = true;
        }
    }
    keys_ = next;
    return true;
}

}  // namespace fax
