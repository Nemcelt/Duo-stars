"""Artillery turret (3x3): a square armoured emplacement with ammunition
lockers on its corners, a carriage turning on it (turntable, two tall side
cheeks, a hoist box at the back) and a long barrel in a recoil cradle.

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
TRUNNION = 0.46  # barrel axis above the pivot
ELEVATION = math.atan2(0.4390 * 0.7071, 0.9860)  # 17.5 degrees
CANNON_SAMPLES = {"color": 48, "shadow": 12}


def emplacement(m):
    p, t = m.p, m.tier
    W = 2.8
    m.box((W, W, 0.1), (0, 0, 0.05), p["concrete"], 0.03)
    m.box((2.5, 2.5, 0.42), (0, 0, 0.31), p["frame"], 0.06, taper=0.82)
    m.box((2.1, 2.1, 0.08), (0, 0, 0.55), p["dark_steel"], 0.03)
    # hazard bands on the four slopes
    slope = math.atan2(1.25 - 1.025, 0.42)
    for k in range(4):
        a = -k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        m.box((1.0, 0.03, 0.1), (-s * 1.16, c * 1.16, 0.3), p["hazard"], 0.01, rotation=(slope, 0, a))
    # ring the carriage turns on
    m.cyl(1.0, 0.1, (0, 0, PIVOT - 0.05), p["dark_steel"], vertices=64)
    m.torus(1.0, 0.03, (0, 0, PIVOT - 0.01), p["trim"] if t >= 2 else p["steel"])
    # ammunition lockers on the corners, painted
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 1.12, sy * 1.12
            m.box((0.5, 0.5, 0.5), (x, y, 0.35), p["paint"], 0.04)
            m.box((0.54, 0.54, 0.05), (x, y, 0.62), p["frame"], 0.015)
            m.box((0.3, 0.04, 0.2), (x, y - 0.26, 0.38), p["dark_steel"], 0.01)  # hatch
            for k in range(3):  # shell noses in the rack on top
                m.cone(0.05, 0.0, 0.12, (x - 0.12 + k * 0.12, y, 0.7), p["bronze"], vertices=12)
    # tier equipment
    if t >= 2:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box((0.52, 0.52, 0.04), (sx * 1.12, sy * 1.12, 0.2), p["trim"], 0.01)
        m.rivets((-0.9, -1.36, 0.105), (0.9, -1.36, 0.105), 9, (0, 0, 1))
    if t >= 3:
        m.status_lights([(sx * 1.12, -1.38, 0.5) for sx in (-1, 1)] + [(sx * 0.4, -1.18, 0.45) for sx in (-1, 1)],
                        r=0.04)
        m.sight_port((0, -1.17, 0.36), r=0.09)
    if t >= 4:
        for k in range(4):
            a = -k * math.pi / 2
            c, s = math.cos(a), math.sin(a)
            for off in (-0.55, 0.55):
                m.box((0.4, 0.04, 0.26), (-s * 1.14 + c * off, c * 1.14 + s * off, 0.31), p["titanium"], 0.01,
                      rotation=(slope, 0, a))
    if t >= 5:
        m.box((2.14, 2.14, 0.03), (0, 0, 0.595), p["gold"], 0.008)
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.conduits([[(sx * 0.9, sy * 0.9, 0.62), (sx * 0.6, sy * 0.6, 0.62)]], r=0.03)
    if t >= 6:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.crystals((sx * 1.12, sy * 1.12, 0.66), count=3, size=0.26, seed=int(13 + sx + 3 * sy))


def carriage(m, group):
    p, t = m.p, m.tier
    with m.under(group):
        m.cyl(0.95, 0.08, (0, 0, 0.04), p["frame"], vertices=64)
        m.box((1.1, 1.4, 0.12), (0, -0.05, 0.12), p["dark_steel"], 0.03)
        # side cheeks rising to the trunnions
        for sx in (-1, 1):
            m.box((0.1, 1.0, 0.36), (sx * 0.4, 0.0, 0.32), p["paint"], 0.03)
            m.box((0.12, 0.42, 0.2), (sx * 0.4, 0.05, TRUNNION + 0.02), p["paint"], 0.04)
            m.cyl(0.11, 0.06, (sx * 0.47, 0.05, TRUNNION), p["trim"] if t >= 2 else p["steel"], axis="x", vertices=24)
            if t >= 2:
                m.rivets((sx * 0.46, -0.4, 0.22), (sx * 0.46, 0.4, 0.22), 5, (sx, 0, 0))
            if t >= 4:
                m.armour(0.8, 0.26, (sx * 0.43, 0.0, 0.3), facing=(sx, 0, 0))
        # hoist box at the back, operator platform and railing
        m.box((0.7, 0.42, 0.5), (0, -0.62, 0.35), p["paint_dark"], 0.04)
        m.box((0.6, 0.04, 0.16), (0, -0.84, 0.4), p["frame"], 0.01)
        m.box((0.36, 0.3, 0.06), (0.62, -0.5, 0.2), p["steel"], 0.01)
        for x in (0.5, 0.74):
            m.rod((x, -0.62, 0.2), (x, -0.62, 0.48), 0.015, p["steel"], vertices=8)
        m.rod((0.5, -0.62, 0.48), (0.74, -0.62, 0.48), 0.015, p["steel"], vertices=8)
        if t >= 4:
            for k in range(5):
                m.box((0.03, 0.3, 0.14), (-0.22 + k * 0.11, -0.62, 0.65), p["titanium"], 0.005)
        if t >= 5:
            m.box((0.74, 0.46, 0.03), (0, -0.62, 0.6), p["gold"], 0.008)
            m.conduits([[(sx * 0.3, -0.42, 0.5), (sx * 0.36, 0.0, 0.5)] for sx in (-1, 1)], r=0.025)
        if t >= 6:
            m.core((0, -0.62, 0.72), r=0.1)
            m.crystals((-0.6, -0.4, 0.16), count=3, size=0.2, seed=8)


def barrel(m, group):
    p, t = m.p, m.tier
    with m.under(group):
        # cradle with recoil cylinders above and below
        m.box((0.36, 0.9, 0.3), (0, 0.15, 0), p["frame"], 0.05)
        for z in (0.17, -0.14):
            m.cyl(0.055, 0.8, (0, 0.2, z), p["steel"], axis="y", vertices=16)
        # breech at the back
        m.box((0.3, 0.42, 0.28), (0, -0.45, 0), p["dark_steel"], 0.05)
        # the barrel, stepping down to the muzzle brake
        m.cyl(0.17, 0.9, (0, 1.0, 0), p["titanium"] if t >= 4 else p["steel"], axis="y", vertices=28)
        m.cyl(0.13, 1.3, (0, 2.1, 0), p["steel"], axis="y", vertices=28)
        m.cyl(0.18, 0.06, (0, 1.47, 0), p["trim"] if t >= 2 else p["dark_steel"], axis="y", vertices=28)
        m.box((0.42, 0.32, 0.26), (0, 2.86, 0), p["dark_steel"], 0.04)  # muzzle brake
        for x in (-1, 1):
            m.box((0.02, 0.2, 0.14), (x * 0.21, 2.86, 0), p["black"], 0.005)
        m.cyl(0.07, 0.02, (0, 3.01, 0), p["black"], axis="y", vertices=16, bevel=0)
        if t >= 2:
            for y in (0.7, 2.5):
                m.cyl(0.14 if y > 1.5 else 0.18, 0.04, (0, y, 0), p["trim"], axis="y", vertices=28)
        if t >= 3:
            m.cyl(0.04, 0.04, (0.12, -0.2, 0.17), p["window"], vertices=12)
        if t >= 5:
            m.cyl(0.145, 0.04, (0, 2.68, 0), p["gold"], axis="y", vertices=28)
            m.conduits([[(0, 0.6, 0.15), (0, 1.42, 0.15)]], r=0.02)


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
