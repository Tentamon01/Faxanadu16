#include "gfx/tileset.h"

namespace fax {

Tileset::Tileset(IndexedImage image, Palette palette, int tile_size)
    : image_(std::move(image)), palette_(palette), tile_size_(tile_size) {
    if (tile_size_ > 0) {
        columns_ = image_.width() / tile_size_;
        rows_ = image_.height() / tile_size_;
    }
}

void Tileset::add_animation(TileAnimation animation) {
    animations_.push_back(std::move(animation));
}

int Tileset::resolve(int tile, long long ticks) const {
    for (const TileAnimation& animation : animations_) {
        if (animation.tile != tile || animation.frames.empty()) continue;
        const long long period = static_cast<long long>(animation.ticks_per_frame) *
                                 static_cast<long long>(animation.frames.size());
        const long long phase = ((ticks % period) + period) % period;
        const auto frame = static_cast<std::size_t>(phase / animation.ticks_per_frame);
        return animation.frames[frame];
    }
    return tile;
}

void Tileset::draw_tile(Image& target, int tile, int x, int y) const {
    if (tile <= 0 || tile >= tile_count()) return;
    const math::Rect from{(tile % columns_) * tile_size_, (tile / columns_) * tile_size_,
                          tile_size_, tile_size_};
    draw_indexed(target, image_, palette_, x, y, from, false);
}

}  // namespace fax
