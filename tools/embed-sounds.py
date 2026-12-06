#!/usr/bin/env python3
"""Embed the horn WAVs from sounds/ into index.html so the scoreboard is one offline file.

Usage:  python3 tools/embed-sounds.py
Swap in different horns by replacing sounds/end-of-period.wav or sounds/substitution.wav
(16-bit PCM WAV) and running this again. Each file is mixed to mono and its silent tail trimmed.
"""
import base64, io, math, re, struct, sys, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "index.html"
SILENCE_DB = -60  # trailing audio quieter than this is cut


def prepare(path: Path) -> bytes:
    with wave.open(str(path)) as w:
        ch, width, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        if width != 2:
            sys.exit(f"{path.name}: needs 16-bit PCM WAV")
        raw = struct.unpack(f"<{n * ch}h", w.readframes(n))
    mono = [sum(raw[i:i + ch]) // ch for i in range(0, len(raw), ch)]
    # Trim the silent tail (keeps a natural decay), plus 50 ms of padding.
    limit = 32768 * 10 ** (SILENCE_DB / 20)
    end = len(mono)
    while end > 0 and abs(mono[end - 1]) < limit:
        end -= 1
    end = min(len(mono), end + rate // 20)
    mono = mono[:end]
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(rate)
        out.writeframes(struct.pack(f"<{len(mono)}h", *mono))
    print(f"{path.name}: {len(mono) / rate:.2f}s mono, {len(buf.getvalue()) // 1024} KB")
    return buf.getvalue()


html = HTML.read_text(encoding="utf-8")
for name in ("end-of-period.wav", "substitution.wav"):
    data = base64.b64encode(prepare(ROOT / "sounds" / name)).decode()
    pattern = re.compile(r'= "[^"]*"; // @embed ' + re.escape(name))
    if not pattern.search(html):
        sys.exit(f"marker for {name} not found in index.html")
    html = pattern.sub(lambda m: f'= "data:audio/wav;base64,{data}"; // @embed {name}', html)
HTML.write_text(html, encoding="utf-8")
print(f"index.html updated ({HTML.stat().st_size // 1024} KB)")
