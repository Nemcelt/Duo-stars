"""
Draws the Duo HUD sprites into graphics/duo-hud/: role badges, ability
icons, stage pips, the aura and shield marks and the 8 partner arrows.

Procedural (Pillow + numpy), drawn at 4x then reduced; deterministic.
Usage:  python tools/make-duo-hud.py [--preview out.png]
"""

import argparse
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "graphics", "duo-hud")
K = 4  # supersampling

JADE = (38, 168, 128)
GOLD = (236, 190, 96)
NIGHT = (34, 58, 128)
SILVER = (200, 210, 228)
WHITE = (250, 250, 250, 255)
PREVIEW = []


def canvas(size):
    return Image.new("RGBA", (size * K, size * K), (0, 0, 0, 0))


def reduce(img, size):
    return img.resize((size, size), Image.LANCZOS)


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name), optimize=True)
    PREVIEW.append(img)


def shadowed(emblem, S, strength=0.55):
    """Emblem over its own soft drop shadow."""
    a = np.asarray(emblem).astype(np.float32)
    a[..., :3] = 0
    a[..., 3] *= strength
    shadow = Image.fromarray(a.astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(S * 0.02))
    out = Image.new("RGBA", emblem.size, (0, 0, 0, 0))
    out.alpha_composite(shadow, (int(S * 0.012), int(S * 0.02)))
    out.alpha_composite(emblem)
    return out


def outlined(emblem, S, width=0.035):
    """Emblem with a dark outline, readable on any slot background."""
    alpha = emblem.getchannel("A").filter(ImageFilter.MaxFilter(int(S * width) | 1))
    out = Image.new("RGBA", emblem.size, (16, 16, 20, 0))
    out.putalpha(alpha.point(lambda v: int(v * 0.9)))
    out.alpha_composite(emblem)
    return out


# ------------------------------------------------------------------ badges

def disc(S, color, ring_light, ring_dark):
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    nx, ny = (xx - S / 2) / (S / 2), (yy - S / 2) / (S / 2)
    r = np.sqrt(nx * nx + ny * ny)
    light = np.clip(0.5 - (nx + ny) * 0.35, 0, 1)[..., None]
    ring = np.array(ring_dark, np.float32) / 255 * (1 - light) + np.array(ring_light, np.float32) / 255 * light
    col = np.array(color, np.float32) / 255
    body = np.clip(col * np.clip(0.95 - (nx + ny) * 0.22 - r * 0.3, 0.3, 1.15)[..., None], 0, 1)
    a = np.zeros((S, S, 4), np.float32)
    a[..., :3] = np.where((r < 0.84)[..., None], body, ring)
    a[..., 3] = np.clip((0.98 - r) * S * 0.5, 0, 1)
    return Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA")


def wing(d, c, S, side, color):
    """Three swept feathers from the centre outwards; side = -1 or 1."""
    for i, (length, drop, width) in enumerate(((0.40, -0.10, 0.11), (0.34, 0.02, 0.09), (0.26, 0.13, 0.075))):
        x0, y0 = c + side * S * 0.06, c - S * 0.02 + i * S * 0.05
        x1, y1 = c + side * S * length, c + S * drop - S * 0.12
        d.polygon([(x0, y0 - S * width * 0.5), (x1, y1), (x0, y0 + S * width * 0.5)], fill=color)


def valkyrie_emblem(S):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    gold = GOLD + (255,)
    wing(d, c, S, -1, WHITE)
    wing(d, c, S, 1, WHITE)
    # Helm: a rounded crown with a nose guard, in gold.
    d.pieslice((c - S * 0.13, c - S * 0.2, c + S * 0.13, c + S * 0.06), 180, 360, fill=gold)
    d.rectangle((c - S * 0.13, c - S * 0.07, c + S * 0.13, c + S * 0.1), fill=gold)
    d.polygon([(c - S * 0.13, c + S * 0.1), (c + S * 0.13, c + S * 0.1), (c, c + S * 0.24)], fill=gold)
    d.rectangle((c - S * 0.1, c - S * 0.03, c + S * 0.1, c + S * 0.02), fill=(20, 70, 56, 255))  # eye slit
    d.rectangle((c - S * 0.018, c - S * 0.03, c + S * 0.018, c + S * 0.14), fill=gold)            # nose guard
    return img


def pilot_emblem(S):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    R, w = S * 0.27, S * 0.065
    d.ellipse((c - R, c - R + S * 0.03, c + R, c + R + S * 0.03), outline=WHITE, width=int(w))
    cy = c + S * 0.03
    for a in (math.pi / 2, math.pi * 7 / 6, -math.pi / 6):
        d.line([(c, cy), (c + R * 0.95 * math.cos(a), cy + R * 0.95 * math.sin(a))], fill=WHITE, width=int(w * 0.8))
    d.ellipse((c - S * 0.08, cy - S * 0.08, c + S * 0.08, cy + S * 0.08), fill=SILVER + (255,))
    # Speed chevrons above the wheel.
    for i in range(2):
        y = c - S * 0.36 + i * S * 0.07
        d.line([(c - S * 0.16, y + S * 0.06), (c, y), (c + S * 0.16, y + S * 0.06)], fill=(140, 200, 255, 255), width=int(S * 0.04))
    return img


def none_emblem(S):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    w = int(S * 0.075)
    # Question mark: an open hook, a short stem and a dot.
    d.arc((c - S * 0.14, c - S * 0.3, c + S * 0.14, c - S * 0.02), 160, 430, fill=WHITE, width=w)
    d.line([(c + S * 0.025, c - S * 0.03), (c, c + S * 0.01), (c, c + S * 0.09)], fill=WHITE, width=w, joint="curve")
    d.ellipse((c - w * 0.7, c + S * 0.16, c + w * 0.7, c + S * 0.16 + w * 1.4), fill=WHITE)
    return img


def badge(color, ring_light, ring_dark, emblem, size=128):
    S = size * K
    img = disc(S, color, ring_light, ring_dark)
    img.alpha_composite(shadowed(emblem(S), S))
    return reduce(img, size)


# ------------------------------------------------------------------- powers

def power_icon(draw, size=64):
    S = size * K
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw(ImageDraw.Draw(img), S / 2, S)
    return reduce(outlined(img, S), size)


def forge(d, c, S):
    # Anvil with a spark burst.
    steel, dark = (196, 202, 214, 255), (120, 126, 140, 255)
    d.polygon([(c - S * 0.36, c - S * 0.02), (c + S * 0.3, c - S * 0.02), (c + S * 0.3, c + S * 0.08),
               (c + S * 0.12, c + S * 0.12), (c - S * 0.18, c + S * 0.12), (c - S * 0.36, c + S * 0.04)], fill=steel)
    d.rectangle((c - S * 0.1, c + S * 0.12, c + S * 0.06, c + S * 0.24), fill=dark)
    d.rectangle((c - S * 0.22, c + S * 0.24, c + S * 0.18, c + S * 0.32), fill=steel)
    spark = (255, 170, 60, 255)
    for i in range(7):
        a = -math.pi * (0.1 + i * 0.8 / 6)
        r0, r1 = S * 0.1, S * (0.26 if i % 2 else 0.34)
        x, y = c - S * 0.02, c - S * 0.08
        d.line([(x + r0 * math.cos(a), y + r0 * math.sin(a)), (x + r1 * math.cos(a), y + r1 * math.sin(a))], fill=spark, width=int(S * 0.04))
    d.ellipse((c - S * 0.09, c - S * 0.15, c + S * 0.05, c - S * 0.01), fill=(255, 230, 140, 255))


def atelier(d, c, S):
    # Gear with a lightning bolt: hand crafting, fast.
    gear_col, hole = (200, 210, 228, 255), (0, 0, 0, 0)
    pts = []
    teeth = 9
    for i in range(teeth * 4):
        a = i / (teeth * 4) * 2 * math.pi
        r = S * (0.36 if (i % 4) in (1, 2) else 0.28)
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=gear_col)
    d.ellipse((c - S * 0.17, c - S * 0.17, c + S * 0.17, c + S * 0.17), fill=hole)
    bolt = (255, 214, 80, 255)
    d.polygon([(c + S * 0.05, c - S * 0.3), (c - S * 0.12, c + S * 0.03), (c, c + S * 0.03), (c - S * 0.05, c + S * 0.3),
               (c + S * 0.13, c - S * 0.04), (c + S * 0.01, c - S * 0.04)], fill=bolt)


def beacon(d, c, S):
    # Map pin over a ground ring.
    teal = (90, 220, 190, 255)
    d.ellipse((c - S * 0.3, c + S * 0.18, c + S * 0.3, c + S * 0.36), outline=teal, width=int(S * 0.04))
    d.pieslice((c - S * 0.2, c - S * 0.4, c + S * 0.2, c), 180, 360, fill=(240, 244, 250, 255))
    d.polygon([(c - S * 0.2, c - S * 0.2), (c + S * 0.2, c - S * 0.2), (c, c + S * 0.27)], fill=(240, 244, 250, 255))
    d.ellipse((c - S * 0.08, c - S * 0.28, c + S * 0.08, c - S * 0.12), fill=teal)


def sprint(d, c, S):
    # A boot running to the right, with a wing at the heel.
    white, red, sky = (236, 242, 250, 255), (226, 84, 70, 255), (120, 215, 255, 255)

    def points(*pairs):
        return [(c + x * S, c + y * S) for x, y in pairs]

    d.polygon(points((-0.10, -0.36), (0.14, -0.36), (0.15, -0.04), (0.36, 0.08), (0.40, 0.24), (-0.12, 0.24),
                     (-0.13, 0.0)), fill=white)
    d.rounded_rectangle(points((-0.14, 0.24), (0.42, 0.33)), radius=S * 0.04, fill=red)
    d.rectangle(points((-0.12, -0.38), (0.16, -0.28)), fill=red)
    for y, length in ((-0.22, 0.34), (-0.08, 0.28), (0.05, 0.2)):
        d.polygon(points((-0.04, y), (-0.04 - length, y - 0.10), (-0.04 - length * 0.55, y + 0.10), (-0.02, y + 0.11)),
                  fill=sky)


# -------------------------------------------------------------- small marks

def stage_pips(stage, width=60, height=16):
    """Three diamonds, `stage` of them lit in gold."""
    W, H = width * K, height * K
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = H * 0.42
    for i in range(3):
        cx, cy = W * (i + 0.5) / 3, H / 2
        diamond = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
        if i < stage:
            d.polygon(diamond, fill=GOLD + (255,), outline=(255, 236, 180, 255), width=K)
        else:
            d.polygon(diamond, fill=(46, 46, 52, 255), outline=(110, 110, 118, 255), width=K)
    return img.resize((width, height), Image.LANCZOS)


def aura_mark(size=32):
    S = size * K
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = int(S * 0.1)
    d.ellipse((S * 0.06, S * 0.2, S * 0.62, S * 0.76), outline=(90, 220, 190, 255), width=w)
    d.ellipse((S * 0.38, S * 0.2, S * 0.94, S * 0.76), outline=(236, 190, 96, 255), width=w)
    return reduce(img, size)


def shield_mark(size=32):
    S = size * K
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(S * 0.5, S * 0.08), (S * 0.86, S * 0.2), (S * 0.8, S * 0.58), (S * 0.5, S * 0.92), (S * 0.2, S * 0.58), (S * 0.14, S * 0.2)]
    d.polygon(pts, fill=(110, 180, 255, 255))
    d.polygon([(S * 0.5, S * 0.16), (S * 0.78, S * 0.26), (S * 0.73, S * 0.56), (S * 0.5, S * 0.83)], fill=(170, 215, 255, 255))
    return reduce(outlined(img, S, 0.05), size)


def arrow(direction, size=32):
    """Arrow pointing to direction 0..7 (0 = north, clockwise)."""
    S = size * K
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(0, -0.4), (0.3, 0.02), (0.11, 0.02), (0.11, 0.38), (-0.11, 0.38), (-0.11, 0.02), (-0.3, 0.02)]
    a = direction * math.pi / 4
    ca, sa = math.cos(a), math.sin(a)
    d.polygon([(S / 2 + (x * ca - y * sa) * S, S / 2 + (x * sa + y * ca) * S) for x, y in pts], fill=(255, 214, 110, 255))
    return reduce(outlined(img, S, 0.06), size)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview")
    args = parser.parse_args()

    save(badge(JADE, (255, 230, 160), (150, 104, 30), valkyrie_emblem), "role-valkyrie.png")
    save(badge(NIGHT, (220, 228, 244), (70, 78, 100), pilot_emblem), "role-pilot.png")
    save(badge((84, 86, 94), (200, 200, 206), (60, 60, 66), none_emblem), "role-none.png")
    for name, draw in (("forge", forge), ("atelier", atelier), ("beacon", beacon), ("sprint", sprint)):
        save(power_icon(draw), f"power-{name}.png")
    for stage in range(4):
        save(stage_pips(stage), f"stage-{stage}.png")
    save(aura_mark(), "aura.png")
    save(shield_mark(), "shield.png")
    for direction in range(8):
        save(arrow(direction), f"arrow-{direction}.png")

    if args.preview:
        sheet = Image.new("RGBA", (1400, 150), (40, 40, 44, 255))
        x = 4
        for img in PREVIEW:
            sheet.alpha_composite(img, (x, 4))
            x += img.size[0] + 6
            if x > 1360:
                break
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
