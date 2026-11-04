"""Trade parts of building tiers 2 to 6 (docs/NAUVIS.md, part C), rendered in
Blender (imported by render.py, which calls register()).

One model per trade, built in the tier's material, with a band of the tier
paint so the five tiers read apart at icon size:
  duo-stars-bearing-<tier>      ball bearing: two races and a ring of balls
  duo-stars-valve-block-<tier>  manifold block with pipe ends and a handwheel
  duo-stars-stator-<tier>       toothed core with a wound coil on each tooth
  duo-stars-refractory-<tier>   stack of fire bricks bound by the tier's metal
  duo-stars-sight-<tier>        scope tube with a lens, on a turret mount
Icons only: make.py writes graphics/icons/<model>.png like the other parts.
"""

import math

H = {}  # render.py helpers, filled by register()

TIERS = range(2, 7)

# Main metal of each trade part, per tier (render.py palette names; "pvc" and
# "silicon" are made here).
BEARING = {2: "bronze", 3: "bronze", 4: "titanium", 5: "argenfer", 6: "cryolithe"}
VALVE = {2: "bronze", 3: "bronze", 4: "titanium", 5: "goldanium", 6: "cryolithe"}
STATOR_CORE = {2: "steel", 3: "steel", 4: "titanium", 5: "titanium", 6: "titanium"}
STATOR_WIRE = {2: "tin", 3: "tin", 4: "tin", 5: "gold", 6: "gold"}
REFRACTORY = {2: "quartz", 3: "silicon", 4: "titacier", 5: "goldanium", 6: "cryolithe"}
SIGHT = {2: "steel", 3: "steel", 4: "titanium", 5: "silver", 6: "titanium"}


def register(namespace):
    """Called by render.py with its globals: adds the models and their icon views."""
    H.update(namespace)
    models, views = namespace["MODELS"], namespace["ICON_VIEW"]
    for tier in TIERS:
        for prefix, build, view in (
            ("duo-stars-bearing", model_bearing, (0, 58)),
            ("duo-stars-valve-block", model_valve_block, (25, 45)),
            ("duo-stars-stator", model_stator, (0, 60)),
            ("duo-stars-refractory", model_refractory, (25, 45)),
            ("duo-stars-sight", model_sight, (35, 40)),
        ):
            models[f"{prefix}-{tier}"] = (lambda b, t: lambda p: b(p, t))(build, tier)
            views[f"{prefix}-{tier}"] = view


def extras(p, tier):
    """Materials of the trade parts on top of render.py's palette."""
    m = H["material"]
    p = dict(p)
    p["paint"] = m(f"trade_paint{tier}", H["TIER_PAINT"][tier], 0.3, 0.45)
    p["pvc"] = m("pvc", (0.78, 0.80, 0.76), 0.0, 0.55)
    p["silicon"] = m("silicon", (0.20, 0.22, 0.30), 0.8, 0.25)
    p["quartz"] = m("quartz", (0.88, 0.86, 0.80), 0.0, 0.3, transmission=0.3)
    p["firebrick"] = m("firebrick", (0.80, 0.62, 0.44), 0.0, 0.85, noise=0.4)
    p["grease"] = m("grease", (0.55, 0.38, 0.06), 0.0, 0.12)
    p["pcb"] = m("trade_pcb", (0.03, 0.30, 0.08), 0.0, 0.5)
    return p


def ring(r_out, r_in, z0, z1, location, mat, rotation=(0, 0, 0)):
    return H["prism"](H["circle"](r_out, 64), r_in, z0, z1, location, mat, rotation, 0.012)


# ---------------------------------------------------------------- bearing

def model_bearing(p, tier):
    p = extras(p, tier)
    metal = p[BEARING[tier]]
    ring(0.5, 0.36, -0.09, 0.09, (0, 0, 0), metal)          # outer race
    ring(0.22, 0.1, -0.09, 0.09, (0, 0, 0), metal)          # inner race
    cage = p["paint"]
    ring(0.335, 0.245, -0.03, 0.03, (0, 0, 0), cage)        # cage in the tier paint
    for k in range(10):
        a = 2 * math.pi * k / 10
        H["sphere"](0.062, (0.29 * math.cos(a), 0.29 * math.sin(a), 0), p["silver"] if tier < 6 else metal)
    if tier == 3:  # packed with lubricant
        ring(0.34, 0.24, 0.025, 0.045, (0, 0, 0), p["grease"])
    if tier >= 4:  # a shaft through the inner race
        H["cylinder"](0.1, 0.36, (0, 0, 0.05), p["dark_steel"])


# ---------------------------------------------------------------- valve block

def model_valve_block(p, tier):
    p = extras(p, tier)
    metal = p[VALVE[tier]]
    pipe = p["bronze"] if tier <= 3 else p["titanium"]
    H["box"]((0.62, 0.42, 0.36), (0, 0, 0), metal, 0.04)
    for x in (-0.42, 0.42):  # pipe ends with flanges
        H["cylinder"](0.11, 0.24, (x, 0, 0), pipe, rotation=(0, math.pi / 2, 0))
        H["cylinder"](0.16, 0.04, (x * 1.2, 0, 0), pipe, rotation=(0, math.pi / 2, 0))
        if tier >= 3:  # PVC seals between flange and pipe
            H["cylinder"](0.165, 0.018, (x * 1.13, 0, 0), p["pvc"], rotation=(0, math.pi / 2, 0))
    H["cylinder"](0.11, 0.22, (0, -0.3, 0), pipe, rotation=(math.pi / 2, 0, 0))  # outlet to the front
    H["cylinder"](0.15, 0.04, (0, -0.4, 0), pipe, rotation=(math.pi / 2, 0, 0))
    H["cylinder"](0.04, 0.2, (0, 0, 0.27), p["steel"])      # stem
    H["torus"](0.2, 0.03, (0, 0, 0.36), p["paint"])         # handwheel in the tier paint
    for k in range(3):
        a = 2 * math.pi * k / 3
        H["box"]((0.4, 0.03, 0.025), (0, 0, 0.36), p["paint"], 0.005, (0, 0, a))


# ---------------------------------------------------------------- stator

def model_stator(p, tier):
    p = extras(p, tier)
    core = p[STATOR_CORE[tier]]
    wire = p[STATOR_WIRE[tier]]
    teeth = 9
    ring(0.5, 0.38, -0.1, 0.1, (0, 0, 0), core)             # yoke
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        c, s = math.cos(a), math.sin(a)
        H["box"]((0.18, 0.07, 0.2), (0.3 * c, 0.3 * s, 0), core, 0.01, (0, 0, a))  # tooth
        H["box"]((0.12, 0.13, 0.17), (0.3 * c, 0.3 * s, 0), wire, 0.03, (0, 0, a))  # coil
        if tier in (3, 4):  # PVC sheath over the coil
            H["box"]((0.06, 0.14, 0.18), (0.25 * c, 0.25 * s, 0), p["pvc"], 0.02, (0, 0, a))
    ring(0.5, 0.47, 0.1, 0.13, (0, 0, 0), p["paint"])        # tier band on the yoke
    if tier == 6:  # a cryonite lens at the heart
        H["sphere"](0.12, (0, 0, 0), p["cryonite"], scale=(1, 1, 0.45))


# ---------------------------------------------------------------- refractory

def model_refractory(p, tier):
    p = extras(p, tier)
    lining = p[REFRACTORY[tier]]
    for k, (x, y, z) in enumerate(((-0.17, 0, 0), (0.17, 0, 0), (0, 0, 0.2))):
        H["box"]((0.32, 0.5, 0.18), (x, y, z), p["firebrick"], 0.02)
    if tier == 2:  # quartz grains in the mortar
        for x, y in ((-0.17, -0.12), (0.17, 0.1), (0.0, -0.2), (-0.05, 0.15)):
            H["sphere"](0.05, (x, y, 0.3), lining)
    else:  # a lining on top and straps of the tier's material
        H["box"]((0.34, 0.52, 0.03), (0, 0, 0.305), lining, 0.01)
        for y in (-0.18, 0.18):
            H["box"]((0.7, 0.05, 0.05), (0, y, -0.07), lining, 0.01)
    H["box"]((0.7, 0.54, 0.04), (0, 0, -0.11), p["paint"], 0.01)  # tier-painted pallet


# ---------------------------------------------------------------- sight

def model_sight(p, tier):
    p = extras(p, tier)
    tube = p[SIGHT[tier]]
    lens = p["cryonite"] if tier == 6 else p["glass"]
    H["cylinder"](0.15, 0.8, (0, 0, 0.1), tube, rotation=(math.pi / 2, 0, 0))   # tube along Y
    H["cylinder"](0.19, 0.12, (0, -0.4, 0.1), tube, rotation=(math.pi / 2, 0, 0))  # objective hood
    H["sphere"](0.15, (0, -0.46, 0.1), lens, scale=(1, 0.3, 1))
    H["cylinder"](0.1, 0.1, (0, 0.44, 0.1), p["black"], rotation=(math.pi / 2, 0, 0))  # eyepiece
    H["torus"](0.155, 0.025, (0, 0.1, 0.1), p["paint"], rotation=(math.pi / 2, 0, 0))  # tier band
    H["box"]((0.14, 0.3, 0.12), (0, 0, -0.08), p["dark_steel"], 0.02)           # mount
    H["box"]((0.4, 0.4, 0.05), (0, 0, -0.16), tube, 0.015)
    if tier in (3, 4):  # the advanced circuit that aims it
        H["box"]((0.2, 0.16, 0.03), (0.18, 0.05, 0.27), p["pcb"], 0.005)
        H["box"]((0.07, 0.07, 0.03), (0.18, 0.05, 0.3), p["black"], 0.005)
    if tier == 5:  # silver paste contacts
        for y in (-0.15, 0.05):
            H["torus"](0.153, 0.015, (0, y, 0.1), p["silver"], rotation=(math.pi / 2, 0, 0))
