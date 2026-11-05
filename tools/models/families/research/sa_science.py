"""Space Age science packs, in the base packs' language (steel foot with the
amber band, steel cap, a glass vessel of glowing liquid). Each vessel tells
its planet: a basalt crucible of molten metal (Vulcanus), an hourglass wound
with a holmium coil (Fulgora), a living pod in steel claws (Gleba), an
insulated frosted dewar (Aquilo), a faceted crystal holding a dark star
(promethium, the solar system edge)."""

import math
import random

from . import P, mat, lit, picture, lathe, tube, helix, glow_light, rim
from .science import BASE, clip, foot_and_cap, vessel, sphere_profile


@picture("item-metallurgic-science-pack", (15, 30))
def metallurgic(m):
    """A squat crucible of molten metal, ribbed with basalt and tungsten."""
    p = P(m)
    prof = [(0.24, BASE), (0.34, BASE + 0.12), (0.37, 0.42), (0.33, 0.56), (0.2, 0.7), (0.11, 0.78), (0.1, 0.9)]
    vessel(m, "molten", prof, (1.0, 0.26, 0.02), 0.55, 0.7)
    basalt = mat("basalt", (0.07, 0.065, 0.065), 0.1, 0.8, noise=0.4)
    tungsten = mat("tungsten", (0.22, 0.24, 0.3), 0.95, 0.35, noise=0.15)
    for k in range(6):  # basalt ribs hugging the belly
        a = 2 * math.pi * k / 6 + 0.3
        pts = [(r * 1.04 * math.cos(a), r * 1.04 * math.sin(a), z) for r, z in prof[:5]]
        tube(m, pts, 0.035, basalt)
    for z, r in ((BASE + 0.12, 0.35), (0.5, 0.36)):
        m.torus(r, 0.028, (0, 0, z), tungsten)
    foot_and_cap(m, 0.88, 0.1)
    glow_light(m, (0.0, -0.5, 0.4), (1.0, 0.45, 0.1), 15, 0.3)
    rim(m, 90, color=(1.0, 0.7, 0.45))


@picture("item-electromagnetic-science-pack", (15, 30))
def electromagnetic(m):
    """An hourglass of magenta charge, a holmium coil wound on its waist."""
    p = P(m)
    prof = [(0.2, BASE), (0.3, BASE + 0.06), (0.31, 0.27), (0.22, 0.4), (0.09, 0.5), (0.22, 0.6), (0.29, 0.7),
            (0.26, 0.8), (0.12, 0.86), (0.1, 0.92)]
    vessel(m, "magenta", prof, (0.8, 0.1, 0.55), 0.82, 0.4)
    holmium = mat("holmium", (0.85, 0.45, 0.6), 1.0, 0.25, noise=0.1)
    tube(m, helix(0.13, 0.42, 0.58, 4.0, 16), 0.022, holmium)
    tube(m, helix(0.16, 0.44, 0.56, 3.0, 16, phase=1.0), 0.018, p["copper"])
    for z in (0.41, 0.59):
        m.torus(0.17, 0.02, (0, 0, z), p["steel"])
    for s in (-1, 1):  # two electrodes beside the waist
        m.cyl(0.025, 0.5, (s * 0.36, 0, 0.42), p["steel"], vertices=12)
        m.sphere(0.045, (s * 0.36, 0, 0.7), holmium)
    glow_light(m, (0, -0.4, 0.5), (1.0, 0.3, 0.7), 12)
    rim(m, 80, color=(1.0, 0.75, 0.9))


@picture("item-agricultural-science-pack", (15, 30))
def agricultural(m):
    """A living pod of yellow-green nutrient, its veins held by steel claws."""
    p = P(m)
    prof = [(0.18, BASE), (0.3, BASE + 0.1), (0.34, 0.36), (0.3, 0.55), (0.2, 0.7), (0.1, 0.8), (0.1, 0.9)]
    vessel(m, "agri", prof, (0.6, 0.95, 0.12), 0.68, 0.8)
    vein = mat("pod_vein", (0.32, 0.4, 0.08), 0.0, 0.3, coat=(0.9, 1.0, 0.7), noise=0.3)
    rnd = random.Random(3)
    for k in range(5):  # organic veins over the membrane
        a = 2 * math.pi * k / 5
        pts = []
        for j, (r, z) in enumerate(prof[:6]):
            w = a + 0.25 * math.sin(j * 1.3 + k)
            pts.append((r * 1.03 * math.cos(w), r * 1.03 * math.sin(w), z))
        tube(m, pts, 0.02 + 0.006 * rnd.random(), vein)
    for k in range(3):  # three steel claws from the foot
        a = 2 * math.pi * k / 3 + 0.5
        pts = [(0.3 * math.cos(a), 0.3 * math.sin(a), BASE), (0.4 * math.cos(a), 0.4 * math.sin(a), 0.3),
               (0.36 * math.cos(a), 0.36 * math.sin(a), 0.5)]
        tube(m, pts, 0.03, p["steel"])
        m.sphere(0.04, pts[-1], p["amber"])
    spore = lit("spore", (0.85, 1.0, 0.4), 1.2)
    for k in range(4):
        m.sphere(0.022, (rnd.uniform(-0.3, 0.3), -0.3, rnd.uniform(0.6, 1.0)), spore)
    foot_and_cap(m, 0.88, 0.1)
    glow_light(m, (0, -0.4, 0.45), (0.6, 1.0, 0.2), 12)
    rim(m, 80, color=(0.9, 1.0, 0.7))


@picture("item-cryogenic-science-pack", (15, 30))
def cryogenic(m):
    """An insulated dewar of pale cryogen, frosted, in titanium rails."""
    p = P(m)
    prof = [(0.26, BASE), (0.27, BASE + 0.03), (0.27, 0.72), (0.2, 0.8), (0.1, 0.84), (0.1, 0.9)]
    vessel(m, "cryo", prof, (0.35, 0.8, 1.0), 0.64, 0.75)
    lathe(m, [(0.3, BASE), (0.3, 0.74), (0.22, 0.82)], (0, 0, 0), p["clear"], n=48, cap_top=False)
    frost = mat("frost", (0.86, 0.93, 1.0), 0.0, 0.75, noise=0.25)
    for z in (BASE + 0.05, 0.42, 0.72):  # insulating titanium bands with frost on them
        m.torus(0.305, 0.03, (0, 0, z), p["titanium"])
        m.torus(0.305, 0.022, (0, 0, z + 0.03), frost)
    rnd = random.Random(5)
    for k in range(9):  # icicles under the cap and frost on the foot
        a = 2 * math.pi * k / 9
        m.cone(0.025, 0.0, rnd.uniform(0.08, 0.16), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.75), frost,
               rotation=(math.pi, 0, 0), vertices=6)
    for k in range(7):
        a = rnd.uniform(0, 2 * math.pi)
        m.cone(0.03, 0.0, rnd.uniform(0.06, 0.12), (0.32 * math.cos(a), 0.32 * math.sin(a), BASE + 0.03), frost,
               rotation=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0), vertices=6)
    foot_and_cap(m, 0.88, 0.1)
    glow_light(m, (0, -0.4, 0.4), (0.4, 0.8, 1.0), 12)
    rim(m, 90, color=(0.7, 0.85, 1.0))


@picture("item-promethium-science-pack", (15, 30))
def promethium(m):
    """A faceted crystal of deep indigo holding a bright dark-blue star, in a gold cage."""
    p = P(m)
    prof = [(0.05, BASE + 0.01), (0.34, 0.42), (0.27, 0.62), (0.1, 0.86), (0.1, 0.92)]
    lathe(m, prof, (0, 0, 0), p["clear"], n=8, cap_top=False)
    lathe(m, clip(prof, 0.78, 0.84), (0, 0, 0), lit("sci_promethium", (0.12, 0.14, 0.75), 0.7, base=(0.03, 0.03, 0.12)),
          n=8)
    m.sphere(0.1, (0, 0, 0.44), lit("promethium_core", (0.45, 0.6, 1.0), 1.3))
    for k in range(8):  # gold cage edges on the facets
        a = 2 * math.pi * (k + 0.5) / 8
        pts = [(r * 1.03 * math.cos(a), r * 1.03 * math.sin(a), z) for r, z in prof[:4]]
        tube(m, pts, 0.014, p["gold"])
    m.torus(0.35, 0.025, (0, 0, 0.42), p["gold"])
    m.cyl(0.06, BASE + 0.02, (0, 0, BASE / 2 + 0.01), p["steel"])
    foot_and_cap(m, 0.88, 0.1)
    glow_light(m, (0, -0.4, 0.45), (0.3, 0.4, 1.0), 16)
    rim(m, 90, color=(0.6, 0.65, 1.0))
