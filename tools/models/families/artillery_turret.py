"""Artillery turret (3x3), after the base game's: a round emplacement with a
thick steel collar, hazard-striped armour blocks round it and an ammunition
hatch in front; a pale faceted gunhouse turning in the collar and a thick
stepped barrel in a recoil cradle, short enough to stay over its own tiles.

The prototype draws the carriage (cannon_base_pictures) and the barrel
(cannon_barrel_pictures) in 256 directions from the cannon base point
cannon_base_shift = (0, 0, 0.9722), which the engine projects (math3d:
(y + z) * 0.7071) to 0.6875 tiles up the screen: the carriage turns on a
ring at that height and the sheets are shifted from that point. The barrel
rises 17.5 degrees, the slope of the prototype's recoil shiftings once
projected the same way, so the engine's recoil slides it along its axis.

Tiers: 1 steel and amber; 2 bronze bands and rivets; 3 blue lights and sight
ports; 4 titanium armour, a titanium barrel jacket and fins; 5 gold trim and
violet conduits; 6 cryonite crystals and a cyan core in the hoist.

Renders: base-<pass>.png, carriage-<i>-color/shadow.png (the shadow is the
carriage and barrel together), barrel-<i>-color.png (the carriage hides what
it covers), i of 256 clockwise from north. Parts "carriage-<n>",
"cannon-shade-<n>", "barrel-<n>" for n = 1..8, each 32 directions in 8 rows
of 4 (the vanilla sheet layout: lines_per_file 8, line_length 4).
"""

import math

from families import gun_turret as turret

kit = turret.kit
DIRECTIONS = 256
FILES = 8
PIVOT = 0.6875  # cannon base point, on screen (0.9722 projected)
TRUNNION = 0.04  # barrel axis above the pivot
ELEVATION = math.atan2(0.4390 * 0.7071, 0.9860)  # 17.5 degrees
CANNON_SAMPLES = {"color": 48, "shadow": 12}


def emplacement(m):
    p, t = m.p, m.tier
    # round pot: a dark foot, a sloped wall, the thick collar the gunhouse turns in
    m.cyl(1.3, 0.1, (0, 0, 0.05), p["dark_steel"], vertices=64)
    m.ring(1.08, 0.8, 0.1, 0.38, (0, 0, 0), p["frame"], n=64)
    m.ring(1.2, 0.8, 0.08, 0.3, (0, 0, 0), p["frame"], n=64)
    m.ring(1.0, 0.8, 0.36, 0.48, (0, 0, 0), p["steel"], n=64)
    m.ring(1.05, 0.94, 0.34, 0.43, (0, 0, 0), p["dark_steel"], n=64)
    m.torus(0.86, 0.045, (0, 0, 0.48), p["trim"] if t >= 2 else p["steel"])
    m.cyl(0.82, 0.03, (0, 0, 0.22), p["black"], vertices=48, bevel=0)
    # armour blocks round it, painted with a hazard band; the back ones lower
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        x, y = math.sin(a), -math.cos(a)
        h = 0.44 if y < 0.5 else 0.2
        m.box((0.56, 0.24, h), (x * 1.14, y * 1.14, 0.04 + h / 2), p["paint"], 0.04, rotation=(0, 0, a), taper=0.86)
        for d in (-0.17, 0.0, 0.17):  # black slanted stripes
            c, s = math.cos(a), math.sin(a)
            m.box((0.07, 0.02, h * 0.72), (x * 1.255 + c * d, y * 1.255 + s * d, 0.04 + h / 2), p["black"], 0.004,
                  rotation=(0, 0.35, a))
        if t >= 4:
            m.box((0.42, 0.16, 0.03), (x * 1.14, y * 1.14, 0.055 + h), p["titanium"], 0.01, rotation=(0, 0, a))
        elif t >= 2:
            m.box((0.5, 0.2, 0.025), (x * 1.14, y * 1.14, 0.05 + h), p["trim"], 0.008, rotation=(0, 0, a))
    # ammunition hatch in front, shells in its rack
    m.box((0.5, 0.2, 0.34), (0, -1.22, 0.21), p["dark_steel"], 0.03)
    m.box((0.42, 0.03, 0.22), (0, -1.325, 0.22), p["black"], 0.0)
    for x in (-0.13, 0.0, 0.13):
        m.cyl(0.05, 0.05, (x, -1.33, 0.21), p["bronze"], axis="y", vertices=18)
    for sx in (-1, 1):  # crane post stubs at the back corners
        m.cyl(0.09, 0.3, (sx * 0.98, 0.72, 0.32), p["dark_steel"], vertices=18)
    if t >= 3:
        m.status_lights([(sx * 0.32, -1.24, 0.42) for sx in (-1, 1)] + [(sx * 0.98, 0.72, 0.5) for sx in (-1, 1)], r=0.04)
        m.sight_port((-0.86, -0.92, 0.3), r=0.08, facing=(-0.7, -0.7, 0))
    if t >= 5:
        m.torus(0.97, 0.022, (0, 0, 0.47), p["gold"])
        for sx in (-1, 1):
            m.conduits([[(sx * 0.42, -1.26, 0.12), (sx * 0.42, -1.12, 0.36), (sx * 0.36, -0.95, 0.48)]], r=0.03)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 1.12, -1.05, 0.05), count=3, size=0.28, seed=int(13 + sx))


def carriage(m, group):
    p, t = m.p, m.tier
    shell = kit.H["material"]("fam_gunhouse", (0.62, 0.62, 0.58), 0.5, 0.45, noise=0.3)  # pale bare armour
    z0 = -0.42  # sunk in the collar
    with m.under(group):
        m.cyl(0.78, 0.1, (0, 0, z0 + 0.02), p["dark_steel"], vertices=56)
        m.cyl(0.7, 0.06, (0, 0, z0 + 0.1), p["frame"], vertices=56)
        # the faceted gunhouse: a tapered block, sloped cheeks either side of the barrel
        m.box((1.06, 0.98, 0.52), (0, -0.08, z0 + 0.36), shell, 0.07, taper=0.62)
        for sx in (-1, 1):
            m.box((0.26, 0.86, 0.44), (sx * 0.35, 0.16, z0 + 0.33), shell, 0.05, taper=0.6, rotation=(0, 0, sx * 0.1))
            m.cyl(0.14, 0.05, (sx * 0.47, 0.12, TRUNNION - 0.05), p["trim"] if t >= 2 else p["frame"], axis="x", vertices=24)
            m.box((0.025, 0.4, 0.07), (sx * 0.505, -0.2, z0 + 0.22), p["paint"], 0.008, rotation=(0, -sx * 0.32, 0))
            m.rivets((sx * 0.44, -0.42, z0 + 0.4), (sx * 0.44, -0.1, z0 + 0.4), 4, (sx, 0, 0.4), p["steel"], r=0.02)
        m.box((0.3, 0.26, 0.05), (0, -0.2, z0 + 0.63), p["frame"], 0.015)  # roof hatch
        # railing and rack at the back
        for x in (-0.24, 0.24):
            m.rod((x, -0.58, z0 + 0.2), (x, -0.58, z0 + 0.46), 0.02, p["steel"], vertices=8)
        m.rod((-0.24, -0.58, z0 + 0.46), (0.24, -0.58, z0 + 0.46), 0.02, p["steel"], vertices=8)
        m.box((0.4, 0.14, 0.16), (0, -0.6, z0 + 0.16), p["paint_dark"], 0.03)
        if t >= 3:
            m.cyl(0.05, 0.03, (0.14, 0.06, z0 + 0.63), p["window"], vertices=16)
        if t >= 4:
            for sx in (-1, 1):
                m.box((0.03, 0.46, 0.2), (sx * 0.5, 0.12, z0 + 0.32), p["titanium"], 0.012, rotation=(0, -sx * 0.25, 0))
        if t >= 5:
            m.torus(0.72, 0.022, (0, 0, z0 + 0.13), p["gold"])
            m.conduits([[(sx * 0.2, -0.46, z0 + 0.4), (sx * 0.22, -0.02, z0 + 0.63)] for sx in (-1, 1)], r=0.022)
        if t >= 6:
            m.core((0, -0.2, z0 + 0.64), r=0.08)


def barrel(m, group):
    p, t = m.p, m.tier
    tube = p["titanium"] if t >= 4 else p["silver"]
    with m.under(group):
        m.box((0.36, 0.5, 0.34), (0, 0.1, 0), p["dark_steel"], 0.05)  # cradle
        for sx in (-1, 1):  # recoil cylinders
            m.cyl(0.05, 0.5, (sx * 0.15, 0.34, 0.08), p["steel"], axis="y", vertices=16)
        m.cyl(0.225, 0.3, (0, 0.46, 0), p["frame"], axis="y", vertices=36)
        m.cyl(0.19, 0.44, (0, 0.72, 0), tube, axis="y", vertices=36)
        m.cyl(0.155, 0.46, (0, 1.04, 0), tube, axis="y", vertices=36)
        m.cyl(0.205, 0.05, (0, 0.92, 0), p["trim"] if t >= 2 else p["frame"], axis="y", vertices=36)
        # muzzle ring
        m.cyl(0.195, 0.14, (0, 1.24, 0), p["dark_steel"], axis="y", vertices=36)
        m.cyl(0.12, 0.02, (0, 1.315, 0), p["black"], axis="y", vertices=24, bevel=0)
        if t >= 2:
            m.cyl(0.235, 0.04, (0, 0.6, 0), p["trim"], axis="y", vertices=36)
        if t >= 5:
            m.cyl(0.2, 0.03, (0, 1.15, 0), p["gold"], axis="y", vertices=36)
            m.conduits([[(0, 0.32, 0.23), (0, 0.9, 0.2)]], r=0.02)


def build(m):
    base = m.empty("base")
    with m.under(base):
        emplacement(m)
    cannon = m.empty("cannon", location=(0, 0, PIVOT))
    carriage(m, cannon)
    gun = m.empty("barrel", cannon, location=(0, 0.05, TRUNNION))
    gun.rotation_euler = (ELEVATION, 0, 0)
    barrel(m, gun)
    m.art = {"base": base, "cannon": cannon, "barrel": gun}
    cannon.rotation_euler = (0, 0, -2 * math.pi * 96 / DIRECTIONS)  # icon: aiming to the front right


def render(stage, m):
    base, cannon, gun = m.art["base"], m.art["cannon"], m.art["barrel"]
    base_meshes = kit.descendants(base)
    barrel_meshes = kit.descendants(gun)
    carriage_meshes = [o for o in kit.descendants(cannon) if o not in barrel_meshes]
    base_passes = ["color", "glow"] if turret.glows(base_meshes) else ["color"]

    def aim(i):
        def apply():
            cannon.rotation_euler = (0, 0, -2 * math.pi * i / DIRECTIONS)
        return apply

    aims = [aim(i) for i in range(DIRECTIONS)]
    still = [lambda: None]
    base_points = turret.group_points(base)
    carriage_points = turret.group_points(cannon)  # carriage and barrel
    barrel_points = turret.group_points(gun)
    fr = {
        "base": turret.frames_over(base_points, base, still, False, kit.MARGIN),
        "base-shade": turret.frames_over(base_points, base, still, True, kit.MARGIN + 10),
        "carriage": turret.frames_over(carriage_points, cannon, aims, False, kit.MARGIN),
        "cannon-shade": turret.frames_over(carriage_points, cannon, aims, True, kit.MARGIN + 10),
        "barrel": turret.frames_over(barrel_points, gun, aims, False, kit.MARGIN),
    }
    for render_pass in base_passes:
        stage.shoot(f"base-{render_pass}", fr["base"], render_pass, base_meshes)
    stage.shoot("base-shadow", fr["base-shade"], "shadow", base_meshes)
    cannon_meshes = carriage_meshes + barrel_meshes
    for i, apply in enumerate(aims):
        apply()
        stage.shoot(f"carriage-{i}-color", fr["carriage"], "color", carriage_meshes,
                    samples=CANNON_SAMPLES["color"])
        stage.shoot(f"carriage-{i}-shadow", fr["cannon-shade"], "shadow", cannon_meshes,
                    samples=CANNON_SAMPLES["shadow"])
        stage.shoot(f"barrel-{i}-color", fr["barrel"], "color", barrel_meshes, holdout=carriage_meshes,
                    samples=CANNON_SAMPLES["color"])

    per = DIRECTIONS // FILES
    parts = {
        "base": turret.part(["base"], fr["base"], base_passes),
        "base-shade": turret.part(["base"], fr["base-shade"], ["shadow"]),
    }
    for n in range(FILES):
        ids = range(n * per, (n + 1) * per)
        parts[f"carriage-{n + 1}"] = turret.part([f"carriage-{i}" for i in ids], fr["carriage"], ["color"], 4)
        parts[f"cannon-shade-{n + 1}"] = turret.part([f"carriage-{i}" for i in ids], fr["cannon-shade"],
                                                     ["shadow"], 4)
        parts[f"barrel-{n + 1}"] = turret.part([f"barrel-{i}" for i in ids], fr["barrel"], ["color"], 4)
    # the cannon sheets are drawn from the cannon base point
    for name, entry in parts.items():
        if not name.startswith("base"):
            entry["shift"] = [entry["shift"][0], entry["shift"][1] + PIVOT]
    return {"parts": parts, "files": FILES, "lines_per_file": per // 4, "directions": DIRECTIONS}


FAMILY = {"key": "artillery-turret", "build": build, "render": render, "icon_view": (0, 45)}


# ---------------------------------------------------------------- preview (no Blender)

def draw(key, tier, info, direction=96):
    parts = info["parts"]
    c = turret.Canvas(448, 448, (200, 260))
    per = info["directions"] // info["files"]
    n, i = divmod(direction, per)

    def up(entry):  # cannon sheets are shifted from the cannon base point
        return [entry["shift"][0], entry["shift"][1] - PIVOT]

    shade = parts[f"cannon-shade-{n + 1}"]
    c.shadow(turret.cell(key, tier, "base-shade", parts["base-shade"], 0, "shadow"), parts["base-shade"]["shift"])
    c.shadow(turret.cell(key, tier, f"cannon-shade-{n + 1}", shade, i, "shadow"), up(shade))
    c.flush()
    c.sprite(turret.cell(key, tier, "base", parts["base"], 0), parts["base"]["shift"])
    if "glow" in parts["base"]["passes"]:
        c.glow(turret.cell(key, tier, "base", parts["base"], 0, "glow"), parts["base"]["shift"])
    for name in (f"carriage-{n + 1}", f"barrel-{n + 1}"):
        c.sprite(turret.cell(key, tier, name, parts[name], i), up(parts[name]))
    return c.image()


if __name__ == "__main__":
    print("preview:", turret.preview("artillery-turret", draw=draw))
