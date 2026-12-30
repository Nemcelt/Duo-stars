"""Builds the pictures of the mod portal page and README (docs/portal/images/).

Sources: the 512 px icon renders of tools/models (tools/models/build/icons/),
the icons, moons and role badges of graphics/, the in-game pictures of
tools/showcase.ps1 (tools/build/showcase/: duo, trains, enemies) and the
pictures of the Quality of Life mod (../duo-stars-qol). Output: light JPEGs,
linked from docs/portal/description.md through raw.githubusercontent.com.

Usage: python tools/portal-images.py
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RENDERS = ROOT / "tools" / "models" / "build" / "icons"
ICONS = ROOT / "graphics" / "icons"
SHOTS = ROOT / "tools" / "build" / "showcase"
QOL = ROOT.parent / "duo-stars-qol" / "docs" / "portal" / "images"
OUT = ROOT / "docs" / "portal" / "images"
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
TEXT = (255, 230, 192)
SUBTITLE = (243, 217, 168)
BG = (27, 26, 28)
WARM = (74, 60, 44)
NIGHT = (34, 42, 72)
WIDTH = 1280
TIER_COLOURS = [(236, 188, 72), (226, 88, 70), (82, 146, 236), (84, 206, 112), (186, 92, 236), (120, 226, 240)]
MOONS = ["lumen", "cendre", "ion", "muta", "givre"]

# The wall of icons, in drawing order: neighbours differ in shape and colour.
WALL = """
chlorine ethylene ngl fam.item-sulfur.1 fam.item-speed-module-3.1 bearing-3 board-2 frost-core binary-turret
item-automation-science-pack-1 titacier frame-5 valve-block-4 item-logistic-science-pack-1 brine natural-gas
fam.item-maglev-battery.1 stator-6 goldanium item-chemical-science-pack-1 fam.rocket-turret.5 light-flux cryolithe
nitric-acid item-quantum-processor-1 fam.item-productivity-module-3.1 sight-5 oxygen item-utility-science-pack-1
mutant-cortex item-atomic-bomb-1 duo-alloy fam.item-refined-hazard-concrete.1 silicon-wafer
item-production-science-pack-1 glycol bronze-gear-wheel ember-core item-electromagnetic-science-pack-1 refractory-6
dry-gas photonic-matrix item-nuclear-fuel-1 fam.item-quality-module-2.1 mutanium-rod item-power-armor-mk2-1
caustic-soda cryonite-lens nitrogen gold-wire item-explosives-1 board-6 fam.nuclear-reactor.6
item-metallurgic-science-pack-1 bearing-6 hot-glycol item-tank-1 silver-core frame-3 item-military-science-pack-1
liquid-methane pvc item-supercapacitor-1 silane
""".split()


# ---------------------------------------------------------------- helpers

def font(size):
    return ImageFont.truetype(FONT, size)


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    img.convert("RGB").save(path, "JPEG", quality=84, optimize=True, progressive=True)
    print(f"{name}: {img.size[0]}x{img.size[1]}, {path.stat().st_size // 1024} KB")


def crop(path, box, size=None):
    """A picture, cropped (left, top, right, bottom) and resized (to WIDTH by default)."""
    img = Image.open(path).convert("RGB").crop(box)
    return img.resize(size or (WIDTH, round(img.height * WIDTH / img.width)), Image.LANCZOS)


def icon(name, size):
    """An icon whose longest side is `size`: the 512 px render, or the 64 px icon of the mod."""
    renders = [RENDERS / f"{name}.png", RENDERS / f"duo-stars-{name}.png"]
    small = [ICONS / f"duo-stars-{name}.png", ICONS / "families" / f"{name}.png"]
    path = next((p for p in renders + small if p.exists()), None)
    if path is None:
        raise SystemExit(f"no picture for the icon {name}")
    img = Image.open(path).convert("RGBA")
    if path in small:
        img = img.crop((0, 0, img.height, img.height))  # without the smaller mipmaps
    img = img.crop(img.getbbox())
    scale = size / max(img.size)
    return img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)


def moon(name, size):
    path = ROOT / "graphics" / "planets" / f"starmap-duo-stars-{name}.png"
    return Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)


def ground(width, height, glow=WARM, at=(0.5, 0.45)):
    """The dark background, with a soft light of colour `glow` around `at` (0 to 1)."""
    img = Image.new("RGB", (width // 8, height // 8))
    pixels = img.load()
    for y in range(img.height):
        for x in range(img.width):
            distance = math.hypot((x / img.width - at[0]) * 1.5, (y / img.height - at[1]) * 1.2)
            light = max(0, 1 - distance * 1.35) ** 1.6
            pixels[x, y] = tuple(round(b + (g - b) * light) for b, g in zip(BG, glow))
    return img.resize((width, height), Image.BICUBIC).convert("RGBA")


def over(img, layer, x, y):
    """alpha_composite of a layer that may stick out of the picture."""
    left, top = max(0, x), max(0, y)
    right, bottom = min(img.width, x + layer.width), min(img.height, y + layer.height)
    if right > left and bottom > top:
        img.alpha_composite(layer.crop((left - x, top - y, right - x, bottom - y)), (left, top))


def put(img, layer, cx, cy, shadow=True):
    x, y = round(cx - layer.width / 2), round(cy - layer.height / 2)
    if shadow:
        dark = Image.new("RGBA", (layer.width + 60, layer.height + 60))
        dark.paste((0, 0, 0, 170), (30, 38), layer.split()[3])
        over(img, dark.filter(ImageFilter.GaussianBlur(9)), x - 30, y - 30)
    over(img, layer, x, y)


def label(img, x, y, text, size, fill=TEXT, anchor="mm"):
    ImageDraw.Draw(img).text((x, y), text, font=font(size), fill=fill, anchor=anchor)


def title(img, x, y, text, size, fill=TEXT, anchor="la"):
    shadow = Image.new("RGBA", img.size)
    ImageDraw.Draw(shadow).text((x + 2, y + 4), text, font=font(size), fill=(0, 0, 0, 230), anchor=anchor)
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(img).text((x, y), text, font=font(size), fill=fill, anchor=anchor)


def plate(name, items, columns, cell, size, label_size):
    """Icons in rows on the background, the name of each under it."""
    rows = math.ceil(len(items) / columns)
    img = ground(WIDTH, rows * cell + 36)
    step = (WIDTH - 40) / columns
    for i, (key, text) in enumerate(items):
        cx, cy = 20 + step * (i % columns + 0.5), 4 + cell * (i // columns + 0.5)
        put(img, icon(key, size), cx, cy)
        label(img, cx, cy + size / 2 + 24, text, label_size)
    save(img, name)


# ---------------------------------------------------------------- pictures

def banner():
    img = ground(1600, 480, NIGHT, (0.75, 0.4))
    draw, rng = ImageDraw.Draw(img), random.Random(4)
    for _ in range(420):
        light = rng.randint(40, 210)
        x, y = rng.randint(0, 1599), rng.randint(0, 479)
        draw.ellipse((x, y, x + rng.choice((1, 1, 2)), y + 1), fill=(255, 245, 225, light))
    for name, x, y, size in (("ion", 1010, 105, 120), ("cendre", 1500, 95, 150), ("muta", 1130, 385, 170),
                             ("givre", 850, 400, 95), ("lumen", 1345, 300, 390)):
        put(img, moon(name, size), x, y, shadow=False)
    title(img, 64, 140, "DUO STARS", 126)
    title(img, 70, 290, "A Space Age overhaul built for two players", 38, SUBTITLE)
    save(img, "banner.jpg")


def duo():
    img = crop(SHOTS / "duo.png", (500, 480, 1420, 912)).convert("RGBA")
    for x, key, text in ((150, "valkyrie", "Valkyrie"), (1130, "pilot", "Pilot")):
        badge = Image.open(ROOT / "graphics" / "duo-hud" / f"role-{key}.png").convert("RGBA")
        put(img, badge.resize((150, 150), Image.LANCZOS), x, 270)
        title(img, x, 356, text, 38, anchor="ma")
    save(img, "duo.jpg")


def tiers():
    families = ["assembling-machine", "oil-refinery", "foundry", "nuclear-reactor", "gun-turret"]
    row, top = 176, 62
    img = ground(WIDTH, row * len(families) + top)
    for tier, colour in enumerate(TIER_COLOURS, start=1):
        x = 118 + (tier - 1) * 209
        label(img, x, 32, f"Tier {tier}", 26, colour)
        for i, family in enumerate(families):
            put(img, icon(f"fam.{family}.{tier}", 158), x, top + row * (i + 0.5) - 6)
    save(img, "tiers.jpg")


def icons():
    step, size = 112, 88
    img = ground(WIDTH, 560, (88, 68, 46))
    index = 11
    for row in range(-1, img.height // step + 2):
        for column in range(-1, img.width // step + 2):
            x = column * step + (step / 2 if row % 2 else 0)
            put(img, icon(WALL[index % len(WALL)], size), x, step * (row * 0.92 + 0.5))
            index += 1
    save(img, "icons.jpg")


def moons():
    img = ground(WIDTH, 330, NIGHT)
    for i, name in enumerate(MOONS):
        put(img, moon(name, 236), 140 + i * 250, 142, shadow=False)
        label(img, 140 + i * 250, 292, name.capitalize(), 28)
    save(img, "moons.jpg")


def quality_of_life():
    img = ground(WIDTH, 470)
    title(img, 22, 24, "QUALITY OF LIFE", 62)
    label(img, 1262, 66, "Optional add-on, seven comfort features", 27, SUBTITLE, "rm")
    width, height = 408, 270
    for i, (name, box, text) in enumerate((("walk", (250, 60, 1010, 563), "Walk between buildings"),
                                           ("chests", (10, 0, 525, 341), "Merged chests"),
                                           ("repair", (480, 30, 1229, 526), "Repair turrets"))):
        x = 14 + i * (width + 14)
        img.paste(crop(QOL / f"{name}.jpg", box, (width, height)), (x, 136))
        label(img, x + width / 2, 438, text, 25)
    save(img, "qol.jpg")


def main():
    missing = [p for p in (RENDERS, QOL, SHOTS / "duo.png", SHOTS / "trains.png", SHOTS / "enemies.png") if not p.exists()]
    if missing:
        raise SystemExit(f"missing {', '.join(map(str, missing))}: see the sources at the top of this file")
    banner()
    duo()
    tiers()
    icons()
    plate("petrochemistry.jpg", [
        ("gas-plant", "Gas plant"), ("steam-cracker", "Steam cracker"), ("chlor-alkali-cell", "Chlor-alkali cell"),
        ("air-separator", "Air separator"), ("arc-furnace", "Arc furnace"), ("oxygen-converter", "Oxygen converter"),
        ("cooling-tower", "Cooling tower"), ("alloy-furnace", "Alloy furnace")], columns=4, cell=262, size=192, label_size=25)
    moons()
    plate("turrets.jpg", [
        ("fam.laser-turret.2", "Laser"), ("fam.tesla-turret.3", "Tesla"), ("fam.rocket-turret.4", "Rocket"),
        ("plasma-turret", "Plasma"), ("twin-turret", "Twin"), ("binary-turret", "Binary")], columns=6, cell=206, size=150, label_size=25)
    save(crop(SHOTS / "enemies.png", (300, 80, 1620, 820)), "enemies.jpg")
    save(crop(SHOTS / "trains.png", (0, 380, 1920, 760)), "trains.jpg")
    plate("projects.jpg", [
        ("rail-network", "Rail network"), ("planetary-rampart", "Planetary rampart"), ("orbital-springboard", "Orbital springboard"),
        ("computing-center", "Computing centre"), ("duo-lighthouse", "Duo lighthouse")], columns=5, cell=250, size=190, label_size=24)
    quality_of_life()


if __name__ == "__main__":
    main()
