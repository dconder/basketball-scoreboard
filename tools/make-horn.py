#!/usr/bin/env python3
"""Build the scoreboard's arena-style horn from scratch (no recordings, nothing to license).

Usage:  python3 tools/make-horn.py          then:  python3 tools/embed-sounds.py
Writes sounds/end-of-period.wav (long blast) and sounds/substitution.wav (short blast).

The sound is a big electric arena horn: two low, buzzy tones a minor third apart, each
doubled and slightly detuned for thickness, driven into soft distortion for the growl,
switching on and off instantly, with no fade or echo tail. Tweak the numbers below to taste.
"""
import math, random, struct, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RATE = 44100

TONES_HZ = (233.0, 277.0)   # the two horn notes (about B-flat and C-sharp: harsh, not musical)
DETUNE_CENTS = 9            # each note is doubled this far sharp/flat: thicker, more "blare"
BRIGHTNESS = 0.75           # harmonic falloff: lower = brighter/harsher (1.0 = plain sawtooth)
TOP_HZ = 9000               # highest harmonic kept
DRIVE = 2.2                 # soft distortion: higher = more growl
ATTACK_S, RELEASE_S = 0.003, 0.003  # instant on/off (3 ms just avoids a click)
ROOM_MIX = 0.0              # echo of a gym/arena (0 = none, so the horn stops dead)
LENGTHS = {"end-of-period.wav": 2.0, "substitution.wav": 1.0}


def wavetable(f, size=4096):
    """One cycle of a band-limited buzzy wave with odd harmonics a bit louder (reedy, nasal)."""
    n_max = int(TOP_HZ // f)
    table = [0.0] * size
    for n in range(1, n_max + 1):
        amp = (1.4 if n % 2 else 1.0) / n ** BRIGHTNESS
        ph = random.random() * 2 * math.pi
        for i in range(size):
            table[i] += amp * math.sin(2 * math.pi * n * i / size + ph)
    peak = max(abs(x) for x in table)
    return [x / peak for x in table]


def horn(seconds):
    random.seed(7)  # same horn every time
    n = int(seconds * RATE)
    voices = []
    for f in TONES_HZ:
        for cents in (-DETUNE_CENTS, DETUNE_CENTS):
            fv = f * 2 ** (cents / 1200)
            voices.append((wavetable(fv), fv, random.random()))
    out = [0.0] * n
    for table, fv, phase in voices:
        size, step = len(table), fv / RATE
        for i in range(n):
            p = (phase + i * step) % 1.0 * size
            j = int(p); fr = p - j
            out[i] += table[j] + (table[(j + 1) % size] - table[j]) * fr
    a, r = int(ATTACK_S * RATE), int(RELEASE_S * RATE)
    for i in range(n):
        env = min(1.0, i / a) * min(1.0, (n - i) / r)
        flutter = 1 + 0.03 * math.sin(2 * math.pi * 31 * i / RATE)  # slight mechanical buzz
        out[i] = math.tanh(DRIVE * out[i] / len(voices) * flutter) * env
    # Room: a few feedback echoes, then let the tail ring out.
    tail = int(0.9 * RATE) if ROOM_MIX else 0
    out += [0.0] * tail
    wet = [0.0] * len(out)
    for d_ms, g in ((29.7, 0.55), (37.1, 0.5), (41.1, 0.47), (43.7, 0.45)):
        d, buf = int(d_ms * RATE / 1000), [0.0] * len(out)
        for i in range(len(out)):
            buf[i] = out[i] + (g * buf[i - d] if i >= d else 0.0)
        for i in range(len(out)):
            wet[i] += buf[i] / 4
    mixed = [(1 - ROOM_MIX) * x + ROOM_MIX * w for x, w in zip(out, wet)]
    # Gentle high cut so it is loud but not piercing on a small PA.
    y, lp = 0.0, 0.55
    for i in range(len(mixed)):
        y += lp * (mixed[i] - y); mixed[i] = y
    peak = max(abs(x) for x in mixed)
    return [x / peak * 0.89 for x in mixed]  # about -1 dBFS


for name, secs in LENGTHS.items():
    samples = horn(secs)
    with wave.open(str(ROOT / "sounds" / name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(struct.pack(f"<{len(samples)}h", *(int(s * 32767) for s in samples)))
    print(f"sounds/{name}: {len(samples) / RATE:.2f}s")
