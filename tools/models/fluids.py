"""Icons of the Nauvis petrochemistry fluids and of PVC, rendered in Blender
(imported by render.py, which calls register()).

Each fluid is its own molecule, in its own colour (look B "molecules", chosen
by the owner on 2026-12-29): a shape per fluid, not a repaint of one picture.
The colours go with the pipes' (prototypes/petrochemistry/init.lua).
Icons only: make.py writes graphics/icons/<model>.png like the other parts.
"""

import math

from mathutils import Vector

H = {}  # render.py helpers, filled by register()
FRONT = (0, 0)


def register(namespace):
    """Called by render.py with its globals: adds the models and their icon views."""
    H.update(namespace)
    for name, (build, view) in MODELS.items():
        namespace["MODELS"][name] = (lambda b: lambda _palette: (b(), key_light()))(build)
        namespace["ICON_VIEW"][name] = view


# ---------------------------------------------------------------- helpers

def mat(name, color, metallic=0.0, roughness=0.2, **more):
    return H["material"]("fluid_" + name, color, metallic, roughness, **more)


def key_light():
    from families.research import light, rim  # the still lifes' lights
    frame = type("Frame", (), {"root": H["ROOT"]["root"]})
    light(frame, "AREA", (-1.7, -2.2, 2.2), 14, (1, 0.98, 0.94), 0.8)
    rim(frame, 45)


def rod(a, b, radius):
    a, b = Vector(a), Vector(b)
    H["cylinder"](radius, (b - a).length, tuple((a + b) / 2), mat("bond", (0.55, 0.56, 0.60), 0.7, 0.3),
                  rotation=(b - a).to_track_quat("Z", "Y").to_euler(), vertices=20, bevel=0)


def molecule(atoms, bonds):
    """atoms: [(place, radius, material)]; bonds: [(atom, atom, single 1, double 2, triple 3)]."""
    for place, radius, material in atoms:
        H["sphere"](radius, place, material)
    for i, j, count in bonds:
        a, b = Vector(atoms[i][0]), Vector(atoms[j][0])
        side = (b - a).cross(Vector((0, 1, 0))).normalized()
        for k in range(count):
            offset = side * 0.085 * (k - (count - 1) / 2)
            rod(a + offset, b + offset, 0.05 if count == 1 else 0.032)


def around(centre, places, radius, material):
    return [(tuple(Vector(centre) + Vector(q)), radius, material) for q in places]


# ---------------------------------------------------------------- molecules

def tetrahedron(heart, heart_radius, corner, corner_radius, at=(0, 0, 0), scale=1.0):
    """One atom and four hydrogens around it (methane, silane)."""
    places = [Vector(q) * scale for q in ((0, 0.1, 0.52), (-0.48, 0.1, -0.2), (0.48, 0.1, -0.2), (0.02, -0.44, -0.28))]
    return [(at, heart_radius * scale, heart)] + around(at, places, corner_radius * scale, corner)


FOUR = [(0, k, 1) for k in range(1, 5)]


def natural_gas():  # raw gas: two methanes side by side
    heart, corner = mat("gas", (0.12, 0.28, 0.03)), mat("gas_h", (0.62, 0.85, 0.30))
    molecule(tetrahedron(heart, 0.33, corner, 0.21, (-0.32, 0, 0.29), 0.72)
             + tetrahedron(heart, 0.33, corner, 0.21, (0.34, -0.1, -0.27), 0.72),
             FOUR + [(5, k, 1) for k in range(6, 10)])


def dry_gas():  # methane
    molecule(tetrahedron(mat("dry", (0.0, 0.26, 0.22)), 0.29, mat("dry_h", (0.08, 0.72, 0.58)), 0.18), FOUR)


def silane():
    molecule(tetrahedron(mat("silicon", (0.10, 0.24, 0.28), 0.5, 0.25), 0.33, mat("silane_h", (0.62, 0.86, 0.90)), 0.17), FOUR)


def ngl():  # propane
    c, h = mat("ngl", (0.55, 0.02, 0.24)), mat("ngl_h", (0.95, 0.45, 0.72))
    molecule([((-0.46, 0, -0.1), 0.26, c), ((0, 0, 0.18), 0.26, c), ((0.46, 0, -0.1), 0.26, c)]
             + around((0, 0, 0), ((-0.78, 0, 0.14), (-0.54, 0, -0.47), (-0.17, 0, 0.55), (0.17, -0.05, 0.55),
                                  (0.78, 0, 0.14), (0.54, 0, -0.47)), 0.16, h),
             [(0, 1, 1), (1, 2, 1), (0, 3, 1), (0, 4, 1), (1, 5, 1), (1, 6, 1), (2, 7, 1), (2, 8, 1)])


def ethylene():
    c, h = mat("ethylene", (0.36, 0.10, 0.50)), mat("ethylene_h", (0.80, 0.62, 0.88))
    molecule([((-0.27, 0, 0), 0.235, c), ((0.27, 0, 0), 0.235, c)]
             + [((x * 0.55, 0, z * 0.40), 0.165, h) for x in (-1, 1) for z in (-1, 1)],
             [(0, 1, 2), (0, 2, 1), (0, 3, 1), (1, 4, 1), (1, 5, 1)])


def chlorine():  # two big atoms, touching
    H["sphere"](0.4, (-0.27, 0, -0.18), mat("chlorine", (0.72, 0.66, 0.02)))
    H["sphere"](0.4, (0.27, -0.04, 0.18), mat("chlorine_2", (0.55, 0.62, 0.02)))


def brine():  # a crystal of salt
    sodium, chloride = mat("sodium", (0.03, 0.38, 0.42)), mat("chloride", (0.80, 0.90, 0.94))
    for i in range(27):
        x, y, z = i % 3, i // 3 % 3, i // 9
        odd = (x + y + z) % 2
        H["sphere"](0.20 if odd else 0.155, (0.33 * (x - 1), 0.33 * (y - 1), 0.33 * (z - 1)), chloride if odd else sodium)


def caustic_soda():
    molecule([((-0.46, 0, -0.14), 0.38, mat("soda", (0.34, 0.24, 0.55))),
              ((0.18, 0, 0.12), 0.29, mat("soda_o", (0.80, 0.72, 0.94))),
              ((0.58, 0, -0.16), 0.19, mat("soda_h", (0.95, 0.95, 1.0)))], [(0, 1, 1), (1, 2, 1)])


def oxygen():
    c = mat("oxygen", (0.06, 0.34, 0.90))
    molecule([((-0.38, 0, 0), 0.31, c), ((0.38, 0, 0), 0.31, c)], [(0, 1, 2)])


def nitrogen():  # upright, so that it never reads as oxygen
    c = mat("nitrogen", (0.20, 0.13, 0.78))
    molecule([((0, 0, -0.40), 0.31, c), ((0, 0, 0.40), 0.31, c)], [(0, 1, 3)])


def nitric_acid():
    n, o, h = mat("nitric", (0.45, 0.12, 0.01)), mat("nitric_o", (0.95, 0.42, 0.05)), mat("nitric_h", (1.0, 0.85, 0.62))
    molecule([((0, 0, 0), 0.26, n), ((-0.48, 0, 0.3), 0.24, o), ((-0.02, 0, -0.55), 0.24, o), ((0.48, 0, 0.3), 0.24, o),
              ((0.80, 0, 0.0), 0.15, h)], [(0, 1, 2), (0, 2, 1), (0, 3, 1), (3, 4, 1)])


def glycol_chain(carbon, oxygen_, hydrogen):
    molecule([((-0.23, 0, -0.11), 0.26, carbon), ((0.23, 0, 0.11), 0.26, carbon), ((-0.60, 0, 0.17), 0.23, oxygen_),
              ((0.60, 0, -0.17), 0.23, oxygen_)]
             + around((0, 0, 0), ((-0.90, 0, -0.03), (0.90, 0, 0.03), (-0.24, 0, -0.52), (0.24, 0, 0.52)), 0.155, hydrogen),
             [(0, 1, 1), (0, 2, 1), (1, 3, 1), (2, 4, 1), (3, 5, 1), (0, 6, 1), (1, 7, 1)])


def glycol():
    glycol_chain(mat("glycol", (0.02, 0.26, 0.04)), mat("glycol_o", (0.18, 0.72, 0.16)), mat("glycol_h", (0.80, 1.0, 0.76)))


def hot_glycol():  # the same molecule, red hot, under waves of heat
    from families.research import tube
    glycol_chain(mat("hot", (0.50, 0.02, 0.01)), mat("hot_o", (0.95, 0.24, 0.05)), mat("hot_h", (1.0, 0.8, 0.5)))
    heat = mat("heat", (0.55, 0.34, 0.05), 0.0, 0.3, emit=((1.0, 0.62, 0.10), 1.2))
    for x in (-0.62, -0.18, 0.62):
        tube(None, [(x + 0.08 * math.sin(1.3 * k), 0.1, 0.56 + 0.055 * k) for k in range(8)], 0.045, heat)


def pvc():  # three pipes with their sockets
    pipe, socket, dark = (mat("pvc", (0.42, 0.45, 0.50), 0, 0.3), mat("pvc_socket", (0.56, 0.59, 0.65), 0, 0.3),
                          mat("pvc_bore", (0.05, 0.055, 0.06), 0, 0.8))
    turn = (math.pi / 2, 0, 0)
    for x, z in ((-0.23, 0), (0.23, 0), (0, 0.39)):
        H["cylinder"](0.215, 1.05, (x, 0.1, z), pipe, rotation=turn)
        H["cylinder"](0.235, 0.16, (x, -0.38, z), socket, rotation=turn)
        H["cylinder"](0.16, 0.02, (x, -0.462, z), dark, rotation=turn)


MODELS = {  # name: (build, (yaw, pitch))
    "duo-stars-natural-gas": (natural_gas, FRONT),
    "duo-stars-dry-gas": (dry_gas, FRONT),
    "duo-stars-ngl": (ngl, FRONT),
    "duo-stars-ethylene": (ethylene, FRONT),
    "duo-stars-chlorine": (chlorine, FRONT),
    "duo-stars-brine": (brine, (32, 26)),
    "duo-stars-caustic-soda": (caustic_soda, FRONT),
    "duo-stars-oxygen": (oxygen, FRONT),
    "duo-stars-nitrogen": (nitrogen, FRONT),
    "duo-stars-nitric-acid": (nitric_acid, FRONT),
    "duo-stars-silane": (silane, FRONT),
    "duo-stars-glycol": (glycol, FRONT),
    "duo-stars-hot-glycol": (hot_glycol, FRONT),
    "duo-stars-pvc": (pvc, (24, 30)),
}
