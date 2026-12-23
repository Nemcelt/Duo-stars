"""Minimap pictures of the rolling stock (20 x 40 px, front up), drawn like
vanilla's: a red silhouette (white when selected) with an amber cab mark.

  python tools/models/families/trains/minimap.py

Writes graphics/entity/families/<key>/<key>-1-minimap.png and -minimap-selected.png.
"""

import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
OUT = os.path.join(REPO, "graphics", "entity", "families")

AMBER = (251, 145, 44, 255)
SHAPES = {
    # key: [(box (x0, y0, x1, y1), role)]: role "body" takes the base colour
    "locomotive": [((4, 3, 15, 36), "body"), ((3, 3, 16, 11), "cab"), ((6, 1, 13, 3), "body")],
    "cargo-wagon": [((3, 3, 16, 36), "body"), ((6, 7, 13, 13), "dark"), ((6, 17, 13, 23), "dark"),
                    ((6, 27, 13, 33), "dark")],
    "fluid-wagon": [((4, 4, 15, 35), "body"), ((8, 4, 11, 35), "dark"), ((3, 19, 16, 21), "cab")],
    "maglev-locomotive": [((3, 14, 16, 38), "body"), ((4, 8, 15, 14), "body"), ((6, 4, 13, 8), "body"), ((8, 1, 11, 4), "body"),
                          ((5, 10, 14, 15), "dark"), ((6, 24, 13, 30), "cab")],
    "maglev-cargo-wagon": [((3, 1, 16, 38), "body"), ((5, 4, 14, 13), "dark"), ((5, 15, 14, 24), "dark"),
                           ((5, 26, 14, 35), "dark")],
    "maglev-fluid-wagon": [((4, 2, 15, 37), "body"), ((4, 11, 15, 12), "dark"), ((4, 27, 15, 28), "dark"), ((3, 19, 16, 20), "cab")],
    "artillery-wagon": [((3, 4, 16, 35), "body"), ((5, 15, 14, 24), "cab"), ((9, 5, 10, 18), "cab")],
}


def draw(key, base):
    img = Image.new("RGBA", (20, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    dark = tuple(int(c * 0.55) for c in base[:3]) + (255,)
    for box, role in SHAPES[key]:
        colour = {"body": base, "cab": AMBER, "dark": dark}[role]
        d.rounded_rectangle(box, radius=1, fill=colour)
    return img


def main():
    for key in SHAPES:
        folder = os.path.join(OUT, key)
        os.makedirs(folder, exist_ok=True)
        draw(key, (255, 0, 0, 255)).save(os.path.join(folder, f"{key}-1-minimap.png"))
        draw(key, (255, 255, 255, 255)).save(os.path.join(folder, f"{key}-1-minimap-selected.png"))
        print(key)


if __name__ == "__main__":
    main()
