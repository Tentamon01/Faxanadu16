# World Plan

Soundtrack work is paused by the director until the world exists. The title and main town themes are approved.

## Shape of the world

One continuous climb up a dying world tree, from the roots to the crown. Each region is higher than the last, so the
player can see where they came from and where they are going. All place names below are working names.

| Order | Region | Places | Gate to the next region |
|---|---|---|---|
| 1 | Roots | main town, forest path, root caves | a key from the cave's guardian |
| 2 | Lower trunk | merchant village, hollow-wood, flooded galleries | a climbing item |
| 3 | Branches | mountain village, wind bridges, old ruins | restoring a broken lift |
| 4 | High boughs | snow village, haunted settlement, blighted wood | a rite learned from the ancients |
| 5 | Crown | ancient settlement, the final stronghold | ending |

## First playable section (Milestone 6)

| Area | Contains | New art needed |
|---|---|---|
| Main town | buildings with interiors: general store, weapon smith, armorer, magic shop, inn, tavern, elder's house, church, healer's house; 8-10 people | buildings, interiors, townsfolk |
| Forest path | scrolling field, the existing three enemy types, a locked gate, a hidden chest | forest tiles and background |
| Root caves | vertical dungeon with ladders, switches, the existing boss | cave tiles and background |

Town services:

- **Several shops**, each with its own stock (general goods, weapons, armor, magic).
- **A church**, where the player saves the game.
- **A healer**, who restores the player fully for a fee. The place must not look like a hospital: a herbalist's
  cottage with drying herbs and a hearth, in the same style as the rest of the town.

Story of the section: the town's well has turned foul; the elder sends the hero through the forest to the root
caves; the guardian there holds the key to the trunk.

## Build order

1. Several maps and doors between them (area loading, transitions). **Done**, with placeholder maps:
   `faxanadu.exe --scene world`.
2. People you can talk to (dialogue with pages and conditions). **Pages and first/later visits done**;
   conditions come with world flags in step 3.
3. World flags, triggers, chests, switches and locked doors.
4. One main quest and two small ones.
5. Save and load.
6. The three areas filled out with art.

Steps 1-5 use placeholder tiles, so the section is playable before the art is finished. Each step ends with tests
and a local commit.

Enemies are in the forest and caves (added ahead of step 3). The four shops and the healer work (items and gold last until the game closes). The church save comes with step 5.

## Art

The director confirmed that art is needed for the forest and the rest of the game, not only the town.

The new hero is in the combat and platformer scenes. The test enemy, tavern, ground, background and brazier are
still not used by the game (see ART_TEST.md); they move in during step 6 along with the new area art.

## Not in this section

Map editor and other tools (Milestone 7), the other four regions (Milestone 8), SNES build (Milestone 9).
