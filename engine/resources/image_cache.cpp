#include "resources/image_cache.h"

#include "resources/image_io.h"

namespace fax {

ImageHandle ImageCache::load_png(const std::string& path, std::string& error) {
    Image image;
    if (!fax::load_png(path, image, error)) {
        return ImageHandle{};
    }

    std::uint32_t index;
    if (!free_indices_.empty()) {
        index = free_indices_.back();
        free_indices_.pop_back();
    } else {
        index = static_cast<std::uint32_t>(slots_.size());
        slots_.emplace_back();
    }

    Slot& slot = slots_[index];
    slot.generation += 1;  // generation 0 is reserved for "no image"
    slot.image = std::move(image);
    return ImageHandle{index, slot.generation};
}

const Image* ImageCache::get(ImageHandle handle) const {
    if (!handle.valid() || handle.index >= slots_.size()) return nullptr;
    const Slot& slot = slots_[handle.index];
    if (slot.generation != handle.generation || !slot.image) return nullptr;
    return &*slot.image;
}

void ImageCache::release(ImageHandle handle) {
    if (!handle.valid() || handle.index >= slots_.size()) return;
    Slot& slot = slots_[handle.index];
    if (slot.generation != handle.generation || !slot.image) return;
    slot.image.reset();
    free_indices_.push_back(handle.index);
}

std::size_t ImageCache::live_count() const {
    std::size_t count = 0;
    for (const Slot& slot : slots_) {
        if (slot.image) ++count;
    }
    return count;
}

}  // namespace fax
