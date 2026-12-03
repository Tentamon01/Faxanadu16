# Development Roadmap – Faxanadu Enhanced

Status: **Milestone 0 in review.** Milestones are done in order. Each one ends with a tested deliverable and a commit. Nothing starts before the previous milestone is approved.

Size is a rough relative guide (S, M, L, XL), not a schedule.

| # | Milestone | Size | Deliverable |
|---|---|---|---|
| 0 | Project architecture | M | This document set, approved |
| 1 | Core engine | M | Window, loop, input, rendering test |
| 2 | Graphics engine | L | Sprites, tilemaps, camera, scrolling, parallax, pixel-perfect scale |
| 3 | Player controller | L | Controllable character in a test map |
| 4 | Combat | L | Combat prototype with enemies, damage, magic |
| 5 | RPG systems | L | Inventory, equipment, stats, XP, gold, shops |
| 6 | World systems | XL | Map transitions, towns, NPCs, dialogue, quests, save/load |
| 7 | Development tools | XL | Map editor, sprite tools, collision/event editing |
| 8 | Game content | XL | Expanded world, playable substantial game |
| 9 | SNES backend | XL | SNES prototype, budget report, emulator-tested |
| 10 | Final polish | L | Release builds, music, SFX, balancing, documentation |

## Milestone 0 – Architecture (this document set)

Exit criteria:
- [x] Environment inspected (see `ARCHITECTURE.md` section 13)
- [x] Engine architecture and module map
- [x] Rendering pipeline, data pipeline, tools, SNES plan
- [x] Technology decisions with reasons (`TECHNICAL_DECISIONS.md`)
- [x] Directory structure (below)
- [ ] **Director approval of the [DIRECTOR] decisions** (see the list at the end)

## Milestone 1 – Core engine

Goal: a running Windows application with a stable loop and a rendering test.

Includes:
- Application lifecycle, fixed 60 Hz loop with accumulator, frame timing, pause
- Platform interfaces (window, presenter, input, clock, filesystem) and the SDL3 PC implementation
- Integer-scaled, nearest-neighbour presentation of a 384x216 framebuffer
- Logging (levels, file and console), configuration file (`config/engine.json`)
- Resource handles (texture cache) and PNG loading via stb_image
- Scene stack with two test scenes
- Test runner and first tests: fixed-point math, integer-scale calculation, resource handles, config parsing
- Repository setup: Git, `.gitignore`, CMake presets, the seven project documents

Deliverable: `faxanadu.exe` opens a window, shows a rendered test pattern at the chosen integer scale, toggles scenes and fullscreen, and exits cleanly. The test executable passes.

## Milestone 2 – Graphics engine

Includes: spritesheet loading and palette handling, animation clips (data-driven), tilemap rendering with collision layer data, camera with dead zone and clamping, background layers with parallax, pixel-perfect scaling checks, debug overlay (FPS, coordinates).

Deliverable: a small test environment that scrolls and looks like a game scene, with animated tiles.

## Milestone 3 – Player controller

Includes: run, jump (variable height), gravity, terminal velocity, ground detection, one-way platforms, wall contact, ladders, coyote time and jump buffering (tuned in data), landing and animation transitions, camera follow.

Deliverable: a controllable character in a test map, with movement tests (jump height, ledge edge cases, ladder entry).

## Milestone 4 – Combat

Includes: melee attacks with per-frame hitboxes, enemy entities with data-driven state machines, enemy AI (patrol, chase, attack), hit detection, damage formula, knockback, invulnerability frames, health, a first magic spell, one boss prototype.

Deliverable: a combat test room with 3 enemy types and one boss. Combat tests pass.

## Milestone 5 – RPG systems

Includes: inventory (stacking, categories), equipment slots, stats and derived values, XP and level curves, consumables, gold, a shop with buy/sell, economy data.

Deliverable: a functional RPG prototype (a combat room with loot and a shop).

## Milestone 6 – World systems

Includes: map transitions and area loading, multiple areas, town NPCs with dialogue pages and conditions, quests (data-driven objectives and rewards), events and triggers, interactive objects, world flags, save/load with the versioned format, discovered-location tracking.

Deliverable: a small but complete playable section (a town, a field, a dungeon) with saves.

## Milestone 7 – Development tools

Includes: asset browser and validator, sprite/animation editor, map editor (tiles, layers, collision, objects, NPCs, enemies, doors, triggers, lights), event and dialogue editors, quest editor (later stage if time requires).

Deliverable: a functional content pipeline in which a new map can be built entirely in the editor and played in the game.

## Milestone 8 – Game content

Begin the expanded world: original locations, towns, dungeons, enemies, bosses, items, equipment, magic, NPCs, quests, story progression. Content is produced in regions, each with a checklist (art, collision, enemies, NPCs, quests, music, validation).

Deliverable: a substantial playable game on PC.

## Milestone 9 – SNES backend

Milestone 9 begins with an explicit budget report and a feature cut list, agreed with you before code starts.

Includes: 65816 execution and boot, PPU setup (Mode 1 layering), tilemap and sprite conversion from `content/`, palette conversion, VRAM/DMA management with area streaming, joypad input, SPC700 audio (reusing the Anaroch SNES driver), SRAM saves, ROM build, emulator test harness running the golden vectors.

Deliverable: a working SNES-compatible prototype, then increments.

## Milestone 10 – Final polish

Includes: final UI, sound effects, music, visual effects, balancing, performance work, bug fixes, save validation, controller configuration, release builds, documentation.

Deliverable: a polished PC release and a separately validated SNES build, subject to technical feasibility and rights clearance.

---

## Directory structure (proposed, created at Milestone 1)

Root: `G:\GitHub\Faxanadu\` (proposed; sits beside the other projects in `G:\GitHub`).

```
Faxanadu/
  README.md  ARCHITECTURE.md  ROADMAP.md  TECHNICAL_DECISIONS.md
  BUILD_INSTRUCTIONS.md  KNOWN_ISSUES.md  CHANGELOG.md
  CMakeLists.txt
  CMakePresets.json
  config/                 engine.json (defaults), dev.json (debug overrides)
  engine/
    core/  platform/interfaces/  platform/pc/  data/  resources/  math/
    gfx/   anim/  physics/  entity/  gameplay/  rpg/  world/  audio/
    input/ save/  debug/
  game/
    src/                  game glue only: scenes, hook registration, main()
  content/                data only, no code
    maps/  tilesets/  sprites/  animations/  enemies/  items/  equipment/
    npcs/  dialogue/  quests/  shops/  events/  flags/  areas/  ids.json
  assets/                 source art and audio, with provenance.json per folder
  tools/
    common/  asset_compiler/  asset_browser/  sprite_editor/
    map_editor/  event_editor/  dialogue_editor/  quest_editor/
  snes/
    src/                  65816 and SPC700 sources
    tools/                Node.js build scripts (content to .inc, budgets)
    build/                generated output (not committed)
  third_party/            pinned SDL3, stb_image, Dear ImGui, JSON library, each with LICENSE and VERSION
  tests/
    unit/  golden/  platform/  fixtures/saves/  fixtures/maps/
  docs/
```

Build outputs (`build/`, `out/`) are not committed.

## Content format summary (to be fixed in Milestone 1)

| Concern | Rule |
|---|---|
| Encoding | UTF-8 JSON, LF line endings |
| Header | `"schema": "faxanadu.<type>"`, `"version": <int>` |
| IDs | Strings `"<type>.<name>"` in source; numeric in packs; `content/ids.json` is append-only |
| Units | Tile = 16 px; world positions in pixels in JSON, stored as 1/16 px fixed-point at runtime |
| References | Always by ID, never by file path |
| Validation | Every load reports `file: json.path: message` and fails loudly for errors |
| Localisation | Text lives in dialogue/quest files by key, so translation is possible later |

## Initial task list (after approval, Milestone 1)

1. Create `G:\GitHub\Faxanadu`, `git init`, `.gitignore`, first commit with the seven documents.
2. Install or locate CMake 3.28+ and confirm MSVC builds a hello-world CMake project.
3. Vendor pinned SDL3 into `third_party/SDL3` with its license and version note.
4. Write `engine/core/log` and `engine/core/config` with tests.
5. Write `engine/math/fixed.h` (fixed-point type) with tests.
6. Write platform interfaces and the SDL3 PC implementation (window, input, presenter, clock).
7. Write the fixed-step loop and scene stack; two test scenes.
8. Write the integer-scale calculation and the nearest-neighbour presenter; test the scale math.
9. Vendor stb_image; write the texture resource handle cache; load a test PNG.
10. Render a test pattern at 384x216, verify on screen, record a screenshot in `docs/`.
11. Write the test runner executable and run all tests.
12. Update `BUILD_INSTRUCTIONS.md`, `KNOWN_ISSUES.md` and `CHANGELOG.md`; commit Milestone 1.

## Decisions needed from the director before Milestone 1

| ID | Decision | Recommendation |
|---|---|---|
| D1 | C++20, MSVC | Approve |
| D3 | SDL3 for OS services | Approve |
| D4 | CPU framebuffer at 384x216 default | Approve (256x224 remains a configurable preset) |
| D5 | Fixed 60 Hz, fixed-point simulation | Approve |
| D7 | JSON content with a vendored single-header parser | Approve |
| D10 | Tools in C++ with Dear ImGui | Approve |
| D12 | SNES toolchain: reuse Anaroch SNES assembler first | Approve; decide cc65 later |
| Repo | Project folder `G:\GitHub\Faxanadu` | Approve |
