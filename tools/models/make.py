"""Renders the procedural 3D models with Blender, then writes the mod's graphics.

Usage:
  python tools/models/make.py [model ...] [--preview out.png] [--blender path] [--skip-render]

Models are built in tools/models/render.py (no model files needed). Writes:
  graphics/icons/<model>.png               64 px icon with mipmaps
  graphics/technology/<research>.png       256 px research picture (TECHNOLOGIES)
  graphics/entity/<building>/<building>[-shadow|-glow].png   buildings
  graphics/entity/<turret>/<turret>-<base|head|raising>[-shadow|-glow].png
  graphics/entity/<turret>/<turret>-shooting-<n>.png   turrets with barrels: rest and recoil frames
  tools/models/build/<turret>-preview.png   the turret as drawn in game
  graphics/entity/<petrochemistry building>/...   sheets per direction (petrochemistry_art.py),
      tools/models/build/petrochemistry-sheets.json and -preview.png
Needs Blender 5.2, Pillow, numpy, and imagequant for smaller files.
After a building changes, re-run python tools/make-graphics.py --only tiers
(its tier paint is made from these files).
"""

import argparse
import os
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

import binary_art  # the Binary turret's sheets and effects
import petrochemistry_art  # the Nauvis petrochemistry buildings' sheets
import probe  # the survey probes' research pictures
from families import art as family_art  # the remodelled vanilla families' sheets
import projects  # the Nauvis projects' research pictures

try:
    import imagequant
except ImportError:
    imagequant = None

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(REPO, "graphics")
BUILD = os.path.join(HERE, "build")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"

# Research pictures made from a model's render.
TECHNOLOGIES = {
    "duo-stars-alloying": "duo-stars-alloy-furnace",
    "duo-stars-goldanium": "duo-stars-goldanium",
    "duo-stars-duo-alloy": "duo-stars-duo-alloy",
    "duo-stars-tier-2-components": "duo-stars-board-2",
    "duo-stars-tier-3-components": "duo-stars-board-3",
    "duo-stars-tier-4-components": "duo-stars-board-4",
    "duo-stars-tier-5-components": "duo-stars-board-5",
    "duo-stars-tier-6-components": "duo-stars-board-6",
}
# Satellite stages (lib/satellite-economy.lua: economy.stages): building,
# generator, processor and rocket core of each satellite. None: drawn by
# tools/moons-art.py (and tools/lumen-art.py redraws those of Lumen).
for _sat, _models in {
    "lumen": ("prism", "flux-lantern", "photonic-processor", "photonic-matrix"),
    "cendre": (None, "ember-hearth", "gold-circuit", None),
    "ion": (None, "ion-dynamo", "ion-capacitor", None),
    "muta": (None, "spore-burner", "mutant-neuron", None),
    "givre": ("cryo-forge", "methane-engine", "cryo-chip", "frost-core"),
}.items():
    for _stage, _model in zip(("refining", "power", "processors", "rocket"), _models):
        if _model:
            TECHNOLOGIES[f"duo-stars-{_sat}-{_stage}"] = "duo-stars-" + _model
TECHNOLOGIES.update(petrochemistry_art.TECHNOLOGIES)
TECHNOLOGIES.update(probe.TECHNOLOGIES)
TECHNOLOGIES.update(projects.TECHNOLOGIES)


def fit_square(img, margin=0.04, like=None):
    """Crops to the visible pixels (those of `like`, if given) and centres them in a square."""
    alpha = np.asarray(like or img)[..., 3]
    ys, xs = np.nonzero(alpha > 4)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    crop = img.crop(box)
    side = int(max(crop.size) * (1 + 2 * margin))
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.alpha_composite(crop, ((side - crop.size[0]) // 2, (side - crop.size[1]) // 2))
    return square


def shrink(img, size):
    small = img.resize((size, size), Image.LANCZOS)
    if size >= 32:  # renders lose crispness when reduced a lot
        small = small.filter(ImageFilter.UnsharpMask(radius=1.0, percent=60, threshold=2))
    return small


def icon_strip(img, size=64):
    strip = Image.new("RGBA", (size + size // 2 + size // 4 + size // 8, size), (0, 0, 0, 0))
    x, s = 0, size
    for _ in range(4):
        strip.alpha_composite(shrink(img, s), (x, 0))
        x, s = x + s, s // 2
    return strip


def save(img, rel, colors=None, dithering=1.0):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if colors and imagequant:
        img = imagequant.quantize_pil_image(img.convert("RGBA"), dithering_level=dithering, max_colors=colors,
                                            min_quality=0, max_quality=100)
    img.save(path, optimize=True)
    return path


def building_files(model):
    key = model.replace("duo-stars-", "")
    folder = os.path.join(BUILD, "entity", key)
    if not os.path.exists(os.path.join(folder, "color.png")):  # not a one-frame building (turret)
        return
    color = Image.open(os.path.join(folder, "color.png")).convert("RGBA")
    save(color, f"entity/{key}/{key}.png", colors=256)
    shadow = np.asarray(Image.open(os.path.join(folder, "shadow.png")).convert("RGBA"))
    only_alpha = np.zeros_like(shadow)
    only_alpha[..., 3] = shadow[..., 3]  # only the alpha matters for a shadow
    save(Image.fromarray(only_alpha, "RGBA"), f"entity/{key}/{key}-shadow.png", colors=32)
    glow = np.asarray(Image.open(os.path.join(folder, "glow.png")).convert("RGB")).astype(np.uint8)
    alpha = glow.max(axis=2)
    save(Image.fromarray(np.dstack([glow, alpha]), "RGBA"), f"entity/{key}/{key}-glow.png", colors=128)


def loader_files(model):
    """Sheets of one loader tier: 4 directions across, loading then unloading
    down (the frames of a Sprite4Way sheet, read with y = 0 and y = frame)."""
    tier = model.rsplit("-", 1)[1]
    folder = os.path.join(BUILD, "entity", "loader", tier)
    if not os.path.isdir(folder):
        return
    frames = {}
    for render_pass in ("color", "shadow", "glow"):
        for row, mode in enumerate(("in", "out")):
            for index in range(4):
                img = Image.open(os.path.join(folder, f"{mode}-{index}-{render_pass}.png")).convert("RGBA")
                frames[render_pass, row, index] = img
    size = frames["color", 0, 0].size[0]
    sheets = {p: Image.new("RGBA", (4 * size, 2 * size), (0, 0, 0, 0)) for p in ("color", "shadow", "glow")}
    for (render_pass, row, index), img in frames.items():
        if render_pass == "shadow":
            a = np.asarray(img)
            only_alpha = np.zeros_like(a)
            only_alpha[..., 3] = a[..., 3]
            img = Image.fromarray(only_alpha, "RGBA")
        elif render_pass == "glow":
            rgb = np.asarray(img.convert("RGB")).astype(np.uint8)
            img = Image.fromarray(np.dstack([rgb, rgb.max(axis=2)]), "RGBA")
        sheets[render_pass].paste(img, (index * size, row * size))
    save(sheets["color"], f"entity/loader/loader-{tier}.png", colors=256)
    save(sheets["shadow"], f"entity/loader/loader-{tier}-shadow.png", colors=32)
    save(sheets["glow"], f"entity/loader/loader-{tier}-glow.png", colors=64)


# Turrets: frame sizes and shifts as TURRET in render.py (and graphics.turret_frames in lib/graphics.lua).
TURRET = {
    "base": ((160, 176), (0, -0.3)),
    "base-shadow": ((224, 160), (0.45, 0.1)),
    "head": ((176, 224), (0, -0.75)),
    "head-shadow": ((288, 224), (0.8, 0.1)),
}
TURRET_DIRECTIONS = 64
TURRET_RAISING = 8
TURRETS = ("plasma-turret", "twin-turret")
TURRET_FRAMES = {"twin-turret": {"head": ((208, 224), (0, -0.75))}}  # as in render.py
TURRET_STRIPES = 2  # shooting sheets of turrets with barrels: 64 directions in 2 files of 32 rows


def shadow_frame(img):
    a = np.asarray(img.convert("RGBA"))
    only_alpha = np.zeros_like(a)
    # only the alpha matters for a shadow; the catcher's faint noise is cleared
    only_alpha[..., 3] = np.where(a[..., 3] < 12, 0, a[..., 3])
    return Image.fromarray(only_alpha, "RGBA")


def glow_frame(img):
    """Glow with a soft halo around the bright parts, so the plasma reads at game zoom."""
    rgb = np.asarray(img.convert("RGB")).astype(np.float32)
    halo = np.asarray(img.convert("RGB").filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    rgb = np.clip(rgb + 0.6 * halo, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, rgb.max(axis=2)]), "RGBA")


def turret_frames(folder, names):
    """Frames of `names` (file prefixes) in each pass: {pass: [images]}."""
    frames = {}
    for render_pass, convert in (("color", lambda i: i.convert("RGBA")), ("shadow", shadow_frame), ("glow", glow_frame)):
        frames[render_pass] = [convert(Image.open(os.path.join(folder, f"{n}-{render_pass}.png"))) for n in names]
    return frames


def sheet(images, columns):
    w, h = images[0].size
    rows = (len(images) + columns - 1) // columns
    out = Image.new("RGBA", (columns * w, rows * h), (0, 0, 0, 0))
    for k, img in enumerate(images):
        out.paste(img, ((k % columns) * w, (k // columns) * h))
    return out


def turret_files(key):
    """Sheets of a turret: base, head (64 directions, 8 across) and raising
    (4 directions down, frames across). A turret with barrels (fire frames) has
    shooting sheets instead of the head colour sheet: one direction per row,
    at rest then each barrel recoiling, in TURRET_STRIPES files."""
    folder = os.path.join(BUILD, "entity", key)
    if not os.path.isdir(folder):
        return
    rel = f"entity/{key}/{key}-"
    barrels = sorted({f.split("-")[2] for f in os.listdir(folder) if f.startswith("fire-")})
    groups = {
        "base": (["base"], 1),
        "head": ([f"head-{i}" for i in range(TURRET_DIRECTIONS)], 8),
        "raising": ([f"raise-{d}-{f}" for d in range(4) for f in range(TURRET_RAISING)], TURRET_RAISING),
    }
    for group, (names, columns) in groups.items():
        frames = turret_frames(folder, names)
        if not (group == "head" and barrels):
            # light dithering: the metal stays clean at game zoom
            save(sheet(frames["color"], columns), f"{rel}{group}.png", colors=256, dithering=0.5)
        save(sheet(frames["shadow"], columns), f"{rel}{group}-shadow.png", colors=32)
        save(sheet(frames["glow"], columns), f"{rel}{group}-glow.png", colors=128, dithering=0.5)
    if barrels:
        rows = TURRET_DIRECTIONS // TURRET_STRIPES
        for stripe in range(TURRET_STRIPES):
            images = []
            for i in range(stripe * rows, (stripe + 1) * rows):
                names = [f"head-{i}-color"] + [f"fire-{i}-{b}-color" for b in barrels]
                images += [Image.open(os.path.join(folder, n + ".png")).convert("RGBA") for n in names]
            save(sheet(images, 1 + len(barrels)), f"{rel}shooting-{stripe + 1}.png", colors=256, dithering=0.5)


def turret_preview(key, icon, path):
    """The turret as the game draws it (shadows, base, head, glow), in several
    directions, firing (turrets with barrels) and while rising, with its icon."""
    folder = os.path.join(BUILD, "entity", key)
    cell = 224  # 3.5 tiles at 64 px per tile
    # (colour frame, shadow and glow frame)
    views = [(f"head-{i}", f"head-{i}") for i in (0, 8, 16, 24, 32, 40, 48, 56)]
    views += [(f[:-10], "head-" + f.split("-")[1]) for f in sorted(os.listdir(folder))
              if f.startswith("fire-8-") and f.endswith("-color.png")]
    views += [(f"raise-2-{f}",) * 2 for f in (0, 3, TURRET_RAISING - 1)]
    out = Image.new("RGBA", (cell * (len(views) + 1), cell), (72, 64, 52, 255))  # dirt-coloured ground
    for k, (view, lit) in enumerate(views):
        tile = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        centre = (cell / 2, cell * 0.62)

        def put(img, part, mode="normal"):
            (w, h), (sx, sy) = TURRET_FRAMES.get(key, {}).get(part, TURRET[part])
            x = int(round(centre[0] + sx * 64 - w / 2))
            y = int(round(centre[1] + sy * 64 - h / 2))
            layer = Image.new("RGBA", tile.size, (0, 0, 0, 0))
            layer.paste(img, (x, y))
            if mode == "shadow":
                a = np.asarray(layer).astype(np.float32)
                shade = np.zeros_like(a)
                shade[..., 3] = a[..., 3] * 0.55
                layer = Image.fromarray(shade.astype(np.uint8), "RGBA")
            if mode == "add":
                t = np.asarray(tile).astype(np.float32)
                g = np.asarray(layer).astype(np.float32)
                t[..., :3] = np.clip(t[..., :3] + g[..., :3] * (g[..., 3:] / 255), 0, 255)
                tile.paste(Image.fromarray(t.astype(np.uint8), "RGBA"))
            else:
                tile.alpha_composite(layer)

        put(shadow_frame(Image.open(os.path.join(folder, "base-shadow.png"))), "base-shadow", "shadow")
        put(shadow_frame(Image.open(os.path.join(folder, f"{lit}-shadow.png"))), "head-shadow", "shadow")
        put(Image.open(os.path.join(folder, "base-color.png")).convert("RGBA"), "base")
        put(Image.open(os.path.join(folder, f"{view}-color.png")).convert("RGBA"), "head")
        put(glow_frame(Image.open(os.path.join(folder, "base-glow.png"))), "base", "add")
        put(glow_frame(Image.open(os.path.join(folder, f"{lit}-glow.png"))), "head", "add")
        out.alpha_composite(tile, (k * cell, 0))
    out.alpha_composite(icon.resize((128, 128), Image.LANCZOS), (len(views) * cell + 48, 48))
    out.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("models", nargs="*")
    ap.add_argument("--preview")
    ap.add_argument("--blender", default=BLENDER)
    ap.add_argument("--skip-render", action="store_true", help="reuse tools/models/build")
    args = ap.parse_args()

    if not args.skip_render:
        if not args.models and os.path.isdir(BUILD):
            for entry in os.listdir(BUILD):  # the families keep their renders (many hours of them)
                if entry != "families":
                    path = os.path.join(BUILD, entry)
                    shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
        command = [args.blender, "--background", "--factory-startup", "--python-exit-code", "1",
                   "--python", os.path.join(HERE, "render.py"), "--"] + args.models
        if subprocess.call(command) != 0:
            sys.exit("Blender failed")

    icons = {}
    petrochemistry_sheets = {}
    family_sheets = {}
    wanted = set()
    for name in args.models:  # "fam.<key>" stands for every tier of the family
        wanted.add(name)
        if name.startswith("fam.") and name.count(".") == 1:
            wanted.update(f"{name}.{t}" for t in range(1, 7))
    for file in sorted(os.listdir(os.path.join(BUILD, "icons"))):
        model = file[:-4]
        if args.models and model not in wanted:
            continue
        if model.startswith("fam."):
            key, tier = model[4:].rsplit(".", 1)
            # a mask lies on its picture: cropped like it (render both)
            whole = re.sub(r"-(side|top)-mask$", "", key)
            like = None if whole == key else Image.open(os.path.join(BUILD, "icons", f"fam.{whole}.{tier}.png")).convert("RGBA")
            square = fit_square(Image.open(os.path.join(BUILD, "icons", file)).convert("RGBA"), like=like)
            save(icon_strip(square), f"icons/families/{key}-{tier}.png")
            if like:
                continue
            save(shrink(square, 256), f"technology/families/{key}-{tier}.png")
            if os.path.exists(os.path.join(BUILD, "families", key, tier, "frames.json")):
                family_sheets.setdefault(key, {})[int(tier)] = family_art.files(key, int(tier), save)
            continue
        square = fit_square(Image.open(os.path.join(BUILD, "icons", file)).convert("RGBA"))
        icons[model] = square
        save(icon_strip(square), f"icons/{model}.png")
        building_files(model)
        if model.startswith("duo-stars-loader-"):
            loader_files(model)
        key = model.replace("duo-stars-", "")
        if key in TURRETS:
            turret_files(key)
            turret_preview(key, square, os.path.join(BUILD, f"{key}-preview.png"))
        if model == binary_art.NAME:
            binary_art.files(BUILD, fit_square, icon_strip, save)
        if key in petrochemistry_art.KEYS:
            petrochemistry_sheets[key] = petrochemistry_art.files(key, save)
    if petrochemistry_sheets:
        petrochemistry_art.write_sheets(petrochemistry_sheets)
    for key, infos in family_sheets.items():
        family_art.write_lua(key, infos)
        family_art.preview(key)
    for technology, model in TECHNOLOGIES.items():
        if model in icons:
            save(shrink(icons[model], 256), f"technology/{technology}.png")

    if args.preview:
        sheet = Image.new("RGBA", (len(icons) * 140, 140), (46, 46, 50, 255))
        for i, square in enumerate(icons.values()):
            sheet.alpha_composite(square.resize((128, 128), Image.LANCZOS), (i * 140 + 6, 6))
        sheet.save(args.preview)
    print("graphics written to", OUT)


if __name__ == "__main__":
    main()
