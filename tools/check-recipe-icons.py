"""Checks that recipes and belts show the items as the items look now.

A recipe with a picture of its own (steel with oxygen: a steel plate and
oxygen in the corner) keeps the game's old picture when only the item's icon
is replaced by our 3D render (prototypes/looks/init.lua). Recycling recipes
are left out: they show the recycled thing, whatever it looks like.

On belts and on the ground, an item with `pictures` shows them instead of its
icon: with an icon of ours, they must be ours too.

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


def on_belts(raw):
    """Every item with an icon of ours that belts show with the game's picture."""
    return [name for prototypes in raw.values() if isinstance(prototypes, dict)
            for name, item in prototypes.items()
            if isinstance(item, dict) and item.get("stack_size") and item.get("pictures")
            and any(icon.startswith("__duo-stars") for icon in layers(item))
            and re.search(r"__(?:base|space-age|quality)__/", json.dumps(item["pictures"]))]


def redrawn(raw):
    """Every barrel and uranium recipe still drawn with the game's own picture."""
    own = re.compile(r"/barreling/|/(?:uranium-processing|kovarex-enrichment-process|nuclear-fuel-reprocessing)\.png$")
    return [name for kind in ("item", "recipe") for name, prototype in raw[kind].items()
            if any(own.search(icon) for icon in layers(prototype)) and not name.endswith("-recycling")]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, ".test", "data-raw-dump-normal.json")
    with open(path, encoding="utf-8") as file:
        raw = json.load(file)
    found, belts = stale(raw), on_belts(raw)
    for recipe, item in found:
        print(f"{recipe}: old picture of {item}")
    for item in belts:
        print(f"{item}: old picture on belts")
    old = redrawn(raw)
    for name in old:
        print(f"{name}: the game's own picture")
    failed = found or belts or old
    print(f"{'FAILED' if failed else 'OK'}: {len(found)} recipes with an old picture of an item, "
          f"{len(belts)} items with an old picture on belts")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
