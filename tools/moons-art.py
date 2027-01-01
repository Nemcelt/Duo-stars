"""The art of Cendre, Ion, Muta and Givre: their building (and the braziers of Givre), what their puzzles make, and
the research pictures that show it.

  python tools/moons-art.py                          everything (about a minute)
  python tools/moons-art.py --skip-render            the sprites again from the last renders
  python tools/moons-art.py --only ion:icon          one part: <moon>:icon or <moon>:building, cendre:hearth,
                                                     givre:solid and givre:gas for the braziers
  python tools/moons-art.py --drafts                 only the icons of DRAFTS, from the finished ones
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
                   icons=["white-gold", "red-gold", "hot-gold", "raw-gold", "magma", "molten-slag", "lava-flux", "gold-solution", "ember-core"]),
    "ion": dict(building="ion-coil", dim=.72, gain=.50, core="silver-core", refining="silver-refining",
                icons=["raw-silver", "ion-cell", "empty-ion-cell", "holmium-electrode", "silver-anode", "silver-core"]),
    "muta": dict(building="mutation-vat", dim=.74, gain=.42, core="mutant-cortex", refining="mutanium-refining",
                 icons=["living-mutanium", "wild-mutanium", "necrosis", "bile", "mutant-enzyme", "mutanium-paste", "mutant-cortex"]),
    "givre": dict(building="cryo-forge", dim=.74, gain=.50, core="frost-core", refining="cryonite-refining",
                  icons=["raw-cryonite", "lithium-seed", "cryonite-liquor", "cold-methane", "methane-vapour", "frost-core"]),
}
# Icons still without a model of their own: a finished one in another colour (hue 0-1, saturation, brightness).
DRAFTS = {
    "negative-ion-cell": ("ion-cell", .86, 1.1, 1.0), "storm-plasma": ("gold-solution", .56, .9, 1.3),
}
BRAZIERS = {"solid": "methane-brazier", "gas": "gas-brazier"}
HEARTHS = {"cendre:hearth": "ember-hearth", "muta:hearth": "spore-burner"}  # the generator of a moon, 2x2
JOBS = [f"{moon}:{part}" for moon in MOONS for part in ("icon", "building")] + [*HEARTHS] + ["givre:" + part for part in BRAZIERS]
FRAMES, COLUMNS = 16, 4
ALIVE = ("mutation-vat",)  # the body moves too: 16 pictures of it, as in moons.py and moon-looks.lua


def technology(source, name):
    art.save(art.fitted(os.path.join(art.RAW, f"icon-{source}-SW.png"), 256, .98).convert("RGBA"), "technology", f"duo-stars-{name}.png")


def icon(moon):
    m = MOONS[moon]
    for name in m["icons"]:
        art.save_icon(f"icon-{name}-SW", name)
    technology(m["refining"], m["refining"])
    technology(m["core"], moon + "-rocket")


def drafts():
    for name, (source, hue, saturation, brightness) in DRAFTS.items():
        q = np.asarray(Image.open(os.path.join(ROOT, "graphics", "icons", f"duo-stars-{source}.png")).convert("RGBA"))
        hsv = np.asarray(Image.fromarray(q[..., :3]).convert("HSV")).astype(float)
        hsv[..., 0] = hue * 255
        hsv[..., 1:] = np.clip(hsv[..., 1:] * (saturation, brightness), 0, 255)
        rgb = np.asarray(Image.fromarray(hsv.astype("uint8"), "HSV").convert("RGB"))
        art.save(Image.fromarray(np.dstack([rgb, q[..., 3]]), "RGBA"), "icons", f"duo-stars-{name}.png")


def building(moon):
    m = MOONS[moon]
    pictures(m["building"], m["dim"], m["gain"])
    technology(m["building"], moon + "-refining")


def hearth(job):
    pictures(HEARTHS[job], .86, .50)
    technology(HEARTHS[job], job.split(":")[0] + "-power")


def brazier(part):
    """Its pictures, what glows with the heat, and the four heat connections: N, E, S, W, a tile each."""
    name = BRAZIERS[part]
    pictures(name, .74, .48)

    def four(source):
        whole = art.body(source, 6, 6, .74, 1.2)
        tiles = [whole.crop((160 + 64 * x, 132 + 64 * y, 224 + 64 * x, 228 + 64 * y)) for x, y in ((0, -1), (1, 0), (0, 1), (-1, 0))]
        return art.sheet_of(tiles, 4)
    art.save(art.raw(name + "-heat-SH", 6, 6).crop((64, 64, 320, 320)), "entity", name, name + "-heat.png")
    art.save(four(name + "-on-S"), "entity", name, name + "-on.png")
    art.save(four(name + "-on-SH"), "entity", name, name + "-on-heat.png")


def pictures(name, dim, gain):
    cut = lambda source: art.body(source, 6, 6, dim, 1.2).crop((64, 64, 320, 320))  # 4x4 tiles
    art.save(art.sheet_of([cut(f"{name}-{i:02d}-S") for i in range(FRAMES)], COLUMNS) if name in ALIVE else cut(name + "-S"), "entity", name, name + ".png")
    art.save(art.shadow(name + "-shadow", 6, 6).crop((64, 64, 384, 320)), "entity", name, name + "-shadow.png")  # 5x4, to the right
    with ThreadPoolExecutor(6) as pool:
        frames = list(pool.map(lambda i: art.glow(f"{name}-{i:02d}-W", 6, 6, gain, ((3, .5), (9, .4), (16, .3))).crop((32, 32, 352, 352)), range(FRAMES)))
    sheet = art.sheet_of(frames, COLUMNS)  # 5x5 tiles a frame
    art.save(sheet, "entity", name, name + "-glow.png")
    art.save_icon(f"icon-{name}-SW", name)


def lit(under, light):
    """What the game shows: the light added to the picture under it."""
    a, b = np.asarray(under.convert("RGB")).astype(float), np.asarray(light).astype(float)
    return Image.fromarray(np.clip(a + b[..., :3] * b[..., 3:] / 255, 0, 255).astype("uint8"))


def sheet(path):
    """Every building at rest and at work, by day and by night; every icon, big and in an inventory slot; the research pictures."""
    gfx = os.path.join(ROOT, "graphics")
    rows = [(moon, m, m["building"]) for moon, m in MOONS.items()] + [(None, None, name) for name in (*BRAZIERS.values(), *HEARTHS.values())]
    o = Image.new("RGB", (1500, 520 * len(MOONS) + 340 * (len(BRAZIERS) + len(HEARTHS))), (49, 48, 49))
    y = -520
    for moon, m, name in rows:
        y += 520 if m or y == 520 * (len(MOONS) - 1) else 340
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
        if not m:
            continue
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
    parser.add_argument("--drafts", action="store_true", help="only the icons of DRAFTS")
    options = parser.parse_args()
    if options.drafts:
        drafts()
        return
    jobs = options.only.split(",")
    if not options.sheet:
        if not options.skip_render:
            os.makedirs(art.RAW, exist_ok=True)
            runs = []
            braziers = ["givre:" + part for part in BRAZIERS]
            for group in [[f"{moon}:icon", f"{moon}:building"] for moon in MOONS] + [braziers] + [[job] for job in HEARTHS]:  # one Blender each; they share the graphics card
                mine = ",".join(j for j in jobs if j in group)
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
            hearth(job) if job in HEARTHS else brazier(part) if part in BRAZIERS else {"icon": icon, "building": building}[part](moon)
            print("made", job)
        drafts()
    sheet(os.path.join(ROOT, "tmp", "lunes-visuels.png"))


if __name__ == "__main__":
    main()
