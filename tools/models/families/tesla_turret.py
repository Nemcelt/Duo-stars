"""Tesla turret (4x4, Fulgora), after the base game's: an open ring of conduit
on the ground, four sloped struts from it to a central neck, transformer boxes
and holmium cans between them, and a big painted ball turning on the neck,
with a deep steel mouth in front where the electrode glows, three prongs on
its crown and a spike on each side. The head turns in 64 directions.

Electric glow, rendered as glow-only animations: arcs between the strut
terminals and the neck while folded (`idle`), arcs crawling on the ball
while deployed (`crown`), a discharge flash after each shot (`flash`), and a
4-bar charge indicator on the base (`led`, 5 frames: 0 to 4 bars).

Tiers: 1 steel and amber; 2 bronze bands and rivets; 3 blue lights, a
sight port; 4 titanium armour and radiator fins,
5 gold trim and violet conduits up the struts;
6 cryonite crystals and a cyan cell on the ball.
Rendered by gun_turret.render_turret, plus the arcs.
"""

import math
import random

from mathutils import Vector

from families import gun_turret as turret
from families import kit
from families import radar as frames

PIVOT = 0.66  # top of the neck
SINK = 0.26  # the head sinks this far into the neck when folded
CROWN = 0.42  # centre of the ball above the pivot
BALL = 0.56
R_RING = 1.52  # the ground ring
STACKS = [(sx * 0.98, sy * 0.98) for sx in (-1, 1) for sy in (-1, 1)]  # the strut terminals
STACK_TOP = 0.52
IDLE, CROWN_FRAMES, FLASH = 16, 12, 10
LED_BARS = 4
ARC = (0.62, 0.8, 1.0)  # the electric colour


def mat(name, *args, **kw):
    return kit.H["material"](name, *args, **kw)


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
    # the ground ring: a fat conduit with dark clamps, open inside
    m.torus(R_RING, 0.11, (0, 0, 0.13), p["steel"])
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        m.box((0.13, 0.28, 0.27), (R_RING * math.cos(a), R_RING * math.sin(a), 0.14), p["paint"] if k % 4 == 0 else
              p["dark_steel"], 0.03, rotation=(0, 0, a - math.pi / 2 + math.pi / 2))
    m.cyl(0.86, 0.06, (0, 0, 0.04), p["dark_steel"], vertices=56)
    m.torus(0.86, 0.035, (0, 0, 0.08), p["frame"])
    # the neck: a painted bulb, copper windings, the socket on top
    m.cone(0.62, 0.36, 0.4, (0, 0, 0.26), p["frame"], vertices=40)
    m.sphere(0.4, (0, 0, 0.36), p["paint"], scale=(1, 1, 0.6))
    for k in range(3):
        m.torus(0.35 - 0.015 * k, 0.035, (0, 0, 0.46 + 0.065 * k), p["copper"])
    m.cyl(0.33, 0.06, (0, 0, PIVOT - 0.03), p["dark_steel"], vertices=36)
    m.torus(0.33, 0.028, (0, 0, PIVOT), p["trim"] if t >= 2 else p["steel"])
    m.cyl(0.26, 0.02, (0, 0, PIVOT + 0.004), p["black"], vertices=32, bevel=0)
    # four sloped struts from the ring to the neck, an insulated terminal on each
    for x, y in STACKS:
        ux, uy = x / 0.98 * 0.707, y / 0.98 * 0.707
        a = math.atan2(uy, ux)
        m.rod((ux * 1.5, uy * 1.5, 0.14), (ux * 0.4, uy * 0.4, 0.5), 0.085, p["frame"], vertices=16)
        m.box((0.4, 0.24, 0.1), (ux * 1.48, uy * 1.48, 0.24), p["paint"], 0.03, rotation=(0, 0, a))
        for k in range(3):
            m.cyl(0.125 - 0.02 * k, 0.05, (ux * 1.36, uy * 1.36, 0.32 + 0.065 * k), porcelain, vertices=22)
        m.sphere(0.065, (x, y, STACK_TOP), p["copper"])
        for u in (0.35, 0.65):
            c = (ux * (1.5 - 1.1 * u), uy * (1.5 - 1.1 * u), 0.14 + 0.36 * u)
            m.sphere(0.115, c, p["trim"] if t >= 2 else p["dark_steel"], scale=(0.6, 0.6, 1))
        if t >= 5:
            m.conduits([[(ux * 1.24 + uy * 0.1, uy * 1.24 - ux * 0.1, 0.24), (ux * 0.5 + uy * 0.1, uy * 0.5 - ux * 0.1, 0.5)]],
                       r=0.026)
    # between the struts: transformer boxes left and right, holmium cans, a front cabinet
    for sx in (-1, 1):
        m.box((0.44, 0.62, 0.34), (sx * 1.12, 0.05, 0.22), p["paint_dark"], 0.05)
        m.box((0.48, 0.66, 0.05), (sx * 1.12, 0.05, 0.38), p["frame"], 0.015)
        for k in range(4):
            m.box((0.5, 0.05, 0.2), (sx * 1.12, -0.16 + 0.14 * k, 0.22), p["dark_steel"], 0.008)
        m.pipe_path([(sx * 0.92, 0.0, 0.42), (sx * 0.7, 0.0, 0.5), (sx * 0.42, 0.0, 0.4)], 0.045, p["rubber"])
        for y in (-0.08, 0.16):
            m.cyl(0.08, 0.1, (sx * 1.12, y, 0.45), holmium, vertices=20)
    for x in (-0.26, 0.0, 0.26):  # cans at the back, low
        m.cyl(0.11, 0.24, (x, 1.12, 0.16), p["dark_steel"], vertices=20)
        m.cyl(0.09, 0.05, (x, 1.12, 0.3), holmium, vertices=20)
    m.box((0.62, 0.34, 0.24), (0, -1.12, 0.16), p["frame"], 0.05)
    m.box((0.5, 0.03, 0.05), (0, -1.3, 0.08), p["hazard"], 0.008)
    # the charge indicator on the cabinet: four bars (lit by `led`)
    m.box((0.32, 0.03, 0.2), (0.12, -1.3, 0.19), p["dark_steel"], 0.01)
    if t >= 3:
        m.status_lights([(sx * 0.2, -1.12, 0.31) for sx in (-1, 1)], r=0.04)
        m.sight_port((-0.19, -1.3, 0.19), r=0.06)
    if t >= 4:
        for sx in (-1, 1):
            m.box((0.03, 0.5, 0.2), (sx * 1.38, 0.05, 0.22), p["titanium"], 0.01)
            m.box((0.34, 0.5, 0.025), (sx * 1.12, 0.05, 0.415), p["titanium"], 0.01)
    if t >= 5:
        m.torus(0.62, 0.02, (0, 0, 0.1), p["gold"])
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 0.62, -1.12, 0.06), count=3, size=0.32, seed=int(17 + sx))


# ---------------------------------------------------------------- the ball (head)

def tesla_head(m, head):
    p, t = m.p, m.tier
    electrode = mat("fam_tesla_electrode", (0.25, 0.32, 0.42), 0.6, 0.2, glow=ARC, cold=(0.35, 0.42, 0.5))
    z = CROWN
    with m.under(head):
        m.cyl(0.25, SINK + 0.1, (0, 0, -SINK / 2), p["dark_steel"], vertices=32)
        m.cyl(0.28, 0.08, (0, 0, 0.02), p["frame"], vertices=36)
        # the ball: painted, a seam ring round it, bolts
        m.sphere(BALL, (0, -0.02, z), p["paint"], scale=(1, 0.95, 0.94))
        m.torus(BALL * 0.985, 0.035, (0, -0.1, z), p["trim"] if t >= 2 else p["frame"], rotation=(math.pi / 2, 0, 0))
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            m.sphere(0.03, (0.46 * math.cos(a), 0.27, z + 0.44 * math.sin(a)), p["steel"])
        # the mouth: stepped steel collar, dark throat, glowing electrode
        m.cyl(0.4, 0.12, (0, 0.38, z), p["frame"], axis="y", vertices=44)
        m.cyl(0.33, 0.14, (0, 0.5, z), p["steel"], axis="y", vertices=44)
        m.torus(0.29, 0.05, (0, 0.6, z), p["dark_steel"], rotation=(math.pi / 2, 0, 0))
        m.cyl(0.27, 0.03, (0, 0.585, z), p["black"], axis="y", vertices=36, bevel=0)
        m.torus(0.18, 0.025, (0, 0.62, z), electrode, rotation=(math.pi / 2, 0, 0))
        m.cone(0.11, 0.05, 0.16, (0, 0.65, z), p["copper"], rotation=(-math.pi / 2, 0, 0), vertices=24)
        m.sphere(0.075, (0, 0.74, z), electrode)
        # three prongs on the crown, a spike on each side
        for x in (-0.16, 0.0, 0.16):
            m.cyl(0.045, 0.12, (x, -0.06, z + BALL * 0.94 - 0.03 - abs(x) * 0.3), p["dark_steel"], vertices=14)
            m.sphere(0.05, (x, -0.06, z + BALL * 0.94 + 0.04 - abs(x) * 0.3), p["steel"])
        for sx in (-1, 1):
            m.cyl(0.13, 0.08, (sx * 0.54, -0.02, z), p["dark_steel"], axis="x", vertices=24)
            m.cone(0.07, 0.0, 0.26, (sx * 0.7, -0.02, z), p["silver"], rotation=(0, sx * math.pi / 2, 0), vertices=16)
            # cooling tubes over the back
            m.pipe_path([(sx * 0.2, -0.1, z + 0.5), (sx * 0.26, -0.46, z + 0.34), (sx * 0.24, -0.58, z - 0.02),
                         (sx * 0.16, -0.4, z - 0.36)], 0.045, p["pipe"])
        m.box((0.24, 0.12, 0.26), (0, -0.54, z), p["dark_steel"], 0.03)
        if t >= 3:
            m.status_lights([(sx * 0.07, -0.61, z + 0.05) for sx in (-1, 1)], r=0.03)
            m.sphere(0.07, (0.36, 0.2, z + 0.34), p["window"])
        if t >= 4:
            for sx in (-1, 1):
                m.pipe_path([(sx * 0.5 * math.cos(e), 0.14, z + 0.58 * math.sin(e)) for e in (0.35, 0.6, 0.85, 1.1)], 0.05,
                            p["titanium"])
        if t >= 5:
            m.torus(0.41, 0.022, (0, 0.44, z), p["gold"], rotation=(math.pi / 2, 0, 0))
            m.conduits([[(sx * 0.3, 0.3, z + 0.36), (sx * 0.33, -0.05, z + 0.45), (sx * 0.28, -0.38, z + 0.36)] for sx in (-1, 1)],
                       r=0.024)
        if t >= 6:
            m.core((0, 0.16, z + 0.5), r=0.09)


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
                rim = (0.34 * math.cos(a), 0.34 * math.sin(a), PIVOT)
                arc(m, (x, y, STACK_TOP), rim, rnd, bolt, jitter=0.1)
    # crown: short sparks crawling on the deployed ball
    m.anim("crown", "glow", CROWN_FRAMES)
    rnd = random.Random(8)
    for f, group in enumerate(m.frame_groups("crown")):
        with m.under(group):
            for k in range(rnd.choice((2, 3, 3, 4))):
                a = rnd.uniform(0, 2 * math.pi)
                b = a + rnd.uniform(0.5, 1.2) * rnd.choice((-1, 1))
                r0, r1 = BALL, BALL + rnd.uniform(0.04, 0.16)
                p0 = (r0 * math.cos(a), r0 * math.sin(a), crown_z + rnd.uniform(-0.04, 0.04))
                p1 = (r1 * math.cos(b), r1 * math.sin(b), crown_z + rnd.uniform(-0.2, 0.06))
                arc(m, p0, p1, rnd, bolt, jitter=0.05, r=0.009, segments=5)
    # flash: the discharge, big arcs off the crown fading out
    m.anim("flash", "glow", FLASH)
    rnd = random.Random(13)
    for f, group in enumerate(m.frame_groups("flash")):
        fade = 1 - f / FLASH
        with m.under(group):
            m.torus(BALL, 0.05 + 0.08 * fade, (0, 0, crown_z), kit.emitter(f"fam_tesla_flash_{f}", ARC, 0.45 * fade + 0.05))
            for k in range(max(1, int(6 * fade))):
                a = rnd.uniform(0, 2 * math.pi)
                length = rnd.uniform(0.16, 0.26) * (0.5 + 0.5 * fade)
                p0 = (BALL * math.cos(a), BALL * math.sin(a), crown_z)
                p1 = ((BALL + length) * math.cos(a), (BALL + length) * math.sin(a),
                      crown_z + rnd.uniform(-0.5, -0.02))
                arc(m, p0, p1, rnd, bolt, jitter=0.05, r=0.012)
    # led: 0 to 4 bars of the charge indicator
    m.anim("led", "glow", LED_BARS + 1)
    led = kit.emitter("fam_tesla_led", ARC, 1.6)
    for f, group in enumerate(m.frame_groups("led")):
        with m.under(group):
            for k in range(f):
                m.box((0.24, 0.02, 0.026), (0.12, -1.32, 0.12 + 0.046 * k), led, 0.004)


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

