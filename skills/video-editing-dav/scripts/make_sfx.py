#!/usr/bin/env python3
"""Make a basic set of sound effects when the user has none: whooshes, a riser, impacts, a neon buzz. Made here, so free to use.
  python3 make_sfx.py -o sfx          then: plan_edit.py ... --sfx sfx
Real recorded packs sound richer; use the user's own folder if there is one."""
import argparse, wave
from pathlib import Path
import numpy as np
SR = 48000

def band(n, centre, width, r, win=1024):
    """Noise whose pitch band moves over time. centre and width: functions of 0..1, in Hz and octaves."""
    hop = win // 4; w = np.hanning(win); x = r.normal(size=n + win); out = np.zeros(n + win); f = np.fft.rfftfreq(win, 1 / SR) + 1
    for i in range(0, n, hop): q = i / n; X = np.fft.rfft(x[i:i + win] * w); out[i:i + win] += np.fft.irfft(X * np.exp(-(np.log2(f / centre(q)) / width(q)) ** 2)) * w
    return out[:n] / (np.abs(out[:n]).max() + 1e-9)
def save(path, L, R=None, peak=.8):
    y = np.stack([L, L if R is None else R], 1); y = y / np.abs(y).max() * peak; f = int(.004 * SR); y[:f] *= np.linspace(0, 1, f)[:, None]; y[-f:] *= np.linspace(1, 0, f)[:, None]
    with wave.open(str(path), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("-o", "--out", default="sfx"); a = ap.parse_args(); O = Path(a.out); O.mkdir(parents=True, exist_ok=True); r = np.random.default_rng(11); t = lambda d: np.arange(int(d * SR)) / SR
    for k, (d, at, lo, hi, side) in enumerate([(.42, .55, 350, 3200, 1), (.36, .5, 500, 4500, -1), (.5, .6, 220, 2200, 1), (.3, .5, 800, 6000, -1)], 1):
        x = t(d) / d; e = np.where(x < at, (x / at) ** 2.6, np.exp(-(x - at) / .13)); y = band(len(x), lambda q: lo * (hi / lo) ** np.exp(-((q - at) / .28) ** 2), lambda q: 1.1, r) * e; p = np.clip(.5 + side * (x - at) * .9, .12, .88); save(O / f"whoosh_{k}.wav", y * np.cos(p * np.pi / 2), y * np.sin(p * np.pi / 2), .7)
    x = t(2.0) / 2.0; tone = sum(np.sin(2 * np.pi * np.cumsum(m * 150 * 2 ** (2.6 * x ** 1.6)) / SR) / m for m in (1, 2, 3)); save(O / "riser_1.wav", (band(len(x), lambda q: 400 * 14 ** q, lambda q: 1.3, r) * .8 + tone * .22) * (.03 + .97 * x ** 2.4), None, .7)
    for k, (f0, f1, d) in enumerate([(130, 38, 1.3), (95, 45, .8)], 1): x = t(d); y = np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-x / .05)) / SR) * np.exp(-x / (d * .28)) + band(len(x), lambda q: 900 * .15 ** q, lambda q: 1.6, r) * np.exp(-x / .06) * .8; save(O / f"impact_{k}.wav", np.tanh(y * 1.8), None, .85)
    x = t(.5); on = np.interp(x / .5, [0, .10, .13, .30, .33, .46, .50, .62, .66, 1], [0, 0, 1, .8, .05, .05, 1, .7, .5, .6]); save(O / "neon_buzz.wav", (np.sign(np.sin(2 * np.pi * 100 * x)) * .3 + np.sin(2 * np.pi * 200 * x) * .3 + r.normal(size=len(x)) * .12) * on * np.exp(-x / .5), None, .4)
    print(f"{O}: " + ", ".join(sorted(f.name for f in O.glob("*.wav"))))
