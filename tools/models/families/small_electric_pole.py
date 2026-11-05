"""Small electric pole (1x1, no tiers): a timber post in a stone collar with a
tarred foot and iron bands, a timber crossarm (the turning head) with two
small insulators, and the copper insulator on the post top.
Rendered by medium_electric_pole.render_pole (4 orientations, wire points)."""

from families import kit
from families.medium_electric_pole import insulator, render_pole


def build(m):
    p = m.p
    material = kit.H["material"]
    wood = material("pole_wood", (0.36, 0.24, 0.14), 0.0, 0.85, noise=0.45)
    tar = material("pole_tar", (0.12, 0.09, 0.07), 0.0, 0.7, noise=0.3)
    TOP = 2.4
    m.cyl(0.13, 0.08, (0, 0, 0.04), p["stone"], vertices=10)
    m.cyl(0.085, 0.45, (0, 0, 0.22), tar, vertices=8)
    m.cyl(0.075, TOP - 0.4, (0, 0, 0.4 + (TOP - 0.4) / 2), wood, vertices=8)
    m.cyl(0.08, 0.03, (0, 0, TOP), tar, vertices=8)
    for z in (0.9, 1.7):  # iron bands
        m.cyl(0.08, 0.03, (0, 0, z), p["dark_steel"], vertices=8)
    m.box((0.08, 0.012, 0.06), (0, -0.078, 1.2), p["yellow"], 0.004)  # a tag
    copper = insulator(m, 0, 0, TOP + 0.01, discs=2, r=0.05)
    head = m.empty("head")
    m.head = head
    with m.under(head):
        z = 2.2
        m.box((0.86, 0.07, 0.07), (0, 0, z), wood, 0.012)
        m.box((0.18, 0.1, 0.1), (0, 0, z), p["dark_steel"], 0.015)
        for sx in (-1, 1):
            m.rod((sx * 0.25, 0, z - 0.02), (0, 0, z - 0.3), 0.014, p["dark_steel"], vertices=8)
        red = insulator(m, 0.36, 0, z + 0.03, discs=2, r=0.045, colour="red")
        green = insulator(m, -0.36, 0, z + 0.03, discs=2, r=0.045, colour="green")
    m.wires = {"copper": copper, "red": red, "green": green}


FAMILY = {"key": "small-electric-pole", "build": build, "render": render_pole, "tiers": [1], "icon_view": (0, 30)}
