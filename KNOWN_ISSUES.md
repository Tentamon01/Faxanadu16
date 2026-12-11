# Known Issues

Status as of the Milestone 6 redraw. Items are removed when fixed; new items go at the top.

## Open

0000000000000. **Zones and screens**
   - `tools/content/gen_world_maps.py` still builds the old sizes and lacks later hand edits (portraits, the
     resized zones). Do not run it over the maps; edit the JSON, or bring the generator up to date first.
   - The cave ladders are now a full screen tall and the far backgrounds were not redrawn for the new height.
   - Checked by tests and headless pictures; the screen changes have not been walked through in a live window.

00000000000000. **Screens and loot**
   - Enemies that were chasing the hero vanish when the screen flips, and come back at their starting places.
   - Where a map's width is not a whole number of screens (the forest), the last screen overlaps the one before.
   - Checked by tests and headless pictures; the flip and the fireball have not been watched in a live window.
   - The loaf of bread has no picture of its own beyond a few drawn pixels; coins use the interface coin.

0000000000000. **Saving**
   - One book only, and only the priest writes it. The map's fallen enemies, picked-up items and opened doors are
     not saved: the world is as it is on entering.
   - Checked by unit tests and by headless pictures (write, then continue); not played in a live window.
   - There is no title screen, so continuing is automatic.

000000000000. **Mixed art styles among the townsfolk**
   - All twelve townsfolk now use the generated references. The last five (storekeeper, innkeeper, barkeep, elder,
     woman) came as one standing picture each, so their "stepping" frame is a small hop.
   - The priest and the youth were an older man and a child; the new pictures are a young woman and a teenager.
     Their lines of talk have not been rewritten to suit.
   - The new bodies do not blink, and "stepping" stands in for the little habit of each person.

00000000000. **Ranks and movement**
   - The gold and run-wait numbers for each rank are placeholders.
   - Jumps from a walk are shorter than from a run; the maps have not been played through to check every gap.
   - Walking, committed jumps and casting have been checked by tests and pictures, not played in a live window.

0000000000. **Hero editor**
   - Checked by unit tests and pictures; the mouse and typing have not been tried in a live window.
   - Only the hero. No skills learned by level, no classes, and the hero's pictures are not editable.
   - Some unit tests read `content/world`, so editing the game data can make them fail.

000000000. **Changing keys**
   - Pressing a new key has not been tried in a live window; the rules and saving are unit-tested.
   - Escape, F1, F2 and F11 are fixed, and so are Tab and Backspace. Only the world scene has the screen.
   - The README and older notes name the default keys.

00000000. **Climbing**
   - There is no pose for getting on or off a ladder: the view changes from side-on to the back in one frame.
   - The cloak is drawn shorter from behind than side-on, so that the legs can be seen.
   - The climbing has been checked frame by frame from headless captures of the game, not watched in a live window.

0000000. **Weapons put away**
   - There is no drawing or sheathing animation: the sword is simply in the hand on leaving town.
   - A shield changes defence but is not shown on the hero. Showing it raised would need new poses.
   - The status screen's portrait shows the weapon drawn, in town too.
   - Only Attack is held back in `safe` maps; magic can still be cast there.
   - Apart from `redraw_hero`, the screenshots in `docs/screenshots/` were taken before weapons were put away
     and the ladders widened.

000000. **Redraw limitations (Milestone 6 art)**
   - Checked with headless screenshots and unit tests only. Scrolling, animation and combat effects have not been judged in a live window, and there has been no full playthrough.
   - Combat numbers, prices and drops are unchanged and still not balanced.
   - The test scenes keep the earlier hero and enemies.
   - Attacking while running swaps the whole hero to the swing pose, so the legs stop and slide until the swing ends.
   - Some screenshots in `docs/screenshots/` (`redraw_ui`, `redraw_combat`) were taken before the last art touch-ups.

00000. **16-bit art pass limitations** (combat test room)
   - Animations have only been checked as still frames, not watched in motion.
   - The brute and boss art is larger than their collision boxes; hit ranges have not been retuned to match.
   - Background layers do not scroll vertically, so buildings can look detached from the ground when the camera moves up.
   - The campfire's position is fixed in code and it appears only in the combat room; it does no damage.
   - Mist and clouds are still images; they do not drift.
   - Potions and the magic bolt are drawn with rectangles in code, not from art files.
   - The cave, water, ladder and ledge tiles are not visible in the new screenshots.

0000. **Milestone 5 limitations**
   - The shop, status screen, pickups and potion key have not been played live. The rules are unit-tested; the screens were only captured headless.
   - No save: gold, items and rank are lost when the scene changes or the game closes.
   - Shop and status lists have no scrolling; they fit the current 6 shop items and 8 inventory slots.
   - Prices, drop chances and ranks are placeholders, not balanced.

000. **Presentation pass limitations**
   - Not yet built from the reference style: a title screen, tower tile sets and locked boss rooms. These belong to Milestones 6 and 8.
   - Experience and gold are counted but unused, and reset when the scene restarts.
   - The sword thrust was checked as a forced still frame, not played live.

00. **Milestone 4 limitations** (see the Milestone 4 entry in the changelog for what works):
   - Combat was not driven live with the keyboard. Melee timing, magic, and enemy aggression are covered by unit tests and a headless run only.
   - Enemy art is a first pass: two moving frames and one attack frame each, with no hurt or death animation. Tiles, the melee swing and magic are still placeholder art.
   - The animations have been checked as still images, not watched in motion.
   - The boss is a single prototype with one phase change. It has no special attack patterns, no arena, and no intro.
   - Enemies do not collide with each other, and they do not fall into hazards. They are removed when they fall out of the map.
   - Enemies chase directly; there is no pathfinding, so they can get stuck behind walls.
   - Tuning values (enemy speeds, damage, the player's 6 hit points and mana rules) are placeholders for feel, not balanced.
   - The combat room uses the test field map. There is no dedicated room layout yet.
   - Hit points and mana are not saved between scenes, and there are no pickups or UI beyond the debug overlay.

0a. **Milestone 3 limitations** (see the Milestone 3 entry in the changelog for what works):
   - Keyboard input was not driven live in a window. Jumping, ladders and drop-through are covered by unit tests and a headless run only. Run `faxanadu.exe` and try them before relying on the feel.
   - Movement uses one-pixel steps and a fixed box. There are no slopes, no moving platforms, and no corner-assist (a jump that just clips a ledge corner can stop short).
   - Walking off the left or right edge of the map, or above it, respawns the hero at the spawn point instead of blocking it.
   - Tuning values are not yet tuned for feel. They are placeholders in `content/test/player/tuning.json`.
   - Ladders: entering needs the box to overlap the ladder column. Climbing up past the top of a ladder ends climbing with no animation of getting off.
   - Landing pose (`land` clip) shows for `landing_ticks`; it is not blended with the run or idle poses.
   - The `--scene scroll` scene still moves freely with no gravity, as a Milestone 2 test.

0. **Milestone 2 limitations** (see the Milestone 2 entries in the changelog for what works):
   - Parallax is horizontal only. `parallax_*` values are applied to x; `y` is fixed.
   - Animated water and the hazard reset were checked by logic tests and by a live run, but not by eye in a screenshot: the water tiles sit in the pit, away from the start position.
   - Palette swaps and per-area palettes are not implemented. Each sprite sheet and tileset carries its own palette.
   - The debug overlay text is in a built-in 3x5 font. It is for debug output only.
   - Content loading uses the file-system paths in the content files. There is no content cache across scenes; each scene loads its own copy.
   - Window input was tested by sending the Right arrow key to the window. Diagonal movement, Up/Down, and holding keys for long periods were not tested.
   - The unit tests read `content/test/` relative to the current folder, so they must be run from the test executable's folder.

1. **No gamepad support yet.** Keyboard only. Gamepad input and remapping belong to the input work, planned for a later milestone.
2. **No audio.** The SDL audio device is not opened. The mixer is part of a later milestone.
3. **Fullscreen is exclusive SDL fullscreen, not a borderless window.** It switches the window's mode; it is not tested on multiple monitors or non-16:9 displays.
4. **Window-size changes are tested only by reasoning.** The integer viewport is unit-tested for several window sizes, but the live resize path has only been checked at 1280x720 on one display.
5. **Escape quits immediately.** There is no pause menu yet.
6. **`debug.show_fps` config setting is read but ignored.** The overlay is toggled with F1 or `--debug` instead. Decide whether the setting should control the overlay's default.
7. **Only a Windows x64 Debug build was run and tested.** The Release build is configured but has not been executed or tested.
8. **`stb_impl.cpp` and `image_io.cpp` are compiled with warnings disabled** (`/W0`, set in `CMakeLists.txt`). The stb headers cause the warnings. `image_io.cpp` also contains project code, so that code is not warning-checked either. Fix: move the stb includes into a small separate header so only that header is compiled with `/W0`.
9. **SDL3 debug symbols (`.pdb`) are not vendored.** Debugging in MSVC uses the DLL's symbols only if they are downloaded separately from the SDL release.

## Resolved

- Build failed with missing `Action` type in `sdl_platform.cpp` (missing include). Fixed before the first commit of Milestone 1.
- Test used deprecated `fopen` (C4996 treated as error). Replaced with `std::ofstream`.
