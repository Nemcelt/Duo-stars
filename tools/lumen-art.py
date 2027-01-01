"""All the art of Lumen, the moon of light: one command renders the models and
makes every sprite, icon, ground texture and colour table.

  python tools/lumen-art.py                 everything (about 3 minutes)
  python tools/lumen-art.py --skip-render   the sprites again from the last renders
  python tools/lumen-art.py --only pipe     one part (see PARTS), renders included
  python tools/lumen-art.py --sheet         pictures of it all: tmp/lumen-visuels.jpg and -2.jpg

Models: tools/models/lumen.py (raw pictures in tools/models/build/lumen/).
Lua: prototypes/satellite-economy/lumen-look.lua, which knows the frame sizes
below: change both together.
Writes graphics/entity/lumen, graphics/terrain/lumen, graphics/lut/lumen-*,
new files of graphics/icons and graphics/technology.

What the trial in the game taught (2027-01-01): a light is added to the body, so
a pale body burns to white: bodies are darkened (DIM) and lights held back (GAIN).
"""

import argparse
import math
import os
import random
import subprocess
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "tools", "models", "build", "lumen")
GFX = os.path.join(ROOT, "graphics")
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
# Parts rendered by one Blender each; run together they share the graphics card.
RENDERS = ["prism,lantern,rock", "pipe,shard", "cluster,research", "ore,icon", "oreicon"]
HUES = ["gold", "rose", "cyan", "violet"]
GAIN = {"R": .34, "G": .26, "B": .42, "W": .13, "cluster": .17, "shard": .22, "lantern": .22, "ore": .80}
DIM = {"prism": .62, "lantern": .62, "cluster": .72, "shard": .8, "rock": .85, "pipe": .85, "regolith": .98, "titanium": 1.0, "light-crystal": .95}
SHADOW = .62


def out(*path):
    full = os.path.join(GFX, *path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    return full


def save(image, *path):
    image.save(out(*path), optimize=True)


def raw(name, w, h):
    """A raw picture at the size of a sprite, w x h tiles (the height is stretched back)."""
    image = Image.open(os.path.join(RAW, name + ".png")).convert("RGBA")
    image = image.convert("RGBa").resize((round(w * 64), round(h * 64)), Image.LANCZOS)  # premultiplied
    return image.convert("RGBA")


def body(name, w, h, dim, saturation=1.35):
    q = np.asarray(raw(name, w, h)).astype(float)
    grey = q[..., :3].mean(2, keepdims=True)
    q[..., :3] = np.clip((grey + (q[..., :3] - grey) * saturation) * dim, 0, 255)
    return Image.fromarray(q.astype("uint8"), "RGBA")


def shadow(name, w, h, strength=SHADOW):
    a = np.asarray(raw(name, w, h).getchannel("A")).astype(float) * strength
    o = np.zeros((*a.shape, 4), "uint8")
    o[..., 3] = a
    return Image.fromarray(o, "RGBA")


def blur(a, r):
    kernel = np.exp(-.5 * (np.arange(-3 * r, 3 * r + 1) / r) ** 2)
    kernel /= kernel.sum()
    for axis in (0, 1):
        a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r), kernel, "valid"), axis, a)
    return a


def glow(name, w, h, gain, halo=((4, .5), (13, .5), (28, .45))):
    """One light as an additive sprite: the picture in linear light, with a halo that dies out before the edge."""
    a = np.asarray(raw(name, w, h)).astype(float) / 255
    linear = (a[..., :3] * a[..., 3:]) ** 2.2
    hot = np.clip(linear - .1, 0, 1)
    for r, k in halo:
        linear = linear + k * blur(hot, r)
    linear = linear * np.clip(linear.max(2, keepdims=True) / .05, 0, 1)
    c = np.clip(linear * gain, 0, 1) ** (1 / 2.2)
    height, width = c.shape[:2]
    y, x = np.mgrid[0:height, 0:width]
    edge = np.minimum(np.minimum(x, width - 1 - x), np.minimum(y, height - 1 - y)) / 24
    c = c * edge.clip(0, 1)[..., None]
    m = c.max(2, keepdims=True)
    return Image.fromarray((np.concatenate([c / np.maximum(m, 1e-4), m], 2) * 255).astype("uint8"), "RGBA")


def sheet_of(frames, columns):
    w, h = frames[0].size
    o = Image.new("RGBA", (w * columns, h * math.ceil(len(frames) / columns)), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        o.paste(frame, (i % columns * w, i // columns * h))
    return o


# ---------------------------------------------------------------- entities

def prism():
    save(body("prism-S", 6, 6, DIM["prism"]).crop((64, 64, 320, 320)), "entity", "lumen", "prism.png")  # 4x4 tiles
    save(shadow("prism-shadow", 6, 6).crop((64, 64, 384, 320)), "entity", "lumen", "prism-shadow.png")  # 5x4, to the right
    for k, name in zip("RGBW", ("red", "green", "blue", "white")):
        save(glow("prism-" + k, 6, 6, GAIN[k]), "entity", "lumen", f"prism-{name}.png")
    save(sheet_of([body(f"prism-ring{i:02d}-S", 1.5, 1.5, .8) for i in range(24)], 8), "entity", "lumen", "prism-rings.png")


def lantern():
    save(body("lantern-S", 4, 4, DIM["lantern"]), "entity", "lumen", "lantern.png")
    save(shadow("lantern-shadow", 4, 4), "entity", "lumen", "lantern-shadow.png")
    save(glow("lantern-W", 4, 4, GAIN["lantern"]), "entity", "lumen", "lantern-glow.png")


PIPE_W, PIPE_H, PIPE_AT = 2.25, 2, (.2, -.2)
ARMS = ["EW", "EW", "NS", "NS", "", "NE", "NW", "SE", "SW", "WEN", "WES", "NSE", "NSW", "NESW", "N", "S", "E", "W"]


def pipe_frame(name, arms):
    """A pipe over its own shadow; the shadow stops at the tile edge where the next pipe draws its own."""
    top = np.asarray(body(name + "-S", PIPE_W, PIPE_H, DIM["pipe"], 1.1)).astype(float) / 255
    dark = np.asarray(raw(name + "-shadow", PIPE_W, PIPE_H).getchannel("A")).astype(float) / 255 * .55
    height, width = dark.shape
    x = (np.arange(width) + .5) / 64 - PIPE_W / 2 + PIPE_AT[0]
    y = ((np.arange(height) + .5) / 64 - PIPE_H / 2 + PIPE_AT[1])[:, None]
    for arm, outside in (("E", x > .5), ("W", x < -.5), ("N", y < -.5), ("S", y > .5)):
        if arm in arms:
            dark = dark * ~outside
    dark = dark * (top[..., 3] < .03)  # never over the glass: the light is drawn under this sprite
    alpha = top[..., 3] + dark * (1 - top[..., 3])
    color = top[..., :3] * (top[..., 3] / np.maximum(alpha, 1e-4))[..., None]
    return Image.fromarray((np.dstack([color, alpha]) * 255).astype("uint8"), "RGBA")


def pipe(moon="lumen", name="light-pipe", inside=(9, 8, 15)):
    save(sheet_of([pipe_frame(f"pipe{i:02d}", arms) for i, arms in enumerate(ARMS)], 6), "entity", moon, name + ".png")
    save(sheet_of([pipe_frame(f"ground{i}", arm) for i, arm in enumerate("NESW")], 4), "entity", moon, name + "-to-ground.png")
    window = Image.new("RGBA", (96, 22), (*inside, 255))  # the dark inside, a tile and a half long
    save(window, "entity", moon, name + "-window-h.png")
    save(window.rotate(90, expand=True), "entity", moon, name + "-window-v.png")


def cluster():
    for hue in HUES:
        names = [f"cluster-{hue}-{v}" for v in (1, 2, 3)]
        save(sheet_of([body(n + "-S", 4, 4, DIM["cluster"]) for n in names], 3), "entity", "lumen", f"cluster-{hue}.png")
        save(sheet_of([shadow(n + "-shadow", 4, 4) for n in names], 3), "entity", "lumen", f"cluster-{hue}-shadow.png")
        save(sheet_of([glow(n + "-E", 4, 4, GAIN["cluster"]) for n in names], 3), "entity", "lumen", f"cluster-{hue}-glow.png")
    # a soft spark that rises from the crystals, tinted by the game
    y, x = np.mgrid[0:128, 0:128]
    d = np.hypot(x - 63.5, y - 63.5) / 64
    spark = np.dstack([np.full((128, 128, 3), 255), np.clip(1 - d, 0, 1) ** 4 * 255]).astype("uint8")
    save(Image.fromarray(spark, "RGBA").resize((32, 32), Image.LANCZOS), "entity", "lumen", "spark.png")


def shard():
    names = [f"shard-{hue}-{v}" for hue in HUES for v in (1, 2)]
    save(sheet_of([body(n + "-S", 1.5, 1.5, DIM["shard"]) for n in names], 8), "entity", "lumen", "shards.png")
    save(sheet_of([glow(n + "-E", 1.5, 1.5, GAIN["shard"], ((3, .5), (9, .4))) for n in names], 8), "entity", "lumen", "shards-glow.png")


def rock():
    for key, count, w, h in (("rock", 3, 4, 3), ("pebble", 6, 1.5, 1.5)):
        names = [f"{key}-{v + 1}" for v in range(count)]
        save(sheet_of([body(n + "-S", w, h, DIM["rock"], 1.15) for n in names], count), "entity", "lumen", key + "s.png")
        save(sheet_of([shadow(n + "-shadow", w, h) for n in names], count), "entity", "lumen", key + "s-shadow.png")


ORE_DUST = {"regolith": ((176, 166, 198), .50), "titanium": ((62, 84, 128), .20), "light-crystal": ((120, 84, 50), .22)}


def ore(moon="lumen", kinds=None, shining=("light-crystal",)):
    """Deposits, as in the base game: 8 stages down (from full to nearly empty), 8 variations across, 128 px a frame.
    Lumps over their shadow, over a dust that thins out with the deposit. kinds: {name: (dust, its strength, DIM)}."""
    for kind, (color, strength, dim) in (kinds or {k: (*v, DIM[k]) for k, v in ORE_DUST.items()}).items():
        top = np.asarray(body(f"ore-{kind}-S", 16, 16, dim, 1.15)).astype(float) / 255
        dark = np.asarray(raw(f"ore-{kind}-shadow", 16, 16).getchannel("A")).astype(float) / 255 * .6
        rng = np.random.default_rng(7)
        y, x = np.mgrid[0:1024, 0:1024]
        reach = np.hypot((x % 128 - 64) / 50, (y % 128 - 66) / 40)
        cloud = blur(rng.random((1024, 1024)), 5)
        cloud = (cloud - cloud.mean()) / cloud.std()
        dust = np.clip(1.15 - reach ** 2 + .30 * cloud, 0, 1) * np.linspace(1, .35, 8)[y // 128] * strength
        color_ = np.array(color) / 255 * (1 + .05 * cloud[..., None])
        alpha = np.zeros((1024, 1024, 1))
        rgb = np.zeros((1024, 1024, 3))
        for c, a in ((color_, dust), (np.zeros(3), dark), (top[..., :3], top[..., 3])):  # from the ground up
            a = a[..., None]
            rgb, alpha = c * a + rgb * (1 - a), a + alpha * (1 - a)
        o = np.concatenate([np.clip(rgb / np.maximum(alpha, 1e-4), 0, 1), alpha], 2)
        o[alpha[..., 0] < .02] = 0
        save(Image.fromarray((o * 255).astype("uint8"), "RGBA"), "entity", moon, f"ore-{kind}.png")
    for kind in shining:
        light = glow(f"ore-{kind}-E", 16, 16, GAIN["ore"], ((3, .5), (8, .5)))
        faint = np.asarray(light).copy()
        faint[..., :3] = np.minimum(255, (faint[..., :3].astype(int) + 8) // 16 * 16)  # the hue in few steps: half the weight
        faint[faint[..., 3] < 4] = 0
        save(Image.fromarray(faint, "RGBA"), "entity", moon, f"ore-{kind}-glow.png")


def research():
    for name in ("refining", "power", "processors", "rocket"):
        save(fitted(os.path.join(RAW, next(f for f in os.listdir(RAW) if f.startswith("icon-research-" + name))), 256, .98).convert("RGBA"),
             "technology", f"duo-stars-lumen-{name}.png")


# ---------------------------------------------------------------- ground

TILE = 64  # pixels of a tile
SIDE = 8  # tiles of a texture
WORK = 1024  # computed at twice the size
VARIANTS = 4
# name: (crystals per texture, stretch, tilt, crack, bumps, colour)
GROUND = {
    "flat": (34, 1.0, .55, 1.0, .30, (66, 60, 85)),
    "crests": (80, 2.1, 1.15, .7, .35, (73, 62, 80)),
    "lumpy": (330, 1.0, 1.25, .6, .35, (57, 52, 75)),
    "patchy": (46, 1.0, .6, .9, .30, (67, 56, 78)),
}


def smooth_noise(seed, scale, octaves=5):
    """Noise that wraps around, from -1 to 1, in waves of about `scale` tiles."""
    spectrum = np.fft.fft2(np.random.default_rng(seed).normal(size=(WORK, WORK)))
    f = np.fft.fftfreq(WORK) * WORK
    k = np.hypot(*np.meshgrid(f, f)) * scale / SIDE
    a = np.real(np.fft.ifft2(spectrum * np.where(k < 1, np.exp(-2 * (1 - k) ** 2), np.maximum(k, 1e-6) ** -1.7) * (k < 2 ** octaves)))
    return a / np.abs(a).max()


def crystals(count, stretch, seed, border_seed):
    """A floor of crystals that wraps around. The crystals near the edge depend on `border_seed` only, so
    that any texture of a kind can lie beside any other. Returns cell, distance to the joint, offsets."""
    def scatter(s):
        rng = np.random.default_rng(s)
        points = np.zeros((count, 2))
        for i in range(count):  # best of a few: evenly spread
            tries = rng.random((12, 2))
            if i:
                d = np.abs(tries[:, None] - points[None, :i])
                d = np.minimum(d, 1 - d)
                tries = tries[[np.argmax((d ** 2).sum(2).min(1))]]
            points[i] = tries[0]
        return points
    margin = 1.35 / SIDE
    edge, inner = scatter(border_seed), scatter(seed)
    near = lambda p: np.minimum(p, 1 - p).min(1) < margin
    edge, inner = edge[near(edge)], inner[~near(inner)]
    points = np.concatenate([edge, inner])
    traits = np.concatenate([np.random.default_rng(border_seed + 1).normal(size=(len(edge), 4)),
                             np.random.default_rng(seed + 1).normal(size=(len(inner), 4))])
    warp = [.012 * smooth_noise(border_seed + 2 + i, .9) for i in (0, 1)]
    y, x = np.mgrid[0:WORK, 0:WORK].astype(np.float32) / WORK
    x, y = (x + warp[0]).astype(np.float32), (y + warp[1]).astype(np.float32)
    first, second = np.full((WORK, WORK), 9., np.float32), np.full((WORK, WORK), 9., np.float32)
    cell, ox, oy = np.zeros((WORK, WORK), int), np.zeros((WORK, WORK), np.float32), np.zeros((WORK, WORK), np.float32)
    reach = min(WORK // 2, int(WORK * (3.4 * math.sqrt(stretch / count) + .02)))  # a crystal only matters around itself
    for i, (px, py) in enumerate(points):
        window = np.ix_(*(np.arange(int(p * WORK) - reach, int(p * WORK) + reach) % WORK for p in (py, px)))
        dx, dy = (x[window] - px + .5) % 1 - .5, (y[window] - py + .5) % 1 - .5
        d, before = np.hypot(dx, dy * stretch), first[window]
        closer = d < before
        second[window] = np.where(closer, before, np.minimum(second[window], d))
        for target, value in ((cell, i), (ox, dx), (oy, dy), (first, d)):
            target[window] = np.where(closer, value, target[window])
    return cell, (second - first) * SIDE, ox * SIDE, oy * SIDE, traits


def ground_texture(job):
    kind, variant = job
    count, stretch, tilt, crack, bumps, color = GROUND[kind]
    base = 1000 * (1 + list(GROUND).index(kind))
    cell, joint, ox, oy, traits = crystals(count, stretch, base + 50 + 7 * variant, base)
    trait = traits[cell]
    # the noise of every variant is the same at the edge
    y, x = np.mgrid[0:WORK, 0:WORK] / WORK
    inside = np.clip((np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) * SIDE - .3) / 1.0, 0, 1)
    inside = inside * inside * (3 - 2 * inside)

    def noise(i, scale):
        return smooth_noise(base + 10 + i, scale) * (1 - inside) + smooth_noise(base + 300 + 20 * variant + i, scale) * inside
    groove = np.exp(-(joint / .032) ** 2)
    # each slab is itself a crystal, cut in small facets
    facet, facet_joint, fx, fy, facets = crystals(count * 5, stretch, base + 51 + 7 * variant, base + 5)
    small = facets[facet]
    height = (trait[..., 0] * ox + trait[..., 1] * oy) * tilt * .11 + (small[..., 0] * fx + small[..., 1] * fy) * tilt * .10
    height = height + bumps * .07 * noise(0, .5) - crack * .035 * groove
    tone = 1 + .05 * np.clip(trait[..., 2], -1.6, 1.6) + .12 * noise(1, 3)
    if kind == "patchy":  # dust settled over half of the slabs
        dust = np.clip(noise(2, 2.6) * 5 + .4, 0, 1)
        height = height * (1 - .8 * dust) + .02 * dust * noise(3, .22)
        groove, tone = groove * (1 - .85 * dust), tone * (1 - .5 * dust) + .58 * dust
    sx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * WORK / SIDE / 2
    sy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * WORK / SIDE / 2
    light = (.62 * sx + .30 * sy + .72) / np.sqrt(sx ** 2 + sy ** 2 + 1)  # the sun is to the left, a little to the north
    shade = np.clip(.30 + .97 * light, .25, 2.2) * tone * (1 - .32 * crack * groove)
    hue = np.array(color, float) * (1 + .045 * np.clip(trait[..., 3], -1.5, 1.5)[..., None] * np.array([1, -.1, -.7]))
    ridge = np.clip((light - .93) / .15, 0, 1) * np.clip(1 - np.minimum(joint, facet_joint) / .07, 0, 1)  # edges that catch the light
    rgb = hue * shade[..., None] + ridge[..., None] * np.array([34, 30, 48])
    rgb = rgb.reshape(WORK // 2, 2, WORK // 2, 2, 3).mean((1, 3))
    rng = np.random.default_rng(base + 900 + variant)
    for _ in range(46):  # glints of crystal dust
        gx, gy = rng.integers(20, 492, 2)
        rgb[gy, gx] += np.array([[110, 60, 90], [50, 90, 120], [110, 95, 60]])[rng.integers(3)]
    return rgb


def ground():
    jobs = [(kind, v) for kind in GROUND for v in range(VARIANTS)]
    with ProcessPoolExecutor(6) as pool:
        textures = list(pool.map(ground_texture, jobs))
    for i, kind in enumerate(GROUND):
        row = np.concatenate(textures[i * VARIANTS:(i + 1) * VARIANTS], 1)
        row = row * (np.array(GROUND[kind][5]) / row.mean((0, 1)))  # each kind at its own mean colour
        save(Image.fromarray(np.clip(row, 0, 255).astype("uint8"), "RGB"), "terrain", "lumen", f"ground-{kind}.png")


VEIN_COLORS = [(255, 120, 30), (230, 50, 200), (50, 130, 255)]


def veins():
    """Nine glowing cracks, 10 tiles wide, in three colours."""
    for i in range(9):
        rng, size = random.Random(20 + i), 1280
        image = Image.new("L", (size, size), 0)
        draw = ImageDraw.Draw(image)

        def crack(x, y, a, n, w):
            for k in range(n):
                a += rng.uniform(-.38, .38)
                q = rng.uniform(22, 44)
                nx, ny, width = x + math.cos(a) * q, y + math.sin(a) * q, max(1.5, w * (1 - k / n) + 1)
                draw.line((x, y, nx, ny), fill=255, width=int(width))
                draw.ellipse((nx - width / 2, ny - width / 2, nx + width / 2, ny + width / 2), fill=255)
                x, y = nx, ny
                if n > 7 and rng.random() < .18:
                    crack(x, y, a + rng.choice((-1, 1)) * rng.uniform(.5, 1.1), n // 2, width * .7)
        a = rng.uniform(0, 6.28)
        for k in range(rng.choice((2, 3))):
            crack(size / 2, size / 2, a + k * 2.1 + rng.uniform(-.3, .3), 17, 15)
        image = image.resize((640, 640), Image.LANCZOS)
        core = np.asarray(image) / 255.
        light = core * .95
        for r, k in ((3, .6), (12, .9), (34, 1.3)):
            light = light + k * np.asarray(image.filter(ImageFilter.GaussianBlur(r))) / 255.
        yy, xx = np.mgrid[0:640, 0:640]
        light = light * np.clip((320 - np.hypot(xx - 320, yy - 320)) / 90, 0, 1)
        rgb = np.clip(np.array(VEIN_COLORS[i % 3]) / 255. + core[..., None] * .12, 0, 1)
        alpha = (np.clip(light, 0, 1) * 235).astype("uint8")
        rgb = np.where(alpha[..., None] > 0, rgb, 0)
        save(Image.fromarray(np.dstack([(rgb * 255).astype("uint8"), alpha]), "RGBA"), "terrain", "lumen", f"vein-{i + 1}.png")


# ---------------------------------------------------------------- sky

def luminance(c):
    return (c @ np.array([.3, .59, .11]))[..., None]


SKY = {
    "day": lambda c: (luminance(c) + (c - luminance(c)) * 1.1) * np.array([.97, .93, 1.0]),
    "dusk": lambda c: (luminance(c) + (c - luminance(c)) * 1.05) * np.array([.80, .58, .78]) + np.array([.015, 0, .02]),
    "night": lambda c: (luminance(c) * .85 + (c - luminance(c)) * .6) * np.array([.24, .21, .36]) + np.array([.004, .002, .012]),
}


def sky():
    """Colour tables of the game: 256 x 16, x = blue * 16 + red, y = green."""
    g, b, r = np.mgrid[0:16, 0:16, 0:16]
    cube = np.stack([r, g, b], -1).reshape(16, 256, 3) / 15.
    for name, change in SKY.items():
        save(Image.fromarray((np.clip(change(cube), 0, 1) * 255).astype("uint8"), "RGB"), "lut", f"lumen-{name}.png")


# ---------------------------------------------------------------- icons

ICONS = {  # raw picture: icon
    "light-red-SR": "light-red", "light-green-SG": "light-green", "light-blue-SB": "light-blue", "light-white-SW": "light-white",
    "raw-titanium-S": "raw-titanium", "titanium-sponge-S": "titanium-sponge", "titanium-chloride-S": "titanium-chloride",
    "prism-SRGBWE": "lumen-prism", "flux-lantern-SRGBWE": "lumen-lantern", "light-pipe-SRGB": "light-pipe",
    "light-pipe-to-ground-SRGB": "light-pipe-to-ground",
    **{f"cluster-{hue}-SE": "light-crystal-cluster-" + hue for hue in HUES},
}


def fitted(path, size, fill=.95):
    image = Image.open(path).convert("RGBA")
    if image.width > image.height * 1.3:  # seen at 45 degrees: the height is stretched back, as for the sprites
        image = image.resize((image.width, round(image.height * math.sqrt(2))), Image.LANCZOS)
    image = image.crop(image.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox())
    k = size * fill / max(image.size)
    image = image.convert("RGBa").resize((max(1, round(image.width * k)), max(1, round(image.height * k))), Image.LANCZOS)
    square = Image.new("RGBa", (size, size))
    square.paste(image, ((size - image.width) // 2, (size - image.height) // 2))
    return square


def save_icon(source, name):
    """64 px and its three mipmaps side by side."""
    big = fitted(os.path.join(RAW, source + ".png"), 256)
    strip = Image.new("RGBA", (120, 64), (0, 0, 0, 0))
    x = 0
    for size in (64, 32, 16, 8):
        strip.paste(big.resize((size, size), Image.LANCZOS).convert("RGBA"), (x, 0))
        x += size
    save(strip, "icons", f"duo-stars-{name}.png")


ORE_ICONS = [("regolith", "S", "regolith"), ("light-crystal", "SE", "light-crystal"), ("titanium", "S", "titanium-ore")]


def ore_icons():
    """The icon of each ore, then its three other pictures on belts."""
    for kind, group, name in ORE_ICONS:
        for v in range(4):
            save_icon(f"icon-ore-{kind}-{v}-{group}", name + (f"-{v}" if v else ""))


def icons():
    sources = {f"icon-{k}": v for k, v in ICONS.items()}
    sources["rock-3-S"] = "lumen-rock"
    for source, name in sources.items():
        save_icon(source, name)
    save(fitted(os.path.join(RAW, "icon-titanium-refining-S.png"), 256).convert("RGBA"), "technology", "duo-stars-titanium-refining.png")


PARTS = {"prism": prism, "lantern": lantern, "pipe": pipe, "cluster": cluster, "shard": shard, "rock": rock, "ore": ore, "oreicon": ore_icons, "research": research,
         "ground": ground, "veins": veins, "sky": sky, "icon": icons}


# ---------------------------------------------------------------- the picture of it all

def preview(path, width=30, height=18):
    """Everything on Lumen's ground, by day and by night, added up as the game does (an approximation)."""
    rng = np.random.default_rng(5)
    H, W = height * 64, width * 64
    load = lambda *p: np.asarray(Image.open(os.path.join(GFX, *p)).convert("RGBA")).astype(float) / 255
    base, lights = np.zeros((H, W, 3)), np.zeros((H, W, 3))

    def put(target, image, x, y, add=False, tint=(1, 1, 1)):
        h, w = image.shape[:2]
        x0, y0 = round(x * 64 - w / 2), round(y * 64 - h / 2)
        u0, v0, u1, v1 = max(0, -x0), max(0, -y0), min(w, W - x0), min(h, H - y0)
        if u1 <= u0 or v1 <= v0:
            return
        part, area = image[v0:v1, u0:u1], (slice(y0 + v0, y0 + v1), slice(x0 + u0, x0 + u1))
        a = part[..., 3:]
        target[area] = target[area] + part[..., :3] * a * tint if add else target[area] * (1 - a) + part[..., :3] * a * tint
        if not add:
            lights[area] *= 1 - a  # what stands in front hides the light behind

    textures = {k: load("terrain", "lumen", f"ground-{k}.png") for k in GROUND}
    for ty in range(0, height, 8):
        for tx in range(0, width, 8):
            kind = list(GROUND)[(tx // 8 + 2 * (ty // 8)) % 4]
            v = rng.integers(VARIANTS)
            put(base, textures[kind][:, v * 512:v * 512 + 512], tx + 4, ty + 4)
    for i, (x, y) in enumerate(((4, 13), (14.5, 15), (25, 4.5), (23, 13.5), (9, 3), (17, 5))):
        put(lights, load("terrain", "lumen", f"vein-{i + 1}.png"), x, y, True)
    falls = []

    def lamp(x, y, color, size, intensity):
        falls.append((x, y, color, size, intensity))

    frame = lambda image, w, i, h=None, columns=99: image[(i // columns) * (h or 0):((i // columns) + 1) * h if h else None, (i % columns) * w:(i % columns) * w + w]
    for k, (x, y) in enumerate(((27.5, 9), (2, 7.5), (20.5, 16))):
        put(base, frame(load("entity", "lumen", "rocks-shadow.png"), 256, k), x + .25, y - .1)
        put(base, frame(load("entity", "lumen", "rocks.png"), 256, k), x + .25, y - .1)
    for k in range(18):
        x, y = rng.uniform(0, width), rng.uniform(0, height)
        put(base, frame(load("entity", "lumen", "pebbles-shadow.png"), 96, k % 6), x + .1, y)
        put(base, frame(load("entity", "lumen", "pebbles.png"), 96, k % 6), x + .1, y)
    for k in range(20):
        x, y = rng.uniform(0, width), rng.uniform(0, height)
        put(base, frame(load("entity", "lumen", "shards.png"), 96, k % 8), x, y - .12)
        put(lights, frame(load("entity", "lumen", "shards-glow.png"), 96, k % 8), x, y - .12, True)
    hue = {"gold": (1, .62, .2), "rose": (1, .25, .55), "cyan": (.2, .75, 1), "violet": (.58, .28, 1)}
    for c, name in enumerate(HUES):
        sheets = [load("entity", "lumen", f"cluster-{name}{s}.png") for s in ("-shadow", "", "-glow")]
        for v in range(3):
            x, y = 2 + v * 2.6 + c * 7.3 + (.4 if v == 1 else 0), 2.4 + (v % 2) * 1.5
            put(base, frame(sheets[0], 256, v), x + .25, y - .45)
            put(base, frame(sheets[1], 256, v), x + .25, y - .45)
            put(lights, frame(sheets[2], 256, v), x + .25, y - .45, True)
            lamp(x, y - .6, hue[name], 15, .95)
    color = {"r": (1, .10, .14), "g": (.12, 1, .30), "b": (.12, .35, 1), "w": (1, .92, .75)}
    sockets, socket_shadows = load("entity", "families", "pipe", "pipe-1-sockets.png"), load("entity", "families", "pipe", "pipe-1-socket-shadows-shadow.png")
    pipes, grounds = load("entity", "lumen", "light-pipe.png"), load("entity", "lumen", "light-pipe-to-ground.png")
    window_h, window_v = load("entity", "lumen", "light-pipe-window-h.png"), load("entity", "lumen", "light-pipe-window-v.png")
    kinds = ["wh", "h", "v", "wv", "single", "NE", "NW", "SE", "SW", "WEN", "WES", "NSE", "NSW", "NESW", "N", "S", "E", "W"]

    def line(x, y, kind, c):
        if kind in ("wh", "wv"):
            put(base, window_h if kind == "wh" else window_v, x, y - .25)
            a, b = (48, 9) if kind == "wh" else (9, 48)
            cx, cy = round(x * 64), round((y - .25) * 64)
            lights[cy - b:cy + b, cx - a:cx + a] = np.array(color[c]) * .95
        i = kinds.index(kind)
        sprite = pipes[i // 6 * 128:i // 6 * 128 + 128, i % 6 * 144:i % 6 * 144 + 144]
        put(base, sprite, x + .2, y - .2)

    def machine(x, y, lit):
        for i, (dx, dy) in ((0, (-1, -2)), (0, (1, -2)), (3, (-2, 0)), (1, (2, 0))):
            put(base, frame(socket_shadows, 136, i), x + dx, y + dy - .21875) if socket_shadows.shape[1] == 544 else None
            put(base, frame(sockets, 136, i), x + dx, y + dy - .21875)
        put(base, load("entity", "lumen", "prism-shadow.png"), x + .5, y)
        put(base, load("entity", "lumen", "prism.png"), x, y)
        put(base, load("entity", "lumen", "prism-rings.png")[:96, :96], x, y - .56)
        for k, name, at in (("r", "red", (-.9, -.8)), ("g", "green", (0, .3)), ("b", "blue", (.9, -.8)), ("w", "white", (0, -.3))):
            if k in lit:
                put(lights, load("entity", "lumen", f"prism-{name}.png"), x, y, True, color[k])
                lamp(x + at[0], y + at[1], color[k], 17, .45 if k == "w" else .9)
        for i, (dx, dy) in ((2, (-1, 2)), (2, (1, 2))):
            put(base, frame(sockets, 136, i), x + dx, y + dy - .21875)

    machine(6.5, 9.5, "rgb")
    machine(14.5, 9.5, "r")
    machine(20.5, 9.5, "g")
    machine(25.5, 14.5, "b")
    machine(3, 15, "w")
    for x, k in ((8.5, "wh"), (9.5, "h"), (10.5, "wh"), (11.5, "h"), (12.5, "wh")):
        line(x, 9.5, k, "b")
    for y, k in ((11.5, "wv"), (12.5, "v"), (13.5, "wv")):
        line(5.5, y, k, "r")
    line(5.5, 14.5, "NE", "r")
    for x, k in ((6.5, "wh"), (7.5, "WES"), (8.5, "wh"), (9.5, "h"), (10.5, "wh")):
        line(x, 14.5, k, "r")
    line(7.5, 15.5, "wv", "r")
    line(7.5, 16.5, "N", "r")
    line(11.5, 14.5, "NW", "r")
    line(11.5, 13.5, "wv", "r")
    line(11.5, 12.5, "S", "r")
    for i, (x, y) in enumerate(((10, 17), (11.5, 17), (13, 17), (14.5, 17))):
        put(base, frame(grounds, 144, i), x + .2, y - .2)
    for x, y in ((17.5, 13.5), (28, 17)):
        for name in ("lantern-shadow.png", "lantern.png"):
            put(base, load("entity", "lumen", name), x, y)
        put(lights, load("entity", "lumen", "lantern-glow.png"), x, y, True)
        lamp(x, y - .4, color["w"], 12, .8)

    yy, xx = np.mgrid[0:H, 0:W] / 64
    lit = np.zeros((H, W, 3))
    for x, y, c, size, intensity in falls:
        lit += np.clip(1 - np.hypot(xx - x, yy - y) / (size / 2), 0, 1)[..., None] ** 2 * np.array(c) * intensity
    pictures = []
    for name, strength in (("night", 1.0), ("day", .25)):
        picture = SKY[name](base) + base * np.clip(lit, 0, 1.2) * strength + lights
        pictures.append(Image.fromarray((np.clip(picture, 0, 1) * 255).astype("uint8")))
    strip = Image.new("RGB", (W, 200), (28, 26, 36))
    names = list(ICONS.values()) + ["lumen-rock"]
    for i, name in enumerate(names):
        icon = Image.open(os.path.join(GFX, "icons", f"duo-stars-{name}.png")).convert("RGBA")
        x = 20 + i * 104
        strip.paste(icon.crop((0, 0, 64, 64)).resize((96, 96), Image.LANCZOS), (x, 12), icon.crop((0, 0, 64, 64)).resize((96, 96), Image.LANCZOS))
        small = icon.crop((64, 0, 96, 32))
        strip.paste(small, (x + 32, 130), small)
    tech = Image.open(os.path.join(GFX, "technology", "duo-stars-titanium-refining.png")).resize((180, 180), Image.LANCZOS)
    strip.paste(tech, (W - 190, 10), tech)
    o = Image.new("RGB", (W, 2 * H + 200))
    for i, picture in enumerate(pictures):
        o.paste(picture, (0, i * H))
    o.paste(strip, (0, 2 * H))
    o.save(path, quality=90)


def preview_ores(path):
    """The three deposits, from rich to poor, by night and by day, and the research pictures."""
    W, H = 30 * 64, 10 * 64
    load = lambda *p: np.asarray(Image.open(os.path.join(GFX, *p)).convert("RGBA")).astype(float) / 255
    rng = np.random.default_rng(3)
    ground_ = load("terrain", "lumen", "ground-flat.png")[..., :3]
    base = np.concatenate([np.concatenate([ground_[:, v * 512:v * 512 + 512] for v in (i, 1 - i, 2 + i, 3 - i)], 1) for i in (0, 1)], 0)[:H, :W]
    base, lights = base.copy(), np.zeros((H, W, 3))
    for k, kind in enumerate(ORE_DUST):
        picture = load("entity", "lumen", f"ore-{kind}.png")
        shine = load("entity", "lumen", "ore-light-crystal-glow.png") if kind == "light-crystal" else None
        for ty in range(1, 9):
            for tx in range(1, 9):
                x, y = k * 10 + tx, ty
                d = math.hypot((tx - 4.5) / 4.2, (ty - 4.5) / 4.2)
                if d > 1.02:
                    continue
                stage, v = min(7, int(d * 8)), rng.integers(8)
                area = (slice(y * 64, y * 64 + 128), slice(x * 64, x * 64 + 128))
                frame = (slice(stage * 128, stage * 128 + 128), slice(v * 128, v * 128 + 128))
                a = picture[frame][..., 3:]
                base[area] = base[area] * (1 - a) + picture[frame][..., :3] * a
                lights[area] *= 1 - a
                if shine is not None:
                    lights[area] += shine[frame][..., :3] * shine[frame][..., 3:]
    o = Image.new("RGB", (W, 2 * H + 470), (28, 26, 36))
    for i, (name, strength) in enumerate((("night", .85), ("day", .35))):
        picture = np.clip(SKY[name](base) + lights * strength, 0, 1)
        o.paste(Image.fromarray((picture * 255).astype("uint8")), (0, i * H))
    for i, name in enumerate(("lumen-refining", "lumen-power", "lumen-processors", "lumen-rocket", "titanium-refining")):
        image = Image.open(os.path.join(GFX, "technology", f"duo-stars-{name}.png")).convert("RGBA")
        o.paste(image, (40 + i * 375, 2 * H + 22), image)
        small = image.resize((64, 64), Image.LANCZOS)
        o.paste(small, (40 + i * 375 + 270, 2 * H + 120), small)
    x = 40
    for name in [n for _, _, n in ORE_ICONS] + ["raw-titanium"]:  # the last one to compare with the ore
        for suffix in ("", "-1", "-2", "-3") if name != "raw-titanium" else ("",):
            image = Image.open(os.path.join(GFX, "icons", f"duo-stars-{name}{suffix}.png")).convert("RGBA")
            for size, at in ((64, 0), (32, 64)):
                part = image.crop((at, 0, at + size, size))
                part = part.resize((96, 96), Image.LANCZOS) if size == 64 else part
                o.paste(part, (x if size == 64 else x + 32, 2 * H + (306 if size == 64 else 418)), part)
            x += 130
        x += 40
    o.save(path, quality=90)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", default=",".join(PARTS))
    parser.add_argument("--skip-render", action="store_true")
    parser.add_argument("--sheet", action="store_true", help="only the picture of it all")
    options = parser.parse_args()
    only = options.only.split(",")
    if not options.sheet:
        if not options.skip_render:
            os.makedirs(RAW, exist_ok=True)
            jobs = [",".join(p for p in group.split(",") if p in only) for group in RENDERS]
            runs = [subprocess.Popen([BLENDER, "--background", "--factory-startup", "--python-exit-code", "1", "--python",
                                      os.path.join(ROOT, "tools", "models", "lumen.py"), "--", RAW, job],
                                     stdout=subprocess.PIPE, text=True) for job in jobs if job]
            for run in runs:
                for text in run.communicate()[0].splitlines():
                    if text.startswith(("FIT", "LUMEN")) or "Error" in text:
                        print(text)
                if run.returncode:
                    raise SystemExit("Blender stopped: see above")
        for part in only:
            PARTS[part]()
            print("made", part)
    preview(os.path.join(ROOT, "tmp", "lumen-visuels.jpg"))
    preview_ores(os.path.join(ROOT, "tmp", "lumen-visuels-2.jpg"))


if __name__ == "__main__":
    main()
