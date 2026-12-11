# Faxanadu Enhanced – 16-bit Remaster

An original, enhanced 16-bit action RPG inspired by the NES game Faxanadu (Hudson Soft, 1987).
Custom engine, written from scratch in C++20 for Windows PC. A SNES backend is planned.

This project is not affiliated with or endorsed by Hudson Soft, Nihon Falcom, Konami or Nintendo.

## Status

**Milestone 6 – the world: walkable and redrawn, not finished.** `faxanadu.exe` (the world scene is the default; `--scene combat` and others open the earlier test scenes) walks the town, nine interiors, the forest path and the root caves, with townsfolk, shops, a healer, enemies and a guardian. Art, interface and combat effects are redrawn in a 16-bit style. 194 tests pass on Windows in Debug and Release. Not done yet: saving, audio and gamepad support, and there has been no full playthrough or balance pass. The earlier test scenes remain. See [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

- Build and run: [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md)
- Known issues: [KNOWN_ISSUES.md](KNOWN_ISSUES.md)
- Changes: [CHANGELOG.md](CHANGELOG.md)
- Content formats: [docs/CONTENT_FORMAT.md](docs/CONTENT_FORMAT.md)
- Art quality test: [docs/ART_TEST.md](docs/ART_TEST.md)
- Screenshots (384x216 internal framebuffer), the redraw: [town](docs/screenshots/redraw_town.png), [house fronts](docs/screenshots/redraw_houses.png), [interiors](docs/screenshots/redraw_rooms.png), [forest](docs/screenshots/redraw_forest.png), [root caves](docs/screenshots/redraw_caves.png), [hero](docs/screenshots/redraw_hero.png), [townsfolk and enemies](docs/screenshots/redraw_people.png), [interface](docs/screenshots/redraw_ui.png), [combat](docs/screenshots/redraw_combat.png)
- Earlier milestones: [blue night](docs/screenshots/ambience_combat_384x216.png), [dark town](docs/screenshots/dark_combat_384x216.png), [16-bit art pass](docs/screenshots/snes_combat_384x216.png), [shop](docs/screenshots/snes_shop_384x216.png), [earlier shop](docs/screenshots/milestone5_shop_384x216.png), [status screen](docs/screenshots/milestone5_status_384x216.png), [combat style](docs/screenshots/style_combat_384x216.png), [Aseprite art](docs/screenshots/aseprite_combat_384x216.png), [Milestone 4 combat room](docs/screenshots/milestone4_combat_384x216.png), [Milestone 3 platformer](docs/screenshots/milestone3_platformer_384x216.png), [Milestone 2 scroll scene](docs/screenshots/milestone2_scroll_debug_384x216.png), [Milestone 1 pattern](docs/screenshots/milestone1_pattern_384x216.png)

Design documents:

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) – engine design, rendering pipeline, data pipeline, SNES plan
- [TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md) – decisions, reasons, alternatives, open items
- [ROADMAP.md](docs/ROADMAP.md) – milestones and task lists
