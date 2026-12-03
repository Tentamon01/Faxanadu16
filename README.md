# Faxanadu Enhanced – 16-bit Remaster

An original, enhanced 16-bit action RPG inspired by the NES game Faxanadu (Hudson Soft, 1987).
Custom engine, written from scratch in C++20 for Windows PC. A SNES backend is planned.

This project is not affiliated with or endorsed by Hudson Soft, Nihon Falcom, Konami or Nintendo.

## Status

**Milestone 5 – RPG systems: implemented and unit-tested on Windows (Debug).** The combat room now has loot, a shop, a status screen, equipment and ranks. The combat test room has melee and magic for the hero, three enemy types with patrol, chase, windup, attack and hurt states, and a boss with a second phase. Enemies and the player use hit points, knockback and invulnerability frames. Enemy and encounter files are data-driven (`content/test/enemies/`, `content/test/encounters/`). The player controller from Milestone 3 (jumping, ladders, one-way platforms) and the Milestone 2 graphics engine are still in place. Live keyboard play has not been tested yet; see [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

- Build and run: [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md)
- Known issues: [KNOWN_ISSUES.md](KNOWN_ISSUES.md)
- Changes: [CHANGELOG.md](CHANGELOG.md)
- Content formats: [docs/CONTENT_FORMAT.md](docs/CONTENT_FORMAT.md)
- Art quality test: [docs/ART_TEST.md](docs/ART_TEST.md)
- Screenshots (384x216 internal framebuffer): [blue night](docs/screenshots/ambience_combat_384x216.png), [dark town](docs/screenshots/dark_combat_384x216.png), [16-bit art pass](docs/screenshots/snes_combat_384x216.png), [shop](docs/screenshots/snes_shop_384x216.png), [earlier shop](docs/screenshots/milestone5_shop_384x216.png), [status screen](docs/screenshots/milestone5_status_384x216.png), [combat style](docs/screenshots/style_combat_384x216.png), [Aseprite art](docs/screenshots/aseprite_combat_384x216.png), [Milestone 4 combat room](docs/screenshots/milestone4_combat_384x216.png), [Milestone 3 platformer](docs/screenshots/milestone3_platformer_384x216.png), [Milestone 2 scroll scene](docs/screenshots/milestone2_scroll_debug_384x216.png), [Milestone 1 pattern](docs/screenshots/milestone1_pattern_384x216.png)

Design documents:

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) – engine design, rendering pipeline, data pipeline, SNES plan
- [TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md) – decisions, reasons, alternatives, open items
- [ROADMAP.md](docs/ROADMAP.md) – milestones and task lists
