"""Duo aura (a single loop): the quiet sign, drawn on the ground under each
player, that the Duo bonus is active (the two players are together).

Duo Stars = two stars: a thin ring of light on the ground round the feet,
and two small star-motes, one Duo amber and one cool cyan, gliding round it
opposite each other. Each star lights the ring behind it in its own colour,
a trail that fades into a barely visible ring. No flash, no pulse: one slow
turn per loop.

Drawn in 2D with numpy (the ground is flat and seen without distortion: a
ground circle is a circle on screen, 64 px per tile), so Blender only builds
a placeholder for the unused icon.

Parts (FAMILY["render"]), colour and glow passes:
  aura-under    FRAMES frames, one turn in LOOP_SECONDS, centred on the
                character's feet (game name duo-aura)
  beacon-under  the return beacon standing on the ground (loop, 2.4 s): a
                small Duo rune and a thin light column (duo-beacon)
  recall-under, recall
                the arrival on the beacon (one-shot, 0.6 s): a ground flash
                and rings, a fading column and rising motes (duo-recall)
  ping-under    a ping at a point (one-shot, 1.2 s): three rings opening
                (duo-ping)

Previews (plain Python, after make.py fam.duo-aura):
  python tools/models/families/duo_aura.py
writes tools/models/build/families/duo-aura/preview.gif (the valkyrie and
the pilot by day on dark and light ground, and at night, at game zoom),
preview-close.gif (the same at 64 px per tile), preview-frames.png, and
preview-beacon/-recall/-recall-pilot/-ping.gif (game zoom, then 64 px per
tile) with their -frames.png.
"""

import math
import os
import struct
import zlib

import numpy as np

KEY = "duo-aura"
FRAMES = 48
LOOP_SECONDS = 4.0
SUBFRAMES = 4  # motion blur: frames averaged per frame
RADIUS = 0.8  # ring radius (tiles)
SIZE = 136  # frame side (px, 64 px per tile)
PX = 64

AMBER = np.array((1.0, 0.64, 0.22))  # the Duo amber
CYAN = np.array((0.36, 0.84, 1.0))

# strengths (0..1) of the colour pass (alpha) and of the glow pass (light)
RING_ALPHA = 0.14  # the ring between the trails
TRAIL_ALPHA = 0.42  # the ring right behind a star
STAR_ALPHA = 0.85
RING_GLOW = 0.10
TRAIL_GLOW = 0.42
STAR_GLOW = 0.85
TRAIL = 1.1  # trail length (radians, e-folding)
LINE = 0.85  # ring line half-width (px, gaussian sigma)


# ---------------------------------------------------------------- the drawing

def grid():
    c = (SIZE - 1) / 2
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    return x - c, y - c


def star(x, y, sx, sy, scale=1.0):
    """A small four-pointed star at (sx, sy) px: a core, a halo, thin rays."""
    dx, dy = x - sx, y - sy
    d2 = dx * dx + dy * dy
    core = np.exp(-d2 / (2 * 1.3 ** 2))
    halo = 0.22 * np.exp(-d2 / (2 * 3.6 ** 2))
    rays = (np.exp(-dy * dy / (2 * 0.45 ** 2)) * np.exp(-np.abs(dx) / 2.6)
            + np.exp(-dx * dx / (2 * 0.45 ** 2)) * np.exp(-np.abs(dy) / 2.6))
    return np.clip(scale * (core + halo + 0.35 * rays), 0, 1)


def moment(t):
    """(color RGBA, glow RGB) float arrays at loop time t (0..1)."""
    x, y = grid()
    r = np.hypot(x, y)
    theta = np.arctan2(-y, x)  # screen y points down
    ring = np.exp(-((r - RADIUS * PX) ** 2) / (2 * LINE ** 2))
    color = np.zeros((SIZE, SIZE, 3), np.float32)
    weight = np.zeros((SIZE, SIZE), np.float32)
    glow = np.zeros((SIZE, SIZE, 3), np.float32)
    alpha = RING_ALPHA * ring
    base = 0.5 * (AMBER + CYAN)
    color += base * (RING_ALPHA * ring)[..., None]
    weight += RING_ALPHA * ring
    glow += base * (RING_GLOW * ring)[..., None]
    stars = []
    for k, tint in enumerate((AMBER, CYAN)):
        phi = 2 * math.pi * t + k * math.pi  # counter-clockwise on screen
        behind = np.mod(phi - theta, 2 * math.pi)  # angle behind the star
        trail = np.exp(-behind / TRAIL) + np.exp(-(2 * math.pi - behind) / 0.08)
        tr = ring * trail
        alpha = alpha + TRAIL_ALPHA * tr
        color += tint * (TRAIL_ALPHA * tr)[..., None]
        weight += TRAIL_ALPHA * tr
        glow += tint * (TRAIL_GLOW * tr)[..., None]
        sx, sy = RADIUS * PX * math.cos(phi), -RADIUS * PX * math.sin(phi)
        stars.append((star(x, y, sx, sy), tint))
    color /= np.maximum(weight, 1e-6)[..., None]
    alpha = np.clip(alpha, 0, 0.6)
    for s, tint in stars:
        a = STAR_ALPHA * s
        white = tint + (1 - tint) * 0.55 * np.clip(s - 0.4, 0, 1)[..., None] / 0.6  # a pale heart
        color = color * (1 - a[..., None]) * alpha[..., None] + white * a[..., None]
        alpha = alpha * (1 - a) + a
        color /= np.maximum(alpha, 1e-6)[..., None]
        glow += white * (STAR_GLOW * s)[..., None]
    return np.dstack([np.clip(color, 0, 1), alpha]), np.clip(glow, 0, 1)


def frame(f):
    """Frame f (motion blurred): (color RGBA, glow RGB) uint8 arrays."""
    color = np.zeros((SIZE, SIZE, 4), np.float32)
    glow = np.zeros((SIZE, SIZE, 3), np.float32)
    for s in range(SUBFRAMES):
        c, g = moment((f + (s + 0.5) / SUBFRAMES - 0.5) / FRAMES)
        color[..., :3] += c[..., :3] * c[..., 3:]  # average premultiplied
        color[..., 3] += c[..., 3]
        glow += g
    color /= SUBFRAMES
    glow /= SUBFRAMES
    color[..., :3] /= np.maximum(color[..., 3:], 1e-6)
    return (np.clip(color * 255 + 0.5, 0, 255).astype(np.uint8),
            np.clip(glow * 255 + 0.5, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- beacon, recall, ping

class Paint:
    """Layers of light over a frame: `over` stacks a translucent colour
    (premultiplied), `glow` adds light to the glow pass."""

    def __init__(self, w, h, origin):
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        self.x, self.y = x - origin[0], y - origin[1]  # px from the ground point, y down
        self.r = np.hypot(self.x, self.y)
        self.p = np.zeros((h, w, 3), np.float32)
        self.a = np.zeros((h, w), np.float32)
        self.g = np.zeros((h, w, 3), np.float32)

    def add(self, shape, tint, alpha, glow):
        a = np.clip(alpha * shape, 0, 1)
        self.p = self.p * (1 - a[..., None]) + np.asarray(tint) * a[..., None]
        self.a = self.a * (1 - a) + a
        self.g += np.asarray(tint) * (glow * shape)[..., None]

    def ring(self, radius, sigma):
        return np.exp(-((self.r - radius) ** 2) / (2 * sigma ** 2))

    def dot(self, sx, sy, sigma):
        return np.exp(-((self.x - sx) ** 2 + (self.y - sy) ** 2) / (2 * sigma ** 2))

    def star(self, sx, sy, size=1.0):
        return star(self.x, self.y, sx, sy, size)


def pale(tint, k=0.5):
    return np.asarray(tint) + (1 - np.asarray(tint)) * k


def ease_out(t):
    return 1 - (1 - t) ** 3


def beacon(p, t):
    """The return beacon, standing on the ground (loop): a small Duo rune (two
    thin circles, the two stars at the centre turning slowly) and a thin light
    column with a soft glint climbing it."""
    p.add(p.ring(0.36 * PX, 0.8), AMBER, 0.32, 0.30)
    p.add(p.ring(0.27 * PX, 0.6), CYAN, 0.22, 0.20)
    for k in range(4):  # four ticks on the outer circle, like a compass rose
        a = 2 * math.pi * t * 0.25 + k * math.pi / 2
        p.add(p.dot(0.36 * PX * math.cos(a), -0.36 * PX * math.sin(a), 1.1), pale(AMBER), 0.45, 0.45)
    p.add(p.dot(0, 0, 9.0), AMBER, 0.08, 0.10)  # warm light on the ground
    for k, tint in enumerate((AMBER, CYAN)):
        a = 2 * math.pi * t + k * math.pi
        p.add(p.star(7 * math.cos(a), -7 * math.sin(a), 0.7), pale(tint, 0.3), 0.75, 0.8)
    height = 2.6 * PX
    up = np.clip(-p.y / height, 0, 1)
    rising = np.where(p.y <= 0, (1 - up) ** 1.6, 0)
    core = np.exp(-p.x ** 2 / (2 * 0.9 ** 2)) * rising
    haze = np.exp(-p.x ** 2 / (2 * 4.0 ** 2)) * rising
    glint = np.exp(-((up - t) % 1.0 - 0.5) ** 2 / (2 * 0.06 ** 2))  # one glint a loop, climbing
    p.add(haze, CYAN, 0.10, 0.10)
    p.add(core, pale(AMBER, 0.6), 0.34, 0.40)
    p.add(core * glint, pale(CYAN, 0.6), 0.35, 0.45)


def recall_under(p, t):
    """Arrival on the beacon (ground): a flash and two rings opening fast."""
    fade = (1 - t) ** 1.5
    p.add(p.dot(0, 0, 14), pale(AMBER, 0.5), 0.45 * (1 - t) ** 2, 0.7 * (1 - t) ** 2)
    p.add(p.ring((0.15 + 0.95 * ease_out(t)) * PX, 1.2), AMBER, 0.8 * fade, 1.2 * fade)
    p.add(p.ring((0.1 + 0.7 * ease_out(max(t - 0.12, 0) / 0.88)) * PX, 1.0), CYAN, 0.7 * fade, 1.1 * fade)


def recall(p, t):
    """Arrival on the beacon (over the player): a thin column of light
    narrowing and fading, motes rising round the body. Translucent."""
    fade = (1 - t) ** 2
    up = np.clip(-p.y / (2.2 * PX), 0, 1)
    column = np.exp(-p.x ** 2 / (2 * (1 + 4 * (1 - t)) ** 2)) * np.where(p.y <= 6, 1 - up, 0)
    p.add(column, pale(CYAN, 0.6), 0.22 * fade, 0.45 * fade)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.4
        sx = 0.32 * PX * math.cos(a)
        sy = -0.2 * PX * math.sin(a) - (14 + (60 + 8 * (k % 3)) * ease_out(t))
        tint = AMBER if k % 2 else CYAN
        p.add(p.dot(sx, sy, 1.3), pale(tint, 0.4), 0.7 * (1 - t), 0.9 * (1 - t))


def ping(p, t):
    """A ping (one-shot): three thin rings opening from the point, amber,
    cyan, amber, and a bright dot that pops and fades."""
    for k, tint in enumerate((AMBER, CYAN, AMBER)):
        u = (t - 0.14 * k) / 0.72
        if not 0 <= u <= 1:
            continue
        fade = (1 - u) ** 1.3
        p.add(p.ring((0.1 + 1.45 * ease_out(u)) * PX, 1.3 - 0.3 * u), pale(tint, 0.15), 0.85 * fade, 1.5 * fade)
    pop = math.exp(-((t - 0.06) / 0.05) ** 2) if t < 0.06 else (1 - t) ** 2
    p.add(p.dot(0, 0, 6), AMBER, 0.25 * pop, 0.35 * pop)
    p.add(p.star(0, 0, 1.0), pale(AMBER, 0.4), 0.9 * pop, 1.0 * pop)


# name: (draw, frames, seconds, loop, frame size, origin in the frame (px), sub-frames)
EFFECTS = {
    "beacon-under": (beacon, 32, 2.4, True, (64, 200), (32, 172), 3),
    "recall-under": (recall_under, 18, 0.6, False, (160, 160), (80, 80), 2),
    "recall": (recall, 18, 0.6, False, (64, 168), (32, 152), 2),
    "ping-under": (ping, 36, 1.2, False, (212, 212), (106, 106), 2),
}


def effect_frame(name, f):
    draw, n, _, loop, (w, h), origin, sub = EFFECTS[name]
    p_sum = np.zeros((h, w, 3), np.float32)
    a_sum = np.zeros((h, w), np.float32)
    g_sum = np.zeros((h, w, 3), np.float32)
    for s in range(sub):
        t = (f + (s + 0.5) / sub - 0.5) / n if loop else min(max((f + (s + 0.5) / sub - 0.5) / (n - 1), 0), 1)
        p = Paint(w, h, origin)
        draw(p, t % 1.0 if loop else t)
        p_sum += p.p
        a_sum += p.a
        g_sum += p.g
    a = a_sum / sub
    rgb = p_sum / sub / np.maximum(a, 1e-6)[..., None]
    color = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
    return (np.clip(color * 255 + 0.5, 0, 255).astype(np.uint8),
            np.clip(g_sum / sub * 255 + 0.5, 0, 255).astype(np.uint8))


def write_png(path, pixels):
    """A plain PNG writer (Blender's Python has no Pillow): RGB or RGBA uint8."""
    h, w, n = pixels.shape
    raw = b"".join(b"\x00" + pixels[row].tobytes() for row in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    head = struct.pack(">IIBBBBB", w, h, 8, 6 if n == 4 else 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 9))
                + chunk(b"IEND", b""))


# ---------------------------------------------------------------- the family

def build(m):
    """Only for the (unused) icon: the ring and its two stars."""
    from families import kit
    ring = kit.emitter("fam_duo_aura_ring", (0.7, 0.7, 0.6), 1.0)
    m.torus(RADIUS, 0.025, (0, 0, 0.02), ring)
    m.sphere(0.07, (RADIUS, 0, 0.02), kit.emitter("fam_duo_aura_amber", tuple(AMBER), 3.0))
    m.sphere(0.07, (-RADIUS, 0, 0.02), kit.emitter("fam_duo_aura_cyan", tuple(CYAN), 3.0))


def render(stage, m):
    files = []
    for f in range(FRAMES):
        color, glow = frame(f)
        prefix = f"aura-under-{f}"
        write_png(os.path.join(stage.out, prefix + "-color.png"), color)
        write_png(os.path.join(stage.out, prefix + "-glow.png"), glow)
        files.append(prefix)
    parts = {"aura-under": {"files": files, "frame": [SIZE, SIZE], "shift": [0, 0], "line_length": 8,
                            "passes": ["color", "glow"], "loop": True, "scale": 0.5,
                            "animation_speed": FRAMES / (LOOP_SECONDS * 60)}}
    for name, (_, n, seconds, loop, (w, h), (ox, oy), _) in EFFECTS.items():
        files = []
        for f in range(n):
            color, glow = effect_frame(name, f)
            prefix = f"{name}-{f}"
            write_png(os.path.join(stage.out, prefix + "-color.png"), color)
            write_png(os.path.join(stage.out, prefix + "-glow.png"), glow)
            files.append(prefix)
        parts[name] = {"files": files, "frame": [w, h], "shift": [(w / 2 - ox) / PX, (h / 2 - oy) / PX],
                       "line_length": 8, "passes": ["color", "glow"], "loop": loop, "scale": 0.5,
                       "animation_speed": n / (seconds * 60)}
    return {"parts": parts}


FAMILY = {"key": KEY, "build": build, "render": render, "tiers": [1], "icon_view": (0, 60)}


# ---------------------------------------------------------------- previews

def previews():
    import lupa
    from PIL import Image, ImageDraw

    here = os.path.dirname(os.path.abspath(__file__))
    models = os.path.dirname(here)
    repo = os.path.dirname(os.path.dirname(models))
    graphics = os.path.join(repo, "graphics", "entity", "families")
    out_dir = os.path.join(models, "build", "families", KEY)
    lua = lupa.LuaRuntime()

    def sheet_parts(key):
        src = open(os.path.join(repo, "prototypes", "looks", "sheets", key.replace("-", "_") + ".lua"),
                   encoding="utf-8").read()
        return lua.execute(src)

    def cells(file, part, count):
        img = Image.open(file).convert("RGBA")
        w, h, line = part["width"], part["height"], part["line_length"]
        return [img.crop(((k % line) * w, (k // line) * h, (k % line + 1) * w, (k // line + 1) * h))
                for k in range(count)]

    def glow_of(img):  # a glow sheet (already art.glow_frame'd) in the game's additive blend
        px = np.asarray(img.convert("RGBA")).astype(np.float32) / 255
        return px[..., :3] * px[..., 3:]

    aura = sheet_parts(KEY)[1]["parts"]["aura-under"]
    n = aura["frame_count"]
    aura_color = cells(os.path.join(graphics, KEY, f"{KEY}-1-aura-under.png"), aura, n)
    aura_glow = cells(os.path.join(graphics, KEY, f"{KEY}-1-aura-under-glow.png"), aura, n)

    def character(key, stage, direction=1):
        parts = sheet_parts(key)[stage]["parts"]
        layers = []
        for name, suffix, mode in (("idle-shade", "-shadow", "shadow"), ("idle", "", "normal"),
                                   ("idle-mask", "", "mask"), ("idle-light", "-glow", "glow")):
            part = parts[name]
            frames = part["frame_count"] // 8
            imgs = cells(os.path.join(graphics, key, f"{key}-{stage}-{name}{suffix}.png"), part,
                         part["frame_count"])[direction * frames:(direction + 1) * frames]
            layers.append((imgs, (part["shift"][1], part["shift"][2]), part["scale"], mode))
        return layers

    W, H, ORIGIN = 200, 220, (100, 150)

    def put(canvas, img, shift, scale, mode, night, origin=ORIGIN):
        H, W = canvas.shape[:2]
        if scale == 1:
            img = img.resize((img.size[0] * 2, img.size[1] * 2), Image.BILINEAR)
        w, h = img.size
        x = int(round(origin[0] + shift[0] * PX - w / 2))
        y = int(round(origin[1] + shift[1] * PX - h / 2))
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        region = canvas[y0:y1, x0:x1]
        if mode == "glow":
            region[...] = np.clip(region + glow_of(img)[y0 - y:y1 - y, x0 - x:x1 - x], 0, 1)
            return
        px = np.asarray(img).astype(np.float32)[y0 - y:y1 - y, x0 - x:x1 - x] / 255
        a = px[..., 3:4]
        dark = 0.14 if night else 1.0
        if mode == "shadow":
            region[...] = region * (1 - 0.55 * a)
        elif mode == "mask":
            region[...] = region * (1 - a) + px[..., :3] * np.array((0.869, 0.5, 0.13)) * dark * a
        else:
            region[...] = region * (1 - a) + px[..., :3] * dark * a

    def scene(layers, ground, night, f, aura_on=True):
        canvas = np.zeros((H, W, 3), np.float32)
        canvas[...] = np.array(ground) / 255 * (0.14 if night else 1.0)
        for i, (imgs, shift, scale, mode) in enumerate(layers):
            if i == 1 and aura_on:  # the aura sits above the shadows, under the character
                put(canvas, aura_color[f], (0, 0), 0.5, "normal", night)
                put(canvas, aura_glow[f], (0, 0), 0.5, "glow", night)
            put(canvas, imgs[(f * 2) % len(imgs)], shift, scale, mode, night)
        return Image.fromarray((canvas * 255).astype(np.uint8))

    looks = [("armor-logistician", 2), ("armor-pilot", 3)]
    chars = [character(k, s) for k, s in looks]
    grounds = [((72, 64, 52), False, "dark ground"), ((170, 152, 118), False, "light ground"),
               ((72, 64, 52), True, "night")]

    def board(f, zoom):
        tiles = [[scene(c, g, night, f) for g, night, _ in grounds] for c in chars]
        w, h = W * zoom // 2, H * zoom // 2
        out = Image.new("RGB", (w * len(grounds), h * len(chars) + 14), (30, 30, 32))
        d = ImageDraw.Draw(out)
        for j, (_, _, label) in enumerate(grounds):
            d.text((j * w + 4, 2), label, fill=(220, 220, 210))
        for i, row in enumerate(tiles):
            for j, img in enumerate(row):
                out.paste(img.resize((w, h), Image.LANCZOS) if zoom != 2 else img, (j * w, 14 + i * h))
        return out

    ms = int(round(LOOP_SECONDS * 1000 / n))
    for name, zoom in (("preview.gif", 1), ("preview-close.gif", 2)):
        frames = [board(f, zoom) for f in range(n)]
        frames[0].save(os.path.join(out_dir, name), save_all=True, append_images=frames[1:], duration=ms,
                       loop=0)
    # still frames: every 6th frame, the valkyrie on dark ground, night below, at 64 px per tile
    picks = list(range(0, n, 6))
    out = Image.new("RGB", (W * len(picks), H * 2), (30, 30, 32))
    for i, f in enumerate(picks):
        out.paste(scene(chars[0], grounds[0][0], False, f), (i * W, 0))
        out.paste(scene(chars[0], grounds[0][0], True, f), (i * W, H))
    out.save(os.path.join(out_dir, "preview-frames.png"))

    # the beacon, the recall and the ping: day on dark and light ground, night; one-shots then a pause
    effects = {}
    for name, part in sheet_parts(KEY)[1]["parts"].items():
        if name != "aura-under":
            k = part["frame_count"]
            effects[name] = (part, cells(os.path.join(graphics, KEY, f"{KEY}-1-{name}.png"), part, k),
                             cells(os.path.join(graphics, KEY, f"{KEY}-1-{name}-glow.png"), part, k))

    def draw_effect(canvas, name, f, night, origin):
        part, color, glow = effects[name]
        if f < len(color):
            shift = (part["shift"][1], part["shift"][2])
            put(canvas, color[f], shift, 0.5, "normal", night, origin)
            put(canvas, glow[f], shift, 0.5, "glow", night, origin)

    def effect_board(under, over, character_layers, n_frames, size, origin):
        frames = []
        for f in range(n_frames):
            row = []
            for g, night, _ in grounds:
                canvas = np.zeros((size[1], size[0], 3), np.float32)
                canvas[...] = np.array(g) / 255 * (0.14 if night else 1.0)
                layers = character_layers or []
                if layers:
                    imgs, shift, scale, mode = layers[0]
                    put(canvas, imgs[f % len(imgs)], shift, scale, mode, night, origin)
                draw_effect(canvas, under, f, night, origin)
                for imgs, shift, scale, mode in layers[1:]:
                    put(canvas, imgs[f % len(imgs)], shift, scale, mode, night, origin)
                if over:
                    draw_effect(canvas, over, f, night, origin)
                row.append(Image.fromarray((canvas * 255).astype(np.uint8)))
            w, h = size[0] // 2, size[1] // 2  # game zoom
            out = Image.new("RGB", (w * 3 + size[0] * 3, max(h, size[1])), (30, 30, 32))
            for j, img in enumerate(row):
                out.paste(img.resize((w, h), Image.LANCZOS), (j * w, 0))
                out.paste(img, (3 * w + j * size[0], 0))
            frames.append(out)
        return frames

    for gif, under, over, who, extra, size, origin in (
            ("preview-beacon.gif", "beacon-under", None, None, 0, (160, 240), (80, 200)),
            ("preview-recall.gif", "recall-under", "recall", chars[0], 18, (200, 220), (100, 150)),
            ("preview-recall-pilot.gif", "recall-under", "recall", chars[1], 18, (200, 220), (100, 150)),
            ("preview-ping.gif", "ping-under", None, None, 18, (240, 240), (120, 120))):
        part = effects[under][0]
        frames = effect_board(under, over, who, part["frame_count"] + extra, size, origin)
        ms = int(round(1000 / (part["animation_speed"] * 60)))
        frames[0].save(os.path.join(out_dir, gif), save_all=True, append_images=frames[1:], duration=ms, loop=0)
        sheet = Image.new("RGB", (frames[0].width, frames[0].height * 4), (30, 30, 32))
        for i, f in enumerate(range(0, part["frame_count"], max(1, part["frame_count"] // 4))[:4]):
            sheet.paste(frames[f], (0, i * frames[0].height))
        sheet.save(os.path.join(out_dir, gif.replace(".gif", "-frames.png")))
    print("previews:", out_dir)


if __name__ == "__main__":
    previews()
