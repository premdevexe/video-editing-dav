#!/usr/bin/env python3
"""Neon and light round the subject, as finished overlay clips with transparency. bake_shots.py --looks cuts the subjects out first.
  python3 make_light.py plan/plan.json looks.json [--sheet light.jpg] [--only 1,2]
looks.json, part "light": a list.
  {"kind": "outline",   "shot": 4, "color": "#ffffff,#ff7a1a", "draw": 0.45, "dim": 0.45}    a line of light runs round the subject
  {"kind": "backlight", "shot": 5, "color": "#ff7a14", "dim": 0.75}                          dark room, coloured light behind it
  {"kind": "neon",      "shot": 6, "shape": "ring", "color": "#ff1f8f,#22d3ff"}              neon tubes behind it: ring frame triangle bars arrow
  {"kind": "pillars",   "shot": 7, "color": "#ff9a1e", "dim": 0.6, "height": 0.23}           its top edge shoots up as blocks of light
Two colours, comma between: top and bottom, or left and right for neon. from / to: default the whole shot. "pulse": how much it jumps on
each beat, 0 to 1. "box" for neon: left, top, width, height; default: fitted round the subject. "power" 0.5 to 2: strength of the glow."""
import argparse, json, os, subprocess, sys
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from motion import add_layers, carried, moment
hx = lambda c: np.array([int(c.strip().lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
smooth = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))
KINDS = {"outline": 2, "backlight": 1, "neon": 1, "pillars": 1}

def glow(L, u, parts=((6, .6), (20, .55), (60, .6))):
    """Light spread round bright parts: worked out small, returned at a quarter of the size."""
    h, w = L.shape[:2]; q = cv2.resize(L, (w // 4, h // 4), interpolation=cv2.INTER_AREA); return sum(cv2.GaussianBlur(q, (0, 0), r * u / 4) * k for r, k in parts)
def up(a, shape): return cv2.resize(a, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR).reshape(shape[0], shape[1], -1)
def tubes(shape, box, W, H, wd):                 # neon shapes as a drawing of their centre lines
    im = np.zeros((H, W), np.uint8); x, y, w, h = box[0] * W, box[1] * H, box[2] * W, box[3] * H; p = lambda *q: np.round(np.array(q) * 16).astype(np.int32); t = max(2, round(wd)); line = lambda pts, c: cv2.polylines(im, [p(*pts)], c, 255, t, cv2.LINE_AA, 4)
    if shape == "ring": cv2.ellipse(im, (int((x + w / 2) * 16), int((y + h / 2) * 16)), (int(w / 2 * 16), int(h / 2 * 16)), 0, 0, 360, 255, t, cv2.LINE_AA, 4)
    elif shape == "frame": g = .07 * w; line([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], True); line([(x + g, y + g), (x + w - g, y + g), (x + w - g, y + h), (x + g, y + h)], False)
    elif shape == "triangle": line([(x + w / 2, y), (x + w, y + h), (x, y + h)], True)
    elif shape == "bars": [line([(x + w * (i + .5) / 6, y + h * (.0 if i in (1, 4) else .14)), (x + w * (i + .5) / 6, y + h)], False) for i in range(6)]
    elif shape == "arrow": [line([(x + w * (.02 + .24 * i), y), (x + w * (.26 + .24 * i), y + h / 2), (x + w * (.02 + .24 * i), y + h)], False) for i in range(4)]
    else: sys.exit(f"unknown neon shape {shape!r}; use ring, frame, triangle, bars, arrow")
    return im

def make(job):
    j, e, plan, sheet = job; cv2.setNumThreads(1); from make_matte import video
    P = json.load(open(plan)); D = Path(plan).parent; W, H = P["size"]; fps = P["fps"]; u = W / 1080; s = next((x for x in P["shots"] if x["n"] == e["shot"]), None); kind = e["kind"]
    if not s: return j, f"light {j}: there is no shot {e['shot']}", None, None, 1
    if not s.get("matte"): return j, f"light {j}: run bake_shots.py with --looks first", None, None, 1
    f0 = max(s["tl_in"], round(moment(e.get("from", f"s{s['n']}"), P) * fps)); f1 = min(s["tl_out"], round(moment(e.get("to", f"e{s['n']}"), P) * fps)); N = f1 - f0; M = [x[..., 0] for x in video(D / "mattes" / s.get("matte_fx", s["matte"]))]; o = f0 - s["tl_in"]
    if N < 2: return j, f"light {j}: it ends before it starts", None, None, 1
    pic = video(D / "shots" / s["baked"]) if kind == "pillars" or sheet else None; col = [hx(c) for c in e.get("color", {"outline": "#ffffff,#ff7a1a", "backlight": "#ff7a14", "neon": "#ff1f8f,#22d3ff", "pillars": "#ff9a1e"}[kind]).split(",")]; c0, c1 = col[0], col[-1]
    pw = float(e.get("power", 1)); dim = float(e.get("dim", {"outline": .35, "backlight": .72, "neon": .45, "pillars": .6}[kind])); pulse = float(e.get("pulse", .35)); beats = np.array(P.get("beats") or [-9.]); mid = M[o + N // 2]; ys, xs = np.where(mid > 128)
    if not len(xs): return j, f"light {j}: the cutout of shot {s['n']} is empty; look at plan/mattes/s{s['n']:02d}.jpg", None, None, 1
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; r = np.random.default_rng(e.get("seed", 3)); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); draw = float(e.get("draw", 0)); wd = float(e.get("width", .0042 if kind == "outline" else .012)) * W
    if kind == "neon":
        shp = e.get("shape", "ring"); bw, bh = (x1 - x0) / W, (y1 - y0) / H; m_ = {"ring": 1.02, "triangle": 1.35}.get(shp, 1.12); bx = e.get("box")
        if not bx: w_ = min(.92, bw * m_); h_ = w_ * W / H if shp in ("ring", "triangle") else max(bh * 1.9, w_ * W / H * (1.0 if shp == "frame" else .55)); h_ = min(h_, .62); bx = [np.clip(cx / W - w_ / 2, .02, .98 - w_), max(.05, y1 / H - h_ * (.80 if shp == "ring" else .93)), w_, h_]
        T = tubes(shp, bx, W, H, wd); d = cv2.distanceTransform((T < 128).astype(np.uint8), cv2.DIST_L2, 3); core = np.exp(-(d / (wd * .28)) ** 2)[..., None]; side = smooth((xx - bx[0] * W) / (bx[2] * W))[..., None]; base = c0 * (1 - side) + c1 * side; t_ = (T.astype(np.float32) / 255)[..., None]; tube = (base * (1 - .62 * core) + .62 * core) * t_
        G0 = glow(t_ * base, u, ((8, .9), (30, .9), (110, 1.5))); fl = y1 + .004 * H; ref = cv2.warpAffine(tube, np.float32([[1, 0, 0], [0, -.55, fl * 1.55]]), (W, H)); ref = cv2.GaussianBlur(cv2.resize(ref, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 5 * u, sigmaY=16 * u); g_ = smooth((yy[::4, ::4][:H // 4, :W // 4] - fl) / (.01 * H))[..., None] * np.exp(-np.clip(yy[::4, ::4][:H // 4, :W // 4] - fl, 0, None) / (.16 * H))[..., None]; ref = ref * g_ * 1.5
    if kind == "pillars":                         # blocks of sorted pixels with ragged tops: a tall curtain behind, a lower and paler one in front
        n = x1 - x0 + 1; grain = lambda w: np.repeat(r.uniform(0, 1, n // w + 2), w)[r.integers(w):][:n]; fine = max(1, round(2.2 * u)); reach = float(e.get("height", .23)) * H; sheets = []
        for tall, pale in ((1., .15), (.62, .55), (.42, .8)):
            h_, hot, q_ = np.zeros(n), np.zeros(n), 0
            while q_ < n:
                w = max(8, int(n * r.uniform(.045, .19))); c = slice(q_, min(n, q_ + w)); v = np.linspace(-1, 1, w)[:c.stop - c.start]; mid_ = 1 - abs((q_ + w / 2) / n - .5) * 1.1; on = r.random() < (.86 if tall == 1 else .6)
                h_[c] = on * tall * mid_ * r.uniform(.55, 1) * (1 + .22 * r.uniform(-1, 1) * v - .16 * r.uniform(0, 1) * v * v); hot[c] = r.uniform(.45, 1); q_ += w + int(n * r.uniform(0, .015))
            h_ *= 1 + .13 * grain(fine) ** 2 + .30 * (grain(fine) > .965); lone = (grain(fine) > .985) * r.uniform(.5, 1, n) * tall; h_ = np.maximum(h_, lone); sheets.append((h_, hot * (.72 + .28 * grain(fine)), pale, r.uniform(0, 6.3, n)))
        tip, core_, low = c0 ** .28, c0 ** .62, c0 ** .5; way = np.array([(carried(s, o + i + .5) @ [cx, cy, 1])[0] - cx for i in range(N)]); way -= way[N // 2]; own = np.full(N, np.nan)      # the curtain travels with the subject: the cut's move plus its own
        for i in range(N):
            c_ = np.where((M[min(o + i, len(M) - 1)] > 128).any(0))[0]
            if len(c_) and c_[0] > 2 and c_[-1] < W - 3: own[i] = (c_[0] + c_[-1]) / 2 - cx - way[i]
        g_ = ~np.isnan(own); way += np.convolve(np.pad(np.interp(np.arange(N), np.where(g_)[0], own[g_]), 3, "edge"), np.ones(7) / 7, "valid") if g_.any() else 0
    f = D / "layers" / f"l{j:02d}_{kind}.mov"; q = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba64le", "-s", f"{W}x{H}", "-r", f"{fps:g}", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "prores_ks", "-profile:v", "4", "-qscale:v", "12", "-alpha_bits", "8", "-pix_fmt", "yuva444p10le", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(f)], stdin=subprocess.PIPE)
    pick = sorted({min(N - 1, int(v * N)) for v in (.05, .15, .3, .5, .75, .95)}); pics = {}
    for i in range(N):
        t = (f0 + i + .5) / fps; ago = t - beats[beats <= t + .02].max(initial=-9); amp = pw * (1 + pulse * np.exp(-max(ago, 0) / .11)) * (1 - pulse * .3); m = M[min(o + i, len(M) - 1)]; a = m.astype(np.float32)[..., None] / 255; age = (i + .5) / fps; left = (N - i) / fps
        fade = float(smooth(age / .10) * (smooth(left / .08) if e.get("fade_out", f1 < s["tl_out"]) else 1)); Q = (H // 4, W // 4)
        if kind == "outline":
            b = (cv2.GaussianBlur(m, (0, 0), 1.6 * u) > 118).astype(np.uint8); d = np.minimum(cv2.distanceTransform(1 - b, cv2.DIST_L2, 3), 60) - np.minimum(cv2.distanceTransform(b, cv2.DIST_L2, 3), 60); ln = np.exp(-((d - 1.5 * u) / (wd * .62)) ** 2); v = smooth((yy - y0) / max(1, y1 - y0)); C = (c0 * (1 - v[..., None]) + c1 * v[..., None])
            if draw: th = (np.arctan2(xx - cx, -(yy - cy)) / (2 * np.pi) + float(e.get("start", .62))) % 1; p = min(1, age / draw) ** .85 * 1.06; ln = ln * (1 - smooth((th - p) / .05 + 1)) if p < 1.06 else ln; head = np.exp(-((th - p) / .02) ** 2) * (p < 1.05); ln = ln * (1 + 1.4 * head)
            core = ln[..., None] * (C * .55 + .45); G = glow(ln[..., None] * C, u, ((5, 1.3), (18, 1.6), (56, 2.3))) * amp; L = core * min(1.25, .8 + .3 * amp) + up(G, (H, W)); under = (1 - a) * dim * float(smooth(age / .2)); hide = 1.
        elif kind == "backlight":
            q4 = cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; g = cv2.GaussianBlur(q4, (0, 0), 26 * u) * .9 + cv2.GaussianBlur(q4, (0, 0), 62 * u) * 1.5; sp = (.55 + .45 * np.clip(1.3 - (yy[::4, ::4][:Q[0], :Q[1]] - y0) / max(1, y1 - y0) * .9, 0, 1)); G = np.clip(g * sp, 0, None)[..., None]; G = c0 * G + (c1 * .4 + .6) * np.clip(G - .55, 0, 1) * .7; L = up(G * amp * .95, (H, W)); under = np.full((H, W, 1), dim * float(smooth(age / .18)), np.float32); hide = 1 - a
        elif kind == "neon":
            x = age / .42; on = float(np.interp(x, [0, .10, .13, .30, .33, .46, .50, .62, .66, 1], [0, 0, .85, .7, .08, .08, 1, .75, .5, 1])) if x < 1 and e.get("flicker", True) else 1.; A = amp * on; tube_, G0_, ref_ = tube, G0, ref
            if s.get("pose"):                     # the tubes stand in the scene: they travel and blur with the cut
                k = o + i; p0, p1 = carried(s, k), carried(s, k + 1); c9 = np.array([[bx[0] * W, bx[1] * H, 1], [(bx[0] + bx[2]) * W, (bx[1] + bx[3]) * H, 1]]).T; dd = float(np.hypot(*((p1 - p0) @ c9)[:2]).max()); n_ = int(np.clip(np.ceil(dd / 5), 1, 12)); q4 = np.diag([.25, .25, 1.])
                if np.abs(p0 - np.eye(3)).max() > 2e-3 or dd > .3:
                    Z = [carried(s, k + (v + .5) / n_) for v in range(n_)]; tube_ = sum(cv2.warpPerspective(tube, z, (W, H)) for z in Z) / n_; G0_ = sum(cv2.warpPerspective(G0, q4 @ z @ np.linalg.inv(q4), (W // 4, H // 4)) for z in Z[:: max(1, n_ // 3)]) / len(Z[:: max(1, n_ // 3)]); ref_ = cv2.warpPerspective(ref, q4 @ Z[n_ // 2] @ np.linalg.inv(q4), (W // 4, H // 4)).reshape(ref.shape)
            L = tube_ * min(1.1, .35 + .75 * A) * (1 - a) + up(G0_ * A * .8, (H, W)) * (1 - .78 * a) + up(ref_ * A * .8, (H, W)) * (1 - a); under = (1 - a) * dim * float(smooth(age / .15)); hide = 1.
        else:
            rise = 1 - (1 - min(1, age / .26)) ** 3; fall = float(smooth(left / .22)); X0 = x0 + int(round(way[i])); xa, xb = max(0, X0), min(W, X0 + n)
            if xb - xa < 2: q.stdin.write(bytes(W * H * 8)); continue
            on = slice(xa - X0, xb - X0); mm = m[:, xa:xb] > 128; has = mm.any(0); top = np.where(has, mm.argmax(0), y1).astype(np.float32); ya = max(0, int(top.min() - reach * 1.5)); Y = yy[ya:y1 + 1, :xb - xa]
            F = pic[min(o + i, len(pic) - 1)]; edge = F[np.clip(top + 8 * u, 0, H - 1).astype(int), np.arange(xa, xb)].astype(np.float32) / 255; edge = cv2.GaussianBlur(edge[None], (0, 0), 2)[0]; edge = edge / (edge.max(1, keepdims=True) + .15); keep = np.ones((y1 + 1 - ya, xb - xa, 3), np.float32)
            for h_, hot, pale, ph in sheets:
                h_, hot, ph = h_[on], hot[on], ph[on]; hp = (np.maximum(h_, 1e-3) * reach * rise * fall * (1 + .10 * min(age, 1)) * (.985 + .015 * np.sin(t * 31 + ph))).astype(np.float32); z = (top + 6 * u - Y) / hp; body = np.clip((1 - z) * hp / 1.5, 0, 1) * (z > 0) * has * (h_ > .01)
                v = smooth((z - .12) / .62) * (1 - pale) + .55 * pale; heat = smooth((z - .45) / .5) * hot; mixd = (low * .62 + .38 * edge)[None] * (1 - v[..., None]) + core_ * v[..., None]; colr = mixd * (1 - heat[..., None]) + tip * heat[..., None]
                keep *= 1 - np.clip(colr * (body * hot * (.22 + .95 * v))[..., None], 0, .985)
            L = np.zeros((H, W, 3), np.float32); L[ya:y1 + 1, xa:xb] = (1 - keep) * 1.5
            L = (L + up(glow(L * c0 ** 1.25, u, ((6, .5), (26, .9), (90, 1.9), (200, 1.5))) * amp, (H, W))) * fall ** .5; under = np.full((H, W, 1), dim * min(rise, fall), np.float32) * (1 - a); hide = 1 - a
        L = 1 - np.exp(-1.35 * np.clip(L * fade, 0, None)); la = L.max(2, keepdims=True); al = (1 - (1 - under * fade) * (1 - la)) * hide; rgb = np.where(al > .003, L * hide / np.maximum(al, .003), c0).clip(0, 1); q.stdin.write((np.dstack([rgb, np.where(al > .003, al, 0)]) * 65535).astype(np.uint16).tobytes())
        if sheet and i in pick: bg = pic[min(o + i, len(pic) - 1)].astype(np.float32) / 255; z_ = bg * (1 - al) + rgb * al; pics[i] = (cv2.resize(z_, (270, round(270 * H / W)), interpolation=cv2.INTER_AREA).clip(0, 1) * 255).astype(np.uint8)
    q.stdin.close(); q.wait()
    return j, f"light {j}: {kind}{' ' + e.get('shape', 'ring') if kind == 'neon' else ''} on shot {s['n']}, {f0 / fps:.2f}-{f1 / fps:.2f} s", {"file": f.name, "name": f"{kind} s{s['n']:02d}", "look": kind, "tl_in": f0, "frames": N, "z": KINDS[kind]}, np.hstack([pics[i] for i in pick]) if pics else None, 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("plan"); ap.add_argument("looks"); ap.add_argument("--sheet"); ap.add_argument("--only"); a = ap.parse_args()
    T = json.load(open(a.looks, encoding="utf-8")).get("light", []); only = {int(x) for x in a.only.split(",")} if a.only else None; (Path(a.plan).parent / "layers").mkdir(exist_ok=True); new, rows, jobs = [], [], []
    if not T: sys.exit('looks.json has no "light" list')
    for j, e in enumerate(T, 1):
        if e.get("kind") not in KINDS: sys.exit(f"light {j}: unknown kind {e.get('kind')!r}; use {', '.join(KINDS)}")
        if not only or j in only: jobs.append((j, e, a.plan, bool(a.sheet)))
    with Pool(min(os.cpu_count() or 2, len(jobs))) as pool:
        for j, msg, lay, row, bad in pool.imap(make, jobs):
            print(msg, flush=True)
            if bad: pool.terminate(); sys.exit(1)
            new.append(lay); rows += [row] if row is not None else []
    add_layers(a.plan, new, "light")
    if a.sheet and rows: cv2.imwrite(a.sheet, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
