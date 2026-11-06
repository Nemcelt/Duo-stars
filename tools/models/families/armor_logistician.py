"""The valkyrie's armour: a light jade and gold valkyrie (character look,
see families/character/__init__.py). Light and slim: feathers and veils
instead of a heavy cape.

  stage 1 (levels 1-2)  jade plates over light leather, gold filigree, a
                        winged helm with a gold circlet, flowing hair, a
                        light skirt and a player-colour sash
  stage 2 (levels 3-4)  feather plates on the hips, feathered pauldrons,
                        two short veils from the shoulders, winged ankles,
                        engraved runes
  stage 3 (levels 5-6)  ascension: wings of light, long veils, glowing gold
                        runes, a great winged helm; flies on rings of light
"""

import numpy as np

from .character import Look, body as body_mod, family, rig, shapes

RUNE = (1.0, 0.84, 0.42)    # glowing gold runes
WING = (0.26, 0.92, 0.56)    # the mint light of the wings

BREAST = ((0.198, 0.168, 0.222), (0, 0.0, 0.085))   # breastplate radii, centre (chest joint)
HELM = ((0.108, 0.12, 0.125), (0, -0.008, 0.138))   # helm radii, centre (head joint)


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


def palette(c):
    p = {
        "enamel": c.material("log_enamel", (0.03, 0.29, 0.23), 0.25, 0.28, coat=(0.75, 1.0, 0.92)),
        "enamel_light": c.material("log_enamel_light", (0.10, 0.48, 0.38), 0.2, 0.3, coat=(0.85, 1.0, 0.95)),
        "gold": c.material("log_gold", (1.0, 0.78, 0.36), 1.0, 0.22),
        "gold_dark": c.material("log_gold_dark", (0.66, 0.44, 0.17), 1.0, 0.32),
        "suit": c.material("log_suit", (0.03, 0.065, 0.05), 0.0, 0.7, noise=0.15),
        "leather": c.material("log_leather", (0.50, 0.32, 0.16), 0.0, 0.55, noise=0.25),
        "leather_dark": c.material("log_leather_dark", (0.24, 0.13, 0.06), 0.0, 0.6, noise=0.2),
        "skin": c.material("log_skin", (0.80, 0.60, 0.48), 0.0, 0.55),
        "hair": c.material("log_hair", (0.74, 0.36, 0.13), 0.0, 0.36, noise=0.35),
        "cloth": c.material("log_cloth", (0.80, 0.80, 0.80), 0.0, 0.78),   # player colour
        "dark": c.material("log_dark", (0.08, 0.10, 0.09), 0.6, 0.4),
        "gunmetal": c.material("log_gunmetal", (0.10, 0.22, 0.19), 0.85, 0.32, noise=0.1),
        "rune": c.energy("log_rune", RUNE, 3.0, cold=(1.0, 0.86, 0.5)),
        "wing": c.energy("log_wing", WING, 1.8, cold=(0.34, 0.86, 0.62)),
        "skirt": c.banded_cloth("log_skirt", (0.60, 0.72, 0.56), hem=0.22, edge=-0.02),
        "veil": c.banded_cloth("log_veil", (0.78, 0.90, 0.82), hem=0.16, edge=0.05, roughness=0.6),
    }
    c.engrave(p["enamel"], scale=70.0, strength=0.3)
    c.engrave(p["gold"], scale=90.0, strength=0.35)
    return p


# ---------------------------------------------------------------- shapes

def unit(v):
    v = np.asarray(v, dtype=float)
    return v / (np.linalg.norm(v) + 1e-9)


def feather(c, name, mat, joint, root, axis, normal, length, width, curve=0.12, vee=0.22, quill=None, glow=False,
            mask=False, rows=9, cols=5, thickness=0.004):
    """A feather (or feather-shaped plate) from `root` along `axis`, its face
    toward `normal`: pointed tip, a V section, curling toward `normal` by `curve`."""
    a = unit(axis)
    n = unit(np.asarray(normal, dtype=float) - a * np.dot(normal, a))
    b = np.cross(a, n)
    t = np.linspace(0, 1, rows)[:, None, None]
    x = np.linspace(-1, 1, cols)[None, :, None]
    w = width * np.maximum(np.sin(np.pi * t ** 0.62), 0.06)
    grid = (np.asarray(root, dtype=float) + a * length * t + b * x * w
            + n * (curve * length * t * t - vee * np.abs(x) * w))
    obj = c.add(shapes.mesh_object(name, grid, mat, thickness=thickness, subsurf=1), joint, glow=glow, mask=mask)
    if quill is not None:
        spine = [np.asarray(root) + a * length * u + n * (curve * length * u * u + 0.003) for u in np.linspace(0, 0.85, 7)]
        c.add(shapes.tube(name + "_quill", quill, spine, max(0.0035, width * 0.09), n=6,
                          taper=lambda u: 1.0 - 0.7 * u), joint, glow=glow and quill is mat)
    return obj


def on_shell(radii, at, u, v, lift=1.0):
    """Points on an ellipsoid (azimuth u from +Y toward +X, polar v, degrees), pushed out by `lift`."""
    rx, ry, rz = radii
    pts = shapes.ellipsoid(rx * lift, ry * lift, rz * lift, np.radians(np.asarray(u, dtype=float)),
                           np.radians(np.asarray(v, dtype=float)))
    return pts + np.asarray(at)


def rune(c, name, mat, joint, radii, at, u0, v0, size=5.0, lift=1.035, radius=0.0045, glow=False):
    """An algiz rune (the warding rune: a stem and two branches up) on a shell."""
    strokes = [[(0, size), (0, -size)], [(0, -0.15 * size), (-0.7 * size, -size)],
               [(0, -0.15 * size), (0.7 * size, -size)]]
    for i, stroke in enumerate(strokes):
        (du0, dv0), (du1, dv1) = stroke
        uu = np.linspace(u0 + du0, u0 + du1, 4)
        vv = np.linspace(v0 + dv0, v0 + dv1, 4)
        c.add(shapes.tube(f"{name}_{i}", mat, on_shell(radii, at, uu, vv, lift), radius, n=6), joint, glow=glow)


# ---------------------------------------------------------------- build

def build(c):
    p = palette(c)
    st = c.stage
    c.body(skin=p["skin"], suit=p["suit"])
    rune_mat = p["rune"] if st == 3 else p["gold"]

    # ---------------------------------------------------------- torso
    (br, bat) = BREAST
    chest = c.add(shapes.shell("log_breast", p["enamel"], br, (-100, 100), (25, 112), thickness=0.015, at=bat),
                  "chest")
    c.add(shapes.tube("log_breast_rim", p["gold"], shapes.edge(chest, "top"), 0.008), "chest")
    c.add(shapes.tube("log_breast_low", p["gold"], shapes.edge(chest, "bottom"), 0.007), "chest")
    back = c.add(shapes.shell("log_back", p["enamel"], (0.193, 0.16, 0.22), (80, 280), (28, 108),
                              thickness=0.015, at=(0, -0.005, 0.085)), "chest")
    c.add(shapes.tube("log_back_rim", p["gold"], shapes.edge(back, "top"), 0.007), "chest")
    # the sculpted gold wings across the breast: three feather lines per side
    for s in (-1, 1):
        for k in range(3):
            t = np.linspace(0, 1, 12)
            uu = s * (7 + (52 - 9 * k) * t)
            vv = 70 + 7 * k - (24 - 5 * k) * t + 9 * t * (1 - t)
            glow = st == 3 and k == 0
            c.add(shapes.tube(f"log_sweep_{s}_{k}", p["rune"] if glow else p["gold"], on_shell(br, bat, uu, vv, 1.03),
                              0.0095 - 0.0015 * k, taper=lambda u: 1.25 - 0.85 * u), "chest", glow=glow)
    # sternum: a gold feather pointing up, the gem under it
    gem_at = on_shell(br, bat, 0, 74, 1.04)
    c.add(shapes.gem("log_heart", p["rune"] if st >= 2 else p["gold"], 0.02 + 0.006 * (st - 1), at=gem_at),
          "chest", glow=st >= 2)
    c.add(shapes.tube("log_heart_ring", p["gold"], shapes.arc_points(0.027 + 0.006 * (st - 1), 0, 360, 18,
                                                                       at=gem_at + np.array([0, 0.004, 0]),
                                                                       rot=(np.pi / 2, 0, 0)), 0.005, closed=True),
          "chest")
    feather(c, "log_sternum", p["gold"], "chest", gem_at + np.array([0, 0.0, 0.03]), (0, 0.25, 1), (0, 1, 0),
            0.07 + 0.015 * st, 0.02, curve=-0.25, vee=0.1)
    if st >= 2:  # a row of runes under the breast (engraved at stage 2, glowing at 3)
        for k, u in enumerate((-54, -27, 0, 27, 54)):
            rune(c, f"log_breast_rune_{k}", rune_mat, "chest", br, bat, u, 97, size=5.0, glow=st == 3)
    # gorget
    rimmed_band(c, "log_gorget", "chest", p, [(0.082, 0.30), (0.09, 0.275), (0.12, 0.23), (0.145, 0.195)],
                sy=0.85, rim=True, rim_r=0.006)
    c.add(shapes.tube("log_gorget_top", p["gold"], shapes.arc_points(0.084, 0, 360, 24, at=(0, 0, 0.298), sy=0.85),
                      0.006, closed=True), "chest")
    # leather corset with gold lacing studs
    c.add(shapes.lathe("log_corset", p["leather"], [(0.158, 0.13), (0.163, 0.07), (0.168, 0.01)], sy=0.78, n=28,
                       cap=False, thickness=0.01), "waist")
    for z in (0.13, 0.01):
        c.add(shapes.tube(f"log_corset_rim_{z}", p["gold"], shapes.arc_points(1.0, 0, 360, 28, at=(0, 0, z),
                                                                             sx=0.164, sy=0.164 * 0.78), 0.005,
                          closed=True), "waist")
    for k in range(4):
        z = 0.11 - 0.03 * k
        for s in (-1, 1):
            c.add(shapes.sphere(f"log_stud_{k}_{s}", p["gold"], 0.008, at=(s * 0.022, 0.132, z), subsurf=0), "waist")
    # sash (player colour) with a knot on the left hip, a gold feather buckle
    c.add(shapes.tube("log_sash", p["cloth"], shapes.arc_points(1.0, 0, 360, 32, at=(0, 0, 0.04), sx=0.188,
                                                                 sy=0.152), 0.024, closed=True), "pelvis", mask=True)
    c.add(shapes.sphere("log_sash_knot", p["cloth"], 0.035, at=(-0.175, 0.05, 0.04), scale=(0.8, 1.1, 1.0)),
          "pelvis", mask=True)
    c.add(shapes.sphere("log_buckle", p["gold"], 0.03, at=(0, 0.163, 0.04), scale=(1.3, 0.4, 1.0)), "pelvis")
    c.add(shapes.gem("log_buckle_gem", p["rune"] if st == 3 else p["enamel_light"], 0.013, at=(0, 0.176, 0.04)),
          "pelvis", glow=st == 3)
    for s in (-1, 1):
        feather(c, f"log_buckle_wing_{s}", p["gold"], "pelvis", (s * 0.025, 0.168, 0.045), (s, 0.0, 0.35),
                (0, 1, 0), 0.06, 0.018, curve=0.0, vee=0.1)

    # ---------------------------------------------------------- hips: feather plates
    for side, s in rig.SIDES.items():
        rows = [] if st == 1 else [(0.0, 5 if st == 3 else 3, 0.18 + 0.04 * (st - 2), p["enamel"])]
        if st == 3:
            rows.append((0.03, 4, 0.13, p["gold"]))
        for r, (drop, count, length, mat) in enumerate(rows):
            for k, phi in enumerate(np.linspace(25, 150, count)):
                a = np.radians(phi)
                out = np.array([s * np.sin(a), np.cos(a), 0.0])
                root = out * (0.118 + 0.01 * r) + np.array([s * 0.01, -0.01, 0.07 - drop])
                feather(c, f"log_tasset_{side}_{r}_{k}", mat, "tasset_" + side, root, (0, 0, -1) + 0.35 * out,
                        out, length, 0.05, curve=0.08, vee=0.18, quill=p["gold"] if mat is p["enamel"] else None,
                        thickness=0.006)
        # thigh, knee, greave, boot
        if st >= 2:
            rimmed_band(c, f"log_cuisse_{side}", "thigh_" + side, p,
                        [(0.1, -0.12), (0.102, -0.2), (0.093, -0.3), (0.088, -0.33)], arc=(-95, 95), rim_r=0.006)
        c.add(shapes.sphere(f"log_knee_{side}", p["enamel"], 0.062, at=(0, 0.045, 0.005), scale=(0.95, 0.7, 1.05)),
              "shin_" + side)
        c.add(shapes.tube(f"log_knee_ring_{side}", p["gold"],
                          shapes.arc_points(0.04, 0, 360, 16, at=(0, 0.088, 0.005), rot=(np.pi / 2, 0, 0)), 0.005,
                          closed=True), "shin_" + side)
        rimmed_band(c, f"log_greave_{side}", "shin_" + side, p,
                    [(0.074, -0.05), (0.082, -0.13), (0.072, -0.25), (0.066, -0.3)], arc=(-110, 110), rim_r=0.006)
        greave_line = [(0, 0.083 * 1.01, -0.06 - 0.22 * t) for t in np.linspace(0, 1, 8)]
        c.add(shapes.tube(f"log_greave_line_{side}", rune_mat if st >= 2 else p["gold"], greave_line, 0.005,
                          taper=lambda u: 1.2 - 0.8 * u), "shin_" + side, glow=st == 3)
        foot = "foot_" + side
        c.add(shapes.lathe(f"log_bootleg_{side}", p["leather"], [(0.066, 0.12), (0.07, 0.06), (0.074, 0.0)],
                           n=18, cap=False, thickness=0.008), foot)
        c.add(shapes.tube(f"log_boot_cuff_{side}", p["gold"], shapes.arc_points(0.07, 0, 360, 18, at=(0, 0, 0.12)),
                          0.006, closed=True), foot)
        c.add(shapes.sphere(f"log_boot_{side}", p["leather"], 0.072, at=(0, 0.045, -0.02), scale=(0.9, 1.75, 0.75)),
              foot)
        c.add(shapes.sphere(f"log_toe_{side}", p["gold"], 0.042, at=(0, 0.13, -0.035), scale=(1.1, 1.15, 0.65)), foot)
        c.add(shapes.lathe(f"log_sole_{side}", p["leather_dark"], [(0.064, -0.058), (0.066, -0.072), (0.055, -0.078)],
                           at=(0, 0.045, 0), sy=1.8, cap=True, n=20), foot)
        if st >= 2:  # winged ankles
            for k in range(3 if st == 2 else 4):
                a = np.radians(20 + 18 * k)
                feather(c, f"log_ankle_wing_{side}_{k}", p["gold"], foot, (s * 0.07, -0.005, 0.05),
                        (s * 0.35, -np.cos(a), np.sin(a)), (s, 0, 0), (0.08 if st == 2 else 0.11) - 0.012 * k,
                        0.022, curve=0.15, vee=0.15)
        if st == 3:  # light under the feet in flight
            for k, (r, z) in enumerate(((0.10, -0.17), (0.065, -0.26))):
                c.add(shapes.tube(f"log_footring_{side}_{k}", p["wing"],
                                  shapes.arc_points(r, 0, 360, 24, at=(0, 0.04, z), sy=1.3), 0.006, closed=True),
                      foot, glow=True, when="flight")
            c.add(shapes.lathe(f"log_footlight_{side}", p["wing"], [(0.025, -0.085), (0.04, -0.13), (0.006, -0.32)],
                               at=(0, 0.04, 0), n=14), foot, glow=True, when="flight")

    # ---------------------------------------------------------- arms
    for side, s in rig.SIDES.items():
        pj = "pauldron_" + side
        arc = mirror_arc((-50, 230), s)
        big = 1.0 + 0.07 * (st - 1)
        dome = c.add(shapes.shell(f"log_pauldron_{side}", p["enamel"], (0.105 * big, 0.112 * big, 0.095 * big),
                                  arc, (0, 96), thickness=0.014, at=(s * 0.03, 0.0, 0.02)), pj)
        c.add(shapes.tube(f"log_pauldron_rim_{side}", p["gold"], shapes.edge(dome, "bottom", 0.005), 0.007), pj)
        ridge = [(s * (0.03 + 0.105 * big * np.sin(np.radians(a)) * 1.03), 0.0,
                  0.02 + 0.095 * big * np.cos(np.radians(a)) * 1.03) for a in np.linspace(-10, 92, 12)]
        c.add(shapes.tube(f"log_paul_ridge_{side}", p["gold"], ridge, 0.007,
                          taper=lambda u: 0.5 + 0.7 * np.sin(np.pi * u)), pj)
        if st == 1:  # a single leather lame under the dome
            lame = c.add(shapes.shell(f"log_paul_lame_{side}", p["leather"], (0.115, 0.12, 0.085), arc, (70, 112),
                                      thickness=0.01, at=(s * 0.035, 0, -0.04)), pj)
            c.add(shapes.tube(f"log_paul_lame_rim_{side}", p["gold"], shapes.edge(lame, "bottom", 0.004), 0.005), pj)
        else:  # feathered pauldrons: rows of feathers fanning down over the arm
            layout = [(0.118, 0.20 + 0.04 * (st - 2), 6, p["enamel_light"], -0.02)]
            layout.append((0.11, 0.15 + 0.03 * (st - 2), 5, p["gold"], 0.0))
            if st == 3:
                layout.insert(0, (0.123, 0.27, 7, p["wing"], -0.045))
            for r, (rad, length, count, mat, z) in enumerate(layout):
                for k, th in enumerate(np.linspace(-15, 195, count)):
                    a = np.radians(th)
                    out = np.array([s * np.sin(a), np.cos(a), 0.0])
                    root = out * rad * big + np.array([s * 0.03, 0, 0.02 + z])
                    feather(c, f"log_paul_feather_{side}_{r}_{k}", mat, pj, root,
                            (0, 0, -1) + out * 0.55, out + np.array([0, 0, 0.3]), length * big, 0.045,
                            curve=0.1, vee=0.2, quill=p["gold"] if mat is not p["gold"] else None,
                            glow=mat is p["wing"])
            rune(c, f"log_paul_rune_{side}", rune_mat, pj, (0.105 * big, 0.112 * big, 0.095 * big),
                 (s * 0.03, 0, 0.02), s * 90, 50, size=9.0, lift=1.06, glow=st == 3)
        # upper arm band, elbow, bracer
        rimmed_band(c, f"log_rerebrace_{side}", "upperarm_" + side, p,
                    [(0.07, -0.12), (0.072, -0.17), (0.067, -0.21)], arc=mirror_arc((-40, 200), s), rim_r=0.005,
                    mat=p["leather"])
        c.add(shapes.sphere(f"log_couter_{side}", p["enamel"], 0.05, at=(0, -0.02, 0.0), scale=(1.0, 0.8, 1.0)),
              "forearm_" + side)
        c.add(shapes.sphere(f"log_couter_gem_{side}", p["gold"], 0.018, at=(0, -0.058, 0.0), scale=(1, 0.5, 1)),
              "forearm_" + side)
        bracer = p["enamel"] if st >= 2 else p["leather"]
        rimmed_band(c, f"log_vambrace_{side}", "forearm_" + side, p,
                    [(0.056, -0.05), (0.06, -0.12), (0.066, -0.19), (0.078, -0.235)], rim_r=0.006, mat=bracer)
        for k, z in enumerate((-0.07, -0.15)):
            c.add(shapes.tube(f"log_vamb_band_{side}_{k}", p["gold"],
                              shapes.arc_points(1.0, 0, 360, 18, at=(0, 0, z), sx=0.06 + 0.06 * (k * 0.08),
                                                sy=0.06 + 0.06 * (k * 0.08)), 0.0045, closed=True),
                  "forearm_" + side)
        if st >= 2:  # a feather fin on the outside of the forearm
            feather(c, f"log_vamb_fin_{side}", p["gold"], "forearm_" + side, (s * 0.06, 0.0, -0.06),
                    (s * 0.35, -0.2, 1.0), (s, 0, 0), 0.1 + 0.03 * (st - 2), 0.028, curve=0.2, vee=0.15)
        body_mod.hand(c, side, p["leather"], knuckles=p["gold"])

    # ---------------------------------------------------------- head: winged helm
    h = "head"
    (hr, hat) = HELM
    c.add(shapes.shell("log_helm_top", p["enamel"], hr, (0, 360), (0, 54), thickness=0.011, at=hat), h)
    guard = c.add(shapes.shell("log_helm_guard", p["enamel"], (hr[0] * 1.02, hr[1] * 1.02, hr[2]), (62, 298),
                               (48, 98), thickness=0.011, at=hat), h)
    c.add(shapes.tube("log_helm_guard_l", p["gold"], shapes.edge(guard, "left", 0.004), 0.006), h)
    c.add(shapes.tube("log_helm_guard_r", p["gold"], shapes.edge(guard, "right", 0.004), 0.006), h)
    c.add(shapes.tube("log_helm_guard_b", p["gold"], shapes.edge(guard, "bottom", 0.004), 0.006), h)
    circ = on_shell(hr, hat, np.linspace(0, 360, 33), np.full(33, 56.0), 1.07)
    c.add(shapes.tube("log_circlet", p["rune"] if st == 3 else p["gold"], circ[:-1], 0.009, closed=True), h,
          glow=st == 3)
    crest = on_shell(hr, hat, np.zeros(14), np.linspace(-50, 50, 14), 1.05)  # a gold ridge front to back
    c.add(shapes.tube("log_helm_crest", p["gold"], crest[::-1], 0.008,
                      taper=lambda u: 0.6 + 0.6 * np.sin(np.pi * u)), h)
    brow = on_shell(hr, hat, 0, 58, 1.11)
    c.add(shapes.gem("log_brow_gem", p["rune"] if st >= 2 else p["enamel_light"], 0.017, at=brow), h, glow=st >= 2)
    feather(c, "log_brow_feather", p["gold"], h, brow + np.array([0, -0.002, 0.012]), (0, 0.15, 1), (0, 1, 0.1),
            0.05 + 0.02 * st, 0.018, curve=-0.3, vee=0.1)
    # wings at the temples
    count = (3, 4, 6)[st - 1]
    for s in (-1, 1):
        base = on_shell(hr, hat, s * 92, 56, 1.06)
        for k in range(count):
            a = np.radians(10 + 68 * k / max(count - 1, 1))
            length = (0.15, 0.20, 0.27)[st - 1] * (1.0 - 0.35 * (k / max(count - 1, 1)) ** 1.5)
            if k == 0:
                length *= 0.85
            feather(c, f"log_helm_wing_{s}_{k}", p["gold"], h, base + np.array([0, -0.004 * k, 0.003 * k]),
                    (s * 0.28, -np.cos(a), np.sin(a)), (s, 0.0, 0.1), length, 0.03 + 0.004 * st, curve=0.12,
                    vee=0.15)
            if st == 3 and k % 2 == 0:  # a mint light along the long ones
                feather(c, f"log_helm_light_{s}_{k}", p["wing"], h, base + np.array([s * 0.004, -0.004 * k, 0.0]),
                        (s * 0.30, -np.cos(a), np.sin(a) - 0.12), (s, 0.0, 0.1), length * 0.8, 0.016, curve=0.12,
                        vee=0.1, glow=True)

    # ---------------------------------------------------------- stage 3: wings of light
    if st == 3:
        for s in (-1, 1):
            # a gold arm rising up and out from the shoulder blade, feathers hanging from it
            root, bend, tip = (np.array([s * 0.07, -0.22, 0.21]), np.array([s * 0.15, -0.27, 0.43]),
                               np.array([s * 0.38, -0.27, 0.42]))

            def arm(u):
                return (1 - u) ** 2 * root + 2 * u * (1 - u) * bend + u * u * tip
            c.add(shapes.tube(f"log_wing_arm_{s}", p["gold"], [arm(u) for u in np.linspace(0, 1, 14)], 0.016,
                              taper=lambda u: 1.3 - 0.8 * u), "chest")
            n = 10
            for k in range(n):  # primaries: from hanging out-down near the body to sweeping up at the tip
                u = k / (n - 1)
                th = np.radians(-50 + 72 * u ** 1.2)
                axis = (s * np.cos(th), -0.12, np.sin(th))
                feather(c, f"log_wing_{s}_{k}", p["wing"], "chest", arm(u) + np.array([0, 0.004 * k, -0.01]), axis,
                        (0, -1, 0.1), 0.22 + 0.22 * u ** 0.8, 0.055 + 0.01 * u, curve=0.12, vee=0.18, glow=True,
                        thickness=0.005)
            for k in range(7):  # gold coverts along the arm, over the primaries' roots
                u = 0.05 + 0.85 * k / 6
                th = np.radians(-40 + 60 * u)
                feather(c, f"log_covert_{s}_{k}", p["gold"], "chest", arm(u) + np.array([0, -0.012, 0.0]),
                        (s * np.cos(th), -0.15, np.sin(th)), (0, -1, 0.1), 0.12 + 0.03 * u, 0.04, curve=0.08,
                        vee=0.2, thickness=0.006)
            c.add(shapes.sphere(f"log_wing_root_{s}", p["gold"], 0.032, at=root + np.array([0, -0.02, 0.0]),
                                scale=(1.0, 0.8, 1.2)), "chest")
            c.add(shapes.gem(f"log_wing_gem_{s}", p["rune"], 0.015, at=root + np.array([0, -0.05, 0.0]),
                             rot=(0, 0, np.pi)), "chest", glow=True)

    # ---------------------------------------------------------- cloth
    # hair: a ponytail held out from the helm by a gold clasp (clear of the body's cloth colliders)
    c.add(shapes.tube("log_clasp", p["gold"], [(0, -0.11, 0.135), (0, -0.155, 0.128), (0, -0.19, 0.12)], 0.026,
                      taper=lambda u: 1.0 - 0.25 * u), h)
    for k, y in enumerate((-0.15, -0.185)):
        c.add(shapes.tube(f"log_clasp_ring_{k}", p["gold_dark"] if k else p["gold"],
                          shapes.arc_points(0.03, 0, 360, 14, at=(0, y, 0.124 + 0.005 * (1 - k)),
                                            rot=(np.pi / 2, 0, 0)), 0.007, closed=True), h)
    hair_top = np.array([(x, -0.19 + 0.6 * x * x, 0.12) for x in np.linspace(-0.05, 0.05, 5)])
    c.cloth("log_hair", "head", hair_top, (0.36, 0.40, 0.44)[st - 1], 9, p["hair"], flare=0.45, lean=0.2,
            thickness=0.024, drag=1.2, bend=0.3, stiffness=1.0, flutter=0.3)
    # the light skirt: four panels with a player-colour hem
    skirt = (0.30, 0.34, 0.38)[st - 1]
    front = np.array([(x, 0.152 - 0.25 * x * x, 0.02) for x in np.linspace(-0.08, 0.08, 5)])
    c.cloth("log_skirt_front", "pelvis", front, skirt, 8, p["skirt"], mask=True, flare=1.25, lean=-0.1,
            back=(0, 1, 0), drag=1.6, flutter=1.2)
    rear = np.array([(x, -0.135 + 0.25 * x * x, 0.02) for x in np.linspace(0.08, -0.08, 5)])
    c.cloth("log_skirt_rear", "pelvis", rear, skirt + 0.03, 8, p["skirt"], mask=True, flare=1.25, lean=0.1,
            drag=1.6, flutter=1.2)
    for s, name in ((1, "log_skirt_R"), (-1, "log_skirt_L")):
        ys = np.linspace(0.06, -0.06, 4) * s
        side = np.array([(s * 0.183, y, 0.02) for y in ys])
        c.cloth(name, "pelvis", side, skirt * 0.85, 7, p["skirt"], mask=True, flare=1.2, lean=0.12,
                back=(s, 0, 0), drag=1.6, flutter=1.2)
    # the sash tail on the left hip (player colour)
    tail = np.array([(-0.19, 0.075, 0.03), (-0.2, 0.045, 0.03), (-0.2, 0.015, 0.03)])
    c.cloth("log_sash_tail", "pelvis", tail, (0.46, 0.55, 0.65)[st - 1], 9, p["cloth"], mask=True, flare=1.15,
            lean=0.1, back=(-0.6, -0.5, 0), drag=2.2, flutter=1.6)
    if st >= 2:  # two veils from the shoulder blades
        length = (0, 0.62, 1.05)[st - 1]
        for s in (-1, 1):
            xs = np.linspace(0.085, 0.215, 5) * s
            top = np.array([(x, -0.165 - 0.03 * np.cos(np.pi * (abs(x) - 0.085) / 0.13), 0.225) for x in xs])
            if s < 0:
                top = top[::-1]
            c.cloth(f"log_veil_{s}", "chest", top, length, 11 if st == 2 else 15, p["veil"], mask=True,
                    flare=1.5 if st == 2 else 1.9, lean=0.2, back=(0.25 * s, -1, 0), drag=2.0, thickness=0.008,
                    flutter=1.6 if st == 2 else 2.2, bend=0.08)
        c.collider("chest", (0.0, -0.05, 0.0), (0.0, -0.05, 0.2), 0.2)

    # ---------------------------------------------------------- props
    c.rifle(body=p["gunmetal"], trim=p["gold"], dark=p["dark"], energy=p["rune"], scale=1.3)
    c.pick(handle=p["leather"], head=p["enamel"], trim=p["gold"])


FAMILY = family(Look(key="armor-logistician", build=build))
