"""Checks that every research can be reached and that its recipes can be made.

Starts from what can be mined and the recipes known from the start, then
researches everything it can until nothing new comes. Fails on a visible
research left out (loop, science pack or trigger never within reach), on one
that unlocks a hidden or missing recipe, and on a recipe shown in the
Factoriopedia that no research gives or whose ingredients never exist.
It says nothing about the order of the journey: a planet counts as reached.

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


def reach(raw):
    recipes, techs = raw["recipe"], raw["technology"]
    items = {n: p for group in raw.values() for n, p in group.items() if isinstance(p, dict) and p.get("stack_size")}
    have, done = start(raw), set()
    known = {n for n, r in recipes.items() if r.get("enabled") is not False and not n.endswith("-recycling")}
    size = None
    while size != (len(have), len(done)):
        size = (len(have), len(done))
        for name in known:
            if all(i["name"] in have for i in listed(recipes[name].get("ingredients"))):
                have.update(r["name"] for r in listed(recipes[name].get("results")))
        for name in have & items.keys():
            have.update(items[name][key] for key in ("spoil_result", "burnt_result") if items[name].get(key))
            have.update(p["name"] for p in listed(items[name].get("rocket_launch_products")))
        for name, tech in techs.items():
            if name in done or tech.get("enabled") is False or set(listed(tech.get("prerequisites"))) - done:
                continue
            needed = {i[0] for i in listed((tech.get("unit") or {}).get("ingredients"))}
            trigger = tech.get("research_trigger") or {}
            for key in ("item", "fluid"):
                wanted = trigger.get(key)
                if wanted:
                    needed.add(wanted["name"] if isinstance(wanted, dict) else wanted)
            if needed <= have:
                done.add(name)
                known.update(e["recipe"] for e in listed(tech.get("effects"))
                             if e["type"] == "unlock-recipe" and e["recipe"] in recipes)
    return have, done, known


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
    found = list(problems(raw))
    for line in found:
        print(line)
    print(f"{len(raw['technology'])} researches, {len(found)} problems")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
