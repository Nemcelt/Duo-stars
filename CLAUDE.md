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

## Related

- Waxo & Magneta (mod `wax-o`, planets `wax-o` and `magneta`): `..\wax-o` (its own git repository).

## State (2026-12-21)

- Published on the mod portal: duo-stars 0.14.8, duo-stars-buildings 1.1.1, the vehicles and characters packs 1.0.0, wax-o 0.5.3 (`tools/publish.py`). A published zip must never be rebuilt with other content under the same version.
- Building models are drawn at their true height above their footprint: keep 3x3 machines low (`height` in a family's FAMILY) so their top stays over their own tiles.
- Not checked in game yet (0.14.6 / 0.5.3): the adjustable inserter panel, Logicire curves and underground, steady Relay power, rush farming, the Waxo and Magneta crafting tabs, the lowered crates.
- Walls redesign released in 0.14.7: precast concrete barrier for the 6 stone wall tiers, new gate model (family `gate`, prototypes/looks/gate.lua), duo-stars-buildings 1.1.0. Gate on rails not checked in game.
- 0.14.8: splitters show their direction with a white chevron over each belt (tools/models/families/splitter.py); auto-turning splitters to the belt was removed for good (the API cannot turn the cursor preview).
- Unreleased (2026-12-21, not committed at first): lower recycler, roboport, cooling tower and steam cracker; pipe and chest icons match their built look (chests now 3D families); one crafting-menu row per tier line (`prototypes/tiers/generator.lua`, `prototypes/menu-rows.lua`); merged chests up to 6x6 with a merge tool (`scripts/merge-chests.lua`, plan in tmp/PLAN-merge-chests.md). None of it checked in game yet. duo-stars-buildings needs a version bump before the next release (new and changed sprites). Module icons are now glass vials (one per level, tools/models/families/research/modules.py); logistic chests, 1x1 and merged, are painted in their colour.
- Not done yet: the dedicated server on the VPS (`server/`, needs the owner's go-ahead).
