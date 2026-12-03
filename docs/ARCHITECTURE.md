# Faxanadu Enhanced – Architecture Proposal (Milestone 0)

Status: **PROPOSED – awaiting director approval.** No engine code has been written yet.

## 1. Summary

- A custom, original 2D engine written in **C++20** for the PC target, with its own game loop, scene system, tile/sprite renderer, physics, data pipeline, save system and tools.
- Only **low-level platform libraries** are used (window/input/audio via SDL3, image decoding via stb_image, UI for the tools via Dear ImGui). No game engine, framework or middleware provides gameplay, rendering or world logic.
- Content (maps, items, enemies, dialogue, quests, shops, events) lives in **editable JSON data** under `content/`, validated by the engine and by the tools. Nothing game-specific is hardcoded in the engine.
- The **SNES backend is a separate 65816 implementation**. PC and SNES share *data* and *rule specifications* (with shared golden test vectors), not source code.
- Design rule that drives everything: **every system must be expressible within SNES limits**, and the PC version adds enhancements as *optional layers* on top of the shared base data.

## 2. Principles

1. **Fixed-timestep logic at 60 Hz, integer/fixed-point simulation.** Positions are fixed-point (1/16 px). Gameplay is deterministic, which makes saves, replays, and the golden rule tests possible, and matches what the SNES can compute.
2. **Logical resolution is independent of window size.** The game renders into a fixed internal framebuffer (default **384x216**), then an integer-scaled, nearest-neighbour presentation step fills the window. Resolution is a config value, not a constant.
3. **Data-driven everything, with stable numeric IDs.** Authoring uses string IDs (`"item.iron_sword"`); the build assigns numeric IDs recorded in an append-only registry so saves never break.
4. **Tools share the runtime's code.** The map editor, collision editor and validators link the same loader, collision and data code as the game. There is no second parser to drift.
5. **Platform interfaces are thin and explicit.** Core code never calls SDL or 65816 registers directly.
6. **Fixed pools, not dynamic object graphs.** Entities (player, enemies, projectiles, NPCs, FX) come from fixed-capacity pools with data-defined behaviour. This maps to SNES OAM and RAM limits and avoids per-frame allocation on PC.

## 3. Engine module map

| Layer | Modules (folder under `engine/`) | Responsibility |
|---|---|---|
| Core | `core/` | App lifecycle, fixed-step loop, timing, logging, config, error reporting |
| Platform | `platform/interfaces/`, `platform/pc/` | Window, presenter, input, audio output, clock, filesystem. PC implementation uses SDL3 |
| Data | `data/` | JSON loading, schema/version checks, reference validation, diagnostics with file/path/line, binary pack reader |
| Resources | `resources/` | Handle-based cache for textures, tilesets, palettes, animations, sounds. Ref-counted, reloadable in tools |
| Math | `math/` | Fixed-point types, vectors, rectangles, deterministic RNG |
| Graphics | `gfx/` | Framebuffer, palette and palette swaps, tilemap and background layers, sprite drawing, camera, parallax, lighting, particles, screen transitions |
| Animation | `anim/` | Data-driven clips (frames, durations, events, loops) and a clip player |
| Physics | `physics/` | Tile collision queries, AABB sweeps, ground/wall/ceiling detection, ladder and climb surfaces |
| Entities | `entity/` | Fixed pools for actors, projectiles, triggers and FX; actor state machines defined in data |
| Gameplay | `gameplay/` | Player controller, combat resolution, damage formulas, enemy behaviour, magic, hazards, interactions |
| RPG | `rpg/` | Stats, experience, levels, inventory, equipment slots, consumables, gold, shops |
| World | `world/` | Maps, areas, transitions, NPCs, dialogue runner, quests, events, world flags |
| Audio | `audio/` | Mixer, music player with area/combat transitions, SFX bank, volume groups |
| Input | `input/` | Logical actions (Left, Jump, Attack, Magic…) mapped from keyboard/gamepad, rebindable |
| Save | `save/` | Versioned save container, sections, checksums, migrations, atomic writes |
| Debug | `debug/` | FPS, coordinates, collision/hitbox overlays, map bounds, entity list, pool usage. Compiled out of release |

The **game** (`game/`) contains only glue: scene registration, the title/town/dungeon scene subclasses, and game-specific hook names used by data. It contains no engine logic.

### Dependency direction

```
game  ->  world, rpg, gameplay, audio, save, ...  ->  gfx, physics, entity, data, resources  ->  math, core
platform/pc implements platform/interfaces; engine core never includes SDL headers
```

Rules enforced by the build: `engine/` must not include `game/` or `tools/`; only `platform/pc/` may include SDL headers.

## 4. Scene and entity model

- **Scene stack**: `Scene` has `Enter / Update(fixed dt) / Render / Exit`. Stack push/pop for pause menus, dialogue, shops. Transitions (fade, iris, wipe) are a scene-level effect.
- **Entities**: one struct per archetype with fixed-capacity pools (`Pool<Actor, 64>` etc.). Behaviour is a **data-defined state machine** (states, transitions, animation clip per state, attack hitboxes per frame). This is simpler than a general ECS and maps cleanly to SNES, where a generic component system would be too expensive.
- **Why not an ECS**: an ECS costs indirection and memory that the SNES cannot afford, and a 2D action game with ~64 active actors does not need its flexibility. Revisit only if profiling says so.

## 5. Rendering pipeline (PC)

Per display frame:

1. **Input snapshot** (once per frame, from the platform layer).
2. **Fixed updates**: the logic accumulator runs 0..N updates of 1/60 s (capped to avoid spiral of death).
3. **Render to internal framebuffer** (384x216, 32-bit RGBA, CPU-side) in this order:
   1. Far background (static or slow parallax, pre-rendered layers)
   2. Mid background (parallax, animated tiles such as water and fire)
   3. Tile layer (behind actors)
   4. Actors and projectiles, sorted by a per-layer y-order
   5. Tile foreground (in front of actors)
   6. Particles and visual effects
   7. Lighting pass (multiply light map, additive glow, per-area ambient)
   8. Weather and screen-space effects
   9. HUD and text (always pixel-exact, never affected by lighting)
4. **Present**: the platform layer uploads the framebuffer to a streaming texture and draws it with **nearest-neighbour sampling** at the largest **integer scale** that fits, letterboxed. Non-integer scaling is an option, never the default. Texture filtering is never linear.

Why CPU composition at this resolution: 384x216 is about 83k pixels. A CPU pass per frame is a few milliseconds at most on the target hardware, and it keeps lighting, palette swaps and per-pixel effects simple, testable and identical in tools. If a profile shows a problem, the compositor can move to a GPU shader without changing the scene code.

### Pixel-art and PC enhancements

Art is authored once in a **base layer** that respects SNES constraints: 4bpp indexed sprites, at most 15 colours per sprite palette, palette slots assigned per area. The PC build may add optional **enhancement layers** per asset: extra highlight or shadow passes, translucent water, glow sprites. The SNES build ignores those layers. This keeps one art source of truth and documents the difference per asset.

## 6. Coordinates, units and collision

- Tile size: **16x16 metatiles** (SNES builds them from 8x8 tiles). Collision is defined per metatile and per 8-pixel sub-cell so SNES and PC agree.
- Units: positions in 1/16 px fixed-point; velocities in 1/16 px per frame.
- Collision: axis-separated sweep (move X, resolve; move Y, resolve) with a maximum step per substep so fast projectiles cannot tunnel. Ground checks use the same query, not a separate ray system, so behaviour is identical in both targets.
- Collision types: `solid`, `one_way_up` (platform from below), `ladder`, `climb_wall`, `hazard`, `water`, `slope_left/right` (planned, optional; see challenges).

## 7. Content and data pipeline

- **Authoring format: JSON** (one file per entity, map or table), under `content/`. Each file has `"schema"` (name) and `"version"` (integer).
- **Asset sources** (PNG, source files, audio stems) live in `assets/` with a provenance record per asset.
- **Asset compiler** (`tools/asset_compiler/`, C++, links the engine's data code): validates all content, resolves string IDs to numeric IDs via `content/ids.json`, packs textures and maps into a binary pack for PC release builds. Debug builds load JSON and PNG directly for fast iteration.
- **Validation**: every error reports file, JSON path, and what was expected (e.g. `content/maps/town_01.json: layers[2].data: tile 4096 exceeds tileset size 256`). Missing references are errors; unused content is a warning.
- **Stable IDs**: `ids.json` is append-only. Removing content marks an ID retired; it is never reused. Saves store numeric IDs, so this rule protects existing saves.
- Format summary: see the content format table in `ROADMAP.md`. The full schemas are written in Milestone 1.

Example map sketch (illustrative, not final):

```json
{
  "schema": "faxanadu.map",
  "version": 1,
  "id": "map.town_01",
  "size": { "w": 120, "h": 27 },
  "tileset": "tileset.town_main",
  "layers": [
    { "name": "back_far", "kind": "background", "parallax": 0.3, "image": "bg.town_sky" },
    { "name": "tiles", "kind": "tile", "data": [ "...rle or flat array..." ] },
    { "name": "collision", "kind": "collision", "data": [ "..." ] }
  ],
  "objects": [
    { "type": "npc", "id": "npc.innkeeper", "x": 384, "y": 224 },
    { "type": "door", "to": "map.town_02", "entry": "west", "x": 1904, "y": 288 }
  ],
  "lights": [ { "x": 640, "y": 160, "radius": 96, "color": "#ffb060" } ]
}
```

## 8. Platform abstraction

| Interface | PC implementation (Milestone 1+) | SNES implementation (Milestone 9) |
|---|---|---|
| Window / presenter | SDL3 window, streaming texture, integer scale | Fixed 256x224 (or 256x240) output, no window |
| Input | Keyboard and gamepad mapped to logical actions | Joypad registers, auto-read at VBlank |
| Audio | SDL3 audio stream + engine mixer; music and SFX via data | SPC700 driver, sequence and BRR samples in APU RAM |
| Files / saves | Versioned binary saves, atomic write | SRAM blocks with checksums, double-buffered |
| Timing | Fixed 60 Hz accumulator on high-resolution clock | VBlank-driven frame loop |
| Rendering data | Indexed tiles/sprites expanded to RGBA at load | VRAM, OAM, CGRAM via DMA during VBlank |

The **logic and data interfaces** are the same; only the implementations differ. The full differences list is part of the platform plan (see section 10).

## 9. Tools

All tools are C++ executables under `tools/` that link the engine's `data`, `physics`, `world` and `gfx` modules and draw their UI with Dear ImGui through the same renderer. This gives editor/runtime parity: what the map editor shows as blocked is blocked in game.

| Tool | Purpose | Notes |
|---|---|---|
| Asset browser | Browse content, find unused or broken references | First tool built, used to check everything else |
| Sprite/animation editor | Import spritesheets, define frames, timing, states; preview | Writes `content/animations/*.json`, previews with the real clip player |
| Map editor | Tiles on layers, background/foreground, collision, objects, NPCs, enemies, doors, triggers, lights, map size | Writes map JSON; undo/redo; reloads changed files |
| Collision editor | Paint collision types on the metatile grid | Built into the map editor as a mode |
| Event editor | Trigger/event graph as data (conditions, actions) | Keeps logic in data, not code |
| Dialogue editor | Pages, conditions, choices, speakers | Writes dialogue JSON |
| Quest editor | Objectives, rewards, prerequisites | Writes quest JSON |

Tools will be built one at a time, starting with the asset browser and validator at Milestone 7. Until then, the JSON is authored by hand against the validator.

## 10. SNES backend (planned)

- **Language and toolchain**: 65816 assembly. The prior Anaroch SNES project already contains a working toolchain on this machine: `asm816.mjs` (a 65816 assembler in Node.js, LoROM output), `spc700.mjs` and `spc_driver.s` (SPC700 driver work), and an ares-based emulator fork for testing. Recommendation: **reuse this toolchain** for consistency and zero external dependencies. Alternative: cc65 (ca65/ld65). See `TECHNICAL_DECISIONS.md`.
- **Data path**: the same `content/` JSON is converted by Node.js scripts (already the pattern in the Anaroch SNES tools) into `.inc` tables and binary blobs: tilemaps, sprite cell tables, palettes, collision bitmaps, map records, dialogue text.
- **Budgets** are tracked per area: VRAM tile budget, OAM sprite count, CGRAM palette count, ROM bank usage, SPC700 sample RAM. A budget report is generated by the build (extending the existing `tile_budget.py` approach).
- **Rendering**: Mode 1 style layering (BG1/BG2 4bpp, BG3 for status or far backdrop). Sprites use the 128-entry OAM with a per-scanline cap of 32; the design keeps 8 to 16 active sprites per screen where practical.
- **Area streaming**: tile graphics are swapped via DMA during transitions. Only one area's tile set is resident in VRAM at a time.
- **Save**: SRAM with two checksummed slots (the same logical save sections as PC, in a fixed-size binary layout).

Platform differences that must be documented as they arise (initial list):

| Feature | PC | SNES |
|---|---|---|
| Resolution | 384x216 default, configurable | 256x224 |
| Colour | 32-bit RGBA, any colour | 15-bit, 256 CGRAM entries, 16-colour sprite palettes |
| Sprites | Limits set by the engine (configurable) | 128 total, 32 per scanline |
| Lighting | Per-pixel light map | Not available; use palette fades and pre-baked shading |
| Parallax | Arbitrary layers | Limited to BG layers and HDMA tricks |
| Water/fire animation | Full-frame procedural | Tile-swap animation via DMA |
| Music | Original, streamed/synth, mixer-based | SPC700 driver, BRR samples in 64 KB APU RAM |
| Save | Versioned file, unlimited | SRAM (cartridge size limit) |
| Weather/particles | Enhanced count and effects | Reduced count, fixed sprites |

## 11. Shared game data and golden rules

- **Shared data**: maps, items, equipment, enemies, dialogue, quests, shops, progression tables, gameplay tuning, world flags.
- **Shared rules**: damage formulas, level-up curves, drop tables, and the collision-movement rules are specified as **golden vectors** (JSON input state → expected output). The PC unit tests and the SNES emulator harness run the same vectors. Any drift between the two implementations fails a test.
- **Not shared**: source code, rendering code, audio drivers, platform code.

## 12. Save system

- **PC**: binary container, magic `FXSV`, format version, a list of tagged sections (player, inventory, equipment, flags, quests, world, discovered locations), per-section CRC32 and an overall checksum. Written to a temporary file, then renamed over the previous save; the last good save is kept as a backup. Loader validates sizes, IDs and ranges before it applies anything.
- **Migrations**: each format version has a registered migration function. Tests load old-format fixtures (stored in `tests/fixtures/saves/`) on every build.
- **SNES**: fixed-layout SRAM blocks with checksums and two slots, matching the same section list.

## 13. Build and dependencies

| Dependency | Purpose | Why needed | Status |
|---|---|---|---|
| SDL3 (vendored, pinned) | Window, input, audio device, clock | OS access the project should not reimplement | Not yet installed |
| stb_image (single header) | Decode PNG for art | Writing a PNG decoder adds risk for no gameplay value | Not yet vendored |
| Dear ImGui | Tool UIs only (never in the game build) | Building a UI toolkit for editors is not the project's goal | Not yet vendored |
| A JSON parser | Read content | Parser choice is pending: a vendored single-header library or a small in-house parser (see decisions) | Pending |

Compiler and environment check (this machine):

- Windows 11 Pro, Intel i7-7700K, 16 GB RAM, NVIDIA RTX 2080 SUPER.
- **MSVC** (Visual Studio 2026 Community, toolset 14.51) is installed. This is the primary compiler.
- **CMake** was not found on PATH or in the default Visual Studio location. It needs to be installed (3.28 or later) or located before Milestone 1.
- **Git** 2.x and **Node.js 24** and **Python 3.12** are installed. Node is used by the SNES tools; Python is optional.
- MSYS2 with g++ is present but not used as the primary toolchain.
- No Vulkan SDK or SDL dev package is installed. SDL3 is fetched and pinned by the project.

## 14. Expected risks

See `TECHNICAL_DECISIONS.md` section "Most difficult technical challenges" for the full discussion.
