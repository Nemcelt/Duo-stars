"""A small cloth solver for capes, veils and banners (numpy, no Blender).

Blender's cloth would not loop: a 22-frame run cycle must end where it
starts. This position-based solver runs a grid of particles in character
space over the cycle several times, then closes the loop by spreading the
remaining drift over the cycle, so the sheet frames repeat seamlessly.

A sheet is `cols` x `rows` particles. Row 0 is pinned to anchor points that
follow the body (`anchors(f)` -> (cols, 3)). Forces: gravity, and linear drag
toward the air velocity `wind(f)` (running streams a cape back). Constraints:
stretch (rows and columns), shear, bending, and body capsules
(`capsules(f)` -> [(a, b, radius)]) the sheet slides over.
"""

import numpy as np

GRAVITY = np.array([0.0, 0.0, -9.8])


class Sheet:
    def __init__(self, rest, stiffness=1.0, bend=0.3, drag=2.5, damping=0.985, margin=0.025, iterations=8):
        """`rest`: (rows, cols, 3) rest positions (row 0 = the anchored edge)."""
        self.rest = np.array(rest, dtype=float)
        self.rows, self.cols = self.rest.shape[:2]
        self.stiffness, self.bend, self.drag = stiffness, bend, drag
        self.damping, self.margin, self.iterations = damping, margin, iterations
        r = self.rest
        self.links = []  # (index a, index b, rest length, stiffness)
        idx = np.arange(self.rows * self.cols).reshape(self.rows, self.cols)

        def link(a, b, k):
            pa, pb = r.reshape(-1, 3)[a.ravel()], r.reshape(-1, 3)[b.ravel()]
            self.links.append((a.ravel(), b.ravel(), np.linalg.norm(pa - pb, axis=1), k))
        link(idx[:, :-1], idx[:, 1:], stiffness)          # across
        link(idx[:-1, :], idx[1:, :], stiffness)          # down
        link(idx[:-1, :-1], idx[1:, 1:], 0.5 * stiffness)  # shear
        link(idx[:-1, 1:], idx[1:, :-1], 0.5 * stiffness)
        if bend:
            link(idx[:, :-2], idx[:, 2:], bend)
            link(idx[:-2, :], idx[2:, :], bend)

    def _constrain(self, x, pin, capsules):
        flat = x.reshape(-1, 3)
        for _ in range(self.iterations):
            for a, b, length, k in self.links:
                d = flat[b] - flat[a]
                dist = np.linalg.norm(d, axis=1) + 1e-9
                corr = (d * ((dist - length) / dist * 0.5 * k)[:, None])
                np.add.at(flat, a, corr)
                np.add.at(flat, b, -corr)
            for a, b, radius in capsules:
                ab = b - a
                t = np.clip(((flat - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
                c = a + t[:, None] * ab
                d = flat - c
                dist = np.linalg.norm(d, axis=1) + 1e-9
                r = radius + self.margin
                inside = dist < r
                flat[inside] = c[inside] + d[inside] / dist[inside, None] * r
            flat[:, 2] = np.maximum(flat[:, 2], 0.02)
            x[0] = pin
        return x

    def run(self, frames, dt, anchors, wind, capsules, cycles=3, substeps=6, cyclic=True, settle=40, flutter=0.0):
        """Positions (frames, rows, cols, 3) over an animation of `frames`
        frames of `dt` seconds. `anchors`, `wind`, `capsules`: functions of the
        frame (float, may be fractional for anchors). Cyclic animations run
        `cycles` times and are loop-closed; others settle on frame 0 first.
        `flutter`: air speed of ripples running down the sheet (twice per cycle)."""
        row = np.linspace(0, 1, self.rows)[:, None, None]
        x = self.rest.copy()
        x[0] = anchors(0)
        offset = x[0] - self.rest[0]
        x[1:] += offset.mean(axis=0)
        prev = x.copy()
        h = dt / substeps

        def step(f0, x, prev, hold=False):
            for s in range(substeps):
                f = f0 if hold else f0 + (s + 1) / substeps
                v = (x - prev) / h
                air = np.asarray(wind(f % frames if cyclic else min(f, frames - 1)), dtype=float)
                if flutter:
                    ph = 2 * np.pi * (2 * f / frames - 1.5 * row) * np.ones((1, self.cols, 1))
                    air = air + flutter * np.concatenate([np.sin(ph), 0.3 * np.cos(ph), 0.7 * np.cos(ph)], axis=2)
                acc = GRAVITY + self.drag * (air - v)
                new = x + (x - prev) * self.damping + acc * h * h
                prev, x = x, new
                pin = anchors(f % frames if cyclic else min(f, frames - 1))
                x = self._constrain(x, pin, capsules(int(round(f)) % frames if cyclic else min(int(f), frames - 1)))
            return x, prev

        for _ in range(settle):  # hang still on the first frame
            x, prev = step(0, x, prev, hold=True)
        out = []
        total = cycles if cyclic else 1
        for c in range(total):
            for f in range(frames):
                if c == total - 1:
                    out.append(x.copy())
                x, prev = step(f, x, prev)
        out = np.array(out)
        if cyclic:  # spread the drift between the end of the cycle and its start
            drift = x - out[0]
            for f in range(frames):
                out[f] -= drift * (f / frames)
        return out


def hanging_grid(top, length, rows, flare=1.0, back=(0.0, -1.0, 0.0), lean=0.15):
    """Rest grid hanging from the points `top` (cols, 3): rows downward over
    `length`, widening by `flare` at the bottom, leaning a little `back`."""
    top = np.asarray(top, dtype=float)
    centre = top.mean(axis=0)
    back = np.asarray(back, dtype=float)
    grid = []
    for r in range(rows):
        t = r / (rows - 1)
        width = 1 + (flare - 1) * t
        row = centre + (top - centre) * width
        row = row + np.array([0, 0, -length * t]) + back * (lean * length * t)
        grid.append(row)
    return np.array(grid)
