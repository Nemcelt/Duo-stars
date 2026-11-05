"""Game-like previews of the rolling stock, from the raw renders in
tools/models/build/families/<key>/1 (python, outside Blender):

  python tools/models/families/trains/preview.py <key> [out.png]

Draws the vehicle in several directions the way the game does: shadow,
wheels at the bogies, body, the mask tinted with a few colours (overlay),
lights. Also used by trains/scene.py (a train on rails).
"""

import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(os.path.dirname(os.path.dirname(HERE)), "build", "families")
GROUND = (72, 64, 52)
COLOURS = [(0.92, 0.07, 0.0), (0.43, 0.23, 0.0), (0.2, 0.55, 0.9), (0.3, 0.75, 0.25), (0.85, 0.85, 0.85)]


def meta(key):
    with open(os.path.join(BUILD, key, "1", "frames.json"), encoding="utf-8") as f:
        return json.load(f)


def frames_of(key, parts, prefix):
    """[(file prefix, part)] of the set `prefix` in frame order."""
    out = []
    k = 1
    while f"{prefix}{k}" in parts:
        part = parts[f"{prefix}{k}"]
        out += [(f, part) for f in part["files"]]
        k += 1
    return out


def load(key, prefix, render_pass):
    img = Image.open(os.path.join(BUILD, key, "1", f"{prefix}-{render_pass}.png")).convert("RGBA")
    a = np.asarray(img).astype(np.float32) / 255
    if render_pass == "glow":
        rgb = a[..., :3]
        a = np.dstack([rgb, rgb.max(axis=2)])
    return a


def overlay(base, tint):
    """Overlay blend of a grey mask with the tint (as tint_as_overlay)."""
    t = np.array(tint, np.float32)
    return np.where(base < 0.5, 2 * base * t, 1 - 2 * (1 - base) * (1 - t))


class Canvas:
    def __init__(self, w, h, ground=GROUND):
        self.a = np.zeros((h, w, 3), np.float32)
        self.a[...] = np.array(ground, np.float32) / 255

    def put(self, img, centre, part, mode="normal", tint=None):
        """`img` (float RGBA) of `part` (frame, shift) drawn with the entity at `centre` (px)."""
        w, h = part["frame"]
        sx, sy = part["shift"]
        x = int(round(centre[0] + sx * 64 - w / 2))
        y = int(round(centre[1] + sy * 64 - h / 2))
        H, W = self.a.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + img.shape[1]), min(H, y + img.shape[0])
        if x0 >= x1 or y0 >= y1:
            return
        src = img[y0 - y:y1 - y, x0 - x:x1 - x]
        dst = self.a[y0:y1, x0:x1]
        alpha = src[..., 3:4]
        if mode == "shadow":
            dst *= 1 - 0.5 * alpha
        elif mode == "add":
            dst[...] = np.clip(dst + src[..., :3] * alpha, 0, 1)
        else:
            rgb = src[..., :3]
            if tint is not None:
                rgb = overlay(rgb, tint)
            dst[...] = dst * (1 - alpha) + rgb * alpha

    def image(self):
        return Image.fromarray((np.clip(self.a, 0, 1) * 255).astype(np.uint8), "RGB")


def draw_vehicle(canvas, key, m, index, centre, orientation, tint, lights=True, prefix="r", wheels_key="locomotive",
                 extra=()):
    """One vehicle, frame `index` of the set `prefix`, at `centre` (px)."""
    parts = m["parts"]
    wparts = meta(wheels_key)["parts"] if wheels_key != key else parts
    body = frames_of(key, parts, prefix)
    n = len(body)
    i = index % n
    shadow = frames_of(key, parts, prefix + "shadow")
    canvas.put(load(key, shadow[i][0], "shadow"), centre, shadow[i][1], "shadow")
    for name in extra:  # extra sets (cannon) shadows
        sets = frames_of(key, parts, name + "shadow")
        if sets:
            canvas.put(load(key, sets[i][0], "shadow"), centre, sets[i][1], "shadow")
    wheels = frames_of(wheels_key, wparts, "wheelsr")
    wi = int(round(orientation * len(wheels))) % len(wheels)
    for sgn in (1, -1):
        c = (centre[0] + sgn * 2 * 64 * math.sin(2 * math.pi * orientation),
             centre[1] - sgn * 2 * 64 * math.cos(2 * math.pi * orientation))
        canvas.put(load(wheels_key, wheels[wi][0], "color"), c, wheels[wi][1])
    canvas.put(load(key, body[i][0], "color"), centre, body[i][1])
    mask = frames_of(key, parts, prefix + "mask")
    if mask:
        canvas.put(load(key, mask[i][0], "color"), centre, mask[i][1], tint=tint)
    for name in extra:
        sets = frames_of(key, parts, name)
        if sets:
            canvas.put(load(key, sets[i][0], "color"), centre, sets[i][1])
    light = frames_of(key, parts, prefix + "light")
    if light and lights:
        canvas.put(load(key, light[i][0], "glow"), centre, light[i][1], "add")


def preview(key, out=None, extra=()):
    m = meta(key)
    body = frames_of(key, m["parts"], "r")
    n = len(body)
    span = 0.5 if m.get("half") else 1.0
    picks = [k * n // 8 for k in range(8)]  # eight directions, evenly spaced
    cell = 520
    canvas = Canvas(cell * 4, cell * 2)
    wn = len(frames_of("locomotive", meta("locomotive")["parts"], "wheelsr"))
    for j, i in enumerate(picks):
        orientation = span * i / n
        tint = COLOURS[j % len(COLOURS)]
        draw_vehicle(canvas, key, m, i, (cell * (j % 4) + cell / 2, cell * (j // 4) + cell / 2), orientation, tint,
                     extra=extra)
    out = out or os.path.join(BUILD, key, "preview.png")
    canvas.image().save(out)
    return out


if __name__ == "__main__":
    print(preview(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
