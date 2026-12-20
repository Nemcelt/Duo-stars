"""Draws the markers of the adjustable inserter panel (scripts/adjustable-inserter.lua).

Pickup = a yellow bar across the inserter -> tile line, drop = a yellow arrow
pointing away from the inserter, in the look of the game's own indicators.
Eight orientations (0 = north, then clockwise by 45 degrees), a pale "ghost"
copy of each (the other marker, shown faded in each grid), and 128 px badges
for the technology icons.

Usage: python tools/make-inserter-markers.py
Writes graphics/gui/inserter-*.png (shipped in duo-stars itself).
"""
import os

from PIL import Image, ImageDraw

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(REPO, "graphics", "gui")
FILL = (255, 222, 74, 255)
EDGE = (214, 128, 24, 255)
SS = 4  # supersampling


def arrow(size):
    s = size * SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(s * 0.5, s * 0.16), (s * 0.88, s * 0.72), (s * 0.12, s * 0.72)]
    d.polygon(pts, fill=FILL, outline=EDGE)
    d.line(pts + [pts[0]], fill=EDGE, width=max(2, s // 22), joint="curve")
    return im


def bar(size):
    s = size * SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    box = (s * 0.12, s * 0.38, s * 0.88, s * 0.62)
    d.rounded_rectangle(box, radius=s * 0.06, fill=FILL, outline=EDGE, width=max(2, s // 22))
    return im


def lock(size):
    s = size * SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = max(2, s // 12)
    grey, dark = (200, 200, 200, 255), (40, 40, 40, 255)
    d.arc((s * 0.32, s * 0.16, s * 0.68, s * 0.56), 180, 360, fill=grey, width=w)
    d.line((s * 0.32 + w / 2, s * 0.36, s * 0.32 + w / 2, s * 0.48), fill=grey, width=w)
    d.line((s * 0.68 - w / 2, s * 0.36, s * 0.68 - w / 2, s * 0.48), fill=grey, width=w)
    d.rounded_rectangle((s * 0.24, s * 0.46, s * 0.76, s * 0.84), radius=s * 0.06, fill=grey, outline=dark, width=max(1, s // 40))
    d.ellipse((s * 0.46, s * 0.57, s * 0.54, s * 0.65), fill=dark)
    return im


def finish(im, size, angle, alpha=1.0):
    im = im.rotate(-angle, resample=Image.BICUBIC)  # PIL turns counter-clockwise
    im = im.resize((size, size), Image.LANCZOS)
    if alpha < 1:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im.putalpha(a)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    for d in range(8):
        angle = d * 45
        finish(arrow(64), 64, angle).save(os.path.join(OUT, f"inserter-drop-{d}.png"))
        finish(arrow(64), 64, angle, 0.4).save(os.path.join(OUT, f"inserter-drop-{d}-ghost.png"))
        finish(bar(64), 64, angle).save(os.path.join(OUT, f"inserter-pickup-{d}.png"))
        finish(bar(64), 64, angle, 0.4).save(os.path.join(OUT, f"inserter-pickup-{d}-ghost.png"))
    finish(lock(64), 64, 0, 0.7).save(os.path.join(OUT, "inserter-lock.png"))
    # technology badges: an arrow (sides), a diagonal arrow, a bar under an arrow (precise drop)
    finish(arrow(128), 128, 90).save(os.path.join(OUT, "inserter-badge-sides.png"))
    finish(arrow(128), 128, 45).save(os.path.join(OUT, "inserter-badge-diagonal.png"))
    badge = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    small = finish(arrow(128), 80, 180)
    badge.alpha_composite(small, (24, 4))
    badge.alpha_composite(finish(bar(128), 80, 0), (24, 52))
    badge.save(os.path.join(OUT, "inserter-badge-offset.png"))
    print("written to", OUT)


if __name__ == "__main__":
    main()
