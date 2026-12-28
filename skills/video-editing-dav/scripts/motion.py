#!/usr/bin/env python3
"""The speed graphs every other script shares, so the sheet, the finished shots and the timeline file agree.
GRAPHS are time-remap curves with their handles, read off the BMW graph reel, where the creator shows the curve of every shot; the
picture follows them. "settle" is the older graph, measured over 70 shots in 8 reference reels: speed is highest exactly at the cut and dies away exponentially, down to a quarter
in about 0.11 s, almost standing still in the middle. TAU is that settling time. Not a wide S-curve, not steps."""
import json, re
import numpy as np
TAU, REST, SHUTTER = .082, .03, 1.0               # seconds; lowest speed against the peak; blur length as a share of a frame's movement

def _area(t, T, tau, rest, head, tail):
    e = lambda x: np.exp(-x / tau)
    return rest * t + (1 - rest) * (tau * (1 - e(t)) * head + tau * (e(T - t) - e(T)) * tail)
def progress(t, T, head=True, tail=True, tau=TAU, rest=REST):
    """Share of the source used after t of T seconds: 0..1, steep where the shot meets a cut."""
    t = np.clip(np.asarray(t, float), 0, T); return _area(t, T, tau, rest, head, tail) / _area(T, T, tau, rest, head, tail)
def mean_speed(T, head=True, tail=True, tau=TAU, rest=REST): return float(_area(T, T, tau, rest, head, tail) / T)
def swing(t, T, tau=TAU, rest=REST):
    """There and back: 0 at both cuts, 1 at the turn in the middle."""
    t = np.clip(np.asarray(t, float), 0, T); return progress(np.minimum(t, T - t), T / 2, True, False, tau, rest)
def kick(t, T, a_in, a_out, tau=TAU):
    """An offset that is a_in at the first cut, a_out at the last, and gone in between."""
    t = np.asarray(t, float); return a_in * np.exp(-np.maximum(t, 0) / tau) + a_out * np.exp(-np.maximum(T - t, 0) / tau)

# x = time through the shot, y = place in the piece of footage, both 0..1. Per stretch: key, handle, handle, key.
_back = lambda S: [tuple((x, round(1 - y, 4)) for x, y in q) for q in S]
_flip = lambda S: [tuple((round(1 - x, 4), y) for x, y in reversed(q)) for q in reversed(S)]
GRAPHS = {
    "through": [((0, 0), (.083, .518), (.937, .464), (1, 1))],
    "soft": [((0, 0), (.079, .400), (.937, .579), (1, 1))],
    "easy": [((0, 0), (.075, .364), (.894, .672), (1, 1))],
    "arch": [((0, 0), (.024, .015), (.004, 1), (.516, 1)), ((.516, 1), (1, 1), (.988, .031), (1, 0))],
    "arch-a": [((0, 0), (.016, .010), (.035, 1), (.496, 1)), ((.496, 1), (.902, 1), (.980, .260), (1, .245))],
    "dip": [((0, .918), (.024, .862), (.071, 0), (.504, 0)), ((.504, 0), (.902, 0), (.996, .969), (1, 1))],
    "wave": [((0, .995), (.024, .939), (.094, .296), (.291, .296)), ((.291, .296), (.457, .296), (.406, 1), (.583, 1)), ((.583, 1), (.791, 1), (.976, .490), (1, 0))],
    "launch": [((0, 0), (.004, .046), (.051, .462), (.098, .462)), ((.098, .462), (.165, .462), (.173, .267), (.224, .267)),
               ((.224, .267), (.280, .267), (.295, .544), (.362, .595)), ((.362, .595), (.409, .677), (.783, 1), (1, 1))]}
# the orange M5 reel's word shot: the camera falls back, creeps, and shoots forward again in the last tenth
GRAPHS["dolly"] = [((0, 0), (.12, .46), (.36, 1), (.90, 1)), ((.90, 1), (.955, 1), (.985, .62), (1, .10))]
GRAPHS["glide"] = [((0, 0), (.15, .48), (.40, 1), (1, 1))]
GRAPHS.update({"arch-b": _flip(GRAPHS["arch-a"]), "through-back": _back(GRAPHS["through"]), "soft-back": _back(GRAPHS["soft"]), "easy-back": _back(GRAPHS["easy"])})
ONE_WAY = ("through", "soft", "easy", "glide", "settle")          # the footage only runs forward
REEL = ["arch-a", "arch-b", "arch-a", "arch-b", "wave", "soft", "soft-back", "arch", "dip", "arch", "through", "dip", "through-back"]      # the reel's own order, one beat each
_tab = {}
def curve(name, u):
    """Place in the piece of footage (0..1) at share u of the shot."""
    if name not in _tab:
        q = np.linspace(0, 1, 1500)[:, None]; Z = np.vstack([(1 - q) ** 3 * np.array(a) + 3 * (1 - q) ** 2 * q * np.array(b) + 3 * (1 - q) * q * q * np.array(c) + q ** 3 * np.array(d) for a, b, c, d in GRAPHS[name]])
        _tab[name] = np.maximum.accumulate(Z[:, 0]), Z[:, 1]
    return np.interp(u, *_tab[name])
def travel(name): return float(np.abs(np.diff(curve(name, np.linspace(0, 1, 400)))).sum())      # 1 = the piece is run through once

def source_time(s, t, fps):
    """Seconds into the source file at time t of shot s, for every kind of graph."""
    T = s["frames"] / fps
    if s.get("graph"): y = curve(s["graph"], np.clip(np.asarray(t, float) / T, 0, 1)); p0, t1 = s.get("swing") or (s["src_in_s"], s["src_in_s"] + s["src_len_s"]); return p0 + (t1 - p0) * y
    if s.get("swing"): p0, t1 = s["swing"]; return p0 + (t1 - p0) * swing(t, T, s.get("tau", TAU))
    return s["src_in_s"] + s["src_len_s"] * progress(t, T, s.get("head", True), s.get("tail", True), s.get("tau", TAU), s.get("rest", REST))

def moment(x, plan, audit=None):
    """A time on the edit, in seconds: 3.2, "s4" (start of shot 4), "e4" (its end), "b8" or "b8.5" (beat 8 of the edit, counting from 0), each with +0.1 or -0.1."""
    if isinstance(x, (int, float)): return float(x)
    m = re.fullmatch(r"\s*([seb]?)([\d.]+)\s*([+-]\s*[\d.]+)?\s*", x)
    if not m: raise SystemExit(f"Can't read the time {x!r}; use seconds, s4, e4 or b8.5, optionally +0.1")
    k, v, d = m.group(1), float(m.group(2)), float((m.group(3) or "0").replace(" ", "")); fps = plan["fps"]
    if k in ("s", "e"):
        sh = next((q for q in plan["shots"] if q["n"] == int(v)), None)
        if not sh: raise SystemExit(f"There is no shot {int(v)}")
        v = sh["tl_in" if k == "s" else "tl_out"] / fps
    elif k == "b":
        b = np.array(plan.get("beats") or []); n = len(b)
        if n < 2: raise SystemExit("The plan has no beats; run plan_edit.py again")
        v = float(np.interp(v, range(n), b)) + max(0, v - n + 1) * float(np.median(np.diff(b)))
    return v + d

def add_layers(path, new, kind):
    """Register finished overlay files in the plan. A file written again replaces its old entry."""
    P = json.load(open(path)); names = {l["file"][:3] for l in new}          # l03, e01, t02: also when its kind has changed
    P["layers"] = sorted([l for l in P.get("layers", []) if l["file"][:3] not in names] + [{**l, "kind": kind} for l in new], key=lambda l: (l["z"], l["tl_in"]))
    json.dump(P, open(path, "w"), indent=1)

def carried(s, k):
    """Where the cut's own move (whip, zoom, spin) has carried the picture at frame k of shot s, against its resting place. 3x3, in px."""
    p = s.get("pose")
    if not p: return np.eye(3)
    k = min(max(float(k), 0), len(p) - 1); i = min(int(k), len(p) - 2) if len(p) > 1 else 0; a = np.array(p[i]); b = np.array(p[min(i + 1, len(p) - 1)]); z, r, x, y = a + (b - a) * (k - i)
    c, q = z * np.cos(np.radians(r)), z * np.sin(np.radians(r)); cx, cy = s["pivot"]; return np.array([[c, -q, cx + x - c * cx + q * cy], [q, c, cy + y - q * cx - c * cy], [0, 0, 1.]])
def subject_shots(plan, looks):
    """Numbers of the shots whose subject has to be cut out, for light round it or words behind it."""
    fps = plan["fps"]; need = {e["shot"] for e in looks.get("light", []) if e.get("shot")} | {e["shot"] for e in looks.get("elements", []) if e.get("behind") and e.get("shot")}
    for e in looks.get("text", []):
        if e.get("behind") or e.get("look") == "scene3d" and any(w.get("behind", i == 0) if isinstance(w, dict) else i == 0 for i, w in enumerate(e.get("words", []))): a, b = moment(e["from"], plan) * fps, moment(e["to"], plan) * fps; need |= {s["n"] for s in plan["shots"] if s["tl_in"] < b - 1 and s["tl_out"] > a + 1}
    for e in looks.get("effects", []):
        if e.get("kind") == "carry": need.add(e["shot"] - 1)
        elif e.get("kind") in ("drip", "world", "stack", "drop", "rise", "emerge"): need.add(e["shot"])
    return need | {int(k) for k, v in looks.get("shots", {}).items() if v.get("cutout")}
