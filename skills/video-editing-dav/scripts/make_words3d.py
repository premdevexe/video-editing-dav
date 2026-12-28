#!/usr/bin/env python3
"""Words standing in the scene as thick 3D blocks, one more on every word of the song, while the camera backs away from them: look "scene3d"
of make_text.py, copied from the orange M5 reel. Not run by itself; put this into the "text" list of looks.json:
  {"look": "scene3d", "from": "s1", "to": "e1", "words": ["I", "WAS", "BORN", {"t": "READY", "at": "b2.5"}]}
Each word takes the next of the reel's places. Any of these may be set per word instead:
  t text, at its time, x y centre and w h largest width and height as shares of the frame, near 1 = as far as the subject, 3 = close to the
  camera, yaw pitch roll in degrees, behind true, face and side colours
For all words: face "#f4f2ef", side "#d5122c", thick 0.55 of the letter height, font, camera "match" (follows the shot's own movement) or
{"pull": 0.5}, in_time 0.14, out "through" (the camera rushes through the words) fade none, out_time 0.22."""
import re, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from motion import moment
# centre x, y, largest width, height, near, yaw, pitch, roll, behind: read off the reel's frames, where the whole stack stands
SLOTS = [(.45, .405, .42, .085, 1.0, 8, 0, -3, True), (.16, .50, .24, .075, 1.15, -16, 0, -4, False), (.82, .485, .30, .080, 1.15, 14, 0, -2, False), (.50, .60, .46, .090, 1.35, 8, 0, -4, False),
         (.24, .69, .44, .125, 1.8, -30, 4, -20, False), (.66, .665, .30, .110, 1.7, 14, 0, -6, False), (.44, .275, .74, .150, 2.2, 14, -6, -32, False), (.72, .765, .54, .130, 2.5, 10, 0, 0, False),
         (.40, .845, .72, .190, 3.0, 10, 0, 0, False)]
hx = lambda c: np.array([int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
land = lambda x: 1 - np.exp(-5.2 * np.clip(x, 0, 1)) + np.exp(-5.2) * np.clip(x, 0, 1)

class Block:
    """One word: its front picture and the colours of its sides."""
    def __init__(b, w, e, W, H, j):
        from make_text import clusters, face, has
        b.w = w; x, y, mw, mh, b.near, yaw, pitch, roll, bh = SLOTS[min(j, len(SLOTS) - 1)] if j < len(SLOTS) else (.5, .5, .5, .1, 2, 0, 0, 0, False); g = lambda k, d: w.get(k, d)
        b.c = np.array([g("x", x) * W, g("y", y) * H]); b.near = float(g("near", b.near)); b.behind = bool(g("behind", bh)); fnt = g("font", e.get("font", "Anton")); PX = 420; fonts = [face(fnt, PX), face("BalooThambi2-ExtraBold-tamil", round(PX * 1.12)), face("BalooThambi2-ExtraBold-latin", PX), face("Montserrat-Black", round(PX * .9))]
        runs = []                                # letters the font lacks (Tamil, the rupee sign) come from another one
        for c in clusters(w["t"]):
            f = next((q for q in fonts if has(q, c[0])), fonts[0])
            if runs and runs[-1][1] is f: runs[-1][0] += c
            else: runs.append([c, f])
        L = sum(f.getlength(t) for t, f in runs); im = Image.new("L", (int(L) + 240, PX * 3)); d = ImageDraw.Draw(im); q = 120.
        for t, f in runs: d.text((q, PX * 2), t, font=f, fill=255, anchor="ls"); q += f.getlength(t)
        m = np.array(im); ys, xs = np.where(m > 100); m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; k = min(g("w", mw) * W / m.shape[1], g("h", mh) * H / m.shape[0]); b.size = np.array([m.shape[1] * k, m.shape[0] * k]); r = min(1.6, 1200 / max(b.size)); pad = 12
        m = cv2.copyMakeBorder(cv2.resize(m, (max(4, round(b.size[0] * r)), max(4, round(b.size[1] * r))), interpolation=cv2.INTER_AREA), pad, pad, pad, pad, cv2.BORDER_CONSTANT); b.m = m; h, w_ = m.shape; b.tex = np.array([[1 / r, 0, -w_ / 2 / r], [0, 1 / r, -h / 2 / r], [0, 0, 1]])
        s = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.5); gx, gy = -cv2.Sobel(s, cv2.CV_32F, 1, 0), -cv2.Sobel(s, cv2.CV_32F, 0, 1); n = np.sqrt(gx * gx + gy * gy) + 1e-3; lit = .30 + .70 * np.clip((-.45 * gx - .89 * gy) / n, 0, 1) + .30 * np.clip(-gx / n, 0, 1)          # light from the upper left
        b.side = (hx(g("side", e.get("side", "#d5122c"))) * np.clip(lit, 0, 1.08)[..., None]).clip(0, 255).astype(np.uint8); ds = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5) / (h * .018); rim = np.clip(1 - ds, 0, 1) * (n > 2)
        f = hx(g("face", e.get("face", "#f4f2ef"))) * (1 - .10 * np.linspace(0, 1, h)[:, None, None]) * (1 - .16 * rim * np.clip((.45 * gx + .89 * gy) / n, 0, 1) + .05 * rim)[..., None]; yw = np.radians(g("yaw", yaw)); f = f * (1 - .10 * abs(np.sin(yw))); b.front = f.clip(0, 255).astype(np.uint8)
        a, p, z = yw, np.radians(g("pitch", pitch)), np.radians(g("roll", roll)); Ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); Rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]]); Rz = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]]); b.R = Rz @ Rx @ Ry
        b.thick = float(g("thick", e.get("thick", .55))) * b.size[1]
    def hom(b, P, k, d, C, F, turn):
        """Front picture px -> frame px for the slice at depth d behind the front."""
        R = turn @ b.R; A = np.column_stack([R[:, 0], R[:, 1], R[:, 2] * d]) * k; o = np.array([P[0] - C[0], P[1] - C[1], F]); A[:, 2] += o; K = np.array([[F, 0, C[0]], [0, F, C[1]], [0, 0, 1.]]); return K @ A @ b.tex
    def draw(b, im, al, P, k, C, F, turn, op):
        H, W = al.shape; h, w = b.m.shape; q = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1.]]).T; ends = []
        for d in (0, b.thick):
            z = b.hom(P, k, d, C, F, turn) @ q
            if z[2].min() < F * .12: return
            ends.append((z[:2] / z[2]).T)
        a = np.vstack(ends); x0, y0 = np.floor(a.min(0)).astype(int) - 2; x1, y1 = np.ceil(a.max(0)).astype(int) + 2; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 - x0 < 2 or y1 - y0 < 2: return
        n = int(np.clip(np.ceil(np.abs(ends[0] - ends[1]).max() / 1.3), 2, 56)); T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1.]]); s = (x1 - x0, y1 - y0); I, A = im[y0:y1, x0:x1], al[y0:y1, x0:x1]; back = (I.copy(), A.copy()) if op < .99 else None
        for i in range(n, 0, -1):
            M = T @ b.hom(P, k, b.thick * i / n, C, F, turn); mk = cv2.warpPerspective(b.m, M, s, flags=cv2.INTER_LINEAR); mk = cv2.compare(mk, 110, cv2.CMP_GT); c = cv2.warpPerspective(b.side, M, s, flags=cv2.INTER_NEAREST)
            if i > n * .5: c = cv2.convertScaleAbs(c, alpha=1 - .35 * (i / n - .5) * 2)
            cv2.copyTo(c, mk, I); cv2.copyTo(mk, mk, A)
        M = T @ b.hom(P, k, 0, C, F, turn); mk = cv2.warpPerspective(b.m, M, s, flags=cv2.INTER_LINEAR); c = cv2.warpPerspective(b.front, M, s, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); g = cv2.merge([mk] * 3); I[:] = cv2.add(cv2.multiply(c, g, scale=1 / 255), cv2.multiply(I, 255 - g, scale=1 / 255)); A[:] = cv2.max(A, mk)
        if back: I[:] = cv2.addWeighted(I, op, back[0], 1 - op, 0); A[:] = cv2.addWeighted(A, op, back[1], 1 - op, 0)

def make(job):
    j, e, plan, draft, sheet = job; cv2.setNumThreads(1); import json; from make_matte import video; from make_text import follow
    P = json.load(open(plan)); D = Path(plan).parent; W, H = P["size"]; fps = P["fps"]; S = .5 if draft else 1.; f0, f1 = (int(np.clip(round(moment(e[k], P) * fps), 0, P["frames"])) for k in ("from", "to")); N = f1 - f0
    ws = [dict(w) if isinstance(w, dict) else {"t": w} for w in e.get("words", [])]
    if not ws or N < 6: return j, f'text {j}: scene3d needs "words" and at least 6 frames', None, None, 1
    out = e.get("out", "through"); ot = float(e.get("out_time", .22)); it = float(e.get("in_time", .14)); span = N / fps - ot - .25; T0 = []
    for i, w in enumerate(ws):
        w["t"] = str(w["t"]).strip(); T0.append(moment(w["at"], P) - f0 / fps if "at" in w else (T0[-1] if T0 else 0) + (min(span / len(ws), .5) if T0 else .04))
    B = [Block(w, e, W * S, H * S, i) for i, w in enumerate(ws)]; order = sorted(range(len(B)), key=lambda i: B[i].near); C = np.array([W, H]) * S / 2; F = 1.05 * W * S; sh = [s for s in P["shots"] if s["tl_in"] < f1 and s["tl_out"] > f0]; mats = {}
    if any(b.behind for b in B):
        for s in sh:
            if s.get("matte"): mats.update({s["tl_in"] + i: x[..., 0] for i, x in enumerate(video(D / "mattes" / s.get("matte_fx", s["matte"])))})
            elif not draft: return j, f"text {j} stands behind the subject of shot {s['n']}: run bake_shots.py with --looks first", None, None, 1
    ref = max(f0, f1 - 1 - (round(ot * fps) if out != "none" else 0)); cam = e.get("camera", "match"); hom = {}
    if cam == "match" and sh and all(s.get("baked") for s in sh): hom = follow(P, D, f0, f1, min(ref, sh[-1]["tl_out"] - 1), [0, 0, 1, 1])
    if hom: K = sorted(hom); Z = np.array([[np.log(max(.05, np.hypot(hom[k][0, 0], hom[k][1, 0]))), np.arctan2(hom[k][1, 0], hom[k][0, 0]), *((hom[k] @ [W / 2, H / 2, 1])[:2] - [W / 2, H / 2])] for k in K])
    pull = 0. if hom else float(cam.get("pull", .5) if isinstance(cam, dict) else .5)
    def view(t):                                  # how far the camera has backed off against the last frame (in subject distances), its roll and shift
        if hom: l, r, x, y = (float(np.interp(f0 + t * fps, K, Z[:, q])) for q in range(4)); c = np.exp(-l) - 1
        else: c, r, x, y = -pull * np.exp(-t / .35), 0., 0., 0.
        if out == "through": q = np.clip((t - (N / fps - ot)) / ot, 0, 1); c = c * (1 - q) - 1.02 * q ** 2.2
        return c, r, np.array([x, y]) * S
    def place(i, t):
        b = B[i]; a = t - T0[i]
        if a <= 0: return None
        c, r, tr = view(t); d = 1 + b.near * c
        if d < .10: return None
        q = float(land(a / it)); k = (.22 + .78 * q) / d; R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]]); p = C + tr + R @ (b.c - C) * k; op = min(1., a / .05)
        if out == "fade": op *= float(np.clip((N / fps - t) / ot, 0, 1))
        op *= float(np.clip((d - .10) / .12, 0, 1)); return p, k, r, op
    h2, w2 = int(H * S), int(W * S); smp = sorted({f0 + min(N - 1, int(v * N)) for v in (.06, .22, .4, .6, .8, .97)}); run = smp if draft else range(f0, f1); f = D / "layers" / f"t{j:02d}.mov"; pics = {}; p = None; seen = 0; jit = np.random.default_rng(3).uniform(-.5, .5, (40, 2))
    if not draft: from make_elements import encoder; p = encoder(str(f), W, H, fps)
    for i in run:
        tc = (i - f0 + .5) / fps; mv = 0
        for q in order:
            a, b_ = place(q, tc - .5 / fps), place(q, tc + .5 / fps)
            if a and b_: mv = max(mv, float(np.abs(b_[0] - a[0]).max() + abs(b_[1] - a[1]) * B[q].size.max() / 2))
        M = int(np.clip(np.ceil(mv / (4 * S)), 1 if draft else 4, 26)); acc = [np.zeros((h2, w2, 4), np.float32) for _ in range(2)]; used = [False, False]
        for g in range(M):
            t = tc + ((g + .5) / M - .5) / fps; cv = [None, None]
            for q in order:
                v = place(q, t)
                if not v: continue
                z = 0 if B[q].behind else 1
                if cv[z] is None: cv[z] = (np.zeros((h2, w2, 3), np.uint8), np.zeros((h2, w2), np.uint8))
                r = v[2]; turn = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]]); B[q].draw(*cv[z], v[0] + (jit[g] if M > 1 else 0), v[1], C, F, turn, v[3])
            for z in (0, 1):
                if cv[z] is not None: cv2.accumulate(np.dstack(cv[z]), acc[z]); used[z] = True
        im = acc[0] / M
        if used[0] and i in mats: im = im * (1 - cv2.resize(mats[i], (w2, h2), interpolation=cv2.INTER_AREA).astype(np.float32) / 255)[..., None]
        if used[1]: q = acc[1] / M; im = q + im * (1 - q[..., 3:] / 255)
        al = im[..., 3:]; seen = max(seen, float((al > 128).mean())); o = np.dstack([(im[..., :3] * 255 / np.maximum(al, 1)).clip(0, 255), al]); o = (o + .5).clip(0, 255).astype(np.uint8)
        if p: p.stdin.write(o.tobytes())
        if sheet and i in smp:
            th = round(270 * H / W); s = next((s for s in P["shots"] if s["tl_in"] <= i < s["tl_out"]), P["shots"][-1]); bg = np.full((th, 270, 3), 50, np.uint8)
            if s.get("baked"): v = cv2.VideoCapture(str(D / "shots" / s["baked"])); v.set(cv2.CAP_PROP_POS_FRAMES, i - s["tl_in"]); ok, k = v.read(); bg = cv2.cvtColor(cv2.resize(k, (270, th), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB) if ok else bg
            q = cv2.resize(im, (270, th), interpolation=cv2.INTER_AREA); pics[i] = (q[..., :3] + bg * (1 - q[..., 3:] / 255)).clip(0, 255).astype(np.uint8)
    if p:
        p.stdin.close()
        if p.wait(): sys.exit(f"Could not write {f}")
    note = "" if seen > .004 else "  CHECK: hardly anything of it is visible"; late = [w["t"] for w, t in zip(ws, T0) if t > N / fps - ot - .1 or t < 0]
    if late: note += f"  CHECK: no time left to read {', '.join(late)}"
    if hom and abs(Z[:, 0]).max() < .05: note += '  CHECK: the camera hardly moves in this shot; give the shot "cam": {"zoom": 0.6} so the words have depth'
    lay = None if draft else {"file": f.name, "name": " ".join(w["t"] for w in ws)[:40], "look": "scene3d", "tl_in": f0, "frames": N, "z": 3, "scene": True}
    return j, f"text {j}: {' '.join(w['t'] for w in ws)!r} scene3d, {len(ws)} words, {f0 / fps:.2f}-{f1 / fps:.2f} s, camera {'follows the shot' if hom else 'backs away by itself'}{note}", lay, np.hstack([pics[i] for i in smp]) if pics else None, 0
