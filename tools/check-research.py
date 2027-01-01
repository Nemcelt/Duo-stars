"""Checks that every research can be reached and that its recipes can be made.

Starts from what can be mined and the recipes known from the start, then
researches everything it can until nothing new comes. Fails on a visible
research left out (loop, science pack or trigger never within reach), on one
that unlocks a hidden or missing recipe, and on a recipe shown in the
Factoriopedia that no research gives or whose ingredients never exist.
Then checks the order: with only what comes before it in the tree, each
research of Duo Stars must have its science packs, and the ingredients of the
recipes it unlocks. A planet or a moon counts as reached.

Usage: python tools/check-research.py [data-raw-dump.json]
The dump is written by tools/test-load.ps1, which runs this check.
"""

import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MINED = ("resource", "tree", "simple-entity", "plant", "fish", "asteroid-chunk", "unit-spawner",
         "lightning-attractor", "tile")
# Made by machines without a recipe, or dropped by enemies.
# Given before its ingredient on purpose: the cooling tower comes with the glycol, the steps that heat it later.
EARLY = {"duo-stars-glycol-cooling"}
GIVEN = {"steam", "fusion-plasma", "biter-egg", "pentapod-egg", "raw-fish", "wood"}


def listed(value):
    return list(value.values()) if isinstance(value, dict) else value or []


def visible(prototype):
    return not prototype.get("hidden") and prototype.get("enabled") is not False


def start(raw):
    have = set(GIVEN)
    for kind in MINED:
        for prototype in raw.get(kind, {}).values():
            mined = prototype.get("minable") or {}
            have.update(result["name"] for result in listed(mined.get("results")))
            have.update(name for name in (mined.get("result"), prototype.get("fluid")) if name)
    return have


def items_of(raw):
    return {n: p for group in raw.values() for n, p in group.items() if isinstance(p, dict) and p.get("stack_size")}


def known_at_start(raw):
    return {n for n, r in raw["recipe"].items() if r.get("enabled") is not False and not n.endswith("-recycling")}


def unlocked(tech):
    return {e["recipe"] for e in listed(tech.get("effects")) if e["type"] == "unlock-recipe"}


def needs(tech):
    """Science packs and the item or fluid of the trigger."""
    needed = {i[0] for i in listed((tech.get("unit") or {}).get("ingredients"))}
    trigger = tech.get("research_trigger") or {}
    for key in ("item", "fluid"):
        wanted = trigger.get(key)
        if wanted:
            needed.add(wanted["name"] if isinstance(wanted, dict) else wanted)
    return needed


def make(recipes, items, have, known):
    """One round of everything that can be made from `have`."""
    for name in known:
        if all(i["name"] in have for i in listed(recipes[name].get("ingredients"))):
            have.update(r["name"] for r in listed(recipes[name].get("results")))
    for name in have & items.keys():
        have.update(items[name][key] for key in ("spoil_result", "burnt_result") if items[name].get(key))
        have.update(p["name"] for p in listed(items[name].get("rocket_launch_products")))


def reach(raw):
    recipes, techs, items = raw["recipe"], raw["technology"], items_of(raw)
    have, done, known = start(raw), set(), known_at_start(raw)
    size = None
    while size != (len(have), len(done)):
        size = (len(have), len(done))
        make(recipes, items, have, known)
        for name, tech in techs.items():
            if name in done or tech.get("enabled") is False or set(listed(tech.get("prerequisites"))) - done:
                continue
            if needs(tech) <= have:
                done.add(name)
                known.update(unlocked(tech) & recipes.keys())
    return have, done, known


def early(raw):
    """Researches of Duo Stars that the tree offers before they are of use."""
    recipes, techs, items = raw["recipe"], raw["technology"], items_of(raw)
    first, basic, before = start(raw), known_at_start(raw), {}

    def ancestors(name):
        if name not in before:
            parents = set(listed(techs[name].get("prerequisites")))
            before[name] = parents.union(*(ancestors(parent) for parent in parents))
        return before[name]

    def made(researches):
        known = basic.union(*(unlocked(techs[name]) for name in researches)) & recipes.keys()
        have, size = set(first), None
        while size != len(have):
            size = len(have)
            make(recipes, items, have, known)
        return have

    for name, tech in techs.items():
        if not visible(tech) or not (name.startswith("duo-stars-") or any(n.startswith("duo-stars-") for n in needs(tech))):
            continue
        missing = needs(tech) - made(ancestors(name))
        if missing:
            yield f"research {name}: offered before {', '.join(sorted(missing))}"
        have = made(ancestors(name) | {name})
        for recipe in sorted(unlocked(tech) & recipes.keys() - EARLY):
            missing = [i["name"] for i in listed(recipes[recipe].get("ingredients")) if i["name"] not in have]
            if missing and not recipe.endswith(("-recycling", "-barrel")):
                yield f"research {name}: gives {recipe} before {', '.join(missing)}"


def problems(raw):
    have, done, known = reach(raw)
    for name, tech in raw["technology"].items():
        if not visible(tech):
            continue
        if name not in done:
            yield f"research {name}: never within reach"
        for effect in listed(tech.get("effects")):
            recipe = effect.get("recipe") if effect["type"] == "unlock-recipe" else None
            if recipe and not recipe.endswith("-recycling") and not visible_recipe(raw, recipe):
                yield f"research {name}: unlocks {recipe}, hidden or missing"
    for name, recipe in raw["recipe"].items():
        if recipe.get("hidden") or recipe.get("hidden_in_factoriopedia") or recipe.get("parameter"):
            continue
        if name.endswith("-recycling"):
            continue
        if name not in known:
            yield f"recipe {name}: shown in the Factoriopedia, given by no research"
            continue
        missing = [i["name"] for i in listed(recipe.get("ingredients")) if i["name"] not in have]
        if missing:
            yield f"recipe {name}: {', '.join(missing)} can never be made"


def visible_recipe(raw, name):
    recipe = raw["recipe"].get(name)
    return recipe is not None and not recipe.get("hidden")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, ".test", "data-raw-dump-normal.json")
    with open(path, encoding="utf-8") as file:
        raw = json.load(file)
    found = list(problems(raw)) + list(early(raw))
    for line in found:
        print(line)
    print(f"{len(raw['technology'])} researches, {len(found)} problems")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
