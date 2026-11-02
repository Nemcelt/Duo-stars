"""Merges repeated [sections] in the locale files (Factorio rejects duplicates).

Keeps the order in which sections and keys first appear; a key defined twice
keeps its last value.

Usage: python tools/merge-locale.py
"""
import os

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def merge(path):
    sections = {}
    order = []
    current = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n")
            stripped = line.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                current = stripped[1:-1]
                if current not in sections:
                    sections[current] = {}
                    order.append(current)
            elif "=" in stripped and current is not None:
                key, value = stripped.split("=", 1)
                sections[current][key] = value
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for i, name in enumerate(order):
            if i:
                f.write("\n")
            f.write(f"[{name}]\n")
            for key, value in sections[name].items():
                f.write(f"{key}={value}\n")


for language in os.listdir(os.path.join(REPO, "locale")):
    folder = os.path.join(REPO, "locale", language)
    for file in os.listdir(folder):
        merge(os.path.join(folder, file))
