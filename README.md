# Faxanadu Enhanced – 16-bit Remaster

An original, enhanced 16-bit action RPG inspired by the NES game Faxanadu (Hudson Soft, 1987).
Custom engine, written from scratch in C++20 for Windows PC. A SNES backend is planned.

This project is not affiliated with or endorsed by Hudson Soft, Nihon Falcom, Konami or Nintendo.

## Status

**Milestone 3 – Player controller: implemented and unit-tested on Windows (Debug).** The hero runs, jumps with variable height, uses coyote time and jump buffering, drops through one-way platforms, climbs ladders and respawns on hazards. Movement is data-driven (`content/test/player/tuning.json`). The graphics engine from Milestone 2 (tilesets, animated tiles, parallax, dead-zone camera, validated JSON content, debug overlay) is still in place. Live keyboard play has not been tested yet; see [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

- Build and run: [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md)
- Known issues: [KNOWN_ISSUES.md](KNOWN_ISSUES.md)
- Changes: [CHANGELOG.md](CHANGELOG.md)
- Content formats: [docs/CONTENT_FORMAT.md](docs/CONTENT_FORMAT.md)
- Screenshots (384x216 internal framebuffer): [Milestone 3 platformer](docs/screenshots/milestone3_platformer_384x216.png), [Milestone 2 scroll scene](docs/screenshots/milestone2_scroll_debug_384x216.png), [Milestone 1 pattern](docs/screenshots/milestone1_pattern_384x216.png)

Design documents:

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) – engine design, rendering pipeline, data pipeline, SNES plan
- [TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md) – decisions, reasons, alternatives, open items
- [ROADMAP.md](docs/ROADMAP.md) – milestones and task lists
