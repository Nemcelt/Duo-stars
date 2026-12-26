"""Transport belt (1x1): a low rubber belt between two painted steel rails.
Its own render (FAMILY["render"]) draws the 20 pieces of Factorio's belt
animation set (straights, curves, starting and ending caps), each animation
frame made from a scrolling tread texture:

  Blender renders every piece once at twice the sheet resolution: a colour
  pass (the belt surface is a grey probe that catches the light, the rails'
  shadows and the ground shadow), a glow pass, and two point-sampled data
  passes giving, for each pixel of the belt surface, where it is on the belt
  (u along the travel in tiles, v across, the wrap angle around a drum) and
  its lateral direction. The frames are then composited in numpy: the tread
  texture is sampled at (u - frame offset, v) and lit from its relief with
  the pixel's own frame (curves and drums are lit right).

The texture moves 1/32 tile per frame over a period of half a tile: 16
frames per piece at every tier. It keeps pace with the items up to tier 2;
faster belts scroll at the pace of tier 2 (animation_speed_coefficient, set
in prototypes/looks/transport_belt.lua), slow enough for clear chevrons. The
rest of the moving pattern is calmed for each tier's speed (CALM, SAFE):
only slow harmonics survive, at low contrast, so nothing flickers. From
tier 3 bright chevrons (ARROW) are drawn over it: they show which way the
belt goes, in the cursor preview too. The tier also reads from the static
parts: rails, equipment, painted side stripes, glowing lane lines.
One layer per piece: glowing parts are baked into the colour.

Tiers: 1 rubber ribs, amber chevrons, amber rails; 2 bronze straps on the
rails, red side stripes; 3 steel cleats, blue lamps on the rails; 4 titanium
slats, armour on the rails, green; 5 gold trim, glowing violet conduits and
centre line; 6 gold paint, cryonite crystals, cyan lane lines.

Also run as a script (no Blender): python transport_belt.py --preview
draws a belt loop with an underground and a splitter per tier from the
sheets (tools/models/build/families/transport-belt/preview.png).
"""

import json
import math
import os
import struct
import sys
import zlib

import numpy as np

KEY = "transport-belt"
HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 1 / 32  # tiles the texture moves per frame
PERIOD = {t: 0.5 for t in range(1, 7)}  # tiles: 16 frames per piece at every tier
SPEED = {t: s / 480 for t, s in zip(range(1, 7), (15, 30, 60, 90, 120, 150))}  # tiles per tick (lines.lua)
PX = 128  # sheet pixels per tile... of the 2x render (the sheet is 64)
FRAME = 2  # frame side in tiles (128 px sheet frames)

# Belt cross-section (tiles): surface, rails, bed.
HALF = 0.405  # half width of the belt surface
Z_BELT = 0.052
RAIL_IN, RAIL_OUT, RAIL_TOP = 0.395, 0.49, 0.095
RAIL_MID = (RAIL_IN + RAIL_OUT) / 2
DRUM = 0.047  # radius of the end drums
CAP = 0.11  # length of the flat part of a starting / ending cap

# Rows of the animation set. Factorio names a curve by the sides it joins:
# "west_to_north" comes in on the west side and leaves on the north side.
# The curves are not in Factorio's default order (the first sheets were
# rendered that way): prototypes/looks/transport_belt.lua sets the *_index
# of every piece from this list, written into the sheet as `rows`.
ROWS = ["east", "west", "north", "south",
        "west_to_north", "south_to_east", "east_to_north", "south_to_west",
        "north_to_east", "west_to_south", "north_to_west", "east_to_south",
        "starting_south", "ending_south", "starting_west", "ending_west",
        "starting_north", "ending_north", "starting_east", "ending_east"]


# ---------------------------------------------------------------- paths

class Path:
    """Centre line of a belt piece: point P(s) and direction T(s) for s in
    [s0, s1] (s = u, tiles along the travel); the right side is L = (Ty, -Tx).
    `wrap`: "start" or "end" when the belt turns around a drum there."""

    def __init__(self, kind, s0, s1, wrap=None, **k):
        self.kind, self.s0, self.s1, self.wrap, self.k = kind, s0, s1, wrap, k

    def at(self, s):
        k = self.k
        if self.kind == "line":
            o, t = k["origin"], k["t"]
            return (o[0] + s * t[0], o[1] + s * t[1]), t
        c, a0, a1 = k["centre"], k["a0"], k["a1"]
        a = math.radians(a0 + s * (a1 - a0))
        sign = 1 if a1 > a0 else -1
        return (c[0] + 0.5 * math.cos(a), c[1] + 0.5 * math.sin(a)), (-sign * math.sin(a), sign * math.cos(a))

    def samples(self, s0=None, s1=None, n=None):
        s0 = self.s0 if s0 is None else s0
        s1 = self.s1 if s1 is None else s1
        n = n or (2 if self.kind == "line" else max(3, int(abs(s1 - s0) * 40) + 1))
        return [s0 + (s1 - s0) * i / (n - 1) for i in range(n)]


def line(start, t):
    return Path("line", 0, 1, origin=start, t=t)


def arc(centre, a0, a1):
    return Path("arc", 0, 1, centre=centre, a0=a0, a1=a1)


def start_cap(edge, t):
    """Tail of a belt arriving at `edge` going `t`, drawn on the tile behind."""
    return Path("line", -CAP, 0, wrap="start", origin=edge, t=t)


def end_cap(edge, t):
    """Head of a belt leaving at `edge` going `t`, drawn on the tile ahead."""
    o = (edge[0] - t[0], edge[1] - t[1])  # so that s = 1 is at the edge
    return Path("line", 1, 1 + CAP, wrap="end", origin=o, t=t)


PIECES = {
    "east": line((-0.5, 0), (1, 0)), "west": line((0.5, 0), (-1, 0)),
    "north": line((0, -0.5), (0, 1)), "south": line((0, 0.5), (0, -1)),
    "west_to_north": arc((-0.5, 0.5), -90, 0), "south_to_east": arc((0.5, -0.5), 180, 90),
    "east_to_north": arc((0.5, 0.5), 270, 180), "south_to_west": arc((-0.5, -0.5), 0, 90),
    "north_to_east": arc((0.5, 0.5), 180, 270), "west_to_south": arc((-0.5, -0.5), 90, 0),
    "north_to_west": arc((-0.5, 0.5), 0, -90), "east_to_south": arc((0.5, -0.5), 90, 180),
    "starting_south": start_cap((0, 0.5), (0, 1)), "ending_south": end_cap((0, 0.5), (0, -1)),
    "starting_west": start_cap((0.5, 0), (1, 0)), "ending_west": end_cap((0.5, 0), (-1, 0)),
    "starting_north": start_cap((0, -0.5), (0, -1)), "ending_north": end_cap((0, -0.5), (0, 1)),
    "starting_east": start_cap((-0.5, 0), (-1, 0)), "ending_east": end_cap((-0.5, 0), (1, 0)),
}


# ---------------------------------------------------------------- texture

RU = 512  # texels per tile along the belt
VMAX = 0.42
NV = 216
PAINT = {1: (0.80, 0.52, 0.10), 2: (0.78, 0.14, 0.09), 3: (0.10, 0.32, 0.85),
         4: (0.14, 0.62, 0.20), 5: (0.50, 0.16, 0.80), 6: (0.50, 0.54, 0.60)}  # = kit.TIER_PAINT; 6: silver marks (obsidian would vanish)
GLOW = {1: (1.0, 0.62, 0.18), 2: (1.0, 0.45, 0.20), 3: (0.30, 0.62, 1.0),
        4: (0.40, 1.0, 0.45), 5: (0.70, 0.30, 1.0), 6: (0.25, 0.85, 1.0)}  # = kit.TIER_GLOW
MARK_BRIGHT = {1: 0.55, 2: 0.7, 3: 0.85, 4: 1.0, 5: 1.1, 6: 1.2}  # tier paint marks get brighter
# Chevron paint fades on fast tiers: once calmed, they leave a soft lane tint.
MARK_OPACITY = {1: 1.0, 2: 0.85, 3: 0.6, 4: 0.4, 5: 0.32, 6: 0.32}
# Bright chevrons of the fast tiers (sRGB), drawn after the calming: the tread
# of these tiers moves 1/8 of their spacing per tick.
ARROW = {3: (111, 171, 255), 4: (99, 224, 126), 5: (197, 133, 255), 6: (134, 235, 255)}
ARROW_HALF, ARROW_SLOPE, ARROW_WIDTH = 0.13, 0.7, 0.07  # half span across the lane, lean, width along the travel
CROSS = {1: 1 / 8, 2: 1 / 4, 3: 1 / 2, 4: 1 / 2, 5: 1 / 2, 6: 1 / 2}  # ribs, cleats or slats
MARK = {t: 0.5 for t in range(1, 7)}  # chevron spacing
# Calm motion: a harmonic k of the moving pattern (period P) moves k * speed / P
# cycles per tick; it is kept with weight CALM[t] * (1 - (step / SAFE)^2), so
# nothing that travels ever comes near the half cycle per tick where it
# flickers or seems to run backward. Tier 1 keeps soft chevrons and ribs,
# tier 3 a gentle wave, tiers 5-6 no moving pattern: a smooth flow of streaks.
CALM = {1: 0.7, 2: 0.6, 3: 0.5, 4: 0.45, 5: 0.4, 6: 0.4}
SAFE = 0.45
EMISSION = 0.6  # glowing parts baked into the colour (no glow layer on belts)
GROOVES = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}  # longitudinal grooves per lane
H_SCALE = 0.006  # tiles of relief per unit of height
LANE, LANE_HALF = 0.205, 0.16


def noise(rng, shape, sigma):
    """Smooth noise, periodic on both axes, about -1..1."""
    white = rng.standard_normal(shape)
    fu = np.fft.fftfreq(shape[0])[:, None]
    fv = np.fft.fftfreq(shape[1])[None, :]
    smooth = np.real(np.fft.ifft2(np.fft.fft2(white) * np.exp(-2 * (math.pi * sigma) ** 2 * (fu ** 2 + fv ** 2))))
    return smooth / (smooth.std() * 2.5 + 1e-9)


def band(x, a, b, soft):
    """1 inside [a, b], soft edges of width `soft`."""
    return np.clip((x - a) / soft + 0.5, 0, 1) * np.clip((b - x) / soft + 0.5, 0, 1)


def line_mask(d, width, soft=0.004):
    return np.clip((width / 2 - np.abs(d)) / soft + 0.5, 0, 1)


def tread(tier):
    """The belt texture over one period: (NU, NV, 9) = albedo rgb (linear),
    metal, glow rgb, relief slopes du, dv; calmed for the tier's speed."""
    period = PERIOD[tier]
    nu = int(round(period * RU))
    u = (np.arange(nu) + 0.5) / RU
    v = np.linspace(-VMAX, VMAX, NV)
    U, V = np.meshgrid(u, v, indexing="ij")
    rng = np.random.default_rng(100 + tier)
    grain = noise(rng, (nu, NV), 1.2)
    blotch = noise(rng, (nu, NV), 14)
    paint = np.array(PAINT[tier])
    glow_c = np.array(GLOW[tier])

    rubber = np.array((0.050, 0.048, 0.046))
    albedo = rubber[None, None] * (1 + 0.22 * grain + 0.18 * blotch)[..., None]
    height = 0.25 * grain
    metal = np.zeros_like(U)
    glow = np.zeros(U.shape + (3,))
    lane_w = np.abs(np.abs(V) - LANE)  # distance from a lane centre
    in_lanes = band(np.abs(V), 0.035, 0.375, 0.01)

    # cross elements, moving: ribs (1-2), steel cleats (3), titanium slats (4+)
    s = CROSS[tier]
    ph = (U % s) / s
    if tier <= 2:
        rib = band(ph, 0.08, 0.5, 0.06) * band(np.abs(V), 0.03, 0.39, 0.01)
        height += 1.0 * rib
        albedo *= (0.65 + 0.65 * rib)[..., None]
    elif tier == 3:
        cleat = band(ph, 0.02, 0.1, 0.012) * band(np.abs(V), 0.03, 0.39, 0.01)
        height += 1.6 * cleat
        steel = np.array((0.30, 0.31, 0.33))
        albedo = albedo * (1 - cleat[..., None]) + steel * cleat[..., None]
        metal += cleat
        # light rubber ribs between the cleats (half spacing would strobe: none)
    else:
        gap = line_mask((ph - 0.5) * s, 0.014, 0.004)
        plate = 1 - gap
        crown = np.cos((ph - 0.5) * math.pi * 2) * 0.5 + 0.5  # high in the middle of the plate
        height += -1.2 * gap + 0.35 * (1 - crown)
        ti = np.array((0.13, 0.135, 0.15)) if tier == 4 else np.array((0.12, 0.11, 0.13))
        slat = plate * (1 - in_lanes * 0.85)  # metal shows outside the rubber lane pads
        albedo = albedo * (1 - slat[..., None]) + ti * (1 + 0.15 * blotch[..., None]) * slat[..., None]
        albedo *= (1 - 0.7 * gap)[..., None]
        metal += slat
        # rubber lane pads, a little raised
        height += 0.4 * in_lanes * plate

    # longitudinal grooves (the tread gets tighter with the tier)
    count = GROOVES[tier]
    for k in range(count):
        off = LANE_HALF * (2 * (k + 1) / (count + 1) - 1)
        for side in (-1, 1):
            g = line_mask(V - side * (LANE + off), 0.007, 0.003)
            height -= 0.8 * g
            albedo *= (1 - 0.35 * g)[..., None]
    # centre divider and edge gutters
    centre = line_mask(V, 0.022, 0.005)
    edges = band(np.abs(V), 0.392, 1.0, 0.008)
    height -= 0.9 * centre + 0.6 * edges
    albedo *= (1 - 0.5 * centre - 0.4 * edges)[..., None]

    # lane chevrons in the tier paint, pointing along the travel
    m = MARK[tier]
    q = (U + 0.55 * lane_w) % m
    chevron = line_mask(q - m * 0.5, 0.05 if tier < 4 else 0.07, 0.006) * band(lane_w, -1, 0.13, 0.012)
    wear = np.clip(1.2 + blotch * (1.4 if tier <= 2 else 0.6) + 0.3 * grain, 0, 1)
    chevron = chevron * wear * MARK_OPACITY[tier]
    mark = paint * MARK_BRIGHT[tier]
    albedo = albedo * (1 - chevron[..., None]) + np.clip(mark, 0, 1) * chevron[..., None]

    # painted side stripes (longitudinal: they never flicker) from tier 2
    if tier >= 2:
        stripe = sum(line_mask(V - side * 0.368, 0.012 + 0.002 * tier, 0.003) for side in (-1, 1))
        albedo = albedo * (1 - stripe[..., None]) + np.clip(paint * MARK_BRIGHT[tier], 0, 1) * stripe[..., None]
    # glowing lane lines from tier 5 (centre), tier 6 also the edges: steady
    if tier >= 5:
        lines = 0.8 * line_mask(V, 0.014, 0.004)
        if tier >= 6:
            lines = lines + sum(line_mask(V - side * 0.383, 0.01, 0.003) for side in (-1, 1))
        lines = np.clip(lines, 0, 1)
        glow += glow_c * lines[..., None] * 1.3
        albedo = albedo * (1 - lines[..., None]) + glow_c * 0.55 * lines[..., None]
        height += 0.3 * lines

    # calm the moving pattern: low-pass along the travel for the tier's speed
    tex = np.concatenate([albedo, metal[..., None], glow, height[..., None]], axis=2)
    spectrum = np.fft.rfft(tex, axis=0)
    k = np.arange(spectrum.shape[0])
    step = k * SPEED[tier] / period  # cycles per tick of harmonic k
    weight = np.where(k == 0, 1.0, CALM[tier] * np.clip(1 - (step / SAFE) ** 2, 0, 1))
    tex = np.fft.irfft(spectrum * weight[:, None, None], n=nu, axis=0)
    if tier in ARROW:
        d = (U + ARROW_SLOPE * lane_w) % m - m * 0.5
        rim = line_mask(d, ARROW_WIDTH + 0.04, 0.014) * band(lane_w, -1, ARROW_HALF + 0.014, 0.014)
        arrow = line_mask(d, ARROW_WIDTH, 0.014) * band(lane_w, -1, ARROW_HALF, 0.014)
        c = np.array(ARROW[tier]) / 255
        colour = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        tex *= (1 - 0.6 * rim)[..., None]  # a dark rim, flat paint
        tex[..., :3] += arrow[..., None] * (0.55 * colour - tex[..., :3])
        tex[..., 4:7] += arrow[..., None] * 0.6 * colour
    h = tex[..., 7] * H_SCALE
    du = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * RU / 2
    dv = np.gradient(h, axis=1) * (NV - 1) / (2 * VMAX)
    return np.concatenate([tex[..., :7], du[..., None], dv[..., None]], axis=2).astype(np.float32)


def sample(tex, period, u, v):
    """Bilinear lookup of `tex` at belt coordinates (u wraps over the period)."""
    nu = tex.shape[0]
    x = (u % period) * RU - 0.5
    y = np.clip((v + VMAX) / (2 * VMAX) * (NV - 1), 0, NV - 1.001)
    x0 = np.floor(x).astype(np.int64)
    fx = (x - x0)[:, None]
    y0 = np.floor(y).astype(np.int64)
    fy = (y - y0)[:, None]
    x0 %= nu
    x1 = (x0 + 1) % nu
    y1 = np.minimum(y0 + 1, NV - 1)
    return ((tex[x0, y0] * (1 - fx) + tex[x1, y0] * fx) * (1 - fy) +
            (tex[x0, y1] * (1 - fx) + tex[x1, y1] * fx) * fy)


# ---------------------------------------------------------------- images (no PIL in Blender)

def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def write_png(path, rgba):
    """rgba: (h, w, 4) uint8."""
    h, w = rgba.shape[:2]
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def to_png(premul, glow=False):
    """(h, w, 4) linear premultiplied -> uint8 straight sRGB (glow: opaque rgb)."""
    a = premul[..., 3:4]
    if glow:
        rgb = srgb(premul[..., :3])
        return (np.dstack([rgb, np.ones(rgb.shape[:2])]) * 255 + 0.5).astype(np.uint8)
    rgb = srgb(np.where(a > 1e-4, premul[..., :3] / np.maximum(a, 1e-4), 0))
    return (np.dstack([rgb, np.clip(a[..., 0], 0, 1)]) * 255 + 0.5).astype(np.uint8)


def half(img):
    """2x2 box downsample."""
    h, w = img.shape[0] // 2 * 2, img.shape[1] // 2 * 2
    img = img[:h, :w]
    return (img[0::2, 0::2] + img[1::2, 0::2] + img[0::2, 1::2] + img[1::2, 1::2]) / 4


def frost(alpha_solid, seed, shape_noise=None):
    """A frost overlay (straight rgba uint8) over the solid pixels of a frame."""
    rng = np.random.default_rng(seed)
    n = noise(rng, alpha_solid.shape, 2.5) + 0.5 * noise(rng, alpha_solid.shape, 0.8)
    a = np.clip(n * 0.9 + 0.35, 0, 1) * alpha_solid * 0.85
    rgb = np.array((0.86, 0.93, 1.0))[None, None] * (0.9 + 0.1 * np.clip(n, -1, 1))[..., None]
    return (np.dstack([np.clip(rgb, 0, 1), a]) * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- Blender side

def bl():
    import bpy
    from families import kit
    return bpy, kit


def obj_from_bmesh(bm, name, mat, bevel=0.0, smooth=False):
    bpy, kit = bl()
    import bmesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return kit.H["finish"](obj, mat, bevel, smooth)


def sweep(path, profile, mat, s0=None, s1=None, bevel=0.0, z=0.0, n=None):
    """Extrudes the closed `profile` [(lateral, z)] along the path between s0 and s1."""
    import bmesh
    bm = bmesh.new()
    rings = []
    for s in path.samples(s0, s1, n):
        (x, y), t = path.at(s)
        lx, ly = t[1], -t[0]
        rings.append([bm.verts.new((x + lat * lx, y + lat * ly, z + h)) for lat, h in profile])
    k = len(profile)
    for a, b in zip(rings, rings[1:]):
        for i in range(k):
            j = (i + 1) % k
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    return obj_from_bmesh(bm, "sweep", mat, bevel)


def rect(l0, l1, z0, z1):
    return [(l0, z0), (l1, z0), (l1, z1), (l0, z1)]


def mirror(profile):
    return [(-lat, h) for lat, h in reversed(profile)]


def octagon(lat, z, r):
    return [(lat + r * math.cos(k * math.pi / 4), z + r * math.sin(k * math.pi / 4)) for k in range(8)]


def surface_rows(path):
    """Centre line samples of the belt surface: (x, y, z, tx, ty, phi, u),
    including the wrap around the drum of a cap."""
    rows = []

    def flat(s):
        (x, y), t = path.at(s)
        return (x, y, Z_BELT, t[0], t[1], 0.0, s)
    for s in path.samples():
        rows.append(flat(s))
    steps = 8
    if path.wrap == "end":
        (x, y), t = path.at(path.s1)
        zc = Z_BELT - DRUM
        for i in range(1, steps + 1):
            phi = 0.8 * math.pi * i / steps
            rows.append((x + t[0] * DRUM * math.sin(phi), y + t[1] * DRUM * math.sin(phi), zc + DRUM * math.cos(phi),
                         t[0], t[1], phi, path.s1 + DRUM * phi))
    if path.wrap == "start":
        (x, y), t = path.at(path.s0)
        zc = Z_BELT - DRUM
        for i in range(1, steps + 1):
            phi = -0.8 * math.pi * i / steps
            rows.insert(0, (x + t[0] * DRUM * math.sin(phi), y + t[1] * DRUM * math.sin(phi),
                            zc + DRUM * math.cos(phi), t[0], t[1], phi, path.s0 + DRUM * phi))
    return rows


def belt_surface(path, mat, uv_period=None):
    """The belt surface with its data attributes (uvd: u+4, v+4, phi+4;
    lat: Lx+4, Ly+4, 1) and, for the icon, a UV map over the texture."""
    bpy, kit = bl()
    import bmesh
    rows = surface_rows(path)
    lats = (-HALF, 0.0, HALF)
    bm = bmesh.new()
    uvd = bm.verts.layers.float_vector.new("uvd")
    lat_layer = bm.verts.layers.float_vector.new("lat")
    grid = []
    for x, y, z, tx, ty, phi, u in rows:
        lx, ly = ty, -tx
        ring = []
        for v in lats:
            vert = bm.verts.new((x + v * lx, y + v * ly, z))
            vert[uvd] = (u + 4, v + 4, phi + 4)
            vert[lat_layer] = (lx + 4, ly + 4, 1)
            ring.append(vert)
        grid.append(ring)
    faces = []
    for a, b in zip(grid, grid[1:]):
        for i in range(len(lats) - 1):
            faces.append(bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])))
    if uv_period:
        uv = bm.loops.layers.uv.new("UVMap")
        for f in faces:
            for loop in f.loops:
                u, v, _ = loop.vert[uvd]
                loop[uv].uv = ((u - 4) / uv_period, (v - 4 + VMAX) / (2 * VMAX))
    obj = obj_from_bmesh(bm, "belt-surface", mat)
    return obj


def materials(m):
    """The belt's own materials: the grey light probe and the data emitters."""
    bpy, kit = bl()
    mats = {}
    probe = bpy.data.materials.new("belt-probe")
    probe.use_nodes = True
    nodes = probe.node_tree.nodes
    nodes.remove(nodes["Principled BSDF"])
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    diffuse.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
    probe.node_tree.links.new(diffuse.outputs[0], nodes["Material Output"].inputs["Surface"])
    mats["probe"] = probe
    for name in ("uvd", "lat"):
        mat = bpy.data.materials.new("belt-data-" + name)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.remove(nodes["Principled BSDF"])
        attribute = nodes.new("ShaderNodeAttribute")
        attribute.attribute_name = name
        emission = nodes.new("ShaderNodeEmission")
        links.new(attribute.outputs["Vector"], emission.inputs["Color"])
        links.new(emission.outputs[0], nodes["Material Output"].inputs["Surface"])
        mats[name] = mat
    return mats


def textured(m, tex, period):
    """A material showing frame 0 of the tread (icons)."""
    bpy, kit = bl()
    rgb = srgb(tex[..., :3] * 1.6)
    h, w = tex.shape[1], tex.shape[0]  # image x = u, y = v
    img = bpy.data.images.new("belt-tread", w, h, alpha=False)
    pixels = np.dstack([rgb.transpose(1, 0, 2), np.ones((h, w))]).astype(np.float32)
    img.pixels.foreach_set(pixels.ravel())
    mat = bpy.data.materials.new("belt-tread")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    image = nodes.new("ShaderNodeTexImage")
    image.image = img
    bsdf = nodes["Principled BSDF"]
    links.new(image.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    if tex[..., 4:7].max() > 0:
        glow = srgb(np.clip(tex[..., 4:7], 0, 1))
        gimg = bpy.data.images.new("belt-tread-glow", w, h, alpha=False)
        gimg.pixels.foreach_set(np.dstack([glow.transpose(1, 0, 2), np.ones((h, w))]).astype(np.float32).ravel())
        gnode = nodes.new("ShaderNodeTexImage")
        gnode.image = gimg
        links.new(gnode.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.5
    return mat


# ---- the pieces

def rails(m, path, s0=None, s1=None, details=True):
    """Both side rails along the path, with the tier's equipment."""
    p, t = m.p, m.tier
    n = None
    core = rect(RAIL_IN, RAIL_OUT, 0, RAIL_TOP)
    cap = rect(RAIL_IN + 0.015, RAIL_OUT - 0.01, RAIL_TOP - 0.004, RAIL_TOP + 0.014)
    side = rect(RAIL_OUT - 0.004, RAIL_OUT + 0.006, 0.03, 0.075)
    for sign in (-1, 1):
        def prof(pr):
            return pr if sign > 0 else mirror(pr)
        sweep(path, prof(core), p["frame"], s0, s1, 0.006, n=n)
        sweep(path, prof(cap), p["paint"], s0, s1, 0.004, n=n)
        sweep(path, prof(side), p["paint"], s0, s1, 0.002, n=n)
        if t >= 4 and details:  # titanium armour on the outer faces
            for a, b in ((0.1, 0.36), (0.64, 0.9)):
                sweep(path, prof(rect(RAIL_OUT + 0.005, RAIL_OUT + 0.014, 0.012, 0.085)), p["titanium"], a, b, 0.003)
        if t >= 5:  # gold trim on the inner edge, a glowing conduit outside
            sweep(path, prof(rect(RAIL_IN - 0.006, RAIL_IN + 0.012, RAIL_TOP - 0.01, RAIL_TOP + 0.017)), p["gold"],
                  s0, s1, 0.002)
            sweep(path, prof(octagon(RAIL_OUT + 0.022, 0.05, 0.011)), p["conduit"], s0, s1)
    if not details:
        return
    if path.kind == "line" and path.wrap:
        return
    # equipment at the middle of the piece, on each rail
    (x, y), tv = path.at(0.5)
    angle = math.atan2(tv[1], tv[0])
    lx, ly = tv[1], -tv[0]
    for sign in (-1, 1):
        cx, cy = x + sign * RAIL_MID * lx, y + sign * RAIL_MID * ly
        if path.kind == "arc" and math.hypot(cx - path.k["centre"][0], cy - path.k["centre"][1]) < 0.2:
            continue  # the inner rail of a curve is too tight for equipment
        top = RAIL_TOP + 0.014
        if t == 1:
            for d in (-0.2, 0.2):
                (bx, by), _ = path.at(0.5 + d)
                m.sphere(0.011, (bx + sign * RAIL_MID * lx, by + sign * RAIL_MID * ly, top), p["dark_steel"],
                         scale=(1, 1, 0.6))
            continue
        # strap across the rail, bolted
        m.box((0.06, RAIL_OUT - RAIL_IN + 0.03, 0.022), (cx, cy, top + 0.004), p["trim"], 0.006,
              rotation=(0, 0, angle))
        for d in (-1, 1):
            m.sphere(0.009, (cx + d * 0.035 * lx, cy + d * 0.035 * ly, top + 0.017), p["dark_steel"],
                     scale=(1, 1, 0.6))
        if t >= 3 and t < 6:  # a lamp on the strap
            m.cyl(0.02, 0.012, (cx, cy, top + 0.02), p["dark_steel"], vertices=16)
            m.sphere(0.015, (cx, cy, top + 0.03), p["light"], scale=(1, 1, 0.7))
        if t >= 6:
            m.cyl(0.02, 0.012, (cx, cy, top + 0.02), p["gold"], vertices=16)
            m.crystals((cx, cy, top + 0.022), count=3, size=0.075, seed=3 + sign)


def cap_parts(m, path):
    """Drum, bearing hubs and rail ends of a starting or ending cap."""
    p, t = m.p, m.tier
    s = path.s1 if path.wrap == "end" else path.s0
    (x, y), tv = path.at(s)
    lx, ly = tv[1], -tv[0]
    axis = "x" if abs(lx) > 0.5 else "y"
    zc = Z_BELT - DRUM
    m.cyl(DRUM - 0.004, 2 * HALF, (x, y, zc), p["dark_steel"], axis=axis, vertices=24)
    for sign in (-1, 1):
        hx, hy = x + sign * RAIL_MID * lx, y + sign * RAIL_MID * ly
        m.cyl(0.052, RAIL_OUT - RAIL_IN, (hx, hy, 0.052), p["frame"], axis=axis, vertices=28, bevel=0.006)
        m.cyl(0.034, RAIL_OUT - RAIL_IN + 0.012, (hx, hy, 0.052), p["paint"], axis=axis, vertices=24)
        m.cyl(0.016, RAIL_OUT - RAIL_IN + 0.02, (hx, hy, 0.052), p["trim"], axis=axis, vertices=16)
        if t >= 3:
            m.sphere(0.012, (hx, hy, 0.112), p["light"] if t < 6 else p["crystal"], scale=(1, 1, 0.7))


def bed(m, path, s0=None, s1=None):
    sweep(path, rect(-RAIL_IN - 0.005, RAIL_IN + 0.005, 0, Z_BELT - 0.006), m.p["dark_steel"], s0, s1)


def build_piece(m, name, mats, data_mat=None):
    """The meshes of one piece; returns the belt surface object."""
    path = PIECES[name]
    bed(m, path)
    rails(m, path)
    if path.wrap:
        cap_parts(m, path)
    return belt_surface(path, data_mat or mats["probe"])


def build(m):
    """The icon: a straight belt with its two caps, the tread on it."""
    tex = tread(m.tier)
    period = PERIOD[m.tier]
    mat = textured(m, tex, period)
    path = Path("line", -0.85, 0.85, origin=(0, 0), t=(0, 1))
    bed(m, path)
    rails(m, Path("line", -0.85, 0.85, origin=(0, 0), t=(0, 1)), details=False)
    for s in (-0.35, 0.35):  # details of two tiles
        sub = Path("line", 0, 1, origin=(0, s - 0.5), t=(0, 1))
        rails_details_only(m, sub)
    belt_surface(path, mat, uv_period=period)
    for wrap, s in (("start", -0.85), ("end", 0.85)):
        cap = Path("line", s, s, wrap=wrap, origin=(0, 0), t=(0, 1))
        cap_parts(m, cap)
        surface = Path("line", s, s, wrap=wrap, origin=(0, 0), t=(0, 1))
        rows_only_wrap(m, surface, mat, period)


def icon_belt(m, path):
    """A belt tile with its tread (icons of the underground belt and splitter)."""
    tex = tread(m.tier)
    bed(m, path)
    rails(m, path, details=False)
    belt_surface(path, textured(m, tex, PERIOD[m.tier]), uv_period=PERIOD[m.tier])


def rails_details_only(m, path):
    """The middle-of-piece equipment of `rails`, without the rails."""
    import bpy
    before = set(bpy.data.objects)
    rails(m, path)
    for obj in set(bpy.data.objects) - before:  # keep only the small parts
        if obj.name.startswith("sweep"):
            bpy.data.objects.remove(obj, do_unlink=True)


def rows_only_wrap(m, path, mat, period):
    """The wrap of the belt around a drum (icon)."""
    belt_surface(path, mat, uv_period=period)


# ---------------------------------------------------------------- render

def clear(root):
    import bpy
    for obj in list(root.children_recursive):
        bpy.data.objects.remove(obj, do_unlink=True)


def shoot(stage, path, size, shift, mode, visible, holdout=(), samples=64, px=PX, exr=True, ground=True):
    """Renders `visible` into path (.exr): mode "color" (with the ground
    shadow baked in), "glow" or "data" (1 point sample, emission only)."""
    bpy, kit = bl()
    stage.fit()  # inside the selection box (CLAUDE.md)
    from mathutils import Vector
    scene = stage.scene
    w, h = size
    stage.camera_data.ortho_scale = max(w, h) / px
    stage.camera.location = Vector((0, -30, 30)) + Vector((shift[0], 0, 0)) - stage.up * shift[1]
    scene.render.resolution_x, scene.render.resolution_y = w, h
    kit.H["glow_pass"](mode == "glow")
    visible, holdout = set(visible), set(holdout)
    for obj in stage.meshes():
        obj.hide_render = obj not in visible and obj not in holdout
        obj.is_holdout = obj in holdout
        obj.visible_camera = True
    stage.ground.hide_render = mode != "color" or not ground
    stage.light.hide_render = mode != "color"
    stage.background.inputs[1].default_value = 0.8 if mode == "color" else 0.0
    scene.render.film_transparent = mode != "glow"
    data = mode == "data"
    scene.cycles.use_denoising = not data
    scene.cycles.filter_width = 0.01 if data else 1.5
    scene.cycles.samples = 1 if data else (max(4, samples // 6) if kit.QUICK else samples)
    settings = scene.render.image_settings
    if exr:
        settings.file_format, settings.color_mode, settings.color_depth = "OPEN_EXR", "RGBA", "32"
    else:
        settings.file_format, settings.color_mode, settings.color_depth = "PNG", "RGBA", "8"
    kit.H["render"](path)


def load(path):
    import bpy
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1].copy()


def light_dir():
    """The sun (render.py: travel 0.7, -0.25, -0.7) in model space, for normals."""
    lx, ly, lz = -0.7, 0.25 / math.sqrt(2), 0.7 / math.sqrt(2)
    n = math.sqrt(lx * lx + ly * ly + lz * lz)
    return np.array((lx / n, ly / n, lz / n))


VIEW = np.array((0.0, -0.7071, 0.7071))


def composite(tier, tex, colour, glow_img, uvd, lat, frames):
    """Frames of one piece: [rgba premultiplied 1x] for each frame, the
    glowing parts (static glow pass and the tread's lines) baked in."""
    period = PERIOD[tier]
    a = uvd[..., 3]
    belt = a > 0.5
    ys, xs = np.nonzero(belt)
    u = uvd[ys, xs, 0] / a[ys, xs] - 4
    v = uvd[ys, xs, 1] / a[ys, xs] - 4
    phi = uvd[ys, xs, 2] / a[ys, xs] - 4
    lx = lat[ys, xs, 0] / lat[ys, xs, 3] - 4
    ly = lat[ys, xs, 1] / lat[ys, xs, 3] - 4
    ln = np.maximum(np.hypot(lx, ly), 1e-6)
    lx, ly = lx / ln, ly / ln
    tfx, tfy = -ly, lx  # flat travel direction (L = (Ty, -Tx))
    cphi, sphi = np.cos(phi)[:, None], np.sin(phi)[:, None]
    T = np.stack([tfx, tfy, np.zeros_like(tfx)], 1) * cphi + np.array((0, 0, -1.0)) * sphi
    N = np.array((0, 0, 1.0)) * cphi + np.stack([tfx, tfy, np.zeros_like(tfx)], 1) * sphi
    L = np.stack([lx, ly, np.zeros_like(lx)], 1)
    light = light_dir()
    half_vec = light + VIEW
    half_vec /= np.linalg.norm(half_vec)
    base = colour[ys, xs]
    ca = np.maximum(base[:, 3:4], 1e-4)
    irradiance = base[:, :3] / ca / 0.5  # the probe is 50 % grey
    nl0 = np.maximum(N @ light, 0.05)[:, None]
    out = []
    for f in range(frames):
        s = sample(tex, period, u - f * STEP, v)
        albedo, metal, glow_t, du, dv = s[:, :3], s[:, 3:4], s[:, 4:7], s[:, 7:8], s[:, 8:9]
        n = N - du * T - dv * L
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        nl = np.maximum(n @ light, 0)[:, None]
        shade = np.clip(1 + 0.9 * (nl / nl0 - 1), 0.25, 1.8)
        spec = metal * 0.35 * np.power(np.maximum(n @ half_vec, 0), 30)[:, None]
        rgb = irradiance * (albedo * shade * (1 - 0.5 * metal) + spec)
        frame = colour.copy()
        frame[ys, xs, :3] = rgb + EMISSION * glow_t
        frame[ys, xs, 3] = 1
        frame[..., :3] += EMISSION * glow_img[..., :3] * np.clip(frame[..., 3:4], 0, 1)
        out.append(half(frame))
    return out


def solid_alpha(premul):
    """Coverage of the solid parts (not the baked ground shadow)."""
    lum = premul[..., :3].max(axis=2)
    return np.clip(premul[..., 3], 0, 1) * (lum / np.maximum(premul[..., 3], 1e-4) > 0.015)


def render(stage, m):
    bpy, kit = bl()
    tier = m.tier
    out = stage.out
    root = stage.root
    tex = tread(tier)
    frames = int(round(PERIOD[tier] / STEP))
    mats = materials(m)
    work = os.path.join(out, "work")
    os.makedirs(work, exist_ok=True)
    size = (FRAME * PX, FRAME * PX)
    files, frozen = [], []
    for row, name in enumerate(ROWS):
        clear(root)
        with m.under(root):
            surface = build_piece(m, name, mats)
        everything = stage.meshes()
        others = [o for o in everything if o is not surface]
        shoot(stage, os.path.join(work, "color.exr"), size, (0, 0), "color", everything, samples=64)
        shoot(stage, os.path.join(work, "glow.exr"), size, (0, 0), "glow", everything, samples=24)
        for data in ("uvd", "lat"):
            surface.data.materials[0] = mats[data]
            shoot(stage, os.path.join(work, data + ".exr"), size, (0, 0), "data", [surface], holdout=others)
        surface.data.materials[0] = mats["probe"]
        colour = load(os.path.join(work, "color.exr"))
        glow_img = load(os.path.join(work, "glow.exr"))
        glow_img[..., 3] = 1
        uvd = load(os.path.join(work, "uvd.exr"))
        lat = load(os.path.join(work, "lat.exr"))
        for f, c in enumerate(composite(tier, tex, colour, glow_img, uvd, lat, frames)):
            prefix = f"belt-{row + 1}-{f}"
            write_png(os.path.join(out, prefix + "-color.png"), to_png(c))
            files.append(prefix)
        write_png(os.path.join(out, f"frozen-{row + 1}-color.png"), frost(half(solid_alpha(colour)[..., None])[..., 0],
                                                                         seed=row))
        frozen.append(f"frozen-{row + 1}")
    clear(root)
    sheet = FRAME * PX // 2
    return {"parts": {
        "belt": {"files": files, "frame": [sheet, sheet], "shift": [0, 0], "line_length": frames,
                 "passes": ["color"]},
        "frozen": {"files": frozen, "frame": [sheet, sheet], "shift": [0, 0], "line_length": 1, "passes": ["color"]},
    }, "rows": ROWS, "period": PERIOD[tier]}


FAMILY = {"key": KEY, "build": build, "render": render, "icon_view": (40, 50)}


# ---------------------------------------------------------------- preview (outside Blender)

# A belt loop per tier: x right, y down. Belts > < ^ v; I / O underground
# entrance / exit going east; S the top tile of a splitter going west (its
# second tile is below).
LAYOUT = [
    "v<<<S<<<<",
    "v..<S<<.^",
    "v.......^",
    ">>I..O>>^",
]
DIRS = {">": (1, 0), "<": (-1, 0), "^": (0, -1), "v": (0, 1)}  # screen (y down)
NAME = {(1, 0): "east", (-1, 0): "west", (0, -1): "north", (0, 1): "south"}
OPPOSITE = {"east": "west", "west": "east", "north": "south", "south": "north"}
GROUND = (72, 64, 52)
GRAPHICS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "graphics", "entity", "families"))
BUILD_DIR = os.path.normpath(os.path.join(HERE, "..", "build", "families"))


def layout_cells():
    """{(x, y): (kind, direction)}: kind belt, under-in, under-out, splitter, splitter-low."""
    cells = {}
    for y, text in enumerate(LAYOUT):
        for x, ch in enumerate(text):
            if ch in DIRS:
                cells[(x, y)] = ("belt", DIRS[ch])
            elif ch in "IO":
                cells[(x, y)] = ("under-in" if ch == "I" else "under-out", (1, 0))
            elif ch == "S" and (x, y) not in cells:
                cells[(x, y)] = ("splitter", (-1, 0))
                cells[(x, y + 1)] = ("splitter-low", (-1, 0))
    return cells


def belt_pieces(cells):
    """([(x, y, row)] belt sprites, [(x, y, row)] caps), by Factorio's rules."""
    belts, caps = [], []

    def feeds(src, dst):
        c = cells.get(src)
        if not c or c[0] == "under-in":
            return False
        return (src[0] + c[1][0], src[1] + c[1][1]) == dst

    for (x, y), (kind, d) in cells.items():
        back = (x - d[0], y - d[1])
        row = NAME[d]
        fed = feeds(back, (x, y))
        if kind == "belt" and not fed:
            sides = [s for s in ((d[1], -d[0]), (-d[1], d[0])) if feeds((x + s[0], y + s[1]), (x, y))]
            if len(sides) == 1:  # a curve: it comes in on that side
                row = NAME[sides[0]] + "_to_" + NAME[d]
        belts.append((x, y, ROWS.index(row)))
        if row in NAME.values() and not fed and kind != "under-out":
            caps.append((back[0], back[1], ROWS.index("starting_" + OPPOSITE[row])))
        ahead = (x + d[0], y + d[1])
        a = cells.get(ahead)
        takes = a and a[0] != "under-out" and (a[1] == d or (a[0] == "belt" and a[1] != (-d[0], -d[1])))
        if kind != "under-in" and not takes:
            caps.append((ahead[0], ahead[1], ROWS.index("ending_" + NAME[d])))
    return belts, caps


def sheets_of(key):
    path = os.path.join(BUILD_DIR, key, "sheets.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {int(k): v for k, v in json.load(f).items()}


def cell_of(img, part, index, column=None, row=None):
    w, h = part["width"], part["height"]
    if column is None:
        column, row = index % part["line_length"], index // part["line_length"]
    return img.crop((column * w, row * h, (column + 1) * w, (row + 1) * h))


def paste(canvas, cell, cx, cy, shift, mode="normal"):
    """Draws `cell` centred at canvas pixel (cx, cy) + shift (tiles, 64 px)."""
    from PIL import Image
    x = int(round(cx + shift[0] * 64 - cell.size[0] / 2))
    y = int(round(cy + shift[1] * 64 - cell.size[1] / 2))
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    layer.paste(cell, (x, y))
    if mode == "add":
        a = np.asarray(canvas).astype(np.float32)
        g = np.asarray(layer).astype(np.float32)
        a[..., :3] = np.clip(a[..., :3] + g[..., :3] * g[..., 3:] / 255, 0, 255)
        canvas.paste(Image.fromarray(a.astype(np.uint8), "RGBA"))
    else:
        canvas.alpha_composite(layer)


def draw_tier(tier, frame=3, glows=True):
    """The layout of one tier drawn like the game (64 px per tile)."""
    from PIL import Image
    belt_sheet = sheets_of(KEY).get(tier)
    if not belt_sheet:
        return None
    cells = layout_cells()
    w, h = max(len(r) for r in LAYOUT) + 2, len(LAYOUT) + 2
    canvas = Image.new("RGBA", (w * 64, h * 64), GROUND + (255,))

    def centre(x, y):
        return (x + 1.5) * 64, (y + 1.5) * 64

    def img(key, suffix):
        path = os.path.join(GRAPHICS, key, f"{key}-{tier}-{suffix}.png")
        return Image.open(path).convert("RGBA") if os.path.exists(path) else None
    part = belt_sheet["parts"]["belt"]
    sheet, glow = img(KEY, "belt"), img(KEY, "belt-glow")
    per = part["line_length"]  # frames per direction (frame_count is the whole sheet)
    f = frame % per
    belts, caps = belt_pieces(cells)
    order = sorted(belts, key=lambda b: (b[1], b[0])) + sorted(caps, key=lambda b: (b[1], b[0]))
    for x, y, row in order:
        paste(canvas, cell_of(sheet, part, row * per + f), *centre(x, y), part["shift"])
    adds = []
    if glow is not None and glows:  # under the structures (draw_as_glow keeps the sprite order by day)
        for x, y, row in order:
            paste(canvas, cell_of(glow, part, row * per + f), *centre(x, y), part["shift"], "add")
    structures = []  # (sort y, cell, centre, shift, glow?)
    under = sheets_of("underground-belt").get(tier)
    if under:
        sp = under["parts"]["structure"]
        s_img, g_img = img("underground-belt", "structure"), img("underground-belt", "structure-glow")
        for (x, y), (kind, d) in cells.items():
            if kind.startswith("under"):
                side = d if kind == "under-in" else (-d[0], -d[1])  # the hood is on this side
                column = ["north", "east", "south", "west"].index(NAME[side])
                row = 1 if kind == "under-in" else 0
                structures.append((y, cell_of(s_img, sp, 0, column, row), centre(x, y), sp["shift"]))
                if g_img is not None and glows:
                    adds.append((cell_of(g_img, sp, 0, column, row), centre(x, y), sp["shift"]))
    split = sheets_of("splitter").get(tier)
    if split:
        for (x, y), (kind, d) in cells.items():
            if kind == "splitter":
                c = (centre(x, y)[0], centre(x, y)[1] + 32)
                for name, sort in (("patch-west", y - 0.5), ("structure-west", y + 0.5)):
                    sp = split["parts"].get(name)
                    if not sp:
                        continue
                    fi = frame % sp["frame_count"]
                    structures.append((sort, cell_of(img("splitter", name), sp, fi), c, sp["shift"]))
                lp = split["parts"].get("lights-west")
                g_img = img("splitter", "lights-west-glow")
                if lp and g_img is not None and glows:
                    adds.append((cell_of(g_img, lp, 0), c, lp["shift"]))
    for _, cell, c, s in sorted(structures, key=lambda s: s[0]):
        paste(canvas, cell, *c, s)
    for cell, c, s in adds:
        paste(canvas, cell, *c, s, "add")
    return canvas


def preview(path=None, frame=3, zoom_tier=None):
    from PIL import Image, ImageDraw
    tiles = [(t, draw_tier(t, frame)) for t in range(1, 7)]
    tiles = [(t, c) for t, c in tiles if c is not None]
    if not tiles:
        return None
    cw, ch = tiles[0][1].size
    cols = 2
    out = Image.new("RGBA", (cols * cw, ((len(tiles) + cols - 1) // cols) * (ch + 16)), GROUND + (255,))
    d = ImageDraw.Draw(out)
    for k, (t, c) in enumerate(tiles):
        x, y = (k % cols) * cw, (k // cols) * (ch + 16)
        out.alpha_composite(c, (x, y + 16))
        d.text((x + 8, y + 2), f"tier {t}", fill=(235, 230, 220, 255))
    path = path or os.path.join(BUILD_DIR, KEY, "preview.png")
    out.save(path)
    return path


if __name__ == "__main__" and "--preview" in sys.argv:
    i = sys.argv.index("--preview")
    print("preview:", preview(sys.argv[i + 1] if len(sys.argv) > i + 1 else None))
