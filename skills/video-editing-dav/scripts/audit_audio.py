#!/usr/bin/env python3
"""Audit a music track before cutting to it. Needs numpy + ffmpeg only.

  python3 audit_audio.py SONG_OR_VIDEO -o audit.json [--click click.wav] [--bpm 99]

Writes tempo, beat grid, bar starts, energy sections, drops, loudness and problems.
--click writes the song with a tick on every beat (higher tick = bar start) so a human
can confirm the grid by ear. --bpm forces a tempo when the automatic one is wrong.
"""
import argparse, json, re, subprocess, sys
import numpy as np
SR, HOP, WIN = 22050, 220, 1024          # 220 samples = about 10 ms per frame

def load(path, sr=SR):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr),
                        "-f", "f32le", "-"], capture_output=True)
    y = np.frombuffer(p.stdout, np.float32)
    if len(y) < sr // 20:
        sys.exit(f"No usable audio in {path}: {p.stderr.decode()[-300:]}")
    return y

def onset_env(y):
    pad = np.pad(y, (WIN // 2, WIN))
    n = 1 + len(y) // HOP
    win = np.hanning(WIN)
    S = np.empty((n, WIN // 2 + 1), np.float32)
    for i in range(0, n, 4000):
        j = min(n, i + 4000)
        idx = np.arange(i, j)[:, None] * HOP + np.arange(WIN)
        S[i:j] = np.abs(np.fft.rfft(pad[idx] * win, axis=1))
    edges = np.unique(np.geomspace(1, WIN // 2, 41).astype(int))
    B = np.stack([S[:, a:b].mean(1) for a, b in zip(edges[:-1], edges[1:])], 1)
    L = np.log1p(100 * B / (B.max() + 1e-9))
    d = np.maximum(0, L[2:] - L[:-2])
    flux = np.pad(d.mean(1), (1, 1))      # centred difference: peak sits on the attack
    k = SR // HOP
    flux = np.maximum(0, flux - np.convolve(flux, np.ones(k) / k, "same"))
    hz = np.fft.rfftfreq(WIN, 1 / SR)
    low = np.pad(np.maximum(0, np.diff(np.log1p(S[:, hz < 150].mean(1)))), (1, 0))
    return flux / (flux.std() + 1e-9), low

def tempo(env, forced=None):
    fps = SR / HOP
    if forced: return forced, 1.0
    e = env - env.mean()
    n = len(e); F = np.fft.rfft(e, 2 * n)
    ac = np.fft.irfft(np.abs(F) ** 2)[:n] / np.arange(n, 0, -1)
    ac /= ac[0] + 1e-9
    bpms = np.arange(60, 190, 0.25)
    at = lambda lag: np.interp(lag, np.arange(n), ac, right=0)
    lag = 60 * fps / bpms
    s = (at(lag) + .5 * at(2 * lag) + .25 * at(4 * lag)) * np.exp(-.5 * (np.log2(bpms / 115) / .7) ** 2)
    i = int(s.argmax())
    return float(bpms[i]), float(max(0, at(lag[i])))

def beats_dp(env, bpm):
    period = 60 * SR / HOP / bpm
    g = np.exp(-.5 * (np.arange(-8, 9) / 2) ** 2)
    loc = np.convolve(env, g / g.sum(), "same")
    lo, hi = int(period * .6), int(period * 1.6)
    lags = np.arange(lo, hi + 1)
    pen = -100 * np.log(lags / period) ** 2
    C = loc.copy(); back = np.full(len(loc), -1)
    for t in range(hi, len(loc)):
        s = C[t - lags] + pen; j = int(s.argmax())
        if s[j] > 0: C[t] = loc[t] + s[j]; back[t] = t - lags[j]
    t = int(len(C) - period + C[-int(period):].argmax()) if len(C) > period else int(C.argmax())
    out = []
    while t >= 0: out.append(t); t = back[t]
    b = np.array(out[::-1], float)
    # Extend to the start of the track, then drop anything negative.
    while len(b) and b[0] - period >= 0: b = np.insert(b, 0, b[0] - period)
    return b * HOP / SR + .012          # the frame window sees an attack ~12 ms early (measured on click tracks)

def loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
                        "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    f = lambda p: (lambda m: float(m.group(1)) if m else None)(re.search(p, tail))
    return {"integrated_lufs": f(r"I:\s+(-?[\d.]+) LUFS"), "range_lu": f(r"LRA:\s+(-?[\d.]+) LU"),
            "true_peak_db": f(r"Peak:\s+(-?[\d.]+) dBFS")}

def audit(path, bpm=None):
    y = load(path); dur = len(y) / SR
    env, low = onset_env(y)
    issues = []
    if np.abs(y).max() < 1e-3: sys.exit("Track is silent.")
    if dur < 3: sys.exit("Track is under 3 s; too short to find a beat.")
    t, conf = tempo(env, bpm)
    b = beats_dp(env, t); b = b[b < dur]
    if len(b) < 3: sys.exit("No beat found. Pass --bpm, or place cuts by hand on the hits.")
    bpm_real = 60 / float(np.median(np.diff(b)))
    # Bar start: the 1-in-4 phase with most bass attack.
    idx = np.minimum((b * SR / HOP).astype(int), len(env) - 1)
    acc = np.array([low[max(0, i - 4):i + 5].max(initial=0) * 2 / (low.max() + 1e-9)
                    + env[max(0, i - 4):i + 5].max(initial=0) / env.max() for i in idx])
    phase = int(np.argmax([acc[p::4].mean() for p in range(min(4, len(b)))]))
    # Energy per beat, 0..1 relative to this song.
    ends = np.append(b[1:], min(dur, b[-1] + 60 / bpm_real))
    rms = np.array([np.sqrt(np.mean(y[int(s * SR):max(int(e * SR), int(s * SR) + 1)] ** 2) + 1e-12)
                    for s, e in zip(b, ends)])
    db = 20 * np.log10(rms); lo_, hi_ = np.percentile(db, [5, 95])
    en = np.clip((db - lo_) / max(hi_ - lo_, 3), 0, 1)
    sm = np.convolve(np.pad(en, 2, "edge"), np.ones(5) / 5, "valid")
    lab = np.where(sm > .66, "high", np.where(sm > .33, "mid", "low"))
    sections, s0 = [], 0
    for i in range(1, len(b) + 1):
        if i == len(b) or (lab[i] != lab[s0] and i - s0 >= 4):
            sections.append({"start": round(float(b[s0]), 3), "end": round(float(ends[i - 1]), 3),
                             "energy": str(lab[s0])}); s0 = i
    # Drop: a beat where the next 4 beats are clearly louder than the previous 4.
    jump = np.array([db[i:i + 4].mean() - db[max(0, i - 4):i].mean() if 2 <= i <= len(b) - 2 else 0
                     for i in range(len(b))])
    drops = []
    for i in np.argsort(-jump):
        if jump[i] < 3 or len(drops) == 4: break
        if all(abs(b[i] - d["time"]) > 4 for d in drops):
            drops.append({"time": round(float(b[i]), 3), "rise_db": round(float(jump[i]), 1)})
    # Hits: every clear attack in the sound, on the grid or not. Strength 1 = the strongest tenth.
    pk = [i for i in range(3, len(env) - 3) if env[i] == env[max(0, i - 8):i + 9].max() and env[i] > 1.5]
    top = np.percentile(env[pk], 90) if pk else 1
    hits = [{"time": round(i * HOP / SR + .012, 3), "strength": round(float(min(1, env[i] / top)), 2)} for i in pk]
    L = loudness(path)
    dev = float(np.std(np.diff(b)) / np.median(np.diff(b)))
    if conf < .2: issues.append("Weak beat: confirm the grid with the click file before cutting.")
    if dev > .06: issues.append("Tempo drifts: use the listed beats, never a fixed frame interval.")
    if L["true_peak_db"] is not None and L["true_peak_db"] > -1:
        issues.append(f"True peak {L['true_peak_db']} dB: lower the music clip so SFX do not clip.")
    if L["integrated_lufs"] is not None and L["integrated_lufs"] < -20:
        issues.append(f"Quiet source ({L['integrated_lufs']} LUFS): raise gain.")
    if np.mean(np.abs(y) > .999) > 1e-4: issues.append("Clipped samples in the source: ask for a cleaner file.")
    quiet = np.abs(y) > .01
    lead = float(np.argmax(quiet) / SR)
    if lead > .15: issues.append(f"{lead:.2f} s of silence at the start: start the edit after it.")
    return {"file": path, "duration": round(dur, 3), "bpm": round(bpm_real, 2),
            "beat_confidence": round(conf, 2), "beats": [round(float(x), 3) for x in b],
            "bar_starts": [round(float(x), 3) for x in b[phase::4]],
            "hits": hits, "beat_energy": [round(float(x), 2) for x in en], "sections": sections,
            "drops": sorted(drops, key=lambda d: d["time"]), "loudness": L, "issues": issues}, y

def write_click(y, a, out):
    m = y * .6; bars = set(a["bar_starts"]); n = int(.03 * SR); t = np.arange(n) / SR
    for b in a["beats"]:
        i = int(b * SR); f = 1800 if b in bars else 1100
        k = min(n, len(m) - i)
        if k > 0: m[i:i + k] += (.5 * np.sin(2 * np.pi * f * t) * np.exp(-t * 120))[:k]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", out],
                   input=np.clip(m, -1, 1).astype(np.float32).tobytes(), check=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("audio"); p.add_argument("-o", "--out", default="audit.json")
    p.add_argument("--click"); p.add_argument("--bpm", type=float)
    a = p.parse_args()
    r, y = audit(a.audio, a.bpm)
    json.dump(r, open(a.out, "w"), indent=1)
    if a.click: write_click(y, r, a.click)
    print(f"{r['duration']} s | {r['bpm']} BPM (confidence {r['beat_confidence']}) | {len(r['beats'])} beats, {len(r['hits'])} hits, "
          f"first {r['beats'][0]} s\nloudness {r['loudness']}")
    for s in r["sections"]: print(f"  {s['start']:7.2f}-{s['end']:7.2f} s  {s['energy']}")
    print("drops:", r["drops"] or "none"); print("issues:", r["issues"] or "none")
