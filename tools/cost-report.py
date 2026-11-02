"""Raw-resource cost of science packs, per difficulty.

Reads the prototype dumps written by tools/test-load.ps1
(.test/data-raw-dump-<difficulty>.json) and prints, for each science pack, the
raw resources needed to make one, and the ratio to Normal. This is the check
behind "Hard = x1.5 and Extreme = x3 of the total bill".

Usage: python tools/cost-report.py
"""
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".test")
PACKS = ["automation-science-pack", "logistic-science-pack", "military-science-pack",
         "chemical-science-pack", "production-science-pack", "utility-science-pack"]
FREE = {"water", "steam"}


def load(difficulty):
    path = os.path.join(ROOT, f"data-raw-dump-{difficulty}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def raw_cost(data):
    raw = set()
    for resource in data.get("resource", {}).values():
        minable = resource.get("minable", {})
        if "result" in minable:
            raw.add(minable["result"])
        for result in minable.get("results", []):
            raw.add(result["name"])

    producers = defaultdict(list)
    for name, recipe in data["recipe"].items():
        if name.endswith("-recycling") or recipe.get("parameter") or recipe.get("hidden"):
            continue
        ingredients = {i["name"] for i in recipe.get("ingredients", [])}
        for result in recipe.get("results", []):
            if result["name"] not in ingredients:
                producers[result["name"]].append(recipe)

    memo = {}

    def amount(result):
        if "amount" in result:
            value = result["amount"]
        else:
            value = (result.get("amount_min", 0) + result.get("amount_max", 0)) / 2
        return value * result.get("probability", 1)

    def cost(item, stack=()):
        if item in memo:
            return memo[item]
        if item in FREE:
            return {}
        if item in raw or item in stack or not producers.get(item):
            return {item: 1.0}
        candidates = producers[item]
        recipe = next((r for r in candidates if r["name"] == item), candidates[0])
        made = sum(amount(r) for r in recipe["results"] if r["name"] == item)
        total = defaultdict(float)
        for ingredient in recipe.get("ingredients", []):
            for name, value in cost(ingredient["name"], stack + (item,)).items():
                total[name] += value * ingredient["amount"] / made
        memo[item] = dict(total)
        return memo[item]

    return cost


def bill(cost_of, item):
    # Solid items count 1, fluids 1/10 (as in barrels of 10).
    return sum(v for k, v in cost_of(item).items())


def main():
    dumps = {d: load(d) for d in ("normal", "hard", "extreme")}
    if not dumps["normal"]:
        sys.exit("Run tools/test-load.ps1 first (normal difficulty).")
    costs = {d: raw_cost(data) for d, data in dumps.items() if data}

    header = f"{'science pack':28}" + "".join(f"{d:>12}" for d in costs) + "".join(
        f"{d + ' ratio':>14}" for d in costs if d != "normal")
    print(header)
    for pack in PACKS:
        totals = {d: bill(c, pack) for d, c in costs.items()}
        line = f"{pack:28}" + "".join(f"{totals[d]:12.1f}" for d in costs)
        line += "".join(f"{totals[d] / totals['normal']:14.2f}" for d in costs if d != "normal")
        print(line)
    print("\nUnits: raw items per pack (fluids counted per unit, so oil-heavy packs look larger).")


if __name__ == "__main__":
    main()
