"""Heat pipe (1x1, every connection variant), after the base game's: two thin
copper tubes side by side, lying low, glowing with the heat; corners cut at 45
degrees, slim clamps, a small bolted plate where lines meet, a finned stop at
the ends. Look A of tmp/maquette-chaleur.html, chosen by the owner
(2026-12-31): the trough of before was too wide and too high.

Tiers: 1 steel and amber clamps; 2 bronze bolts; 3 a blue lamp on the plates;
4 titanium edges on the clamps; 5 gold ones; 6 a cryonite crystal on the
plates. The tubes themselves never change.

Every variant is one frame of three sheets: pipes (colour), heat (glow of the
tubes only, the rest a holdout) and pipe-shadows. Frames have fixed sizes, the
art reaching exactly the tile edges so neighbouring pipes join. The reactor,
the heating tower and the heat exchanger draw their heat lines with `run`,
`clamp`, `junction` and `stop`: render them again after a change here.
"""

import math

from families import boiler as parts
from families import shapes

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
TZ, TR, GAP = 0.085, 0.066, 0.068  # height and radius of the tubes, distance to the centre line
BEND = 0.2  # where a corner is cut
FRAME = {"frame": [64, 96], "shift": [0, -0.1875]}
SHADOW_FRAME = {"frame": [96, 80], "shift": [0.25, -0.0625]}


def variants():
    """[(kind, variation)] in sheet order."""
    return [(kind, v) for kind, _, count in KINDS for v in range(count)]


def at(d, s):
    return (d[0] * s, d[1] * s)


def turn_of(d):
    return math.atan2(d[1], d[0])


def beside(points, offset):
    """The line `offset` to the left of a line in the plane, mitred."""
    out = []
    for i, (x, y) in enumerate(points):
        ways = []
        for a, b in ((i - 1, i), (i, i + 1)):
            if a >= 0 and b < len(points):
                dx, dy = points[b][0] - points[a][0], points[b][1] - points[a][1]
                length = math.hypot(dx, dy)
                ways.append((-dy / length, dx / length))
        nx, ny = sum(w[0] for w in ways), sum(w[1] for w in ways)
        length = math.hypot(nx, ny)
        nx, ny = nx / length, ny / length
        k = offset / max(0.3, nx * ways[0][0] + ny * ways[0][1])
        out.append((x + nx * k, y + ny * k))
    return out


def tubes(m, points, hot):
    """The two tubes along a line in the plane."""
    with m.under(hot):
        for side in (-GAP, GAP):
            tube = shapes.sweep([(x, y, TZ) for x, y in beside(points, side)], TR, parts.hot_material(m), joined=True)
            tube["fit_free"] = True  # it meets the next piece on the tile edge


def run(m, d, a, b, hot):
    """The tubes from distance a to b along d."""
    tubes(m, [at(d, a), at(d, b)], hot)


def bar(m, centre, angle, width, length, height, mat, bevel=0.008):
    """A bar across a line going at `angle`, standing on the ground."""
    m.box((length, width, height), (centre[0], centre[1], height / 2), mat, bevel, rotation=(0, 0, angle))


def clamp_at(m, centre, angle):
    p = m.p
    bar(m, centre, angle, 0.31, 0.1, 0.165, p["dark_steel"])
    if m.tier >= 4:
        edge = p["gold"] if m.tier >= 5 else p["titanium"]
        bar(m, centre, angle, 0.22, 0.076, 0.174, edge, 0.004)
    bar(m, centre, angle, 0.2, 0.05, 0.18, p["paint"], 0.004)
    for s in (-1, 1):
        m.cyl(0.02, 0.03, (centre[0] - math.sin(angle) * s * 0.128, centre[1] + math.cos(angle) * s * 0.128, 0.17),
              p["trim"], vertices=8)


def clamp(m, d, t):
    """A slim painted clamp across the tubes at distance t along d."""
    clamp_at(m, at(d, t), turn_of(d))


def junction(m, variation, size=0.33):
    """The bolted plate where lines meet."""
    p = m.p
    half = size / 2 - 0.037
    m.box((size, size, 0.17), (0, 0, 0.085), p["dark_steel"], 0.03)
    if m.tier >= 4:
        m.box((size - 0.1, size - 0.1, 0.012), (0, 0, 0.172), p["gold"] if m.tier >= 5 else p["titanium"], 0.004)
    m.box((size - 0.13, size - 0.13, 0.02), (0, 0, 0.176), p["paint"], 0.006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.022, 0.03, (sx * half, sy * half, 0.175), p["trim"], vertices=8)
    if m.tier >= 3:
        m.cyl(0.026, 0.02, (0.05, -0.05, 0.19), p["light"], vertices=12)
    m.crystals((-0.03, 0.03, 0.18), count=2, size=0.15, seed=11 + variation)


def cap(m, d, t=0.05):
    """The finned stop of an end, at distance t along d (away from its arm)."""
    p = m.p
    angle = turn_of(d)
    bar(m, at(d, t), angle, 0.22, 0.2, 0.15, p["frame"])
    for k in range(3):
        bar(m, at(d, t + 0.075 * k - 0.05), angle, 0.31 - 0.02 * k, 0.045, 0.18, p["dark_steel"])


def stop(m, outward, t=0.17):
    """The low painted stop of a closed heat connection, at distance t."""
    bar(m, at(outward, t), turn_of(outward), 0.36, 0.12, 0.2, m.p["dark_steel"], 0.02)
    bar(m, at(outward, t), turn_of(outward), 0.24, 0.05, 0.212, m.p["paint"], 0.004)


def variant(m, kind, arms, variation, hot):
    if kind == "single":
        tubes(m, [(0, 0.3), (0, -0.3)], hot)
        clamp(m, N, 0.0)
        for d in (N, S):
            cap(m, d, 0.24)
    elif len(arms) == 1:
        d = (-arms[0][0], -arms[0][1])
        tubes(m, [at(arms[0], 0.5), (0, 0)], hot)
        cap(m, d)
    elif len(arms) > 2:
        for d in arms:
            run(m, d, 0.1, 0.5, hot)
        junction(m, variation)
    elif arms[0][0] == -arms[1][0] and arms[0][1] == -arms[1][1]:
        tubes(m, [at(arms[0], 0.5), at(arms[1], 0.5)], hot)
        if variation < 2:
            clamp(m, arms[0], 0.0)
    else:
        a, b = arms
        tubes(m, [at(a, 0.5), at(a, BEND), at(b, BEND), at(b, 0.5)], hot)
        q = ((b[0] - a[0]) / math.sqrt(2), (b[1] - a[1]) / math.sqrt(2))
        clamp_at(m, at(a, BEND), math.atan2(q[1] - a[1], q[0] - a[0]))
        clamp_at(m, at(b, BEND), math.atan2(q[1] + b[1], q[0] + b[0]))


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
