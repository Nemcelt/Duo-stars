"""Sprite sheets of the Nauvis petrochemistry buildings, from the renders of
tools/models/petrochemistry.py (called by make.py; also a command line):

  python tools/models/petrochemistry_art.py --check     checks the sheets and looks.lua
  python tools/models/petrochemistry_art.py --lua       prints the SHEETS table for looks.lua
  python tools/models/petrochemistry_art.py --preview   rewrites the preview from the sheets

Writes, for each building <key> (graphics/entity/<key>/):
  <key>.png, <key>-shadow.png, <key>-glow.png   one frame per rendered direction, side by side
  <key>-<anim>-<dir>.png                        frames of an animated part, LINE frames per row
and tools/models/build/petrochemistry-sheets.json (the frames of every sheet,
which prototypes/petrochemistry/looks.lua copies as its SHEETS table).
"""

import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BUILD = os.path.join(HERE, "build")
GRAPHICS = os.path.join(REPO, "graphics")
LOOKS = os.path.join(REPO, "prototypes", "petrochemistry", "looks.lua")
SHEETS = os.path.join(BUILD, "petrochemistry-sheets.json")
PREVIEW = os.path.join(BUILD, "petrochemistry-preview.png")
KEYS = ("gas-plant", "steam-cracker", "chlor-alkali-cell", "air-separator", "arc-furnace", "oxygen-converter",
        "cooling-tower")
LINE = 8  # frames per row of an animation sheet


def shadow_frame(img):
    a = np.asarray(img.convert("RGBA"))
    only_alpha = np.zeros_like(a)
    only_alpha[..., 3] = np.where(a[..., 3] < 12, 0, a[..., 3])  # the catcher's faint noise is cleared
    return Image.fromarray(only_alpha, "RGBA")


def glow_frame(img, halo=0.6):
    """Additive glow: the lit parts with a soft halo, alpha = brightness."""
    rgb = np.asarray(img.convert("RGB")).astype(np.float32)
    blurred = np.asarray(img.convert("RGB").filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    rgb = np.clip(rgb + halo * blurred, 0, 255).astype(np.uint8)
    rgb[rgb.max(axis=2) < 3] = 0
    return Image.fromarray(np.dstack([rgb, rgb.max(axis=2)]), "RGBA")


def pad(img, size):
    """`img` centred in a frame of `size` (the shift stays the same)."""
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(img, ((size[0] - img.size[0]) // 2, (size[1] - img.size[1]) // 2))
    return out


def common(meta, part):
    w = max(meta["frames"][d][part]["frame"][0] for d in meta["directions"])
    h = max(meta["frames"][d][part]["frame"][1] for d in meta["directions"])
    return w, h


def sheet_info(key):
    """Frames of the sheets of `key`, from the render's frames.json."""
    with open(os.path.join(BUILD, "entity", key, "frames.json"), encoding="utf-8") as f:
        meta = json.load(f)
    info = {"directions": meta["directions"], "emitters": meta["emitters"], "anims": {}}
    for part in ("body", "shadow"):
        w, h = common(meta, part)
        info[part] = {"width": w, "height": h,
                      "shift": {d: meta["frames"][d][part]["shift"] for d in meta["directions"]}}
    for name, anim in meta["anims"].items():
        w, h = common(meta, name)
        info["anims"][name] = {"kind": anim["kind"], "frames": anim["frames"], "line_length": min(LINE, anim["frames"]),
                               "width": w, "height": h,
                               "shift": {d: meta["frames"][d][name]["shift"] for d in meta["directions"]}}
    return info


def files(key, save):
    """Writes the sheets of `key` with make.py's `save`; returns its sheet info."""
    folder = os.path.join(BUILD, "entity", key)
    info = sheet_info(key)
    dirs = info["directions"]
    rel = f"entity/{key}/{key}"

    def row(pass_name, part, convert):
        w, h = info[part]["width"], info[part]["height"]
        out = Image.new("RGBA", (w * len(dirs), h), (0, 0, 0, 0))
        for i, d in enumerate(dirs):
            img = convert(Image.open(os.path.join(folder, f"body-{d}-{pass_name}.png")))
            out.paste(pad(img, (w, h)), (i * w, 0))
        return out

    save(row("color", "body", lambda i: i.convert("RGBA")), rel + ".png", colors=256, dithering=0.5)
    save(row("shadow", "shadow", shadow_frame), rel + "-shadow.png", colors=32)
    save(row("glow", "body", glow_frame), rel + "-glow.png", colors=128, dithering=0.5)
    for name, anim in info["anims"].items():
        w, h, n, line = anim["width"], anim["height"], anim["frames"], anim["line_length"]
        for d in dirs:
            out = Image.new("RGBA", (w * line, h * ((n + line - 1) // line)), (0, 0, 0, 0))
            for f in range(n):
                img = Image.open(os.path.join(folder, f"anim-{name}-{d}-{f}.png"))
                img = glow_frame(img) if anim["kind"] == "glow" else img.convert("RGBA")
                out.paste(pad(img, (w, h)), ((f % line) * w, (f // line) * h))
            save(out, f"{rel}-{name}-{d}.png", colors=128 if anim["kind"] == "glow" else 256, dithering=0.5)
    return info


def write_sheets(infos):
    old = {}
    if os.path.exists(SHEETS):
        with open(SHEETS, encoding="utf-8") as f:
            old = json.load(f)
    old.update(infos)
    with open(SHEETS, "w", encoding="utf-8") as f:
        json.dump(old, f, indent=1, sort_keys=True)


# ---------------------------------------------------------------- Lua table

def num(v):
    s = ("%.6f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def lua_shifts(shifts, dirs):
    return "{" + ", ".join("%s = {%s, %s}" % (d, num(shifts[d][0]), num(shifts[d][1])) for d in dirs) + "}"


def lua_table(sheets):
    """The SHEETS table of looks.lua, as text."""
    lines = ["local SHEETS = {"]
    for key in KEYS:
        s = sheets[key]
        dirs = s["directions"]
        lines.append('  ["%s"] = {' % key)
        lines.append("    directions = {%s}," % ", ".join('"%s"' % d for d in dirs))
        for part in ("body", "shadow"):
            lines.append("    %s = {width = %d, height = %d, shift = %s}," % (
                part, s[part]["width"], s[part]["height"], lua_shifts(s[part]["shift"], dirs)))
        lines.append("    anims = {")
        for name in sorted(s["anims"]):
            a = s["anims"][name]
            lines.append('      %s = {kind = "%s", frames = %d, line_length = %d, width = %d, height = %d,' % (
                name, a["kind"], a["frames"], a["line_length"], a["width"], a["height"]))
            lines.append("        shift = %s}," % lua_shifts(a["shift"], dirs))
        lines.append("    },")
        names = sorted({n for d in dirs for n in s["emitters"][d]})
        lines.append("    points = {")
        for n in names:
            lines.append("      %s = %s," % (n, lua_shifts({d: s["emitters"][d][n] for d in dirs}, dirs)))
        lines.append("    },")
        lines.append("  },")
    lines.append("}")
    return "\n".join(lines)


def load_sheets():
    with open(SHEETS, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- checks

def check():
    """The sheets exist with the sizes of SHEETS, and looks.lua has the same table."""
    sheets = load_sheets()
    problems = []
    with open(LOOKS, encoding="utf-8") as f:
        looks = f.read()
    if lua_table(sheets) not in looks:
        problems.append("looks.lua: its SHEETS table differs from build/petrochemistry-sheets.json "
                        "(python tools/models/petrochemistry_art.py --lua)")
    total = 0
    for key in KEYS:
        s = sheets[key]
        n = len(s["directions"])
        expected = {
            f"{key}.png": (s["body"]["width"] * n, s["body"]["height"]),
            f"{key}-glow.png": (s["body"]["width"] * n, s["body"]["height"]),
            f"{key}-shadow.png": (s["shadow"]["width"] * n, s["shadow"]["height"]),
        }
        for name, a in s["anims"].items():
            rows = (a["frames"] + a["line_length"] - 1) // a["line_length"]
            for d in s["directions"]:
                expected[f"{key}-{name}-{d}.png"] = (a["width"] * a["line_length"], a["height"] * rows)
            if a["width"] * a["line_length"] > 8192 or a["height"] * rows > 8192:
                problems.append(f"{key}-{name}: sheet larger than 8192 px")
        expected_icon = os.path.join(GRAPHICS, "icons", f"duo-stars-{key}.png")
        for path, size in [(os.path.join(GRAPHICS, "entity", key, f), wh) for f, wh in expected.items()] + \
                [(expected_icon, (120, 64))]:
            if not os.path.exists(path):
                problems.append("missing " + os.path.relpath(path, REPO))
                continue
            total += os.path.getsize(path)
            with Image.open(path) as img:
                if img.size != tuple(size):
                    problems.append("%s is %dx%d, expected %dx%d" % (os.path.relpath(path, REPO), *img.size, *size))
        folder = os.path.join(GRAPHICS, "entity", key)
        extra = set(os.listdir(folder)) - set(expected)
        if extra:
            problems.append(f"{key}: unused files {sorted(extra)}")
        # the building's art must not touch the edge of its frame (a frame too small)
        with Image.open(os.path.join(folder, f"{key}.png")) as img:
            alpha = np.asarray(img.convert("RGBA"))[..., 3]
        w = s["body"]["width"]
        for i in range(n):
            cell = alpha[:, i * w:(i + 1) * w]
            if cell[0].max() > 8 or cell[-1].max() > 8 or cell[:, 0].max() > 8 or cell[:, -1].max() > 8:
                problems.append(f"{key}.png: direction {s['directions'][i]} touches its frame edge")
    for tech in TECHNOLOGIES:
        path = os.path.join(GRAPHICS, "technology", tech + ".png")
        if not os.path.exists(path):
            problems.append("missing " + os.path.relpath(path, REPO))
            continue
        total += os.path.getsize(path)
        with Image.open(path) as img:
            if img.size != (256, 256):
                problems.append("%s is %dx%d, expected 256x256" % (os.path.relpath(path, REPO), *img.size))
    return problems, total


TECHNOLOGIES = {  # research picture (make.py TECHNOLOGIES) of each building's research
    "duo-stars-natural-gas": "duo-stars-gas-plant",
    "duo-stars-brine-electrolysis": "duo-stars-chlor-alkali-cell",
    "duo-stars-steam-cracking": "duo-stars-steam-cracker",
    "duo-stars-air-separation": "duo-stars-air-separator",
    "duo-stars-nitric-acid": "duo-stars-arc-furnace",
    "duo-stars-oxygen-steelmaking": "duo-stars-oxygen-converter",
    "duo-stars-glycol": "duo-stars-cooling-tower",
}


# ---------------------------------------------------------------- preview

def preview(path=PREVIEW):
    """Each building as the game draws it while working (shadow, body,
    animated parts, glow), in every rendered direction, plus idle (north, no
    glow) and its icon."""
    sheets = load_sheets()
    rows = []
    for key in KEYS:
        s = sheets[key]
        tiles = []
        for working, dirs in ((False, s["directions"][:1]), (True, s["directions"])):
            for i, d in enumerate(dirs):
                tiles.append(draw(key, s, d, s["directions"].index(d), working, frame=3))
        icon = Image.open(os.path.join(GRAPHICS, "icons", f"duo-stars-{key}.png")).convert("RGBA").crop((0, 0, 64, 64))
        tiles.append(icon.resize((128, 128), Image.LANCZOS))
        rows.append((key, tiles))
    width = max(sum(t.size[0] + 16 for t in tiles) + 16 for _, tiles in rows)
    height = sum(max(t.size[1] for t in tiles) + 40 for _, tiles in rows)
    out = Image.new("RGBA", (width, height), (72, 64, 52, 255))
    draw_text = ImageDraw.Draw(out)
    y = 0
    for key, tiles in rows:
        draw_text.text((16, y + 8), key, fill=(235, 230, 220, 255))
        x = 16
        h = max(t.size[1] for t in tiles)
        for t in tiles:
            out.alpha_composite(t, (x, y + 30 + (h - t.size[1]) // 2))
            x += t.size[0] + 16
        y += h + 40
    out.save(path)
    return path


def draw(key, s, direction, index, working, frame=0):
    """One direction of a building drawn like the game at 64 px per tile."""
    folder = os.path.join(GRAPHICS, "entity", key)
    layers = [("shadow", s["shadow"], f"{key}-shadow.png", index, "shadow"),
              ("body", s["body"], f"{key}.png", index, "normal")]
    for name, a in sorted(s["anims"].items()):
        if a["kind"] == "color":
            layers.append((name, a, f"{key}-{name}-{direction}.png", None, "normal"))
    if working:
        layers.append(("glow", s["body"], f"{key}-glow.png", index, "add"))
        for name, a in sorted(s["anims"].items()):
            if a["kind"] == "glow":
                layers.append((name, a, f"{key}-{name}-{direction}.png", None, "add"))
    boxes = []
    for _, spec, _, _, _ in layers:
        sx, sy = spec["shift"][direction]
        boxes.append((sx * 64 - spec["width"] / 2, sy * 64 - spec["height"] / 2,
                      sx * 64 + spec["width"] / 2, sy * 64 + spec["height"] / 2))
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    canvas = np.zeros((int(y1 - y0), int(x1 - x0), 4), np.float32)
    canvas[...] = (72 / 255, 64 / 255, 52 / 255, 1)
    for (name, spec, file, column, mode), b in zip(layers, boxes):
        img = Image.open(os.path.join(folder, file)).convert("RGBA")
        w, h = spec["width"], spec["height"]
        if column is None:  # animation sheet: frame `frame`
            f = frame % spec["frames"]
            line = spec["line_length"]
            cell = img.crop(((f % line) * w, (f // line) * h, (f % line + 1) * w, (f // line + 1) * h))
        else:
            cell = img.crop((column * w, 0, (column + 1) * w, h))
        a = np.asarray(cell).astype(np.float32) / 255
        px, py = int(b[0] - x0), int(b[1] - y0)
        region = canvas[py:py + h, px:px + w]
        if mode == "shadow":
            region[..., :3] *= 1 - 0.55 * a[..., 3:4]
        elif mode == "add":
            region[..., :3] = np.clip(region[..., :3] + a[..., :3] * a[..., 3:4], 0, 1)
        else:
            region[..., :3] = region[..., :3] * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    # the building's tiles, faintly
    img = Image.fromarray((canvas * 255).astype(np.uint8), "RGBA")
    return img


def main():
    if "--lua" in sys.argv:
        print(lua_table(load_sheets()))
    if "--preview" in sys.argv:
        print("preview:", preview())
    if "--check" in sys.argv:
        problems, total = check()
        for p in problems:
            print("PROBLEM:", p)
        print("petrochemistry art: %.2f MB in the sheets and icons" % (total / 1e6))
        sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
