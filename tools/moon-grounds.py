"""The grounds of the moons, drawn by numbers alone: no model, no render.

  python tools/moon-grounds.py                 everything (about 30 seconds)
  python tools/moon-grounds.py cendre:magma    one picture

Writes graphics/terrain/<moon>/ and graphics/lut/<moon>-*.png. A ground is a
square of 16 tiles that wraps around, and a second one for what shines in it
(`material_light`). The magma is moved by the game's lava shader, which cuts its
picture in squares of 512 pixels (8 tiles) and draws one of them at random for
each place: every square has the same edges, or the river shows straight seams.
Muta is flesh that folds, coils of gut, rot where bile shines, skin with its
pores and its vessels; veins and puddles of bile lie on it. Ion is blue sand in
ripples, drifts of dust, slates, and sand that the lightning melted into glass;
the figures that a bolt draws lie on it, and its flash runs in the glass of a crater.
Lua: prototypes/satellite-economy/<moon>-look.lua, cendre-river.lua.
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


def cells(side, seed, warp, ragged=4):
    """side x side plates: the distance to their edge (tiles), the number of the plate, and random traits; wraps around."""
    rng = np.random.default_rng(seed)
    grid = np.stack(np.meshgrid(range(side), range(side)), -1).reshape(-1, 2)
    points = (grid + .5 + rng.uniform(-.42, .42, grid.shape)) / side * SIZE
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype("f4")
    x = x + warp * SIZE / TILES * noise(seed + 1, 1.5, ragged)
    y = y + warp * SIZE / TILES * noise(seed + 2, 1.5, ragged)
    first, second, cell = np.full((SIZE, SIZE), 1e9), np.full((SIZE, SIZE), 1e9), np.zeros((SIZE, SIZE), int)
    column, row = np.floor(x / SIZE * side).astype(int), np.floor(y / SIZE * side).astype(int)
    for di in range(-2, 3):  # only the plates around each pixel
        for dj in range(-2, 3):
            i = (row + di) % side * side + (column + dj) % side
            d = np.hypot((x - points[i, 0] + SIZE / 2) % SIZE - SIZE / 2, (y - points[i, 1] + SIZE / 2) % SIZE - SIZE / 2)
            nearest = d < first
            second = np.where(nearest, first, np.minimum(second, d))
            first = np.where(nearest, d, first)
            cell = np.where(nearest, i, cell)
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


# ---------------------------------------------------------------- Muta

def warped(seed, scale, octaves, far):
    """A noise whose places are pushed by another one: folds instead of clouds."""
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    a, b = y + far * noise(seed + 2, scale, 3), x + far * noise(seed + 1, scale, 3)
    f, i, j = noise(seed, scale, octaves), np.floor(a).astype(int), np.floor(b).astype(int)
    u, v = a - i, b - j
    at = lambda di, dj: f[(i + di) % SIZE, (j + dj) % SIZE]
    return (at(0, 0) * (1 - v) + at(0, 1) * v) * (1 - u) + (at(1, 0) * (1 - v) + at(1, 1) * v) * u


def coils(seed, width):
    """Bands of one width that wind about, as a brain or a gut: 0 in the grooves, about 1 on the bands."""
    spectrum = np.fft.fft2(np.random.default_rng(seed).normal(size=(SIZE, SIZE)))
    f = np.fft.fftfreq(SIZE) * SIZE
    k = np.hypot(*np.meshgrid(f, f)) * 2 * width / TILES
    a = np.real(np.fft.ifft2(spectrum * np.exp(-((k - 1) / .13) ** 2)))
    return a / a.std()


def wet(height, sharp=34):
    """The shine of something wet: the sun seen in the slopes turned to it."""
    q = SIZE / TILES / 2
    sx, sy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * q, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * q
    n = np.sqrt(sx ** 2 + sy ** 2 + 1)
    half = np.array([SUN[0], SUN[1], SUN[2] + 1])
    half /= np.linalg.norm(half)
    return (np.clip((half[0] * sx + half[1] * sy + half[2]) / n, 0, 1) ** sharp)[..., None]


def vessels(seed, side, width):
    """Fine branching lines under the skin, 0 to 1."""
    edge, _, _ = cells(side, seed, .9)
    return (np.exp(-(edge / width) ** 2) * step(noise(seed + 5, 2.6, 3), -.15, .5))[..., None]


def flesh():
    """Meat in folds, wet in places."""
    f = warped(531, 4.2, 2, 46)
    fold = np.sqrt(f ** 2 + .004) ** .6
    height = .60 * fold + .05 * noise(534, 1.1, 3) + .006 * noise(535, .2, 3)
    deep = np.exp(-(f / .055) ** 2)[..., None]
    blot = np.clip(.5 + .8 * noise(536, 1.6), 0, 1)[..., None]
    tone = (colour(92, 25, 27) * (1 - blot) + colour(124, 50, 45) * blot) * (1 - .62 * deep)
    line = vessels(537, 8, .030)
    tone = tone * (1 - .5 * line) + line * colour(44, 4, 12)
    return tone * relief(height) + wet(height) * (.3 + .7 * step(noise(539, .5), -.1, .5)[..., None]) * colour(120, 84, 76) * .9, None


def gut():
    """Coils pressed against each other."""
    f = coils(551, .86) + .12 * noise(554, .9, 2)
    round_ = np.sqrt(np.clip(1 - (1 - np.clip(np.abs(f) / 1.25, 0, 1)) ** 2, 0, 1))
    height = (.40 * round_ + .035 * noise(559, .7, 2) + .006 * noise(556, .25, 3))
    which = np.where(f > 0, 1, -1)[..., None] * step(np.abs(f), 0, .1)[..., None]
    tone = colour(126, 58, 56) + colour(7, 9, 7) * which + colour(20, 4, 6) * noise(552, 2.5, 3)[..., None]
    tone = tone * (.26 + .74 * step(round_, .05, .75)[..., None])
    line = vessels(557, 9, .022)
    tone = tone * (1 - .45 * line) + line * .8 * colour(74, 10, 24)
    return tone * relief(height) * .92 + wet(height, 40) * colour(130, 100, 90) * (.35 + .65 * step(noise(558, .4), 0, .5)[..., None]), None


def rot():
    """Dead flesh that blackens and swells in lumps, with bile between them."""
    edge, cell, trait = cells(11, 571, .42, 2)
    lump = np.sqrt(np.clip(1 - (1 - np.clip(edge / .55, 0, 1)) ** 2, 0, 1))
    hole = step(trait[cell][..., 0], .8, 1.1) * step(edge, .14, .26)  # burst
    height = .42 * lump - .34 * hole + .07 * noise(574, .9, 3) + .008 * noise(575, .22, 3)
    dark = np.clip(.5 + .7 * noise(576, 1.8, 3) + .22 * trait[cell][..., 1], 0, 1)[..., None]
    tone = colour(46, 27, 44) * (1 - dark) + colour(84, 46, 56) * dark
    mould = (step(noise(577, 1.1, 5), .15, .50) * lump)[..., None]
    tone = tone * (1 - .50 * mould) + .50 * mould * colour(98, 98, 74)
    tone = tone * (1 - .60 * hole[..., None])
    place = step(noise(578, 3.4, 3), .05, .50)
    seam = np.maximum(np.exp(-(edge / .050) ** 2), .85 * hole) * place
    soft = np.exp(-(edge / .18) ** 2) * place
    picture = tone * relief(height) + wet(height, 30) * colour(104, 98, 104) * .8
    picture = picture * (1 - .8 * seam[..., None]) + seam[..., None] * colour(84, 84, 12)
    return picture, seam[..., None] * colour(74, 76, 6) + soft[..., None] * colour(18, 20, 2)


def skin():
    """Tight skin with pores, goose bumps, and blue vessels showing through."""
    f = warped(591, 5.0, 2, 30)
    crease = np.exp(-(f / .030) ** 2) * step(noise(594, 2.5, 3), -.2, .4)
    edge, cell, trait = cells(40, 595, .10, 2)
    bump = step(edge, 0, .16) * (.4 + .6 * step(trait[cell][..., 0], -.6, 1))
    pore = np.exp(-((.19 - np.minimum(edge, .19)) / .030) ** 2) * (trait[cell][..., 1] > .7)
    height = (.20 * noise(596, 2.4, 2) + .030 * bump + .004 * noise(604, .25, 3)) - .05 * pore - .16 * crease
    blot = np.clip(.5 + .7 * noise(597, 2.2, 4), 0, 1)[..., None]
    tone = colour(100, 46, 42) * (1 - blot) + colour(124, 70, 58) * blot
    big, small = vessels(598, 5, .055), vessels(600, 12, .022)
    tone = tone * (1 - .42 * big) + .42 * big * colour(62, 32, 66)
    tone = tone * (1 - .40 * small) + .40 * small * colour(110, 20, 30)
    tone = tone * (1 - .55 * crease[..., None]) * (1 - .5 * pore[..., None])
    return tone * relief(height) + wet(height, 50) * colour(70, 54, 46) * .6, None


def veins():
    """Six knots of vessels that swell out of the ground, ten tiles wide, full of blood that shines a little."""
    for i in range(6):
        big = cracks(random.Random(140 + i), 1280, (3, 2, 4)[i % 3], 50, 40)
        image = big.resize((640, 640), Image.LANCZOS)
        soft = lambda r: np.asarray(image.filter(ImageFilter.GaussianBlur(r))) / 255.
        height = np.sqrt(np.clip(soft(5), 0, 1))
        core = step(soft(3), .30, .62)
        foot = step(soft(9), .05, .40)
        yy, xx = np.mgrid[0:640, 0:640]
        fade = np.clip((318 - np.hypot(xx - 320, yy - 320)) / 90, 0, 1)
        sx, sy = (np.roll(height, -2, 1) - np.roll(height, 2, 1)) * 9, (np.roll(height, -2, 0) - np.roll(height, 2, 0)) * 9
        light = np.clip(.30 + (SUN[0] * sx + SUN[1] * sy + SUN[2]) / np.sqrt(sx ** 2 + sy ** 2 + 1), .15, 1.9)[..., None]
        shine = (np.clip((.34 * sx + .20 * sy + .92) / np.sqrt(sx ** 2 + sy ** 2 + 1), 0, 1) ** 40)[..., None]
        tone = (colour(104, 18, 30) + 26 * noise(150 + i, .5, 4, 640, 10)[..., None]) * light + shine * colour(150, 110, 100)
        alpha = np.maximum(core, foot * .55) * fade
        picture = tone * core[..., None] + colour(30, 6, 10) * (1 - core[..., None])
        save(np.dstack([picture, alpha * 255]), "terrain", "muta", f"vein-{i + 1}.png")
        beat = core * step(soft(7), .25, .8) * np.clip(.55 + .6 * noise(170 + i, 1.6, 3, 640, 10), 0, 1)
        glow = np.clip(beat * .75 + .10 * soft(16), 0, 1) * fade * 130
        glow = np.where(glow < 3, 0, glow)
        save(np.dstack([np.where(glow[..., None] > 0, colour(255, 40, 46), 0), glow]), "terrain", "muta", f"vein-{i + 1}-glow.png")


def puddles():
    """Four puddles of bile, six tiles wide, that shine: a skin on top, bubbles that burst at the edge."""
    for i in range(4):
        size, tiles = 384, 6
        yy, xx = (np.mgrid[0:size, 0:size] + .5) / size * tiles - tiles / 2
        far = np.hypot(xx, yy * 1.35) + .55 * noise(200 + i, 1.5, 3, size, tiles) + .08 * noise(210 + i, .4, 3, size, tiles)
        fade = np.clip((tiles / 2 - .05 - np.hypot(xx, yy)) / .5, 0, 1)
        pool, lip = 1 - step(far, 1.55, 1.68), 1 - step(far, 1.60, 2.15)
        r = np.random.default_rng(220 + i)
        bubble, edge = np.zeros((size, size)), np.zeros((size, size))
        for _ in range(26):
            a, d, q = r.uniform(0, 6.28), 1.5 * math.sqrt(r.uniform(.1, 1)), r.uniform(.05, .17)
            e = np.hypot(xx - d * math.cos(a), yy - d * math.sin(a) / 1.35) / q
            bubble = np.maximum(bubble, np.clip(1 - e, 0, 1) ** .5)
            edge = np.maximum(edge, np.exp(-((e - .95) / .18) ** 2))
        film = np.clip(.5 + .7 * noise(230 + i, .9, 4, size, tiles), 0, 1)[..., None]
        bile = colour(66, 70, 10) * (1 - film) + colour(118, 108, 24) * film
        bile = bile * (1 - .35 * edge[..., None]) + bubble[..., None] * colour(44, 42, 20)
        picture = bile * pool[..., None] + colour(38, 20, 22) * (1 - pool[..., None])
        save(np.dstack([picture, np.maximum(pool * .96, lip * .7) * fade * 255]), "terrain", "muta", f"bile-{i + 1}.png")
        deep = 1 - step(far, .4, 1.6)
        glow = np.clip(pool * (.22 + .30 * deep + .45 * bubble) + .20 * (1 - step(far, 1.3, 2.9)), 0, 1) * fade * 110
        glow = np.where(glow < 3, 0, glow)
        save(np.dstack([np.where(glow[..., None] > 0, colour(190, 215, 24), 0), glow]), "terrain", "muta", f"bile-{i + 1}-glow.png")


# ---------------------------------------------------------------- Ion

SPARK, AZURE = colour(150, 225, 255), colour(24, 118, 255)


def sand():
    """Blue sand in ripples; a hair of light in it now and then."""
    y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE
    wave = np.sin(2 * math.pi * (11 * y + 3 * x) + 4.5 * noise(721, 5, 3) + 1.2 * noise(722, 2, 3))
    height = .050 * wave + .12 * noise(723, 3, 3) + .014 * noise(724, .22)
    tone = colour(58, 70, 114) * (1 + .13 * noise(727, 3, 3)[..., None]) * (1 - .10 * np.clip(-wave, 0, 1))[..., None]
    edge, _, _ = cells(7, 725, .6)
    where = np.clip(noise(726, 2.6, 3) * 3 - 1.1, 0, 1)
    line, halo = (np.exp(-(edge / .028) ** 2) * where)[..., None], (np.exp(-(edge / .22) ** 2) * where)[..., None]
    light = line * colour(70, 165, 225) + halo ** 2 * colour(6, 30, 66)
    return tone * relief(height) * (1 - .8 * line) + light, light


def drift():
    """Pale dust that the wind laid in long waves."""
    y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE
    wave = np.sin(2 * math.pi * (6 * y - 2 * x) + 3.8 * noise(731, 6, 3))
    fine = np.sin(2 * math.pi * (34 * y + 5 * x) + 9 * noise(732, 4, 3) + 1.5 * noise(733, 1, 3))
    height = .085 * wave + .010 * fine * np.clip(.6 + noise(734, 2.5, 3), 0, 1) + .09 * noise(735, 3.5, 3) + .007 * noise(736, .2)
    return colour(82, 92, 132) * (1 + .09 * noise(737, 2.6, 4)[..., None]) * relief(height), None


def slate():
    """Broken plates of dark stone, each at its own slant, with sand in the joints."""
    edge, cell, trait = cells(8, 741, .30, 5)
    small, piece, own = cells(21, 742, .25, 4)
    y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE * TILES
    slant = .05 * (trait[cell][..., 0] * np.sin(x * 2 * math.pi / TILES) + trait[cell][..., 1] * np.cos(y * 2 * math.pi / TILES))
    height = .16 * trait[cell][..., 2] * np.clip(edge * 5, 0, 1) + slant + .05 * own[piece][..., 0] * np.clip(small * 8, 0, 1) + .05 * noise(743, 1.2, 4) + .012 * noise(744, .2)
    height = height - .12 * np.exp(-(edge / .07) ** 2) - .035 * np.exp(-(small / .03) ** 2)
    joint = step(edge, .16, .04)[..., None]
    tone = colour(44, 48, 70) * (1 + .12 * trait[cell][..., 3:4]) * (1 + .06 * own[piece][..., 1:2])
    return (tone * (1 - joint) + colour(50, 60, 98) * joint) * relief(height) + wet(height, 26) * colour(26, 34, 54), None


def glass():
    """Sand that melted and set: a dark mirror in waves, crazed all over, and the charge still runs in its cracks."""
    f = warped(751, 3.6, 3, 40)
    edge, cell, trait = cells(9, 752, .55, 4)
    fine, _, _ = cells(26, 753, .35, 4)
    height = .26 * f + .035 * trait[cell][..., 0] * np.clip(edge * 6, 0, 1) + .012 * noise(754, .5, 3) - .03 * np.exp(-(edge / .03) ** 2)
    deep = np.clip(.5 + .8 * noise(755, 2.2, 3), 0, 1)[..., None]
    tone = colour(16, 26, 58) * (1 - deep) + colour(30, 56, 104) * deep
    picture = tone * relief(height) + wet(height, 60) * colour(150, 190, 235) * .9 + wet(height, 8) * colour(10, 24, 50)
    crazed = (np.exp(-(fine / .014) ** 2) * step(noise(756, 1.8, 3), -.1, .5))[..., None]
    picture = picture + crazed * colour(38, 62, 96)
    where = np.clip(noise(757, 3.2, 3) * 2.4 + .1, 0, 1)
    line, halo = (np.exp(-(edge / .030) ** 2) * where)[..., None], (np.exp(-(edge / .26) ** 2) * where)[..., None]
    light = line * colour(110, 205, 255) + halo ** 2 * colour(8, 46, 104)
    return picture * (1 - .8 * line) + light, light


def figure(rng, size, reach):
    """What a bolt draws where it lands: it forks at each step, thinner and thinner. White on black."""
    image = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(image)

    def run(x, y, a, left, width):
        while left > 0:
            q = rng.uniform(14, 34)
            a += rng.uniform(-.55, .55)
            nx, ny = x + math.cos(a) * q, y + math.sin(a) * q
            draw.line((x, y, nx, ny), fill=255, width=max(1, round(width)))
            x, y, left, width = nx, ny, left - q, width * .94
            if rng.random() < .46 and width > 1.3:
                run(x, y, a + rng.choice((-1, 1)) * rng.uniform(.45, 1.1), left * rng.uniform(.35, .75), width * .62)
    start, arms = rng.uniform(0, 6.28), rng.choice((4, 5, 6))
    for k in range(arms):
        run(size / 2, size / 2, start + k * 6.28 / arms + rng.uniform(-.35, .35), reach * rng.uniform(.55, 1), 9)
    return image


def figures():
    """Six of them, ten tiles wide, burnt into the sand: dark glass, and a light that stays."""
    for i in range(6):
        image = figure(random.Random(750 + i), 1280, 560).resize((640, 640), Image.LANCZOS)
        soft = lambda q: np.asarray(image.filter(ImageFilter.GaussianBlur(q))) / 255.
        yy, xx = np.mgrid[0:640, 0:640]
        far = np.hypot(xx - 320, yy - 320)
        fade = np.clip((318 - far) / 110, 0, 1)
        core, burnt = step(soft(1), .10, .55), step(soft(6) * 2.2, .05, .7)
        middle = np.exp(-(far / 46) ** 2)
        picture = colour(14, 20, 40) * (1 - core[..., None]) + colour(44, 84, 140) * core[..., None]
        alpha = np.clip(np.maximum(core * .9, burnt * .62) + .5 * middle, 0, .92) * fade
        save(np.dstack([picture, alpha * 255]), "terrain", "ion", f"figure-{i + 1}.png")
        heat = np.clip(core * (.22 + .78 * np.exp(-far / 120)) + .30 * soft(5) + .55 * soft(18) + .25 * middle, 0, 1) * fade * 170
        heat = np.where(heat < 3, 0, heat)
        white = (core * np.exp(-far / 150))[..., None]
        save(np.dstack([np.where(heat[..., None] > 0, AZURE * (1 - white) + SPARK * white, 0), heat]), "terrain", "ion", f"figure-{i + 1}-glow.png")


def scorches():
    """Four rounds of burnt sand, six tiles wide, with beads of glass."""
    for i in range(4):
        size, tiles = 384, 6
        yy, xx = (np.mgrid[0:size, 0:size] + .5) / size * tiles - tiles / 2
        around = np.arctan2(yy, xx)
        rng = np.random.default_rng(770 + i)
        rays = sum(math.pow(.7, k) * np.cos((5 + 4 * k) * around + rng.uniform(0, 6.28)) for k in range(4)) / 2.2
        far = np.hypot(xx, yy * 1.15) * (1 - .22 * rays) + .22 * noise(780 + i, .9, 4, size, tiles)
        burnt, pit = np.clip(1.15 * np.exp(-(far / 1.25) ** 2), 0, .86), 1 - step(far, .30, .62)
        picture = colour(12, 14, 26) * (1 - pit[..., None]) + colour(16, 30, 62) * pit[..., None]
        bead = np.zeros((size, size))
        for _ in range(34):
            a, d, q = rng.uniform(0, 6.28), 1.9 * math.sqrt(rng.uniform(.03, 1)), rng.uniform(.03, .09)
            bead = np.maximum(bead, np.clip(1 - np.hypot(xx - d * math.cos(a), yy - d * math.sin(a)) / q, 0, 1) ** .6)
        picture = picture * (1 - bead[..., None]) + colour(90, 150, 210) * bead[..., None]
        save(np.dstack([picture, np.maximum(burnt, bead) * 255]), "terrain", "ion", f"scorch-{i + 1}.png")
        glow = np.clip(bead * .8 + pit * .10 + .14 * np.exp(-(far / .9) ** 2), 0, 1) * 150
        glow = np.where(glow < 3, 0, glow)
        save(np.dstack([np.where(glow[..., None] > 0, AZURE * .6 + SPARK * .4, 0), glow]), "terrain", "ion", f"scorch-{i + 1}-glow.png")


def strike():
    """The flash in the glass of a crater, 24 pictures of 8 tiles: the cracks run from the
    needle, burn white, then cool; a ring leaves over the ground."""
    size, tiles = 256, 8
    yy, xx = (np.mgrid[0:size, 0:size] + .5) / size * tiles - tiles / 2
    far = np.hypot(xx, yy)
    pool = 1 - step(np.hypot(xx, yy - .25) + .12 * noise(790, 1, 3, size, tiles), 1.45, 1.75)
    image = Image.new("L", (size * 4, size * 4), 0)
    for k in range(3):
        image.paste(255, (0, 0), figure(random.Random(795 + k), size * 4, 300))
    lines = np.asarray(image.filter(ImageFilter.GaussianBlur(1.5)).resize((size, size), Image.LANCZOS)) / 255.
    halo = np.asarray(image.filter(ImageFilter.GaussianBlur(14)).resize((size, size), Image.LANCZOS)) / 255.
    o = Image.new("RGB", (size * 6, size * 4))
    for f in range(24):
        t = f * 5 / 60
        light = pool * step(t * 14 - far, 0, .6) * np.exp(-t * 1.5) * (1 if f < 23 else .4) * (1 - t / 2.05)
        ring = np.exp(-((far - t * 5) / .18) ** 2) * math.exp(-t * 3.2) * (1 - step(far, 3.0, 3.9))
        rgb = (lines * light)[..., None] * colour(.75, 1, 1.15) * 1.6 + ((.35 + halo) * light ** 1.5)[..., None] * colour(.10, .36, .95) * .9 + ring[..., None] * colour(.15, .5, 1)
        o.paste(Image.fromarray((np.clip(rgb, 0, 1) ** (1 / 1.6) * 255).astype("uint8")), (f % 6 * size, f // 6 * size))
    save(o, "entity", "ion", "crater-strike.png")


# ---------------------------------------------------------------- shared

GROUNDS = {"cendre": {"crust": lambda: basalt(False), "ember": lambda: basalt(True), "ropes": ropes, "ash": ash},
           "muta": {"flesh": flesh, "gut": gut, "rot": rot, "skin": skin},
           "ion": {"sand": sand, "drift": drift, "slate": slate, "glass": glass}}


def ground(moon, name):
    picture, light = GROUNDS[moon][name]()
    save(picture, "terrain", moon, f"ground-{name}.png")
    if light is not None:
        save(light, "terrain", moon, f"ground-{name}-light.png")


def luminance(c):
    return (c @ colour(.3, .59, .11))[..., None]


def tinted(c, strength, colours, lift=(0, 0, 0), grey=1):
    """More or less colour, then a tint, then a little light in the shadows."""
    return (luminance(c) * grey + (c - luminance(c)) * strength) * colour(*colours) + colour(*lift)


SKIES = {  # day, dusk, night
    "cendre": (lambda c: tinted(c, 1.08, (1.0, .93, .86)), lambda c: tinted(c, 1.10, (.88, .58, .44), (.02, .004, 0)),
               lambda c: tinted(c, .65, (.34, .22, .20), (.012, .003, .002), .85)),
    "muta": (lambda c: tinted(c, 1.05, (1.0, .92, .88)), lambda c: tinted(c, 1.05, (.80, .50, .58), (.012, 0, .010)),
             lambda c: tinted(c, .75, (.32, .17, .25), (.010, .001, .008), .85)),
    "ion": (lambda c: tinted(c, .95, (.86, .94, 1.08)), lambda c: tinted(c, 1.0, (.62, .60, .92), (.006, .004, .020)),
            lambda c: tinted(c, .70, (.19, .25, .42), (.002, .005, .016), .85)),
}


def sky(moon):
    """Colour tables of the game: 256 x 16, x = blue * 16 + red, y = green."""
    g, b, r = np.mgrid[0:16, 0:16, 0:16]
    cube = np.stack([r, g, b], -1).reshape(16, 256, 3) / 15.
    for name, change in zip(("day", "dusk", "night"), SKIES[moon]):
        save(np.clip(change(cube), 0, 1) * 255, "lut", f"{moon}-{name}.png")


JOBS = {**{f"{moon}:{name}": (ground, moon, name) for moon, names in GROUNDS.items() for name in names},
        **{moon + ":sky": (sky, moon) for moon in SKIES},
        "cendre:magma": (magma,), "cendre:fissures": (fissures,), "muta:veins": (veins,), "muta:puddles": (puddles,),
        "ion:figures": (figures,), "ion:scorches": (scorches,), "ion:strike": (strike,)}


def run(key):
    JOBS[key][0](*JOBS[key][1:])
    return key


if __name__ == "__main__":
    keys = sys.argv[1:] or list(JOBS)
    if "cendre:magma" in keys:  # it shares its own work out
        print("made", run(keys.pop(keys.index("cendre:magma"))))
    with ProcessPoolExecutor(6) as pool:
        for key in pool.map(run, keys):
            print("made", key)
