"""Merged chests (prototypes/merge-chests.lua): the pieces a merged chest is
laid from, one tile each, for one base chest (families merged_<chest>.py).

Shapes (lib/merge-chests.lua):
  long       1 x N: a long crate with a lid, posts at its two ends
  warehouse  up to 4 x 4: walls, a ribbed roof, doors on the front
  depot      larger: taller walls, a flat roof behind a parapet, loading bays

A piece is named after its place: long-h-w / -m / -e (1 x N across),
long-v-n / -m / -s (N x 1 down), and <shape>-<row><column> for the others,
row n / m / s (back, middle, front) and column w / m / e. Sides at the edge
of the chest are closed (inset like a chest), inner sides run to the tile
edge so the pieces join. Some pieces have variants (views), picked per tile
by the game. Each piece is rendered alone at the origin with its shadow
(part "<piece>-sh"); the icon shows a 3 x 2 warehouse made of the pieces.
"""

import math

from families import boiler as parts
from families import kit
from families.research import P, group, lit, mat, star

INSET = 0.08  # closed front and sides
HEIGHT = {"long": 0.62, "warehouse": 0.8, "depot": 1.0}  # modelled
# Everything must stay inside the chest's box: the game draws height above
# the tiles, so the top of the back wall shows at (back edge + height). Each
# shape is drawn at a fixed height (TOP, roof fittings included: the model is
# squashed to it) and its back wall stands that far in from the back edge.
TOP = {"long": 0.42, "warehouse": 0.45, "depot": 0.5}
MODEL_TOP = {"long": 0.7, "warehouse": 0.93, "depot": 1.15}  # highest point of each model
SQUASH = {k: TOP[k] / MODEL_TOP[k] for k in TOP}
BACK = {k: TOP[k] + 0.07 for k in TOP}  # + the roof overhang and parapet

LOGISTIC = {
    "active-provider-chest": (0.55, 0.2, 0.8),
    "passive-provider-chest": (0.8, 0.12, 0.1),
    "storage-chest": (0.9, 0.65, 0.1),
    "buffer-chest": (0.15, 0.65, 0.2),
    "requester-chest": (0.15, 0.35, 0.9),
}

# piece name: (outer sides, variants)
PIECES = {
    "long-h-w": ("nsw", 1), "long-h-m": ("ns", 3), "long-h-e": ("nse", 1),
    "long-v-n": ("nwe", 1), "long-v-m": ("we", 3), "long-v-s": ("swe", 1),
}
for _shape, _middle, _front in (("warehouse", 3, 3), ("depot", 3, 3)):
    for _row in "nms":
        for _col in "wme":
            sides = (_row if _row != "m" else "") + (_col if _col != "m" else "")
            count = 1
            if _row == "m" and _col == "m":
                count = _middle
            elif _row == "s" and _col == "m":
                count = _front
            PIECES[f"{_shape}-{_row}{_col}"] = (sides, count)


def shape_of(name):
    return "long" if name.startswith("long") else name.split("-")[0]


def materials(m, chest):
    p = P(m)
    if "merged" in p:
        return p["merged"]
    q = {"edge": p["dark_steel"], "steel": p["steel"], "dark": p["dark_steel"], "accent": None, "lamp": None,
         "glass": mat("merged_glass", (0.35, 0.55, 0.65), 0.2, 0.08), "hazard": p["hazard"] if "hazard" in p else
         mat("merged_hazard", (0.95, 0.75, 0.1), 0.2, 0.5), "black": p["plastic_black"]}
    if chest == "wooden-chest":
        q["body"] = mat("crate_wood", (0.48, 0.3, 0.15), 0.0, 0.75, noise=0.35)
        q["roof"] = mat("crate_wood_dark", (0.3, 0.18, 0.09), 0, 0.8)
        q["edge"] = p["iron"]
    elif chest == "iron-chest":
        q["body"] = p["iron"]
        q["roof"] = mat("merged_iron_roof", (0.46, 0.48, 0.52), 0.9, 0.45, noise=0.25)
    elif chest == "steel-chest":
        q["body"] = mat("blued_steel", (0.30, 0.33, 0.40), 0.95, 0.3, noise=0.15)
        q["roof"] = mat("steel_face", (0.42, 0.45, 0.52), 0.95, 0.22)
        q["accent"] = p["amber"]
    else:
        color = LOGISTIC[chest]
        # the robots' chests wear their colour all over: painted walls, a
        # darker tinted roof, the steel frame and trims for contrast
        q["body"] = mat("logi_" + chest, color, 0.35, 0.45, noise=0.12)
        q["roof"] = mat("logi_roof_" + chest, tuple(c * 0.55 for c in color), 0.45, 0.4, noise=0.15)
        q["accent"] = q["body"]
        q["trim"] = p["steel"]
        q["ribs"] = q["body"]
        q["lamp"] = lit("logi_lamp_" + chest, color, 3)
        q["star"] = p["duo_star"]
    p["merged"] = q
    return q


def frame(sides, shape):
    """Footprint x0, x1, y0, y1 of a piece (y0 is the front, south)."""
    x0 = -0.5 + INSET if "w" in sides else -0.5
    x1 = 0.5 - INSET if "e" in sides else 0.5
    y0 = -0.5 + INSET if "s" in sides else -0.5
    y1 = 0.5 - BACK[shape] if "n" in sides else 0.5
    return x0, x1, y0, y1


def corners(sides, x0, x1, y0, y1):
    out = []
    for a, b, x, y in (("n", "w", x0, y1), ("n", "e", x1, y1), ("s", "w", x0, y0), ("s", "e", x1, y0)):
        if a in sides and b in sides:
            out.append((x, y))
    return out


def outer_edges(sides, x0, x1, y0, y1):
    """(centre, length, axis) of each closed side."""
    out = []
    if "n" in sides:
        out.append(((x0 + x1) / 2, y1, x1 - x0, "x"))
    if "s" in sides:
        out.append(((x0 + x1) / 2, y0, x1 - x0, "x"))
    if "w" in sides:
        out.append((x0, (y0 + y1) / 2, y1 - y0, "y"))
    if "e" in sides:
        out.append((x1, (y0 + y1) / 2, y1 - y0, "y"))
    return out


def body(m, q, sides, h, shape):
    x0, x1, y0, y1 = frame(sides, shape)
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    m.box((w, d, h), (cx, cy, h / 2), q["body"], 0.008)
    # a dark plinth along the closed sides
    for ex, ey, length, axis in outer_edges(sides, x0, x1, y0, y1):
        size = (length + 0.01, 0.05, 0.06) if axis == "x" else (0.05, length + 0.01, 0.06)
        m.box(size, (ex, ey, 0.03), q["edge"], 0.01)
    return x0, x1, y0, y1, cx, cy, w, d


def long_piece(m, q, chest, sides, variant):
    h = HEIGHT["long"]
    x0, x1, y0, y1, cx, cy, w, d = body(m, q, sides, h, "long")
    grow = {s: 0.015 if s in sides else 0 for s in "nswe"}
    m.box((w + grow["w"] + grow["e"], d + grow["n"] + grow["s"], 0.06),
          (cx + (grow["e"] - grow["w"]) / 2, cy + (grow["n"] - grow["s"]) / 2, h - 0.03),
          q["roof"] if q["lamp"] else q["edge"], 0.012)
    for x, y in corners(sides, x0, x1, y0, y1):  # end posts
        m.box((0.075, 0.075, h + 0.01), (x - math.copysign(0.02, x), y - math.copysign(0.02, y), h / 2), q["edge"], 0.01)
    front = "s" in sides
    if front:
        fy = y0 - 0.006
        if chest == "wooden-chest":
            for z in (0.2, 0.4):
                m.box((w, 0.012, 0.012), (cx, fy, z), q["roof"], 0)
        elif chest == "iron-chest":
            for x in (cx - w / 3, cx, cx + w / 3):
                m.sphere(0.018, (x, fy, 0.55), q["dark"])
                m.sphere(0.018, (x, fy, 0.07), q["dark"])
        elif q["lamp"]:
            m.box((w - 0.02 if "w" not in sides and "e" not in sides else w - 0.1, 0.012, 0.26),
                  (cx, fy, 0.3), q["roof"], 0.004)
        elif chest == "steel-chest":
            m.box((w - (0.12 if ("w" in sides or "e" in sides) else 0.0), 0.012, 0.3), (cx, fy, 0.32), q["roof"], 0.004)
    # the lid
    top = h + 0.003
    if variant == 1:
        m.box((min(w, 0.6) * 0.7, min(d, 0.6) * 0.6, 0.025), (cx, cy, top), q["dark"], 0.008)
        m.box((0.12, 0.03, 0.03), (cx, cy - min(d, 0.6) * 0.3 + 0.03, top + 0.02), q["steel"], 0.006)
    elif variant == 2:
        m.box((0.16, 0.05, 0.035), (cx, cy, top + 0.01), q["steel"], 0.008)
    if front and variant == 0 and q.get("star") and "w" not in sides and "e" not in sides:
        star(0.06, 0.012, (cx, y0 - 0.014, 0.3), q["star"], (math.pi / 2, 0, 0))
    if q["lamp"]:  # logistic chests: their colour along the lid
        m.box((w - 0.04, 0.05, 0.01) if "n" in sides and "s" in sides else (0.05, d - 0.04, 0.01),
              (cx, cy, h + 0.004), q["trim"], 0.003)
    if q["lamp"] and ("e" in sides and "n" in sides or sides == "nse"):
        m.sphere(0.04, (x1 - 0.1, y1 - 0.1, h + 0.02), q["lamp"])
    if q["accent"] is not None and chest == "steel-chest" and front and "e" in sides:
        m.box((0.14, 0.04, 0.1), (x1 - 0.16, y0 - 0.01, 0.5), q["accent"], 0.012)


def ribs(m, q, x0, x1, y0, y1, z):
    y = y0 + 0.1
    while y < y1 - 0.05:
        m.box((x1 - x0, 0.035, 0.03), ((x0 + x1) / 2, y, z), q.get("ribs", q["roof"]), 0.004)
        y += 0.2


def building_piece(m, q, chest, shape, sides, variant, row, col):
    h = HEIGHT[shape]
    x0, x1, y0, y1, cx, cy, w, d = body(m, q, sides, h, shape)
    # roof slab, overhanging the closed sides a little
    grow = {s: 0.02 if s in sides else 0 for s in "nswe"}
    roof_z = h + 0.02
    slab = q["roof"] if chest == "wooden-chest" or q["lamp"] else q["edge"]
    m.box((w + grow["w"] + grow["e"], d + grow["n"] + grow["s"], 0.04),
          (cx + (grow["e"] - grow["w"]) / 2, cy + (grow["n"] - grow["s"]) / 2, roof_z), slab, 0.006)
    top = roof_z + 0.02
    if q["lamp"] and shape == "warehouse":  # logistic chests: their colour along the roof edge
        for ex, ey, length, axis in outer_edges(sides, x0, x1, y0, y1):
            inward = -0.04 if (ex if axis == "y" else ey) > 0 else 0.04
            size = (length, 0.05, 0.012) if axis == "x" else (0.05, length, 0.012)
            m.box(size, (ex + (inward if axis == "y" else 0), ey + (inward if axis == "x" else 0), top + 0.04),
                  q["trim"], 0.003)
    # pillars at the corners, a painted band under the roof on the closed sides
    pillar = 0.1 if shape == "warehouse" else 0.14
    for x, y in corners(sides, x0, x1, y0, y1):
        m.box((pillar, pillar, h + 0.04), (x - math.copysign(0.03, x), y - math.copysign(0.03, y), (h + 0.04) / 2),
              q["edge"], 0.01)
    band = q["edge"] if q["lamp"] else (q["accent"] or q["edge"])
    for ex, ey, length, axis in outer_edges(sides, x0, x1, y0, y1):
        out = 0.006
        if axis == "x":
            m.box((length, 0.012, 0.07), (ex, ey + (out if ey > 0 else -out), h - 0.06), band, 0.004)
        else:
            m.box((0.012, length, 0.07), (ex + (out if ex > 0 else -out), ey, h - 0.06), band, 0.004)
    if shape == "warehouse":
        ribs(m, q, x0, x1, y0, y1, top + 0.01)
        if row == "m" and col == "m":
            if variant == 1:  # skylight
                m.box((0.5, 0.42, 0.03), (cx, cy, top + 0.03), q["glass"], 0.006)
            elif variant == 2:  # roof vent
                m.cyl(0.12, 0.12, (cx, cy, top + 0.07), q["steel"], vertices=20)
                m.cyl(0.14, 0.02, (cx, cy, top + 0.14), q["dark"], vertices=20)
    else:  # depot: parapet on the closed sides, a flat roof
        for ex, ey, length, axis in outer_edges(sides, x0, x1, y0, y1):
            size = (length + 0.02, 0.07, 0.1) if axis == "x" else (0.07, length + 0.02, 0.1)
            m.box(size, (ex - (0.03 if ex > 0 and axis == "y" else -0.03 if axis == "y" else 0),
                         ey - (0.03 if ey > 0 and axis == "x" else -0.03 if axis == "x" else 0), top + 0.05),
                  q["trim"] if q["lamp"] else q["edge"], 0.008)
        m.box((w - 0.04, 0.01, 0.004), (cx, cy, top + 0.002), q["dark"], 0)
        if row == "m" and col == "m":
            if variant == 1:  # rooftop unit with a fan
                m.box((0.42, 0.34, 0.16), (cx, cy, top + 0.08), q["steel"], 0.02)
                m.cyl(0.11, 0.02, (cx, cy, top + 0.17), q["black"], vertices=24)
            elif variant == 2:  # skylight strip
                m.box((0.7 if "w" not in sides else 0.6, 0.22, 0.04), (cx, cy, top + 0.03), q["glass"], 0.006)
    # the front: doors and bays
    if "s" in sides:
        fy = y0 - 0.008
        if col == "m":
            if shape == "warehouse":
                if variant == 0:  # roll-up door
                    m.box((0.62, 0.012, 0.55), (cx, fy, 0.3), q["dark"], 0.004)
                    for k in range(6):
                        m.box((0.6, 0.016, 0.012), (cx, fy - 0.004, 0.1 + k * 0.08), q["steel"], 0)
                elif variant == 1:  # door and window
                    m.box((0.22, 0.012, 0.45), (cx - 0.18, fy, 0.25), q["dark"], 0.004)
                    m.box((0.3, 0.012, 0.18), (cx + 0.15, fy, 0.5), q["glass"], 0.004)
                else:  # louvres
                    for k in range(5):
                        m.box((0.5, 0.03, 0.03), (cx, fy - 0.01, 0.25 + k * 0.08), q["edge"], 0.004,
                              rotation=(0.5, 0, 0))
            else:
                if variant == 0:  # large door
                    m.box((0.8, 0.012, 0.75), (cx, fy, 0.4), q["dark"], 0.004)
                    for k in range(8):
                        m.box((0.78, 0.016, 0.012), (cx, fy - 0.004, 0.1 + k * 0.085), q["steel"], 0)
                elif variant == 1:  # loading bay, hazard stripes
                    m.box((0.76, 0.02, 0.6), (cx, fy, 0.35), q["black"], 0.004)
                    for k in range(5):
                        m.box((0.06, 0.016, 0.1), (cx - 0.32 + k * 0.16, fy - 0.01, 0.05), q["hazard"], 0,
                              rotation=(0, 0.6, 0))
                else:  # sign
                    m.box((0.6, 0.014, 0.26), (cx, fy, 0.62), q["trim"] if q["lamp"] else (q["accent"] or q["roof"]), 0.004)
        if q.get("star") and col == "m" and variant == 2:
            star(0.07, 0.012, (cx, fy - 0.012, 0.62 if shape == "depot" else 0.45), q["star"], (math.pi / 2, 0, 0))
    if q["lamp"] and "n" in sides and "e" in sides:
        m.sphere(0.045, (x1 - 0.08, y1 - 0.08, top + 0.04), q["lamp"])


def piece(m, chest, name, variant):
    q = materials(m, chest)
    sides, _ = PIECES[name]
    shape = shape_of(name)
    with group(m, (0, 0, 0), scale=(1, 1, SQUASH[shape])):
        if shape == "long":
            long_piece(m, q, chest, sides, variant)
        else:
            row, col = name.split("-")[1]
            building_piece(m, q, chest, shape, sides, variant, row, col)


def build(chest):
    """The family build: a 3 x 2 warehouse of the pieces (the icon)."""
    def make(m):
        for j, row in enumerate("ns"):
            for i, col in enumerate("wme"):
                with group(m, (i - 1, 0.5 - j, 0)):
                    piece(m, chest, f"warehouse-{row}{col}", 0)
    return make


def render(chest):
    def run(stage, m):
        kit.H["ROOT"]["root"] = stage.root
        glow = chest in LOGISTIC
        plist = []
        for name, (_, count) in PIECES.items():
            groups = []
            for v in range(count):
                with group(m, (0, 0, 0)) as g:
                    piece(m, chest, name, v)
                groups.append(g)
            visible = (lambda gs: lambda v: parts.objects(gs[v or 0]))(groups)
            plist.append({"name": name, "views": list(range(count)), "passes": ["color", "glow"] if glow else ["color"],
                          "visible": visible, "line_length": count})
            plist.append({"name": name + "-sh", "views": list(range(count)), "passes": ["shadow"],
                          "visible": visible, "line_length": count})
        return parts.render_parts(stage, plist)
    return run


def family(chest):
    return {"key": "merged-" + chest, "build": build(chest), "render": render(chest), "tiers": [1],
            "icon_view": (15, 40)}
