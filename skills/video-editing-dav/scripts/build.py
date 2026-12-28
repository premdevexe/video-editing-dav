#!/usr/bin/env python3
"""Run everything between the cut sheet and the editing app in the right order: shots, cutouts, light, elements, words, preview, timeline file.
  python3 build.py plan/plan.json clips.json looks.json --app resolve --song song.mp3 --folder "C:\\Users\\me\\Videos\\job1" \\
                   --song-there "C:\\Users\\me\\Videos\\job1\\song.mp3" [--sfx sfx --sfx-there "C:\\...\\sfx"] [--redo shots,effects,light,text,elements]
--app is the program the user chose, resolve or premiere. --song and --sfx are read here; --folder is where the contents of the plan folder will lie on
the computer with that program. --song-there and --sfx-there, for Resolve only: where the song and the SFX will lie there.
Nothing is made twice: change looks.json and run it again, and only what changed is rendered. On 2 cores a second of reel takes about a minute the first time."""
import argparse, hashlib, json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).parent

def run(name, *args):
    t = time.time(); print(f"--- {name}", flush=True); r = subprocess.run([sys.executable, str(HERE / f"{name}.py"), *map(str, args)])
    if r.returncode: sys.exit(f"{name}.py stopped; fix what it says and run build.py again")
    print(f"    {time.time() - t:.0f} s", flush=True)
stamp = lambda f: [os.path.getsize(f), int(os.path.getmtime(f))] if os.path.exists(f) else 0
sig = lambda x: hashlib.md5(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:12]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("plan"); ap.add_argument("clips"); ap.add_argument("looks"); ap.add_argument("--app", required=True, choices=["resolve", "premiere"]); ap.add_argument("--song", required=True); ap.add_argument("--sfx"); ap.add_argument("--folder", default=""); ap.add_argument("--song-there"); ap.add_argument("--sfx-there"); ap.add_argument("--redo", default=""); a = ap.parse_args()
    os.environ["PYTHONUTF8"] = "1"; sys.stdout.reconfigure(errors="replace")      # Tamil words and folder names on Windows
    sys.path.insert(0, str(HERE)); from motion import subject_shots
    D = Path(a.plan).parent; L = json.load(open(a.looks, encoding="utf-8")); C = {c["file"]: c for c in json.load(open(a.clips))}; memo = D / "done.json"; old = json.load(open(memo)) if memo.exists() else {}; new = {}; redo = set(a.redo.split(",")); load = lambda: json.load(open(a.plan)); FIELDS = ("baked", "draft", "matte", "matte_fx", "pose", "pivot", "move_in")
    def save(): Q = load(); json.dump({**old, **new, "kept": {f"shot{s['n']}": {k: s[k] for k in FIELDS if k in s} for s in Q["shots"]}, "layers": Q.get("layers", [])}, open(memo, "w"))
    P = load(); want = subject_shots(P, L); S = P["shots"]; K = L.get("shots", {}); core = lambda s: {k: v for k, v in s.items() if k not in ("baked", "draft", "matte", "matte_fx", "pose", "pivot", "move_in", "role", "warn")}
    for i, s in enumerate(S): nx = S[(i + 1) % len(S)]; new[f"shot{s['n']}"] = sig([core(s), C[s["file"]], stamp(s["file"]), K.get(str(s["n"])), {k: v for k, v in K.get(str(nx["n"]), {}).items() if k in ("in", "strength")}, s["n"] in want, P["fps"], P["size"], P["anchor"]])
    for s in S:                                   # a new cut sheet forgets the finished files; shots that didn't change get them back
        k = f"shot{s['n']}"
        if not s.get("baked") and old.get(k) == new[k]: s.update(old.get("kept", {}).get(k, {}))
    P["layers"] = P.get("layers") or old.get("layers", []); json.dump(P, open(a.plan, "w"), indent=1)
    todo = [s["n"] for s in S if "shots" in redo or old.get(f"shot{s['n']}") != new[f"shot{s['n']}"] or s.get("draft") or not (D / "shots" / (s.get("baked") or "-")).is_file() or (s["n"] in want and not s.get("matte"))]
    if todo: run("bake_shots", a.plan, a.clips, "--looks", a.looks, "--only", ",".join(map(str, todo))); save()
    E = L.get("effects", []); P = load(); P["layers"] = [l for l in P["layers"] if l["kind"] != "effect" or E]; json.dump(P, open(a.plan, "w"), indent=1)
    if not E and any([s.pop("matte_fx", None) for s in P["shots"]]): json.dump(P, open(a.plan, "w"), indent=1)
    if E:                                         # worked out together, because effects of one shot build on each other
        new["effects"] = sig([E, P.get("beats"), [new[f"shot{s['n']}"] for s in P["shots"] if any(s["n"] in (e["shot"], e["shot"] - 1) for e in E)], [stamp(e["file"]) for e in E if e.get("file")]]); X = [l for l in P["layers"] if l["kind"] == "effect"]
        if "effects" in redo or old.get("effects") != new["effects"] or not X or not all((D / "layers" / l["file"]).exists() for l in X):
            P["layers"] = [l for l in P["layers"] if l["kind"] != "effect"]; json.dump(P, open(a.plan, "w"), indent=1); run("make_effects", a.plan, a.looks, "--sheet", D / "effects.jpg"); save(); redo |= {"light", "elements", "text"} if any(e["kind"] in ("stack", "drop") for e in E) else set()
    under = lambda e, P: [new[f"shot{s['n']}"] + (new.get("effects", "") if s.get("matte_fx") else "") for s in P["shots"] if s["n"] == e.get("shot")]
    for kind, script, tag in (("light", "make_light", "l"), ("elements", "make_elements", "e"), ("text", "make_text", "t")):
        E = L.get(kind, []); P = load(); name = {"light": "light", "elements": "element", "text": "text"}[kind]; keep = {l["file"] for l in P.get("layers", []) if l["kind"] == name and int(l["file"][1:3]) <= len(E)}; P["layers"] = [l for l in P.get("layers", []) if l["kind"] != name or l["file"] in keep]; json.dump(P, open(a.plan, "w"), indent=1)
        if not E: continue
        tl = [(s["n"], s["tl_in"], s["tl_out"]) for s in P["shots"]]; ch = []
        for j, e in enumerate(E, 1):
            key = f"{tag}{j}"; new[key] = sig([e, tl, P.get("beats"), under(e, P) if kind != "text" else [new[f"shot{s['n']}"] for s in P["shots"]] if any(e.get(k) for k in ("behind", "words", "track", "floor", "quad", "arc", "with_shot")) else 0]); have = any(l["file"].startswith(f"{tag}{j:02d}") and (D / "layers" / l["file"]).exists() for l in P["layers"])
            if kind in redo or old.get(key) != new[key] or not have: ch.append(j)
        if ch: run(script, *(["--plan", a.plan, "--looks", a.looks] if kind == "elements" else [a.plan, a.looks, "--only", ",".join(map(str, ch))])); save()
    P = load(); P["sfx"] = [x for x in P.get("sfx", []) if x["kind"] != "buzz"]; bz = next((f for f in sorted(P.get("sfx_seconds", {})) if "buzz" in f.lower()), None)      # the first neon word and the first neon light switch on with a buzz
    if a.sfx and bz: P["sfx"] += [{"kind": "buzz", "file": bz, "start": f, "peak_at": f} for f in sorted({min((l["tl_in"] for l in P["layers"] if l["kind"] == k and l["look"].startswith("neon")), default=-1) for k in ("text", "light")}) if f >= 0]
    json.dump(P, open(a.plan, "w"), indent=1); save(); run("preview", a.plan, "--song", a.song, *(["--sfx", a.sfx] if a.sfx else []), "-o", D / "preview.mp4", "--sheet", D / "look.jpg")
    if a.app == "premiere": run("make_timeline", a.plan, a.clips, "--app", "premiere", "--folder", a.folder or D.resolve(), "--song", a.song, *(["--sfx", a.sfx] if a.sfx else []), "-o", D / "timeline.xml"); sys.exit()
    a.folder = a.folder or "."; run("make_timeline", a.plan, a.clips, "--folder", a.folder, "--song", a.song_there or a.folder.rstrip("\\/") + "\\" + os.path.basename(a.song), *(["--sfx", a.sfx_there or a.folder.rstrip("\\/") + "\\" + os.path.basename(str(a.sfx).rstrip("/"))] if a.sfx else []), "-o", D / "timeline.fcpxml")
