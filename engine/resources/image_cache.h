#pragma once

#include <cstdint>
#include <optional>
#include <string>
#include <vector>

#include "gfx/image.h"

namespace fax {

// Opaque reference to a cached image. A stale handle (its image was released)
// is detected by its generation number, so it cannot silently point at a new image.
struct ImageHandle {
    std::uint32_t index = 0;
    std::uint32_t generation = 0;  // 0 means "no image"

    bool valid() const { return generation != 0; }
    friend bool operator==(const ImageHandle&, const ImageHandle&) = default;
};

class ImageCache {
public:
    // Loads a PNG into a new slot. On failure returns an invalid handle and sets `error`.
    ImageHandle load_png(const std::string& path, std::string& error);

    // Returns nullptr for invalid or released handles.
    const Image* get(ImageHandle handle) const;

    // Frees the image. Handles to it become invalid. Releasing a stale handle is a no-op.
    void release(ImageHandle handle);

    std::size_t live_count() const;

private:
    struct Slot {
        std::optional<Image> image;
        std::uint32_t generation = 0;
    };

    std::vector<Slot> slots_;
    std::vector<std::uint32_t> free_indices_;
};

}  // namespace fax
