"""Renders the procedural 3D models with Blender, then writes the mod's graphics.

Usage:
  python tools/models/make.py [model ...] [--preview out.png] [--blender path] [--skip-render]

Models are built in tools/models/render.py (no model files needed). Writes:
  graphics/icons/<model>.png               64 px icon with mipmaps
  graphics/technology/<research>.png       256 px research picture (TECHNOLOGIES)
  graphics/entity/<building>/<building>[-shadow|-glow].png   buildings
Needs Blender 5.2, Pillow, numpy, and imagequant for smaller files.
After a building changes, re-run python tools/make-graphics.py --only tiers
(its tier paint is made from these files).
"""

import argparse
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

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
# generator, processor and rocket core of each satellite.
for _sat, _models in {
    "lumen": ("prism", "flux-lantern", "photonic-processor", "photonic-matrix"),
    "cendre": ("ash-crucible", "ember-hearth", "gold-circuit", "ember-core"),
    "ion": ("ion-coil", "ion-dynamo", "ion-capacitor", "silver-core"),
    "muta": ("mutation-vat", "spore-burner", "mutant-neuron", "mutant-cortex"),
    "givre": ("cryo-forge", "methane-engine", "cryo-chip", "frost-core"),
}.items():
    for _stage, _model in zip(("refining", "power", "processors", "rocket"), _models):
        TECHNOLOGIES[f"duo-stars-{_sat}-{_stage}"] = "duo-stars-" + _model


def fit_square(img, margin=0.04):
    """Crops to the visible pixels and centres them in a square."""
    alpha = np.asarray(img)[..., 3]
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


def save(img, rel, colors=None):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if colors and imagequant:
        img = imagequant.quantize_pil_image(img.convert("RGBA"), dithering_level=1.0, max_colors=colors,
                                            min_quality=0, max_quality=100)
    img.save(path, optimize=True)
    return path


def building_files(model):
    key = model.replace("duo-stars-", "")
    folder = os.path.join(BUILD, "entity", key)
    if not os.path.isdir(folder):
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("models", nargs="*")
    ap.add_argument("--preview")
    ap.add_argument("--blender", default=BLENDER)
    ap.add_argument("--skip-render", action="store_true", help="reuse tools/models/build")
    args = ap.parse_args()

    if not args.skip_render:
        if not args.models and os.path.isdir(BUILD):
            shutil.rmtree(BUILD)
        command = [args.blender, "--background", "--factory-startup", "--python-exit-code", "1",
                   "--python", os.path.join(HERE, "render.py"), "--"] + args.models
        if subprocess.call(command) != 0:
            sys.exit("Blender failed")

    icons = {}
    for file in sorted(os.listdir(os.path.join(BUILD, "icons"))):
        model = file[:-4]
        if args.models and model not in args.models:
            continue
        square = fit_square(Image.open(os.path.join(BUILD, "icons", file)).convert("RGBA"))
        icons[model] = square
        save(icon_strip(square), f"icons/{model}.png")
        building_files(model)
        if model.startswith("duo-stars-loader-"):
            loader_files(model)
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
