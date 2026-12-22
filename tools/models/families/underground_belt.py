"""Underground belt (1x1): a tunnel portal over the belt. Its sloped roof
dives toward the side where the belt goes underground; the mouth, framed by
a hazard-striped lintel, opens on the other side, guide skirts leading the
belt into it. Painted arrows on the roof show the way (into the hood for an
entrance, out of it for an exit). The belt itself is the tier's transport
belt animation (prototypes/looks/transport_belt.lua).

Sheets, like the vanilla structure (Sprite4Way sheets, 3x3 tile frames):
column = the side the hood is on (north, east, south, west); rows: exit,
entrance, exit side-loaded, entrance side-loaded (no skirts: a belt comes in
from the side; north and south repeat the plain hoods, vanilla leaves them
empty). Back patch (east and west: the back top corner of the mouth) and
front patch (the front strip) are drawn again over the items; frost patches
for the entrance and the exit. One layer per sprite: the lamps and conduits
are baked into the colour (no glow layer).

Tiers: 1 steel and amber; 2 bronze straps and rivets; 3 sight ports and blue
lamps on the lintel; 4 titanium armour on the walls, fins on the roof;
5 gold trims and glowing violet conduits; 6 cryonite crystals and a cyan core.
"""

import math
import os

import numpy as np

from families import transport_belt as tb

KEY = "underground-belt"
FRAME = 3  # tiles
COLUMNS = ("north", "east", "south", "west")
MOUTH = -0.12  # model y of the mouth (hood towards +y, the canonical north)
HIGH, LOW = 0.28, 0.03  # roof height at the mouth and at the far end: it dives into the ground
END = 0.4


def roof_z(y):
    return HIGH - (y - MOUTH) * (HIGH - LOW) / (END - MOUTH)


def build_hood(m, arrows=1, skirts=True):
    """The hood with its hood side north (+y); arrows: +1 north, -1 south."""
    from mathutils import Matrix
    p, t = m.p, m.tier
    slope = math.atan2(-(HIGH - LOW), END - MOUTH)
    length = math.hypot(END - MOUTH, HIGH - LOW)
    mid_y = (MOUTH + END) / 2
    # side walls: a wedge each (prism in the y-z plane, extruded across x)
    import bmesh
    for sx in (-1, 1):
        bm = bmesh.new()
        outline = [(MOUTH, 0), (END, 0), (END, LOW - 0.01), (MOUTH, HIGH - 0.02)]
        for x0, x1 in ((0.40, 0.49),):
            a = [bm.verts.new((sx * x0, y, z)) for y, z in outline]
            b = [bm.verts.new((sx * x1, y, z)) for y, z in outline]
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new((a[i], a[j], b[j], b[i]))
            bm.faces.new(a)
            bm.faces.new(list(reversed(b)))
        tb.obj_from_bmesh(bm, "wall", p["frame"], 0.008)
        # painted panel on the outer face
        bm = bmesh.new()
        inner = [(MOUTH + 0.06, 0.05), (END - 0.17, 0.05), (END - 0.17, 0.09), (MOUTH + 0.06, HIGH - 0.09)]
        a = [bm.verts.new((sx * 0.49, y, z)) for y, z in inner]
        b = [bm.verts.new((sx * 0.5, y, z)) for y, z in inner]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(a)
        bm.faces.new(list(reversed(b)))
        tb.obj_from_bmesh(bm, "panel", p["paint"], 0.004)
    # roof: painted plate on the slope, steel rims along its edges
    tilt = (slope, 0, 0)
    m.box((0.96, length + 0.02, 0.035), (0, mid_y, (HIGH + LOW) / 2), p["paint"], 0.01, rotation=tilt)
    for sx in (-1, 1):
        m.box((0.06, length + 0.04, 0.05), (sx * 0.465, mid_y, (HIGH + LOW) / 2 + 0.01), p["frame"], 0.01,
              rotation=tilt)
    # arrows on the roof: dark chevrons pointing along `arrows`
    for c in (MOUTH + 0.17, MOUTH + 0.37):
        for side in (-1, 1):
            # an arm from the apex back and outward, lying on the roof
            ax, ay = 0.0, c + arrows * 0.07
            bx, by = side * 0.2, c - arrows * 0.07
            yaw = math.atan2(by - ay, bx - ax)
            cy = (ay + by) / 2
            rot = (Matrix.Rotation(slope, 4, "X") @ Matrix.Rotation(yaw, 4, "Z")).to_euler()
            m.box((math.hypot(bx - ax, by - ay) + 0.04, 0.05, 0.01), ((ax + bx) / 2, cy, roof_z(cy) + 0.021),
                  p["dark_steel"], 0.004, rotation=tuple(rot))
    # far end plate where the belt goes under
    m.box((0.98, 0.05, LOW + 0.02), (0, END - 0.01, (LOW + 0.02) / 2), p["dark_steel"], 0.01)
    # dark inside: the tunnel
    m.box((0.8, 0.1, HIGH - 0.08), (0, MOUTH + 0.07, (HIGH - 0.08) / 2), p["black"], 0)
    # the portal: lintel with hazard stripes, posts
    m.box((1.0, 0.09, 0.1), (0, MOUTH - 0.01, HIGH - 0.02), p["frame"], 0.012)
    m.box((0.78, 0.02, 0.06), (0, MOUTH - 0.06, HIGH - 0.02), p["hazard"], 0.004)
    for sx in (-1, 1):
        m.box((0.1, 0.1, HIGH), (sx * 0.45, MOUTH - 0.01, HIGH / 2), p["frame"], 0.012)
        m.box((0.104, 0.104, 0.03), (sx * 0.45, MOUTH - 0.01, 0.04), p["dark_steel"], 0.006)
    # guide skirts leading into the mouth
    if skirts:
        for sx in (-1, 1):
            m.box((0.085, MOUTH + 0.5, 0.13), (sx * 0.445, (MOUTH - 0.5) / 2, 0.065), p["frame"], 0.01)
            m.box((0.07, MOUTH + 0.5, 0.02), (sx * 0.445, (MOUTH - 0.5) / 2, 0.135), p["paint"], 0.005)
    m.point("light", (0, MOUTH - 0.06, HIGH + 0.05))

    # tier equipment
    if t >= 2:  # bronze straps over the roof and down the walls, rivets on the lintel
        for k in (0.25, 0.7):
            yc = MOUTH + k * (END - MOUTH)
            m.box((1.0, 0.05, 0.03), (0, yc, roof_z(yc) + 0.02), p["trim"], 0.008, rotation=tilt)
            for sx in (-1, 1):
                m.box((0.03, 0.05, roof_z(yc)), (sx * 0.5, yc, roof_z(yc) / 2), p["trim"], 0.006)
        m.rivets((-0.4, MOUTH - 0.065, HIGH + 0.02), (0.4, MOUTH - 0.065, HIGH + 0.02), 7, (0, -1, 0), r=0.012)
    if t >= 3:  # sight ports on the walls, lamps on the lintel
        for sx in (-1, 1):
            m.sight_port((sx * 0.5, MOUTH + 0.14, 0.11), r=0.035, facing=(sx, 0, 0))
        for x in (-0.3, 0.3):
            m.cyl(0.03, 0.02, (x, MOUTH - 0.065, HIGH - 0.02), p["dark_steel"], axis="y", vertices=16)
            m.sphere(0.022, (x, MOUTH - 0.075, HIGH - 0.02), p["light"], scale=(1, 0.6, 1))
    if t >= 4:  # titanium armour on the walls, fins on the roof's low end
        for sx in (-1, 1):
            m.box((0.02, 0.2, 0.08), (sx * 0.505, MOUTH + 0.26, 0.08), p["titanium"], 0.006)
        for k in range(4):
            x = -0.27 + 0.18 * k
            yc = END - 0.12
            m.box((0.025, 0.16, 0.06), (x, yc, roof_z(yc) + 0.04), p["frame"], 0.004, rotation=tilt)
    if t >= 5:  # gold trim along the roof edges, glowing conduits on the walls
        for sx in (-1, 1):
            m.box((0.02, length, 0.018), (sx * 0.43, mid_y, (HIGH + LOW) / 2 + 0.04), p["gold"], 0.004,
                  rotation=tilt)
            m.conduits([[(sx * 0.495, MOUTH + 0.05, 0.08), (sx * 0.495, END - 0.06, 0.08)],
                        [(sx * 0.495, MOUTH + 0.05, 0.08), (sx * 0.495, MOUTH + 0.05, HIGH - 0.1)]], r=0.014)
        m.box((0.82, 0.015, 0.015), (0, MOUTH - 0.065, HIGH + 0.03), p["gold"], 0.003)
    if t >= 6:  # crystals on the roof, a cyan core over the mouth
        for sx in (-1, 1):
            yc = END - 0.2
            m.crystals((sx * 0.3, yc, roof_z(yc) + 0.02), count=3, size=0.14, seed=7 + sx)
        m.core((0, MOUTH - 0.02, HIGH + 0.08), r=0.05)


def build(m):
    """The icon: an entrance seen from its mouth side."""
    build_hood(m, arrows=1)
    tb.icon_belt(m, tb.line((0, -0.5), (0, 1)))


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
        tb.shoot(stage, os.path.join(work, "glow.exr"), size, (0, 0), "glow", everything, samples=32)
        colour = tb.load(os.path.join(work, "color.exr"))
        glow = tb.load(os.path.join(work, "glow.exr"))
        # one layer per hood: the lamps and conduits baked into the colour
        colour[..., :3] += tb.EMISSION * glow[..., :3] * np.clip(colour[..., 3:4], 0, 1)
        tb.write_png(os.path.join(out, prefix + "-color.png"), tb.to_png(tb.half(colour)))
        if skirts:  # patches and frost from the plain hoods
            solid = tb.half(tb.solid_alpha(colour)[..., None])[..., 0]
            tb.write_png(os.path.join(out, f"frozen-{c}-{'in' if arrows > 0 else 'out'}-color.png"),
                         tb.frost(solid, seed=20 + c + (arrows > 0) * 4))
            if arrows > 0:
                patches(out, c, tb.half(colour))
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
    over the items (screen tiles from the frame centre)."""
    h, w = colour.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    sx = (xs + 0.5) / 64 - FRAME / 2
    sy = (ys + 0.5) / 64 - FRAME / 2
    front = (sy > 0.3).astype(np.float32)
    if c in (1, 3):  # east / west: the mouth is at x = -/+ 0.12, its back top corner
        mx = -MOUTH if c == 3 else MOUTH
        back = ((np.abs(sx - mx) < 0.1) & (sy < 0.0) & (sy > -0.75)).astype(np.float32)
    else:
        back = np.zeros_like(front)
    for name, mask in (("back", back), ("front", front)):
        tb.write_png(os.path.join(out, f"{name}-{c}-color.png"), tb.to_png(colour * mask[..., None]))


FAMILY = {"key": KEY, "build": build, "render": render, "icon_view": (25, 45)}
