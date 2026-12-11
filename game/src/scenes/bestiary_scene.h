#pragma once

#include <map>
#include <string>
#include <vector>

#include "combat/combat.h"
#include "core/scene.h"
#include "gameplay/enemy.h"
#include "resources/content_loader.h"
#include "world/tilemap.h"

namespace fax::game {

// Shows every enemy file of the world against a flat floor, with a stand-in for the hero, so each can be
// checked and tuned. Left and right walk the stand-in; Jump / Item next and previous enemy; Attack strikes in
// front of the stand-in (to see staggering); Magic puts the enemy back; Up shows the boxes. Start quits.
class BestiaryScene final : public Scene {
public:
    BestiaryScene();

    const char* name() const override { return "bestiary"; }
    void update(const InputState& input, SceneCommands& commands) override;
    void render(Image& target, const FrameInfo& info) override;

    int count() const { return static_cast<int>(entries_.size()); }
    const Enemy* enemy() const { return enemies_.empty() ? nullptr : &enemies_.front(); }

private:
    struct Entry {
        std::string path;
        EnemyTuning tuning;
    };

    void select(int index);
    void load_art(const std::string& sprite);

    std::vector<Entry> entries_;
    std::map<std::string, SpriteSheetAsset> art_;
    Tilemap map_;
    std::vector<Enemy> enemies_;  // the enemy first, then whatever it summons
    std::vector<EnemyShot> shots_;
    int index_ = 0;
    int hero_x_ = 90;
    bool show_boxes_ = false;
    long long ticks_ = 0;
};

}  // namespace fax::game
