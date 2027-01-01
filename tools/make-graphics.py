"""
Builds the mod's own graphics into graphics/ from scratch or from vanilla art.

Two techniques, picked per asset (the 3D models, turrets among them, are
rendered by tools/models/make.py):
  - gradient map: the luminance of a vanilla sprite is mapped through a
    colour ramp, so a gold ore gets real gold shades instead of a muddy
    multiplicative tint, while keeping Wube's shapes and shading;
  - procedural: drawn from nothing (satellites, ingots, wafer, survey data,
    repair tower, role badges, duo research icon).

Needs Factorio installed (vanilla sprites are read from its data folder) and
Pillow + numpy:  python -m pip install pillow numpy
Usage:  python tools/make-graphics.py [--factorio <data folder>] [--preview out.png] [--only missions|tiers|satellites|icons|ores|roles|nests]
The output is deterministic; re-run after changing a palette.
"""

import argparse
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

try:
    import imagequant
except ImportError:
    imagequant = None

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "graphics")
DEFAULT_DATA = r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\data"
DATA = DEFAULT_DATA
PREVIEW = []  # (label, image) shown in the preview sheet


# --------------------------------------------------------------------- basics

def vanilla(path):
    return Image.open(os.path.join(DATA, path)).convert("RGBA")


def save(img, rel, preview=None):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)
    if preview:
        PREVIEW.append((preview, img))


def to_arr(img):
    return np.asarray(img).astype(np.float32) / 255.0


def to_img(arr):
    return Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def mipmaps(img, size):
    """Factorio icon strip: size + size/2 + size/4 + size/8 side by side."""
    strip = Image.new("RGBA", (size + size // 2 + size // 4 + size // 8, size), (0, 0, 0, 0))
    x, s = 0, size
    for _ in range(4):
        strip.alpha_composite(img.resize((s, s), Image.LANCZOS), (x, 0))
        x, s = x + s, s // 2
    return strip


def first_mip(strip):
    h = strip.size[1]
    return strip.crop((0, 0, h, h))


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(t, stops):
    """Colour ramp: stops = [(position, (r, g, b) 0-255), ...]."""
    pos = np.array([p for p, _ in stops], dtype=np.float32)
    cols = np.array([c for _, c in stops], dtype=np.float32) / 255.0
    return np.stack([np.interp(t, pos, cols[:, i]) for i in range(3)], axis=-1)


def luminance(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def gradient_map(img, stops, gamma=1.0, lo=2, hi=98, ref=None):
    """Maps luminance through `stops`, normalised on the sprite's own range.
    `ref` (an image) gives the range when mapping several related files."""
    a = to_arr(img)
    r = to_arr(ref) if ref is not None else a
    lum_r = luminance(r[..., :3])
    mask = r[..., 3] > 0.3
    l0, l1 = np.percentile(lum_r[mask], [lo, hi]) if mask.any() else (0, 1)
    t = np.clip((luminance(a[..., :3]) - l0) / max(l1 - l0, 1e-4), 0, 1) ** gamma
    out = a.copy()
    out[..., :3] = ramp(t, stops)
    return to_img(out)


def rgb_to_hsv(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    nz = d > 1e-6
    rc = np.where(nz, (mx - r) / np.where(nz, d, 1), 0)
    gc = np.where(nz, (mx - g) / np.where(nz, d, 1), 0)
    bc = np.where(nz, (mx - b) / np.where(nz, d, 1), 0)
    h = np.where(r == mx, bc - gc, np.where(g == mx, 2 + rc - bc, 4 + gc - rc))
    h = np.where(nz, (h / 6.0) % 1.0, 0)
    s = np.where(mx > 1e-6, d / np.where(mx > 1e-6, mx, 1), 0)
    return h, s, mx


def hsv_to_rgb(h, s, v):
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    choices = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]
    out = np.zeros(h.shape + (3,), dtype=np.float32)
    for k, (cr, cg, cb) in enumerate(choices):
        m = i == k
        out[m, 0], out[m, 1], out[m, 2] = cr[m], cg[m], cb[m]
    return out


# ---------------------------------------------------------------------- noise

class Noise3:
    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        self.perm = np.concatenate([rng.permutation(256)] * 2)
        self.vals = rng.random(256).astype(np.float32)

    def value(self, x, y, z):
        xi, yi, zi = np.floor(x).astype(int), np.floor(y).astype(int), np.floor(z).astype(int)
        xf, yf, zf = x - xi, y - yi, z - zi
        u, v, w = [t * t * (3 - 2 * t) for t in (xf, yf, zf)]
        p = self.perm

        def h(i, j, k):
            return self.vals[p[(p[(p[i & 255] + j) & 255] + k) & 255]]

        def lerp(a, b, t):
            return a + (b - a) * t

        x0 = lerp(h(xi, yi, zi), h(xi + 1, yi, zi), u)
        x1 = lerp(h(xi, yi + 1, zi), h(xi + 1, yi + 1, zi), u)
        x2 = lerp(h(xi, yi, zi + 1), h(xi + 1, yi, zi + 1), u)
        x3 = lerp(h(xi, yi + 1, zi + 1), h(xi + 1, yi + 1, zi + 1), u)
        return lerp(lerp(x0, x1, v), lerp(x2, x3, v), w)

    def fbm(self, x, y, z, octaves=5, freq=1.0):
        total, amp, norm = 0.0, 1.0, 0.0
        for o in range(octaves):
            total = total + amp * self.value(x * freq + o * 17.3, y * freq + o * 5.1, z * freq + o * 11.7)
            norm += amp
            amp *= 0.5
            freq *= 2.0
        return total / norm


# -------------------------------------------------------------------- palettes

PAL = {
    "lead":      [(0, (14, 16, 24)), (0.45, (62, 68, 86)), (0.8, (118, 126, 148)), (1, (190, 198, 214))],
    "tin":       [(0, (36, 34, 30)), (0.45, (128, 124, 112)), (0.8, (196, 194, 184)), (1, (246, 246, 240))],
    "quartz":    [(0, (52, 34, 46)), (0.4, (176, 128, 156)), (0.75, (236, 206, 224)), (1, (255, 250, 252))],
    "titanium":  [(0, (20, 24, 34)), (0.45, (96, 108, 128)), (0.8, (170, 184, 204)), (1, (232, 240, 252))],
    "gold":      [(0, (40, 22, 4)), (0.35, (138, 86, 14)), (0.7, (230, 172, 40)), (0.9, (255, 222, 110)), (1, (255, 250, 210))],
    "silver":    [(0, (30, 32, 38)), (0.4, (122, 128, 140)), (0.75, (204, 210, 222)), (1, (255, 255, 255))],
    "mutanium":  [(0, (18, 6, 28)), (0.4, (86, 30, 128)), (0.75, (156, 82, 214)), (0.92, (190, 240, 120)), (1, (230, 255, 190))],
    "ice":       [(0, (40, 60, 80)), (0.45, (140, 175, 205)), (0.8, (210, 232, 248)), (1, (250, 254, 255))],
    "cryonite":  [(0, (6, 22, 40)), (0.4, (30, 110, 170)), (0.75, (110, 210, 245)), (1, (235, 252, 255))],
    "silicon":   [(0, (10, 12, 20)), (0.5, (54, 62, 86)), (0.8, (116, 132, 170)), (1, (205, 220, 250))],
    "salt":      [(0, (70, 62, 66)), (0.4, (186, 178, 180)), (0.8, (240, 236, 236)), (1, (255, 255, 255))],
    "solder":    [(0, (34, 36, 40)), (0.4, (120, 124, 130)), (0.8, (200, 204, 208)), (1, (250, 250, 250))],
    "regolith":  [(0, (22, 20, 28)), (0.45, (92, 86, 104)), (0.8, (164, 156, 176)), (1, (226, 220, 236))],
    "slag":      [(0, (18, 10, 8)), (0.45, (78, 52, 44)), (0.8, (140, 100, 84)), (1, (200, 160, 140))],
    "ember":     [(0, (30, 8, 4)), (0.4, (120, 40, 12)), (0.75, (240, 120, 40)), (1, (255, 230, 170))],
    "debris":    [(0, (14, 16, 22)), (0.45, (70, 76, 92)), (0.8, (140, 150, 170)), (1, (210, 220, 240))],
    "ion":       [(0, (6, 20, 34)), (0.4, (30, 100, 150)), (0.75, (110, 210, 250)), (1, (230, 250, 255))],
    "silt":      [(0, (20, 16, 10)), (0.45, (86, 74, 50)), (0.8, (150, 136, 100)), (1, (210, 200, 170))],
    "biomass":   [(0, (10, 24, 8)), (0.4, (50, 110, 30)), (0.75, (140, 220, 80)), (1, (230, 255, 200))],
    "moraine":   [(0, (20, 26, 34)), (0.45, (88, 102, 120)), (0.8, (156, 172, 192)), (1, (220, 232, 246))],
    "methane":   [(0, (20, 34, 46)), (0.4, (100, 150, 190)), (0.75, (190, 230, 250)), (1, (250, 255, 255))],
    "light":     [(0, (40, 30, 30)), (0.4, (170, 140, 120)), (0.75, (246, 222, 170)), (1, (255, 252, 240))],
    # Deep deposits (docs/NAUVIS.md, part D): the shallow ore's colours, darker,
    # with a violet sheen on the highlights (teal for lead).
    "deepiron":   [(0, (6, 6, 16)), (0.45, (40, 48, 82)), (0.8, (92, 102, 160)), (0.93, (150, 120, 220)), (1, (214, 196, 255))],
    "deepcopper": [(0, (16, 4, 8)), (0.45, (96, 36, 40)), (0.8, (176, 76, 84)), (0.93, (200, 110, 200)), (1, (250, 210, 250))],
    "deeplead":   [(0, (6, 8, 10)), (0.45, (38, 44, 50)), (0.8, (84, 96, 104)), (0.93, (96, 170, 180)), (1, (190, 245, 240))],
    "deeptin":    [(0, (16, 14, 24)), (0.45, (88, 84, 108)), (0.8, (156, 150, 186)), (0.93, (196, 170, 236)), (1, (246, 236, 255))],
}

# Glow sheets: black stays black (additive), brights take the colour.
GLOW = {
    "mutanium": [(0, (0, 0, 0)), (0.5, (110, 40, 170)), (1, (220, 255, 160))],
    "cryonite": [(0, (0, 0, 0)), (0.5, (30, 120, 200)), (1, (220, 250, 255))],
    "light": [(0, (0, 0, 0)), (0.5, (220, 150, 60)), (1, (255, 246, 210))],
    "ember": [(0, (0, 0, 0)), (0.5, (230, 80, 10)), (1, (255, 210, 120))],
    "ion": [(0, (0, 0, 0)), (0.5, (30, 140, 230)), (1, (210, 250, 255))],
    "biomass": [(0, (0, 0, 0)), (0.5, (70, 190, 40)), (1, (220, 255, 170))],
    "methane": [(0, (0, 0, 0)), (0.5, (90, 170, 230)), (1, (235, 250, 255))],
}


# ------------------------------------------------------------------------ ores
# name: (palette, vanilla base mod, base ore, gamma, glow)

ORES = {
    "duo-stars-lead-ore":     ("lead", "base", "iron-ore", 1.0, None),
    "duo-stars-tin-ore":      ("tin", "base", "copper-ore", 1.0, None),
    "duo-stars-quartz":       ("quartz", "space-age", "calcite", 0.9, None),
    "duo-stars-deep-iron-ore":   ("deepiron", "base", "iron-ore", 1.1, None),
    "duo-stars-deep-copper-ore": ("deepcopper", "base", "copper-ore", 1.1, None),
    "duo-stars-deep-lead-ore":   ("deeplead", "base", "iron-ore", 1.1, None),
    "duo-stars-deep-tin-ore":    ("deeptin", "base", "copper-ore", 1.1, None),
    "duo-stars-titanium-ore": ("titanium", "base", "stone", 1.1, None),
    "duo-stars-gold-ore":     ("gold", "base", "copper-ore", 1.2, None),
    "duo-stars-silver-ore":   ("silver", "base", "coal", 0.8, None),
    "duo-stars-mutanium-ore": ("mutanium", "base", "uranium-ore", 1.0, "mutanium"),
    "duo-stars-cryonite-ore": ("cryonite", "space-age", "tungsten-ore", 0.9, "cryonite"),
    "duo-stars-ice-deposit":  ("ice", "base", "stone", 1.0, None),
    "duo-stars-regolith":     ("regolith", "base", "stone", 1.0, None),
    "duo-stars-light-crystal": ("light", "base", "uranium-ore", 0.9, "light"),
    "duo-stars-slag":          ("slag", "base", "stone", 1.0, None),
    "duo-stars-ember-ash":     ("ember", "base", "uranium-ore", 0.9, "ember"),
    "duo-stars-ion-debris":    ("debris", "base", "iron-ore", 1.0, None),
    "duo-stars-ion-crystal":   ("ion", "base", "uranium-ore", 0.9, "ion"),
    "duo-stars-silt":          ("silt", "base", "stone", 1.0, None),
    "duo-stars-biomass":       ("biomass", "base", "uranium-ore", 0.9, "biomass"),
    "duo-stars-moraine":       ("moraine", "base", "stone", 1.0, None),
    "duo-stars-frozen-methane": ("methane", "space-age", "tungsten-ore", 0.9, "methane"),
}


def make_ores(names=None):
    for name, (pal, mod, base, gamma, glow) in ORES.items():
        if names and name not in names:
            continue
        icon_ref = vanilla(f"{mod}/graphics/icons/{base}.png")
        for suffix in ("", "-1", "-2", "-3"):
            path = f"{mod}/graphics/icons/{base}{suffix}.png"
            src = vanilla(path) if os.path.exists(os.path.join(DATA, path)) else icon_ref
            save(gradient_map(src, PAL[pal], gamma, ref=icon_ref), f"icons/{name}{suffix}.png",
                 name if suffix == "" else None)
        sheet = vanilla(f"{mod}/graphics/entity/{base}/{base}.png")
        mapped = gradient_map(sheet, PAL[pal], gamma)
        if name in SATELLITE_ORES and imagequant:
            mapped = imagequant.quantize_pil_image(mapped, dithering_level=1.0, max_colors=256)
        save(mapped, f"entity/{name}/{name}.png")
        PREVIEW.append((name + " (sol)", mapped.crop((0, 896, 512, 1024)).resize((256, 64))))
        if glow:
            g = vanilla("base/graphics/entity/uranium-ore/uranium-ore-glow.png")
            glow_sheet = gradient_map(g, GLOW[glow], lo=0, hi=100)
            if name in SATELLITE_ORES and imagequant:
                glow_sheet = imagequant.quantize_pil_image(glow_sheet, dithering_level=1.0, max_colors=128)
            save(glow_sheet, f"entity/{name}/{name}-glow.png")


# ------------------------------------------------------------- mapped icons

MAPPED_ICONS = {
    # file: (palette, vanilla icon, gamma)
    "duo-stars-solder": ("solder", "base/graphics/icons/copper-cable.png", 1.0),
    "duo-stars-silicon": ("silicon", "space-age/graphics/icons/carbon.png", 1.3),
    "duo-stars-salt": ("salt", "space-age/graphics/icons/calcite.png", 0.8),
    "duo-stars-cryonite-crystal": ("cryonite", "base/graphics/icons/uranium-235.png", 0.9),
    # The petrochemistry fluids and PVC are 3D models: tools/models/fluids.py.
}


def make_mapped_icons():
    for name, (pal, path, gamma) in MAPPED_ICONS.items():
        save(gradient_map(vanilla(path), PAL[pal], gamma), f"icons/{name}.png", name)


# ------------------------------------------------------------ procedural icons

def shade_poly(draw_img, pts, top, bottom, direction=(0, 1)):
    """Fills a polygon with a linear gradient (top -> bottom along direction)."""
    w, h = draw_img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    xs = np.array([p[0] for p in pts]); ys = np.array([p[1] for p in pts])
    dx, dy = direction
    proj = (np.arange(w)[None, :] * dx + np.arange(h)[:, None] * dy).astype(np.float32)
    pmin = (xs * dx + ys * dy).min(); pmax = (xs * dx + ys * dy).max()
    t = np.clip((proj - pmin) / max(pmax - pmin, 1), 0, 1)
    col = np.array(top, np.float32)[None, None] * (1 - t[..., None]) + np.array(bottom, np.float32)[None, None] * t[..., None]
    layer = np.dstack([col / 255.0, np.ones((h, w), np.float32)])
    layer = to_img(layer)
    draw_img.paste(layer, (0, 0), mask)


def ingot(pal, glow=None, seed=1):
    """Two stacked isometric ingots (trapezoidal bars)."""
    S = 256
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    c = lambda t: tuple(int(v * 255) for v in ramp(np.array(t), PAL[pal]))

    def bar(ox, oy):
        # bottom footprint corners (iso) and a narrower top face
        L, W, H, inset = 150, 62, 44, 14
        def iso(x, y, z):
            return (ox + (x - y) * 0.87, oy + (x + y) * 0.5 - z)
        b = [iso(0, 0, 0), iso(L, 0, 0), iso(L, W, 0), iso(0, W, 0)]
        t = [iso(inset, inset * 0.6, H), iso(L - inset, inset * 0.6, H), iso(L - inset, W - inset * 0.6, H), iso(inset, W - inset * 0.6, H)]
        shade_poly(img, [b[3], b[2], t[2], t[3]], c(0.55), c(0.3))           # front-left long face
        shade_poly(img, [b[1], b[2], t[2], t[1]], c(0.42), c(0.22))          # front-right short face
        shade_poly(img, t, c(1.0), c(0.7), direction=(1, 1))                  # top
        d = ImageDraw.Draw(img)
        d.line([t[3], t[2], t[1]], fill=c(1.0) + (255,), width=3)
        if glow:
            gx = [(p[0] * 0.5 + q[0] * 0.5, p[1] * 0.5 + q[1] * 0.5) for p, q in zip(t, [t[2], t[3], t[0], t[1]])]
            d.line([gx[0], gx[2]], fill=glow + (255,), width=6)
    bar(78, 92)
    bar(58, 132)
    glow_layer = None
    if glow:
        a = to_arr(img)
        g = np.zeros_like(a)
        g[..., :3] = np.array(glow, np.float32) / 255.0
        hue_mask = np.all(np.abs(a[..., :3] * 255 - np.array(glow)) < 2, axis=-1).astype(np.float32)
        g[..., 3] = hue_mask
        glow_layer = to_img(g).filter(ImageFilter.GaussianBlur(5))
        img = Image.alpha_composite(img, glow_layer)
    # fine grain so the metal does not look like flat vector art
    a = to_arr(img)
    rng = np.random.default_rng(seed)
    a[..., :3] *= (1 + (rng.random(a.shape[:2]) - 0.5)[..., None] * 0.08)
    return mipmaps(to_img(a), 64)


def wafer():
    S = 256
    cx, cy, R, squash, thick = 128, 122, 106, 0.62, 12
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    out = np.zeros((S, S, 4), np.float32)

    def disc(dy):
        u = (x - cx) / R
        v = (y - cy - dy) / (R * squash)
        return u, v, (u * u + v * v <= 1) & (v < 0.93)  # flat notch at the front

    # edge (thickness): stack of darker discs
    for k in range(thick, 0, -1):
        _, _, m = disc(k)
        out[m] = [0.16, 0.17, 0.22, 1]
    u, v, m = disc(0)
    # thin-film iridescence varying with position
    phase = (u * 0.8 + v * 0.5 + np.sqrt(u * u + v * v) * 0.6)
    hue = (0.62 + 0.18 * np.sin(phase * 3.0)) % 1
    sat = 0.25 + 0.15 * np.cos(phase * 2.0)
    val = 0.42 + 0.38 * smoothstep(-1, 1, -(u + v))
    col = hsv_to_rgb(hue, np.clip(sat, 0, 1), val)
    # grid of dies
    d = 0.16
    gu, gv = np.abs(((u + 1) / d) % 1 - 0.5), np.abs(((v + 1) / d) % 1 - 0.5)
    lines = ((gu > 0.44) | (gv > 0.44)) & (u * u + v * v < 0.82)
    col[lines] *= 0.55
    # specular streak
    spec = np.exp(-((u + v * 0.7 + 0.25) ** 2) / 0.01) * 0.6
    col = np.clip(col + spec[..., None], 0, 1)
    out[m, :3] = col[m]
    out[m, 3] = 1
    img = to_img(out).filter(ImageFilter.SMOOTH)
    return mipmaps(img, 64)


def star_polygon(cx, cy, r_out, r_in, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def glow_blob(S, cx, cy, radius, color, strength=1.0):
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / radius
    a = np.clip(np.exp(-d * d * 2.5) * strength, 0, 1)
    out = np.zeros((S, S, 4), np.float32)
    out[..., :3] = np.array(color, np.float32) / 255
    out[..., 3] = a
    return to_img(out)


def duo_icon(size=256):
    """Two stars bound by a shared orbit (matches the mod thumbnail)."""
    S = 1024
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gold, blue = (255, 200, 90), (120, 190, 255)
    img = Image.alpha_composite(img, glow_blob(S, 360, 430, 330, gold, 0.9))
    img = Image.alpha_composite(img, glow_blob(S, 690, 590, 290, blue, 0.9))
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((110, 250, 914, 770), outline=(255, 255, 255, 170), width=22)
    img = Image.alpha_composite(img, ring.rotate(-18, resample=Image.BICUBIC))
    for cx, cy, r, col in ((360, 430, 230, gold), (690, 590, 190, blue)):
        layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.polygon(star_polygon(cx, cy, r, r * 0.45), fill=col + (255,))
        light = tuple(min(255, int(v * 0.35 + 255 * 0.65)) for v in col)
        d.polygon(star_polygon(cx - r * 0.06, cy - r * 0.08, r * 0.55, r * 0.25), fill=light + (255,))
        img = Image.alpha_composite(img, layer)
    return mipmaps(img, size)


# --------------------------------------------------------------- satellites

SATELLITES = {
    # name: palette ramp on height, emissive colour, emissive pattern, crater count, rim colour, seed
    # Lumen: pearl and lavender dust, gold light crystals shining on the night side.
    "duo-stars-lumen": dict(ramp=[(0, (70, 64, 92)), (0.45, (150, 142, 176)), (0.8, (214, 206, 230)), (1, (250, 244, 236))],
                            emissive=((255, 214, 130), "crystals"), craters=18, rim=(255, 220, 150), seed=11),
    "duo-stars-cendre": dict(ramp=[(0, (26, 16, 14)), (0.5, (70, 44, 36)), (0.8, (120, 78, 58)), (1, (170, 120, 90))],
                             emissive=((255, 120, 30), "cracks"), craters=25, rim=(255, 140, 80), seed=22),
    "duo-stars-ion": dict(ramp=[(0, (20, 22, 44)), (0.5, (56, 62, 104)), (0.8, (100, 110, 160)), (1, (160, 172, 220))],
                          emissive=((110, 220, 255), "veins"), craters=30, rim=(120, 160, 255), seed=33),
    "duo-stars-muta": dict(ramp=[(0, (28, 38, 20)), (0.4, (64, 96, 40)), (0.65, (108, 140, 60)), (0.82, (112, 70, 140)), (1, (180, 140, 210))],
                           emissive=((190, 120, 255), "spots"), craters=12, rim=(150, 255, 130), seed=44),
    "duo-stars-givre": dict(ramp=[(0, (70, 100, 130)), (0.5, (160, 200, 225)), (0.85, (220, 240, 250)), (1, (255, 255, 255))],
                            emissive=((90, 200, 255), "ice"), craters=20, rim=(200, 240, 255), seed=55),
}


def planet(params, S=512):
    """Renders a lit sphere with fbm terrain, craters and an emissive pattern."""
    SS = S * 2  # supersampled
    n3 = Noise3(params["seed"])
    rng = np.random.default_rng(params["seed"])
    y, x = np.mgrid[0:SS, 0:SS].astype(np.float32)
    R = SS * 0.44
    nx, ny = (x - SS / 2) / R, (y - SS / 2) / R
    r2 = nx * nx + ny * ny
    inside = r2 < 1.0
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    px, py, pz = nx[inside], ny[inside], nz[inside]

    hgt = n3.fbm(px * 2 + 10, py * 2 + 10, pz * 2 + 10, octaves=6)
    hgt = (hgt - hgt.min()) / (hgt.max() - hgt.min())
    # craters: depression with a raised rim, on the visible hemisphere
    for _ in range(params["craters"]):
        c = rng.normal(size=3); c[2] = abs(c[2]) + 0.2; c /= np.linalg.norm(c)
        cr = rng.uniform(0.04, 0.22) * (rng.random() ** 1.5 + 0.3)
        ang = np.arccos(np.clip(px * c[0] + py * c[1] + pz * c[2], -1, 1))
        t = ang / cr
        hgt = hgt - 0.35 * np.clip(1 - t * t, 0, 1) + 0.18 * np.exp(-((t - 1) ** 2) / 0.03)

    full = np.zeros((SS, SS), np.float32)
    full[inside] = hgt
    # bump normals from the height field
    gy, gx = np.gradient(full)
    k = SS * 0.012
    bnx, bny, bnz = nx - gx * k, ny - gy * k, nz.copy()
    ln = np.sqrt(bnx ** 2 + bny ** 2 + bnz ** 2) + 1e-6
    light = np.array([-0.62, -0.48, 0.62]); light /= np.linalg.norm(light)
    diff = np.clip((bnx * light[0] + bny * light[1] + bnz * light[2]) / ln, 0, 1)
    # soft terminator from the smooth sphere, so bumps do not light the night side
    term = smoothstep(-0.15, 0.25, nx * light[0] + ny * light[1] + nz * light[2])
    lit = 0.05 + 0.95 * diff * term

    hn = np.clip((full - np.percentile(hgt, 2)) / (np.percentile(hgt, 98) - np.percentile(hgt, 2)), 0, 1)
    detail = np.zeros_like(full)
    detail[inside] = n3.fbm(px * 9, py * 9, pz * 9, octaves=3)
    col = ramp(np.clip(hn + (detail - 0.5) * 0.25, 0, 1), params["ramp"]) * lit[..., None]

    if params["emissive"]:
        ecol, pattern = params["emissive"]
        e = np.zeros_like(full)
        if pattern == "cracks":
            ridge = 1 - np.abs(n3.fbm(px * 4, py * 4, pz * 4, octaves=4) * 2 - 1)
            e[inside] = smoothstep(0.86, 0.97, ridge) * smoothstep(0.6, 0.2, hn[inside])
        elif pattern == "veins":
            ridge = 1 - np.abs(n3.fbm(px * 5 + 3, py * 5, pz * 5, octaves=3) * 2 - 1)
            e[inside] = smoothstep(0.92, 0.985, ridge) * 0.9
        elif pattern == "spots":
            sp = n3.fbm(px * 7 + 5, py * 7, pz * 7, octaves=2)
            e[inside] = smoothstep(0.66, 0.74, sp) * 0.7
        elif pattern == "crystals":
            # scattered facets of light, denser along glowing ridges
            fine = n3.fbm(px * 48 + 2, py * 48, pz * 48, octaves=2)
            ridge = 1 - np.abs(n3.fbm(px * 3 + 6, py * 3, pz * 3, octaves=3) * 2 - 1)
            e[inside] = (smoothstep(0.7, 0.8, fine) * 0.9 * (0.4 + 0.6 * smoothstep(0.6, 0.9, ridge))
                         + smoothstep(0.93, 0.99, ridge) * 0.35)
        elif pattern == "ice":
            ridge = 1 - np.abs(n3.fbm(px * 3 + 8, py * 3, pz * 3, octaves=4) * 2 - 1)
            e[inside] = smoothstep(0.9, 0.98, ridge) * 0.55
        night = 0.45 + 0.55 * (1 - term)  # emissive reads best on the night side
        col = col * (1 - e[..., None] * 0.6) + (np.array(ecol) / 255.0) * (e * night)[..., None]

    # atmosphere rim
    fres = (1 - nz) ** 3
    col = col + (np.array(params["rim"]) / 255.0) * (fres * (0.25 + 0.75 * term) * 0.8)[..., None]

    edge = np.clip((1 - np.sqrt(r2)) * R / 1.5, 0, 1)
    out = np.zeros((SS, SS, 4), np.float32)
    out[..., :3] = np.clip(col, 0, 1)
    out[..., 3] = edge
    # faint halo outside the disc
    halo = np.clip(np.exp(-((np.sqrt(r2) - 1) * 14) ** 2) * (np.sqrt(r2) > 1) * 0.5, 0, 1)
    out[..., :3] = np.where((np.sqrt(r2) > 1)[..., None], np.array(params["rim"]) / 255.0, out[..., :3])
    out[..., 3] = np.maximum(out[..., 3], halo * (0.3 + 0.7 * smoothstep(-0.5, 0.5, -(nx + ny))))
    return to_img(out).resize((S, S), Image.LANCZOS)


def survey_data(planet_img, accent):
    """A data cartridge with a window showing the satellite."""
    S = 256
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # body with a bevel
    d.rounded_rectangle((34, 26, 222, 234), radius=26, fill=(38, 40, 48, 255))
    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(body).rounded_rectangle((40, 30, 216, 226), radius=22, fill=(255, 255, 255, 255))
    a = to_arr(body)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    t = np.clip((xx + yy - 60) / 360, 0, 1)
    a[..., :3] = ramp(1 - t, [(0, (70, 74, 86)), (0.6, (130, 136, 150)), (1, (196, 202, 214))])[...]
    img = Image.alpha_composite(img, to_img(a))
    d = ImageDraw.Draw(img)
    # window
    d.rounded_rectangle((60, 50, 196, 168), radius=14, fill=(10, 12, 20, 255))
    window = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    window.alpha_composite(planet_img.resize((118, 118), Image.LANCZOS), (69, 50))
    wmask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(wmask).rounded_rectangle((62, 52, 194, 166), radius=12, fill=255)
    img.paste(window, (0, 0), Image.composite(window, Image.new("RGBA", (S, S)), wmask).getchannel("A"))
    # glowing data strips in the satellite colour
    for i, w in enumerate((120, 84, 104)):
        yb = 182 + i * 14
        d.rounded_rectangle((68, yb, 68 + w, yb + 7), radius=3, fill=accent + (255,))
    glow = img.filter(ImageFilter.GaussianBlur(4))
    ga = to_arr(glow); ma = to_arr(img)
    acc = np.array(accent) / 255.0
    near = np.all(np.abs(ma[..., :3] - acc) < 0.02, axis=-1)
    ga[..., :3] = acc; ga[..., 3] = to_arr(Image.fromarray((near * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)).convert("RGBA"))[..., 0] * 0.8
    img = Image.alpha_composite(to_img(ga), img)
    return mipmaps(img, 64)


def make_satellites():
    for name, params in SATELLITES.items():
        big = planet(params, 512)
        save(big, f"planets/starmap-{name}.png", name)
        save(mipmaps(big, 64), f"planets/{name}.png")
        accent = params["emissive"][0] if params["emissive"] else params["rim"]
        save(survey_data(big, accent), f"icons/{name}-data.png", name + "-data")


def make_procedural_icons():
    save(ingot("gold"), "icons/duo-stars-gold-plate.png", "gold-plate")
    save(ingot("silver", seed=2), "icons/duo-stars-silver-plate.png", "silver-plate")
    save(ingot("mutanium", glow=(190, 255, 120), seed=3), "icons/duo-stars-mutanium-bar.png", "mutanium-bar")
    save(wafer(), "icons/duo-stars-silicon-wafer.png", "silicon-wafer")
    save(duo_icon(256), "technology/duo-stars-duo.png", "duo (tech)")


# ------------------------------------------------------------ satellite silos
# Light effects of the satellite silos (prototypes/satellite-economy/silo-look.lua).
# All are additive: black is transparent, brightness is light. Drawn at
# scale 1 (blurry light needs no high resolution), so the files stay small.

WHITE = np.array([1.0, 1.0, 1.0])
LUMEN_GOLD = np.array([1.0, 0.80, 0.46])


def additive(rgb):
    """rgb (h, w, 3) in 0..1 -> RGBA image whose alpha follows brightness."""
    rgb = np.clip(rgb, 0, 1)
    out = np.zeros(rgb.shape[:2] + (4,), np.float32)
    out[..., :3] = rgb
    out[..., 3] = rgb.max(axis=2)
    return to_img(out)


def sheet_of(frames, line_length):
    w, h = frames[0].size
    rows = (len(frames) + line_length - 1) // line_length
    sheet = Image.new("RGBA", (w * line_length, h * rows), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame, ((i % line_length) * w, (i // line_length) * h))
    return sheet


def light_dot(S=32):
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    r = np.hypot(x - S / 2 + 0.5, y - S / 2 + 0.5) / (S / 2)
    g = np.exp(-(r * 2.2) ** 2)
    return additive(g[..., None] * WHITE)


def lumen_beam(frames=8, W=128, H=384):
    """The rocket's flame as a beam of light: a white core and a gold halo
    from the nozzle (top) fading downwards, with flickering rays."""
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    out = []
    for f in range(frames):
        phase = f / frames * 2 * math.pi
        t = y / H
        flicker = 1 + 0.12 * np.sin(t * 40 + phase * 3) + 0.06 * np.sin(t * 97 - phase * 5)
        width = (6 + 22 * t) * flicker
        dx = np.abs(x - W / 2)
        fall = np.exp(-t * 2.4) * smoothstep(0.0, 0.04, t)
        core = np.exp(-(dx / (width * 0.25)) ** 2) * fall
        halo = np.exp(-(dx / width) ** 2) * fall * 0.7
        rays = np.zeros_like(x)
        for k in range(5):
            cx = W / 2 + rng.normal() * 10
            rays += np.exp(-((x - cx) / 1.6) ** 2) * np.exp(-t * (3 + k)) * 0.35 * (0.5 + 0.5 * math.sin(phase + k))
        rgb = core[..., None] * WHITE + (halo + rays)[..., None] * LUMEN_GOLD
        out.append(additive(rgb))
    return sheet_of(out, 4)


def lumen_pillar(frames=16, W=96, H=640):
    """A pillar of light shooting from the silo into the sky: it grows in a
    few frames, shines, then thins out and fades."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    h = 1 - y / H  # 0 at the silo (bottom), 1 at the top
    dx = np.abs(x - W / 2)
    streaks = 0.75 + 0.25 * np.sin(x * 0.9) * np.sin(x * 0.37 + 1.0)
    out = []
    for f in range(frames):
        t = f / (frames - 1)
        reach = smoothstep(0.0, 0.3, t)                # top of the pillar rises
        strength = smoothstep(0.0, 0.12, t) * (1 - smoothstep(0.45, 1.0, t))
        width = 40 * (1 - 0.6 * smoothstep(0.4, 1.0, t))
        head = smoothstep(reach, reach - 0.08, h)       # soft top
        along = head * (0.55 + 0.45 * (1 - h)) * strength
        core = np.exp(-(dx / (width * 0.22)) ** 2) * along
        halo = np.exp(-(dx / width) ** 2) * along * 0.8 * streaks
        base = np.exp(-(dx / (width * 1.2)) ** 2) * np.exp(-h * 30) * strength  # glow at the foot
        rgb = (core + base * 0.6)[..., None] * WHITE + (halo + base)[..., None] * LUMEN_GOLD
        out.append(additive(rgb))
    return sheet_of(out, 8)


def lumen_ring(frames=12, W=256, H=160):
    """A ring of light on the ground, spreading from the silo and fading."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2))
    out = []
    for f in range(frames):
        t = f / (frames - 1)
        radius = 0.25 + 0.7 * t
        fade = (1 - t) ** 1.5
        ring = np.exp(-((r - radius) / 0.05) ** 2) * fade
        fill = np.exp(-(r / radius) ** 2 * 3) * fade * 0.35
        rgb = (ring * 0.5)[..., None] * WHITE + (ring + fill)[..., None] * LUMEN_GOLD
        out.append(additive(rgb))
    return sheet_of(out, 6)


def lumen_sparkles(frames=24, W=80, H=286):
    """Light motes drifting and twinkling: replaces the rocket smoke (same
    frame size as the vanilla smoke, so its positions still fit)."""
    rng = np.random.default_rng(3)
    n = 70
    px, py = rng.uniform(10, W - 10, n), rng.uniform(10, H - 30, n)
    vx, vy = rng.normal(0, 0.6, n), rng.uniform(0.5, 2.5, n)
    size, offset = rng.uniform(1.0, 2.6, n), rng.uniform(0, 2 * math.pi, n)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    out = []
    for f in range(frames):
        t = f / frames
        a = np.zeros((H, W), np.float32)
        for i in range(n):
            cx, cy = px[i] + vx[i] * f, py[i] + vy[i] * f
            if not (0 <= cx < W and 0 <= cy < H):
                continue
            twinkle = 0.5 + 0.5 * math.sin(offset[i] + t * 4 * math.pi)
            fade = 1 - t
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            a += np.exp(-d2 / (2 * size[i] ** 2)) * twinkle * fade
            # a small cross: sparkles, not dust
            a += (np.exp(-((x - cx) / 0.7) ** 2 - ((y - cy) / (size[i] * 3)) ** 2)
                  + np.exp(-((y - cy) / 0.7) ** 2 - ((x - cx) / (size[i] * 3)) ** 2)) * 0.4 * twinkle * fade
        out.append(additive(np.clip(a, 0, 1)[..., None] * WHITE))
    return sheet_of(out, 8)


SILO_ICON = {
    # satellite: palette of its silo icon
    "duo-stars-lumen": [(0, (16, 14, 26)), (0.45, (74, 70, 104)), (0.8, (170, 162, 206)), (0.95, (255, 226, 160)), (1, (255, 246, 220))],
    "duo-stars-cendre": [(0, (20, 12, 10)), (0.45, (92, 62, 52)), (0.8, (170, 120, 96)), (0.95, (255, 150, 60)), (1, (255, 220, 160))],
    "duo-stars-ion": [(0, (12, 14, 24)), (0.45, (62, 70, 96)), (0.8, (140, 156, 196)), (0.95, (110, 220, 255)), (1, (220, 250, 255))],
    "duo-stars-muta": [(0, (14, 18, 10)), (0.45, (66, 80, 50)), (0.8, (140, 160, 110)), (0.95, (190, 120, 255)), (1, (235, 210, 255))],
    "duo-stars-givre": [(0, (24, 34, 46)), (0.45, (100, 124, 150)), (0.8, (180, 204, 226)), (0.95, (150, 225, 255)), (1, (240, 252, 255))],
}

# Light of each satellite's silo: the vanilla hole light, rocket glow, glare
# and engine emission are orange; tints cannot whiten them, so they are
# remapped through the satellite's light ramp.
SILO_LIGHT = {
    "duo-stars-lumen": [(0, (0, 0, 0)), (0.35, (150, 100, 40)), (0.7, (255, 214, 140)), (1, (255, 255, 240))],
    "duo-stars-cendre": [(0, (0, 0, 0)), (0.35, (170, 50, 10)), (0.7, (255, 140, 50)), (1, (255, 230, 170))],
    "duo-stars-ion": [(0, (0, 0, 0)), (0.35, (20, 90, 160)), (0.7, (100, 210, 255)), (1, (230, 250, 255))],
    "duo-stars-muta": [(0, (0, 0, 0)), (0.35, (90, 30, 150)), (0.7, (190, 120, 255)), (1, (240, 225, 255))],
    "duo-stars-givre": [(0, (0, 0, 0)), (0.35, (40, 110, 170)), (0.7, (150, 220, 255)), (1, (245, 252, 255))],
}
SILO_LIGHT_FILES = {
    "hole-light": "01-rocket-silo-hole-light.png",
    "rocket-glow": "03-rocket-over-glow.png",
    "rocket-glare": "03-rocket-over-glare.png",
    "rocket-emission": "rocket-static-emission.png",
}


def make_satellite_silos():
    for name, pal in SILO_LIGHT.items():
        key = name.replace("duo-stars-", "")
        for file, source in SILO_LIGHT_FILES.items():
            mapped = gradient_map(vanilla("base/graphics/entity/rocket-silo/" + source), pal, lo=0, hi=100)
            save(mapped, f"entity/satellite-silo/{key}-{file}.png")
    save(light_dot(), "entity/satellite-silo/light-dot.png")
    save(lumen_beam(), "entity/satellite-silo/lumen-beam.png", "lumen-beam")
    save(lumen_pillar(), "entity/satellite-silo/lumen-pillar.png", "lumen-pillar")
    save(lumen_ring(), "entity/satellite-silo/lumen-ring.png", "lumen-ring")
    save(lumen_sparkles(), "entity/satellite-silo/lumen-sparkles.png", "lumen-sparkles")
    for name, pal in SILO_ICON.items():
        save(gradient_map(vanilla("base/graphics/icons/rocket-silo.png"), pal), f"icons/{name}-silo.png", name + "-silo")


SATELLITE_ORES = ["duo-stars-regolith", "duo-stars-light-crystal", "duo-stars-slag", "duo-stars-ember-ash",
                  "duo-stars-ion-debris", "duo-stars-ion-crystal", "duo-stars-silt", "duo-stars-biomass",
                  "duo-stars-moraine", "duo-stars-frozen-methane"]


def make_satellite_graphics():
    """Everything the satellites' own economies need (--only satellites)."""
    make_ores(SATELLITE_ORES)
    make_satellites()
    make_satellite_silos()


# ---------------------------------------------------------------- tier paint
# Generated building tiers keep the vanilla look; only the painted parts take
# the tier colour, like vanilla belts and assemblers. lib/graphics.lua points
# the prototypes to the files below; the list of files to make is read from
# the prototype dump of tools/test-load.ps1 (.test/data-raw-dump-normal.json):
#   paint/<mod>/<path>: for each building sprite, the painted pixels only, as
#     grey shades (alpha = how painted). Drawn over the vanilla sprite and
#     tinted in game, so one file serves every tier;
#   tiers/<tier>/<mod>/<path>: icons and research pictures, repainted.

# Same colours as graphics.tier_colors in lib/graphics.lua.
TIER_COLORS = {2: (1.00, 0.32, 0.25), 3: (0.30, 0.60, 1.00), 4: (0.40, 0.90, 0.40),
               5: (0.75, 0.40, 1.00), 6: (0.16, 0.17, 0.21)}
PAINT_SATURATION = (0.15, 0.35)  # below: bare metal; above: paint
PAINT_BOOST = 1.15  # paint shades are a bit brighter than the original
DUMP = os.path.join(REPO, ".test", "data-raw-dump-normal.json")


def source_file(mod, rest):
    if mod == "duo-stars":
        return os.path.join(OUT, rest)
    return os.path.join(DATA, mod, "graphics", rest)


def paint_weight(a):
    _, s, v = rgb_to_hsv(a[..., :3])
    return smoothstep(*PAINT_SATURATION, s) * a[..., 3], v


def paint_layer(img):
    a = to_arr(img)
    w, v = paint_weight(a)
    w = np.where(w < 0.03, 0, w)  # fully clear where unpainted: smaller files
    grey = np.clip(v * PAINT_BOOST, 0, 1)
    layer = Image.fromarray((np.stack([grey, grey, grey, w], -1) * 255 + 0.5).astype(np.uint8), "RGBA")
    if imagequant:  # grey and alpha only: a 128-colour palette is enough, files 3 times smaller
        layer = imagequant.quantize_pil_image(layer, dithering_level=0.5, max_colors=128, min_quality=0, max_quality=100)
    return layer


def repaint(img, tier):
    a = to_arr(img)
    w, v = paint_weight(a)
    color = np.clip(v * PAINT_BOOST, 0, 1)[..., None] * np.array(TIER_COLORS[tier], dtype=np.float32)
    out = a.copy()
    out[..., :3] = a[..., :3] * (1 - w[..., None]) + color * w[..., None]
    img = to_img(out)
    if imagequant:  # 256 dithered colours, like the creature sheets: no visible change
        img = imagequant.quantize_pil_image(img, dithering_level=1.0, max_colors=256, min_quality=0, max_quality=100)
    return img


def make_tiers():
    if not os.path.exists(DUMP):
        sys.exit("prototype dump missing: run tools/test-load.ps1 first (" + DUMP + ")")
    with open(DUMP, encoding="utf-8") as f:
        text = f.read()
    refs = set(re.findall(r'__duo-stars__/graphics/((?:paint|tiers/\d)/[^"]+?\.png)', text))
    for ref in sorted(refs):
        parts = ref.split("/")
        if parts[0] == "paint":
            mod, rest = parts[1], "/".join(parts[2:])
            save(paint_layer(Image.open(source_file(mod, rest)).convert("RGBA")), ref)
        else:
            tier, mod, rest = int(parts[1]), parts[2], "/".join(parts[3:])
            label = rest.split("/")[-1][:-4] + " " + str(tier) if rest.startswith("technology/") else None
            save(repaint(Image.open(source_file(mod, rest)).convert("RGBA"), tier), ref, label)
    print(len(refs), "tier files")


# --- reading the sprites of the prototype dump

IMAGE_CACHE = {}


def sprite_file(path):
    m = re.match(r"^__([\w\-]+)__/graphics/(.+)$", path or "")
    if not m or m.group(1) == "core":
        return None
    f = source_file(m.group(1), m.group(2))
    return f if os.path.exists(f) else None


def leaves(node):
    """Sprite definitions of a node, in drawing order."""
    if not isinstance(node, dict):
        return
    if "filename" in node or "filenames" in node or "stripes" in node:
        yield node
    for layer in node.get("layers") or []:
        yield from leaves(layer)


def is_effect(leaf):
    return leaf.get("draw_as_shadow") or leaf.get("draw_as_glow") or leaf.get("draw_as_light")


def frame_image(leaf, ppt=64):
    """First frame of a sprite at `ppt` pixels per tile, and its shift in tiles."""
    filename = leaf.get("filename") or (leaf.get("filenames") or [None])[0]
    if not filename and leaf.get("stripes"):
        filename = leaf["stripes"][0].get("filename")
    path = sprite_file(filename)
    if not path:
        return None, None
    if path not in IMAGE_CACHE:
        IMAGE_CACHE[path] = Image.open(path).convert("RGBA")
    src = IMAGE_CACHE[path]
    size = leaf.get("size")
    if isinstance(size, (int, float)):
        size = [size, size]
    w = leaf.get("width") or (size or src.size)[0]
    h = leaf.get("height") or (size or src.size)[1]
    x, y = leaf.get("x", 0), leaf.get("y", 0)
    img = src.crop((int(x), int(y), int(x + w), int(y + h)))
    k = (leaf.get("scale") or 1) * ppt / 32
    if abs(k - 1) > 1e-3:
        img = img.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    shift = leaf.get("shift") or [0, 0]
    if isinstance(shift, dict):
        shift = [shift.get("x", 0), shift.get("y", 0)]
    return img, shift


# --- preview: a few families at tiers 1 to 6, drawn like the game does

TIER_PREVIEW = [
    # label, prototype type, vanilla tiers, line id, drawn graphics
    ("assembler", "assembling-machine", ["assembling-machine-1", "assembling-machine-2", "assembling-machine-3"],
     "assembling-machine", [("graphics_set", "animation")]),
    ("electric furnace", "furnace", ["electric-furnace"], "electric-furnace", [("graphics_set", "animation")]),
    ("lab", "lab", ["lab"], "lab", [("on_animation",)]),
    ("roboport", "roboport", ["roboport"], "roboport", [("base",), ("base_animation",), ("door_animation_up",)]),
    ("gun turret", "ammo-turret", ["gun-turret"], "gun-turret",
     [("graphics_set", "base_visualisation", "animation"), ("folded_animation",)]),
    ("nuclear reactor", "reactor", ["nuclear-reactor"], "nuclear-reactor", [("lower_layer_picture",), ("picture",)]),
]


def resolve(node, path):
    for key in path:
        if isinstance(node, list):
            node = node[0] if node else None
        if not isinstance(node, dict):
            return None
        node = node.get(key)
        if isinstance(node, dict) and "north" in node and "layers" not in node:
            node = node["north"]
    return node


def draw_like_game(proto, paths, size, ppt=64):
    """Shadows, then the sprites (tinted), then the additive glows."""
    canvas = np.zeros((size[1], size[0], 4), np.float32)
    canvas[..., :3] = (0.30, 0.29, 0.25)
    canvas[..., 3] = 1
    nodes = [resolve(proto, p) for p in paths]
    all_leaves = [leaf for node in nodes if node for leaf in leaves(node)]
    for stage in ("shadow", "normal", "glow"):
        for leaf in all_leaves:
            if leaf.get("draw_as_light"):
                continue
            kind = "shadow" if leaf.get("draw_as_shadow") else (
                "glow" if leaf.get("blend_mode") == "additive" else "normal")
            if kind != stage:
                continue
            img, shift = frame_image(leaf, ppt)
            if img is None:
                continue
            a = to_arr(img)
            tint = leaf.get("tint")
            if tint:
                t = [tint.get("r", 1), tint.get("g", 1), tint.get("b", 1)] if isinstance(tint, dict) else tint[:3]
                a[..., :3] *= np.array(t, np.float32)
            x0 = int(round(size[0] / 2 + shift[0] * ppt - img.size[0] / 2))
            y0 = int(round(size[1] * 0.58 + shift[1] * ppt - img.size[1] / 2))
            xa, ya = max(x0, 0), max(y0, 0)
            xb, yb = min(x0 + img.size[0], size[0]), min(y0 + img.size[1], size[1])
            if xa >= xb or ya >= yb:
                continue
            src = a[ya - y0:yb - y0, xa - x0:xb - x0]
            dst = canvas[ya:yb, xa:xb]
            if stage == "shadow":
                dst[..., :3] *= 1 - 0.5 * src[..., 3:4]
            elif stage == "glow":
                dst[..., :3] = np.clip(dst[..., :3] + src[..., :3] * src[..., 3:4], 0, 1)
            else:
                dst[..., :3] = dst[..., :3] * (1 - src[..., 3:4]) + src[..., :3] * src[..., 3:4]
    return to_img(canvas)


def make_tier_preview(path):
    with open(DUMP, encoding="utf-8") as f:
        dump = json.load(f)
    cell = (400, 430)
    sheet = Image.new("RGBA", (cell[0] * 6 + 150, cell[1] * len(TIER_PREVIEW) + 30), (36, 36, 40, 255))
    d = ImageDraw.Draw(sheet)
    for tier in range(1, 7):
        d.text((150 + (tier - 1) * cell[0] + cell[0] // 2 - 20, 8), "tier %d" % tier, fill=(230, 230, 230, 255))
    for row, (label, type_name, chain, line_id, paths) in enumerate(TIER_PREVIEW):
        y = 30 + row * cell[1]
        d.text((10, y + cell[1] // 2), label, fill=(230, 230, 230, 255))
        for tier in range(1, 7):
            name = chain[tier - 1] if tier <= len(chain) else "duo-stars-%s-%d" % (line_id, tier)
            proto = dump.get(type_name, {}).get(name)
            if not proto:
                continue
            img = draw_like_game(proto, paths, (cell[0] - 8, cell[1] - 8))
            sheet.alpha_composite(img, (150 + (tier - 1) * cell[0] + 4, y + 4))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sheet.save(path)
    print("tier preview:", path)


# --------------------------------------------------------------------- titans
# Behemoth icons with the titan look: luminance mapped from obsidian through
# dark ember to molten orange, like the in-game tint and glow.

# The worm keeps the base game's shape in the game, so its icon does too. The
# biter and the spitter have models of their own (see make_monster).
TITANS = {"titan-worm": "behemoth-worm"}
TITAN_PAL = [(0, (8, 5, 9)), (0.4, (36, 22, 28)), (0.65, (110, 34, 14)), (0.85, (235, 105, 20)), (1, (255, 215, 130))]


def make_titans():
    for name, base in TITANS.items():
        save(gradient_map(vanilla(f"base/graphics/icons/{base}.png"), TITAN_PAL, gamma=1.3),
             f"icons/duo-stars-{name}.png", name)
    for name, (sheet, frame, pose) in TITAN_MODELS.items():
        make_monster(name, *sheet, frame, pose, glow=True)


# The Colossus, cut out of its own attack sheet: facing the viewer, body
# lightened and a warm halo around it, so that it reads at 32 px. The Titan
# biter and spitter are made the same way, facing left like the base icons.

COLOSSUS_FRAME = (272, 316)      # of attack.png, see prototypes/creatures/beetle-golem.lua
COLOSSUS_POSE = (0, 8)           # frame, direction
# name: (folder, sheet), frame size (prototypes/creatures/), (frame, direction)
TITAN_MODELS = {
    "titan-biter": (("rhino-beetle", "run"), (170, 210), (0, 11)),
    "titan-spitter": (("worm-monster", "attack"), (240, 296), (0, 12)),
}


def make_colossus():
    make_monster("boss", "beetle-golem", "attack", COLOSSUS_FRAME, COLOSSUS_POSE)


def make_monster(name, model, sheet, frame, pose, glow=False):
    folder = os.path.join(OUT, "entity", model)
    w, h = frame
    x, y = pose[0] * w, pose[1] * h
    body = Image.open(os.path.join(folder, sheet + ".png")).convert("RGBA").crop((x, y, x + w, y + h))
    if glow:
        light = Image.open(os.path.join(folder, sheet + "-glow.png")).convert("RGB").crop((x, y, x + w, y + h))
        lit = np.asarray(body).astype(float)
        lit[..., :3] = np.clip(lit[..., :3] + np.asarray(light).astype(float), 0, 255)
        body = Image.fromarray(lit.astype("uint8"), "RGBA")
    box = body.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    body = body.crop(box)
    side = max(body.size) + 6
    canvas = Image.new("RGBA", (side, side))
    canvas.alpha_composite(body, ((side - body.width) // 2, (side - body.height) // 2))
    pixels = np.asarray(canvas).astype(float)
    light = pixels[..., :3].max(axis=2, keepdims=True) / 255
    pixels[..., :3] = np.clip(pixels[..., :3] * (1.5 - 0.35 * light) + np.array([14, 9, 12]), 0, 255)
    canvas = Image.fromarray(pixels.astype("uint8"), "RGBA")
    halo = Image.new("RGBA", canvas.size, (255, 110, 25, 0))
    halo.putalpha(canvas.getchannel("A").filter(ImageFilter.GaussianBlur(side / 28)).point(lambda a: int(a * 0.75)))
    halo.alpha_composite(canvas)
    save(halo.resize((64, 64), Image.LANCZOS), f"icons/duo-stars-{name}.png", name)


# The Titan nests, cut out of their own sheets (tools/creatures/nests.py), lights on.

NEST_SHEET = (8, 2)              # frames, variations of idle.png


def make_nests():
    for name in ("titan-biter-nest", "titan-spitter-nest"):
        folder = os.path.join(OUT, "entity", name)
        body = Image.open(os.path.join(folder, "idle.png")).convert("RGBA")
        frame = (0, 0, body.width // NEST_SHEET[0], body.height // NEST_SHEET[1])
        glow = np.asarray(Image.open(os.path.join(folder, "idle-glow.png")).convert("RGB").crop(frame)).astype(float)
        pixels = np.asarray(body.crop(frame)).astype(float)
        pixels[..., :3] = np.clip(pixels[..., :3] * 1.2 + glow, 0, 255)
        pixels[..., 3] = np.clip((pixels[..., 3] - 90) * 1.6, 0, 255)  # without the scorched ground
        icon = Image.fromarray(pixels.astype("uint8"), "RGBA")
        icon = icon.crop(icon.getchannel("A").point(lambda a: 255 if a > 200 else 0).getbbox())
        side = max(icon.size) + 4
        canvas = Image.new("RGBA", (side, side))
        canvas.alpha_composite(icon, ((side - icon.width) // 2, (side - icon.height) // 2))
        save(canvas.resize((64, 64), Image.LANCZOS), f"icons/duo-stars-{name}.png", name)


# --------------------------------------------------------------- repair tower
# A lattice tower on a concrete pad, a green repair emitter on top and a sign
# with a wrench beside it, drawn from a small wire model: x right, y towards
# the viewer, z up, in tiles. Entity sprites are 64 px per tile (scale 0.5).

TOWER_H = 3.6
STEEL = [(0, (34, 34, 38)), (0.5, (78, 76, 74)), (0.85, (132, 128, 120)), (1, (182, 178, 168))]
REPAIR_GREEN = (90, 235, 110)
TOWER_CANVAS = (192, 352, (84, 280))          # width, height, ground centre
TOWER_SHADOW_CANVAS = (448, 224, (96, 128))


def leg_offset(z):
    """Half width of the tower at height z: wide feet, curving to a thin top."""
    return 0.1 + 0.8 * (1 - z / TOWER_H) ** 2.4


def tower_segments():
    """(points, width in tiles, shade 0-1, depth) for every beam; depth sorts back to front."""
    segs = []
    zs = np.linspace(0, TOWER_H, 40)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        pts = [(sx * leg_offset(z), sy * leg_offset(z), z) for z in zs]
        segs.append((pts, 0.1 if sy > 0 else 0.085, 0.95 if sx < 0 else 0.6, sy))
    # faces: corner a, corner b, depth, shade (lit from the left)
    faces = [((-1, -1), (1, -1), -1, 0.4), ((-1, -1), (-1, 1), 0, 0.75),
             ((1, -1), (1, 1), 0, 0.5), ((-1, 1), (1, 1), 1, 0.85)]
    levels = [0.72, 1.0, 1.3, 1.62, 1.95, 2.25, 2.55, 2.85, 3.15, 3.4]

    def at(corner, z):
        return (corner[0] * leg_offset(z), corner[1] * leg_offset(z), z)

    for a, b, depth, shade in faces:
        for z0, z1 in zip(levels, levels[1:]):  # X bracing
            segs.append(([at(a, z0), at(b, z1)], 0.03, shade, depth))
            segs.append(([at(b, z0), at(a, z1)], 0.03, shade, depth))
            segs.append(([at(a, z1), at(b, z1)], 0.035, shade, depth))
        arch = []  # the arch keeps the base open
        for t in np.linspace(0, 1, 24):
            z = 0.12 + 0.5 * math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2))
            arch.append(((a[0] + (b[0] - a[0]) * t) * leg_offset(z), (a[1] + (b[1] - a[1]) * t) * leg_offset(z), z))
        segs.append((arch, 0.045, shade, depth))
        for z, w in ((0.72, 0.11), (1.62, 0.08), (2.85, 0.05)):  # decks and railings
            o = leg_offset(z) + 0.06
            segs.append(([(a[0] * o, a[1] * o, z), (b[0] * o, b[1] * o, z)], w, min(1, shade + 0.15), depth))
            segs.append(([(a[0] * o, a[1] * o, z + 0.09), (b[0] * o, b[1] * o, z + 0.09)], 0.018, min(1, shade + 0.1), depth))
    segs.append(([(0, 0, TOWER_H - 0.1), (0, 0, TOWER_H + 0.75)], 0.04, 0.9, 0.5))  # spire
    return segs


def project(p, origin, ppt, shadow=False):
    x, y, z = p
    if shadow:  # sun from the top left: shadows fall to the right
        return origin[0] + (x + z * 0.85) * ppt, origin[1] + (y + z * 0.22) * ppt
    return origin[0] + x * ppt, origin[1] + (y - z * 0.92) * ppt


def draw_wrench(d, cx, cy, size, color, background, angle=-0.785):
    """Open-end wrench centred on (cx, cy); the jaw is painted with `background`."""
    ca, sa = math.cos(angle), math.sin(angle)

    def rot(x, y):
        return cx + x * ca - y * sa, cy + x * sa + y * ca

    L, w, r = size * 0.42, size * 0.09, size * 0.2
    d.polygon([rot(-L, -w), rot(L * 0.55, -w), rot(L * 0.55, w), rot(-L, w)], fill=color)
    hx, hy = rot(L * 0.62, 0)
    d.ellipse((hx - r, hy - r, hx + r, hy + r), fill=color)
    tx, ty = rot(-L, 0)
    d.ellipse((tx - w * 1.6, ty - w * 1.6, tx + w * 1.6, ty + w * 1.6), fill=color)
    jaw = [rot(L * 0.62 + r * 0.15, -r * 0.42), rot(L * 0.62 + r * 1.3, -r * 0.42),
           rot(L * 0.62 + r * 1.3, r * 0.42), rot(L * 0.62 + r * 0.15, r * 0.42)]
    d.polygon(jaw, fill=background)


def repair_badge(size):
    """Green rounded plate with a white wrench."""
    S = size * 4
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=S * 0.22, fill=(20, 60, 28, 255))
    plate = (56, 170, 72, 255)
    d.rounded_rectangle((S * 0.06, S * 0.06, S * 0.94, S * 0.94), radius=S * 0.18, fill=plate)
    d.rounded_rectangle((S * 0.06, S * 0.06, S * 0.94, S * 0.5), radius=S * 0.18, fill=(78, 196, 92, 255))
    draw_wrench(d, S * 0.5, S * 0.5, S * 0.95, (245, 250, 245, 255), plate)
    return img.resize((size, size), Image.LANCZOS)


def render_tower(ppt, W, H, origin, shadow=False, sign=True, ss=4):
    """The tower (or its shadow) on a W x H canvas, ground centre at `origin`."""
    o, k = (origin[0] * ss, origin[1] * ss), ppt * ss
    img = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    black = (0, 0, 0, 255)

    def steel(t):
        return tuple(int(v * 255) for v in ramp(np.array(t), STEEL)) + (255,)

    def quad(points, fill):
        d.polygon([project(p, o, k) for p in points], fill=fill)

    if not shadow:  # a green guide ring and a stone plinth under each foot
        ring = [project((0.5 * math.cos(a), 0.5 * math.sin(a), 0), o, k) for a in np.linspace(0, 2 * math.pi, 48)]
        d.line(ring + [ring[0]], fill=(60, 150, 70, 255), width=int(0.04 * k))
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            fx, fy, f = sx * leg_offset(0), sy * leg_offset(0), 0.13
            quad(((fx - f, fy - f, 0.08), (fx + f, fy - f, 0.08), (fx + f, fy + f, 0.08), (fx - f, fy + f, 0.08)), (128, 124, 116, 255))
            quad(((fx - f, fy + f, 0.08), (fx + f, fy + f, 0.08), (fx + f, fy + f, 0), (fx - f, fy + f, 0)), (74, 72, 68, 255))
    for pts, width, shade, _ in sorted(tower_segments(), key=lambda seg: seg[3]):
        xy = [project(p, o, k, shadow) for p in pts]
        if shadow:
            d.line(xy, fill=black, width=max(1, int(width * k * 1.1)), joint="curve")
        else:  # dark outline, then the lit beam
            d.line(xy, fill=steel(shade * 0.55), width=max(1, int(width * k * 1.25)), joint="curve")
            d.line(xy, fill=steel(shade), width=max(1, int(width * k * 0.7)), joint="curve")
    ex, ey = project((0, 0, TOWER_H + 0.05), o, k, shadow)  # emitter
    er = 0.2 * k
    if shadow:
        d.ellipse((ex - er, ey - er * 0.7, ex + er, ey + er * 0.7), fill=black)
    else:
        d.ellipse((ex - er * 1.15, ey - er * 0.6, ex + er * 1.15, ey + er * 0.6), fill=steel(0.5))
        d.ellipse((ex - er * 0.75, ey - er * 1.2, ex + er * 0.75, ey + er * 0.2), fill=(40, 120, 52, 255))
        d.ellipse((ex - er * 0.5, ey - er * 1.0, ex + er * 0.3, ey - er * 0.3), fill=(150, 255, 160, 255))
    if sign:  # post and wrench sign in front of the right leg
        px, py = 0.98, 0.72
        d.line([project((px, py, 0), o, k, shadow), project((px, py, 0.62), o, k, shadow)],
               fill=black if shadow else steel(0.45), width=int(0.06 * k))
        sx, sy = project((px, py, 0.72), o, k, shadow)
        bs = int(0.5 * k)
        if shadow:
            d.polygon([(sx - bs * 0.2, sy - bs * 0.5), (sx + bs * 0.8, sy - bs * 0.4),
                       (sx + bs * 0.6, sy + bs * 0.4), (sx - bs * 0.4, sy + bs * 0.3)], fill=black)
        else:
            img.alpha_composite(repair_badge(bs), (int(sx - bs / 2), int(sy - bs / 2)))
    out = img.resize((W, H), Image.LANCZOS)
    if shadow:
        a = to_arr(out)
        a[..., :3] = 0
        a[..., 3] *= 0.9
        out = to_img(a).filter(ImageFilter.GaussianBlur(1.2))
    return out


def emitter_glow(frames=8, size=48):
    """Pulsing green glow for the emitter (drawn as glow), frames side by side."""
    strip = Image.new("RGBA", (size * frames, size), (0, 0, 0, 0))
    for f in range(frames):
        strength = 0.55 + 0.45 * math.sin(f / frames * 2 * math.pi)
        strip.alpha_composite(glow_blob(size, size / 2, size / 2, size * 0.42, REPAIR_GREEN, strength), (f * size, 0))
    return strip


def make_repair_tower():
    W, H, origin = TOWER_CANVAS
    save(render_tower(64, W, H, origin), "entity/repair-turret/repair-tower.png", "repair-tower")
    W, H, origin = TOWER_SHADOW_CANVAS
    save(render_tower(64, W, H, origin, shadow=True), "entity/repair-turret/repair-tower-shadow.png")
    save(emitter_glow(), "entity/repair-turret/repair-tower-glow.png")
    save(Image.new("RGBA", (1, 1), (0, 0, 0, 0)), "entity/repair-turret/empty.png")  # unused roboport doors
    icon = render_tower(62, 256, 256, (112, 244), sign=False)
    icon.alpha_composite(repair_badge(84), (168, 168))
    save(mipmaps(icon, 64), "icons/duo-stars-repair-turret.png", "repair-turret")


# ---------------------------------------------------------------- role badges

ROLES = {
    "valkyrie": (40, 168, 122),   # jade, like her armour
    "pilot": (52, 86, 190),       # night blue
}


def feather(cx, cy, length, width, angle, n=24):
    """Points of a pointed ellipse (a feather) rotated by `angle`."""
    pts = []
    for i in range(n):
        t = i / n * 2 * math.pi
        x, y = math.cos(t) * length / 2, math.sin(t) * width / 2 * abs(math.cos(t / 2)) ** 0.3
        pts.append((cx + x * math.cos(angle) - y * math.sin(angle), cy + x * math.sin(angle) + y * math.cos(angle)))
    return pts


def gear(d, cx, cy, r_out, r_in, teeth, color, hole, background):
    pts = []
    for i in range(teeth * 4):
        a = i / (teeth * 4) * 2 * math.pi
        r = r_out if (i % 4) in (1, 2) else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=color)
    d.ellipse((cx - hole, cy - hole, cx + hole, cy + hole), fill=background)


def role_emblem(role, S):
    """White emblem on a transparent canvas; cut-outs are transparent."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    white, clear, c = (250, 250, 250, 255), (0, 0, 0, 0), S / 2
    if role == "valkyrie":  # a pair of wings around a gold spear point
        for side in (-1, 1):
            for k, (length, angle) in enumerate(((0.33, -0.75), (0.29, -0.35), (0.23, 0.05))):
                ang = angle if side > 0 else math.pi - angle   # 0 points right (y grows downwards)
                rx, ry = c + side * S * 0.07, c - S * 0.06 + S * 0.06 * k
                fx, fy = rx + math.cos(ang) * S * length / 2, ry + math.sin(ang) * S * length / 2
                d.polygon(feather(fx, fy, S * length, S * 0.11, ang), fill=white)
        d.polygon([(c, c - S * 0.36), (c + S * 0.07, c - S * 0.12), (c, c + S * 0.34), (c - S * 0.07, c - S * 0.12)],
                  fill=(255, 214, 120, 255))
    elif role == "pilot":  # steering wheel
        R, w = S * 0.3, S * 0.07
        d.ellipse((c - R, c - R, c + R, c + R), outline=white, width=int(w))
        for a in (math.pi / 2, math.pi * 7 / 6, -math.pi / 6):
            d.line([(c, c), (c + R * 0.95 * math.cos(a), c + R * 0.95 * math.sin(a))], fill=white, width=int(w * 0.85))
        d.ellipse((c - S * 0.09, c - S * 0.09, c + S * 0.09, c + S * 0.09), fill=white)
        d.ellipse((c - S * 0.035, c - S * 0.035, c + S * 0.035, c + S * 0.035), fill=clear)
    return img


def role_badge(role, size=128):
    """Coloured disc in a metal ring, with the role emblem."""
    S = size * 4
    col = np.array(ROLES[role], np.float32) / 255.0
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    nx, ny = (xx - S / 2) / (S / 2), (yy - S / 2) / (S / 2)
    r = np.sqrt(nx * nx + ny * ny)
    ring = ramp(np.clip(0.5 - (nx + ny) * 0.35, 0, 1), [(0, (40, 40, 44)), (0.6, (120, 120, 126)), (1, (210, 210, 216))])
    disc = np.clip(col * np.clip(0.8 - (nx + ny) * 0.25 - r * 0.25, 0.25, 1.1)[..., None], 0, 1)
    a = np.zeros((S, S, 4), np.float32)
    a[..., :3] = np.where((r < 0.84)[..., None], disc, ring)
    a[..., 3] = np.clip((0.98 - r) * S * 0.5, 0, 1)
    img = to_img(a)
    emblem = role_emblem(role, S)
    sa = to_arr(emblem)
    sa[..., :3] = 0
    sa[..., 3] *= 0.5
    img.alpha_composite(to_img(sa).filter(ImageFilter.GaussianBlur(S * 0.015)), (int(S * 0.015), int(S * 0.025)))
    img.alpha_composite(emblem)
    return img.resize((size, size), Image.LANCZOS)


def make_roles():
    for role in ROLES:
        save(role_badge(role, 128), f"gui/role-{role}.png", "role " + role)


# ------------------------------------------------------------------- missions
# The mission banner: Duo emblem, animated orbit, stars, 9-slice
# buttons and panels for GUI styles, and small icons. Drawn at 4x, then
# reduced. 9-slice sheets put each state side by side in a square of
# 2 * corner + 1 pixels: Factorio stretches the middle row and column.

GOLD = (236, 190, 96)
STAR_BLUE = (120, 190, 255)
NIGHT = [(0, (8, 10, 24)), (0.55, (20, 26, 58)), (1, (44, 54, 108))]
SLICE = 16                    # corner size of buttons
SLICE_PANEL = 12              # corner size of panels


def supersample(S, draw):
    """Calls draw(img, k) on a 4x canvas and returns it reduced to S x S."""
    k = 4
    img = Image.new("RGBA", (S * k, S * k), (0, 0, 0, 0))
    draw(img, k)
    return img.resize((S, S), Image.LANCZOS)


def radial(S, cx, cy):
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    return xx - cx, yy - cy


def duo_stars(img, cx, cy, R, angle, glow=1.0):
    """The logo's two stars on a tilted orbit of radius R, at `angle`."""
    S = img.size[0]
    ring = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((cx - R, cy - R * 0.55, cx + R, cy + R * 0.55), outline=(255, 255, 255, 120), width=max(2, int(R * 0.035)))
    img.alpha_composite(ring.rotate(18, center=(cx, cy), resample=Image.BICUBIC))
    tilt = math.radians(-18)
    stars = []
    for a, r, col in ((angle, R * 0.5, GOLD), (angle + math.pi, R * 0.42, STAR_BLUE)):
        ex, ey = R * math.cos(a), R * 0.55 * math.sin(a)
        stars.append((cx + ex * math.cos(tilt) - ey * math.sin(tilt), cy + ex * math.sin(tilt) + ey * math.cos(tilt), r, col, ey))
    for x, y, r, col, _ in stars:
        img.alpha_composite(glow_blob(S, x, y, r * 2.2, col, 0.75 * glow))
    for x, y, r, col, _ in sorted(stars, key=lambda s: s[4]):  # far star first
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.polygon(star_polygon(x, y, r, r * 0.45), fill=col + (255,))
        light = tuple(min(255, int(v * 0.35 + 255 * 0.65)) for v in col)
        d.polygon(star_polygon(x - r * 0.06, y - r * 0.08, r * 0.55, r * 0.25), fill=light + (255,))
        img.alpha_composite(layer)


def starfield(a, density, seed, alpha=1.0):
    """Sprinkles soft stars onto an RGBA float array."""
    rng = np.random.default_rng(seed)
    H, W = a.shape[:2]
    for _ in range(int(W * H * density)):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        b = rng.random() ** 3 * alpha
        r = 1 + rng.random() * 1.5
        x0, x1, y0, y1 = int(max(0, x - 4)), int(min(W, x + 5)), int(max(0, y - 4)), int(min(H, y + 5))
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (r * r)) * b
        a[y0:y1, x0:x1, :3] = a[y0:y1, x0:x1, :3] * (1 - g[..., None]) + g[..., None]


def emblem(size=128, angle=0.6, alert=False):
    """Dark medallion in a gold ring with the Duo stars."""
    def draw(img, k):
        S = img.size[0]
        dx, dy = radial(S, S / 2, S / 2)
        r = np.sqrt(dx * dx + dy * dy) / (S / 2)
        nx, ny = dx / (S / 2), dy / (S / 2)
        a = np.zeros((S, S, 4), np.float32)
        a[..., :3] = ramp(np.clip(1 - r * 1.1 - ny * 0.2, 0, 1), NIGHT)
        starfield(a, 0.0006, 7, 0.8)
        light = np.clip(0.5 - (nx + ny) * 0.4, 0, 1)
        ring = ramp(light, [(0, (96, 64, 20)), (0.5, (200, 150, 60)), (0.8, GOLD), (1, (255, 240, 200))])
        if alert:
            ring = np.clip(ring * 1.15 + 0.08, 0, 1)
        a[..., :3] = np.where((r > 0.82)[..., None], ring, a[..., :3])
        a[..., :3] = np.where(((r > 0.78) & (r <= 0.82))[..., None], a[..., :3] * 0.4, a[..., :3])
        a[..., 3] = np.clip((0.96 - r) * S * 0.25, 0, 1)
        img.alpha_composite(to_img(a))
        if alert:
            halo = glow_blob(S, S / 2, S / 2, S * 0.62, (255, 170, 60), 0.0)
            ha = to_arr(halo)
            ha[..., 3] = np.clip(np.exp(-((r - 0.9) / 0.08) ** 2) * 0.9, 0, 1) * (r > 0.9)
            img.alpha_composite(to_img(ha))
        duo_stars(img, S / 2, S / 2 + S * 0.02, S * 0.25, angle, 1.3 if alert else 1.0)
    return supersample(size, draw)


def slice_tile(corner, top, bottom, border, highlight=0.3, radius=6, border_w=1.5, inner_shadow=False):
    """One 9-slice square: rounded body with a vertical gradient and border."""
    T = corner * 2 + 1
    def draw(img, k):
        S = img.size[0]
        yy = np.mgrid[0:S, 0:S][0].astype(np.float32) / (S - 1)
        a = np.zeros((S, S, 4), np.float32)
        a[..., :3] = ramp(yy, [(0, top), (1, bottom)])
        if inner_shadow:
            a[..., :3] *= (0.55 + 0.45 * np.clip(yy * 4, 0, 1))[..., None]
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=radius * k, fill=255)
        inner = Image.new("L", (S, S), 0)
        b = int(border_w * k)
        ImageDraw.Draw(inner).rounded_rectangle((b, b, S - 1 - b, S - 1 - b), radius=max(1, (radius - border_w) * k), fill=255)
        mi = np.asarray(inner).astype(np.float32) / 255
        a[..., :3] = a[..., :3] * mi[..., None] + (np.array(border, np.float32) / 255) * (1 - mi[..., None])
        if highlight:
            hl = np.exp(-((yy * S - (b + 1.5 * k)) / k) ** 2) * highlight * mi
            a[..., :3] += hl[..., None]
        a[..., 3] = np.asarray(mask).astype(np.float32) / 255
        img.alpha_composite(to_img(a))
    return supersample(T, draw)


def slice_sheet(tiles):
    T = tiles[0].size[0]
    sheet = Image.new("RGBA", (T * len(tiles), T), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        sheet.alpha_composite(t, (i * T, 0))
    return sheet


def shade(col, f):
    return tuple(int(min(255, max(0, v * f))) for v in col)


def button_states(top, bottom, border):
    """Default, hovered, clicked and disabled 9-slice tiles."""
    grey = lambda c: (int(luminance(np.array(c, np.float32)) * 0.8),) * 3
    return [
        slice_tile(SLICE, top, bottom, border),
        slice_tile(SLICE, shade(top, 1.2), shade(bottom, 1.2), shade(border, 1.15), highlight=0.45),
        slice_tile(SLICE, shade(bottom, 0.9), shade(top, 0.8), border, highlight=0),
        slice_tile(SLICE, grey(top), grey(bottom), grey(border), highlight=0.1),
    ]


def level_star(size=64, lit=True):
    """A difficulty star of the mission banner: gold and glowing, or dull."""
    def draw(img, k):
        S = img.size[0]
        u, c0 = S / 100, S / 2
        if lit:
            img.alpha_composite(glow_blob(S, c0, c0, S * 0.46, (255, 170, 40), 0.5))
        rim, body, light = ((120, 74, 10), (255, 200, 66), (255, 240, 176)) if lit else ((20, 22, 40), (62, 67, 102), (84, 90, 128))
        d = ImageDraw.Draw(img)
        d.polygon(star_polygon(c0, c0 + 3 * u, 45 * u, 21 * u), fill=rim + (255,))
        d.polygon(star_polygon(c0, c0 + 3 * u, 38 * u, 17.5 * u), fill=body + (255,))
        d.polygon(star_polygon(c0 - 3 * u, c0 - 1 * u, 22 * u, 10 * u), fill=light + (255,))
    return supersample(size, draw)


def disc_icon(size, col, symbol):
    """Round icon with a white symbol: check, cross, hourglass or clock."""
    def draw(img, k):
        S = img.size[0]
        dx, dy = radial(S, S / 2, S / 2)
        r = np.sqrt(dx * dx + dy * dy) / (S / 2)
        a = np.zeros((S, S, 4), np.float32)
        c = np.array(col, np.float32) / 255
        a[..., :3] = c * np.clip(1.05 - (dx + dy) / S * 0.6, 0.6, 1.2)[..., None]
        a[..., :3] = np.where((r > 0.86)[..., None], np.clip(c * 0.55, 0, 1), a[..., :3])
        a[..., 3] = np.clip((0.97 - r) * S * 0.3, 0, 1)
        img.alpha_composite(to_img(a))
        d = ImageDraw.Draw(img)
        w, c0, u = (255, 255, 255, 255), S / 2, S / 100
        if symbol == "check":
            d.line([(c0 - 24 * u, c0 + 2 * u), (c0 - 6 * u, c0 + 20 * u), (c0 + 26 * u, c0 - 18 * u)], fill=w, width=int(12 * u), joint="curve")
        elif symbol == "cross":
            for s in (1, -1):
                d.line([(c0 - 20 * u, c0 - 20 * s * u), (c0 + 20 * u, c0 + 20 * s * u)], fill=w, width=int(12 * u))
        elif symbol == "hourglass":
            d.polygon([(c0 - 20 * u, c0 - 28 * u), (c0 + 20 * u, c0 - 28 * u), (c0, c0)], fill=w)
            d.polygon([(c0 - 20 * u, c0 + 28 * u), (c0 + 20 * u, c0 + 28 * u), (c0, c0)], fill=w)
    return supersample(size, draw)


def stopwatch(size=64):
    def draw(img, k):
        S = img.size[0]
        d = ImageDraw.Draw(img)
        c, u = S / 2, S / 100
        cy = c + 6 * u
        d.rounded_rectangle((c - 9 * u, c - 46 * u, c + 9 * u, c - 34 * u), radius=3 * u, fill=(200, 205, 215, 255))
        d.line([(c + 30 * u, cy - 34 * u), (c + 36 * u, cy - 40 * u)], fill=(200, 205, 215, 255), width=int(8 * u))
        d.ellipse((c - 40 * u, cy - 40 * u, c + 40 * u, cy + 40 * u), fill=(170, 176, 190, 255))
        d.ellipse((c - 33 * u, cy - 33 * u, c + 33 * u, cy + 33 * u), fill=(244, 246, 250, 255))
        d.pieslice((c - 33 * u, cy - 33 * u, c + 33 * u, cy + 33 * u), -90, 30, fill=STAR_BLUE + (140,))
        for i in range(12):
            a = i * math.pi / 6
            r0 = 26 if i % 3 else 22
            d.line([(c + r0 * u * math.cos(a), cy + r0 * u * math.sin(a)), (c + 30 * u * math.cos(a), cy + 30 * u * math.sin(a))],
                   fill=(60, 64, 80, 255), width=int(3 * u))
        d.line([(c, cy), (c + 22 * u * math.cos(math.radians(30)), cy + 22 * u * math.sin(math.radians(30)))], fill=(30, 90, 190, 255), width=int(6 * u))
        d.ellipse((c - 5 * u, cy - 5 * u, c + 5 * u, cy + 5 * u), fill=(30, 90, 190, 255))
    return supersample(size, draw)


def oil_deposit(size=128):
    """A glossy oil pool on dark ground, a drop and sparkles above it."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        ground = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(ground).ellipse((8 * u, 58 * u, 92 * u, 92 * u), fill=(74, 58, 40, 255))
        img.alpha_composite(ground.filter(ImageFilter.GaussianBlur(2 * u)))
        dx, dy = radial(S, 50 * u, 74 * u)
        e = np.sqrt((dx / (34 * u)) ** 2 + (dy / (12 * u)) ** 2)
        a = np.zeros((S, S, 4), np.float32)
        hue = (np.arctan2(dy, dx) / (2 * math.pi) + 0.5 + dx / S) % 1
        sheen = hsv_to_rgb(hue, np.full_like(hue, 0.6), np.full_like(hue, 1.0))
        a[..., :3] = 0.05 + sheen * np.exp(-((e - 0.6) / 0.18) ** 2)[..., None] * 0.35
        a[..., 3] = np.clip((1 - e) * 12, 0, 1)
        img.alpha_composite(to_img(a))
        d = ImageDraw.Draw(img)
        cx, top, r = 50 * u, 12 * u, 17 * u
        for grow, col in ((2.5 * u, (150, 160, 190, 255)), (0, (24, 24, 32, 255))):  # light rim, then the drop
            d.polygon([(cx, top - grow * 1.6), (cx - r * 0.95 - grow, 38 * u), (cx + r * 0.95 + grow, 38 * u)], fill=col)
            d.ellipse((cx - r - grow, 30 * u - grow, cx + r + grow, 30 * u + 2 * r + grow), fill=col)
        d.ellipse((cx - r * 0.6, 36 * u, cx - r * 0.1, 48 * u), fill=(255, 255, 255, 210))
        d.ellipse((cx + r * 0.25, 52 * u, cx + r * 0.6, 58 * u), fill=(120, 140, 200, 160))
        for sx, sy, s in ((22, 30, 7), (80, 22, 9), (74, 48, 5)):
            d.polygon(star_polygon(sx * u, sy * u, s * u, s * u * 0.22, n=4, rot=0), fill=GOLD + (255,))
    return supersample(size, draw)


def reward_disc(img, k, col):
    """Soft coloured glow behind a reward illustration."""
    S = img.size[0]
    img.alpha_composite(glow_blob(S, S / 2, S / 2, S * 0.42, col, 0.55))


def double_production(size=128):
    """Two gears turning together, with a rising x2 arrow."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, GOLD)
        d = ImageDraw.Draw(img)
        clear = (0, 0, 0, 0)
        gear(d, 38 * u, 58 * u, 26 * u, 20 * u, 10, (214, 168, 70, 255), 8 * u, clear)
        gear(d, 66 * u, 36 * u, 19 * u, 14 * u, 8, (246, 214, 130, 255), 6 * u, clear)
        d.polygon([(66 * u, 60 * u), (90 * u, 60 * u), (90 * u, 86 * u), (82 * u, 78 * u), (64 * u, 96 * u), (56 * u, 88 * u), (74 * u, 70 * u)],
                  fill=(120, 230, 120, 255))
    return supersample(size, draw)


def free_power(size=128):
    """A lightning bolt in a glowing ring."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, (110, 200, 255))
        d = ImageDraw.Draw(img)
        d.ellipse((14 * u, 14 * u, 86 * u, 86 * u), outline=(150, 210, 255, 255), width=int(5 * u))
        bolt = [(56 * u, 12 * u), (28 * u, 56 * u), (48 * u, 56 * u), (40 * u, 90 * u), (74 * u, 42 * u), (53 * u, 42 * u), (64 * u, 12 * u)]
        d.polygon([(x + 2 * u, y + 2 * u) for x, y in bolt], fill=(30, 60, 110, 160))
        d.polygon(bolt, fill=(255, 226, 90, 255))
        d.polygon([(56 * u, 16 * u), (34 * u, 52 * u), (44 * u, 52 * u), (58 * u, 20 * u)], fill=(255, 250, 210, 255))
    return supersample(size, draw)


def tier_turret(size=128):
    """A turret head on a base, crowned with six tier stars."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, (176, 128, 255))
        d = ImageDraw.Draw(img)
        d.polygon([(22 * u, 88 * u), (78 * u, 88 * u), (70 * u, 70 * u), (30 * u, 70 * u)], fill=(92, 96, 112, 255))
        d.rectangle((30 * u, 66 * u, 70 * u, 72 * u), fill=(140, 146, 162, 255))
        d.pieslice((28 * u, 40 * u, 72 * u, 84 * u), 180, 360, fill=(170, 176, 196, 255))
        d.pieslice((34 * u, 46 * u, 66 * u, 78 * u), 200, 260, fill=(220, 226, 240, 255))
        d.line([(58 * u, 52 * u), (84 * u, 34 * u)], fill=(120, 126, 146, 255), width=int(9 * u))
        d.ellipse((80 * u, 28 * u, 92 * u, 40 * u), fill=(200, 160, 255, 255))
        for i in range(6):
            x = 20 * u + i * 12 * u
            d.polygon(star_polygon(x, 16 * u, 5.5 * u, 2.4 * u), fill=GOLD + (255,))
    return supersample(size, draw)


def plus_badge(d, u, x, y, r=15):
    """Green round badge with a white plus: a reward kept for good."""
    d.ellipse(((x - r) * u, (y - r) * u, (x + r) * u, (y + r) * u), fill=(26, 82, 38, 255))
    d.ellipse(((x - r + 2.5) * u, (y - r + 2.5) * u, (x + r - 2.5) * u, (y + r - 2.5) * u), fill=(84, 196, 92, 255))
    for w, h in ((r * 0.62, r * 0.2), (r * 0.2, r * 0.62)):
        d.rectangle(((x - w) * u, (y - h) * u, (x + w) * u, (y + h) * u), fill=(255, 255, 255, 255))


def more_reach(size=128):
    """A player seen from above, the reach growing around them."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, (80, 220, 200))
        d = ImageDraw.Draw(img)
        d.ellipse((30 * u, 30 * u, 70 * u, 70 * u), fill=(28, 92, 92, 255), outline=(120, 220, 208, 255), width=int(3 * u))
        for i in range(16):
            a = i * 22.5
            d.arc((9 * u, 9 * u, 91 * u, 91 * u), a, a + 13, fill=(166, 246, 232, 255), width=int(4.5 * u))
        for i in range(4):
            a = math.radians(45 + 90 * i)
            x, y, nx, ny = 50 + 37 * math.cos(a), 50 + 37 * math.sin(a), -math.sin(a), math.cos(a)
            bx, by = 50 + 28 * math.cos(a), 50 + 28 * math.sin(a)
            d.polygon([(x * u, y * u), ((bx + 8 * nx) * u, (by + 8 * ny) * u), ((bx - 8 * nx) * u, (by - 8 * ny) * u)], fill=GOLD + (255,))
        d.ellipse((38 * u, 44 * u, 62 * u, 60 * u), fill=(206, 122, 48, 255))   # shoulders
        d.ellipse((42 * u, 41 * u, 58 * u, 57 * u), fill=(250, 214, 160, 255))  # head
    return supersample(size, draw)


def more_slots(size=128):
    """A backpack with a plus."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, (230, 160, 80))
        d = ImageDraw.Draw(img)
        dark, body, light = (74, 44, 22, 255), (172, 108, 54, 255), (208, 146, 82, 255)
        d.arc((36 * u, 6 * u, 64 * u, 34 * u), 180, 360, fill=dark, width=int(6 * u))
        for x in (12, 76):
            d.rounded_rectangle((x * u, 52 * u, (x + 12) * u, 80 * u), radius=5 * u, fill=dark)
        d.rounded_rectangle((20 * u, 18 * u, 80 * u, 90 * u), radius=15 * u, fill=dark)
        d.rounded_rectangle((23 * u, 21 * u, 77 * u, 87 * u), radius=12 * u, fill=body)
        d.rounded_rectangle((23 * u, 21 * u, 77 * u, 50 * u), radius=12 * u, fill=light)
        d.rounded_rectangle((31 * u, 58 * u, 69 * u, 81 * u), radius=5 * u, fill=light, outline=dark, width=int(2.5 * u))
        for x in (35, 59):
            d.rectangle((x * u, 42 * u, (x + 6) * u, 62 * u), fill=dark)
            d.rectangle(((x - 1) * u, 50 * u, (x + 7) * u, 56 * u), fill=GOLD + (255,))
        plus_badge(d, u, 79, 79)
    return supersample(size, draw)


def more_health(size=128):
    """A glossy heart with a plus."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, (255, 90, 90))
        d = ImageDraw.Draw(img)
        def heart(grow, col):
            points = []
            for i in range(120):
                t = i / 120 * 2 * math.pi
                x = 16 * math.sin(t) ** 3
                y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
                points.append(((50 + x * grow) * u, (47 - y * grow) * u))
            d.polygon(points, fill=col)
        heart(2.45, (96, 14, 24, 255))
        heart(2.2, (222, 48, 58, 255))
        d.ellipse((24 * u, 26 * u, 40 * u, 40 * u), fill=(255, 170, 168, 255))
        plus_badge(d, u, 79, 79)
    return supersample(size, draw)


def faster_crafting(size=128):
    """A hammer over a gear."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, GOLD)
        d = ImageDraw.Draw(img)
        gear(d, 40 * u, 62 * u, 30 * u, 23 * u, 10, (150, 158, 176, 255), 9 * u, (0, 0, 0, 0))
        tool = Image.new("RGBA", img.size, (0, 0, 0, 0))
        t = ImageDraw.Draw(tool)
        t.rounded_rectangle((45 * u, 30 * u, 55 * u, 92 * u), radius=4 * u, fill=(84, 50, 24, 255))
        t.rounded_rectangle((47 * u, 32 * u, 52 * u, 90 * u), radius=2 * u, fill=(186, 122, 64, 255))
        t.rounded_rectangle((25 * u, 10 * u, 75 * u, 34 * u), radius=5 * u, fill=(58, 64, 82, 255))
        t.rounded_rectangle((28 * u, 13 * u, 72 * u, 31 * u), radius=3 * u, fill=(206, 212, 226, 255))
        t.rectangle((28 * u, 23 * u, 72 * u, 31 * u), fill=(150, 158, 178, 255))
        img.alpha_composite(tool.rotate(-38, center=(50 * u, 50 * u), resample=Image.BICUBIC))
        plus_badge(ImageDraw.Draw(img), u, 79, 79)
    return supersample(size, draw)


def faster_running(size=128):
    """A boot leaving speed lines."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, (110, 200, 255))
        d = ImageDraw.Draw(img)
        for x0, x1, y in ((6, 30, 34), (2, 26, 50), (8, 26, 66)):
            d.line([(x0 * u, y * u), (x1 * u, y * u)], fill=(170, 222, 255, 255), width=int(5 * u))
        dark, body = (66, 38, 20, 255), (196, 118, 54, 255)
        boot = [(36, 14), (62, 14), (63, 46), (82, 56), (92, 66), (92, 76), (34, 76), (36, 50)]
        d.polygon([(x * u, y * u) for x, y in boot], fill=dark)
        d.line([(x * u, y * u) for x, y in boot + boot[:1]], fill=dark, width=int(5 * u), joint="curve")
        inner = [(38, 18), (59, 18), (60, 48), (80, 59), (89, 68), (89, 73), (37, 73), (39, 50)]
        d.polygon([(x * u, y * u) for x, y in inner], fill=body)
        d.rectangle((36 * u, 15 * u, 62 * u, 25 * u), fill=(236, 190, 120, 255))
        d.rounded_rectangle((31 * u, 75 * u, 95 * u, 85 * u), radius=3 * u, fill=(44, 46, 58, 255))
        for i in range(3):
            d.line([(52 * u, (34 + i * 8) * u), (63 * u, (37 + i * 8) * u)], fill=(250, 230, 200, 255), width=int(3 * u))
    return supersample(size, draw)


def faster_robots(size=128):
    """A flying robot seen from the front, leaving speed lines."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, (110, 200, 255))
        d = ImageDraw.Draw(img)
        for x0, x1, y in ((3, 25, 38), (1, 20, 52), (5, 27, 66)):
            d.line([(x0 * u, y * u), (x1 * u, y * u)], fill=(170, 222, 255, 255), width=int(5 * u))
        dark, steel, light = (40, 46, 62, 255), (150, 158, 178, 255), (222, 228, 240, 255)
        for x in (40, 82):  # rotors on their arms
            d.line([(x * u, 30 * u), (61 * u, 50 * u)], fill=dark, width=int(7 * u))
            d.ellipse(((x - 17) * u, 20 * u, (x + 17) * u, 31 * u), fill=(190, 226, 255, 150), outline=light, width=int(1.8 * u))
            d.ellipse(((x - 4) * u, 21 * u, (x + 4) * u, 30 * u), fill=dark)
        d.ellipse((37 * u, 36 * u, 85 * u, 80 * u), fill=dark)
        d.ellipse((40 * u, 39 * u, 82 * u, 77 * u), fill=steel)
        d.pieslice((40 * u, 39 * u, 82 * u, 77 * u), 180, 360, fill=GOLD + (255,))
        d.rectangle((40 * u, 55 * u, 82 * u, 60 * u), fill=dark)
        d.ellipse((51 * u, 47 * u, 71 * u, 67 * u), fill=dark)
        d.ellipse((54 * u, 50 * u, 68 * u, 64 * u), fill=(90, 200, 255, 255))
        d.ellipse((57 * u, 52 * u, 62 * u, 57 * u), fill=(255, 255, 255, 255))
        for x0, x1 in ((48, 43), (74, 79)):
            d.line([(x0 * u, 75 * u), (x1 * u, 92 * u)], fill=dark, width=int(5 * u))
    return supersample(size, draw)


def quality_item(size=128):
    """A cut gem over three pips, in the colours of rare, epic and legendary."""
    def draw(img, k):
        S = img.size[0]
        u = S / 100
        reward_disc(img, k, (255, 160, 60))
        d = ImageDraw.Draw(img)
        def shape(points, col):
            d.polygon([(x * u, y * u) for x, y in points], fill=col)
        shape([(27, 9), (73, 9), (91, 30), (50, 75), (9, 30)], (96, 44, 8, 255))
        shape([(29, 12), (71, 12), (87, 30), (50, 71), (13, 30)], (255, 150, 40, 255))
        shape([(29, 12), (71, 12), (62, 30), (38, 30)], (255, 214, 130, 255))
        shape([(29, 12), (38, 30), (13, 30)], (255, 184, 84, 255))
        shape([(71, 12), (87, 30), (62, 30)], (240, 128, 30, 255))
        shape([(13, 30), (38, 30), (50, 71)], (236, 122, 24, 255))
        shape([(62, 30), (87, 30), (50, 71)], (190, 84, 12, 255))
        for x, col in ((26, (74, 163, 255)), (50, (197, 101, 255)), (74, (255, 154, 46))):
            d.ellipse(((x - 9) * u, 79 * u, (x + 9) * u, 97 * u), fill=(20, 22, 36, 255))
            d.ellipse(((x - 6.5) * u, 81.5 * u, (x + 6.5) * u, 94.5 * u), fill=col + (255,))
    return supersample(size, draw)


def make_missions():
    save(emblem(128), "gui/mission-emblem.png", "mission emblem")
    save(emblem(128, alert=True), "gui/mission-emblem-alert.png", "mission alert")
    frames = [emblem(64, angle=0.6 + i * math.pi / 4) for i in range(8)]
    save(slice_sheet(frames), "gui/mission-orbit.png", "orbit frames")
    save(level_star(64), "gui/mission-star.png", "star")
    save(level_star(64, lit=False), "gui/mission-star-off.png", "star off")
    save(slice_sheet(button_states((96, 196, 92), (34, 104, 46), GOLD)
                     + button_states((110, 116, 130), (52, 56, 66), (168, 174, 188))), "gui/mission-buttons.png", "buttons")
    save(slice_sheet([
        slice_tile(SLICE_PANEL, (14, 16, 28), (30, 34, 56), GOLD, highlight=0, border_w=2, inner_shadow=True),
        slice_tile(SLICE_PANEL, (70, 40, 110), (34, 20, 60), (176, 128, 255), highlight=0.2, border_w=1.5),
        slice_tile(SLICE_PANEL, (24, 28, 50), (12, 14, 28), (200, 154, 74), highlight=0.12, border_w=2),
        slice_tile(SLICE_PANEL, (24, 50, 40), (12, 28, 22), (95, 196, 107), highlight=0.15, border_w=2),
    ]), "gui/mission-panels.png", "panels")
    save(stopwatch(64), "gui/mission-clock.png", "clock")
    save(oil_deposit(128), "gui/reward-deposit.png", "reward deposit")
    save(double_production(128), "gui/reward-production.png", "reward production")
    save(free_power(128), "gui/reward-power.png", "reward power")
    save(tier_turret(128), "gui/reward-turret.png", "reward turret")
    save(more_reach(128), "gui/reward-reach.png", "reward reach")
    save(more_slots(128), "gui/reward-slots.png", "reward slots")
    save(more_health(128), "gui/reward-health.png", "reward health")
    save(faster_crafting(128), "gui/reward-crafting.png", "reward crafting")
    save(faster_running(128), "gui/reward-running.png", "reward running")
    save(faster_robots(128), "gui/reward-robots.png", "reward robots")
    save(quality_item(128), "gui/reward-quality.png", "reward quality")
    save(disc_icon(32, (60, 170, 80), "check"), "gui/vote-ready.png", "vote ready")
    save(disc_icon(32, (200, 140, 40), "hourglass"), "gui/vote-waiting.png", "vote waiting")
    save(disc_icon(32, (110, 116, 130), "cross"), "gui/vote-ignore.png", "vote ignore")


# ------------------------------------------------------------------- preview

def make_preview(path):
    cell = 140
    cols = 8
    rows = (len(PREVIEW) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell * 2, rows * (cell + 16)), (46, 46, 50, 255))
    d = ImageDraw.Draw(sheet)
    for i, (label, img) in enumerate(PREVIEW):
        img = img.convert("RGBA")
        x, y = (i % cols) * cell * 2, (i // cols) * (cell + 16)
        if img.size[0] == img.size[1] * 120 // 64 and img.size[1] in (64, 256):
            img = first_mip(img)
        if img.size[0] == img.size[1]:
            img = img.resize((128, 128), Image.LANCZOS)
            sheet.alpha_composite(img, (x + 6, y + 4))
            sheet.alpha_composite(img.resize((64, 64), Image.LANCZOS), (x + 150, y + 36))
        else:
            sheet.alpha_composite(img, (x + 6, y + 30))
        d.text((x + 6, y + cell), label.replace("duo-stars-", ""), fill=(230, 230, 230, 255))
    sheet.save(path)


def main():
    global DATA
    ap = argparse.ArgumentParser()
    ap.add_argument("--factorio", default=DEFAULT_DATA, help="Factorio data folder")
    ap.add_argument("--preview", help="write a contact sheet of the generated icons")
    ap.add_argument("--tier-preview", help="draw a few families at tiers 1 to 6 as the game does")
    ap.add_argument("--only", choices=["missions", "tiers", "satellites", "icons", "ores", "roles", "nests", "titans"],
                    help="build one group only (missions and nests need no Factorio data)")
    args = ap.parse_args()
    DATA = args.factorio
    if args.only == "missions":
        make_missions()
        make_colossus()
        if args.preview:
            make_preview(args.preview)
        print("graphics written to", OUT)
        return
    if args.only == "nests":
        make_nests()
        print("graphics written to", OUT)
        return
    if not os.path.isdir(os.path.join(DATA, "base", "graphics")):
        sys.exit("Factorio data folder not found: " + DATA)
    if args.only == "titans":
        make_titans()
        print("graphics written to", OUT)
        return
    if args.only == "ores":
        make_ores()
        if args.preview:
            make_preview(args.preview)
        print("graphics written to", OUT)
        return
    if args.only == "icons":
        make_mapped_icons()
        if args.preview:
            make_preview(args.preview)
        print("graphics written to", OUT)
        return
    if args.only == "satellites":
        make_satellite_graphics()
        if args.preview:
            make_preview(args.preview)
        print("graphics written to", OUT)
        return
    if args.only == "roles":
        make_roles()
        print("graphics written to", OUT)
        return
    if args.only == "tiers":
        make_tiers()
        if args.tier_preview:
            make_tier_preview(args.tier_preview)
        if args.preview:
            make_preview(args.preview)
        print("graphics written to", OUT)
        return
    make_ores()
    make_mapped_icons()
    make_procedural_icons()
    make_satellites()
    make_satellite_silos()
    make_titans()
    make_colossus()
    make_nests()
    make_repair_tower()
    make_roles()
    make_missions()
    make_tiers()
    if args.preview:
        make_preview(args.preview)
    print("graphics written to", OUT)


if __name__ == "__main__":
    main()
