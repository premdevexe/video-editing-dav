#!/usr/bin/env python3
"""Measure whether a video's motion bursts land on the beat. Use on a reference and on every export.
  python3 check_sync.py VIDEO [--crop x,y,w,h] [--audit audit.json --start 0] [--plan plan.json] [--preview preview.mp4]
--crop isolates the edit when it sits in a panel. --plan checks the export against its cut sheet. --preview compares the export with
the preview picture by picture, whatever the grade, and names the word, light or shot that is missing or out of place."""
import argparse, json, signal, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from audit_audio import audit, loudness

def motion(path, crop=None):
    c = cv2.VideoCapture(path); fps = c.get(cv2.CAP_PROP_FPS); prev = None; m = []; luma = []
    while True:
        ok, f = c.read()
        if not ok: break
        if crop: x, y, w, h = crop; f = f[y:y + h, x:x + w]
        s = 160 / max(f.shape[:2]); g = cv2.cvtColor(cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        m.append(0. if prev is None else float(cv2.absdiff(g, prev).mean())); luma.append(float(g.mean())); prev = g
    if not m: sys.exit("Unreadable video.")
    m[0] = m[1] if len(m) > 1 else 0
    return np.array(m), fps, np.array(luma)

def rhythm(m, fps, beats):
    """Read shot lengths in beats from the motion curve: hard cuts, plus blurred joins that show only as a hump."""
    med = np.array([np.median(m[max(0, i - 6):i + 7]) for i in range(len(m))])
    hard = [i for i in range(1, len(m) - 1) if m[i] > 1.7 * med[i] + 4 and m[i] == m[max(0, i - 4):i + 5].max()]
    k = max(3, int(fps * .1) | 1); w = np.hanning(k + 2)[1:-1]; sm = np.convolve(np.pad(m, k // 2, "edge"), w / w.sum(), "valid"); g = max(2, int(fps * .12))
    soft = [i for i in range(g, len(sm) - g) if sm[i] == sm[i - g:i + g + 1].max() and sm[i] > 1.3 * np.median(sm) and sm[i] > 1.35 * sm[max(0, i - 2 * g):i].min()]
    t = np.array(sorted(set(hard) | {s for s in soft if not any(abs(s - h) < fps * .1 for h in hard)})) / fps
    if len(t) < 4 or len(beats) < 4: return [], None
    b = np.array(beats); d = np.median(np.diff(b))
    pos = np.interp(t, b, range(len(b))) + np.minimum(t - b[0], 0) / d + np.maximum(t - b[-1], 0) / d
    s = np.unique(np.round(pos * 2).astype(int)); x = np.zeros(s[-1] - s[0] + 1, int); x[s - s[0]] = 1; found = None
    for P in (2, 4, 8):                                              # does it repeat every 1, 2 or 4 beats?
        if len(x) < 2.5 * P: continue
        votes = np.array([x[j::P].mean() for j in range(P)]); v = votes >= .5
        same = float(np.mean([x[i] == v[i % P] for i in range(len(x))]))
        if v.any() and same >= .85 and (not found or same > found[1] + .08):
            on = np.where(v)[0]; L = (np.diff(np.append(on, on[0] + P)) / 2).tolist(); j = int(np.argmax(L)); found = (L[j:] + L[:j], same)
    return (np.diff(s) / 2).tolist(), found

def compare(video, preview, P):
    """Stretches where the export shows something else than the preview. Brightness and contrast changes from grading are evened out first."""
    size = (90, 160); A, B = [], []
    for path, out in ((video, A), (preview, B)):
        c = cv2.VideoCapture(path)
        while True:
            ok, f = c.read()
            if not ok: break
            out.append(cv2.GaussianBlur(cv2.cvtColor(cv2.resize(f, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), (0, 0), .8).astype(np.float32))
    if not B: return [f"unreadable preview: {preview}"]
    n = min(len(A), len(B)); bad = []
    def off(a, b):                                # b is given a's brightness distribution, then compared in blocks
        r = np.empty_like(b); r.ravel()[np.argsort(b, axis=None, kind="stable")] = np.sort(a, axis=None); flat = a.std() < 2 and b.std() < 2; return np.zeros_like(a) if flat else cv2.blur(np.abs(a - r), (11, 11))
    for i in range(0, n, 2):
        m = min((off(A[i], B[j]) for j in (i - 1, i, i + 1) if 0 <= j < len(B)), key=lambda x: x.max())
        if m.max() > 26: y, x = np.unravel_index(m.argmax(), m.shape); bad.append((i, x / size[0], y / size[1], float(m.max())))
    runs = []
    for b in bad:
        if runs and b[0] - runs[-1][-1][0] <= 6: runs[-1].append(b)
        else: runs.append([b])
    msg = []; fps = P["fps"]
    for r in runs:
        if len(r) < 3: continue
        a, z = r[0][0], r[-1][0]; x, y = np.median([q[1] for q in r]), np.median([q[2] for q in r]); L = [l for l in P.get("layers", []) if min(z + 2, l["tl_in"] + l["frames"]) - max(a, l["tl_in"]) > .6 * min(z + 2 - a, l["frames"])]; S = [str(s["n"]) for s in P["shots"] if s["tl_in"] < z and s["tl_out"] > a]
        msg.append(f"{a / fps:.2f}-{(z + 2) / fps:.2f} s differs from the preview, strongest at {('left', 'middle', 'right')[min(2, int(x * 3))]} {('top', 'upper part', 'lower part', 'bottom')[min(3, int(y * 4))]}: look at " + ", ".join([f"{l['name']} ({l['file']})" for l in L[:4]] or []) + (" or " if L else "") + f"shot {', '.join(S[:4])}")
    return msg

if __name__ == "__main__":
    if hasattr(signal, "SIGPIPE"): signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video"); p.add_argument("--crop"); p.add_argument("--audit"); p.add_argument("--start", type=float, default=0); p.add_argument("--plan"); p.add_argument("--preview")
    a = p.parse_args()
    m, fps, luma = motion(a.video, tuple(map(int, a.crop.split(","))) if a.crop else None); bad = []
    k = max(3, int(fps * .1) | 1); sm = np.convolve(np.pad(m, k // 2, "edge"), np.hanning(k + 2)[1:-1] / np.hanning(k + 2).sum(), "valid")
    gap = int(fps * .2); pk = [i for i in range(len(sm)) if sm[i] == sm[max(0, i - gap):i + gap + 1].max() and sm[i] > np.median(sm) * 1.15]
    pk = np.array(pk) / fps
    if a.audit: A = json.load(open(a.audit)); beats = np.array(A["beats"]) - a.start; bpm = A["bpm"]
    else: A, _ = audit(a.video); beats = np.array(A["beats"]); bpm = A["bpm"]
    beats = beats[(beats > .1) & (beats < len(m) / fps - .1)]
    half = np.sort(np.r_[beats, (beats[1:] + beats[:-1]) / 2])
    off = np.array([half[np.abs(half - t).argmin()] - t for t in pk]) * -1000 if len(pk) and len(half) else np.array([])
    hit = [bool(len(pk)) and np.abs(pk - b).min() < .08 for b in beats]
    if not a.plan:
        L_, f_ = rhythm(m, fps, beats)
        if L_: print("shot lengths in beats:", " ".join(f"{x:g}" for x in L_))
        if f_: print(f"repeating pattern: --pattern {','.join(f'{x:g}' for x in f_[0])}   (fits {f_[1]:.0%})")
    lo, hi = np.percentile(sm, [10, 95])
    print(f"{len(m) / fps:.2f} s at {fps:g} fps, {bpm} BPM\nmotion bursts: {len(pk)}   beats with a burst within 80 ms: {sum(hit)}/{len(beats)}")
    if len(off): print(f"burst vs nearest beat/half beat: median {np.median(off):+.0f} ms, typical miss {np.median(np.abs(off)):.0f} ms (minus = early)")
    print(f"fast/slow motion ratio: {hi / max(lo, .05):.1f}x")
    c = cv2.VideoCapture(a.video); th = []
    while True:
        ok, f = c.read()
        if not ok: break
        g = cv2.GaussianBlur(cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (48, 85)), (0, 0), 2).astype(float).ravel()
        th = [th[0] if th else g, g]
    r_ = np.corrcoef(th[0], th[1])[0, 1] if th[0].std() > 0 and th[1].std() > 0 else 0
    print(f"first/last frame match: {r_:.2f} ({'loops' if r_ > .95 else 'does not loop'})")
    if a.plan:
        P = json.load(open(a.plan)); r = max(1, round(P["fps"] * .05))
        if abs(P["fps"] - fps) > .1: bad.append(f"fps is {fps:g}, plan is {P['fps']:g}")
        if abs(P["frames"] - len(m)) > 2: bad.append(f"{len(m)} frames, plan is {P['frames']}")
        for s0, s in zip(P["shots"], P["shots"][1:]):
            f = round(s["tl_in"] * fps / P["fps"]); q = max(3, min(6 * r, int(min(s["frames"], s0["frames"]) * fps / P["fps"] / 2.5))); w = m[max(0, f - q):f + q + 1]
            if not len(w): bad.append(f"shot {s['n']} is missing"); continue
            at = max(0, f - q) + int(w.argmax()) - f
            if abs(at) > 2 and not any(l.get("look") in ("portal", "carry", "rise", "emerge", "drop") and l["tl_in"] <= s["tl_in"] < l["tl_in"] + l["frames"] for l in P.get("layers", [])): bad.append(f"shot {s['n']}: biggest change is {at:+d} frames from the planned cut; look at it")
        if a.preview: d_ = compare(a.video, a.preview, P); bad += d_; print("against the preview:", "same picture throughout" if not d_ else f"{len(d_)} stretches differ")
    blk = np.where(luma < 3)[0]
    if a.preview: pl = motion(a.preview)[2]; blk = np.array([i for i in blk if i >= len(pl) or pl[i] >= 3], int)      # black that was planned is fine
    if len(blk): bad.append(f"{len(blk)} black frames, first at {blk[0] / fps:.2f} s: likely a gap on the timeline")
    L = loudness(a.video); print("loudness", L)
    if L["true_peak_db"] is not None and L["true_peak_db"] > -1: bad.append(f"true peak {L['true_peak_db']} dB, bring it to -1 or lower")
    if L["integrated_lufs"] is None: bad.append("no audio in the export")
    print("CHECK:", *(["OK"] if not bad else ["", *("- " + x for x in bad)]), sep="\n" if bad else " ")
