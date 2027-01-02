![Duo Stars](docs/portal/images/banner.jpg)

**A Factorio 2.1 + Space Age overhaul built for two players.** Six tiers for every building, new ores and alloys, a moon to survey near each planet, and a Duo system that makes you stronger when you play side by side.

**[Join the Duo Stars Discord](https://discord.gg/ky7b7VaHxn)** for questions, ideas and bug reports.

> **Early development.** Duo Stars is played and tested by its authors, but it has not been through a full playthrough yet. Expect balance changes and the odd bug, and keep backups of your saves.

## Install

Install Duo Stars from the **official Factorio mod portal**, not from this repository:

1. In Factorio, open **Mods**, then **Install**, and search for **Duo Stars**. Or download it from [mods.factorio.com/mod/duo-stars](https://mods.factorio.com/mod/duo-stars) while logged in.
2. Its three graphics mods, *Duo Stars - Buildings*, *Vehicles* and *Characters*, are required and installed with it.
3. Enable **Space Age**, **Quality** and **Elevated Rails** (they come with Space Age), then start a **new game**.

This repository holds the source code. The mod portal caps a mod at about 250 MB, so the graphics ship as three separate packs: a zip of this repository is not a working mod.

**Playing together.** Only the host needs to install anything: when you join a multiplayer game, Factorio offers to download the same mods and versions from the portal. On a dedicated server, put the same zips in its `mods` folder and list them in `mod-list.json`.

## The Duo

![The Valkyrie and the Pilot](docs/portal/images/duo.jpg)

At the start, each player picks a **role** for the whole game. It grows with your **role armor**, which you never craft: research upgrades it for every player of your team, from heavy armor up to a flying tier-6 suit.

- **Valkyrie** keeps the base running: faster hand crafting, one-hit lumberjack, then faster machines and labs in her zone. Ability **Forge**: machines within 8 tiles work twice as fast for 30 s.
- **Pilot** holds the field: faster mining drills in his zone, a tougher and faster vehicle that repairs itself, swift personal robots. Ability **Express workshop**: hand crafting x10 for 30 s.

When you stand close, the **Duo aura** kicks in: crafting and running speed, regeneration, a Duo shield, and each role zone also works around your partner. The **Link** research widens it, up to the whole planet. Both players also get a **return beacon** and a **sprint**, and research is 20 % faster while you are on different planets.

| Key | Action |
| --- | --- |
| F1 | Role ability |
| F2 / Shift+F2 | Return to the beacon / place the beacon |
| F3 | Sprint: run x3 for 10 s |

## Six tiers for every building

![Five buildings, tier 1 to 6](docs/portal/images/tiers.jpg)

Every building family has six tiers, the vanilla building being tier 1: assemblers, furnaces, drills, pumps, refineries, chemical plants, reactors, turrets, artillery, recyclers, beacons and more.

- Tier N+1 is made from tier N and the **trade parts** of its tier: bearings (machines, drills, inserters), valve blocks (pumps, tanks, oil, petrochemistry), stators (poles, power), refractories (furnaces, boilers, reactors) or scopes (turrets, radars). Bigger buildings add a **frame** (machines, fluids, heat) or a **control board** (electricity, defense). Walls are made of concrete instead, then refined concrete and the alloy of the tier.
- Each tier uses the materials of the last place you reached: bronze, PVC, titanium, the moon metals, then Cryolite.
- Each family has its own 3D model that evolves with the tier: bronze fittings, portholes and lights, titanium plating, gold trims, then black obsidian armour and cryonite crystals.
- Upgrade planners work, and equipment (batteries, shields, exoskeletons, lasers, roboports) has six tiers too.

## Over 700 new icons

![Icons of items, fluids and buildings](docs/portal/images/icons.jpg)

Items, fluids, buildings: nearly everything in your inventory has a new icon. Each petrochemistry fluid is its own molecule, and each tier keeps its colour.

## Ores, alloys and petrochemistry

![The petrochemistry buildings and the alloy furnace](docs/portal/images/petrochemistry.jpg)

- **Nauvis**: lead, tin, quartz, natural gas, brine, and the air itself. **Deep deposits**, about nine times richer, at least 450 tiles from the start, for tier 3+ drills and pumpjacks, once Deep mining is researched (yellow and space science).
- **Alloy furnace**: bronze (copper + tin), silicon (quartz + coal), Titasteel, Silveron, Goldanium, Cryolite and the Duo alloy.
- **Petrochemistry** on Nauvis: gas processing, steam cracking, chlor-alkali, air separation, electric arc furnace. PVC, ethylene, silane, nitric acid, oxygen steel... From tier 4, hot recipes need glycol, cooled again in a cooling tower. Seven new buildings, each with its own animated 3D model.

## Logistics

![Wagons take the colour of their cargo](docs/portal/images/trains.jpg)

- Belts from 15 to 150 items/s, undergrounds up to 75 tiles, 1x1 loaders.
- Iron, bronze and titanium pipes; bigger stacks if you want them (setting, 0 by default: the game's normal stacks).
- Locomotive speed research. Wagons show their cargo icon on the roof and on the map, and take the colour of the ore or fluid they carry.
- **Maglev**: a train two and a half times faster than the others (972 km/h) on the same rails. It runs on a battery that you swap at a station, or fill at a charging post.

## A moon near each planet

![Lumen, Cendre, Ion, Muta and Givre](docs/portal/images/moons.jpg)

**Lumen** opens the first journey; every other moon must be surveyed before you can land on its planet. While one player surveys the moon, the other builds and launches the survey probe from Nauvis.

Each moon is self-contained: you arrive empty-handed and leave with a 10-part rocket built on site, with the moon's own resources, buildings and silo. Surveying a moon gives a lasting bonus (crafting speed, inventory, mining productivity, lab and robot speed, health, inserters).

- **Lumen**: a light puzzle. The Prism splits glowing crystals into red, green and blue light, each step asks for one colour, and the colour wheel balances them. Its raw titanium is refined on Nauvis.

  ![Lumen at dusk, and the Prism in its colours](docs/portal/images/lumen.jpg)

- **Cendre**, lava that flows: gold is poured with magma pumped from the rivers, leaves the crucible white-hot, turns red, then cold. Each step wants its own heat, and the molten slag must go somewhere.
- **Ion**, a sky that strikes: plasma charges cells in pairs, one positive and one negative, and both must be used. Lightning prefers the craters of glass to your machines.
- **Muta**, ground that lives: wild mutanium grows from itself, but rots in 90 seconds. Use it fresh, shut it in cysts, and feed the rot back to the culture.

  ![Crucibles on Cendre, lightning in a crater of Ion, vats on Muta](docs/portal/images/moon-buildings.jpg)

- **Givre**, frozen like Aquilo: methane serves twice. Cold, it cools the forges; its vapour then warms the base.

  Each of these four moons serves its planet: a part of it goes into the science pack of Vulcanus, Fulgora, Gleba or Aquilo, and its raw metal is refined on Nauvis.

## Danger and goals

![Titans and a Colossus](docs/portal/images/enemies.jpg)

- Plasma and twin turrets; six tiers of gun, laser, Tesla, plasma and rocket turrets.
- **Titans** (biter, spitter, worm) above behemoths, with nests of their own, and enemies of quality.
- Nauvis defends itself: attack waves that grow with your base and its pollution, even while you are away, and Titan raids on isolated outposts.
- **Missions** every 20 to 40 minutes, sized on your base, one minute to accept, with no penalty on failure. The better the reward, the harder the mission: more reach, inventory slots or health for good, doubled production, free power, robots twice as fast, a quality item of your choice, a Binary turret... Waves missions: enemies march on your base one wave a minute, with Titans in the hard ones. They also come on the other planets and moons where you have a base, with demolishers to kill on Vulcanus. Boss missions: a Colossus marches on your base.
- Infinite research: productivity per recipe, plasma damage, fire rate, labs, robots, inserters, character.

![Laser, Tesla, rocket, plasma, twin and Binary turrets](docs/portal/images/turrets.jpg)

## Great projects

![The five great projects](docs/portal/images/projects.jpg)

Five huge 7x7 buildings on Nauvis, placed once and fed step by step like a silo, with no timer. Each one gives both players a lasting bonus on every planet:

- **Rail network**: the Maglev, a train two and a half times faster than the others, on a battery.
- **Planetary rampart**: artillery range +30%.
- **Orbital springboard**: cheaper rockets, a second cargo landing pad per planet.
- **Computing centre**: research productivity, more efficient beacons.
- **Duo lighthouse**: abilities recharge twice as fast, the Duo aura works even between two planets.

## Optional: Quality of Life

![Walk between buildings, merged chests and repair turrets](docs/portal/images/qol.jpg)

**[Duo Stars - Quality of Life](https://mods.factorio.com/mod/duo-stars-qol)** is a separate, optional mod made for Duo Stars. Each feature has its own checkbox: walk between buildings, merged chests, adjustable inserters, repair turrets, inventory repair, longer reach and larger inventory.

## Settings

- **Difficulty**: Normal, Hard (costs x1.5), Extreme (costs x3) or Custom. The multiplier applies to the total ore and research bill; enemies attack more often and harder.
- Stack size, missions, Nauvis defense, deep deposits, enemy quality, wagon colours and icons: all in the startup and map settings.

## Planet add-ons

Duo Stars is the core of a family of planet mods that slot into the journey. A planet add-on is mandatory once installed: the game cannot be finished without going there.

- **[Waxo & Magneta](https://github.com/Nemcelt/wax-o)**: two twin starting planets, one for each player.

## Compatibility

Made for Factorio 2.1 with Space Age, Quality and Elevated Rails. Big overhauls that rework the same buildings or recipes are unlikely to work together.

## Bugs and ideas

Report them on [Discord](https://discord.gg/ky7b7VaHxn), in the **Discussion** tab of the mod portal, or open an issue here. Please give your Factorio and mod versions, and the log file (`%APPDATA%\Factorio\factorio-current.log` on Windows) if the game crashed.

## For contributors

Content details, repository layout, tools and tests: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md). Design documents: [docs/DUO.md](docs/DUO.md) (the Duo), [docs/NAUVIS.md](docs/NAUVIS.md) (Nauvis), [docs/ADDONS.md](docs/ADDONS.md) (planet add-ons). These are in French.

## License

Code and original graphics: MIT, see [LICENSE](LICENSE). Graphics derived from Factorio stay Wube Software's, and the creature sprites keep the licence of their 3D model: see [CREDITS.md](CREDITS.md).
