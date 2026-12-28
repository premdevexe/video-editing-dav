#!/usr/bin/env python3
"""Turn a still photo into a short moving clip: the camera travels round the subject while the subject stays put.
  python3 photo_to_clip.py car1.jpg car2.jpg -o clips_from_photos [--move left|right|rise|sink] [--amount 1] [--horizon 0.42] [--seconds 1.2]
The subject is cut out, the ground under it slides the way real ground does, and everything far away slides most. The clip moves at a
steady speed, so plan it like filmed footage: scan the output folder, then add "swing": [0.02, SECONDS - 0.05] to the entries.
Best with one clear subject, ground visible in front of it and open space behind. It imitates about 10 degrees of camera travel, no more."""
import argparse, subprocess, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from make_matte import matte

def rows(im, hole):                               # fill behind the subject row by row, so horizon and ground lines stay level
    out = im.astype(np.float32); w = im.shape[1]; n = 7
    for y in np.where(hole.any(1))[0]:
        e = np.diff(np.r_[0, hole[y].astype(int), 0]); 
        for a, b in zip(np.where(e == 1)[0], np.where(e == -1)[0]):
            L = out[y, max(0, a - n):a].mean(0) if a > 0 else None; R = im[y, b:b + n].mean(0) if b < w else None; L = R if L is None else L; R = L if R is None else R
            if L is not None: out[y, a:b] = L + (R - L) * np.linspace(0, 1, b - a)[:, None]
    soft = cv2.GaussianBlur(out, (0, 0), 1.6); grain = np.random.default_rng(1).normal(0, 3.5, hole.shape)[..., None]; return np.where(hole[..., None], soft + grain, out).clip(0, 255).astype(np.uint8)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("photos", nargs="+"); ap.add_argument("-o", "--out", default="clips_from_photos")
    ap.add_argument("--move", choices=["left", "right", "rise", "sink"], help="default: right, left, right ... in turn"); ap.add_argument("--amount", type=float, default=1); ap.add_argument("--horizon", type=float, help="height of the horizon, 0 top to 1 bottom; default: guessed from the subject")
    ap.add_argument("--seconds", type=float, default=1.2); ap.add_argument("--fps", type=int, default=60); ap.add_argument("--size", default="1080x1920"); ap.add_argument("--region", help="left,top,width,height of the subject if it picks the wrong thing"); a = ap.parse_args()
    W, H = (round(int(v) * 1.2 / 2) * 2 for v in a.size.split("x")); O = Path(a.out); O.mkdir(parents=True, exist_ok=True)          # 20% spare for zooms
    for j, f in enumerate(a.photos):
        im = cv2.imread(f)
        if im is None: print("skipped, unreadable:", f, file=sys.stderr); continue
        im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB); h, w = im.shape[:2]; mv = a.move or ("right" if j % 2 == 0 else "left"); up = mv in ("rise", "sink"); s = max(W / w, H / h); spare = (h * s / H if up else w * s / W) - 1
        if spare < .12: s *= 1.12 / (1 + max(spare, 0)) if spare < .12 else 1      # a little closer, so there is picture left at the sides to move into
        if s > 1.35: print(f"{Path(f).name}: small photo, it will look soft")
        m = matte(im, [float(v) for v in a.region.split(",")] if a.region else None); im = cv2.resize(im, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); m = cv2.resize(m, (im.shape[1], im.shape[0]))
        xs = np.where((m > 128).any(0))[0]
        if not len(xs) or (m > 128).mean() < .01: print(f"{Path(f).name}: no clear subject found, skipped. Try --region.", file=sys.stderr); continue
        x0 = int(np.clip((xs[0] + xs[-1]) / 2 - W / 2, 0, im.shape[1] - W)); y0 = (im.shape[0] - H) // 2; big, bm = im, m; im, m = im[y0:y0 + H, x0:x0 + W], m[y0:y0 + H, x0:x0 + W]
        ys = np.where((m > 128).sum(1) > .15 * (m > 128).sum(1).max())[0]; top, base = ys[0], ys[-1]; hz = a.horizon * H if a.horizon else base - .62 * (base - top); hz = min(hz, base - .05 * H)
        q = 480 / H; k = lambda r: max(3, int(H * r)) | 1; hole = cv2.dilate((bm > 10).astype(np.uint8) * 255, np.ones((k(.008),) * 2, np.uint8))
        fill = rows(cv2.resize(big, None, fx=q, fy=q, interpolation=cv2.INTER_AREA), cv2.resize(hole, None, fx=q, fy=q, interpolation=cv2.INTER_NEAREST) > 0)
        fill = cv2.resize(fill, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_CUBIC); g = cv2.GaussianBlur(hole, (0, 0), H * .002)[..., None] / 255.; bg = (big * (1 - g) + fill * g).astype(np.uint8); fg = np.dstack([im, m]); fg[..., :3][m < 3] = 0
        sg = {"right": 1, "left": -1, "rise": 1, "sink": -1}[mv]; room = (big.shape[1] - W - x0 if sg > 0 else x0) if not up else (big.shape[0] - H - y0 if sg > 0 else y0); A = a.amount * sg * min((.18 * W if not up else .10 * H), room + (.05 * W if not up else .03 * H)); N = round(a.seconds * a.fps)
        gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); off = np.clip((base - gy) / (base - hz), -2.2, 1).astype(np.float32); cx = (xs[0] + xs[-1]) / 2 * 1. - x0; hw = max(8., (xs[-1] - xs[0]) / 2)
        out = O / f"{Path(f).stem}_{mv}.mp4"; p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "13", "-preset", "veryfast",
            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(out)], stdin=subprocess.PIPE)
        for i in range(N):
            v = i / (N - 1); d = A * v; b = cv2.remap(bg, gx + x0 if up else gx + x0 + d * off, gy + y0 + d * off if up else gy + y0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            e = .05 * v * sg * a.amount; L, R = cx - hw, cx + hw; y_ = base if not up else (top + base) / 2       # the near side grows a little, as when walking round it
            src = np.float32([[L, top], [R, top], [R, base], [L, base]]); t = lambda y, z: y_ + (y - y_) * z
            dst = np.float32([[L + hw * abs(e), t(top, 1 - e)], [R - hw * abs(e), t(top, 1 + e)], [R - hw * abs(e), t(base, 1 + e)], [L + hw * abs(e), t(base, 1 - e)]]) if not up else np.float32([[L, top + .4 * e * (base - top)], [R, top + .4 * e * (base - top)], [R, base], [L, base]])
            c = cv2.warpPerspective(fg, cv2.getPerspectiveTransform(src, dst), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); al = cv2.merge([c[..., 3]] * 3)
            p.stdin.write(cv2.add(cv2.multiply(b, 255 - al, scale=1 / 255), cv2.multiply(c[..., :3], al, scale=1 / 255)).tobytes())
        p.stdin.close(); p.wait(); print(f"{out}  subject {(m > 128).mean():.0%} of the picture, horizon at {hz / H:.2f}, moves {mv}")
