"""Foundry (5x5, 4 directions): a squat shaft furnace of dark Vulcanus basalt
and riveted plates, its mouth glowing, two chimneys at the back. In front, a
ladle hangs in a gantry: it tilts and pours a stream of molten metal into the
glowing moulds of the casting table. The fluid stubs (inputs at the front,
outputs at the back) are only drawn while a fluid recipe runs, like the base
game's.

Tiers: 1 steel and amber; 2 bronze hoops, brackets and pipe clamps; 3 sight
ports and blue lights, heat shields on the gantry; 4 titanium armour on the
cabinets, fins on the chimneys and a third chimney; 5 gold trim and violet
conduits up the furnace; 6 cryonite crystals on the hood and a cyan core.

Also the home of the planet materials shared by the Vulcanus and Fulgora
families (`planet`) and of `render_with_stubs`.
"""

import math

from mathutils import Euler, Vector

from families import kit
from families.chemical_plant import nozzle

FRAMES = 24
W = 4.4  # collision box
DECK = 0.4
FY = 0.55  # furnace centre (y)
FR = 1.05  # furnace radius
PIVOT = Vector((0, -0.92, 1.42))  # ladle trunnions
TILT = math.radians(58)
TABLE_Y = -1.55


def planet(m):
    """Materials of the Space Age families: basalt, molten metal (lit in the
    colour pass too), holmium, scrap, copper coil."""
    mat = kit.H["material"]
    return {
        "basalt": mat("sa_basalt", (0.085, 0.08, 0.08), 0.0, 0.85, noise=0.5),
        "basalt_light": mat("sa_basalt_light", (0.16, 0.15, 0.145), 0.0, 0.8, noise=0.45),
        "molten": mat("sa_molten", (0.5, 0.16, 0.03), 0.0, 0.6, glow=(0.7, 0.2, 0.025), cold=(0.5, 0.15, 0.03),
                      emit=((1.0, 0.3, 0.04), 0.28)),
        "hot": mat("sa_hot", (0.25, 0.08, 0.03), 0.3, 0.5, glow=(0.6, 0.17, 0.03), cold=(0.3, 0.1, 0.04),
                   emit=((1.0, 0.25, 0.04), 0.15)),
        "stream": kit.emitter("sa_stream", (1.0, 0.38, 0.06), 1.1),
        "holmium": mat("sa_holmium", (0.88, 0.3, 0.55), 0.45, 0.32, noise=0.1, coat=(1.0, 0.7, 0.85)),
        "holmium_glow": mat("sa_holmium_glow", (0.4, 0.15, 0.3), 0.0, 0.2, glow=(1.0, 0.45, 0.8),
                            cold=(0.55, 0.25, 0.42), emit=((1.0, 0.4, 0.75), 0.3)),
        "arc": kit.emitter("sa_arc", (0.7, 0.5, 1.0), 2.4),
        "copper_coil": mat("sa_coil", (0.75, 0.36, 0.18), 1.0, 0.3, noise=0.1),
        "rust": mat("sa_rust", (0.32, 0.16, 0.08), 0.4, 0.75, noise=0.5),
    }


def render_with_stubs(stubs):
    """A FAMILY render: the standard one, but the parts named in `stubs`
    (drawn only on some recipes) cast no shadow in the body's shadow."""
    def render(stage, m):
        for name in stubs:
            spec = m.anims[name]
            real, calls = spec["members"], {"n": 0}

            def members(f, real=real, calls=calls):
                calls["n"] += 1
                return [] if calls["n"] == 1 else real(f)  # the first call collects the shadow casters
            spec["members"] = members
        return kit.render_building(stage, m, kit.DIRECTIONS)
    return render


def tilt_at(f):
    return TILT * (0.5 - 0.5 * math.cos(2 * math.pi * f / FRAMES))


def deck(m, q):
    p, t = m.p, m.tier
    m.plinth(W, W)
    m.box((W - 0.12, W - 0.12, DECK - 0.14), (0, 0, 0.14 + (DECK - 0.14) / 2), q["basalt"], 0.04)
    # basalt blocks round the edge, a steel floor in the middle
    for k in range(9):
        x = -W / 2 + 0.25 + k * (W - 0.5) / 8
        for sy in (-1, 1):
            m.box((0.44, 0.24, 0.1), (x, sy * (W / 2 - 0.16), DECK + 0.02), q["basalt_light"], 0.03)
    for k in range(1, 8):
        y = -W / 2 + 0.25 + k * (W - 0.5) / 8
        for sx in (-1, 1):
            m.box((0.24, 0.44, 0.1), (sx * (W / 2 - 0.16), y, DECK + 0.02), q["basalt_light"], 0.03)
    m.box((W - 0.6, W - 0.6, 0.03), (0, 0, DECK + 0.005), p["dark_steel"], 0.01)
    for k in range(-6, 7):  # floor plates
        m.box((0.02, W - 0.7, 0.012), (k * 0.3, 0, DECK + 0.025), p["steel"], 0.0)
    m.corner_brackets(W - 0.12, W - 0.12, 0.15, DECK)
    if t >= 2:
        band(m, W - 0.12, W - 0.12, DECK - 0.06, p["trim"])
    if t >= 5:
        band(m, W - 0.12, W - 0.12, DECK - 0.15, p["gold"], h=0.035)


def band(m, w, d, z, mat, h=0.05, t=0.04):
    """A band round the outside of a w x d block (no lid)."""
    for sy in (-1, 1):
        m.box((w + 2 * t, t, h), (0, sy * (d / 2 + t / 2), z), mat, 0.008)
    for sx in (-1, 1):
        m.box((t, d, h), (sx * (w / 2 + t / 2), 0, z), mat, 0.008)


def furnace(m, q):
    p, t = m.p, m.tier
    z0 = DECK + 0.03
    SH = 2.1  # top of the stack: tall, as the base game's (a turning machine may rise above its box, CLAUDE.md)
    # the shaft: dark basalt lining in steel ribs, a heavy footing ring
    m.cyl(FR + 0.14, 0.22, (0, FY, z0 + 0.11), q["basalt_light"], vertices=16)
    m.cyl(FR, SH - z0 - 0.2, (0, FY, (SH + z0 + 0.2) / 2), p["paint"], vertices=48)  # the stack, in the tier paint
    for k in range(16):  # ribs
        a = 2 * math.pi * k / 16 + math.pi / 16
        x, y = (FR + 0.02) * math.cos(a), FY + (FR + 0.02) * math.sin(a)
        m.box((0.07, 0.07, SH - z0 - 0.25), (x, y, (SH + z0 + 0.25) / 2), p["dark_steel"], 0.01,
              rotation=(0, 0, a))
    for z in (z0 + 0.32, 1.05, 1.6):
        m.cyl(FR + 0.05, 0.09, (0, FY, z), p["trim"] if t >= 2 else p["steel"], vertices=48)
    # the painted hood and its exhaust stack
    m.cyl(FR + 0.1, 0.14, (0, FY, SH), p["paint"], vertices=48)
    m.lathe([(FR + 0.06, SH + 0.07), (FR * 0.8, SH + 0.42), (0.42, SH + 0.6), (0.36, SH + 0.66)],
            (0, FY, 0), p["paint"], n=48, cap_bottom=False, cap_top=False)
    m.cyl(0.34, 0.75, (0, FY, SH + 0.98), p["frame"], vertices=32)
    m.cyl(0.37, 0.08, (0, FY, SH + 0.75), p["dark_steel"], vertices=32)
    m.cyl(0.4, 0.12, (0, FY, SH + 1.36), p["dark_steel"], vertices=32)
    m.cyl(0.26, 0.02, (0, FY, SH + 1.42), q["hot"], vertices=32)  # the glowing throat
    for k in range(8):  # hood bolts
        a = 2 * math.pi * k / 8
        m.sphere(0.03, ((FR + 0.1) * math.cos(a), FY + (FR + 0.1) * math.sin(a), SH + 0.07), p["steel"])
    # the mouth: a heavy frame round the glowing opening, facing the ladle
    my = FY - FR + 0.02
    m.box((0.9, 0.3, 0.85), (0, my - 0.02, z0 + 0.72), p["paint_dark"], 0.04)
    m.box((0.58, 0.06, 0.5), (0, my - 0.16, z0 + 0.7), q["molten"], 0.03)
    m.box((0.94, 0.14, 0.1), (0, my - 0.12, z0 + 1.14), p["dark_steel"], 0.02)
    m.box((0.8, 0.34, 0.08), (0, my - 0.2, z0 + 0.36), p["frame"], 0.02)  # sill
    m.box((0.6, 0.05, 0.06), (0, my - 0.38, z0 + 0.36), p["hazard"], 0.005)
    m.point("light", (0, my - 0.4, z0 + 0.8))
    # tier equipment on the shell
    if t >= 3:
        for sx in (-1, 1):
            a = math.radians(-90 + sx * 60)
            m.sight_port(((FR + 0.03) * math.cos(a), FY + (FR + 0.03) * math.sin(a), SH - 0.25), r=0.1,
                         facing=(math.cos(a), math.sin(a), 0))
    if t >= 4:
        for sx in (-1, 1):
            a = math.radians(-90 + sx * 100)
            c, s = math.cos(a), math.sin(a)
            m.box((0.04, 0.55, 0.42), ((FR + 0.06) * c, FY + (FR + 0.06) * s, 1.3), p["titanium"], 0.01,
                  rotation=(0, 0, a))
    if t >= 5:
        m.torus(FR * 0.8, 0.025, (0, FY, SH + 0.45), p["gold"])
        m.cyl(FR + 0.12, 0.04, (0, FY, SH - 0.08), p["gold"], vertices=48)
        for sx in (-1, 1):
            a = math.radians(-90 + sx * 25)
            c, s = math.cos(a), math.sin(a)
            m.conduits([[(c * (FR + 0.06), FY + s * (FR + 0.06), z0 + 0.4), (c * (FR + 0.06), FY + s * (FR + 0.06), SH),
                         (c * FR * 0.8, FY + s * FR * 0.8, SH + 0.45)]], r=0.03)
    if t >= 6:
        m.crystals((0.62, FY + 0.2, SH + 0.28), count=4, size=0.45, seed=11)
        m.crystals((-0.62, FY + 0.2, SH + 0.28), count=4, size=0.45, seed=12)
        m.core((0.55, FY - 0.35, SH + 0.55), r=0.12, pulse=FRAMES)


def chimneys(m, q):
    p, t = m.p, m.tier
    spots = [(-1.55, 1.6), (1.55, 1.6)] + ([(1.62, 0.25)] if t >= 4 else [])
    for k, (x, y) in enumerate(spots):
        h = 3.05 if k < 2 else 2.4
        m.box((0.5, 0.5, 0.35), (x, y, DECK + 0.17), q["basalt_light"], 0.04)
        m.cyl(0.2, h - DECK - 0.3, (x, y, (h + DECK + 0.3) / 2), p["frame"], vertices=24)
        m.cyl(0.215, 0.5, (x, y, h - 0.45), p["paint"], vertices=24)
        for z in (1.2, 2.0):
            if z < h - 0.75:
                m.cyl(0.225, 0.06, (x, y, z), p["trim"] if t >= 2 else p["dark_steel"], vertices=24)
        m.cyl(0.25, 0.12, (x, y, h), p["dark_steel"], vertices=24)
        m.cyl(0.15, 0.02, (x, y, h + 0.06), p["black"], vertices=20)
        if t >= 4:
            for j in range(6):
                a = 2 * math.pi * j / 6
                m.box((0.16, 0.025, 0.7), (x + 0.24 * math.cos(a), y + 0.24 * math.sin(a), DECK + 0.75),
                      p["frame"], 0.004, rotation=(0, 0, a))
        # flue to the furnace
        m.pipe_path([(x, y, 1.75), (x * 0.55, y * 0.75 + FY * 0.25, 1.75)], 0.09, p["pipe"])
        m.point(f"smoke{k}", (x, y, h + 0.1))


def cabinets(m, q):
    """Control cabinets on the east and west sides, with the tier lights."""
    p, t = m.p, m.tier
    for sx in (-1, 1):
        x, y = sx * 1.62, -0.55
        m.box((0.6, 0.95, 0.85), (x, y, DECK + 0.43), p["paint"], 0.04)
        m.box((0.64, 0.99, 0.06), (x, y, DECK + 0.88), p["dark_steel"], 0.02)
        for k in range(4):  # louvres on the outer face
            m.box((0.03, 0.6, 0.04), (x + sx * 0.31, y + 0.1, DECK + 0.25 + k * 0.1), p["dark_steel"], 0.005)
        m.box((0.36, 0.03, 0.2), (x, y - 0.49, DECK + 0.6), p["window"], 0.008)
        m.box((0.5, 0.04, 0.05), (x, y - 0.49, DECK + 0.12), p["hazard"], 0.005)
        m.status_lights([(x, y - 0.49, DECK + 0.78), (x - 0.15, y - 0.49, DECK + 0.78),
                         (x + 0.15, y - 0.49, DECK + 0.78)], r=0.035)
        if t >= 4:
            m.armour(0.85, 0.6, (x + sx * 0.31, y, DECK + 0.48), facing=(sx, 0, 0))
        # cable to the furnace
        m.pipe_path([(x - sx * 0.3, y + 0.3, DECK + 0.7), (sx * (FR + 0.05), y + 0.45, DECK + 0.95)], 0.03,
                    p["rubber"])


def gantry(m, q):
    p, t = m.p, m.tier
    y = PIVOT.y
    for sx in (-1, 1):
        x = sx * 0.72
        m.box((0.16, 0.16, 1.75), (x, y, DECK + 0.875), p["paint_dark"], 0.03)
        m.box((0.3, 0.3, 0.08), (x, y, DECK + 0.04), p["dark_steel"], 0.02)
        m.cyl(0.08, 0.14, (x - sx * 0.12, y, PIVOT.z), p["dark_steel"], axis="x", vertices=20)  # bearing
        m.rod((x, y + 0.08, DECK + 0.4), (x, y + 0.5, DECK + 1.3), 0.035, p["steel"])  # brace to the furnace
    m.box((1.6, 0.2, 0.16), (0, y, DECK + 1.82), p["paint_dark"], 0.03)
    m.box((1.7, 0.24, 0.04), (0, y, DECK + 1.92), p["dark_steel"], 0.01)
    m.box((0.8, 0.05, 0.08), (0, y - 0.11, DECK + 1.82), p["hazard"], 0.005)
    # the tilt motor on the east post
    m.box((0.26, 0.24, 0.26), (0.72, y, PIVOT.z + 0.32), p["frame"], 0.03)
    m.cyl(0.1, 0.16, (0.9, y, PIVOT.z + 0.32), p["paint"], axis="x", vertices=20)
    if t >= 3:  # heat shields on the posts
        for sx in (-1, 1):
            m.box((0.22, 0.03, 0.9), (sx * 0.72, y - 0.1, DECK + 0.62), p["steel"], 0.01)
            m.rivets((sx * 0.72 - 0.07, y - 0.12, DECK + 0.25), (sx * 0.72 - 0.07, y - 0.12, DECK + 1.0), 4,
                     (0, -1, 0))


def table(m, q):
    """The casting table at the front: three glowing moulds."""
    p, t = m.p, m.tier
    y = TABLE_Y
    m.box((1.3, 0.62, 0.3), (0, y, DECK + 0.15), p["frame"], 0.03)
    m.box((1.36, 0.68, 0.06), (0, y, DECK + 0.3), p["dark_steel"], 0.015)
    for k, x in enumerate((-0.42, 0, 0.42)):
        m.box((0.32, 0.4, 0.05), (x, y + 0.03, DECK + 0.33), p["black"], 0.01)
        m.box((0.24, 0.3, 0.03), (x, y + 0.03, DECK + 0.345), q["molten"], 0.008)
    for sx in (-1, 1):
        m.box((0.06, 0.66, 0.1), (sx * 0.66, y, DECK + 0.36), p["trim"] if t >= 2 else p["steel"], 0.01)


def stubs(m, q):
    """Fluid stubs, drawn only while a fluid recipe runs: inputs at the
    front, outputs at the back. Static valve blocks receive them."""
    p = m.p
    for name, side, ys in (("pipes_in", "south", -2), ("pipes_out", "north", 2)):
        for x in (-1, 1):
            # static block
            yb = ys * 0.83
            m.box((0.42, 0.34, 0.56), (x, yb, 0.42), p["paint_dark"] if ys < 0 else p["frame"], 0.03)
            m.cyl(0.16, 0.05, (x, yb + (0.18 if ys > 0 else -0.18), 0.3), p["dark_steel"], axis="y", vertices=20)
        group = m.anim(name, "color", 1)
        with m.under(group):
            for x in (-1, 1):
                nozzle(m, (x, -ys), side, reach=0.5)
                m.cyl(0.12, 0.22, (x, ys * 0.95, 0.3), m.p["pipe"], axis="y", vertices=24)
    # the pipe runs from the input blocks to the furnace (static)
    for x in (-1, 1):
        m.pipe_path([(x, -1.66, DECK + 0.4), (x, -1.2, DECK + 0.4), (x * 0.95, -0.2, DECK + 0.4),
                     (x * 0.85, FY - 0.55, DECK + 0.7)], 0.07, p["pipe"])
        if m.tier >= 2:
            m.cyl(0.095, 0.06, (x, -1.2, DECK + 0.4), p["trim"], axis="y", vertices=20)


def ladle(m, q, tilt, glow_only=False):
    """The ladle at tilt `tilt`, built at the current root (a frame group);
    `glow_only`: only the molten (and the dark bowl hiding it)."""
    p = m.p
    holder = m.empty("ladle-pose", location=tuple(PIVOT))
    holder.rotation_euler = (tilt, 0, 0)
    with m.under(holder):
        bowl = p["dark_steel"] if glow_only else p["paint_dark"]
        m.lathe([(0.2, -0.32), (0.3, -0.2), (0.34, 0.1), (0.36, 0.2), (0.38, 0.22)], (0, 0, 0), bowl, n=32,
                cap_bottom=True)
        m.cyl(0.34, 0.03, (0, 0, 0.16), q["molten"], vertices=32)
        m.box((0.14, 0.14, 0.04), (0, -0.4, 0.2), bowl, 0.01)  # lip
        if glow_only:
            return
        m.torus(0.37, 0.025, (0, 0, 0.21), p["steel"])
        m.torus(0.32, 0.025, (0, 0, -0.05), p["trim"] if m.tier >= 2 else p["steel"])
        for sx in (-1, 1):  # trunnions and the tilt gear
            m.cyl(0.07, 0.22, (sx * 0.45, 0, 0), p["steel"], axis="x", vertices=16)
        m.gear(12, 0.17, 0.05, (0.58, 0, 0), p["frame"], rotation=(0, math.pi / 2, 0))
        m.box((0.3, 0.04, 0.05), (0.58, 0, 0), p["hazard"], 0.005)


def lip_at(tilt):
    """World (model) position of the ladle's lip at `tilt`."""
    return PIVOT + Euler((tilt, 0, 0)).to_matrix() @ Vector((0, -0.42, 0.21))


def animation(m, q):
    m.anim("ladle", "color", FRAMES)
    for f, g in enumerate(m.frame_groups("ladle")):
        with m.under(g):
            ladle(m, q, tilt_at(f))
    m.anim("pour", "glow", FRAMES)
    target = Vector((0, TABLE_Y + 0.03, DECK + 0.36))
    for f, g in enumerate(m.frame_groups("pour")):
        tilt = tilt_at(f)
        with m.under(g):
            ladle(m, q, tilt, glow_only=True)
            pour = (tilt - math.radians(30)) / (TILT - math.radians(30))
            if pour > 0:
                lip = lip_at(tilt)
                pts = []
                for k in range(7):
                    u = k / 6
                    pts.append(lip.lerp(target, u) + Vector((0, -0.08 * math.sin(math.pi * u), 0)))
                m.pipe_path([tuple(v) for v in pts], 0.03 + 0.03 * pour, q["stream"])
                m.sphere(0.09 + 0.05 * pour, tuple(target), q["stream"], scale=(1.3, 1.3, 0.35))


def build(m):
    q = planet(m)
    deck(m, q)
    furnace(m, q)
    chimneys(m, q)
    cabinets(m, q)
    gantry(m, q)
    table(m, q)
    stubs(m, q)
    animation(m, q)


FAMILY = {"key": "foundry", "build": build, "directions": 4, "icon_view": (0, 45),
          "render": render_with_stubs(("pipes_in", "pipes_out"))}
