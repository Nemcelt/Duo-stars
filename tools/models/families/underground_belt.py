"""Underground belt (1x1): the base game's curved hood (look B, chosen by the
owner on 2026-12-27: the flat portal it replaces was too close to the loader,
in the inventory above all). The painted roof is a quarter ellipse, high over
the mouth and diving to the ground on the side where the belt goes under;
riveted bands run along both edges, dark walls end in a pointed foot beside
the mouth. Big chevrons over the whole roof show the way (into the hood for
an entrance, out of it for an exit). The belt itself is the tier's transport
belt animation (prototypes/looks/transport_belt.lua).

The hood turns four ways, so its top may rise above the selection box
(FIT_TOP_FREE in kit.py), as the loader's: folded into the box, the curve was
cut flat. The icon is seen from the side, without any belt, like the base
game's.

Sheets, like the vanilla structure (Sprite4Way sheets, 3x3 tile frames):
column = the side the hood is on (north, east, south, west); rows: exit,
entrance, exit side-loaded, entrance side-loaded (no feet: a belt comes in
from the side; north and south repeat the plain hoods, vanilla leaves them
empty). Back patch (east and west: the foot behind the belt) and front patch
(the front strip) are drawn again around the items, without their shadow;
frost patches for the entrance and the exit. One layer per sprite: the lamps
and conduits are baked into the colour (no glow layer), the shadow too.

Tiers: 1 steel bands; 2 bronze bands; 3 blue lamps on the bands; 4 titanium
bands, green lamps and armour on the walls; 5 gold bands and glowing violet
lines; 6 obsidian, silver bands and cyan chevrons.
"""

import math
import os

import numpy as np

from families import transport_belt as tb

KEY = "underground-belt"
FRAME = 3  # tiles
MOUTH, END = -0.26, 0.42  # model y of the mouth and of the far end (hood towards +y, the canonical north)
HIGH = 0.46  # roof height at the mouth
ROOF = 0.43  # half width of the painted roof
FOOT = -0.45  # tip of the feet
STEPS = 28  # facets along the curve
CHEVRON = {"first": 0.24, "pitch": 0.31, "band": 0.12, "sweep": 0.17, "reach": 0.8}  # along the curve (0 to 1), across
SHADOW = 0.6  # strength of the baked shadow: it falls on the belt
ICON_STRETCH = 1.35  # the icon's height, as tall as the base game draws it


def steps(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


class Roof:
    """The curved roof: at(x, s) with x across (-1..1) and s along the curve
    (0 at the mouth, 1 on the ground), `off` tiles above the surface."""

    def __init__(self):
        angles = np.linspace(0, math.pi / 2, 400)
        y, z = MOUTH + (END - MOUTH) * np.sin(angles), HIGH * np.cos(angles)
        length = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(z)))])
        self.angles, self.along = angles, length / length[-1]

    def at(self, x, s, off=0.0):
        from mathutils import Vector
        a = float(np.interp(s, self.along, self.angles))
        depth = END - MOUTH
        normal = Vector((0, math.sin(a) / depth, math.cos(a) / HIGH)).normalized()
        return Vector((x * ROOF, MOUTH + depth * math.sin(a), HIGH * math.cos(a))) + normal * off

    def plate(self, xs, along, mat, low, high, bevel=0.0):
        """A plate lying on the roof: `along`(x) gives its rows at x; it is
        `low` to `high` tiles above the surface."""
        import bmesh
        bm = bmesh.new()
        top = [[bm.verts.new(self.at(x, s, high)) for s in along(x)] for x in xs]
        under = [[bm.verts.new(self.at(x, s, low)) for s in along(x)] for x in xs]
        ni, nj = len(top), len(top[0])
        for i in range(ni - 1):
            for j in range(nj - 1):
                bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
                bm.faces.new((under[i][j], under[i][j + 1], under[i + 1][j + 1], under[i + 1][j]))
            for j in (0, nj - 1):
                bm.faces.new((top[i][j], under[i][j], under[i + 1][j], top[i + 1][j]))
        for j in range(nj - 1):
            for i in (0, ni - 1):
                bm.faces.new((top[i][j], top[i][j + 1], under[i][j + 1], under[i][j]))
        return tb.obj_from_bmesh(bm, "plate", mat, bevel, True)


def slab(outline, x0, x1, mat, bevel=0.006):
    """A plate standing along the belt: `outline` [(y, z)], from x0 to x1."""
    import bmesh
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in outline]
    b = [bm.verts.new((x1, y, z)) for y, z in outline]
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    return tb.obj_from_bmesh(bm, "slab", mat, bevel)


def build_hood(m, arrows=1, skirts=True):
    """The hood with its hood side north (+y); arrows: +1 north, -1 south;
    skirts: the pointed feet beside the mouth."""
    _, kit = tb.bl()
    material = kit.H["material"]
    p, t = m.p, m.tier
    roof = Roof()
    paint = material(f"hood_paint_{t}", kit.TIER_PAINT[t], 0.25, 0.45, noise=0.4)
    mark = p["conduit"] if t == 6 else material("hood_mark", (0.075, 0.078, 0.085), 0.2, 0.6, noise=0.25)
    metal = p["trim"]
    whole = steps(0, 1, STEPS)

    roof.plate(steps(-1, 1, 8), lambda x: whole, paint, -0.03, 0.0)
    c = CHEVRON
    for k in range(3):
        def along(x, middle=c["first"] + k * c["pitch"]):
            s = middle + arrows * c["sweep"] * (0.5 - abs(x) / c["reach"])
            return [min(0.985, max(0.03, q)) for q in steps(s - c["band"] / 2, s + c["band"] / 2, 6)]
        roof.plate(steps(-c["reach"], c["reach"], 24), along, mark, -0.004, 0.009 if t == 6 else 0.006)

    # dark inside, seen through the mouth
    inner = [(q.y, max(0.0, q.z)) for q in (roof.at(0, s, -0.05) for s in steps(0.12, 0.9, 12))]
    slab([(inner[0][0], 0.0)] + inner + [(inner[-1][0], 0.0)], -0.39, 0.39, p["black"], 0)

    curve = [(q.y, max(0.0, q.z - 0.02)) for q in (roof.at(0, s) for s in whole)]
    foot = [(FOOT, 0.0), (FOOT, 0.03)] if skirts else [(MOUTH, 0.0)]
    for sx in (-1, 1):
        slab(foot + curve, sx * 0.39, sx * 0.432, p["dark_steel"])
        # riveted band along the edge of the roof
        roof.plate(steps(*sorted((sx * 0.81, sx * 1.045)), 3), lambda x: whole, metal, -0.06, 0.028, 0.008)
        for s in (0.08, 0.3, 0.52, 0.74, 0.93):
            m.sphere(0.022, tuple(roof.at(sx * 0.925, s, 0.032)), metal)
    # hem of the mouth
    roof.plate(steps(-0.86, 0.86, 8), lambda x: steps(0, 0.045, 2), metal, -0.04, 0.012, 0.004)
    m.point("light", (0, MOUTH, HIGH))

    # tier equipment: it follows the curve and never hides the chevrons
    for sx in (-1, 1):
        if t in (3, 4):  # lamps on the bands
            for s in (0.19, 0.63):
                m.sphere(0.034, tuple(roof.at(sx * 0.925, s, 0.03)), p["light"])
        if t >= 4:  # armour on the walls
            slab([(MOUTH + 0.06, 0.05), (MOUTH + 0.06, HIGH * 0.72), (MOUTH + 0.26, HIGH * 0.66), (MOUTH + 0.42, 0.05)],
                 sx * 0.43, sx * 0.446, p["silver"] if t == 6 else p["titanium"], 0.004)
        if t >= 5:  # glowing line along each band
            m.pipe_path([tuple(roof.at(sx * 0.79, s, 0.012)) for s in steps(0.05, 0.97, 14)], 0.015, p["conduit"])


def build(m):
    """The icon: an entrance seen from its side, as in the base game."""
    build_hood(m, arrows=1)
    m.root.scale = (1, 1, ICON_STRETCH)


def variants():
    """(row, column index, arrows, skirts) of every hood in the sheet."""
    out = []
    for row, (kind, side) in enumerate((("out", False), ("in", False), ("out", True), ("in", True))):
        for c in range(4):
            out.append((row, c, 1 if kind == "in" else -1, not (side and c in (1, 3))))
    return out


def render(stage, m):
    bpy, kit = tb.bl()
    out = stage.out
    root = stage.root
    root.scale = (1, 1, 1)  # build() stretches it for the icon
    work = os.path.join(out, "work")
    os.makedirs(work, exist_ok=True)
    px = tb.PX
    size = (FRAME * px, FRAME * px)
    cache = {}
    files = {}
    for row, c, arrows, skirts in variants():
        key = (c, arrows, skirts)
        prefix = f"hood-{c}-{'in' if arrows > 0 else 'out'}{'' if skirts else '-side'}"
        files[(row, c)] = prefix
        if key in cache:
            continue
        cache[key] = prefix
        tb.clear(root)
        with m.under(root):
            build_hood(m, arrows, skirts)
        root.rotation_euler = (0, 0, -c * math.pi / 2)
        everything = stage.meshes()
        tb.shoot(stage, os.path.join(work, "color.exr"), size, (0, 0), "color", everything, samples=96)
        tb.shoot(stage, os.path.join(work, "body.exr"), size, (0, 0), "color", everything, samples=48, ground=False)
        tb.shoot(stage, os.path.join(work, "glow.exr"), size, (0, 0), "glow", everything, samples=32)
        colour = tb.load(os.path.join(work, "color.exr"))
        glow = tb.load(os.path.join(work, "glow.exr"))
        body = tb.load(os.path.join(work, "body.exr"))[..., 3:4]  # the hood without its shadow
        colour[..., 3:4] = np.minimum(body + (colour[..., 3:4] - body).clip(0) * SHADOW, 1)
        # one layer per hood: the lamps and conduits baked into the colour
        colour[..., :3] += tb.EMISSION * glow[..., :3] * np.clip(colour[..., 3:4], 0, 1)
        tb.write_png(os.path.join(out, prefix + "-color.png"), tb.to_png(tb.half(colour)))
        if skirts:  # patches and frost from the plain hoods
            solid = tb.half(body)[..., 0]
            tb.write_png(os.path.join(out, f"frozen-{c}-{'in' if arrows > 0 else 'out'}-color.png"),
                         tb.frost(solid, seed=20 + c + (arrows > 0) * 4))
            if arrows > 0:
                patches(out, c, tb.half(colour * body))
    root.rotation_euler = (0, 0, 0)
    tb.clear(root)
    sheet = FRAME * px // 2
    common = {"frame": [sheet, sheet], "shift": [0, 0], "line_length": 4}
    return {"parts": {
        "structure": dict(common, files=[files[(r, c)] for r in range(4) for c in range(4)], passes=["color"]),
        "back": dict(common, files=[f"back-{c}" for c in range(4)], passes=["color"]),
        "front": dict(common, files=[f"front-{c}" for c in range(4)], passes=["color"]),
        "frozen": dict(common, files=[f"frozen-{c}-{k}" for k in ("out", "in") for c in range(4)], passes=["color"]),
    }}


def patches(out, c, colour):
    """Back and front patches of column c: the parts of the hood drawn again
    around the items (screen tiles from the frame centre)."""
    h, w = colour.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    sx = (xs + 0.5) / 64 - FRAME / 2
    sy = (ys + 0.5) / 64 - FRAME / 2
    front = (sy > 0.3).astype(np.float32)
    back = np.zeros_like(front)
    if c in (1, 3):  # east / west: the foot behind the belt, beside the mouth
        side = sx if c == 3 else -sx
        back = ((side > -MOUTH) & (sy < -0.3)).astype(np.float32)
    for name, mask in (("back", back), ("front", front)):
        tb.write_png(os.path.join(out, f"{name}-{c}-color.png"), tb.to_png(colour * mask[..., None]))


FAMILY = {"key": KEY, "build": build, "render": render, "icon_view": (-86, 56)}
