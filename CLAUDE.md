# Duo Stars

Factorio 2.1 + Space Age overhaul for two players. See README.md for content, structure and tools.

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

- Code, comments and commit messages in English; README and design docs in French; every text in `locale/en` and `locale/fr` (`python tools\check-locale.py`).
- Balance lives in tables (`prototypes/tiers/config.lua`), not in generators.
- Close Factorio before running the tests.

## Related

- Waxo & Magneta (mod `wax-o`, planets `wax-o` and `magneta`): `..\wax-o` (its own git repository).
- Duo Stars spec: (private link)
