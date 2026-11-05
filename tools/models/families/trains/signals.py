"""Rail signals and the train stop: shared model parts and renders.

Signals (RotatedAnimation, 16 directions x signal states, one row per
direction): a low armoured signal cabinet beside the rail, lamps on top.
Direction 0 is the vanilla one: lamps in a column along the rail (north to
south); the lights of the prototype sit 0.5 tile apart on that column.
Parts: "structure" (colour and glow: the lit lamp), "shadow" (repeated for
every state, so the layer has the same frames).
"""

import math

from families import kit
from families.kit import descendants

from families import trains
from families.trains import Poses, render_set

LAMP = {
    "green": (0.25, 1.0, 0.35),
    "yellow": (1.0, 0.62, 0.1),
    "red": (1.0, 0.16, 0.1),
    "blue": (0.45, 0.5, 1.0),
}


def lens_materials(m):
    """Per colour: a dark lens (off) and a lit lens (bright in colour, lit in glow)."""
    mat = kit.H["material"]
    out = {}
    for name, c in LAMP.items():
        off = mat(f"lens_off_{name}", tuple(0.18 * x + 0.02 for x in c), 0.0, 0.15)
        on = mat(f"lens_on_{name}", tuple(0.6 * x for x in c), 0.0, 0.2, glow=c, cold=tuple(0.85 * x for x in c),
                 emit=(c, 0.45))
        out[name] = (off, on)
    return out


def cabinet(m, length, width=0.42, height=0.26):
    """The signal cabinet along y on a concrete footing, Duo amber edge and
    hazard ends; returns its top height."""
    p = m.p
    m.box((width + 0.16, length + 0.16, 0.06), (0, 0, 0.03), p["concrete"], 0.02)
    m.box((width, length, height), (0, 0, 0.06 + height / 2), p["dark_steel"], 0.05)
    m.box((width + 0.012, length + 0.012, 0.035), (0, 0, 0.06 + height - 0.05), p["amber"], 0.01)
    for sy in (-1, 1):
        m.box((width - 0.08, 0.02, height * 0.5), (0, sy * (length / 2 + 0.003), 0.06 + height * 0.45), p["hazard"],
              0.004)
    for sx in (-1, 1):  # cable glands towards the rail
        m.cyl(0.03, 0.08, (sx * (width / 2 + 0.03), 0, 0.12), p["steel"], axis="x", vertices=10)
    return 0.06 + height


def lamp(m, centre, colour, lenses, states, visor=True):
    """A lamp hood at `centre` (top of the cabinet) with an off and a lit lens:
    states[colour] lists (off, on) objects to switch."""
    p = m.p
    x, y, z = centre
    m.cyl(0.15, 0.12, (x, y, z + 0.06), p["frame"], vertices=28)
    m.torus(0.15, 0.02, (x, y, z + 0.12), p["steel"])
    off = m.sphere(0.11, (x, y, z + 0.12), lenses[colour][0], scale=(1, 1, 0.55))
    on = m.sphere(0.11, (x, y, z + 0.12), lenses[colour][1], scale=(1, 1, 0.55))
    if visor:  # a half visor on the far side, shading the lens
        m.box((0.3, 0.04, 0.1), (x, y + 0.15, z + 0.16), p["dark_steel"], 0.01)
    off.hide_render = True  # the icon shows the lamps lit
    states.setdefault(colour, []).append((off, on))


def render_signal(stage, m, states_order, exclusive=False):
    """Rows of 16 directions x states; `m.lenses` = {colour: [(off, on)]}.
    `exclusive`: the lenses share one place, only the lit one is drawn."""
    count = 16
    poses = Poses(stage, [(k / count, 0.0) for k in range(count)])
    every = stage.meshes()
    lit_objs = {o for pairs in m.lenses.values() for pair in pairs for o in pair}
    base = [o for o in every if o not in lit_objs]
    offs = [pair[0] for pairs in m.lenses.values() for pair in pairs]
    frame = poses.frame(every)
    shadow_frame = poses.frame(base, shadow=True)
    from families.radar import shoot
    trains.fast(stage.scene)
    files, shadows = [], []
    for k in range(len(poses)):
        poses.apply(k)
        for state in states_order:
            visible = base + [on if colour == state else off for colour, pairs in m.lenses.items()
                              for off, on in pairs if colour == state or not exclusive]
            name = f"sig-{k}-{state}"
            for render_pass in ("color", "glow"):
                shoot(stage, f"{name}-{render_pass}", frame, render_pass, visible, samples=64 if render_pass == "color" else 32)
            files.append(name)
        shoot(stage, f"sigshadow-{k}-shadow", shadow_frame, "shadow", base + offs[:1 if exclusive else None])
        shadows += [f"sigshadow-{k}"] * len(states_order)
    poses.reset()
    n = len(states_order)
    return {"parts": {
        "structure": {"files": files, "frame": frame["frame"], "shift": frame["shift"], "line_length": n,
                      "passes": ["color", "glow"]},
        "shadow": {"files": shadows, "frame": shadow_frame["frame"], "shift": shadow_frame["shift"], "line_length": n,
                   "passes": ["shadow"]},
    }, "states": list(states_order), "directions": count}
