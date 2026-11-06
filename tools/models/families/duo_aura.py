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

Parts (FAMILY["render"]):
  aura-under   FRAMES frames, one turn in LOOP_SECONDS, colour and glow
               passes, centred on the character's feet

Previews (plain Python, after make.py fam.duo-aura):
  python tools/models/families/duo_aura.py
writes tools/models/build/families/duo-aura/preview.gif (the valkyrie and
the pilot by day on dark and light ground, and at night, at game zoom),
preview-close.gif (the same at 64 px per tile) and preview-frames.png.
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
    part = {"files": files, "frame": [SIZE, SIZE], "shift": [0, 0], "line_length": 8,
            "passes": ["color", "glow"], "loop": True, "scale": 0.5,
            "animation_speed": FRAMES / (LOOP_SECONDS * 60)}
    return {"parts": {"aura-under": part}}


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

    def put(canvas, img, shift, scale, mode, night):
        if scale == 1:
            img = img.resize((img.size[0] * 2, img.size[1] * 2), Image.BILINEAR)
        w, h = img.size
        x = int(round(ORIGIN[0] + shift[0] * PX - w / 2))
        y = int(round(ORIGIN[1] + shift[1] * PX - h / 2))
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
    print("previews:", out_dir)


if __name__ == "__main__":
    previews()
