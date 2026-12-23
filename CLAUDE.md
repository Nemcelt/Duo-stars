# Duo Stars

Factorio 2.1 + Space Age overhaul for two players. README.md is the player homepage (English); docs/DEVELOPMENT.md has the content details, structure and tools.

## Duo Stars is the core of a family of planet mods

Read [docs/ADDONS.md](docs/ADDONS.md) before touching progression, recipes shared with other mods, or anything about another planet mod.

- Planet mods (Waxo & Magneta first, more later) are add-ons that **depend on Duo Stars**. Duo Stars works alone and **never names an add-on** in its code (no `mods["wax-o"]` here).
- An add-on declares itself with `DuoStars.register_world{...}`: where it sits in the journey, its gate (a research that blocks the next step), its key (an item it exports into a Duo recipe), its planet-only recipes and entities, the Duo recipes forbidden there, and its local variants. Duo Stars applies every declaration in `data-final-fixes.lua`.
- An installed planet is **mandatory**: the game cannot be finished without going there.
- Without add-ons, Duo Stars must play exactly the same: `tools\test-load.ps1` must pass with no add-on.
- When a change in Duo Stars moves a journey step (a research named in the step table of docs/ADDONS.md), update that table and check the add-ons still load.

## Nauvis redesign

[docs/NAUVIS.md](docs/NAUVIS.md) is the plan for Nauvis (petrochemistry, trade parts, projects, tier visuals). New names must not reuse a material already taken (table « Noms réservés »).

## Conventions

- Code, comments and commit messages in English; README.md and docs/portal in English (public pages, kept in step with each other), design docs and docs/DEVELOPMENT.md in French; every text in `locale/en` and `locale/fr` (`python tools\check-locale.py`).
- Balance lives in tables (`prototypes/tiers/config.lua`), not in generators.
- Close Factorio before running the tests.
- Releases: Duo Stars ships as `duo-stars` plus required graphics packs (`duo-stars-buildings`, `-vehicles`, `-characters`), because the mod portal caps a zip at about 250 MB. `lib/graphics-packs.lua` maps folders of `graphics/` to packs; always build graphics paths with `graphics.path()` (or `graphics.resolve()` for generated full paths), never a literal `__duo-stars__/graphics/...`. Each pack has its own version in `tools/graphics-packs.json`; `tools/package.ps1` stops when a pack's files changed without a version bump. Portal page texts: `docs/portal/`.
- **Nothing drawn may stick out of its selection box** (the yellow frame), above or to the sides, for every entity and every direction. The game draws height above the tiles, so a model's back must stand in from the back edge by its height (back edge + height <= box top): lower the model, move its back forward, or both. A tall part may stay only near the front (screen y = -(y + z), y north). Machines that turn four ways (foundry, electromagnetic plant, cryogenic plant, biochamber, recycler, chemical plant; and, pending the owner's confirmation, the drills, pump, pumpjack, boiler, heat exchanger, steam cracker, the other turning petrochemistry buildings (chlor-alkali cell, air separator, arc furnace, oxygen converter, cooling tower), the fusion generator, and the two-way steam engine and turbine, whose long sides each become the back) may rise above the box top, since any side can be the back; their sides and bottom still keep to it (owner's choice, 2026-12-22). The turrets too, so that a barrel aiming north is not cut (owner's choice, 2026-12-22), and the loaders, whose hood was cut (reported by the owner, 2026-12-22). Exempt by choice: electric poles and substations, the towers (Duo lighthouse, heating and agricultural towers) and the chimney buildings (oil refinery, gas plant); pipes, rails and walls are drawn across their neighbours. Check the models with `blender --background --factory-startup --python tools\models\footprint.py -- [family ...]` (no render), then the sprites with `python tools\check-footprint.py [--only <prefix>]` after `tools\test-load.ps1`, before showing any new or changed building. Renders fit every model to its box automatically (`fit_meshes` in tools/models/families/kit.py, used by every pipeline): keep it on for new buildings.

## Related

- Waxo & Magneta (mod `wax-o`, planets `wax-o` and `magneta`): `..\wax-o` (its own git repository).

## State (2026-12-23)

- Published on the mod portal: duo-stars 0.16.7, duo-stars-buildings 1.5.0, duo-stars-vehicles 1.0.1, the characters pack 1.0.0, wax-o 0.6.6 (`tools/publish.py`). A published zip must never be rebuilt with other content under the same version.
- Not checked in game yet (0.14.6 / 0.5.3): the adjustable inserter panel, Logicire curves and underground, steady Relay power, rush farming, the Waxo and Magneta crafting tabs, the lowered crates.
- Walls redesign released in 0.14.7: precast concrete barrier for the 6 stone wall tiers, new gate model (family `gate`, prototypes/looks/gate.lua), duo-stars-buildings 1.1.0. Gate on rails not checked in game.
- 0.14.8: splitters show their direction with a white chevron over each belt (tools/models/families/splitter.py); auto-turning splitters to the belt was removed for good (the API cannot turn the cursor preview).
- 0.15.0 (published 2026-12-21; the portal API listed it only after a delay, the web page at once): Lower recycler, roboport, cooling tower and steam cracker; chests are 3D families, logistic chests (1x1 and merged) painted in their colour; one crafting-menu row per tier line (`prototypes/tiers/generator.lua`, `prototypes/menu-rows.lua`); merged chests up to 6x6 with a merge tool (`scripts/merge-chests.lua`); module icons are glass vials (one per level). None of it checked in game yet.
- 0.15.1 (2026-12-22, not checked in game): every building re-rendered inside its selection box, check-footprint at zero; recap tmp/RECAP-footprint.md.
- 0.16.0 (2026-12-22; buildings looked at in game by the owner, the curved rail joints not yet): most buildings redesigned after the base game's silhouettes, turret shots leave the new muzzles; curved rails join without gaps (trains/rails.py); portal pictures recomposed with tools/portal-scenes.py; recap tmp/RECAP-redesign.md.
- Tier 6 recoloured from gold to obsidian with silver trims (2026-12-23, owner's choice: gold read as tier 1; released in 0.16.7 with duo-stars-buildings 1.5.0, checked in game by the owner): colours in lib/graphics.lua, tools/make-graphics.py, tools/models/render.py, families/kit.py and transport_belt.py. Add-on buildings take a cold dark tint (`OWN_SOFT_TINT`). After a colour change, `DUO_KEEP_SHADOWS=1` skips the shadow renders. `make.py` on one tier of a family without `tools/models/build/families/<key>/sheets.json` drops the other tiers from its Lua sheet: check the diff.
- 0.16.8 (2026-12-23, not published, not checked in game; load tests pass in Normal and Extreme, and with wax-o): electric furnaces 2 to 14, big mining drill 8, satellite machines 2, productivity modules on every plate. New bonuses of three Nauvis projects (springboard, computing centre, lighthouse). Next: the Rampart needs a new bonus (blocking new nests was refused as too easy).
- 0.17.0 (2026-12-23, not published, not seen on screen in a real game; load tests pass in Normal and Extreme, and with wax-o): the Rail network project unlocks the Maglev, look A "the Arrow" chosen by the owner (`lib/maglev.lua` = names and balance, `prototypes/maglev.lua`, `scripts/maglev.lua`, models in tools/models/families/trains/maglev.py; plan and trials in tmp/PLAN-maglev.md). Also fixes a bug published since the Colossus missions: every train, standard ones too, was destroyed on the ramps of elevated rails (its collision layer; trains now have one of their own, prototypes/boss-collision.lua). Left: sounds of the Maglev, balance in a real game, version of duo-stars-vehicles to raise at publication.
- Not done yet: the dedicated server on the VPS (`server/`, needs the owner's go-ahead).
