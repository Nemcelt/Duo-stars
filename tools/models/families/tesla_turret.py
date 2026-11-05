"""Tesla turret (4x4, Fulgora): an octagonal transformer base ringed by four
porcelain insulator stacks and banks of holmium capacitor cans, and a Tesla
coil that rises out of its central well: a copper-wound column, a toroid
crown and a forward electrode (the beam leaves it 2.6 tiles up and 0.55 out,
the prototype's source offsets). The head turns in 64 directions.

Electric glow, rendered as glow-only animations: arcs between the insulator
terminals and the well while folded (`idle`), arcs crawling on the crown
while deployed (`crown`), a discharge flash after each shot (`flash`), and a
4-bar charge indicator on the base (`led`, 5 frames: 0 to 4 bars).

Tiers: 1 steel and amber; 2 bronze bands and rivets; 3 blue lights, a
sight port and a second crown ring; 4 titanium armour and radiator fins,
two side electrodes; 5 gold trim and violet conduits from the stacks;
6 cryonite crystals and a cyan cell in the crown.
Rendered by gun_turret.render_turret, plus the arcs.
"""

import math
import random

from mathutils import Vector

from families import gun_turret as turret
from families import kit
from families import radar as frames

PIVOT = 1.08  # top of the central well
SINK = 0.62  # the coil column sinks this far into the well when folded
CROWN = 1.36  # toroid height above the pivot
TIP = (0.55, 1.52)  # electrode: forward, height above the pivot (2.6 tiles up)
R_BASE = 1.66  # octagon radius (to its corners) of the footing
STACKS = [(sx * 0.85, sy * 0.85) for sx in (-1, 1) for sy in (-1, 1)]
STACK_TOP = 1.36
IDLE, CROWN_FRAMES, FLASH = 16, 12, 10
LED_BARS = 4
ARC = (0.62, 0.8, 1.0)  # the electric colour


def mat(name, *args, **kw):
    return kit.H["material"](name, *args, **kw)


def octagon(m, r, depth, z, material, taper=None):
    """A flat-sided octagonal slab (corners at r), faces aligned to the axes."""
    rot = (0, 0, math.pi / 8)
    if taper:
        return kit.H["cone"](r, r * taper, depth, (0, 0, z), material, rot, 8)
    return kit.H["cylinder"](r, depth, (0, 0, z), material, rotation=rot, vertices=8, bevel=0.02)


def octagon_band(m, r, z, h, material):
    """A thin hollow band round an octagon (does not close the block)."""
    apothem = r * math.cos(math.pi / 8)
    side = 2 * r * math.sin(math.pi / 8)
    for k in range(8):
        a = k * math.pi / 4
        c, s = math.cos(a), math.sin(a)
        m.box((side + 0.02, 0.035, h), (s * (apothem + 0.012), -c * (apothem + 0.012), z), material, 0.006,
              rotation=(0, 0, a))


def arc(m, a, b, rnd, material, jitter=0.07, r=0.011, segments=7):
    """A jagged lightning bolt from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    up = side.cross(d).normalized()
    pts = [a]
    for k in range(1, segments):
        t = k / segments
        w = math.sin(math.pi * t)
        pts.append(a + d * t + side * rnd.uniform(-jitter, jitter) * w + up * rnd.uniform(-jitter, jitter) * w)
    pts.append(b)
    for p0, p1 in zip(pts, pts[1:]):
        m.rod(tuple(p0), tuple(p1), r, material, vertices=6)
    if rnd.random() < 0.6:  # a fork
        k = rnd.randrange(2, segments - 1)
        end = pts[k] + side * rnd.uniform(-0.15, 0.15) + up * rnd.uniform(0.05, 0.15)
        m.rod(tuple(pts[k]), tuple(end), r * 0.7, material, vertices=6)


# ---------------------------------------------------------------- the base

def tesla_base(m):
    p, t = m.p, m.tier
    porcelain = mat("fam_porcelain", (0.78, 0.74, 0.66), 0.0, 0.25, noise=0.15)
    holmium = mat("fam_holmium", (0.86, 0.42, 0.62), 1.0, 0.3, noise=0.12)
    octagon(m, R_BASE, 0.1, 0.05, p["dark_steel"])
    octagon(m, 1.52, 0.42, 0.31, p["frame"], taper=0.9)
    octagon(m, 1.38, 0.08, 0.56, p["dark_steel"])
    octagon(m, 1.28, 0.02, 0.605, p["paint"])  # painted deck plate
    # painted plates on the four faces, a service hatch in front
    apothem = 1.44 * math.cos(math.pi / 8)
    slope = math.atan2((1.52 - 1.368) * math.cos(math.pi / 8), 0.42)
    for k in range(4):
        a = -k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        m.box((0.92, 0.03, 0.26), (-s * -apothem, c * -apothem, 0.3), p["paint"], 0.01,
              rotation=(-slope, 0, a))
    for k in range(4):  # smaller plates on the diagonal faces
        a = -k * math.pi / 2 + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        m.box((0.5, 0.03, 0.2), (-s * -apothem, c * -apothem, 0.3), p["paint_dark"], 0.01, rotation=(-slope, 0, a))
    m.box((0.36, 0.05, 0.2), (-0.62, -1.31, 0.3), p["dark_steel"], 0.015, rotation=(-slope, 0, 0))
    m.box((0.3, 0.05, 0.04), (-0.62, -1.34, 0.42), p["hazard"], 0.008, rotation=(-slope, 0, 0))
    # transformer windings round the well, and the well the coil sinks in
    for k in range(4):
        m.torus(0.6, 0.045, (0, 0, 0.7 + 0.072 * k), p["copper"])
    m.cyl(0.54, PIVOT - 0.6, (0, 0, (PIVOT + 0.6) / 2), p["dark_steel"], vertices=40)
    m.cyl(0.7, 0.07, (0, 0, 0.635), p["paint"], vertices=48)  # painted collar under the windings
    m.cyl(0.6, 0.06, (0, 0, PIVOT - 0.06), p["paint"], vertices=40)
    m.torus(0.53, 0.035, (0, 0, PIVOT - 0.01), p["trim"] if t >= 2 else p["steel"])
    m.cyl(0.42, 0.02, (0, 0, PIVOT + 0.002), p["black"], vertices=32, bevel=0)
    # holmium capacitor cans between the stacks
    for k in range(4):
        a = -k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        for j in (-1, 0, 1):
            x, y = 1.0 * -s + j * 0.26 * c, 1.0 * c + j * 0.26 * s
            m.cyl(0.1, 0.26, (x, y, 0.73), p["dark_steel"], vertices=20)
            m.cyl(0.085, 0.05, (x, y, 0.88), holmium, vertices=20)
    # insulator stacks on the corners, a spark terminal on each
    for x, y in STACKS:
        m.cyl(0.2, 0.1, (x, y, 0.65), p["paint"], vertices=24)
        m.cyl(0.05, STACK_TOP - 0.6, (x, y, (STACK_TOP + 0.6) / 2), p["dark_steel"], vertices=12)
        for k in range(5):
            r = 0.17 - 0.012 * k
            m.cyl(r, 0.06, (x, y, 0.74 + 0.11 * k), porcelain, vertices=24)
        m.sphere(0.075, (x, y, STACK_TOP), p["copper"])
        if t >= 2:
            m.torus(0.2, 0.016, (x, y, 0.66), p["trim"])
        if t < 5:  # feed cables to the windings
            m.pipe_path([(x * 0.86, y * 0.86, 0.62), (x * 0.62, y * 0.62, 0.64)], 0.025, p["rubber"])
    # the charge indicator: four bars on the front right face (lit by `led`)
    m.box((0.3, 0.04, 0.2), (0.62, -1.33, 0.32), p["dark_steel"], 0.01, rotation=(-slope, 0, 0))
    # tier equipment
    if t >= 2:
        octagon_band(m, 1.49, 0.2, 0.05, p["trim"])
        octagon_band(m, 1.4, 0.48, 0.05, p["trim"])
        for sx in (-1, 1):
            m.rivets((sx * 0.25, -1.52, 0.11), (sx * 0.55, -1.52, 0.11), 3, (0, 0, 1))
    if t >= 3:
        m.status_lights([(-0.3, -1.36, 0.43), (0.3, -1.36, 0.43)], r=0.035)
        m.sight_port((0, -1.36, 0.28), r=0.07)
    if t >= 4:
        for k in (1, 3):
            a = -k * math.pi / 2
            c, s = math.cos(a), math.sin(a)
            m.box((0.6, 0.04, 0.16), (-s * -(apothem + 0.03), c * -(apothem + 0.03), 0.2), p["titanium"], 0.01,
                  rotation=(-slope, 0, a))
        m.fins(-0.4, 0.4, 1.32, 0.62, 0.86, count=6, facing=(0, 1, 0))
    if t >= 5:
        octagon_band(m, 1.4, 0.56, 0.04, p["gold"])
        for x, y in STACKS:
            m.conduits([[(x * 0.86, y * 0.86, 0.62), (x * 0.62, y * 0.62, 0.66), (x * 0.5, y * 0.5, PIVOT - 0.1)]],
                       r=0.025)
    if t >= 6:
        for x, y in STACKS:
            m.crystals((x * 1.22, y * 1.22, 0.1), count=3, size=0.26, seed=int(17 + 3 * x + y))


# ---------------------------------------------------------------- the coil (head)

def tesla_head(m, head):
    p, t = m.p, m.tier
    electrode = mat("fam_tesla_electrode", (0.25, 0.32, 0.42), 0.6, 0.2, glow=ARC, cold=(0.35, 0.42, 0.5))
    holmium = mat("fam_holmium", (0.86, 0.42, 0.62), 1.0, 0.3, noise=0.12)
    aluminium = mat("fam_tesla_crown", (0.5, 0.52, 0.55), 0.9, 0.55, noise=0.3)
    fwd, top = TIP
    with m.under(head):
        # the column inside the well (seen as it rises)
        m.cyl(0.36, SINK, (0, 0, -SINK / 2), p["dark_steel"], vertices=32)
        m.cyl(0.44, 0.08, (0, 0, 0.04), p["dark_steel"], vertices=40)  # turntable
        # neck housing in the tier paint, a capacitor pack behind
        m.box((0.7, 0.64, 0.34), (0, 0.02, 0.25), p["paint"], 0.07)
        m.box((0.72, 0.1, 0.05), (0, 0.02, 0.4), p["frame"], 0.015)
        m.box((0.4, 0.22, 0.3), (0, -0.36, 0.22), p["frame"], 0.04)
        for sx in (-1, 0, 1):
            m.cyl(0.05, 0.12, (sx * 0.12, -0.37, 0.42), p["dark_steel"], vertices=16)
            m.cyl(0.042, 0.03, (sx * 0.12, -0.37, 0.49), holmium, vertices=16)
        # the secondary coil: copper winding between dark rings
        z0, z1 = 0.42, CROWN - 0.08
        m.cyl(0.18, z1 - z0, (0, 0, (z0 + z1) / 2), p["copper"], vertices=32)
        n = 9
        for k in range(n + 1):
            m.cyl(0.2, 0.018, (0, 0, z0 + (z1 - z0) * k / n), p["dark_steel"], vertices=32, bevel=0)
        m.cyl(0.24, 0.05, (0, 0, z0), p["frame"], vertices=32)
        # the crown toroid
        m.cyl(0.12, 0.12, (0, 0, CROWN - 0.04), p["frame"], vertices=24)
        m.torus(0.34, 0.1, (0, 0, CROWN), aluminium)
        m.cyl(0.25, 0.04, (0, 0, CROWN + 0.03), p["dark_steel"], vertices=32)
        # the electrode: an insulated arm forward, a ball at the beam source
        a, b = Vector((0, 0.0, CROWN + 0.14)), Vector((0, fwd - 0.07, top - 0.01))
        m.cyl(0.04, 0.12, (0, 0, CROWN + 0.08), p["frame"], vertices=12)
        m.rod(tuple(a), tuple(b), 0.028, p["frame"], vertices=12)
        porcelain = mat("fam_porcelain", (0.78, 0.74, 0.66), 0.0, 0.25, noise=0.15)
        for t_ in (0.35, 0.55, 0.75):
            m.cyl(0.05, 0.025, tuple(a.lerp(b, t_)), porcelain, axis="y", vertices=16)
        m.sphere(0.075, (0, fwd, top), electrode)
        # a targeting eye under the arm, on the neck
        m.box((0.2, 0.14, 0.14), (0, 0.34, 0.3), p["dark_steel"], 0.03)
        m.cyl(0.04, 0.03, (0, 0.42, 0.3), p["glass"], axis="y", vertices=16)
        # tier equipment
        if t >= 2:
            m.box((0.66, 0.62, 0.035), (0, 0.02, 0.14), p["trim"], 0.01)
            m.rivets((-0.22, 0.33, 0.33), (0.22, 0.33, 0.33), 4, (0, 1, 0))
        if t >= 3:
            m.torus(0.26, 0.04, (0, 0, CROWN - 0.22), aluminium)  # second, smaller ring
            m.status_lights([(sx * 0.2, -0.58, 0.3) for sx in (-1, 1)], r=0.03)
            m.sight_port((0.33, 0.02, 0.25), r=0.045, facing=(1, 0, 0))
        if t >= 4:
            for sx in (-1, 1):  # side electrodes and titanium cheeks
                m.box((0.04, 0.42, 0.26), (sx * 0.34, 0.04, 0.24), p["titanium"], 0.01)
                m.rod((sx * 0.42, 0, CROWN), (sx * 0.58, 0.12, CROWN + 0.12), 0.02, p["frame"], vertices=10)
                m.sphere(0.045, (sx * 0.58, 0.12, CROWN + 0.12), electrode)
            for k in range(4):
                m.box((0.36, 0.02, 0.12), (0, -0.44 + 0.05 * k, 0.43), p["frame"], 0.004)
        if t >= 5:
            m.torus(0.345, 0.02, (0, 0, CROWN + 0.095), p["gold"])
            m.conduits([[(sx * 0.12, -0.3, 0.42), (sx * 0.12, -0.12, 0.5)] for sx in (-1, 1)], r=0.02)
        if t >= 6:
            m.core((0, 0, CROWN + 0.13), r=0.08)
            m.crystals((0, -0.36, 0.5), count=3, size=0.16, seed=9)


# ---------------------------------------------------------------- arcs (glow animations)

def arcs(m):
    """The glow-only arc animations; each frame is a frame group."""
    bolt = kit.emitter("fam_tesla_arc", ARC, 2.2)
    crown_z = PIVOT + CROWN
    # idle: terminals to the well rim, one or two at a time
    m.anim("idle", "glow", IDLE)
    rnd = random.Random(5)
    for f, group in enumerate(m.frame_groups("idle")):
        with m.under(group):
            for x, y in rnd.sample(STACKS, rnd.choice((1, 2, 2, 3))):
                a = rnd.uniform(-0.6, 0.6) + math.atan2(y, x)
                rim = (0.5 * math.cos(a), 0.5 * math.sin(a), PIVOT)
                arc(m, (x, y, STACK_TOP), rim, rnd, bolt, jitter=0.1)
    # crown: short sparks crawling on the deployed toroid
    m.anim("crown", "glow", CROWN_FRAMES)
    rnd = random.Random(8)
    for f, group in enumerate(m.frame_groups("crown")):
        with m.under(group):
            for k in range(rnd.choice((2, 3, 3, 4))):
                a = rnd.uniform(0, 2 * math.pi)
                b = a + rnd.uniform(0.5, 1.2) * rnd.choice((-1, 1))
                r0, r1 = 0.44, 0.44 + rnd.uniform(0.04, 0.16)
                p0 = (r0 * math.cos(a), r0 * math.sin(a), crown_z + rnd.uniform(-0.04, 0.04))
                p1 = (r1 * math.cos(b), r1 * math.sin(b), crown_z + rnd.uniform(-0.12, 0.18))
                arc(m, p0, p1, rnd, bolt, jitter=0.05, r=0.009, segments=5)
    # flash: the discharge, big arcs off the crown fading out
    m.anim("flash", "glow", FLASH)
    rnd = random.Random(13)
    for f, group in enumerate(m.frame_groups("flash")):
        fade = 1 - f / FLASH
        with m.under(group):
            m.torus(0.4, 0.05 + 0.08 * fade, (0, 0, crown_z), kit.emitter(f"fam_tesla_flash_{f}", ARC, 0.45 * fade + 0.05))
            for k in range(max(1, int(6 * fade))):
                a = rnd.uniform(0, 2 * math.pi)
                length = rnd.uniform(0.4, 0.9) * (0.5 + fade)
                p0 = (0.44 * math.cos(a), 0.44 * math.sin(a), crown_z)
                p1 = ((0.44 + length) * math.cos(a), (0.44 + length) * math.sin(a),
                      crown_z + rnd.uniform(-0.5, 0.3))
                arc(m, p0, p1, rnd, bolt, jitter=0.1, r=0.012)
    # led: 0 to 4 bars of the charge indicator
    m.anim("led", "glow", LED_BARS + 1)
    led = kit.emitter("fam_tesla_led", ARC, 1.6)
    slope = math.atan2((1.52 - 1.368) * math.cos(math.pi / 8), 0.42)
    for f, group in enumerate(m.frame_groups("led")):
        with m.under(group):
            for k in range(f):
                z = 0.26 + 0.05 * k
                m.box((0.2, 0.02, 0.022), (0.62, -1.362 + (z - 0.32) * math.tan(slope), z), led, 0.004,
                      rotation=(-slope, 0, 0))


def build(m):
    base, head = turret.turret_groups(m, pivot=PIVOT, sink=SINK)
    with m.under(base):
        tesla_base(m)
    tesla_head(m, head)
    arcs(m)
    turret.aim_icon(m)


def render(stage, m):
    """The turret (render_turret), then the arc animations: glow only, the
    base (and the deployed head, for the crown) hiding what is behind them."""
    t = m.turret
    base, head = kit.descendants(t["base"]), kit.descendants(t["head"])
    if frames.FEW:  # quick look while iterating: 8 head directions, 2 raising frames
        turret.DIRECTIONS, turret.RAISING = 8, 2
    meta = turret.render_turret(stage, m)
    t["head"].rotation_euler = (0, 0, 0)
    t["head"].location = (0, 0, PIVOT)
    for name, line in (("idle", 8), ("crown", 6), ("flash", 5), ("led", 5)):
        spec = m.anims[name]
        holdout = base if name in ("idle", "led") else base + head
        meta["parts"][name] = frames.render_frames(stage, name, spec["frames"], lambda k: None, spec["members"],
                                                   passes=("glow",), holdout=holdout, line=line,
                                                   margin=kit.GLOW_MARGIN)
    return meta


FAMILY = {"key": "tesla-turret", "build": build, "render": render, "icon_view": (0, 45)}

