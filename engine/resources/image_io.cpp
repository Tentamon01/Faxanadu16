#include "resources/image_io.h"

#include <algorithm>
#include <cstdint>
#include <filesystem>
#include <format>
#include <fstream>
#include <iterator>
#include <vector>

// stb declarations only. The implementations live in stb_impl.cpp.
#include <stb_image.h>
#include <stb_image_write.h>

namespace fax {

bool load_png(const std::string& path, Image& out, std::string& error) {
    std::ifstream file{std::filesystem::path(path), std::ios::binary};
    if (!file) {
        error = std::format("{}: cannot open file", path);
        return false;
    }
    std::vector<unsigned char> bytes((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());

    int width = 0;
    int height = 0;
    int channels = 0;
    unsigned char* pixels = stbi_load_from_memory(bytes.data(), static_cast<int>(bytes.size()),
                                                  &width, &height, &channels, 4);
    if (!pixels) {
        error = std::format("{}: not a readable PNG ({})", path, stbi_failure_reason());
        return false;
    }

    Image decoded(width, height);
    std::copy(pixels, pixels + static_cast<std::size_t>(width) * height * 4, decoded.data());
    stbi_image_free(pixels);
    out = std::move(decoded);
    return true;
}

bool save_png(const std::string& path, const Image& image, std::string& error) {
    if (image.empty()) {
        error = std::format("{}: cannot save an empty image", path);
        return false;
    }

    std::ofstream file{std::filesystem::path(path), std::ios::binary | std::ios::trunc};
    if (!file) {
        error = std::format("{}: cannot open file for writing", path);
        return false;
    }

    auto write_callback = [](void* context, void* data, int size) {
        auto* stream = static_cast<std::ofstream*>(context);
        stream->write(static_cast<const char*>(data), size);
    };

    const int ok = stbi_write_png_to_func(write_callback, &file, image.width(), image.height(), 4,
                                          image.data(), image.stride_bytes());
    file.close();
    if (!ok || file.fail()) {
        error = std::format("{}: failed to write PNG", path);
        return false;
    }
    return true;
}

}  // namespace fax
