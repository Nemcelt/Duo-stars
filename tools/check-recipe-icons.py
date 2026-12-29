"""Checks that recipes show their items as the items look now.

A recipe with a picture of its own (steel with oxygen: a steel plate and
oxygen in the corner) keeps the game's old picture when only the item's icon
is replaced by our 3D render (prototypes/looks/init.lua). Recycling recipes
are left out: they show the recycled thing, whatever it looks like.

Usage: python tools/check-recipe-icons.py [data-raw-dump.json]
The dump is written by tools/test-load.ps1, which runs this check.
"""

import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VANILLA = re.compile(r"__(?:base|space-age|quality)__/graphics/icons/(?:fluid/)?(.+)\.png$")


def layers(prototype):
    if prototype.get("icons"):
        return [layer.get("icon") or "" for layer in prototype["icons"]]
    return [prototype.get("icon") or ""]


def stale(raw):
    """(recipe, item) of every recipe that shows an item with an old picture."""
    shown = {}
    for kind, prototypes in raw.items():
        for name, prototype in prototypes.items() if isinstance(prototypes, dict) else ():
            if isinstance(prototype, dict) and (kind == "fluid" or prototype.get("stack_size")):
                shown[name] = layers(prototype)
    found = []
    for name, recipe in raw["recipe"].items():
        if name.endswith("-recycling"):
            continue
        for icon in layers(recipe):
            vanilla = VANILLA.match(icon)
            if vanilla and vanilla[1] in shown and icon not in shown[vanilla[1]]:
                found.append((name, vanilla[1]))
    return found


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, ".test", "data-raw-dump-normal.json")
    with open(path, encoding="utf-8") as file:
        found = stale(json.load(file))
    for recipe, item in found:
        print(f"{recipe}: old picture of {item}")
    print(f"{'FAILED' if found else 'OK'}: {len(found)} recipes with an old picture of an item")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
