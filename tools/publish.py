"""Publishes the release zips and page texts on the Factorio mod portal.

For each mod: a new mod is created (init_publish), an existing one gets the
zip only if its version is not there yet (init_upload); then its page is
updated (description, category, tags, licence, links). With --images, the
pictures of docs/portal/images/ also go to its gallery.

The API key (factorio.com/profile, scopes ModPortal: Publish Mods, Upload Mods,
Edit Mods) is read from .env (FACTORIO_PORTAL_KEY=...), ignored by git; it is
never printed.

Usage:
  python tools/publish.py --dry-run          # what would be done, no key needed
  python tools/publish.py [--only duo-stars wax-o] [--images]

Order: the three graphics packs, then duo-stars-qol, duo-stars and wax-o. The
quality of life mod goes before duo-stars, which it requires, so that nobody
gets Duo Stars 0.18 (without merged chests nor repair turrets) while the mod
that keeps them is not there yet. Run tools/package.ps1 in the three
repositories before.
"""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
WAXO = ROOT.parent / "wax-o"
QOL = ROOT.parent / "duo-stars-qol"
API = "https://mods.factorio.com/api"
DUO_GITHUB = "https://github.com/Nemcelt/Duo-stars"
WAXO_GITHUB = "https://github.com/Nemcelt/wax-o"
QOL_GITHUB = "https://github.com/Nemcelt/duo-stars-qol"


def pack(name):
    packs = json.loads((ROOT / "tools" / "graphics-packs.json").read_text(encoding="utf-8-sig"))
    info = packs[name]
    return {
        "name": name,
        "zip": ROOT / "dist" / f"{name}_{info['version']}.zip",
        "description": f"{info['description']}\n\nGraphics only: it does nothing on its own. "
                       f"See [Duo Stars](https://mods.factorio.com/mod/duo-stars).",
        "category": "internal",
        "tags": [],
        "source_url": DUO_GITHUB,
        "homepage": DUO_GITHUB,
        "images": None,
    }


def mods():
    duo_version = json.loads((ROOT / "info.json").read_text(encoding="utf-8"))["version"]
    waxo_version = json.loads((WAXO / "info.json").read_text(encoding="utf-8"))["version"]
    qol_version = json.loads((QOL / "info.json").read_text(encoding="utf-8"))["version"]
    return [
        pack("duo-stars-buildings"),
        pack("duo-stars-vehicles"),
        pack("duo-stars-characters"),
        {
            "name": "duo-stars-qol",
            "zip": QOL / "dist" / f"duo-stars-qol_{qol_version}.zip",
            "description": (QOL / "docs" / "portal" / "description.md").read_text(encoding="utf-8"),
            "category": "tweaks",
            "tags": ["storage", "logistics", "mining"],
            "source_url": QOL_GITHUB,
            "homepage": QOL_GITHUB,
            "images": (QOL / "docs" / "portal" / "images", ["walk", "chests", "inserters", "repair", "drills"]),
        },
        {
            "name": "duo-stars",
            "zip": ROOT / "dist" / f"duo-stars_{duo_version}.zip",
            "description": (ROOT / "docs" / "portal" / "description.md").read_text(encoding="utf-8"),
            # Shown under the title; info.json's description and [mod-description] (en, fr) say the same.
            "summary": "A Space Age overhaul built for two players: six tiers for every building, new ores and alloys, "
                       "a moon to survey near each planet, and a Duo system that makes you stronger side by side.",
            "category": "overhaul",
            "tags": ["manufacturing", "combat", "enemies", "trains", "logistics", "armor"],
            "source_url": DUO_GITHUB,
            "homepage": DUO_GITHUB,
            "images": (ROOT / "docs" / "portal" / "images",
                       ["duo", "tiers", "petrochemistry", "moons", "trains", "enemies", "reactors", "defense", "projects"]),
        },
        {
            "name": "wax-o",
            "zip": WAXO / "dist" / f"wax-o_{waxo_version}.zip",
            "description": (WAXO / "docs" / "portal" / "description.md").read_text(encoding="utf-8"),
            "category": "content",
            "tags": ["environment", "manufacturing", "power"],
            "source_url": WAXO_GITHUB,
            "homepage": WAXO_GITHUB,
            "images": (WAXO / "docs" / "portal" / "images",
                       ["waxo", "magneta", "machines-waxo", "machines-magneta"]),
        },
    ]


def read_key():
    """The key from .env, whatever editor saved it (UTF-8 or UTF-16, quotes,
    spaces around =). Says what is wrong without ever printing the key."""
    env = ROOT / ".env"
    if not env.exists():
        sys.exit(f"No .env file at {env}.")
    raw = env.read_bytes()
    text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig", errors="replace")
    for line in text.splitlines():
        name, sep, value = line.partition("=")
        if sep and name.strip().lstrip("\ufeff") == "FACTORIO_PORTAL_KEY":
            key = value.strip().strip('"').strip("'").strip()
            if key:
                return key
            sys.exit(".env has FACTORIO_PORTAL_KEY but its value is empty: was the file saved?")
    sys.exit(f".env ({len(raw)} bytes) has no FACTORIO_PORTAL_KEY= line.")


def zip_version(path):
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith("/info.json") and n.count("/") == 1)
        return json.loads(z.read(name))["version"]


def portal_state(name):
    """None if the mod does not exist yet, else the list of its release versions."""
    # the short endpoint is cached for a while after an upload: /full is current
    r = requests.get(f"{API}/mods/{name}/full", timeout=30)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return [release["version"] for release in r.json().get("releases", [])]


class Portal:
    def __init__(self, key):
        self.headers = {"Authorization": f"Bearer {key}"}

    def call(self, path, data, files=None, url=None):
        r = requests.post(url or f"{API}/v2/mods/{path}", headers=self.headers, data=data, files=files, timeout=900)
        try:
            body = r.json()
        except ValueError:
            body = {"error": f"HTTP {r.status_code}", "message": r.text[:300]}
        if r.status_code >= 400 or "error" in body:
            raise RuntimeError(f"{path or 'upload'}: {body.get('error')} {body.get('message', '')}")
        return body

    def send_zip(self, path, mod, zip_path, extra=None):
        upload_url = self.call(path, {"mod": mod})["upload_url"]
        with open(zip_path, "rb") as f:
            return self.call(None, extra or {}, files={"file": (zip_path.name, f, "application/zip")}, url=upload_url)

    def add_images(self, mod, folder, names):
        ids = []
        for name in names:
            upload_url = self.call("images/add", {"mod": mod})["upload_url"]
            data = (folder / f"{name}.jpg").read_bytes()
            try:
                ids.append(self.call(None, {}, files={"image": (f"{name}.jpg", data, "image/jpeg")}, url=upload_url)["id"])
            except RuntimeError as error:
                if "already exists" not in str(error):
                    raise
                ids.append(hashlib.sha1(data).hexdigest())  # an unchanged picture: its id is its SHA-1
        self.call("images/edit", {"mod": mod, "images": ",".join(ids)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--images", action="store_true", help="also fill the gallery")
    args = parser.parse_args()

    todo = [m for m in mods() if not args.only or m["name"] in args.only]
    for mod in todo:
        if not mod["zip"].exists():
            sys.exit(f"Missing {mod['zip']}: run tools/package.ps1 first.")
    portal = None if args.dry_run else Portal(read_key())

    for mod in todo:
        name, version = mod["name"], zip_version(mod["zip"])
        releases = portal_state(name)
        details = {"description": mod["description"], "category": mod["category"], "license": "default_mit",
                   "source_url": mod["source_url"]}
        if releases is None:
            action = f"publish new mod {version}"
        elif version in releases:
            action = f"{version} already there, page only"
        else:
            action = f"upload {version} (portal has {', '.join(releases) or 'none'})"
        print(f"{name}: {action}")
        if args.dry_run:
            continue
        if releases is None:
            portal.send_zip("init_publish", name, mod["zip"], details)
        elif version not in releases:
            portal.send_zip("releases/init_upload", name, mod["zip"])
        edit = dict(details, mod=name, homepage=mod["homepage"])
        if mod.get("summary"):
            edit["summary"] = mod["summary"]
        if mod["tags"]:
            edit["tags"] = mod["tags"]
        portal.call("edit_details", edit)
        print(f"  page updated: https://mods.factorio.com/mod/{name}")
        if args.images and mod["images"]:
            portal.add_images(name, *mod["images"])
            print(f"  gallery: {len(mod['images'][1])} pictures")


if __name__ == "__main__":
    main()
