"""Gleba: fruits, seeds, eggs, bacteria, nutrients and soils. Living matter
(glossy, veined, translucent) held in industrial steel: trays, dishes,
capsules and cradles with the Duo amber."""

import math
import random

from . import P, mat, lit, picture, group, prism, polygon, slab, lathe, tube, helix, star, glow_light, rim
from .science import sphere_profile

YUMAKO = (0.75, 0.08, 0.06)
JELLY = (0.85, 0.3, 0.75)


def flesh(name, color, roughness=0.3, sss=False):
    return mat("flesh_" + name, color, 0.0, roughness, noise=0.25, coat=(1.0, 1.0, 1.0))


def bumpy(m, radius, location, material, seed, lumps=7, scale=(1, 1, 1), spread=0.7):
    """A rounded organic mass: a sphere and a few smaller lumps around it."""
    rnd = random.Random(seed)
    x, y, z = location
    m.sphere(radius, location, material, scale=scale)
    for k in range(lumps):
        a, e = rnd.uniform(0, 2 * math.pi), rnd.uniform(-0.5, 0.8)
        d = radius * spread
        m.sphere(radius * rnd.uniform(0.4, 0.6), (x + d * math.cos(a) * math.cos(e) * scale[0],
                                                  y + d * math.sin(a) * math.cos(e) * scale[1],
                                                  z + d * math.sin(e) * scale[2]), material)


# ---------------------------------------------------------------- fruits

@picture("item-yumako", (15, 30))
def yumako(m):
    """Two glossy red fruits, lobed, with dark stems and a leaf."""
    skin = flesh("yumako", YUMAKO, 0.25)
    spot = mat("yumako_spot", (0.95, 0.7, 0.3), 0.0, 0.4)
    stem = mat("stem", (0.18, 0.12, 0.06), 0.0, 0.6, noise=0.3)
    leaf = mat("leaf", (0.2, 0.42, 0.08), 0.0, 0.4, coat=(1, 1, 1))
    rnd = random.Random(1)
    for (x, y, r) in ((-0.17, 0.1, 0.3), (0.22, -0.08, 0.25)):
        for k in range(4):  # four lobes
            a = k * math.pi / 2 + 0.3
            m.sphere(r * 0.72, (x + r * 0.32 * math.cos(a), y + r * 0.32 * math.sin(a), r * 0.95), skin,
                     scale=(1, 1, 1.15))
        for k in range(6):
            a, e = rnd.uniform(-math.pi, 0), rnd.uniform(-0.2, 0.8)
            m.sphere(0.018, (x + r * 0.98 * math.cos(a) * math.cos(e), y + r * 0.98 * math.sin(a) * math.cos(e),
                             r * 0.95 + r * 0.98 * math.sin(e)), spot, scale=(1, 1, 0.5))
        m.cyl(0.025, 0.14, (x, y, r * 1.85), stem, vertices=10)
    m.sphere(0.12, (-0.05, 0.12, 0.62), leaf, scale=(1, 0.45, 0.12)).rotation_euler = (0.3, -0.5, 0.4)
    rim(m, 70, color=(1.0, 0.8, 0.7))


@picture("item-yumako-mash", (15, 40))
def yumako_mash(m):
    """A steel tin full of red pulp, a scoop of it heaped over the rim."""
    p = P(m)
    pulp = flesh("mash", (0.65, 0.07, 0.04), 0.35)
    lathe(m, [(0.32, 0), (0.36, 0.3), (0.38, 0.32)], (0, 0, 0), p["steel"], cap_top=False)
    m.torus(0.37, 0.025, (0, 0, 0.32), p["amber"])
    m.cyl(0.34, 0.06, (0, 0, 0.28), pulp, vertices=40)
    bumpy(m, 0.2, (0.03, -0.03, 0.34), pulp, 4, 8, (1.3, 1.2, 0.6))
    m.sphere(0.04, (0.3, -0.3, 0.06), pulp, scale=(1.2, 1, 0.5))
    rim(m, 70)


@picture("item-jellynut", (15, 30))
def jellynut(m):
    """A ribbed violet pod with soft spines, split to show its pink jelly."""
    shell = flesh("jellynut", (0.42, 0.12, 0.45), 0.35)
    jelly = lit("jelly_inside", JELLY, 0.5, base=JELLY)
    m.sphere(0.36, (0, 0, 0.42), shell, scale=(1, 1, 1.15))
    for k in range(8):  # ribs and spines
        a = 2 * math.pi * k / 8
        pts = [(0.37 * math.sin(t) * math.cos(a), 0.37 * math.sin(t) * math.sin(a), 0.42 - 0.42 * math.cos(t))
               for t in (0.3, 0.9, 1.5, 2.1, 2.7)]
        tube(m, pts, 0.03, shell)
        for t in (1.0, 1.8):
            d = 0.4
            m.cone(0.025, 0.0, 0.12, (d * math.sin(t) * math.cos(a), d * math.sin(t) * math.sin(a), 0.42 - 0.45 * math.cos(t)),
                   shell, rotation=(0, t, a), vertices=8)
    m.sphere(0.2, (0.0, -0.25, 0.48), jelly, scale=(1, 0.5, 1.2))
    glow_light(m, (0, -0.6, 0.5), JELLY, 6)
    rim(m, 80, color=(1.0, 0.8, 1.0))


@picture("item-jelly", (20, 45))
def jelly(m):
    """Wobbling cubes of translucent pink jelly on a steel plate."""
    p = P(m)
    body = mat("jelly", JELLY, 0.0, 0.1, transmission=0.6, coat=(1, 1, 1))
    heart = lit("jelly_heart", JELLY, 0.6, base=JELLY)
    slab(m, 0.9, 0.7, 0.04, (0, 0, 0), p["steel"], r=0.2)
    for (x, y, z, s, a) in ((-0.2, 0.08, 0.04, 0.3, 0.2), (0.2, -0.05, 0.04, 0.27, -0.3), (0.0, 0.05, 0.3, 0.24, 0.5)):
        m.box((s, s, s * 0.9), (x, y, z + s * 0.45), body, 0.06, rotation=(0, 0, a))
        m.box((s * 0.45, s * 0.45, s * 0.4), (x, y, z + s * 0.45), heart, 0.04, rotation=(0, 0, a))
    glow_light(m, (0, -0.5, 0.3), JELLY, 6)
    rim(m, 80)


# ---------------------------------------------------------------- seeds

def seed_dish(m):
    """A small steel dish with the amber band: seeds are shown in it."""
    p = P(m)
    lathe(m, [(0.38, 0), (0.42, 0.08), (0.43, 0.1)], (0, 0, 0), p["steel"], cap_top=False)
    m.torus(0.43, 0.02, (0, 0, 0.1), p["amber"])
    m.cyl(0.4, 0.02, (0, 0, 0.02), p["dark_steel"], vertices=48)


@picture("item-yumako-seed", (15, 45))
def yumako_seed(m):
    """Red-brown teardrop seeds in a dish, one sprouting."""
    seed = flesh("yumako_seed", (0.45, 0.1, 0.05), 0.3)
    sprout = mat("sprout", (0.35, 0.7, 0.15), 0.0, 0.4, coat=(1, 1, 1))
    seed_dish(m)
    rnd = random.Random(5)
    for k in range(6):
        a = 2 * math.pi * k / 6 + rnd.uniform(-0.2, 0.2)
        d = 0.2 if k else 0
        obj = m.sphere(0.1, (d * math.cos(a), d * math.sin(a), 0.1), seed, scale=(1.4, 0.9, 0.8))
        obj.rotation_euler = (0, 0, a)
    tube(m, [(0, 0, 0.15), (0.02, -0.02, 0.3), (0.08, -0.05, 0.42)], 0.02, sprout)
    m.box((0.14, 0.06, 0.01), (0.12, -0.06, 0.43), sprout, 0.03, rotation=(0.2, 0.3, 0.5))
    rim(m, 70)


@picture("item-jellynut-seed", (15, 45))
def jellynut_seed(m):
    """Small ribbed violet seed pods in a dish."""
    shell = flesh("jellynut", (0.42, 0.12, 0.45), 0.35)
    seed_dish(m)
    for k in range(5):
        a = 2 * math.pi * k / 5
        d = 0.2 if k else 0
        x, y = d * math.cos(a), d * math.sin(a)
        m.sphere(0.1, (x, y, 0.14), shell, scale=(1, 1, 1.2))
        for j in range(5):
            b = 2 * math.pi * j / 5
            m.sphere(0.03, (x + 0.09 * math.cos(b), y + 0.09 * math.sin(b), 0.14), shell, scale=(1, 1, 2.5))
    rim(m, 80, color=(1.0, 0.8, 1.0))


@picture("item-tree-seed", (15, 30))
def tree_seed(m):
    """A big seed in a steel planting collar, its shoot unfurling."""
    p = P(m)
    husk = mat("husk", (0.4, 0.26, 0.12), 0.0, 0.55, noise=0.35)
    cap = mat("husk_cap", (0.25, 0.16, 0.08), 0.0, 0.8, noise=0.5)
    sprout = mat("sprout", (0.35, 0.7, 0.15), 0.0, 0.4, coat=(1, 1, 1))
    m.cyl(0.3, 0.12, (0, 0, 0.06), p["dark_steel"], vertices=40)
    m.torus(0.3, 0.025, (0, 0, 0.12), p["amber"])
    m.sphere(0.22, (0, 0, 0.3), husk, scale=(1, 1, 1.25))
    m.sphere(0.23, (0, 0, 0.42), cap, scale=(1, 1, 0.5))
    tube(m, [(0, 0, 0.5), (0.03, -0.02, 0.65), (0.1, -0.04, 0.78), (0.18, -0.03, 0.82)], 0.022, sprout)
    for s in (-1, 1):
        m.box((0.18, 0.08, 0.012), (0.1 + s * 0.08, -0.04, 0.75), sprout, 0.035, rotation=(0.2, s * 0.5, s * 0.4))
    rim(m, 70)


# ---------------------------------------------------------------- eggs

def cradle(m):
    """Three steel claws on a ring base holding an egg."""
    p = P(m)
    m.cyl(0.3, 0.08, (0, 0, 0.04), p["dark_steel"], vertices=40)
    m.torus(0.3, 0.025, (0, 0, 0.08), p["amber"])
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        tube(m, [(0.24 * math.cos(a), 0.24 * math.sin(a), 0.08), (0.34 * math.cos(a), 0.34 * math.sin(a), 0.3),
                 (0.28 * math.cos(a), 0.28 * math.sin(a), 0.48)], 0.028, p["steel"])


@picture("item-biter-egg", (15, 30))
def biter_egg(m):
    """A leathery violet egg veined with glowing red, held in a steel cradle."""
    shell = flesh("biter_egg", (0.32, 0.14, 0.28), 0.45)
    vein = lit("egg_vein", (1.0, 0.25, 0.2), 0.9, base=(0.5, 0.08, 0.06))
    cradle(m)
    m.sphere(0.3, (0, 0, 0.45), shell, scale=(1, 1, 1.3))
    rnd = random.Random(7)
    for k in range(6):
        a = 2 * math.pi * k / 6 + rnd.uniform(-0.2, 0.2)
        pts = [(0.31 * math.sin(t) * math.cos(a + 0.2 * math.sin(3 * t)), 0.31 * math.sin(t) * math.sin(a + 0.2 * math.sin(3 * t)),
                0.45 - 0.39 * math.cos(t)) for t in (0.4, 0.9, 1.4, 1.9, 2.4)]
        tube(m, pts, 0.012, vein)
    glow_light(m, (0, -0.5, 0.45), (1.0, 0.3, 0.2), 8)
    rim(m, 80)


@picture("item-pentapod-egg", (15, 30))
def pentapod_egg(m):
    """A pale green, spotted egg with five ridges, in a steel cradle."""
    shell = flesh("pentapod_egg", (0.55, 0.65, 0.35), 0.35)
    ridge = flesh("pentapod_ridge", (0.35, 0.45, 0.18), 0.4)
    spot = mat("pentapod_spot", (0.2, 0.25, 0.1), 0.0, 0.5)
    cradle(m)
    m.sphere(0.3, (0, 0, 0.47), shell, scale=(1, 1, 1.35))
    for k in range(5):
        a = 2 * math.pi * k / 5
        pts = [(0.305 * math.sin(t) * math.cos(a), 0.305 * math.sin(t) * math.sin(a), 0.47 - 0.405 * math.cos(t))
               for t in (0.3, 0.9, 1.5, 2.1, 2.7)]
        tube(m, pts, 0.03, ridge)
    rnd = random.Random(3)
    for k in range(10):
        a, t = rnd.uniform(-math.pi * 0.9, -0.1), rnd.uniform(0.6, 2.4)
        m.sphere(0.03, (0.3 * math.sin(t) * math.cos(a), 0.3 * math.sin(t) * math.sin(a), 0.47 - 0.4 * math.cos(t)), spot,
                 scale=(1, 1, 0.6))
    rim(m, 80)


# ---------------------------------------------------------------- bacteria, nutrients, bioflux, spoilage

def petri(m, colony, glow_color, seed):
    p = P(m)
    m.cyl(0.42, 0.04, (0, 0, 0.02), p["dark_steel"], vertices=48)
    m.torus(0.42, 0.02, (0, 0, 0.04), p["amber"])
    gel = mat("agar", (0.75, 0.7, 0.45), 0.0, 0.2, transmission=0.4)
    m.cyl(0.38, 0.04, (0, 0, 0.06), gel, vertices=48)
    rnd = random.Random(seed)
    for k in range(16):
        a, d = rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 0.3)
        r = rnd.uniform(0.03, 0.08)
        bumpy(m, r, (d * math.cos(a), d * math.sin(a), 0.08), colony, seed + k, 3, (1, 1, 0.45), 0.8)
    lathe(m, [(0.4, 0.04), (0.4, 0.17), (0.38, 0.19), (0.001, 0.19)], (0, 0, 0), p["clear"], cap_top=False)
    glow_light(m, (0, -0.4, 0.3), glow_color, 6)
    rim(m, 60)


@picture("item-copper-bacteria", (10, 50))
def copper_bacteria(m):
    """A dish of copper-orange colonies, glinting with metal."""
    petri(m, mat("copper_colony", (0.85, 0.42, 0.18), 0.6, 0.3, emit=((1.0, 0.45, 0.15), 0.25)), (1.0, 0.5, 0.2), 10)


@picture("item-iron-bacteria", (10, 50))
def iron_bacteria(m):
    """A dish of iron-blue colonies, glinting with metal."""
    petri(m, mat("iron_colony", (0.35, 0.45, 0.65), 0.6, 0.3, emit=((0.35, 0.55, 1.0), 0.25)), (0.4, 0.6, 1.0), 20)


@picture("item-nutrients", (20, 45))
def nutrients(m):
    """Stacked pressed nutrient bars, amber-brown, wrapped in a steel band."""
    p = P(m)
    bar = mat("nutrient_bar", (0.55, 0.32, 0.1), 0.0, 0.45, noise=0.4, coat=(1, 0.9, 0.7))
    seam = lit("nutrient_seam", (1.0, 0.75, 0.3), 0.5, base=(0.6, 0.4, 0.15))
    for k in range(3):
        with group(m, (0.02 * k, -0.02 * k, 0.16 * k), (0, 0, 0.12 * k - 0.1)):
            slab(m, 0.7, 0.42, 0.14, (0, 0, 0), bar, r=0.06, bevel=0.03)
            for x in (-0.18, 0.0, 0.18):
                m.box((0.02, 0.42, 0.01), (x, 0, 0.142), seam, 0.0)
    m.box((0.1, 0.5, 0.5), (0.12, 0.0, 0.22), p["steel"], 0.01, rotation=(0, 0, 0.02))
    rim(m, 60)


@picture("item-bioflux", (15, 35))
def bioflux(m):
    """A sealed capsule of bright yellow-green flux: a living gel in glass."""
    p = P(m)
    flux = lit("bioflux", (0.6, 0.95, 0.1), 0.45, base=(0.35, 0.6, 0.05))
    with group(m, (0, 0, 0.3), (0, math.pi / 2, 0.35)):
        lathe(m, [(0.001, -0.48)] + [(0.24 * math.sin(t), -0.24 - 0.24 * math.cos(t)) for t in (0.5, 1.0, 1.5)] +
              [(0.24, 0.24)] + [(0.24 * math.cos(t), 0.24 + 0.24 * math.sin(t)) for t in (0.5, 1.0)] + [(0.001, 0.48)],
              (0, 0, 0), p["clear"])
        m.cyl(0.19, 0.56, (0, 0, 0), flux, vertices=40)
        for z in (-0.24, 0.24):
            m.sphere(0.17, (0, 0, z), flux)
        for z in (-0.05, 0.05):
            m.torus(0.25, 0.03, (0, 0, z), p["steel"])
        m.cyl(0.255, 0.05, (0, 0, 0), p["amber"], vertices=40)
        rnd = random.Random(2)
        for k in range(8):  # bubbles
            m.sphere(0.03, (rnd.uniform(-0.12, 0.12), -0.12, rnd.uniform(-0.35, 0.35)),
                     mat("bubble", (0.9, 1.0, 0.7), 0.0, 0.1, transmission=0.8))
    glow_light(m, (0, -0.5, 0.3), (0.7, 1.0, 0.2), 14)
    rim(m, 70)


@picture("item-spoilage", (20, 40))
def spoilage(m):
    """A brown, mouldy heap with green-grey fuzz."""
    rot = mat("spoilage", (0.22, 0.14, 0.07), 0.0, 0.5, noise=0.5)
    mould = mat("mould", (0.45, 0.5, 0.35), 0.0, 0.95, noise=0.5)
    bumpy(m, 0.3, (0, 0, 0.15), rot, 9, 9, (1.3, 1.1, 0.6), 0.9)
    rnd = random.Random(4)
    for k in range(8):
        a, d = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.05, 0.3)
        m.sphere(rnd.uniform(0.04, 0.07), (d * math.cos(a), d * math.sin(a), 0.26 + 0.1 * (1 - d / 0.3)), mould,
                 scale=(1, 1, 0.6))
    rim(m, 60)


# ---------------------------------------------------------------- soils

def soil_tray(m, crop, overgrowth, seed):
    """A steel tray of dark soil with the crop's shoots; overgrowth soil
    is alive: tendrils over the rim and fruit forming."""
    p = P(m)
    soil = mat("soil", (0.14, 0.09, 0.06), 0.0, 0.95, noise=0.5)
    m.box((0.9, 0.9, 0.22), (0, 0, 0.11), p["steel"], 0.03)
    m.box((0.82, 0.82, 0.22), (0, 0, 0.13), soil, 0.02)
    for x in (-0.45, 0.45):
        m.box((0.05, 0.92, 0.08), (x, 0, 0.2), p["amber"], 0.01)
    stem = mat("crop_stem_" + ("y" if crop == YUMAKO else "j"), tuple(0.5 * c for c in crop), 0.0, 0.4, coat=(1, 1, 1))
    tip = flesh("crop_tip_" + ("y" if crop == YUMAKO else "j"), crop, 0.3)
    rnd = random.Random(seed)
    spots = [(-0.22, -0.22), (0.22, -0.22), (-0.22, 0.22), (0.22, 0.22), (0, 0)]
    for (x, y) in spots:
        h = rnd.uniform(0.18, 0.28) * (1.6 if overgrowth else 1)
        top = (x + 0.04, y - 0.02, 0.24 + h)
        tube(m, [(x, y, 0.24), (x + 0.02, y - 0.01, 0.24 + h * 0.6), top], 0.016, stem)
        for s in (-1, 1):  # a pair of leaves and the bud
            leaf = m.sphere(0.07, (top[0] + s * 0.06, top[1], top[2] - 0.02), stem, scale=(1, 0.45, 0.12))
            leaf.rotation_euler = (0, s * -0.5, 0)
        m.sphere(0.035 * (1.6 if overgrowth else 1), (top[0], top[1], top[2] + 0.02), tip)
    if overgrowth:
        vine = mat("vine", (0.2, 0.38, 0.1), 0.0, 0.4, coat=(1, 1, 1))
        for k in range(4):
            a = k * math.pi / 2 + 0.3
            x, y = 0.45 * math.cos(a) * 1.2, 0.45 * math.sin(a) * 1.2
            tube(m, [(0.3 * math.cos(a), 0.3 * math.sin(a), 0.24), (x * 0.95, y * 0.95, 0.27), (x, y, 0.1),
                     (x * 1.05, y * 1.05, -0.02)], 0.025, vine)
        glow_light(m, (0, -0.5, 0.5), (0.6, 1.0, 0.3), 6)
    rim(m, 60)


@picture("item-artificial-yumako-soil", (15, 40))
def artificial_yumako_soil(m):
    soil_tray(m, YUMAKO, False, 1)


@picture("item-artificial-jellynut-soil", (15, 40))
def artificial_jellynut_soil(m):
    soil_tray(m, JELLY, False, 2)


@picture("item-overgrowth-yumako-soil", (15, 40))
def overgrowth_yumako_soil(m):
    soil_tray(m, YUMAKO, True, 3)


@picture("item-overgrowth-jellynut-soil", (15, 40))
def overgrowth_jellynut_soil(m):
    soil_tray(m, JELLY, True, 4)
