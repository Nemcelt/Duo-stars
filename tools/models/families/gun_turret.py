"""Gun turret (2x2): a painted drum base anchored by four feet, and a rotary
cannon head: a cluster of barrels that spins when it fires, an ammo drum on
the left flank and a sloped shield in front.

Tiers: 1 three barrels, steel and amber; 2 bronze bands and rivets; 3 four
barrels, blue lights and a sight port; 4 six barrels, titanium armour and
fins; 5 gold trim and violet conduits; 6 cryonite crystals and a cyan cell.

Also the shared machinery of the 2x2 turrets of this family set (the laser
turret uses it): `render_turret` renders, under build/families/<key>/<tier>/,
  base-<pass>.png         the fixed base
  head-<i>-<pass>.png     the head in direction i of 64 (0 = north, clockwise)
  spin-<i>-color.png      the same with the barrels turned (firing frame)
  raise-<d>-<f>-<pass>.png  frame f of the head rising out of the base, d of 4
and frames.json "parts" for art.part_files. A builder sets m.turret =
{"base", "head" (empties), "pivot", "sink", "spin": (group, angle) or None}.

  python tools/models/families/gun_turret.py --preview gun-turret
draws every tier like the game (base + head facing south-east).
"""

import json
import math
import os
import sys

import numpy as np

try:
    import bpy
    from families import kit
except ImportError:  # the preview runs outside Blender
    bpy = kit = None

SQ2 = math.sqrt(2)
DIRECTIONS = 64
RAISING = 8
HEAD_SAMPLES = {"color": 64, "shadow": 16, "glow": 24}  # the many head frames (render.py's turret counts)
SOUTH_EAST = 24  # head direction of the previews and icons
BARRELS = {1: 3, 2: 3, 3: 4, 4: 6, 5: 6, 6: 6}


# ---------------------------------------------------------------- shared machinery

def group_points(group):
    """Vertices of the meshes under `group`, in its own space (N x 3)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    inverse = np.array(group.matrix_world.inverted())
    out = []
    for obj in kit.descendants(group):
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        co = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", co)
        matrix = inverse @ np.array(evaluated.matrix_world)
        out.append(co.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3])
        evaluated.to_mesh_clear()
    return np.vstack(out) if out else np.zeros((1, 3))


def screen_bounds(points, group, shadow=False):
    """Screen bounds (tiles) of `points` (group space) at the group's pose."""
    bpy.context.view_layer.update()
    matrix = np.array(group.matrix_world)
    w = points @ matrix[:3, :3].T + matrix[:3, 3]  # stretched world
    x, y, z = w[:, 0], w[:, 1], w[:, 2]
    if shadow:
        k = z / 0.7
        sx, sy = x + 0.7 * k, -(y - 0.25 * k) / SQ2
    else:
        sx, sy = x, -(y + z) / SQ2
    return [float(sx.min()), float(sy.min()), float(sx.max()), float(sy.max())]


def glows(objects):
    """True if one of `objects` has a glowing material (glow pass needed)."""
    for obj in objects:
        for mat in obj.data.materials:
            nodes = mat.node_tree.nodes if mat and mat.node_tree else []
            emissions = [n for n in nodes if n.type == "EMISSION"]
            if emissions and ("glow_switch" not in nodes or len(emissions) > 1):
                return True
    return False


def frames_over(points, group, poses, shadow, margin):
    """Common frame (size, shift) of `group` over every pose in `poses`."""
    bounds = None
    for pose in poses:
        pose()
        bounds = kit.union(bounds, screen_bounds(points, group, shadow))
    return kit.fit(bounds, margin)


def ease(f, n):
    t = f / (n - 1)
    return t * t * (3 - 2 * t)


def part(files, frame, passes, line=None):
    return {"files": files, "frame": frame["frame"], "shift": frame["shift"], "passes": passes,
            "line_length": line or len(files)}


def render_turret(stage, m):
    """Base, 64 head directions, firing frames and the raising animation."""
    t = m.turret
    base, head, pivot, sink = t["base"], t["head"], t["pivot"], t["sink"]
    spin = t.get("spin")
    base_meshes, head_meshes = kit.descendants(base), kit.descendants(head)
    base_glow, head_glow = glows(base_meshes), glows(head_meshes)
    base_passes = ["color", "glow"] if base_glow else ["color"]
    head_passes = ["color", "glow"] if head_glow else ["color"]

    def prepared(i):
        def pose():
            head.rotation_euler = (0, 0, -2 * math.pi * i / DIRECTIONS)
            head.location = (0, 0, pivot)
        return pose

    def raising(d, f):
        def pose():
            head.rotation_euler = (0, 0, -d * math.pi / 2)
            head.location = (0, 0, pivot - sink * (1 - ease(f, RAISING)))
        return pose

    def turned(on):
        if spin:
            spin[0].rotation_euler = (0, spin[1] if on else 0, 0)

    turned(True)  # bounds with the barrels in both positions
    points = group_points(head)
    turned(False)
    points = np.vstack([points, group_points(head)])
    base_points = group_points(base)
    still = [lambda: None]
    heads = [prepared(i) for i in range(DIRECTIONS)]
    raises = [raising(d, f) for d in range(4) for f in range(RAISING)]
    fr = {
        "base": frames_over(base_points, base, still, False, kit.MARGIN),
        "base-shade": frames_over(base_points, base, still, True, kit.MARGIN + 10),
        "head": frames_over(points, head, heads, False, kit.GLOW_MARGIN),
        "head-shade": frames_over(points, head, heads, True, kit.MARGIN + 10),
        "raise": frames_over(points, head, raises, False, kit.GLOW_MARGIN),
        "raise-shade": frames_over(points, head, raises, True, kit.MARGIN + 10),
    }

    def shoot(name, frame, render_pass, mine, other):
        if render_pass == "shadow":
            stage.shoot(name + "-shadow", fr[frame + "-shade"], "shadow", mine, samples=samples(render_pass))
        else:  # the base hides the head sinking into it
            stage.shoot(name + "-" + render_pass, fr[frame], render_pass, mine, holdout=other,
                        samples=samples(render_pass))

    def samples(render_pass):
        return HEAD_SAMPLES[render_pass] if mine_is_head[0] else None

    mine_is_head = [False]

    for render_pass in base_passes + ["shadow"]:
        shoot("base", "base", render_pass, base_meshes, ())
    mine_is_head[0] = True
    for i, pose in enumerate(heads):
        pose()
        for render_pass in head_passes + ["shadow"]:
            shoot(f"head-{i}", "head", render_pass, head_meshes, base_meshes)
        if spin:
            turned(True)
            shoot(f"spin-{i}", "head", "color", head_meshes, base_meshes)
            turned(False)
    for k, pose in enumerate(raises):
        pose()
        d, f = divmod(k, RAISING)
        for render_pass in head_passes + ["shadow"]:
            shoot(f"raise-{d}-{f}", "raise", render_pass, head_meshes, base_meshes)

    heads_files = [f"head-{i}" for i in range(DIRECTIONS)]
    raise_files = [f"raise-{d}-{f}" for d in range(4) for f in range(RAISING)]
    parts = {
        "base": part(["base"], fr["base"], base_passes),
        "base-shade": part(["base"], fr["base-shade"], ["shadow"]),
        "head": part(heads_files, fr["head"], head_passes, 8),
        "head-shade": part(heads_files, fr["head-shade"], ["shadow"], 8),
        "raise": part(raise_files, fr["raise"], head_passes, RAISING),
        "raise-shade": part(raise_files, fr["raise-shade"], ["shadow"], RAISING),
    }
    if spin:  # firing: rest and turned barrels in turn, per direction
        files = [f for i in range(DIRECTIONS) for f in (f"head-{i}", f"spin-{i}")]
        parts["attack"] = part(files, fr["head"], ["color"], 8)
    return {"parts": parts, "directions": DIRECTIONS, "raising": RAISING}


def aim_icon(m):
    """Icons: the head aims to the front right."""
    m.turret["head"].rotation_euler = (0, 0, -2 * math.pi * SOUTH_EAST / DIRECTIONS)
    m.turret["head"].location = (0, 0, m.turret["pivot"])


def turret_groups(m, pivot, sink):
    base = m.empty("base")
    head = m.empty("head", location=(0, 0, pivot))
    m.turret = {"base": base, "head": head, "pivot": pivot, "sink": sink, "spin": None}
    return base, head


# ---------------------------------------------------------------- the gun turret

def gun_base(m):
    p, t = m.p, m.tier
    m.box((1.72, 1.72, 0.08), (0, 0, 0.04), p["dark_steel"], 0.03)
    for sx in (-1, 1):  # anchor feet on the corners, bolted down
        for sy in (-1, 1):
            m.box((0.44, 0.44, 0.1), (sx * 0.64, sy * 0.64, 0.11), p["frame"], 0.03, taper=0.85)
            for bx in (-1, 1):
                m.cyl(0.035, 0.04, (sx * 0.64 + bx * 0.13, sy * 0.64 - bx * 0.13, 0.17), p["dark_steel"], vertices=10)
            if t >= 4:  # titanium caps
                m.box((0.38, 0.38, 0.05), (sx * 0.64, sy * 0.64, 0.185), p["titanium"], 0.015, taper=0.8)
    # the drum, painted, with steel ribs
    m.cyl(0.78, 0.06, (0, 0, 0.11), p["frame"], vertices=64)
    m.cyl(0.72, 0.34, (0, 0, 0.27), p["paint"], vertices=64)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        m.box((0.07, 0.08, 0.34), (0.73 * math.sin(a), -0.73 * math.cos(a), 0.27), p["frame"], 0.015,
              rotation=(0, 0, -a))
    m.cyl(0.77, 0.06, (0, 0, 0.44), p["frame"], vertices=64)
    m.cyl(0.6, 0.06, (0, 0, 0.5), p["dark_steel"], vertices=48)  # the ring the head turns on
    m.torus(0.6, 0.025, (0, 0, 0.53), p["trim"] if t >= 2 else p["steel"])
    # ammo hatch at the front, hazard band over it
    m.box((0.34, 0.1, 0.2), (0, -0.73, 0.27), p["dark_steel"], 0.02)
    m.box((0.2, 0.04, 0.03), (0, -0.79, 0.3), p["steel"], 0.01)
    m.box((0.3, 0.06, 0.04), (0, -0.745, 0.4), p["hazard"], 0.01)
    # tier equipment
    if t >= 2:
        for z in (0.17, 0.37):
            m.torus(0.735, 0.018, (0, 0, z), p["trim"])
        for sx in (-1, 1):
            m.rivets((sx * 0.5, -0.84, 0.17), (sx * 0.78, -0.84, 0.17), 3, (0, 0, 1))
    if t >= 3:
        lights = [(x, -math.sqrt(0.74 ** 2 - x * x) - 0.02, 0.3) for x in (-0.36, 0.36)]
        m.status_lights(lights + [(0, -0.8, 0.43)], r=0.04)
        m.sight_port((0.55, -0.5, 0.3), r=0.07, facing=(0.7, -0.7, 0))
    if t >= 4:
        m.fins(-0.4, 0.4, 0.66, 0.16, 0.4, count=6, facing=(0, 1, 0))
    if t >= 5:
        m.torus(0.785, 0.022, (0, 0, 0.475), p["gold"])
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.conduits([[(sx * 0.64, sy * 0.64, 0.2), (sx * 0.52, sy * 0.52, 0.2), (sx * 0.52, sy * 0.52, 0.42)]],
                           r=0.025)
    if t >= 6:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.crystals((sx * 0.7, sy * 0.7, 0.2), count=3, size=0.22, seed=int(7 + sx + 3 * sy))


def gun_head(m, head):
    p, t = m.p, m.tier
    z = 0.27  # barrel axis
    with m.under(head):
        m.cyl(0.5, 0.08, (0, 0, 0.04), p["dark_steel"], vertices=48)  # turntable
        # housing: a rounded painted block with a steel hatch
        m.box((0.74, 0.78, 0.38), (0, -0.06, 0.27), p["paint"], 0.1)
        m.box((0.34, 0.3, 0.04), (-0.08, -0.2, 0.47), p["frame"], 0.015)
        m.box((0.1, 0.04, 0.03), (-0.08, -0.33, 0.495), p["dark_steel"], 0.008)
        # motor at the back
        m.cyl(0.16, 0.24, (0, -0.52, 0.25), p["dark_steel"], axis="y", vertices=24)
        m.cyl(0.17, 0.04, (0, -0.64, 0.25), p["frame"], axis="y", vertices=24)
        # ammo drum on the left flank, feed chute into the housing
        m.cyl(0.22, 0.2, (-0.52, -0.08, 0.27), p["paint_dark"], axis="x", vertices=32)
        for x in (-0.43, -0.61):
            m.cyl(0.225, 0.03, (x, -0.08, 0.27), p["trim"] if t >= 2 else p["frame"], axis="x", vertices=32)
        m.box((0.16, 0.16, 0.1), (-0.38, 0.14, 0.32), p["dark_steel"], 0.02, rotation=(0, 0.3, 0))
        # optics box on the right, with a lens
        m.box((0.14, 0.26, 0.14), (0.3, -0.02, 0.5), p["frame"], 0.025)
        m.cyl(0.04, 0.03, (0.3, 0.115, 0.5), p["glass"], axis="y", vertices=16)
        # sloped shield in front, the barrels through it
        m.box((0.92, 0.1, 0.44), (0, 0.36, 0.28), p["frame"], 0.03, rotation=(math.radians(18), 0, 0))
        m.box((0.7, 0.03, 0.08), (0, 0.42, 0.18), p["paint"], 0.01, rotation=(math.radians(18), 0, 0))
        m.box((0.34, 0.14, 0.28), (0, 0.42, z), p["dark_steel"], 0.05)
        # tier equipment
        if t >= 2:
            for zz in (0.17, 0.36):
                m.box((0.76, 0.8, 0.035), (0, -0.06, zz), p["trim"], 0.01)
            m.rivets((-0.4, 0.34, 0.44), (0.4, 0.34, 0.44), 5, (0, 1, 0))
        if t >= 3:
            m.status_lights([(x, -0.46, 0.38) for x in (-0.22, 0.22)], r=0.03)
            m.sight_port((0.38, -0.02, 0.5), r=0.05, facing=(1, 0, 0))
        if t >= 4:
            for sx in (-1, 1):  # armour cheeks on the shield and the right side
                m.box((0.05, 0.3, 0.32), (sx * 0.48, 0.26, 0.28), p["titanium"], 0.015)
            m.armour(0.44, 0.24, (0.37, -0.12, 0.26), facing=(1, 0, 0))
            for k in range(5):
                y = -0.44 - k * 0.04
                m.cyl(0.2, 0.012, (0, y, 0.25), p["frame"], axis="y", vertices=24)
        if t >= 5:
            m.box((0.94, 0.05, 0.04), (0, 0.32, 0.5), p["gold"], 0.01)
            m.conduits([[(sx * 0.12, -0.42, 0.475), (sx * 0.12, 0.2, 0.475)] for sx in (-1, 1)], r=0.022)
        if t >= 6:
            m.core((0, -0.52, 0.5), r=0.09)
            m.crystals((-0.52, -0.08, 0.47), count=3, size=0.18, seed=3)
    # the barrel cluster, which turns about its axis when firing
    n = BARRELS[t]
    cluster = m.empty("spin", head, location=(0, 0.42, z))
    with m.under(cluster):
        m.rod((0, 0, 0), (0, 0.86, 0), 0.04, p["dark_steel"])
        for k in range(n):
            a = 2 * math.pi * k / n
            x, zz = 0.11 * math.cos(a), 0.11 * math.sin(a)
            m.rod((x, 0.0, zz), (x, 0.88, zz), 0.036, p["steel"], vertices=12)
        for y, mat in ((0.2, p["frame"]), (0.56, p["trim"] if t >= 2 else p["frame"]), (0.82, p["dark_steel"])):
            m.cyl(0.165, 0.06, (0, y, 0), mat, axis="y", vertices=24)
        m.cyl(0.09, 0.03, (0, 0.86, 0), p["black"], axis="y", vertices=16, bevel=0)
    m.turret["spin"] = (cluster, math.pi / n)


def build(m):
    base, head = turret_groups(m, pivot=0.53, sink=0.3)
    with m.under(base):
        gun_base(m)
    gun_head(m, head)
    aim_icon(m)


FAMILY = {"key": "gun-turret", "build": build, "render": render_turret, "icon_view": (0, 45)}


# ---------------------------------------------------------------- preview (no Blender)

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
GRAPHICS = os.path.join(REPO, "graphics")
BUILD = os.path.join(os.path.dirname(HERE), "build", "families")
GROUND = (72, 64, 52)


def cell(key, tier, name, entry, index, render_pass=None):
    from PIL import Image
    suffix = "" if render_pass in (None, "color") else "-" + render_pass
    img = Image.open(os.path.join(GRAPHICS, "entity", "families", key, f"{key}-{tier}-{name}{suffix}.png"))
    w, h, line = entry["width"], entry["height"], entry["line_length"]
    x, y = (index % line) * w, (index // line) * h
    return img.convert("RGBA").crop((x, y, x + w, y + h))


class Canvas:
    """A patch of ground drawn like the game: shadows, sprites, additive glow."""

    def __init__(self, width, height, origin):
        self.rgb = np.zeros((height, width, 3), np.float32)
        self.rgb[...] = np.array(GROUND) / 255
        self.shade = np.zeros((height, width), np.float32)
        self.ox, self.oy = origin  # pixel of the entity centre (tile 0, 0)

    def region(self, img, shift, at=(0, 0)):
        w, h = img.size
        px = int(round(self.ox + (at[0] + shift[0]) * 64 - w / 2))
        py = int(round(self.oy + (at[1] + shift[1]) * 64 - h / 2))
        a = np.asarray(img).astype(np.float32) / 255
        x0, y0 = max(px, 0), max(py, 0)
        x1, y1 = min(px + w, self.rgb.shape[1]), min(py + h, self.rgb.shape[0])
        return a[y0 - py:y1 - py, x0 - px:x1 - px], (slice(y0, y1), slice(x0, x1))

    def shadow(self, img, shift, at=(0, 0)):
        a, (ys, xs) = self.region(img, shift, at)
        self.shade[ys, xs] = np.maximum(self.shade[ys, xs], a[..., 3])

    def flush(self):
        self.rgb *= 1 - 0.55 * self.shade[..., None]
        self.shade[...] = 0

    def sprite(self, img, shift, at=(0, 0)):
        a, (ys, xs) = self.region(img, shift, at)
        r = self.rgb[ys, xs]
        r[...] = r * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]

    def glow(self, img, shift, at=(0, 0)):
        a, (ys, xs) = self.region(img, shift, at)
        r = self.rgb[ys, xs]
        r[...] = np.clip(r + a[..., :3] * a[..., 3:4], 0, 1)

    def image(self):
        from PIL import Image
        return Image.fromarray((np.clip(self.rgb, 0, 1) * 255).astype(np.uint8), "RGB")


def sheets(key):
    with open(os.path.join(BUILD, key, "sheets.json"), encoding="utf-8") as f:
        return {int(k): v for k, v in json.load(f).items()}


def draw_turret(key, tier, info, direction=SOUTH_EAST, size=(320, 288), origin=(130, 176)):
    parts = info["parts"]
    c = Canvas(size[0], size[1], origin)
    c.shadow(cell(key, tier, "base-shade", parts["base-shade"], 0, "shadow"), parts["base-shade"]["shift"])
    c.shadow(cell(key, tier, "head-shade", parts["head-shade"], direction, "shadow"), parts["head-shade"]["shift"])
    c.flush()
    for name, index in (("base", 0), ("head", direction)):
        entry = parts[name]
        c.sprite(cell(key, tier, name, entry, index), entry["shift"])
        if "glow" in entry["passes"]:
            c.glow(cell(key, tier, name, entry, index, "glow"), entry["shift"])
    return c.image()


def strip(images, labels, path):
    from PIL import Image, ImageDraw
    width = sum(i.size[0] for i in images) + 16 * (len(images) + 1)
    height = max(i.size[1] for i in images) + 30
    out = Image.new("RGB", (width, height), GROUND)
    d = ImageDraw.Draw(out)
    x = 16
    for img, label in zip(images, labels):
        d.text((x, 6), label, fill=(235, 230, 220))
        out.paste(img, (x, 24))
        x += img.size[0] + 16
    out.save(path)
    return path


def preview(key, path=None, draw=draw_turret):
    infos = sheets(key)
    tiers = sorted(infos)
    images = [draw(key, t, infos[t]) for t in tiers]
    return strip(images, [f"tier {t}" for t in tiers], path or os.path.join(BUILD, key, "preview.png"))


if __name__ == "__main__":
    if "--preview" in sys.argv:
        print("preview:", preview(sys.argv[sys.argv.index("--preview") + 1]))
