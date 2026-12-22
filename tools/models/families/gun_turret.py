"""Gun turret (2x2), after the base game's: an open ring held by four splayed
struts, and a wedge-shaped painted housing sunk in it with a big rotary cannon
in front (it spins when it fires), an ammo box on its left shoulder and a
belt of cartridges looping round its back.

Tiers: 1 six barrels, steel and amber; 2 bronze bands and rivets; 3 blue
lights and a sight port; 4 eight barrels, titanium armour and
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
BARRELS = {1: 6, 2: 6, 3: 6, 4: 8, 5: 8, 6: 8}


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
    m.cyl(0.66, 0.05, (0, 0, 0.03), p["dark_steel"], vertices=48)
    # the ring: painted, open on a dark well the head sits in
    m.ring(0.62, 0.5, 0.06, 0.34, (0, 0, 0), p["paint"], n=56)
    m.ring(0.66, 0.48, 0.3, 0.37, (0, 0, 0), p["frame"], n=56)
    m.ring(0.67, 0.5, 0.05, 0.11, (0, 0, 0), p["dark_steel"], n=56)
    m.cyl(0.5, 0.02, (0, 0, 0.12), p["black"], vertices=40, bevel=0)
    for k in range(16):  # bolts of the ring, clamps down its side
        a = 2 * math.pi * (k + 0.5) / 16
        m.sphere(0.022, (0.57 * math.cos(a), 0.57 * math.sin(a), 0.375), p["steel"])
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        m.box((0.05, 0.05, 0.2), (0.63 * math.sin(a), -0.63 * math.cos(a), 0.2), p["frame"], 0.012, rotation=(0, 0, -a))
    # four splayed struts, a pad under each, a clamp over the ring
    for sx in (-1, 1):
        for sy in (-1, 1):
            f, r = 0.76 if sy < 0 else 0.68, 0.42
            m.box((0.27, 0.27, 0.07), (sx * 0.76, sy * f, 0.045), p["dark_steel"], 0.025)
            for d in (-0.07, 0.07):
                m.rod((sx * (0.76 + d), sy * (f - d), 0.08), (sx * (r + d), sy * (r - d), 0.4), 0.04, p["steel"], vertices=12)
            m.box((0.2, 0.2, 0.1), (sx * 0.47, sy * 0.47, 0.37), p["frame"], 0.03, rotation=(0, 0, math.pi / 4))
            m.sphere(0.04, (sx * 0.76, sy * f, 0.1), p["trim"] if t >= 2 else p["steel"])
            if t >= 4:
                m.box((0.16, 0.16, 0.03), (sx * 0.45, sy * (0.47 if sy < 0 else 0.4), 0.425), p["titanium"], 0.01, rotation=(0, 0, math.pi / 4))
    m.box((0.36, 0.03, 0.07), (0, -0.665, 0.16), p["hazard"], 0.008)
    if t >= 2:
        for z in (0.14, 0.27):
            m.torus(0.625, 0.016, (0, 0, z), p["trim"])
    if t >= 3:
        m.status_lights([(x, -0.56, 0.24) for x in (-0.32, 0.32)], r=0.035)
        m.sight_port((0, -0.64, 0.24), r=0.055)
    if t >= 5:
        m.torus(0.65, 0.016, (0, 0, 0.335), p["gold"])
        for sx in (-1, 1):
            m.conduits([[(sx * 0.7, -0.64, 0.1), (sx * 0.52, -0.42, 0.36)]], r=0.025)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 0.86, -0.42, 0.05), count=3, size=0.2, seed=int(7 + sx))


def gun_head(m, head):
    """Low and wedge-shaped: whatever side is the back, its top slopes in."""
    p, t = m.p, m.tier
    z = 0.24  # barrel axis
    with m.under(head):
        m.cyl(0.46, 0.07, (0, 0, 0.03), p["dark_steel"], vertices=48)  # turntable
        m.torus(0.42, 0.03, (0, 0, 0.07), p["frame"])
        # the housing: a painted wedge between two steel cheeks
        m.box((0.56, 0.6, 0.4), (0, 0.0, 0.26), p["paint"], 0.05, taper=0.6)
        for sx in (-1, 1):
            m.box((0.07, 0.46, 0.34), (sx * 0.27, -0.02, 0.22), p["frame"], 0.025, rotation=(0, -sx * 0.25, 0))
            m.cyl(0.07, 0.05, (sx * 0.31, 0.02, z), p["trim"] if t >= 2 else p["steel"], axis="x", vertices=20)
        m.box((0.2, 0.2, 0.03), (0.02, 0.0, 0.47), p["frame"], 0.01)
        # ammo box on the left shoulder
        m.box((0.24, 0.3, 0.2), (-0.27, -0.02, 0.36), p["paint_dark"], 0.03)
        m.box((0.26, 0.32, 0.03), (-0.27, -0.02, 0.45), p["frame"], 0.01)
        for k in (-1, 1):  # the pair of round dials on its front
            m.cyl(0.035, 0.02, (-0.27 + k * 0.05, 0.14, 0.37), p["bronze"], axis="y", vertices=14)
        # the cartridge belt looping from the box round the back into the right flank
        pts = [(0.4 * math.cos(a), -0.02 + 0.33 * math.sin(a), 0.3 - 0.1 * u)
               for u, a in ((k / 20, math.pi * (1.02 + 0.98 * k / 20)) for k in range(21))]
        for k, (x, y, zz) in enumerate(pts):
            a = math.atan2(y + 0.02, x)
            m.box((0.13, 0.035, 0.05), (x, y, zz), p["bronze"], 0.01, rotation=(0, 0, a))
        m.box((0.12, 0.16, 0.16), (0.4, 0.04, 0.22), p["dark_steel"], 0.02)
        # the gun mantlet: a dark collar in front of the housing
        m.cyl(0.2, 0.14, (0, 0.3, z), p["dark_steel"], axis="y", vertices=28)
        m.cyl(0.225, 0.05, (0, 0.27, z), p["frame"], axis="y", vertices=28)
        if t >= 2:
            m.box((0.5, 0.57, 0.03), (0, -0.04, 0.2), p["trim"], 0.01)
            m.rivets((-0.14, 0.2, 0.44), (0.14, 0.2, 0.44), 4, (0, 1, 0))
        if t >= 3:
            m.status_lights([(x, -0.3, 0.36) for x in (-0.12, 0.12)], r=0.025)
            m.sphere(0.035, (0.13, 0.2, 0.42), p["light"])
        if t >= 4:
            for sx in (-1, 1):
                m.box((0.03, 0.34, 0.22), (sx * 0.305, -0.02, 0.24), p["titanium"], 0.012, rotation=(0, -sx * 0.25, 0))
            for k in range(4):
                m.box((0.2, 0.02, 0.1), (0.02, -0.11 + 0.07 * k, 0.47), p["frame"], 0.004)
        if t >= 5:
            m.cyl(0.23, 0.025, (0, 0.3, z), p["gold"], axis="y", vertices=28)
            m.conduits([[(0.2, -0.28, 0.4), (0.18, 0.16, 0.46)]], r=0.02)
        if t >= 6:
            m.core((0.02, 0.0, 0.47), r=0.06)
            m.crystals((-0.27, -0.02, 0.43), count=3, size=0.09, seed=3)
    # the barrel cluster, which turns about its axis when firing
    n = BARRELS[t]
    cluster = m.empty("spin", head, location=(0, 0.34, z))
    with m.under(cluster):
        m.rod((0, 0, 0), (0, 0.52, 0), 0.06, p["dark_steel"])
        for k in range(n):
            a = 2 * math.pi * k / n
            x, zz = 0.12 * math.cos(a), 0.12 * math.sin(a)
            r = 0.05 if n == 6 else 0.04
            m.rod((x, 0.0, zz), (x, 0.57, zz), r, p["silver"], vertices=14)
            m.cyl(r * 0.6, 0.012, (x, 0.572, zz), p["black"], axis="y", vertices=12, bevel=0)
        for y, mat in ((0.14, p["frame"]), (0.34, p["trim"] if t >= 2 else p["frame"])):
            m.cyl(0.18, 0.05, (0, y, 0), mat, axis="y", vertices=28)
        m.cyl(0.185, 0.1, (0, 0.5, 0), p["dark_steel"], axis="y", vertices=28)
    m.turret["spin"] = (cluster, math.pi / n)


def build(m):
    base, head = turret_groups(m, pivot=0.15, sink=0.12)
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
