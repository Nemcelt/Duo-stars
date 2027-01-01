"""Sounds of the Maglev and of the moons (sound/maglev, sound/<moon>), made from scratch: no sample.

    python tools/make-sounds.py            # every sound
    python tools/make-sounds.py drive      # only the names given

The mood of the Maglev is "Breath", chosen by the owner: soft air, hardly a tone, nothing
above 2 kHz, and no start nor stop sound (the ones tried were too loud).

Needs numpy and imageio_ffmpeg (its ffmpeg encodes the Ogg Vorbis files).

The loops are periodic by construction (whole numbers of cycles, noise drawn
in the frequency domain), so they join without a click. How loud and how fast
each one plays in game: prototypes/maglev-sounds.lua, prototypes/satellite-economy/<moon>-look.lua.
"""

import pathlib
import subprocess
import sys

import imageio_ffmpeg
import numpy as np

RATE = 44100
OUT = pathlib.Path(__file__).resolve().parent.parent / "sound"


def clock(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def tone(t, hz, phase=0.0):
    """A sine that closes on itself over the length of t."""
    length = len(t) / RATE
    return np.sin(2 * np.pi * round(hz * length) / length * t + phase)


def hum(t, hz, harmonics, slope, phase=0.0):
    return sum(tone(t, hz * h, phase * h + h * h) / h ** slope for h in range(1, harmonics + 1))


def swell(t, cycles, depth, phase=0.0):
    """Slow variation between 1 - depth and 1, `cycles` times over the loop."""
    return 1 - depth * (0.5 + 0.5 * np.sin(2 * np.pi * cycles * t / (len(t) / RATE) + phase))


def noise(t, bands, seed):
    """Periodic noise; bands = (centre in Hz, width in octaves, gain)."""
    rng = np.random.default_rng(seed)
    freqs = np.fft.rfftfreq(len(t), 1 / RATE)
    octaves = np.log2(np.maximum(freqs, 1.0))
    shape = sum(gain * np.exp(-0.5 * ((octaves - np.log2(hz)) / width) ** 2) for hz, width, gain in bands)
    shape = shape / np.sqrt(np.maximum(freqs, 20.0))
    spectrum = shape * np.exp(2j * np.pi * rng.random(len(freqs)))
    spectrum[freqs < 25] = 0
    wave = np.fft.irfft(spectrum, len(t))
    return wave / np.sqrt(np.mean(wave ** 2))


def envelope(t, attack, release):
    return np.minimum(1, t / attack) * np.clip((t[-1] - t) / release, 0, 1) ** 1.5


def crackle(t, per_second, seed, decay=0.004, hz=4200):
    """Electric snaps: random impulses, each a short burst of bright noise (around `hz`)."""
    rng = np.random.default_rng(seed)
    hits = np.where(rng.random(len(t)) < per_second / RATE, rng.uniform(0.3, 1.0, len(t)), 0.0)
    tail = np.exp(-np.arange(int(decay * 8 * RATE)) / (decay * RATE))
    level = np.fft.irfft(np.fft.rfft(hits) * np.fft.rfft(tail, len(t)), len(t))  # wraps around: still a loop
    return level * noise(t, [(hz, 0.8, 1)], seed + 1)


def stereo(make):
    """make(side) for the left (0) and right (1) ears."""
    return np.stack([make(0), make(1)], axis=1)


# --- The train ----------------------------------------------------------------


def pad(t, partials, side, drift=0.34):
    """Pure tones (Hz, level), each doubled a hair apart, breathing in turn."""
    out = 0
    for k, (hz, level) in enumerate(partials):
        spread = drift * (1 + k % 2)
        out = out + level * swell(t, 1 + k % 3, 0.45, 1.7 * k + side) * (
            tone(t, hz, 0.9 * k) + 0.7 * tone(t, hz + spread, 2.1 * k + 1.3 * side))
    return out


def bell(t, rise, fall):
    """A smooth swell and a long, soft tail: no edge anywhere."""
    up = 0.5 - 0.5 * np.cos(np.pi * np.clip(t / rise, 0, 1))
    down = np.exp(-np.maximum(t - rise, 0) / fall)
    return up * down * (0.5 + 0.5 * np.cos(np.pi * np.clip((t - t[-1] + 0.5) / 0.5, 0, 1)))


def drive():
    """Soft air over a low, quiet chord, as it sounds standing on its magnets:
    the game plays it faster and louder with the speed."""
    t = clock(8)
    return stereo(lambda side: noise(t, [(208, 0.55, 1), (496, 0.5, 0.35)], 220 + side) * swell(t, 3, 0.25, side)
                  + pad(t, [(78.4, 0.5), (156.8, 0.28), (313.6, 0.08)], side, 0.27))


def rush(seed):
    """The breath left at one point of the track by a train at full speed: it
    swells, darkens as the train goes by and trails away."""
    t = clock(1.8)
    high = 1 / (1 + np.exp((t - 0.32) / 0.10))
    return stereo(lambda side: bell(t, 0.30, 0.36) * (
        high * noise(t, [(640, 0.7, 1)], 240 + 4 * seed + side)
        + (1 - high) * noise(t, [(300, 0.7, 1)], 242 + 4 * seed + side)))


# --- The charging post --------------------------------------------------------


def arc(seed):
    """One second of the arc that charges a train standing by the post."""
    t = clock(1.05)
    buzz = np.maximum(0, np.sin(2 * np.pi * 100 * t)) ** 3
    body = noise(t, [(1500, 1.0, 1), (420, 0.6, 0.6)], 70 + seed)
    snaps = crackle(t, 55, 80 + 2 * seed)
    return envelope(t, 0.02, 0.35) * (0.5 * buzz * body + 0.9 * snaps + 0.25 * hum(t, 100, 4, 1.0))


def charger():
    """A battery filling in the post."""
    t = clock(5)
    return (0.6 * hum(t, 100, 6, 1.2) * swell(t, 5, 0.25)
            + 0.07 * tone(t, 1400) * swell(t, 10, 0.9)
            + 0.05 * tone(t, 2100) * swell(t, 15, 0.9, 1)
            + 0.35 * crackle(t, 7, 90)
            + 0.08 * noise(t, [(600, 0.8, 1)], 95))


# --- Cendre: thick, slow, warm. As soft as the train: nothing sharp. ------------


def bubbles(t, per_second, seed, low=70, high=190):
    """Thick bubbles that swell and burst: low notes that rise a little, rounded at both ends. Wraps around."""
    rng = np.random.default_rng(seed)
    out = np.zeros(len(t))
    for _ in range(int(per_second * len(t) / RATE)):
        length = rng.uniform(0.10, 0.28)
        x = np.arange(int(length * RATE)) / (length * RATE)
        hz = rng.uniform(low, high)
        blip = np.sin(2 * np.pi * hz * length * (x + 0.35 * x ** 2)) * np.sin(np.pi * x ** 0.6) ** 2 * rng.uniform(0.3, 1)
        at = (int(rng.integers(len(t))) + np.arange(len(x))) % len(t)
        out[at] += blip
    return out


def simmer():
    """The crucible at work: melt that simmers, and the metal running in the mould."""
    t = clock(8)
    return stereo(lambda side: 0.55 * noise(t, [(95, 0.5, 1), (240, 0.6, 0.35)], 300 + side) * swell(t, 3, 0.3, side)
                  + 0.16 * noise(t, [(900, 0.5, 1)], 304 + side) * swell(t, 5, 0.6, 1 + side)
                  + 0.9 * bubbles(t, 5, 310))


def fire():
    """The ember hearth: a low fire that crackles far away."""
    t = clock(8)
    return stereo(lambda side: 0.7 * noise(t, [(130, 0.6, 1), (420, 0.7, 0.45)], 320 + side) * swell(t, 7, 0.35, side) * swell(t, 4, 0.2, 2)
                  + 0.35 * crackle(t, 5, 324, 0.008, 1300))


def vent(seed):
    """A vent that bubbles once: played now and then to whoever stands near."""
    t = clock(3.2)
    return bell(t, 0.8, 1.1) * (0.35 * noise(t, [(180, 0.7, 1), (620, 0.6, 0.3)], 330 + seed)) + bell(t, 0.5, 1.6) * 0.9 * bubbles(t, 4, 340 + seed, 60, 150)


def thump(t, at, hz, length):
    """A dull knock at the second `at`, heard from inside."""
    u = np.clip(t - at, 0, None)
    return np.sin(2 * np.pi * (hz * u + 7 * (1 - np.exp(-u * 18)) / 18)) * (1 - np.exp(-u * 90)) * np.exp(-u / length)


def heart():
    """The vat at work: a heart far down, and the bile that stirs. Every 1.6 s: lub, dub."""
    t = clock(8)
    wrapped = lambda at, hz, length: thump(t, at, hz, length) + thump(t + 8, at, hz, length)
    beat = sum(wrapped(1.6 * k + 0.1, 46, 0.10) + 0.7 * wrapped(1.6 * k + 0.42, 58, 0.07) for k in range(5))
    return stereo(lambda side: 1.1 * beat + 0.10 * noise(t, [(210, 0.5, 1)], 350 + side) * swell(t, 5, 0.5, side) + 0.45 * bubbles(t, 2, 352))


def belch():
    """The spore burner: gas that burns low, and now and then a bubble of the stomach."""
    t = clock(8)
    return stereo(lambda side: 0.6 * noise(t, [(150, 0.6, 1), (520, 0.8, 0.3)], 360 + side) * swell(t, 6, 0.3, side) * swell(t, 3, 0.25, 1)
                  + 0.6 * bubbles(t, 1.2, 364, 50, 110))


def gurgle(seed):
    """A boil that settles: a few thick bubbles."""
    t = clock(3.4)
    return bell(t, 0.5, 1.8) * (bubbles(t, 3, 370 + seed, 45, 120) + 0.12 * noise(t, [(320, 0.4, 1)], 374 + seed))


def breath(seed):
    """A mouth in the ground: it draws in, then lets go."""
    t = clock(5)
    inward, outward = np.sin(np.pi * np.clip((t - 0.3) / 1.7, 0, 1)) ** 2, np.sin(np.pi * np.clip((t - 2.3) / 2.5, 0, 1)) ** 2
    return 0.55 * inward * noise(t, [(560, 0.45, 1)], 380 + seed) + outward * noise(t, [(250, 0.5, 1), (480, 0.5, 0.25)], 384 + seed)


# name: (wave, loudness in dB RMS). The game's own train loops sit near -19 dB.

# --- Ion: a far storm. Electric, but rounded: no snap stands out. ---------------


def coil():
    """The ion coil at work: a low hum that turns from one charge to the other, and arcs behind glass."""
    t = clock(8)
    return stereo(lambda side: 0.55 * hum(t, 75, 4, 1.5) * swell(t, 4, 0.35, side * 1.2)
                  + 0.30 * noise(t, [(330, 0.5, 1), (900, 0.5, 0.25)], 500 + side) * swell(t, 6, 0.55, 2 * side)
                  + 0.30 * crackle(t, 4, 504 + side, 0.010, 1100))


def dynamo():
    """The globe of the ion dynamo: a soft chord that breathes, and threads on its glass."""
    t = clock(8)
    return stereo(lambda side: pad(t, [(98.0, 0.5), (147.0, 0.25), (294.0, 0.08)], side, 0.25)
                  + 0.30 * noise(t, [(260, 0.6, 1)], 510 + side) * swell(t, 5, 0.5, side)
                  + 0.22 * crackle(t, 5, 514 + side, 0.008, 1300))


def crackles(seed):
    """An arc between two branches, heard from a few steps."""
    t = clock(1.6)
    return stereo(lambda side: bell(t, 0.18, 0.35) * (0.8 * crackle(t, 26, 520 + 4 * seed, 0.007, 1500 - 180 * seed)
                                                      + 0.35 * noise(t, [(520, 0.6, 1)], 522 + 4 * seed + side)))


def hover(seed):
    """A ball of lightning that hums over its nest."""
    t = clock(3.2)
    hz = (110.0, 123.5)[seed]
    return stereo(lambda side: bell(t, 1.0, 0.9) * (pad(t, [(hz, 0.5), (hz * 1.5, 0.22), (hz * 3, 0.06)], side, 0.5)
                                                    + 0.25 * noise(t, [(420, 0.5, 1)], 540 + 4 * seed + side)))


def thunder(seed):
    """Thunder behind the horizon: three rolls that darken, no crack."""
    t = clock(5)
    rng = np.random.default_rng(550 + seed)
    level = sum(rng.uniform(0.5, 1) * np.exp(-0.5 * ((t - at) / width) ** 2)
                for at, width in zip((0.9, 1.7 + 0.5 * rng.random(), 2.8 + 0.5 * rng.random()), (0.35, 0.45, 0.6)))
    return stereo(lambda side: bell(t, 0.7, 2.2) * level * noise(t, [(62, 0.6, 1), (140, 0.7, 0.45)], 560 + 4 * seed + side))


# name: (wave, loudness in dB RMS). The game's own train loops sit near -19 dB.
SOUNDS = {
    "drive": (drive, -22),
    "rush-1": (lambda: rush(0), -23),
    "rush-2": (lambda: rush(1), -23),
    "rush-3": (lambda: rush(2), -23),
    "arc-1": (lambda: arc(0), -23),
    "arc-2": (lambda: arc(1), -23),
    "arc-3": (lambda: arc(2), -23),
    "charger": (charger, -23),
    "cendre/simmer": (simmer, -23),
    "cendre/fire": (fire, -24),
    "cendre/vent-1": (lambda: vent(0), -25),
    "cendre/vent-2": (lambda: vent(1), -25),
    "cendre/vent-3": (lambda: vent(2), -25),
    "ion/coil": (coil, -25),
    "ion/dynamo": (dynamo, -26),
    "ion/crackle-1": (lambda: crackles(0), -28),
    "ion/crackle-2": (lambda: crackles(1), -28),
    "ion/crackle-3": (lambda: crackles(2), -28),
    "ion/hover-1": (lambda: hover(0), -28),
    "ion/hover-2": (lambda: hover(1), -28),
    "ion/thunder-1": (lambda: thunder(0), -26),
    "ion/thunder-2": (lambda: thunder(1), -26),
    "ion/thunder-3": (lambda: thunder(2), -26),
    "muta/heart": (heart, -24),
    "muta/belch": (belch, -25),
    "muta/gurgle-1": (lambda: gurgle(0), -26),
    "muta/gurgle-2": (lambda: gurgle(1), -26),
    "muta/gurgle-3": (lambda: gurgle(2), -26),
    "muta/breath-1": (lambda: breath(0), -27),
    "muta/breath-2": (lambda: breath(1), -27),
}
PEAK = 0.7  # about -3 dB: the encoder may overshoot


def save(name):
    make, loudness = SOUNDS[name]
    wave = make()
    if wave.ndim == 1:
        wave = wave[:, None]
    wave = wave - wave.mean(axis=0)
    wave *= 10 ** (loudness / 20) / np.sqrt(np.mean(wave ** 2))
    peak = np.abs(wave).max()
    if peak > PEAK:  # soft knee on the few samples above, the loudness stays
        knee = 0.6 * PEAK
        over = np.abs(wave) > knee
        wave[over] = np.sign(wave[over]) * (knee + (PEAK - knee) * np.tanh((np.abs(wave[over]) - knee) / (PEAK - knee)))
    path = OUT / f"{name if '/' in name else 'maglev/' + name}.ogg"
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE),
                    "-ac", str(wave.shape[1]), "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact",
                    "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "5", str(path)],
                   input=wave.astype("<f4").tobytes(), check=True)
    print(f"{path.name}: {len(wave) / RATE:.2f} s, {path.stat().st_size / 1024:.0f} KB, peak before the knee {peak:.2f}")


if __name__ == "__main__":
    for name in sys.argv[1:] or SOUNDS:
        save(name)
