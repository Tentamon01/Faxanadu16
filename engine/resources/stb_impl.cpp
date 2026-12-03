// Single translation unit that compiles the stb implementations.
// Warnings are suppressed here only, because stb is third-party code (see third_party/stb/VERSION.txt).

#define STB_IMAGE_IMPLEMENTATION
#define STB_IMAGE_WRITE_IMPLEMENTATION
#include <stb_image.h>
#include <stb_image_write.h>
