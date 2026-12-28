#!/usr/bin/env python3
"""Turn audit.json + clips.json into a cut sheet Resolve can be driven from.
  python3 plan_edit.py audit.json clips.json --fps 60 --length 15 --start 0 [--sfx FOLDER] -o OUTDIR
Writes plan.md (cut sheet), plan.json, markers.edl (Resolve timeline markers).

Every shot gets a time-remap graph from motion.py, fastest at the cuts and slow between: through, there and back, wave or launch. bake_shots.py turns the rows into finished shots. The points and speeds in the sheet are the same graph in three
steps, for building a shot by hand. Photos get Zoom keyframes with the same shape instead of speeds.
--loop ends on shot 1's clip so the reel repeats without a visible join."""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from motion import TAU, REST, GRAPHS, ONE_WAY, REEL, curve, mean_speed, progress, swing, travel

def tc(frame, fps, base=0):
    f = int(round(fps)); n = int(frame) + base * 3600 * f
    return f"{n // (3600 * f):02d}:{n // (60 * f) % 60:02d}:{n // f % 60:02d}:{n % f:02d}"

def cuts(a, start, length, style, finale=False, hit_min=.55):
    if style == "hits":
        end = min(start + length, a["duration"]); H = [h for h in a["hits"] if start + .15 < h["time"] < end - .15 and h["strength"] >= hit_min]
        out = [start]
        for h in H:
            if h["time"] - out[-1] >= .18: out.append(h["time"])
        return out + [end]
    end = min(start + length, a["duration"]); B = [b for b in a["beats"] if start + .15 < b < end - .15]
    beat = 60 / a["bpm"]
    en = dict(zip(a["beats"], a["beat_energy"])); bars = set(a["bar_starts"]); drops = [d["time"] for d in a["drops"]]
    out = [start]; n = 0
    for i, b in enumerate(B):
        n += 1
        nxt = B[i + 1] if i + 1 < len(B) else end
        after_drop = any(0 <= b - d < 4 * beat - .05 for d in drops)
        long_ok = {"calm": 2, "smooth": 1, "standard": 1, "hard": 1}[style] * (2 if beat < .4 else 1)
        if n < long_ok and not after_drop and b not in bars and not any(abs(b - d) < .02 for d in drops): continue
        out.append(b); n = 0
        # Half-beat pairs are an accent: on a drop, or once per bar on loud beats.
        accent = after_drop or (style == "hard" and en[b] > .7) or (style == "standard" and en[b] > .8 and b in bars)
        if style != "smooth" and accent and beat > .4 and nxt - b > .8 * beat: out.append((b + nxt) / 2)
    if finale and len(B) > 6:
        # Rapid quarter-beat cuts for two beats, then one long closing shot of about two beats.
        k = next((i for i in range(len(B) - 1, -1, -1) if end - B[i] >= 1.6 * beat), len(B) - 1)
        div = 4 if beat > .5 else 2
        burst = [B[i] + (B[i + 1] - B[i]) * j / div for i in range(k - 2, k) for j in range(div)]
        out = [t for t in out if t < B[k - 2] - .02] + burst + [B[k]]
    return out + [end]

def pattern_cuts(a, start, length, pattern, begin=None):
    """Repeat shot lengths given in beats, such as 1.5,.5,.5,.5,1. One shot per beat until the first full pattern."""
    end = min(start + length, a["duration"]); b = np.array(a["beats"]); last = len(b) - 1; step = float(np.median(np.diff(b)))
    at = lambda i: float(np.interp(i, range(len(b)), b)) + min(i, 0) * step + max(i - last, 0) * step
    P = sum(pattern); edges = np.cumsum([0] + pattern[:-1]); first = int(np.argmax(b >= start - .02))
    ht = np.array([h["time"] for h in a["hits"]]); hs = np.array([h["strength"] for h in a["hits"]])
    force = lambda i: float(hs[np.abs(ht - at(i)) < .06].max(initial=0))
    if begin is not None: i0 = int(np.abs(b - begin).argmin())
    else:                       # the phase whose cuts fall on strong hits and whose skipped slots are quiet
        best = []
        for o in range(int(np.ceil(P))):
            on = [first + o + k * P + e for k in range(200) for e in edges if at(first + o + k * P + e) < end - .15]
            off = [i for i in np.arange(first + o, first + o + len(on) / len(pattern) * P, .5) if at(i) < end and min(abs(i - x) for x in on) > .2] if on else []
            drop = any(abs(at(first + o + k * P) - d["time"]) < .06 for d in a["drops"] for k in range(200))
            best.append((np.mean([force(i) for i in on] or [0]) - np.mean([force(i) for i in off] or [0]) + .05 * drop, -o))
        i0 = first - max(best)[1]
    t = [at(i) for i in range(first, i0)] + [at(i0 + k * P + e) for k in range(400) for e in edges]
    return [start] + [x for x in t if start + .15 < x < end - .15] + [end]

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("audit"); p.add_argument("clips"); p.add_argument("-o", "--outdir", default=".")
    p.add_argument("--fps", type=float, default=60); p.add_argument("--length", type=float, default=15)
    p.add_argument("--start", type=float, default=0, help="song time where the edit begins")
    p.add_argument("--style", choices=["smooth", "calm", "standard", "hard", "hits"],
                   help="smooth = one move per beat, no half beats (default for photos); otherwise standard; hits = cut on the song's real attacks")
    p.add_argument("--pattern", help="shot lengths in beats, repeated, e.g. 1.5,.5,.5,.5,1 (check_sync.py reads one from a reference)")
    p.add_argument("--pattern-from", type=float, help="song time where the first full pattern begins; default: best fit to the hits")
    p.add_argument("--hit-min", type=float, default=.55, help="hits style: 0-1, lower = more cuts")
    p.add_argument("--anchor", default="0.5,0.55,0.6", help="where a clip's box lands: centre x, centre y, width, as fractions of the frame")
    p.add_argument("--graphs", default="reel", help="reel = the order of the BMW graph reel (default), settle = one plain ramp for all, or a list repeated over the shots, e.g. arch-a,arch-b,through"); p.add_argument("--fast", type=int, default=600, help="speed right at the cut, in percent"); p.add_argument("--settle", type=float, default=TAU * 1000, help="ms the speed takes to die away after a cut; 60 snappy, 110 soft")
    p.add_argument("--tc-hour", type=int, default=1, help="timeline start hour, 1 = 01:00:00:00")
    p.add_argument("--keep-order", action="store_true", help="use clips in the listed order")
    p.add_argument("--sfx"); p.add_argument("--loop", action="store_true")
    p.add_argument("--finale", action="store_true", help="rapid montage, then a long closing shot")
    p.add_argument("--size", default="1080x1920"); a = p.parse_args(); W, H = map(int, a.size.split("x"))
    if a.finale and a.loop: p.error("--finale holds on a closing shot; it cannot be combined with --loop")
    A = json.load(open(a.audit)); C = json.load(open(a.clips)); fps = a.fps; notes = []
    a.style = a.style or ("smooth" if all(c.get("photo") for c in C) else "standard")
    PT = [float(x) for x in a.pattern.split(",")] if a.pattern else None
    if PT and (min(PT) <= 0 or a.finale): p.error("--pattern needs positive beat lengths and cannot be combined with --finale")
    T = pattern_cuts(A, a.start, a.length, PT, a.pattern_from) if PT else cuts(A, a.start, a.length, a.style, a.finale, a.hit_min); F = [round((t - a.start) * fps) for t in T]
    order = list(range(len(C)))
    if not a.keep_order and len(C) > 2:            # keep screen direction flowing between neighbours
        left = order[1:]; order = [0]
        while left:
            d = C[order[-1]]["camera_moves"]
            k = next((i for i in left if C[i]["camera_moves"] == d), left[0]); left.remove(k); order.append(k)
    AX, AY, AW = map(float, a.anchor.split(","))
    def framing(c):
        # Subject lock. box = [left, top, width, height] of the subject, as fractions of the picture.
        if not c.get("box"): return None
        x, y, w, h = c["box"]; fill = max(W / c["width"], H / c["height"]); iw, ih = c["width"] * fill, c["height"] * fill
        cx, cy = x + w / 2, y + h / 2; z = AW * W / (w * iw)
        cover = max(AX * W / (cx * iw), (1 - AX) * W / ((1 - cx) * iw), AY * H / (cy * ih), (1 - AY) * H / ((1 - cy) * ih))
        ox, oy = (cx - .5) * iw, (.5 - cy) * ih                      # subject from picture centre, up is plus
        return {"zoom": max(z, cover), "cover": cover, "tight": cover > z * 1.03,
                "anchor": [round(ox), round(oy)], "position": [round((AX - .5) * W - ox), round((.5 - AY) * H - oy)]}
    n = len(F) - 1
    seq = [(order[i % len(C)], i // len(C)) for i in range(n)]
    if a.loop and n > 2: seq = [(order[i % len(C)], i // len(C)) for i in range(n - 1)] + [(order[0], 0)]
    # Zoom direction at each cut; two pushes then a pull. cut 0 is also the loop point.
    push = [i % 3 != 2 for i in range(n)] + [True]
    BASE, FAR, NEAR = 1.15, 1.0, 1.45
    d0 = next((t for t in F[:-1] if any(abs(t - round((d["time"] - a.start) * fps)) <= 1 for d in A["drops"])), None)
    def role(i):
        if i == 0: return "hook"
        if a.finale and i < n - 1 and F[i + 1] - F[i] < .6 * 60 / A["bpm"] * fps and F[i] > F[-1] * .6: return "montage"
        if i == n - 1: return "loop back to shot 1" if a.loop else "clean ending"
        if PT and max(PT) > min(PT):
            n_b = (F[i + 1] - F[i]) / fps * A["bpm"] / 60
            return "HOLD: special transition in" if n_b > max(PT) - .2 else "run" if n_b < min(PT) + .2 else "link into the hold"
        if d0 is not None and F[i] < d0: return "build-up"
        if F[i] == d0: return "DROP: full reveal"
        return "masked effect" if F[i] < F[-1] * .6 else "simple move"
    if n > len(C): notes.append(f"{n} shots but {len(C)} clips: some repeat at another moment. Ask for more clips or use --style calm.")
    GL = REEL if a.graphs == "reel" else [x.strip() for x in a.graphs.split(",")]; beat_f = 60 / A["bpm"] * fps; turn = [0]
    if bad := [x for x in GL if x not in GRAPHS and x != "settle"]: p.error(f"unknown graph {', '.join(bad)}; use settle, {', '.join(GRAPHS)}")
    def graph(i, c, L):
        """The shot's graph. "graph" in the clip's entry wins; "one_way" clips, such as a car driving, never run backwards."""
        if c.get("graph"): return c["graph"] if c["graph"] in GRAPHS or c["graph"] == "settle" else p.error(f"{c['file']}: unknown graph {c['graph']}")
        if a.graphs == "settle" or a.loop and i in (0, n - 1): return "settle"
        same = bool(c.get("swing") and c.get("box"))                # both cuts must show the same pose
        if same: return "arch"
        if a.graphs == "reel" and L < .55 * beat_f: return "easy" if c.get("one_way") or i % 2 else "easy-back"
        if a.graphs == "reel" and L > 1.8 * beat_f or i == n - 1 and L > .9 * beat_f: return "settle" if c.get("one_way") else "launch"
        g = GL[turn[0] % len(GL)]; turn[0] += 1
        return g if not c.get("one_way") or g in ONE_WAY else ("through", "soft")[turn[0] % 2]
    shots = []
    for i in range(n):
        c = C[seq[i][0]]; rep = seq[i][1]; L = F[i + 1] - F[i]
        if c.get("photo"):
            e = min(max(3, round(L * .25)), round(fps / 4)); soft = max(W / c["width"], H / c["height"]) * NEAR
            keys = [[0, FAR if push[i] else NEAR], [e, BASE], [L - e, BASE + .02], [L, NEAR if push[i + 1] else FAR]]
            if i == n - 1 and not a.loop: keys[2:] = [[L, BASE + .05]]     # ending settles, no push out
            if a.loop and i == 0: keys[0][1] = 1.10                       # the move runs on across the repeat
            if a.loop and i == n - 1: keys[1][1], keys[2][1], keys[3][1] = 1.04, 1.05, 1.10
            fr = framing(c)
            if fr:
                keys = [[k, max(fr["cover"], z * fr["zoom"] / BASE)] for k, z in keys]
                soft = max(W / c["width"], H / c["height"]) * max(z for _, z in keys)
            shots.append({"n": i + 1, "framing": fr, "clip": Path(c["file"]).name, "photo": True, "role": role(i), "tl_in": F[i], "tl_out": F[i + 1],
                "frames": L, "zoom_keys": keys, "warn": ([f"photo is small, softens above zoom {NEAR / soft:.2f}"] if soft < NEAR else ["photo too small, soft at any zoom: get a bigger file"]) if soft > 1.05 else []})
            continue
        g = graph(i, c, L)
        if g != "settle":
            T_ = L / fps; w = []; ps = np.linspace(0, 1, 5); room = c["duration"] - (1 / c["fps"] if c["fps"] else 0)
            if c.get("swing"): p0, t1 = c["swing"]; span = abs(t1 - p0)
            else:
                want = a.fast / 100 * max(mean_speed(T_) * T_, .27 * min(T_, .6)); span = max(want / travel(g), .3 * T_)
                if span > room: w.append(f"clip is short, the ramp covers {round(100 * room / span)}% of what it should"); span = room
                hero = c["hero"] if not rep else c["duration"] * [.35, .65, .5][rep % 3]; k_ = np.linspace(.2, .8, 61); slow = float(np.median(curve(g, k_)[np.argsort(np.abs(np.gradient(curve(g, k_))))[:12]])); p0 = min(max(0, hero - slow * span), max(0, room - span)); t1 = p0 + span
            q = curve(g, np.arange(L + 1) / L) * span * fps; v = np.abs(np.diff(q)); e = max(2, round(.11 * fps))
            if span * max(c["fps"], 1) < .35 * L: w.append("few source frames for this shot: look for wobble on wheels, wires and text")
            if min(c["width"], c["height"]) < 1080: w.append("below 1080p: do not zoom past 1.0")
            if t1 < p0: q = -q
            shots.append({"n": i + 1, "framing": framing(c), "role": role(i), "clip": Path(c["file"]).name, "camera": g, "graph": g, **({"swing": [p0, t1]} if c.get("swing") else {}),
                "tl_in": F[i], "tl_out": F[i + 1], "frames": L, "src_in_s": round(min(p0, t1), 3), "src_len_s": round(span, 4), "tau": round(min(a.settle / 1000, .16 * T_), 4),
                "src_in_tc": tc(round(min(p0, t1) * c["fps"]), c["fps"]), "len_100": round(span * fps), "points_100": [],
                "speeds": [round(100 * v[:e].mean()), round(100 * float(np.median(v[L // 3:max(L // 3 + 1, 2 * L // 3)]))), round(100 * v[-e:].mean())], "warn": w})
            continue
        if c.get("swing"):                             # there and back: both cuts show the same pose
            p0, t1 = c["swing"]; D = abs(t1 - p0) * fps; tau = min(a.settle / 1000, .16 * L / fps); e = max(2, round(min(.25 * L, .11 * fps))); q0 = float(swing(e / fps, L / fps, tau)) * D
            shots.append({"n": i + 1, "framing": framing(c), "role": role(i), "clip": Path(c["file"]).name, "camera": "there and back",
                "swing": [p0, t1], "tau": round(tau, 4), "tl_in": F[i], "tl_out": F[i + 1], "frames": L, "src_in_s": round(min(p0, t1), 3),
                "src_in_tc": tc(round(p0 * c["fps"]), c["fps"]), "len_100": round(2 * D), "points_100": [round(q0), round(2 * D - q0)],
                "speeds": [round(100 * q0 / e), max(5, round(200 * (D - q0) / max(1, L - 2 * e))), round(100 * q0 / e)],
                "warn": [f"by hand: one compound first, source {tc(round(p0 * c['fps']), c['fps'])} to {tc(round(t1 * c['fps']), c['fps'])}, then the same piece reversed"]})
            continue
        head, tail = i > 0 or a.loop, i < n - 1 or a.loop; T_ = L / fps; tau = min(a.settle / 1000, .16 * T_); peak = a.fast / 100; w = []; back = a.loop and i == n - 1 and n > 1
        low = lambda r: r + (1 - r) * (head * np.exp(-T_ / (2 if tail else 1) / tau) + tail * np.exp(-T_ / (2 if head else 1) / tau)) if head or tail else 1
        rest = REST
        while c["fps"] * peak * low(rest) < .2 * fps and rest < .9: rest += .01      # too few source frames to stretch further
        room = shots[0]["src_in_s"] if back else c["duration"] - (1 / c["fps"] if c["fps"] else 0)
        need = peak * mean_speed(T_, head, tail, tau, rest) * T_; tail_end = 0
        if a.loop and i == 0 and n > 1:           # the last shot comes from the same clip and runs into this one, so they share it
            q = (F[n] - F[n - 1]) / L
            if need * (1 + q) > room: room /= 1 + q
            tail_end = min(need, room) * q
        if need > room: peak *= room / need; need = room; w.append(f"clip is short, only {round(peak * 100)}% at the cuts")
        if need < .5 * T_: w.append("almost no movement left: use a longer clip")
        if c["fps"] * peak * low(rest) < fps * .45: w.append(f"{c['fps']:g} fps source is stretched {fps / (c['fps'] * peak * low(rest)):.1f}x in the middle: look for wobble on wheels, wires and text")
        if min(c["width"], c["height"]) < 1080: w.append("below 1080p: do not zoom past 1.0")
        hero = c["hero"] if not rep else c["duration"] * [.35, .65, .5][rep % 3]
        mid = float(progress(T_ / 2, T_, head, tail, tau, rest)) if head == tail else (.9 if head else .1)      # the hero moment falls where it is slowest
        s_in = shots[0]["src_in_s"] - need if back else min(max(0, hero - mid * need), max(0, room - need))
        if tail_end: s_in = min(max(s_in, tail_end), max(0, c["duration"] - (1 / c["fps"] if c["fps"] else 0) - need))
        e = max(2, round(min(.25 * L, .11 * fps))); q = [float(progress(x / fps, T_, head, tail, tau, rest)) * need * fps for x in (e * head, L - e * tail)]; full = need * fps
        shots.append({"n": i + 1, "framing": framing(c), "role": role(i), "clip": Path(c["file"]).name, "camera": c["camera_moves"],
            "tl_in": F[i], "tl_out": F[i + 1], "frames": L, "src_in_s": round(s_in, 3), "src_len_s": round(need, 4), "head": head, "tail": tail, "tau": round(tau, 4), "rest": round(rest, 3),
            "src_in_tc": tc(round(s_in * c["fps"]), c["fps"]), "len_100": round(full),
            "points_100": ([round(q[0])] if head else []) + ([round(q[1])] if tail else []),
            "speeds": ([round(100 * q[0] / e)] if head else []) + [max(5, round(100 * (q[1] - q[0]) / max(1, L - e * head - e * tail)))] + ([round(100 * (full - q[1]) / e)] if tail else []), "warn": w})
    for i, x in enumerate(shots): x["file"] = C[seq[i][0]]["file"]
    dropf = [round((d["time"] - a.start) * fps) for d in A["drops"] if a.start <= d["time"] < T[-1]]
    sfx = []; sizes = {}
    if a.sfx:
        from audit_audio import load, SR
        lib = {"whoosh": [], "riser": [], "impact": [], "buzz": []}
        for f in sorted(Path(a.sfx).iterdir()):
            if f.suffix.lower() not in {".mp3", ".wav", ".aac", ".m4a", ".ogg", ".flac"}: continue
            nm = f.stem.lower()
            k = next((k for k, ws in {"whoosh": ("whoosh", "swish", "swoosh", "transition"), "riser": ("riser", "rise", "uplift"),
                 "impact": ("impact", "hit", "boom", "slam"), "buzz": ("buzz", "neon")}.items() if any(x in nm for x in ws)), None)
            if not k: notes.append(f"SFX not used, name not recognised: {f.name}"); continue
            y = np.abs(load(str(f))); e = np.convolve(y, np.ones(441) / 441, "same")
            lib[k].append((f.name, float(e.argmax() / SR)))
            sizes[f.name] = round(len(y) / SR, 3)
        put = lambda k, j, fr: lib[k] and sfx.append({"kind": k, "file": lib[k][j % len(lib[k])][0], "peak_at": fr,
              "start": round(fr - lib[k][j % len(lib[k])][1] * fps)})
        for j, s in enumerate(shots[1:]):
            if s["frames"] / fps > .4: put("whoosh", j, s["tl_in"])
        for j, d in enumerate(dropf or [shots[len(shots) // 2]["tl_in"]]): put("riser", j, d); put("impact", j, d)
        for s in sfx:
            if s["start"] < 0: s["trim_head"] = -s["start"]; s["start"] = 0
    o = Path(a.outdir); o.mkdir(parents=True, exist_ok=True)
    json.dump({"fps": fps, "frames": F[-1], "music_start_s": a.start, "size": [W, H], "anchor": [AX, AY, AW], "tc_hour": a.tc_hour, "song": A["file"], "bpm": A["bpm"], "beats": [round(b - a.start, 4) for b in A["beats"] if a.start - .02 <= b <= T[-1] + .02], "shots": shots, "drops": dropf, "sfx": sfx, "sfx_seconds": sizes, "notes": notes},
              open(o / "plan.json", "w"), indent=1)
    rows = [f"# Cut sheet\n\n{A['bpm']} BPM, {fps:g} fps, {F[-1]} frames ({F[-1] / fps:.2f} s), {n} shots. Song starts at {a.start:g} s.",
            f"Drops at: {', '.join(tc(d, fps, a.tc_hour) for d in dropf) or 'none'}\n",
            "Points = timeline frames from the clip's start, placed while the clip is still at 100%. Source in = time from the first frame of the file.\n",
            "Camera names the time-remap graph; its keys and handles are in references/looks.md, section 2. Speeds are start, middle and end.\n",
            "Photos: set Zoom at each frame counted from the clip's start, then ease.\n",
            "| # | Beat | Timeline in | Final frames | Role | Clip | Source in | Length at 100% | Points | Speeds or zoom keys | Camera | Watch |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    bt = [b - a.start for b in A["beats"] if a.start - .02 <= b <= T[-1] + .02]; gap = float(np.median(np.diff(A["beats"]))) if len(A["beats"]) > 1 else .5
    beat_no = lambda f: f"b{round(np.interp(f / fps, bt, range(len(bt))) + min(0, f / fps - bt[0]) / gap + max(0, f / fps - bt[-1]) / gap, 1) + 0.:.1f}".replace(".0", "") if bt else "-"
    rows += [f"| {s['n']} | {beat_no(s['tl_in'])} | {tc(s['tl_in'], fps, a.tc_hour)} | {s['frames']} | {s['role']} | {s['clip']} | photo | {s['frames']} | - | "
             f"{', '.join(f'{k}: {z:.2f}' for k, z in s['zoom_keys'])} | - | {'; '.join(s['warn'])} |" if s.get("photo") else
             f"| {s['n']} | {beat_no(s['tl_in'])} | {tc(s['tl_in'], fps, a.tc_hour)} | {s['frames']} | {s['role']} | {s['clip']} | {s['src_in_tc']} | {s['len_100']} | "
             f"{', '.join(map(str, s['points_100']))} | {' / '.join(f'{x}%' for x in s['speeds'])} | {s['camera']} | {'; '.join(s['warn'])} |" for s in shots]
    if any(s["framing"] for s in shots):
        rows += ["\n## Subject lock\n", "Set Anchor Point first, then Position, then Zoom. Position stays constant for the whole shot.\n",
                 "| # | Anchor X, Y | Position X, Y | Zoom at rest | Watch |", "|---|---|---|---|---|"]
        rows += [f"| {s['n']} | {f['anchor'][0]}, {f['anchor'][1]} | {f['position'][0]}, {f['position'][1]} | {f['zoom']:.2f} | "
                 f"{'subject lands larger than the others: too little picture round it' if f['tight'] else ''} |" for s in shots if (f := s["framing"])]
    cut_ = {Path(c["file"]).name for c in C if c.get("cutout")}; layers = []
    for p0, s in zip(shots, shots[1:]):
        if s["clip"] not in cut_: continue
        M, g = s["tl_in"], min(p0["frames"], s["frames"]); half = g // 2; dz = max(3, round(min(g * .3, .3 * fps)))
        layers.append({"n": s["n"], "enter": [max(0, M - 3 * half), M - half], "land": [M - half, M + half], "dissolve": [M - dz, M + dz]})
    if layers:
        t_ = lambda f: tc(f, fps, a.tc_hour)
        rows += ["\n## Cutout layers\n", "Two eased keys per move. The cut falls in the middle of the landing move, where it is fastest.\n",
                 "| # | Enter from off screen to a corner | Corner to full place; the old shot leaves over the same keys | Background dissolves in |", "|---|---|---|---|"]
        rows += [f"| {l['n']} | {t_(l['enter'][0])} to {t_(l['enter'][1])} | {t_(l['land'][0])} to {t_(l['land'][1])} | {t_(l['dissolve'][0])} to {t_(l['dissolve'][1])} |" for l in layers]
    if sfx: rows += ["\n## SFX\n", "| File | Kind | Clip start | Loudest point lands on | Trim from head |", "|---|---|---|---|---|"] + [
        f"| {s['file']} | {s['kind']} | {tc(s['start'], fps, a.tc_hour)} | {tc(s['peak_at'], fps, a.tc_hour)} | {s.get('trim_head', 0)} |" for s in sorted(sfx, key=lambda s: s["start"])]
    if notes: rows += ["\n## Notes\n"] + [f"- {x}" for x in notes]
    (o / "plan.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    e = ["TITLE: beat_cuts", "FCM: NON-DROP FRAME", ""]
    for i, f in enumerate(F[:-1], 1):
        x, z = tc(f, fps, a.tc_hour), tc(f + 1, fps, a.tc_hour)
        col, nm = ("ResolveColorRed", "DROP") if f in dropf else ("ResolveColorBlue", "CUT")
        e += [f"{i:03d}  001      V     C        {x} {z} {x} {z}  ", f" |C:{col} |M:{nm} {i:02d} |D:1", ""]
    (o / "markers.edl").write_text("\r\n".join(e), encoding="ascii")
    print((o / "plan.md").read_text(encoding="utf-8"))
