"""Car and tank renders: a body RotatedAnimation (64 directions x 2 frames
of wheel or track motion: frames of a direction side by side, 16
directions per file), its runtime-tint mask and shadow, a turret
(64 directions) with mask and shadow, and the headlamp glow
(light_animation). Model as the rolling stock: front +Y, origin on the
ground under the vehicle centre.
"""

import math

from families.kit import descendants
from families.trains import Poses, render_set, tinted

DIRECTIONS = 64


class MotionPoses(Poses):
    """64 directions x `frames` motion frames (motion(f) poses the wheels)."""

    def __init__(self, stage, frames, motion):
        Poses.__init__(self, stage, [(k / DIRECTIONS, 0.0) for k in range(DIRECTIONS) for _ in range(frames)])
        self.frames = frames
        self.motion = motion
        if len(self.items) < DIRECTIONS * frames:  # TRAIN_FEW: keep whole directions
            step = DIRECTIONS // 8
            self.items = [(k / DIRECTIONS, 0.0) for k in range(0, DIRECTIONS, step) for _ in range(frames)]

    def apply(self, k):
        Poses.apply(self, k)
        self.motion(k % self.frames)

    def reset(self):
        Poses.reset(self)
        self.motion(0)


def render_vehicle(stage, m, turret_group, frames=2, turret_holdout=False):
    """Every set of a vehicle; m.motion(f) poses the motion frame f."""
    turret = descendants(turret_group) if turret_group else []
    hull = [o for o in stage.meshes() if o not in set(turret)]
    parts = {}
    per_file = 16 * frames
    poses = MotionPoses(stage, frames, m.motion)
    got, frame = render_set(stage, "body", poses, hull, per_file=per_file, line=frames, context=turret)
    parts.update(got)
    paint = tinted(hull, m.p)
    got, _ = render_set(stage, "mask", poses, paint, holdout=[o for o in hull if o not in paint], frame=frame,
                        per_file=per_file, line=frames, samples=24)
    parts.update(got)
    got, _ = render_set(stage, "shadow", poses, hull, "shadow", per_file=per_file, line=frames)
    parts.update(got)
    still = Poses(stage, [(k / DIRECTIONS, 0.0) for k in range(DIRECTIONS)])
    got, _ = render_set(stage, "light", still, hull, "glow", frame=frame, per_file=DIRECTIONS, line=8)
    parts.update(got)
    if turret:
        got, tframe = render_set(stage, "turret", still, turret, per_file=DIRECTIONS, line=8, samples=64)
        parts.update(got)
        tpaint = tinted(turret, m.p)
        if tpaint:
            got, _ = render_set(stage, "turretmask", still, tpaint, holdout=[o for o in turret if o not in tpaint],
                                frame=tframe, per_file=DIRECTIONS, line=8, samples=24)
            parts.update(got)
        got, _ = render_set(stage, "turretshadow", still, turret, "shadow", per_file=DIRECTIONS, line=8)
        parts.update(got)
    return {"parts": parts, "frames": frames}


def wheel(m, centre, r, width, side, spokes=6, group=None):
    """A chunky off-road wheel facing +-x (`side`), its hub turning in `group`."""
    p = m.p
    x, y, z = centre
    m.cyl(r, width, centre, p["rubber"], axis="x", vertices=32, bevel=0.03)
    for k in range(10):  # tread blocks
        a = 2 * math.pi * k / 10
        m.box((width + 0.02, 0.06, 0.05), (x, y + r * math.cos(a), z + r * math.sin(a)), p["rubber"], 0.01,
              rotation=(a, 0, 0))
    m.cyl(r * 0.6, width + 0.01, centre, p["dark_steel"], axis="x", vertices=24)
    hub = m.empty("hub", group, location=(x + side * (width / 2 + 0.005), y, z)) if group else None
    with m.under(hub or m.root):
        cx = 0 if hub else x + side * (width / 2)
        cy = 0 if hub else y
        cz = 0 if hub else z
        m.cyl(r * 0.5, 0.02, (cx, cy, cz), p["amber"], axis="x", vertices=24)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            m.box((0.025, 0.04, r * 0.9), (cx + side * 0.01, cy, cz), p["dark_steel"], 0.006, rotation=(a, 0, 0))
        m.cyl(r * 0.16, 0.05, (cx + side * 0.02, cy, cz), p["steel"], axis="x", vertices=12)
    return hub
