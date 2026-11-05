"""The animation cycles of the character looks, timed like the vanilla
character (base/prototypes/entity/character-animations.lua and Space Age's
mech armour):

  name                   frames dirs speed  notes
  idle                     22    8   0.15   breathing, cape in a breeze
  idle_with_gun            22    8   0.15   rifle at the ready
  running                  22    8   0.6    one stride; left foot down at 5, right at 16
  running_with_gun         22   18   0.6    aim from north to south through east
                                            (west is the mirror), plus the flipped shadow
  mining_with_tool         26    8   0.9    pick-hammer swing, strike at frame 19
  idle_with_gun_in_air      5    8   0.2    hover (armours with flight only)
  take_off                 16    8   0.6    crouch, spring, hover
  landing                  16    8   0.6    reach down, land, stand

Each cycle is a function of the frame returning a rig.Pose. The poses are
shared by every look (every look moves the same way; their armour, capes and
halos make them different).
"""

import math

from mathutils import Matrix, Vector

from . import rig
from .rig import Pose, cyc, lin, mix, smooth, frame

TAU = 2 * math.pi
DIRS8 = [i * 45.0 for i in range(8)]                 # north, then clockwise
DIRS18 = [i * 180.0 / 17 for i in range(18)]         # north to south through east


def gun_matrix(chest, offset=(0.10, 0.30, 0.08), pitch=0.0, yaw=0.0):
    """The rifle (local +Y the barrel, +Z up) held at `offset` from the chest,
    aimed level (plus pitch/yaw) whatever the chest does."""
    origin = (chest @ Vector(offset)).to_3d()
    aim = Vector((math.sin(yaw), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    return frame(origin, Vector((0, 0, 1)) - aim * aim.z, aim)


def hands_on_gun(gun):
    """Right hand on the grip, left hand under the fore-grip, and elbow poles."""
    right = gun @ Matrix.Translation((0.0, -0.06, -0.06))
    right = frame(right.translation, (gun.to_3x3() @ Vector((0.25, -0.3, 1))), gun.to_3x3() @ Vector((0, 1, 0)))
    left = gun @ Matrix.Translation((-0.01, 0.22, -0.05))
    left = frame(left.translation, (gun.to_3x3() @ Vector((-0.5, -0.4, 1))), gun.to_3x3() @ Vector((0, 1, 0)))
    return (("ik", right, (0.7, -0.5, -0.5)), ("ik", left, (-0.6, -0.1, -0.8)))


def hold_gun(pose, offset=(0.10, 0.30, 0.08), pitch=0.0, yaw=0.0):
    joints = rig.solve(pose)
    gun = gun_matrix(joints["chest"], offset, pitch, yaw)
    pose["gun"] = gun
    pose["arm_R"], pose["arm_L"] = hands_on_gun(gun)
    return pose


# ---------------------------------------------------------------- idle

def idle(f, n=22, gun=False):
    t = f / n
    breath = math.sin(TAU * t)
    sway = math.sin(TAU * t + 0.6)
    p = Pose(
        t=t,
        pelvis=(0.012 * sway, 0.0, rig.PELVIS_Z - 0.025 - 0.004 * breath),
        pelvis_rot=(0.0, 0.02 * sway, 0.06),
        waist=(0.02, -0.01 * sway, -0.03),
        chest=(-0.02 - 0.025 * breath, -0.01 * sway, -0.03),
        head=(0.02 + 0.015 * breath, 0.0, 0.05 * math.sin(TAU * t + 1.4)),
        foot_L=(-0.175, 0.05, rig.ANKLE), foot_R=(0.16, -0.06, rig.ANKLE),
        foot_rot_L=(0.0, 0.25), foot_rot_R=(0.0, -0.18),
        knee_L=(-0.25, 1.0, 0.0), knee_R=(0.25, 1.0, 0.0),
        arm_L=("fk", (0.05 + 0.02 * breath, 0.22 + 0.02 * breath, 0.3), 0.35, (0.1, 0.0, 0.0)),
        arm_R=("fk", (0.02 + 0.02 * breath, 0.20 + 0.02 * breath, 0.3), 0.30, (0.1, 0.0, 0.0)),
    )
    if gun:
        p["chest"] = (0.02 - 0.02 * breath, 0.0, 0.0)
        p["pelvis_rot"] = (0.0, 0.0, 0.12)
        hold_gun(p, offset=(0.11, 0.30, 0.04 + 0.006 * breath), pitch=-0.12, yaw=0.0)
    return p


# ---------------------------------------------------------------- run

FOOT_KEYS = [  # phase from the foot's contact: (y, z, toe pitch)
    (0.00, (0.36, 0.10, 0.35)),
    (0.08, (0.18, 0.077, 0.02)),
    (0.22, (-0.14, 0.076, -0.05)),
    (0.33, (-0.42, 0.13, -0.6)),
    (0.45, (-0.50, 0.36, -1.15)),
    (0.58, (-0.28, 0.52, -1.0)),
    (0.72, (0.14, 0.50, -0.35)),
    (0.87, (0.40, 0.25, 0.2)),
]
BOB_KEYS = [(0.0, 0.845), (0.14, 0.815), (0.40, 0.885), (0.70, 0.905)]  # over half a stride


def run(f, n=22, gun=False):
    p_left = (f - 5) / n          # left foot down at frame 5, right at 16
    p_right = p_left + 0.5
    c = math.cos(TAU * p_left)
    q = (p_left % 0.5) / 0.5
    p = Pose(t=f / n)
    p["pelvis"] = (0.0, 0.0, cyc(BOB_KEYS, q))
    p["pelvis_rot"] = (0.10, 0.0, -0.18 * c)
    p["waist"] = (0.18, 0.0, 0.13 * c)
    p["chest"] = (0.14 + 0.04 * math.cos(TAU * 2 * p_left), 0.0, 0.16 * c)
    p["head"] = (-0.36, 0.0, -0.09 * c)
    for side, ph in (("L", p_left), ("R", p_right)):
        s = rig.SIDES[side]
        y, z, pitch = cyc(FOOT_KEYS, ph)
        p["foot_" + side] = (s * 0.10, y, z)
        p["foot_rot_" + side] = (pitch, -s * 0.05)
        p["knee_" + side] = (s * 0.08, 1.0, -0.1)
        # the arm swings against the leg of its side
        swing = -math.cos(TAU * ph)
        p["arm_" + side] = ("fk", (0.2 + 0.95 * swing, 0.18 + 0.06 * max(0, -swing), 0.35),
                            1.2 + 0.4 * swing, (0.2, 0.0, 0.0))
    if gun:
        p["waist"] = (0.15, 0.0, 0.05 * c)
        p["chest"] = (0.08, 0.0, 0.04 * c)
        p["head"] = (-0.24, 0.0, -0.03 * c)
        hold_gun(p, offset=(0.10, 0.30, 0.10), pitch=0.0, yaw=-0.04 * c)
    return p


def run_wind(f, n=22, speed=3.2):
    return (0.8 * math.sin(TAU * 2 * f / n), -speed, 1.2 * math.sin(TAU * 3 * f / n + 1.0))


def breeze(f, n=22):
    return (0.5 + 0.4 * math.sin(TAU * f / n), -0.9 + 0.5 * math.sin(TAU * 2 * f / n + 0.5), 0.15)


# ---------------------------------------------------------------- mining

SWING_KEYS = [  # frame: (swing angle deg from forward-horizontal, roll, crouch, chest pitch)
    (0, (-38, 0.15, 0.02, 0.15)),
    (5, (20, 0.25, 0.0, 0.0)),
    (11, (105, 0.32, -0.02, -0.18)),
    (14, (128, 0.30, -0.025, -0.22)),
    (16, (90, 0.22, 0.0, -0.05)),
    (18, (-20, 0.10, 0.08, 0.35)),
    (19, (-60, 0.06, 0.11, 0.48)),
    (21, (-58, 0.08, 0.10, 0.42)),
    (26, (-38, 0.15, 0.02, 0.15)),
]


def mining(f, n=26):
    angle, roll, crouch, lean = lin(SWING_KEYS, f)
    p = Pose(t=f / n)
    p["pelvis"] = (0.0, -0.04 - 0.05 * crouch, rig.PELVIS_Z - 0.04 - crouch)
    p["pelvis_rot"] = (0.05 + 0.3 * lean, 0.0, 0.25)
    p["waist"] = (0.10 + 0.3 * lean, 0.0, -0.10)
    p["chest"] = (0.05 + 0.35 * lean, 0.0, -0.12)
    p["head"] = (-0.10 - 0.3 * lean, 0.0, 0.0)
    p["foot_L"] = (-0.15, 0.20, rig.ANKLE)
    p["foot_R"] = (0.15, -0.16, rig.ANKLE)
    p["foot_rot_L"] = (0.0, 0.15)
    p["foot_rot_R"] = (0.0, -0.45)
    p["knee_L"] = (-0.2, 1.0, 0.0)
    p["knee_R"] = (0.35, 1.0, 0.0)
    joints = rig.solve(p)
    chest = joints["chest"]
    a = math.radians(angle)
    pivot = (chest @ Vector((0.06, 0.12, 0.10))).to_3d()
    direction = Vector((roll * math.cos(a) * 0.0 + 0.18 * roll, math.cos(a), math.sin(a))).normalized()
    swing_dir = Vector((0.0, math.sin(a), -math.cos(a)))
    grip = pivot + direction * 0.30
    tool = frame(grip, direction, swing_dir)
    p["tool"] = tool
    right = frame((tool @ Vector((0, 0, 0.02))).to_3d(), tool.to_3x3() @ Vector((-1, 0, 0.2)), tool.to_3x3() @ Vector((0, 0, 1)))
    left = frame((tool @ Vector((0, 0, 0.20))).to_3d(), tool.to_3x3() @ Vector((1, 0, 0.2)), tool.to_3x3() @ Vector((0, 0, 1)))
    p["arm_R"] = ("ik", right, (0.7, -0.5, -0.4))
    p["arm_L"] = ("ik", left, (-0.7, -0.4, -0.5))
    return p


# ---------------------------------------------------------------- flight

def hover(f, n=5, t_override=None):
    t = (f / n) if t_override is None else t_override
    bob = math.sin(TAU * t)
    p = Pose(
        t=t,
        pelvis=(0.0, 0.0, rig.PELVIS_Z + 0.02 * bob),
        pelvis_rot=(0.10, 0.0, 0.0),
        waist=(0.02, 0.0, 0.0), chest=(-0.02, 0.0, 0.0), head=(-0.04, 0.0, 0.0),
        foot_L=(-0.10, 0.10, 0.24 + 0.02 * bob), foot_R=(0.11, -0.04, 0.17 + 0.02 * bob),
        foot_rot_L=(-0.75, 0.1), foot_rot_R=(-0.85, -0.1),
        knee_L=(-0.1, 1.0, 0.2), knee_R=(0.1, 1.0, 0.1),
    )
    hold_gun(p, offset=(0.11, 0.30, 0.06), pitch=-0.05)
    return p


def blend(a, b, t):
    """Mix two poses (numbers and leg targets; arms re-solved on the gun)."""
    out = dict(a)
    for k, v in a.items():
        if k in ("arm_L", "arm_R", "gun", "tool"):
            continue
        if isinstance(v, (tuple, float, int)):
            out[k] = mix(v, b[k], t)
    return out


def take_off(f, n=16):
    stand, air = idle(0, gun=True), hover(0)
    crouch = dict(stand)
    crouch["pelvis"] = (0.0, -0.03, rig.PELVIS_Z - 0.17)
    crouch["pelvis_rot"] = (0.25, 0.0, 0.06)
    crouch["chest"] = (0.10, 0.0, 0.0)
    crouch["knee_L"], crouch["knee_R"] = (-0.3, 1.0, 0.0), (0.3, 1.0, 0.0)
    spring = dict(air)
    spring["pelvis"] = (0.0, 0.0, rig.PELVIS_Z + 0.08)
    spring["foot_L"], spring["foot_R"] = (-0.11, -0.05, 0.12), (0.12, -0.08, 0.08)
    spring["foot_rot_L"], spring["foot_rot_R"] = (-1.0, 0.05), (-1.1, -0.05)
    if f <= 5:
        p = blend(stand, crouch, smooth(f / 5))
    elif f <= 9:
        p = blend(crouch, spring, smooth((f - 5) / 4))
    else:
        p = blend(spring, air, smooth((f - 9) / 6))
    p["t"] = f / n
    return hold_gun(p, offset=(0.11, 0.30, 0.05))


def landing(f, n=16):
    stand, air = idle(0, gun=True), hover(0)
    reach = dict(air)
    reach["foot_L"], reach["foot_R"] = (-0.14, 0.06, 0.12), (0.13, -0.05, 0.10)
    reach["foot_rot_L"], reach["foot_rot_R"] = (-0.2, 0.2), (-0.25, -0.15)
    touch = dict(stand)
    touch["pelvis"] = (0.0, -0.02, rig.PELVIS_Z - 0.14)
    touch["pelvis_rot"] = (0.2, 0.0, 0.06)
    touch["chest"] = (0.12, 0.0, 0.0)
    touch["knee_L"], touch["knee_R"] = (-0.3, 1.0, 0.0), (0.3, 1.0, 0.0)
    if f <= 6:
        p = blend(air, reach, smooth(f / 6))
    elif f <= 10:
        p = blend(reach, touch, smooth((f - 6) / 4))
    else:
        p = blend(touch, stand, smooth((f - 10) / 5))
    p["t"] = f / n
    return hold_gun(p, offset=(0.11, 0.30, 0.05))


# ---------------------------------------------------------------- the table

def _spec(frames, dirs, speed, pose, wind, props=(), cyclic=True, flight=False, dt=None):
    return {"frames": frames, "directions": dirs, "speed": speed, "pose": pose, "wind": wind,
            "props": set(props), "cyclic": cyclic, "flight": flight,
            "dt": dt or 1.0 / (speed * 60.0)}


ANIMS = {
    "idle": _spec(22, DIRS8, 0.15, lambda f: idle(f), breeze),
    "idle_with_gun": _spec(22, DIRS8, 0.15, lambda f: idle(f, gun=True), breeze, props=("gun",)),
    "running": _spec(22, DIRS8, 0.6, lambda f: run(f), run_wind, dt=0.016),
    "running_with_gun": _spec(22, DIRS18, 0.6, lambda f: run(f, gun=True), run_wind, props=("gun",), dt=0.016),
    "mining_with_tool": _spec(26, DIRS8, 0.9, mining, lambda f: breeze(f, 26), props=("tool",)),
    "idle_with_gun_in_air": _spec(5, DIRS8, 0.2, hover, lambda f: (0.6 * math.sin(TAU * f / 5), -1.6, 1.4),
                                  props=("gun",), flight=True),
    "take_off": _spec(16, DIRS8, 0.6, take_off, lambda f: (0.0, -0.8, 0.4 + 2.5 * smooth((f - 6) / 6)),
                      props=("gun",), cyclic=False, flight=True),
    "landing": _spec(16, DIRS8, 0.6, landing, lambda f: (0.0, -0.8, 2.0 * (1 - smooth((f - 6) / 6))),
                     props=("gun",), cyclic=False, flight=True),
}
GROUND = ("idle", "idle_with_gun", "running", "running_with_gun", "mining_with_tool")
FLIGHT = ("idle_with_gun_in_air", "take_off", "landing")
