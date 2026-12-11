# Bestiary Plan (draft for the director)

The world needs a lot of enemies, of every size, with mini-bosses and real bosses. Everything here is a
proposal. Today the game has four enemies (grunt, bat, brute, the guardian) that share one behaviour: patrol,
chase, wind up, strike. That is the thing to grow.

## How many

| Per region | Count |
|---|---|
| Ordinary enemies | 8 to 10, of which 2 or 3 are stronger **variants** of earlier ones (new colours, new numbers) |
| Mini-bosses | 3 (one for each optional dungeon, one guarding something in the required dungeon) |
| Boss | 1 (the required dungeon) |

Five regions: about 45 ordinary enemies (30 truly different, 15 variants), 15 mini-bosses, 5 bosses, and a final
boss with several forms. Variants are the cheap multiplier: the same behaviour in a new body and a tougher set
of numbers appears in the next region as a warning of what is coming.

## Sizes

| Class | Box (px) | Examples | Notes |
|---|---|---|---|
| Tiny | up to 10 x 10 | gnats, spores, beetles | come in swarms, die to one blow |
| Small | about 16 x 16 | hoppers, bats, crawlers | the common enemy |
| Medium | about 24 x 36 | soldiers, wolves, archers | as tall as the hero |
| Large | about 40 x 48 | brutes, treants, knights | mini-bosses, a few ordinary |
| Huge | about 64 x 64 | bosses | fill a third of a screen |
| Colossal | spans a screen | the last bosses | several parts, each with its own hit points |

A screen is 384 x 224 and the hero is 44 tall, so a Huge boss is a third of the height and a Colossal one is
bigger than the view.

## Behaviours (what makes enemies different, not just their pictures)

Data-driven: the enemy file names a behaviour and its settings. These are the ones to build:

| Behaviour | What it does |
|---|---|
| Walker | patrols a ledge, turns at edges (today's grunt) |
| Charger | winds up, then runs in a straight line and crashes into walls |
| Hopper | jumps at the hero in arcs |
| Flyer (swoop) | circles high, then dives (a better bat) |
| Floater | drifts in a wave, drops things or fires |
| Shooter | stands off and fires straight or lobbed shots (needs enemy projectiles) |
| Shield-bearer | blocks blows from the front, hit it from behind or from above |
| Ambusher | hidden in floor, wall or ceiling until the hero is near |
| Crawler | follows walls and ceilings |
| Summoner | calls smaller enemies (limited) |
| Splitter | breaks into smaller ones when killed |
| Teleporter | vanishes and reappears nearby |
| Mimic | looks like a chest or a harmless thing |

Every enemy can have a **tell** (a short, readable windup) and a weak point; both are in the data.

## Mini-bosses and bosses

- A **mini-boss** is a Large enemy with one or two special attacks and a small arena (a room, or a screen of the
  field). It drops a good reward and its defeat is remembered (flags).
- A **boss** has **phases** (by hit points), a list of **moves** (windup, active frames, hitbox or projectile or
  summon or movement) and rules for the arena (walls that move, hazards, adds). Moves are data, in the enemy file,
  so a new boss is mostly content, not code.
- Every boss has a **tell** for every move, a place to stand that is safe, and a moment to strike. They are
  hard but fair; the hero is meant to win by learning, not by levelling.
- The guardian of the root caves is the first and is rebuilt on this system.

## Numbers

Each region has a band of hit points, damage, experience and gold, written down and checked by a test, so the
curve cannot drift: ordinary enemies take 2 to 4 hits at the start of a region, mini-bosses 15 to 25, bosses
50 or more over phases. The coins and bread rules stay: enemies leave their gold as coins, and only some leave
bread.

## Art

Each enemy needs a sprite sheet: idle, move, attack (with the tell), hurt and a small death. Two ways:

1. **Reference sheets from the director** (as for the townsfolk): one sheet per region of 8 to 10 enemies, and
   one for the mini-bosses and the boss. I turn them into true pixel art for the game (the same importer approach).
2. **Drawn in code** (`tools/art/build_enemies.py`), as the first four were. Slower for large bosses, fine for
   small and tiny enemies and variants.

Variants are done by changing the palette, so they cost almost nothing.

## Tools to build with it

- **Bestiary viewer**: a scene that shows each enemy against a flat floor, plays its moves on a key press, and
  shows its box and hit boxes. This is how each enemy gets checked and tuned.
- **Validator test**: every enemy file loads, has a sprite, a behaviour and numbers inside its region's band.

## Order of work

1. Behaviour framework in the engine (walker, charger, hopper, flyer, shooter first), enemy projectiles, the
   moves system for bosses; the four existing enemies moved to it and tested.
2. The bestiary viewer and validator. (Done: `--scene bestiary` and the rules test.)
3. The Roots set: 8 to 10 enemies, 3 mini-bosses, the guardian rebuilt as a proper boss.
4. Each region after that, one set at a time, alongside its field and dungeons.
