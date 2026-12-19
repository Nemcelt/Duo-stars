"""Makes the short trailer of Duo Stars (MP4, 1280x720, 30 fps).

Sources: the frames filmed in game by tools/showcase.ps1
(tools/build/showcase/video/<clip>/0001.png...), the portal pictures of
docs/portal/images/ and ..\\wax-o\\docs\\images\\planet-pair.png.
Output: tools/build/trailer/duo-stars-trailer.mp4.

Needs `pip install pillow imageio-ffmpeg` (a bundled ffmpeg).
Usage: python tools/make-trailer.py
"""
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FRAMES = ROOT / "tools" / "build" / "showcase" / "video"
DUO_IMAGES = ROOT / "docs" / "portal" / "images"
WAXO_PAIR = ROOT.parent / "wax-o" / "docs" / "images" / "planet-pair.png"
BUILD = ROOT / "tools" / "build" / "trailer"
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
W, H, FPS = 1280, 720, 30
TEXT = (255, 230, 192)

# (clip or picture, caption, seconds for a picture)
SEQUENCE = [
    ("card:title", None, 2.5),
    ("clip:duo", "Two players, two roles, one Duo aura", None),
    ("clip:tiers", "Six tiers for every building", None),
    ("clip:petrochemistry", "New ores, alloys and petrochemistry", None),
    ("clip:train", "Wagons take the colour of their cargo", None),
    ("still:moons", "A moon to survey near each planet", 3.0),
    ("clip:enemies", "Titans, raids and a Colossus", None),
    ("still:waxo", "First planet add-on: Waxo & Magneta", 3.0),
    ("card:end", None, 3.5),
]


def font(size):
    return ImageFont.truetype(FONT, size)


def caption(img, text):
    """A caption in the lower left, on a soft dark band."""
    img = img.convert("RGBA")
    band = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(band)
    for y in range(H - 140, H):
        draw.line([(0, y), (W, y)], fill=(8, 8, 10, int(190 * (y - (H - 140)) / 140)))
    img.alpha_composite(band)
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((50, H - 78), text, font=font(42), fill=(0, 0, 0, 220))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(3)))
    ImageDraw.Draw(img).text((48, H - 80), text, font=font(42), fill=TEXT)
    return img.convert("RGB")


def fit(path):
    """A picture scaled to cover 1280x720, centred."""
    img = Image.open(path).convert("RGB")
    scale = max(W / img.size[0], H / img.size[1])
    img = img.resize((round(img.size[0] * scale), round(img.size[1] * scale)), Image.LANCZOS)
    left, top = (img.size[0] - W) // 2, (img.size[1] - H) // 2
    return img.crop((left, top, left + W, top + H))


def letterbox(path):
    """A wide picture on a dark background, whole."""
    img = Image.open(path).convert("RGB")
    img.thumbnail((W - 80, H - 200), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), (20, 19, 22))
    canvas.paste(img, ((W - img.size[0]) // 2, (H - 120 - img.size[1]) // 2))
    return canvas


def title_card():
    """The opening: an in-game picture, darkened, with the title."""
    img = fit(ROOT / "tools" / "build" / "showcase" / "tiers.png").convert("RGBA")
    img.alpha_composite(Image.new("RGBA", (W, H), (10, 9, 12, 150)))
    for text, size, y, fill in (("DUO STARS", 130, 300, TEXT), ("A Space Age overhaul built for two players", 40, 410, (243, 217, 168))):
        shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).text((W // 2 + 3, y + 4), text, font=font(size), fill=(0, 0, 0, 230), anchor="mm")
        img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(4)))
        ImageDraw.Draw(img).text((W // 2, y), text, font=font(size), fill=fill, anchor="mm")
    return img.convert("RGB")


def end_card():
    canvas = Image.new("RGB", (W, H), (20, 19, 22))
    draw = ImageDraw.Draw(canvas)
    draw.text((W // 2, 250), "DUO STARS", font=font(110), fill=TEXT, anchor="mm")
    draw.text((W // 2, 345), "A Space Age overhaul built for two players", font=font(36), fill=(243, 217, 168), anchor="mm")
    draw.text((W // 2, 470), "mods.factorio.com/mod/duo-stars", font=font(40), fill=(255, 162, 0), anchor="mm")
    draw.text((W // 2, 530), "+ Waxo & Magneta  ·  mods.factorio.com/mod/wax-o", font=font(28), fill=TEXT, anchor="mm")
    draw.text((W // 2, 640), "Early development · feedback welcome", font=font(24), fill=(180, 170, 150), anchor="mm")
    return canvas


def run(args):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error"] + args, check=True)


def segment(index, kind, name, text, seconds):
    """Writes the frames of one segment into BUILD/seg_NN/ and encodes them."""
    folder = BUILD / f"seg_{index:02d}"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    if kind == "clip":
        frames = sorted((FRAMES / name).glob("*.png"))
        if not frames:
            print(f"  skip {name}: no frames")
            return None
        for i, frame in enumerate(frames, 1):
            img = Image.open(frame).convert("RGB").resize((W, H), Image.LANCZOS)
            (caption(img, text) if text else img).save(folder / f"{i:04d}.jpg", quality=92)
    else:
        if kind == "card":
            base = end_card() if name == "end" else title_card()
        elif name == "moons":
            base = letterbox(DUO_IMAGES / "moons.jpg")
        else:
            base = fit(WAXO_PAIR)
        count = round(seconds * FPS)
        for i in range(1, count + 1):
            # a slow push-in on pictures, still for cards
            zoom = 1.0 if kind == "card" else 1.0 + 0.06 * i / count
            img = base
            if zoom != 1.0:
                cw, ch = W / zoom, H / zoom
                box = ((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)
                img = base.resize((W, H), Image.LANCZOS, box=box)
            (caption(img, text) if text else img).save(folder / f"{i:04d}.jpg", quality=92)
    count = len(list(folder.glob("*.jpg")))
    duration = count / FPS
    fade = min(0.4, duration / 4)
    out = BUILD / f"seg_{index:02d}.mp4"
    run(["-framerate", str(FPS), "-i", str(folder / "%04d.jpg"),
         "-vf", f"fade=t=in:st=0:d={fade},fade=t=out:st={duration - fade:.3f}:d={fade},format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", "20", str(out)])
    print(f"  {kind}:{name}: {duration:.1f} s")
    return out


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    parts = []
    for index, (source, text, seconds) in enumerate(SEQUENCE):
        kind, name = source.split(":", 1)
        part = segment(index, kind, name, text, seconds)
        if part:
            parts.append(part)
    listing = BUILD / "parts.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    final = BUILD / "duo-stars-trailer.mp4"
    run(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(final)])
    print(f"{final} ({final.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
