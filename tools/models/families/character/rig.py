"""The procedural humanoid skeleton of the character looks.

No Blender armature: every joint is an Empty parented to the character root,
and its matrix (character space) is set each frame from a pose. A pose is a
plain dict (see `Pose`) of a few readable numbers per body part; `solve`
turns it into joint matrices with forward kinematics for the spine, the head
and free arms, and an analytic two-bone IK for the legs (planted feet) and
for arms holding something (hand targets).

Character space: units of about 1 m (the root is scaled to tiles by the
renderer), feet on z = 0, facing +Y, its right hand on +X.
Bone convention: a limb joint's local -Z runs along the bone, +Y is the front
of the limb (knee cap, back of the hand when hanging).
"""

import math

from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------- proportions

# Heroic proportions (read at 100 px): short sturdy legs, broad shoulders,
# a big head and big hands (their joints are scaled: shapes made on them
# in plain units come out bigger).
PELVIS_Z = 0.90      # pelvis joint height, standing
WAIST = 0.11         # pelvis -> waist
CHEST = 0.18         # waist -> chest
NECK = 0.26          # chest -> neck (head joint)
HEAD = 0.13          # head joint -> head centre (before HEAD_SCALE)
HEAD_SCALE = 1.22
HAND_SCALE = 1.18
SHOULDER = Vector((0.225, -0.01, 0.20))  # chest -> right shoulder joint
UPPER_ARM = 0.27
FOREARM = 0.25
HAND = 0.09
HIP = Vector((0.105, 0.0, -0.06))       # pelvis -> right hip joint
THIGH = 0.39
SHIN = 0.38
ANKLE = 0.075        # ankle height over the sole

SIDES = {"L": -1, "R": 1}
JOINTS = ("pelvis", "waist", "chest", "head",
          "upperarm_L", "forearm_L", "hand_L", "upperarm_R", "forearm_R", "hand_R",
          "thigh_L", "shin_L", "foot_L", "thigh_R", "shin_R", "foot_R",
          "tasset_L", "tasset_R", "pauldron_L", "pauldron_R", "gun", "tool", "halo")


def T(v):
    return Matrix.Translation(Vector(v))


def R(x=0.0, y=0.0, z=0.0, order="XYZ"):
    return Euler((x, y, z), order).to_matrix().to_4x4()


def frame(origin, z_axis, y_hint):
    """Matrix at `origin` whose +Z is `z_axis` and +Y is as close as possible to `y_hint`."""
    z = Vector(z_axis).normalized()
    y = Vector(y_hint) - z * Vector(y_hint).dot(z)
    if y.length < 1e-6:
        y = Vector((0, 1, 0)) - z * z.y
    y.normalize()
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def two_bone(start, target, l1, l2, pole):
    """Elbow/knee position of a two-bone chain from `start` reaching for
    `target`, bending toward `pole` (a direction). Returns (joint, end)."""
    start, target, pole = Vector(start), Vector(target), Vector(pole)
    d = target - start
    dist = min(max(d.length, abs(l1 - l2) + 1e-4), (l1 + l2) * 0.9995)
    axis = d.normalized()
    end = start + axis * dist
    cos_a = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
    sin_a = math.sqrt(max(0.0, 1 - cos_a * cos_a))
    side = pole - axis * pole.dot(axis)
    if side.length < 1e-6:
        side = Vector((0, 1, 0)) - axis * axis.y
    side.normalize()
    return start + axis * (l1 * cos_a) + side * (l1 * sin_a), end


# ---------------------------------------------------------------- splines

def cyc(keys, p):
    """Cyclic Catmull-Rom through `keys` [(phase 0..1, value or tuple)] at phase p."""
    keys = sorted(keys)
    n = len(keys)
    p %= 1.0
    i = 0
    while i < n - 1 and keys[i + 1][0] <= p:
        i += 1
    if p < keys[0][0]:
        i = n - 1
    k0, k1 = keys[i], keys[(i + 1) % n]
    t0, t1 = k0[0], k1[0] + (1.0 if (i + 1) >= n or k1[0] <= k0[0] else 0.0)
    pp = p + (1.0 if p < t0 else 0.0)
    u = (pp - t0) / (t1 - t0) if t1 > t0 else 0.0
    a, b, c, d = (keys[(i - 1) % n][1], k0[1], k1[1], keys[(i + 2) % n][1])
    return _cr(a, b, c, d, u)


def lin(keys, t):
    """Non-cyclic Catmull-Rom through `keys` [(time, value)] at time t (clamped)."""
    keys = sorted(keys)
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    i = max(j for j in range(len(keys) - 1) if keys[j][0] <= t)
    k0, k1 = keys[i], keys[i + 1]
    u = (t - k0[0]) / (k1[0] - k0[0])
    a = keys[max(i - 1, 0)][1]
    d = keys[min(i + 2, len(keys) - 1)][1]
    return _cr(a, k0[1], k1[1], d, u)


def _cr(a, b, c, d, u):
    if isinstance(b, (tuple, list)):
        return tuple(_cr(*z, u) for z in zip(a, b, c, d))
    u2, u3 = u * u, u * u * u
    return 0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u2 + (-a + 3 * b - 3 * c + d) * u3)


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    if isinstance(a, (tuple, list)):
        return tuple(mix(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t


# ---------------------------------------------------------------- poses

def Pose(**kw):
    """A pose with neutral defaults. Fields (angles in radians):
    pelvis      (x, y, z) position; pelvis_rot (pitch, roll, yaw)
    waist, chest, head      (pitch, roll, yaw) relative rotations (pitch > 0 bends forward)
    foot_L/R    (x, y, z) ankle position; foot_rot_L/R (pitch, yaw), pitch > 0 lifts the toes
    knee_L/R    pole direction of the knee
    arm_L/R     ("fk", (forward, out, twist), elbow, (wrist pitch, roll, yaw))
                or ("ik", hand matrix (character space), elbow pole)
    gun, tool   matrix of the held prop (character space) or None
    t           phase of the cycle (for secondary motion: halo, glow pulses)"""
    p = {
        "pelvis": (0.0, 0.0, PELVIS_Z), "pelvis_rot": (0.0, 0.0, 0.0),
        "waist": (0.0, 0.0, 0.0), "chest": (0.0, 0.0, 0.0), "head": (0.0, 0.0, 0.0),
        "foot_L": (-0.11, 0.0, ANKLE), "foot_R": (0.11, 0.0, ANKLE),
        "foot_rot_L": (0.0, 0.08), "foot_rot_R": (0.0, -0.08),
        "knee_L": (-0.05, 1.0, 0.0), "knee_R": (0.05, 1.0, 0.0),
        "arm_L": ("fk", (0.05, 0.12, 0.0), 0.25, (0.0, 0.0, 0.0)),
        "arm_R": ("fk", (0.05, 0.12, 0.0), 0.25, (0.0, 0.0, 0.0)),
        "gun": None, "tool": None, "t": 0.0,
    }
    p.update(kw)
    return p


def rot3(angles):
    """(pitch, roll, yaw) -> rotation: pitch about +X bends forward (toward +Y)."""
    pitch, roll, yaw = angles
    return R(z=yaw) @ R(y=roll) @ R(x=-pitch)


def solve(pose):
    """Joint matrices (character space) of a pose."""
    out = {}
    pelvis = T(pose["pelvis"]) @ rot3(pose["pelvis_rot"])
    waist = pelvis @ T((0, 0, WAIST)) @ rot3(pose["waist"])
    chest = waist @ T((0, 0, CHEST)) @ rot3(pose["chest"])
    head = chest @ T((0, 0, NECK)) @ rot3(pose["head"]) @ Matrix.Scale(HEAD_SCALE, 4)
    out.update(pelvis=pelvis, waist=waist, chest=chest, head=head)
    for side, s in SIDES.items():
        # legs: IK from the hip to the ankle, knee toward its pole
        hip = (pelvis @ T((s * HIP.x, HIP.y, HIP.z))).translation
        ankle = Vector(pose["foot_" + side])
        knee_pole = Vector(pose["knee_" + side])
        knee, end = two_bone(hip, ankle, THIGH, SHIN, knee_pole)
        out["thigh_" + side] = frame(hip, hip - knee, knee_pole)
        out["shin_" + side] = frame(knee, knee - end, knee_pole)
        pitch, yaw = pose["foot_rot_" + side]
        out["foot_" + side] = T(end) @ R(z=yaw) @ R(x=pitch)
        # arms
        shoulder = chest @ T((s * SHOULDER.x, SHOULDER.y, SHOULDER.z))
        arm = pose["arm_" + side]
        if arm[0] == "fk":
            _, (fwd, out_, twist), elbow, wrist = arm
            upper = shoulder @ R(y=-s * out_) @ R(x=fwd) @ R(z=s * twist)
            fore = upper @ T((0, 0, -UPPER_ARM)) @ R(x=elbow)
            hand = fore @ T((0, 0, -FOREARM)) @ R(x=wrist[0], y=wrist[1], z=wrist[2])
        else:
            _, hand, pole = arm
            pole = Vector(pole)
            wrist_pos = hand.translation
            elbow_pos, end = two_bone(shoulder.translation, wrist_pos, UPPER_ARM, FOREARM, pole)
            upper = frame(shoulder.translation, shoulder.translation - elbow_pos, -pole)
            fore = frame(elbow_pos, elbow_pos - end, -pole)
            hand = hand.copy()
            hand.translation = end
        hand = hand @ Matrix.Scale(HAND_SCALE, 4)
        out["upperarm_" + side], out["forearm_" + side], out["hand_" + side] = upper, fore, hand
        # plates that follow a limb halfway (tassets over the hips, pauldrons)
        out["tasset_" + side] = between(pelvis, out["thigh_" + side], 0.45, out["thigh_" + side].translation)
        out["pauldron_" + side] = between(chest, upper, 0.35, upper.translation)
    out["gun"] = pose["gun"] if pose["gun"] is not None else Matrix.Translation((0, 0, -50))
    out["tool"] = pose["tool"] if pose["tool"] is not None else Matrix.Translation((0, 0, -50))
    # a point floating behind the head (halos, wings of light): turns a twelfth
    # of a turn per cycle, so a 12-fold ornament loops
    t = pose["t"]
    out["halo"] = (chest @ T((0, -0.16, NECK + HEAD * HEAD_SCALE + 0.04 + 0.008 * math.sin(2 * math.pi * t)))
                   @ R(y=2 * math.pi / 12 * t))
    return out


def between(a, b, t, origin):
    """Rotation between joint matrices a and b (0 = a, 1 = b), at `origin`."""
    qa, qb = a.to_quaternion(), b.to_quaternion()
    m = qa.slerp(qb, t).to_matrix().to_4x4()
    m.translation = origin
    return m


def colliders(joints, scale=1.0):
    """Body capsules (a, b, radius) for the cloth: torso, legs and upper arms."""
    caps = []

    def at(name, v):
        return (joints[name] @ Vector(v)).to_3d()
    caps.append((at("pelvis", (0, 0, -0.02)), at("chest", (0, -0.01, 0.12)), 0.17 * scale))
    caps.append((at("chest", (0, -0.03, 0.05)), at("chest", (0, -0.03, 0.18)), 0.19 * scale))
    for side, s in SIDES.items():
        caps.append((at("thigh_" + side, (0, 0, 0)), at("thigh_" + side, (0, 0, -THIGH)), 0.085 * scale))
        caps.append((at("shin_" + side, (0, 0, 0)), at("shin_" + side, (0, 0, -SHIN)), 0.065 * scale))
        caps.append((at("upperarm_" + side, (0, 0, 0)), at("upperarm_" + side, (0, 0, -UPPER_ARM)), 0.075 * scale))
    return caps
