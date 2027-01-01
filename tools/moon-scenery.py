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

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("lumen_art", os.path.join(ROOT, "tools", "lumen-art.py"))
art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)

# things: {model: (how many looks, tiles wide, tiles high, darkened by, light held back to)}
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
}


def composed(name, target):
    """The daylight picture and the light of the thing itself, added: an icon."""
    a, b = (Image.open(os.path.join(art.RAW, f"{name}-{g}.png")).convert("RGBA") for g in "SE")
    a, b = np.asarray(a).astype(float), np.asarray(b).astype(float)
    a[..., :3] = np.clip(a[..., :3] + .8 * b[..., :3] * b[..., 3:] / 255, 0, 255)
    Image.fromarray(a.astype("uint8"), "RGBA").save(os.path.join(art.RAW, target + ".png"))


def make(moon, part):
    m = MOONS[moon]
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
    else:
        for thing in ("rock", "pebble") if part == "rock" else (part,):
            count, w, h, dim, gain = m["things"][thing]
            names = [f"{thing}-{v + 1}" for v in range(count)]
            art.save(art.sheet_of([art.body(n + "-S", w, h, dim, 1.15) for n in names], count), "entity", moon, thing + ".png")
            art.save(art.sheet_of([art.shadow(n + "-shadow", w, h) for n in names], count), "entity", moon, thing + "-shadow.png")
            art.save(art.sheet_of([art.glow(n + "-E", w, h, gain, ((3, .5), (9, .4), (20, .3))) for n in names], count), "entity", moon, thing + "-glow.png")
        for source, name in m["icons"].items():
            if source.split("-")[0] == part:
                composed(source[:-3], "icon-" + name)
                art.save_icon("icon-" + name, name)


def sheet(moon):
    """Everything on the moon's ground, by day and by night, then the icons."""
    m = MOONS[moon]
    load = lambda *p: np.asarray(Image.open(os.path.join(ROOT, "graphics", *p)).convert("RGBA")).astype(float) / 255
    W, H = 1920, 1160
    ground = load("terrain", moon, "ground-crust.png")[..., :3]
    base, lights = np.tile(ground, (2, 2, 1))[:H, :W].copy(), np.zeros((H, W, 3))

    def put(picture, x, y, light=False):
        h, w = min(picture.shape[0], H - y), min(picture.shape[1], W - x)
        part, area = picture[:h, :w], (slice(y, y + h), slice(x, x + w))
        if light:
            lights[area] += part[..., :3] * part[..., 3:]
        else:
            base[area] = base[area] * (1 - part[..., 3:]) + part[..., :3] * part[..., 3:]
    x = y = tall = 0
    for thing, (count, w, h, *_) in m["things"].items():
        if x + count * w * 64 > W:
            x, y, tall = 0, y + tall, 0
        for suffix in ("-shadow", "", "-glow"):
            put(load("entity", moon, thing + suffix + ".png"), x, y, suffix == "-glow")
        x, tall = x + count * w * 64, max(tall, h * 64)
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
                runs = [subprocess.Popen([art.BLENDER, "--background", "--factory-startup", "--python-exit-code", "1", "--python",
                                          os.path.join(ROOT, "tools", "models", moon + ".py"), "--", art.RAW, group],
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for group in groups if group]
                failed = False
                for run in runs:
                    for text in run.communicate()[0].splitlines():
                        if text.startswith(("FIT", "SCENERY")) or "Error" in text or "line " in text:
                            print(text)
                    failed = failed or run.returncode != 0
                if failed:
                    raise SystemExit("Blender stopped: see above")
            for part in parts:
                make(moon, part)
                print("made", moon, part)
        sheet(moon)


if __name__ == "__main__":
    main()
