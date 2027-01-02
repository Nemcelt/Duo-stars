"""What stands on a moon and lies in its ground: rocks, scenery, deposits, its
pipe of glass. Lumen has its own tool (lumen-art.py), whose helpers this one uses.

  python tools/moon-scenery.py                            everything (about a minute)
  python tools/moon-scenery.py --only cendre:vent,cendre:rock
  python tools/moon-scenery.py --skip-render              the sprites again from the last renders
  python tools/moon-scenery.py --sheet                    only the picture of it all: tmp/<moon>-decor.jpg

Models: tools/models/<moon>.py (raw pictures in tools/models/build/scenery-<moon>/).
Lua: prototypes/satellite-economy/<moon>-look.lua, which knows the frame sizes
below: change both together. Grounds and skies: moon-grounds.py.
Writes graphics/entity/<moon>, and the icons of what can be picked up.
"""

import argparse
import importlib.util
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("lumen_art", os.path.join(ROOT, "tools", "lumen-art.py"))
art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)

# things: {model: (how many looks, tiles wide, tiles high, darkened by, light held back to[, pictures of its loop])}
# A thing that moves has a row of pictures for each look, and one shadow a look. In STILL, only its light moves.
# ores: {model: (dust around it, strength of the dust, darkened by, name of the item)}
MOONS = {
    "cendre": dict(
        things={"column": (3, 6, 6, .92, .30), "vent": (3, 4, 4, .92, .34), "blade": (3, 4, 4, 1.0, .30),
                "rock": (3, 4, 3, .92, .30), "pebble": (6, 1.5, 1.5, .92, .30)},
        ores={"slag": ((74, 58, 62), .42, 1.0, "slag"), "ember-ash": ((96, 62, 46), .50, 1.0, "ember-ash"),
              "gold": ((92, 70, 40), .34, 1.0, "gold-ore")},
        shining=("ember-ash",), pipe=("magma-pipe", (22, 9, 5)),
        icons={"column-3-SE": "basalt-columns", "vent-1-SE": "magma-vent", "blade-1-SE": "obsidian-blades", "rock-1-SE": "cendre-rock"},
        # one Blender each; run together they share the graphics card
        renders=["column", "vent,blade", "rock,oreicon", "ore", "pipe"]),
    "muta": dict(
        things={"boil": (3, 4, 4, .92, .30, 16), "maw": (3, 4, 4, .92, .30, 16), "eye": (3, 3, 3, .95, .34, 8), "tentacle": (3, 4, 4, .92, .26, 16),
                "rib": (3, 6, 5, .90, .30), "rock": (3, 4, 3, .92, .26), "pebble": (6, 1.5, 1.5, .92, .30), "villi": (6, 1.5, 1.5, .92, .26)},
        ores={"silt": ((62, 34, 24), .40, .95, "silt"), "biomass": ((52, 70, 20), .44, .92, "biomass"), "mutanium": ((62, 28, 66), .40, .95, "mutanium-ore")},
        shining=("biomass", "mutanium"), pipe=("bile-pipe", (16, 18, 6)), ground="flesh",
        icons={"boil-1-00-SE": "muta-boil", "maw-1-08-SE": "muta-maw", "eye-1-03-SE": "muta-eye", "tentacle-1-00-SE": "muta-tentacle", "rib-1-SE": "muta-ribs", "rock-1-SE": "muta-rock",
               "artery-h-01-SE": "muta-artery"},
        renders=["boil", "maw", "eye,tentacle", "rib,rock,oreicon", "ore,pipe", "artery-h,artery-v", "artery-ne,artery-nw", "artery-se,artery-sw"]),
    "ion": dict(
        things={"crater": (3, 8, 8, .92, .30), "tree": (3, 5, 5, .95, .20, 16), "arch": (2, 5, 5, .95, .30, 16), "orb": (2, 4, 4, .95, .30, 16),
                "rock": (3, 4, 3, .92, .30), "pebble": (6, 1.5, 1.5, .92, .30), "splinter": (6, 1.5, 1.5, .95, .28)},
        ores={"debris": ((58, 64, 88), .36, 1.0, "ion-debris"), "crystal": ((30, 62, 110), .44, .95, "ion-crystal"), "silver": ((64, 72, 100), .34, 1.0, "silver-ore")},
        shining=("crystal",), pipe=("plasma-pipe", (6, 14, 30)), ground="sand",
        icons={"crater-1-SE": "ion-crater", "tree-1-SE": "ion-tree", "arch-1-SE": "ion-arch", "orb-1-SE": "ion-orb", "rock-1-SE": "ion-rock"},
        renders=["crater,rock", "tree", "arch,orb", "ore", "oreicon,pipe"]),
}
STILL = ("tree", "arch", "orb")
FADED = {"crater": (2.45, 3.15)}  # melts into the ground between these two distances (tiles)


def composed(name, target):
    """The daylight picture and the light of the thing itself, added: an icon."""
    path = lambda g: os.path.join(art.RAW, f"{name}-{g}.png")
    light = path("E") if name.split("-")[0] not in STILL else path("01-E")
    a, b = (Image.open(q).convert("RGBA") for q in (path("S"), light))
    a, b = np.asarray(a).astype(float), np.asarray(b).astype(float)
    a[..., :3] = np.clip(a[..., :3] + .8 * b[..., :3] * b[..., 3:] / 255, 0, 255)
    a[..., 3] = np.maximum(a[..., 3], b[..., 3] * np.clip(b[..., :3].max(2) / 90, 0, 1))  # what only its light draws
    Image.fromarray(a.astype("uint8"), "RGBA").save(os.path.join(art.RAW, target + ".png"))


def weighty(name, w, h, dim):
    """A rock of stronger relief, darker where it meets the ground, without which it reads as a pale cut-out."""
    a = np.asarray(art.body(name, w, h, dim, 1.3)).astype(float)
    solid = a[..., 3] / 255
    grey = a[..., :3].mean(2)
    mean = (grey * solid).sum() / max(solid.sum(), 1)
    a[..., :3] *= (np.clip(mean * .80 + (grey - mean) * 1.7, 4, 255) / np.maximum(grey, 1))[..., None]
    below = np.roll(art.blur(solid[..., None], 7)[..., 0], 5, 0)
    foot = np.clip((solid - np.roll(art.blur(solid[..., None], 9)[..., 0], -9, 0)) * 1.3, 0, .55)  # the lower edge
    a[..., :3] *= (1 - foot)[..., None]
    under = np.clip(below * .75, 0, 1)
    whole = solid + under * (1 - solid)
    a[..., :3] *= (solid / np.maximum(whole, 1e-4))[..., None]
    a[..., 3] = whole * 255
    return Image.fromarray(a.clip(0, 255).astype("uint8"), "RGBA")


def melted(picture, thing):
    """A bowl dug in the ground has no edge: it fades into it."""
    if thing not in FADED:
        return picture
    near, far = FADED[thing]
    a = np.asarray(picture).astype(float)
    y, x = (np.mgrid[0:a.shape[0], 0:a.shape[1]] + .5 - np.array(a.shape[:2])[:, None, None] / 2) / 64
    a[..., 3] *= np.clip((far - np.hypot(x, y)) / (far - near), 0, 1)
    return Image.fromarray(a.astype("uint8"), "RGBA")


def artery(kind):
    """A piece of artery: 16 pictures of the trunk, and the blood that shines in it at half the size.
    Both fade out past the cell, over the next piece, so that no seam shows."""
    side, px = 10, 480
    y, x = np.mgrid[0:px, 0:px]
    x, y = (x + .5) / px * side - side / 2, side / 2 - (y + .5) / px * side
    ramp = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
    ends = {"e": 1 - ramp(x, 4.0, 4.5), "w": ramp(x, -4.5, -4.0), "n": 1 - ramp(y, 4.25, 4.7), "s": ramp(y, -4.5, -4.0)}
    fade = np.ones((px, px))
    for end in {"h": "ew", "v": "ns"}.get(kind, kind):
        fade = fade * ends[end]
    # The bodies lie over each other at a border, the lights add up: theirs must make one.
    share = np.ones((px, px))
    for end in {"h": "ew", "v": "ns"}.get(kind, kind):
        share = share * {"e": 1 - ramp(x, 3.5, 4.0), "n": 1 - ramp(y, 3.5, 4.0)}.get(end, ends[end])
    small = np.asarray(Image.fromarray((share * 255).astype("uint8")).resize((px // 2, px // 2), Image.LANCZOS)) / 255.
    bodies, lights = [], []
    for f in range(16):
        a = np.asarray(art.body(f"artery-{kind}-{f:02d}-S", side, side, .92, 1.25).resize((px, px), Image.LANCZOS)).astype(float)
        solid = a[..., 3] / 255
        under = np.roll(np.asarray(Image.fromarray(a[..., 3].astype("uint8")).filter(ImageFilter.GaussianBlur(5))).astype(float) / 255, (4, 5), (0, 1)) * .5
        whole = solid + under * (1 - solid)
        bodies.append(Image.fromarray(np.dstack([a[..., :3] * (solid / np.maximum(whole, 1e-4))[..., None], whole * fade * 255]).clip(0, 255).astype("uint8"), "RGBA"))
        g = np.asarray(art.glow(f"artery-{kind}-{f:02d}-E", side / 2, side / 2, .20, ((2, .4), (6, .35))).resize((px // 2, px // 2), Image.LANCZOS)).astype(float)
        g[..., 3] *= small
        lights.append(Image.fromarray(g.clip(0, 255).astype("uint8"), "RGBA"))
    art.save(art.sheet_of(bodies, 4), "entity", "muta", f"artery-{kind}.png")
    art.save(art.sheet_of(lights, 4), "entity", "muta", f"artery-{kind}-glow.png")


def make(moon, part):
    m = MOONS[moon]
    art.RAW = os.path.join(ROOT, "tools", "models", "build", "scenery-" + moon)
    if part == "ore":
        art.ore(moon, {k: v[:3] for k, v in m["ores"].items()}, m["shining"])
    elif part == "oreicon":
        for kind, (*_, name) in m["ores"].items():
            for v in range(4):
                art.save_icon(f"icon-ore-{kind}-{v}-SE", name + (f"-{v}" if v else ""))
    elif part == "pipe":
        art.pipe(moon, *m["pipe"])
        for name in (m["pipe"][0], m["pipe"][0] + "-to-ground"):
            art.save_icon(f"icon-{name}-SW", name)
    elif part.startswith("artery-"):
        artery(part.split("-")[1])
    else:
        for thing in [t for t in ("rock", "pebble", "villi", "splinter") if t in m["things"]] if part == "rock" else (part,):
            count, w, h, dim, gain, *loop = m["things"][thing]
            frames = loop[0] if loop else 0
            looks = [f"{thing}-{v + 1}" for v in range(count)]
            names = [f"{n}-{f:02d}" for n in looks for f in range(frames)] if frames else looks
            whole = looks if thing in STILL else names
            art.save(art.sheet_of([weighty(n + "-S", w, h, dim) if thing == "rock" else melted(art.body(n + "-S", w, h, dim, 1.15), thing) for n in whole], count if thing in STILL else frames or count), "entity", moon, thing + ".png")
            art.save(art.sheet_of([melted(art.shadow(n + ("-00" if frames and thing not in STILL else "") + "-shadow", w, h), thing) for n in looks], count), "entity", moon, thing + "-shadow.png")
            art.save(art.sheet_of([art.glow(n + "-E", w, h, gain, ((3, .4), (8, .2)) if thing == "rock" else ((3, .5), (9, .4), (20, .3))) for n in names], frames or count), "entity", moon, thing + "-glow.png")
    for source, name in m["icons"].items():
        if source.startswith(part + "-"):
            composed(source[:-3], "icon-" + name)
            art.save_icon("icon-" + name, name)
    return part


def sheet(moon):
    """Everything on the moon's ground, by day and by night, then the icons."""
    m = MOONS[moon]
    load = lambda *p: np.asarray(Image.open(os.path.join(ROOT, "graphics", *p)).convert("RGBA")).astype(float) / 255
    W, H = 1920, 1160
    ground = load("terrain", moon, f"ground-{m.get('ground', 'crust')}.png")[..., :3]
    base, lights = np.tile(ground, (2, 2, 1))[:H, :W].copy(), np.zeros((H, W, 3))

    def put(picture, x, y, light=False):
        h, w = min(picture.shape[0], H - y), min(picture.shape[1], W - x)
        part, area = picture[:h, :w], (slice(y, y + h), slice(x, x + w))
        if light:
            lights[area] += part[..., :3] * part[..., 3:]
        else:
            base[area] = base[area] * (1 - part[..., 3:]) + part[..., :3] * part[..., 3:]
    x = y = tall = 0
    for thing, (count, w, h, _, _, *loop) in m["things"].items():
        if x + count * w * 64 > W:
            x, y, tall = 0, y + tall, 0
        for suffix in ("-shadow", "", "-glow"):
            picture = load("entity", moon, thing + suffix + ".png")
            if loop and suffix != "-shadow" and (suffix or thing not in STILL):  # a picture of each look, at three moments of its loop
                picture = np.concatenate([picture[int(v * h * 64):int((v + 1) * h * 64), (at := v * loop[0] // 3 * w * 64):at + w * 64] for v in range(count)], 1)
            picture = picture[:, :W]
            put(picture, x, y, suffix == "-glow")
        x, tall = int(x + count * w * 64), int(max(tall, h * 64))
    rng = np.random.default_rng(3)
    for k, kind in enumerate(m["ores"]):
        for ty in range(6):
            for tx in range(8):
                d = np.hypot((tx - 3.5) / 4, (ty - 2.5) / 3)
                if d < 1.05:
                    stage, v = min(7, int(d * 7)), rng.integers(8)
                    cut = (slice(stage * 128, stage * 128 + 128), slice(v * 128, v * 128 + 128))
                    at = (30 + k * 640 + tx * 64, 750 + ty * 64)
                    put(load("entity", moon, f"ore-{kind}.png")[cut], *at)
                    if kind in m["shining"]:
                        put(load("entity", moon, f"ore-{kind}-glow.png")[cut], *at, True)
    o = Image.new("RGB", (W, 2 * H + 130), (70, 68, 70))
    table = np.asarray(Image.open(os.path.join(ROOT, "graphics", "lut", moon + "-night.png"))).astype(float) / 255
    q = np.clip(base * 15, 0, 15).round().astype(int)
    for i, picture in enumerate((base + lights * .8, table[q[..., 1], q[..., 2] * 16 + q[..., 0]] + lights)):
        o.paste(Image.fromarray((np.clip(picture, 0, 1) * 255).astype("uint8")), (0, i * H))
    names = list(m["icons"].values()) + [v[3] + s for v in m["ores"].values() for s in ("", "-1", "-2", "-3")] + [m["pipe"][0], m["pipe"][0] + "-to-ground"]
    for i, name in enumerate(names):
        icon = Image.open(os.path.join(ROOT, "graphics", "icons", f"duo-stars-{name}.png")).convert("RGBA").crop((0, 0, 64, 64)).resize((96, 96), Image.LANCZOS)
        o.paste(icon, (10 + i * 105, 2 * H + 16), icon)
    o.save(os.path.join(ROOT, "tmp", moon + "-decor.jpg"), quality=88)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", default=",".join(f"{moon}:{p}" for moon, m in MOONS.items() for p in ",".join(m["renders"]).split(",")))
    parser.add_argument("--skip-render", action="store_true")
    parser.add_argument("--sheet", action="store_true", help="only the picture of it all")
    options = parser.parse_args()
    wanted = {}
    for job in options.only.split(","):
        moon, part = job.split(":")
        wanted.setdefault(moon, []).append(part)
    for moon, parts in wanted.items():
        art.RAW = os.path.join(ROOT, "tools", "models", "build", "scenery-" + moon)
        if not options.sheet:
            if not options.skip_render:
                os.makedirs(art.RAW, exist_ok=True)
                groups = [",".join(p for p in group.split(",") if p in parts) for group in MOONS[moon]["renders"]]
                def blender(group):
                    run = subprocess.run([art.BLENDER, "--background", "--factory-startup", "--python-exit-code", "1", "--python",
                                          os.path.join(ROOT, "tools", "models", moon + ".py"), "--", art.RAW, group],
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                    for text in run.stdout.splitlines():
                        if text.startswith(("FIT", "SCENERY")) or "Error" in text or "line " in text:
                            print(text, flush=True)
                    return run.returncode != 0
                with ThreadPoolExecutor(4) as pool:  # they share the graphics card
                    failed = any(list(pool.map(blender, filter(None, groups))))
                if failed:
                    raise SystemExit("Blender stopped: see above")
            with ProcessPoolExecutor(6) as pool:
                for done in pool.map(make, [moon] * len(parts), parts):
                    print("made", moon, done)
        sheet(moon)


if __name__ == "__main__":
    main()
