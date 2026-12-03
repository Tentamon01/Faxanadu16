#pragma once

#include <string>
#include <vector>

namespace fax {

struct AnimationFrame {
    int cell = 0;    // sprite-sheet cell to show
    int ticks = 1;   // logic updates the frame stays visible (>= 1)
};

// A named sequence of frames. Clips are data: they come from content files,
// not from code. See content/test/spritesheets/hero.json for the format.
struct AnimationClip {
    std::string name;
    bool loop = true;
    std::vector<AnimationFrame> frames;
};

class AnimationSet {
public:
    void add(AnimationClip clip);
    // nullptr if no clip has this name.
    const AnimationClip* find(const std::string& name) const;
    std::size_t size() const { return clips_.size(); }

private:
    std::vector<AnimationClip> clips_;
};

// Plays one clip at a time, one logic tick per update().
class AnimationPlayer {
public:
    // Starts `clip` from its first frame. Calling again with the same clip does nothing,
    // so a walk animation keeps its phase while the player keeps walking.
    void play(const AnimationClip* clip);

    void update();

    // Cell to draw now. -1 if no clip is playing.
    int cell() const;
    bool finished() const { return finished_; }
    const AnimationClip* clip() const { return clip_; }

private:
    const AnimationClip* clip_ = nullptr;
    std::size_t frame_ = 0;
    int ticks_left_ = 0;
    bool finished_ = false;
};

}  // namespace fax
