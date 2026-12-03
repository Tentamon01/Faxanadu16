#include <filesystem>
#include <fstream>
#include <string>

#include "gfx/image.h"
#include "resources/image_cache.h"
#include "resources/image_io.h"
#include "test_framework.h"

using namespace fax;

namespace {

std::filesystem::path temp_path(const char* name) {
    return std::filesystem::temp_directory_path() / name;
}

Image make_test_pattern() {
    Image image(4, 3);
    for (int y = 0; y < 3; ++y) {
        for (int x = 0; x < 4; ++x) {
            image.set(x, y, Color{static_cast<std::uint8_t>(x * 60), static_cast<std::uint8_t>(y * 80),
                                  static_cast<std::uint8_t>(x + y), static_cast<std::uint8_t>(255 - x)});
        }
    }
    return image;
}

bool same_pixels(const Image& a, const Image& b) {
    if (a.width() != b.width() || a.height() != b.height()) return false;
    for (int y = 0; y < a.height(); ++y) {
        for (int x = 0; x < a.width(); ++x) {
            if (!(a.get(x, y) == b.get(x, y))) return false;
        }
    }
    return true;
}

}  // namespace

FAX_TEST(png_round_trip_preserves_pixels) {
    const std::string path = temp_path("faxanadu_test_roundtrip.png").string();
    const Image original = make_test_pattern();
    std::string error;
    FAX_CHECK(save_png(path, original, error));

    Image loaded;
    FAX_CHECK(load_png(path, loaded, error));
    FAX_CHECK(same_pixels(original, loaded));
    std::filesystem::remove(path);
}

FAX_TEST(png_load_reports_missing_file) {
    Image image;
    std::string error;
    FAX_CHECK(!load_png("definitely/missing.png", image, error));
    FAX_CHECK(error.find("cannot open file") != std::string::npos);
}

FAX_TEST(png_load_rejects_non_png_data) {
    const std::filesystem::path path = temp_path("faxanadu_test_notpng.png");
    {
        std::ofstream file(path, std::ios::binary);
        FAX_CHECK(file.good());
        file << "this is not an image";
    }
    Image image;
    std::string error;
    FAX_CHECK(!load_png(path.string(), image, error));
    std::filesystem::remove(path);
}

FAX_TEST(image_cache_handles_become_stale_after_release) {
    const std::string path = temp_path("faxanadu_test_cache.png").string();
    std::string error;
    FAX_CHECK(save_png(path, make_test_pattern(), error));

    ImageCache cache;
    const ImageHandle first = cache.load_png(path, error);
    FAX_CHECK(first.valid());
    FAX_CHECK(cache.get(first) != nullptr);
    FAX_CHECK(cache.get(first)->width() == 4);
    FAX_CHECK(cache.live_count() == 1);

    cache.release(first);
    FAX_CHECK(cache.get(first) == nullptr);
    FAX_CHECK(cache.live_count() == 0);

    // The slot is reused, but the old handle must not resolve to the new image.
    const ImageHandle second = cache.load_png(path, error);
    FAX_CHECK(second.index == first.index);
    FAX_CHECK(second.generation != first.generation);
    FAX_CHECK(cache.get(first) == nullptr);
    FAX_CHECK(cache.get(second) != nullptr);

    cache.release(first);  // stale release is a no-op
    FAX_CHECK(cache.get(second) != nullptr);
    std::filesystem::remove(path);
}

FAX_TEST(image_cache_failed_load_returns_invalid_handle) {
    ImageCache cache;
    std::string error;
    const ImageHandle handle = cache.load_png("missing.png", error);
    FAX_CHECK(!handle.valid());
    FAX_CHECK(cache.get(handle) == nullptr);
    FAX_CHECK(!error.empty());
}
