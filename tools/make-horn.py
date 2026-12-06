#!/usr/bin/env python3
"""Build the scoreboard's sounds from scratch (no recordings, nothing to license).

Usage:  python3 tools/make-horn.py          then:  python3 tools/embed-sounds.py
Writes sounds/end-of-period.wav (classic scoreboard buzzer) and sounds/substitution.wav
(arena horn, also used by the hold-to-sound HORN button).

The end-of-period buzzer is a classic scoreboard buzzer: a hollow, near-square buzz with
some rasp and the chatter of a vibrating armature (alternate cycles slightly uneven).

The substitution sound is a big electric arena horn: two low, buzzy tones a minor third apart, each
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
HORN_SECONDS = 1.0

BUZZ_HZ = 140.0             # classic buzzer pitch
BUZZ_DUTY = 0.4             # pulse width: 0.5 = square (hollow, classic); lower = thinner, raspier
BUZZ_TOP_HZ = 6000          # highest harmonic kept: lower = smoother, higher = harsher
BUZZ_RATTLE = 0.05          # random cycle-to-cycle loudness wobble (the "rattle"); 0.1 = very raspy
BUZZ_CHATTER = 0.07         # every other cycle louder/softer: a mechanical armature's chatter
BUZZ_HISS = 0.012           # contact noise; 0.04 = very raspy
BUZZ_DRIVE = 1.45
BUZZ_SECONDS = 2.0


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


def buzzer(seconds):
    random.seed(11)
    size, n_max = 4096, int(BUZZ_TOP_HZ // BUZZ_HZ)
    table = [0.0] * size
    for k in range(1, n_max + 1):  # band-limited pulse wave
        amp = math.sin(math.pi * k * BUZZ_DUTY) / k
        for i in range(size):
            table[i] += amp * math.cos(2 * math.pi * k * i / size)
    mean = sum(table) / size
    peak = max(abs(x - mean) for x in table)
    table = [(x - mean) / peak for x in table]
    n, step = int(seconds * RATE), BUZZ_HZ / RATE
    rattle = [1 + BUZZ_RATTLE * (2 * random.random() - 1) for _ in range(int(seconds * BUZZ_HZ) + 2)]
    a, r = int(ATTACK_S * RATE), int(RELEASE_S * RATE)
    out = []
    for i in range(n):
        ph = i * step; cyc = int(ph); p = (ph - cyc) * size; j = int(p); fr = p - j
        x = table[j] + (table[(j + 1) % size] - table[j]) * fr
        x *= rattle[cyc] * (1 + (BUZZ_CHATTER if cyc % 2 else -BUZZ_CHATTER)) * (1 + 0.03 * math.sin(2 * math.pi * 7.5 * i / RATE))  # mechanical chatter and wobble
        x += BUZZ_HISS * (2 * random.random() - 1)  # contact hiss
        env = min(1.0, i / a) * min(1.0, (n - i) / r)
        out.append(math.tanh(BUZZ_DRIVE * x) * env)
    y, lp = 0.0, 0.58
    for i in range(n):
        y += lp * (out[i] - y); out[i] = y
    peak = max(abs(x) for x in out)
    return [x / peak * 0.89 for x in out]


for name, make in (("end-of-period.wav", lambda: buzzer(BUZZ_SECONDS)), ("substitution.wav", lambda: horn(HORN_SECONDS))):
    samples = make()
    with wave.open(str(ROOT / "sounds" / name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(struct.pack(f"<{len(samples)}h", *(int(s * 32767) for s in samples)))
    print(f"sounds/{name}: {len(samples) / RATE:.2f}s")
