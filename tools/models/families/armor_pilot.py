"""The pilot's armour: a midnight blue, sleek flying armour with red swept
fins and blue energy (character look, see families/character/__init__.py).

  stage 1 (levels 1-2)  sculpted midnight blue plates with silver rims, a
                        closed swept-back helmet with a blue visor and red
                        fin crests at the temples, a flight harness in the
                        player colour, a compact flight pack with red fins
  stage 2 (levels 3-4)  folded wing fins on the back (a strut and three
                        red-edged blades a side), glowing blue seams, a
                        central helmet crest, bigger fins
  stage 3 (levels 5-6)  ascension: large wings of five red-edged feathers a
                        side, held high and folded on the ground, spread in
                        flight; a blue rune circle on the back that grows in
                        flight, jets and a ring of light under the feet,
                        energy trails from the wing tips

The wings move with the animation: this module poses them per frame (see
`Motion`) on top of the shared pipeline, without changing it: it wraps the
look's render to know which animation and frame are drawn, and widens the
frame bounds to every wing state.
"""

import math

import numpy as np
from mathutils import Matrix, Vector

from . import character as ch
from .character import Look, family, rig, shapes
from .character import body as body_mod

BLUE = (0.10, 0.36, 1.0)     # the pilot's energy
CORE = (0.34, 0.66, 1.0)


def palette(c):
    p = {
        "plate": c.material("pil_plate", (0.040, 0.068, 0.180), 0.35, 0.26, coat=(0.70, 0.82, 1.0)),
        "plate_hi": c.material("pil_plate_hi", (0.075, 0.125, 0.290), 0.35, 0.24, coat=(0.80, 0.88, 1.0)),
        "silver": c.material("pil_silver", (0.70, 0.75, 0.84), 1.0, 0.22),
        "silver_dark": c.material("pil_silver_dark", (0.36, 0.40, 0.48), 1.0, 0.32),
        "red": c.material("pil_red", (0.62, 0.025, 0.03), 0.25, 0.28, coat=(1.0, 0.75, 0.75)),
        "red_dark": c.material("pil_red_dark", (0.26, 0.012, 0.018), 0.4, 0.35),
        "suit": c.material("pil_suit", (0.030, 0.034, 0.050), 0.0, 0.70, noise=0.15),
        "skin": c.material("pil_skin", (0.78, 0.58, 0.46), 0.0, 0.55),
        "strap": c.material("pil_strap", (0.80, 0.80, 0.80), 0.0, 0.62),   # player colour
        "dark": c.material("pil_dark", (0.05, 0.055, 0.07), 0.7, 0.35),
        "gunmetal": c.material("pil_gunmetal", (0.12, 0.14, 0.20), 0.85, 0.30, noise=0.1),
        "energy": c.energy("pil_energy", BLUE, 2.2, cold=(0.45, 0.75, 1.0)),
        "core": c.energy("pil_core", CORE, 3.5, cold=(0.70, 0.90, 1.0)),
        "jet": c.energy("pil_jet", (0.18, 0.50, 1.0), 4.0, cold=(0.70, 0.88, 1.0)),
    }
    c.engrave(p["plate"], scale=55.0, strength=0.3)
    c.engrave(p["plate_hi"], scale=55.0, strength=0.3)
    return p


def mirror_arc(arc, s):
    a0, a1 = arc
    return (a0, a1) if s > 0 else (-a1, -a0)


# ---------------------------------------------------------------- shapes

def fin(name, mat, a, b, up, height, sweep, tip=0.4, thickness=0.010, rows=7, cols=5, bulge=0.0):
    """A swept fin: root chord from `a` (front) to `b` (back), rising `height`
    along `up` and pushed back by `sweep`; the tip chord is `tip` of the root."""
    a, b, up, sweep = (np.asarray(v, dtype=float) for v in (a, b, up, sweep))
    up = up / np.linalg.norm(up)
    tip_f = a + up * height + sweep
    tip_b = tip_f + (b - a) * tip
    grid = []
    for v in np.linspace(0, 1, cols):
        row = []
        for t in np.linspace(0, 1, rows):
            root = a + (b - a) * t
            top = tip_f + (tip_b - tip_f) * t
            pt = root * (1 - v) + top * v
            # a little camber so it is not a flat card
            side = np.cross(b - a, up)
            side /= np.linalg.norm(side) + 1e-9
            pt = pt + side * bulge * math.sin(math.pi * t) * (1 - v)
            row.append(pt)
        grid.append(row)
    obj = shapes.mesh_object(name, np.array(grid), mat, thickness=thickness, subsurf=2)
    obj["lead"] = [list(a + (tip_f - a) * v) for v in np.linspace(0, 1, 8)] + \
                  [list(tip_f + (tip_b - tip_f) * t) for t in np.linspace(0.15, 1, 5)]
    return obj


def ribbon(name, mat, pts, normals, width, thickness=0.008):
    """A flat strap along `pts` lying on a surface of normals `normals`."""
    pts, normals = np.asarray(pts, float), np.asarray(normals, float)
    tang = np.gradient(pts, axis=0)
    tang /= np.linalg.norm(tang, axis=1)[:, None] + 1e-9
    across = np.cross(tang, normals)
    across /= np.linalg.norm(across, axis=1)[:, None] + 1e-9
    grid = np.stack([pts - across * width / 2, pts, pts + across * width / 2], axis=1)
    return shapes.mesh_object(name, grid, mat, thickness=thickness, subsurf=1)


def on_ellipsoid(points, centre, radii, lift):
    """Projects points on an ellipsoid (centre, radii) and lifts them off it."""
    centre, radii = np.asarray(centre, float), np.asarray(radii, float)
    out, normals = [], []
    for p in np.asarray(points, float):
        d = (p - centre) / radii
        q = centre + (p - centre) / np.linalg.norm(d)
        n = (q - centre) / radii ** 2
        n /= np.linalg.norm(n)
        out.append(q + n * lift)
        normals.append(n)
    return np.array(out), np.array(normals)


def path(keys, n=14):
    """A smooth path through key points (Catmull-Rom)."""
    keys = [np.asarray(k, float) for k in keys]
    out = []
    for i in range(len(keys) - 1):
        p0, p1, p2 = keys[max(i - 1, 0)], keys[i], keys[i + 1]
        p3 = keys[min(i + 2, len(keys) - 1)]
        for u in np.linspace(0, 1, n, endpoint=(i == len(keys) - 2)):
            u2, u3 = u * u, u * u * u
            out.append(0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    return np.array(out)


def feather_grid(length, width, side, rows=11, cols=5, ridge=0.010):
    """A feather blade in its own space: spine along +Z, width across +X
    (the trailing side toward -side*X), face toward +Y."""
    grid = []
    for t in np.linspace(0, 1, rows):
        w = width * (0.42 + 0.58 * math.sin(math.pi * min(t * 1.1, 1.0) * 0.5 + 0.35)) * (1 - t ** 5)
        lead, trail = 0.22 * w, 0.78 * w
        bend = 0.06 * length * t * t      # the tip curls toward the leading edge
        row = []
        for u in np.linspace(-1, 1, cols):
            x = u * (trail if u < 0 else lead)
            px = side * (x + bend)
            py = ridge * (1 - u * u) * (1 - t)
            row.append((px, py, t * length))
        grid.append(row)
    return np.array(grid)


# ---------------------------------------------------------------- wings

def frame(origin, z_axis, y_hint):
    return rig.frame(Vector(origin), Vector(z_axis), Vector(y_hint))


def rot_about(axis, angle, pivot):
    m = Matrix.Rotation(angle, 4, Vector(axis))
    return Matrix.Translation(Vector(pivot)) @ m @ Matrix.Translation(-Vector(pivot))


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


class Wing:
    """One wing on the chest: a strut from the shoulder blade to a wrist and
    feathers hanging from it. `pose(state)` gives the matrix (chest space) of
    each part for a state {spread 0..1, flap -1..1, trail 0..1}."""

    def __init__(self, c, p, s, stage):
        self.s = s
        self.big = stage == 3
        self.pivot = np.array([s * 0.085, -0.205, 0.20])
        self.strut_len = 0.40 if self.big else 0.24
        self.n = 5 if self.big else 3
        self.lengths = ([0.98, 0.90, 0.80, 0.68, 0.56] if self.big else [0.62, 0.53, 0.44])
        self.widths = ([0.27, 0.27, 0.25, 0.23, 0.20] if self.big else [0.17, 0.16, 0.14])
        self.groups = []   # (objects, function(state) -> chest-space matrix)
        # the strut: a silver-trimmed arm with a joint ball at each end
        L = self.strut_len
        strut = [c.add(shapes.lathe(f"pil_strut_{s}", p["plate_hi"],
                                    [(0.030, -0.01), (0.042, 0.03), (0.036, L * 0.6), (0.030, L)], n=12),
                       "chest"),
                 c.add(shapes.sphere(f"pil_strut_root_{s}", p["silver"], 0.045), "chest"),
                 c.add(shapes.sphere(f"pil_strut_wrist_{s}", p["silver"], 0.040, at=(0, 0, L)), "chest"),
                 c.add(shapes.tube(f"pil_strut_line_{s}", p["energy"] if stage >= 2 else p["silver"],
                                   [(0, -0.040, 0.03), (0, -0.034, L * 0.97)], 0.007), "chest", glow=stage >= 2),
                 c.add(fin(f"pil_strut_fin_{s}", p["red"], (0, 0.0, L * 0.25), (0, 0.0, L * 0.95),
                           (s, 0.0, 0.25), 0.05 + 0.03 * self.big, (s * 0.01, 0, 0.06), tip=0.5), "chest")]
        self.groups.append((strut, self.strut_matrix))
        for k in range(self.n):
            l, w = self.lengths[k], self.widths[k]
            g = feather_grid(l, w, s)
            objs = [c.add(shapes.mesh_object(f"pil_feather_{s}_{k}", g, p["plate"], thickness=0.012, subsurf=2),
                          "chest")]
            # red edge around the blade (both edges and the tip) and the spine
            lead = g[:, -1 if s > 0 else 0].copy()
            trail = g[:, 0 if s > 0 else -1].copy()
            outline = np.concatenate([lead, trail[::-1][1:]])
            objs.append(c.add(shapes.tube(f"pil_feather_rim_{s}_{k}", p["red"], outline, 0.011, n=8),
                              "chest"))
            spine = g[:-2, g.shape[1] // 2] + np.array([0, 0.016, 0])
            objs.append(c.add(shapes.tube(f"pil_feather_spine_{s}_{k}", p["silver"],
                                          spine, 0.006, taper=lambda u: 1.2 - 0.8 * u), "chest"))
            back = spine * np.array([1, -1, 1]) + np.array([0, -0.004, 0])
            objs.append(c.add(shapes.tube(f"pil_feather_spine_b_{s}_{k}", p["silver_dark"], back, 0.005),
                              "chest"))
            objs.append(c.add(shapes.sphere(f"pil_feather_cap_{s}_{k}", p["silver"], 0.026,
                                            scale=(1.0, 0.7, 1.4)), "chest"))
            self.groups.append((objs, lambda st, k=k: self.feather_matrix(k, st)))
            if self.big and k == 0:  # an energy trail from the wing tip (flight)
                tip = g[-1, g.shape[1] // 2]
                pts = [tip + np.array([0, 0.42 * u, -0.10 * u * u]) for u in np.linspace(0, 1, 10)]
                pts = [(0, 0.012 * math.sin(math.pi * u), 0.50 * u) for u in np.linspace(0, 1, 10)]
                trail_obj = c.add(shapes.tube(f"pil_trail_{s}", p["jet"], pts, 0.014,
                                              taper=lambda u: 1.0 - 0.95 * u), "chest", glow=True, when="flight")
                self.tip = tip
                self.groups.append(([trail_obj], self.trail_matrix))

    def trail_matrix(self, st):
        """The wing-tip trail: from the tip of the first feather, streaming back."""
        tip = (self.feather_matrix(0, st) @ Vector(self.tip)).to_3d()
        k = max(st["trail"], 1e-3)
        return frame(tip, (self.s * 0.25, -0.55, -1.0), (0, -1, 0)) @ Matrix.Diagonal((k, k, k, 1))

    # directions: X out (times s), Y forward, Z up (chest space)
    def strut_dir(self, st):
        s = self.s
        folded = unit((s * 0.30, -0.32, 0.90))
        spread = unit((s * 1.0, -0.22, 0.42))
        d = unit(folded * (1 - st["spread"]) + spread * st["spread"])
        return d

    def flap(self, st):
        return rot_about((0, 1, 0), -self.s * math.radians(14) * st["flap"] * st["spread"], self.pivot)

    def strut_matrix(self, st):
        return self.flap(st) @ frame(self.pivot, self.strut_dir(st), (0, 1, 0))

    def feather_matrix(self, k, st):
        s = self.s
        d = self.strut_dir(st)
        attach = self.pivot + d * self.strut_len * (1.0 - 0.13 * k)
        folded = unit((s * (0.10 + 0.07 * k), -0.38 - 0.05 * k, -1.0))
        theta = math.radians(24 - 22 * k)
        spread = unit((s * math.cos(theta), -0.30, math.sin(theta)))
        # primaries open first
        u = smooth(st["spread"] * 1.25 - 0.06 * k) if st["spread"] < 1 else 1.0
        if st["spread"] > 1:
            u = st["spread"]
        fan = st["flap"] * st["spread"] * math.radians(4 + 2 * k)  # the fan opens on the down stroke
        dk = unit(folded * (1 - u) + spread * u)
        dk = np.array(Matrix.Rotation(-s * fan, 3, Vector((0, 1, 0))) @ Vector(dk))
        return self.flap(st) @ frame(attach, dk, (0, -1, 0.1))


class Motion:
    """Poses the moving parts (wings, jets, rune circle) for the animation
    and frame being drawn. The shared renderer only sets joints, so this wraps
    the look's render: `render_anim` tells it the animation, the frame is found
    from the joints, and `local_corners` is widened to every state."""

    def __init__(self, c):
        self.c = c
        self.groups = []      # (objects, function(state) -> matrix)
        self.anim = None
        self.keys = []
        orig_apply = c.apply

        def apply(joints, sheets=None):
            orig_apply(joints, sheets)
            self.pose(self.state_of(joints))
        c.apply = apply

    def add(self, objs, fn):
        self.groups.append((objs, fn))

    def set(self, st):
        for objs, fn in self.groups:
            m = fn(st)
            for o in objs:
                o.matrix_basis = m

    def pose(self, st):
        self.set(st)

    # which frame of which animation is this?
    def begin(self, anim):
        self.anim = anim
        spec = ch.cycles.ANIMS[anim]
        self.keys = [fingerprint(rig.solve(spec["pose"](f))) for f in range(spec["frames"])]

    def state_of(self, joints):
        if self.anim is None or not self.keys:
            return state(None, 0)
        fp = fingerprint(joints)
        f = int(np.argmin([np.abs(fp - k).sum() for k in self.keys]))
        return state(self.anim, f)

    def corners(self, original):
        """local_corners over every state the wings take in this animation."""
        def wide(c):
            if self.anim is None:
                return original(c)
            n = ch.cycles.ANIMS[self.anim]["frames"]
            states = {tuple(sorted(st.items())): st for st in (state(self.anim, f) for f in range(n))}
            states = list(states.values())
            out = None
            for st in states:
                self.set(st)
                got = original(c)
                if out is None:
                    out = {k: [v.min(axis=0), v.max(axis=0)] for k, v in got.items()}
                else:
                    for k, v in got.items():
                        out[k][0] = np.minimum(out[k][0], v.min(axis=0))
                        out[k][1] = np.maximum(out[k][1], v.max(axis=0))
            box = {}
            for k, (lo, hi) in out.items():
                box[k] = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1])
                                   for z in (lo[2], hi[2])])
            return box
        return wide


def fingerprint(joints):
    return np.array([*joints["pelvis"].translation, *joints["foot_L"].translation, *joints["foot_R"].translation,
                     *joints["chest"].translation, *joints["head"].col[1][:3]])


# per frame of the flight animations: (spread, flap, thrust)
TAKE_OFF = [(0.00, 0.0, 0.0), (0.02, 0.0, 0.0), (0.05, 0.1, 0.0), (0.08, 0.2, 0.0), (0.12, 0.3, 0.05),
            (0.20, 0.5, 0.35), (0.45, 1.0, 1.25), (0.75, 1.0, 1.5), (0.95, 0.3, 1.4), (1.04, -0.8, 1.2),
            (1.02, -1.0, 1.1), (1.0, -0.5, 1.0), (1.0, 0.2, 0.95), (1.0, 0.4, 0.95), (1.0, 0.2, 0.95),
            (1.0, 0.0, 0.95)]
LANDING = [(1.0, 0.0, 0.95), (1.0, 0.3, 0.95), (1.0, 0.6, 1.0), (1.0, 0.9, 1.1), (1.02, 0.6, 1.25),
           (1.03, -0.4, 1.4), (0.98, -1.0, 1.4), (0.85, -0.8, 1.0), (0.65, -0.4, 0.55), (0.45, -0.1, 0.25),
           (0.28, 0.0, 0.08), (0.16, 0.0, 0.0), (0.08, 0.0, 0.0), (0.03, 0.0, 0.0), (0.01, 0.0, 0.0),
           (0.0, 0.0, 0.0)]


def state(anim, f):
    if anim == "idle_with_gun_in_air":
        phase = 2 * math.pi * f / 5
        st = {"spread": 1.0, "flap": 0.55 * math.sin(phase), "thrust": 0.92 + 0.08 * math.cos(phase),
              "spin": f / 5}
    elif anim == "take_off":
        sp, fl, th = TAKE_OFF[f]
        st = {"spread": sp, "flap": fl, "thrust": th, "spin": f / 16}
    elif anim == "landing":
        sp, fl, th = LANDING[f]
        st = {"spread": sp, "flap": fl, "thrust": th, "spin": f / 16}
    else:
        st = {"spread": 0.0, "flap": 0.0, "thrust": 0.0, "spin": 0.0}
    st["trail"] = smooth((st["spread"] - 0.5) / 0.5) * min(1.0, 0.4 + 0.6 * st["thrust"])
    return st


def scaled(at, k, axes=(1, 1, 1), rot=None):
    """Matrix: scale by k (per axis weights) around `at`, then optional rotation."""
    k = max(k, 1e-3)
    s = Matrix.Diagonal((k ** axes[0], k ** axes[1], k ** axes[2], 1))
    m = Matrix.Translation(Vector(at)) @ (rot or Matrix.Identity(4)) @ s
    return m


# ---------------------------------------------------------------- build

def build(c):
    p = palette(c)
    st = c.stage
    motion = Motion(c)
    c.body(skin=p["skin"], suit=p["suit"])
    glow2 = st >= 2
    seam = p["energy"] if glow2 else p["silver"]

    # ---------------------------------------------------------- torso
    centre, radii = (0, 0.0, 0.085), (0.212, 0.176, 0.232)

    chest = c.add(shapes.shell("pil_breast", p["plate"], radii, (-104, 104), (24, 118), thickness=0.016,
                               at=centre), "chest")
    c.add(shapes.tube("pil_breast_rim", p["silver"], shapes.edge(chest, "top"), 0.008), "chest")
    c.add(shapes.tube("pil_breast_low", p["silver"], shapes.edge(chest, "bottom"), 0.007), "chest")
    back = c.add(shapes.shell("pil_back", p["plate"], (0.208, 0.166, 0.228), (78, 282), (26, 112),
                              thickness=0.016, at=(0, -0.005, 0.085)), "chest")
    c.add(shapes.tube("pil_back_rim", p["silver"], shapes.edge(back, "top"), 0.007), "chest")
    # pectoral plates: two raised, swept plates meeting in a V at the core
    for s in (-1, 1):
        pec = c.add(shapes.shell(f"pil_pec_{s}", p["plate_hi"], (0.222, 0.186, 0.238), mirror_arc((8, 78), s),
                                 (30, 74), thickness=0.014, at=centre, rows=10, cols=12), "chest")
        c.add(shapes.tube(f"pil_pec_rim_{s}", seam, shapes.edge(pec, "bottom", 0.005), 0.0065), "chest",
              glow=glow2)
        c.add(shapes.tube(f"pil_pec_side_{s}", p["silver"],
                          shapes.edge(pec, "right" if s > 0 else "left", 0.005), 0.006), "chest")
        # side vents under the arms
        for k in range(3):
            z = 0.06 + 0.035 * k
            pts, _ = on_ellipsoid([(s * 0.21, 0.06 - 0.01 * k, z), (s * 0.20, -0.02 - 0.01 * k, z - 0.01)],
                                  centre, radii, 0.006)
            c.add(shapes.tube(f"pil_vent_{s}_{k}", seam if st == 3 else p["silver_dark"], pts, 0.0065), "chest",
                  glow=st == 3)
    # the flight core: a blue lens in a silver ring at the sternum
    core_r = 0.030 + 0.008 * (st - 1)
    c.add(shapes.sphere("pil_core", p["core"], core_r, at=(0, 0.188, 0.14), scale=(1.0, 0.45, 1.0)), "chest",
          glow=True)
    c.add(shapes.tube("pil_core_ring", p["silver"], shapes.arc_points(core_r * 1.3, 0, 360, 24,
                                                                       at=(0, 0.19, 0.14), rot=(math.pi / 2, 0, 0)),
                      0.008, closed=True), "chest")
    for k in range(4):  # four silver claws holding the lens
        a = math.radians(45 + 90 * k)
        d = np.array([math.sin(a), 0, math.cos(a)])
        c.add(shapes.tube(f"pil_core_claw_{k}", p["silver"],
                          [np.array([0, 0.19, 0.14]) + d * core_r * 1.3, np.array([0, 0.188, 0.14]) + d * core_r * 2.0
                           + np.array([0, -0.012, 0])], 0.007, taper=lambda u: 1.0 - 0.6 * u), "chest")
    if st == 3:  # energy lines from the core to the shoulders
        for s in (-1, 1):
            pts, _ = on_ellipsoid([(s * 0.04, 0.17, 0.17), (s * 0.10, 0.15, 0.24), (s * 0.17, 0.08, 0.28)],
                                  centre, radii, 0.02)
            c.add(shapes.tube(f"pil_core_line_{s}", p["energy"], path(pts, 6), 0.0055), "chest", glow=True)
    # collar: a high, swept-back gorget
    c.add(shapes.lathe("pil_gorget", p["plate"], [(0.085, 0.31), (0.095, 0.285), (0.13, 0.24), (0.165, 0.195)],
                       sy=0.86, thickness=0.012, cap=False, n=28), "chest")
    collar = [(0.1 * math.sin(a), 0.086 * math.cos(a), 0.31 + 0.035 * (1 - math.cos(a)) / 2)
              for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    c.add(shapes.tube("pil_gorget_rim", p["silver"], collar, 0.007, closed=True), "chest")
    c.add(shapes.shell("pil_collar_back", p["plate_hi"], (0.12, 0.11, 0.11), (130, 230), (10, 70),
                       thickness=0.012, at=(0, -0.02, 0.30)), "chest")

    # flight harness (player colour): straps over the shoulders crossing at the core, and down the back
    for s in (-1, 1):
        front = path([(s * 0.12, 0.00, 0.33), (s * 0.12, 0.12, 0.28), (s * 0.06, 0.17, 0.19),
                      (-s * 0.05, 0.17, 0.06), (-s * 0.11, 0.13, -0.02)], 6)
        pts, normals = on_ellipsoid(front, centre, (0.215, 0.180, 0.236), 0.024)
        c.add(ribbon(f"pil_strap_f_{s}", p["strap"], pts, normals, 0.058), "chest", mask=True)
        rear = path([(s * 0.12, 0.00, 0.33), (s * 0.12, -0.10, 0.29), (s * 0.08, -0.16, 0.16),
                     (s * 0.09, -0.15, 0.0)], 6)
        pts, normals = on_ellipsoid(rear, (0, -0.005, 0.085), (0.21, 0.170, 0.232), 0.024)
        c.add(ribbon(f"pil_strap_b_{s}", p["strap"], pts, normals, 0.058), "chest", mask=True)
        for z, y in ((0.215, 0.19), (0.27, 0.13)):  # silver buckles on the straps
            q, _ = on_ellipsoid([(s * 0.095 if z > 0.25 else s * 0.07, y, z)], centre, radii, 0.034)
            c.add(shapes.sphere(f"pil_buckle_{s}_{z}", p["silver"], 0.016, at=q[0], scale=(1.3, 0.6, 0.9)), "chest")
    # abdomen lames
    for i, (z0, z1, r) in enumerate([(0.13, 0.055, 0.168), (0.07, -0.015, 0.176)]):
        lame = c.add(shapes.lathe(f"pil_lame_{i}", p["plate_hi" if i == 0 else "plate"],
                                  [(r * 0.96, z0), (r, (z0 + z1) / 2), (r * 1.02, z1)], sy=0.78, arc=(-118, 118),
                                  thickness=0.012, cap=False, n=26), "waist")
        c.add(shapes.tube(f"pil_lame_rim_{i}", seam if i == 1 else p["silver"],
                          np.array(lame["grid"])[-1] * np.array([1.03, 1.03, 1]), 0.0055), "waist",
              glow=glow2 and i == 1)
    # the sash belt (player colour) and buckle
    c.add(shapes.lathe("pil_sash", p["strap"], [(0.188, 0.07), (0.196, 0.035), (0.19, 0.0)], sy=0.80, n=32,
                       thickness=0.01, cap=False), "pelvis", mask=True)
    c.add(shapes.sphere("pil_buckle", p["silver"], 0.034, at=(0, 0.162, 0.035), scale=(1.3, 0.45, 1.0)), "pelvis")
    c.add(shapes.sphere("pil_buckle_gem", p["core"], 0.016, at=(0, 0.176, 0.035), scale=(1.2, 0.5, 1.0)),
          "pelvis", glow=True)
    # flight pack on the back
    c.add(shapes.sphere("pil_pack", p["plate_hi"], 0.10, at=(0, -0.205, 0.13), scale=(1.15, 0.55, 1.45)), "chest")
    c.add(shapes.tube("pil_pack_rim", p["silver"], shapes.arc_points(1.0, 0, 360, 28, at=(0, -0.236, 0.13), sx=0.095,
                                                                      sy=0.125, rot=(math.pi / 2, 0, 0)), 0.006, closed=True), "chest")
    for s in (-1, 1):  # twin nozzles at the bottom of the pack
        c.add(shapes.lathe(f"pil_nozzle_{s}", p["dark"], [(0.024, 0.0), (0.03, -0.03), (0.036, -0.055)],
                           at=(s * 0.05, -0.22, 0.0), cap=False, n=14, thickness=0.006), "chest")
        c.add(shapes.sphere(f"pil_nozzle_glow_{s}", p["energy"], 0.024, at=(s * 0.05, -0.22, -0.03),
                            scale=(1, 1, 0.5)), "chest", glow=True)
        if st == 1:  # small red fins on the pack
            c.add(fin(f"pil_pack_fin_{s}", p["red"], (s * 0.08, -0.22, 0.24), (s * 0.08, -0.24, 0.06),
                      (s * 0.8, -0.6, 0.3), 0.08, (0, -0.05, 0.05), tip=0.45, bulge=0.004), "chest")
    if st == 3:  # the rune circle on the back (grows in flight)
        ring = [c.add(shapes.tube("pil_rune_ring", p["energy"], shapes.arc_points(1.0, 0, 360, 48), 0.04,
                                  closed=True), "chest", glow=True),
                c.add(shapes.tube("pil_rune_inner", p["energy"], shapes.arc_points(0.78, 0, 360, 40), 0.022,
                                  closed=True), "chest", glow=True)]
        for k in range(12):
            a = math.radians(30 * k)
            d = np.array([math.sin(a), math.cos(a), 0])
            q = np.array([math.cos(a), -math.sin(a), 0])
            long = 1.0 if k % 3 == 0 else 0.55
            ring.append(c.add(shapes.tube(f"pil_rune_tick_{k}", p["energy"],
                                          [d * 0.80, d * (0.80 + 0.22 * long)] if k % 3 == 0 else
                                          [d * 0.89 - q * 0.06, d * 0.89 + q * 0.06], 0.022), "chest", glow=True))
        motion.add(ring, lambda s_: scaled((0, -0.255 - 0.06 * s_["spread"], 0.15), 0.13 * (1 + 1.9 * s_["spread"]),
                                           rot=Matrix.Rotation(math.pi / 2, 4, "X")
                                           @ Matrix.Rotation(2 * math.pi / 12 * s_["spin"], 4, "Z")))

    # ---------------------------------------------------------- wings
    if st >= 2:
        for s in (-1, 1):
            w = Wing(c, p, s, st)
            for objs, fn in w.groups:
                motion.add(objs, fn)
        c.collider("chest", (0.0, -0.08, 0.0), (0.0, -0.08, 0.2), 0.2)

    # ---------------------------------------------------------- hips
    for side, s in rig.SIDES.items():
        for i in range(1 + (st >= 2)):
            z0 = 0.10 - 0.06 * i
            prof = [(0.14 + 0.01 * i, z0), (0.156 + 0.01 * i, z0 - 0.07), (0.172 + 0.01 * i, z0 - 0.15)]
            t = c.add(shapes.lathe(f"pil_tasset_{side}_{i}", p["plate"], prof, arc=mirror_arc((0, 135), s),
                                   at=(s * 0.01, -0.02, 0), sy=0.92, thickness=0.012, cap=False, n=20),
                      "tasset_" + side)
            c.add(shapes.tube(f"pil_tasset_rim_{side}_{i}", p["silver"] if i == 0 else seam,
                              np.array(t["grid"])[-1] * np.array([1.03, 1.03, 1]), 0.006), "tasset_" + side,
                  glow=glow2 and i == 1)
        # thigh, knee, greave with a swept calf fin, boot
        cu = c.add(shapes.lathe(f"pil_cuisse_{side}", p["plate"],
                                [(0.100, -0.08), (0.106, -0.18), (0.096, -0.29), (0.088, -0.33)],
                                arc=(-110, 110), thickness=0.012, cap=False, n=20), "thigh_" + side)
        c.add(shapes.tube(f"pil_cuisse_line_{side}", seam, [(s * 0.02, 0.108, -0.10), (s * 0.02, 0.10, -0.30)],
                          0.006), "thigh_" + side, glow=glow2)
        shin = "shin_" + side
        c.add(shapes.sphere(f"pil_knee_{side}", p["plate_hi"], 0.07, at=(0, 0.05, 0.0), scale=(1.0, 0.8, 1.1)), shin)
        c.add(shapes.sphere(f"pil_knee_gem_{side}", p["core"] if st >= 2 else p["silver"], 0.018,
                            at=(0, 0.105, 0.0), scale=(1, 0.5, 1)), shin, glow=st >= 2)
        gr = c.add(shapes.lathe(f"pil_greave_{side}", p["plate"],
                                [(0.084, -0.05), (0.094, -0.14), (0.080, -0.26), (0.074, -0.31), (0.088, -0.36)],
                                sy=1.08, thickness=0.012, cap=False, n=22), shin)
        c.add(shapes.tube(f"pil_greave_rim_{side}", p["silver"], np.array(gr["grid"])[0] * np.array([1.04, 1.04, 1]),
                          0.006, closed=False), shin)
        c.add(shapes.tube(f"pil_greave_line_{side}", seam, [(0, 0.10, -0.08), (0, 0.092, -0.30)], 0.006), shin,
              glow=glow2)
        h = 0.07 + 0.025 * (st - 1)
        calf = c.add(fin(f"pil_calf_fin_{side}", p["red"], (s * 0.02, -0.085, -0.10), (s * 0.02, -0.08, -0.30),
                         (s * 0.25, -1.0, 0.15), h, (0, -0.02, 0.07 + 0.02 * st), tip=0.4, bulge=0.004), shin)
        c.add(shapes.tube(f"pil_calf_edge_{side}", p["silver"], calf["lead"], 0.0055), shin)
        foot = "foot_" + side
        c.add(shapes.sphere(f"pil_boot_{side}", p["plate"], 0.08, at=(0, 0.05, -0.02), scale=(0.92, 1.8, 0.8)), foot)
        c.add(shapes.sphere(f"pil_toe_{side}", p["silver"], 0.048, at=(0, 0.15, -0.035), scale=(1.1, 1.25, 0.65)),
              foot)
        c.add(shapes.lathe(f"pil_sole_{side}", p["dark"], [(0.07, -0.06), (0.072, -0.075), (0.06, -0.08)],
                           at=(0, 0.05, 0), sy=1.85, cap=True, n=20), foot)
        c.add(shapes.tube(f"pil_heel_{side}", p["energy"] if glow2 else p["silver_dark"],
                          shapes.arc_points(0.032, 0, 360, 16, at=(0, -0.02, -0.08)), 0.007, closed=True), foot,
              glow=glow2)
        if st == 3:  # jets under the feet (flight): scaled by the thrust
            jet = [c.add(shapes.lathe(f"pil_jet_{side}", p["jet"], [(0.03, 0.0), (0.055, -0.04), (0.045, -0.12),
                                                                     (0.022, -0.26), (0.004, -0.42)], n=14),
                         foot, glow=True, when="flight"),
                   c.add(shapes.lathe(f"pil_jet_core_{side}", p["core"], [(0.018, 0.0), (0.03, -0.03),
                                                                           (0.012, -0.16), (0.002, -0.24)], n=10),
                         foot, glow=True, when="flight")]
            motion.add(jet, lambda s_: scaled((0, 0.02, -0.075), s_["thrust"], axes=(0.4, 0.4, 1.0)))

    if st == 3:  # a ring of light on the ground under the feet (flight)
        ground = [c.add(shapes.tube("pil_ground_ring", p["energy"], shapes.arc_points(1.0, 0, 360, 48), 0.022,
                                    closed=True), "pelvis", glow=True, when="flight"),
                  c.add(shapes.tube("pil_ground_ring2", p["energy"], shapes.arc_points(0.80, 0, 360, 40), 0.014,
                                    closed=True), "pelvis", glow=True, when="flight")]
        for k in range(8):
            a = math.radians(45 * k + 22.5)
            d = np.array([math.sin(a), math.cos(a), 0])
            ground.append(c.add(shapes.tube(f"pil_ground_tick_{k}", p["energy"], [d * 0.82, d * 0.97], 0.016),
                                "pelvis", glow=True, when="flight"))
        motion.add(ground, lambda s_: scaled((0, 0.0, -rig.PELVIS_Z + 0.02), 0.27 * min(1.0, s_["thrust"]) ** 0.5
                                             * (1 + 0.15 * max(0.0, s_["thrust"] - 1.0)),
                                             rot=Matrix.Rotation(0.10, 4, "X")
                                             @ Matrix.Rotation(2 * math.pi / 8 * s_["spin"], 4, "Z")))

    # ---------------------------------------------------------- arms
    for side, s in rig.SIDES.items():
        pj = "pauldron_" + side
        arc = mirror_arc((-50, 235), s)
        big = 1.0 + 0.06 * (st - 1)
        dome = c.add(shapes.shell(f"pil_pauldron_{side}", p["plate"], (0.15 * big, 0.17 * big, 0.125 * big), arc,
                                  (0, 96), thickness=0.016, at=(s * 0.035, -0.015, 0.012),
                                  warp=lambda pts, uu, vv: pts * np.array([1, 1, 1]) + np.stack(
                                      [0 * pts[..., 0], np.minimum(pts[..., 1], 0) * 0.25, 0 * pts[..., 2]], -1)),
                    pj)
        c.add(shapes.tube(f"pil_pauldron_rim_{side}", p["silver"], shapes.edge(dome, "bottom", 0.006), 0.008), pj)
        lame = c.add(shapes.shell(f"pil_paul_lame_{side}", p["plate_hi"], (0.165 * big, 0.18 * big, 0.10 * big),
                                  arc, (72, 110), thickness=0.012, at=(s * 0.045, -0.015, -0.05)), pj)
        c.add(shapes.tube(f"pil_paul_lame_rim_{side}", seam, shapes.edge(lame, "bottom", 0.005), 0.006), pj,
              glow=glow2)
        # the red shoulder fin, swept back
        h = 0.075 + 0.03 * (st - 1)
        f = c.add(fin(f"pil_paul_fin_{side}", p["red"], (s * 0.07, 0.07, 0.125 * big), (s * 0.09, -0.12, 0.10 * big),
                      (s * 0.45, -0.1, 1.0), h, (s * 0.02, -0.10 - 0.03 * st, 0.02), tip=0.35, bulge=0.004), pj)
        c.add(shapes.tube(f"pil_paul_fin_edge_{side}", p["silver"], f["lead"], 0.006), pj)
        # upper arm, elbow, vambrace with a swept elbow fin
        c.add(shapes.lathe(f"pil_rerebrace_{side}", p["plate"], [(0.072, -0.10), (0.075, -0.16), (0.069, -0.21)],
                           arc=mirror_arc((-40, 200), s), thickness=0.01, cap=False, n=18), "upperarm_" + side)
        fa = "forearm_" + side
        c.add(shapes.sphere(f"pil_couter_{side}", p["plate_hi"], 0.058, at=(0, -0.02, 0.0), scale=(1.0, 0.85, 1.0)),
              fa)
        vb = c.add(shapes.lathe(f"pil_vambrace_{side}", p["plate"],
                                [(0.058, -0.04), (0.063, -0.12), (0.071, -0.2), (0.084, -0.245)], n=20), fa)
        c.add(shapes.tube(f"pil_vamb_rim_{side}", p["silver"],
                          np.array(vb["grid"])[-1] * np.array([1.05, 1.05, 1]), 0.007, closed=True), fa)
        c.add(shapes.tube(f"pil_vamb_line_{side}", seam,
                          [(s * 0.064 * math.sin(0.5), 0.064 * math.cos(0.5), -0.06 - 0.16 * t)
                           for t in np.linspace(0, 1, 6)], 0.005), fa, glow=glow2)
        ef = c.add(fin(f"pil_elbow_fin_{side}", p["red"], (s * 0.03, -0.055, -0.04), (s * 0.03, -0.06, -0.20),
                       (s * 0.3, -1.0, 0.0), 0.05 + 0.015 * st, (0, -0.02, 0.06 + 0.015 * st), tip=0.4,
                       bulge=0.003), fa)
        c.add(shapes.tube(f"pil_elbow_fin_edge_{side}", p["silver"], ef["lead"], 0.005), fa)
        body_mod.hand(c, side, p["plate"], knuckles=p["silver"])

    # ---------------------------------------------------------- head: a closed, swept-back helmet
    h = "head"

    def swept(pts, uu, vv):  # stretch the back of the dome into a tail
        y = pts[..., 1]
        back = np.minimum(y, 0)
        out = pts.copy()
        out[..., 1] = y + back * 0.35
        out[..., 2] = pts[..., 2] + back * 0.22
        return out
    dome = c.add(shapes.shell("pil_helm", p["plate"], (0.112, 0.124, 0.132), (0, 360), (0, 112), thickness=0.012,
                              at=(0, -0.008, 0.138), cols=28, rows=14, warp=swept), h)
    c.add(shapes.tube("pil_helm_rim", p["silver"], shapes.edge(dome, "bottom", 0.004), 0.006), h)
    face = c.add(shapes.shell("pil_face", p["plate_hi"], (0.104, 0.114, 0.118), (-78, 78), (62, 148),
                              thickness=0.012, at=(0, 0.004, 0.128)), h)
    c.add(shapes.tube("pil_face_rim", p["silver"], shapes.edge(face, "bottom", 0.004), 0.006), h)
    # the visor: a glowing swept band across the eyes, and the nose keel
    visor = [(0.118 * math.sin(math.radians(a)), 0.004 + 0.122 * math.cos(math.radians(a)),
              0.152 + 0.012 * (abs(a) / 70) ** 2) for a in np.linspace(-70, 70, 18)]
    c.add(shapes.tube("pil_visor", p["core"], visor, 0.0125 + 0.002 * st,
                      taper=lambda u: 0.65 + 0.45 * math.sin(math.pi * u)), h, glow=True)
    c.add(shapes.tube("pil_keel", p["silver"], [(0, 0.128, 0.142), (0, 0.124, 0.10), (0, 0.108, 0.068)], 0.008,
                      taper=lambda u: 1.0 - 0.4 * u), h)
    for s in (-1, 1):  # cheek vents
        c.add(shapes.tube(f"pil_cheek_{s}", seam, [(s * 0.075, 0.088, 0.105), (s * 0.09, 0.06, 0.085)], 0.005),
              h, glow=glow2)
    # red fin crests at the temples, swept back
    for s in (-1, 1):
        for k in range(1 + (st >= 2)):
            hh = (0.075 + 0.025 * (st - 1)) * (1 - 0.3 * k)
            f = c.add(fin(f"pil_temple_fin_{s}_{k}", p["red"], (s * 0.108, 0.04 - 0.02 * k, 0.175 - 0.035 * k),
                          (s * 0.10, -0.08 - 0.02 * k, 0.19 - 0.035 * k), (s * 0.55, -0.35, 1.0), hh,
                          (s * 0.01, -0.10 - 0.03 * st, 0.0), tip=0.35, bulge=0.004), h)
            c.add(shapes.tube(f"pil_temple_edge_{s}_{k}", p["silver"], f["lead"], 0.005), h)
    # the crest along the top: silver ridge, then a red fin with a player-colour stripe
    crest = []
    for phi in np.linspace(40, -120, 16):
        a = math.radians(phi)
        y = -0.008 + 0.130 * math.sin(a)
        z = 0.138 + 0.138 * math.cos(a)
        back = min(y + 0.008, 0)
        crest.append((0, y + back * 0.35, z + back * 0.22))
    c.add(shapes.tube("pil_crest_ridge", p["silver"], crest, 0.009, taper=lambda u: 0.7 + 0.5 * math.sin(math.pi * u)),
          h)
    if st >= 2:
        hh = 0.05 + 0.03 * (st - 2)
        f = c.add(fin("pil_crest_fin", p["red"], (0, 0.05, 0.268), (0, -0.12, 0.22), (0, -0.25, 1.0), hh,
                      (0, -0.10 - 0.04 * st, 0.0), tip=0.4, thickness=0.012), h)
        c.add(shapes.tube("pil_crest_stripe", p["strap"], f["lead"], 0.0075), h, mask=True)

    # ---------------------------------------------------------- props
    c.rifle(body=p["gunmetal"], trim=p["silver"], dark=p["dark"], energy=p["energy"], scale=1.35)
    c.pick(handle=p["dark"], head=p["plate_hi"], trim=p["silver"])
    motion.pose(state(None, 0))
    MOTIONS[st] = motion


MOTIONS = {}  # stage -> Motion of the look being rendered
FAMILY = family(Look(key="armor-pilot", build=build))
_render = FAMILY["render"]


def render(stage, m):
    """The shared render, told which animation is drawn (for the wings)."""
    motion = MOTIONS.get(m.character.stage)
    if motion is None or not motion.groups:
        return _render(stage, m)
    orig_anim, orig_corners = ch.render_anim, ch.local_corners

    def render_anim(shooter, c, anim, parts_meta):
        motion.begin(anim)
        try:
            return orig_anim(shooter, c, anim, parts_meta)
        finally:
            motion.anim = None
    ch.render_anim, ch.local_corners = render_anim, motion.corners(orig_corners)
    try:
        return _render(stage, m)
    finally:
        ch.render_anim, ch.local_corners = orig_anim, orig_corners
        motion.pose(state(None, 0))


FAMILY["render"] = render
