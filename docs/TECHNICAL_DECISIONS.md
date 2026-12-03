# Technical Decisions – Faxanadu Enhanced

Each decision lists the recommendation, the reason, the alternatives considered, and what would make us revisit it. Items marked **[DIRECTOR]** need your approval.

## D1. Language for the PC engine: C++20 **[DIRECTOR]**

- **Recommendation**: C++20, MSVC as primary compiler, warnings-as-errors in engine code.
- **Why**: control over memory layout and allocation (needed for fixed pools and deterministic sizes), strong performance, a mature Windows toolchain already installed (VS 2026), and it keeps the engine portable to other desktops later.
- **Alternatives**: C (simpler, but weaker for the data-driven modules and type safety); Rust (strong safety, but a steeper ramp and less tooling for the Dear ImGui and SDL work already planned); C# (faster to write, but GC pauses and less control over the frame budget).
- **Revisit if**: a profile shows the compositor or update loop is limited by language features rather than algorithms (unlikely at this scale).

## D2. Build system: CMake with presets **[DIRECTOR]**

- **Recommendation**: CMake 3.28+ with `CMakePresets.json` (Debug, Release, Tools). The project will also need `ninja` or the VS generator.
- **Why**: the standard for C++ on Windows and for SNES-adjacent tools; presets keep builds reproducible.
- **Alternatives**: a hand-written MSBuild solution (fragile across machines); Meson (fine, but less familiar).
- **Action needed**: install CMake, since it is not on this machine.

## D3. Platform layer: SDL3 for OS access **[DIRECTOR]**

- **Recommendation**: vendor a pinned SDL3 release for window creation, keyboard/gamepad input, audio output device, and high-resolution timers. The engine draws through its own framebuffer and only uses SDL to present it.
- **Why**: these are OS-level services the project should not reimplement, and SDL3 has the most current gamepad and audio APIs. The use of SDL does not provide rendering, gameplay or world logic, which the engine owns.
- **Alternatives**:
  - Raw Win32 + XInput + WASAPI: more control, more code (roughly thousands of lines) for no gameplay benefit. Possible later if we drop cross-platform intent.
  - SDL2: more mature, but SDL3 is the current line.
- **Rendering API choice**: SDL's 2D renderer is used only to present one streaming texture with nearest-neighbour sampling. A Direct3D 11 or Vulkan backend is not needed for the first milestones. An optional GPU shader pass (CRT-style scanline or glow) can be added later behind the presenter interface.

## D4. Rendering: CPU framebuffer at a fixed internal resolution **[DIRECTOR]**

- **Recommendation**: render the whole frame into a 384x216 RGBA buffer on the CPU, then integer-scale to the window.
- **Why**:
  - Exact pixel control for pixel art, the same mental model as SNES, and easy to test in unit tests (we can compare pixels).
  - Lighting, palette swaps and water effects become simple per-pixel passes.
  - 384x216 scales by exactly 5 to 1920x1080 and by 10 to 3840x2160, so integer scaling is clean on common displays.
  - 83k pixels per frame is cheap on a 7700K.
- **Alternatives**: GPU sprite batching (faster at very high counts, but we will not hit those counts; harder to test); 256x224 native (strictly SNES, but leaves black bars at 16:9 and gives less room for the HUD).
- **Configurability**: internal resolution is a config value (256x224, 320x180, 384x216, 512x288 are all valid presets) and the engine does not assume one size.
- **Revisit if**: the lighting or post-processing exceeds 4 ms at 1080p, then move that pass to a shader.

## D5. Simulation: fixed 60 Hz, fixed-point positions **[DIRECTOR]**

- **Recommendation**: logic runs at 60 updates per second regardless of display refresh; positions and velocities use integers in 1/16 px units.
- **Why**:
  - Matches SNES NTSC timing and makes numbers portable between targets.
  - Deterministic: the same inputs produce the same result, which enables golden tests and bug reproduction.
  - Avoids floating-point drift when comparing with SNES results.
- **Alternatives**: float physics with variable delta time (common, but the behaviour then changes with frame rate, which makes balancing and tests unreliable).
- **Consequence**: display frame rate can be higher (120/144 Hz) with interpolation disabled for sprites at first, because pixel-art jitter is more visible with interpolation than without. If a higher-rate smoothing option is wanted later, it is a presentation-only change.

## D6. Entities: fixed pools with data-defined state machines

- **Recommendation**: fixed-capacity pools per archetype; behaviour from JSON state machines (states, transitions, clips, hitboxes per frame, AI parameters).
- **Why**: predictable memory, no per-frame allocation, SNES-compatible design. Data-defined states let designers add enemies without engine code, which the requirements demand.
- **Alternatives**: a general ECS (more flexible, more indirection, not SNES friendly); scripting language (e.g. Lua) for behaviour (flexible, but it adds a dependency and a second runtime to port to 65816; deferred). Revisit scripting only if the state-machine format cannot express a needed behaviour.

## D7. Content format: JSON with schema and version **[DIRECTOR]**

- **Recommendation**: JSON for all authored content. Every file declares `schema` and `version`. Validation runs in the engine loader and in the asset compiler, with path-accurate error messages.
- **Why**:
  - Human-readable and diff-friendly for version control.
  - Readable from C++ (engine and tools), Node.js (SNES build scripts, already in use) and Python.
  - Editable by the visual tools and by hand.
- **Alternatives**:
  - TOML/YAML: nicer for hand editing, but more ambiguity and parsing cost. Not worth it here.
  - Binary authoring formats: fast, but not diffable and not hand-fixable.
  - Custom text DSL: more code to maintain and document.
- **Parser choice (pending)**: either a vendored single-header JSON library (fast to adopt, well tested, one more dependency) or a small in-house JSON parser (no dependency, roughly 600 lines, must be tested). **Recommendation: vendor a single-header library** because the parser is not a project differentiator and it is high-risk to get wrong. Director to confirm.
- **Binary packs**: release builds compile content into a binary pack (no JSON parsing at runtime) with the same schemas and IDs.

## D8. Asset source and image format

- **Recommendation**: art stored as PNG (indexed where the art is indexed); decoding through stb_image. Palette-indexed sprites are authored with a palette reference so SNES conversion is exact.
- **Why**: PNG is lossless and widely supported; stb_image is a single, public-domain file with no runtime cost beyond decoding.
- **Alternatives**: Windows WIC (OS dependency, not portable); a hand-written PNG decoder (no gain).

## D9. Audio

- **PC**: an engine-owned software mixer that writes to an SDL3 audio stream. Music is data-driven (tracks, loops, transitions between area and combat music, cross-fades); SFX are sample banks with priorities and volume groups.
- **Music source**: original composition. Authoring format and synth/sample choice are a Milestone 5 decision after an audio spike; the mixer does not depend on the choice.
- **SNES**: SPC700 driver (already started in the Anaroch SNES project) with BRR samples and a sequence format, sharing the same logical track and cue IDs as PC.

## D10. Tools: C++ with Dear ImGui, sharing engine code **[DIRECTOR]**

- **Recommendation**: C++ tool executables using Dear ImGui for the UI, linking the engine's data, physics and world modules.
- **Why**: validation, collision and map loading are identical in tool and game, which avoids the classic editor/runtime mismatch. One language, one build.
- **Alternatives**:
  - A web-based editor in Node.js/TypeScript (easier UI layout, but it would duplicate the loader and collision code in JavaScript, which is exactly the drift we want to avoid; it would also be a second implementation of the validation rules).
  - Qt (heavy dependency; not justified).
- **Trade-off accepted**: C++ UI work is slower than web UI. Dear ImGui is dense and workable for editors.

## D11. Save format

- **Recommendation**: versioned binary container with tagged sections and CRC32; atomic write via temp file then rename; keep one backup; migrations registered per version; fixture saves from every past version are kept in the test suite.
- **Why**: a JSON save is easy to corrupt by hand and slower to validate; a binary container with section tags matches the SNES SRAM model, so the logical content stays the same across targets.

## D12. SNES toolchain **[DIRECTOR]**

- **Options**:
  1. **Reuse the Anaroch SNES toolchain** (`G:\GitHub\Anaroch_SNES\tools\asm816.mjs` for the 65816 assembler, `spc700.mjs` and `spc_driver.s` for audio, `build_*.mjs` scripts, and the ares-based emulator fork). It is already proven, and it needs no external dependency.
  2. cc65 (ca65 and ld65): a mature assembler and linker with macros and segments; a new external dependency; C can be used for SNES code when it helps.
  3. WLA-DX: multi-target assembler and linker; another dependency.
- **Recommendation**: **option 1 for the first prototype**, with option 2 (cc65) as the fallback if the assembler's lack of linker segments becomes a bottleneck. Writing the SNES game in C via cc65 would be attractive for speed of development, but it changes the code size and performance budget; decide when Milestone 9 begins.
- **Note**: the Anaroch SNES assembler documents its own syntax and limits (`.bank`, `.org`, `.include`, macros). Those limits must be checked against the Faxanadu needs before commit.

## D13. Version control and documentation

- **Recommendation**: Git from day one of Milestone 1 (repository at `G:\GitHub\Faxanadu`), commit each completed milestone, keep `main` stable, and do feature work on short branches. Maintain the seven documents listed in the director's brief (README, ARCHITECTURE, ROADMAP, TECHNICAL_DECISIONS, BUILD_INSTRUCTIONS, KNOWN_ISSUES, CHANGELOG).
- **Why**: Rule 10 in the brief, and continuity between sessions (Rule 4).

## D14. Testing

- **Recommendation**: a small in-house test runner (a single executable with registered test functions and assertion macros), not a third-party framework at first. Add GoogleTest only if the runner becomes limiting.
- **Why**: fewer dependencies, and tests are simple assertions. Golden-vector tests read JSON, so the test runner needs the same data code as the game.
- **Required suites** (from the brief): collision, movement, combat, inventory, equipment, save/load, map loading, data validation, platform compatibility.

---

## The most difficult technical challenges

1. **Editor/runtime parity.** If the map editor and the game disagree about collision, content breaks silently. Mitigation: shared code and a validation pass that loads each map in headless mode.
2. **Movement feel at fixed 60 Hz with sub-pixel fixed-point physics.** Side-scrolling platformers depend on a few frames of coyote time, jump buffering and exact ledge rules. These must be tuned in data and proven with movement tests before combat is built on top.
3. **Tunnelling and collision edge cases.** Fast projectiles, thin walls, one-way platforms, ladders entered at different angles. Mitigation: substepped sweeps and a collision test matrix.
4. **Shared rules across two very different implementations.** Golden vectors are only useful if they are kept current. Each rule change requires updating the vectors, and CI-style checks run both targets.
5. **SNES VRAM, OAM and ROM budgets versus an "expanded world".** 64 KB VRAM, 128 sprites with 32 per scanline, and a cartridge size limit mean that a large open-world Faxanadu cannot fit on the SNES in one piece. The design answer is **area streaming** with per-area budgets reported by the build. Some content (large towns, extra dungeons) may need cut or reduced versions on SNES. This needs explicit approval later.
6. **Slopes and partial-tile collision.** Optional. Adds a lot of collision complexity; the default is no slopes, with flat-topped platform tiles. Decide at Milestone 3.
7. **Save compatibility across many format versions.** Mitigation: append-only IDs, fixture saves, migration functions and tests in the build.
8. **Original music and art in volume.** Art and music production is the bottleneck, not code. Planning this is a director decision (outsourcing, own production, or reduced scope). Provenance must be recorded per asset.
9. **Scope control.** The brief describes a very large game. The roadmap is therefore ordered so that every milestone produces a playable test, and content (Milestone 8) starts only after the systems it depends on have been proven.
10. **IP clearance.** Original code, art and music only. No extraction from the NES game or reference games. Distribution rights need a separate review before any public release.

## Trade-offs I am accepting

- No ECS, no scripting language, no GPU renderer in the first versions. Each can be added behind an interface when a real need shows up.
- Editors are C++ with Dear ImGui, so editor UI moves slower than a web editor would.
- SNES content will be a reduced subset of PC content in places. That is intentional and will be documented per area.
