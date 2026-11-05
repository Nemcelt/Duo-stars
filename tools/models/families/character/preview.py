"""Game-like previews of a character look, from its raw renders (no need to
run make.py first). Plain Python (Pillow, numpy):

  python tools/models/families/character/preview.py armor-engineer [stage ...]

Writes in tools/models/build/families/<key>/:
  preview-<stage>.png   every direction of idle and running (and the others'
                        first direction), drawn like the game on a ground
                        tile, at 64 px per tile, the vanilla character beside
  preview-game.png      every stage at game zoom (32 px per tile)
  run-<stage>.gif       the run cycle, south-east, slowed down
"""

import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.dirname(os.path.dirname(HERE))
BUILD = os.path.join(MODELS, "build", "families")
VANILLA = r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\data\base\graphics\entity\character"
GROUND = (72, 64, 52)
PLAYER = (0.869, 0.5, 0.13)  # the default player colour
# vanilla level 1 layers (character-animations.lua): file, width, height, shift px (by_pixel), shadow
VANILLA_LAYERS = {
    "idle": [("level1_idle_shadow.png", 164, 78, (30.5, 0.5), "shadow"),
             ("level1_idle.png", 92, 116, (0.0, -21.0), "normal"),
             ("level1_idle_mask.png", 56, 90, (0.0, -26.0), "mask")],
    "running": [("level1_running.png", 88, 132, (0.0, -18.0), "normal"),
                ("level1_running_mask.png", 78, 110, (0.0, -22.0), "mask")],
}


def glow_frame(img, halo=0.6):
    rgb = np.asarray(img.convert("RGB")).astype(np.float32)
    blurred = np.asarray(img.convert("RGB").filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    rgb = np.clip(rgb + halo * blurred, 0, 255)
    return rgb / 255


class Canvas:
    def __init__(self, w, h, origin):
        self.a = np.zeros((h, w, 3), np.float32)
        self.a[...] = np.array(GROUND) / 255
        self.origin = origin

    def put(self, img, shift, scale, mode):
        """img drawn centred at origin + shift (tiles); scale 0.5 = 64 px per tile."""
        if scale == 1:
            img = img.resize((img.size[0] * 2, img.size[1] * 2), Image.BILINEAR)
        w, h = img.size
        x = int(round(self.origin[0] + shift[0] * 64 - w / 2))
        y = int(round(self.origin[1] + shift[1] * 64 - h / 2))
        H, W = self.a.shape[:2]
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x1 <= x0 or y1 <= y0:
            return
        region = self.a[y0:y1, x0:x1]
        if mode == "glow":
            g = glow_frame(img)[y0 - y:y1 - y, x0 - x:x1 - x]
            region[...] = np.clip(region + g, 0, 1)
            return
        px = np.asarray(img.convert("RGBA")).astype(np.float32)[y0 - y:y1 - y, x0 - x:x1 - x] / 255
        alpha = px[..., 3:4]
        if mode == "shadow":
            region[...] = region * (1 - 0.55 * alpha)
        elif mode == "mask":
            region[...] = region * (1 - alpha) + px[..., :3] * np.array(PLAYER) * alpha
        else:
            region[...] = region * (1 - alpha) + px[..., :3] * alpha

    def image(self):
        return Image.fromarray((self.a * 255).astype(np.uint8))


def load(key, stage):
    folder = os.path.join(BUILD, key, str(stage))
    with open(os.path.join(folder, "frames.json"), encoding="utf-8") as f:
        return folder, json.load(f)


def draw(canvas, folder, meta, anim, d, f, mirror=False):
    info = meta["anims"][anim]
    layers = info["layers"]
    order = [("shadow", "shadow"), ("color", "normal"), ("mask", "mask"), ("glow", "glow")]
    for layer, mode in order:
        if layer == "shadow" and mirror and "flipped_shadow" in layers:
            name = layers["flipped_shadow"]
        elif layer in layers:
            name = layers[layer]
        else:
            continue
        part = meta["parts"][name]
        art_pass = part["passes"][0]
        prefix = part["files"][d * info["frames"] + f]
        img = Image.open(os.path.join(folder, prefix + "-" + art_pass + ".png")).convert("RGBA")
        shift = list(part["shift"])
        if mirror and layer != "shadow":
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
            shift[0] = -shift[0]
        canvas.put(img, shift, part["scale"], mode)


def vanilla(canvas, anim, d, f):
    for file, w, h, (sx, sy), mode in VANILLA_LAYERS[anim]:
        sheet = Image.open(os.path.join(VANILLA, file)).convert("RGBA")
        img = sheet.crop((f * w, d * h, (f + 1) * w, (d + 1) * h))
        canvas.put(img, (sx / 32, sy / 32), 0.5, mode)


def stage_preview(key, stage, out):
    folder, meta = load(key, stage)
    cell_w, cell_h = 150, 190
    rows = []
    for anim in ("idle", "running", "idle_with_gun", "running_with_gun", "mining_with_tool",
                 "idle_with_gun_in_air", "take_off", "landing"):
        if anim not in meta["anims"]:
            continue
        info = meta["anims"][anim]
        dirs = info["directions"]
        frame = {"idle": 0, "running": 3, "mining_with_tool": 12, "take_off": 8, "landing": 8}.get(anim, 4)
        frame = min(frame, info["frames"] - 1)
        cells = []
        if anim in VANILLA_LAYERS:
            c = Canvas(cell_w, cell_h, (cell_w // 2, cell_h - 40))
            vanilla(c, anim, 4, frame)
            cells.append(("vanilla", c.image()))
        for d in range(dirs):
            c = Canvas(cell_w, cell_h, (cell_w // 2, cell_h - 40))
            draw(c, folder, meta, anim, d, frame)
            cells.append((str(d), c.image()))
        if dirs == 18:  # the mirrored west half
            for d in range(16, 0, -1):
                c = Canvas(cell_w, cell_h, (cell_w // 2, cell_h - 40))
                draw(c, folder, meta, anim, d, frame, mirror=True)
                cells.append((f"m{d}", c.image()))
        rows.append((anim, cells))
    width = max(len(c) for _, c in rows) * cell_w
    sheet = Image.new("RGB", (width, len(rows) * (cell_h + 16)), GROUND)
    dr = ImageDraw.Draw(sheet)
    for r, (anim, cells) in enumerate(rows):
        for i, (label, img) in enumerate(cells):
            sheet.paste(img, (i * cell_w, r * (cell_h + 16) + 16))
            dr.text((i * cell_w + 4, r * (cell_h + 16) + 18), label, fill=(230, 220, 200))
        dr.text((4, r * (cell_h + 16) + 2), anim, fill=(255, 230, 150))
    sheet.save(out)
    return out


def gif(key, stage, out, anim="running", d=3, ms=50, scale=2):
    folder, meta = load(key, stage)
    info = meta["anims"][anim]
    frames = []
    for f in range(info["frames"]):
        c = Canvas(160, 190, (80, 150))
        draw(c, folder, meta, anim, d, f)
        img = c.image()
        frames.append(img.resize((img.size[0] * scale // 2 * 2 // 2, img.size[1] * scale // 2 * 2 // 2),
                                 Image.LANCZOS) if scale != 1 else img)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=ms, loop=0)
    return out


def game_preview(key, stages, out):
    """All stages at game zoom (32 px per tile), idle south and running in 4 directions, with vanilla."""
    cells = []
    c = Canvas(120, 150, (60, 115))
    vanilla(c, "idle", 4, 0)
    cells.append(c.image())
    for stage in stages:
        folder, meta = load(key, stage)
        for anim, d, f in (("idle", 4, 0), ("idle", 3, 0), ("running", 4, 6), ("running", 2, 10),
                           ("running", 0, 3), ("idle", 6, 0)):
            if anim not in meta["anims"]:
                continue
            c = Canvas(120, 150, (60, 115))
            draw(c, folder, meta, anim, d, f)
            cells.append(c.image())
    sheet = Image.new("RGB", (len(cells) * 120, 150), GROUND)
    for i, img in enumerate(cells):
        sheet.paste(img, (i * 120, 0))
    small = sheet.resize((sheet.size[0] // 2, sheet.size[1] // 2), Image.LANCZOS)
    big = Image.new("RGB", (sheet.size[0], 150 + 75), GROUND)
    big.paste(sheet, (0, 0))
    big.paste(small, (0, 150))
    big.save(out)
    return out


def main():
    key = sys.argv[1]
    stages = [int(s) for s in sys.argv[2:]] or [s for s in (1, 2, 3)
                                                 if os.path.exists(os.path.join(BUILD, key, str(s), "frames.json"))]
    folder = os.path.join(BUILD, key)
    for stage in stages:
        print(stage_preview(key, stage, os.path.join(folder, f"preview-{stage}.png")))
        if "running" in load(key, stage)[1]["anims"]:
            print(gif(key, stage, os.path.join(folder, f"run-{stage}.gif")))
    print(game_preview(key, stages, os.path.join(folder, "preview-game.png")))


if __name__ == "__main__":
    main()
