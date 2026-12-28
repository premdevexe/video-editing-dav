#!/usr/bin/env python3
"""Make fire, sparks, smoke, light streaks, dust, shock rings, energy ribbons, light strokes, arcs, light curtains, ground cracks and beams as overlay clips with transparency, already in the right place.
  python3 make_elements.py --plan plan/plan.json --looks looks.json        everything in the "elements" list; the timeline file places it
  python3 make_elements.py fire -o fire.mov --at "0.31,0.66;0.69,0.65" --angle 90 --length 0.22 --seconds 0.9        one clip by itself
looks.json: {"elements": [{"kind": "fire", "shot": 5, "at": "0.31,0.66;0.69,0.65", "angle": 90, "length": 0.22, "seconds": 0.6},
                          {"kind": "smoke", "shot": 6, "from": "s6+0.1", "at": "0.45,0.62", "angle": 215, "behind": true}]}
at       place(s) as fractions of the finished frame, separated by ; . A place can move: "frame:x,y>frame:x,y", frames of the element.
         streaks: the points are the subject's top edge from left to right.
angle    direction it shoots: 0 right, 90 down, 180 left, 270 up.   behind: the subject stays in front of it.
past_cut: true lets it run on over the next shot; otherwise it ends with its own.
other keys are the options below. chrome writes a .cube look that turns a masked subject into liquid metal."""
import argparse, json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).parent))

def places(spec, W, H):
    out = []
    for e in spec.split(";"):
        k = sorted((float(p.split(":")[0]) if ":" in p else 0., *map(float, p.split(":")[-1].split(","))) for p in e.split(">"))
        F, X, Y = zip(*k); out.append(lambda i, F=F, X=X, Y=Y: (float(np.interp(i, F, X)) * W, float(np.interp(i, F, Y)) * H))
    return out

def cloud(n, beta, seed):                        # seamless cloud texture around 0.5
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n); k = np.hypot(*np.meshgrid(f, f)); k[0, 0] = 1
    z = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * (k / (k + 3 / n)) ** 2 / k ** beta).real
    return np.clip((z - z.mean()) / z.std() * .2 + .5, 0, 1).astype(np.float32)

def tap(tex, x, y): n = tex.shape[0]; return cv2.remap(tex, (x * n % n).astype(np.float32), (y * n % n).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
def glow(im, amount, size=9):                    # wide soft light, done at quarter size
    s = cv2.resize(im, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); s = cv2.GaussianBlur(s, (0, 0), size)
    return cv2.addWeighted(im, 1, cv2.resize(s, (im.shape[1], im.shape[0])), amount, 0)
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def flame(N, fps, angle, width, hold, seed, wind, n=160, dom=1.7, cool=5.4):
    """Heat pictures of a jet of burning gas, from a small gas simulation. The square is dom flame lengths wide, the nozzle at .5 - .36 * direction."""
    A = np.radians(angle); dx, dy = np.cos(A), np.sin(A); nx, ny = .5 - .36 * dx, .5 - .36 * dy; m = 2 * n; dt = 1 / 120; sub = max(1, round(120 / fps)); dt = 1 / fps / sub
    y, x = np.mgrid[0:n, 0:n].astype(np.float32); Y, X = np.mgrid[0:m, 0:m].astype(np.float32); kx = np.fft.rfftfreq(n)[None]; ky = np.fft.fftfreq(n)[:, None]; k2 = kx ** 2 + ky ** 2; k2[0, 0] = 1
    sponge = np.clip(np.minimum(np.minimum(x, n - 1 - x), np.minimum(y, n - 1 - y)) / (n * .08), 0, 1); wide = cv2.resize(sponge, (m, m)); rn = width * .5 / dom
    along = lambda X, Y, s: (X / s - nx) * dx + (Y / s - ny) * dy; across = lambda X, Y, s: (Y / s - ny) * dx - (X / s - nx) * dy
    Mv = np.exp(-(across(x, y, n) / rn) ** 2 - (along(x, y, n) / rn) ** 2); Mt = np.exp(-1.6 * ((across(X, Y, m) / rn) ** 2 + (along(X, Y, m) / rn) ** 2)); s = 8 / dom * n * dt          # full speed: eight lengths a second
    al, cr = along(x, y, n).clip(0) * dom, across(x, y, n) * dom; w0 = width * .5 + .3 * al; G = (np.exp(-(cr / w0) ** 2) / (1 + (al / .45) ** 2) * (along(x, y, n) > -.02)).astype(np.float32) * s * .8; o = np.sign(cr) * np.abs(cr / w0).clip(0, 1) * G * .34
    gu, gv = G * dx - o * dy, G * dy + o * dx                                                                                   # the mean flow of a jet keeps the flame on its line
    u = np.zeros((n, n), np.float32); v = u.copy(); T = np.zeros((m, m), np.float32); C = [cloud(256, b, seed * 7 + j) for j, b in enumerate((1.7, 1.9, 1.3))]; sob = lambda z, a, b: cv2.Sobel(z, cv2.CV_32F, a, b, scale=.125)
    for i in range(N):
        acc = 0; wx, wy = wind(i)[0] * n / sub, wind(i)[1] * n / sub
        for q in range(sub):
            t = i / fps + q * dt; on = float(ease(t / .05)) * (1 if hold else float(N / fps - t > .20)); puff = .75 + .35 * np.sin(t * 38 + seed) * np.sin(t * 23 + 2 * seed); hot = cv2.resize(T, (n, n), interpolation=cv2.INTER_AREA)
            fx, fy = tap(C[0], x / n * 2.1 + t * .7, y / n * 2.1 - t * 1.3) - .5, tap(C[1], x / n * 2.1 - t * 1.1, y / n * 2.1 + t * .9) - .5
            u += fx * s * .9 * hot + (gu * max(on, .25) - u) * dt * 9; v += (fy * .9 - .012) * s * hot + (gv * max(on, .25) - v) * dt * 9
            w = sob(v, 1, 0) - sob(u, 0, 1); gx, gy = sob(np.abs(w), 1, 0), sob(np.abs(w), 0, 1); g = np.sqrt(gx * gx + gy * gy) + 1e-4; u += .32 * gy / g * w; v -= .32 * gx / g * w                  # keeps the small curls alive
            if on > 0:
                b = Mv * min(1, on * .5); wob = (float(tap(C[2], np.full((1, 1), t * 1.7, np.float32), np.full((1, 1), .3, np.float32))[0, 0]) - .5) * .5
                jx, jy = tap(C[0], x / n * 3.1 + t * 3.7, y / n * 3.1 - t * 2.3) - .5, tap(C[1], x / n * 3.1 - t * 2.9, y / n * 3.1 + t * 3.3) - .5
                u += b * (s * (puff * (dx - dy * wob) + 1.7 * jx) - u); v += b * (s * (puff * (dy + dx * wob) + 1.7 * jy) - v)
                T = np.maximum(T, Mt * on * (.55 + 1.5 * (tap(C[2], X / m * 2.2 + t * 2.1, Y / m * 2.2 - t * 2.9) - .3)).clip(0, 1.3))
            F, H = np.fft.rfft2(u), np.fft.rfft2(v); d = (kx * F + ky * H) / k2; u = np.fft.irfft2(F - kx * d, (n, n)).astype(np.float32) * sponge; v = np.fft.irfft2(H - ky * d, (n, n)).astype(np.float32) * sponge      # gas neither piles up nor vanishes
            U, V = cv2.resize(u, (m, m)) * 2 + wx * 2, cv2.resize(v, (m, m)) * 2 + wy * 2; mv = lambda z, k, f: cv2.remap(z, X - k * U, Y - k * V, f, borderMode=cv2.BORDER_CONSTANT)
            back = mv(T, 1, cv2.INTER_CUBIC); T = np.clip(back + .5 * (T - mv(back, -1, cv2.INTER_CUBIC)), mv(cv2.erode(T, None), 1, cv2.INTER_LINEAR), mv(cv2.dilate(T, None), 1, cv2.INTER_LINEAR))                  # carried along without smearing
            u, v = cv2.remap(u, x - u - wx, y - v - wy, cv2.INTER_LINEAR), cv2.remap(v, x - u - wx, y - v - wy, cv2.INTER_LINEAR)
            T = np.maximum(T * (1 - cool * dt * .4) - cool * dt * .24 * (.4 + 1.2 * tap(C[0], X / m * 3 - t, Y / m * 3 + t)), 0) * wide; acc = acc + T / sub
        yield acc * (1 if hold else float(ease((N - i) / fps / .10)))

def fire(a, W, H, N, r):                         # three thin flames in front of each other make a thick one; colours measured from the reference
    pal = np.zeros((256, 1, 3), np.uint8); xs = [0, 28, 62, 100, 140, 178, 214, 240, 255]; A = np.radians(a.angle)
    for c, v in enumerate(([0, 70, 176, 236, 250, 251, 252, 253, 255], [0, 14, 52, 88, 125, 176, 214, 229, 242], [0, 2, 6, 8, 6, 6, 22, 70, 150])): pal[:, 0, c] = np.interp(range(256), xs, v)
    z = max(16, round(a.length * H * 1.7)); E = places(a.at, W, H); wind = lambda e: lambda i: ((e(i - 1)[0] - e(i)[0]) / z, (e(i - 1)[1] - e(i)[1]) / z) if i else (0, 0)
    J = [zip(*[flame(N, a.fps, a.angle, a.width * 1.5, a.hold, a.seed * 10 + 100 * q + j, wind(e)) for j in range(3)]) for q, e in enumerate(E)]
    for i in range(N):
        I = np.zeros((H, W), np.float32)
        for e, j in zip(E, J):
            f = 1 - np.exp(-1.9 * sum(np.clip(h, 0, 1.3) * k for h, k in zip(next(j), (.55, .5, .45)))); f = cv2.resize(cv2.GaussianBlur(f, (0, 0), 1.1), (z, z), interpolation=cv2.INTER_LINEAR); x, y = e(i)
            X, Y = round(x - (.5 - .36 * np.cos(A)) * z), round(y - (.5 - .36 * np.sin(A)) * z); x0, y0, x1, y1 = max(0, X), max(0, Y), min(W, X + z), min(H, Y + z)
            if x1 > x0 and y1 > y0: np.maximum(I[y0:y1, x0:x1], f[y0 - Y:y1 - Y, x0 - X:x1 - X], out=I[y0:y1, x0:x1])
        yield glow(cv2.LUT(cv2.merge([(I * 255).clip(0, 255).astype(np.uint8)] * 3), pal), .4, 13)

def shine(shot, k0, M, out, W, H, fps, power):   # the fire's own light on the car and the ground: the shot itself, warmer and brighter near the flames
    c = cv2.VideoCapture(str(shot)); c.set(cv2.CAP_PROP_POS_FRAMES, k0); warm = np.array([1, .52, .16], np.float32); ff = encoder(out, W, H, fps); h, w = M[0].shape
    for m in M:
        ok, f = c.read()
        if not ok: break
        f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32) / 255; E = (1.3 * cv2.GaussianBlur(m, (0, 0), h * .035) + 1.9 * cv2.GaussianBlur(m, (0, 0), h * .10)).clip(0, 1); E = cv2.resize(E, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1)[..., None]
        t = np.minimum(1, f + (f * 1.1 + .05) * warm * E * power); al = ((t - f) / (1.004 - f)).max(2).clip(0, 1); al = np.where(al < .008, 0, al)[..., None]; C = np.where(al > 0, (t - f * (1 - al)) / np.maximum(al, .008), 0)
        ff.stdin.write(np.dstack([(C * 255 + .5).clip(0, 255), al * 255 + .5]).astype(np.uint8).tobytes())
    ff.stdin.close(); return ff.wait() == 0

def sparks(a, W, H, N, r):
    E = places(a.at, W, H); P = np.zeros((0, 7)); A = np.radians(a.angle); sub = 3
    for i in range(N):
        im = np.zeros((H, W, 3), np.uint8)
        if a.hold or i < N - .35 * a.fps:
            for e in E:
                k = r.poisson(a.rate / a.fps); x, y = e(i); an = A + r.normal(0, a.spread, k); sp = H * r.gamma(2.2, .24, k) * a.speed
                P = np.vstack([P, np.c_[np.full(k, x) + r.normal(0, 3, k), np.full(k, y), np.cos(an) * sp, np.sin(an) * sp, np.zeros(k), r.uniform(.18, .62, k), r.uniform(.6, 1.9, k)]])
        for _ in range(sub):
            d = 1 / a.fps / sub; P[:, 0:2] += P[:, 2:4] * d; P[:, 3] += 1.35 * H * d; P[:, 2:4] *= 1 - 1.6 * d; P[:, 4] += d
        P = P[P[:, 4] < P[:, 5]]
        for x, y, vx, vy, ag, li, th in P:
            q = ag / li; b = (1 - q) ** .7; c = (255 * b, (235 - 150 * q) * b, (170 * (1 - q) ** 2) * b); s = 1.5 / a.fps
            cv2.line(im, (int(x * 16), int(y * 16)), (int((x - vx * s) * 16), int((y - vy * s) * 16)), c, max(1, int(round(th * W / 720 * (1.1 - .5 * q)))), cv2.LINE_AA, 4)
        yield glow(im, 1.5, 5)

def smoke(a, W, H, N, r):
    w, h = W // 2, H // 2; E = places(a.at, w, h); A = np.radians(a.angle); n = 192; y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; S = []
    for j in range(7):
        c = cv2.GaussianBlur(cloud(n, 2.5, a.seed + 20 + j), (0, 0), 1.6); d = np.hypot(x, y) + (c - .5) * 1.25; al = ease((.86 - d) / .5).astype(np.float32) * (.35 + .65 * c)
        lit = np.clip(.66 + (np.roll(c, -12, 0) - np.roll(c, 12, 0)) * .8 - .2 * y, .22, 1).astype(np.float32); S.append((al, lit))
    P = []; hz = a.rate / 10
    for i in range(N):
        C = np.zeros((h, w), np.float32); t = i / a.fps
        if a.hold or i < N - .3 * a.fps:
            for e in E:
                for _ in range(r.poisson(hz / a.fps)):
                    an = A + r.normal(0, a.spread * 1.3); sp = h * r.uniform(.10, .34) * a.speed; ex, ey = e(i)
                    P.append([ex + r.normal(0, h * .012), ey + r.normal(0, h * .012), np.cos(an) * sp, np.sin(an) * sp, i, r.uniform(.8, 1.5), r.integers(7), r.uniform(0, 360), r.uniform(-50, 50), r.uniform(.75, 1.2)])
        P = [p for p in P if (i - p[4]) / a.fps < p[5]]
        for p in P:
            q = (i - p[4]) / a.fps / p[5]; p[0] += p[2] / a.fps * (1 - .6 * q); p[1] += (p[3] - h * .10 * q) / a.fps
            R = h * a.length * (.10 + .34 * q ** .6) * p[9]; op = min(1, q / .08) * (1 - q) ** 1.1 * .8; al, lit = S[p[6]]; k = R * 2 / n
            m = cv2.getRotationMatrix2D((n / 2, n / 2), p[7] + p[8] * q, k); X, Y, z = int(p[0] - R * 1.45), int(p[1] - R * 1.45), int(R * 2.9)
            x0, y0, x1, y1 = max(0, X), max(0, Y), min(w, X + z), min(h, Y + z)
            if x1 <= x0 or y1 <= y0: continue
            m[0, 2] += R * 1.45 - n / 2; m[1, 2] += R * 1.45 - n / 2; al = cv2.warpAffine(al, m, (z, z))[y0 - Y:y1 - Y, x0 - X:x1 - X] * op; li = cv2.warpAffine(lit, m, (z, z))[y0 - Y:y1 - Y, x0 - X:x1 - X]
            C[y0:y1, x0:x1] = C[y0:y1, x0:x1] * (1 - al) + li * al
        g = (C.clip(0, 1) * 235).astype(np.uint8); yield cv2.resize(cv2.merge([g, g, g]), (W, H), interpolation=cv2.INTER_CUBIC)

def streaks(a, W, H, N, r):
    B = [e(0) for e in places(a.at, W, H)]; n = int(a.count); s = np.sort(r.uniform(0, 1, n) * .25 + np.linspace(0, 1, n) * .75); bx = np.interp(s, np.linspace(0, 1, len(B)), [b[0] for b in B]); by = np.interp(bx, *zip(*sorted(B)))
    hgt = a.length * H * (.16 + .84 * np.exp(-((s - .5) / .2) ** 2)) * r.uniform(.72, 1.12, n); ph = r.uniform(0, 6.3, n); dl = r.uniform(0, .07, n) + .10 * abs(s - .5); wh = r.random(n) < .6; q = np.linspace(0, 1, 40); col = np.array(a.color.split(","), float)
    for i in range(N):
        t = i / a.fps; im = np.zeros((H, W, 3), np.uint8); left = (N - i) / a.fps
        for j in range(n):
            hd = 1 - (1 - np.clip((t - dl[j]) / .26, 0, 1)) ** 3; tl = 0 if a.hold else ease(1 - left / .3)
            if hd <= tl + .02: continue
            z = tl + (hd - tl) * q; k = min(1, hgt[j] / (.3 * H)); x = bx[j] + W * .035 * k * z ** 1.6 * (np.sin(z * 4.2 - t * 5 + ph[j] * .25) + 1.1 * z); y = by[j] - z * hgt[j]
            half = W / 1080 * (1.2 + 4.6 * np.sin(np.pi * np.clip(q * .93 + .05, 0, 1)) ** .8) * (.55 + .45 * k) * (.85 + .15 * np.sin(t * 40 + ph[j]))
            pts = np.r_[np.c_[x - half, y], np.c_[x + half, y][::-1]]; cv2.fillPoly(im, [np.round(pts * 16).astype(np.int32)], tuple((np.array([255, 255, 255.]) if wh[j] else col).tolist()), cv2.LINE_AA, 4)
        yield glow(im, .9, 7)

def dust(a, W, H, N, r):
    n = int(a.count * 5); p = np.c_[r.uniform(0, W, n), r.uniform(0, H, n), r.uniform(.25, 1, n), r.uniform(0, 6.3, n)]; A = np.radians(a.angle)
    for i in range(N):
        im = np.zeros((H, W, 3), np.uint8); t = i / a.fps; f = ease(t / .15) * (1 if a.hold else ease((N - i) / a.fps / .25))
        for x, y, d, ph in p:
            v = W * .5 * d * a.speed; vx, vy = np.cos(A) * v, np.sin(A) * v + W * .05 * np.sin(t * 2 + ph); x, y = (x + vx * t) % W, (y + vy * t) % H
            b = 255 * f * d * (.55 + .45 * np.sin(t * 9 + ph)); cv2.line(im, (int(x * 16), int(y * 16)), (int((x - vx * .016) * 16), int((y - vy * .016) * 16)), (b, b, b), max(1, int(W / 300 * d)), cv2.LINE_AA, 4)
        yield glow(im, .8, 3)

def ring(a, W, H, N, r):
    w, h = W // 2, H // 2; e = places(a.at, w, h)[0]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); col = np.array(a.color.split(","), np.float32)
    for i in range(N):
        q = i / max(1, N - 1); x0, y0 = e(i); d = np.hypot(x - x0, (y - y0) / a.flat); R = w * a.length * 2.4 * (1 - (1 - q) ** 2.6); th = w * (.012 + .07 * q); z = np.exp(-((d - R) / th) ** 2) + .35 * np.exp(-((d - R * .8) / (th * 2)) ** 2)
        yield cv2.resize((z[..., None] * (1 - q) ** 1.3 * (col * .75 + 64)).clip(0, 255).astype(np.uint8), (W, H))

def energy(a, W, H, N, r):                       # a ribbon of light sweeping over the ground into a burst with lightning
    w, h = W // 2, H // 2; x0, y0 = places(a.at, w, h)[0](0); L = a.length * w * 1.6; col = np.array(a.color.split(","), np.float32); S = []
    for sgn in (1, -1):                           # two arms, out of the picture on one side and round the front on the other
        q = np.linspace(0, 1, 160); th = q * 3.9 + (0 if sgn > 0 else np.pi * .92); rad = L * (.10 + 1.15 * q ** .8); S.append(np.c_[np.cos(th) * rad * (1.25 if sgn > 0 else 1.0), np.sin(th) * rad * .36])
    for i in range(N):
        t = i / a.fps; T = N / a.fps; im = np.zeros((h, w, 3), np.float32); hd = float(ease(t / .22)); tl = 0. if a.hold else float(ease((t - (T - .28)) / .28)); fl = .85 + .15 * np.sin(t * 61) * np.sin(t * 37)
        turn = -.55 * t; c, s = np.cos(turn), np.sin(turn)
        for k, p in enumerate(S):
            n0, n1 = int(tl * 158), int(hd * 159); q = np.c_[p[:, 0] * c - p[:, 1] / .36 * s, (p[:, 0] * s + p[:, 1] / .36 * c) * .36] + [x0, y0]; u = np.linspace(0, 1, 160)
            for m in range(n0, n1):               # wide near the camera, thin far off
                near = np.clip(.5 + (q[m, 1] - y0) / (L * .7), .18, 1.6); b = np.sin(np.pi * np.clip(u[m] * .92 + .06, 0, 1)) ** .5 * fl; z = tuple(((q[m + g] * 16).astype(int).tolist()) for g in (0, 1))
                cv2.line(im, z[0], z[1], tuple((col * .55 * b).tolist()), max(1, int(w * .095 * near)), cv2.LINE_AA, 4)
            for m in range(n0, n1): near = np.clip(.5 + (q[m, 1] - y0) / (L * .7), .18, 1.6); cv2.line(im, (q[m] * 16).astype(int).tolist(), (q[m + 1] * 16).astype(int).tolist(), (235, 240, 255), max(1, int(w * .024 * near)), cv2.LINE_AA, 4)
        pw = float(ease((t - .10) / .10)) * (1 - tl) ** 1.5 * fl
        if pw > .02:
            for m in range(9):                   # lightning: jagged arms, new every two frames
                g = np.random.default_rng(a.seed * 1000 + i // 2 * 17 + m); an = g.uniform(0, 2 * np.pi); ln = L * g.uniform(.25, .85) * pw; k = 9; z = np.linspace(0, 1, k); jt = np.cumsum(g.normal(0, .16, k)); q = np.c_[x0 + np.cos(an + jt) * ln * z, y0 + np.sin(an + jt) * ln * z * .5]
                for b in range(k - 1): cv2.line(im, (q[b] * 16).astype(int).tolist(), (q[b + 1] * 16).astype(int).tolist(), (225, 230, 255), max(1, int(w * .034 * (1 - z[b]) ** 1.2)), cv2.LINE_AA, 4)
            cv2.ellipse(im, (int(x0), int(y0)), (max(1, int(L * .40 * pw)), max(1, int(L * .070 * pw))), 0, 0, 360, (245, 246, 255), -1, cv2.LINE_AA)
        im = cv2.GaussianBlur(im, (0, 0), 1.0); q = cv2.resize(im, (w // 4, h // 4), interpolation=cv2.INTER_AREA); g = sum(cv2.GaussianBlur(q, (0, 0), s_ * w / 540) * k_ for s_, k_ in ((3, .7), (10, .8), (26, .7))); g = g * (.35 + .65 * col / 255)
        yield cv2.resize((im + cv2.resize(g, (w, h))).clip(0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC)

def slash(a, W, H, N, r):                        # brush strokes of light rushing along the bodywork
    w, h = W // 2, H // 2; e = places(a.at, w, h)[0]; L = a.length * w; A = np.radians(a.angle); d = np.array([np.cos(A), np.sin(A)]); n = np.array([-d[1], d[0]]); col = np.array(a.color.split(","), np.float32); K = [(r.normal(0, .20), r.uniform(-.55, .35), r.uniform(.25, 1), r.uniform(.25, 1) ** 1.6, r.uniform(0, .10)) for _ in range(11)]
    for i in range(N):
        t = i / a.fps; T = N / a.fps; im = np.zeros((h, w, 3), np.float32); x, y = e(i)
        for o, s, ln, th, dl in K:
            q = float(ease((t - dl) / .14)); b = q * (1 - float(ease((t - T + .16) / .16))); c = np.array([x, y]) + n * o * L * .75 + d * (s + (t / T - .5) * .5) * L
            if b < .02: continue
            u = np.linspace(-.5, .5, 14); wd = L * .055 * th * np.sin(np.pi * (u + .5)) ** .6 * (1 + .35 * np.sin(u * 19 + s * 30)); p = c + np.outer(u * ln * L * q, d); pts = np.r_[p + np.outer(wd, n), (p - np.outer(wd, n))[::-1]]; cv2.fillPoly(im, [np.round(pts * 16).astype(np.int32)], tuple(((col + (255 - col) * .25 * th) * b).tolist()), cv2.LINE_AA, 4)
        yield cv2.resize(glow(im.clip(0, 255).astype(np.uint8), 1.1, 5), (W, H), interpolation=cv2.INTER_CUBIC)

def arcs(a, W, H, N, r):                         # coloured haze pushing in from one side, then big arcs of light sweeping across: for the end of a shot
    w, h = W // 2, H // 2; col = np.array(a.color.split(","), np.float32); y, x = np.mgrid[0:h, 0:w].astype(np.float32); x /= w; y /= h; X0, Y0 = places(a.at, 1, 1)[0](0)
    for i in range(N):
        t = i / max(1, N - 1); fog = np.exp(-(np.maximum(0, x - 1.5 * float(ease(t / .6)) + .35) / .42) ** 2 - ((y - Y0 + .10 * (x - .3)) / .20) ** 2) * float(ease(t / .3)) * (1 - float(ease((t - .75) / .25))); im = np.zeros((h, w, 3), np.float32)
        for k, (dl, off, th) in enumerate(((.25, 0, 1.), (.38, .07, .8), (.50, -.05, .45))):
            hd = float(ease((t - dl) / .30)); tl = float(ease((t - dl - .28) / .32)); u = np.linspace(tl, hd, 40)
            if hd - tl < .02: continue
            px = -.12 + 1.3 * u; py = Y0 + off + .16 * (1 - u) ** .8 - .20 * u ** 2.0; b = np.sin(np.pi * np.linspace(.03, .97, 40)) ** .5
            for m in range(39):
                p = [(int(px[g] * w * 16), int(py[g] * h * 16)) for g in (m, m + 1)]; cv2.line(im, *p, tuple((col * .9 * b[m]).tolist()), max(1, int(w * .036 * th * b[m])), cv2.LINE_AA, 4)
            for m in range(39): p = [(int(px[g] * w * 16), int(py[g] * h * 16)) for g in (m, m + 1)]; cv2.line(im, *p, (240, 244, 255), max(1, int(w * .015 * th * b[m])), cv2.LINE_AA, 4)
        im = glow(im.clip(0, 255).astype(np.uint8), 1.6, 12).astype(np.float32) + fog[..., None] * col * .72; yield cv2.resize(im.clip(0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)

def curtain(a, W, H, N, r):                      # broad columns of light falling from above, with coloured edges
    w, h = W // 2, H // 2; n = max(3, int(a.count) if a.count < 15 else 6); X = (np.arange(n) + .5) / n + r.uniform(-.03, .03, n); wd = r.uniform(.075, .125, n) * 6 / n; low = r.uniform(.70, 1.15, n) * a.length * 1.6; dl = r.uniform(0, .16, n); C = cloud(256, 1.7, a.seed + 5); y, x = np.mgrid[0:h, 0:w].astype(np.float32); x /= w; y /= h
    for i in range(N):
        t = i / a.fps; T = N / a.fps; im = np.zeros((h, w, 3), np.float32)
        for k in range(n):
            q = float(ease((t - dl[k]) / .22)); up = 0 if a.hold else float(ease((t - T + .16) / .16)); b = low[k] * q * (1 + .05 * np.sin(t * 6 + k)) * (1 - up)
            if b < .01: continue
            cx = X[k] + .008 * np.sin(y[:, :1] * 9 + t * 4 + k)
            for c, s in enumerate((-.0045, 0, .0045)):      # red, green and blue slightly apart
                d = np.abs(x - cx - s) / wd[k] * 2; e = np.maximum(0, y - b + wd[k] * w / h * .5) / (wd[k] * w / h * .5); im[..., c] = np.maximum(im[..., c], np.clip((1.02 - np.sqrt(d ** 2 + e ** 2)) / .16, 0, 1) * np.clip((b - y) * h / 2 + 1, 0, 1))
        tx = tap(C, x * .9 + .2, y * .35 - t * .5); tone = np.dstack([.86 + .10 * tx, .72 + .16 * tx, .84 + .12 * tx]) * (.80 + .4 * (tx - .5))[..., None]; yield cv2.resize(glow((im * tone * 235).clip(0, 255).astype(np.uint8), .5, 7), (W, H), interpolation=cv2.INTER_LINEAR)

def cracks(a, W, H, N, r):                       # light breaking out of the ground: white all over, then veins, then gone
    from make_effects import cracked, ground, veins
    x, y = places(a.at, 1, 1)[0](0); G = ground(W, H, y, veins(W, H, a.seed), cx=x, wide=a.length * 4); col = np.array(a.color.split(","), np.float32)
    for i in range(N): yield glow((np.clip(cracked(G, i / a.fps), 0, 1)[..., None] * col).clip(0, 255).astype(np.uint8), .35, 7)

def beam(a, W, H, N, r):                         # a coloured line of light lying across the ground
    x, y = places(a.at, W, H)[0](0); col = np.array(a.color.split(","), np.float32); Y = np.arange(H, dtype=np.float32)[:, None]; X = np.linspace(-1, 1, W, dtype=np.float32)[None]
    for i in range(N): t = i / a.fps; T = N / a.fps; b = float(ease(t / .18) * (1 - ease((t - T + .3) / .3))) * (.9 + .1 * np.sin(t * 23)); d = np.abs(Y - y) / H; v = (np.exp(-(d / .0035) ** 2) * .55 + np.exp(-(d / .014) ** 2) * .35 + np.exp(-d / .035) * .15) * (1 - .35 * (X - .6 * t) ** 2).clip(0, 1); yield (v[..., None] * col * b).clip(0, 255).astype(np.uint8)

def chrome(path, n=33):                          # folds brightness three times, the way polished metal mirrors a room
    g = np.linspace(0, 1, n); b, gr, r = np.meshgrid(g, g, g, indexing="ij"); y = .2126 * r + .7152 * gr + .0722 * b
    v = .5 - .5 * np.cos(2 * np.pi * 2.6 * y ** .8); v = np.clip((v - .5) * 1.25 + .56, .03, 1); rgb = [v * .93 + c * .07 * v + t for c, t in ((r, -.005), (gr, 0), (b, .015))]
    with open(path, "w") as f:
        f.write(f'TITLE "liquid chrome"\nLUT_3D_SIZE {n}\n'); np.savetxt(f, np.c_[tuple(c.ravel().clip(0, 1) for c in rgb)], fmt="%.5f")

KIND = {"fire": fire, "sparks": sparks, "smoke": smoke, "streaks": streaks, "dust": dust, "ring": ring, "energy": energy, "slash": slash, "arcs": arcs, "curtain": curtain, "cracks": cracks, "beam": beam}
TINT = {"energy": "#5a6cff", "slash": "#35ff3a", "arcs": "#3f5cff", "cracks": "#ffffff", "beam": "#e05cff"}
def encoder(out, W, H, fps, black=False):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24" if black else "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "prores_ks", *(["-profile:v", "1", "-pix_fmt", "yuv422p10le"] if black else ["-profile:v", "4", "-qscale:v", "12", "-alpha_bits", "8", "-pix_fmt", "yuva444p10le"]),
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out], stdin=subprocess.PIPE)
def render(a, out, mats=None):
    W, H = map(int, a.size.split("x")); N = round(a.fps * a.seconds); small = []; a.angle = {"fire": 90, "sparks": 200, "smoke": 230, "dust": 160}.get(a.kind, 0) if a.angle is None else a.angle
    ff = encoder(out, W, H, a.fps, a.black)
    for i, im in enumerate(KIND[a.kind](a, W, H, N, np.random.default_rng(a.seed))):
        if a.kind == "fire": small.append(cv2.resize(im[..., 1], (W // 8, H // 8), interpolation=cv2.INTER_AREA).astype(np.float32) / 255)
        if a.black: ff.stdin.write(im.tobytes()); continue
        al = im.max(2); c = cv2.divide(im, cv2.merge([np.maximum(al, 1)] * 3), scale=255); al = cv2.multiply(al, 255 - mats[min(i, len(mats) - 1)], scale=1 / 255) if mats else al; ff.stdin.write(np.dstack([c, al]).tobytes())
    ff.stdin.close()
    if ff.wait(): sys.exit(f"Could not write {out}")
    return small

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", nargs="?", choices=[*KIND, "chrome"]); p.add_argument("-o", "--out"); p.add_argument("--plan"); p.add_argument("--looks"); p.add_argument("--black", action="store_true", help="on black instead of transparent, for Composite Mode Add")
    p.add_argument("--size", default="1080x1920"); p.add_argument("--fps", type=float, default=60); p.add_argument("--seconds", type=float, default=1.2)
    p.add_argument("--at", default="0.5,0.6"); p.add_argument("--angle", type=float); p.add_argument("--length", type=float, default=.25, help="reach, as a fraction of the frame")
    p.add_argument("--width", type=float, default=.2, help="fire: jet width against its length"); p.add_argument("--shine", type=float, default=1, help="fire, in the looks list: how strongly it lights the car and the ground, 0 = not"); p.add_argument("--spread", type=float, default=.3); p.add_argument("--speed", type=float, default=1)
    p.add_argument("--rate", type=float, default=420, help="sparks per second; smoke uses a tenth"); p.add_argument("--count", type=float, default=26, help="streaks; dust uses five times this")
    p.add_argument("--color", default=None, help="r,g,b or #rrggbb"); p.add_argument("--flat", type=float, default=1, help="ring: 0.35 lies on the ground, 1 faces the camera")
    p.add_argument("--hold", action="store_true", help="keep going to the last frame instead of dying out"); p.add_argument("--seed", type=int, default=1); a = p.parse_args()
    rgb = lambda c: ",".join(str(int(c[i:i + 2], 16)) for i in (1, 3, 5)) if str(c).startswith("#") else c
    if a.kind == "chrome": chrome(a.out or "chrome.cube"); raise SystemExit
    if a.kind: a.color = rgb(a.color or TINT.get(a.kind, "70,205,215")); render(a, a.out or a.kind + ".mov"); raise SystemExit
    if not (a.plan and a.looks): p.error("give a kind, or --plan and --looks")
    from motion import add_layers, moment
    P = json.load(open(a.plan)); D = Path(a.plan).parent; (D / "layers").mkdir(exist_ok=True); new = []
    for j, e in enumerate(json.load(open(a.looks, encoding="utf-8")).get("elements", []), 1):
        if e.get("kind") not in KIND: sys.exit(f"element {j}: unknown kind {e.get('kind')!r}; use {', '.join(KIND)}")
        s = next((x for x in P["shots"] if x["n"] == e.get("shot")), None)
        if not s: sys.exit(f"element {j}: there is no shot {e.get('shot')}")
        f0 = round(moment(e.get("from", f"s{s['n']}"), P) * P["fps"]); n = max(2, min(round(float(e.get("seconds", 1.2)) * P["fps"]), (P["frames"] if e.get("past_cut") else s["tl_out"]) - f0)); b = argparse.Namespace(**{**vars(a), **{k: v for k, v in e.items() if k not in ("shot", "from", "behind", "past_cut")}, "size": f"{P['size'][0]}x{P['size'][1]}", "fps": P["fps"], "seconds": n / P["fps"], "black": False}); b.color = rgb(b.color or TINT.get(b.kind, "70,205,215")); b.seed = e.get("seed", j); mats = None
        if e.get("behind"):
            if not s.get("matte"): sys.exit(f"element {j} goes behind the subject of shot {s['n']}: run bake_shots.py with --looks first")
            from make_matte import video
            m = [x[..., 0] for x in video(D / "mattes" / s.get("matte_fx", s["matte"]))]; mats = [m[min(max(f0 - s["tl_in"] + i, 0), len(m) - 1)] if f0 + i < s["tl_out"] else np.zeros_like(m[0]) for i in range(n)]
        f = f"e{j:02d}_{e['kind']}.mov"; M = render(b, str(D / "layers" / f), mats)[:max(0, s["tl_out"] - f0)]
        if M and b.shine > 0 and s.get("baked"):
            g = f"e{j:02d}_fire_light.mov"
            if shine(D / "shots" / s["baked"], f0 - s["tl_in"], M, str(D / "layers" / g), *P["size"], P["fps"], b.shine): new.append({"file": g, "name": f"fire light s{s['n']:02d}", "look": "fire light", "tl_in": f0, "frames": len(M), "z": .5})
        new.append({"file": f, "name": f"{e['kind']} s{s['n']:02d}", "look": e["kind"], "tl_in": f0, "frames": n, "z": 1.5 if e.get("behind") else 2.5}); print(f"element {j}: {e['kind']} on shot {s['n']}, {f0 / P['fps']:.2f}-{(f0 + n) / P['fps']:.2f} s", flush=True)
    add_layers(a.plan, new, "element") if new else print('looks.json has no "elements" list')
