#!/usr/bin/env python3
"""Make a glass-shatter matte: white = picture still visible, black = gone. Needs opencv, numpy, ffmpeg.
  python3 make_shatter.py -o shatter.mov --size 1080x1920 --fps 60 --seconds 1.5 [--centre 0.5,0.55] [--seed 1]
Cracks appear at the centre, then the pieces shrink and fall away from the centre outwards. In Resolve
it is used as a mask on the shot that breaks (references/effects.md, section 7)."""
import argparse, subprocess
import cv2, numpy as np

def shards(W, H, cx, cy, seed):
    r = np.random.default_rng(seed); R = np.hypot(max(cx, W - cx), max(cy, H - cy)) * 1.15
    rings = np.r_[0, np.geomspace(.1, 1, 11)] * R; n = 22
    ang = np.sort(np.linspace(0, 2 * np.pi, n, endpoint=False) + r.uniform(-.09, .09, n))
    P = np.array([[[cx + q * np.cos(t), cy + q * np.sin(t)] for t, q in
                   zip(ang + (r.uniform(-.05, .05, n) if k else 0), rad * (r.uniform(.9, 1.1, n) if 0 < k < 11 else np.ones(n)))]
                  for k, rad in enumerate(rings)])
    out = []
    for k in range(len(rings) - 1):
        for j in range(n):
            a, b, c, d = P[k, j], P[k, (j + 1) % n], P[k + 1, (j + 1) % n], P[k + 1, j]
            for tri in ([(a, c, d)] if k == 0 else [(a, b, c), (a, c, d)] if r.random() < .5 else [(a, b, d), (b, c, d)]):
                out.append(np.array(tri))
    return out, R

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-o", "--out", default="shatter.mov"); p.add_argument("--size", default="1080x1920")
    p.add_argument("--fps", type=float, default=60); p.add_argument("--seconds", type=float, default=1.5)
    p.add_argument("--centre", default="0.5,0.55"); p.add_argument("--seed", type=int, default=1)
    a = p.parse_args(); W, H = map(int, a.size.split("x")); fx, fy = map(float, a.centre.split(","))
    cx, cy = fx * W, fy * H; S, R = shards(W, H, cx, cy, a.seed); N = round(a.fps * a.seconds); r = np.random.default_rng(a.seed + 1)
    mid = np.array([s.mean(0) for s in S]); dist = np.hypot(*(mid - [cx, cy]).T) / R
    t0 = .02 + .45 * dist + r.uniform(0, .08, len(S)); spin = r.uniform(-1.2, 1.2, len(S)); life = r.uniform(.4, .55, len(S))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-",
                           "-c:v", "prores_ks", "-profile:v", "1", "-pix_fmt", "yuv422p10le", a.out], stdin=subprocess.PIPE)
    for i in range(N):
        t = i / max(1, N - 1); im = np.zeros((H, W), np.uint8) if i else np.full((H, W), 255, np.uint8)
        if i:
            crack = min(1, t / .12)                                   # crack lines open first, near the centre
            for s, m, d, b, w, l in zip(S, mid, dist, t0, spin, life):
                q = np.clip((t - b) / l, 0, 1); gap = .06 * crack * max(0, 1.3 - d) * (d < crack * 1.3)
                k = (1 - q ** 1.4) * (1 - gap)
                if k < .03: continue
                c, n_ = np.cos(w * q), np.sin(w * q); u = (m - [cx, cy]) * (.35 * q)
                v = (s - m) @ np.array([[c, n_], [-n_, c]]) * k + m + u
                cv2.fillConvexPoly(im, np.round(v * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); raise SystemExit(ff.wait())
