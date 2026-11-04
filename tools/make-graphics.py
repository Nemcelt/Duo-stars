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
Usage:  python tools/make-graphics.py [--factorio <data folder>] [--preview out.png] [--only missions|tiers|satellites|icons|ores]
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
    "gas":       [(0, (24, 34, 10)), (0.45, (110, 150, 50)), (0.8, (190, 220, 110)), (1, (245, 255, 210))],
    "brine":     [(0, (8, 32, 34)), (0.45, (40, 126, 120)), (0.8, (130, 206, 190)), (1, (236, 255, 250))],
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
    # Nauvis petrochemistry (prototypes/petrochemistry): one colour per fluid.
    "drygas":    [(0, (20, 24, 32)), (0.45, (110, 122, 140)), (0.8, (186, 196, 212)), (1, (240, 244, 250))],
    "ngl":       [(0, (40, 18, 6)), (0.45, (170, 90, 40)), (0.8, (240, 168, 100)), (1, (255, 236, 210))],
    "ethylene":  [(0, (30, 14, 36)), (0.45, (150, 90, 160)), (0.8, (222, 170, 226)), (1, (252, 236, 252))],
    "chlorine":  [(0, (40, 36, 2)), (0.45, (196, 184, 30)), (0.8, (244, 236, 110)), (1, (255, 255, 220))],
    "soda":      [(0, (46, 40, 56)), (0.45, (170, 160, 190)), (0.8, (226, 220, 240)), (1, (255, 255, 255))],
    "oxygen":    [(0, (6, 24, 50)), (0.45, (50, 130, 220)), (0.8, (140, 200, 255)), (1, (236, 248, 255))],
    "nitrogen":  [(0, (12, 8, 40)), (0.45, (80, 70, 200)), (0.8, (160, 150, 245)), (1, (236, 234, 255))],
    "nitric":    [(0, (40, 14, 2)), (0.45, (200, 100, 20)), (0.8, (250, 170, 70)), (1, (255, 240, 200))],
    "silane":    [(0, (14, 30, 34)), (0.45, (100, 160, 170)), (0.8, (180, 226, 230)), (1, (244, 255, 255))],
    "glycol":    [(0, (4, 30, 6)), (0.45, (50, 190, 60)), (0.8, (140, 240, 130)), (1, (235, 255, 230))],
    "hotglycol": [(0, (40, 6, 2)), (0.45, (200, 60, 30)), (0.8, (250, 140, 80)), (1, (255, 230, 200))],
    "pvc":       [(0, (30, 32, 36)), (0.45, (130, 136, 146)), (0.8, (200, 206, 214)), (1, (248, 250, 252))],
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
    "duo-stars-lead-plate": ("lead", "base/graphics/icons/iron-plate.png", 1.0),
    "duo-stars-tin-plate": ("tin", "space-age/graphics/icons/holmium-plate.png", 1.0),
    "duo-stars-solder": ("solder", "base/graphics/icons/copper-cable.png", 1.0),
    "duo-stars-silicon": ("silicon", "space-age/graphics/icons/carbon.png", 1.3),
    "duo-stars-salt": ("salt", "space-age/graphics/icons/calcite.png", 0.8),
    "duo-stars-natural-gas": ("gas", "base/graphics/icons/fluid/petroleum-gas.png", 1.0),
    "duo-stars-brine": ("brine", "base/graphics/icons/fluid/water.png", 1.0),
    "duo-stars-titanium-plate": ("titanium", "space-age/graphics/icons/tungsten-plate.png", 1.0),
    "duo-stars-cryonite-crystal": ("cryonite", "base/graphics/icons/uranium-235.png", 0.9),
    # Nauvis petrochemistry: gases from the petroleum gas icon, liquids from water.
    "duo-stars-dry-gas": ("drygas", "base/graphics/icons/fluid/petroleum-gas.png", 1.0),
    "duo-stars-ngl": ("ngl", "base/graphics/icons/fluid/light-oil.png", 1.0),
    "duo-stars-ethylene": ("ethylene", "base/graphics/icons/fluid/petroleum-gas.png", 1.0),
    "duo-stars-chlorine": ("chlorine", "base/graphics/icons/fluid/petroleum-gas.png", 1.0),
    "duo-stars-caustic-soda": ("soda", "base/graphics/icons/fluid/water.png", 0.9),
    "duo-stars-oxygen": ("oxygen", "base/graphics/icons/fluid/petroleum-gas.png", 1.0),
    "duo-stars-nitrogen": ("nitrogen", "base/graphics/icons/fluid/petroleum-gas.png", 1.0),
    "duo-stars-nitric-acid": ("nitric", "base/graphics/icons/fluid/sulfuric-acid.png", 1.0),
    "duo-stars-silane": ("silane", "base/graphics/icons/fluid/petroleum-gas.png", 1.1),
    "duo-stars-glycol": ("glycol", "base/graphics/icons/fluid/water.png", 1.0),
    "duo-stars-hot-glycol": ("hotglycol", "base/graphics/icons/fluid/water.png", 1.0),
    "duo-stars-pvc": ("pvc", "base/graphics/icons/plastic-bar.png", 1.0),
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
               5: (0.75, 0.40, 1.00), 6: (1.00, 0.82, 0.35)}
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
    make_material_kits()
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
    make_material_anchors(json.loads(text))


# ------------------------------------------------------------ tier materials
# On top of the paint, a generated tier shows what it is made of: small parts
# drawn over the building by lib/graphics.lua (graphics.material_tier). One kit
# per footprint class and tier, shared by every family:
#   tiers/materials/<kit>-<tier>.png: three cells side by side, the parts of
#     the front-left corner, the front-right corner and the top;
#   tiers/materials/<kit>-<tier>-glow.png: their additive light (tiers 5, 6);
#   icons/tier-material-<tier>.png: the mark in the corner of tier icons.
# Parts are modelled as height fields and lit like the 3D art (light from the
# top left), drawn at 4x then reduced. Where each part sits is read from the
# sprite itself (the solid spot of the body nearest each corner) and written
# to prototypes/tiers/material-anchors.lua; sprites missing there (planet
# add-ons) fall back to the selection box.

# Same values as graphics.material_kits in lib/graphics.lua: cell size and
# the footprint of the corner and top parts, in sprite pixels (64 per tile).
MATERIAL_KITS = {
    "small": {"cell": 48, "corner": (21, 33), "top": (33, 16), "unit": 0.75},
    "medium": {"cell": 64, "corner": (28, 44), "top": (44, 22), "unit": 1.0},
    "large": {"cell": 88, "corner": (38, 60), "top": (60, 30), "unit": 1.36},
}
MATERIAL_TIERS = (2, 3, 4, 5, 6)
MATERIAL_GLOW = (5, 6)  # tiers whose parts shine (same as lib/graphics.lua)
MATERIAL_SLOTS = ("left", "right", "top")
ANCHORS = os.path.join(REPO, "prototypes", "tiers", "material-anchors.lua")

LIGHT = np.array([-0.55, -0.65, 0.75], np.float32)
LIGHT /= np.linalg.norm(LIGHT)
HALF = LIGHT + np.array([0, 0, 1], np.float32)
HALF /= np.linalg.norm(HALF)

M_BRONZE = {"color": (0.74, 0.47, 0.24), "spec": 0.55, "shin": 18}
M_BRONZE_HEAD = {"color": (0.86, 0.58, 0.31), "spec": 0.7, "shin": 24}
M_STEEL_DARK = {"color": (0.24, 0.26, 0.29), "spec": 0.3, "shin": 14}
M_STEEL = {"color": (0.55, 0.58, 0.62), "spec": 0.6, "shin": 22}
M_GLASS = {"color": (0.08, 0.30, 0.58), "spec": 1.1, "shin": 60, "emit": (0.02, 0.10, 0.20)}
M_GLINT = {"color": (0.8, 0.9, 1.0), "spec": 1.0, "shin": 30, "emit": (0.4, 0.5, 0.6)}
M_LAMP = {"color": (0.30, 0.62, 1.0), "spec": 0.8, "shin": 40, "emit": (0.22, 0.52, 0.95)}
M_TITANIUM = {"color": (0.66, 0.69, 0.74), "spec": 0.65, "shin": 26, "brushed": True}
M_TITANIUM_SCREW = {"color": (0.45, 0.47, 0.51), "spec": 0.5, "shin": 20}
M_GOLD = {"color": (1.0, 0.74, 0.26), "spec": 0.95, "shin": 30}
M_AMBER = {"color": (1.0, 0.55, 0.14), "spec": 1.0, "shin": 50, "emit": (0.55, 0.28, 0.04)}
M_CRYONITE = {"color": (0.42, 0.80, 1.0), "spec": 0.9, "shin": 36, "emit": (0.10, 0.30, 0.48)}
M_ROCK = {"color": (0.20, 0.23, 0.28), "spec": 0.15, "shin": 8}
M_TOKEN = {"color": (0.07, 0.07, 0.08), "spec": 0.2, "shin": 10}
M_AMBER_GLOW = (1.0, 0.56, 0.18)
M_GOLD_GLOW = (0.30, 0.18, 0.04)
M_CRYONITE_GLOW = (0.22, 0.58, 0.95)


class Parts:
    """Height field of one cell, in cell pixels centred on the cell (y down)."""

    def __init__(self, size, ss=4, seed=1):
        self.size, self.ss = size, ss
        n = size * ss
        c = (np.arange(n, dtype=np.float32) + 0.5) / ss - size / 2
        self.x, self.y = np.meshgrid(c, c)
        self.a = np.zeros((n, n), np.float32)
        self.h = np.zeros((n, n), np.float32)
        self.col = np.zeros((n, n, 3), np.float32)
        self.spec = np.zeros((n, n), np.float32)
        self.shin = np.ones((n, n), np.float32)
        self.emit = np.zeros((n, n, 3), np.float32)
        self.glow = np.zeros((n, n, 3), np.float32)
        self.rng = np.random.default_rng(seed)

    def put(self, inside, height, mat, glow=None, streaks=None):
        """Paints a shape over what is already drawn."""
        m = inside
        if not m.any():
            return
        self.a[m] = 1
        self.h[m] = height if np.isscalar(height) else height[m]
        col = np.array(mat["color"], np.float32)
        if mat.get("brushed"):
            # brushed metal: fine streaks along `streaks` ("h" or "v")
            n = self.x.shape[0]
            line = np.convolve(self.rng.standard_normal(n + 8), np.ones(3) / 3, "same")[4:n + 4]
            grain = line[None, :] if streaks == "v" else line[:, None]
            shade = 1 + 0.07 * np.broadcast_to(grain, self.a.shape)
            self.col[m] = col[None, :] * shade[m][:, None]
        else:
            self.col[m] = col
        self.spec[m] = mat["spec"]
        self.shin[m] = mat["shin"]
        self.emit[m] = mat.get("emit", (0, 0, 0))
        self.glow[m] = glow if glow is not None else (0, 0, 0)

    def rrect(self, cx, cy, w, h, r=1.0):
        """Signed distance to a rounded rectangle (negative inside)."""
        qx = np.abs(self.x - cx) - (w / 2 - r)
        qy = np.abs(self.y - cy) - (h / 2 - r)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r

    def plate(self, sdf, z, bevel, height, mat, glow=None, streaks=None):
        self.put(sdf <= 0, z + height * np.clip(-sdf / bevel, 0, 1), mat, glow, streaks)

    def dome(self, cx, cy, r, z, height, mat, glow=None):
        d = np.hypot(self.x - cx, self.y - cy) / r
        self.put(d <= 1, z + height * np.sqrt(np.clip(1 - d * d, 0, 1)), mat, glow)

    def ring(self, cx, cy, radius, r, z, mat):
        d = (np.hypot(self.x - cx, self.y - cy) - radius) / r
        self.put(np.abs(d) <= 1, z + r * np.sqrt(np.clip(1 - d * d, 0, 1)), mat)

    def tube(self, p0, p1, r, z, mat, glow=None):
        (x0, y0), (x1, y1) = p0, p1
        vx, vy = x1 - x0, y1 - y0
        t = np.clip(((self.x - x0) * vx + (self.y - y0) * vy) / max(vx * vx + vy * vy, 1e-6), 0, 1)
        d = np.hypot(self.x - x0 - t * vx, self.y - y0 - t * vy) / r
        self.put(d <= 1, z + r * np.sqrt(np.clip(1 - d * d, 0, 1)), mat, glow)

    def ellipse(self, cx, cy, rx, ry, z, height, mat):
        d = np.hypot((self.x - cx) / rx, (self.y - cy) / ry)
        self.put(d <= 1, z + height * np.sqrt(np.clip(1 - d * d, 0, 1)), mat)

    def crystal(self, base, tip, w, z, mat, glow=None):
        """A faceted prism from `base` to its point at `tip`."""
        (bx, by), (tx, ty) = base, tip
        length = math.hypot(tx - bx, ty - by)
        ax, ay = (tx - bx) / length, (ty - by) / length
        t = (self.x - bx) * ax + (self.y - by) * ay
        d = np.abs((self.x - bx) * -ay + (self.y - by) * ax)
        hw = w / 2 * np.clip((length - t) / (0.32 * length), 0, 1)
        facet = np.minimum(hw - d, 0.22 * w)  # flat front face between two bevels
        self.put((t >= 0) & (d <= hw), z + 1.5 * facet, mat, glow)

    def render(self):
        """Lit RGBA image with a soft contact shadow, and the glow light (RGB)."""
        ss, size = self.ss, self.size
        gy, gx = np.gradient(self.h)
        sx = np.clip(gx * ss, -3, 3)
        sy = np.clip(gy * ss, -3, 3)
        n = np.stack([-sx, -sy, np.ones_like(sx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        diffuse = np.clip(n @ LIGHT, 0, 1)
        spec = self.spec * np.clip(n @ HALF, 0, 1) ** self.shin
        rgb = self.col * (0.32 + 0.82 * diffuse)[..., None] + spec[..., None] * 0.9 + self.emit

        def reduce(arr):
            return arr.reshape(size, ss, size, ss, *arr.shape[2:]).mean(axis=(1, 3))

        alpha = reduce(self.a)
        color = reduce(rgb * self.a[..., None]) / np.maximum(alpha, 1e-4)[..., None]
        img = to_img(np.concatenate([color, alpha[..., None]], -1))
        # contact shadow: down and right of the parts, under them
        shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        mask = Image.fromarray((alpha * 255 * 0.55).astype(np.uint8))
        shadow.paste((0, 0, 0, 255), (1, 1, size, size), mask.crop((0, 0, size - 1, size - 1)))
        shadow = shadow.filter(ImageFilter.GaussianBlur(0.9))
        shadow.alpha_composite(img)
        glow = reduce(self.glow * self.a[..., None])
        return shadow, glow


def glow_image(glow, radius):
    """Additive light of the parts: the lit core and a soft halo around it."""
    core = to_img(np.concatenate([np.clip(glow, 0, 1), np.ones(glow.shape[:2] + (1,), np.float32)], -1))
    halo = to_arr(core.filter(ImageFilter.GaussianBlur(radius)))[..., :3]
    return additive(glow * 0.45 + halo * 0.9)


def material_part(tier, slot, cell, u):
    """Draws one part (slot: left, right or top) of a tier's kit."""
    p = Parts(cell, seed=tier * 10 + MATERIAL_SLOTS.index(slot))
    o = -1 if slot == "left" else 1  # side of the building's outer edge

    def s(v):  # medium-kit pixels to this kit
        return v * u

    if tier == 2:  # bronze straps and rivets
        if slot == "top":
            p.plate(p.rrect(0, 0, s(42), s(9), s(1.5)), 0, s(1.5), s(2), M_BRONZE)
            for x in (-15, -5, 5, 15):
                p.dome(s(x), 0, s(2.4), s(2), s(2.2), M_BRONZE_HEAD)
        else:
            sdf = np.minimum(p.rrect(s(o * 7), s(-1), s(9), s(40), s(1.5)),
                             p.rrect(0, s(17), s(28), s(7), s(1.5)))
            p.plate(sdf, 0, s(1.5), s(2), M_BRONZE)
            for x, y in ((o * 7, -15), (o * 7, -5), (o * 7, 5), (o * 7, 17), (-o * 8, 17), (-o * 0.5, 17)):
                p.dome(s(x), s(y), s(2.4), s(2), s(2.2), M_BRONZE_HEAD)
    elif tier == 3:  # glass portholes, blue indicator lights
        if slot == "top":
            p.plate(p.rrect(0, 0, s(42), s(11), s(3)), 0, s(1.5), s(1.5), M_STEEL_DARK)
            for x in (-13, 0, 13):
                p.dome(s(x), 0, s(4.2), s(1.5), s(0.8), M_STEEL)
                p.dome(s(x), 0, s(3.0), s(1.8), s(1.4), M_LAMP)
        else:
            p.plate(p.rrect(s(o * 1), s(-1), s(26), s(40), s(4)), 0, s(1.5), s(1.5), M_STEEL_DARK)
            p.ring(s(o * 1), s(-8), s(8.5), s(2.4), s(1.5), M_STEEL)
            p.dome(s(o * 1), s(-8), s(6.2), s(1.5), s(1.4), M_GLASS)
            p.dome(s(o * 1 - 3), s(-11), s(1.6), s(2.6), s(0.6), M_GLINT)
            for x in (o * 1 - 5, o * 1 + 5):
                p.dome(s(x), s(12), s(3.6), s(1.5), s(0.8), M_STEEL)
                p.dome(s(x), s(12), s(2.5), s(1.8), s(1.3), M_LAMP)
    elif tier == 4:  # brushed titanium corner plates
        if slot == "top":
            p.plate(p.rrect(0, 0, s(44), s(14), s(3)), 0, s(2), s(2.5), M_TITANIUM, streaks="h")
            for x in (-17, 17):
                p.dome(s(x), 0, s(1.9), s(2.5), s(1), M_TITANIUM_SCREW)
        else:
            sdf = np.minimum(p.rrect(s(o * 8.5), s(-1), s(11), s(42), s(2)),
                             p.rrect(s(o * 1.5), s(16.5), s(25), s(11), s(2)))
            p.plate(sdf, 0, s(2), s(2.5), M_TITANIUM, streaks="v")
            for x, y in ((o * 8.5, -16), (o * 8.5, 3), (-o * 7, 16.5)):
                p.dome(s(x), s(y), s(1.9), s(2.5), s(1), M_TITANIUM_SCREW)
    elif tier == 5:  # gold trims, warm glowing gems
        if slot == "top":
            for y in (-3.5, 3.5):
                p.tube((s(-20), s(y)), (s(20), s(y)), s(1.6), 0, M_GOLD, M_GOLD_GLOW)
            for x in (-12, 12):
                p.dome(s(x), 0, s(2.6), 0, s(2), M_GOLD)
                p.dome(s(x), 0, s(1.6), s(1.6), s(1), M_AMBER, M_AMBER_GLOW)
            p.dome(0, 0, s(6), 0, s(3), M_GOLD)
            p.dome(0, 0, s(4.2), s(2.5), s(1.8), M_AMBER, M_AMBER_GLOW)
        else:
            p.tube((s(o * 5), s(-15)), (s(o * 5), s(10)), s(1.3), 0, M_GOLD, M_GOLD_GLOW)
            p.tube((s(o * 5), s(10)), (s(-o * 11), s(10)), s(1.3), 0, M_GOLD, M_GOLD_GLOW)
            p.tube((s(o * 10), s(-20)), (s(o * 10), s(15)), s(2), 0, M_GOLD, M_GOLD_GLOW)
            p.tube((s(o * 10), s(15)), (s(-o * 11), s(15)), s(2), 0, M_GOLD, M_GOLD_GLOW)
            p.dome(s(o * 10), s(15), s(5), 0, s(3), M_GOLD)
            p.dome(s(o * 10), s(15), s(3.4), s(2.5), s(1.6), M_AMBER, M_AMBER_GLOW)
            p.dome(s(o * 10), s(-20), s(2.6), 0, s(2), M_GOLD)
    elif tier == 6:  # glowing cryonite crystals
        if slot == "top":
            p.ellipse(0, s(8), s(16), s(4), 0, s(2), M_ROCK)
            crystals = (((-9, 9), (-16, -5), 6), ((9, 9), (15, -3), 6.5),
                        ((-3, 10), (-6, -9), 7), ((2, 10), (2, -14), 9))
            for base, tip, w in crystals:
                p.crystal((s(base[0]), s(base[1])), (s(tip[0]), s(tip[1])), s(w), s(1), M_CRYONITE, M_CRYONITE_GLOW)
        else:
            p.ellipse(s(o * 3), s(19), s(13), s(4.5), 0, s(2), M_ROCK)
            crystals = (((-o * 4, 20), (-o * 13, 6), 6), ((o * 11, 20), (o * 17, 0), 6.5),
                        ((o * 1, 20), (-o * 8, -8), 8), ((o * 6, 21), (o * 8, -21), 10))
            for base, tip, w in crystals:
                p.crystal((s(base[0]), s(base[1])), (s(tip[0]), s(tip[1])), s(w), s(1), M_CRYONITE, M_CRYONITE_GLOW)
    return p.render()


def material_icon(tier, size=128):
    """Mark of a tier's material for the icons: the part on a dark token."""
    p = Parts(size, seed=tier)
    k = size / 64

    def s(v):
        return v * k

    p.dome(0, 0, s(30), 0, s(3), M_TOKEN)
    if tier == 2:
        p.dome(0, 0, s(22), s(3), s(8), M_BRONZE)
        p.dome(s(-1), s(-1), s(10), s(8), s(4), M_BRONZE_HEAD)
    elif tier == 3:
        p.ring(0, 0, s(19), s(5), s(3), M_STEEL)
        p.dome(0, 0, s(14.5), s(3), s(4), M_GLASS)
        p.dome(s(-5), s(-5), s(4), s(6), s(1.5), M_GLINT)
    elif tier == 4:
        p.plate(p.rrect(0, 0, s(40), s(40), s(6)), s(3), s(4), s(5), M_TITANIUM, streaks="h")
        for x, y in ((-12, -12), (12, -12), (-12, 12), (12, 12)):
            p.dome(s(x), s(y), s(3.4), s(8), s(1.5), M_TITANIUM_SCREW)
    elif tier == 5:
        p.dome(0, 0, s(23), s(3), s(7), M_GOLD)
        p.dome(0, 0, s(13), s(9), s(4), M_AMBER, M_AMBER_GLOW)
    elif tier == 6:
        p.ellipse(0, s(18), s(22), s(6), s(3), s(3), M_ROCK)
        for base, tip, w in (((-9, 20), (-20, -6), 12), ((10, 20), (20, -3), 12), ((0, 22), (0, -26), 18)):
            p.crystal((s(base[0]), s(base[1])), (s(tip[0]), s(tip[1])), s(w), s(4), M_CRYONITE, M_CRYONITE_GLOW)
    img, glow = p.render()
    if tier in MATERIAL_GLOW:  # icons have no light layer: the glow is baked in
        a = to_arr(img)
        a[..., :3] = np.clip(a[..., :3] + glow * 0.35, 0, 1)
        img = to_img(a)
    return img


def make_material_kits():
    for kit, spec in MATERIAL_KITS.items():
        cell, u = spec["cell"], spec["unit"]
        for tier in MATERIAL_TIERS:
            sheet = Image.new("RGBA", (cell * 3, cell), (0, 0, 0, 0))
            light = np.zeros((cell, cell * 3, 3), np.float32)
            for i, slot in enumerate(MATERIAL_SLOTS):
                img, glow = material_part(tier, slot, cell, u)
                sheet.alpha_composite(img, (i * cell, 0))
                light[:, i * cell:(i + 1) * cell] = glow
            if imagequant:
                sheet = imagequant.quantize_pil_image(sheet, dithering_level=1.0, max_colors=256,
                                                      min_quality=0, max_quality=100)
            save(sheet, "tiers/materials/%s-%d.png" % (kit, tier), "%s %d" % (kit, tier) if kit == "large" else None)
            if tier in MATERIAL_GLOW:
                save(glow_image(light, 3 * u), "tiers/materials/%s-%d-glow.png" % (kit, tier))
    for tier in MATERIAL_TIERS:
        save(mipmaps(material_icon(tier), 64), "icons/tier-material-%d.png" % tier, "material %d" % tier)


# --- where the parts sit: read from the sprites of the prototype dump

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


def is_material(leaf):
    return "/graphics/tiers/materials/" in (leaf.get("filename") or "")


def first_body_leaf(node):
    """The leaf that names the node in the anchor table (as in lib/graphics.lua)."""
    for leaf in leaves(node):
        if leaf.get("filename") and not is_effect(leaf):
            return leaf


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


def body_mask(node, half=8, ppt=64):
    """Opaque pixels of the building itself (no shadow, light or tier parts)."""
    n = 2 * half * ppt
    canvas = np.zeros((n, n), bool)
    for leaf in leaves(node):
        if is_effect(leaf) or is_material(leaf) or "/graphics/paint/" in (leaf.get("filename") or ""):
            continue
        if leaf.get("blend_mode") not in (None, "normal"):
            continue
        img, shift = frame_image(leaf, ppt)
        if img is None:
            continue
        a = np.asarray(img)[..., 3] > 128
        x0 = int(round(n / 2 + shift[0] * ppt - img.size[0] / 2))
        y0 = int(round(n / 2 + shift[1] * ppt - img.size[1] / 2))
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + img.size[0], n), min(y0 + img.size[1], n)
        if xa < xb and ya < yb:
            canvas[ya:yb, xa:xb] |= a[ya - y0:yb - y0, xa - x0:xb - x0]
    return canvas


def place_parts(mask, box, kit, ppt=64):
    """Centres (tiles) of the corner and top parts on the solid body: the
    lowest spot nearest each front corner (a mirrored pair when the sprite
    allows it), and the highest one near the middle."""
    n = mask.shape[0]
    solid = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))) > 128
    integral = np.zeros((n + 1, n + 1), np.int64)
    integral[1:, 1:] = solid.cumsum(0).cumsum(1)
    (x1, y1), (x2, y2) = box
    half_w = (x2 - x1) / 2

    def spots(fw, fh):
        """Where a part fits on the body, and the tile centres of every spot."""
        s = integral[fh:, fw:] - integral[:-fh, fw:] - integral[fh:, :-fw] + integral[:-fh, :-fw]
        ys, xs = np.mgrid[0:s.shape[0], 0:s.shape[1]]
        return s >= 0.93 * fw * fh, (xs + fw / 2 - n / 2) / ppt, (ys + fh / 2 - n / 2) / ppt

    found = {}
    fw, fh = MATERIAL_KITS[kit]["corner"]
    fits, cx, cy = spots(fw, fh)
    inside = fits & (cy <= y2 + 0.05) & (cy >= (y1 + y2) / 2 - 0.25) & (np.abs(cx) <= half_w + 0.05)
    inside &= np.abs(cx) >= max(0.1, 0.35 * half_w) + fw / 2 / ppt * 0.5
    best = {}
    for slot, side in (("left", -1), ("right", 1)):
        ok = inside & (cx * side > 0)
        if ok.any():
            score = np.where(ok, cy + 0.8 * cx * side, -1e9)
            best[slot] = (score.max(), np.unravel_index(np.argmax(score), score.shape))
    if len(best) == 2:
        # mirrored pair: the same spot on both sides when it is nearly as good
        pair = inside & (cx < 0) & inside[:, ::-1]
        if pair.any():
            score = np.where(pair, cy - 0.8 * cx, -1e9)
            if score.max() >= (best["left"][0] + best["right"][0]) / 2 - 0.3:
                i = np.unravel_index(np.argmax(score), score.shape)
                best["left"] = (score.max(), i)
                best["right"] = (score.max(), (i[0], cx.shape[1] - 1 - i[1]))
    if len(best) == 2:  # a single corner part looks like a mistake
        for slot, (_, i) in best.items():
            found[slot] = (float(cx[i]), float(cy[i]))
    tw, th = MATERIAL_KITS[kit]["top"]
    fits, tx, ty = spots(tw, th)
    limit = min([p[1] for p in found.values()] or [y2]) - (fh + th) / 2 / ppt - 0.1
    ok = fits & (np.abs(tx) <= 0.3 * half_w + 0.05) & (ty <= limit)
    if ok.any():
        score = np.where(ok, -ty - 0.3 * np.abs(tx), -1e9)
        i = np.unravel_index(np.argmax(score), score.shape)
        found["top"] = (float(tx[i]), float(ty[i]))
    return found


def material_nodes(proto, path=()):
    """Nodes of a prototype that carry tier parts: (body, direction, part)."""
    if isinstance(proto, dict):
        layers = proto.get("layers")
        if isinstance(layers, list) and any(isinstance(l, dict) and is_material(l) for l in layers):
            direction = "east" if any(k in ("east", "west", "horizontal_animation") for k in path) else "north"
            yield layers[0], direction, next(l for l in layers if isinstance(l, dict) and is_material(l))
            return
        for key, value in proto.items():
            yield from material_nodes(value, path + (key,))
    elif isinstance(proto, list):
        for value in proto:
            yield from material_nodes(value, path)


def lua_number(v):
    return ("%.3f" % v).rstrip("0").rstrip(".") if abs(v) > 5e-4 else "0"


def make_material_anchors(dump):
    anchors = {}
    for protos in dump.values():
        for proto in protos.values():
            box = proto.get("selection_box") if isinstance(proto, dict) else None
            if not box:
                continue
            for node, direction, part in material_nodes(proto):
                leaf = first_body_leaf(node)
                if not leaf:
                    continue
                kit = re.search(r"materials/(\w+)-\d\.png", part["filename"]).group(1)
                key = "%s|%s|%s|%s" % (leaf["filename"], lua_number(leaf.get("x", 0)), lua_number(leaf.get("y", 0)), kit)
                if key in anchors:
                    continue
                (x1, y1), (x2, y2) = box
                if direction == "east":
                    (x1, y1), (x2, y2) = (y1, x1), (y2, x2)
                anchors[key] = place_parts(body_mask(node), ((x1, y1), (x2, y2)), kit)
    lines = ["-- Generated by tools/make-graphics.py (--only tiers): where the tier material",
             "-- parts sit on each building sprite, in tiles from the entity centre",
             "-- (graphics.material_tier in lib/graphics.lua). Do not edit.",
             "return {"]
    for key in sorted(anchors):
        parts = ", ".join("%s = {%s, %s}" % (slot, lua_number(anchors[key][slot][0]), lua_number(anchors[key][slot][1]))
                          for slot in MATERIAL_SLOTS if slot in anchors[key])
        lines.append('  ["%s"] = {%s},' % (key, parts))
    lines.append("}")
    with open(ANCHORS, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(len(anchors), "material anchors")


# --- preview: a few families at tiers 1 to 6, drawn like the game does

MATERIAL_PREVIEW = [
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


def make_material_preview(path):
    with open(DUMP, encoding="utf-8") as f:
        dump = json.load(f)
    cell = (400, 430)
    sheet = Image.new("RGBA", (cell[0] * 6 + 150, cell[1] * len(MATERIAL_PREVIEW) + 30), (36, 36, 40, 255))
    d = ImageDraw.Draw(sheet)
    for tier in range(1, 7):
        d.text((150 + (tier - 1) * cell[0] + cell[0] // 2 - 20, 8), "tier %d" % tier, fill=(230, 230, 230, 255))
    for row, (label, type_name, chain, line_id, paths) in enumerate(MATERIAL_PREVIEW):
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
    print("material preview:", path)


# --------------------------------------------------------------------- titans
# Behemoth icons with the titan look: luminance mapped from obsidian through
# dark ember to molten orange, like the in-game tint and glow.

TITANS = {"titan-biter": "behemoth-biter", "titan-spitter": "behemoth-spitter", "titan-worm": "behemoth-worm"}
TITAN_PAL = [(0, (8, 5, 9)), (0.4, (36, 22, 28)), (0.65, (110, 34, 14)), (0.85, (235, 105, 20)), (1, (255, 215, 130))]


def make_titans():
    for name, base in TITANS.items():
        save(gradient_map(vanilla(f"base/graphics/icons/{base}.png"), TITAN_PAL, gamma=1.3),
             f"icons/duo-stars-{name}.png", name)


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
    "engineer": (255, 160, 50),
    "logistician": (80, 160, 255),
    "pilot": (235, 75, 70),
}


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
    if role == "engineer":  # gear and wrench
        gear(d, c - S * 0.08, c - S * 0.08, S * 0.25, S * 0.19, 9, white, S * 0.08, clear)
        draw_wrench(d, c + S * 0.1, c + S * 0.1, S * 0.74, clear, clear, angle=0.785)  # gap around the wrench
        draw_wrench(d, c + S * 0.1, c + S * 0.1, S * 0.62, white, clear, angle=0.785)
    elif role == "logistician":  # crate on the move
        d.polygon([(c - S * 0.04, c - S * 0.32), (c + S * 0.22, c - S * 0.19), (c - S * 0.04, c - S * 0.06), (c - S * 0.3, c - S * 0.19)], fill=white)
        d.polygon([(c - S * 0.3, c - S * 0.19), (c - S * 0.04, c - S * 0.06), (c - S * 0.04, c + S * 0.24), (c - S * 0.3, c + S * 0.11)], fill=(214, 222, 234, 255))
        d.polygon([(c - S * 0.04, c - S * 0.06), (c + S * 0.22, c - S * 0.19), (c + S * 0.22, c + S * 0.11), (c - S * 0.04, c + S * 0.24)], fill=(178, 190, 208, 255))
        d.line([(c - S * 0.17, c - S * 0.255), (c + S * 0.09, c - S * 0.125)], fill=clear, width=int(S * 0.03))
        d.polygon([(c + S * 0.02, c + S * 0.29), (c + S * 0.24, c + S * 0.29), (c + S * 0.24, c + S * 0.2), (c + S * 0.38, c + S * 0.33),
                   (c + S * 0.24, c + S * 0.46), (c + S * 0.24, c + S * 0.37), (c + S * 0.02, c + S * 0.37)], fill=white)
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
    tech = Image.new("RGBA", (512, 512), (0, 0, 0, 0))  # Retraining: the three badges
    for role, pos in zip(ROLES, ((128, 24), (8, 248), (248, 248))):
        tech.alpha_composite(role_badge(role, 256), pos)
    save(mipmaps(tech, 256), "technology/duo-stars-retraining.png", "retraining (tech)")


# ------------------------------------------------------------------- missions
# The mission window and HUD: Duo emblem, animated orbit, banner, 9-slice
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


def mission_banner(W=480, H=112):
    """Night sky with a blue and gold nebula and the Duo orbit."""
    k = 2
    w, h = W * k, H * k
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.zeros((h, w, 4), np.float32)
    a[..., :3] = ramp(1 - yy / h * 0.9, NIGHT) * 0.85
    n = Noise3(5).fbm(xx / w * 4, yy / h * 1.2, np.zeros_like(xx))
    for cx, col, spread in ((0.3, STAR_BLUE, 0.28), (0.72, GOLD, 0.22)):
        m = np.exp(-((xx / w - cx) / spread) ** 2 - ((yy / h - 0.5) / 0.6) ** 2) * np.clip(n * 1.4 - 0.2, 0, 1) * 0.45
        a[..., :3] += m[..., None] * (np.array(col, np.float32) / 255)
    starfield(a, 0.0012, 3)
    edge = np.clip(np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / (6 * k), 0, 1)
    a[..., :3] *= (0.55 + 0.45 * edge)[..., None]
    a[..., 3] = 1
    img = to_img(a)
    duo_stars(img, w / 2, h / 2, h * 0.36, 0.6, 1.2)
    line = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(line)
    for x0, x1 in ((w * 0.06, w * 0.36), (w * 0.64, w * 0.94)):
        d.line([(x0, h - 10 * k), (x1, h - 10 * k)], fill=GOLD + (150,), width=k)
    img.alpha_composite(line)
    return img.resize((W, H), Image.LANCZOS)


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


def make_missions():
    save(emblem(128), "gui/mission-emblem.png", "mission emblem")
    save(emblem(128, alert=True), "gui/mission-emblem-alert.png", "mission alert")
    frames = [emblem(64, angle=0.6 + i * math.pi / 4) for i in range(8)]
    save(slice_sheet(frames), "gui/mission-orbit.png", "orbit frames")
    save(mission_banner(), "gui/mission-banner.png", "mission banner")
    save(slice_sheet(button_states((96, 196, 92), (34, 104, 46), GOLD)
                     + button_states((110, 116, 130), (52, 56, 66), (168, 174, 188))), "gui/mission-buttons.png", "buttons")
    save(slice_sheet([
        slice_tile(SLICE_PANEL, (14, 16, 28), (30, 34, 56), GOLD, highlight=0, border_w=2, inner_shadow=True),
        slice_tile(SLICE_PANEL, (70, 40, 110), (34, 20, 60), (176, 128, 255), highlight=0.2, border_w=1.5),
        slice_tile(SLICE_PANEL, (24, 28, 50), (12, 14, 28), (150, 120, 60), highlight=0.12, border_w=1.5),
    ]), "gui/mission-panels.png", "panels")
    save(stopwatch(64), "gui/mission-clock.png", "clock")
    save(oil_deposit(128), "gui/reward-deposit.png", "reward deposit")
    save(double_production(128), "gui/reward-production.png", "reward production")
    save(free_power(128), "gui/reward-power.png", "reward power")
    save(tier_turret(128), "gui/reward-turret.png", "reward turret")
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
    ap.add_argument("--material-preview", help="draw a few families at tiers 1 to 6 with their tier materials")
    ap.add_argument("--only", choices=["missions", "tiers", "satellites", "icons", "ores"],
                    help="build one group only (missions needs no Factorio data)")
    args = ap.parse_args()
    DATA = args.factorio
    if args.only == "missions":
        make_missions()
        if args.preview:
            make_preview(args.preview)
        print("graphics written to", OUT)
        return
    if not os.path.isdir(os.path.join(DATA, "base", "graphics")):
        sys.exit("Factorio data folder not found: " + DATA)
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
    if args.only == "tiers":
        make_tiers()
        if args.material_preview:
            make_material_preview(args.material_preview)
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
    make_repair_tower()
    make_roles()
    make_missions()
    make_tiers()
    if args.preview:
        make_preview(args.preview)
    print("graphics written to", OUT)


if __name__ == "__main__":
    main()
