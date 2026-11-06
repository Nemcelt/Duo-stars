"""Pilot ability effects (a single tier): light drawn on the player by
scripts/duo/abilities.lua (prototypes/abilities.lua makes the animations).
Midnight blue, a touch of fin red, electric blue energy and runes, like the
pilot's armour (armor_pilot.py).

Parts (FAMILY["render"]; "<effect>-under" on the ground, "<effect>" over the
player, both of an effect with the same frames and speed):
  boost, boost-under            one-shot 24 frames, 0.8 s: a flash of the jets
                                under the feet, a shock ring and blue streaks
                                on the ground, speed lines rising past the body
  scan-under                    one-shot 40 frames, 0.9 s: a ticked ring
                                widens evenly on the ground to 4.5 tiles and
                                fades (kept quiet: small steps per frame)
  atelier, atelier-under        loop 48 frames, 1.6 s (Atelier express, fast
                                hand crafting): a gear of light turning slowly
                                round the chest, sparks rising from the hands,
                                a faint ticked ring on the ground
  overcharge, overcharge-under  loop 24 frames, 1 s: arcs crackle over the
                                body inside two orbiting rings and a faint aura;
                                a flickering ring on the ground

The effects are 2D light, so they are drawn with numpy (supersampled
strokes, rings and glyphs) in the screen projection of kit.Stage: a ground
point (x, y) is at screen (x, -y) tiles and height z lifts it by z, the
character's feet at the origin. Blender only renders the icon.

Preview (outside Blender, after make.py): python tools/models/families/ability_pilot.py
writes build/families/ability-pilot/<effect>.gif (over the stage 3 pilot,
day and night) and stills.png.
"""

import math
import os
import struct
import zlib

import numpy as np

KEY = "ability-pilot"
SS = 3  # supersampling

BLUE = (0.22, 0.52, 1.0)
CORE = (0.72, 0.90, 1.0)
DEEP = (0.10, 0.25, 0.85)
RED = (1.0, 0.24, 0.14)


# ---------------------------------------------------------------- drawing

class Canvas:
    """Additive light on screen tiles [x0, x1] x [y0, y1], `ppt` px per tile."""

    def __init__(self, box, ppt):
        x0, y0, x1, y1 = box
        self.x0, self.y0, self.k = x0, y0, ppt * SS
        self.w, self.h = round((x1 - x0) * ppt) * SS, round((y1 - y0) * ppt) * SS
        self.e = np.zeros((self.h, self.w, 3), np.float32)
        self.X = x0 + (np.arange(self.w, dtype=np.float32) + 0.5) / self.k
        self.Y = y0 + (np.arange(self.h, dtype=np.float32) + 0.5) / self.k

    def crop(self, xa, ya, xb, yb):
        i0 = max(0, int((xa - self.x0) * self.k)); i1 = min(self.w, int((xb - self.x0) * self.k) + 1)
        j0 = max(0, int((ya - self.y0) * self.k)); j1 = min(self.h, int((yb - self.y0) * self.k) + 1)
        if i0 >= i1 or j0 >= j1:
            return None
        return slice(j0, j1), slice(i0, i1), self.X[None, i0:i1], self.Y[j0:j1, None]

    def add(self, rows, cols, value, color):
        self.e[rows, cols] += value[..., None] * np.asarray(color, np.float32)

    def seg(self, a, b, width, color, power=1.0):
        """A stroke from a to b (screen tiles), gaussian of `width` tiles."""
        r = 3 * width
        c = self.crop(min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r)
        if c is None or power <= 0:
            return
        rows, cols, X, Y = c
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        d2 = (X - a[0] - t * dx) ** 2 + (Y - a[1] - t * dy) ** 2
        self.add(rows, cols, power * np.exp(-d2 / (width * width)), color)

    def line(self, points, width, color, power=1.0):
        for a, b in zip(points, points[1:]):
            self.seg(a, b, width, color, power)

    def dot(self, p, width, color, power=1.0):
        self.seg(p, p, width, color, power)

    def ring(self, c, r, width, color, power=1.0, mod=None, inner=None, clip=None):
        """A circle of radius r round c; mod(angle) scales it along the way,
        inner=(power, depth) adds a soft wake inside it, nothing past `clip`."""
        reach = r + 3 * width
        k = self.crop(c[0] - reach, c[1] - reach, c[0] + reach, c[1] + reach)
        if k is None:
            return
        rows, cols, X, Y = k
        d = np.hypot(X - c[0], Y - c[1])
        v = np.exp(-((d - r) / width) ** 2) * power
        if inner:
            v = v + np.where(d < r, inner[0] * np.exp(-(r - d) / inner[1]), 0)
        if mod is not None:
            v = v * mod(np.arctan2(Y - c[1], X - c[0]))
        if clip is not None:
            v = v * np.clip((clip - d) / 0.15, 0, 1)
        self.add(rows, cols, v.astype(np.float32), color)

    def blob(self, c, sx, sy, color, power=1.0):
        k = self.crop(c[0] - 3 * sx, c[1] - 3 * sy, c[0] + 3 * sx, c[1] + 3 * sy)
        if k is None:
            return
        rows, cols, X, Y = k
        self.add(rows, cols, power * np.exp(-((X - c[0]) / sx) ** 2 - ((Y - c[1]) / sy) ** 2), color)

    def light(self):
        """Supersampled light -> tone-mapped rgb (0-1) at the frame size."""
        e = self.e.reshape(self.h // SS, SS, self.w // SS, SS, 3).mean(axis=(1, 3))
        return 1 - np.exp(-e)


def passes(tone, color_gain, color_max, glow_gain=0.75):
    """Colour pass (straight alpha: the light's hue, alpha from its strength,
    read by day on any ground) and glow pass (light on black, additive)."""
    level = tone.max(axis=2)[..., None]
    white = np.clip((level - 0.75) / 0.25, 0, 1) * 0.5  # only the hottest cores pale
    hue = np.asarray(DEEP) * (1 - level) + np.asarray(BLUE) * level
    hue = hue * (1 - white) + np.asarray(CORE) * white
    warm = tone[..., 0] > tone[..., 2]  # red embers keep their colour
    hue[warm] = tone[warm] / np.maximum(level[warm], 1e-4)
    alpha = np.clip(level * color_gain, 0, color_max)
    color = np.dstack([np.clip(hue, 0, 1), alpha])
    # the game adds rgb x alpha (alpha = max rgb, art.glow_frame): store the
    # light over the square root of its strength so that the sum is the light
    glow = np.clip(tone * glow_gain, 0, 1)
    glow = glow / np.sqrt(np.maximum(glow.max(axis=2, keepdims=True), 1e-4))
    glow = np.dstack([np.clip(glow, 0, 1), glow.max(axis=2)])
    return {"color": color, "glow": glow}


def write_png(path, rgba):
    """RGBA floats 0-1 -> 8-bit PNG (Blender's Python has no PIL)."""
    a = (np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w, _ = a.shape
    raw = b"".join(b"\x00" + a[y].tobytes() for y in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- shapes

def ease_out(t, p=2.0):
    return 1 - (1 - min(max(t, 0), 1)) ** p


def fade(t, start):
    """1 until `start`, then a smooth fall to 0 at t = 1."""
    if t <= start:
        return 1.0
    return 0.5 + 0.5 * math.cos(math.pi * min(1, (t - start) / (1 - start)))


def bolt(rng, a, b, jag, depth=4):
    """A jagged arc from a to b (midpoint displacement)."""
    pts = [np.asarray(a, float), np.asarray(b, float)]
    for level in range(depth):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            d = q - p
            n = np.array([-d[1], d[0]])
            out += [(p + q) / 2 + n * rng.uniform(-jag, jag) / (1 + 0.4 * level), q]
        pts = out
    return [tuple(p) for p in pts]


def glyphs(seed=7, count=9):
    """Rune glyphs: 2-4 strokes on a 3 x 4 grid of a unit cell (u across, v up)."""
    rng = np.random.default_rng(seed)
    grid = [(u, v) for u in (-0.4, 0, 0.4) for v in (-0.5, -0.17, 0.17, 0.5)]
    out = []
    for _ in range(count):
        strokes = [((0, -0.5), (0, 0.5))] if rng.random() < 0.6 else []  # most runes have a stem
        while len(strokes) < rng.integers(2, 5):
            i, j = rng.choice(len(grid), 2, replace=False)
            if grid[i] != grid[j]:
                strokes.append((grid[i], grid[j]))
        out.append(strokes)
    return out


RUNES = glyphs()


def rune(cv, centre, angle, size, width, color, power, index):
    """Rune `index` at `centre`, its stem along the radius at `angle`."""
    ru = (-math.sin(angle), math.cos(angle))  # across: the ring's tangent
    rv = (math.cos(angle), math.sin(angle))   # up: outwards
    for (u0, v0), (u1, v1) in RUNES[index % len(RUNES)]:
        a = (centre[0] + size * (u0 * 0.6 * ru[0] + v0 * rv[0]), centre[1] + size * (u0 * 0.6 * ru[1] + v0 * rv[1]))
        b = (centre[0] + size * (u1 * 0.6 * ru[0] + v1 * rv[0]), centre[1] + size * (u1 * 0.6 * ru[1] + v1 * rv[1]))
        cv.seg(a, b, width, color, power)


# ---------------------------------------------------------------- effects
# Each effect: {part: (box, ppt, frames, draw(cv, f), color_gain, color_max)}.

def boost_under(cv, f, n=24):
    t = f / (n - 1)
    flash = math.exp(-t * 9)
    # the jets under the feet: a white-blue flash and a scorch-hot core
    cv.blob((0, 0), 0.48, 0.38, BLUE, 1.4 * flash)
    cv.blob((0, 0), 0.22, 0.16, CORE, 2.2 * flash)
    for sx in (-0.13, 0.13):
        cv.seg((sx, -0.05), (sx * 1.5, 0.3), 0.07, CORE, 1.8 * math.exp(-t * 14))
    # the shock ring and an echo
    r = 0.25 + 2.15 * ease_out(t, 2.4)
    power = 1.3 * (1 - t) ** 1.4
    cv.ring((0, 0), r, 0.035 + 0.05 * t, CORE, power, inner=(0.15 * power, 0.25))
    cv.ring((0, 0), r * 0.72, 0.05 + 0.06 * t, BLUE, 0.45 * power)
    # streaks blown out along the ground, a few red embers
    rng = np.random.default_rng(3)
    for k in range(16):
        a = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / 16
        reach = r * rng.uniform(0.75, 1.05)
        length = 0.35 + 0.5 * rng.random()
        p0, p1 = max(0.15, reach - length), reach
        p = power * rng.uniform(0.5, 1.0)
        cv.seg((p0 * math.cos(a), p0 * math.sin(a)), (p1 * math.cos(a), p1 * math.sin(a)), 0.03, BLUE, p)
    for k in range(5):
        a = rng.uniform(0, 2 * math.pi)
        d = 0.3 + r * rng.uniform(0.3, 0.8)
        cv.dot((d * math.cos(a), d * math.sin(a)), 0.035, RED, 1.2 * (1 - t) ** 2)


def boost_over(cv, f, n=24):
    t = f / (n - 1)
    rng = np.random.default_rng(11)
    # speed lines rising past the body (thin, mostly at the sides)
    for k in range(12):
        side = 1 if k % 2 else -1
        x = side * rng.uniform(0.18, 0.7)
        start = rng.uniform(0, 0.35)
        u = (t - start) / 0.5
        if not 0 <= u <= 1:
            continue
        head = -0.1 - 2.4 * ease_out(u, 1.6)
        length = 0.5 + 0.5 * rng.random()
        p = (1 - u) ** 1.2 * rng.uniform(0.6, 1.0)
        pts = [(x, min(0.0, head + length * s)) for s in (1.0, 0.6, 0.3, 0.0)]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            cv.seg(a, b, 0.016, CORE if i == 2 else BLUE, p * (0.35 + 0.33 * i))
    # the jets' light on the legs, gone in a flash
    cv.blob((0, -0.25), 0.35, 0.3, BLUE, 0.5 * math.exp(-t * 10))


def scan_under(cv, f, n=40):
    """One ring widening at an even pace (small steps between frames), fixed
    ticks just inside it, fading out; a faint glint at the feet to start."""
    t = f / (n - 1)
    k = min(1.0, (f + 1) / 4) * fade(t, 0.35)
    r = 0.4 + 4.1 * ease_out(t, 1.35)
    cv.ring((0, 0), r, 0.04, CORE, 0.85 * k, inner=(0.08 * k, 0.45))
    for i in range(24):  # the ticks stay put: no turning
        a = 2 * math.pi * (i + 0.5) / 24
        c, sn = math.cos(a), math.sin(a)
        cv.seg(((r - 0.12) * c, (r - 0.12) * sn), ((r - 0.3) * c, (r - 0.3) * sn), 0.022, BLUE, 0.6 * k)
    cv.ring((0, 0), 0.5, 0.03, BLUE, 0.6 * fade(t, 0.0) ** 2)


def overcharge_over(cv, f, n=24):
    phase = 2 * math.pi * f / n
    rng = np.random.default_rng(100 + f)  # arcs: new ones every frame
    flicker = 0.75 + 0.25 * math.sin(3 * phase) * math.sin(5 * phase + 1)
    # the aura: a faint breath of light round the body
    cv.blob((0, -0.9), 0.5, 0.95, BLUE, 0.13 * flicker)
    # two rings orbiting the body, tilted, a highlight running round them
    for ring, (cy, tilt, turn) in enumerate(((-0.65, 0.3, 1), (-1.25, -0.25, -2))):
        pts, powers = [], []
        for i in range(73):
            a = 2 * math.pi * i / 72
            x, y = 0.62 * math.cos(a), 0.17 * math.sin(a)
            pts.append((x * math.cos(tilt) - y * math.sin(tilt), cy + x * math.sin(tilt) + y * math.cos(tilt)))
            front = 0.55 + 0.45 * math.sin(a)  # the near half brighter
            powers.append(front * (0.25 + 0.75 * max(0, math.cos(a - turn * phase)) ** 6))
        for a, b, p in zip(pts, pts[1:], powers):
            cv.seg(a, b, 0.017, CORE if p > 0.6 else BLUE, 0.9 * p * flicker)
    # arcs crawling over the silhouette, some forking out
    for _ in range(int(rng.integers(2, 4))):
        a0 = rng.uniform(0, 2 * math.pi)
        a1 = a0 + rng.choice((-1, 1)) * rng.uniform(0.5, 1.3)
        rx, ry = rng.uniform(0.38, 0.6), rng.uniform(0.8, 1.0)
        p0 = (rx * math.cos(a0), -0.9 + ry * math.sin(a0))
        p1 = (rx * math.cos(a1), -0.9 + ry * math.sin(a1))
        path = bolt(rng, p0, p1, 0.35)
        cv.line(path, 0.05, BLUE, 0.3)
        cv.line(path, 0.012, CORE, 1.0)
        if rng.random() < 0.5:
            m = path[len(path) // 2]
            out = (m[0] * 1.5 + rng.uniform(-0.1, 0.1), -0.9 + (m[1] + 0.9) * 1.25)
            cv.line(bolt(rng, m, out, 0.4, 3), 0.011, CORE, 0.9)
    # sparks
    for _ in range(4):
        a = rng.uniform(0, 2 * math.pi)
        cv.dot((0.65 * math.cos(a), -0.9 + 1.05 * math.sin(a)), 0.02, CORE, rng.uniform(0.5, 1.2))
    if f % 6 == 0:
        a = rng.uniform(0, 2 * math.pi)
        cv.dot((0.55 * math.cos(a), -0.9 + 0.95 * math.sin(a)), 0.03, RED, 1.0)


def overcharge_under(cv, f, n=24):
    phase = 2 * math.pi * f / n
    rng = np.random.default_rng(200 + f)
    flicker = 0.7 + 0.3 * math.sin(2 * phase) * math.cos(3 * phase)
    cv.blob((0, 0), 0.6, 0.5, BLUE, 0.3 * flicker)
    cv.ring((0, 0), 0.7, 0.025, CORE, 0.75 * flicker,
            mod=lambda ang: 0.45 + 0.55 * np.cos(3 * ang - phase) ** 4)
    # crackle on the ground, along the ring
    for _ in range(2):
        a = rng.uniform(0, 2 * math.pi)
        b = a + rng.uniform(0.4, 0.9)
        p0, p1 = (0.7 * math.cos(a), 0.7 * math.sin(a)), (0.7 * math.cos(b), 0.7 * math.sin(b))
        cv.line(bolt(rng, p0, p1, 0.3, 3), 0.018, CORE, 0.9)


def ellipse_point(cx, cy, rx, ry, a):
    return cx + rx * math.cos(a), cy + ry * math.sin(a)


def atelier_over(cv, f, n=48):
    """A gear of light turning slowly round the chest (1/12 turn per loop:
    its 12 teeth make it seamless) and a few sparks drifting up from the hands."""
    rot = 2 * math.pi / 12 * f / n
    cx, cy, rx, ry = 0, -0.95, 0.52, 0.17
    pts = [ellipse_point(cx, cy, rx, ry, 2 * math.pi * i / 64) for i in range(65)]
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        front = 0.45 + 0.55 * max(0, math.sin(2 * math.pi * (i + 0.5) / 64))  # the near half brighter
        cv.seg(p, q, 0.014, BLUE, 0.5 * front)
    for i in range(12):
        a = 2 * math.pi * i / 12 + rot
        front = 0.4 + 0.6 * max(0, math.sin(a))
        cv.seg(ellipse_point(cx, cy, rx, ry, a), ellipse_point(cx, cy, rx * 1.16, ry * 1.16, a), 0.018,
               CORE, 0.8 * front)
    # sparks: each lives a fixed part of the loop, so they repeat seamlessly
    for k in range(7):
        u = (f / n + k / 7) % 1.0
        side = -1 if k % 2 else 1
        x = side * (0.22 + 0.05 * (k % 3)) + 0.06 * math.sin(2 * math.pi * (u + k * 0.3))
        y = -0.8 - 0.55 * u
        life = math.sin(math.pi * u) ** 2
        cv.dot((x, y), 0.02, RED if k == 3 else CORE, 0.9 * life)


def atelier_under(cv, f, n=48):
    """A faint ground ring with ticks turning the other way, breathing a little."""
    rot = -2 * math.pi / 12 * f / n
    breath = 0.85 + 0.15 * math.cos(2 * math.pi * f / n)
    cv.ring((0, 0), 0.72, 0.025, BLUE, 0.45 * breath)
    for i in range(12):
        a = 2 * math.pi * i / 12 + rot
        cv.seg((0.6 * math.cos(a), 0.6 * math.sin(a)), (0.68 * math.cos(a), 0.68 * math.sin(a)), 0.02, CORE,
               0.5 * breath)


def box(r):
    return (-r, -r, r, r)


EFFECTS = {
    "atelier": (0.5, True, 48, {
        "atelier-under": (box(1.0), 32, atelier_under, 0.8, 0.4),
        "atelier": ((-0.875, -1.75, 0.875, -0.25), 64, atelier_over, 0.0, 0.0),
    }),
    # name: animation_speed, loop, frames, {part: (box, px per tile, draw, colour gain, colour max)}
    "boost": (0.5, False, 24, {
        "boost-under": (box(2.625), 32, boost_under, 1.3, 0.75),
        "boost": ((-0.875, -2.625, 0.875, 0.25), 64, boost_over, 0.0, 0.0),
    }),
    "scan": (0.75, False, 40, {
        "scan-under": (box(4.75), 32, scan_under, 1.0, 0.5),
    }),
    "overcharge": (0.4, True, 24, {
        "overcharge-under": (box(1.125), 32, overcharge_under, 0.9, 0.5),
        "overcharge": ((-1.0, -2.25, 1.0, 0.375), 64, overcharge_over, 0.45, 0.25),
    }),
}


def render_parts(out, only=None):
    """Draws every frame of every part into `out`; returns frames.json "parts"."""
    parts = {}
    for effect, (speed, loop, frames, spec) in EFFECTS.items():
        if only and effect not in only:
            continue
        for name, (bx, ppt, draw, gain, cmax) in spec.items():
            files = []
            used = ["color", "glow"] if gain > 0 else ["glow"]
            for f in range(frames):
                cv = Canvas(bx, ppt)
                draw(cv, f, frames)
                images = passes(cv.light(), gain, cmax)
                prefix = f"{name}/{f:02d}"
                for p in used:
                    write_png(os.path.join(out, f"{prefix}-{p}.png"), images[p])
                files.append(prefix)
            w, h = round((bx[2] - bx[0]) * ppt), round((bx[3] - bx[1]) * ppt)
            parts[name] = {"files": files, "frame": [w, h],
                           "shift": [(bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2], "line_length": 8,
                           "passes": used, "scale": 64 / ppt / 2, "animation_speed": speed, "loop": loop}
    return parts


# ---------------------------------------------------------------- Blender side

def build(m):
    """The icon (unused): the pilot's rune ring in blue light."""
    from families import kit
    glow = kit.emitter("fam_pilot_energy", BLUE, 3.0)
    m.torus(0.6, 0.04, (0, 0, 0.1), glow)
    m.torus(0.35, 0.025, (0, 0, 0.1), glow)


def render(stage, m):
    return {"parts": render_parts(stage.out)}


FAMILY = {"key": KEY, "build": build, "render": render, "tiers": [1], "icon_view": (0, 60)}


# ---------------------------------------------------------------- preview

def preview():
    import json
    import lupa
    from PIL import Image, ImageDraw

    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.dirname(os.path.dirname(os.path.dirname(here)))
    gfx = os.path.join(repo, "graphics", "entity", "families")
    out = os.path.join(here, "..", "build", "families", KEY)
    with open(os.path.join(out, "sheets.json"), encoding="utf-8") as f:
        sheet = json.load(f)["1"]["parts"]
    lua = lupa.LuaRuntime()
    with open(os.path.join(repo, "prototypes", "looks", "sheets", "armor_pilot.lua"), encoding="utf-8") as f:
        look = lua.execute(f.read())[3]["parts"]
    PPT = 64
    size = {"W": 0, "H": 0, "ox": 0, "oy": 0}

    def frame_round(effect):
        """Canvas round the effect's parts and the character, half a tile of margin."""
        x0, y0, x1, y1 = -1.0, -2.2, 1.6, 0.6
        for bx, ppt, *_ in EFFECTS[effect][3].values():
            x0, y0, x1, y1 = min(x0, bx[0]), min(y0, bx[1]), max(x1, bx[2]), max(y1, bx[3])
        size.update(W=int((x1 - x0 + 1) * PPT), H=int((y1 - y0 + 1) * PPT),
                    ox=int((0.5 - x0) * PPT), oy=int((0.5 - y0) * PPT))

    def cell(path, part, k, row=0):
        img = Image.open(path).convert("RGBA")
        w, h = part["width"], part["height"]
        line = part["line_length"]
        c = img.crop(((k % line) * w, (k // line + row) * h, (k % line + 1) * w, (k // line + row + 1) * h))
        s = part["scale"] * 2  # 0.5 -> 1 (64 px per tile), 1 -> 2
        if s != 1:
            c = c.resize((round(w * s), round(h * s)), Image.BILINEAR)
        shift = part["shift"]
        sx, sy = (shift[0], shift[1]) if isinstance(shift, list) else (shift[1], shift[2])
        return np.asarray(c).astype(np.float32) / 255, (size["ox"] + sx * PPT - c.size[0] / 2, size["oy"] + sy * PPT - c.size[1] / 2)

    def put(canvas, img_pos, mode, night):
        a, (x, y) = img_pos
        x, y = int(round(x)), int(round(y))
        h, w = a.shape[:2]
        region = canvas[y:y + h, x:x + w]
        a = a[:region.shape[0], :region.shape[1]]
        if mode == "shadow":
            region[..., :3] *= 1 - 0.55 * a[..., 3:4]
        elif mode == "add":
            region[..., :3] += a[..., :3] * a[..., 3:4]
        else:
            rgb = a[..., :3] * (night if night else 1)
            region[..., :3] = region[..., :3] * (1 - a[..., 3:4]) + rgb * a[..., 3:4]

    def frame(effect, k, ground, night, direction=4, t=0):
        canvas = np.zeros((size["H"], size["W"], 3), np.float32)
        canvas[...] = np.asarray(ground, np.float32) / 255 * (night if night else 1)
        char = lambda suffix, name: os.path.join(gfx, "armor-pilot", f"armor-pilot-3-{name}{suffix}.png")
        idle = t % 22
        put(canvas, cell(char("-shadow", "idle-shade"), look["idle-shade"], idle, direction), "shadow", night)
        for name in (effect + "-under", "character", effect):
            if name == "character":
                put(canvas, cell(char("", "idle"), look["idle"], idle, direction), "normal", night)
                put(canvas, cell(char("-glow", "idle-light"), look["idle-light"], idle, direction), "add", night)
            elif name in sheet:
                part = sheet[name]
                file = lambda p: os.path.join(gfx, KEY, f"{KEY}-1-{name}{'' if p == 'color' else '-' + p}.png")
                if "color" in part["passes"]:
                    put(canvas, cell(file("color"), part, k), "normal", night)
                put(canvas, cell(file("glow"), part, k), "add", night)
        return np.clip(canvas, 0, 1)

    grounds = {"dirt": (86, 74, 54), "sand": (170, 150, 112)}
    stills = []
    for effect, (speed, loop, frames, _spec) in EFFECTS.items():
        frame_round(effect)
        images = []
        for k in range(frames):
            row = [frame(effect, k, grounds["dirt"], None, t=k), frame(effect, k, grounds["sand"], None, t=k),
                   frame(effect, k, grounds["dirt"], 0.22, t=k)]
            img = Image.fromarray((np.hstack(row) * 255).astype(np.uint8))
            images.append(img)
        if not loop:  # a pause before the effect plays again
            rest = np.hstack([frame("none", 0, grounds["dirt"], None), frame("none", 0, grounds["sand"], None),
                              frame("none", 0, grounds["dirt"], 0.22)])
            images_out = images + [Image.fromarray((rest * 255).astype(np.uint8))] * 12
        else:
            images_out = images * 2
        seq = images_out
        seq[0].save(os.path.join(out, f"{effect}.gif"), save_all=True, append_images=seq[1:],
                    duration=round(1000 / (60 * speed)), loop=0)
        stills.append((effect, [images[i] for i in np.linspace(0, frames - 1, 6).astype(int)]))
    scale = 0.5
    rows = []
    for effect, imgs in stills:
        tw, th = imgs[0].size
        small = (int(tw * scale), int(th * scale))
        row = Image.new("RGB", (small[0] * 2, (small[1] + 18) * 3), (30, 30, 34))
        d = ImageDraw.Draw(row)
        for i, img in enumerate(imgs):
            x, y = (i % 2) * small[0], (i // 2) * (small[1] + 18)
            d.text((x + 6, y + 3), f"{effect} {i + 1}/6 (dirt, sand, night)", fill=(230, 230, 230))
            row.paste(img.resize(small, Image.LANCZOS), (x, y + 18))
        rows.append(row)
    sheet_img = Image.new("RGB", (max(r.size[0] for r in rows), sum(r.size[1] for r in rows)), (30, 30, 34))
    y = 0
    for r in rows:
        sheet_img.paste(r, (0, y))
        y += r.size[1]
    sheet_img.save(os.path.join(out, "stills.png"))
    print("preview:", out)


if __name__ == "__main__":
    preview()
