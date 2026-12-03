# Changelog

## Unreleased – Milestone 1: Core engine

### Added
- CMake project (`CMakeLists.txt`, `CMakePresets.json`) for Visual Studio 2026 x64.
- Engine core: logging (`core/log`), engine configuration with validation (`core/config`), fixed 60 Hz timing (`core/timing`), scene stack with queued commands (`core/scene`, `core/scene_stack`), application loop (`core/application`).
- Fixed-point coordinate type in 1/16 pixel units (`math/fixed.h`), integer rectangles (`math/rect.h`), deterministic xorshift RNG (`math/rng.h`).
- RGBA image buffer and drawing helpers (`gfx/image`, `gfx/draw`), integer-scale viewport calculation (`gfx/integer_scale`).
- Logical input actions with per-update press detection (`input/input_state.h`).
- Platform interface (`platform/interfaces/platform.h`) and PC implementation with SDL3 (`platform/pc/sdl_platform`): window, keyboard, nearest-neighbour presentation, F11 fullscreen.
- PNG load and save (`resources/image_io`) and a handle-based image cache with stale-handle detection (`resources/image_cache`).
- Game executable (`game/src/main.cpp`) with two test scenes: a rendering pattern scene and a movement box scene.
- Unit test executable (`tests/unit`): 37 tests covering fixed-point math, rectangles, RNG, timing, input edges, config parsing, scene stack, integer scaling, drawing, PNG round trip, and image cache.
- Vendored third-party code under `third_party/` with version and licence notes: SDL3 3.4.22, nlohmann/json 3.11.3, stb.
- Project documents: `README.md`, `BUILD_INSTRUCTIONS.md`, `KNOWN_ISSUES.md`, `CHANGELOG.md`.

### Verified
- `faxanadu_tests`: 37 tests, 0 failed (Debug, x64).
- `faxanadu.exe --frames 120 --screenshot ...`: 384x216 PNG written; pixel checks confirmed the colour bars and the one-pixel white frame at the expected coordinates.
- Window check: the pattern is displayed at 3x (1152x648) in a 1280x720 window with centred black bars, and the moving marker is visible.
