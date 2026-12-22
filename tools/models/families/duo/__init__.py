"""The Duo Stars signature "A - Duo" (tmp/PLAN-redesign.md), shared by the
building families: low sloped housings in the tier paint, dark ribs and rims,
the Duo pair (an amber and a blue stripe) on the front, light strips along the
rims, panel seams, vents and hazard chevrons, and the tier marks (bronze
bolts, a sight port and blue lamps, titanium plates, a gold rim and violet
conduits, cryonite crystals).

Every building stays inside its selection box by design (CLAUDE.md): the game
draws a point at screen y = -(y + z), y north, so y + z must stay within the
box's half depth. `on_its_tiles` moves a model forward and makes it a little
shallower so even its footing stands in from the back edge; tall parts go
towards the front or the centre.
"""

import math
from contextlib import contextmanager

from families.research import group, paint

FOOT = 0.14
DUO_AMBER = (0.80, 0.52, 0.10)
DUO_BLUE = (0.16, 0.36, 0.95)


@contextmanager
def on_its_tiles(m, depth):
    """Builds the model a little forward and shallower (a box `depth` tiles
    deep): the footing's back edge then stands FOOT in from the box's back."""
    half = depth / 2
    back, front = half - FOOT - 0.02, -half + 0.05  # where the footing's edges land
    scale = (back - front) / depth
    offset = back - scale * half
    with group(m, (0, offset, 0), scale=(1, scale, 1)) as g:
        g["duo_fit"] = 1  # animated parts made inside join this group (kit Model.empty)
        yield


class Tub:
    """A sloped housing: footing w x d, walls `wall` high leaning in to a rim
    of w - 2 * lean by d - 2 * lean."""

    def __init__(self, m, w, d, wall, lean, paint_mat=None):
        p = m.p
        self.m, self.w, self.d, self.wall, self.lean = m, w, d, wall, lean
        self.rim_z = FOOT + wall
        self.rx, self.ry = w / 2 - 0.05 - lean, d / 2 - 0.05 - lean
        m.plinth(w, d)
        bw, bd = w - 0.1, d - 0.1
        m.box((bw, bd, wall), (0, 0, FOOT + wall / 2), paint_mat or p["paint"], 0.03,
              taper=(2 * self.rx) / bw)
        self.tilt_y = math.atan2(lean, wall)

    def point(self, side, u, z):
        """A point on a wall: side "s", "n", "w" or "e", u along it (-1..1), z high."""
        t = (z - FOOT) / self.wall
        hx = (self.w / 2 - 0.05) - self.lean * t
        hy = (self.d / 2 - 0.05) - self.lean * t
        return {"s": (u * hx, -hy, z), "n": (u * hx, hy, z), "w": (-hx, u * hy, z), "e": (hx, u * hy, z)}[side]

    def ribs(self, mat):
        m = self.m
        for sx in (-1, 1):
            for sy in (-1, 1):
                a = (sx * (self.w / 2 - 0.07), sy * (self.d / 2 - 0.07), FOOT + 0.02)
                b = (sx * (self.rx - 0.01), sy * (self.ry - 0.01), self.rim_z)
                m.rod(a, b, 0.05, mat)

    def rim(self, mat, inner=None):
        m = self.m
        z = self.rim_z + 0.02
        for x, y, a, b in ((0, -self.ry, 2 * self.rx, 0.07), (0, self.ry, 2 * self.rx, 0.07),
                           (-self.rx, 0, 0.07, 2 * self.ry), (self.rx, 0, 0.07, 2 * self.ry)):
            m.box((a + 0.05, b + 0.05, 0.05), (x, y, z), mat, 0.012)
        if inner is not None:
            m.box((2 * self.rx - 0.08, 2 * self.ry - 0.08, 0.03), (0, 0, self.rim_z), inner, 0.01)

    def dress(self, front=True):
        """Seams on every slope, vents on the sides, chevrons and the Duo pair at the front."""
        m, p = self.m, self.m.p
        for side in ("s", "n", "w", "e"):
            for u in (-0.34, 0.34):
                m.rod(self.point(side, u, FOOT + 0.02), self.point(side, u * 0.92, self.rim_z - 0.01), 0.012,
                      p["paint_dark"], 6)
        for sx, side in ((-1, "w"), (1, "e")):
            for k in range(4):
                x, y, z = self.point(side, -0.45 + k * 0.3, FOOT + self.wall * 0.55)
                m.box((0.025, 0.12, 0.05), (x + sx * 0.01, y, z), p["dark_steel"], 0.004)
        if front:
            for k in range(5):
                x, y, z = self.point("s", -0.8 + k * 0.4, FOOT + 0.04)
                m.box((0.12, 0.03, 0.06), (x, y - 0.012, z), p["hazard"], 0.003, rotation=(-self.tilt_y, 0.6, 0))
            duo_pair(m, self, 0.55)

    def lights(self):
        m, p = self.m, self.m.p
        for sx in (-1, 1):
            m.box((0.035, 2 * self.ry - 0.2, 0.03), (sx * (self.rx - 0.035), 0, self.rim_z + 0.055), p["light"], 0.005)


def duo_pair(m, tub, width):
    """The Duo pair: an amber and a blue stripe across the front slope."""
    amber, blue = paint("duo_amber", DUO_AMBER), paint("duo_blue", DUO_BLUE)
    for k, (f, color) in enumerate(((0.35, amber), (0.6, blue))):
        z = FOOT + tub.wall * f
        x, y, _ = tub.point("s", 0, z)
        m.box((2 * width * tub.rx - 0.15 * k, 0.03, 0.05), (0, y - 0.012, z), color, 0.006,
              rotation=(-tub.tilt_y, 0, 0))


def tier_marks(m, tub):
    """The tier marks on a tub: 2 bronze bolts, 3 a sight port and blue lamps,
    4 titanium plates, 5 a gold rim (call tub.rim with it) and violet
    conduits, 6 cryonite crystals."""
    p, t = m.p, m.tier
    if t >= 2:
        for sx in (-1, 1):
            for sy in (-1, 1):
                for k in (0.35, 0.7):
                    a = (sx * (tub.w / 2 - 0.07), sy * (tub.d / 2 - 0.07), FOOT + 0.02)
                    b = (sx * (tub.rx - 0.01), sy * (tub.ry - 0.01), tub.rim_z)
                    m.sphere(0.035, tuple(a[i] + (b[i] - a[i]) * k for i in range(3)), p["bronze"])
    if t >= 3:
        x, y, z = tub.point("s", 0.62, FOOT + tub.wall * 0.5)
        m.cyl(0.075, 0.04, (x, y - 0.01, z), p["window"], axis="y", vertices=20)
        for sx in (-1, 1):
            m.sphere(0.04, (sx * (tub.rx - 0.02), -(tub.ry - 0.02), tub.rim_z + 0.07), p["light"])
    if t >= 4:
        for sx, side in ((-1, "w"), (1, "e")):
            x, y, z = tub.point(side, 0, FOOT + tub.wall / 2)
            m.box((0.03, tub.d * 0.38, tub.wall * 0.6), (x + sx * 0.012, 0, z), p["titanium"], 0.01,
                  rotation=(0, sx * math.atan2(tub.lean, tub.wall), 0))
    if t >= 5:
        for sx in (-1, 1):
            m.conduits([[(sx * (tub.w / 2 - 0.15), -(tub.d / 2 - 0.15), FOOT + 0.06),
                         (sx * (tub.rx + 0.05), -(tub.ry + 0.05), tub.rim_z - 0.02)]], r=0.03)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * (tub.w / 2 - 0.3), -(tub.d / 2 - 0.3), FOOT + 0.05), count=3, size=0.2, seed=11 + sx)
