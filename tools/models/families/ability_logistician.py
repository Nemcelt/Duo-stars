"""Logistician ability effects (jade, gold and mint light, feathers, veils,
wind): visuals drawn on the player by scripts/duo/abilities.lua.

Effects (parts of the sheet; "<effect>-under" is drawn on the ground under
the player, "<effect>" over the player):
  gust   one-shot, 1 s: glowing mint feathers swirl up round the player in a
         spiral and scatter, a swirl of wind on the ground
  call   one-shot, 1.2 s: rings of mint light converge on the ground from
         4 tiles onto the player, a pulse of light at the feet
  veil   loop, 2.7 s: two light veils orbit slowly round the body, a few
         feathers drift down

Painted in 2D with numpy (soft light reads better than a render), in the
character's projection: screen x = x, screen y = -(z + y * ORBIT) in tiles
from the feet. The ground is seen straight from above (rings are circles);
orbits at body height are squashed ellipses so that they read as round the
body. Whatever is behind the body (y > 0) goes in the ground part, which the
character covers; the over part stays translucent.

  python tools/models/make.py fam.ability-logistician    the sheets (Blender only draws the icon)
  python tools/models/families/ability_logistician.py [effect ...]
      previews over the logistician armour in build/families/ability-logistician/
"""

import math
import os
import struct
import zlib

import numpy as np

KEY = "ability-logistician"
SS = 3  # supersampling
ORBIT = 0.5  # squash of the orbits at body height

JADE = (0.16, 0.56, 0.44)
DEEP_JADE = (0.06, 0.32, 0.27)
PALE = (0.86, 1.0, 0.93)
GOLD = (0.96, 0.78, 0.36)
MINT = (0.45, 1.0, 0.76)  # light
MINT_SOFT = (0.30, 0.85, 0.66)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def sm(e0, e1, x):
    """smooth() for scalars."""
    return float(smooth(e0, e1, np.float64(x)))


def project(x, y, z):
    return x, -(z + y * ORBIT)


# ---------------------------------------------------------------- canvas

class Canvas:
    """One frame of a part: premultiplied colour (normal alpha) and glow
    (additive light), over a box of screen tiles, `ppt` pixels per tile."""

    def __init__(self, box, ppt):
        self.x0, self.y0, x1, y1 = box
        self.k = ppt * SS  # canvas pixels per tile
        self.w, self.h = int(round((x1 - self.x0) * self.k)), int(round((y1 - self.y0) * self.k))
        self.color = np.zeros((self.h, self.w, 4), np.float32)
        self.glow = np.zeros((self.h, self.w, 3), np.float32)

    def grid(self, bx0, by0, bx1, by1):
        """Pixel window over the tile box: (slice y, slice x, X tiles, Y tiles), or None."""
        i0 = max(int(math.floor((bx0 - self.x0) * self.k)), 0)
        i1 = min(int(math.ceil((bx1 - self.x0) * self.k)), self.w)
        j0 = max(int(math.floor((by0 - self.y0) * self.k)), 0)
        j1 = min(int(math.ceil((by1 - self.y0) * self.k)), self.h)
        if i1 <= i0 or j1 <= j0:
            return None
        xs = self.x0 + (np.arange(i0, i1, dtype=np.float32) + 0.5) / self.k
        ys = self.y0 + (np.arange(j0, j1, dtype=np.float32) + 0.5) / self.k
        X, Y = np.meshgrid(xs, ys)
        return slice(j0, j1), slice(i0, i1), X, Y

    def paint(self, win, cover, color=None, alpha=0.0, glow=None, light=0.0):
        """Composites a coverage map: colour over (alpha), glow added (light)."""
        sy, sx = win[0], win[1]
        if color is not None and alpha > 0:
            a = (cover * alpha)[..., None]
            region = self.color[sy, sx]
            region[...] = np.concatenate([np.array(color, np.float32) * a, a], -1) + region * (1 - a)
        if glow is not None and light > 0:
            self.glow[sy, sx] += cover[..., None] * np.array(glow, np.float32) * light

    def dot(self, x, y, r, color=None, alpha=0.0, glow=None, light=0.0):
        """A soft round light (gaussian of radius r)."""
        win = self.grid(x - 3 * r, y - 3 * r, x + 3 * r, y + 3 * r)
        if win:
            d2 = ((win[2] - x) ** 2 + (win[3] - y) ** 2) / (r * r)
            self.paint(win, np.exp(-d2), color, alpha, glow, light)

    def ring(self, x, y, r, width, color=None, alpha=0.0, glow=None, light=0.0, soft=False, angular=None,
             squash=1.0):
        """A ring of radius r round (x, y); `angular`(theta) modulates it,
        `soft`: a gaussian profile (light) instead of a solid line."""
        m = r + 3 * width + 0.02
        win = self.grid(x - m, y - m * squash, x + m, y + m * squash)
        if not win:
            return
        dx, dy = win[2] - x, (win[3] - y) / squash
        d = np.abs(np.hypot(dx, dy) - r)
        if soft:
            cover = np.exp(-(d / width) ** 2)
        else:
            cover = smooth(width / 2 + 0.6 / self.k * SS, width / 2 - 0.6 / self.k * SS, d)
        if angular is not None:
            cover = cover * angular(np.arctan2(-dy, dx))
        self.paint(win, cover, color, alpha, glow, light)

    def stroke(self, pts, widths, fades, color=None, alpha=0.0, glow=None, light=0.0, soft=False):
        """A polyline (screen tiles) of varying width and opacity (per point)."""
        pts = np.asarray(pts, np.float32)
        if len(pts) < 2:
            return
        widths = np.broadcast_to(np.asarray(widths, np.float32), (len(pts),))
        fades = np.broadcast_to(np.asarray(fades, np.float32), (len(pts),))
        m = float(widths.max()) * (2 if soft else 1) + 0.02
        win = self.grid(pts[:, 0].min() - m, pts[:, 1].min() - m, pts[:, 0].max() + m, pts[:, 1].max() + m)
        if not win:
            return
        X, Y = win[2], win[3]
        cover = np.zeros(X.shape, np.float32)
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            wm = max(widths[i], widths[i + 1]) * (2 if soft else 1) + 0.01
            if (X.shape[0] == 0) or fades[i] + fades[i + 1] <= 0:
                continue
            # only the pixels near the segment
            lo_x, hi_x = min(ax, bx) - wm, max(ax, bx) + wm
            lo_y, hi_y = min(ay, by) - wm, max(ay, by) + wm
            cols = (X[0] >= lo_x) & (X[0] <= hi_x)
            rows = (Y[:, 0] >= lo_y) & (Y[:, 0] <= hi_y)
            if not cols.any() or not rows.any():
                continue
            ci, ri = np.nonzero(cols)[0], np.nonzero(rows)[0]
            sub = (slice(ri[0], ri[-1] + 1), slice(ci[0], ci[-1] + 1))
            px, py = X[sub] - ax, Y[sub] - ay
            vx, vy = bx - ax, by - ay
            ll = vx * vx + vy * vy
            t = np.clip((px * vx + py * vy) / ll, 0, 1) if ll > 0 else np.zeros_like(px)
            d = np.hypot(px - t * vx, py - t * vy)
            w = widths[i] + (widths[i + 1] - widths[i]) * t
            f = fades[i] + (fades[i + 1] - fades[i]) * t
            if soft:
                c = np.exp(-(d / np.maximum(w, 1e-4)) ** 2) * f
            else:
                aa = 0.6 / self.k * SS
                c = np.clip((w / 2 - d) / (2 * aa) + 0.5, 0, 1) * f
            cover[sub] = np.maximum(cover[sub], c)
        self.paint(win, cover, color, alpha, glow, light)

    def quads(self, bottom, top, fades, color=None, alpha=0.0, glow=None, light=0.0):
        """A band between two polylines (a ribbon): quad i spans points i, i+1."""
        bottom, top = np.asarray(bottom, np.float32), np.asarray(top, np.float32)
        allp = np.concatenate([bottom, top])
        win = self.grid(allp[:, 0].min() - 0.02, allp[:, 1].min() - 0.02,
                        allp[:, 0].max() + 0.02, allp[:, 1].max() + 0.02)
        if not win:
            return
        X, Y = win[2], win[3]
        cover = np.zeros(X.shape, np.float32)
        for i in range(len(bottom) - 1):
            poly = [bottom[i], bottom[i + 1], top[i + 1], top[i]]
            f = 0.5 * (fades[i] + fades[i + 1])
            if f <= 0:
                continue
            xs = [p[0] for p in poly]
            ys = [p[1] for p in poly]
            cols = (X[0] >= min(xs) - 0.01) & (X[0] <= max(xs) + 0.01)
            rows = (Y[:, 0] >= min(ys) - 0.01) & (Y[:, 0] <= max(ys) + 0.01)
            if not cols.any() or not rows.any():
                continue
            ci, ri = np.nonzero(cols)[0], np.nonzero(rows)[0]
            sub = (slice(ri[0], ri[-1] + 1), slice(ci[0], ci[-1] + 1))
            px, py = X[sub], Y[sub]
            # inside a quad: the same side of its four edges (either winding)
            sides = []
            for a, b in zip(poly, poly[1:] + poly[:1]):
                sides.append((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0]))
            inside = np.all([s >= 0 for s in sides], 0) | np.all([s <= 0 for s in sides], 0)
            cover[sub] = np.maximum(cover[sub], inside * f)
        self.paint(win, cover, color, alpha, glow, light)

    def feather(self, x, y, angle, length, width, alpha=0.8, light=0.6, twist=1.0, curve=0.12, side=1):
        """A small feather: quill at (x, y), pointing at `angle` (screen,
        radians), `twist` (0..1) narrows it when seen edge-on."""
        m = length + width
        win = self.grid(x - m, y - m, x + m, y + m)
        if not win:
            return
        ca, sa = math.cos(angle), math.sin(angle)
        px, py = win[2] - x, win[3] - y
        u = (px * ca + py * sa) / length
        v = (-px * sa + py * ca) / width
        v = v - side * curve * (length / width) * u * u  # the shaft bends
        w = max(twist, 0.15)
        vane_u = np.clip((u - 0.16) / 0.84, 0, 1)
        half = np.where(v * side > 0, 1.0, 0.72) * w * np.maximum(np.sin(np.pi * vane_u), 0) ** 0.65 * (1 - 0.25 * vane_u)
        inside = (u > 0.16) & (u < 1.0)
        edge = 0.5 / (self.k * width) * SS * 0.5
        vane = smooth(half + edge, half - edge, np.abs(v)) * inside
        # barbs: faint diagonal stripes and a notch
        barbs = 0.78 + 0.22 * np.cos(2 * np.pi * (u * 7 + np.abs(v) * 1.6))
        notch = 1 - 0.8 * smooth(0.06, 0.0, np.abs(u - 0.55 + 0.25 * np.abs(v))) * (v * side > 0.2)
        vane = vane * barbs * notch
        shaft = smooth(0.12, 0.04, np.abs(v) * width / length * 6) * (u > 0) * (u < 0.96)
        shaft = np.maximum(shaft, 0) * (1 - vane_u * 0.6)
        body = np.maximum(vane, shaft * 0.9)
        # colour: pale mint, deeper at the rim, a gold shaft
        tone = np.clip(np.abs(v) / np.maximum(half, 1e-3), 0, 1)[..., None]
        rgb = np.array(PALE, np.float32) * (1 - 0.45 * tone) + np.array(JADE, np.float32) * 0.45 * tone
        rgb = rgb * (1 - shaft[..., None]) + np.array(GOLD, np.float32) * shaft[..., None]
        a = (body * alpha)[..., None]
        region = self.color[win[0], win[1]]
        region[...] = np.concatenate([rgb * a, a], -1) + region * (1 - a)
        glow = vane * (0.55 + 0.45 * (1 - tone[..., 0])) + shaft * 0.6
        self.glow[win[0], win[1]] += glow[..., None] * np.array(MINT, np.float32) * light

    def images(self):
        """Downsampled (colour RGBA straight alpha, glow RGB on black) as uint8 arrays."""
        def down(a):
            h, w = a.shape[0] // SS * SS, a.shape[1] // SS * SS
            a = a[:h, :w]
            return a.reshape(h // SS, SS, w // SS, SS, -1).mean((1, 3))
        c = down(self.color)
        g = down(self.glow)
        alpha = np.clip(c[..., 3:4], 0, 1)
        rgb = np.where(alpha > 1e-4, c[..., :3] / np.maximum(alpha, 1e-4), 0)
        color = np.concatenate([np.clip(rgb, 0, 1), alpha], -1)
        g = np.clip(g, 0, 1)
        return (color * 255 + 0.5).astype(np.uint8), (g * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- effects
# Each part: (box in screen tiles, pixels per tile, painter(canvas, t, under)),
# t from 0 to 1 over the effect (a loop: t = k / frames, it wraps).

def gust_feathers(t):
    """The feathers of the gust at time t: (x, y, z, screen angle, alpha, twist, side, trail points)."""
    out = []
    count = 14
    for i in range(count):
        rnd = (i * 0.618034) % 1.0
        start = 0.2 * ((i * 0.381966) % 1.0)
        s = (t - start) / 0.8
        if s <= 0 or s >= 1:
            continue
        a0 = 2 * math.pi * i / count + 0.4 * rnd
        top = 1.0 + 1.0 * rnd

        def at(s):
            q = min(s / 0.75, 1)
            rise = q * q * (3 - 2 * q) * 0.6 + 0.4 * q  # climbs the whole time, eases at the top
            spread = max(s - 0.45, 0) / 0.55  # scatters
            angle = a0 + 2 * math.pi * (1.2 * rise + 0.3 * spread)
            r = 0.36 + 0.3 * rise + 1.3 * spread ** 1.4
            z = 0.06 + top * rise + 0.2 * spread - 0.45 * spread ** 2
            return r * math.cos(angle), r * math.sin(angle), z

        x, y, z = at(s)
        x2, y2, z2 = at(min(s + 0.03, 1))
        sx, sy = project(x, y, z)
        tx, ty = project(x2, y2, z2)
        angle = math.atan2(ty - sy, tx - sx) + math.pi  # the quill leads, the tip trails
        alpha = sm(0.0, 0.08, s) * (1 - sm(0.6, 1.0, s))
        twist = 0.35 + 0.65 * abs(math.cos(6 * s + 7 * rnd))
        trail = [project(*at(max(s - 0.02 * j, 0))) for j in range(9)]
        out.append((x, y, z, sx, sy, angle, alpha, twist, 1 if i % 2 else -1, trail))
    return out


def paint_gust(c, t, under):
    if under:
        # a swirl of wind on the ground, opening and fading
        s = t / 0.6
        if s < 1:
            fade = sm(0.0, 0.12, s) * (1 - sm(0.35, 1.0, s))
            for arm in range(3):
                pts, w, f = [], [], []
                base = 2 * math.pi * arm / 3 + 2.2 * s
                for j in range(28):
                    u = j / 27
                    a = base + 2.4 * u
                    r = (0.3 + 1.1 * s) * (0.45 + 0.55 * u)
                    pts.append((r * math.cos(a), -r * math.sin(a)))
                    w.append(0.035 + 0.05 * math.sin(math.pi * u))
                    f.append(math.sin(math.pi * u) ** 1.2)
                c.stroke(pts, w, np.array(f) * fade, color=JADE, alpha=0.35, glow=MINT_SOFT, light=0.55)
            c.dot(0, 0, 0.45 + 0.4 * s, glow=MINT_SOFT, light=0.35 * fade)
            c.ring(0, 0, 0.35 + 1.2 * s, 0.025, color=GOLD, alpha=0.35 * fade, glow=GOLD, light=0.2 * fade)
    for x, y, z, sx, sy, angle, alpha, twist, side, trail in gust_feathers(t):
        if (y > 0) != under:
            continue
        tw = [0.05 * (1 - j / 8) + 0.008 for j in range(len(trail))]
        tf = [alpha * (1 - j / 8) ** 1.5 for j in range(len(trail))]
        c.stroke(trail, tw, tf, glow=MINT, light=0.35, soft=True)
        c.feather(sx, sy, angle, 0.34, 0.1, alpha=0.85 * alpha, light=0.7 * alpha, twist=twist, side=side)


def paint_call(c, t, under):
    travel = 0.72  # a ring's time from 4 tiles to the feet
    starts = (0.0, 0.11, 0.22)
    if under:
        for n, start in enumerate(starts):
            s = (t - start) / travel
            if s <= 0 or s >= 1:
                continue
            r = 4.0 * (1 - 0.35 * s - 0.65 * s * s) + 0.15 * s
            fade = sm(0.0, 0.18, s) * (1 - sm(0.9, 1.0, s))
            spin = 0.6 * s + n
            bright = 0.55 + 0.45 * s

            def chevrons(theta, spin=spin):
                return 0.55 + 0.45 * np.cos(12 * (theta - spin)) ** 8

            c.ring(0, 0, r, 0.05, color=DEEP_JADE, alpha=0.45 * fade, angular=chevrons)
            c.ring(0, 0, r, 0.028, color=GOLD, alpha=0.6 * fade, glow=GOLD, light=0.25 * fade, angular=chevrons)
            c.ring(0, 0, r, 0.09, glow=MINT, light=0.8 * fade * bright, soft=True, angular=chevrons)
            # streaks pulled inward behind the ring
            for j in range(16):
                a = 2 * math.pi * (j + 0.5) / 16 + spin + 0.3 * n
                length = 0.35 + 0.6 * s
                pts = [((r + d) * math.cos(a), -(r + d) * math.sin(a)) for d in (0.0, length * 0.5, length)]
                c.stroke(pts, [0.035, 0.025, 0.01], [fade * bright, 0.5 * fade * bright, 0], glow=MINT, light=0.5,
                         soft=True)
        # the light gathers at the feet as the rings arrive, then fades
        gather = sum(sm(start + travel * 0.75, start + travel, t) for start in starts) / 3
        out = 1 - sm(0.9, 1.0, t)
        c.dot(0, 0, 0.35 + 0.3 * gather, glow=MINT, light=0.8 * gather * out)
        c.ring(0, 0, 0.5 + 0.15 * gather, 0.03, color=GOLD, alpha=0.55 * gather * out, glow=GOLD,
               light=0.35 * gather * out)
        c.ring(0, 0, 0.5 + 0.15 * gather, 0.12, glow=MINT, light=0.4 * gather * out, soft=True)
        return
    # over the player: a soft column of light rising as the call lands
    for start in starts:
        s = (t - start - travel * 0.8) / 0.32
        if 0 < s < 1:
            k = math.sin(math.pi * s)
            for j in range(10):
                z = 0.2 + 1.6 * j / 9
                c.dot(0, -z - 0.6 * s, 0.22 + 0.06 * j / 9, glow=MINT_SOFT, light=0.09 * k * (1 - j / 12))
            for j in range(5):
                a = 2 * math.pi * j / 5 + 1.3 * start
                x, y, z = 0.42 * math.cos(a), 0.42 * math.sin(a), 0.3 + 1.8 * s + 0.2 * j / 5
                if y < 0.1:
                    sx, sy = project(x * (1 - 0.4 * s), y, z)
                    c.dot(sx, sy, 0.035, glow=MINT, light=1.1 * k)


VEIL_FRAMES = 32


def veil_ribbons(t):
    """Points of the two veils at loop time t: list of (bottom, top, fades, depth per point)."""
    out = []
    for n in range(2):
        head = 2 * math.pi * (t + n / 2)
        z0 = 1.05 if n == 0 else 0.7
        pts = []
        for j in range(40):
            u = j / 39  # 0 tail, 1 head
            theta = head - 2.6 * (1 - u)
            r = 0.62 + 0.05 * math.sin(2 * theta + n)
            z = z0 + 0.16 * math.sin(theta + 1.3 * n) + 0.04 * math.sin(3 * theta - 2 * math.pi * 2 * t)
            ripple = 1 + 0.25 * math.sin(2 * math.pi * (3 * u - 2 * t) + n)
            half = (0.07 + 0.09 * math.sin(math.pi * u ** 0.7)) * (0.6 + 0.4 * u) * ripple
            x, y = r * math.cos(theta), r * math.sin(theta)
            fade = sm(0.0, 0.55, u) * (1 - sm(0.93, 1.0, u) * 0.6)
            pts.append((x, y, z, half, fade))
        out.append(pts)
    return out


def paint_veil(c, t, under):
    if under:
        c.dot(0, 0, 0.55, glow=MINT_SOFT, light=0.12)
    for pts in veil_ribbons(t):
        # split where the ribbon passes behind / in front of the body
        runs, run = [], []
        for p in pts:
            if (p[1] > 0) == under:
                run.append(p)
            elif run:
                runs.append(run)
                run = []
        if run:
            runs.append(run)
        for run in runs:
            if len(run) < 2:
                continue
            bottom = [project(x, y, z - h) for x, y, z, h, f in run]
            top = [project(x, y, z + h) for x, y, z, h, f in run]
            mid = [project(x, y, z) for x, y, z, h, f in run]
            fades = [f for *_, f in run]
            back = 0.75 if under else 1.0
            c.quads(bottom, top, fades, color=JADE, alpha=0.2 * back, glow=MINT_SOFT, light=0.2 * back)
            c.stroke(mid, 0.12, np.array(fades) * 0.6, glow=MINT_SOFT, light=0.3 * back, soft=True)
            c.stroke(top, 0.018, fades, color=PALE, alpha=0.55 * back, glow=MINT, light=0.85 * back)
            c.stroke(bottom, 0.015, fades, color=GOLD, alpha=0.6 * back, glow=GOLD, light=0.3 * back)
            if run is pts or run[-1] is pts[-1]:  # the leading edge: a bright mote
                x, y, z, h, f = run[-1]
                hx, hy = project(x, y, z + h)
                c.dot(hx, hy, 0.05, color=PALE, alpha=0.6, glow=MINT, light=1.2 * back)
    # feathers drifting down, swaying (each fades in and out: the loop is seamless)
    for i in range(4):
        q = (t + i / 4 + 0.13 * (i % 2)) % 1.0
        a = 2 * math.pi * (i / 4 + 0.35 * q) + 0.7
        r = 0.85 + 0.12 * math.sin(2 * math.pi * q + i)
        x, y = r * math.cos(a), r * math.sin(a)
        if (y > 0) != under:
            continue
        z = 2.0 - 1.7 * q
        sway = math.sin(2 * math.pi * (2 * q) + i)
        sx, sy = project(x + 0.12 * sway, y, z)
        alpha = sm(0.0, 0.2, q) * (1 - sm(0.75, 1.0, q))
        angle = math.pi / 2 + 0.9 * sway + (math.pi if i % 2 else 0)
        c.feather(sx, sy, angle - math.pi / 2 - 1.2, 0.3, 0.09, alpha=0.8 * alpha, light=0.55 * alpha,
                  twist=0.45 + 0.55 * abs(math.cos(2 * math.pi * 2 * q + i)), side=1 if i % 2 else -1)


EFFECTS = {
    # name: frames, animation speed (frames per tick), loop, parts {part: (box, ppt, scale)}
    "gust": (24, 0.4, False, paint_gust, {"gust-under": ((-2.0, -3.5, 2.0, 1.5), 64, 0.5),
                                          "gust": ((-2.0, -3.5, 2.0, 0.75), 64, 0.5)}),
    "call": (28, 0.4, False, paint_call, {"call-under": ((-4.5, -4.5, 4.5, 4.5), 32, 1),
                                          "call": ((-1.0, -3.25, 1.0, 0.25), 64, 0.5)}),
    "veil": (VEIL_FRAMES, 0.2, True, paint_veil, {"veil-under": ((-1.5, -2.75, 1.5, 1.0), 64, 0.5),
                                                  "veil": ((-1.5, -2.75, 1.5, 0.75), 64, 0.5)}),
}


def frames_of(effect):
    """{part: (list of (colour, glow) uint8 arrays, crop box px, origin px, ppt, scale, passes)} for every frame."""
    count, speed, loop, painter, parts = EFFECTS[effect]
    out = {}
    for part, (box, ppt, scale) in parts.items():
        under = part.endswith("-under")
        images = []
        for k in range(count):
            t = k / count if loop else k / (count - 1)
            c = Canvas(box, ppt)
            painter(c, t, under)
            images.append(c.images())
        # one frame size for the part: the union of what is drawn, a multiple of 4 px
        mask = np.zeros(images[0][0].shape[:2], bool)
        for color, glow in images:
            mask |= (color[..., 3] > 2) | (glow.max(-1) > 2)
        ys, xs = np.nonzero(mask)
        if len(xs) == 0:
            continue
        x0, x1, y0, y1 = xs.min() - 2, xs.max() + 3, ys.min() - 2, ys.max() + 3
        w, h = (x1 - x0 + 3) // 4 * 4, (y1 - y0 + 3) // 4 * 4
        x0, y0 = max(x0, 0), max(y0, 0)
        origin = (-box[0] * ppt, -box[1] * ppt)  # the feet, in px of the canvas
        passes = [n for n, i in (("color", 0), ("glow", 1)) if any((im[i] > 2).any() for im in images)]
        out[part] = (images, (x0, y0, w, h), origin, ppt, scale, passes)
    return out


def crop(img, rect):
    x0, y0, w, h = rect
    out = np.zeros((h, w, img.shape[2]), np.uint8)
    piece = img[y0:y0 + h, x0:x0 + w]
    out[:piece.shape[0], :piece.shape[1]] = piece
    return out


def write_png(path, a):
    """A minimal PNG writer (Blender's Python has no Pillow)."""
    h, w, n = a.shape
    raw = b"".join(b"\x00" + a[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    kind = {3: 2, 4: 6}[n]
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, kind, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def part_entry(effect, part, data, files):
    count, speed, loop, _, _ = EFFECTS[effect]
    images, (x0, y0, w, h), (ox, oy), ppt, scale, passes = data
    shift = [((x0 + w / 2) - ox) / ppt, ((y0 + h / 2) - oy) / ppt]
    entry = {"files": files, "frame": [int(w), int(h)], "shift": shift, "line_length": min(8, count),
             "passes": passes, "animation_speed": speed, "scale": scale}
    if loop:
        entry["loop"] = True
    return entry


# ---------------------------------------------------------------- family (Blender)

def build(m):
    """The icon (unused): a mint feather ring."""
    from families import kit
    light = kit.emitter("abl_mint", MINT, 2.0)
    gold = kit.emitter("abl_gold", GOLD, 1.0)
    m.torus(0.6, 0.035, (0, 0, 0.4), light)
    m.torus(0.45, 0.02, (0, 0, 0.25), gold)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.sphere(0.07, (0.6 * math.cos(a), 0.6 * math.sin(a), 0.4), light, scale=(1, 0.4, 0.4))


def render(stage, m):
    parts = {}
    for effect in EFFECTS:
        for part, data in frames_of(effect).items():
            files = []
            for k, (color, glow) in enumerate(data[0]):
                prefix = f"{part}-{k}"
                for render_pass, img in (("color", color), ("glow", glow)):
                    if render_pass in data[5]:
                        write_png(os.path.join(stage.out, f"{prefix}-{render_pass}.png"), crop(img, data[1]))
                files.append(prefix)
            parts[part] = part_entry(effect, part, data, files)
    return {"parts": parts}


FAMILY = {"key": KEY, "build": build, "render": render, "tiers": [1], "icon_view": (0, 50)}


# ---------------------------------------------------------------- previews (plain Python)

def preview(effects):
    from PIL import Image, ImageFilter
    import lupa

    here = os.path.dirname(os.path.abspath(__file__))
    models = os.path.dirname(here)
    repo = os.path.dirname(os.path.dirname(models))
    out_dir = os.path.join(models, "build", "families", KEY)
    os.makedirs(out_dir, exist_ok=True)
    look = os.path.join(repo, "graphics", "entity", "families", "armor-logistician")
    lua = lupa.LuaRuntime()
    with open(os.path.join(repo, "prototypes", "looks", "sheets", "armor_logistician.lua"), encoding="utf-8") as f:
        sheets = lua.execute(f.read())

    def glow_frame(rgb):
        """art.glow_frame, then the game's additive blend (rgb times its alpha)."""
        img = Image.fromarray(rgb)
        blurred = np.asarray(img.filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
        g = np.clip(rgb.astype(np.float32) + 0.6 * blurred, 0, 255) / 255
        return g * g.max(-1, keepdims=True)

    PPT = 64  # the preview canvas; shrunk to 32 px per tile for game zoom

    class Scene:
        def __init__(self, w, h, ground):
            self.base = np.zeros((h * PPT, w * PPT, 3), np.float32)
            self.base[...] = np.array(ground, np.float32) / 255
            self.light = np.zeros_like(self.base)
            self.origin = (w * PPT // 2, int((h / 2 + (0.6 if h < 8 else 0)) * PPT))

        def put(self, rgba, shift, scale, mode):
            img = Image.fromarray(rgba)
            if scale == 1:
                img = img.resize((img.size[0] * 2, img.size[1] * 2), Image.BILINEAR)
            a = np.asarray(img).astype(np.float32) / 255
            h, w = a.shape[:2]
            x = int(round(self.origin[0] + shift[0] * PPT - w / 2))
            y = int(round(self.origin[1] + shift[1] * PPT - h / 2))
            H, W = self.base.shape[:2]
            x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
            if x1 <= x0 or y1 <= y0:
                return
            a = a[y0 - y:y1 - y, x0 - x:x1 - x]
            region = self.base[y0:y1, x0:x1]
            if mode == "glow":
                self.light[y0:y1, x0:x1] += a[..., :3]
                region[...] = np.clip(region + a[..., :3], 0, 1)
            elif mode == "shadow":
                region[...] = region * (1 - 0.55 * a[..., 3:4])
            elif mode == "mask":
                region[...] = region * (1 - a[..., 3:4]) + a[..., :3] * np.array((0.869, 0.5, 0.13)) * a[..., 3:4]
            else:
                region[...] = region * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]

        def image(self, night):
            if night:
                return np.clip(self.base * 0.12 + self.light, 0, 1)
            return self.base

    cache = {}

    def character(scene, stage, d, f):
        parts = sheets[stage]["parts"]
        for name, mode in (("idle-shade", "shadow"), ("idle", "color"), ("idle-mask", "mask"),
                           ("idle-light", "glow")):
            p = parts[name]
            passes = list(p["passes"].values())
            suffix = "" if passes[0] == "color" else "-" + passes[0]
            file = os.path.join(look, f"armor-logistician-{stage}-{name}{suffix}.png")
            if file not in cache:
                cache[file] = np.asarray(Image.open(file).convert("RGBA"))
            w, h, line = p["width"], p["height"], p["line_length"]
            i = d * 22 + f
            cell = cache[file][(i // line) * h:(i // line + 1) * h, (i % line) * w:(i % line + 1) * w]
            if mode == "glow":  # already a glow sheet: the game adds rgb times alpha
                g = cell[..., :3].astype(np.float32) * cell[..., 3:4] / 255
                cell = np.concatenate([g, np.full(g.shape[:2] + (1,), 255.0)], -1).astype(np.uint8)
            scene.put(cell, list(p["shift"].values()), p["scale"], mode)

    for effect in effects:
        count, speed, loop, _, _ = EFFECTS[effect]
        data = frames_of(effect)
        size = (9, 9) if effect == "call" else (4, 5)
        cells = [((72, 64, 52), 4, False), ((150, 136, 104), 1, False), ((72, 64, 52), 4, True)]
        total = count * (2 if loop else 1) + (0 if loop else 12)
        gif = []
        stills = []
        for n in range(total):
            k = n % count if loop else min(n, count)
            row = []
            for ground, d, night in cells:
                scene = Scene(*size, ground)
                layer = {}
                for part, (images, rect, origin, ppt, scale, _) in data.items():
                    if k >= count:
                        continue
                    color, glow = images[k]
                    color, glow = crop(color, rect), crop(glow, rect)
                    entry = part_entry(effect, part, data[part], [])
                    g = glow_frame(np.ascontiguousarray(glow))
                    g = np.concatenate([g * 255, np.full(g.shape[:2] + (1,), 255.0)], -1).astype(np.uint8)
                    layer[part] = (color, g, entry["shift"], scale)

                def draw_layer(name):
                    if name in layer:
                        color, g, shift, scale = layer[name]
                        scene.put(color, shift, scale, "color")
                        scene.put(g, shift, scale, "glow")

                draw_layer(effect + "-under")
                character(scene, 3, d, int(n * speed / 0.15) % 22)
                draw_layer(effect)
                img = Image.fromarray((scene.image(night) * 255).astype(np.uint8))
                row.append(img.resize((img.size[0] // 2, img.size[1] // 2), Image.LANCZOS))
            strip = Image.new("RGB", (sum(r.size[0] for r in row), row[0].size[1]))
            x = 0
            for r in row:
                strip.paste(r, (x, 0))
                x += r.size[0]
            gif.append(strip)
            if n < count:
                stills.append(row)
        ms = int(round(1000 / 60 / speed / 10)) * 10
        path = os.path.join(out_dir, f"{effect}.gif")
        gif[0].save(path, save_all=True, append_images=gif[1:], duration=ms, loop=0)
        # still sheet: every frame, day on dark ground and night, at game zoom
        cw, ch = stills[0][0].size
        cols = 8
        rows = (count + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cw, rows * ch * 2))
        for k, row in enumerate(stills):
            sheet.paste(row[0], ((k % cols) * cw, (k // cols) * ch * 2))
            sheet.paste(row[2], ((k % cols) * cw, (k // cols) * ch * 2 + ch))
        sheet.save(os.path.join(out_dir, f"{effect}-frames.png"))
        print(path)


if __name__ == "__main__":
    import sys
    preview(sys.argv[1:] or list(EFFECTS))
