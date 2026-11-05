"""A game-like scene of the Duo Stars railway (python, outside Blender):

  python tools/models/families/trains/scene.py [out.png]

Rails (straight, curve a, half-diagonal, curve b) from the rail sheets, a
train stop and signals, and a train (locomotive, cargo, fluid and
artillery wagons tinted with cargo colours) running into the curve, drawn
from the raw renders the way the game does (wheels at the bogies, body
orientation from the bogies).
"""

import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import preview  # noqa: E402
import rails  # noqa: E402

RAIL_LAYERS = ("stone-path", "stone-path-inside", "ties", "backplates", "metals")
PX = 64


def piece(rail_type, direction):
    for d, (x, y), size, _ in rails.PIECES[rail_type]:
        if d == direction:
            return (x, y), size
    raise KeyError(direction)


def layout():
    """Placed pieces [(rail type, direction, position)] and the path (tiles,
    from the south end northwards)."""
    seg = Image.open(os.path.join(rails.FACTORIO, "rail-segment-visualisations-middle.png")).convert("LA")
    placed = [("straight", "north", (0, y)) for y in range(22, -1, -2)]
    placed += [("curved-a", "north", (0, -3)), ("half-diagonal", "north", (-2, -8)), ("curved-b", "north", (-4, -12))]
    path = []
    end = np.array((0.0, 23.0))
    for rail_type, direction, pos in placed:
        (x, y), size = piece(rail_type, direction)
        line = rails.centre_line(seg, x, y, size) + np.array(pos, float)
        if np.linalg.norm(line[0] - end) > np.linalg.norm(line[-1] - end):
            line = line[::-1]
        path.append(line)
        end = line[-1]
    # the diagonal run after curve b, north-west
    d = (end - path[-1][-20]) / np.linalg.norm(end - path[-1][-20])
    tail = end + d[None, :] * np.arange(0.02, 4, 0.02)[:, None]
    path.append(tail)
    return placed, np.concatenate(path), (end, d)


def at(path, s):
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    acc = np.concatenate([[0], np.cumsum(seg)])
    return np.array((np.interp(s, acc, path[:, 0]), np.interp(s, acc, path[:, 1])))


def orientation(v):
    """Factorio orientation of a screen direction (0 = north, clockwise)."""
    return (math.atan2(v[0], -v[1]) / (2 * math.pi)) % 1.0


def draw_rails(canvas, placed, origin, diag):
    sheets = {l: Image.open(os.path.join(rails.OUT, f"rail-{l}.png")).convert("RGBA") for l in RAIL_LAYERS}
    extra = []
    end, d = diag
    for k in range(2):  # diagonal straight pieces after curve b
        centre = end + d * (math.sqrt(2) * (2 * k + 1))
        extra.append(("straight", "southeast" if d[0] * d[1] > 0 else "northeast", tuple(centre)))
    for layer in RAIL_LAYERS:
        for rail_type, direction, pos in placed + extra:
            (x, y), size = piece(rail_type, direction)
            img = np.asarray(sheets[layer].crop((x, y, x + size, y + size))).astype(np.float32) / 255
            c = (origin[0] + pos[0] * PX, origin[1] + pos[1] * PX)
            canvas.put(img, c, {"frame": (size, size), "shift": (0, 0)})


def frame_of(key, prefix, index):
    m = preview.meta(key)
    sets = preview.frames_of(key, m["parts"], prefix)
    f, part = sets[index % len(sets)]
    return f, part


def draw_part(canvas, key, prefix, index, centre, render_pass="color", mode="normal", tint=None):
    m = preview.meta(key)
    sets = preview.frames_of(key, m["parts"], prefix)
    if not sets and prefix in m["parts"]:  # an unsplit part (signals)
        part = m["parts"][prefix]
        sets = [(f, part) for f in part["files"]]
    if not sets:
        return
    f, part = sets[index % len(sets)]
    canvas.put(preview.load(key, f, render_pass), centre, part, mode, tint)


def vehicle(canvas, key, path, s, origin, tint, layer, lights=False):
    front, back = at(path, s + 2), at(path, s - 2)
    centre_t = (front + back) / 2
    o = orientation(front - back)
    m = preview.meta(key)
    n = len(preview.frames_of(key, m["parts"], "r"))
    half = m.get("half")
    index = int(round(o * 256)) % (128 if half else 256)
    if n not in (128, 256):  # TRAIN_FEW renders
        index = int(round(o * n / (0.5 if half else 1.0))) % n
    c = (origin[0] + centre_t[0] * PX, origin[1] + centre_t[1] * PX)
    if layer == "shadow":
        draw_part(canvas, key, "rshadow", index, c, "shadow", "shadow")
        for extra in ("rcannonshadow", "rbarrelshadow"):
            draw_part(canvas, key, extra, index, c, "shadow", "shadow")
        return
    if layer == "wheels":
        w = preview.meta("locomotive")
        nw = len(preview.frames_of("locomotive", w["parts"], "wheelsr"))
        for p in (front, back):
            ob = orientation(at(path, s + 2.05 if p is front else s - 1.95) - at(path, s + 1.95 if p is front else s - 2.05))
            draw_part(canvas, "locomotive", "wheelsr", int(round(ob * nw)) % nw,
                      (origin[0] + p[0] * PX, origin[1] + p[1] * PX))
        return
    draw_part(canvas, key, "r", index, c)
    draw_part(canvas, key, "rmask", index, c, tint=tint)
    for extra in ("rcannon", "rbarrel"):
        draw_part(canvas, key, extra, index, c)
    if lights:
        draw_part(canvas, key, "rlight", index, c, "glow", "add")


def main(out=None):
    placed, path, diag = layout()
    W, H = 1300, 2500
    origin = (900, 1060)
    canvas = preview.Canvas(W, H)
    draw_rails(canvas, placed, origin, diag)
    length = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
    # train stop beside the straight (rail 2 tiles to its left), signals
    stop = (origin[0] + 2 * PX, origin[1] + 1 * PX)
    have = lambda key: os.path.exists(os.path.join(preview.BUILD, key, "1", "frames.json"))
    if have("train-stop"):
        draw_part(canvas, "train-stop", "ground", 0, stop)
        draw_part(canvas, "train-stop", "shadow", 0, stop, "shadow", "shadow")
        draw_part(canvas, "train-stop", "bottom", 0, stop)
    for key, pos, state in (("rail-signal", (1.5, 6.5), 2), ("rail-chain-signal", (1.5, -2.5), 2)):
        if have(key):
            c = (origin[0] + pos[0] * PX, origin[1] + pos[1] * PX)
            m = preview.meta(key)
            n = len(m["states"])
            frame = 0 * n + state  # direction 0: along the north-south rail
            draw_part(canvas, key, "shadow", frame, c, "shadow", "shadow")
            draw_part(canvas, key, "structure", frame, c)
            draw_part(canvas, key, "structure", frame, c, "glow", "add")
    train = [("locomotive", (0.92, 0.07, 0.0), True), ("cargo-wagon", (0.8, 0.45, 0.15), False),
             ("fluid-wagon", (0.15, 0.2, 0.25), False), ("cargo-wagon", (0.35, 0.65, 0.9), False),
             ("artillery-wagon", (0.43, 0.23, 0.0), False)]
    front_s = length - 8.5
    cars = [(key, front_s - 7 * k, tint, lights) for k, (key, tint, lights) in enumerate(train)
            if have(key) and have("locomotive")]  # the locomotive renders the wheels
    for layer in ("shadow", "wheels", "body"):
        for key, s, tint, lights in sorted(cars, key=lambda c: at(path, c[1])[1]):
            vehicle(canvas, key, path, s, origin, tint, layer, lights)
    if have("train-stop"):
        draw_part(canvas, "train-stop", "top", 0, stop)
        draw_part(canvas, "train-stop", "topmask", 0, stop, tint=(0.95, 0.0, 0.0))
        draw_part(canvas, "train-stop", "lamp1g", 0, stop, "glow", "add")
        draw_part(canvas, "train-stop", "lamp2g", 0, stop, "glow", "add")
    out = out or os.path.join(preview.BUILD, "railway-scene.png")
    canvas.image().save(out)
    return out


if __name__ == "__main__":
    print(main(sys.argv[1] if len(sys.argv) > 1 else None))
