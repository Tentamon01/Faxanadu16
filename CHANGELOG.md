# Changelog

## Unreleased – Milestone 2: Graphics engine

### Added
- Indexed-colour art: palette extraction from PNG (up to 15 opaque colours plus transparency), palettes of 16 entries (`gfx/palette`).
- Sprite sheets with grid cells and draw with transparency and horizontal flip (`gfx/spritesheet`).
- Tilesets with numbered tiles, empty tile 0, and data-driven tile animation driven by the logic tick (`gfx/tileset`).
- Tilemaps with a collision layer (none, solid, one-way up, ladder, hazard), point and box collision queries, and visible-only drawing (`world/tilemap`).
- Background layers with horizontal parallax and wrap (`world/background`).
- Camera with a dead zone, world clamping, and snap-to (`gfx/camera`).
- Data-driven animation clips and a clip player with looping and non-looping modes (`anim/animation`).
- JSON content loader for tilesets, sprite sheets and maps. Every file is validated before use; errors name the file and field (`resources/content_loader`). Format documented in `docs/CONTENT_FORMAT.md`.
- Built-in 3x5 debug font and an overlay: FPS, hero and camera position, tick count, hazard count, solid-cell and hero-box outlines (`debug/debug_text`). F1 toggles it; `--debug` starts with it on.
- Scroll test scene (default) loading `content/test/`: a 96x16-tile map with two parallax layers, animated water in a pit, a one-way platform, a wall, and a hero with idle and walk animations.
- Scene API now passes `FrameInfo` (FPS, logic tick count) to `render()`.
- `--scene` command-line option (scroll, pattern, box).
- Test content generator `tools/content/gen_test_assets.py` (Pillow, development only). Art is original and procedural.
- 70 unit tests (up from 37), including content validation errors, camera dead zone and clamp, animation timing, palette limits, tile animation, and parallax wrap.

### Verified
- `faxanadu_tests`: 70 tests, 0 failed (Debug, x64, run from the Debug folder).
- Headless run with `--debug`: the scroll scene renders the sky, hills, ground, one-way platform, hero and overlay (screenshot in `docs/screenshots/milestone2_scroll_debug_384x216.png`).
- Live window: the Right arrow moved the hero about 180 pixels in 1.5 s, with the walk cycle visible; the overlay coordinates changed to match.

### Fixed during the milestone
- Sky art was 128 px tall, leaving a black band under it at the default view height. Regenerated at 216 px.
- Test map spawn point put the hero inside the ground. Moved to y=160.
- `any_cell_with` used truncating division for boxes that start or end in negative space. Now uses floor division.

## Milestone 1: Core engine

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
