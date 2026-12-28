#!/usr/bin/env python3
"""Effects that change the picture itself or carry one shot into the next, copied from the orange M5 reel. Each becomes a clip that the timeline
file lays straight over the shots; the shots stay as they are. build.py runs this; by itself:  python3 make_effects.py plan/plan.json looks.json [--sheet fx.jpg]
looks.json: {"effects": [{"kind": "portal", "shot": 4, "at": [0.30, 0.52, 0.16, 0.05]}, {"kind": "drip", "shot": 4, "from": "s4+0.3"}]}
into shot N, over the cut:
  portal  the old shot is seen through a gap in the new car, such as its headlight, and the camera backs out of it. at = left, top, width, height of
          the gap in the new shot; or points = its corners. lead 0.2 s before the cut, seconds 0.42 after it
  carry   the car of the shot before stays in front of the new shot, out of focus, then drops out of the picture. seconds 0.6, tilt -8, scale 1.15, shift [0, 0.14],
          lamps = its headlights as [x, y] in the old shot's last frame, to light them up
          "round": true for a wheel; "rim": true lets the wheel's own rim roll in and close it (then seconds 0.6)
  rise    the car of shot N comes up over the old shot and is in its place when the background changes at the cut. seconds 0.45, move up down left right
  emerge  the car of shot N grows out of a glowing lamp of the old shot. at = the lamp, x y, in the old shot's last frame; seconds 0.16
in shot N, on its subject:
  drop    the car falls into its empty place and bounces, white flash and glowing veins in the ground on every hit. steps = the hits (default up to
          three, a beat apart; the last is the landing), height 0.16, flash 1, cracks 1, plate = a photo of the place without the car
  ripple  a wave runs through the picture from at (x, y) with soft light on it. from, seconds 0.45, power 1
  glow    lamps, badges or logos light up in their own shape. at = one box or a list; from and step, or times = one each; color or colors;
          seconds 0.32, or hold true to stay on; burst = when all flare up; flare false without the horizontal streak
  world   another background: file = a photo or video, or "night" for the same place in the dark; dim 0.5 darkens the car to match, horizon 0.6
  stack   the lower edge of the car piles up, one more on each beat. steps = times (default every half beat), max 3, slice 0.05 of the frame
  drip    lights and edges run down and up like wet paint, then snap back. seconds 0.4, power 1
  warp    the room bends and stretches like liquid, then springs back. seconds 0.6, power 1"""
import argparse, json, os, subprocess, sys
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from motion import add_layers, moment
CUT, PIC = ("portal", "carry", "rise", "emerge"), ("world", "stack", "drip", "warp", "drop", "ripple", "glow")
MOVED = ("stack", "drop")                          # these give the subject a new outline
smooth = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))

def frames(path, W, H, first=0, count=None, fps=None):
    """Frames as RGB, read one at a time."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", *(["-stream_loop", "-1"] if fps else []), "-i", str(path), "-vf", (f"fps={fps:g}," if fps else "") + f"trim=start_frame={first},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=increase:in_color_matrix=bt709,crop={W}:{H}", *(["-frames:v", str(count)] if count else []), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, bufsize=W * H * 3)
    try:
        while len(b := p.stdout.read(W * H * 3)) == W * H * 3: yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    finally: p.kill(); p.wait()
def one(path, W, H, i): return next(frames(path, W, H, max(0, i), 1)).copy()
def mix(a, b, m):                                 # b over a, mask 0..255
    m = m if m.ndim == 3 else cv2.merge([m] * 3); return cv2.add(cv2.multiply(b, m, scale=1 / 255), cv2.multiply(a, 255 - m, scale=1 / 255))
def bloom(L, k=1.):                               # light with a wide soft halo, 0..255 float in, uint8 out
    h, w = L.shape[:2]; q = cv2.resize(L, (w // 4, h // 4), interpolation=cv2.INTER_AREA); g = sum(cv2.GaussianBlur(q, (0, 0), s * w / 1080) * a for s, a in ((5, .5), (18, .7), (50, .8))) * k; return (L + cv2.resize(g, (w, h))).clip(0, 255).astype(np.uint8)

def world(e, W, H, P, s, N, D):
    """Yields nothing by itself: returns a function that puts the subject into another place."""
    f = e.get("file", "night"); night = f == "night"; pic = None; src = None
    if not night:
        if not os.path.exists(f): sys.exit(f"world: no file {f}")
        if Path(f).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            im = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB); k = 1.12 * max(W / im.shape[1], H / im.shape[0]); pic = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        else: src = frames(f, W, H, fps=P["fps"])
    dim = float(e.get("dim", .5)); t_in = float(e.get("in_time", .10)); tint = np.array(e.get("tint", [.92, .96, 1.12]), np.float32); y = np.linspace(0, 1, H)[:, None]; hor = float(e.get("horizon", .6)); lut = ((np.arange(256) / 255.) ** 1.5 * 255 * .48)
    dark = np.dstack([np.clip(lut * c, 0, 255) for c in (.62, .72, 1.25)]).astype(np.uint8); cut = (lambda q: (255 * np.clip(q ** 1.12 * dim * 1.25, 0, 1)))(np.arange(256) / 255.); own = np.dstack([np.clip(cut * c, 0, 255) for c in tint]).astype(np.uint8)
    def go(i, im, mk):
        q = i / max(1, N - 1)
        if night: bg = cv2.LUT(im, dark); bg = cv2.multiply(bg, np.dstack([np.repeat((.35 + .65 * smooth((y - hor + .35) / .4)), W, 1)] * 3).astype(np.float32), dtype=cv2.CV_8U)
        elif src is not None: bg = next(src)
        else: h, w = pic.shape[:2]; z = 1 - .08 * q; cw, ch = W * z, H * z; bg = cv2.warpAffine(pic, np.float32([[z, 0, (w - cw) / 2], [0, z, (h - ch) / 2]]), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        ys = np.where((mk > 128).any(1))[0]
        if len(ys) and not night:                 # the car needs a shadow under it to stand there
            yb = ys[-1]; sh = cv2.warpAffine(mk, np.float32([[1, 0, 0], [0, .22, yb * .80]]), (W, H)); sh = cv2.GaussianBlur(cv2.resize(sh, (W // 4, H // 4)), (0, 0), W * .008); sh = cv2.resize(sh, (W, H)).astype(np.float32) / 255 * .75; bg = cv2.multiply(bg, np.dstack([1 - sh] * 3), dtype=cv2.CV_8U)
        m = cv2.GaussianBlur(cv2.erode(mk, np.ones((3, 3), np.uint8)), (0, 0), 1.1); o = mix(bg, cv2.LUT(im, own), m); a = float(smooth((i + 1) / P["fps"] / t_in)) if t_in > 0 else 1.; return o if a > .995 else cv2.addWeighted(im, 1 - a, o, a, 0)
    return go
def stack(e, W, H, P, s, N, D):
    B = sorted(P["beats"] + [(x + y) / 2 for x, y in zip(P["beats"], P["beats"][1:])]); B = [b - s["tl_in"] / P["fps"] for b in B]; st = [moment(t, P) - s["tl_in"] / P["fps"] for t in e["steps"]] if e.get("steps") else [b for b in B if .08 < b < N / P["fps"] - .1]; st = st[:int(e.get("max", 3))]; hh = float(e.get("slice", .05)) * H
    if not st: print("stack: no beat falls inside the shot; give steps", file=sys.stderr)
    def go(i, im, mk):
        t = (i + .5) / P["fps"]; o = im; n = [float(1 - np.exp(-(t - x) / .035)) for x in st if t > x]; up = 0.; m_ = mk
        for q in n: up += q * hh; M = np.float32([[1, 0, 0], [0, 1, -up]]); a = cv2.warpAffine(im, M, (W, H), borderMode=cv2.BORDER_REPLICATE); b = cv2.warpAffine(mk, M, (W, H)); o = mix(o, a, b); m_ = cv2.max(m_, b)
        return o, m_
    return go
def drip(e, W, H, P, s, N, D):
    r = np.random.default_rng(e.get("seed", 3)); p0 = (moment(e["from"], P) if "from" in e else s["tl_in"] / P["fps"]) - s["tl_in"] / P["fps"]; T = float(e.get("seconds", .4)); pw = float(e.get("power", 1)); X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    w = max(3, W // 90); L = np.repeat(r.uniform(0, 1, W // w + 2) ** 2.2, w)[:W]; L = cv2.GaussianBlur(L[None].astype(np.float32), (0, 0), W / 900)[0]; wave = np.sin(X / W * 21 + 1) * .5 + np.sin(X / W * 47 + 2) * .5
    def go(i, im, mk):
        t = (i + .5) / P["fps"] - p0
        if t < 0 or t > T: return im
        env = float(smooth(t / (.22 * T)) * (1 - smooth((t - .3 * T) / (.7 * T)))) * pw; o = im
        if env < .01: return im
        k = max(1, int(.05 * H * env)); lo = cv2.min(cv2.min(im[..., 0], im[..., 1]), im[..., 2]); d_ = max(5, W // 34) | 1; el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d_, d_)); hot = cv2.subtract(lo, cv2.GaussianBlur(cv2.morphologyEx(lo, cv2.MORPH_OPEN, el), (0, 0), d_ / 3)); hot = cv2.multiply(cv2.compare(lo, 150, cv2.CMP_GT), cv2.compare(hot, 60, cv2.CMP_GT), scale=1 / 255)
        n_, lb, st, _ = cv2.connectedComponentsWithStats(hot, connectivity=8); ok = (st[:, 2] < W / 26) & (st[:, 3] < W / 26) & (st[:, 4] > W * H / 5e5); ok[0] = False; hot = (ok[lb] * 255).astype(np.uint8)
        run = cv2.dilate(hot, np.ones((k + 1, 1), np.uint8), anchor=(0, 0)); run = cv2.GaussianBlur(run, (3, 7), 0); col = cv2.dilate(cv2.copyTo(im, hot), np.ones((k + 1, 1), np.uint8), anchor=(0, 0)); o = mix(o, cv2.max(col, o), cv2.convertScaleAbs(run, alpha=.85))      # small lights and glints only, not white walls
        my = Y + (wave * .022 * H * env * np.clip(1 - Y / (.42 * H), 0, 1)).astype(np.float32); o = cv2.remap(o, X, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)      # the ceiling sags
        a = mk > 128; has = a.any(0); yb = (H - 1 - a[::-1].argmax(0)).astype(np.float32); ln = L * .085 * H * env * has; d = Y - yb[None]; on = (d > -2) & (d < ln[None])                            # the lower edge runs
        sy = yb[None] - 3 - np.clip(d, 0, None) * .12; edge = cv2.remap(im, X, sy.astype(np.float32), cv2.INTER_LINEAR); al = (np.clip((ln[None] - d) / 3, 0, 1) * on * 255).astype(np.uint8); return mix(o, edge, al)
    return go
def warp(e, W, H, P, s, N, D):
    p0 = (moment(e["from"], P) if "from" in e else s["tl_in"] / P["fps"]) - s["tl_in"] / P["fps"]; T = float(e.get("seconds", .6)); pw = float(e.get("power", 1)); Y, X = np.mgrid[0:H, 0:W].astype(np.float32); x, y = X / W, Y / H
    def go(i, im, mk):
        t = ((i + .5) / P["fps"] - p0) / T
        if t < 0 or t > 1: return im
        v = float(smooth(t / .3) * (1 - smooth((t - .55) / .45))) * pw * (1 + .12 * np.sin(t * 25)); up = np.clip(1 - y / .55, 0, 1) ** 1.3; dx = -.16 * v * smooth(x) * (1 - x * .35) - .012 * v * np.sin(y * 13 + t * 6); dy = .055 * v * up * np.sin(x * 5.2 + .6 + t * 3) + .012 * v * np.sin(x * 9 + t * 5); return cv2.remap(im, (X + dx * W).astype(np.float32), (Y + dy * H).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return go
def plate(im, mk, W, H, st):
    """The place without the car: the floor under it is carried up, the wall is carried in from both sides. Good on open ground in front of something plain;
    give "plate" a real photo of the empty place when it isn't."""
    q = 2; w, h = W // q, H // q; a = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32); k = cv2.resize(mk, (w, h)); m = cv2.dilate(k, np.ones((25, 25), np.uint8)); m = np.maximum(m, cv2.dilate(k, np.ones((int(.075 * h), 45), np.uint8), anchor=(22, 0))) > 20      # with its shadow
    ys, xs = np.where(m); o = a.copy()
    if not len(ys): return im
    y0, y1 = ys.min(), ys.max(); l, r_ = xs.min(), xs.max(); side = np.concatenate([a[:, :max(4, l)], a[:, min(w - 4, r_):]], 1).mean((1, 2)); d = np.abs(np.diff(cv2.GaussianBlur(side[:, None], (0, 0), 2)[:, 0])); lo = y0 + int(.35 * (y1 - y0)); hz = lo + int(d[lo:max(lo + 2, y1 - int(.06 * h))].argmax())      # where wall and floor meet
    hz = y1 - st.setdefault('gap', y1 - hz)          # found once, so that it can't jump
    for y in range(y0, y1 + 1):
        x = np.where(m[y])[0]
        if not len(x): continue
        l, r_ = x[0], x[-1]; n = np.arange(l, r_ + 1); t = smooth((n - l) / max(1, r_ - l))[:, None]; L, R = l, w - 1 - r_
        if y > hz and y1 + 2 < h: o[y, l:r_ + 1] = a[min(h - 1, y1 + 2 + int((y1 - y) * .55) % max(1, h - y1 - 2)), l:r_ + 1]; continue
        def one_(edge, step, room):
            if room > .12 * w: return a[y, np.clip(edge + step * (np.abs(n - edge) % room), 0, w - 1)]
            return np.repeat(a[max(0, y - 1):y + 2, max(0, min(edge, edge + step * 14)):max(edge, edge + step * 14) + 1].reshape(-1, 3).mean(0)[None], len(n), 0) if room > 3 else None
        pl, pr = one_(l - 1, -1, L), one_(r_ + 1, 1, R); pl = pr if pl is None else pl; pr = pl if pr is None else pr; o[y, l:r_ + 1] = o[max(0, y - 1), l:r_ + 1] if pl is None else pl * (1 - t) + pr * t
    s = cv2.GaussianBlur(o, (0, 0), sigmaX=3, sigmaY=1.5); g = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 5); g[hz + 3:] = 0; o = o * (1 - g[..., None]) + s * g[..., None]; o = cv2.resize(o.clip(0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC); return mix(im, o, cv2.GaussianBlur(cv2.resize(m.astype(np.uint8) * 255, (W, H)), (0, 0), 9))
def veins(W, H, seed=3):
    """Branching veins lying on the ground, brightest in the middle: 0..1, one square of ground."""
    from make_elements import cloud
    a, b = (cv2.resize(cloud(256, k, seed + i), (1024, 1024), interpolation=cv2.INTER_CUBIC) for i, k in enumerate((1.8, 1.5))); n = 1 - np.abs(a + .30 * (b - .5) - .5) * 2.; return n
def ground(W, H, y0, tex, cx=.5, wide=1.15):
    """Lays a square texture on the floor from height y0 (0..1) to the bottom of the picture."""
    s = tex.shape[0]; src = np.float32([[0, 0], [s, 0], [s, s], [0, s]]); dst = np.float32([[(cx - wide * .42) * W, y0 * H], [(cx + wide * .42) * W, y0 * H], [(cx + wide * 1.25) * W, min(1.25, y0 + .42) * H], [(cx - wide * 1.25) * W, min(1.25, y0 + .42) * H]]); g = cv2.warpPerspective(tex.astype(np.float32), cv2.getPerspectiveTransform(src, dst), (W, H)); Y, X = np.mgrid[0:H, 0:W].astype(np.float32); return g - .55 * np.clip(np.hypot((X / W - cx) / (.62 * wide), (Y / H - y0 - .10) / .17) - .55, 0, 2)      # strongest round the car
def cracked(n, age, fps=60):                      # white all over at the hit, then only veins, then gone
    c = .30 + .66 * (1 - np.exp(-age / .22)); return np.clip((n - c) / .13, 0, 1) * np.exp(-max(0, age - .15) / .26)
def drop(e, W, H, P, s, N, D):
    fps = P["fps"]; t0 = s["tl_in"] / fps; B = sorted(P["beats"] + [(x + y) / 2 for x, y in zip(P["beats"], P["beats"][1:])]); T = [moment(t, P) - t0 for t in e["steps"]] if e.get("steps") else [b - t0 for b in B if .18 < b - t0 < N / fps - .15][::2][:3] 
    if not T: sys.exit(f"drop on shot {s['n']}: no beat to land on; give steps")
    n = len(T); lev = [-.135 * (1 - k / max(1, n - 1)) ** .8 if n > 1 else 0. for k in range(n)]; lev[-1] = 0.; up = float(e.get("height", .16)); bg = [None]; V = veins(W, H, e.get("seed", 3)); fl = float(e.get("flash", 1)); cr = float(e.get("cracks", 1)); G = [None, None, .5]; mem = {}; own = e.get("plate")
    def off(t):                                   # height of the car over its place, as a share of the frame
        if t < T[0]: q = t / T[0]; return -1.05 + (1.05 + lev[0]) * q ** 1.6
        for k in range(n - 1):
            if t < T[k + 1]: q = (t - T[k]) / (T[k + 1] - T[k]); return lev[k] + (lev[k + 1] - lev[k]) * q ** 2 - up * (.75 ** k) * 4 * q * (1 - q)
        return -.012 * np.exp(-(t - T[-1]) / .08) * np.sin((t - T[-1]) * 40)
    def go(i, im, mk):
        t = (i + .5) / fps; hit = [t - x for x in T if t >= x]; age = hit[-1] if hit else 9.
        if t > T[-1] + 1.1: return im, mk
        if bg[0] is None:
            if own: q = cv2.cvtColor(cv2.imread(own), cv2.COLOR_BGR2RGB); k = max(W / q.shape[1], H / q.shape[0]); q = cv2.resize(q, None, fx=k, fy=k); y, x = (q.shape[0] - H) // 2, (q.shape[1] - W) // 2; bg[0] = q[y:y + H, x:x + W].copy()
            else: bg[0] = True
            ys, xs = np.where(mk > 128); yb = ys.max() / H if len(ys) else .6; G[0] = ground(W, H, max(.3, yb - .055), V, cx=xs.mean() / W if len(xs) else .5); y = np.linspace(0, 1, H)[:, None]; G[1] = smooth((y - yb + .06) / .05); G[2] = yb
        back = bg[0] if own else plate(im, mk, W, H, mem); a, b = off(t - .5 / fps), off(t + .5 / fps); M = int(np.clip(np.ceil(abs(b - a) * H / 5), 1, 24)); acc = np.zeros((H, W, 4), np.float32); ms = np.dstack([cv2.multiply(im, cv2.merge([mk] * 3), scale=1 / 255), mk])
        landed = t > T[-1] + .12
        for g in range(M): cv2.accumulate(cv2.warpAffine(ms, np.float32([[1, 0, 0], [0, 1, off(t + ((g + .5) / M - .5) / fps) * H]]), (W, H)), acc)
        acc /= M; f = fl * float(np.exp(-max(0, age - .03) / .10)) if age < 1 else 0.; base = back.astype(np.float32); low = G[1][..., None]
        sh = float(np.clip(1 + off(t) / .22, 0, 1)); m_ = acc[..., 3]
        if sh > .02 and not landed:                # shadow on the ground, stronger as the car comes down
            q = cv2.warpAffine(mk, np.float32([[1, 0, 0], [0, .16, (G[2] - .012) * H - .16 * G[2] * H + .02 * H]]), (W // 1, H)); q = cv2.resize(cv2.GaussianBlur(cv2.resize(q, (W // 4, H // 4)), (0, 0), 7), (W, H)); base *= 1 - .55 * sh * (q.astype(np.float32) / 255)[..., None]
        if landed: base = im.astype(np.float32); acc[:] = ms
        if f > .01: base = base * (1 + 2.4 * f) + 255 * f * (.10 + .95 * low)
        if age < 1.2 and cr > 0: v = (cracked(G[0], age) * cr)[..., None]; base = base + (255 - np.minimum(base, 255)) * v * .92
        car = acc[..., :3] * (1 + .75 * f) + np.array([10, 18, 30], np.float32) * f * (acc[..., 3:] / 255); o = car + base.clip(0, 255) * (1 - acc[..., 3:] / 255); return o.clip(0, 255).astype(np.uint8), acc[..., 3].clip(0, 255).astype(np.uint8)
    return go
def ripple(e, W, H, P, s, N, D):
    p0 = (moment(e["from"], P) if "from" in e else s["tl_in"] / P["fps"]) - s["tl_in"] / P["fps"]; T = float(e.get("seconds", .45)); pw = float(e.get("power", 1)); cx, cy = e.get("at", [.5, .55]); Y, X = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = X - cx * W, Y - cy * H; R = np.sqrt(dx * dx + dy * dy) + 1; ux, uy = dx / R, dy / R; R /= W; col = np.array(e.get("tint", [255, 250, 226]), np.float32)
    rg = np.random.default_rng(e.get("seed", 2)); wd = np.zeros_like(R)
    for a in (.6, rg.uniform(2.4, 4.6)): wd += np.exp(-((np.arccos(np.clip(ux * np.cos(a) + uy * np.sin(a), -1, 1))) / .42) ** 2)
    def go(i, im, mk):
        t = ((i + .5) / P["fps"] - p0) / T
        if t < 0 or t > 1: return im
        fr = .04 + 1.05 * t ** .8; amp = .040 * pw * (1 - t) ** 1.1 * float(smooth(t / .12)); q = (R - fr) / .16; w = np.exp(-q * q) * np.sin(q * 2.6 + .4) * amp * W; o = cv2.remap(im, X - ux * w, Y - uy * w, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        g = np.exp(-((R - fr * .92) / .10) ** 2) * (.18 + wd) * (1 - t) * .62 * pw; g = g.clip(0, .8)[..., None]; return (o + (col - o) * g * .75).clip(0, 255).astype(np.uint8)
    return go
def glow(e, W, H, P, s, N, D):
    """Lamps, badges and logos of the picture itself light up in their own shape."""
    fps = P["fps"]; t0 = s["tl_in"] / fps; L = []
    for k, a in enumerate(e["at"] if isinstance(e["at"][0], (list, tuple)) else [e["at"]]):
        x, y, w, h = a[:4]; tt = e.get("times"); st = moment(tt[k % len(tt)], P) - t0 if tt else ((moment(e["from"], P) - t0) if "from" in e else .1) + k * float(e.get("step", .16)); c = e.get("colors", [e.get("color", "#dfeaff")]); c = c[k % len(c)].lstrip("#"); L.append((x * W, y * H, w * W, h * H, st, np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32)))
    hold = bool(e.get("hold")); T = float(e.get("seconds", .32)); pw = float(e.get("power", 1)); fl = bool(e.get("flare", True)); end = moment(e["burst"], P) - t0 if e.get("burst") else None
    def go(i, im, mk):
        t = (i + .5) / fps; q = 4; S = np.zeros((H // q, W // q, 3), np.float32); any_ = 0.; core = None
        for x, y, w, h, st, c in L:
            a = t - st
            if a < 0: continue
            b = float(1 - np.exp(-a / .025)); b *= .75 + .25 * np.exp(-a / .12) if hold else float(1 - smooth((a - .10) / max(.05, T - .10)))
            if end is not None and t > end: b *= 1 + 2.2 * float(smooth((t - end) / .16))
            b *= pw
            if b < .01: continue
            any_ += b; x0, y0, x1, y1 = [int(round(v)) for v in (max(0, x), max(0, y), min(W, x + w), min(H, y + h))]; r = im[y0:y1, x0:x1].astype(np.float32); lm = np.abs(r - np.median(r.reshape(-1, 3), 0)).sum(2) * (r.mean(2) + 25) / 255; th = np.percentile(lm, 74); k = np.clip((lm - th) / max(6, np.percentile(lm, 97) - th), 0, 1); yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0]; k = k * np.clip(1.25 - ((xx / max(1, x1 - x0) - .5) ** 2 + (yy / max(1, y1 - y0) - .5) ** 2) * 4.4, 0, 1); k = cv2.GaussianBlur(k.astype(np.float32), (0, 0), max(.8, W / 700))
            if core is None: core = np.zeros((H, W, 3), np.float32)
            core[y0:y1, x0:x1] += k[..., None] * (c * .5 + 150) * 2.4 * b; g = np.zeros((H, W), np.float32); g[y0:y1, x0:x1] = k; g = cv2.resize(g, (W // q, H // q), interpolation=cv2.INTER_AREA); m = float(k.mean() * (x1 - x0) * (y1 - y0)) ** .5; sc = m / q
            for f, a_ in ((.35, 1.1), (1.0, 1.0), (2.4, .9)): S += cv2.GaussianBlur(g, (0, 0), max(1., sc * f))[..., None] * c * a_ * b * (5.5 if f > .5 else 2.5)
            if fl: z = cv2.GaussianBlur(g, (0, 0), sigmaX=max(1, sc * 3.2), sigmaY=max(.6, sc * .05)); S += z[..., None] * c * 5 * b
        if not any_: return im
        o = im.astype(np.float32) * (1 - min(.16, .10 * any_)); add = core + cv2.resize(S, (W, H), interpolation=cv2.INTER_LINEAR); return (255 - (255 - o) * np.exp(-add / 210)).clip(0, 255).astype(np.uint8)
    return go
MAKE = {"world": world, "stack": stack, "drip": drip, "warp": warp, "drop": drop, "ripple": ripple, "glow": glow}

def picture(P, D, s, E, W, H, i0=0, n=None, keep=None):
    """The shot's frames with all its picture effects, in order."""
    fx = [(e["kind"], MAKE[e["kind"]](e, W, H, P, s, s["frames"], D)) for e in E]; mt = frames(D / "mattes" / s["matte"], W, H) if s.get("matte") else None; blank = np.zeros((H, W), np.uint8)
    for i, im in enumerate(frames(D / "shots" / s["baked"], W, H)):
        if n is not None and i >= i0 + n: return
        mk = next(mt, None) if mt else None; mk = blank if mk is None else mk[..., 0].copy()
        for k, f in fx:
            im = f(i, im, mk)
            if k in MOVED:
                im, mk = im
                if keep is not None: keep.append(mk)
        if i >= i0: yield im

def make(job):
    j, e, group, plan, sheet = job; cv2.setNumThreads(1); from make_elements import encoder
    P = json.load(open(plan)); D = Path(plan).parent; W, H = P["size"]; fps = P["fps"]; S = P["shots"]; s = next(x for x in S if x["n"] == e["shot"]); pv = next((x for x in S if x["n"] == e["shot"] - 1), None); k = e["kind"]; f = D / "layers" / f"x{j:02d}_{k}.mov"; ff = encoder(str(f), W, H, fps); seen = []; full = np.full((H, W), 255, np.uint8); own = lambda n: [x for x in group if x["shot"] == n and x["kind"] in PIC]
    def put(im, a, i, N):
        ff.stdin.write(np.dstack([im, a]).tobytes())
        if i in {int(v * (N - 1)) for v in (.03, .2, .4, .6, .8, .97)}: seen.append((f0 + i, cv2.resize(im, (200, round(200 * H / W)), interpolation=cv2.INTER_AREA), cv2.resize(a, (200, round(200 * H / W)), interpolation=cv2.INTER_AREA)))
    if k in PIC:
        f0, N, z = s["tl_in"], s["frames"], .2; E = own(s["n"]); last = 0
        if not any(x["kind"] in ("world", "stack", "drop", "glow") for x in E):                                                   # short ones only need their own stretch
            t = [((moment(x["from"], P) if "from" in x else s["tl_in"] / fps), float(x.get("seconds", .4 if x["kind"] == "drip" else .45 if x["kind"] == "ripple" else .6))) for x in E]; a = max(0, int(min(u for u, _ in t) * fps) - s["tl_in"]); N = min(s["frames"], int(np.ceil(max(u + v for u, v in t) * fps)) - s["tl_in"] + 1) - a; f0 += a
        mp = None; lift = [] if any(x["kind"] in MOVED for x in E) else None                                 # the piled-up car has a new outline; light and words behind it need that
        if lift is not None: mp = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", f"{fps:g}", "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(D / "mattes" / f"s{s['n']:02d}_fx.mp4")], stdin=subprocess.PIPE)
        for i, im in enumerate(picture(P, D, s, E, W, H, f0 - s["tl_in"], N, lift)):
            put(im, full, i, N)
            if mp: mp.stdin.write(lift.pop().tobytes())
        if mp: mp.stdin.close(); mp.wait()
    elif k == "carry":
        N = min(round(float(e.get("seconds", .6)) * fps), s["frames"]); f0, z = s["tl_in"], 2.8; q = next(iter(picture(P, D, pv, own(pv["n"]), W, H, pv["frames"] - 1, 1))); m = one(D / "mattes" / pv["matte"], W, H, pv["frames"] - 1)[..., 0]; L = np.zeros((H, W, 3), np.float32); u = W / 1080
        ys, xs = np.where(m > 128)
        if len(ys) < 200: sys.exit(f"carry into shot {s['n']}: no subject was found at the end of shot {pv['n']}")
        c = np.array([xs.mean(), ys.mean()]); w0 = np.ptp(xs)
        for x, y in e.get("lamps", []): cv2.ellipse(L, (int(x * W), int(y * H)), (int(w0 * .06), int(w0 * .022)), 0, 0, 360, (255, 250, 240), -1, cv2.LINE_AA)
        lit = bloom(L, 1.3) if e.get("lamps") else None; q = cv2.add(q, lit) if lit is not None else q; tl, sc = float(e.get("tilt", -8)), float(e.get("scale", 1.15)); hold = float(e.get("hold", .42)); sx_, sy_ = e.get("shift", [0, .14]); lo = ys.min()
        glow_a = cv2.max(m, lit.max(2)) if lit is not None else m; pr = cv2.multiply(q, cv2.merge([glow_a] * 3), scale=1 / 255); pose = lambda t: (sc * (1 + .05 * t + .35 * d_(t) ** 2), tl * smooth(t / .12) * (1 - .6 * d_(t)), np.array([sx_ * W, sy_ * H * float(smooth(t / .18)) + (H - lo + .1 * H) * d_(t) ** 2.1])); d_ = lambda t: float(np.clip((t - hold) / (1 - hold), 0, 1))
        for i in range(N):
            acc = np.zeros((H, W, 4), np.float32); a, b = pose(i / N)[2][1], pose((i + 1) / N)[2][1]; M = int(np.clip(np.ceil(abs(b - a) / (6 * u)), 1, 16))
            for g in range(M):
                z_, an, sh = pose((i + (g + .5) / M) / N); T = cv2.getRotationMatrix2D((float(c[0]), float(c[1])), -an, z_); T[:, 2] += sh; cv2.accumulate(np.dstack([cv2.warpAffine(pr, T, (W, H)), cv2.warpAffine(glow_a, T, (W, H))]), acc)
            acc /= M; bl = (1.5 + 5.5 * (i / N)) * u * float(smooth((i + 1) / fps / .12)); acc = cv2.GaussianBlur(acc, (0, 0), bl) if bl > .5 else acc; al = acc[..., 3:]; put((acc[..., :3] * 255 / np.maximum(al, 1)).clip(0, 255).astype(np.uint8), al[..., 0].clip(0, 255).astype(np.uint8), i, N)
    elif k in ("rise", "emerge"):                 # the new shot's car comes in over the old shot and is exactly in its place when the background changes
        N = min(round(float(e.get("seconds", .45 if k == "rise" else .16)) * fps), pv["frames"] - 1); f0, z = s["tl_in"] - N, 2.8; q = next(iter(picture(P, D, s, [x for x in own(s["n"]) if x["kind"] == "world"], W, H, 0, 1))).copy(); m = one(D / "mattes" / s["matte"], W, H, 0)[..., 0]; ys, xs = np.where(m > 128)
        if len(ys) < 200: sys.exit(f"{k} into shot {s['n']}: no subject was found in its first frame")
        m = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8)), (0, 0), .9); pr = np.dstack([cv2.multiply(q, cv2.merge([m] * 3), scale=1 / 255), m]); way = float(e.get("way", (H - ys.min()) / H + .04)) * H; side = {"up": (0, 1), "down": (0, -1), "left": (1, 0), "right": (-1, 0)}[e.get("move", "up")]; way = way if side[1] > 0 else (ys.max() + .04 * H if side[1] else (W - xs.min() if side[0] > 0 else xs.max()) + .04 * W)
        if k == "emerge": ax, ay = e["at"][0] * W, e["at"][1] * H; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); R = np.hypot(X - ax, (Y - ay) * 1.3); far = float(R[m > 128].max()); ed_ = cv2.Canny(cv2.GaussianBlur(q, (0, 0), 1.2), 60, 140); ed_ = cv2.bitwise_and(cv2.dilate(ed_, np.ones((2, 2), np.uint8)), m).astype(np.float32) / 255; rim_ = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8)).astype(np.float32) / 255
        for i in range(N):
            if k == "rise":
                pos = lambda t: way * float(np.exp(-np.clip(t / N, 0, 1) * 4.6) - np.exp(-4.6) * np.clip(t / N, 0, 1)); a, b = pos(i), pos(i + 1); M = int(np.clip(np.ceil(abs(a - b) / 5), 1, 24)); acc = np.zeros((H, W, 4), np.float32)
                for g in range(M): v = pos(i + (g + .5) / M); cv2.accumulate(cv2.warpAffine(pr, np.float32([[1, 0, side[0] * v], [0, 1, side[1] * v]]), (W, H)), acc)
                acc /= M; al = acc[..., 3:]; put((acc[..., :3] * 255 / np.maximum(al, 1)).clip(0, 255).astype(np.uint8), al[..., 0].clip(0, 255).astype(np.uint8), i, N)
            else:
                t = (i + 1) / N; fr = far * 1.08 * t ** 1.4; ins = np.clip((fr - R) / (.10 * W), 0, 1); band = np.exp(-((R - fr) / (.13 * W)) ** 2); ln = ((ed_ * .8 + rim_) * ins + band * (m / 255.) * .55) * (1.1 - .45 * t); li = bloom(np.dstack([ln * 215, ln * 236, ln * 255]).clip(0, 255), .8); body = (m / 255.) * ins * smooth(t / .9); sp = np.exp(-(R / (.10 * W * (1 + t))) ** 2) * (1 - t * .6)
                li = np.maximum(li.astype(np.float32), np.dstack([sp * 235, sp * 245, sp * 255])); la = li.max(2) / 255.; al = 1 - (1 - body) * (1 - la); c = (q * (body * (1 - la))[..., None] + li) / np.maximum(al, 1e-3)[..., None]; put(c.clip(0, 255).astype(np.uint8), (al * 255).clip(0, 255).astype(np.uint8), i, N)
    else:                                         # portal
        ld = min(round(float(e.get("lead", .2)) * fps), pv["frames"] - 1); af = min(round(float(e.get("seconds", .42)) * fps), s["frames"]); N, z, f0 = ld + af, 2.9, s["tl_in"] - ld
        if "points" in e: pt = np.array(e["points"], float) * [W, H]
        elif e.get("round") or e.get("rim"): x, y, w, h = e["at"]; q_ = np.linspace(0, 2 * np.pi, 72, endpoint=False); pt = np.c_[(x + w / 2 + np.cos(q_) * w / 2) * W, (y + h / 2 + np.sin(q_) * h / 2) * H]
        else: x, y, w, h = e["at"]; x, y, w, h = x * W, y * H, w * W, h * H; pt = np.array([[x, y + .30 * h], [x + .30 * w, y], [x + .95 * w, y + .12 * h], [x + w, y + .55 * h], [x + .72 * w, y + h], [x + .15 * w, y + .85 * h]])
        c = (pt.min(0) + pt.max(0)) / 2; sz = np.ptp(pt, axis=0); z0 = float(np.clip(max(1.35 * W / sz[0], .55 * H / sz[1]), 2, 11)); z1 = min(z0 * 2.6, 26); tb = max(1, ld)
        zoom = lambda t: float(np.exp(np.log(z0) * (np.exp(-t / (af * .24)) - np.exp(-1 / .24)) / (1 - np.exp(-1 / .24)))) if t >= 0 else float(np.exp(np.log(z0) + (np.log(z1) - np.log(z0)) * (-t / tb) ** 1.3)); mid = np.array([W / 2, H / 2]); wgt = lambda v: np.clip(np.log(v) / np.log(z0), 0, 1)
        old = frames(D / "shots" / pv["baked"], W, H, pv["frames"] - ld) if not own(pv["n"]) else picture(P, D, pv, own(pv["n"]), W, H, pv["frames"] - ld, ld); new = picture(P, D, s, own(s["n"]), W, H, 0, af); cur = next(new).copy(); behind = None; small = {}
        for i in range(N):
            t = i - ld
            if t < 0: behind = next(old).copy()
            elif t > 0: cur = next(new).copy()
            a, b = zoom(t - .5), zoom(t + .5); far = np.hypot(W, H) / 2; M = int(np.clip(np.ceil(abs(np.log(b / a)) * far / (6 * W / 1080)), 1, 36)); acc = np.zeros((H, W, 3), np.float32)
            for g in range(M):
                v = zoom(t - .5 + (g + .5) / M); p = mid * wgt(v) + c * (1 - wgt(v)); T = np.float32([[v, 0, p[0] - v * c[0]], [0, v, p[1] - v * c[1]]]); o = cv2.warpAffine(cur, T, (W, H), flags=cv2.INTER_CUBIC if v > 1.5 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
                hz = np.zeros((H, W), np.uint8); cv2.fillPoly(hz, [np.round((pt * v + T[:, 2]) * 16).clip(-2e6, 2e6).astype(np.int32)], 255, cv2.LINE_AA, 4); hz = cv2.GaussianBlur(hz, (0, 0), max(.8, .35 * v))
                gone = 1. if e.get("rim") else 1 - float(smooth((t / af - .62) / .30)); hz = cv2.convertScaleAbs(hz, alpha=gone) if gone < 1 else hz; r = min(1., (v / z0) ** .62); r = max(r, (np.ptp(pt, axis=0) * v / [W, H]).max() * 1.3) if t >= 0 else 1.; q_ = 1 if r > .6 else 2 if r > .3 else 4; bs = small.setdefault(q_, cv2.resize(behind, (W // q_, H // q_), interpolation=cv2.INTER_AREA)) if t >= 0 else behind; q_ = W / bs.shape[1]; B = cv2.warpAffine(bs, np.float32([[r * q_, 0, p[0] - r * W / 2], [0, r * q_, p[1] - r * H / 2]]), (W, H), borderMode=cv2.BORDER_REPLICATE) if r < .999 else behind; cv2.accumulate(mix(o, B, hz), acc)
            im = (acc / M).clip(0, 255).astype(np.uint8)
            if e.get("rim") and t >= 0 and t / af > .45:                # the new wheel's own rim rolls in from the side and closes the gap
                sx, sy = np.ptp(pt, axis=0) / 2; v = zoom(t + .5); p = mid * wgt(v) + c * (1 - wgt(v)); T0 = np.float32([[v, 0, p[0] - v * c[0]], [0, v, p[1] - v * c[1]]]); hz = np.zeros((H, W), np.uint8); cv2.fillPoly(hz, [np.round((pt * v + T0[:, 2]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); go_ = lambda u: 2.15 * (1 - float(smooth((u / af - .45) / .50))) ** 1.5; a, b = go_(t), go_(t + 1); M = int(np.clip(np.ceil(abs(b - a) * sx * v / 4), 1, 24)); acc = np.zeros((H, W, 4), np.float32); disc = np.zeros((H, W), np.uint8); cv2.fillPoly(disc, [np.round(pt * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); pr = np.dstack([cv2.multiply(cur, cv2.merge([disc] * 3), scale=1 / 255), disc])
                for g in range(M):
                    r = a + (b - a) * (g + .5) / M; an = r * (sx / max(sx, sy)); A = np.array([[np.cos(an), -np.sin(an) * sx / sy], [np.sin(an) * sy / sx, np.cos(an)]]) * v; q = p + [r * sx * v * (1 if e.get("side", "right") == "right" else -1), 0] - A @ c; cv2.accumulate(cv2.warpAffine(pr, np.float32(np.c_[A, q]), (W, H)), acc)
                acc /= M; al = acc[..., 3:] * (hz[..., None] / 255.); full_ = im.astype(np.float32) * (1 - al / 255) + acc[..., :3] * (hz[..., None] / 255.); im = full_.clip(0, 255).astype(np.uint8)
            put(im, full, i, N)
    ff.stdin.close()
    if ff.wait(): sys.exit(f"Could not write {f}")
    row = None
    if sheet and seen:
        row = []
        for q, im, a in seen: x = next(x for x in S if x["tl_in"] <= q < x["tl_out"]); bg = one(D / "shots" / x["baked"], 200, im.shape[0], q - x["tl_in"]); row.append(mix(bg, im, a))
        while len(row) < 6: row.append(np.zeros_like(row[0]))
        row = np.hstack(row[:6])
    names = "+".join(x["kind"] for x in own(s["n"])) if k in PIC else k
    return j, f"effect {j}: {names} {'into' if k in CUT else 'on'} shot {s['n']}, {f0 / fps:.2f}-{(f0 + N) / fps:.2f} s", {"file": f.name, "name": f"{names} s{s['n']:02d}", "look": names, "tl_in": int(f0), "frames": int(N), "z": z}, row

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("plan"); ap.add_argument("looks"); ap.add_argument("--sheet"); a = ap.parse_args()
    P = json.load(open(a.plan)); E = json.load(open(a.looks, encoding="utf-8")).get("effects", []); by = {s["n"]: s for s in P["shots"]}; (Path(a.plan).parent / "layers").mkdir(exist_ok=True); jobs = []; done = set()
    for j, e in enumerate(E, 1):
        k, n = e.get("kind"), e.get("shot"); say = lambda t: sys.exit(f"effect {j}: {t}")
        if k not in CUT + PIC: say(f"unknown kind {k!r}; use {', '.join(CUT + PIC)}")
        if n not in by: say(f"there is no shot {n}")
        if k in CUT and n - 1 not in by: say("needs a shot before it")
        if k == "portal" and not (e.get("at") or e.get("points")): say('portal needs "at": [left, top, width, height] of the gap, read off a still of the shot')
        if k == "glow" and not e.get("at"): say('glow needs "at": [left, top, width, height] of the lamp or badge, or a list of them')
        if k == "emerge" and not e.get("at"): say('emerge needs "at": [x, y], the lamp in the last frame of the shot before')
        m = n - 1 if k == "carry" else n
        if k in ("carry", "world", "stack", "drip", "drop", "rise", "emerge") and not by[m].get("matte"): say(f"shot {m} has no cutout yet: run bake_shots.py with --looks first")
        if k in PIC:                              # several on one shot are worked into one clip, in the order written
            if n in done: continue
            done.add(n)
        jobs.append((j, e, E, a.plan, bool(a.sheet)))
    if not jobs: raise SystemExit('looks.json has no "effects" list')
    new = []; rows = []
    with Pool(min(os.cpu_count() or 2, len(jobs))) as pool:
        for j, msg, lay, row in pool.imap(make, jobs): print(msg, flush=True); new.append(lay); rows += [row] if row is not None else []
    P = json.load(open(a.plan)); up = {e["shot"] for e in E if e["kind"] in MOVED}
    for s in P["shots"]:
        s.pop("matte_fx", None)
        if s["n"] in up: s["matte_fx"] = f"s{s['n']:02d}_fx.mp4"
    json.dump(P, open(a.plan, "w"), indent=1); add_layers(a.plan, new, "effect")
    if a.sheet and rows: cv2.imwrite(a.sheet, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
