"""Heat pipe (1x1, every connection variant): a glowing heat tube laid in an
open steel trough, held by painted clamps; junctions, corners and tees meet
in a square junction box, endings close on a finned cap.

Tiers: 1 steel and amber clamps; 2 bronze bolts on the clamps and boxes;
3 a blue lamp on the boxes and clamps; 4 titanium cooling fins on the trough;
5 gold rims on the trough and violet conduits along its sides; 6 cryonite
crystals on the boxes.

Every variant is one frame of three sheets: pipes (colour), heat (glow of the
tube only, the rest a holdout) and pipe-shadows. Frames have fixed sizes, the
art reaching exactly the tile edges so neighbouring pipes join.
"""

from families import boiler as parts

N, E, S, W = (0, 1), (1, 0), (0, -1), (-1, 0)
# (connection_sprites key, arms, variation count), in sheet order; the first is the icon
KINDS = [
    ("cross", (N, E, S, W), 1),
    ("straight_vertical", (N, S), 3),
    ("straight_horizontal", (E, W), 3),
    ("corner_right_up", (E, N), 2),
    ("corner_left_up", (W, N), 2),
    ("corner_right_down", (E, S), 2),
    ("corner_left_down", (W, S), 2),
    ("t_up", (W, E, N), 1),
    ("t_down", (W, E, S), 1),
    ("t_right", (N, S, E), 1),
    ("t_left", (N, S, W), 1),
    ("ending_up", (N,), 1),
    ("ending_down", (S,), 1),
    ("ending_right", (E,), 1),
    ("ending_left", (W,), 1),
    ("single", (), 1),
]
TZ, TR = 0.17, 0.1  # tube axis height and radius
WALL, WALL_H = 0.17, 0.19  # trough half width and wall height
FRAME = {"frame": [64, 96], "shift": [0, -0.1875]}
SHADOW_FRAME = {"frame": [96, 80], "shift": [0.25, -0.0625]}


def variants():
    """[(kind, variation)] in sheet order."""
    return [(kind, v) for kind, _, count in KINDS for v in range(count)]


def along(d, a, b, w, h, z):
    """Box size and centre for a run from a to b (distances from the centre) in direction d."""
    c = (a + b) / 2
    size = (b - a, w, h) if d[0] else (w, b - a, h)
    return size, (d[0] * c, d[1] * c, z)


def run(m, d, a, b, hot):
    """Trough and tube from distance a to b along d."""
    p = m.p
    size, centre = along(d, a, b, 2 * WALL, 0.03, 0.035)
    m.box(size, centre, p["dark_steel"], 0.0)
    for side in (-1, 1):
        off = (-d[1] * side * (WALL - 0.015), d[0] * side * (WALL - 0.015))
        size, centre = along(d, a, b, 0.03, WALL_H, WALL_H / 2)
        m.box(size, (centre[0] + off[0], centre[1] + off[1], centre[2]), p["frame"], 0.0)
        if m.tier >= 5:
            size, centre = along(d, a, b, 0.036, 0.02, WALL_H)
            m.box(size, (centre[0] + off[0], centre[1] + off[1], centre[2]), p["gold"], 0.0)
            off2 = (-d[1] * side * (WALL + 0.012), d[0] * side * (WALL + 0.012))
            size, centre = along(d, a, b, 0.024, 0.024, 0.06)
            m.box(size, (centre[0] + off2[0], centre[1] + off2[1], centre[2]), p["conduit"], 0.0)
        if m.tier >= 4:
            for k in range(int((b - a) / 0.09)):
                t = a + 0.045 + 0.09 * k
                fin = (d[0] * t - d[1] * side * (WALL + 0.035), d[1] * t + d[0] * side * (WALL + 0.035))
                m.box((0.02, 0.06, 0.14) if d[0] else (0.06, 0.02, 0.14), (fin[0], fin[1], 0.09), p["titanium"], 0.0)
    p0 = (d[0] * a, d[1] * a, TZ)
    p1 = (d[0] * b, d[1] * b, TZ)
    with m.under(hot):
        m.rod(p0, p1, TR, parts.hot_material(m), vertices=20)
        m.rod((p0[0], p0[1], TZ + TR * 0.55), (p1[0], p1[1], TZ + TR * 0.55), TR * 0.45, parts.hot_material(m),
              vertices=12)


def clamp(m, d, t):
    """A painted clamp band across the trough at distance t along d."""
    p = m.p
    c = (d[0] * t, d[1] * t)
    w = 2 * WALL + 0.06
    size = (0.07, w, 0.06) if d[0] else (w, 0.07, 0.06)
    m.box(size, (c[0], c[1], TZ + TR + 0.01), p["paint"], 0.01)
    for side in (-1, 1):
        o = (-d[1] * side * (WALL + 0.02), d[0] * side * (WALL + 0.02))
        m.box((0.07, 0.04, TZ + TR) if d[0] else (0.04, 0.07, TZ + TR), (c[0] + o[0], c[1] + o[1], (TZ + TR) / 2),
              p["paint"], 0.008)
        if m.tier >= 2:
            m.cyl(0.016, 0.02, (c[0] + o[0] * 0.8, c[1] + o[1] * 0.8, TZ + TR + 0.045), p["trim"], vertices=8)
    if m.tier >= 3:
        m.cyl(0.018, 0.015, (c[0], c[1], TZ + TR + 0.045), p["light"], vertices=10)


def junction(m, variation, size=0.44):
    p = m.p
    h = TZ + TR + 0.05
    m.box((size, size, h), (0, 0, h / 2), p["frame"], 0.02)
    m.box((size - 0.1, size - 0.1, 0.03), (0, 0, h + 0.01), p["paint"], 0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.02, 0.025, (sx * (size / 2 - 0.035), sy * (size / 2 - 0.035), h + 0.005),
                  p["trim"] if m.tier >= 2 else p["steel"], vertices=8)
    if variation == 1:  # a hazard plate on the second variant
        m.box((size - 0.22, 0.06, 0.012), (0, 0, h + 0.03), p["hazard"], 0.0)
    if m.tier >= 3:
        m.cyl(0.03, 0.03, (0.07, -0.07, h + 0.035), p["light"], vertices=12)
    if m.tier >= 6:
        m.crystals((-0.06, 0.06, h + 0.02), count=3, size=0.2, seed=11 + variation)


def cap(m, d):
    """Finned end cap at the centre of an ending, facing away from the arm d."""
    p = m.p
    h = TZ + TR + 0.04
    m.box((0.36, 0.36, h), (0, 0, h / 2), p["frame"], 0.02)
    for k in range(4):
        o = -0.12 + 0.08 * k
        m.box((0.03, 0.4, h + 0.04) if d[1] else (0.4, 0.03, h + 0.04), (o, 0, (h + 0.04) / 2) if d[1] else
              (0, o, (h + 0.04) / 2), p["dark_steel"], 0.004)
    m.box((0.2, 0.2, 0.03), (0, 0, h + 0.04), p["paint"], 0.006)
    if m.tier >= 3:
        m.cyl(0.025, 0.02, (0, 0, h + 0.06), p["light"], vertices=10)


def variant(m, kind, arms, variation, hot):
    if kind == "single":
        for d in (N, S):
            run(m, d, 0.0, 0.2, hot)
            with m.under(m.empty("cap", location=(0, 0.25 * d[1], 0))):
                cap(m, d)
        clamp(m, N, 0.0)
        return
    straight = len(arms) == 2 and arms[0][0] == -arms[1][0] and arms[0][1] == -arms[1][1]
    start = 0.0 if straight else 0.2
    for d in arms:
        run(m, d, start, 0.5, hot)
    if straight:
        d = arms[0]
        spots = {0: [0.0], 1: [-0.26, 0.26], 2: [0.18]}[variation]
        for t in spots:
            clamp(m, d, t)
        if variation == 2:  # a ground support under the trough
            m.box((0.5, 0.12, 0.04) if d[1] else (0.12, 0.5, 0.04), (d[0] * -0.2, d[1] * -0.2, 0.02),
                  m.p["concrete"], 0.01)
    elif len(arms) == 1:
        cap(m, arms[0])
        clamp(m, arms[0], 0.36)
    else:
        junction(m, variation)


def build(m):
    m.anim("variants", "color", len(variants()))
    groups = m.variant_groups = m.frame_groups("variants")
    m.hot = []
    for (kind, arms, n) in KINDS:
        for v in range(n):
            g = groups[len(m.hot)]
            hot = m.empty(f"hot-{kind}-{v}", g)
            with m.under(g):
                variant(m, kind, arms, v, hot)
            m.hot.append(hot)


def render(stage, m):
    names = variants()
    group_list = m.variant_groups

    def all_of(i):
        return parts.objects(group_list[i])

    def hot_of(i):
        return parts.objects(m.hot[i])
    views = list(range(len(names)))
    meta = parts.render_parts(stage, [
        {"name": "pipes", "views": views, "passes": ["color"], "visible": all_of, "frame": FRAME,
         "samples": {"color": 64}},
        {"name": "heat", "views": views, "passes": ["glow"], "visible": hot_of,
         "holdout": lambda i: [o for o in all_of(i) if o not in set(hot_of(i))], "frame": FRAME,
         "samples": {"glow": 24}},
        {"name": "pipe-shadows", "views": views, "passes": ["shadow"], "visible": all_of, "frame": SHADOW_FRAME,
         "samples": {"shadow": 24}},
    ])
    meta["variants"] = [[kind, v] for kind, v in names]
    return meta


def preview(d):
    """A little network of every kind of joint (offsets in tiles)."""
    index = {f"{k}-{v}": i for i, (k, v) in enumerate(variants())}
    spots = {(-1, -1): "corner_right_down-0", (0, -1): "t_down-0", (1, -1): "corner_left_down-0",
             (-1, 0): "t_right-0", (0, 0): "cross-0", (1, 0): "t_left-0",
             (-1, 1): "corner_right_up-0", (0, 1): "t_up-0", (1, 1): "corner_left_up-1",
             (0, 2): "ending_up-0", (3, 0): "ending_right-0", (4, 0): "straight_horizontal-0",
             (5, 0): "cross-0", (6, 0): "straight_horizontal-2", (7, 0): "ending_left-0",
             (5, -1): "ending_down-0", (5, 1): "straight_vertical-2", (5, 2): "ending_up-0", (7, 2): "single-0"}
    out = []
    for pass_name, part, mode in (("shadow", "pipe-shadows", "shadow"), ("color", "pipes", "normal"),
                                  ("glow", "heat", "add")):
        for (x, y), name in sorted(spots.items(), key=lambda s: s[0][1]):
            out.append((part, pass_name, index[name], mode, (x, y)))
    return out


FAMILY = {"key": "heat-pipe", "build": build, "render": render, "icon_view": (-20, 50), "preview": preview}
