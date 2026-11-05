"""Pipe to ground (1x1, 4 directions): the pipe of tools/models/families/pipe.py
comes from the connection edge, bends down in a swept elbow and dives into
a bolted ground collar on a dark footing; a small marker post with the
metal's paint stands beside it, as on buried lines.

Tiers are the metals, as for the pipe: 1 iron, 2 bronze, 3 titanium.
Every direction is one sprite with its shadow baked in (cut at the edge of
the connection, like the pipe), plus a frozen overlay (frozen_patch).
Parts: body, frost (frames north, east, south, west).
"""

import math

from mathutils import Vector

from families import pipe as base

N, E, S, W = base.N, base.E, base.S, base.W
DIRECTIONS = [("north", N), ("east", E), ("south", S), ("west", W)]
S0 = 0.08  # where the elbow starts, from the centre towards the connection
RB = base.ZC  # elbow radius: the pipe ends vertical at the ground
SINK = S0 - RB  # where it goes into the ground


def piece(m, d):
    p = m.p
    mat = base.metal(m)
    base.arm(m, d, S0)
    base.clamp_ring(m, d, 0.3)

    def path(t):
        a = math.pi / 2 + t * math.pi / 2
        s, z = S0 + RB * math.cos(a), RB * math.sin(a)
        return Vector((d[0] * s, d[1] * s, z))
    base.tube(m, path, base.R, mat)
    c = (d[0] * SINK, d[1] * SINK)
    m.box((0.6, 0.6, 0.04), (c[0] * 0.6, c[1] * 0.6, 0.02), p["dark_steel"], 0.015)
    m.cyl(0.27, 0.07, (c[0], c[1], 0.055), mat, vertices=40, bevel=0.01)
    m.cyl(base.R + 0.035, 0.09, (c[0], c[1], 0.11), mat, vertices=40, bevel=0.01)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        m.cyl(0.017, 0.022, (c[0] + 0.235 * math.cos(a), c[1] + 0.235 * math.sin(a), 0.1), p["dark_steel"],
              vertices=6, bevel=0.003)
    # the marker post, on the right of the line seen from the connection
    side = (d[1], -d[0])
    post = (c[0] + side[0] * 0.33 - d[0] * 0.12, c[1] + side[1] * 0.33 - d[1] * 0.12)
    m.cyl(0.022, 0.34, (post[0], post[1], 0.17), p["dark_steel"], vertices=12, bevel=0.004)
    m.cyl(0.034, 0.08, (post[0], post[1], 0.32), p["paint"], vertices=16, bevel=0.008)


def build(m):
    m.anim("directions", "color", len(DIRECTIONS))
    m.groups = m.frame_groups("directions")
    for g, (_, d) in zip(m.groups, DIRECTIONS):
        with m.under(g):
            piece(m, d)


def render(stage, m):
    k = base.kit()
    pieces, every = [], []
    for g, (name, d) in zip(m.groups, DIRECTIONS):
        objects = k.descendants(g)
        ghost_group = m.empty(f"ghost-{name}")
        with m.under(ghost_group):
            base.ghost(m, d)
        pieces.append((objects, k.descendants(ghost_group), (d,), None))
        every += objects
    frame = base.frame_around(every, every)
    files, frost = base.baked_pieces(stage, m, "ptg", pieces, frame)
    return {"parts": {"body": base.part(files, frame, line=4), "frost": base.part(frost, frame, line=4)},
            "directions": [name for name, _ in DIRECTIONS]}


FAMILY = {"key": "pipe-to-ground", "build": build, "render": render, "tiers": base.TIERS, "icon_view": (-35, 45)}
