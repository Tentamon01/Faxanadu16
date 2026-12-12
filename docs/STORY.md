# Story spine (draft for the director)

Builds on the story draft in [WORLD_DESIGN.md](WORLD_DESIGN.md) and the regions in [WORLD_PLAN.md](WORLD_PLAN.md).
Everything here is a proposal. Names are working names. All of it is original; nothing is taken from another game's
story, and no real-world religion or symbol is used.

## One paragraph

The world is one enormous tree, and it is dying from the top. Light and water, called the **run**, used to flow all
the way from the crown to the roots. Now the run is held back, the crown is dark, and each region below sits under its
own sickness. The hero, a young climber of Root Town, is sent up after the well turns foul. On the way up the hero
learns that the tree is not simply sick: someone at the top is **holding it alive on purpose**, and the blight is the
price of that. At the crown the hero chooses how it ends.

Theme: **tending, not taking.** Every region is a lesson about people who took from the tree, or from each other,
and what it cost.

## The truth the player slowly learns

Long ago the **Tenders** looked after the tree. They built the great stair inside the trunk and the roads and bridges
between the regions. When the tree grew old, the Tenders split over what to do:

- Some wanted to **let it renew**: shed the old crown and grow a new one, losing what lived on it.
- Others wanted to **bind it**: hold it as it is, for ever, and pay for it with the run from below.

The binders won. The last of them, **the Warden**, stayed at the crown and has been feeding the binding ever since.
The foul well, the flooded galleries, the cut-off mountain village and the haunted snow settlement are all the same
thing seen from different heights: the run, drained upward, and what is left behind going bad. The binding is
failing, and the Warden is trying to hold it with what is left. That is why things are worse now than in the
elder's youth.

## Cast

| Who | Role | Notes |
|---|---|---|
| **The hero** | young climber from Root Town | speaks little; the player's choices speak for them |
| **Elder Orrin** | sends the hero up | was a climber once and turned back at the Branches; knows more than he says; his regret is the first clue |
| **Wren** | the rival climber, always one region ahead | has lost a home to the blight; wants it ended **by force**; a foil, never a companion; their marks and notes on the road are both help and warning; always working alone, like the hero |
| **Pell** | the hidden merchant, one recurring man | appears in every region's secret place; an apprentice of the last Tenders who stayed behind and always seems to be there before the hero; sells what the towns never have, at fair prices |
| **The Bramble Queen** | guardian of the root caves | sick, not evil; her fall opens the way |
| **The Warden** | the one who feeds the blight | the last binder; felt from the first region, seen only at the end; frightening because it is certain it is right |

## No fast travel (decided)

The director decided: **there is no fast travel.** The only way to a region is to reach the end of the one below it,
on foot, through its required dungeon. Going back down is on foot too, along the same roads.

- The Wayhall in the build is a **test hub**, not part of the story. It is kept for now as a developer aid (all
  dungeons, rooms and the Arena in one place) and is **not decided for the full release**: before release its Root
  Town door is removed or put behind a developer switch. Nothing in the story depends on it.
- The elder gives the hero a **flask** at the start (see the four waters), so the well's water travels up with the hero.

## The climb, region by region

Each region has a town, an open field, a required dungeon with a boss, two optional dungeons and secrets
(see WORLD_DESIGN.md). Required dungeons are named after the sample dungeons in the build.

| # | Region | What is wrong | Required dungeon and boss | Gate to the next | The rival | What the hero learns |
|---|---|---|---|---|---|---|
| 1 | **Roots** (Root Town, Rootwood, root caves) | the well is foul | root caves, the **Bramble Queen** | the key to the trunk | Wren's mark on a gate: "gone up" | the run is being drawn upward; the elder is hiding something |
| 2 | **Lower trunk** (trading village, the Hollow) | someone is taking the water | **Sunken Galleries**, the **Bog Wyrm** | a climbing item | Wren sold the village's water ledger to the hero's cost | the water was taken for the upper regions, not for greed |
| 3 | **Branches** (mountain village, wind bridges) | the village cut itself off; the lift is broken | **Windwatch Keep**, the **Talon Roc** | the mended lift | Wren and the hero meet and **duel or part** (the player's choice); Wren never joins the hero | the blight comes from above **on purpose**; the elder turned back here |
| 4 | **High boughs** (snow village, blighted wood) | a haunted settlement and a frozen wood | **Frost Hall**, the **Rime Troll** | a rite learned from the ancients | Wren has the rite's first half | the Tenders, the split, and the Warden's name |
| 5 | **Crown** (the old settlement, the stronghold) | the run itself, held | **Gilded Vault**, the **Gilded Wyvern**, then **the Warden** | the ending | Wren stands at the door | the whole truth, and the choice |

## The choice

At the heart of the crown the hero can:

- **Sever the binding (by force).** Break the Warden's hold. The tree renews: the run floods back, the roots and trunk
  heal, but the old crown and everything living on it fall. Short, certain, and what Wren wants. Wren stands aside and
  watches; they never fight alongside the hero.
- **Heal the binding.** Carry the run **back up the way it came**, from the well in Root Town, on foot all the way up, to
  the heart, so the Warden can let go without the tree falling. Harder: it needs the **four waters**, one found in a
  secret place in each region (Pell sells the clue, never the water). Wren, who wants the tree severed, stands
  against the hero here and has to be beaten or talked down. How the hero treated Wren in the Branches changes how that
  scene goes, not whose side Wren is on.

A player who only follows the road can reach the first ending. The second belongs to the player who explored, which is
what WORLD_DESIGN.md already promises: finishing is for everyone, the best ending is for those who looked.

## The four waters (decided)

The healing ending needs **four waters**, one from each of the first four regions. The director decided this. The rules:

- Each water lies in a **secret place** in its region, behind a fair clue (a rumour, a cracked wall, a draught of leaves,
  as in WORLD_DESIGN.md). None needs an item the hero cannot have by then. Once found, it is remembered.
- **Pell sells the clue, never the water.** The **elder** gives the hero a **flask** at the start, filled
  from the foul well; it holds the well's water and the four waters.
- The four, with where they belong:

| Water | Region | Where it lies |
|---|---|---|
| **Rootwater** | Roots | the secret room of the Mossy Hollow, past the hermit (the room already exists) |
| **Trunkwater** | Lower trunk | a sealed spring behind a flooded optional dungeon |
| **Windwater** | Branches | dew gathered on the highest wind bridge, reached once the lift is mended |
| **Meltwater** | High boughs | the haunted settlement's frozen cistern, thawed by the rite |

- The waters can be gathered **in any order and at any time** before the last door, including after the region is
  cleared: the hero walks back down the road. Nothing is missable, only a long walk, and
  no way is ever one-way (a mended lift works both ways).
- At the heart, the choice shows both endings. **Heal** is shown dark when the flask is short, with a hint of how many
  waters it still holds ("the heart wants four; you carry two"). The hero can go back and fetch the rest, or sever.
- A clear warning stands before the Warden's door, because it is the point of no return.

## Tone (decided: darker)

The director chose a darker tone. The Warden should **frighten from the first region**, not arrive as a surprise at
the end.

- **The Warden is felt before it is seen.** Every region carries its mark: pale roots grown thick and wrong, drawing
  upward through the floor of caves and dungeons; a hum that rises when the hero is near a binding root; light that
  bends toward the crown. By the high boughs the roots move when the hero passes. The Warden itself is **not shown
  until the crown**.
- **The cost is visible.** Towns are missing people (empty beds, a child's boots, a ledger of names with lines through
  them). Villagers have stopped asking where the water goes. The blight is paid for in people, not only in plants.
- **No one is clean.** The elder turned back and let others climb; the trading village sold its water; the mountain
  village cut itself off and let the valley starve; Wren's anger is earned; Pell knows more than he tells. The Warden is
  the worst of them only because it is the most certain.
- **Both endings cost.** Sever loses the whole crown and everyone still living on it. Heal is not a free victory
  either: the Warden has held the tree for longer than the hero can picture and does not release it gently (the
  last fight is the Warden fighting to keep what it believes is right).
- **Pell** stays dry and wry, but the humour thins as the climb goes on; at the crown it is gone.
- **In play:** darker palettes and lighting in the dungeons, enemies drawn with the binding's pale root on them,
  quieter and lower music in the lower regions, no safe rooms that are cheerful (inns are shabby, the church is cold).
  Dread comes from what is implied, never from gore.
- Original throughout: no real-world religion, symbol or ritual is used for the dread.

## Lore stones (voice)

Short and plain, in the tree's own voice, three or four per region. Darker than first drafted, for example:

- "The roots drink from below and give from above. Now they only give up."
- "We tended it. We did not own it. Someone forgot the difference, and kept forgetting."
- "Do not mend what you do not understand. Ask who it is holding, and for how long."
- "Count the names. The ones with lines through them are the water."

## Questions for the director

1. **The spine:** is "dying tree, a binding held from above, a rival, a choice at the end" the right story? It keeps
   your first draft and adds the Warden.
2. **The ending:** *decided: the healing ending needs the four waters* (see above).
3. **Pell:** *decided: one Pell*, a single recurring man who is always a step ahead of the hero (see the cast table). He
   is the same person, with the same face and voice, in every region's secret place. Writing notes: he never explains how
   he got there first; his stock grows with the region; he sells clues, never the waters; by the crown his running
   joke ("you again") turns into something else.
4. **Wren:** *decided: never an ally.* The hero is a lone wolf; no companions, no party, no one who fights at the hero's
   side. Wren is a rival and a foil, always on their own path.
5. **Tone:** *decided: darker* (see the Tone section).
