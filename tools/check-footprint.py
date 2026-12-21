"""Checks that what Duo Stars draws for an entity stays inside its selection
box (the yellow frame): the visible pixels of its picture layers (shadows,
glows and lights left out), for each drawn direction, against the box turned
the same way. Project rule (CLAUDE.md): nothing may stick out of the box,
above or to the sides; the game draws a building's height above its tiles, so
its back must stand in from the back edge by its height.

  python tools/check-footprint.py [--only <name prefix> ...] [--margin 0.03]

Reads the prototype dump of tools/test-load.ps1 (.test/data-raw-dump-normal.json)
and the mod's own graphics. Exits 1 when something sticks out.
"""

import argparse
import json
import os
import sys

from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMP = os.path.join(REPO, ".test", "data-raw-dump-normal.json")
PICTURE_KEYS = ("picture", "pictures", "animation", "graphics_set", "idle_animation", "structure")
_images = {}


def image(path):
    if path not in _images:
        _images[path] = Image.open(path).convert("RGBA").split()[3]
    return _images[path]


def local_file(filename):
    """__duo-stars...__/graphics/x -> repo path, or None for other mods' files."""
    if not filename.startswith("__duo-stars"):
        return None
    rest = filename.split("__/", 1)[1]
    return os.path.join(REPO, rest)


def _unused_layers(node):
    """Sprite layers (dicts with a filename) under `node`, shadows, glows and lights left out."""
    if isinstance(node, dict):
        if node.get("draw_as_shadow") or node.get("draw_as_glow") or node.get("draw_as_light"):
            return
        if "filename" in node and "width" in node:
            yield node
            return
        for value in node.values():
            yield from layers(value)
    elif isinstance(node, list):
        for value in node:
            yield from layers(value)


def extent(layer):
    """Visible part of the layer's first frame, in tiles from the entity centre."""
    path = local_file(layer["filename"])
    if not path or not os.path.exists(path):
        return None
    alpha = image(path)
    x, y, w, h = layer.get("x", 0), layer.get("y", 0), layer["width"], layer["height"]
    box = alpha.crop((x, y, x + w, y + h)).point(lambda v: 255 if v > 24 else 0).getbbox()
    if not box:
        return None
    scale = layer.get("scale", 1)
    shift = layer.get("shift", [0, 0])
    sx, sy = (shift[0], shift[1]) if isinstance(shift, list) else (shift.get("x", 0), shift.get("y", 0))
    tile = 32 / scale
    left = sx + (box[0] - w / 2) / tile
    right = sx + (box[2] - w / 2) / tile
    top = sy + (box[1] - h / 2) / tile
    bottom = sy + (box[3] - h / 2) / tile
    return left, top, right, bottom


def union(a, b):
    if a is None:
        return b
    return min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])


DIRECTIONS = ("north", "east", "south", "west")
# Left out unless --all: pieces drawn across their neighbours by design
# (connections to the next piece), and the tall structures the owner chose to
# keep (poles, towers, chimneys; 2026-12-21). Names without "duo-stars-" and
# without the tier number.
EXEMPT = {
    # across their neighbours
    "pipe", "pipe-to-ground", "bronze-pipe", "bronze-pipe-to-ground", "titanium-pipe", "titanium-pipe-to-ground",
    "heat-pipe", "straight-rail", "curved-rail-a", "curved-rail-b", "half-diagonal-rail", "rail-ramp",
    "elevated-straight-rail", "elevated-curved-rail-a", "elevated-curved-rail-b", "elevated-half-diagonal-rail",
    "rail-support", "stone-wall",
    # tall by design
    "small-electric-pole", "medium-electric-pole", "big-electric-pole", "substation",
    "duo-lighthouse", "heating-tower", "agricultural-tower", "oil-refinery", "gas-plant",
}


def base_name(name):
    import re
    return re.sub(r"-\d+$", "", name.replace("duo-stars-", "", 1))


def collect(node, direction, out):
    """Visible extents of the layers under `node`, by drawn direction: a table
    keyed north/east/south/west splits them."""
    if isinstance(node, dict):
        if node.get("draw_as_shadow") or node.get("draw_as_glow") or node.get("draw_as_light"):
            return
        if "filename" in node and "width" in node:
            e = extent(node)
            if e:
                out[direction] = union(out.get(direction), e)
            return
        for key, value in node.items():
            if key in DIRECTIONS:
                collect(value, key, out)
            elif not key.endswith("shadow"):
                collect(value, direction, out)
    elif isinstance(node, list):
        for value in node:
            collect(value, direction, out)


def turned(box, direction):
    x0, y0, x1, y1 = box
    return {"north": (x0, y0, x1, y1), "east": (-y1, x0, -y0, x1), "south": (-x1, -y1, -x0, -y0),
            "west": (y0, -x1, y1, -x0)}[direction]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--margin", type=float, default=0.03, help="tolerance in tiles")
    ap.add_argument("--all", action="store_true", help="also the pieces drawn across their neighbours (pipes, rails, walls)")
    args = ap.parse_args()
    if not os.path.exists(DUMP):
        sys.exit("prototype dump missing: run tools/test-load.ps1 first")
    dump = json.load(open(DUMP, encoding="utf-8"))
    problems, checked = [], 0
    for kind, entities in dump.items():
        if not isinstance(entities, dict):
            continue
        for name, entity in entities.items():
            if not isinstance(entity, dict) or "selection_box" not in entity:
                continue
            if args.only and not any(name.startswith(p) for p in args.only):
                continue
            box = entity["selection_box"]
            if isinstance(box, dict):
                box = [box["left_top"], box["right_bottom"]]
            (bx0, by0), (bx1, by1) = [(p["x"], p["y"]) if isinstance(p, dict) else p[:2] for p in box[:2]]
            if not args.all and base_name(name) in EXEMPT:
                continue
            drawn = {}
            for key in PICTURE_KEYS:
                if entity.get(key):
                    collect(entity[key], "north", drawn)
            for direction, extent_ in drawn.items():
                checked += 1
                x0, y0, x1, y1 = turned((bx0, by0, bx1, by1), direction)
                over = {"top": y0 - extent_[1], "left": x0 - extent_[0], "right": extent_[2] - x1,
                        "bottom": extent_[3] - y1}
                bad = {k: v for k, v in over.items() if v > args.margin}
                if bad:
                    problems.append(f"{name} ({direction}): " + ", ".join(f"{k} +{v:.2f}" for k, v in bad.items()))
    for line in problems:
        print("OUT  " + line)
    print(f"{checked} pictures checked, {len(problems)} out of their box")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
