"""Item icons of the base buildings that keep their vanilla entity (pipes,
chests, lamps, combinators, rail, vehicles, silo...): only the icon."""

import math

from . import P, mat, lit, picture, group, prism, polygon, slab, lathe, tube, star, glow_light, rim

AMBER_LIGHT = (1.0, 0.62, 0.18)


# ---------------------------------------------------------------- pipes

def flange(m, x, r=0.2):
    p = P(m)
    m.cyl(r, 0.08, (x, 0, 0), p["dark_steel"], axis="x", vertices=32)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.cyl(0.018, 0.1, (x, (r - 0.04) * math.cos(a), (r - 0.04) * math.sin(a)), p["steel"], axis="x", vertices=8)


@picture("item-pipe", (20, 35))
def pipe(m):
    p = P(m)
    with group(m, (0, 0, 0.25), (0, -0.35, 0.3)):
        m.cyl(0.14, 1.0, (0, 0, 0), p["iron"], axis="x", vertices=32)
        for x in (-0.48, 0.48):
            flange(m, x)
        m.cyl(0.145, 0.1, (0, 0, 0), p["amber"], axis="x", vertices=32)
    rim(m, 50)


@picture("item-pipe-to-ground", (20, 35))
def pipe_to_ground(m):
    p = P(m)
    m.box((0.6, 0.6, 0.3), (0.15, 0, 0.15), mat("concrete", (0.5, 0.49, 0.47), 0.0, 0.9, noise=0.4), 0.04)
    m.box((0.5, 0.5, 0.04), (0.15, 0, 0.31), p["hazard"], 0.01)
    with group(m, (0, 0, 0.45), (0, 0, 0)):
        m.cyl(0.14, 0.6, (-0.2, 0, 0), p["iron"], axis="x", vertices=32)
        flange(m, -0.48)
    m.sphere(0.16, (0.15, 0, 0.45), p["iron"])
    m.cyl(0.14, 0.2, (0.15, 0, 0.35), p["iron"], vertices=32)
    rim(m, 50)


def valve(m, arrow_color):
    p = P(m)
    pipe(m)
    m.cyl(0.08, 0.15, (0, 0, 0.45), p["steel"], vertices=16)
    m.torus(0.15, 0.025, (0, 0, 0.53), arrow_color)
    for k in range(3):
        a = k * math.pi / 3
        m.box((0.3, 0.02, 0.02), (0, 0, 0.53), arrow_color, 0.005, rotation=(0, 0, a))


@picture("item-one-way-valve", (20, 35))
def one_way_valve(m):
    valve(m, P(m)["blue_paint"])


@picture("item-overflow-valve", (20, 35))
def overflow_valve(m):
    valve(m, P(m)["red"])


@picture("item-top-up-valve", (20, 35))
def top_up_valve(m):
    valve(m, P(m)["green_paint"])


# ---------------------------------------------------------------- chests

def crate(m, body, edge, lid=None, w=0.8, h=0.66):
    m.box((w, w * 0.8, h), (0, 0, h / 2), body, 0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.07, 0.07, h + 0.01), (sx * (w / 2 - 0.02), sy * (w * 0.4 - 0.02), h / 2), edge, 0.01)
    m.box((w + 0.02, w * 0.8 + 0.02, 0.06), (0, 0, h - 0.03), lid or edge, 0.015)
    m.box((w + 0.02, w * 0.8 + 0.02, 0.05), (0, 0, 0.03), edge, 0.015)


@picture("item-wooden-chest", (20, 35))
def wooden_chest(m):
    p = P(m)
    wood = mat("crate_wood", (0.48, 0.3, 0.15), 0.0, 0.75, noise=0.35)
    crate(m, wood, p["iron"])
    for z in (0.22, 0.44):
        m.box((0.81, 0.65, 0.012), (0, 0, z), mat("crate_wood_dark", (0.3, 0.18, 0.09), 0, 0.8), 0)
    m.box((0.12, 0.04, 0.1), (0, -0.33, 0.55), p["dark_steel"], 0.01)


@picture("item-iron-chest", (20, 35))
def iron_chest(m):
    p = P(m)
    crate(m, p["iron"], p["dark_steel"])
    for x in (-0.25, 0.0, 0.25):
        m.sphere(0.018, (x, -0.325, 0.6), p["dark_steel"])
        m.sphere(0.018, (x, -0.325, 0.07), p["dark_steel"])
    m.box((0.14, 0.04, 0.12), (0, -0.33, 0.52), p["steel"], 0.01)


@picture("item-steel-chest", (20, 35))
def steel_chest(m):
    p = P(m)
    blued = mat("blued_steel", (0.30, 0.33, 0.40), 0.95, 0.3, noise=0.15)
    crate(m, blued, p["dark_steel"], p["steel"])
    m.box((0.6, 0.03, 0.36), (0, -0.33, 0.33), mat("steel_face", (0.42, 0.45, 0.52), 0.95, 0.22), 0.01)
    m.box((0.16, 0.05, 0.12), (0, -0.345, 0.52), p["amber"], 0.015)


LOGISTIC = {
    "active-provider": (0.55, 0.2, 0.8),
    "passive-provider": (0.8, 0.12, 0.1),
    "storage": (0.9, 0.65, 0.1),
    "buffer": (0.15, 0.65, 0.2),
    "requester": (0.15, 0.35, 0.9),
}


def logistic_chest(m, kind):
    p = P(m)
    color = LOGISTIC[kind]
    # painted all over in the chest colour (like the merged chests), a darker
    # tinted lid, the steel frame for contrast
    paint = mat("logi_" + kind + "-chest", color, 0.35, 0.45, noise=0.12)
    tinted = mat("logi_roof_" + kind + "-chest", tuple(c * 0.55 for c in color), 0.45, 0.4, noise=0.15)
    crate(m, paint, p["dark_steel"], tinted)
    m.box((0.6, 0.03, 0.3), (0, -0.33, 0.3), tinted, 0.01)
    m.box((0.6, 0.62, 0.012), (0, 0, 0.665), paint, 0.003)  # a band of colour across the lid
    # the robot hatch on the lid, its lamp in the chest colour
    m.box((0.36, 0.3, 0.03), (0, 0, 0.67), p["dark_steel"], 0.01)
    m.sphere(0.04, (0.28, -0.22, 0.68), lit("logi_lamp_" + kind, color, 3))
    star(0.06, 0.012, (0, -0.35, 0.3), p["duo_star"], (math.pi / 2, 0, 0))


def on_its_tile(builder):
    """A chest as built: the icon model lower and shallower, its back moved
    forward so the whole picture stays inside its tile (the game draws height
    above the footprint: back edge + height must stay within the box)."""
    def build(m):
        with group(m, (0, -0.205, 0), scale=(1, 0.8, 0.58)):
            builder(m)
    return build


# pictures: item-active-provider-chest item-passive-provider-chest item-storage-chest item-buffer-chest item-requester-chest
for _kind in LOGISTIC:
    picture(f"item-{_kind}-chest", (20, 35))((lambda k: lambda m: logistic_chest(m, k))(_kind))


# ---------------------------------------------------------------- circuit network

@picture("item-small-lamp", (15, 30))
def small_lamp(m):
    p = P(m)
    m.box((0.5, 0.5, 0.1), (0, 0, 0.05), p["dark_steel"], 0.02)
    m.cyl(0.08, 0.4, (0, 0, 0.3), p["steel"], vertices=20)
    m.cyl(0.2, 0.06, (0, 0, 0.52), p["amber"], vertices=32)
    m.sphere(0.2, (0, 0, 0.6), lit("lamp_bulb", (1.0, 0.85, 0.55), 2.0, base=(1.0, 0.85, 0.6)), scale=(1, 1, 1.1))
    for k in range(4):
        a = k * math.pi / 2
        tube(m, [(0.2 * math.cos(a), 0.2 * math.sin(a), 0.55), (0.23 * math.cos(a), 0.23 * math.sin(a), 0.68),
                 (0, 0, 0.83)], 0.012, p["steel"])
    glow_light(m, (0, -0.3, 0.6), (1.0, 0.8, 0.5), 15)


def combinator(m, symbol, accent):
    p = P(m)
    m.box((0.7, 0.55, 0.3), (0, 0, 0.15), p["gunmetal"], 0.03)
    m.box((0.72, 0.57, 0.05), (0, 0, 0.3), accent, 0.015)
    screen = lit("comb_screen", (1.0, 0.6, 0.15), 0.8)
    slab(m, 0.42, 0.3, 0.02, (0, -0.02, 0.32), mat("comb_glass", (0.03, 0.04, 0.05), 0.2, 0.2), r=0.03)
    for sx in (-1, 1):  # wire terminals
        m.cyl(0.04, 0.12, (sx * 0.28, 0.2, 0.38), p["copper"], vertices=12)
        m.sphere(0.045, (sx * 0.28, 0.2, 0.45), p["red" if sx < 0 else "green_paint"])
    z = 0.345
    if symbol == "+":
        m.box((0.2, 0.04, 0.01), (0, -0.02, z), screen, 0)
        m.box((0.04, 0.2, 0.01), (0, -0.02, z), screen, 0)
    elif symbol == ">":
        prism([(-0.08, 0.1), (0.1, 0.0), (-0.08, -0.1), (-0.08, -0.05), (0.02, 0.0), (-0.08, 0.05)], z - 0.005, z + 0.005,
              (0, -0.02, 0), screen, bevel=0)
    elif symbol == "c":
        for k in range(3):
            m.box((0.08, 0.04, 0.01), (-0.12 + 0.12 * k, -0.02 + 0.08 * (k % 2) - 0.04, z), screen, 0)
    else:  # selector: bars of growing length
        for k in range(3):
            m.box((0.08 + 0.07 * k, 0.04, 0.01), (-0.12 + 0.035 * k, -0.1 + 0.08 * k, z), screen, 0)


@picture("item-arithmetic-combinator", (15, 45))
def arithmetic_combinator(m):
    combinator(m, "+", P(m)["amber"])


@picture("item-decider-combinator", (15, 45))
def decider_combinator(m):
    combinator(m, ">", P(m)["blue_paint"])


@picture("item-constant-combinator", (15, 45))
def constant_combinator(m):
    combinator(m, "c", P(m)["red"])


@picture("item-selector-combinator", (15, 45))
def selector_combinator(m):
    combinator(m, "s", P(m)["green_paint"])


@picture("item-power-switch", (15, 35))
def power_switch(m):
    p = P(m)
    m.box((0.6, 0.4, 0.5), (0, 0, 0.25), p["gunmetal"], 0.03)
    m.box((0.5, 0.04, 0.12), (0, -0.2, 0.42), p["hazard"], 0.01)
    m.cyl(0.07, 0.1, (0.0, -0.22, 0.22), p["dark_steel"], axis="y", vertices=20)
    m.rod((0.0, -0.25, 0.22), (0.18, -0.3, 0.48), 0.03, p["steel"])
    m.sphere(0.06, (0.18, -0.3, 0.5), p["red"])
    m.sphere(0.035, (-0.2, -0.21, 0.12), lit("switch_lamp", (0.3, 1.0, 0.3), 3))


@picture("item-programmable-speaker", (15, 30))
def programmable_speaker(m):
    p = P(m)
    m.box((0.4, 0.4, 0.1), (0, 0, 0.05), p["dark_steel"], 0.02)
    m.cyl(0.05, 0.4, (0, 0, 0.3), p["steel"], vertices=16)
    with group(m, (0, 0, 0.6), (math.pi / 2 - 0.2, 0, 0)):
        lathe(m, [(0.08, -0.12), (0.12, 0.0), (0.3, 0.12), (0.32, 0.14)], (0, 0, 0), p["amber"], cap_top=False)
        m.cyl(0.29, 0.01, (0, 0, 0.11), p["gunmetal"], vertices=40)
        m.sphere(0.08, (0, 0, 0.12), p["dark_steel"], scale=(1, 1, 0.5))


@picture("item-display-panel", (10, 30))
def display_panel(m):
    p = P(m)
    m.box((0.8, 0.12, 0.55), (0, 0, 0.4), p["gunmetal"], 0.03)
    m.box((0.68, 0.02, 0.42), (0, -0.065, 0.4), lit("display", (1.0, 0.62, 0.18), 0.6), 0.005)
    star(0.12, 0.01, (0, -0.08, 0.4), mat("display_mark", (0.1, 0.05, 0.02), 0, 0.5), (math.pi / 2, 0, 0))
    m.box((0.1, 0.1, 0.14), (0, 0, 0.07), p["dark_steel"], 0.01)
    m.box((0.4, 0.3, 0.04), (0, 0, 0.02), p["dark_steel"], 0.01)


# ---------------------------------------------------------------- rail

@picture("item-rail", (25, 40))
def rail(m):
    p = P(m)
    wood = mat("sleeper", (0.3, 0.2, 0.12), 0.0, 0.85, noise=0.4)
    for k in range(5):
        m.box((0.16, 0.8, 0.07), (-0.4 + 0.2 * k, 0, 0.035), wood, 0.01)
    for y in (-0.22, 0.22):
        m.box((1.05, 0.05, 0.05), (0, y, 0.095), p["iron"], 0.008)
        m.box((1.05, 0.08, 0.02), (0, y, 0.075), p["dark_steel"], 0.004)


def signal_post(m, lights):
    p = P(m)
    m.box((0.3, 0.3, 0.06), (0, 0, 0.03), p["dark_steel"], 0.01)
    m.cyl(0.04, 0.9, (0, 0, 0.45), p["steel"], vertices=16)
    n = len(lights)
    m.box((0.22, 0.12, 0.12 + 0.17 * n), (0, -0.02, 0.92 - 0.085 * n), p["gunmetal"], 0.03)
    for k, color in enumerate(lights):
        z = 0.92 - 0.06 - 0.17 * k
        m.cyl(0.065, 0.02, (0, -0.085, z), lit(f"signal_{k}_{n}_{color}", color, 1.1, base=tuple(0.4 * c for c in color)), axis="y", vertices=20)
        m.box((0.16, 0.08, 0.02), (0, -0.11, z + 0.075), p["dark_steel"], 0.005)


@picture("item-rail-signal", (15, 20))
def rail_signal(m):
    signal_post(m, [(1.0, 0.15, 0.1), (1.0, 0.65, 0.1), (0.2, 1.0, 0.25)])


@picture("item-rail-chain-signal", (15, 20))
def rail_chain_signal(m):
    signal_post(m, [(0.25, 0.5, 1.0), (1.0, 0.65, 0.1), (0.25, 0.5, 1.0)])


@picture("item-train-stop", (15, 25))
def train_stop(m):
    p = P(m)
    m.box((0.4, 0.4, 0.08), (0, 0, 0.04), p["dark_steel"], 0.01)
    m.cyl(0.05, 1.0, (0, 0, 0.5), p["steel"], vertices=16)
    m.box((0.6, 0.06, 0.32), (0.18, 0, 0.82), p["amber"], 0.02)
    m.box((0.5, 0.07, 0.2), (0.18, 0, 0.82), p["gunmetal"], 0.01)
    m.sphere(0.07, (0, 0, 1.05), lit("stop_lamp", AMBER_LIGHT, 3))
    prism([(0, 0.06), (0.12, 0.0), (0, -0.06)], -0.04, 0.04, (0.23, -0.0, 0.82), lit("stop_arrow", AMBER_LIGHT, 1.5),
          (math.pi / 2, 0, 0), bevel=0)


# ---------------------------------------------------------------- vehicles

def wheel(m, location, r=0.13, w=0.1):
    p = P(m)
    m.cyl(r, w, location, p["rubber"], axis="y", vertices=32)
    m.cyl(r * 0.55, w + 0.01, location, p["steel"], axis="y", vertices=20)


@picture("item-car", (30, 35))
def car(m):
    p = P(m)
    m.box((0.95, 0.5, 0.18), (0, 0, 0.25), p["amber"], 0.05)
    m.box((0.5, 0.42, 0.2), (-0.1, 0, 0.43), p["amber"], 0.05, taper=0.8)
    m.box((0.36, 0.43, 0.13), (-0.08, 0, 0.45), mat("car_glass", (0.08, 0.12, 0.15), 0.3, 0.1), 0.02, taper=0.8)
    m.box((0.2, 0.52, 0.06), (0.4, 0, 0.32), p["dark_steel"], 0.02)
    for x in (-0.3, 0.3):
        for y in (-0.27, 0.27):
            wheel(m, (x, y, 0.13))
    for y in (-0.15, 0.15):
        m.sphere(0.04, (0.48, y, 0.27), lit("headlight", (1.0, 0.9, 0.7), 3))
    rim(m, 60)


@picture("item-tank", (30, 35))
def tank(m):
    p = P(m)
    for y in (-0.3, 0.3):  # tracks
        m.box((1.0, 0.18, 0.2), (0, y, 0.12), p["rubber"], 0.06)
        for x in (-0.35, -0.12, 0.12, 0.35):
            m.cyl(0.07, 0.19, (x, y, 0.1), p["steel"], axis="y", vertices=16)
    m.box((0.95, 0.5, 0.2), (0, 0, 0.3), p["olive"], 0.04, taper=0.9)
    m.cyl(0.24, 0.16, (-0.05, 0, 0.48), p["olive"], vertices=32)
    m.cyl(0.18, 0.08, (-0.05, 0, 0.6), p["olive"], vertices=32)
    m.cyl(0.04, 0.6, (0.4, 0, 0.5), p["gunmetal"], axis="x", vertices=16)
    m.cyl(0.055, 0.08, (0.68, 0, 0.5), p["dark_steel"], axis="x", vertices=16)
    m.box((0.96, 0.52, 0.04), (0, 0, 0.38), p["amber"], 0.01)
    rim(m, 60)


@picture("item-spidertron", (20, 30))
def spidertron(m):
    p = P(m)
    m.sphere(0.24, (0, 0, 0.62), p["gunmetal"], scale=(1, 1, 0.75))
    m.sphere(0.2, (0, 0, 0.7), p["amber"], scale=(1, 1, 0.6))
    for k in range(6):  # eyes
        a = -math.pi / 2 + (k - 2.5) * 0.25
        m.sphere(0.03, (0.21 * math.cos(a), 0.21 * math.sin(a), 0.66), lit("spider_eye", (1.0, 0.2, 0.1), 3))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        c, s = math.cos(a), math.sin(a)
        knee = (0.45 * c, 0.45 * s, 0.85)
        foot = (0.62 * c, 0.62 * s, 0.0)
        m.rod((0.18 * c, 0.18 * s, 0.6), knee, 0.025, p["dark_steel"])
        m.rod(knee, foot, 0.02, p["steel"])
        m.sphere(0.035, knee, p["amber"])
    rim(m, 60)


def bogies(m, length):
    p = P(m)
    for x in (-length / 2 + 0.18, length / 2 - 0.18):
        m.box((0.26, 0.4, 0.08), (x, 0, 0.1), p["dark_steel"], 0.02)
        for dx in (-0.07, 0.07):
            wheel(m, (x + dx, -0.2, 0.08), 0.07, 0.04)
            wheel(m, (x + dx, 0.2, 0.08), 0.07, 0.04)


@picture("item-locomotive", (30, 30))
def locomotive(m):
    p = P(m)
    bogies(m, 1.0)
    m.box((1.0, 0.44, 0.08), (0, 0, 0.18), p["dark_steel"], 0.02)
    m.box((0.66, 0.4, 0.34), (-0.12, 0, 0.39), p["amber"], 0.04)
    m.box((0.3, 0.42, 0.42), (0.3, 0, 0.43), p["amber"], 0.04)
    m.box((0.06, 0.38, 0.14), (0.45, 0, 0.55), mat("car_glass", (0.08, 0.12, 0.15), 0.3, 0.1), 0.01)
    m.box((1.0, 0.45, 0.04), (0, 0, 0.3), p["dark_steel"], 0.01)
    for x in (-0.3, -0.1, 0.1):
        m.box((0.12, 0.3, 0.05), (x, 0, 0.58), p["gunmetal"], 0.01)
    m.sphere(0.04, (0.46, 0, 0.35), lit("headlight", (1.0, 0.9, 0.7), 3))
    rim(m, 60)


@picture("item-cargo-wagon", (30, 30))
def cargo_wagon(m):
    p = P(m)
    bogies(m, 1.0)
    m.box((1.0, 0.44, 0.08), (0, 0, 0.18), p["dark_steel"], 0.02)
    m.box((0.96, 0.42, 0.36), (0, 0, 0.4), p["iron"], 0.03)
    for x in (-0.36, -0.12, 0.12, 0.36):
        m.box((0.04, 0.43, 0.36), (x, 0, 0.4), p["dark_steel"], 0.005)
    m.box((0.3, 0.43, 0.08), (0, 0, 0.5), p["amber"], 0.01)


@picture("item-fluid-wagon", (30, 30))
def fluid_wagon(m):
    p = P(m)
    bogies(m, 1.0)
    m.box((1.0, 0.44, 0.08), (0, 0, 0.18), p["dark_steel"], 0.02)
    m.cyl(0.2, 0.86, (0, 0, 0.42), p["steel"], axis="x", vertices=40)
    for x in (-0.43, 0.43):
        m.sphere(0.2, (x, 0, 0.42), p["steel"], scale=(0.35, 1, 1))
    m.cyl(0.205, 0.1, (0, 0, 0.42), p["amber"], axis="x", vertices=40)
    m.cyl(0.06, 0.06, (0.2, 0, 0.64), p["dark_steel"], vertices=16)


@picture("item-artillery-wagon", (30, 30))
def artillery_wagon(m):
    p = P(m)
    bogies(m, 1.0)
    m.box((1.0, 0.44, 0.12), (0, 0, 0.2), p["olive"], 0.02)
    m.cyl(0.2, 0.12, (0, 0, 0.32), p["dark_steel"], vertices=32)
    m.box((0.36, 0.3, 0.2), (0, 0, 0.45), p["olive"], 0.04)
    with group(m, (0.15, 0, 0.5), (0, -0.45, 0)):
        m.cyl(0.05, 0.7, (0.35, 0, 0), p["gunmetal"], axis="x", vertices=16)
        m.cyl(0.065, 0.1, (0.68, 0, 0), p["dark_steel"], axis="x", vertices=16)
    m.box((1.0, 0.45, 0.03), (0, 0, 0.27), p["amber"], 0.005)


@picture("item-rocket-silo", (20, 35))
def rocket_silo(m):
    """A silo ring in the ground with the rocket's nose rising from it."""
    p = P(m)
    concrete = mat("concrete", (0.5, 0.49, 0.47), 0.0, 0.9, noise=0.4)
    m.box((1.0, 1.0, 0.18), (0, 0, 0.09), concrete, 0.04)
    m.ring(0.42, 0.32, 0.0, 0.24, (0, 0, 0), p["dark_steel"])
    m.ring(0.44, 0.42, 0.18, 0.22, (0, 0, 0), p["hazard"])
    m.cyl(0.33, 0.01, (0, 0, 0.17), mat("silo_pit", (0.02, 0.02, 0.02), 0, 0.9), vertices=40)
    lathe(m, [(0.17, 0.1), (0.17, 0.5)] + [(0.17 * math.cos(0.5 * math.pi * (k / 8) ** 1.2), 0.5 + 0.4 * math.sin(0.5 * math.pi * k / 8))
                                           for k in range(1, 9)], (0, 0, 0), p["white"])
    m.cyl(0.172, 0.06, (0, 0, 0.45), p["amber"], vertices=32)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.sphere(0.035, (sx * 0.42, sy * 0.42, 0.2), lit("silo_lamp", AMBER_LIGHT, 3))
    rim(m, 60)


@picture("item-cargo-landing-pad", (20, 40))
def cargo_landing_pad(m):
    p = P(m)
    prism(polygon(0.5, 8, math.pi / 8), 0, 0.12, (0, 0, 0), p["dark_steel"], bevel=0.02)
    prism(polygon(0.42, 8, math.pi / 8), 0.12, 0.15, (0, 0, 0), mat("concrete", (0.5, 0.49, 0.47), 0, 0.9, noise=0.4),
          bevel=0.01)
    m.torus(0.28, 0.025, (0, 0, 0.155), p["hazard"])
    star(0.14, 0.02, (0, 0, 0.16), p["duo_star"])
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.sphere(0.03, (0.46 * math.cos(a), 0.46 * math.sin(a), 0.13), lit("pad_lamp", AMBER_LIGHT, 3))
    rim(m, 50)
