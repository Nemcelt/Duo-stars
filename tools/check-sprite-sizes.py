"""Checks that every sprite rectangle fits in its picture.

The load tests run without graphics, so a sheet rendered again at another size
passes them and stops the real game at start ("The given sprite rectangle is
outside the actual sprite size"). Run by tools/test-load.ps1.

Usage: python tools/check-sprite-sizes.py [dump]   (default .test/data-raw-dump-normal.json)
"""

import json
import os
import re
import sys

from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# duo-stars and its graphics packs: the repository holds all their files
MOD = re.compile(r"^__duo-stars(-buildings|-vehicles|-characters)?__/(?=graphics/)")
sizes = {}
problems = {}
checked = 0


def size_of(name):
    if name not in sizes:
        path = os.path.join(REPO, MOD.sub("", name))
        sizes[name] = None
        if os.path.exists(path):
            with Image.open(path) as img:
                sizes[name] = img.size
    return sizes[name]


def number(node, key, default):
    value = node.get(key)
    return int(value) if isinstance(value, (int, float)) else default


def sprite(node, name, where, files=1):
    global checked
    square = node.get("size")
    if isinstance(square, list):
        width, height = int(square[0]), int(square[1])
    elif isinstance(square, (int, float)):
        width = height = int(square)
    else:
        width, height = number(node, "width", 0), number(node, "height", 0)
    if not (width and height):
        return
    checked += 1
    actual = size_of(name)
    if not actual:
        problems[name] = f"missing ({where})"
        return
    frames = number(node, "frame_count", 1) * number(node, "direction_count", 1) * number(node, "variation_count", 1)
    # variations without a line length: one row each (ores)
    line = number(node, "line_length", 0) or (number(node, "frame_count", 1) if "variation_count" in node else frames)
    if line == 1 and "line_length" not in node:
        line = frames
    rows = -(-frames // line)
    if files > 1:
        rows = min(rows, number(node, "lines_per_file", rows))
    need = (number(node, "x", 0) + width * min(line, frames), number(node, "y", 0) + height * rows)
    if need[0] > actual[0] or need[1] > actual[1]:
        problems[name] = f"is {actual[0]}x{actual[1]}, the sprite needs {need[0]}x{need[1]} ({where})"


def without_directions(node):
    if isinstance(node, dict):
        return {k: without_directions(v) for k, v in node.items() if k != "direction_count"}
    if isinstance(node, list):
        return [without_directions(v) for v in node]
    return node


def walk(node, where):
    if isinstance(node, dict):
        if isinstance(node.get("filename"), str) and MOD.match(node["filename"]):
            sprite(node, node["filename"], where)
        names = node.get("filenames")
        if isinstance(names, list):
            for name in names:
                if isinstance(name, str) and MOD.match(name):
                    sprite(node, name, where, len(names))
        icon = node.get("icon")
        if isinstance(icon, str) and MOD.match(icon):
            sprite({"size": number(node, "icon_size", 64)}, icon, where)
        for key, value in node.items():
            if key == "resource_indicator_animation":  # a plain animation: the game ignores its direction_count
                value = without_directions(value)
            walk(value, where)
    elif isinstance(node, list):
        for value in node:
            walk(value, where)


def main():
    dump = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, ".test", "data-raw-dump-normal.json")
    with open(dump, encoding="utf-8") as f:
        data = json.load(f)
    for kind, prototypes in data.items():
        for name, prototype in prototypes.items():
            walk(prototype, f"{kind}/{name}")
    for name, text in sorted(problems.items()):
        print(f"  {name} {text}")
    print(f"{'FAILED' if problems else 'OK'}: {checked} sprites checked, {len(problems)} do not fit their picture")
    sys.exit(1 if problems else 0)


main()
