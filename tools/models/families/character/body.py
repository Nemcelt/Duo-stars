"""The base body under the armour (undersuit, head, hands) and the default
props (rifle, pick-hammer). A look calls c.body(...), c.rifle(...),
c.pick(...) with its own materials, then adds its armour on top."""

import math

import numpy as np

from . import rig, shapes


def limb(c, name, joint, length, r0, r1, mat, sx=1.0, sy=1.0, top=0.0, n=16):
    """A tapered limb along the joint's -Z, from `top` above the joint to `length` below."""
    prof = [(r0 * 0.75, top + r0 * 0.3), (r0, top), (r0 * 0.98, -length * 0.25),
            ((r0 + r1) / 2, -length * 0.6), (r1, -length), (r1 * 0.7, -length - r1 * 0.4)]
    return c.add(shapes.lathe(name, mat, prof, sx=sx, sy=sy, n=n, subsurf=1), joint)


def build(c, skin, suit, eyes=None, lips=None, face_scale=1.0):
    """Undersuit body and a sculpted, neutral face (the helmet covers the hair)."""
    # torso: pelvis, abdomen and rib cage blobs overlapping, so bending never cracks
    c.add(shapes.sphere("suit_pelvis", suit, 0.175, at=(0, -0.005, -0.01), scale=(1.0, 0.72, 0.75)), "pelvis")
    c.add(shapes.sphere("suit_belly", suit, 0.155, at=(0, 0.0, 0.08), scale=(0.98, 0.72, 0.9)), "waist")
    c.add(shapes.sphere("suit_ribs", suit, 0.19, at=(0, -0.01, 0.10), scale=(1.0, 0.70, 0.95)), "chest")
    c.add(shapes.lathe("suit_neck", suit, [(0.05, 0.14), (0.05, 0.22), (0.048, 0.30)], n=14, subsurf=1), "chest")
    # head: skull, face, nose, brow, ears hidden by the helmet
    c.add(shapes.sphere("head_skull", skin, 0.098, at=(0, 0.0, 0.135), scale=(0.95, 1.08, 1.12)), "head")
    c.add(shapes.sphere("head_jaw", skin, 0.07, at=(0, 0.03, 0.085), scale=(1.0, 1.0, 0.8)), "head")
    c.add(shapes.sphere("head_nose", skin, 0.016, at=(0, 0.103, 0.12), scale=(0.8, 1.0, 1.6)), "head")
    c.add(shapes.sphere("head_brow", skin, 0.06, at=(0, 0.07, 0.16), scale=(1.25, 0.55, 0.35)), "head")
    dark = eyes or c.material("eyes_dark", (0.05, 0.04, 0.05), 0.0, 0.3)
    for s in (-1, 1):
        c.add(shapes.sphere(f"head_eye_{s}", dark, 0.013, at=(s * 0.033, 0.091, 0.142), scale=(1.3, 0.6, 0.8),
                            subsurf=0), "head")
    if lips:
        c.add(shapes.sphere("head_lips", lips, 0.016, at=(0, 0.094, 0.085), scale=(1.4, 0.5, 0.5), subsurf=0),
              "head")
    for side, s in rig.SIDES.items():
        limb(c, f"suit_upperarm_{side}", "upperarm_" + side, rig.UPPER_ARM, 0.064, 0.05, suit, top=0.03)
        limb(c, f"suit_forearm_{side}", "forearm_" + side, rig.FOREARM, 0.05, 0.038, suit)
        limb(c, f"suit_thigh_{side}", "thigh_" + side, rig.THIGH, 0.095, 0.064, suit, top=0.04)
        limb(c, f"suit_shin_{side}", "shin_" + side, rig.SHIN, 0.064, 0.045, suit)
    return c


def hand(c, side, mat, knuckles=None):
    """A gauntleted hand: palm, fingers curled, thumb."""
    s = rig.SIDES[side]
    j = "hand_" + side
    c.add(shapes.sphere(f"hand_palm_{side}", mat, 0.042, at=(0, 0.0, -0.045), scale=(0.75, 1.0, 1.15)), j)
    c.add(shapes.sphere(f"hand_fingers_{side}", mat, 0.036, at=(0, 0.018, -0.088), scale=(0.75, 1.0, 0.9)), j)
    c.add(shapes.sphere(f"hand_thumb_{side}", mat, 0.017, at=(-s * 0.02, 0.03, -0.05), scale=(1, 1, 1.8),
                        rot=(0.4, 0, 0)), j)
    if knuckles is not None:
        c.add(shapes.sphere(f"hand_knuckles_{side}", knuckles, 0.038, at=(0, 0.02, -0.07),
                            scale=(0.82, 0.6, 0.45)), j)


def rifle(c, body, trim, dark, energy=None, scale=1.0):
    """A rifle along the gun joint's +Y (barrel), +Z up."""
    k = scale
    g = "gun"
    c.add(shapes.sphere("gun_body", body, 0.05 * k, at=(0, 0.04 * k, 0), scale=(0.75, 3.2, 1.0)), g)
    c.add(shapes.sphere("gun_stock", body, 0.04 * k, at=(0, -0.17 * k, -0.02 * k), scale=(0.7, 2.2, 1.25)), g)
    c.add(shapes.tube("gun_barrel", dark, [(0, 0.15 * k, 0.01 * k), (0, 0.42 * k, 0.01 * k)], 0.016 * k, n=10), g)
    c.add(shapes.tube("gun_muzzle", trim, [(0, 0.40 * k, 0.01 * k), (0, 0.45 * k, 0.01 * k)], 0.024 * k, n=12), g)
    c.add(shapes.tube("gun_rail", trim, [(0, -0.06 * k, 0.05 * k), (0, 0.16 * k, 0.05 * k)], 0.012 * k, n=8), g)
    c.add(shapes.tube("gun_grip", dark, [(0, -0.05 * k, -0.02 * k), (0, -0.07 * k, -0.10 * k)], 0.017 * k, n=8), g)
    c.add(shapes.tube("gun_mag", dark, [(0, 0.06 * k, -0.03 * k), (0, 0.08 * k, -0.11 * k)], 0.02 * k, n=8), g)
    if energy is not None:
        c.add(shapes.tube("gun_cell", energy, [(0.03 * k, -0.04 * k, 0.01 * k), (0.03 * k, 0.12 * k, 0.01 * k)],
                          0.011 * k, n=8), g, glow=True)


def pick(c, handle, head, trim):
    """A pick-hammer: handle along the tool joint's +Z, head at the top,
    the pick toward +Y (the swing)."""
    t = "tool"
    c.add(shapes.tube("tool_handle", handle, [(0, 0, -0.06), (0, 0, 0.62)], 0.017, n=10), t)
    c.add(shapes.tube("tool_band", trim, [(0, 0, 0.50), (0, 0, 0.60)], 0.024, n=10), t)
    c.add(shapes.tube("tool_pick", head, [(0, -0.09, 0.63), (0, 0.04, 0.66), (0, 0.16, 0.63), (0, 0.24, 0.57)],
                      0.03, n=10, taper=lambda u: 1.2 - 0.95 * u), t)
    c.add(shapes.sphere("tool_hammer", head, 0.04, at=(0, -0.09, 0.63), scale=(1.0, 1.0, 1.05)), t)
    c.add(shapes.tube("tool_collar", trim, [(0, -0.01, 0.635), (0, 0.03, 0.645)], 0.036, n=12), t)
