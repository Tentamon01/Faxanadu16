#pragma once

#include <string>

#include "gfx/image.h"

namespace fax {

// Decodes a PNG file to RGBA8. On failure returns false and sets `error`.
// Paths are UTF-8 and handled through std::filesystem, so non-ASCII names work.
bool load_png(const std::string& path, Image& out, std::string& error);

// Writes an RGBA8 PNG. Creates no directories: the parent folder must exist.
bool save_png(const std::string& path, const Image& image, std::string& error);

}  // namespace fax
