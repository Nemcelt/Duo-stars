"""Binary turret: sprite sheets, coronas, lights and attack effects (run by make.py).

Reads the Blender frames of tools/models/binary.py (build/entity/binary-turret/)
and writes graphics/entity/binary-turret/:
  binary-base[-shadow|-glow].png           the drum and its claws
  binary-<state>[-glow|-light].png         the cage for each state (idle, wake, attack)
  binary-beam-<part>.png                   the blue core's beam (body 1-3, head, tail, start, ending)
  binary-nova.png, binary-nova-trail.png   the orange core's nova and its embers
  binary-burst.png, binary-burst-fire.png  the nova bursting: shock ring and fireball
plus the icon, the reward picture, and a preview (PNG and GIF) in tools/models/build/.

The glow sheets get what Blender does not draw: a bloom, the coronas of both
stars with streamers turning with the orbit, and the blue star's lens streak.
The effects are drawn here with numpy (they are light, not objects).
"""

import json
import math
import os

import numpy as np
from PIL import Image, ImageFilter

NAME = "duo-stars-binary-turret"
KEY = "binary-turret"
REL = "entity/binary-turret/binary-"
STATES = ("idle", "wake", "attack")
LIGHT_FRAME, LIGHT_PX_PER_TILE = 64, 8  # light frames: 8 tiles across, drawn at scale 4
ORANGE = np.array((1.0, 0.45, 0.10))
BLUE = np.array((0.35, 0.60, 1.0))


# ---------------------------------------------------------------- helpers

def arr(img, mode="RGBA"):
    return np.asarray(img.convert(mode)).astype(np.float32) / 255


def img(a, mode="RGBA"):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), mode)


def blur(rgb, radius):
    return arr(img(rgb, "RGB").filter(ImageFilter.GaussianBlur(radius)), "RGB")


def glow_rgba(rgb):
    """Additive layer: the colour, with the alpha its brightest channel."""
    rgb = np.clip(rgb, 0, 1)
    return img(np.dstack([rgb, rgb.max(axis=2)]))


def grid(w, h, cx=None, cy=None):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = xx - (w / 2 if cx is None else cx), yy - (h / 2 if cy is None else cy)
    return dx, dy, np.sqrt(dx * dx + dy * dy), np.arctan2(dy, dx)


def noise(w, h, cells, seed, octaves=4, periodic=True):
    """Fractal value noise in [0, 1]; periodic: tiles seamlessly."""
    rng = np.random.default_rng(seed)
    total, amp, norm = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        cx, cy = cells * 2 ** o, max(1, int(cells * 2 ** o * h / w))
        g = rng.random((cy, cx)).astype(np.float32)
        if periodic:
            big = Image.fromarray(np.tile(g, (3, 3)) * 255).convert("F").resize((3 * w, 3 * h), Image.BICUBIC)
            layer = np.asarray(big)[h:2 * h, w:2 * w] / 255
        else:
            layer = np.asarray(Image.fromarray(g * 255).convert("F").resize((w, h), Image.BICUBIC)) / 255
        total += amp * layer
        norm += amp
        amp *= 0.5
    return np.clip(total / norm, 0, 1)


def sheet(frames, columns):
    w, h = frames[0].size
    rows = (len(frames) + columns - 1) // columns
    out = Image.new("RGBA", (columns * w, rows * h), (0, 0, 0, 0))
    for k, frame in enumerate(frames):
        out.paste(frame, ((k % columns) * w, (k // columns) * h))
    return out


def columns(count):
    return 8 if count % 8 == 0 else 6


def heat(t, stops):
    """Colour ramp: `t` array in [0, 1], `stops` [(position, (r, g, b))]."""
    pos = np.array([s[0] for s in stops])
    out = np.zeros(t.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, pos, [s[1][c] for s in stops])
    return out


def add(rgb, intensity, color):
    rgb += intensity[..., None] * np.asarray(color, np.float32)


# ---------------------------------------------------------------- the turret

def corona(rgb, x, y, r, color, energy, rays, turn, seed):
    """A star's corona: a soft halo and streamers that turn with the orbit
    (by one streamer spacing per loop, so the loop is seamless)."""
    h, w, _ = rgb.shape
    dx, dy, d, phi = grid(w, h, x, y)
    out = np.maximum(d - r, 0)
    rot = 2 * math.pi * turn / rays
    rng = np.random.default_rng(seed)
    wobble = np.ones_like(phi)
    for k in range(2, 6):  # irregular streamers, fixed to the star
        wobble += 0.25 * np.cos(k * rays * (phi - rot) / 2 + rng.random() * 6.28)
    streamers = np.clip(0.5 + 0.5 * np.cos(rays * (phi - rot)), 0, 1) ** 3 * np.clip(wobble, 0, 2)
    halo = np.exp(-out / (0.45 * r * (0.7 + 0.3 * energy)))
    reach = np.exp(-out / ((0.9 + 0.6 * (energy - 1)) * r))
    outside = smooth((d - 0.85 * r) / (0.3 * r))  # the star's face stays as Blender drew it
    add(rgb, (0.4 * energy * halo + 0.4 * energy * streamers * reach) * outside, color)


def lens_streak(rgb, x, y, length, strength, color, vertical=0.0):
    h, w, _ = rgb.shape
    dx, dy, _, _ = grid(w, h, x, y)
    line = np.exp(-np.abs(dy) / 0.9) * np.exp(-np.abs(dx) / length)
    if vertical:
        line += vertical * np.exp(-np.abs(dx) / 0.9) * np.exp(-np.abs(dy) / (length * 0.45))
    add(rgb, strength * line, color)


def head_glow(raw, info):
    """The glow frame of the cage: bloom, coronas and the lens streak."""
    g = arr(raw, "RGB")  # the colour layer already holds the stars: only a bloom here
    rgb = 0.15 * g + 0.2 * blur(g, 2.5) + 0.3 * blur(g, 8)
    h, w, _ = rgb.shape
    e, turn = info["energy"], info["turn"]
    o, b = info["stars"]["orange"], info["stars"]["blue"]
    corona(rgb, w / 2 + o["x"], h / 2 + o["y"], o["r"], ORANGE, e, 5, turn, 1)
    # the blue star's corona starts at the rim of its accretion disk
    corona(rgb, w / 2 + b["x"], h / 2 + b["y"], b["r"] * 2.6, BLUE, e, 4, turn, 2)
    fierce = max(0.0, e - 1.0)
    lens_streak(rgb, w / 2 + b["x"], h / 2 + b["y"], 16 + 24 * fierce, 0.25 + 0.3 * fierce, (0.55, 0.75, 1.0),
                vertical=0.5 * fierce)
    return glow_rgba(rgb)


def ground_light(info):
    """Light frame: the stars' light on the ground, pulsing with the orbit."""
    s = LIGHT_FRAME
    rgb = np.zeros((s, s, 3), np.float32)
    e, turn = info["energy"], info["turn"]
    pulse = 1 + (0.08 + 0.12 * max(0.0, e - 1)) * math.sin(2 * math.pi * 2 * turn)
    for key, color, power in (("orange", ORANGE, 0.85), ("blue", BLUE, 0.7)):
        gx, gy = info["stars"][key]["ground"]
        _, _, d, _ = grid(s, s, s / 2 + gx * LIGHT_PX_PER_TILE, s / 2 - gy * LIGHT_PX_PER_TILE)
        add(rgb, power * min(e, 1.4) * pulse * np.exp(-(d / (2.2 * LIGHT_PX_PER_TILE)) ** 2), color)
    _, _, d, _ = grid(s, s)
    add(rgb, 0.25 * e * pulse * np.exp(-(d / (3.5 * LIGHT_PX_PER_TILE)) ** 2), (0.8, 0.7, 1.0))
    return glow_rgba(rgb)


def base_glow(load):
    """The base's light lines: a soft bloom (the colour layer holds the lines)."""
    g = arr(load("base-glow"), "RGB")
    return glow_rgba(0.3 * g + 0.45 * blur(g, 2) + 0.3 * blur(g, 6))


def shadow_only(image):
    a = np.asarray(image.convert("RGBA"))
    out = np.zeros_like(a)
    out[..., 3] = np.where(a[..., 3] < 12, 0, a[..., 3])
    return Image.fromarray(out, "RGBA")


def turret_sheets(build, save):
    folder = os.path.join(build, "entity", KEY)
    with open(os.path.join(folder, "frames.json")) as file:
        meta = json.load(file)
    load = lambda name: Image.open(os.path.join(folder, name + ".png")).convert("RGBA")  # noqa: E731
    save(load("base-color"), REL + "base.png", colors=256, dithering=0.5)
    save(shadow_only(load("base-shadow")), REL + "base-shadow.png", colors=32)
    save(base_glow(load), REL + "base-glow.png", colors=128)
    frames = {}
    for state in STATES:
        infos = meta["states"][state]
        color = [load(f"{state}-{f}-color") for f in range(len(infos))]
        glow = [head_glow(load(f"{state}-{f}-glow"), info) for f, info in enumerate(infos)]
        light = [ground_light(info) for info in infos]
        cols = columns(len(infos))
        save(sheet(color, cols), f"{REL}{state}.png", colors=256, dithering=0.6)
        save(sheet(glow, cols), f"{REL}{state}-glow.png", colors=256, dithering=0.8)
        save(sheet(light, cols), f"{REL}{state}-light.png", colors=64)
        frames[state] = (color, glow)
    return meta, load, frames


# ---------------------------------------------------------------- the blue beam

BEAM_W, BEAM_H, BEAM_FRAMES = 64, 96, 16


def beam_body(seed, f, fade=None):
    """One segment of the beam: a white-hot core in a blue sheath, two plasma
    strands twisting round it (one twist per segment: the segments tile),
    sparks running along and a flickering arc."""
    w, h = BEAM_W, BEAM_H
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dy = yy - h / 2
    p = f / BEAM_FRAMES
    rgb = np.zeros((h, w, 3), np.float32)
    add(rgb, np.exp(-dy ** 2 / (2 * 1.7 ** 2)), (0.9, 0.96, 1.0))
    add(rgb, 0.65 * np.exp(-dy ** 2 / (2 * 5.5 ** 2)), (0.3, 0.6, 1.0))
    add(rgb, 0.3 * np.exp(-dy ** 2 / (2 * 14 ** 2)), (0.18, 0.3, 1.0))
    phase = 2 * math.pi * (xx / w - p)
    for sign, color in ((1, (0.45, 0.85, 1.0)), (-1, (0.7, 0.5, 1.0))):
        strand = sign * 12 * np.sin(phase)
        front = 0.55 + 0.45 * sign * np.cos(phase)
        add(rgb, 0.9 * front * np.exp(-(dy - strand) ** 2 / (2 * 1.8 ** 2)), color)
    rng = np.random.default_rng(seed)
    for _ in range(5):  # sparks: two segments per loop, so they wrap round
        x0, y0, size = rng.random() * w, (rng.random() - 0.5) * 18, 1 + rng.random()
        x = (x0 + 2 * w * p) % w
        for wrap in (-w, 0, w):
            add(rgb, 1.2 * np.exp(-((xx - x - wrap) ** 2 + (dy - y0) ** 2) / (2 * size ** 2)), (0.9, 0.95, 1.0))
    rng = np.random.default_rng(seed * 100 + f)
    for _ in range(2):  # arcs: periodic along the segment, new every frame
        arc = np.zeros(w, np.float32)
        amplitude = 4 + 10 * rng.random()
        for n in range(1, 7):
            arc += amplitude / n * np.sin(2 * math.pi * n * np.arange(w) / w + rng.random() * 6.28)
        add(rgb, 0.55 * np.exp(-(dy - arc[None, :]) ** 2 / (2 * 0.8 ** 2)), (0.6, 0.8, 1.0))
    if fade is not None:
        rgb *= fade(xx / w)[..., None]
    return glow_rgba(rgb)


def flare(size, f, frames, seed, impact=False):
    """Radial flare: where the beam leaves the core (start) or hits (impact)."""
    rgb = np.zeros((size, size, 3), np.float32)
    dx, dy, d, phi = grid(size, size)
    p = f / frames
    pulse = 1 + 0.2 * math.sin(2 * math.pi * 2 * p)
    add(rgb, pulse * np.exp(-(d / 5) ** 2), (1.0, 1.0, 1.0))
    add(rgb, 0.8 * pulse * np.exp(-d / 12), (0.3, 0.6, 1.0))
    rays = 6
    rot = 2 * math.pi * p / rays
    add(rgb, 0.7 * np.clip(np.cos(rays * (phi - rot)), 0, 1) ** 8 * np.exp(-d / 20), (0.5, 0.75, 1.0))
    ring = 18 + 10 * ((2 * p) % 1)
    add(rgb, 0.5 * (1 - (2 * p) % 1) * np.exp(-((d - ring) / 2.0) ** 2), (0.45, 0.7, 1.0))
    if impact:  # crackling arcs thrown out of the hit, new every frame
        rng = np.random.default_rng(seed * 31 + f)
        for _ in range(5):
            a, length = rng.random() * 2 * math.pi, 22 + rng.random() * 30
            x, y = size / 2, size / 2
            for step in range(int(length / 2)):
                a += (rng.random() - 0.5) * 0.9
                x, y = x + 2 * math.cos(a), y + 2 * math.sin(a)
                fade = 1 - step / (length / 2)
                add(rgb, 0.8 * fade * np.exp(-((dx + size / 2 - x) ** 2 + (dy + size / 2 - y) ** 2) / 1.6), (0.6, 0.8, 1.0))
    return glow_rgba(rgb)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def beam_files(save):
    cols = 8
    for k in range(3):
        save(sheet([beam_body(k + 1, f) for f in range(BEAM_FRAMES)], cols), f"{REL}beam-body-{k + 1}.png", colors=128)
    save(sheet([beam_body(7, f, lambda t: smooth(t / 0.7)) for f in range(BEAM_FRAMES)], cols), REL + "beam-head.png",
         colors=128)
    save(sheet([beam_body(8, f, lambda t: smooth((1 - t) / 0.7)) for f in range(BEAM_FRAMES)], cols), REL + "beam-tail.png",
         colors=128)
    save(sheet([flare(128, f, BEAM_FRAMES, 1) for f in range(BEAM_FRAMES)], cols), REL + "beam-start.png", colors=128)
    save(sheet([flare(128, f, BEAM_FRAMES, 2, impact=True) for f in range(BEAM_FRAMES)], cols), REL + "beam-ending.png",
         colors=128)


# ---------------------------------------------------------------- the orange nova

NOVA_SIZE, NOVA_FRAMES = 128, 16
BURST_FRAMES = 32
FIRE = [(0.0, (0.0, 0.0, 0.0)), (0.2, (0.45, 0.04, 0.02)), (0.45, (0.95, 0.30, 0.04)), (0.7, (1.0, 0.65, 0.2)),
        (0.88, (1.0, 0.9, 0.6)), (1.0, (1.0, 1.0, 0.95))]


def nova(f):
    """The nova in flight: a small star of boiling plasma, its corona turning."""
    s = NOVA_SIZE
    dx, dy, d, phi = grid(s, s)
    p = f / NOVA_FRAMES
    core = 15.0
    # boiling surface: two noise fields blended over the loop (seamless)
    a, b = noise(s, s, 6, 10 + f % NOVA_FRAMES), noise(s, s, 6, 10 + (f + NOVA_FRAMES // 2) % NOVA_FRAMES)
    surface = 0.6 * a + 0.4 * b
    inside = np.clip(1 - d / core, 0, 1)
    t = np.clip(0.35 + 0.7 * inside ** 0.5 * (0.55 + 0.6 * surface), 0, 1) * (d < core + 1)
    rgb = heat(t, FIRE) * np.clip(core + 1 - d, 0, 1)[..., None]
    out = np.maximum(d - core, 0)
    rays = 7
    rot = 2 * math.pi * p / rays
    streamers = np.clip(np.cos(rays * (phi - rot)), 0, 1) ** 3 * (0.7 + 0.3 * np.cos(3 * rays * (phi + rot)))
    add(rgb, 0.9 * np.exp(-out / 7) + 0.6 * streamers * np.exp(-out / 16), ORANGE)
    add(rgb, 0.35 * np.exp(-out / 30), (1.0, 0.35, 0.08))
    return glow_rgba(rgb)


def ember(f):
    s = 32
    _, _, d, _ = grid(s, s)
    flicker = 0.75 + 0.25 * math.cos(2 * math.pi * f / 8)
    rgb = heat(np.clip(1 - d / 13, 0, 1) * flicker, FIRE[:-1] + [(1.0, (1.0, 0.85, 0.5))])
    return glow_rgba(rgb * np.exp(-(d / 9) ** 2)[..., None] * 1.6)


def burst_ring(f):
    """Shock ring: a wave of plasma running out to the 5 tiles of the blast.
    192 px frames at scale 2: 6 px per tile."""
    s, ppt = 192, 6.0
    dx, dy, d, phi = grid(s, s)
    t = f / (BURST_FRAMES - 1)
    radius = 5.2 * ppt * (1 - (1 - t) ** 3)
    width = 1.5 + 4 * t
    fade = (1 - t) ** 1.4
    rough = noise(s, s, 5, 77, periodic=False)
    ragged = np.exp(-((d - radius * (0.94 + 0.12 * rough)) / width) ** 2)
    rgb = heat(np.clip(ragged * (1.1 - 0.6 * t), 0, 1), FIRE) * fade * 1.3
    add(rgb, 0.35 * fade * np.exp(-np.maximum(radius - d, 0) / (radius * 0.35 + 1)) * (d < radius), (1.0, 0.4, 0.08))
    flash = max(0.0, 1 - t / 0.25)
    add(rgb, flash * np.exp(-(d / (2.5 * ppt)) ** 2), (1.0, 0.92, 0.75))
    rng = np.random.default_rng(5)
    for _ in range(14):  # flares thrown out with the wave
        a, reach = rng.random() * 2 * math.pi, 0.5 + 0.5 * rng.random()
        across = np.abs(np.sin(phi - a)) * d
        along = np.cos(phi - a) * d
        add(rgb, 0.6 * fade * np.exp(-(across / 1.2) ** 2) * (along > 0) * np.exp(-np.abs(along - radius * reach) / 8),
            (1.0, 0.6, 0.2))
    return glow_rgba(rgb)


def burst_fire(f):
    """Fireball: white-hot, swelling, cooling to red, then dark smoke.
    160 px frames at scale 1: 32 px per tile, 5 tiles across."""
    s = 160
    dx, dy, d, phi = grid(s, s)
    t = f / (BURST_FRAMES - 1)
    radius = 12 + 50 * (1 - (1 - t) ** 2)
    turb = noise(s, s, 4, 300 + f // 2, periodic=False) * 0.5 + noise(s, s, 9, 400, periodic=False) * 0.5
    edge = radius * (0.8 + 0.4 * turb)
    inside = np.clip(1 - d / edge, 0, 1)
    temperature = np.clip(inside ** 0.6 * (1.25 - 1.1 * t) + 0.25 * turb - 0.1, 0, 1)
    rgb = heat(temperature, FIRE)
    smoke = np.clip(inside * 2.5, 0, 1) * np.clip((t - 0.3) / 0.4, 0, 1) * (1 - t) ** 0.5
    alpha = np.clip(np.maximum(rgb.max(axis=2) * 1.4, smoke * 0.75), 0, 1) * np.clip(inside * 6, 0, 1)
    rgb = rgb + (1 - np.clip(rgb.max(axis=2) * 2, 0, 1))[..., None] * np.array((0.12, 0.06, 0.1)) * smoke[..., None]
    return img(np.dstack([np.clip(rgb, 0, 1), alpha]))


def nova_files(save):
    save(sheet([nova(f) for f in range(NOVA_FRAMES)], 8), REL + "nova.png", colors=128)
    save(sheet([ember(f) for f in range(8)], 8), REL + "nova-trail.png", colors=64)
    save(sheet([burst_ring(f) for f in range(BURST_FRAMES)], 8), REL + "burst.png", colors=128)
    save(sheet([burst_fire(f) for f in range(BURST_FRAMES)], 8), REL + "burst-fire.png", colors=192)


# ---------------------------------------------------------------- icon and preview

def bloom_icon(raw):
    """The icon render with the stars' glow (icons have no glow layer)."""
    a = arr(raw)
    rgb, alpha = a[..., :3], a[..., 3]
    bright = rgb * (rgb.max(axis=2, keepdims=True) > 0.92) * alpha[..., None]
    halo = 0.8 * blur(bright, 6) + 0.5 * blur(bright, 18)
    out = np.clip(rgb * alpha[..., None] + halo, 0, 1)
    new_alpha = np.clip(np.maximum(alpha, halo.max(axis=2) * 1.3), 0, 1)
    return img(np.dstack([out / np.maximum(new_alpha, 1e-3)[..., None], new_alpha]))


class Canvas:
    """Draws sprites as the game does: tiles at `ppt` px, the entity centre at `centre`."""

    def __init__(self, w, h, centre, ppt=64, ground=(72, 64, 52)):
        self.a = np.zeros((h, w, 3), np.float32) + np.array(ground, np.float32) / 255
        self.centre, self.ppt = centre, ppt

    def put(self, sprite, shift, mode="normal", scale=0.5, at=(0, 0)):
        k = scale * 2 * self.ppt / 64
        if k != 1:
            sprite = sprite.resize((max(1, round(sprite.size[0] * k)), max(1, round(sprite.size[1] * k))), Image.LANCZOS)
        w, h = sprite.size
        x = int(round(self.centre[0] + (shift[0] + at[0]) * self.ppt - w / 2))
        y = int(round(self.centre[1] + (shift[1] + at[1]) * self.ppt - h / 2))
        s = arr(sprite)
        H, W, _ = self.a.shape
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x0 >= x1 or y0 >= y1:
            return
        part = s[y0 - y:y1 - y, x0 - x:x1 - x]
        dst = self.a[y0:y1, x0:x1]
        alpha = part[..., 3:]
        if mode == "shadow":
            dst *= 1 - 0.55 * alpha
        elif mode == "add":
            dst += part[..., :3] * alpha
        else:
            dst[:] = dst * (1 - alpha) + part[..., :3] * alpha

    def image(self):
        return img(self.a, "RGB")


def turret_frame(canvas, frames, load, spec, state, f):
    base, shadow, head = spec["base"], spec["base-shadow"], spec["head"]
    canvas.put(shadow_only(load("base-shadow")), shadow["shift"], "shadow")
    canvas.put(load("base-color"), base["shift"])
    canvas.put(base_glow(load), base["shift"], "add")
    color, glow = frames[state]
    canvas.put(color[f], head["shift"])
    canvas.put(glow[f], head["shift"], "add")


def preview(build, meta, load, frames, icon, png, gif):
    spec = {k: {"shift": v["shift"]} for k, v in meta["frames"].items()}
    views = [("idle", f) for f in (0, 16, 32, 48)] + [("wake", 6)] + [("attack", f) for f in (0, 8, 16, 24)]
    cell_w, cell_h = 288, 320
    out = Image.new("RGB", (cell_w * len(views) + 300, cell_h + 260), (40, 38, 44))
    for k, (state, f) in enumerate(views):
        canvas = Canvas(cell_w, cell_h, (cell_w / 2 - 20, 200))
        turret_frame(canvas, frames, load, spec, state, f)
        out.paste(canvas.image(), (k * cell_w, 0))
    out.paste(icon.resize((256, 256), Image.LANCZOS), (cell_w * len(views) + 22, 32), icon.resize((256, 256), Image.LANCZOS))
    # second row: the attack effects on dark ground
    fx = Canvas(out.size[0], 260, (40, 130), ground=(26, 24, 30))
    fx.put(sheet_frame(REL, "beam-tail", BEAM_W, BEAM_H, 3), (0, 0), "add", at=(0.5, -1))
    for k in range(5):
        fx.put(sheet_frame(REL, f"beam-body-{k % 3 + 1}", BEAM_W, BEAM_H, 3), (0, 0), "add", at=(1.5 + k, -1))
    fx.put(sheet_frame(REL, "beam-head", BEAM_W, BEAM_H, 3), (0, 0), "add", at=(6.5, -1))
    fx.put(sheet_frame(REL, "beam-start", 128, 128, 3), (0, 0), "add", at=(0, -1))
    fx.put(sheet_frame(REL, "beam-ending", 128, 128, 3), (0, 0), "add", at=(7, -1))
    for k, f in enumerate((0, 5, 10)):
        fx.put(sheet_frame(REL, "nova", 128, 128, f), (0, 0), "add", at=(1 + 2.2 * k, 1.1))
    for k, f in enumerate((2, 6, 12, 20)):
        x = 10 + 6.5 * k
        fx.put(sheet_frame(REL, "burst-fire", 160, 160, f), (0, 0), "normal", scale=1, at=(x, 0))
        fx.put(sheet_frame(REL, "burst", 192, 192, f), (0, 0), "add", scale=2, at=(x, 0))
    out.paste(fx.image(), (0, cell_h))
    out.save(png)
    if gif:
        animation(frames, load, spec, gif)


GRAPHICS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "graphics")


def sheet_frame(rel, name, w, h, f, cols=8):
    image = Image.open(os.path.join(GRAPHICS, rel + name + ".png")).convert("RGBA")
    return image.crop(((f % cols) * w, (f // cols) * h, (f % cols + 1) * w, (f // cols + 1) * h))


def animation(frames, load, spec, path):
    """GIF: the idle loop, the wake, then two attack loops firing at a target."""
    out, durations = [], []
    sequence = [("idle", f, 62) for f in range(64)] + [("wake", f, 30) for f in range(12)]
    sequence += [("attack", f % 32, 33) for f in range(64)]
    target = (6.0, -1.0)
    for k, (state, f, ms) in enumerate(sequence):
        canvas = Canvas(640, 360, (150, 230))
        turret_frame(canvas, frames, load, spec, state, f)
        if state == "attack":
            shot = k - 76
            beam_frame = shot % BEAM_FRAMES
            source = spec["head"]["shift"]
            canvas.put(sheet_frame(REL, "beam-tail", BEAM_W, BEAM_H, beam_frame), (0, 0), "add", at=(source[0] + 0.5, source[1]))
            # a straight beam drawn flat for the preview, segment by segment
            for s in range(1, int(target[0])):
                canvas.put(sheet_frame(REL, f"beam-body-{s % 3 + 1}", BEAM_W, BEAM_H, beam_frame), (0, 0), "add",
                           at=(source[0] + 0.5 + s, source[1]))
            canvas.put(sheet_frame(REL, "beam-start", 128, 128, beam_frame), (0, 0), "add", at=source)
            canvas.put(sheet_frame(REL, "beam-ending", 128, 128, beam_frame), (0, 0), "add", at=(target[0], source[1]))
            burst = shot % 32
            canvas.put(sheet_frame(REL, "burst-fire", 160, 160, burst), (0, 0), "normal", scale=1, at=target)
            canvas.put(sheet_frame(REL, "burst", 192, 192, burst), (0, 0), "add", scale=2, at=target)
        out.append(canvas.image().resize((480, 270), Image.LANCZOS))
        durations.append(ms)
    out[0].save(path, save_all=True, append_images=out[1:], duration=durations, loop=0, optimize=True)


def files(build, fit_square, icon_strip, save):
    """Everything above; called by make.py once the Blender frames are in `build`."""
    meta, load, frames = turret_sheets(build, save)
    beam_files(save)
    nova_files(save)
    raw = Image.open(os.path.join(build, "icons", NAME + ".png")).convert("RGBA")
    icon = fit_square(bloom_icon(raw))
    save(icon_strip(icon), f"icons/{NAME}.png")
    reward = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    _, _, d, _ = grid(128, 128)
    backdrop = np.zeros((128, 128, 4), np.float32)
    backdrop[..., :3] = (0.55, 0.42, 1.0)
    backdrop[..., 3] = 0.5 * np.exp(-(d / 42) ** 2)
    reward.alpha_composite(img(backdrop))
    reward.alpha_composite(icon.resize((120, 120), Image.LANCZOS), (4, 4))
    save(reward, "gui/reward-binary.png")
    preview(build, meta, load, frames, icon, os.path.join(build, "binary-turret-preview.png"),
            os.path.join(build, "binary-turret-preview.gif"))
