#!/usr/bin/env python3
"""Follow a subject through moving clips, so the timeline can hold it on one spot while the world moves round it.
  python3 lock_subject.py clips.json [--preview lock.jpg]
Needs "box" in the clip's entry, measured at the swing's pose time (or at "hero" when there is no swing). Adds "track" to the
entry; plan_edit.py and make_timeline.py then use it. The preview shows each clip after locking: the subject must not wander."""
import argparse, json, sys
import cv2, numpy as np

def frames(path, a, b, side=960):
    c = cv2.VideoCapture(path); fps = c.get(cv2.CAP_PROP_FPS) or 30; c.set(cv2.CAP_PROP_POS_MSEC, max(0, a - .3) * 1000); T, G, I = [], [], []
    while True:
        t = c.get(cv2.CAP_PROP_POS_MSEC) / 1000; ok, f = c.read()
        if not ok or t > b + .5 / fps: break
        if t < a - .5 / fps: continue
        s = min(1, side / max(f.shape[:2])); f = cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else f
        T.append(t); I.append(f); G.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY))
    return np.array(T), G, I

def points(g, cx, cy, w, h):
    m = np.zeros_like(g); x0, x1, y0, y1 = (int(max(0, v)) for v in (cx - w * .44, cx + w * .44, cy - h * .44, cy + h * .44)); m[y0:y1, x0:x1] = 255
    p = cv2.goodFeaturesToTrack(g, 260, .008, 6, mask=m); return p if p is not None else np.zeros((0, 1, 2), np.float32)

def follow(G, i0, cx, cy, w, h, step):
    out = {}; p = points(G[i0], cx, cy, w, h); i = i0; weak = 0; lk = dict(winSize=(25, 25), maxLevel=4)
    while 0 <= i + step < len(G):
        a, b = G[i], G[i + step]; ok = False
        if len(p) >= 10:
            q, s1, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, **lk); r, s2, _ = cv2.calcOpticalFlowPyrLK(b, a, q, None, **lk)
            good = (s1 == 1).ravel() & (s2 == 1).ravel() & (np.abs(r - p).reshape(-1, 2).max(1) < 1.2); p0, p1 = p[good], q[good]
            if len(p0) >= 10:
                M, inl = cv2.estimateAffinePartial2D(p0, p1, method=cv2.RANSAC, ransacReprojThreshold=2.5)
                if M is not None and inl.sum() >= 8 and .8 < np.hypot(M[0, 0], M[1, 0]) < 1.25:
                    k = float(np.hypot(M[0, 0], M[1, 0])); cx, cy = M @ np.array([cx, cy, 1]); w *= k; h *= k; p = p1[inl.ravel() == 1]; ok = True
        weak += not ok; i += step; out[i] = (cx, cy, w)
        if len(p) < 90 or not ok: p = points(G[i], cx, cy, w, h)
    return out, weak

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips"); ap.add_argument("--preview"); ap.add_argument("--reach", type=float, default=1.5, help="without a swing: seconds to follow either side of hero")
    a = ap.parse_args(); C = json.load(open(a.clips)); rows = []
    for c in C:
        if c.get("photo") or not c.get("box"): continue
        t0 = c["swing"][0] if c.get("swing") else c["hero"]; lo, hi = (min(c["swing"]) - .1, max(c["swing"]) + .1) if c.get("swing") else (t0 - a.reach, t0 + a.reach)
        T, G, I = frames(c["file"], max(0, lo), min(c["duration"], hi))
        if len(T) < 3: print("skipped, too short:", c["file"], file=sys.stderr); continue
        H, W = G[0].shape; x, y, w, h = c["box"]; i0 = int(np.abs(T - t0).argmin()); s = {i0: ((x + w / 2) * W, (y + h / 2) * H, w * W)}; weak = 0
        for step in (1, -1): o, k = follow(G, i0, *s[i0][:2], w * W, h * H, step); s.update(o); weak += k
        P = np.array([s[i] for i in range(len(T))]); k = min(5, len(P) // 2 * 2 - 1)
        if k >= 3: ker = np.hanning(k + 2)[1:-1]; ker /= ker.sum(); P = np.stack([np.convolve(np.pad(P[:, j], k // 2, "reflect", reflect_type="odd"), ker, "valid") for j in range(3)], 1)
        c["track"] = [[round(float(t), 4), round(float(p[0] / W), 5), round(float(p[1] / H), 5), round(float(p[2] / W), 5)] for t, p in zip(T, P)]
        note = f"  CHECK: lost it in {weak} of {len(T)} frames" if weak > len(T) * .1 else ""
        print(f"{c['file']}: followed {T[0]:.2f}-{T[-1]:.2f} s, moves {np.ptp(P[:, 0]) / W:.0%} x {np.ptp(P[:, 1]) / H:.0%} of the picture, size {P[:, 2].min() / P[:, 2].max():.2f}{note}")
        if a.preview:
            row = []
            for i in np.linspace(0, len(T) - 1, 6).astype(int):
                z = 150 / P[i, 2]; row.append(cv2.warpAffine(I[i], np.float32([[z, 0, 120 - z * P[i, 0]], [0, z, 150 - z * P[i, 1]]]), (240, 300))); cv2.drawMarker(row[-1], (120, 150), (0, 255, 255), cv2.MARKER_CROSS, 14, 1)
            rows.append(np.hstack(row))
    json.dump(C, open(a.clips, "w"), indent=1)
    if a.preview and rows: cv2.imwrite(a.preview, np.vstack(rows))
    if not rows and not any(c.get("track") for c in C): print('Nothing to follow: add "box" to the video entries first.')
