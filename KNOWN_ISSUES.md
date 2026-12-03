# Known Issues

Status as of Milestone 1. Items are removed when fixed; new items go at the top.

## Open

1. **No gamepad support yet.** Keyboard only. Gamepad input and remapping belong to the input work, planned for a later milestone.
2. **No audio.** The SDL audio device is not opened. The mixer is part of a later milestone.
3. **Fullscreen is exclusive SDL fullscreen, not a borderless window.** It switches the window's mode; it is not tested on multiple monitors or non-16:9 displays.
4. **Window-size changes are tested only by reasoning.** The integer viewport is unit-tested for several window sizes, but the live resize path has only been checked at 1280x720 on one display.
5. **Escape quits immediately.** There is no pause menu yet.
6. **Debug overlays not implemented.** The `debug.show_fps` setting is read but nothing reads it yet.
7. **Only a Windows x64 Debug build was run and tested.** The Release build is configured but has not been executed or tested.
8. **`stb_impl.cpp` and `image_io.cpp` are compiled with warnings disabled** (`/W0`, set in `CMakeLists.txt`). The stb headers cause the warnings. `image_io.cpp` also contains project code, so that code is not warning-checked either. Fix: move the stb includes into a small separate header so only that header is compiled with `/W0`.
9. **SDL3 debug symbols (`.pdb`) are not vendored.** Debugging in MSVC uses the DLL's symbols only if they are downloaded separately from the SDL release.

## Resolved

- Build failed with missing `Action` type in `sdl_platform.cpp` (missing include). Fixed before the first commit of Milestone 1.
- Test used deprecated `fopen` (C4996 treated as error). Replaced with `std::ofstream`.
