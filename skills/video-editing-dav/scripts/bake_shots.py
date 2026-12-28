#!/usr/bin/env python3
"""Turn every row of the cut sheet into a finished shot: exact speed graph, real motion blur, subject lock, moves through the cuts.
  python3 bake_shots.py plan/plan.json clips.json [--looks looks.json] [--only 3,4] [--draft]
Writes plan/shots/s01.mp4 ... at the timeline's size and fps, already the right length, and notes them in plan.json. The timeline
file then only has to place them at 100% speed, so nothing about a ramp can go wrong inside Resolve. Colour is left alone.
Shots that looks.json gives light or words behind the subject also get plan/mattes/s01.mp4, the subject in white, with the same
movement and blur, and s01.jpg to look at. Needs onnxruntime; the model is downloaded once.

looks.json, part "shots" (all optional), keyed by shot number:
  {"shots": {"2": {"in": "whip-left"}, "5": {"in": "zoom", "fx": ["rgb", "bulge", "shake"]}, "8": {"in": "none", "fx": ["dark"]}}}
in: how the cut INTO this shot moves; the end of the shot before it gets the matching half.
    push (default) pull zoom whip-left whip-right whip-up whip-down spin none. Locked and there-and-back shots default to none.
fx: at the start of the shot: rgb bulge shake flash dark glitch. "strength": 1.5 makes both stronger, 0.5 weaker.
region: [left, top, width, height] of the finished picture that holds the subject, if the cutout picks up a neighbour."""
import argparse, json, os, subprocess, sys
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from motion import TAU, SHUTTER, curve, kick, progress, source_time, subject_shots

CELL = 8                                          # movement is worked out on an 8 px grid and enlarged
# (zoom at the end of A, zoom at the start of B, turn A, turn B, slide A, slide B); slides are shares of the frame, x right, y down
MOVES = {"push": (.22, -.11, 0, 0, (0, 0), (0, 0)), "pull": (-.11, .22, 0, 0, (0, 0), (0, 0)), "zoom": (.75, -.11, 5, -5, (0, 0), (0, 0)),
         "whip-left": (.12, .12, -2, 2, (-.45, 0), (.45, 0)), "whip-right": (.12, .12, 2, -2, (.45, 0), (-.45, 0)),
         "whip-up": (.12, .12, 0, 0, (0, -.36), (0, .36)), "whip-down": (.12, .12, 0, 0, (0, .36), (0, -.36)),
         "spin": (.35, .35, 55, -55, (0, 0), (0, 0)), "none": (0, 0, 0, 0, (0, 0), (0, 0))}

def read(path, t0, t1, fps, box, size):
    """Frames t0..t1 of a clip, cropped to box, scaled to size, at a steady fps even when a phone recorded unevenly."""
    x, y, w, h = box; W, H = size
    vf = f"fps={fps},crop={w}:{h}:{x}:{y},scale={W}:{H}:flags=area:in_color_matrix=bt709:out_range=full"
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t0):.4f}", "-t", f"{t1 - t0:.4f}", "-i", path, "-an", "-vf", vf, "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True)
    n = len(p.stdout) // (W * H * 3)
    if not n: sys.exit(f"Could not read {path} at {t0:.2f} s: {p.stderr.decode()[-300:]}")
    return np.frombuffer(p.stdout[:n * W * H * 3], np.uint8).reshape(n, H, W, 3)

def widen(im, px, py):
    """The picture carried on past its edges, for the moves that slide it away: the edge drawn out into speed lines. A mirrored copy would show a second car."""
    for pad, ax in ((px, 1), (py, 0)):
        if not pad: continue
        im = im if ax else np.ascontiguousarray(im.transpose(1, 0, 2)); h, w = im.shape[:2]; e = cv2.copyMakeBorder(im, 0, 0, pad, pad, cv2.BORDER_REFLECT_101); st = max(2, int(.04 * w)); i = np.arange(1, pad + 1, dtype=np.float32)
        near = (i / (.03 * w)).clip(0, 1); near = (near * near * (3 - 2 * near))[None, :, None]; far = (i / (.35 * w)).clip(0, 1)[None, :, None]
        for left in (True, False):
            c = im[:, :st] if left else im[:, -st:]; c = cv2.reduce(c, 1, cv2.REDUCE_AVG, dtype=cv2.CV_32F); f1, f2 = (cv2.GaussianBlur(c, (1, 2 * int(3 * q * w) + 1), 0, sigmaY=q * w, borderType=cv2.BORDER_REFLECT_101).reshape(h, 1, 3) for q in (.004, .03)); line = f1 * (1 - far) + f2 * far
            z = slice(pad - 1, None, -1) if left else slice(w + pad, None); e[:, z] = (e[:, z] * (1 - near) + line * near + .5).astype(np.uint8)
        im = e if ax else np.ascontiguousarray(e.transpose(1, 0, 2))
    return im

def lean(s, t, T):
    """The extra camera of a shot, on the shot's own graph: "cam": {"zoom": 1.5, "roll": 12}. Zoom below 1 backs away."""
    c = s.get("cam")
    if not c: return 1., 0.
    y = float(curve(s["graph"], min(max(t / T, 0), 1)) if s.get("graph") else progress(min(max(t, 0), T), T, s.get("head", True), s.get("tail", True), s.get("tau", TAU))); Z = float(c.get("zoom", 1)); return (1 + (Z - 1) * y) / min(Z, 1), float(c.get("roll", 0)) * y

def pose(s, c, P, looks, prev_end, t, x):
    """Zoom, turn and place of the picture at time t. Returns scale, angle in degrees, and where the picture's centre sits, in px."""
    W, H = P["size"]; fps = P["fps"]; T = s["frames"] / fps; fill = max(W / c["width"], H / c["height"]); iw, ih = c["width"] * fill, c["height"] * fill
    tau = s.get("tau", TAU); f = s.get("framing"); k_in, k_out, g_in, g_out = looks
    a, b = MOVES[k_in], MOVES[k_out]; ph = bool(s.get("photo")); q = min(max(t / T, 0), 1)
    if f:
        AX, AY, AW = P["anchor"]
        if c.get("track"):
            K = np.array(c["track"]); cx, cy, w = (float(np.interp(x, K[:, 0], K[:, j])) for j in (1, 2, 3))
            cv = lambda cx, cy: np.max([AX * W / (cx * iw), (1 - AX) * W / ((1 - cx) * iw), AY * H / (cy * ih), (1 - AY) * H / ((1 - cy) * ih)], 0)
            i = (K[:, 0] >= s["_x"][0] - .05) & (K[:, 0] <= s["_x"][1] + .05); z = AW * W / (w * iw) * max(1., float((cv(K[i, 1], K[i, 2]) / (AW * W / (K[i, 3] * iw))).max()) if i.any() else 1.)
        else: cx, cy = .5 + f["anchor"][0] / iw, .5 - f["anchor"][1] / ih; z = f["zoom"]
        base, bx, by = z, (AX - .5) * W, (AY - .5) * H; ox, oy = (cx - .5) * iw, (cy - .5) * ih
    else: base, bx, by, ox, oy = (1.15 + .02 * q if ph else 1.12 if "none" not in (k_in, k_out) or k_in != k_out else 1.), 0, 0, 0, 0
    if ph and not f and k_in in ("push", "pull") and k_out in ("push", "pull"): zi, zo = {"push": -.13, "pull": .26}[k_in], {"push": .26, "pull": -.13}[k_out]
    else: zi, zo = b_in(a) * g_in, a_out(b) * g_out
    z = base * (1 + float(kick(t, T, zi, zo, tau))); an = float(kick(t, T, a[3] * g_in, b[2] * g_out, tau))
    tx = float(kick(t, T, a[5][0] * g_in, b[4][0] * g_out, tau)) * W; ty = float(kick(t, T, a[5][1] * g_in, b[4][1] * g_out, tau)) * H
    cz, ca = lean(s, t, T); z *= cz; an += ca
    if not f: z = max(z, 1. if abs(an) < .3 else 1.02)
    if ca and not f: z = max(z, abs(np.cos(np.radians(ca))) + H / W * abs(np.sin(np.radians(ca))))
    r = np.radians(an); R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]]); d = z * R @ np.array([ox, oy])
    return z, R, np.array([bx + tx - d[0], by + ty - d[1]])
b_in, a_out = (lambda m: m[1]), (lambda m: m[0])

def bake(job):
    s, c, P, L_, out, draft, codec, want, region = job; cv2.setNumThreads(1); W, H = P["size"]; fps = P["fps"]; N = s["frames"]; T = N / fps; ph = bool(s.get("photo")); S = .5 if draft else 1.
    k_in, k_out, g_in, g_out, fx, gx = L_; lk = (k_in, k_out, g_in, g_out); X = (lambda t: 0.) if ph else (lambda t: float(source_time(s, t, fps)))
    ts = np.linspace(-.5 / fps, T + .5 / fps, 4 * N); xs = np.array([X(t) for t in ts]); s["_x"] = (xs.min(), xs.max()); fill = max(W / c["width"], H / c["height"])
    iw, ih = c["width"] * fill, c["height"] * fill; C = np.array([[0, 0], [W, 0], [0, H], [W, H]], float) - [W / 2, H / 2]; lo, hi, zm = np.full(2, 1e9), np.full(2, -1e9), 0
    def inv(t, x):                                # output px -> filled-picture px
        z, R, d = pose(s, c, P, lk, None, t, x); A = R.T / z; return A, np.array([iw / 2, ih / 2]) - A @ d, z
    for t, x in zip(ts[::2], xs[::2]):
        A, b, z = inv(t, x); q = C @ A.T + b; lo = np.minimum(lo, q.min(0)); hi = np.maximum(hi, q.max(0)); zm = max(zm, z)
    out_ = np.maximum(np.maximum(-lo, hi - [iw, ih]), 0); lo = np.clip(lo - 24, 0, [iw, ih]); hi = np.clip(hi + 24, 0, [iw, ih]); src = min(1., fill * zm) * S if fill * zm < 1 or draft else 1.
    bx = [int(v) // 2 * 2 for v in (lo[0] / fill, lo[1] / fill, min((hi - lo)[0] / fill + 2, c["width"]), min((hi - lo)[1] / fill + 2, c["height"]))]; bx[2] = min(bx[2], c["width"] - bx[0]) // 2 * 2; bx[3] = min(bx[3], c["height"] - bx[1]) // 2 * 2
    size = (max(16, round(bx[2] * src / 2) * 2), max(16, round(bx[3] * src / 2) * 2)); k = np.array([size[0] / bx[2], size[1] / bx[3]]) / fill; o = np.array(bx[:2]) * fill; pad = [0 if v < .008 * W else int(min(v * k_ * 1.06 + 12, z_ - 2)) for v, k_, z_ in zip(out_, k, size)]
    if ph:
        im = cv2.cvtColor(cv2.imread(c["file"]), cv2.COLOR_BGR2RGB)[bx[1]:bx[1] + bx[3], bx[0]:bx[0] + bx[2]]; F = [cv2.resize(im, size, interpolation=cv2.INTER_AREA)]; sf = 1.; x0 = 0.; flow = []
    else:
        sf = c["fps"]; x0 = max(0, np.floor(xs.min() * sf - 2) / sf); F = read(c["file"], x0, min(c["duration"], xs.max() + 3 / sf), sf, bx, size); flow = [None] * max(0, len(F) - 1)
    n = len(F); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); sm = min(1., 480 / max(size)); G = {}
    gray = lambda i: G.setdefault(i, cv2.cvtColor(cv2.resize(F[i], None, fx=sm, fy=sm, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY))
    w2, h2 = int(W * S), int(H * S); gw, gh = -(-w2 // CELL) + 2, -(-h2 // CELL) + 2; GX, GY = np.meshgrid(((np.arange(gw) - .5) * CELL) / S - W / 2, ((np.arange(gh) - .5) * CELL) / S - H / 2)
    def fl(i):                                    # movement from source frame i to i+1, in loaded px
        if ph or n < 2: return None
        i = min(max(i, 0), n - 2)
        if flow[i] is None: v = dis.calc(gray(i), gray(i + 1), None); flow[i] = cv2.GaussianBlur(v, (0, 0), 1.2) / sm; G.pop(i - 2, None)
        return flow[i]
    bulge = .30 * gx if "bulge" in fx else 0; r2 = (GX ** 2 + GY ** 2) / (W / 2) ** 2; rnd = np.random.default_rng(s["n"])
    def grid(t):                                  # loaded-frame px for every grid point, and the source moment
        x = X(t); A, b, z = inv(t, x); X_, Y_ = GX, GY
        if "shake" in fx: e = np.exp(-max(t, 0) / .13) * gx * W; X_ = X_ + .014 * e * np.sin(2 * np.pi * 12 * t + 1); Y_ = Y_ + .012 * e * np.sin(2 * np.pi * 9.5 * t)
        if bulge: q = 1 - bulge * np.exp(-max(t, 0) / .06) * np.exp(-r2); X_, Y_ = X_ * q, Y_ * q
        return ((A[0, 0] * X_ + A[0, 1] * Y_ + b[0] - o[0]) * k[0] - .5).astype(np.float32), ((A[1, 0] * X_ + A[1, 1] * Y_ + b[1] - o[1]) * k[1] - .5).astype(np.float32), (x - x0) * sf, z
    full = lambda m: cv2.resize(m.astype(np.float32), (gw * CELL, gh * CELL), interpolation=cv2.INTER_LINEAR)[CELL:CELL + h2, CELL:CELL + w2]
    samp = lambda v, mx, my, a: (mx, my) if v is None else (mx - float(a) * (d := cv2.remap(v, mx * sm, my * sm, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))[..., 0], my - float(a) * d[..., 1])
    pre = {}
    def take(i, mx, my, kn=(1, 1)):               # kn: widens each sample so that fine texture doesn't turn into a pattern in the blur
        i = min(max(i, 0), n - 1); im = F[i] if kn == (1, 1) and not any(pad) else pre.get((i, kn))
        if im is None:
            if len(pre) > 6: pre.clear()
            im = widen(F[i], *pad) if any(pad) else F[i]; im = pre[(i, kn)] = im if kn == (1, 1) else cv2.blur(im, kn)
        return cv2.remap(im, full(mx) + pad[0], full(my) + pad[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    MT = None
    if want:                                      # cut the subject out of the sharp source frames, then move and blur the mask exactly like the picture
        from make_matte import matte_clip
        rg = None; A, b, _ = inv(T / 2, X(T / 2))
        if region: q = np.array([[region[0] * W - W / 2, region[1] * H - H / 2], [(region[0] + region[2]) * W - W / 2, (region[1] + region[3]) * H - H / 2]]) @ A.T + b; q = (q - o) * k / size; q = q.clip(0, 1); rg = [q[0, 0], q[0, 1], q[1, 0] - q[0, 0], q[1, 1] - q[0, 1]]
        MT = matte_clip(list(F), rg, 5); mout = Path(out).parent.parent / "mattes" / f"s{s['n']:02d}.mp4"; mp = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w2}x{h2}", "-r", f"{fps:g}", "-i", "-", "-c:v", "libx264", "-crf", "10", "-preset", "veryfast", "-pix_fmt", "gray", str(mout)], stdin=subprocess.PIPE); sheet = []; cov = []
    mtake = lambda i, mx, my: cv2.remap(MT[min(max(i, 0), n - 1)], full(mx), full(my), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT if any(pad) else cv2.BORDER_REPLICATE)
    enc = ["-c:v", "prores_ks", "-profile:v", "2", "-pix_fmt", "yuv422p10le"] if codec == "prores" else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-g", "12", "-bf", "0", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w2}x{h2}", "-r", f"{fps:g}", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", *enc,
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", out], stdin=subprocess.PIPE)
    top = 0
    for i in range(N):
        tc = (i + .5) / fps; h = SHUTTER / 2 / fps; ax, ay, xa, z = grid(tc - h); bx_, by_, xb, _ = grid(tc + h); v = fl(int(round((xa + xb) / 2 - .5)))
        dv = 0 if v is None else cv2.remap(v, (ax + bx_) / 2 * sm, (ay + by_) / 2 * sm, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * (xb - xa)
        d = np.stack([bx_ - ax, by_ - ay], -1) - dv; px = float(np.percentile(np.hypot(d[..., 0], d[..., 1]), 92)) / k[0] * z * S; top = max(top, px / S); M = int(np.clip(np.ceil(px / 3), 1, 34))
        if M == 1:
            mx, my, x, _ = grid(tc); j = int(np.floor(x)); a = min(max(x - j, 0), 1)
            if ph or a < .04 or a > .96: im = take(j + (a > .5), mx, my); mk = mtake(j + (a > .5), mx, my) if want else None
            else: v = fl(j); p0, p1 = samp(v, mx, my, a), samp(v, mx, my, a - 1); im = cv2.addWeighted(take(j, *p0), 1 - a, take(j + 1, *p1), a, 0); mk = cv2.addWeighted(mtake(j, *p0), 1 - a, mtake(j + 1, *p1), a, 0) if want else None
        else:
            st = [float(np.percentile(np.abs(d[..., q]), 80)) / M for q in (0, 1)]; kn = tuple(int(np.clip(round(v), 1, 9)) for v in st); acc = np.zeros((h2, w2, 3), np.float32); ma = np.zeros((h2, w2), np.float32) if want else None
            for t in tc - h + (np.arange(M) + .5) / M * 2 * h:
                mx, my, x, _ = grid(t); j = int(round(x)); a = x - j; q = samp(fl(j if a > 0 else j - 1), mx, my, a); cv2.accumulateSquare(take(j, *q, kn), acc)
                if want: cv2.accumulate(mtake(j, *q), ma)
            im = np.sqrt(acc / M).clip(0, 255).astype(np.uint8); mk = (ma / M).clip(0, 255).astype(np.uint8) if want else None
        if want:
            mp.stdin.write(mk.tobytes()); cov.append(float((mk > 128).mean()))
            if i in (0, N // 5, N // 2, N - 1 - N // 5, N - 1): al = cv2.resize(mk, (270, round(270 * H / W)), interpolation=cv2.INTER_AREA)[..., None] / 255.; sheet.append((cv2.resize(im, (270, round(270 * H / W)), interpolation=cv2.INTER_AREA) * al + np.array([0, 190, 0]) * (1 - al)).astype(np.uint8))
        if "rgb" in fx and (e := int(round(.02 * W * S * gx * np.exp(-tc / .07)))) > 0: q = cv2.copyMakeBorder(im, 0, 0, e, e, cv2.BORDER_REPLICATE); im = np.dstack([q[:, :-2 * e, 0], im[..., 1], q[:, 2 * e:, 2]])
        if "glitch" in fx and tc < .14:
            r = np.random.default_rng(s["n"] * 99 + i // 2); ed = np.sort(r.integers(0, h2, 13)); im = im.copy()
            for y0, y1 in zip(ed[::2], ed[1::2]): im[y0:y1] = np.roll(im[y0:y1], int(r.normal(0, .12 * w2 * gx)), 1)
        gain = 1 + (2.4 * gx * np.exp(-tc / .045) if "flash" in fx else 0)
        if "dark" in fx: gain *= .04 + .96 * min(1, tc / (.45 * T)) ** 2.2
        if abs(gain - 1) > .01: im = cv2.convertScaleAbs(im, alpha=gain)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait(): sys.exit(f"Could not write {out}")
    note = ""
    if want:
        mp.stdin.close(); mp.wait(); cv2.imwrite(str(mout.with_suffix(".jpg")), cv2.cvtColor(np.hstack(sheet), cv2.COLOR_RGB2BGR)); md = float(np.median(cov)); note = f"; subject cut out, {md:.0%} of the picture"
        if md < .015: note += "  CHECK: almost nothing found"
        elif md > .6: note += "  CHECK: that is most of the picture, probably not only the subject"
    # the cut's own move alone, so light and words can travel with it
    a_, b_ = MOVES[k_in], MOVES[k_out]; g = lambda t: (1 + float(kick(t, T, a_[1] * g_in, b_[0] * g_out, tau)), float(kick(t, T, a_[3] * g_in, b_[2] * g_out, tau)), float(kick(t, T, a_[5][0] * g_in, b_[4][0] * g_out, tau)) * W, float(kick(t, T, a_[5][1] * g_in, b_[4][1] * g_out, tau)) * H); tau = s.get("tau", TAU); g_ = g; g = lambda t: (lambda v, l: (v[0] * l[0], v[1] + l[1], v[2], v[3]))(g_(t), lean(s, t, T)); z0 = g(T / 2)[0]
    ps = [[round(v / (z0 if j == 0 else 1), 4) for j, v in enumerate(g(i / fps))] for i in range(N + 1)] if k_in != "none" or k_out != "none" or s.get("cam") else None; AX, AY = P["anchor"][:2]; pv = [AX * W, AY * H] if s.get("framing") else [W / 2, H / 2]
    return s["n"], os.path.basename(out), top, note, ps, pv

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan"); ap.add_argument("clips"); ap.add_argument("--looks"); ap.add_argument("--only", help="shot numbers, e.g. 3,4"); ap.add_argument("--draft", action="store_true", help="half size, for a quick look")
    ap.add_argument("--codec", choices=["h264", "prores"], default="h264", help="prores for 10-bit sources; about 5x larger files"); ap.add_argument("--jobs", type=int, default=os.cpu_count()); a = ap.parse_args()
    P = json.load(open(a.plan)); C = {c["file"]: c for c in json.load(open(a.clips))}; LK = json.load(open(a.looks, encoding="utf-8")) if a.looks else {}; K = LK.get("shots", {}); S = P["shots"]; want = subject_shots(P, LK); (Path(a.plan).parent / "mattes").mkdir(exist_ok=True); n = len(S); O = Path(a.plan).parent / "shots"; O.mkdir(exist_ok=True)
    held = lambda s: bool(s.get("swing") or s.get("framing") or s.get("graph", "through") not in ("through", "soft", "easy")); kin = []; amt = []
    for i, s in enumerate(S):
        q = K.get(str(s["n"]), {}); dflt = "none" if i == 0 or held(s) or held(S[i - 1]) else ("push" if i % 3 != 2 else "pull"); m = q.get("in", dflt)
        if m not in MOVES: sys.exit(f"shot {s['n']}: unknown move {m!r}; use {', '.join(MOVES)}")
        bad = [f for f in q.get("fx", []) if f not in ("rgb", "bulge", "shake", "flash", "dark", "glitch")]
        if bad: sys.exit(f"shot {s['n']}: unknown fx {', '.join(bad)}")
        kin.append(m); amt.append(float(q.get("strength", 1)))
    if S[0].get("role") == "hook" and S[-1]["role"].startswith("loop"): kin[0] = K.get("1", {}).get("in", "none")
    only = {int(x) for x in a.only.split(",")} if a.only else None; jobs = []
    for i, s in enumerate(S):
        if only and s["n"] not in only: continue
        ko = kin[(i + 1) % n] if i + 1 < n or kin[0] != "none" else "none"; ga = amt[(i + 1) % n] if i + 1 < n else amt[0]
        jobs.append(({**s, "cam": K.get(str(s["n"]), {}).get("cam")}, C[s["file"]], P, (kin[i], ko, amt[i], ga, K.get(str(s["n"]), {}).get("fx", []), amt[i]), str(O / f"s{s['n']:02d}.{'mov' if a.codec == 'prores' else 'mp4'}"), a.draft, a.codec, s["n"] in want, K.get(str(s["n"]), {}).get("region")))
    if any(j[7] for j in jobs):
        from make_matte import session
        session()                                 # downloads the model once, before the workers start
        import make_matte; make_matte._S = None
    with Pool(max(1, min(a.jobs, len(jobs)))) as pool:
        for k, f, top, note, ps, pv in pool.imap(bake, jobs):
            s = next(x for x in S if x["n"] == k); s["baked"] = f; s["draft"] = a.draft; s["move_in"] = kin[S.index(s)]; s["pivot"] = pv; s.pop("pose", None); s.pop("matte", None); s.update({"pose": ps} if ps else {}); s.update({"matte": f"s{k:02d}.mp4"} if note else {})
            print(f"shot {k}: {s['frames']} frames, move in {s['move_in']}, up to {top:.0f} px a frame, blurred to match{note}", flush=True)
    json.dump(P, open(a.plan, "w"), indent=1)
