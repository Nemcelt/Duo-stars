"""Act report for Duo Stars played alone (docs/NAUVIS.md, part E).

Reads the prototype dump of the last load test (.test/data-raw-dump-<difficulty>.json,
written by tools/test-load.ps1) and, for each act of Duo Stars without add-ons:

  * assigns each technology to the first act whose milestone needs it
    (prerequisite closure), or, when no milestone needs it, to the first act in
    which it can be researched (prerequisites done, packs obtainable): "optional";
  * counts lab research (packs x count, lab seconds), trigger technologies, the
    raw cost and crafting seconds of the packs, and the setup (one of each
    building unlocked in the act);
  * says where each research can be done: with packs made on Nauvis only
    ("Nauvis": Nauvis and its orbit), off-world only ("ailleurs"), or both
    ("mixte": Nauvis labs fed with off-world packs);
  * splits crafting seconds and raw units between Nauvis and off-world.

World model. Every surface of the act (planets, satellites, a space platform in
Nauvis orbit, the solar system edge in act VI) runs only the recipes allowed by
its surface conditions, in a machine allowed there, from its own resources
(autoplace entities, tile fluids, a few hand-listed ones such as Gleba fruit).
Satellites import nothing; they export what is sendable (their metal and data).
Planets and platforms import sendable items (not fluids, not satellite
exclusives). An item is made where it can be made from local resources: on the
surface that needs it if possible, else imported from the cheapest surface
that makes it locally, else made on the spot from imports. Research is done in
Nauvis labs. Raw units: an item counts 1, a fluid 1/10, water and steam 0.
Crafting seconds are recipe seconds at speed 1. Infinite research is left out.

Usage: python tools/nauvis-report.py [--difficulty normal|hard|extreme] [--dump PATH]
Output: tools/build/nauvis-report.md (and a summary on the console)
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(HERE, "build")

# Acts of Duo Stars alone: milestone technologies and the surfaces opened.
ACTS = [
    ("II", "Nauvis jusqu'au départ", ["space-platform-thruster"], ["nauvis", "orbit"]),
    ("II bis", "Lumen", ["duo-stars-lumen-survey"], ["duo-stars-lumen"]),
    ("IV", "Planètes intérieures et satellites",
     ["duo-stars-cendre-survey", "duo-stars-ion-survey", "duo-stars-muta-survey",
      "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack"],
     ["vulcanus", "fulgora", "gleba", "duo-stars-cendre", "duo-stars-ion", "duo-stars-muta"]),
    ("V", "Aquilo et Givre", ["duo-stars-givre-survey", "planet-discovery-aquilo", "cryogenic-science-pack"],
     ["aquilo", "duo-stars-givre"]),
    ("VI", "Bord du système", ["promethium-science-pack"], ["edge"]),
]
NAUVIS_SIDE = {"nauvis", "orbit"}
LABS = "nauvis"
# Pseudo-surfaces: a platform in Nauvis orbit, and one at the edge (promethium).
PLATFORMS = {"orbit": ["metallic-asteroid-chunk", "carbonic-asteroid-chunk", "oxide-asteroid-chunk"],
             "edge": ["metallic-asteroid-chunk", "carbonic-asteroid-chunk", "oxide-asteroid-chunk",
                      "promethium-asteroid-chunk"]}
# Resources the map generation does not list as autoplace entities.
EXTRA_RAW = {"nauvis": ["wood"], "gleba": ["wood", "yumako", "jellynut", "pentapod-egg"],
             "vulcanus": ["wood"]}
EXTRA_ENTITIES = {"gleba": ["yumako-tree", "jellystem"]}
FREE = {"water", "steam"}
LABEL = {"nauvis": "Nauvis", "orbit": "orbite de Nauvis", "edge": "bord du système"}


def as_list(value):
    return list(value) if isinstance(value, list) else []


def amount(result):
    if "amount" in result:
        value = result["amount"]
    else:
        value = (result.get("amount_min", 0) + result.get("amount_max", 0)) / 2
    value += result.get("extra_count_fraction", 0)
    shared = result.get("shared_probability")
    if shared:
        value *= shared.get("max", 1) - shared.get("min", 0)
    return value * result.get("probability", 1) * result.get("independent_probability", 1)


def net_results(r):
    out = defaultdict(float)
    for res in r["results"]:
        out[res["name"]] += amount(res)
    for ing in r.get("ingredients", []):
        if ing["name"] in out:
            out[ing["name"]] -= ing["amount"]
    return out


def net_ingredients(r):
    made = defaultdict(float)
    for res in r["results"]:
        made[res["name"]] += amount(res)
    out = []
    for ing in r.get("ingredients", []):
        need = ing["amount"] - made.get(ing["name"], 0)
        if need > 1e-9:
            out.append((ing["name"], need))
    return out


def main_products(r):
    if r.get("main_product"):
        return {r["main_product"]}
    if len(r["results"]) == 1:
        return {r["results"][0]["name"]}
    return set()


def label(surface):
    if surface in LABEL:
        return LABEL[surface]
    return surface.replace("duo-stars-", "").capitalize()


# ------------------------------------------------------------------ world model
class World:
    def __init__(self, data):
        self.data = data
        self.tech = data["technology"]
        self.prereq = {n: as_list(t.get("prerequisites")) for n, t in self.tech.items()}
        self.items = {}
        for protos in data.values():
            if isinstance(protos, dict):
                for name, proto in protos.items():
                    if isinstance(proto, dict) and "stack_size" in proto:
                        self.items.setdefault(name, proto)
        self.entities = {}
        for typ, protos in data.items():
            if isinstance(protos, dict) and typ not in ("item", "recipe", "technology", "fluid", "tile"):
                for name, proto in protos.items():
                    if isinstance(proto, dict) and ("collision_box" in proto or "minable" in proto):
                        self.entities.setdefault(name, proto)
        self.surfaces = [s for _, _, _, ss in ACTS for s in ss]
        self.props = {s: self.surface(s) for s in self.surfaces}
        self.is_satellite = {s: self.props[s].get("duo-stars-satellite", 0) > 0 for s in self.surfaces}
        self.place_entities = {s: set() for s in self.surfaces}
        self.raw = {s: self.resources(s) for s in self.surfaces}
        self.machines = defaultdict(list)
        for typ in ("assembling-machine", "furnace", "rocket-silo", "character"):
            for proto in data.get(typ, {}).values():
                for cat in proto.get("crafting_categories", []):
                    self.machines[cat].append(proto)
        self.recipes = {}
        for name, r in data["recipe"].items():
            if r.get("parameter") or r.get("hidden") or not r.get("results"):
                continue
            # barrels would carry fluids between surfaces: left out
            if name.endswith("-barrel") or name.startswith("empty-") and name.endswith("-barrel"):
                continue
            self.recipes[name] = r
        # spoiling and burning give items for free
        for name, proto in self.items.items():
            for key in ("spoil_result", "burnt_result"):
                if proto.get(key):
                    self.recipes[f"{key[:5]}:{name}"] = {
                        "name": f"{key[:5]}:{name}", "pseudo": True, "energy_required": 0,
                        "ingredients": [{"name": name, "amount": 1}],
                        "results": [{"name": proto[key], "amount": 1}]}
        self.recipes["boil:water"] = {"name": "boil:water", "pseudo": True, "energy_required": 0,
                                      "ingredients": [{"name": "water", "amount": 1}],
                                      "results": [{"name": "steam", "amount": 1}]}
        self.always = {n for n, r in self.recipes.items() if r.get("pseudo") or r.get("enabled", True) is not False}
        self.static_ok = {s: {n for n, r in self.recipes.items() if self.recipe_ok(r, s)} for s in self.surfaces}

    def surface(self, s):
        props = {n: sp.get("default_value", 0) for n, sp in self.data["surface-property"].items()}
        if s in PLATFORMS:
            props.update({"gravity": 0, "pressure": 0, "magnetic-field": 0})
        else:
            props.update(self.data["planet"][s].get("surface_properties", {}))
        return props

    def cond_ok(self, conds, s):
        props = self.props[s]
        for c in conds or []:
            v = props.get(c["property"], 0)
            if "min" in c and v < c["min"]:
                return False
            if "max" in c and v > c["max"]:
                return False
        return True

    def resources(self, s):
        raw = set(PLATFORMS.get(s, [])) | set(EXTRA_RAW.get(s, []))
        if s in PLATFORMS:
            return raw
        auto = self.data["planet"][s]["map_gen_settings"].get("autoplace_settings", {})
        names = list(auto.get("entity", {}).get("settings", {})) + EXTRA_ENTITIES.get(s, [])
        self.place_entities[s] = set(names)
        for name in names:
            minable = (self.entities.get(name) or {}).get("minable", {})
            if "result" in minable:
                raw.add(minable["result"])
            for res in minable.get("results", []):
                raw.add(res["name"])
            if minable.get("required_fluid"):
                raw.add(minable["required_fluid"])
        for name in auto.get("tile", {}).get("settings", {}):
            fluid = self.data["tile"].get(name, {}).get("fluid")
            if fluid:
                raw.add(fluid)
        return raw

    def recipe_ok(self, r, s):
        if r.get("pseudo"):
            return True
        if not self.cond_ok(r.get("surface_conditions"), s):
            return False
        cats = r.get("categories") or [r.get("category") or "crafting"]
        return any(self.cond_ok(m.get("surface_conditions"), s) for cat in cats for m in self.machines.get(cat, []))

    def sendable(self, item):
        if item in self.data.get("fluid", {}):
            return False
        proto = self.items.get(item)
        if not proto:
            return False
        return proto.get("send_to_orbit_mode") != "not-sendable" and proto.get("weight", 0) < 1e9

    def unit(self, item):
        if item in FREE:
            return 0.0
        return 0.1 if item in self.data.get("fluid", {}) else 1.0

    def closure(self, roots):
        seen, todo = set(), list(roots)
        while todo:
            n = todo.pop()
            if n in seen or n not in self.tech:
                continue
            seen.add(n)
            todo.extend(self.prereq.get(n, []))
        return seen

    def infinite(self, t):
        u = self.tech[t].get("unit")
        return bool(u and u.get("count_formula"))


class Economy:
    """What each surface of an act can make with the unlocked recipes, and the bills."""

    def __init__(self, world, surfaces, techs):
        self.w = world
        self.surfaces = list(surfaces)
        self.unlocked = set(world.always)
        for t in techs:
            for e in world.tech[t].get("effects", []):
                if e.get("type") == "unlock-recipe":
                    self.unlocked.add(e["recipe"])
        self.producers = {s: defaultdict(list) for s in self.surfaces}
        for s in self.surfaces:
            for name in self.unlocked & world.static_ok[s]:
                r = world.recipes[name]
                mains = main_products(r)
                for item, value in net_results(r).items():
                    if value > 1e-9:
                        self.producers[s][item].append((name, item in mains or not mains))
        self.local = {s: self.reach(s, set()) for s in self.surfaces}
        self.avail = dict(self.local)
        for _ in range(8):
            new = {}
            for s in self.surfaces:
                if world.is_satellite[s]:
                    new[s] = self.local[s]
                    continue
                given = {i for t in self.surfaces if t != s for i in self.avail[t] if world.sendable(i)}
                new[s] = self.reach(s, given)
            if new == self.avail:
                break
            self.avail = new
        self.costs()
        self.bill = defaultdict(lambda: defaultdict(lambda: {"raw": defaultdict(float), "secs": 0.0}))
        self.ships = defaultdict(float)  # (from, to, item) -> count
        self.missing = defaultdict(float)

    def reach(self, s, extra):
        avail = set(self.w.raw[s]) | set(extra)
        if "water" in avail:
            avail.add("steam")
        changed = True
        while changed:
            changed = False
            for item, recipes in self.producers[s].items():
                if item in avail:
                    continue
                for name, _ in recipes:
                    if all(i in avail for i, _ in net_ingredients(self.w.recipes[name])):
                        avail.add(item)
                        changed = True
                        break
        return avail

    def candidates(self, s, item):
        recipes = self.producers[s].get(item, [])
        return [n for n, main in recipes if main] or [n for n, _ in recipes]

    def relax(self, s, cost, allowed):
        """Bellman-Ford style: cheapest raw cost of each item on s from `cost`."""
        changed = True
        rounds = 0
        while changed and rounds < 60:
            changed, rounds = False, rounds + 1
            for item in self.producers[s]:
                if item not in allowed:
                    continue
                for name in self.candidates(s, item):
                    r = self.w.recipes[name]
                    ings = net_ingredients(r)
                    if not all(i in allowed for i, _ in ings):
                        continue
                    made = net_results(r)[item]
                    c = sum(cost[s].get(i, math.inf) * n for i, n in ings) / made
                    if c < cost[s].get(item, math.inf) - 1e-9:
                        cost[s][item] = c
                        changed = True

    def costs(self):
        w = self.w
        base = {s: {i: w.unit(i) for i in w.raw[s]} for s in self.surfaces}
        for s in self.surfaces:
            if "water" in self.avail[s]:
                base[s]["steam"] = 0.0
        self.lcost = {s: dict(base[s]) for s in self.surfaces}
        for s in self.surfaces:
            self.relax(s, self.lcost, self.local[s])
        # where to fetch an item that is not local
        self.source = {}
        for s in self.surfaces:
            if w.is_satellite[s]:
                continue
            for i in self.avail[s] - self.local[s]:
                options = [(self.lcost[t].get(i, math.inf), k, t) for k, t in enumerate(self.surfaces)
                           if t != s and i in self.local[t] and w.sendable(i)]
                if options:
                    self.source[(s, i)] = min(options)[2]
                elif not self.craftable(s, i):
                    # nobody makes it from local resources: made from imports elsewhere
                    other = [t for t in self.surfaces if t != s and i in self.avail[t] and w.sendable(i)
                             and self.craftable(t, i)]
                    if other:
                        self.source[(s, i)] = other[0]
        self.cost = {s: dict(self.lcost[s]) for s in self.surfaces}
        for (s, i), t in self.source.items():
            self.cost[s][i] = self.lcost[t].get(i, math.inf)
        for _ in range(3):
            for s in self.surfaces:
                self.relax(s, self.cost, self.avail[s])
            for (s, i), t in self.source.items():
                self.cost[s][i] = self.cost[t].get(i, math.inf)

    def where(self, s, item):
        """Surface that makes `item` for a consumer on s."""
        if item in self.local[s] or self.w.is_satellite[s]:
            return s
        return self.source.get((s, item), s)

    def craftable(self, s, item):
        return any(all(i in self.avail[s] for i, _ in net_ingredients(self.w.recipes[n]))
                   for n in self.candidates(s, item))

    def choose(self, s, item):
        allowed = self.local[s] if item in self.local[s] else self.avail[s]
        cost = self.lcost if item in self.local[s] else self.cost
        best, choice = math.inf, None
        for name in self.candidates(s, item):
            r = self.w.recipes[name]
            ings = net_ingredients(r)
            if not all(i in allowed for i, _ in ings):
                continue
            c = sum(cost[s].get(i, math.inf) * n for i, n in ings) / net_results(r)[item]
            if c < best - 1e-9 or (abs(c - best) < 1e-9 and name == item):
                best, choice = c, name
        return choice

    def produce(self, s, item, qty, bucket, depth=0):
        if qty <= 0 or item in FREE:
            return
        t = self.where(s, item)
        if t != s:
            self.ships[(t, s, item)] += qty
            s = t
        entry = self.bill[s][bucket]
        if item in self.w.raw[s] or depth > 60:
            entry["raw"][item] += qty * self.w.unit(item)
            return
        name = self.choose(s, item)
        if not name:
            self.missing[(s, item)] += qty
            entry["raw"]["?" + item] += qty * self.w.unit(item)
            return
        r = self.w.recipes[name]
        runs = qty / net_results(r)[item]
        entry["secs"] += runs * r.get("energy_required", 0.5)
        for ing, n in net_ingredients(r):
            self.produce(s, ing, runs * n, bucket, depth + 1)

    def unit_cost(self, s, item):
        saved = (self.bill, self.ships, self.missing)
        self.bill = defaultdict(lambda: defaultdict(lambda: {"raw": defaultdict(float), "secs": 0.0}))
        self.ships, self.missing = defaultdict(float), defaultdict(float)
        self.produce(s, item, 1, "unit")
        raw = {"nauvis": 0.0, "off": 0.0}
        secs = {"nauvis": 0.0, "off": 0.0}
        for t, buckets in self.bill.items():
            side = "nauvis" if t in NAUVIS_SIDE else "off"
            for b in buckets.values():
                raw[side] += sum(b["raw"].values())
                secs[side] += b["secs"]
        self.bill, self.ships, self.missing = saved
        return raw, secs

    def obtainable(self, item):
        return item in self.avail[LABS] or any(item in self.avail[s] for s in self.surfaces)


# ------------------------------------------------------------------ analysis
def trigger_place(world, eco, trig):
    """Surface where a trigger technology is done, and what it costs to make."""
    typ = trig["type"]
    if typ in ("craft-item", "craft-fluid", "send-item-to-orbit"):
        item = trig.get("item") or trig.get("fluid")
        item = item if isinstance(item, str) else item.get("name")
        if not eco.obtainable(item):
            return None, item, 0
        if item in eco.avail[LABS]:
            return eco.where(LABS, item), item, trig.get("count", 1)
        s = next(s for s in eco.surfaces if item in eco.avail[s])
        return s, item, trig.get("count", 1)
    if typ == "build-entity":
        ent = trig["entity"]
        ent = ent if isinstance(ent, str) else ent.get("name")
        item = next((i for i, p in world.items.items() if p.get("place_result") == ent), ent)
        proto = world.entities.get(ent, {})
        for s in eco.surfaces:
            if world.cond_ok(proto.get("surface_conditions"), s) and item in eco.avail[s]:
                return s, item, 1
        return None, item, 0
    if typ == "mine-entity":
        ents = trig.get("entities") or [trig.get("entity")]
        for s in eco.surfaces:
            if any(e in world.place_entities[s] for e in ents):
                return s, None, 0
        # corpses, oil: look for a raw resource of the entity
        for s in eco.surfaces:
            for e in ents:
                m = world.entities.get(e, {}).get("minable", {})
                res = [m["result"]] if "result" in m else [r["name"] for r in m.get("results", [])]
                if res and all(r in world.raw[s] for r in res):
                    return s, None, 0
        return None, None, 0
    # capture-spawner, create-space-platform, scripted
    return LABS, None, 0


def packs_of(world, t):
    u = world.tech[t].get("unit")
    return [p for p, _ in u["ingredients"]] if u else []


def doable(world, eco, t):
    proto = world.tech[t]
    if proto.get("research_trigger"):
        s, _, _ = trigger_place(world, eco, proto["research_trigger"])
        return s is not None
    if not proto.get("unit"):
        return True
    return all(eco.obtainable(p) for p in packs_of(world, t))


def analyse(world):
    closures, seen = [], set()
    for _, _, milestones, _ in ACTS:
        c = world.closure([m for m in milestones if m in world.tech]) | seen
        closures.append({t for t in c - seen if not world.infinite(t)})
        seen = c
    on_path = set().union(*closures)
    done = set()
    surfaces = []
    rows = []
    for k, (act, name, milestones, opened) in enumerate(ACTS):
        surfaces += opened
        required = closures[k]
        assigned = done | required
        later = set().union(set(), *closures[k + 1:])
        # optional research: on no milestone's path, prerequisites done, packs obtainable
        optional = set()
        while True:
            eco = Economy(world, surfaces, assigned)
            grow = {t for t in world.tech if t not in assigned and t not in on_path and not world.infinite(t)
                    and not world.tech[t].get("hidden")
                    and all(p in assigned for p in world.prereq[t]) and doable(world, eco, t)}
            if not grow:
                break
            optional |= grow
            assigned |= grow
        # research of later acts that can already be done now (not counted in this act)
        ahead, grew = set(), True
        while grew:
            grew = False
            for t in sorted(later - ahead):
                if all(p in assigned or p in ahead for p in world.prereq[t]) and doable(world, eco, t):
                    ahead.add(t)
                    grew = True
        row = measure(world, eco, act, name, milestones, opened, sorted(required), sorted(optional))
        row["ahead"] = {}
        for t in ahead:
            cls, _ = classify(world, eco, t)
            u = world.tech[t].get("unit")
            e = row["ahead"].setdefault(cls, [0, 0.0, []])
            e[0] += 1
            e[1] += (u.get("count") or 0) * u["time"] if u and not world.tech[t].get("research_trigger") else 0
            e[2].append(t)
        rows.append(row)
        done = assigned
    left = sorted(t for t in world.tech if t not in done and not world.infinite(t) and not world.tech[t].get("hidden"))
    infinite = sorted(t for t in world.tech if world.infinite(t))
    return rows, left, infinite


def classify(world, eco, t):
    """Where a technology can be done: nauvis, off (a list of surfaces) or mixed."""
    proto = world.tech[t]
    if proto.get("research_trigger"):
        s, _, _ = trigger_place(world, eco, proto["research_trigger"])
        if s is None:
            return "blocked", set()
        return ("nauvis" if s in NAUVIS_SIDE else "off"), {s}
    if not proto.get("unit"):
        return "nauvis", {LABS}
    places = set()
    for p in packs_of(world, t):
        if not eco.obtainable(p):
            return "blocked", set()
        places.add(eco.where(LABS, p) if p in eco.avail[LABS] else
                   next(s for s in eco.surfaces if p in eco.avail[s]))
    if places <= NAUVIS_SIDE:
        return "nauvis", places
    if not places & NAUVIS_SIDE:
        return "off", places
    return "mixed", places


def measure(world, eco, act, name, milestones, opened, required, optional):
    row = {"act": act, "label": name, "milestones": milestones, "opened": opened,
           "required": required, "optional": optional, "kinds": {}, "places": {}, "blocked_setup": [],
           "pack_cost": {}}
    for kind, techs in (("req", required), ("opt", optional)):
        stats = {c: {"n": 0, "lab_s": 0.0, "techs": []} for c in ("nauvis", "mixed", "off", "blocked")}
        packs = defaultdict(float)
        triggers = []
        setup = []
        for t in techs:
            proto = world.tech[t]
            cls, places = classify(world, eco, t)
            row["places"][t] = (cls, places)
            st = stats[cls]
            st["n"] += 1
            st["techs"].append(t)
            trig = proto.get("research_trigger")
            u = proto.get("unit")
            if trig:
                s, item, count = trigger_place(world, eco, trig)
                triggers.append((t, s))
                if s and item and count:
                    eco.produce(s, item, count, kind + ":trigger")
                    # an item sent to orbit also costs the rocket that carries it
                    if trig["type"] == "send-item-to-orbit" and eco.obtainable("rocket-part"):
                        parts = world.entities.get("rocket-silo", {}).get("rocket_parts_required", 50)
                        eco.produce(s, "rocket-part", parts, kind + ":trigger")
            elif u:
                count = u.get("count") or 0
                st["lab_s"] += count * u["time"]
                if cls != "blocked":
                    for pack, n in u["ingredients"]:
                        packs[pack] += count * n
                        eco.produce(LABS, pack, count * n, kind + ":lab")
            for e in proto.get("effects", []):
                rname = e.get("recipe")
                if e.get("type") != "unlock-recipe" or rname not in world.recipes:
                    continue
                for item in main_products(world.recipes[rname]):
                    ent = (world.items.get(item) or {}).get("place_result")
                    if not ent or item in setup:
                        continue
                    eproto = world.entities.get(ent, {})
                    spots = [s for s in eco.surfaces if world.cond_ok(eproto.get("surface_conditions"), s)
                             and item in eco.avail[s]]
                    if not spots:
                        row["blocked_setup"].append((item, t))
                        continue
                    s = LABS if LABS in spots else ("orbit" if "orbit" in spots else spots[0])
                    setup.append(item)
                    eco.produce(s, item, 1, kind + ":setup")
        row["kinds"][kind] = {"stats": stats, "packs": dict(packs), "triggers": triggers, "setup": setup}
    for pack in set(row["kinds"]["req"]["packs"]) | set(row["kinds"]["opt"]["packs"]):
        if eco.obtainable(pack):
            src = eco.where(LABS, pack) if pack in eco.avail[LABS] else next(
                s for s in eco.surfaces if pack in eco.avail[s])
            row["pack_cost"][pack] = (src, eco.unit_cost(src, pack))
    bill = {}
    for s, buckets in eco.bill.items():
        for b, v in buckets.items():
            kind, what = b.split(":")
            side = "nauvis" if s in NAUVIS_SIDE else "off"
            e = bill.setdefault((kind, what, side), {"raw": 0.0, "secs": 0.0})
            e["raw"] += sum(n for k, n in v["raw"].items() if not k.startswith("?"))
            e["secs"] += v["secs"]
    row["bill"] = bill
    row["by_surface"] = {s: (sum(sum(v["raw"].values()) for v in b.values()), sum(v["secs"] for v in b.values()))
                         for s, b in eco.bill.items()}
    row["ships"] = dict(eco.ships)
    row["missing"] = dict(eco.missing)
    return row


# ------------------------------------------------------------------ output
def fmt(x, digits=0):
    if x == math.inf:
        return "∞"
    if abs(x) >= 1e6:
        return f"{x/1e6:.2f} M".replace(".", ",")
    if abs(x) >= 10000:
        return f"{x/1000:.1f} k".replace(".", ",")
    s = f"{x:,.{digits}f}".replace(",", " ")
    return s.replace(".", ",")


def share(a, b):
    return "—" if a + b <= 0 else f"{100 * a / (a + b):.0f} %"


def get(row, kind, what, side, key):
    return row["bill"].get((kind, what, side), {}).get(key, 0.0)


def summary(row, kinds=("req", "opt")):
    out = {}
    for cls in ("nauvis", "mixed", "off", "blocked"):
        out["lab_" + cls] = sum(row["kinds"][k]["stats"][cls]["lab_s"] for k in kinds)
        out["n_" + cls] = sum(row["kinds"][k]["stats"][cls]["n"] for k in kinds)
    for side in ("nauvis", "off"):
        out["secs_" + side] = sum(get(row, k, w, side, "secs") for k in kinds for w in ("lab", "setup", "trigger"))
        out["raw_" + side] = sum(get(row, k, w, side, "raw") for k in kinds for w in ("lab", "setup", "trigger"))
    return out


def main_table(L, rows):
    L += ["| Acte | Recherches (Nauvis / mixte / ailleurs) | Labo Nauvis | Labo mixte | Labo ailleurs "
          "| Artisanat Nauvis | Artisanat ailleurs | Part de Nauvis (artisanat) |",
          "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in rows:
        for kinds, tag in ((("req",), "chemin"), (("opt",), "facultatif"), (("req", "opt"), "**total**")):
            m = summary(row, kinds)
            L.append(f"| {row['act']} {tag} | {m['n_nauvis']} / {m['n_mixed']} / {m['n_off']}"
                     + (f" (+{m['n_blocked']} bloquées)" if m["n_blocked"] else "")
                     + f" | {fmt(m['lab_nauvis'])} s | {fmt(m['lab_mixed'])} s | {fmt(m['lab_off'])} s"
                     f" | {fmt(m['secs_nauvis'])} s | {fmt(m['secs_off'])} s | {share(m['secs_nauvis'], m['secs_off'])} |")
    L.append("")


def bill_table(L, row):
    L += ["| Poste | Brut Nauvis | Brut ailleurs | Secondes Nauvis | Secondes ailleurs |",
          "| --- | ---: | ---: | ---: | ---: |"]
    names = {"lab": "packs", "setup": "mise en place", "trigger": "déclencheurs"}
    for kind, kname in (("req", "chemin"), ("opt", "facultatif")):
        for what in ("lab", "setup", "trigger"):
            vals = [get(row, kind, what, side, key) for key in ("raw", "secs") for side in ("nauvis", "off")]
            if any(vals):
                L.append(f"| {names[what]} ({kname}) | {fmt(vals[0])} | {fmt(vals[1])} | {fmt(vals[2])} s | {fmt(vals[3])} s |")
    L.append("")


def tech_list(world, techs):
    def one(t):
        u = world.tech[t].get("unit")
        return f"`{t}`" + (f" {fmt((u.get('count') or 0) * u['time'])} s" if u and not world.tech[t].get("research_trigger") else "")
    return ", ".join(one(t) for t in techs) or "—"


INTRO = ("Généré par `python tools/nauvis-report.py` depuis `{dump}`. Duo Stars seul, sans extension. "
         "Chaque recherche va au premier acte dont un jalon l'exige (chemin) ; sinon au premier acte où elle devient "
         "faisable (facultatif). « Nauvis » : tous ses packs se font sur Nauvis ou en orbite ; « ailleurs » : aucun ; "
         "« mixte » : labos de Nauvis nourris de packs venus d'ailleurs. Labo : nombre × temps, en secondes. "
         "Artisanat : secondes de recette à vitesse 1 des packs, déclencheurs et mise en place (un exemplaire de chaque "
         "bâtiment débloqué), comptées sur l'astre qui fabrique. Brut : un objet = 1, un fluide = 1/10, eau 0. "
         "Les satellites n'importent rien ; une planète importe ce qu'elle ne sait pas faire de ses ressources.")


def write_md(world, rows, left, infinite, dump, path):
    L = ["# Les actes de Duo Stars (nauvis-report)", "", INTRO.format(dump=os.path.relpath(dump, ROOT).replace("\\", "/")), "",
         "## Résumé", ""]
    main_table(L, rows)
    for row in rows:
        L += [f"## Acte {row['act']} — {row['label']}", "",
              "Jalons : " + ", ".join(f"`{m}`" for m in row["milestones"]) + ". Astres ouverts : "
              + ", ".join(label(s) for s in row["opened"]) + ".", ""]
        bill_table(L, row)
        for kind, kname in (("req", "Chemin"), ("opt", "Facultatif")):
            k = row["kinds"][kind]
            packs = ", ".join(f"{p} ×{fmt(n)}" for p, n in sorted(k["packs"].items()))
            L += [f"**{kname}** — packs : {packs or '—'}.", ""]
            for cls, cname in (("nauvis", "sur Nauvis"), ("mixed", "mixtes"), ("off", "ailleurs"), ("blocked", "bloquées")):
                st = k["stats"][cls]
                if not st["n"]:
                    continue
                if cls == "off":
                    where = defaultdict(list)
                    for t in st["techs"]:
                        where[", ".join(sorted(label(s) for s in row["places"][t][1]))].append(t)
                    L += [f"- {cname} ({st['n']}, {fmt(st['lab_s'])} s de labo) : "
                          + " ; ".join(f"{w} : {tech_list(world, ts)}" for w, ts in sorted(where.items())), ""]
                else:
                    L += [f"- {cname} ({st['n']}, {fmt(st['lab_s'])} s de labo) : {tech_list(world, st['techs'])}", ""]
            if k["setup"]:
                L += [f"Mise en place ({len(k['setup'])}) : " + ", ".join(f"`{i}`" for i in k["setup"]) + ".", ""]
        if row["ahead"]:
            names = {"nauvis": "sur Nauvis", "mixed": "mixtes", "off": "ailleurs", "blocked": "bloquées"}
            L += ["Déjà faisables, mais exigées par un acte suivant (comptées là-bas) : " + " ; ".join(
                f"{names[c]} {n} ({fmt(s)} s de labo)" for c, (n, s, _) in sorted(row["ahead"].items())) + ".", ""]
        by = sorted(row["by_surface"].items(), key=lambda kv: -kv[1][1])
        L += ["Par astre (brut, secondes) : " + ", ".join(f"{label(s)} {fmt(r)} / {fmt(c)} s" for s, (r, c) in by) + ".", ""]
        ships = defaultdict(float)
        for (a, b, item), n in row["ships"].items():
            ships[(a, b)] += n
        if ships:
            L += ["Envois (objets) : " + ", ".join(f"{label(a)} → {label(b)} {fmt(n)}" for (a, b), n in
                                                    sorted(ships.items(), key=lambda kv: -kv[1])) + ".", ""]
        if row["missing"]:
            L += ["Introuvables (comptés comme bruts) : " + ", ".join(
                f"`{i}` sur {label(s)}" for (s, i) in sorted(row["missing"])) + ".", ""]
        if row["blocked_setup"]:
            L += ["Bâtiments pas encore faisables : " + ", ".join(f"`{i}` (`{t}`)" for i, t in row["blocked_setup"]) + ".", ""]
    L += ["## Coût d'un pack", "", "| Pack | Fait sur | Dès l'acte | Brut Nauvis | Brut ailleurs | Secondes Nauvis | Secondes ailleurs |",
          "| --- | --- | --- | ---: | ---: | ---: | ---: |"]
    seen = {}
    for row in rows:
        for pack, (src, cost) in row["pack_cost"].items():
            seen.setdefault(pack, (src, cost, row["act"]))
    for pack, (src, (raw, secs), act) in sorted(seen.items(), key=lambda kv: kv[1][2]):
        L.append(f"| `{pack}` | {label(src)} | {act} | {fmt(raw['nauvis'], 1)} | {fmt(raw['off'], 1)} "
                 f"| {fmt(secs['nauvis'], 1)} | {fmt(secs['off'], 1)} |")
    L += ["", f"## Hors des actes ({len(left)})", "", "Recherches jamais faisables d'après le dump : " + tech_list(world, left) + ".", "",
          f"Recherches infinies, non comptées ({len(infinite)}) : " + ", ".join(f"`{t}`" for t in infinite) + ".", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--difficulty", default="normal", choices=["normal", "hard", "extreme"])
    ap.add_argument("--dump")
    args = ap.parse_args()
    dump = args.dump or os.path.join(ROOT, ".test", f"data-raw-dump-{args.difficulty}.json")
    if not os.path.exists(dump):
        sys.exit(f"{dump} is missing: run tools\\test-load.ps1 -Difficulty {args.difficulty} first")
    with open(dump, encoding="utf-8") as f:
        data = json.load(f)
    world = World(data)
    rows, left, infinite = analyse(world)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, "nauvis-report.md")
    write_md(world, rows, left, infinite, dump, out)
    L = []
    main_table(L, rows)
    print("\n".join(L))
    print(f"Not reachable: {len(left)}, infinite: {len(infinite)}. Written {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
