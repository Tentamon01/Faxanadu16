#include "anim/animation.h"

namespace fax {

void AnimationSet::add(AnimationClip clip) {
    clips_.push_back(std::move(clip));
}

const AnimationClip* AnimationSet::find(const std::string& name) const {
    for (const AnimationClip& clip : clips_) {
        if (clip.name == name) return &clip;
    }
    return nullptr;
}

void AnimationPlayer::play(const AnimationClip* clip) {
    if (clip == clip_ && clip != nullptr) return;
    clip_ = clip;
    frame_ = 0;
    finished_ = false;
    ticks_left_ = (clip_ && !clip_->frames.empty()) ? clip_->frames[0].ticks : 0;
}

void AnimationPlayer::update() {
    if (!clip_ || clip_->frames.empty() || finished_) return;
    if (--ticks_left_ > 0) return;

    ++frame_;
    if (frame_ >= clip_->frames.size()) {
        if (clip_->loop) {
            frame_ = 0;
        } else {
            frame_ = clip_->frames.size() - 1;
            finished_ = true;
            return;
        }
    }
    ticks_left_ = clip_->frames[frame_].ticks;
}

int AnimationPlayer::cell() const {
    if (!clip_ || clip_->frames.empty()) return -1;
    return clip_->frames[frame_].cell;
}

}  // namespace fax
