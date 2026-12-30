"""Stone wall (1x1): a precast concrete barrier with sloped faces, a dark
steel cap along the top, and the tier's colour in a wide band on the slope and
an edge around the cap (the tier must read at a glance, whatever way the wall
runs: owner's request, look B of tmp/maquette-murs-bande.html). The wall has
one section everywhere (no posts): each picture of the prototype is the core
of the tile with the arms toward its connected neighbours (left, right, down:
the wall above draws its own arm down, to the centre of this tile).

The game draws the wall below a north-south run over the end of its arm, so
the top of the wall is one uniform surface, and whatever stands above it sits
outside the core of the tile below. Variations change the stains and chips.

Tiers: 1 concrete and steel cap; 2 bronze clamps over the
joints; 3 reflectors glowing on the slope; 4 titanium kick plates at the foot;
5 a gold edge under the cap; 6 cryonite crystals over the joints.

Renders <picture>-<variation>-<pass>.png, the patches toward water and
gates in 4 directions, and the circuit diodes (green, red) in 4 directions.
The gate (families/gate.py) uses the same section.
"""

import math
import random

from families import gun_turret as turret

try:
    import bmesh
    import bpy
except ImportError:  # the preview runs outside Blender
    bmesh = bpy = None

kit = turret.kit
TOP = 0.55  # top of the concrete; the cap rises 0.03 above it
OV = 0.01  # the W/E arms reach past the tile edge, under the neighbour's
# picture: (arms, variations); arms among "W", "E", "S"
PICTURES = {
    "single": ((), 2),
    "straight_vertical": (("S",), 2),
    "straight_horizontal": (("W", "E"), 4),
    "corner_right_down": (("E", "S"), 2),
    "corner_left_down": (("W", "S"), 2),
    "t_up": (("W", "E", "S"), 2),
    "ending_right": (("E",), 2),
    "ending_left": (("W",), 2),
}
FILLING = 2
# The tier's colour, brighter than TIER_PAINT: the front turns its back to the
# sun. Tier 6 keeps its obsidian band and takes a silver edge.
BRIGHT = {1: (0.95, 0.52, 0.02), 2: (0.75, 0.03, 0.02), 3: (0.03, 0.17, 0.85), 4: (0.03, 0.50, 0.08),
          5: (0.45, 0.05, 0.75), 6: (0.80, 0.82, 0.86)}
EDGE = 0.05  # width of the coloured edge on the cap
DIRS4 = ("N", "E", "S", "W")
ARM = {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}


def half(z):
    """Half width of the concrete on its upper slope at height z."""
    return 0.25 - 0.1 / 0.45 * (z - 0.1)


# ---------------------------------------------------------------- section

def materials(m):
    p, material = m.p, kit.H["material"]
    p["precast"] = material("fam_wall_precast", (0.58, 0.57, 0.54), 0.0, 0.9, noise=0.18)
    # a little light of their own keeps the hue in the shade
    colour = BRIGHT[m.tier]
    p["band"] = material("fam_wall_band", colour, 0.0, 0.45, emit=(colour, 0.35)) if m.tier < 6 else p["paint"]
    p["edge"] = material("fam_wall_edge", colour, 0.0, 0.45, emit=(colour, 0.15))
    p["precast_dark"] = material("fam_wall_precast_dark", (0.36, 0.35, 0.33), 0.0, 0.95, noise=0.3)
    p["diode_green"] = material("fam_diode_green", (0.05, 0.2, 0.05), 0.0, 0.3, glow=(0.3, 1.0, 0.35),
                                cold=(0.05, 0.15, 0.05))
    p["diode_red"] = material("fam_diode_red", (0.2, 0.05, 0.05), 0.0, 0.3, glow=(1.0, 0.25, 0.2),
                              cold=(0.15, 0.05, 0.05))


def world_noise():
    """Noise textures read world positions: the arm running through the core
    of a piece shares its faces' texture (no seam where they overlap)."""
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        for node in list(nodes):
            if node.type == "TEX_NOISE" and not node.inputs["Vector"].is_linked:
                geo = nodes.new("ShaderNodeNewGeometry")
                links.new(geo.outputs["Position"], node.inputs["Vector"])


def layers(m, band=True):
    """The section: [(profile, material)], a profile being [(half width, z)]
    from the foot up; without the tier's `band` for a part of no tier."""
    p = m.p
    layers = [
        ([(0.27, 0.0), (0.25, 0.1), (half(TOP), TOP)], p["precast"]),
        ([(half(TOP) + 0.012, TOP - 0.01), (half(TOP) + 0.012, TOP + 0.03)], p["dark_steel"]),
    ]
    if band:
        layers.append(([(half(0.2) + 0.006, 0.2), (half(0.42) + 0.006, 0.42)], p["band"]))
    if m.tier >= 4:  # titanium kick plates at the foot
        layers.append(([(0.275, 0.015), (0.255, 0.1)], p["titanium"]))
    if m.tier >= 5:  # a gold edge under the cap
        h = half(TOP) + 0.017
        layers.append(([(h, TOP - 0.02), (h, TOP - 0.004)], p["gold"]))
    return layers


def _polygon(profile):
    return [(h, z) for h, z in profile] + [(-h, z) for h, z in reversed(profile)]


def _mesh(name, build):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    build(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def extrude(profile, axis, a, b, mat, at=(0.0, 0.0)):
    """The section `profile` extruded along `axis` ("x" or "y") from a to b,
    centred across at `at`. No bevel: the ends meet the neighbour's."""
    poly = _polygon(profile)

    def build(bm):
        ends = []
        for t in (a, b):
            ends.append([bm.verts.new((t, at[1] + u, z) if axis == "x" else (at[0] + u, t, z)) for u, z in poly])
        n = len(poly)
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((ends[0][k], ends[0][j], ends[1][j], ends[1][k]))
        bm.faces.new(ends[0])
        bm.faces.new(list(reversed(ends[1])))
    return kit.H["finish"](_mesh("wall", build), mat)


def loft(profile, mat, at=(0.0, 0.0), grow=0.0):
    """A square block with the section `profile` on its four sides (the core
    where arms meet); `grow` widens it on every side."""
    def build(bm):
        rings = []
        for h, z in profile:
            h += grow
            rings.append([bm.verts.new((at[0] + sx * h, at[1] + sy * h, z))
                          for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for lo, up in zip(rings, rings[1:]):
            for k in range(4):
                j = (k + 1) % 4
                bm.faces.new((lo[k], lo[j], up[j], up[k]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return kit.H["finish"](_mesh("wall-core", build), mat)


def arm_span(side, reach=None):
    """(axis, a, b) of the arm toward `side`: to the tile edge (W, E, N) or
    to the centre of the tile below (S, whose core covers the end)."""
    if side == "W":
        return "x", -(reach or 0.5 + OV), 0.0
    if side == "E":
        return "x", 0.0, reach or 0.5 + OV
    if side == "N":
        return "y", 0.0, reach or 0.5 + OV
    return "y", -(reach or 1.0), 0.0


def section(m, arms, core=True, reach=None):
    for profile, mat in layers(m):
        if core:
            loft(profile, mat)
        for side in arms:
            axis, a, b = arm_span(side, reach)
            extrude(profile, axis, a, b, mat)
    edge(m, arms, core, reach)


def edge(m, arms, core=True, reach=None):
    """The tier's colour along the front and the sides of the cap: a coloured
    plate, and the dark steel over all but its border. None at the back, where
    the wall above would cut it into rungs."""
    outer = half(TOP) + 0.02
    inner, z = outer - EDGE, TOP + 0.03

    def plate(x0, x1, y0, y1, up, mat):
        m.box((x1 - x0, y1 - y0, 0.012), ((x0 + x1) / 2, (y0 + y1) / 2, z + up), mat, 0)

    spans = [(None, 0, 0)] if core else []
    spans += [(side, *arm_span(side, reach)[1:]) for side in arms]
    for side, a, b in spans:
        if side is None:
            coloured, dark = (-outer, outer, -outer, outer), (-inner, inner, -inner, outer)
        elif side in "WE":
            coloured, dark = (a, b, -outer, outer), (a, b, -inner, outer)
        else:
            coloured, dark = (-outer, outer, a, b), (-inner, inner, a, b)
        plate(*coloured, 0.0, m.p["edge"])
        plate(*dark, 0.004, m.p["dark_steel"])


# ---------------------------------------------------------------- pieces

def fronts(arms):
    """x of the features on the front face: the centre and the quarter points
    of the W/E arms (the S arm's face looks east and west)."""
    out = []
    if not arms or "W" in arms or "E" in arms:
        out.append(0.0)
    out += [-0.25 for s in arms if s == "W"] + [0.25 for s in arms if s == "E"]
    return out


def joints(arms):
    """Joints over which a piece draws a clamp: its east edge and the edge
    toward the tile below (each joint is drawn once)."""
    out = []
    if "E" in arms:
        out.append((0.5, 0.0, True))
    if "S" in arms:
        out.append((0.0, -0.5, False))
    return out


def piece(m, name, arms, seed):
    group = m.empty(name)
    rnd = random.Random(seed)
    p, t = m.p, m.tier
    with m.under(group):
        section(m, arms)
        for x in fronts(arms):  # drain slots at the foot
            m.box((0.1, 0.02, 0.04), (x, -0.262, 0.035), p["black"], 0.004)
        for _ in range(rnd.randint(1, 3)):  # stains and chips on the face
            x = rnd.uniform(-0.45, 0.45) if ("W" in arms and "E" in arms) else rnd.uniform(-0.12, 0.12)
            z = rnd.uniform(0.14, 0.45)
            m.box((rnd.uniform(0.03, 0.09), 0.01, rnd.uniform(0.02, 0.06)), (x, -half(z) - 0.002, z),
                  p["precast_dark"], 0.004, rotation=(math.radians(-13), 0, rnd.uniform(-0.2, 0.2)))
        if t >= 2:  # bronze clamps over the joints
            for x, y, along in joints(arms):
                size = (0.12, 0.22, 0.04) if along else (0.22, 0.12, 0.04)
                m.box(size, (x, y, TOP + 0.04), p["trim"], 0.008)
        if t >= 3:  # reflectors on the slope
            for x in fronts(arms):
                z = 0.47
                m.box((0.07, 0.03, 0.03), (x, -half(z) - 0.004, z), p["light"], 0.005,
                      rotation=(math.radians(-13), 0, 0))
        if t >= 6:
            for x, y, along in joints(arms) + ([] if arms else [(0.0, 0.0, True)]):
                m.crystals((x, y, TOP + 0.03), count=3, size=0.12, seed=rnd.randint(0, 99))
    return group


def build(m):
    """Icons: a straight stretch of wall."""
    materials(m)
    icon = m.empty("icon")
    with m.under(icon):
        for x in (-1, 0, 1):
            group = piece(m, f"icon-{x}", ("W", "E"), 100 + x)
            group.parent = icon
            group.location = (x, 0, 0)
    world_noise()
    m.wall = {"icon": icon}


def render(stage, m):
    icon = kit.descendants(m.wall["icon"])
    for obj in icon:
        obj.hide_render = True
    parts = {}
    margin, shade_margin = kit.MARGIN, kit.MARGIN + 10

    def frame(groups, shadow=False, glow=False):
        bounds = None
        for group in groups:
            pts = turret.group_points(group)
            bounds = kit.union(bounds, turret.screen_bounds(pts, group, shadow))
        return kit.fit(bounds, shade_margin if shadow else (kit.GLOW_MARGIN if glow else margin))

    def sheet(name, groups, files, line, shade=True, glow=True):
        """Colour (and glow) of every group in one sheet; the shadow of the first."""
        world_noise()
        meshes = [kit.descendants(g) for g in groups]
        lit = glow and any(turret.glows(ms) for ms in meshes)
        fr = frame(groups, glow=lit)
        passes = ["color", "glow"] if lit else ["color"]
        for meshes_k, file in zip(meshes, files):
            for render_pass in passes:
                stage.shoot(f"{file}-{render_pass}", fr, render_pass, meshes_k)
        parts[name] = turret.part(files, fr, passes, line)
        if shade:
            sh = frame(groups[:1], shadow=True)
            stage.shoot(f"{files[0]}-shadow", sh, "shadow", meshes[0])
            parts[name + "-shade"] = turret.part(files[:1], sh, ["shadow"])

    seed = 1
    for name, (arms, count) in PICTURES.items():
        groups = []
        for v in range(count):
            groups.append(piece(m, f"{name}-{v}", arms, seed))
            seed += 1
        sheet(name, groups, [f"{name}-{v}" for v in range(count)], count)

    # filling: the top between four walls of a 2x2 block, drawn at its centre
    groups = []
    for v in range(FILLING):
        group = m.empty(f"filling-{v}")
        with m.under(group):
            for profile, mat in layers(m, band=False):
                loft([(0.5, z) for _, z in profile], mat)
        groups.append(group)
    sheet("filling", groups, [f"filling-{v}" for v in range(FILLING)], FILLING, shade=False, glow=False)

    # patches toward water (the wall runs onto the bank, on a concrete apron)
    # and toward a gate (the arm to the gate's tile), N, E, S, W
    groups = []
    for side in DIRS4:
        group = m.empty(f"water-{side}")
        with m.under(group):
            section(m, (side,), core=False, reach=0.98 if side == "S" else 0.75)
            dx, dy = ARM[side]
            m.box((0.66, 0.66, 0.04), (dx * 0.62, dy * 0.62, 0.02), m.p["concrete"], 0.015)
        groups.append(group)
    sheet("water", groups, [f"water-{side}" for side in DIRS4], 4, shade=False)
    parts["water-shade"] = shade_row(stage, groups, "water", frame)
    groups = []
    for side in DIRS4:
        group = m.empty(f"gate-{side}")
        with m.under(group):
            section(m, (side,), core=False)
        groups.append(group)
    sheet("gate", groups, [f"gate-{side}" for side in DIRS4], 4, shade=False)
    parts["gate-shade"] = shade_row(stage, groups, "gate", frame)

    # circuit diodes on the cap, toward each side
    single = kit.descendants(stage.scene.objects["single-0"])
    for colour in ("green", "red"):
        groups = []
        for side in DIRS4:
            group = m.empty(f"diode-{colour}-{side}")
            dx, dy = ARM[side]
            with m.under(group):
                m.cyl(0.04, 0.025, (dx * 0.1, dy * 0.1, TOP + 0.04), m.p[f"diode_{colour}"], vertices=16)
            groups.append(group)
        fr = frame(groups, glow=True)
        files = [f"diode-{colour}-{side}" for side in DIRS4]
        for group, file in zip(groups, files):
            stage.shoot(f"{file}-glow", fr, "glow", kit.descendants(group), holdout=single)
        parts[f"diode-{colour}"] = turret.part(files, fr, ["glow"], 4)
    return {"parts": parts, "pictures": {k: v[1] for k, v in PICTURES.items()}}


def shade_row(stage, groups, name, frame):
    """Shadows of the 4 directions of a patch, one sheet."""
    sh = None
    for group in groups:
        sh = kit.union(sh, extent_of(group))
    fr = kit.fit(sh, kit.MARGIN + 10)
    for group, side in zip(groups, DIRS4):
        stage.shoot(f"{name}-{side}-shadow", fr, "shadow", kit.descendants(group))
    return turret.part([f"{name}-{side}" for side in DIRS4], fr, ["shadow"], 4)


def extent_of(group):
    return turret.screen_bounds(turret.group_points(group), group, True)


FAMILY = {"key": "stone-wall", "build": build, "render": render, "icon_view": (0, 50)}


# ---------------------------------------------------------------- preview (no Blender)

ENCLOSURE = [
    "#######",
    "#.....#",
    "#.##..#",
    "#.##...",
    "#.....#",
    "####.##",
]


def draw_enclosure(key, tier, info):
    """A small enclosure (with a gap and a 2x2 block) drawn like the game."""
    cells = {(x, y) for y, row in enumerate(ENCLOSURE) for x, c in enumerate(row) if c == "#"}
    parts = info["parts"]
    rows, cols = len(ENCLOSURE), len(ENCLOSURE[0])
    c = turret.Canvas(cols * 64 + 96, rows * 64 + 128, (64, 80))
    rnd = random.Random(tier)

    def name_of(x, y):
        left, right, down = (x - 1, y) in cells, (x + 1, y) in cells, (x, y + 1) in cells
        for name, (arms, _) in PICTURES.items():
            if set(arms) == {s for s, on in (("W", left), ("E", right), ("S", down)) if on}:
                return name

    chosen = {xy: (name_of(*xy), rnd.randrange(PICTURES[name_of(*xy)][1])) for xy in cells}
    for (x, y), (name, _) in chosen.items():
        entry = parts[name + "-shade"]
        c.shadow(turret.cell(key, tier, name + "-shade", entry, 0, "shadow"), entry["shift"], (x, y))
    c.flush()
    for (x, y), (name, v) in sorted(chosen.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        entry = parts[name]
        c.sprite(turret.cell(key, tier, name, entry, v), entry["shift"], (x, y))
        if "glow" in entry["passes"]:
            c.glow(turret.cell(key, tier, name, entry, v, "glow"), entry["shift"], (x, y))
        if {(x + 1, y), (x, y + 1), (x + 1, y + 1)} <= cells:
            entry = parts["filling"]
            c.sprite(turret.cell(key, tier, "filling", entry, rnd.randrange(FILLING)), entry["shift"],
                     (x + 0.5, y + 0.5))
    return c.image()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, turret.HERE)
    print("preview:", turret.preview("stone-wall", draw=draw_enclosure))
