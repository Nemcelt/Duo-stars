"""Builds the pictures of the mod portal page (docs/portal/images/).

Sources: the in-game pictures of tools/showcase.ps1 (tools/build/showcase/),
the moon pictures and technology icons of graphics/. Output: light JPEGs,
linked from docs/portal/description.md through raw.githubusercontent.com.

Usage: python tools/portal-images.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tools" / "build" / "showcase"
OUT = ROOT / "docs" / "portal" / "images"
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
TEXT = (255, 230, 192)
BG = (27, 26, 28)
WIDTH = 1280


def font(size):
    return ImageFont.truetype(FONT, size)


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    img.convert("RGB").save(path, "JPEG", quality=84, optimize=True, progressive=True)
    print(f"{name}: {img.size[0]}x{img.size[1]}, {path.stat().st_size // 1024} KB")


def crop(name, box=None, width=WIDTH):
    """An in-game picture, cropped (left, top, right, bottom in 1920x1080) and resized."""
    img = Image.open(SHOTS / name).convert("RGB")
    if box:
        img = img.crop(box)
    return img.resize((width, round(img.size[1] * width / img.size[0])), Image.LANCZOS)


def shadowed_text(img, xy, text, size, fill=TEXT, anchor="la"):
    draw_font = font(size)
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((xy[0] + 2, xy[1] + 3), text, font=draw_font, fill=(0, 0, 0, 220), anchor=anchor)
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(3)))
    ImageDraw.Draw(img).text(xy, text, font=draw_font, fill=fill, anchor=anchor)


def labelled_strip(images, labels, cell, gap=8, label_size=26, pad=16):
    """Pictures side by side on the dark background, a label under each."""
    n = len(images)
    w = n * cell[0] + (n - 1) * gap + 2 * pad
    h = cell[1] + label_size + 3 * pad
    strip = Image.new("RGBA", (w, h), BG + (255,))
    for i, (img, label) in enumerate(zip(images, labels)):
        img = img.convert("RGBA")
        img.thumbnail(cell, Image.LANCZOS)
        x = pad + i * (cell[0] + gap)
        strip.alpha_composite(img, (x + (cell[0] - img.size[0]) // 2, pad + (cell[1] - img.size[1]) // 2))
        ImageDraw.Draw(strip).text((x + cell[0] // 2, pad * 2 + cell[1]), label, font=font(label_size),
                                   fill=TEXT, anchor="mt")
    return strip


def banner():
    img = crop("tiers.png", (0, 210, 1920, 690), 1600).convert("RGBA")
    shade = Image.new("RGBA", img.size)
    draw = ImageDraw.Draw(shade)
    for x in range(img.size[0]):
        alpha = int(235 * max(0.0, 1 - x / (img.size[0] * 0.62)) ** 1.3)
        draw.line([(x, 0), (x, img.size[1])], fill=(12, 11, 14, alpha))
    img.alpha_composite(shade)
    shadowed_text(img, (60, 120), "DUO STARS", 120)
    shadowed_text(img, (64, 262), "A Space Age overhaul built for two players", 38, fill=(243, 217, 168))
    save(img, "banner.jpg")


def moons():
    names = ["lumen", "cendre", "ion", "muta", "givre"]
    images = [Image.open(ROOT / "graphics" / "planets" / f"starmap-duo-stars-{n}.png") for n in names]
    save(labelled_strip(images, [n.capitalize() for n in names], (230, 230)), "moons.jpg")


def projects():
    keys = ["rail-network", "planetary-rampart", "orbital-springboard", "computing-center", "duo-lighthouse"]
    labels = ["Rail network", "Planetary rampart", "Orbital springboard", "Computing centre", "Duo lighthouse"]
    images = [Image.open(ROOT / "graphics" / "technology" / f"duo-stars-{k}.png") for k in keys]
    save(labelled_strip(images, labels, (230, 200), label_size=22), "projects.jpg")


def main():
    missing = [n for n in ("tiers.png", "duo.png", "petrochemistry.png") if not (SHOTS / n).exists()]
    if missing:
        raise SystemExit(f"missing {missing}: run tools/showcase.ps1 first")
    banner()
    save(crop("duo.png", (300, 200, 1620, 942)), "duo.jpg")
    save(crop("tiers.png", (80, 160, 1840, 1000)), "tiers.jpg")
    save(crop("reactors.png", (60, 300, 1860, 720)), "reactors.jpg")
    save(crop("defense.png", (90, 150, 1830, 930)), "defense.jpg")
    save(crop("petrochemistry.png", (0, 0, 1920, 1000)), "petrochemistry.jpg")
    save(crop("trains.png", (0, 380, 1920, 760)), "trains.jpg")
    save(crop("enemies.png", (300, 80, 1620, 820)), "enemies.jpg")
    moons()
    projects()


if __name__ == "__main__":
    main()
