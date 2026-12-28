#!/usr/bin/env python3
"""Cut the subject out of pictures. bake_shots.py uses this for every shot that needs it, so it rarely has to be run by itself.
  python3 make_matte.py plan/plan.json --shots 3,5 [--region 0.1,0.3,0.8,0.5] [--every 2] [--cutout]
On finished shots: writes plan/mattes/s03.mp4 (white = subject) and s03.jpg to look at. --cutout also writes plan/layers/s03_cutout.mov,
the subject alone with transparency, for a slide-in or pop-out built in Resolve.
--region left,top,width,height keeps only what lies inside, for when it also picks up a neighbour.
Needs onnxruntime. The model (170 MB, Apache 2.0) is downloaded once from the rembg project on GitHub."""
import argparse, json, multiprocessing, os, subprocess, sys, urllib.request
from pathlib import Path
import cv2, numpy as np
URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx"; _S = None

def session():
    global _S
    if _S is None:
        try: import onnxruntime as ort
        except ImportError: sys.exit("Run: pip install --break-system-packages onnxruntime")
        f = Path(os.environ.get("DAV_MODEL", Path.home() / ".cache" / "dav" / "isnet-general-use.onnx"))
        if not f.exists() or f.stat().st_size < 1.7e8:
            f.parent.mkdir(parents=True, exist_ok=True); print("downloading the cutout model, 170 MB, once", file=sys.stderr); t = f.with_suffix(".part")
            try: urllib.request.urlretrieve(URL, t); t.replace(f)
            except Exception as e: sys.exit(f"Could not download the cutout model ({e}). Mask the subject in Resolve instead: references/effects.md, section 2.")
        o = ort.SessionOptions(); o.intra_op_num_threads = 1 if multiprocessing.current_process().daemon else os.cpu_count() or 2; o.log_severity_level = 3; _S = ort.InferenceSession(str(f), o, providers=["CPUExecutionProvider"])
    return _S

def sharpen_edge(m, g, r):                        # guided filter: the mask edge snaps to the picture's own edge
    g, m = g.astype(np.float32) / 255, m.astype(np.float32) / 255; b = lambda x: cv2.boxFilter(x, -1, (2 * r + 1,) * 2); mg, mm = b(g), b(m)
    a = (b(g * m) - mg * mm) / (b(g * g) - mg * mg + 4e-4); return ((b(a) * g + b(mm - a * mg)) * 255).clip(0, 255).astype(np.uint8)
def region_mask(shape, region):
    h, w = shape; x, y, a, b = region; z = np.zeros((h, w), np.uint8); z[int(y * h):int((y + b) * h), int(x * w):int((x + a) * w)] = 255; return z
def matte(rgb, region=None):
    """Mask of the main subject, 0-255, same size as the picture."""
    H, W = rgb.shape[:2]; x0 = y0 = 0; x1, y1 = W, H
    if region:                                    # a closer look at the region, with some room round it
        x, y, w, h = region; x0, y0, x1, y1 = (int(max(0, x - .06) * W), int(max(0, y - .06) * H), int(min(1, x + w + .06) * W), int(min(1, y + h + .06) * H))
    p = rgb[y0:y1, x0:x1]; s = session(); im = cv2.resize(p, (1024, 1024), interpolation=cv2.INTER_AREA if max(p.shape) > 1024 else cv2.INTER_LINEAR).astype(np.float32)
    o = s.run(None, {s.get_inputs()[0].name: (im / max(im.max(), 1) - .5).transpose(2, 0, 1)[None]})[0][0, 0]; o = np.clip((o - o.min()) / (np.ptp(o) + 1e-6), 0, 1)
    m = cv2.resize((o * 255).astype(np.uint8), (p.shape[1], p.shape[0]), interpolation=cv2.INTER_LINEAR); m = sharpen_edge(m, cv2.cvtColor(p, cv2.COLOR_RGB2GRAY), max(2, W // 270))
    m = cv2.LUT(m, (np.clip((np.arange(256) / 255 - .12) / .76, 0, 1) * 255).astype(np.uint8)); out = np.zeros((H, W), np.uint8); out[y0:y1, x0:x1] = m
    if region: out[region_mask((H, W), region) == 0] = 0
    n, lab, st, ct = cv2.connectedComponentsWithStats((out > 140).astype(np.uint8))
    if n > 1:                                     # drop crumbs and half-found neighbours; soft edges stay only next to the subject
        b0 = 1 + int(st[1:, 4].argmax()); big = st[b0, 4]; inside = lambda i: st[b0, 0] < ct[i, 0] < st[b0, 0] + st[b0, 2]; keep = np.isin(lab, [i for i in range(1, n) if st[i, 4] > (.02 if inside(i) else .42) * big]).astype(np.uint8)
        kc, cl, cs, cc = cv2.connectedComponentsWithStats(cv2.erode(keep, np.ones((max(3, W // 45),) * 2, np.uint8)))
        if kc > 2:                                # a smaller neighbour that only touches the subject is cut off where they touch; thin parts such as roofs and mirrors stay
            m0 = 1 + int(cs[1:, 4].argmax()); lo, hi = cs[m0, 0], cs[m0, 0] + cs[m0, 2]; side = [i for i in range(1, kc) if i != m0 and .04 * cs[m0, 4] < cs[i, 4] < .35 * cs[m0, 4] and not lo < cc[i, 0] < hi]
            if side: near = lambda ids: cv2.distanceTransform(1 - np.isin(cl, ids).astype(np.uint8), cv2.DIST_L2, 3); keep[near(side) < near([i for i in range(1, kc) if i not in side])] = 0
        k, hl, hs, _ = cv2.connectedComponentsWithStats(1 - keep)      # windows and other small gaps inside it belong to the subject
        for i in range(1, k):
            x, y, w, h, ar = hs[i]
            if ar < .07 * big and x > 0 and y > 0 and x + w < W and y + h < H: out[hl == i] = 255
        out[cv2.dilate(keep, np.ones((max(3, W // 90),) * 2, np.uint8)) == 0] = 0
    return out

def video(path):
    c = cv2.VideoCapture(str(path)); F = []
    while True:
        ok, f = c.read()
        if not ok: return F
        F.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
def matte_clip(F, region=None, every=2):
    """Masks for every frame. In between, the mask is carried along by the movement of the picture, which also keeps it from flickering."""
    n = len(F); K = sorted({*range(0, n, max(1, every)), n - 1}); M = {i: matte(F[i], region) for i in K}; s = 360 / max(F[0].shape[:2]); H, W = F[0].shape[:2]
    G = [cv2.cvtColor(cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY) for f in F]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    def carry(m, a, b): f = cv2.resize(d.calc(G[b], G[a], None), (W, H)) / s; return cv2.remap(m, gx + f[..., 0], gy + f[..., 1], cv2.INTER_LINEAR)
    R = []
    for i in range(n):
        if i in M: near = [k for k in K if 0 < abs(k - i) <= every]; R.append(np.median([M[i]] * (2 if len(near) < 2 else 1) + [carry(M[k], k, i) for k in near], 0).astype(np.uint8) if near else M[i]); continue
        a, b = max(k for k in K if k < i), min(k for k in K if k > i); q = (i - a) / (b - a); R.append(cv2.addWeighted(carry(M[a], a, i), 1 - q, carry(M[b], b, i), q, 0))
    return R

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("plan"); ap.add_argument("--shots", required=True)
    ap.add_argument("--region"); ap.add_argument("--every", type=int, default=2, help="look for the subject in every Nth frame"); ap.add_argument("--cutout", action="store_true"); a = ap.parse_args()
    P = json.load(open(a.plan)); D = Path(a.plan).parent; (D / "mattes").mkdir(exist_ok=True); rg = [float(v) for v in a.region.split(",")] if a.region else None; new = []
    for k in map(int, a.shots.split(",")):
        s = next((x for x in P["shots"] if x["n"] == k), None)
        if not s or not s.get("baked"): sys.exit(f"Shot {k} isn't finished yet: run bake_shots.py first")
        F = video(D / "shots" / s["baked"]); f = D / "mattes" / f"s{k:02d}.mp4"; H, W = F[0].shape[:2]; done = s.get("matte") and f.exists() and not rg; R = [m[..., 0] for m in video(f)] if done else matte_clip(F, rg, a.every)      # the one made with the shot is the best there is
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", f"{P['fps']:g}", "-i", "-", "-c:v", "libx264", "-crf", "10", "-preset", "veryfast", "-pix_fmt", "gray", str(f)], stdin=subprocess.PIPE)
        for m in R: p.stdin.write(m.tobytes())
        p.stdin.close(); p.wait(); s["matte"] = f.name; cov = [float((m > 128).mean()) for m in R]
        pick = np.linspace(0, len(F) - 1, 6).astype(int); g = lambda i: (F[i] * (q := R[i][..., None] / 255.) + np.array([0, 190, 0]) * (1 - q)).astype(np.uint8)
        cv2.imwrite(str(f.with_suffix(".jpg")), cv2.cvtColor(np.hstack([cv2.resize(g(i), (270, round(270 * H / W)), interpolation=cv2.INTER_AREA) for i in pick]), cv2.COLOR_RGB2BGR))
        cov = cov[len(cov) // 5:-(len(cov) // 5) or None]; jump = max(abs(x - y) for x, y in zip(cov, cov[1:])) / max(np.median(cov), 1e-3) if len(cov) > 1 else 0
        print(f"shot {k}: subject covers {np.median(cov):.0%} of the picture" + ("  CHECK: almost nothing found" if np.median(cov) < .015 else "  CHECK: it changes suddenly between frames; look at the sheet" if jump > .25 else ""), flush=True)
        if a.cutout:
            (D / "layers").mkdir(exist_ok=True); o = D / "layers" / f"s{k:02d}_cutout.mov"
            p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", f"{P['fps']:g}", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(o)], stdin=subprocess.PIPE)
            for f_, m in zip(F, R): p.stdin.write(np.dstack([f_, m]).tobytes())
            p.stdin.close(); p.wait(); print(f"  {o.name}: the subject with transparency")
    json.dump(P, open(a.plan, "w"), indent=1)
