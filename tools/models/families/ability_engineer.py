"""The engineer's ability effects (key ability-engineer): the paladin's warm
holy light, white and gold, drawn on the player by scripts/duo/abilities.lua
(prototypes/abilities.lua).

  aegis       loop, 32 frames, 2.7 s: a faint dome of hexagonal gold facets
              round the player, a slow shimmer sweeping it, a gold ring of
              ticks on the ground at its base
  consecrate  one-shot, 24 frames, 1 s: a gold glyph circle (runes, hexagram,
              cog) stamps on the ground and fades while a curtain and motes of
              light rise from it
  forge       one-shot, 20 frames, 0.67 s: a hammer-blow of light: a pillar of
              gold falls on the player, a flash, a ground shock ring, glowing
              cracks cooling from white to ember and a spray of sparks

Each effect has a part "<effect>-under" (lower-object-above-shadow: the ground
marks and the light behind the body, colour and glow) and "<effect>"
(higher-object-under: only the light in front of the body, glow only, kept
faint over the body).

The effects are pure light, so they are drawn procedurally (numpy) in the
camera of the families (kit.screen_point: screen x = X, screen y = -(Y + Z),
tiles from the feet, 64 px per tile), not shaded by Blender. Plain Python too:

  python tools/models/families/ability_engineer.py [--frames] [effect ...]

writes the frames (--frames: without the previews) and, from the frames, the
previews in tools/models/build/families/ability-engineer/: <effect>.gif (day
on dirt and on sand, night) and <effect>-frames.png. Then
`python tools/models/make.py fam.ability-engineer --skip-render` makes the
sheets (a first full make.py run renders the unused icon).
"""

import json
import math
import os
import struct
import sys
import zlib

import numpy as np

KEY = "ability-engineer"
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(os.path.dirname(HERE), "build", "families", KEY)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SS = 2 if os.environ.get("FAMILY_QUICK") else 3  # supersampling

WHITE = np.array((1.0, 0.95, 0.84), np.float32)
GOLD = np.array((1.0, 0.74, 0.32), np.float32)
AMBER = np.array((1.0, 0.50, 0.14), np.float32)
EMBER = np.array((0.85, 0.24, 0.05), np.float32)
LEAF = np.array((0.96, 0.76, 0.34), np.float32)  # gold leaf (colour pass)
SCORCH = np.array((0.16, 0.10, 0.04), np.float32)  # burnt ground round the marks
GLOW_GAIN = 0.8  # art.glow_frame adds a blurred halo to the glow pass


# ---------------------------------------------------------------- canvas

def gauss(d, w):
    """A line of light of width w (about its full width at half height)."""
    return np.exp(-2.77 * (d / w) ** 2)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def heat(t):
    """White, gold, amber, ember for t from 0 to 1 (cooling metal)."""
    stops = [WHITE, GOLD, AMBER, EMBER]
    t = min(max(t, 0.0), 0.999) * 3
    i = int(t)
    return mix(stops[i], stops[i + 1], t - i)


class Canvas:
    """One frame of a part: `shift` (tiles) and `size` (px at 64 per tile),
    supersampled. `glow` is added light (linear), `paint` premultiplied RGBA."""

    def __init__(self, shift, size, ppt=64):
        self.shift, self.size, self.ppt = shift, size, ppt
        w, h = size
        self.x = (shift[0] + ((np.arange(w * SS) + 0.5) / SS - w / 2) / ppt).astype(np.float32)
        self.y = (shift[1] + ((np.arange(h * SS) + 0.5) / SS - h / 2) / ppt).astype(np.float32)
        self.X, self.Y = np.meshgrid(self.x, self.y)
        self.glow = np.zeros((h * SS, w * SS, 3), np.float32)
        self.paint = np.zeros((h * SS, w * SS, 4), np.float32)

    def window(self, x0, y0, x1, y1):
        """Index slices of the screen box (tiles)."""
        k = self.ppt * SS
        cx = (self.x[0] - 0.5 / k)
        cy = (self.y[0] - 0.5 / k)
        i0 = max(0, int((x0 - cx) * k))
        i1 = min(len(self.x), int((x1 - cx) * k) + 1)
        j0 = max(0, int((y0 - cy) * k))
        j1 = min(len(self.y), int((y1 - cy) * k) + 1)
        return slice(j0, j1), slice(i0, i1)

    def emit(self, intensity, color, where=(slice(None), slice(None))):
        self.glow[where] += intensity[..., None] * color

    def coat(self, alpha, color, where=(slice(None), slice(None))):
        """Paint `color` with `alpha` over what is there."""
        a = np.clip(alpha, 0, 1)[..., None]
        p = self.paint[where]
        p[...] = p * (1 - a) + np.concatenate([color * a, a], axis=-1)

    def segment(self, p0, p1, width, color, light=1.0, halo=0.0, halo_w=0.0, paint=0.0, scorch=0.0,
                scorch_w=0.0):
        """A line of light from p0 to p1 (screen tiles); `paint`: its alpha in
        the colour pass, `scorch`: a dark burnt halo round it there."""
        reach = max(width, halo_w, scorch_w) * 1.6
        where = self.window(min(p0[0], p1[0]) - reach, min(p0[1], p1[1]) - reach,
                            max(p0[0], p1[0]) + reach, max(p0[1], p1[1]) + reach)
        X, Y = self.X[where], self.Y[where]
        if X.size == 0:
            return
        ax, ay = p1[0] - p0[0], p1[1] - p0[1]
        ll = ax * ax + ay * ay
        t = np.clip(((X - p0[0]) * ax + (Y - p0[1]) * ay) / ll, 0, 1) if ll > 1e-12 else 0.0
        d = np.hypot(X - p0[0] - t * ax, Y - p0[1] - t * ay)
        self.emit(light * gauss(d, width) + halo * gauss(d, halo_w) if halo else light * gauss(d, width),
                  color, where)
        if scorch:
            self.coat(scorch * gauss(d, scorch_w), SCORCH, where)
        if paint:
            self.coat(paint * gauss(d, width), LEAF, where)

    def frames(self):
        """(glow RGBA, colour RGBA) uint8 frames at the final size."""
        w, h = self.size
        g = self.glow.reshape(h, SS, w, SS, 3).mean(axis=(1, 3))
        g = (1 - np.exp(-g)) * GLOW_GAIN  # soft highlights turn white
        # the game draws glow premultiplied by its alpha (art.glow_frame: alpha = max
        # channel): store sqrt so that colour * alpha is the light wanted
        top = g.max(axis=2, keepdims=True)
        g = np.where(top > 1e-4, g / np.sqrt(np.maximum(top, 1e-4)), 0)
        glow = np.dstack([g, g.max(axis=2)])
        p = self.paint.reshape(h, SS, w, SS, 4).mean(axis=(1, 3))
        a = p[..., 3:4]
        colour = np.dstack([np.where(a > 1e-4, p[..., :3] / np.maximum(a, 1e-4), 0), a])
        return (np.clip(glow * 255 + 0.5, 0, 255).astype(np.uint8),
                np.clip(colour * 255 + 0.5, 0, 255).astype(np.uint8))


def write_png(path, rgba):
    h, w, _ = rgba.shape
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def project(p):
    """Model point (X, Y, Z tiles, +Y north) -> screen (x, y)."""
    return p[0], -(p[1] + p[2])


def ground_polar(c):
    return np.hypot(c.X, c.Y), np.arctan2(-c.Y, c.X)


def body_hole(c):
    """1 away from the character, less over it (front parts stay off the body)."""
    return 1 - 0.6 * np.exp(-(c.X / 0.42) ** 2 - ((c.Y + 0.85) / 0.95) ** 2)


# ---------------------------------------------------------------- aegis

A_R, A_H = 1.25, 1.35  # dome radius and height (tiles)
A_FRAMES = 32


def hexes(u, v, size):
    """Pointy-top hex grid of circumradius `size`: (distance to the cell edge, cell hash)."""
    q = (math.sqrt(3) / 3 * u - v / 3) / size
    r = (2 / 3 * v) / size
    x, z = q, r
    y = -x - z
    rx, ry, rz = np.round(x), np.round(y), np.round(z)
    dx, dy, dz = np.abs(rx - x), np.abs(ry - y), np.abs(rz - z)
    fix_x = (dx > dy) & (dx > dz)
    fix_z = ~fix_x & (dz >= dy)
    rx = np.where(fix_x, -ry - rz, rx)
    rz = np.where(fix_z, -rx - ry, rz)
    cu = size * math.sqrt(3) * (rx + rz / 2)
    cv = size * 1.5 * rz
    lu, lv = u - cu, v - cv
    m = np.maximum(np.abs(lu), np.maximum(np.abs(0.5 * lu + 0.866 * lv), np.abs(-0.5 * lu + 0.866 * lv)))
    edge = size * math.sqrt(3) / 2 - m
    cell = np.sin(rx * 12.9898 + rz * 78.233) * 43758.5453
    return edge, cell - np.floor(cell)


def dome_light(X, Y, Z, t):
    """Light of the dome surface at model points, phase t of the loop."""
    a, c = A_R, A_H
    n = np.stack([X / a ** 2, Y / a ** 2, Z / c ** 2])
    n /= np.linalg.norm(n, axis=0)
    ndv = np.abs(-n[1] + n[2]) / math.sqrt(2)
    rim = (1 - ndv) ** 2.5
    ux, uy, uz = X / a, Y / a, np.clip(Z / c, 0, 1)
    su, sv = ux / (1 + uz), uy / (1 + uz)  # stereographic: hexes keep their shape
    edge, cell = hexes(su, sv, 0.13)
    lines = gauss(np.maximum(edge, 0), 0.016)
    inner = np.exp(-np.maximum(edge, 0) / 0.03)
    az = np.arctan2(Y, X)
    elev = np.arcsin(uz)
    band = (0.5 + 0.5 * np.cos(az - 2 * math.pi * t + 1.6 * elev)) ** 6
    phase = (cell * 7.31) % 1
    lit = (cell < 0.22) * np.maximum(0, np.cos(2 * math.pi * (t - phase))) ** 10
    base = smooth(0.0, 0.18, Z)  # the ring carries the base
    return (lines * (0.12 + 0.95 * band + 0.7 * lit) + inner * (0.02 + 0.3 * band + 0.6 * lit) + rim * 0.15) * base


def aegis(k):
    t = k / A_FRAMES
    a, c = A_R, A_H
    over = Canvas((0, -0.28125), (184, 216))
    under = Canvas((0, -0.28125), (184, 216))
    for canvas, front in ((over, True), (under, False)):
        x, sy = canvas.X, canvas.Y
        qa = 1 / a ** 2 + 1 / c ** 2
        qb = 2 * sy / a ** 2
        qc = (sy ** 2 + x ** 2) / a ** 2 - 1
        disc = qb ** 2 - 4 * qa * qc
        ok = disc > 0
        root = np.sqrt(np.where(ok, disc, 0))
        Z = (-qb + root) / (2 * qa) if front else (-qb - root) / (2 * qa)
        ok &= Z >= 0
        Z = np.where(ok, Z, 0)
        Y = -sy - Z
        light = np.where(ok, dome_light(x, Y, Z, t), 0)
        if front:
            canvas.emit(0.24 * light * body_hole(canvas) * (0.5 + 0.5 * smooth(0.2, 0.9, Z)), GOLD)
        else:
            canvas.emit(0.36 * light, GOLD)
    # the ring on the ground at the base, ticks turning one tick per loop
    r, ang = ground_polar(under)
    band = (0.5 + 0.5 * np.cos(ang - 2 * math.pi * t)) ** 4
    ring = gauss(r - a, 0.026) * (0.6 + 0.4 * band) + 0.12 * gauss(r - a, 0.16)
    ring += 0.4 * gauss(r - (a - 0.1), 0.014)
    tick = (ang - 2 * math.pi * t / 24) * 24 / (2 * math.pi)
    tick = np.abs(tick - np.round(tick)) * 2 * math.pi / 24 * r  # tangential distance (tiles)
    ticks = gauss(tick, 0.018) * smooth(a - 0.24, a - 0.2, r) * (1 - smooth(a - 0.14, a - 0.1, r))
    ring += 0.45 * ticks
    pool = 0.04 * smooth(a, a - 0.5, r)  # light pooling inside the ring
    under.emit(ring + pool, GOLD)
    under.coat(0.22 * gauss(r - a, 0.12), SCORCH)
    under.coat(0.65 * gauss(r - a, 0.03) + 0.45 * gauss(r - (a - 0.1), 0.014) + 0.45 * ticks, LEAF)
    return {"aegis": over, "aegis-under": under}


# ---------------------------------------------------------------- consecrate

C_FRAMES = 24
C_SPEED = 0.4  # 1 s
C_R = 1.6  # outer ring
RUNES = 16
STROKES = [((0, 1), (0.8, 0.45)), ((0, 1), (-0.8, 0.45)), ((0, -1), (0.8, -0.45)), ((0, -1), (-0.8, -0.45)),
           ((-0.75, 0), (0.75, 0)), ((0, 0.3), (0.8, -0.4)), ((0, 0.3), (-0.8, -0.4)), ((-0.75, 1), (0.75, 1)),
           ((0.75, 1), (0.75, 0.2)), ((-0.75, -1), (-0.75, -0.2)), ((-0.7, -0.6), (0.7, 0.6)),
           ((0, -0.2), (0.7, -1))]


def runes(seed=7):
    rnd = np.random.default_rng(seed)
    out = []
    for i in range(RUNES):
        picks = rnd.choice(len(STROKES), size=int(rnd.integers(2, 4)), replace=False)
        out.append([((0, -1), (0, 1))] + [STROKES[j] for j in picks])
    return out


RUNE_SHAPES = runes()


def motes(seed, count, birth, life, radius, speed):
    rnd = np.random.default_rng(seed)
    return [{"a": rnd.uniform(0, 2 * math.pi), "r": rnd.uniform(*radius), "t0": rnd.uniform(*birth),
             "life": rnd.uniform(*life), "v": rnd.uniform(*speed), "drift": rnd.uniform(-0.15, 0.15)}
            for _ in range(count)]


C_MOTES = motes(11, 46, (0.07, 0.55), (0.3, 0.5), (0.35, 1.55), (1.4, 2.6))


def curtain(canvas, radius, height, light, tau, front):
    """A thin wall of light rising from the ground circle `radius`."""
    x, sy = canvas.X, canvas.Y
    side = radius ** 2 - x ** 2
    ok = side > 0
    w = np.sqrt(np.where(ok, side, 0))
    Y = -w if front else w
    Z = -sy - Y
    ok &= (Z >= 0) & (Z <= height)
    v = np.clip(Z / height, 0, 1)
    grazing = np.minimum(2.6, radius / np.maximum(w, 1e-3))
    ang = np.arctan2(Y, x)
    rays = 0.55 + 0.45 * np.cos(ang * 21 + 1.3 * np.sin(ang * 5)) ** 2
    rising = 0.7 + 0.3 * np.cos(2 * math.pi * (Z * 1.6 - tau * 2.5))
    canvas.emit(np.where(ok, light * (1 - v) ** 1.6 * grazing * rays * rising, 0), GOLD)


def consecrate(k):
    tau = k / (60 * C_SPEED)
    stamp = 0.1
    scale = 1 + 0.14 * max(0.0, 1 - tau / stamp) ** 2
    appear = min(1.0, 0.3 + 0.7 * tau / stamp)
    fade = 1 - float(smooth(0.35, 0.96, tau))
    flash = math.exp(-((tau - stamp) / 0.06) ** 2)
    glyph = appear * fade
    bright = 0.7 * glyph * (1 + 0.6 * flash)
    rot_out, rot_in = -0.14 * tau, 0.22 * tau

    under = Canvas((0, -0.578125), (248, 332))
    over = Canvas((0, 0.03125), (248, 220))
    r, ang = ground_polar(under)
    rs = r / scale
    # rings (rotation-free)
    rings = (gauss(rs - C_R, 0.03) + 0.6 * gauss(rs - 1.5, 0.014) + 0.8 * gauss(rs - 1.27, 0.02)
             + 0.7 * gauss(rs - 0.68, 0.018) + 0.5 * gauss(rs - 0.34, 0.014))
    under.emit(bright * (0.8 * rings + 0.12 * gauss(rs - C_R, 0.2)), GOLD)
    under.coat(glyph * 0.25 * gauss(rs - C_R, 0.14), SCORCH)
    under.coat(glyph * 0.6 * rings, LEAF)
    # flash of the stamp and its dust edge running out
    under.emit(0.16 * flash * np.exp(-(r / 0.9) ** 2), WHITE)
    if stamp <= tau <= 0.42:
        u = (tau - stamp) / 0.32
        under.emit(0.55 * (1 - u) ** 1.5 * gauss(r - (C_R + 0.22 * u ** 0.6), 0.04 + 0.04 * u), GOLD)

    def g(p):  # ground point (scaled) -> screen
        return p[0] * scale, -p[1] * scale

    segments = []  # (p0, p1, width, light)
    spacing = 2 * math.pi / RUNES
    for i, shape in enumerate(RUNE_SHAPES):
        th = i * spacing + rot_out
        lit = 1 + 0.9 * math.exp(-((tau - (0.1 + 0.28 * i / RUNES)) / 0.06) ** 2)
        for (u0, v0), (u1, v1) in shape:
            pts = []
            for u, v in ((u0, v0), (u1, v1)):
                rr = 1.385 + v * 0.065
                aa = th + u * 0.05 / rr
                pts.append(g((rr * math.cos(aa), rr * math.sin(aa))))
            segments.append((pts[0], pts[1], 0.02, 0.9 * lit))
        dot = th + spacing / 2  # a dot between runes
        p = g((1.385 * math.cos(dot), 1.385 * math.sin(dot)))
        segments.append((p, p, 0.03, 0.7))
    for tri in range(2):  # the hexagram
        pts = [g((1.255 * math.cos(rot_in + tri * math.pi / 3 + j * 2 * math.pi / 3),
                  1.255 * math.sin(rot_in + tri * math.pi / 3 + j * 2 * math.pi / 3))) for j in range(4)]
        for j in range(3):
            segments.append((pts[j], pts[j + 1], 0.018, 0.75))
    for j in range(12):  # cog teeth on the inner ring
        aa = rot_in * -1.5 + j * 2 * math.pi / 12
        p0 = g((0.7 * math.cos(aa), 0.7 * math.sin(aa)))
        p1 = g((0.8 * math.cos(aa), 0.8 * math.sin(aa)))
        segments.append((p0, p1, 0.05, 0.4))
    for p0, p1, width, light in segments:
        under.segment(p0, p1, width * scale, GOLD, 0.8 * bright * light, halo=0.1 * bright, halo_w=0.12,
                      paint=0.6 * glyph, scorch=0.18 * glyph, scorch_w=0.1)

    # light rising: a curtain from the outer ring and motes
    height = 0.4 + 1.1 * float(smooth(0.08, 0.6, tau))
    wall = 0.2 * float(smooth(0.05, 0.13, tau)) * (1 - float(smooth(0.3, 0.95, tau)))
    curtain(under, 1.52, height, 1.3 * wall, tau, False)
    curtain(over, 1.52, height, wall, tau, True)
    for m in C_MOTES:
        age = (tau - m["t0"]) / m["life"]
        if not 0 <= age <= 1:
            continue
        dt = tau - m["t0"]
        rr = m["r"] + m["drift"] * dt
        X, Y = rr * math.cos(m["a"]), rr * math.sin(m["a"])
        z1 = 0.05 + m["v"] * dt
        z0 = max(0.0, z1 - m["v"] * 0.05)
        light = 0.9 * math.sin(math.pi * age) * fade ** 0.3
        target = over if Y < 0 else under
        target.segment(project((X, Y, z0)), project((X, Y, z1)), 0.024, WHITE, light, halo=0.25 * light,
                       halo_w=0.09)
    return {"consecrate": over, "consecrate-under": under}


# ---------------------------------------------------------------- forge

F_FRAMES = 20
F_SPEED = 0.5  # 0.67 s
F_HIT = 2  # the frame of the blow
BEAM_TOP = 4.6


def cracks(seed=5):
    rnd = np.random.default_rng(seed)
    out = []
    for i in range(9):
        a = 2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / 9
        end = rnd.uniform(0.5, 1.0)
        pts = []
        for j in range(4):
            r = 0.16 + (end - 0.16) * j / 3
            aa = a + (rnd.uniform(-0.12, 0.12) if 0 < j else 0)
            pts.append((r * math.cos(aa), r * math.sin(aa)))
        out.append(pts)
    return out


CRACKS = cracks()


def sparks(seed=3, count=46):
    rnd = np.random.default_rng(seed)
    out = []
    for _ in range(count):
        a = rnd.uniform(0, 2 * math.pi)
        vh = rnd.uniform(2.0, 6.0)
        out.append({"v": (vh * math.cos(a), vh * math.sin(a), rnd.uniform(1.0, 4.4)),
                    "t0": rnd.uniform(0, 0.05), "life": rnd.uniform(0.2, 0.48)})
    return out


SPARKS = sparks()


def forge(k):
    tau = (k - F_HIT) / (60 * F_SPEED)  # seconds since the blow
    over = Canvas((0, -1.203125), (296, 452))
    under = Canvas((0, -0.453125), (296, 352))

    # the pillar of light, falling then fading
    tip = {0: 2.4, 1: 0.8}.get(k, 0.0)
    power = [0.55, 0.8, 1.0, 0.85, 0.6, 0.4, 0.26, 0.16, 0.09, 0.05, 0.02][k] if k <= 10 else 0.0
    if power:
        core_w = 0.07 * (1.5 if k == F_HIT else max(0.35, 1 - 0.1 * max(0, k - F_HIT)))
        x, y = over.X, over.Y
        along = smooth(-BEAM_TOP, -BEAM_TOP + 1.3, y) * smooth(-tip + 0.05, -tip - 0.15, y)
        beam = (0.9 * gauss(x, core_w) + 0.3 * gauss(x, 0.34)) * along
        over.emit(power * beam * (0.6 + 0.4 * body_hole(over)), mix(GOLD, WHITE, 0.6))
        if k < F_HIT:  # the head of the blow
            over.emit(1.1 * np.exp(-((x / 0.16) ** 2 + ((y + tip) / 0.22) ** 2)), WHITE)
    flash = {F_HIT: 1.0, F_HIT + 1: 0.5, F_HIT + 2: 0.2, F_HIT + 3: 0.07}.get(k, 0.0)
    if flash:
        over.emit(0.2 * flash * np.exp(-(over.X / 0.45) ** 2 - ((over.Y + 0.4) / 0.55) ** 2), WHITE)
    if tau < 0:
        return {"forge": over, "forge-under": under}

    # on the ground: flash, shock rings, cracks cooling, a scorch
    r, _ = ground_polar(under)
    under.emit(0.4 * flash * np.exp(-(r / 0.7) ** 2), WHITE)
    for lag, power in ((0.0, 1.0), (0.06, 0.4)):
        u = tau - lag
        if 0 <= u < 0.55:
            radius = 0.2 + 2.0 * (1 - math.exp(-u / 0.13))
            life = (1 - u / 0.55) ** 1.5
            w = 0.04 + 0.08 * u / 0.55
            under.emit(power * life * (gauss(r - radius, w) + 0.2 * gauss(r - radius, 3 * w)), heat(u / 0.6))
            under.coat(power * 0.45 * life * gauss(r - radius, w), LEAF)
            under.coat(power * 0.2 * life * gauss(r - radius + w, 3 * w), SCORCH)
    reach = 0.2 + 2.0 * (1 - math.exp(-tau / 0.13))
    cool = tau / 0.55
    if cool < 1:
        under.coat((0.3 * (1 - cool)) * np.exp(-(r / 0.55) ** 2), SCORCH)
        for pts in CRACKS:
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                if math.hypot(ax, ay) > reach:
                    break
                light = 0.7 * (1 - cool) ** 1.3
                under.segment((ax, -ay), (bx, -by), 0.026, heat(cool), light, halo=0.2 * light, halo_w=0.1,
                              scorch=0.4 * (1 - cool), scorch_w=0.06)
    # sparks: short streaks, in front of the body over it, behind under it
    for s in SPARKS:
        dt = tau - s["t0"]
        age = dt / s["life"]
        if not 0 <= age <= 1:
            continue

        def at(t):
            vx, vy, vz = s["v"]
            return (vx * t, vy * t, max(0.0, 0.15 + vz * t - 6.0 * t * t))
        p1 = at(dt)
        if math.hypot(p1[0], p1[1]) > 2.1:  # out of the frame: burnt out
            continue
        p0 = at(max(0.0, dt - 0.035))
        light = 1.3 * (1 - age) ** 0.7
        target = over if p1[1] < 0 else under
        target.segment(project(p0), project(p1), 0.018, heat(age * 0.8), light, halo=0.2 * light, halo_w=0.06)
    return {"forge": over, "forge-under": under}


# ---------------------------------------------------------------- frames

EFFECTS = {
    # name: (draw(k), frames, animation_speed, loop)
    "aegis": (aegis, A_FRAMES, 0.2, True),
    "consecrate": (consecrate, C_FRAMES, C_SPEED, False),
    "forge": (forge, F_FRAMES, F_SPEED, False),
}
PASSES = {"color": ["color", "glow"], "glow": ["glow"]}


def make_frames(out, effects=None):
    """Writes the frames of `effects` into `out`; returns frames.json's "parts"."""
    os.makedirs(out, exist_ok=True)
    parts = {}
    for name, (draw, count, speed, loop) in EFFECTS.items():
        if effects and name not in effects:
            continue
        for k in range(count):
            for part, canvas in draw(k).items():
                glow, colour = canvas.frames()
                write_png(os.path.join(out, f"{part}-{k}-glow.png"), glow)
                over = not part.endswith("-under")
                if not over:
                    write_png(os.path.join(out, f"{part}-{k}-color.png"), colour)
                entry = parts.setdefault(part, {"files": [], "frame": list(canvas.size), "shift": list(canvas.shift),
                                                "line_length": 8, "passes": ["glow"] if over else ["color", "glow"],
                                                "animation_speed": speed, "loop": loop})
                entry["files"].append(f"{part}-{k}")
    return parts


def build(m):
    """Only for the (unused) icon: a gold ring."""
    from families import kit
    m.torus(0.9, 0.06, (0, 0, 0.06), kit.emitter("abil_eng_gold", tuple(GOLD), 3.0))
    m.torus(0.6, 0.03, (0, 0, 0.06), kit.emitter("abil_eng_gold", tuple(GOLD), 3.0))


def render(stage, m):
    return {"parts": make_frames(stage.out)}


FAMILY = {"key": KEY, "build": build, "render": render, "tiers": [1], "icon_view": (0, 60)}


# ---------------------------------------------------------------- previews (Pillow)

def previews(effects):
    from PIL import Image, ImageDraw, ImageFilter
    import lupa

    folder = os.path.join(BUILD, "1")
    with open(os.path.join(folder, "frames.json"), encoding="utf-8") as f:
        parts = json.load(f)["parts"]
    char_dir = os.path.join(REPO, "graphics", "entity", "families", "armor-engineer")
    lua = lupa.LuaRuntime().execute(open(os.path.join(REPO, "prototypes", "looks", "sheets", "armor_engineer.lua"),
                                         encoding="utf-8").read())
    STAGE, DIRECTION = 3, 4  # stage 3, facing south
    char = {}
    for layer, suffix in (("shade", "-idle-shade-shadow"), ("idle", "-idle"), ("mask", "-idle-mask"),
                          ("light", "-idle-light-glow")):
        name = "idle" if layer == "idle" else "idle-" + layer
        p = lua[STAGE]["parts"][name]
        char[layer] = {"sheet": Image.open(os.path.join(char_dir, f"armor-engineer-{STAGE}{suffix}.png")).convert("RGBA"),
                       "w": p["width"], "h": p["height"], "line": p["line_length"], "scale": p["scale"],
                       "shift": (p["shift"][1], p["shift"][2])}
    PLAYER = np.array((0.869, 0.5, 0.13))

    def glow_of(img):  # art.glow_frame, premultiplied like the game
        rgb = np.asarray(img.convert("RGB")).astype(np.float32)
        blurred = np.asarray(img.convert("RGB").filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
        rgb = np.clip(rgb + 0.6 * blurred, 0, 255)
        rgb[rgb.max(axis=2) < 3] = 0
        return rgb / 255 * (rgb.max(axis=2, keepdims=True) / 255)

    class Scene:
        def __init__(self, w, h, origin, ground, night):
            self.a = np.zeros((h, w, 3), np.float32)
            self.a[...] = np.array(ground) / 255
            self.origin, self.night = origin, night
            self.light = np.zeros_like(self.a)

        def put(self, img, shift, scale, mode):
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
            if mode in ("glow", "sheet-glow"):
                if mode == "glow":  # a raw frame, through art.glow_frame
                    g = glow_of(img)
                else:  # a finished sheet: premultiplied by its alpha
                    g = np.asarray(img).astype(np.float32) / 255
                    g = g[..., :3] * g[..., 3:4]
                self.light[y0:y1, x0:x1] += g[y0 - y:y1 - y, x0 - x:x1 - x]
                return
            px = np.asarray(img.convert("RGBA")).astype(np.float32)[y0 - y:y1 - y, x0 - x:x1 - x] / 255
            alpha = px[..., 3:4]
            if mode == "shadow":
                region[...] = region * (1 - 0.55 * alpha)
            elif mode == "mask":
                region[...] = region * (1 - alpha) + px[..., :3] * PLAYER * alpha
            else:
                region[...] = region * (1 - alpha) + px[..., :3] * alpha

        def flush(self):  # glows are added on top of what is drawn before them
            self.a += self.light
            self.light[...] = 0

        def image(self):
            a = self.a
            return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

    def character(scene, f):
        for layer, mode in (("shade", "shadow"), ("idle", "normal"), ("mask", "mask"), ("light", "sheet-glow")):
            c = char[layer]
            i = DIRECTION * 22 + f % 22
            cell = c["sheet"].crop(((i % c["line"]) * c["w"], (i // c["line"]) * c["h"],
                                    (i % c["line"] + 1) * c["w"], (i // c["line"] + 1) * c["h"]))
            scene.put(cell, c["shift"], c["scale"], mode)
        scene.flush()

    def effect(scene, part, k, passes):
        if part not in parts or k is None:
            return
        p = parts[part]
        for render_pass in passes:
            if render_pass not in p["passes"]:
                continue
            img = Image.open(os.path.join(folder, f"{part}-{k}-{render_pass}.png")).convert("RGBA")
            scene.put(img, p["shift"], 0.5, "glow" if render_pass == "glow" else "normal")
        scene.flush()

    SIZES = {"aegis": (260, 300, (130, 200)), "consecrate": (300, 380, (150, 250)),
             "forge": (320, 500, (160, 350))}  # panel width, height, feet
    GROUNDS = [("dirt", (72, 64, 52), False), ("sand", (176, 154, 110), False), ("night", (72, 64, 52), True)]

    def panel(name, k, char_frame, ground, night):
        W, H, origin = SIZES[name]
        scene = Scene(W, H, origin, ground, night)
        if night:
            # at night only light shows: draw the colour layers, darken, then add the glows
            dark = Scene(W, H, scene.origin, ground, False)
            effect(dark, name + "-under", k, ["color"])
            for layer, mode in (("shade", "shadow"), ("idle", "normal"), ("mask", "mask")):
                c = char[layer]
                i = DIRECTION * 22 + char_frame % 22
                cell = c["sheet"].crop(((i % c["line"]) * c["w"], (i // c["line"]) * c["h"],
                                        (i % c["line"] + 1) * c["w"], (i // c["line"] + 1) * c["h"]))
                dark.put(cell, c["shift"], c["scale"], mode)
            scene.a = dark.a * np.array((0.13, 0.14, 0.2), np.float32)
            effect(scene, name + "-under", k, ["glow"])
            c = char["light"]
            i = DIRECTION * 22 + char_frame % 22
            cell = c["sheet"].crop(((i % c["line"]) * c["w"], (i // c["line"]) * c["h"],
                                    (i % c["line"] + 1) * c["w"], (i // c["line"] + 1) * c["h"]))
            scene.put(cell, c["shift"], c["scale"], "sheet-glow")
            scene.flush()
            effect(scene, name, k, ["glow"])
        else:
            effect(scene, name + "-under", k, ["color", "glow"])
            character(scene, char_frame)
            effect(scene, name, k, ["color", "glow"])
        return scene.image()

    written = []
    for name in effects:
        _, count, speed, loop = EFFECTS[name]
        W, H, _ = SIZES[name]
        ticks_per_frame = 1 / speed
        if loop:
            ks = list(range(count)) * 2
        else:
            ks = [None] * 8 + list(range(count)) + [None] * 10
        frames = []
        for n, k in enumerate(ks):
            char_frame = int(n * ticks_per_frame * 0.15)
            row = Image.new("RGB", (W * len(GROUNDS), H))
            for g, (label, ground, night) in enumerate(GROUNDS):
                row.paste(panel(name, k, char_frame, ground, night), (g * W, 0))
            d = ImageDraw.Draw(row)
            for g, (label, _, _) in enumerate(GROUNDS):
                d.text((g * W + 6, 6), f"{name} - {label}", fill=(235, 225, 200))
            frames.append(row)
        path = os.path.join(BUILD, f"{name}.gif")
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=int(round(1000 * ticks_per_frame / 60)),
                       loop=0, disposal=1)
        written.append(path)
        # still sheet: every frame on dirt (64 px per tile), then a few at game zoom (32 px per tile)
        cols = 8
        rows = (count + cols - 1) // cols
        cw, ch = W, H
        sheet = Image.new("RGB", (max(cols * cw, 9 * (W // 2)), rows * ch + H // 2), (40, 36, 30))
        for k in range(count):
            sheet.paste(panel(name, k, 0, GROUNDS[0][1], False), ((k % cols) * cw, (k // cols) * ch))
            ImageDraw.Draw(sheet).text(((k % cols) * cw + 4, (k // cols) * ch + 4), str(k), fill=(235, 225, 200))
        picks = [0, count // 4, count // 2] if loop else [F_HIT + 1 if name == "forge" else 3, count // 3,
                                                           2 * count // 3]
        x = 0
        for g, (label, ground, night) in enumerate(GROUNDS):
            for k in picks:
                img = panel(name, k, 0, ground, night).resize((W // 2, H // 2), Image.LANCZOS)
                sheet.paste(img, (x, rows * ch))
                x += W // 2
        ImageDraw.Draw(sheet).text((4, rows * ch + 4), "game zoom (32 px per tile)", fill=(235, 225, 200))
        path = os.path.join(BUILD, f"{name}-frames.png")
        sheet.save(path)
        written.append(path)
    return written


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    effects = args or list(EFFECTS)
    out = os.path.join(BUILD, "1")
    meta_path = os.path.join(out, "frames.json")
    parts = {}
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            parts = json.load(f).get("parts", {})
    parts.update(make_frames(out, effects))
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({"parts": parts}, f, indent=1)
    if "--frames" not in sys.argv:
        for path in previews(effects):
            print(path)


if __name__ == "__main__":
    main()
