#!/usr/bin/env python3
"""Make the words of a reel as finished overlay clips: real 3D letters, neon, glow, words lying on the ground, behind the car, round a
headlight. Every clip has transparency and is placed by the timeline file, so nothing has to be built in Fusion.
  python3 make_text.py plan/plan.json looks.json [--sheet text.jpg] [--only 1,3] [--draft]
looks.json, part "text": a list, one entry per word or line. references/looks.md has the looks, copied from the reference reels.
  {"text": "SPK EDIZ", "look": "blue3d", "from": 0.45, "to": "e3", "box": [0.12, 0.40, 0.76, 0.12]}
text    the words; \\n starts a new line; {word} uses the accent colour. Any script the font has, Tamil included.
from,to seconds on the edit, or "s4" start of shot 4, "e4" its end, "b8.5" beat 8.5, with +0.1 / -0.1
box     left, top, width, height the words fill, as shares of the frame. quad: four corners instead, clockwise from top left, to lie on a surface
look    blue3d gold3d chrome3d solid3d | scene3d (blocks standing in the scene, one per sung word: see make_words3d.py) | neon neonfill | solid light. in / out: how it comes and goes (each look has its own default)
        in: assemble fly cascade letters flicker write pop fade none     out: scatter fade letters none
more    color accent glow font size of depth, tilt [x,y,z] degrees, stretch, floor true, behind true, arc {...}, track true, sweep [times]"""
import argparse, json, os, re, subprocess, sys, unicodedata
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, features
sys.path.insert(0, str(Path(__file__).parent))
from motion import add_layers, carried, moment
FONTS = Path(__file__).parent.parent / "assets" / "fonts"
LOOKS = {  # values read from the reference reels
 "blue3d": dict(kind="3d", font="Cinzel-Black", face="#3d74ff", edge="chrome", side="#26365f", glow=.8, glowc="#3a5cff", depth=.34, bevel=.05, shade=.65, **{"in": "assemble", "out": "scatter"}),
 "gold3d": dict(kind="3d", font="Anton", face="#15120c", edge="#ffc94d", side="#3a2c12", glow=.95, glowc="#ffb52e", depth=.42, bevel=.045, shade=.0, **{"in": "fly", "out": "fade"}),
 "chrome3d": dict(kind="3d", font="Montserrat-Black", face="chrome", edge="chrome", side="#4a5058", glow=.25, glowc="#ffffff", depth=.34, bevel=.08, shade=.5, **{"in": "assemble", "out": "fade"}),
 "solid3d": dict(kind="3d", font="Montserrat-Black", face="#e60000", edge="#ff5a4a", side="#5a0000", glow=.15, glowc="#ff2010", depth=.22, bevel=.03, shade=.3, **{"in": "cascade", "out": "fade"}),
 "neon": dict(kind="neon", font="BebasNeue", face="#ffffff", glow=.75, stroke=.0145, fill=0, shade=.12, **{"in": "letters", "out": "none"}),
 "neonfill": dict(kind="neon", font="Anton", face="#f20a0a", glow=1.3, stroke=.017, fill=.42, shade=.1, slant=.18, **{"in": "letters", "out": "none"}),
 "solid": dict(kind="flat", font="Montserrat-Black", face="#ffffff", glow=.25, shade=.45, **{"in": "pop", "out": "fade"}),
 "light": dict(kind="flat", font="Cinzel-Black", face="#ffd9b0", glow=1.5, glowc="#ff9a50", shade=0, slant=.2, **{"in": "write", "out": "fade"})}
RES = 1.25                                        # letter pictures are drawn a little larger than they appear
hx = lambda c: np.array([int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
ease = lambda x: 1 - np.exp(-5.2 * np.clip(x, 0, 1)) + np.exp(-5.2) * np.clip(x, 0, 1)                   # lands softly, as measured
smooth = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))

def clusters(t):                                  # letters; for Tamil and others, a letter with its signs
    out = []
    for ch in t:
        if out and (unicodedata.category(ch)[0] == "M" or ch in "\u200c\u200d" or out[-1].endswith("\u200d")): out[-1] += ch
        else: out.append(ch)
    k = 0
    while k + 1 < len(out):                       # letter pairs that join into one shape
        if (out[k], out[k + 1][0]) in (("க்", "ஷ"), ("ஸ்", "ர"), ("ஶ்", "ர")): out[k] += out.pop(k + 1)
        else: k += 1
    return out
def face(name, px):
    p = Path(name)
    if not p.exists():
        p = FONTS / f"{name}.ttf"
        if not p.exists(): sys.exit(f"No font {name!r}. Use a file path, or one of: {', '.join(sorted(x.stem for x in FONTS.glob('*.ttf')))}")
    return ImageFont.truetype(str(p), px, layout_engine=ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC)
SHAPES = {}
def has(ft, ch):                                  # does the font draw this letter, or only an empty box?
    def draw(c): im = Image.new("L", (200, 200)); ImageDraw.Draw(im).text((60, 40), c, font=ft.font_variant(size=60), fill=255); return np.array(im)
    k = (ft.path, ch)
    if k not in SHAPES: SHAPES[k] = ch.isspace() or (draw(ch).any() and not np.array_equal(draw(ch), draw("\U0010fffe")))
    return SHAPES[k]

class Letter: pass
def layout(e, L, W, H):
    """Letters with masks, and their centres in the word's own px, already fitted to the box."""
    accent = []; clean = ""
    for part in re.split(r"(\{[^}]*\})", e["text"]):
        a = part.startswith("{"); part = part.strip("{}") if a else part; accent += [a] * len(part); clean += part
    x0, y0, bw, bh = e["box"] if "box" in e else (.1, .4, .8, .2); bw, bh = bw * W, bh * H; lines = clean.split("\n"); PX = 400; main = face(L["font"], PX); tall = lambda ft: (lambda b: b[3] - b[1])(ft.getbbox("H")); k_ = tall(main) / tall(face("BalooThambi2-ExtraBold-latin", PX)) if has(main, "H") else 1.; spare = [face(n, round(PX * k_ * q)) for n, q in (("BalooThambi2-ExtraBold-tamil", 1.12), ("BalooThambi2-ExtraBold-latin", 1), ("Montserrat-Black", .9))]
    sp = float(e.get("spacing", .035 if L["kind"] == "neon" else 0)) * PX; info = []; n = 0
    for t in lines:                               # each letter from the chosen font, or from the first spare one that has it (Tamil, the rupee sign)
        cl = clusters(t); xs = []; fs = []; x = 0.; run = ""; top, low = 1e9, -1e9
        for c in cl:
            ft = next((q for q in [main, *spare] if has(q, c[0])), None)
            if ft is None: print(f"no font here has {c!r}; give one with \"font\"", file=sys.stderr); ft = main
            run = run + c if fs and ft is fs[-1] else c; xs.append(x + ft.getlength(run) - ft.getlength(c) if run != c else x)
            if run == c: x0_ = x
            x = x0_ + ft.getlength(run); fs.append(ft); bb = ft.getbbox(c, anchor="ls")
            if c.strip(): top, low = min(top, bb[1]), max(low, bb[3])
            if run != c: xs[-1] = x0_ + ft.getlength(run) - ft.getlength(c)
        info.append((cl, [v + sp * i for i, v in enumerate(xs)], x + sp * max(0, len(cl) - 1), (0, top, x, low), n, fs)); n += len(t) + 1
    wmax = max(i[2] for i in info); hs = [i[3][3] - i[3][1] for i in info]; gap = .28 * max(hs); htot = sum(hs) + gap * (len(hs) - 1); sx, sy = bw / wmax, bh / htot
    lo, hi = (1 / 1.75, 1.75) if L["kind"] == "neon" else (.8, 1.25); k = e.get("stretch"); r = np.clip(sy / sx, lo, hi) if k is None else k                          # neon words may be pulled tall, others only a little
    sx = min(sx, sy / r); sy = sx * r; out = []; y = -htot / 2; pad = 60; slant = L.get("slant", 0)
    for (cl, xs, wd, bb, st, fs), hl in zip(info, hs):
        i = st
        for c, x, ft in zip(cl, xs, fs):
            i += len(c)
            if not c.strip(): continue
            b = ft.getbbox(c, anchor="ls"); w, h = b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad; im = Image.new("L", (int(w), int(h))); ImageDraw.Draw(im).text((pad - b[0], pad - b[1]), c, font=ft, fill=255, anchor="ls"); m = np.array(im)
            q = Letter(); q.c = np.array([(x + (b[0] + b[2]) / 2 - wd / 2) * sx, (y + (b[1] + b[3]) / 2 - bb[1]) * sy]); tw, th = max(8, round(w * sx * RES)), max(8, round(h * sy * RES)); q.k = RES
            if slant: s_ = slant * h; M = np.float32([[1, -slant, s_ / 2], [0, 1, 0]]); m = cv2.warpAffine(m, M, (m.shape[1], m.shape[0])); q.c[0] -= slant * (q.c[1])
            q.m = cv2.resize(m, (tw, th), interpolation=cv2.INTER_AREA); q.acc = accent[i - 1]; q.line = lines.index("".join(cl)) if "".join(cl) in lines else 0; q.x = x / max(wmax, 1); q.t = c; out.append(q)
        y += hl + gap
    for j, q in enumerate(out): q.i = j; q.u = j / max(1, len(out) - 1)
    return out, np.array([(x0 * W + bw / 2), (y0 * H + bh / 2)]), max(hs) * sy

def sdf(m): b = (m > 127).astype(np.uint8); return cv2.distanceTransform(b, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - b, cv2.DIST_L2, 5) + (m.astype(np.float32) / 255 - .5) * (cv2.dilate(b, np.ones((3, 3), np.uint8)) != cv2.erode(b, np.ones((3, 3), np.uint8)))
def studio(n=192):                                # what polished metal sees: a bright ceiling, a dark horizon, two lamps, grey floor
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j].astype(np.float32); z2 = np.clip(1 - x * x - y * y, 0, 1); ry = 2 * np.sqrt(z2) * y; rx = 2 * np.sqrt(z2) * x
    v = np.interp(ry, [-1, -.55, -.18, -.02, .06, .3, 1], [.62, 1, .72, .30, .10, .34, .20]).astype(np.float32); v += .95 * np.exp(-((rx + .55) / .16) ** 2 - ((ry + .35) / .42) ** 2) + .55 * np.exp(-((rx - .62) / .10) ** 2 - ((ry + .1) / .6) ** 2); return cv2.GaussianBlur(np.clip(v, 0, 1.5), (0, 0), 1.5)
STUDIO = studio()
def env(nx, ny): n = STUDIO.shape[0]; return cv2.remap(STUDIO, ((nx * .98 + 1) * (n - 1) / 2).astype(np.float32), ((ny * .98 + 1) * (n - 1) / 2).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def rot(ax, ay, az):
    a, b, c = np.radians([ax, ay, az]); X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]); Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]]); return Z @ Y @ X

class Word:
    def __init__(s, e, P, D, S):
        s.e = e; L = s.L = {**LOOKS[e["look"]], **{k: v for k, v in e.items() if k not in ("text", "look", "from", "to", "box", "quad")}}; s.S = S; s.W, s.H = P["size"]; s.fps = P["fps"]; W, H = s.W, s.H
        if "color" in e: L["face"] = e["color"]; L["glowc"] = e.get("glowc", e["color"]) if e["color"] not in ("chrome",) else "#ffffff"
        L.setdefault("glowc", L["face"] if L["face"].startswith("#") else "#ffffff"); s.f0 = round(moment(e["from"], P) * s.fps); s.f1 = min(P["frames"], round(moment(e["to"], P) * s.fps)); s.n = s.f1 - s.f0
        if s.n < 2: sys.exit(f"{e['text']!r}: it ends before it starts")
        if "quad" in e: q = np.array(e["quad"], float); e["box"] = [0, 0, np.hypot(*((q[1] - q[0] + q[2] - q[3]) / 2 * [1, H / W])), np.hypot(*((q[3] - q[0] + q[2] - q[1]) / 2 * [W / H, 1]))]
        if e.get("arc"): e["box"] = [0, 0, 9, float(e["arc"].get("height", .035))]; e["stretch"] = e.get("stretch", 1)
        s.l, s.c, s.cap = layout(e, L, W, H); s.r = np.random.default_rng(e.get("seed", 7)); s.dur = s.n / s.fps; n = len(s.l)
        s.spin = s.r.uniform(-1, 1, (n, 3)) * [150, 170, 120]; s.spin += np.sign(s.spin) * [25, 30, 15]; s.drift = s.r.uniform(-1, 1, (n, 3)); s.jit = s.r.uniform(0, 1, n)
        w2, h2 = s.cap * 3, s.cap * .5; s.plane = np.eye(3); s.plane[:2, 2] = s.c
        if "quad" in e or e.get("floor"):
            bw, bh = e["box"][2] * W, e["box"][3] * H
            if "quad" in e: dst = np.float32([[x * W, y * H] for x, y in e["quad"]])
            else: x0, y0 = e["box"][0] * W, e["box"][1] * H; p = float(e["floor"]) if not isinstance(e["floor"], bool) else .62; g = bw * (1 - p) / 2; dst = np.float32([[x0 + g, y0], [x0 + bw - g, y0], [x0 + bw, y0 + bh], [x0, y0 + bh]])
            s.plane = cv2.getPerspectiveTransform(np.float32([[-bw / 2, -bh / 2], [bw / 2, -bh / 2], [bw / 2, bh / 2], [-bw / 2, bh / 2]]), dst).astype(float)
        if e.get("arc"): s.arc()
        s.prep()
    def arc(s):                                   # letters round an oval such as a headlight; they start at "start" degrees, 0 = top
        a = s.e["arc"]; cx, cy = a["center"][0] * s.W, a["center"][1] * s.H; rx = a["radius"][0] * s.W; ry = (a["radius"][1] * s.H if len(a["radius"]) > 1 else rx); t = np.linspace(0, 2 * np.pi, 2001); X, Y = rx * np.sin(t), -ry * np.cos(t)
        run = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]; at = np.interp(a.get("start", 0) % 360, [0, 360], [0, run[-1]]); xs = np.array([q.c[0] for q in s.l]); xs = xs - xs.min(); s.plane = np.eye(3); s.plane[:2, 2] = cx, cy; s.c = np.array([cx, cy])
        if xs.max() > run[-1]: print(f"{s.e['text']!r} is longer than the oval; make it larger or the letters smaller")
        for q, x in zip(s.l, xs): d = (at + x) % run[-1]; th = np.interp(d, run, t); q.c = np.array([rx * np.sin(th), -ry * np.cos(th)]); q.a = np.degrees(np.arctan2(ry * np.sin(th), rx * np.cos(th)))
    def prep(s):
        L = s.L; cap = s.cap
        for q in s.l:
            d = sdf(q.m) / q.k; q.a = getattr(q, "a", 0.); fc = L.get("accent", "#ff2a1a") if q.acc else L["face"]; q.al = np.clip(d + .5, 0, 1).astype(np.float32); hh, ww = d.shape
            if L["kind"] == "3d":
                b = max(1.2, L["bevel"] * cap); gy, gx = np.gradient(cv2.GaussianBlur(d, (0, 0), 1.1 * q.k)); nn = np.hypot(gx, gy) + 1e-6; q.nx, q.ny = (-gx / nn).astype(np.float32), (-gy / nn).astype(np.float32)
                q.bev = smooth((b - d) / (.35 * b) + .5).astype(np.float32); yy, xx = np.mgrid[-1:1:hh * 1j, -1:1:ww * 1j].astype(np.float32); q.xx, q.yy = xx, yy; q.fc = fc; q.dep = L["depth"] * cap; q.b = b
                cs, _ = cv2.findContours((q.m > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); q.cs = []
                for c in cs:                      # outlines run so that their right-hand side is outside the letter
                    c = cv2.approxPolyDP(c, .4 * q.k, True)[:, 0].astype(float)
                    if len(c) < 3: continue
                    nx = np.roll(c, -1, 0) - c; nr = np.c_[nx[:, 1], -nx[:, 0]] / (np.hypot(nx[:, 0], nx[:, 1])[:, None] + 1e-9); at = lambda k: q.m[np.clip((c + nx / 2 + nr * k)[:, 1], 0, hh - 1).astype(int), np.clip((c + nx / 2 + nr * k)[:, 0], 0, ww - 1).astype(int)].astype(float).mean()
                    c = c if at(2.5) <= at(-2.5) else c[::-1]; mid = (c + np.roll(c, -1, 0)) / 2; sx_ = cv2.remap(np.dstack([q.nx, q.ny]), mid[:, 0].astype(np.float32)[None], mid[:, 1].astype(np.float32)[None], cv2.INTER_LINEAR)[0]; seg = np.roll(c, -1, 0) - c; own = np.c_[seg[:, 1], -seg[:, 0]] / (np.hypot(seg[:, 0], seg[:, 1])[:, None] + 1e-9)
                    ok = (sx_ * own).sum(1) > .5; nr = np.where(ok[:, None], sx_, own); q.cs.append(((c + .5) / q.k - [ww / 2 / q.k, hh / 2 / q.k], np.c_[nr / (np.linalg.norm(nr, axis=1)[:, None] + 1e-9), 0 * nr[:, 0]].T))
            else:
                w = max(1.6, min(L.get("stroke", .02) * s.W, .042 * cap) * float(s.e.get("weight", 1))) / 2; col = hx(fc)
                if L["kind"] == "neon":
                    t = np.clip((w - np.abs(d + w * .5)) + .5, 0, 1); core = np.exp(-((d + w * .5) / (w * .55)) ** 2); q.rgb = (col + (1 - col) * (core * (.92 if col.min() > .8 else .16))[..., None]).astype(np.float32); f_ = np.clip(d + .5, 0, 1) * L.get("fill", 0)
                    q.al = np.maximum(t, f_).astype(np.float32); dim = np.where(t >= f_, 1, .55)[..., None]; q.rgb = q.rgb * dim; q.em = (t[..., None] * q.rgb + f_[..., None] * col * .30).astype(np.float32)
                else: q.rgb = np.broadcast_to(col, (hh, ww, 3)).astype(np.float32); q.em = q.al[..., None] * hx(L["glowc"]) * .8
    # --- movement of letter q at time t: offset, scale, three turns, brightness, sideways blur, how much of it is written
    def move(s, q, t):
        L = s.L; o = np.zeros(3); k = 1.; an = np.zeros(3); a = 1.; w = 1.; i = q.i; n = len(s.l); kin, kout = L["in"], L["out"]; din = float(s.e.get("in_time", {"assemble": 1.0, "fly": .85, "cascade": .55, "letters": .16, "flicker": .5, "write": .6, "pop": .16, "fade": .25}.get(kin, 0))); din = min(din, .55 * s.dur)
        if kin == "assemble": st = .38 * din * q.u + .1 * din * s.jit[i]; p = ease((t - st) / (din * .62)); an += s.spin[i] * (1 - p); k *= p ** .8; o[:2] += -q.c * .25 * (1 - p); a *= smooth((t - st) / .06)
        elif kin == "fly": p = ease(t / din); an += s.drift[i] * [32, 40, 16] * (1 - ease(t / (din * 1.5))); z = 1 + 4.2 * (1 - p); o[:2] += q.c * (z - 1); k *= z; a *= smooth(t / .05)
        elif kin == "cascade": st = .35 * din * getattr(q, "wd", 0); p = ease((t - st) / din); k *= .5 + .5 * p; o[0] += (q.c[0] - q.wc) * s.spread * (1 - p); an += [0, 10 * (1 - p), 0]; a *= smooth((t - st) / .05)
        elif kin == "letters": st = min(.035, .30 * s.dur / n) * i; p = np.clip((t - st) / (din * .6), 0, 1); a *= smooth(p); o[0] += s.cap * .22 * (1 - ease(p)); k *= .82 + .18 * ease(p)
        elif kin == "flicker": x = t / din + .1 * (s.jit[i] - .5); a *= float(np.interp(x, [0, .08, .10, .30, .32, .45, .47, .62, .64, 1], [0, 0, .9, .75, .1, .1, 1, .8, .55, 1])) if x < 1 else 1.
        elif kin == "write": w = np.clip((t / din * (n + .8) - i) / 1.8, 0, 1); a *= smooth(w * 2.2)
        elif kin == "pop": p = np.clip(t / din, 0, 1); k *= 1 + .35 * (1 - ease(p)); a *= smooth(p * 1.6)
        elif kin == "fade": a *= smooth(t / din)
        left = s.dur - t; dout = float(s.e.get("out_time", {"scatter": .4, "fade": .2, "letters": .2}.get(kout, 0)))
        if kout == "scatter" and left < dout: p = smooth(1 - (left - .25 * dout * (1 - q.u)) / (dout * .75)); an += s.spin[(i + 3) % n] * .8 * p; k *= 1 - .75 * p; a *= 1 - smooth((p - .55) / .45)
        elif kout == "fade" and left < dout: a *= smooth(left / dout)
        elif kout == "letters" and left < dout: a *= smooth((left - dout * .6 * (1 - q.u)) / (dout * .4))
        grow = float(s.e.get("grow", .10 if L["kind"] == "3d" and kin == "assemble" else 0)); g = 1 - grow + grow * min(1, t / s.dur * 1.15) if grow else 1.
        o[:2] += q.c * (g - 1); return o, k * g, an, a, w
    def shaded(s, q, R, sweep):                   # the lit front of a 3D letter for this turn
        n = R @ np.stack([np.zeros(1), np.zeros(1), -np.ones(1)]); fx, fy = float(n[0, 0]), float(n[1, 0]); bend = .20; nx = fx + bend * q.xx * .6; ny = fy + bend * q.yy; c, sn = .74, .67
        bx = c * (R[0, 0] * q.nx + R[0, 1] * q.ny) + sn * fx; by = c * (R[1, 0] * q.nx + R[1, 1] * q.ny) + sn * fy; E = env(bx, by); L = s.L; F = env(nx, ny)
        face = F[..., None] * np.float32([.93, .97, 1.04]) if q.fc == "chrome" else hx(q.fc) * (.72 + .42 * F[..., None]) + .10 * (F[..., None] ** 2)
        ed = L["edge"]; edge = E[..., None] * 1.12 * np.float32([.96, .98, 1.02]) + .10 if ed == "chrome" else hx(ed) * (.40 + .95 * E[..., None]) + .25 * (E[..., None] ** 3)
        if sweep is not None: b = np.exp(-((q.xx * .16 * 2 + q.yy * .12 + (q.x - sweep) * 3.2) / .22) ** 2)[..., None]; face = face + b * (.75 * hx(s.L["glowc"]) + .2); edge = edge + b * .5
        rgb = face * (1 - q.bev[..., None]) + edge * q.bev[..., None]; em = q.bev[..., None] * edge * (1. if ed != "chrome" else .28) + (1 - q.bev[..., None]) * (hx(q.fc) * .85 if q.fc != "chrome" else np.zeros(3, np.float32)); return rgb.clip(0, 1.25).astype(np.float32), em.astype(np.float32)
    def reach(s, ts, hom):
        """The part of the frame, in render px, that the word and its glow touch at these moments."""
        S = s.S; w, h = int(s.W * S), int(s.H * S); f = 2.1 * s.W; Rg = rot(*s.e.get("tilt", [0, 0, 0])); pts = []
        for t in ts:
            for q in s.l:
                o, k, an, a, _ = s.move(q, t)
                if a < .004: continue
                r = np.hypot(q.m.shape[0], q.m.shape[1]) / 2 / q.k * k + (getattr(q, "dep", 0) * k); c = np.array([q.c[0] + o[0], q.c[1] + o[1], 0.])
                if s.L["kind"] == "3d": c = Rg @ c; z = f / max(f + c[2] - r, 1); c = c * z; r *= z; b = np.array([[c[0] - r + s.c[0], c[1] - r + s.c[1], 1], [c[0] + r + s.c[0], c[1] - r + s.c[1], 1], [c[0] - r + s.c[0], c[1] + r + s.c[1], 1], [c[0] + r + s.c[0], c[1] + r + s.c[1], 1]]).T
                else: b = s.plane @ np.array([[c[0] - r, c[1] - r, 1], [c[0] + r, c[1] - r, 1], [c[0] - r, c[1] + r, 1], [c[0] + r, c[1] + r, 1]]).T
                m = hom(t); b = b if m is None else m @ b; pts.append((b[:2] / np.maximum(b[2], 1e-3)).T)
        if not pts: return None
        p = np.vstack(pts) * S; g = 170 * s.W * S / 1080 * min(1.25, .35 + s.L["glow"]) + 8; x0, y0 = (np.floor((p.min(0) - g) / 8) * 8).astype(int); x1, y1 = (np.ceil((p.max(0) + g) / 8) * 8).astype(int); x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
        return (x0, y0, x1, y1) if x1 - x0 >= 16 and y1 - y0 >= 16 else None
    def draw(s, t, roi, hom=None, lit=None):
        """One moment: solid colour with coverage, and the light it gives off. Two float pictures at render scale, for the part roi."""
        S = s.S; X0, Y0, X1, Y1 = roi; w, h = X1 - X0, Y1 - Y0; C = np.zeros((h, w, 4), np.float32); E = np.zeros((h, w, 3), np.float32); A0 = np.array([[S, 0, -X0], [0, S, -Y0], [0, 0, 1.]]); L = s.L; hom = np.eye(3) if hom is None else hom; tl = s.e.get("tilt", [0, 0, 0]); f = 2.1 * s.W
        sw = next(((t - x) / .55 * 1.5 - .25 for x in s.e.get("sweep", []) if 0 <= t - x < .55), None); items = []
        for q in s.l: o, k, an, a, wr = s.move(q, t); items.append((q, o, k, an, a, wr)) if a > .004 and k > .01 else None
        def put(M, tex, em, a, wr=1.):            # M: letter px -> render px
            hh, ww = tex.shape[:2]; c = M @ np.array([[0, ww, ww, 0], [0, 0, hh, hh], [1, 1, 1, 1.]]);
            if (c[2] <= 1e-6).any(): return
            c = c[:2] / c[2]; x0, y0 = np.floor(c.min(1) - 1).astype(int); x1, y1 = np.ceil(c.max(1) + 2).astype(int); x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
            if x1 - x0 < 2 or y1 - y0 < 2: return
            T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1.]]) @ M; r = cv2.warpPerspective(tex, T, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if np.hypot(*(c[:, 1] - c[:, 0])) < .6 * ww else cv2.INTER_LINEAR); g = cv2.warpPerspective(em, T, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
            r *= a; D = C[y0:y1, x0:x1]; D *= 1 - r[..., 3:4]; D += r; D = E[y0:y1, x0:x1]; D *= 1 - r[..., 3:4]; D += g * a
        if L["kind"] == "3d":
            Rg = rot(*tl); jobs = []
            for q, o, k, an, a, wr in items: R = Rg @ rot(*an); c3 = Rg @ np.array([q.c[0] + o[0], q.c[1] + o[1], o[2]]); jobs.append((c3[2], q, R, c3, k, a))
            ss = 2; prj = lambda p: np.stack([f * p[0] / (f + p[2]) + s.c[0], f * p[1] / (f + p[2]) + s.c[1]]); post = A0 @ hom
            for _, q, R, c3, k, a in sorted(jobs, key=lambda j: -j[0]):
                front = R[2, 2] > 0; d = q.dep; hh, ww = q.m.shape; quads = []; key = (q.i, front)
                if lit is None or key not in lit:
                    rgb, em = s.shaded(q, R if front else R @ np.diag([1, 1, -1.]), sw); tex = np.dstack([rgb * q.al[..., None], q.al]); em = em * q.al[..., None]
                    if lit is not None: lit[key] = (tex, em)
                else: tex, em = lit[key]
                for c, nrm in q.cs:               # side walls, lit by the way each piece faces
                    P0 = R @ np.vstack([c.T, np.full(len(c), -d / 2)]) * k + c3[:, None]; P1 = R @ np.vstack([c.T, np.full(len(c), d / 2)]) * k + c3[:, None]
                    nv = R @ nrm; see = nv[0] * P0[0] + nv[1] * P0[1] + nv[2] * (P0[2] + f) < 0; a0, a1 = prj(P0), prj(P1); b0, b1 = np.roll(a0, -1, 1), np.roll(a1, -1, 1); zz = (P0[2] + P1[2]) / 2; sh = env(nv[0].astype(np.float32)[None], nv[1].astype(np.float32)[None])[0]; quads += [(zz[i], np.stack([a0[:, i], b0[:, i], b1[:, i], a1[:, i]]), sh[i]) for i in np.where(see)[0]]
                if quads:
                    al = np.concatenate([x[1] for x in quads]); al = (post @ np.c_[al, np.ones(len(al))].T); al = (al[:2] / al[2]).T.reshape(-1, 4, 2); x0, y0 = np.floor(al.min((0, 1)) - 2).astype(int); x1, y1 = np.ceil(al.max((0, 1)) + 3).astype(int); x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
                    if x1 - x0 > 1 and y1 - y0 > 1:
                        z = np.zeros(((y1 - y0) * ss, (x1 - x0) * ss, 4), np.float32); sc = hx(L["side"]); ed = hx(L["edge"]) if L["edge"] != "chrome" else np.ones(3, np.float32); fl = lambda i: cv2.fillConvexPoly(z, np.round((al[i] - [x0, y0]) * ss * 16).astype(np.int32), (*(sc * (.45 + 1.0 * quads[i][2]) + ed * .30 * quads[i][2] ** 3).tolist(), 1.), cv2.LINE_8, 4)
                        for i in np.argsort([-x[0] for x in quads]): fl(i)
                        z = cv2.resize(z, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) * a; D = C[y0:y1, x0:x1]; D *= 1 - z[..., 3:4]; D += z; D = E[y0:y1, x0:x1]; D *= 1 - z[..., 3:4]
                zf = -d / 2 if front else d / 2; K = np.array([[f, 0, 0], [0, f, 0], [0, 0, 1.]]); B = np.stack([R[:, 0] * k / q.k, R[:, 1] * k / q.k, c3 + R @ np.array([-ww / 2 / q.k, -hh / 2 / q.k, zf]) * k], 1); B[2, 2] += f; M = np.array([[1, 0, s.c[0]], [0, 1, s.c[1]], [0, 0, 1.]]) @ K @ B; put(post @ M, tex, em, a)
        else:
            for q, o, k, an, a, wr in items:
                hh, ww = q.m.shape; r = np.radians(q.a + an[2]); co, si = np.cos(r) * k / q.k, np.sin(r) * k / q.k; x, y = q.c + o[:2]; M = np.array([[co, -si, x - co * ww / 2 + si * hh / 2], [si, co, y - si * ww / 2 - co * hh / 2], [0, 0, 1.]]); al, em = q.al, q.em
                if wr < 1: ramp = np.clip((wr * 1.25 - np.linspace(0, 1, ww)) / .25, 0, 1).astype(np.float32)[None]; al = al * ramp; em = em * ramp[..., None]
                put(A0 @ hom @ s.plane @ M, np.dstack([q.rgb * al[..., None], al]), em, a)
        return C, E
    def frame(s, i, matte=None, hom=None):
        """Finished frame i of the word as colour and coverage, 0-1. hom(k): how the scene has moved by frame k, for words that belong to it."""
        fps = s.fps; tc = (i + .5) / fps; tp = lambda t: [s.move(q, t) for q in s.l]; A, B = tp(tc - .5 / fps), tp(tc + .5 / fps); W, H = int(s.W * s.S), int(s.H * s.S); hm = (lambda t: hom(t * fps)) if hom else (lambda t: None); H0, H1 = hm(tc - .5 / fps), hm(tc + .5 / fps); roi = s.reach((tc - .5 / fps, tc, tc + .5 / fps), hm)
        still = None if hom is not None or s.e.get("sweep") else tuple(round(float(v), 2) for M_ in (A, B) for o, k, an, a, w_ in M_ for v in (*o, k * 200, *an, a * 200, w_ * 200))
        if still is not None and still == getattr(s, "_key", None): return s.finish(*s._last, matte)
        if roi is None: return (0, 0, 16, 16), np.zeros((16, 16, 3), np.float32), np.zeros((16, 16, 1), np.float32)
        mv = max([np.hypot(*(b[0][:2] - a[0][:2])) + abs(b[1] - a[1]) * s.cap * .7 + np.abs(b[2] - a[2]).max() / 57.3 * s.cap * .6 for a, b in zip(A, B) if a[3] > .01 or b[3] > .01] or [0]) * s.S
        if hom: c9 = np.array([[s.c[0] - s.cap * 2, s.c[1], 1], [s.c[0] + s.cap * 2, s.c[1], 1]]).T; mv = max(mv, float(np.hypot(*((lambda m: m[:2] / m[2])(H1 @ c9) - (lambda m: m[:2] / m[2])(H0 @ c9))).max()) * s.S)
        M = int(np.clip(np.ceil(mv / 3), 1, 14)); lit = {}; C, E = s.draw(tc + (.5 / M - .5) / fps, roi, hm(tc + (.5 / M - .5) / fps), lit)
        for j in range(1, M): c, e = s.draw(t_ := tc + ((j + .5) / M - .5) / fps, roi, hm(t_), lit); C += c; E += e
        if M > 1: C /= M; E /= M
        L = s.L; h, w = C.shape[:2]; g = float(L["glow"]); u = s.W * s.S / 1080; tint = hx(L["glowc"]); fc = 1. if L["kind"] != "flat" else .8; a = np.minimum(C[..., 3:4], 1)
        q = cv2.resize(E, (w // 4, h // 4), interpolation=cv2.INTER_AREA); G = sum(cv2.GaussianBlur(q, (0, 0), r * u / 4, borderType=cv2.BORDER_CONSTANT) * k for r, k in ((7, .55 * fc), (22, .62 * fc), (64, .75 * fc))) * g * 1.25; lum = G.max(2, keepdims=True); G = 1 - np.exp(-1.25 * (.35 * G + .65 * lum * tint)); sh = float(L.get("shade", 0)); under = np.zeros(q.shape[:2] + (1,), np.float32)
        if sh: sm = cv2.resize(a, (w // 8, h // 8), interpolation=cv2.INTER_AREA); under[..., 0] = np.clip(cv2.resize(cv2.GaussianBlur(sm, (0, 0), 26 * u / 8, borderType=cv2.BORDER_CONSTANT) * 1.5 + cv2.GaussianBlur(sm, (0, 0), 70 * u / 8, borderType=cv2.BORDER_CONSTANT) * .7, (w // 4, h // 4), interpolation=cv2.INTER_LINEAR), 0, 1) * sh
        ga = G.max(2, keepdims=True) * .92; low = cv2.resize(np.dstack([G, 1 - (1 - under) * (1 - ga)]).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR); oa = a + (1 - a) * low[..., 3:4]; rgb = np.minimum(C[..., :3] + low[..., :3] * (1 - .55 * a), 1)
        s._key, s._last = still, (roi, rgb, oa, tint); return s.finish(roi, rgb, oa, tint, matte)
    def finish(s, roi, rgb, oa, tint, matte):
        if matte is not None: m = 1 - cv2.resize(matte, (int(s.W * s.S), int(s.H * s.S)))[roi[1]:roi[3], roi[0]:roi[2], None].astype(np.float32) / 255; oa = oa * m; rgb = rgb * m
        return roi, np.where(oa > .003, rgb / np.maximum(oa, .003), tint).clip(0, 1).astype(np.float32), np.where(oa > .003, oa, 0).astype(np.float32)

def follow(P, D, f0, f1, ref, box):
    """How a patch of the scene moves from frame ref to every other frame, so words can stick to it."""
    from make_matte import video
    out = {}; W, H = P["size"]
    for s in P["shots"]:
        a, b = max(f0, s["tl_in"]), min(f1, s["tl_out"])
        if a >= b or not s.get("baked"): continue
        F = video(D / "shots" / s["baked"]); q = 720 / F[0].shape[0]; G = [cv2.cvtColor(cv2.resize(f, None, fx=q, fy=q, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY) for f in F]; mt = video(D / "mattes" / s.get("matte_fx", s["matte"])) if s.get("matte") else None; r = int(np.clip(ref - s["tl_in"], 0, len(G) - 1)); x, y, w, h = box; hh, ww = G[0].shape
        out[s["tl_in"] + r] = np.eye(3); k = G[0].shape[0] / H
        for st in (1, -1):
            i = r; M = np.eye(3)
            while 0 <= i + st < len(G) and a <= s["tl_in"] + i + st < b:
                z = np.zeros_like(G[i]); z[int(max(0, y - .08) * hh):int(min(1, y + h + .08) * hh), int(max(0, x - .08) * ww):int(min(1, x + w + .08) * ww)] = 255
                if mt: z[cv2.resize(mt[i][..., 0], (ww, hh)) > 60] = 0
                p = cv2.goodFeaturesToTrack(G[i], 220, .01, 7, mask=z); T = np.eye(3)
                if p is not None and len(p) >= 8:
                    n, ok, _ = cv2.calcOpticalFlowPyrLK(G[i], G[i + st], p, None, winSize=(27, 27), maxLevel=4); bk, o2, _ = cv2.calcOpticalFlowPyrLK(G[i + st], G[i], n, None, winSize=(27, 27), maxLevel=4); g = (ok == 1).ravel() & (o2 == 1).ravel() & (np.abs(bk - p).reshape(-1, 2).max(1) < 1.5)
                    if g.sum() >= 8: A, _ = cv2.estimateAffinePartial2D(p[g], n[g], method=cv2.RANSAC, ransacReprojThreshold=2.); T[:2] = A if A is not None else T[:2]
                M = T @ M; i += st; J = np.diag([1 / k, 1 / k, 1.]) @ M @ np.diag([k, k, 1.]); out[s["tl_in"] + i] = J
    return out

def words(P, D, e, S):
    w = Word(e, P, D, S); ids = [x for x in re.split(r"\s+", re.sub(r"[{}]", "", e["text"])) if x]; k = 0; left = len(clusters(ids[0])) if ids else 0                  # which word each letter belongs to, for cascade
    for q in w.l:
        while left <= 0 and k + 1 < len(ids): k += 1; left = len(clusters(ids[k]))
        q.wd = k; left -= 1
    for j in {q.wd for q in w.l}: c = np.mean([q.c[0] for q in w.l if q.wd == j]); [setattr(q, "wc", c) for q in w.l if q.wd == j]
    # cascade: how far a word may be spread at first without leaving the frame
    w.spread = float(np.clip(min([(w.W * (.47 if q.c[0] > q.wc else -.47) - (w.c[0] - w.W / 2) - q.wc) / (q.c[0] - q.wc) - 1 for q in w.l if abs(q.c[0] - q.wc) > 1] or [.75]), .12, .75))
    return w

def make(job):
    j, e, plan, draft, sheet = job; cv2.setNumThreads(1); from make_matte import video
    P = json.load(open(plan)); D = Path(plan).parent; W, H = P["size"]; S = .5 if draft else 1.; w = words(P, D, e, S); mats = {}; pics = {}; hom = {}
    for s in P["shots"]:
        if s["tl_out"] <= w.f0 or s["tl_in"] >= w.f1 or not e.get("behind"): continue
        if not s.get("matte") and draft: continue                                                          # not cut out yet: shown in front for now
        if not s.get("matte"): return j, f"text {j} goes behind the subject of shot {s['n']}: run bake_shots.py with --looks first", None, None, 1
        mats.update({s["tl_in"] + i: x[..., 0] for i, x in enumerate(video(D / "mattes" / s.get("matte_fx", s["matte"])))})
    if e.get("track"): b_ = e["box"] if "quad" not in e else [*np.min(e["quad"], 0), *np.ptp(e["quad"], 0)]; ref = round(moment(e["track"], P) * w.fps) if not isinstance(e["track"], bool) else (w.f0 + w.f1) // 2; hom = follow(P, D, w.f0, w.f1, ref, b_)
    own = e.get("behind") or e.get("floor") or "quad" in e or e.get("arc") or e.get("with_shot"); sh_ = lambda k: next((x for x in P["shots"] if x["tl_in"] <= k < x["tl_out"]), None)
    def scene(k):                                 # words in the scene travel with the whip or zoom at the cuts; tracked words follow the picture itself
        k = k + w.f0; q = sh_(min(int(k - 1e-6), w.f1 - 1))
        if hom: a = hom.get(int(k), np.eye(3)); b = hom.get(int(k) + 1, a); return a + (b - a) * (k - int(k))
        return carried(q, k - q["tl_in"]) if q else np.eye(3)
    sample = sorted({w.f0 + min(w.n - 1, int(v * w.n)) for v in (.04, .12, .25, .5, .85, .97)}); run = sample if draft else range(w.f0, w.f1); f = D / "layers" / f"t{j:02d}.mov"; p = None; seen = 0.; h2, w2 = int(H * S), int(W * S)
    if not draft: p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba64le", "-s", f"{W}x{H}", "-r", f"{w.fps:g}", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "prores_ks", "-profile:v", "4", "-qscale:v", "12", "-alpha_bits", "8", "-pix_fmt", "yuva444p10le", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(f)], stdin=subprocess.PIPE)
    blank = np.zeros((h2, w2, 4), np.uint16); blank[..., :3] = (hx(w.L["glowc"]) * 65535).astype(np.uint16); th = round(270 * H / W)
    for i in run:
        (x0, y0, x1, y1), c, al = w.frame(i - w.f0, mats.get(i), scene if own or hom else None); seen = max(seen, float((al > .5).sum()) / (w2 * h2)); im = blank.copy(); im[y0:y1, x0:x1] = (np.dstack([c, al]) * 65535).astype(np.uint16)
        if p: p.stdin.write(im.tobytes())
        if sheet and i in sample:
            s = next((s for s in P["shots"] if s["tl_in"] <= i < s["tl_out"]), P["shots"][-1]); bg = np.full((th, 270, 3), .12, np.float32); q = im.astype(np.float32) / 65535; q[..., :3] *= q[..., 3:]; q = cv2.resize(q, (270, th), interpolation=cv2.INTER_AREA)
            if s.get("baked"): v = cv2.VideoCapture(str(D / "shots" / s["baked"])); v.set(cv2.CAP_PROP_POS_FRAMES, i - s["tl_in"]); ok, k = v.read(); bg = cv2.cvtColor(cv2.resize(k, (270, th), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255 if ok else bg
            pics[i] = ((bg * (1 - q[..., 3:]) + q[..., :3]).clip(0, 1) * 255).astype(np.uint8)
    if p: p.stdin.close(); p.wait()
    note = "" if seen > .0004 else "  CHECK: hardly anything of it is visible"
    if w.dur < (.02 * len(w.l) + .07 if w.L["kind"] == "neon" else .06 * len(w.l) + .15): note += f"  CHECK: {w.dur:.2f} s is short for {len(w.l)} letters"
    lay = None if draft else {"file": f.name, "name": re.sub(r"[{}\n]", " ", e["text"]).strip()[:40], "look": e["look"], "tl_in": w.f0, "frames": w.n, "z": 2 if e.get("behind") else 3, "scene": bool(own)}
    return j, f"text {j}: {re.sub(chr(10), ' / ', e['text'])!r} {e['look']}, {w.f0 / w.fps:.2f}-{w.f1 / w.fps:.2f} s{' behind the subject' if e.get('behind') else ''}{' stuck to the scene' if e.get('track') else ''}{note}", lay, np.hstack([pics[i] for i in sample]) if pics else None, 0

def route(job):
    if job[1]["look"] == "scene3d": from make_words3d import make as m3; return m3(job)
    return make(job)

if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")      # Tamil words and folder names on Windows
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("plan"); ap.add_argument("looks"); ap.add_argument("--sheet"); ap.add_argument("--only"); ap.add_argument("--draft", action="store_true", help="half size, sheet only: seconds instead of minutes"); a = ap.parse_args()
    T = json.load(open(a.looks, encoding="utf-8")).get("text", []); only = {int(x) for x in a.only.split(",")} if a.only else None; (Path(a.plan).parent / "layers").mkdir(exist_ok=True); jobs = []; new = []; rows = []
    if not T: sys.exit('looks.json has no "text" list')
    for j, e in enumerate(T, 1):
        if e.get("look") != "scene3d" and e.get("look") not in LOOKS: sys.exit(f"text {j}: unknown look {e.get('look')!r}; use scene3d, {', '.join(LOOKS)}")
        if not only or j in only: jobs.append((j, e, a.plan, a.draft, bool(a.sheet)))
    with Pool(min(os.cpu_count() or 2, len(jobs))) as pool:
        for j, msg, lay, row, bad in pool.imap(route, jobs):
            print(msg, flush=True)
            if bad: pool.terminate(); sys.exit(1)
            new += [lay] if lay else []; rows += [row] if row is not None else []
    if new: add_layers(a.plan, new, "text")
    if a.sheet and rows: cv2.imwrite(a.sheet, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))
