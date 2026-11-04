"""Checks that every Duo Stars prototype has a name in English and French.

Reads .test/data-raw-dump-normal.json (written by tools/test-load.ps1) and the
locale files. Prototypes with an explicit localised_name are skipped.

Usage: python tools/check-locale.py
"""
import configparser
import json
import os
import re
import sys

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LANGUAGES = ["en", "fr"]

ITEM_TYPES = {"item", "ammo", "capsule", "gun", "item-with-entity-data", "module", "rail-planner",
              "repair-tool", "tool", "armor"}
SECTION_BY_TYPE = {
    "fluid": "fluid-name",
    "technology": "technology-name",
    "planet": "space-location-name",
    "space-location": "space-location-name",
    "surface-property": "surface-property-name",
    "custom-input": "controls",
    "autoplace-control": None,  # localised_name set in code
    "recipe": None,             # named after their product
    "tile": "tile-name",
    "space-connection": None,   # named automatically by the game
}
EQUIPMENT_SUFFIX = "-equipment"


def load_locale(language):
    keys = set()
    folder = os.path.join(REPO, "locale", language)
    for file in os.listdir(folder):
        section = None
        with open(os.path.join(folder, file), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("[") and line.endswith("]"):
                    section = line[1:-1]
                elif "=" in line and section:
                    keys.add(f"{section}.{line.split('=', 1)[0]}")
    return keys


def section_for(proto_type, proto):
    if proto_type in SECTION_BY_TYPE:
        return SECTION_BY_TYPE[proto_type]
    if proto_type in ITEM_TYPES:
        return "item-name"
    if proto_type.endswith(EQUIPMENT_SUFFIX):
        return "equipment-name"
    if "max_health" in proto or proto_type in ("resource", "character", "projectile", "beam", "explosion"):
        return "entity-name"
    return None


def main():
    dump_path = os.path.join(REPO, ".test", "data-raw-dump-normal.json")
    if not os.path.exists(dump_path):
        sys.exit("Run tools/test-load.ps1 first.")
    with open(dump_path, encoding="utf-8") as f:
        data = json.load(f)
    locales = {language: load_locale(language) for language in LANGUAGES}

    missing = []
    for proto_type, protos in data.items():
        for name, proto in protos.items():
            if not name.startswith("duo-stars-") or "localised_name" in proto:
                continue
            # Hidden surface properties still show in recipe tooltips (surface conditions).
            if proto.get("hidden") and proto_type != "surface-property":
                continue
            section = section_for(proto_type, proto)
            if not section:
                continue
            # Factorio names "x-1", "x-2"... technologies with the key "x".
            key_name = re.sub(r"-\d+$", "", name) if proto_type == "technology" else name
            wanted = [f"{section}.{key_name}"]
            if proto_type == "surface-property":
                wanted.append(f"surface-property-unit.{key_name}")
            for key in wanted:
                for language, keys in locales.items():
                    if key not in keys:
                        missing.append(f"{language}: {key}")

    for line in sorted(set(missing)):
        print("MISSING " + line)
    print(f"{len(set(missing))} missing locale entries")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
