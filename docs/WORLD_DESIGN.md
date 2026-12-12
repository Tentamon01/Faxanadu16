# World Design (draft for the director)

This builds on [WORLD_PLAN.md](WORLD_PLAN.md): one climb up a dying world tree, five regions, roots to crown.
Everything here is a proposal. Names are working names. Nothing is built yet.

## The idea in one paragraph

Towns are small and safe. **Between them, each region has a big open field**: a grid of screens you can wander in
any order, with a main road, side paths, landmarks seen from far off, and things worth leaving the road for. The
road leads to the next town and to the one **required dungeon** that opens the way up. Off the road are **optional
dungeons**, **secret places** (a hidden shop, a hidden spell, a hidden room) and small rewards for looking. A
player who only follows the road finishes the story; a player who explores is stronger and finds the best gear.

## Fields: how big, how built

- A field is one map made of whole screens (a screen is 24 x 14 tiles, 384 x 224 px). Screens change as in
  Zelda: the view glides one screen when the hero crosses an edge, and enemies on a screen start afresh.
- Size: **8 x 3 screens** for an ordinary field (about 3,000 px across), larger for a hub. The Roots field is the
  current forest grown to this size. Rows are not flat: ledges, cliffs, ladders and drops make the vertical screens
  matter.
- Each screen has a **purpose** (road, camp of enemies, view, secret, rest spot) and is checked for the rule that
  the hero never arrives next to an enemy (already enforced: they start 120 px in from the sides).
- Fields connect to towns, dungeons and secret rooms by **doors** (as now). Fields do not connect to each other
  by screen edges; the road ends at a town gate, which keeps every map a size the engine and editor handle well.

## Things to find (the vocabulary)

| Kind | What it is | How it is found |
|---|---|---|
| Landmark | a tree, tower, ruin or light seen across several screens | the eye; it points to a place |
| Optional dungeon | a short (6-15 screens) dungeon with a mini-boss and one real reward | a door off the road, sometimes behind a puzzle |
| Secret room | a room with a chest, a spell, a stat boost or a shop | a hidden door, a breakable wall, an odd gap in a ledge |
| Hidden shop | a merchant with stock the towns never have (and fair prices) | a secret room; once found it stays on the map |
| Rest spot | a bench, spring or shrine that heals a little | the road, sometimes off it |
| Lore stone | a short text about the tree and its past | the roads and the dungeons |

Secrets are **fair**: each has a clue (a cracked wall, a draught of leaves, a lone torch, a villager's rumour),
none needs an item the player cannot have yet, and each is remembered once found.

## Story, draft

The fuller spine (cast, the truth under the sickness, the Wayhall, the ending choice) is in [STORY.md](STORY.md).

The world is one enormous tree, and it is dying from the top. Its leaves, light and water used to run all the way
down to the roots; now the crown is dark, the water below has gone foul, and every region sits under a different
sickness. The hero lives in Root Town, at the foot of the trunk, where the well has just turned. The elder sends
the hero to the root caves, where a guardian sits on the key to the trunk. Above that, region by region, the hero
learns who is blighting the tree and why, and how it can be healed rather than felled.

Beats, by region:

1. **Roots.** The well is foul. Forest to the root caves. The guardian is not evil: it is sick, and its fall opens
   the way. The elder knows more than he says. *Open field:* the Rootwood.
2. **Lower trunk.** A trading village that lives on the trade of those who climb. Flooded galleries inside the
   trunk. Someone has been taking water for themselves. *Open field:* the Hollow.
3. **Branches.** Wind, cliffs, bridges, a mountain village that cut itself off. A lift that has to be mended.
   First hint that the blight comes from above on purpose. *Open field:* the Windreach.
4. **High boughs.** Snow, a haunted settlement, a blighted wood. The ancients' rite is learned here. The
   hero meets the one who is feeding the sickness. *Open field:* the Frostbough.
5. **Crown.** The ancient settlement and the final stronghold. The choice: end the blight by force, or heal it.

Characters to write (all original): the elder; the guardian; a rival climber who is always one region ahead and
turns out to be both help and warning; the hidden merchant who appears in every region's secret place; the one
who feeds the blight.

## What each region needs (checklist)

For each region: town (interiors, people, shops, a healer, an inn), the open field (8 x 3 screens or more), the
required dungeon with its boss, **two** optional dungeons, **three to five** secrets (one hidden shop), music,
an enemy set (see BESTIARY.md), 15-25 lines of lore and rumour. Five regions: 5 towns, 5 fields, 5 required dungeons,
10 optional dungeons, 15-25 secrets.

## What the engine and tools still need

The director has scrapped the map editor. Maps are written as **text layouts** instead (see below). The work that
has to come before the content:

1. **A bestiary engine** (see [BESTIARY.md](BESTIARY.md)): more kinds of behaviour, ranged attacks, scripted
   mini-boss and boss patterns. This is now the biggest item, because the world is full of enemies.
2. **World flags** (done: chests and secret walls, flags saved; switches and hidden doors still to do) (the plan's step 3): remember "boss defeated", "door opened", "secret found", "shop
   discovered"; used by dialogue, doors, shops and the map.
3. **Chests, switches, locked and hidden doors**, and a **breakable wall** collision type for secret rooms.
4. **Text map layouts** (done: docs/LAYOUT_FORMAT.md, caves theme): a map is a small text file (one character per tile, a legend, and a list of doors, people,
   enemies and secrets), turned into the map JSON by a tool. Easy to write and to read in a diff, no editor needed.
   `tools/content/gen_world_maps.py` is the start of this; it needs bringing up to date first.
5. **A world map screen** showing the screens you have visited, with the secrets you found marked.
6. **Save of the world state** (flags, chests opened, secrets found). The church save exists; it stores the hero,
   not the world.
7. More tests for maps: every door has a partner, every map is whole screens (done), every secret has a clue and
   is reachable, every enemy file loads and fits its region's numbers.

## Proposed order of work

1. The bestiary engine (new behaviours, enemy projectiles, boss patterns) with a **bestiary viewer** to see each
   enemy move and attack, and a validator.
2. Flags, chests, switches, hidden doors and breakable walls.
3. Text map layouts and the tool that builds them.
4. Rebuild the **Roots** as the pattern region (Rootwood field built, as a first pass): Rootwood (8 x 3 screens), the root caves as a proper dungeon with a
   mini-boss and the boss, two optional dungeons, a hidden shop and three secrets, and the first set of new
   enemies. Playtest and keep or change the pattern.
5. Repeat the pattern for the four regions above it, one at a time.

## Decisions wanted from the director

- Is the **story above** the right spine (a dying tree, a rival, a choice at the end), or do you have your own?
- **Field size**: 8 x 3 screens per region is a starting point. Bigger, or smaller and denser?
- **Secrets**: fair clues, as described, or harder to find?
- Should the hidden merchant be **one recurring character** (a small story of his own) or a different person each
  time?
