# Faxanadu Enhanced – 16-bit Remaster

An original, enhanced 16-bit action RPG inspired by the NES game Faxanadu (Hudson Soft, 1987).
Custom engine, written from scratch in C++20 for Windows PC. A SNES backend is planned.

This project is not affiliated with or endorsed by Hudson Soft, Nihon Falcom, Konami or Nintendo.

## Status

**Milestone 1 – Core engine: implemented and tested on Windows (Debug).** Window, fixed-step loop, scene stack, integer-scaled presentation, PNG loading and the unit test suite are in place.

- Build and run: [BUILD_INSTRUCTIONS.md](BUILD_INSTRUCTIONS.md)
- Known issues: [KNOWN_ISSUES.md](KNOWN_ISSUES.md)
- Changes: [CHANGELOG.md](CHANGELOG.md)
- Verification screenshot (384x216 internal framebuffer): [docs/screenshots/milestone1_pattern_384x216.png](docs/screenshots/milestone1_pattern_384x216.png)

Design documents:

- [ARCHITECTURE.md](docs/ARCHITECTURE.md) – engine design, rendering pipeline, data pipeline, SNES plan
- [TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md) – decisions, reasons, alternatives, open items
- [ROADMAP.md](docs/ROADMAP.md) – milestones and task lists
