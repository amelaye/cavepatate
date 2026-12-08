# Cavepatate: potato caves for Luanti

Mod for [Luanti](https://www.luanti.org) / Minetest Game that generates huge underground **potato caves**, in the spirit of Minecraft's *Poisonous Potato Update*. Everything is original: no dimension, no portal, no hostile mobs (three of its creatures are harmless, the fourth only fights back when attacked), and none of that game's names, textures or structure layouts.

## What it generates

Lens-shaped caverns about 240 to 400 nodes wide, with 100 to 120 nodes of open height, entirely between Y = -5000 and Y = -3000. The caves are **naturally bright**: an invisible light fills them evenly. Inside, the distance fades into a light golden haze and colours are slightly more vivid (restored when you leave). With the default settings, a map from -10000 to 10000 holds exactly 4 caves, one per quarter.

- A **tuberstone shell** veined with starchstone, potato and ores seals each cave. Minetest Game ores found there turn into tuberstone ores, alongside **blighted potato ore** and **toxic sap ore**.
- Four areas:
  - **Fields**: peel turf, flowers, wild potatoes, paths, abandoned farm plots and peel mounds.
  - **Grove**: tuber trees with glowing fruits.
  - **Blight**: blighted peel turf, spike clusters, corrupted peel blocks and blighted mash pools.
  - **Gratings**: shredded potato that falls like sand, green peel "cacti" and charred wells.
- Floor features: lakes of **frying oil** (it replaces water in the caves: thick, slow to swim in, does not burn), giant half-buried potatoes, stalagmites.
- Ceiling features: stalactites, potatoes hanging by their roots and mighty potatoes.
- Ruins:
  - collapsed silos, sprout shrines and ruined arches;
  - tuber mineshafts dug under the floor;
  - blighted potato geodes;
  - one **buried colosseum** per cave, in baked, stale and charred potato bricks.

  Silos, mineshafts and the colosseum hold chests.
- **Hamlets**: every cave has two or three, on its flattest, driest ground (preferably in the Fields and the Grove). Each has a small square with a frying-oil basin around a monumental potato, and lamp posts, a **church** with a bell tower (pews, raised choir, altar, a rich chest), three or four furnished **brick cottages** (sloped roofs, door, windows, fryer or slicer, a chest), fenced vegetable gardens (lit and watered from below, so replanted potatoes grow) and paths. With Mobs Redo, **Fun Fries** live in the cottages (see below). Roofs and furniture use More Blocks shapes when available, Minetest Game stairs and slabs otherwise.

`/cavepatate` (requires the `teleport` privilege) shows the coordinates of the nearest cave's centre.

## Blocks and items

- **Stone**: tuberstone (+ rubble, bricks), blighted tuberstone, starchstone, 7 tuberstone ores, blighted potato ore, toxic sap ore.
- **Ground**: tuber soil, peel turf, blighted peel turf, tuber farmland (hoe it; crops grow on it), tuber path, potato gratings (falls).
- **Potato blocks**: block of potatoes, potato flesh, blighted potato block plus 4 compression tiers, blighted mashed potato (layers that cancel fall damage and stop jumps), blighted potato head.
- **Peels**: peel block in natural colour plus the 15 Minetest Game dye colours, corrupted peel block (sparkles), peel carpet.
- **Bricks**: baked, charred and stale potato bricks.
- **Plants**: weak root, strong root, mighty potato (grows strong roots when placed), tuber spike, tuber flower (violet dye), glowing sprout.
- **Tuber wood** (pale green stems, does not burn): stem, planks, leaves, sprout (grows into a tree), glowing fruit, pedicel, door, trapdoor, fence, fence rail, fence gate.
- **Functional blocks**:
  - **fryer**: potato sticks → fries, peels → hash browns, potato → baked potato;
  - **potato slicer**: potato → 4 sticks + 1 peel, blighted potato → 3 slices;
  - **potato refinery**: 4 potatoes (+ a bottle) → potato oil, 4 blighted potatoes → toxic oil;
  - **potato battery**: right-click toggles it; when on, it glows and shocks whoever stands on it;
  - **pedestal**;
  - **floating tuber**: right-click and it rises up to 32 nodes, carrying up to 8 blocks stacked on it;
- **Liquid**: frying oil (source and flowing; a bucket of it with the `bucket` mod).
- **Items**: blighted potato, blighted slice, potato peel, raw potato sticks, fries, hash brown, potato oil, toxic oil, toxic sap.

Stone, bricks and planks come as stairs and slabs, or with **More Blocks** in every Stairs+ shape and on the circular saw. They also come as walls.

## Settings (`settingtypes.txt`)

| Setting | Default | Effect |
|---|---|---|
| `cavepatate_cavity_chance` | 1 | Probability that a cell contains a cave |
| `cavepatate_cavity_cell_size` | 10000 | Cell size in nodes (one cave at most per cell). With the defaults, a map from -10000 to 10000 holds exactly 4 caves, one per quarter |
| `cavepatate_cavity_ymin` / `ymax` | -5000 / -3000 | Depth range (the whole cave stays inside) |
| `cavepatate_cavity_align` | true | Aligns each cave floor on map chunks so large structures fit |
| `cavepatate_cavity_features` | 20 | Large feature attempts per map chunk, on the floor and on the ceiling |
| `cavepatate_cavity_light` | 14 | Light level of the invisible light filling the caves (14 = brightest, 0 = only glowing plants and blocks) |
| `cavepatate_cavity_ambience` | true | Light golden haze and slightly more vivid colours inside the caves |
| `cavepatate_cavity_hamlets` | 3 | Maximum number of hamlets per cave (1 to 3; every cave has at least one) |

## Fun Fry (with Mobs Redo)

A small living fry, cheerful, a bit unhinged and **harmless**, that moves around in swarms. Fun Fries live in the hamlet cottages: whenever a cottage is loaded, a few of them come back if fewer than two are around.

- They follow a player holding a potato or fries, and follow you with their eyes: they glance around, blink, go cross-eyed now and then, and close their eyes with joy when they jump.
- When a player comes near, the fries around get excited and jump together.
- They never attack. Hit one and it flees, and so do the fries around it. A Fun Fry drops 1 or 2 raw potato sticks.
- Spawn egg in creative mode.

## Germinator (with Mobs Redo)

A potato cave creature on four curved root legs, with glowing green eyes and pale sprouts on its back. It looks scary, but it is a **harmless** coward. Germinators live in small dens lined with peels in the Grove, and around the sprout shrines.

- **Plays dead**: walk up to it too fast and it folds its legs, switches its eyes off and lies still like a potato. It gets up once you leave it alone. Sneaking players, players holding a Mighty Potato or a Blighted Potato, and its owner do not scare it.
- **Shearing**: right-click it with Mobs Redo shears to get 1 to 3 Glowing Sprouts. They grow back in five minutes. (Sneak up on it first.)
- **Digestion**: feed it a Blighted Potato and a minute later it gives back a Toxic Sap, one meal at a time. This is the first renewable source of sap.
- **Taming and breeding**: two Mighty Potatoes tame it (hold one and it is not scared: no need to sneak). Its owner right-clicks it empty-handed to make it follow or stay. Feed two tamed Germinators to get a baby.
- It never attacks: hit it and it runs away. It drops potato peels, sometimes strong roots and a potato, its sprouts unless it was shorn, and the sap it was digesting.
- Spawn egg in creative mode.

## Patatastrophe (with Mobs Redo)

A mutated, lumpy cave potato with six mismatched eyes, a cracked mouth, sprouts, a flower and a mushroom on its back, and pink roots. Absurd, unpredictable, slightly cursed, but cute and **harmless**. It haunts hamlet vegetable gardens, the fields of the caves and collapsed silos.

- **Erratic**: it trots around, stops dead, turns around, hops. When a player comes near it jumps ("!") and stares with all its eyes.
- **Confused**: when it bumps into a wall or gets hit ("?") it spins on the spot; once hit, it runs away zigzagging.
- **Mutation lottery**: give it a potato. It charges up (purple sparks), then spits out a random potato product: usually something plain (peels, potato sticks), sometimes something good (fries, hash brown, glowing sprouts, baked potato) or bad (blighted potato), rarely the jackpot (Mighty Potato, block of potatoes). Now and then it gets confused and gives the potato back.
- **Sprout burst**: every few minutes it charges up and bursts: Glowing Sprouts and Tuber Flowers pop up on the free soil around it, and nearby potato plants grow one stage. Nothing is placed in protected areas or on farmland, and nothing at all when `mobs_griefing` is off.
- It never attacks. It drops potato peels, potatoes, sometimes a Glowing Sprout or a Tuber Flower.
- Spawn egg in creative mode.

## Tuberculon (with Mobs Redo)

A giant worm made of potato and roots: a blocky head with amber eyes set deep in their sockets and a wide mouth with blunt teeth, then a long yellow-green body of ringed segments wrapped in roots, about 4 blocks thick and 20 to 30 blocks long.

- **Burrower**: it swims through rock without breaking anything. It lurks under the cave floor, comes up near players, crawls across the cave (passing beside them, never through them) and dives back in. Debris flies where it breaks through, and the ground ripples when it passes just below.
- **Shaking cave**: when it moves within about 24 blocks, the view of nearby players jolts and dust falls around them, stronger as it gets closer. Can be turned off (`cavepatate_tuberculon_shake`).
- **Peaceful unless attacked**: hit it (head or any segment) and it gets angry for 20 seconds. It chases you through the rock and bites (2 hearts), backing off after each bite. It gives up if you run more than 32 blocks away.
- It shows up now and then near players who stay in a potato cave (at most one per cave; `cavepatate_tuberculon_interval`, 300 seconds on average) and leaves when nobody is around. It drops peels, strong roots, Glowing Sprouts, potatoes, sometimes a Mighty Potato.
- Spawn egg in creative mode.

## Dependencies

`default` and `farming` (made for [Farming Redo](https://codeberg.org/tenplus1/farming), which provides potatoes). Optional: `stairs`, `walls`, `doors`, `dye`, `vessels`, `bucket`, `moreblocks`, `mobs` ([Mobs Redo](https://codeberg.org/tenplus1/mobs_redo), for the Fun Fry, the Germinator, the Patatastrophe and the Tuberculon), `friandises` (potato caves never overlap its candy cavities), and `caverealms` / `everness` (generated before the caves, so that their cave decorations never float inside them). Requires Luanti 5.8 or later; tested with Luanti 5.15.1 and 5.18.
