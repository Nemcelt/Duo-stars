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

## State (2026-12-19)

- Published on the mod portal: duo-stars 0.14.5, duo-stars-buildings 1.0.1, the vehicles and characters packs 1.0.0, wax-o 0.5.2 (`tools/publish.py`). A published zip must never be rebuilt with other content under the same version.
- Building models are drawn at their true height above their footprint: keep 3x3 machines low (`height` in a family's FAMILY) so their top stays over their own tiles.
- Not checked in game yet (0.14.5 / 0.5.2): the adjustable inserter panel, Logicire curves, steady Relay power.
- On main, not released yet: duo-stars adjustable inserter panel shows only unlocked tiles, splitters built over a belt take its direction (per-player setting; not tried by hand in game yet); wax-o rush farming, recipe icons, crates lowered, Logicire underground fixed (50 tiles), Waxo and Magneta crafts sorted into their own tabs.
- Walls redesign in progress on branch walls-redesign (its own worktree), for a later release.
- Not done yet: the dedicated server on the VPS (`server/`, needs the owner's go-ahead).
