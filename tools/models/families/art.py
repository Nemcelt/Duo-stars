"""Sheets of the remodelled vanilla families, from the renders of
tools/models/families/kit.py (called by make.py; also a command line):

  python tools/models/families/art.py --preview <key> [out.png]   tiers 1 to 6 drawn like the game
  python tools/models/families/art.py --check                       sheets match the Lua tables

Writes, for each family <key> and tier <t>:
  graphics/entity/families/<key>/<key>-<t>.png, -shadow.png, -glow.png
      one frame per rendered direction, side by side
  graphics/entity/families/<key>/<key>-<t>-<anim>-<dir>.png
      frames of an animated part, LINE frames per row
  graphics/icons/families/<key>-<t>.png              64 px icon with mipmaps
  graphics/technology/families/<key>-<t>.png         256 px research picture
  prototypes/looks/sheets/<key>.lua                  frames of every sheet, per tier

Families with their own render (FAMILY["render"]) write their own frames.json
"parts" (see below); their sheets are made the same way, one sheet per part.
"""

import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(MODELS_DIR))
BUILD = os.path.join(MODELS_DIR, "build", "families")
GRAPHICS = os.path.join(REPO, "graphics")
SHEETS_LUA = os.path.join(REPO, "prototypes", "looks", "sheets")
LINE = 8  # frames per row of an animation sheet


def shadow_frame(img):
    a = np.asarray(img.convert("RGBA"))
    only_alpha = np.zeros_like(a)
    only_alpha[..., 3] = np.where(a[..., 3] < 12, 0, a[..., 3])
    return Image.fromarray(only_alpha, "RGBA")


def glow_frame(img, halo=0.6):
    rgb = np.asarray(img.convert("RGB")).astype(np.float32)
    blurred = np.asarray(img.convert("RGB").filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    rgb = np.clip(rgb + halo * blurred, 0, 255).astype(np.uint8)
    rgb[rgb.max(axis=2) < 3] = 0
    return Image.fromarray(np.dstack([rgb, rgb.max(axis=2)]), "RGBA")


def pad(img, size):
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(img, ((size[0] - img.size[0]) // 2, (size[1] - img.size[1]) // 2))
    return out


def meta_of(key, tier):
    with open(os.path.join(BUILD, key, str(tier), "frames.json"), encoding="utf-8") as f:
        return json.load(f)


def common(meta, part):
    dirs = meta["directions"]
    return (max(meta["frames"][d][part]["frame"][0] for d in dirs),
            max(meta["frames"][d][part]["frame"][1] for d in dirs))


def sheet_info(meta):
    dirs = meta["directions"]
    info = {"directions": dirs, "points": meta.get("points", {}), "anims": {}}
    for part in ("body", "shadow"):
        w, h = common(meta, part)
        info[part] = {"width": w, "height": h, "shift": {d: meta["frames"][d][part]["shift"] for d in dirs}}
    for name, anim in meta["anims"].items():
        w, h = common(meta, name)
        info["anims"][name] = {"kind": anim["kind"], "frames": anim["frames"],
                               "line_length": min(LINE, anim["frames"]), "width": w, "height": h,
                               "shift": {d: meta["frames"][d][name]["shift"] for d in dirs}}
    return info


def rel(key, tier, suffix=""):
    return f"entity/families/{key}/{key}-{tier}{suffix}.png"


def files(key, tier, save):
    """Writes the sheets of one tier with make.py's `save`; returns its sheet info."""
    folder = os.path.join(BUILD, key, str(tier))
    meta = meta_of(key, tier)
    if "parts" in meta:  # a family with its own render: every part is a sheet of frames
        return part_files(key, tier, meta, save)
    info = sheet_info(meta)
    dirs = info["directions"]

    def row(pass_name, part, convert):
        w, h = info[part]["width"], info[part]["height"]
        out = Image.new("RGBA", (w * len(dirs), h), (0, 0, 0, 0))
        for i, d in enumerate(dirs):
            img = convert(Image.open(os.path.join(folder, f"body-{d}-{pass_name}.png")))
            out.paste(pad(img, (w, h)), (i * w, 0))
        return out

    save(row("color", "body", lambda i: i.convert("RGBA")), rel(key, tier), colors=256, dithering=0.5)
    save(row("shadow", "shadow", shadow_frame), rel(key, tier, "-shadow"), colors=32)
    save(row("glow", "body", glow_frame), rel(key, tier, "-glow"), colors=128, dithering=0.5)
    for name, anim in info["anims"].items():
        w, h, n, line = anim["width"], anim["height"], anim["frames"], anim["line_length"]
        for d in dirs:
            out = Image.new("RGBA", (w * line, h * ((n + line - 1) // line)), (0, 0, 0, 0))
            for f in range(n):
                img = Image.open(os.path.join(folder, f"anim-{name}-{d}-{f}.png"))
                img = glow_frame(img) if anim["kind"] == "glow" else img.convert("RGBA")
                out.paste(pad(img, (w, h)), ((f % line) * w, (f // line) * h))
            save(out, rel(key, tier, f"-{name}-{d}"), colors=128 if anim["kind"] == "glow" else 256, dithering=0.5)
    return info


def part_files(key, tier, meta, save):
    """Families with their own render list `parts` in frames.json:
    {name: {"files": [file prefixes in sheet order], "frame": [w, h], "shift": [x, y],
            "line_length": n, "passes": ["color", "shadow", "glow"], ...}}.
    Each part and pass becomes <key>-<tier>-<part>[-shadow|-glow].png; the
    entry is copied to the Lua table as is (with its frame size)."""
    folder = os.path.join(BUILD, key, str(tier))
    info = {"parts": {}}
    for name, part in meta["parts"].items():
        w, h = part["frame"]
        line = part.get("line_length", len(part["files"]))
        n = len(part["files"])
        for render_pass in part.get("passes", ["color", "shadow", "glow"]):
            convert = {"color": lambda i: i.convert("RGBA"), "shadow": shadow_frame, "glow": glow_frame}[render_pass]
            out = Image.new("RGBA", (w * line, h * ((n + line - 1) // line)), (0, 0, 0, 0))
            for k, prefix in enumerate(part["files"]):
                img = convert(Image.open(os.path.join(folder, f"{prefix}-{render_pass}.png")))
                out.paste(pad(img, (w, h)), ((k % line) * w, (k // line) * h))
            suffix = "" if render_pass == "color" else "-" + render_pass
            colors = {"color": 256, "shadow": 32, "glow": 128}[render_pass]
            save(out, rel(key, tier, f"-{name}{suffix}"), colors=colors, dithering=0.5)
        entry = {k: v for k, v in part.items() if k != "files"}
        entry.update({"width": w, "height": h, "frame_count": n, "line_length": line})
        info["parts"][name] = entry
    for k, v in meta.items():
        if k not in ("parts",):
            info[k] = v
    return info


# ---------------------------------------------------------------- Lua table

def lua_value(v, indent=""):
    if isinstance(v, dict):
        if not v:
            return "{}"
        inner = indent + "  "
        items = []
        for k in sorted(v, key=lambda k: (str(type(k)), k)):
            key = ("[%d]" % k) if isinstance(k, int) else (k if str(k).isidentifier() else '["%s"]' % k)
            items.append("%s%s = %s," % (inner, key, lua_value(v[k], inner)))
        return "{\n" + "\n".join(items) + "\n" + indent + "}"
    if isinstance(v, (list, tuple)):
        return "{" + ", ".join(lua_value(x, indent) for x in v) + "}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        s = ("%.6f" % v).rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return '"%s"' % v


def write_lua(key, infos):
    """prototypes/looks/sheets/<key>.lua: {[tier] = sheet info} (merged with what is there)."""
    os.makedirs(SHEETS_LUA, exist_ok=True)
    path = os.path.join(SHEETS_LUA, key.replace("-", "_") + ".lua")
    store = os.path.join(BUILD, key, "sheets.json")
    old = {}
    if os.path.exists(store):
        with open(store, encoding="utf-8") as f:
            old = {int(k): v for k, v in json.load(f).items()}
    old.update(infos)
    with open(store, "w", encoding="utf-8") as f:
        json.dump(old, f, indent=1, sort_keys=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("-- Generated by tools/models/families/art.py from the renders of the\n")
        f.write("-- family '%s' (tools/models/families). Do not edit.\n" % key)
        f.write("return " + lua_value(old) + "\n")
    return path


# ---------------------------------------------------------------- preview

def draw(key, tier, info, direction, working=True, frame=3, ground=(72, 64, 52)):
    """One direction of a standard family tier drawn like the game at 64 px per tile."""
    folder = os.path.join(GRAPHICS, "entity", "families", key)
    index = info["directions"].index(direction)
    layers = [(info["shadow"], f"{key}-{tier}-shadow.png", index, "shadow"),
              (info["body"], f"{key}-{tier}.png", index, "normal")]
    for name, a in sorted(info["anims"].items()):
        if a["kind"] == "color":
            layers.append((a, f"{key}-{tier}-{name}-{direction}.png", None, "normal"))
    if working:
        layers.append((info["body"], f"{key}-{tier}-glow.png", index, "add"))
        for name, a in sorted(info["anims"].items()):
            if a["kind"] == "glow":
                layers.append((a, f"{key}-{tier}-{name}-{direction}.png", None, "add"))
    boxes = []
    for spec, _, _, _ in layers:
        sx, sy = spec["shift"][direction]
        boxes.append((sx * 64 - spec["width"] / 2, sy * 64 - spec["height"] / 2,
                      sx * 64 + spec["width"] / 2, sy * 64 + spec["height"] / 2))
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    canvas = np.zeros((int(y1 - y0), int(x1 - x0), 4), np.float32)
    canvas[...] = (*(c / 255 for c in ground), 1)
    for (spec, file, column, mode), b in zip(layers, boxes):
        img = Image.open(os.path.join(folder, file)).convert("RGBA")
        w, h = spec["width"], spec["height"]
        if column is None:
            f = frame % spec["frames"]
            line = spec["line_length"]
            cell = img.crop(((f % line) * w, (f // line) * h, (f % line + 1) * w, (f // line + 1) * h))
        else:
            cell = img.crop((column * w, 0, (column + 1) * w, h))
        a = np.asarray(cell).astype(np.float32) / 255
        px, py = int(round(b[0] - x0)), int(round(b[1] - y0))
        region = canvas[py:py + h, px:px + w]
        a = a[:region.shape[0], :region.shape[1]]
        if mode == "shadow":
            region[..., :3] *= 1 - 0.55 * a[..., 3:4]
        elif mode == "add":
            region[..., :3] = np.clip(region[..., :3] + a[..., :3] * a[..., 3:4], 0, 1)
        else:
            region[..., :3] = region[..., :3] * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    return Image.fromarray((canvas * 255).astype(np.uint8), "RGBA")


def preview(key, path=None):
    """Every rendered tier of a standard family, working, north, with its icon."""
    store = os.path.join(BUILD, key, "sheets.json")
    with open(store, encoding="utf-8") as f:
        sheets = {int(k): v for k, v in json.load(f).items()}
    tiles = []
    for tier in sorted(sheets):
        info = sheets[tier]
        if "parts" in info:
            continue
        img = draw(key, tier, info, info["directions"][0])
        icon_path = os.path.join(GRAPHICS, "icons", "families", f"{key}-{tier}.png")
        icon = Image.open(icon_path).convert("RGBA").crop((0, 0, 64, 64)) if os.path.exists(icon_path) else None
        tiles.append((tier, img, icon))
    if not tiles:
        return None
    width = sum(t[1].size[0] + 24 for t in tiles) + 24
    height = max(t[1].size[1] for t in tiles) + 110
    out = Image.new("RGBA", (width, height), (72, 64, 52, 255))
    d = ImageDraw.Draw(out)
    x = 24
    for tier, img, icon in tiles:
        d.text((x, 6), f"tier {tier}", fill=(235, 230, 220, 255))
        out.alpha_composite(img, (x, 24))
        if icon:
            out.alpha_composite(icon, (x, height - 72))
        x += img.size[0] + 24
    path = path or os.path.join(BUILD, key, "preview.png")
    out.save(path)
    return path


def main():
    if "--preview" in sys.argv:
        i = sys.argv.index("--preview")
        key = sys.argv[i + 1]
        out = sys.argv[i + 2] if len(sys.argv) > i + 2 else None
        print("preview:", preview(key, out))


if __name__ == "__main__":
    main()
