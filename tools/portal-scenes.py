"""Composes the building scenes of the mod portal page without the game.

Same scenes, places and zooms as tools/showcase/control.lua, drawn from the
mod's own sprites and the prototype dump of tools/test-load.ps1, for when
Factorio cannot be closed. Writes tiers, reactors, defense, petrochemistry and
duo.png to tools/build/showcase/ (duo.png keeps the characters of the in-game
picture and only redraws the buildings behind them). Then run
tools/portal-images.py.

Usage: python tools/portal-scenes.py
"""
import json
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Factorio\data")
SHOTS = ROOT / "tools" / "build" / "showcase"
W, H = 1920, 1080
RAW = json.loads((ROOT / ".test" / "data-raw-dump-normal.json").read_text(encoding="utf-8"))
SOUTH_EAST = 0.375


def path_of(filename):
    mod, rest = filename[2:].split("__/", 1)
    return ROOT / rest if mod.startswith("duo-stars") else DATA / mod / rest


def entity(name):
    for group, items in RAW.items():
        if group not in ("item", "recipe", "technology") and "selection_box" in items.get(name, {}):
            return items[name]
    raise KeyError(name)


def leaves(node):
    """The sprite layers under a picture or animation."""
    if isinstance(node, list):
        for value in node:
            yield from leaves(value)
    elif isinstance(node, dict):
        if "layers" in node:
            yield from leaves(node["layers"])
        elif "filename" in node or "filenames" in node:
            yield node
        elif "north" in node:
            yield from leaves(node["north"])


def frame(layer, turn):
    """The layer's first frame, for a turret aiming at `turn` (0 north, 0.25 east)."""
    index = round(turn * layer.get("direction_count", 1)) * layer.get("frame_count", 1)
    line = layer.get("line_length") or layer.get("frame_count", 1) * layer.get("direction_count", 1)
    filename = layer.get("filename")
    if not filename:
        per_file = line * layer["lines_per_file"]
        filename = layer["filenames"][index // per_file]
        index %= per_file
    w, h = layer["width"], layer["height"]
    x, y = layer.get("x", 0) + index % line * w, layer.get("y", 0) + index // line * h
    img = Image.open(path_of(filename)).convert("RGBA").crop((x, y, x + w, y + h))
    tint = layer.get("tint")
    if tint:
        rgb = [tint.get(k, 1) for k in "rgb"] if isinstance(tint, dict) else tint[:3]
        top = 255 if max(rgb) > 1 else 1
        img = Image.merge("RGBA", [c.point(lambda v, t=t: int(v * t / top)) for c, t in zip(img.split(), [*rgb, top])])
    return img


def floor(centre, zoom):
    """Refined concrete, aligned on the world's tiles."""
    background = RAW["tile"]["refined-concrete"]["variants"]["material_background"]
    texture = Image.open(path_of(background["picture"])).convert("RGB")
    k = 32 * zoom * background.get("scale", 1) / 32
    texture = texture.resize((round(texture.width * k), round(texture.height * k)), Image.LANCZOS)
    out = Image.new("RGB", (W, H))
    x0 = round(W / 2 - centre[0] * 32 * zoom) % texture.width - texture.width
    y0 = round(H / 2 - centre[1] * 32 * zoom) % texture.height - texture.height
    for x in range(x0, W, texture.width):
        for y in range(y0, H, texture.height):
            out.paste(texture, (x, y))
    return out


def draw(img, items, centre, zoom):
    """items: [(name, x, y)]; shadows under everything, then bodies, then glows."""
    shadows, bodies, glows = Image.new("L", img.size, 0), [], []
    for name, x, y in items:
        e = entity(name)
        graphics = e.get("graphics_set", {})
        nodes = [e.get("lower_layer_picture"), graphics.get("base_visualisation", {}), graphics.get("animation"),
                 e.get("on_animation"), e.get("picture"), e.get("prepared_animation")]
        if isinstance(nodes[1], dict):
            nodes[1] = nodes[1].get("animation")
        for v in graphics.get("working_visualisations") or []:
            nodes.append(v.get("north_animation"))  # not the smoke
        nodes.append(e.get("working_light_picture"))
        for layer in (l for n in nodes if n for l in leaves(n)):
            pic = frame(layer, SOUTH_EAST)
            k = layer.get("scale", 1) * zoom
            pic = pic.resize((max(1, round(pic.width * k)), max(1, round(pic.height * k))), Image.LANCZOS)
            sx, sy = layer.get("shift", (0, 0))
            at = (round(W / 2 + (x + sx - centre[0]) * 32 * zoom - pic.width / 2),
                  round(H / 2 + (y + sy - centre[1]) * 32 * zoom - pic.height / 2))
            if layer.get("draw_as_shadow"):
                full = Image.new("L", img.size, 0)
                full.paste(pic.getchannel("A"), at)
                shadows = ImageChops.lighter(shadows, full)
            elif layer.get("draw_as_glow") or layer.get("draw_as_light") or layer.get("blend_mode"):
                glows.append((pic, at))
            else:
                bodies.append((pic, at))
    img.paste((0, 0, 0), (0, 0), shadows.point(lambda v: v // 2))
    for pic, at in bodies:
        img.paste(pic, at, pic)
    for pic, at in glows:
        light = Image.new("RGB", img.size)
        light.paste(pic, at, pic)
        img.paste(ImageChops.add(img, light))
    return img


def tiers(first, key):
    return [first[i] if i < len(first) else f"duo-stars-{key}-{i + 1}" for i in range(6)]


def rows(families, dx, dy):
    return [(name, (i - 2.5) * dx, (r - (len(families) - 1) / 2) * dy)
            for r, names in enumerate(families) for i, name in enumerate(names)]


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    chem = ["gas-plant", "steam-cracker", "chlor-alkali-cell", "air-separator",
            "arc-furnace", "oxygen-converter", "cooling-tower", "alloy-furnace"]
    scenes = {
        "tiers": (1.9, rows([tiers([f"assembling-machine-{i}" for i in (1, 2, 3)], "assembling-machine"),
                             tiers(["lab"], "lab")], 5, 6)),
        "reactors": (1.35, rows([tiers(["nuclear-reactor"], "nuclear-reactor")], 7, 0)),
        "defense": (2.4, rows([tiers(["gun-turret"], "gun-turret"), tiers(["laser-turret"], "laser-turret")], 4, 4.5)),
        "petrochemistry": (1.85, [(f"duo-stars-{n}", (i % 4 - 1.5) * 8, (i // 4 - 0.5) * 8) for i, n in enumerate(chem)]),
    }
    for name, (zoom, items) in scenes.items():
        draw(floor((0, 0), zoom), items, (0, 0), zoom).save(SHOTS / f"{name}.png")
        print(name)
    shot = SHOTS / "duo.png"
    if shot.exists():
        back = draw(floor((0, -1), 3.2), [("duo-stars-assembling-machine-5", -5, -4), ("duo-stars-lab-5", 0, -4),
                                          ("duo-stars-assembling-machine-5", 5, -4)], (0, -1), 3.2)
        img = Image.open(shot).convert("RGB")
        edge = 500  # between the buildings and the characters
        fade = Image.new("L", img.size, 0)
        fade.paste(255, (0, 0, W, edge))
        for i in range(40):
            fade.paste(255 - i * 255 // 40, (0, edge + i, W, edge + i + 1))
        img.paste(back, (0, 0), fade)
        img.save(shot)
        print("duo")


if __name__ == "__main__":
    main()
