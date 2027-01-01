"""The art of Cendre, Ion and Muta: their building, what their puzzles make, and
the research pictures that show it.

  python tools/moons-art.py                          everything (about a minute)
  python tools/moons-art.py --skip-render            the sprites again from the last renders
  python tools/moons-art.py --only ion:icon          one part: <moon>:icon or <moon>:building
  python tools/moons-art.py --sheet                  only the picture of it all: tmp/lunes-visuels.png

Models: tools/models/moons.py (raw pictures in tools/models/build/moons/).
Lua: prototypes/satellite-economy/moon-looks.lua, which knows the frame sizes
below: change both together. Same treatment of lights as Lumen (lumen-art.py).
"""

import argparse
import importlib.util
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("lumen_art", os.path.join(ROOT, "tools", "lumen-art.py"))
art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)
art.RAW = os.path.join(ROOT, "tools", "models", "build", "moons")

MOONS = {
    "cendre": dict(building="ash-crucible", dim=.80, gain=.55, core="ember-core", refining="gold-refining",
                   icons=["hot-gold", "raw-gold", "lava-flux", "gold-solution", "ember-core"]),
    "ion": dict(building="ion-coil", dim=.72, gain=.50, core="silver-core", refining="silver-refining",
                icons=["raw-silver", "ion-cell", "empty-ion-cell", "holmium-electrode", "silver-anode", "silver-core"]),
    "muta": dict(building="mutation-vat", dim=.74, gain=.42, core="mutant-cortex", refining="mutanium-refining",
                 icons=["living-mutanium", "mutant-enzyme", "mutanium-paste", "mutant-cortex"]),
}
JOBS = [f"{moon}:{part}" for moon in MOONS for part in ("icon", "building")]
FRAMES, COLUMNS = 16, 4


def technology(source, name):
    art.save(art.fitted(os.path.join(art.RAW, f"icon-{source}-SW.png"), 256, .98).convert("RGBA"), "technology", f"duo-stars-{name}.png")


def icon(moon):
    m = MOONS[moon]
    for name in m["icons"]:
        art.save_icon(f"icon-{name}-SW", name)
    technology(m["refining"], m["refining"])
    technology(m["core"], moon + "-rocket")


def building(moon):
    m = MOONS[moon]
    name = m["building"]
    art.save(art.body(name + "-S", 6, 6, m["dim"], 1.2).crop((64, 64, 320, 320)), "entity", name, name + ".png")  # 4x4 tiles
    art.save(art.shadow(name + "-shadow", 6, 6).crop((64, 64, 384, 320)), "entity", name, name + "-shadow.png")  # 5x4, to the right
    with ThreadPoolExecutor(6) as pool:
        frames = list(pool.map(lambda i: art.glow(f"{name}-{i:02d}-W", 6, 6, m["gain"], ((3, .5), (9, .4), (16, .3))).crop((32, 32, 352, 352)), range(FRAMES)))
    sheet = art.sheet_of(frames, COLUMNS)  # 5x5 tiles a frame
    art.save(sheet, "entity", name, name + "-glow.png")
    art.save_icon(f"icon-{name}-SW", name)
    technology(name, moon + "-refining")


def lit(under, light):
    """What the game shows: the light added to the picture under it."""
    a, b = np.asarray(under.convert("RGB")).astype(float), np.asarray(light).astype(float)
    return Image.fromarray(np.clip(a + b[..., :3] * b[..., 3:] / 255, 0, 255).astype("uint8"))


def sheet(path):
    """Every building at rest and at work, by day and by night; every icon, big and in an inventory slot; the research pictures."""
    gfx = os.path.join(ROOT, "graphics")
    o = Image.new("RGB", (1500, 1560), (49, 48, 49))
    for row, (moon, m) in enumerate(MOONS.items()):
        y, name = row * 520, m["building"]
        parts = [Image.open(os.path.join(gfx, "entity", name, name + s + ".png")).convert("RGBA") for s in ("", "-shadow", "-glow")]
        x = 10
        for step, dark in ((None, 1), (0, 1), (8, 1), (4, .25)):
            tile = Image.new("RGBA", (320, 320), (104, 92, 80, 255))
            tile.alpha_composite(parts[1].crop((0, 0, 288, 256)), (32, 32))
            tile.alpha_composite(parts[0], (32, 32))
            tile = Image.fromarray((np.asarray(tile.convert("RGB")) * dark).astype("uint8"))
            if step is not None:
                tile = lit(tile, parts[2].crop((step % COLUMNS * 320, step // COLUMNS * 320, step % COLUMNS * 320 + 320, step // COLUMNS * 320 + 320)))
            o.paste(tile, (x, y + 10))
            x += 330
        x = 10
        for key in m["icons"] + [name]:
            image = Image.open(os.path.join(gfx, "icons", f"duo-stars-{key}.png")).convert("RGBA").crop((0, 0, 64, 64))
            big = image.resize((128, 128), Image.LANCZOS)
            o.paste(big, (x, y + 340), big)
            o.paste((141, 141, 141), (x + 44, y + 474, x + 84, y + 514))
            small = image.resize((32, 32), Image.LANCZOS)
            o.paste(small, (x + 48, y + 478), small)
            x += 136
        for key in (m["refining"], moon + "-refining", moon + "-rocket"):
            image = Image.open(os.path.join(gfx, "technology", f"duo-stars-{key}.png")).convert("RGBA").resize((168, 168), Image.LANCZOS)
            o.paste(image, (x, y + 340), image)
            x += 172
    o.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", default=",".join(JOBS))
    parser.add_argument("--skip-render", action="store_true")
    parser.add_argument("--sheet", action="store_true", help="only the picture of it all")
    options = parser.parse_args()
    jobs = options.only.split(",")
    if not options.sheet:
        if not options.skip_render:
            os.makedirs(art.RAW, exist_ok=True)
            runs = []
            for moon in MOONS:  # one Blender a moon; they share the graphics card
                mine = ",".join(j for j in jobs if j.startswith(moon + ":"))
                if mine:
                    runs.append(subprocess.Popen([art.BLENDER, "--background", "--factory-startup", "--python-exit-code", "1", "--python",
                                                  os.path.join(ROOT, "tools", "models", "moons.py"), "--", art.RAW, mine],
                                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
            failed = False
            for run in runs:
                for text in run.communicate()[0].splitlines():
                    if text.startswith(("FIT", "MOONS")) or "Error" in text or "line " in text:
                        print(text)
                failed = failed or run.returncode != 0
            if failed:
                raise SystemExit("Blender stopped: see above")
        for job in jobs:
            moon, part = job.split(":")
            {"icon": icon, "building": building}[part](moon)
            print("made", job)
    sheet(os.path.join(ROOT, "tmp", "lunes-visuels.png"))


if __name__ == "__main__":
    main()
