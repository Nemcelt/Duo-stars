"""The grounds of the moons, drawn by numbers alone: no model, no render.

  python tools/moon-grounds.py                 everything (about 30 seconds)
  python tools/moon-grounds.py cendre:magma    one picture

Writes graphics/terrain/<moon>/ and graphics/lut/<moon>-*.png. A ground is a
square of 16 tiles that wraps around, and a second one for what shines in it
(`material_light`). The magma is moved by the game's lava shader, which cuts its
picture in squares of 512 pixels (8 tiles) and draws one of them at random for
each place: every square has the same edges, or the river shows straight seams.
Lua: prototypes/satellite-economy/cendre-look.lua and cendre-river.lua.
"""

import math
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE, TILES = 1024, 16  # a ground, in pixels and in tiles
SUN = (.62, .36, .72)  # from the left, a little from the north: as every sprite of the game


def colour(*c):
    return np.array(c, float)


def save(image, *path):
    full = os.path.join(ROOT, "graphics", *path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if not isinstance(image, Image.Image):
        image = Image.fromarray(np.clip(image, 0, 255).astype("uint8"), "RGBA" if image.shape[2] == 4 else "RGB")
    image.save(full, optimize=True)


def noise(seed, scale, octaves=5, size=SIZE, tiles=TILES):
    """Smooth noise of about 1 at most, `scale` tiles wide; wraps around."""
    spectrum = np.fft.fft2(np.random.default_rng(seed).normal(size=(size, size)))
    f = np.fft.fftfreq(size) * size
    k = np.hypot(*np.meshgrid(f, f)) * scale / tiles
    gain = np.where(k < 1, np.exp(-2 * (1 - k) ** 2), np.maximum(k, 1e-6) ** -1.7) * (k < 2 ** octaves)
    a = np.real(np.fft.ifft2(spectrum * gain))
    return a / a.std() / 2.4


def cells(side, seed, warp):
    """side x side plates: the distance to their edge (tiles), the number of the plate, and random traits; wraps around."""
    rng = np.random.default_rng(seed)
    grid = np.stack(np.meshgrid(range(side), range(side)), -1).reshape(-1, 2)
    points = (grid + .5 + rng.uniform(-.42, .42, grid.shape)) / side * SIZE
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype("f4")
    x = x + warp * SIZE / TILES * noise(seed + 1, 1.5, 4)
    y = y + warp * SIZE / TILES * noise(seed + 2, 1.5, 4)
    first, second, cell = np.full((SIZE, SIZE), 1e9), np.full((SIZE, SIZE), 1e9), np.zeros((SIZE, SIZE), int)
    for i, (px, py) in enumerate(points):
        d = np.hypot((x - px + SIZE / 2) % SIZE - SIZE / 2, (y - py + SIZE / 2) % SIZE - SIZE / 2)
        nearest = d < first
        second = np.where(nearest, first, np.minimum(second, d))
        first = np.where(nearest, d, first)
        cell[nearest] = i
    return (second - first) / 2 * TILES / SIZE, cell, rng.normal(size=(len(points), 4))


def relief(height):
    """Daylight on a ground of this height (tiles)."""
    q = SIZE / TILES / 2
    sx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * q
    sy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * q
    return np.clip(.28 + (SUN[0] * sx + SUN[1] * sy + SUN[2]) / np.sqrt(sx ** 2 + sy ** 2 + 1), .15, 2.2)[..., None]


def step(a, low, high):
    a = np.clip((a - low) / (high - low), 0, 1)
    return a * a * (3 - 2 * a)


# ---------------------------------------------------------------- Cendre

BASALT = colour(60, 52, 51)


def basalt(glowing):
    """Plates of cooled lava; `glowing`: fire still shows in the widest joints."""
    edge, cell, traits = cells(10, 11, .35)
    wide, _, _ = cells(4, 12, .8)
    height = .10 * traits[cell][..., 0] * np.clip(edge * 4, 0, 1) + .11 * noise(1, 2.5) + .038 * noise(2, .3)
    height = height - .10 * np.exp(-(edge / .05) ** 2) - .07 * np.exp(-(wide / .10) ** 2)
    rgb = BASALT * (1 + .09 * traits[cell][..., 1:2]) * (1 + .18 * noise(4, 3)[..., None]) * relief(height)
    if not glowing:
        return rgb, None
    where = np.clip(noise(3, 4.5) * 2.2 + .15, 0, 1)
    crack = (np.exp(-(wide / .050) ** 2) * where)[..., None]
    warm = (np.exp(-(wide / .34) ** 2) * where)[..., None]
    light = crack * colour(255, 128, 28) + warm ** 2 * colour(84, 19, 0)
    return (rgb + warm * colour(48, 12, 2)) * (1 - crack) + light, light


def ropes():
    """Lava that wrinkled as it set: ropes, as on a skin of milk."""
    y, _ = np.mgrid[0:SIZE, 0:SIZE] / SIZE
    bend = noise(61, 6, 3)
    wave = np.sin(2 * math.pi * 22 * y + 9 * bend + 1.3 * noise(62, 1.6, 3))
    where = step(noise(63, 4.5, 3), -.45, .25)
    height = .062 * np.abs(wave) ** .6 * np.sign(wave) * where + .12 * noise(64, 3) + .022 * noise(65, .28)
    rgb = BASALT * .90 * (1 + .14 * noise(66, 3)[..., None]) * relief(height) * (1 - .22 * np.clip(-wave, 0, 1) * where)[..., None]
    return rgb, None


def ash():
    """Ash blown over the basalt, in low drifts."""
    y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE
    wave = np.sin(2 * math.pi * (13 * y + 5 * x) + 5.5 * noise(71, 4.5, 3) + .8 * noise(72, 1.2, 3))
    bare = .55 * step(noise(73, 1.1), .55, 1.1)  # small, and half buried: larger ones showed the picture repeat
    height = (.040 * wave + .11 * noise(74, 2.6, 3)) * (1 - .5 * bare) + (.006 + .034 * bare) * noise(75, .25)
    tone = (colour(77, 68, 65) * (1 - bare[..., None]) + BASALT * bare[..., None]) * (1 + .05 * noise(76, 2)[..., None])
    return tone * relief(height), None


def ground(name):
    picture, light = {"crust": lambda: basalt(False), "ember": lambda: basalt(True), "ropes": ropes, "ash": ash}[name]()
    save(picture, "terrain", "cendre", f"ground-{name}.png")
    if light is not None:
        save(light, "terrain", "cendre", f"ground-{name}-light.png")


def magma_square(variant):
    """A square of the river: bright melt in slow streaks, a few thin plates of crust adrift on it."""
    size, tiles = 512, 8
    y, x = np.mgrid[0:size, 0:size] / size
    inside = step(np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) * tiles, .2, 1.5)

    def field(i, scale, octaves=5):  # the same for every square along the edges
        own, shared = noise(400 + 20 * variant + i, scale, octaves, size, tiles), noise(300 + i, scale, octaves, size, tiles)
        weight = np.sqrt(inside ** 2 + (1 - inside) ** 2)
        return (own * inside + shared * (1 - inside)) / weight
    heat = np.clip(.55 + .42 * field(0, 3.0, 3) + .10 * field(1, .7, 4), 0, 1)[..., None]
    fire = colour(222, 58, 4) * (1 - heat) + colour(255, 150, 30) * heat
    shape = field(2, 2.2, 3) + .10 * field(5, .35, 3) - .35 * (heat[..., 0] - .5)
    plate = step(shape, .30, .46)[..., None]
    joint = (np.exp(-(field(3, .9, 2) / .07) ** 2) * step(shape, .36, .60))[..., None]
    rim = (np.exp(-((shape - .24) / .14) ** 2))[..., None]
    crust = colour(58, 18, 10) * (1 + .40 * field(4, .3, 3)[..., None]) * (1 - .8 * joint) + .8 * joint * colour(236, 84, 10)
    return (fire - rim * colour(40, 40, 6)) * (1 - plate) + crust * plate


def magma():
    with ProcessPoolExecutor(6) as pool:
        squares = list(pool.map(magma_square, range(8)))
    save(np.concatenate([np.concatenate(squares[:4], 1), np.concatenate(squares[4:], 1)], 0), "terrain", "cendre", "magma.png")


def cracks(rng, size, arms, length, width):
    """A star of broken lines that fork, drawn white on black at twice its size."""
    image = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(image)

    def crack(x, y, a, n, w):
        for k in range(n):
            a += rng.uniform(-.42, .42)
            q = rng.uniform(.5, 1) * length
            nx, ny, thick = x + math.cos(a) * q, y + math.sin(a) * q, max(2, w * (1 - k / n) * rng.uniform(.6, 1.35) + 1)
            draw.line((x, y, nx, ny), fill=255, width=int(thick))
            draw.ellipse((nx - thick / 2, ny - thick / 2, nx + thick / 2, ny + thick / 2), fill=255)
            x, y = nx, ny
            if n > 6 and rng.random() < .22:
                crack(x, y, a + rng.choice((-1, 1)) * rng.uniform(.5, 1.1), n // 2, w * .6)
    start = rng.uniform(0, 6.28)
    for k in range(arms):
        crack(size / 2, size / 2, start + k * 6.28 / arms + rng.uniform(-.3, .3), 15, width)
    return image


def fissures():
    """Six open cracks full of fire, ten tiles wide: the broken edge of the ground, and the light."""
    for i in range(6):
        big = cracks(random.Random(40 + i), 1280, (2, 3)[i % 2], 46, 34)
        image = big.resize((640, 640), Image.LANCZOS)
        soft = lambda r: np.asarray(image.filter(ImageFilter.GaussianBlur(r))) / 255.
        rough = noise(90 + i, .35, 5, 640, 10)
        core = step(soft(1.5) + .10 * rough, .42, .68)
        lip = step(soft(5) + .07 * rough, .10, .34)
        yy, xx = np.mgrid[0:640, 0:640]
        fade = np.clip((318 - np.hypot(xx - 320, yy - 320)) / 80, 0, 1)
        slope = np.clip(.5 + 9 * (np.roll(soft(4), -2, 1) - np.roll(soft(4), 2, 1)) + 5 * (np.roll(soft(4), -2, 0) - np.roll(soft(4), 2, 0)), 0, 1)[..., None]
        ground_ = colour(24, 16, 14) * (1 - slope) + colour(92, 74, 68) * slope
        alpha = np.maximum(lip * .80, core) * fade
        save(np.dstack([ground_ * (1 - core[..., None]) + colour(120, 26, 4) * core[..., None], alpha * 255]), "terrain", "cendre", f"fissure-{i + 1}.png")
        heat = core * (.72 + .28 * np.clip(soft(2.5), 0, 1)) + .30 * soft(9) + .42 * soft(26)
        rgb = colour(255, 96, 14) + core[..., None] * step(soft(3), .55, 1)[..., None] * colour(0, 74, 34)
        glow = np.clip(heat * fade, 0, 1) * 225
        glow = np.where(glow < 3, 0, glow)
        save(np.dstack([np.where(glow[..., None] > 0, rgb, 0), glow]), "terrain", "cendre", f"fissure-{i + 1}-glow.png")


def luminance(c):
    return (c @ colour(.3, .59, .11))[..., None]


CENDRE_SKY = {
    "day": lambda c: (luminance(c) + (c - luminance(c)) * 1.08) * colour(1.0, .93, .86),
    "dusk": lambda c: (luminance(c) + (c - luminance(c)) * 1.10) * colour(.88, .58, .44) + colour(.02, .004, 0),
    "night": lambda c: (luminance(c) * .85 + (c - luminance(c)) * .65) * colour(.34, .22, .20) + colour(.012, .003, .002),
}


def sky():
    """Colour tables of the game: 256 x 16, x = blue * 16 + red, y = green."""
    g, b, r = np.mgrid[0:16, 0:16, 0:16]
    cube = np.stack([r, g, b], -1).reshape(16, 256, 3) / 15.
    for name, change in CENDRE_SKY.items():
        save(np.clip(change(cube), 0, 1) * 255, "lut", f"cendre-{name}.png")


JOBS = {**{"cendre:" + name: (ground, name) for name in ("crust", "ember", "ropes", "ash")},
        "cendre:magma": (magma,), "cendre:fissures": (fissures,), "cendre:sky": (sky,)}


if __name__ == "__main__":
    for key in sys.argv[1:] or JOBS:
        JOBS[key][0](*JOBS[key][1:])
        print("made", key)
