"""Duo Stars rails: the ground rail pieces painted in 2D (they lie flat), on
the exact paths of the game. Python, outside Blender:

  python tools/models/families/trains/rails.py [--preview]

The path of every piece (straight, half-diagonal, curved-a and -b, all
directions) is read from the centre line of the vanilla segment
visualisation sheet, which the engine's rail geometry draws; everything
else is our own: a dark ballast shoulder, a clean ballast bed, concrete
sleepers with amber rail clips, a dark rail foot and polished steel heads.

Writes, with the vanilla atlas layout (same x, y, sizes and variation
counts, so the looks only swap file names):
  graphics/entity/families/rail/rail-<layer>.png   metals, backplates, ties,
      stone-path-inside, stone-path, endings-background, endings-foreground
  graphics/icons/families/<key>-1.png, graphics/technology/families/<key>-1.png
  prototypes/looks/sheets/straight_rail.lua (the others return it)
"""

import math
import zlib
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.dirname(os.path.dirname(HERE))
REPO = os.path.dirname(os.path.dirname(MODELS))
FACTORIO = r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\data\base\graphics\entity\rails\rail"
OUT = os.path.join(REPO, "graphics", "entity", "families", "rail")
PX = 64  # pixels per tile in the sheets (drawn at scale 0.5)
SS = 2  # supersampling
GAUGE = 0.594  # rail heads at +-GAUGE, as vanilla and the rolling stock (trains/__init__.py)

# rail type: [(direction, (x, y), (w, h), variations)], as base/prototypes/entity/rail-pictures.lua
PIECES = {
    "straight": [("north", (0, 256), 256, 8), ("northeast", (0, 2048), 384, 3), ("east", (0, 0), 256, 8),
                 ("southeast", (0, 896), 384, 3)],
    "half-diagonal": [("north", (0, 1280), 384, 3), ("northeast", (0, 1664), 384, 3), ("east", (0, 2432), 384, 3),
                      ("southeast", (0, 512), 384, 3)],
    "curved-a": [(d, (2048, n * 512), 512, 4) for d, n in zip(
        ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"),
        (3, 12, 7, 0, 11, 4, 15, 8))],
    "curved-b": [(d, (2048, n * 512), 512, 4) for d, n in zip(
        ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"),
        (2, 13, 6, 1, 10, 5, 14, 9))],
}
KEYS = {"straight": "straight-rail", "half-diagonal": "half-diagonal-rail", "curved-a": "curved-rail-a",
        "curved-b": "curved-rail-b"}
LAYERS = ("metals", "backplates", "ties", "stone-path-inside", "stone-path")

BALLAST = np.array((0.43, 0.41, 0.38))
SHOULDER = np.array((0.29, 0.27, 0.24))
CONCRETE = np.array((0.56, 0.55, 0.52))
STEEL = np.array((0.80, 0.82, 0.85))
FOOT = np.array((0.20, 0.18, 0.17))
AMBER = np.array((0.95, 0.62, 0.12))


# ---------------------------------------------------------------- paths

def centre_line(seg, x, y, size):
    """The centre line of a piece (tile coordinates from the piece centre,
    y down), ordered, resampled every 0.02 tile."""
    cell = np.asarray(seg.crop((x, y, x + size, y + size)))[..., -1].astype(np.float32)
    ys, xs = np.nonzero(cell > 40)
    w = cell[ys, xs]
    pts = np.stack([(xs + 0.5 - size / 2) / PX, (ys + 0.5 - size / 2) / PX], 1)
    c = (pts * w[:, None]).sum(0) / w.sum()
    u, s, vt = np.linalg.svd(pts - c, full_matrices=False)
    axis = vt[0]
    t = (pts - c) @ axis
    n = (pts - c) @ np.array([-axis[1], axis[0]])
    bins = np.linspace(t.min(), t.max(), 60)
    idx = np.clip(np.digitize(t, bins) - 1, 0, len(bins) - 2)
    line = []
    for b in range(len(bins) - 1):
        sel = idx == b
        if sel.any():
            line.append((t[sel] * w[sel]).sum() / w[sel].sum())
            line[-1] = (line[-1], (n[sel] * w[sel]).sum() / w[sel].sum())
    line = np.array(line)
    # a smooth fit (cubic in the chord coordinate) through the bins
    coef = np.polyfit(line[:, 0], line[:, 1], 3)
    tt = np.linspace(t.min(), t.max(), 400)
    nn = np.polyval(coef, tt)
    p = c + tt[:, None] * axis + nn[:, None] * np.array([-axis[1], axis[0]])
    # the overlay line stops short of the piece ends (about half a tile):
    # extend both ends along their tangent to the whole-tile point they reach
    p = resample(p, 0.01)
    for k in (0, -1):
        end = p[k]
        t = (p[0] - p[5]) if k == 0 else (p[-1] - p[-6])
        t = t / np.linalg.norm(t)
        dirs = np.array([(a, b) for a, b in ((0, 1), (1, 2), (1, 1), (2, 1), (1, 0)) for _ in (0,)], float)
        dirs = np.concatenate([dirs * (sx, sy) for sx in (-1, 1) for sy in (-1, 1)])
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        t = dirs[(dirs @ t).argmax()]  # the rail direction nearest the fitted tangent
        best = None
        for e in np.arange(0.0, 0.9, 0.002):
            q = end + t * e
            err = np.abs(q - np.round(q)).max()
            if err < 0.03 and (best is None or err < best[0] - 0.005):
                best = (err, e)
            if best and e > best[1] + 0.05:
                break
        if best:
            # end exactly on the grid point, along the exact rail direction:
            # bend the last tile of the fit onto the straight line through
            # that point (smoothstep, so position and tangent both match),
            # then extend straight. A jump to the rounded point would tilt
            # the last segment, which sets the cut of the ballast at the
            # joint (V notches between pieces on curves).
            target = np.round(end + t * best[1])
            q = p[::-1] if k == -1 else p
            dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
            straight = target[None, :] - t[None, :] * (best[1] + dist[:, None])
            w = 1 - smoothstep(0.0, 1.0, dist)[:, None]
            q = (1 - w) * q + w * straight
            q = q[::-1] if k == -1 else q
            steps = np.arange(0.01, best[1] + 1e-6, 0.01)
            ext = target[None, :] - t[None, :] * (best[1] - steps)[:, None]
            if len(ext):
                ext[-1] = target
            p = np.concatenate([ext[::-1], q]) if k == 0 else np.concatenate([q, ext])
    return resample(p, 0.02)


def resample(p, step):
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(round(s[-1] / step)) + 1)
    ss = np.linspace(0, s[-1], n)
    return np.stack([np.interp(ss, s, p[:, 0]), np.interp(ss, s, p[:, 1])], 1)


def field(line, size):
    """Per pixel (supersampled) of a size px cell: arc length s, signed lateral
    offset d (tiles), and the path direction; the line is extended past its
    ends so d stays perpendicular there."""
    step = np.linalg.norm(line[1] - line[0])
    t0 = (line[1] - line[0]) / step
    t1 = (line[-1] - line[-2]) / step
    ext = 0.8
    k = int(ext / step)
    head = line[0] - t0[None, :] * (np.arange(k, 0, -1)[:, None] * step)
    tail = line[-1] + t1[None, :] * (np.arange(1, k + 1)[:, None] * step)
    full = np.concatenate([head, line, tail])
    s_of = (np.arange(len(full)) - k) * step
    tang = np.gradient(full, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    n = size * SS
    g = (np.arange(n) + 0.5) / (PX * SS) - size / (2 * PX)
    gx, gy = np.meshgrid(g, g)
    q = np.stack([gx.ravel(), gy.ravel()], 1)
    best = np.zeros(len(q), np.int32)
    coarse = full[::5]
    for a in range(0, len(q), 65536):
        chunk = q[a:a + 65536]
        d2 = ((chunk[:, None, :] - coarse[None, :, :]) ** 2).sum(2)
        best[a:a + 65536] = d2.argmin(1) * 5
    # refine around the coarse match
    out_s = np.zeros(len(q))
    out_d = np.full(len(q), 1e9)
    out_t = np.zeros((len(q), 2))
    for off in range(-6, 7):
        j = np.clip(best + off, 0, len(full) - 1)
        diff = q - full[j]
        d = np.hypot(diff[:, 0], diff[:, 1])
        better = d < np.abs(out_d)
        side = np.sign(diff[:, 0] * tang[j, 1] - diff[:, 1] * tang[j, 0])
        out_d = np.where(better, d * side, out_d)
        out_s = np.where(better, s_of[j] + (diff * tang[j]).sum(1), out_s)
        out_t = np.where(better[:, None], tang[j], out_t)
    shape = (n, n)
    return out_s.reshape(shape), out_d.reshape(shape), out_t.reshape(n, n, 2), s_of[k + len(line) - 1]


# ---------------------------------------------------------------- texture

def noise(shape, rng, scales=((1, 0.5), (3, 0.3), (8, 0.2))):
    out = np.zeros(shape, np.float32)
    for radius, amp in scales:
        r = rng.random(shape).astype(np.float32)
        img = Image.fromarray((r * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius * SS))
        a = np.asarray(img).astype(np.float32) / 255
        a = (a - a.mean()) / (a.std() + 1e-6)
        out += amp * a
    return out


def gravel(shape, rng):
    """Stones: bright and dark speckles over soft noise."""
    base = noise(shape, rng)
    speck = rng.random(shape)
    stones = np.asarray(Image.fromarray((speck * 255).astype(np.uint8), "L").filter(
        ImageFilter.GaussianBlur(0.9 * SS))).astype(np.float32) / 255
    stones = (stones - stones.mean()) / (stones.std() + 1e-6)
    return 0.07 * base + 0.11 * np.clip(stones, -2, 2)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def band(d, half, soft=0.012):
    return 1 - smoothstep(half - soft, half + soft, np.abs(d))


def down(rgba):
    """Supersampled float RGBA (premultiplied) -> 8-bit image."""
    n = rgba.shape[0] // SS
    a = rgba.reshape(n, SS, n, SS, 4).mean((1, 3))
    alpha = a[..., 3:4]
    rgb = np.where(alpha > 1e-4, a[..., :3] / np.maximum(alpha, 1e-4), 0)
    return Image.fromarray((np.clip(np.concatenate([rgb, alpha], 2), 0, 1) * 255).astype(np.uint8), "RGBA")


def premul(rgb, alpha):
    return np.concatenate([rgb * alpha[..., None], alpha[..., None]], 2)


def paint(s, d, tang, length, rng):
    """The five layers of one piece variation (supersampled, premultiplied)."""
    inside = smoothstep(-0.07, -0.03, s) * (1 - smoothstep(length + 0.03, length + 0.07, s))  # overlaps the next piece
    shape = s.shape
    layers = {}
    # ballast shoulder (lowest layer), ragged edge
    edge = 1.28 + 0.07 * noise(shape, rng, ((2, 0.6), (6, 0.4)))
    a = (1 - smoothstep(edge - 0.06, edge + 0.02, np.abs(d))) * inside
    shade = 1 + gravel(shape, rng) - 0.18 * smoothstep(0.9, 1.3, np.abs(d))
    layers["stone-path"] = premul(SHOULDER[None, None, :] * shade[..., None], a)
    # ballast bed between and around the rails
    edge = 1.02 + 0.03 * noise(shape, rng, ((2, 1.0),))
    a = (1 - smoothstep(edge - 0.04, edge + 0.02, np.abs(d))) * inside
    shade = 1 + 1.2 * gravel(shape, rng) + 0.05 * (1 - np.abs(d))
    layers["stone-path-inside"] = premul(BALLAST[None, None, :] * shade[..., None], a)
    # concrete sleepers, evenly spaced along the piece, with amber clips
    count = max(1, int(round(length / 0.5)))
    pitch = length / count
    u = (s / pitch) % 1.0 - 0.5  # -0.5..0.5 between sleepers
    half_w = 0.095 / pitch
    sleeper = (1 - smoothstep(half_w - 0.02 / pitch, half_w + 0.01 / pitch, np.abs(u))) * band(d, 1.0, 0.02) * inside
    # bevel shading: light from the top left (screen), sleepers are blocks
    light = np.array((-0.6, -0.8))
    nrm_d = np.stack([tang[..., 1], -tang[..., 0]], -1)  # lateral direction of +d
    edge_u = smoothstep(half_w * 0.55, half_w, np.abs(u)) * np.sign(u)
    edge_d = smoothstep(0.85, 1.0, np.abs(d)) * np.sign(d)
    slope = edge_u[..., None] * tang + edge_d[..., None] * nrm_d
    bevel = -(slope @ light) * 0.22
    stain = 0.06 * noise(shape, rng, ((1, 0.5), (4, 0.5)))
    rgb = CONCRETE[None, None, :] * (1 + bevel + stain)[..., None]
    clip = np.zeros(shape)
    for side in (-1, 1):
        clip = np.maximum(clip, band(d - side * (GAUGE + 0.1), 0.035) * (np.abs(u) < half_w * 0.5))
        clip = np.maximum(clip, band(d - side * (GAUGE - 0.1), 0.035) * (np.abs(u) < half_w * 0.5))
    rgb = rgb * (1 - clip[..., None]) + AMBER[None, None, :] * clip[..., None]
    pad = np.zeros(shape)
    for side in (-1, 1):
        pad = np.maximum(pad, band(d - side * GAUGE, 0.16) * (np.abs(u) < half_w * 0.85))
    rgb = rgb * (1 - 0.55 * pad[..., None] * (1 - clip[..., None]))
    shadow = (1 - smoothstep(half_w, half_w + 0.06 / pitch, np.abs(u - 0.03 / pitch))) * band(d, 1.03, 0.03) * inside
    a = np.maximum(sleeper, 0.45 * shadow * (1 - sleeper))
    rgb = np.where(sleeper[..., None] > 0.01, rgb, 0.0)
    layers["ties"] = premul(rgb, a)
    # rail foot and its shadow (backplates), polished heads (metals)
    foot = np.zeros(shape)
    head = np.zeros(shape)
    hrgb = np.zeros(shape + (3,))
    for side in (-1, 1):
        off = d - side * GAUGE
        foot = np.maximum(foot, band(off - 0.015, 0.085, 0.01))
        h = band(off, 0.048, 0.008)
        # head profile: a bright crown, darker flanks, the lit side towards the top left
        lit = (nrm_d @ light) * side
        prof = 1.0 - 0.9 * (off / 0.048) ** 2
        tone = 0.55 + 0.4 * np.clip(prof, 0, 1) + 0.12 * np.sign(off) * -lit
        hrgb = np.where(h[..., None] > head[..., None], STEEL[None, None, :] * tone[..., None], hrgb)
        head = np.maximum(head, h)
    layers["backplates"] = premul(np.broadcast_to(FOOT, shape + (3,)) * np.ones(shape)[..., None], foot * inside)
    layers["metals"] = premul(hrgb, head * inside)
    return layers


# ---------------------------------------------------------------- endings

def endings():
    """16 directions of a buffer stop: a concrete block across the track
    with an amber and black bumper, on a gravel heap (background), and the
    rail stubs and bumper (foreground)."""
    size = 256
    rng = np.random.default_rng(7)
    back = np.zeros((size * SS, size * SS * 16, 4))
    fore = np.zeros_like(back)
    n = size * SS
    g = (np.arange(n) + 0.5) / (PX * SS) - size / (2 * PX)
    gx, gy = np.meshgrid(g, g)
    for k in range(16):
        a = 2 * math.pi * k / 16
        t = np.array((math.sin(a), -math.cos(a)))  # direction of the rail (screen, y down)
        nrm = np.array((-t[1], t[0]))
        s = gx * t[0] + gy * t[1]
        d = gx * nrm[0] + gy * nrm[1]
        heap = (np.hypot(s / 0.75, d / 1.35) < 1 + 0.08 * noise(s.shape, rng, ((2, 1.0),))).astype(float)
        heap = np.asarray(Image.fromarray((heap * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))) / 255
        shade = 1 + gravel(s.shape, rng)
        bg = premul(SHOULDER[None, None, :] * 1.1 * shade[..., None], heap)
        block = band(s - 0.1, 0.16, 0.02) * band(d, 0.95, 0.02)
        bevel = 1 + 0.2 * (-(s - 0.1) / 0.16 * (t @ np.array((-0.6, -0.8)))) - 0.1 * np.abs(d)
        stripes = ((np.floor((d + 2) / 0.18) % 2) == 0)
        bumper = band(s + 0.12, 0.06, 0.015) * band(d, 0.8, 0.02)
        rgb = CONCRETE[None, None, :] * bevel[..., None]
        brgb = np.where(stripes[..., None], AMBER[None, None, :], np.array((0.06, 0.06, 0.06))[None, None, :])
        fg_rgb = np.where(bumper[..., None] > 0.01, brgb, rgb)
        fg_a = np.maximum(block, bumper)
        for side in (-1, 1):  # rail stubs ending at the bumper
            stub = band(d - side * GAUGE, 0.048, 0.008) * (1 - smoothstep(-0.08, -0.05, s)) * smoothstep(-1.0, -0.7, s)
            foot = band(d - side * GAUGE - 0.015, 0.085, 0.01) * (1 - smoothstep(-0.08, -0.05, s)) * smoothstep(-1.0, -0.7, s)
            fg_rgb = np.where(foot[..., None] > fg_a[..., None], FOOT[None, None, :], fg_rgb)
            fg_a = np.maximum(fg_a, foot)
            fg_rgb = np.where(stub[..., None] > 0.3, STEEL[None, None, :] * 0.9, fg_rgb)
            fg_a = np.maximum(fg_a, stub)
        x0 = k * n
        back[:, x0:x0 + n] = bg
        fore[:, x0:x0 + n] = premul(fg_rgb, fg_a)
    return back, fore


def down_wide(rgba, w, h):
    a = rgba.reshape(h, SS, w, SS, 4).mean((1, 3))
    alpha = a[..., 3:4]
    rgb = np.where(alpha > 1e-4, a[..., :3] / np.maximum(alpha, 1e-4), 0)
    return Image.fromarray((np.clip(np.concatenate([rgb, alpha], 2), 0, 1) * 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- sheets

def main():
    seg = Image.open(os.path.join(FACTORIO, "rail-segment-visualisations-middle.png")).convert("LA")
    sheets = {layer: Image.new("RGBA", seg.size, (0, 0, 0, 0)) for layer in LAYERS}
    paths = {}
    for rail_type, pieces in PIECES.items():
        for direction, (x, y), size, variations in pieces:
            line = centre_line(seg, x, y, size)
            paths[rail_type, direction] = line
            s, d, tang, length = field(line, size)
            for v in range(variations):
                rng = np.random.default_rng(zlib.crc32(f"{rail_type}{direction}{v}".encode()))
                layers = paint(s, d, tang, length, rng)
                for name, rgba in layers.items():
                    sheets[name].paste(down(rgba), (x + v * size, y))
            print(rail_type, direction, "length %.3f" % length, "ends", np.round(line[0], 2), np.round(line[-1], 2))
    os.makedirs(OUT, exist_ok=True)
    for name, img in sheets.items():
        img.save(os.path.join(OUT, f"rail-{name}.png"), optimize=True)
    back, fore = endings()
    down_wide(back, 256 * 16, 256).save(os.path.join(OUT, "rail-endings-background.png"), optimize=True)
    down_wide(fore, 256 * 16, 256).save(os.path.join(OUT, "rail-endings-foreground.png"), optimize=True)
    icons(sheets)
    write_lua()


def piece_image(sheets, x, y, size):
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for name in ("stone-path", "stone-path-inside", "ties", "backplates", "metals"):
        out.alpha_composite(sheets[name].crop((x, y, x + size, y + size)))
    return out


def icons(sheets):
    sys.path.insert(0, MODELS)
    from make import fit_square, icon_strip, save, shrink
    for rail_type, pieces in PIECES.items():
        direction, (x, y), size, _ = pieces[0] if rail_type != "straight" else pieces[1]
        img = fit_square(piece_image(sheets, x, y, size))
        key = KEYS[rail_type]
        save(icon_strip(img), f"icons/families/{key}-1.png")
        save(shrink(img, 256), f"technology/families/{key}-1.png")


def write_lua():
    path = os.path.join(REPO, "prototypes", "looks", "sheets", "straight_rail.lua")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("-- Generated by tools/models/families/trains/rails.py: the rail sheets share\n")
        f.write("-- the vanilla atlas layout (prototypes/looks/rails.lua). Do not edit.\n")
        f.write('return {[1] = {folder = "entity/families/rail", layers = {')
        f.write(", ".join('"%s"' % n for n in LAYERS) + "}}}\n")
    for key in ("half_diagonal_rail", "curved_rail_a", "curved_rail_b"):
        with open(os.path.join(REPO, "prototypes", "looks", "sheets", key + ".lua"), "w", encoding="utf-8",
                  newline="\n") as f:
            f.write("-- Generated by tools/models/families/trains/rails.py. Do not edit.\n")
            f.write('return require("prototypes.looks.sheets.straight_rail")\n')


if __name__ == "__main__":
    main()
