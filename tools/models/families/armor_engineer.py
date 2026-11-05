"""The engineer's armour: a white enamel and gold paladin (character look,
see families/character/__init__.py).

  stage 1 (levels 1-2)  rounded white plates with gold rims, open helmet,
                        player-colour tabard, small glowing heart-stone
  stage 2 (levels 3-4)  layered pauldrons and tassets, crested helmet with
                        gold wings, a short cape in the player colour
  stage 3 (levels 5-6)  ascension: long cape, a halo of light behind the head,
                        glowing gold seams, winged pauldrons; flies
"""

import numpy as np

from .character import Look, family, shapes, rig

LIGHT = (1.0, 0.82, 0.48)  # the paladin's warm holy light


def palette(c):
    p = {
        "enamel": c.material("eng_enamel", (0.84, 0.82, 0.76), 0.0, 0.30, coat=(1.0, 0.98, 0.94)),
        "enamel_dim": c.material("eng_enamel_dim", (0.60, 0.60, 0.60), 0.0, 0.38, coat=(1.0, 1.0, 1.0)),
        "gold": c.material("eng_gold", (1.0, 0.74, 0.34), 1.0, 0.24),
        "gold_dark": c.material("eng_gold_dark", (0.62, 0.40, 0.16), 1.0, 0.35),
        "suit": c.material("eng_suit", (0.075, 0.08, 0.11), 0.0, 0.72, noise=0.15),
        "leather": c.material("eng_leather", (0.28, 0.15, 0.07), 0.0, 0.55, noise=0.2),
        "skin": c.material("eng_skin", (0.78, 0.58, 0.46), 0.0, 0.55),
        "cloth": c.material("eng_cloth", (0.80, 0.80, 0.80), 0.0, 0.78),   # player colour
        "lining": c.material("eng_lining", (0.86, 0.84, 0.78), 0.0, 0.7),
        "dark": c.material("eng_dark", (0.10, 0.10, 0.12), 0.6, 0.4),
        "gunmetal": c.material("eng_gunmetal", (0.22, 0.23, 0.27), 0.85, 0.32, noise=0.1),
        "light": c.energy("eng_light", LIGHT, 2.0, cold=(1.0, 0.80, 0.46)),
        "cape": c.banded_cloth("eng_cape_cloth", (0.86, 0.84, 0.78), hem=0.2, edge=0.06),
        "halo": c.energy("eng_halo", (1.0, 0.88, 0.62), 3.0, cold=(1.0, 0.93, 0.76)),
    }
    c.engrave(p["enamel"])
    c.engrave(p["gold"], scale=80.0, strength=0.35)
    return p


def mirror_arc(arc, s):
    a0, a1 = arc
    return (a0, a1) if s > 0 else (-a1, -a0)


def rimmed_band(c, name, joint, p, profile, arc=None, sx=1.0, sy=1.0, rim=True, rim_mat=None, at=(0, 0, 0),
                rot=(0, 0, 0), thickness=0.012, mat=None, mask=False, glow_rim=False, n=28, rim_r=0.008):
    """A plate band (lathe), with a gold rim tube along its lower edge."""
    obj = c.add(shapes.lathe(name, mat or p["enamel"], profile, at=at, rot=rot, sx=sx, sy=sy, n=n, arc=arc,
                             thickness=thickness, cap=False), joint, mask=mask)
    if rim:
        g = np.array(obj["grid"])
        line = g[-1]
        centre = g.reshape(-1, 3).mean(axis=0) * np.array([1, 1, 0]) + line * np.array([0, 0, 1])
        line = line + (line - centre) / (np.linalg.norm(line - centre, axis=1)[:, None] + 1e-9) * 0.004
        c.add(shapes.tube(name + "_rim", rim_mat or p["gold"], line, rim_r, n=8, closed=arc is None), joint,
              glow=glow_rim)
    return obj


def build(c):
    p = palette(c)
    st = c.stage
    c.body(skin=p["skin"], suit=p["suit"])

    # ---------------------------------------------------------- torso
    chest = c.add(shapes.shell("eng_breast", p["enamel"], (0.215, 0.178, 0.232), (-106, 106), (22, 120),
                               thickness=0.016, at=(0, 0.0, 0.085)), "chest")
    c.add(shapes.tube("eng_breast_rim", p["gold"], shapes.edge(chest, "top"), 0.009), "chest")
    c.add(shapes.tube("eng_breast_low", p["gold"], shapes.edge(chest, "bottom"), 0.008), "chest")
    back = c.add(shapes.shell("eng_back", p["enamel"], (0.21, 0.168, 0.23), (76, 284), (26, 114),
                              thickness=0.016, at=(0, -0.005, 0.085)), "chest")
    c.add(shapes.tube("eng_back_rim", p["gold"], shapes.edge(back, "top"), 0.008), "chest")
    # the keel: a raised gold ridge down the breastplate, around the heart-stone
    keel = [(0, 0.186 + 0.012 * np.sin(np.pi * t), 0.27 - 0.30 * t) for t in np.linspace(0, 1, 12)]
    c.add(shapes.tube("eng_keel", p["gold"], keel, 0.008 if st == 1 else 0.011,
                      taper=lambda u: 0.6 + 0.8 * np.sin(np.pi * u)), "chest", glow=False)
    stone = 0.024 + 0.008 * (st - 1)
    c.add(shapes.gem("eng_heart", p["light"], stone, at=(0, 0.19, 0.13)), "chest", glow=True)
    c.add(shapes.tube("eng_heart_ring", p["gold"], shapes.arc_points(stone * 1.25, 0, 360, 20, at=(0, 0.194, 0.13),
                                                                       rot=(np.pi / 2, 0, 0)), 0.006, closed=True),
          "chest")
    if st >= 2:  # pectoral sweeps: gold lines from the stone up to the shoulders
        for s in (-1, 1):
            sweep = [(s * (0.03 + 0.14 * t), 0.188 - 0.045 * t * t, 0.15 + 0.10 * t) for t in np.linspace(0, 1, 10)]
            c.add(shapes.tube(f"eng_sweep_{s}", p["light"] if st == 3 else p["gold"], sweep, 0.006,
                              taper=lambda u: 1.2 - 0.6 * u), "chest", glow=st == 3)
    # gorget
    rimmed_band(c, "eng_gorget", "chest", p, [(0.088, 0.30), (0.098, 0.27), (0.13, 0.225), (0.16, 0.185)],
                sy=0.85, rim=True)
    c.add(shapes.tube("eng_gorget_top", p["gold"], shapes.arc_points(0.09, 0, 360, 24, at=(0, 0, 0.298),
                                                                      sy=0.85), 0.007, closed=True), "chest")
    # abdomen lames
    for i, (z0, z1, r) in enumerate([(0.13, 0.05, 0.172), (0.065, -0.02, 0.18)][: 1 + (st >= 1)]):
        rimmed_band(c, f"eng_lame_{i}", "waist", p, [(r * 0.96, z0), (r, (z0 + z1) / 2), (r * 1.02, z1)],
                    sy=0.78, arc=(-120, 120), rim_r=0.006)
    # belt and buckle
    c.add(shapes.tube("eng_belt", p["leather"], shapes.arc_points(1.0, 0, 360, 32, at=(0, 0, 0.035), sx=0.19,
                                                                   sy=0.15), 0.022, closed=True), "pelvis")
    c.add(shapes.sphere("eng_buckle", p["gold"], 0.034, at=(0, 0.155, 0.035), scale=(1.2, 0.45, 1.0)), "pelvis")
    c.add(shapes.gem("eng_buckle_gem", p["light"], 0.014, at=(0, 0.17, 0.035)), "pelvis", glow=True)

    # ---------------------------------------------------------- hips
    for side, s in rig.SIDES.items():
        layers = [(0.0, 1.0)] + ([(0.07, 1.06)] if st >= 2 else []) + ([(0.14, 1.12)] if st >= 3 else [])
        for i, (drop, grow) in enumerate(layers):
            z0 = 0.11 - drop
            prof = [(0.14 * grow, z0), (0.158 * grow, z0 - 0.07), (0.178 * grow, z0 - 0.15),
                    (0.19 * grow, z0 - 0.20)]
            rimmed_band(c, f"eng_tasset_{side}_{i}", "tasset_" + side, p, prof,
                        arc=mirror_arc((-10, 150), s), at=(s * 0.01, -0.01, 0), sy=0.95,
                        rim_mat=p["gold"])
        # cuisse, knee, greave, sabaton
        rimmed_band(c, f"eng_cuisse_{side}", "thigh_" + side, p,
                    [(0.104, -0.08), (0.108, -0.18), (0.097, -0.29), (0.09, -0.33)], arc=(-105, 105))
        c.add(shapes.sphere(f"eng_knee_{side}", p["enamel"], 0.074, at=(0, 0.05, 0.005), scale=(1.0, 0.75, 1.05)),
              "shin_" + side)
        c.add(shapes.tube(f"eng_knee_ring_{side}", p["gold"],
                          shapes.arc_points(0.05, 0, 360, 16, at=(0, 0.104, 0.005), rot=(np.pi / 2, 0, 0)), 0.006,
                          closed=True), "shin_" + side)
        c.add(shapes.shell(f"eng_knee_fan_{side}", p["enamel"], (0.088, 0.075, 0.085), mirror_arc((40, 140), s),
                           (40, 130), thickness=0.012, at=(s * 0.012, 0.02, 0.01)), "shin_" + side)
        rimmed_band(c, f"eng_greave_{side}", "shin_" + side, p,
                    [(0.086, -0.05), (0.095, -0.14), (0.082, -0.26), (0.074, -0.32), (0.09, -0.37)],
                    sy=1.05, rim=True)
        foot = "foot_" + side
        c.add(shapes.sphere(f"eng_boot_{side}", p["enamel"], 0.08, at=(0, 0.05, -0.02), scale=(0.95, 1.8, 0.8)),
              foot)
        c.add(shapes.sphere(f"eng_toe_{side}", p["gold"], 0.05, at=(0, 0.14, -0.035), scale=(1.15, 1.2, 0.7)), foot)
        c.add(shapes.lathe(f"eng_sole_{side}", p["dark"], [(0.07, -0.06), (0.072, -0.075), (0.06, -0.08)],
                           at=(0, 0.05, 0), sy=1.85, cap=True, n=20), foot)
        if st == 3:  # light under the feet in flight
            c.add(shapes.lathe(f"eng_jet_{side}", p["halo"], [(0.035, -0.08), (0.05, -0.12), (0.01, -0.30)],
                               at=(0, 0.03, 0), n=14), foot, glow=True, when="flight")

    # ---------------------------------------------------------- arms
    for side, s in rig.SIDES.items():
        pj = "pauldron_" + side
        arc = mirror_arc((-55, 230), s)
        big = 1.0 + 0.09 * (st - 1)
        dome = c.add(shapes.shell(f"eng_pauldron_{side}", p["enamel"], (0.16 * big, 0.17 * big, 0.145 * big),
                                  arc, (0, 98), thickness=0.018, at=(s * 0.035, 0.0, 0.015)), pj)
        c.add(shapes.tube(f"eng_pauldron_rim_{side}", p["gold"], shapes.edge(dome, "bottom", 0.006), 0.009), pj)
        for i in range(st):  # lames under the dome
            r = (0.17 + 0.014 * i) * big
            z = -0.045 - 0.05 * i
            lame = c.add(shapes.shell(f"eng_paul_lame_{side}_{i}", p["enamel"], (r, r * 1.05, 0.11 * big), arc,
                                      (70, 112), thickness=0.014, at=(s * (0.045 + 0.006 * i), 0, z)), pj)
            c.add(shapes.tube(f"eng_paul_lame_rim_{side}_{i}", p["gold"],
                              shapes.edge(lame, "bottom", 0.005), 0.006), pj)
        if st >= 2:  # a raised gold ridge over the dome
            ridge = [(s * (0.035 + 0.16 * big * np.sin(np.radians(a)) * 1.02), 0.17 * big * np.cos(np.radians(a)) * 0.2,
                      0.015 + 0.145 * big * np.cos(np.radians(a)) * 1.02) for a in np.linspace(-5, 95, 12)]
            c.add(shapes.tube(f"eng_paul_ridge_{side}", p["gold"], ridge, 0.012,
                              taper=lambda u: 0.5 + 0.7 * np.sin(np.pi * u)), pj)
        if st == 3:  # wings of gold feathers rising from the back of the pauldrons
            for k in range(4):
                a = np.radians(15 + 16 * k)
                base = np.array([s * 0.06, -0.06, 0.06])
                tip = base + np.array([s * 0.10 * np.cos(a), -0.06 - 0.02 * k, 0.07 + 0.10 * np.sin(a)])
                pts = [base + (tip - base) * t + np.array([0, -0.02 * np.sin(np.pi * t), 0]) for t in
                       np.linspace(0, 1, 8)]
                c.add(shapes.tube(f"eng_feather_{side}_{k}", p["gold"], pts, 0.014,
                                  taper=lambda u: 1.0 - 0.85 * u), pj)
        # rerebrace, couter, vambrace, gauntlet
        rimmed_band(c, f"eng_rerebrace_{side}", "upperarm_" + side, p,
                    [(0.074, -0.10), (0.076, -0.16), (0.07, -0.21)], arc=mirror_arc((-40, 200), s), rim_r=0.006)
        c.add(shapes.sphere(f"eng_couter_{side}", p["enamel"], 0.06, at=(0, -0.022, 0.0), scale=(1.0, 0.85, 1.0)),
              "forearm_" + side)
        c.add(shapes.sphere(f"eng_couter_gem_{side}", p["gold"], 0.022, at=(0, -0.07, 0.0), scale=(1, 0.5, 1)),
              "forearm_" + side)
        rimmed_band(c, f"eng_vambrace_{side}", "forearm_" + side, p,
                    [(0.06, -0.04), (0.064, -0.12), (0.072, -0.2), (0.088, -0.245)], rim_r=0.008)
        c.add(shapes.tube(f"eng_vamb_line_{side}", p["light"] if st >= 2 else p["gold"],
                          [(s * 0.066 * np.sin(0.4), 0.066 * np.cos(0.4), -0.07 - 0.15 * t) for t in np.linspace(0, 1, 6)],
                          0.005), "forearm_" + side, glow=st >= 2)
        from .character import body as body_mod
        body_mod.hand(c, side, p["enamel"], knuckles=p["gold"])

    # ---------------------------------------------------------- head
    h = "head"
    top = c.add(shapes.shell("eng_helm_top", p["enamel"], (0.112, 0.124, 0.13), (0, 360), (0, 56),
                             thickness=0.012, at=(0, -0.008, 0.138)), h)
    sides = c.add(shapes.shell("eng_helm_sides", p["enamel"], (0.114, 0.126, 0.128), (54, 306), (46, 112),
                               thickness=0.012, at=(0, -0.008, 0.138)), h)
    c.add(shapes.tube("eng_helm_edge", p["gold"], shapes.edge(sides, "left", 0.004), 0.007), h)
    c.add(shapes.tube("eng_helm_edge2", p["gold"], shapes.edge(sides, "right", 0.004), 0.007), h)
    brow = shapes.arc_points(1.0, -62, 62, 16, at=(0, -0.008, 0.138 + 0.13 * np.cos(np.radians(56))),
                             sx=0.114 * np.sin(np.radians(56)) * 1.05, sy=0.126 * np.sin(np.radians(56)) * 1.05)
    c.add(shapes.tube("eng_helm_brow", p["light"] if st == 3 else p["gold"], brow, 0.009), h, glow=st == 3)
    crest_h = [0.0, 0.025, 0.045][st - 1]
    crest = []
    for phi in np.linspace(60, -125, 18):
        a = np.radians(phi)
        bump = crest_h * np.sin(np.clip((60 - phi) / 185 * np.pi, 0, np.pi))
        crest.append((0, -0.008 + (0.124 + 0.006 + bump) * np.sin(a), 0.138 + (0.13 + 0.006 + bump) * np.cos(a)))
    c.add(shapes.tube("eng_helm_crest", p["gold"], crest, 0.011 + 0.004 * st,
                      taper=lambda u: 0.7 + 0.5 * np.sin(np.pi * u)), h)
    if st >= 2:  # gold wings at the temples
        for s in (-1, 1):
            for k in range(3):
                a = np.radians(25 + 20 * k)
                base = np.array([s * 0.112, -0.01, 0.15])
                length = 0.09 + 0.03 * (st - 2) - 0.012 * k
                tip = base + np.array([s * 0.035, -length * np.cos(a), length * np.sin(a)])
                pts = [base + (tip - base) * t + np.array([s * 0.012 * np.sin(np.pi * t), 0, 0])
                       for t in np.linspace(0, 1, 8)]
                c.add(shapes.tube(f"eng_helm_wing_{s}_{k}", p["gold"], pts, 0.011,
                                  taper=lambda u: 1.0 - 0.8 * u), h)
    if st == 3:  # the halo: a gold ring, a ring of light and twelve rays
        c.add(shapes.tube("eng_halo_ring", p["gold"], shapes.arc_points(0.15, 0, 360, 48, rot=(np.pi / 2, 0, 0)),
                          0.008, closed=True), "halo")
        c.add(shapes.tube("eng_halo_light", p["halo"], shapes.arc_points(0.125, 0, 360, 48, rot=(np.pi / 2, 0, 0)),
                          0.007, closed=True), "halo", glow=True)
        for k in range(12):
            a = np.radians(30 * k)
            d = np.array([np.sin(a), 0, np.cos(a)])
            long = 1.0 if k % 2 == 0 else 0.7
            c.add(shapes.tube(f"eng_halo_ray_{k}", p["halo"], [d * 0.158, d * (0.158 + 0.07 * long)], 0.007,
                              taper=lambda u: 1 - 0.9 * u), "halo", glow=True)

    # ---------------------------------------------------------- cloth (player colour)
    tab_len = [0.40, 0.46, 0.52][st - 1]
    top_front = np.array([(x, 0.158 - 0.25 * x * x, 0.012) for x in np.linspace(-0.085, 0.085, 5)])
    c.cloth("eng_tabard", "pelvis", top_front, tab_len, 9, p["cloth"], mask=True, flare=1.25, lean=-0.08,
            back=(0, 1, 0), drag=1.6)
    if st == 1:  # a rear tabard: the player colour seen from behind (the cape's hem later)
        top_rear = np.array([(x, -0.150 + 0.25 * x * x, 0.012) for x in np.linspace(0.085, -0.085, 5)])
        c.cloth("eng_tabard_rear", "pelvis", top_rear, 0.36, 8, p["cloth"], mask=True, flare=1.2, lean=0.08,
                drag=1.6)
    if st >= 2:
        cape_len = [0, 0.78, 1.10][st - 1]
        xs = np.linspace(-0.22, 0.22, 11)
        top_back = np.array([(x, -0.15 - 0.035 * np.cos(np.pi * x / 0.44) - 0.018 * (i % 2), 0.215)
                             for i, x in enumerate(xs)])  # pleats
        c.cloth("eng_cape", "chest", top_back, cape_len, 12 if st == 2 else 15, p["cape"], mask=True,
                flare=1.45 if st == 2 else 1.7, lean=0.18, drag=2.2)
        c.collider("chest", (0.0, -0.05, 0.0), (0.0, -0.05, 0.2), 0.21)

    # ---------------------------------------------------------- props
    c.rifle(body=p["gunmetal"], trim=p["gold"], dark=p["dark"], energy=p["light"], scale=1.35)
    c.pick(handle=p["leather"], head=p["enamel"], trim=p["gold"])


FAMILY = family(Look(key="armor-engineer", build=build))
