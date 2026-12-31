"""Packs the frames rendered by render.py into Factorio sprite sheets.

Usage (normally through tools/creatures/make.py):
  python tools/creatures/assemble.py <creature> [--preview out.png]

For each animation and pass, crops every frame to the box shared by all
directions, then writes one row per direction (16 frames wide) to
graphics/entity/<creature>/<animation>[-shadow|-glow].png, split over several
files when a sheet would pass 8192 px. The sizes, shifts and file lists go to
prototypes/creatures/<creature>.lua, which the creature prototype reads.
The glow layer shares the colour layer's box.
"downscale" in creatures.json ({pass: factor}) shrinks a pass's sheets, with a
larger sprite scale to keep the same size in game (a big creature at 32 px
per tile instead of 64 keeps the mod small).
Sheets are saved with a 256-colour palette when imagequant is installed
(pip install imagequant), full colour otherwise.
"""

import argparse
import glob
import json
import math
import os
import re

import numpy as np
from PIL import Image

try:
    import imagequant
except ImportError:
    imagequant = None

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
PX_PER_TILE = 64
MAX_SHEET = 8192
SHADOW_FLOOR = 16  # of 255
PASSES = {"color": "", "shadow": "-shadow", "glow": "-glow"}


def frames(folder):
    """{(direction, frame): path}"""
    found = {}
    for path in glob.glob(os.path.join(folder, "d*_f*.png")):
        m = re.match(r"d(\d+)_f(\d+)\.png", os.path.basename(path))
        found[(int(m[1]), int(m[2]))] = path
    return found


def save(sheet, path, colors=256, dither=1.0):
    """256 dithered colours (libimagequant, like pngquant): about 3 times smaller, no visible change.
    Shadows need far fewer levels, without dithering (its noise does not compress)."""
    if imagequant:
        sheet = imagequant.quantize_pil_image(sheet.convert("RGBA"), dithering_level=dither, max_colors=colors,
                                              min_quality=0, max_quality=100)
    sheet.save(path, optimize=True)


def fit(box, factor):
    """Grows a box so its sizes divide by 2 * factor (whole pixels once shrunk)."""
    x0, y0, x1, y1 = box
    step = 2 * factor
    return (x0 - (-(x1 - x0)) % step, y0 - (-(y1 - y0)) % step, x1, y1)


def union_box(images, threshold=4):
    box = None
    for img in images:
        alpha = np.asarray(img)[..., 3] if img.mode == "RGBA" else None
        if alpha is None or alpha.min() == 255:  # glow: opaque black background
            alpha = np.asarray(img.convert("L"))
        ys, xs = np.nonzero(alpha > threshold)
        if len(xs) == 0:
            continue
        b = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    if box is None:
        return (0, 0, 2, 2)
    # even sizes keep the centre on a whole pixel at scale 0.5
    x0, y0, x1, y1 = box
    return (x0 - (x1 - x0) % 2, y0 - (y1 - y0) % 2, x1, y1)


def lua(value, indent=""):
    if isinstance(value, dict):
        inner = indent + "  "
        body = ",\n".join(f"{inner}{k} = {lua(v, inner)}" if re.match(r"^[a-z_]+$", k) else f'{inner}["{k}"] = {lua(v, inner)}'
                          for k, v in value.items())
        return "{\n" + body + "\n" + indent + "}"
    if isinstance(value, (list, tuple)):
        return "{" + ", ".join(lua(v, indent) for v in value) + "}"
    if isinstance(value, str):
        return '"' + value + '"'
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


def glow_layer(folder):
    """What the lights of a nest add to its colour pass (see nests.py), on black: {(direction, frame): image}"""
    layer = {}
    full, cold = frames(os.path.join(folder, "full")), frames(os.path.join(folder, "color"))
    for key, path in full.items():
        lit, dark = (np.asarray(Image.open(p).convert("RGBA")).astype(float) for p in (path, cold[key]))
        added = lit[..., :3] * lit[..., 3:] / 255 - dark[..., :3] * dark[..., 3:] / 255
        # A channel already full by day may go higher: without it the lava turns green at night.
        share = (added / np.maximum(lit[..., :3], 1)).max(axis=2, keepdims=True)
        added = np.where(lit[..., :3] >= 250, np.maximum(added, share * lit[..., :3]), added)
        added[added.max(axis=2) < 8] = 0  # render noise
        layer[key] = Image.fromarray(np.clip(added, 0, 255).astype("uint8"), "RGB").convert("RGBA")
    return layer


def assemble(name, preview=None):
    build = os.path.join(HERE, "build", name)
    out_dir = os.path.join(REPO, "graphics", "entity", name)
    with open(os.path.join(HERE, "creatures.json"), encoding="utf-8") as f:
        downscale = json.load(f)[name].get("downscale", {})
    if os.path.isdir(out_dir):  # sheets of an earlier render may be split differently
        for old in glob.glob(os.path.join(out_dir, "*.png")):
            os.remove(old)
    os.makedirs(out_dir, exist_ok=True)
    result = {}
    previews = []
    for animation in sorted(os.listdir(build)):
        if animation == "probe" or not os.path.isdir(os.path.join(build, animation)):
            continue
        layers = {}
        color_box = None
        for render_pass, suffix in PASSES.items():
            found = frames(os.path.join(build, animation, render_pass))
            lights = glow_layer(os.path.join(build, animation)) if render_pass == "glow" and not found else None
            found = found or lights
            if not found:
                continue
            directions = sorted({d for d, _ in found})
            count = max(f for _, f in found) + 1
            images = lights or {key: Image.open(path).convert("RGBA") for key, path in found.items()}
            size = next(iter(images.values())).size
            factor = downscale.get(render_pass, 1)
            if render_pass == "glow":
                box = color_box
            else:
                box = union_box(images.values(), 4 if render_pass == "color" else SHADOW_FLOOR)
                if render_pass == "color":
                    box = fit(box, max(factor, downscale.get("glow", 1)))
                    color_box = box
                else:
                    box = fit(box, factor)
            w, h = (box[2] - box[0]) // factor, (box[3] - box[1]) // factor
            per_file = max(1, MAX_SHEET // h)
            files = []
            for start in range(0, len(directions), per_file):
                rows = directions[start:start + per_file]
                sheet = Image.new("RGBA", (w * count, h * len(rows)), (0, 0, 0, 255 if render_pass == "glow" else 0))
                for r, d in enumerate(rows):
                    for f in range(count):
                        if (d, f) in images:
                            frame = images[(d, f)].crop(box)
                            if factor > 1:
                                frame = frame.resize((w, h), Image.LANCZOS)
                            sheet.paste(frame, (f * w, r * h))
                part = "" if len(directions) <= per_file else f"-{start // per_file + 1}"
                file = f"{animation}{suffix}{part}.png"
                if render_pass == "shadow":  # only the alpha matters
                    # The faint veil under SHADOW_FLOOR goes, or the edge of the box shows as a rectangle.
                    alpha = sheet.getchannel("A").point(lambda a: max(0, a - SHADOW_FLOOR) * 255 // (255 - SHADOW_FLOOR))
                    sheet = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
                    sheet.putalpha(alpha)
                elif render_pass == "glow":  # additive on black: no alpha needed
                    sheet = sheet.convert("RGB")
                if render_pass == "shadow":
                    save(sheet, os.path.join(out_dir, file), 32, 0)
                else:
                    save(sheet, os.path.join(out_dir, file))
                files.append(f"__duo-stars__/graphics/entity/{name}/{file}")
            centre = ((box[0] + box[2]) / 2 - size[0] / 2, (box[1] + box[3]) / 2 - size[1] / 2)
            layers[render_pass] = {
                "filenames": files,
                "lines_per_file": per_file,
                "line_length": count,
                "frame_count": count,
                "direction_count": len(directions),
                "width": w,
                "height": h,
                "shift": [round(centre[0] / PX_PER_TILE, 4), round(centre[1] / PX_PER_TILE, 4)],
                "scale": 0.5 * factor,
            }
            if render_pass == "color":
                previews.append((animation, [images[(d, 0)].crop(box) for d in directions]))
        mouth_file = os.path.join(build, animation, "mouth.json")
        if os.path.exists(mouth_file):  # projectile start per direction, as {orientation, shift}
            with open(mouth_file, encoding="utf-8") as f:
                mouth = json.load(f)
            layers["mouth"] = [[int(d) / 16, mouth[d]] for d in sorted(mouth, key=int)]
        result[animation] = layers
        print(f"{animation}: " + ", ".join(f"{p} {l['width']}x{l['height']} x{l['frame_count']}"
                                           for p, l in layers.items() if p in PASSES))

    lua_dir = os.path.join(REPO, "prototypes", "creatures")
    os.makedirs(lua_dir, exist_ok=True)
    with open(os.path.join(lua_dir, f"{name}.lua"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"-- Generated by tools/creatures/assemble.py from the {name} renders: do not edit.\n")
        f.write("return " + lua(result) + "\n")

    if preview and previews:
        cell = max(max(i.size[0], i.size[1]) for _, imgs in previews for i in imgs)
        cols = max(len(imgs) for _, imgs in previews)
        sheet = Image.new("RGBA", (cell * cols, cell * len(previews)), (60, 64, 52, 255))
        for r, (_, imgs) in enumerate(previews):
            for c, img in enumerate(imgs):
                sheet.alpha_composite(img, (c * cell + (cell - img.size[0]) // 2, r * cell + (cell - img.size[1]) // 2))
        sheet.save(preview)
        print("preview:", preview)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("creature")
    ap.add_argument("--preview")
    args = ap.parse_args()
    assemble(args.creature, args.preview)
