"""Gate (1x1, 6 tiers): the stone wall's barrier (families/stone_wall.py) in
hazard stripes, between two dark steel posts with lamps, on a steel sill. The
posts carry the band and the cap of the walls of their tier (look B of
tmp/maquette-retouches.html, owner's choice, 2026-12-31).
Opening, the barrier sinks into the sill (16 frames).

Renders, per orientation (horizontal: the wall runs east-west):
  <orientation>-<f>-<pass>.png   the gate at frame f (0 closed, 15 open)
  <orientation>-rail-<f>-...     the same on rails, without the sill
  <orientation>-rail-base        the posts' pads, under the rails variant
  wall-patch                     the wall from a vertical gate down to the
                                 wall below (the game draws it when there is one)
"""

from families import gun_turret as turret
from families import stone_wall as wall

kit = turret.kit
FRAMES = 16
POST = 0.44  # distance of the posts from the centre


def opening(f):
    """How far the barrier has sunk at frame f."""
    return turret.ease(f, FRAMES) * (wall.TOP - 0.1)


def barrier(m, vertical, sunk):
    """The barrier sunk by `sunk`: the part still above the sill."""
    axis = "y" if vertical else "x"
    top = wall.TOP - 0.04
    profile = [(0.24, 0.03), (0.22, 0.1), (wall.half(top) - 0.03, top)]
    floor = 0.03 + sunk
    cut = []
    for (h0, z0), (h1, z1) in zip(profile, profile[1:]):
        if z0 >= floor:
            cut.append((h0, z0))
        elif z1 > floor:
            cut.append((h0 + (h1 - h0) * (floor - z0) / (z1 - z0), floor))
    cut.append(profile[-1])
    if len(cut) < 2 or cut[-1][1] - cut[0][1] < 0.005:
        return
    obj = wall.extrude(cut, axis, -0.4, 0.4, m.p["hazard"])
    obj.location.z -= sunk  # the stripes move down with the barrier


def posts(m, vertical, pads_only=False):
    p = m.p
    for s in (-1, 1):
        x, y = (0, s * POST) if vertical else (s * POST, 0)
        if pads_only:
            size = (0.44, 0.14, 0.03) if vertical else (0.14, 0.44, 0.03)
            m.box(size, (x, y, 0.015), p["concrete"], 0.01)
            continue
        size = (0.42, 0.1, wall.TOP + 0.06) if vertical else (0.1, 0.42, wall.TOP + 0.06)
        m.box(size, (x, y, (wall.TOP + 0.06) / 2), p["dark_steel"], 0.01)
        band = (0.43, 0.11, 0.16) if vertical else (0.11, 0.43, 0.16)
        m.box(band, (x, y, 0.36), p["band"], 0.01)
        cap = (0.43, 0.11, 0.03) if vertical else (0.11, 0.43, 0.03)
        m.box(cap, (x, y, wall.TOP + 0.07), p["edge"], 0.01)
        m.cyl(0.035, 0.03, (x, y, wall.TOP + 0.09), p["light"], vertices=12)


def gate(m, name, vertical, f, rail=False):
    group = m.empty(name)
    with m.under(group):
        if not rail:
            wall.extrude([(0.28, 0.0), (0.28, 0.03)], "y" if vertical else "x", -0.5, 0.5, m.p["dark_steel"])
        posts(m, vertical)
        barrier(m, vertical, opening(f))
    return group


def build(m):
    """Icon: the closed gate."""
    wall.materials(m)
    m.gate_icon = gate(m, "icon", False, 0)
    wall.world_noise()


def render(stage, m):
    for obj in kit.descendants(m.gate_icon):
        obj.hide_render = True
    parts = {}

    def bounds(groups, shadow):
        out = None
        for group in groups:
            out = kit.union(out, turret.screen_bounds(turret.group_points(group), group, shadow))
        return out

    def sheet(name, groups, line=8):
        wall.world_noise()
        meshes = [kit.descendants(g) for g in groups]
        lit = any(turret.glows(ms) for ms in meshes)
        fr = kit.fit(bounds(groups, False), kit.GLOW_MARGIN if lit else kit.MARGIN)
        sh = kit.fit(bounds(groups, True), kit.MARGIN + 10)
        files = [f"{name}-{k}" for k in range(len(groups))]
        passes = ["color", "glow"] if lit else ["color"]
        for ms, file in zip(meshes, files):
            for render_pass in passes:
                stage.shoot(f"{file}-{render_pass}", fr, render_pass, ms)
            stage.shoot(f"{file}-shadow", sh, "shadow", ms)
        parts[name] = turret.part(files, fr, passes, min(line, len(files)))
        parts[name + "-shade"] = turret.part(files, sh, ["shadow"], min(line, len(files)))

    for orientation, vertical in (("horizontal", False), ("vertical", True)):
        sheet(orientation, [gate(m, f"{orientation}-{f}", vertical, f) for f in range(FRAMES)])
        sheet(orientation + "-rail", [gate(m, f"{orientation}-rail-{f}", vertical, f, rail=True)
                                      for f in range(FRAMES)])
        group = m.empty(f"{orientation}-rail-base")
        with m.under(group):
            posts(m, vertical, pads_only=True)
        sheet(orientation + "-rail-base", [group])
    group = m.empty("wall-patch")
    with m.under(group):  # from the south post to the centre of the wall below, of any tier: no colour
        for profile, mat in wall.layers(m, band=False):
            wall.extrude(profile, "y", -1.0, -POST + 0.04, mat)
    sheet("wall-patch", [group])
    return {"parts": parts, "frames": FRAMES}


FAMILY = {"key": "gate", "build": build, "render": render, "icon_view": (0, 50)}
