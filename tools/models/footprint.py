"""Fast footprint check of the 3D families, no render (run by Blender):

  blender --background --factory-startup --python tools/models/footprint.py -- [key ...] [--tiers 1,6]

Builds each family model (tier 1 and 6 by default) and measures, in each
rendered direction, how far it sticks out of the entity's selection box
(read from the test-load dump): the game draws a point at screen y = -(y + z)
(y north), so it stays in the box while y + z <= H/2, -y <= H/2 and
|x| <= W/2. Prints one line per family and direction that sticks out, in tiles.
Project rule: CLAUDE.md; final check on the rendered sprites:
tools/check-footprint.py.
"""

import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
tiers = [1, 6]
if "--tiers" in argv:
    i = argv.index("--tiers")
    tiers = [int(t) for t in argv[i + 1].split(",")]
    del argv[i:i + 2]
wanted = argv

# render.py without its main(): the helpers, materials and families
source = open(os.path.join(HERE, "render.py"), encoding="utf-8").read()
source = source[:source.rstrip().rfind("main()")]
namespace = {"__file__": os.path.join(HERE, "render.py"), "__name__": "render_footprint"}
sys.argv = [sys.argv[0]]
exec(compile(source, os.path.join(HERE, "render.py"), "exec"), namespace)
kit = namespace["family_kit"]

dump = json.load(open(os.path.join(REPO, ".test", "data-raw-dump-normal.json"), encoding="utf-8"))
boxes = {}
for kind, entities in dump.items():
    if isinstance(entities, dict):
        for name, entity in entities.items():
            if isinstance(entity, dict) and "selection_box" in entity:
                box = entity["selection_box"]
                if isinstance(box, dict):
                    box = [box["left_top"], box["right_bottom"]]
                (x0, y0), (x1, y1) = [(p["x"], p["y"]) if isinstance(p, dict) else p[:2] for p in box[:2]]
                boxes.setdefault(name, (x1 - x0, y1 - y0))


def box_of(key, tier):
    names = [f"duo-stars-{key}-{tier}", key, f"{key}-1", f"duo-stars-{key}", f"duo-stars-{key}-1"]
    for name in names + [f"duo-stars-{key}-{t}" for t in range(2, 7)]:
        if name in boxes:
            return boxes[name]
    return None


def report():
    out = []
    for key, family in sorted(kit.FAMILIES.items()):
        if wanted and key not in wanted:
            continue
        if key.startswith("item-") or key.startswith("tech-"):
            continue
        for tier in family.get("tiers", range(1, 7)):
            if tier not in tiers and len(list(family.get("tiers", range(1, 7)))) > 1:
                continue
            size = box_of(key, tier)
            if not size:
                continue
            try:
                root, m = kit.build(key, tier)
            except Exception as error:  # a family that cannot build alone
                out.append(f"?    {key} {tier}: {error}")
                continue
            meshes = [o for o in kit.descendants(root) if not o.get("fit_free")]  # pipe ports: see kit.fit_meshes
            for index, direction in enumerate(kit.DIRECTIONS[:family.get("directions", 1)]):
                root.rotation_euler = (0, 0, -index * math.pi / 2)
                bpy.context.view_layer.update()
                w, h = size if index % 2 == 0 else (size[1], size[0])
                top = side = bottom = -9
                for v in kit.vertices(meshes):
                    top = max(top, v.y + v.z - h / 2)
                    bottom = max(bottom, -v.y - h / 2)
                    side = max(side, abs(v.x) - w / 2)
                if key in kit.FIT_TOP_FREE:
                    top = -9  # a machine that turns four ways may rise above the box top
                bad = {k: v for k, v in (("top", top), ("side", side), ("bottom", bottom)) if v > 0.03}
                if bad:
                    out.append(f"OUT  {key} {tier} {direction} ({w:g}x{h:g}): "
                               + ", ".join(f"{k} +{v:.2f}" for k, v in bad.items()))
    return out


lines = report()
text = "\n".join(lines) + f"\n{len(lines)} out\n"
print(text)
with open(os.path.join(HERE, "build", "footprint.txt"), "w", encoding="utf-8") as fh:
    fh.write(text)
