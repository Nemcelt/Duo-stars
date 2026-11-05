"""Stone wall (1x1): cast stone posts with a steel cap, joined by panels of
stone blocks under a steel rail. Each picture of the prototype is a post with
the arms toward its connected neighbours (left, right, down: the wall above
draws its own arm down); variations change the block seams and the wear.

Tiers: 1 stone and steel; 2 bronze bands on the posts and rivets on the rail;
3 arrow slits glowing in the posts; 4 titanium plates on the faces; 5 gold
trim and a violet conduit along the rail; 6 cryonite crystals on the posts.

Renders <picture>-<variation>-<pass>.png, the patches toward water and
gates in 4 directions, and the circuit diodes (green, red) in 4 directions.
"""

import math
import random

from families import gun_turret as turret

kit = turret.kit
POST, PANEL = 0.8, 0.62  # heights
T = 0.48  # panel thickness at the foot
# picture: (arms, variations); arms among "W", "E", "S"
PICTURES = {
    "single": ((), 2),
    "straight_vertical": (("S",), 5),
    "straight_horizontal": (("W", "E"), 6),
    "corner_right_down": (("E", "S"), 2),
    "corner_left_down": (("W", "S"), 2),
    "t_up": (("W", "E", "S"), 4),
    "ending_right": (("E",), 2),
    "ending_left": (("W",), 2),
}
FILLING = 8
DIRS4 = ("N", "E", "S", "W")
ARM = {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}


def post(m, rnd):
    p, t = m.p, m.tier
    p["stone"] = kit.H["material"]("fam_wall_stone", (0.21, 0.195, 0.175), 0.0, 0.85, noise=0.45)
    m.box((0.66, 0.66, 0.08), (0, 0, 0.04), p["concrete"], 0.02)
    m.box((0.56, 0.56, POST - 0.14), (0, 0, 0.08 + (POST - 0.14) / 2), p["stone"], 0.04, taper=0.82)
    m.box((0.53, 0.53, 0.12), (0, 0, POST - 0.16), p["paint"], 0.015, taper=0.95)  # the tier band
    m.box((0.5, 0.5, 0.07), (0, 0, POST - 0.03), p["frame"], 0.02, rotation=(0, 0, rnd.uniform(-0.03, 0.03)))
    m.cyl(0.05, 0.03, (0, 0, POST + 0.01), p["dark_steel"], vertices=12)
    seam = rnd.uniform(0.3, 0.5)  # a course line on the front face
    m.box((0.5, 0.012, 0.015), (0, -0.283, seam), p["dark_steel"], 0.003)
    for _ in range(rnd.randint(0, 2)):  # chips
        x, z = rnd.uniform(-0.18, 0.18), rnd.uniform(0.15, 0.6)
        m.box((0.05, 0.03, 0.04), (x, -0.28, z), p["black"], 0.01,
              rotation=(0, rnd.uniform(0, 1), 0))
    if t >= 2:
        for z in (0.22, 0.48):
            m.box((0.58 - z * 0.12, 0.58 - z * 0.12, 0.04), (0, 0, z), p["trim"], 0.008)
    if t >= 3:  # arrow slit
        m.box((0.05, 0.03, 0.2), (0, -0.285, 0.42), p["window"], 0.008)
    if t >= 4:
        m.box((0.3, 0.03, 0.16), (0, -0.29, 0.2), p["titanium"], 0.008)
    if t >= 5:
        m.box((0.52, 0.52, 0.025), (0, 0, POST - 0.065), p["gold"], 0.006)
    if t >= 6:
        m.crystals((0, 0, POST + 0.02), count=3, size=0.18, seed=rnd.randint(0, 99))


def arm(m, side, rnd, reach=None):
    """The panel from the post toward `side`, to the tile edge (W, E, N) or to
    the next post (S, which the wall below covers)."""
    p, t = m.p, m.tier
    dx, dy = ARM[side]
    reach = reach or (1.0 if side == "S" else 0.52)
    a, b = 0.2, reach
    length = b - a
    mid = (a + b) / 2
    along_x = dx != 0
    centre = (dx * mid, dy * mid)
    # the box helper tapers x: a panel along x is built along y and turned
    m.box((T, length, PANEL), (centre[0], centre[1], PANEL / 2), p["stone"], 0.03,
          rotation=(0, 0, math.pi / 2 if along_x else 0), taper=0.72)
    rail = (length, 0.2, 0.04) if along_x else (0.2, length, 0.04)
    m.box(rail, (centre[0], centre[1], PANEL + 0.01), p["frame"], 0.01)
    if along_x:  # block seams on the front face
        front = -T / 2 * 0.86
        for k in range(rnd.randint(1, 2)):
            x = dx * rnd.uniform(a + 0.05, b - 0.03)
            m.box((0.012, 0.01, PANEL * 0.8), (x, front + 0.02, PANEL * 0.45), p["dark_steel"], 0.002,
                  rotation=(math.radians(-8), 0, 0))
        z = rnd.uniform(0.25, 0.4)
        m.box((length, 0.01, 0.012), (centre[0], front + 0.03 - (z - 0.31) * 0.17, z), p["dark_steel"], 0.002,
              rotation=(math.radians(-8), 0, 0))
        if rnd.random() < 0.4:
            m.box((0.06, 0.03, 0.04), (dx * rnd.uniform(a + 0.05, b - 0.05), front + 0.04, rnd.uniform(0.1, 0.4)),
                  p["black"], 0.01, rotation=(rnd.uniform(0, 1), 0, 0))
        if t >= 4:
            m.box((length * 0.8, 0.03, 0.24), (centre[0], front + 0.0, 0.26), p["titanium"], 0.008,
                  rotation=(math.radians(-10), 0, 0))
    if t >= 2:
        m.rivets((centre[0] - (length / 2 - 0.04) * abs(dx), centre[1] - (length / 2 - 0.04) * abs(dy), PANEL + 0.035),
                 (centre[0] + (length / 2 - 0.04) * abs(dx), centre[1] + (length / 2 - 0.04) * abs(dy), PANEL + 0.035),
                 2 if along_x else 4, (0, 0, 1), r=0.02)
    if t >= 5:
        p0 = (dx * a, dy * a, PANEL + 0.04)
        p1 = (dx * b, dy * b, PANEL + 0.04)
        m.conduits([[p0, p1]], r=0.022)


def piece(m, name, arms, seed):
    group = m.empty(name)
    rnd = random.Random(seed)
    with m.under(group):
        post(m, rnd)
        for side in arms:
            arm(m, side, rnd)
    return group


def build(m):
    """Icons: a straight stretch of wall."""
    p = m.p
    material = kit.H["material"]
    p["diode_green"] = material("fam_diode_green", (0.05, 0.2, 0.05), 0.0, 0.3, glow=(0.3, 1.0, 0.35),
                                cold=(0.05, 0.15, 0.05))
    p["diode_red"] = material("fam_diode_red", (0.2, 0.05, 0.05), 0.0, 0.3, glow=(1.0, 0.25, 0.2),
                              cold=(0.15, 0.05, 0.05))
    icon = m.empty("icon")
    with m.under(icon):
        for x in (-1, 0, 1):
            group = piece(m, f"icon-{x}", ("W", "E"), 100 + x)
            group.parent = icon
            group.location = (x, 0, 0)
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
        meshes = [kit.descendants(g) for g in groups]
        lit = glow and any(turret.glows(ms) for ms in meshes)
        fr = frame(groups)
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

    # filling: the top of the wall between four posts
    groups = []
    for v in range(FILLING):
        rnd = random.Random(500 + v)
        group = m.empty(f"filling-{v}")
        with m.under(group):
            m.box((0.6, 0.6, 0.1), (0, 0, PANEL - 0.04), m.p["stone"], 0.02)
            m.box((0.2, 0.2, 0.03), (rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), PANEL + 0.01),
                  m.p["dark_steel"], 0.01)
        groups.append(group)
    sheet("filling", groups, [f"filling-{v}" for v in range(FILLING)], FILLING, shade=False, glow=False)

    # patches toward water (the wall runs onto the bank) and toward a gate (a
    # hazard-striped end), N, E, S, W
    groups = []
    for k, side in enumerate(DIRS4):
        group = m.empty(f"water-{side}")
        with m.under(group):
            arm(m, side, random.Random(600 + k), reach=0.98 if side == "S" else 0.72)
            dx, dy = ARM[side]
            m.box((0.6, 0.6, 0.12), (dx * 0.62, dy * 0.62, 0.06), m.p["concrete"], 0.03)
        groups.append(group)
    sheet("water", groups, [f"water-{side}" for side in DIRS4], 4, shade=False)
    parts["water-shade"] = shade_row(stage, groups, "water", frame)
    groups = []
    for k, side in enumerate(DIRS4):
        group = m.empty(f"gate-{side}")
        with m.under(group):
            dx, dy = ARM[side]
            arm(m, side, random.Random(700 + k), reach=0.5 if side != "S" else 0.62)
            end = 0.46 if side != "S" else 0.58
            size = (0.08, T + 0.04, PANEL + 0.04) if dx else (T + 0.04, 0.08, PANEL + 0.04)
            m.box(size, (dx * end, dy * end, (PANEL + 0.04) / 2), m.p["hazard"], 0.01)
        groups.append(group)
    sheet("gate", groups, [f"gate-{side}" for side in DIRS4], 4, shade=False)
    parts["gate-shade"] = shade_row(stage, groups, "gate", frame)

    # circuit diodes on the cap edge, toward each side
    single = kit.descendants(stage.scene.objects["single-0"])
    for colour in ("green", "red"):
        groups = []
        for side in DIRS4:
            group = m.empty(f"diode-{colour}-{side}")
            dx, dy = ARM[side]
            with m.under(group):
                m.cyl(0.05, 0.03, (dx * 0.19, dy * 0.19, POST + 0.025), m.p[f"diode_{colour}"], vertices=16)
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
