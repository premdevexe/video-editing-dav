#!/usr/bin/env python3
"""Write the whole edit as one timeline file that Resolve or Premiere Pro imports: every shot, light, words, effects, song and SFX, each on its frame.
  python3 make_timeline.py plan/plan.json clips.json --folder "C:\\Users\\me\\Videos\\job1" --song "C:\\Users\\me\\song.mp3" \\
                           [--sfx "C:\\Users\\me\\SFX"] -o plan/timeline.fcpxml
--folder is where the plan folder (with shots and layers in it) lies ON THE COMPUTER THAT RUNS RESOLVE; --song and --sfx likewise.
The shots come finished from bake_shots.py and are placed at 100% speed. With --live --media CLIPS_FOLDER the original clips are placed
instead, with editable speed changes and zooms; without the measured motion blur, moves into the cuts, light and words behind the subject.
In Resolve: File > Import > Timeline. Always check the first three shots.

  python3 make_timeline.py plan/plan.json clips.json --app premiere --folder "C:\\Users\\me\\Videos\\job1" --song song.mp3 [--sfx sfx] -o plan/timeline.xml
Premiere needs another kind of file, see premiere_xml.py. Here --song and --sfx are read on THIS computer and written into plan/audio.
In Premiere: File > Import."""
import argparse, json, sys
from fractions import Fraction as Fr
from pathlib import Path, PureWindowsPath
from urllib.parse import quote
from xml.sax.saxutils import escape
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from motion import source_time

def sec(x):                                       # exact time as FCPXML wants it
    x = Fr(x); return f"{x.numerator}/{x.denominator}s" if x.denominator != 1 else f"{x.numerator}s"
src = lambda s: Fr(round(s * 90000), 90000)
def frame_dur(fps):
    n = round(fps); return Fr(1001, n * 1000) if abs(fps - n * 1000 / 1001) < .01 and abs(fps - n) > .004 else Fr(1, max(n, 1))
def url(folder, name):
    p = (folder.rstrip("\\/") + "/" + name if folder else name).replace("\\", "/")
    return "file://" + ("" if p.startswith("/") else "/") + quote(p, safe="/:")
def tc_seconds(tc, fps):
    h, m, s, f = map(int, tc.replace(";", ":").split(":")); n = round(fps); return (h * 3600 * n + m * 60 * n + s * n + f) * frame_dur(fps)

if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")      # Tamil words and folder names on Windows
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan"); ap.add_argument("clips"); ap.add_argument("-o", "--out")
    ap.add_argument("--folder", default="", help="the plan folder on the Resolve computer"); ap.add_argument("--live", action="store_true"); ap.add_argument("--media", default="", help="--live only: clips folder on the Resolve computer"); ap.add_argument("--song"); ap.add_argument("--sfx", default="")
    ap.add_argument("--app", choices=["resolve", "premiere"], default="resolve"); ap.add_argument("--every", type=int, default=2, help="--live only: one speed point every N frames"); a = ap.parse_args()
    P = json.load(open(a.plan)); C = {c["file"]: c for c in json.load(open(a.clips))}; fps = round(P["fps"]); W, H = P["size"]
    if abs(P["fps"] - fps) > .001: sys.exit("Plan with a whole frame rate (24, 25, 30, 50, 60).")
    a.out = a.out or ("timeline.xml" if a.app == "premiere" else "timeline.fcpxml")
    if a.app == "premiere":
        if a.live: sys.exit("--live is for Resolve only. For ramps that can be changed in Premiere see references/premiere-steps.md, section 8.")
        if a.out.lower().endswith(".fcpxml"): sys.exit("Premiere can't open .fcpxml: give -o a name that ends in .xml")
        if [s["n"] for s in P["shots"] if not s.get("baked")] or any(s.get("draft") for s in P["shots"]): sys.exit("Some shots aren't finished: run bake_shots.py without --draft first.")
        from premiere_xml import write
        D = Path(a.plan).resolve().parent; there = a.folder or str(D)
        if not (PureWindowsPath(there).is_absolute() or there.startswith("/")): sys.exit("--folder must be the full path, such as C:\\Users\\me\\Videos\\job1")
        write(P, D, there, a.out, a.song, a.sfx); sys.exit()
    fr = lambda n: Fr(int(n), fps); fmt = {}; assets = {}; out = []
    seq = f'<format id="r0" frameDuration="{sec(Fr(1, fps))}" width="{W}" height="{H}"/>'
    def asset(c):
        if c["file"] in assets: return assets[c["file"]]
        ph = bool(c.get("photo")); key = (c["width"], c["height"], 0 if ph else c["fps"])
        if key not in fmt: fmt[key] = f"r{len(fmt) + 1}"
        st = tc_seconds(c["timecode"], c["fps"]) if c.get("timecode") else Fr(0)
        name = PureWindowsPath(c["file"]).name if "\\" in c["file"] else Path(c["file"]).name
        assets[c["file"]] = (f"a{len(assets) + 1}", fmt[key], st, name, ph, Fr(0) if ph else src(c["duration"])); return assets[c["file"]]
    keys = lambda name, pts: f'<param name="{name}"><keyframeAnimation>' + "".join(f'<keyframe time="{sec(fr(k))}" value="{v}"/>' for k, v in pts) + "</keyframeAnimation></param>"
    def locked(c, k, val):                            # hold a followed subject on the anchor point through the whole shot
        AX, AY, AW = P["anchor"]; T = np.array(c["track"]); cx, cy, w = (np.interp(val, T[:, 0], T[:, j]) for j in (1, 2, 3)); fill = max(W / c["width"], H / c["height"]); iw, ih = c["width"] * fill, c["height"] * fill
        z = AW * W / (w * iw); cover = np.max([AX * W / (cx * iw), (1 - AX) * W / ((1 - cx) * iw), AY * H / (cy * ih), (1 - AY) * H / ((1 - cy) * ih)], 0); z = z * max(1, float((cover / z).max()))
        px, py = (AX - .5) * W - z * (cx - .5) * iw, (.5 - AY) * H - z * (.5 - cy) * ih
        return "<adjust-transform>" + keys("position", [(q, f"{x * 100 / H:.4f} {y * 100 / H:.4f}") for q, x, y in zip(k, px, py)]) + keys("scale", [(q, f"{v:.4f} {v:.4f}") for q, v in zip(k, z)]) + "</adjust-transform>"
    def transform(s):
        f = s.get("framing"); L = s["frames"]
        if s.get("zoom_keys"):                        # steep at the cuts, almost still between
            z = s["zoom_keys"]; e = z[1][0]; ks = sorted({0, L} | set(range(0, L + 1, 2)))
            def zoom(k):
                if k <= e: return z[1][1] + (z[0][1] - z[1][1]) * (1 - k / e) ** 2
                if len(z) == 3: return z[1][1] + (z[2][1] - z[1][1]) * (k - e) / (L - e)
                e2 = z[2][0]
                return z[1][1] + (z[2][1] - z[1][1]) * (k - e) / max(1, e2 - e) if k <= e2 else z[2][1] + (z[3][1] - z[2][1]) * ((k - e2) / (L - e2)) ** 2
            zs = [(k, zoom(k)) for k in ks]
        elif f: zs = [(0, f["zoom"])]
        else: return ""
        at = lambda z: "0 0"
        if f:                                         # scale about the picture centre, so position follows zoom
            ox, oy = f["anchor"]; tx, ty = f["position"][0] + ox, f["position"][1] + oy
            at = lambda z: f"{(tx - z * ox) * 100 / H:.4f} {(ty - z * oy) * 100 / H:.4f}"
        if len(zs) == 1: return f'<adjust-transform position="{at(zs[0][1])}" scale="{zs[0][1]:.4f} {zs[0][1]:.4f}"/>'
        return "<adjust-transform>" + (keys("position", [(k, at(z)) for k, z in zs]) if f else "") + keys("scale", [(k, f"{z:.4f} {z:.4f}") for k, z in zs]) + "</adjust-transform>"
    # sound, hung on the first shot
    snd = {}; sound = ""
    def audio(path, folder, start, offset, dur, lane, role):
        nm = PureWindowsPath(path).name if "\\" in path else Path(path).name
        u = url("", path) if not folder else url(folder, nm)
        i = snd.setdefault(u, (f"s{len(snd) + 1}", nm))[0]
        return f'<asset-clip lane="{lane}" ref="{i}" name="{escape(nm)}" offset="{sec(offset)}" start="{sec(start)}" duration="{sec(dur)}" audioRole="{role}"/>'
    if a.song: sound += audio(a.song, "", src(P["music_start_s"]), Fr(0), fr(P["frames"]), -1, "music")
    lanes = {"whoosh": -2, "riser": -3, "impact": -4, "buzz": -5}; sizes = P.get("sfx_seconds", {})
    for x in P.get("sfx", []) if a.sfx else []:
        room = fr(P["frames"] - x["start"]); d = src(sizes.get(x["file"], 2)) - fr(x.get("trim_head", 0))
        sound += audio(x["file"], a.sfx, fr(x.get("trim_head", 0)), fr(x["start"]), min(d, room), lanes[x["kind"]], "effects")
    base = Fr(P.get("tc_hour", 1) * 3600)
    if not a.live and [s["n"] for s in P["shots"] if not s.get("baked")]: sys.exit("Some shots aren't finished: run bake_shots.py, or use --live.")
    if not a.live and any(s.get("draft") for s in P["shots"]): sys.exit("The shots are drafts at half size: run bake_shots.py without --draft first.")
    layers = [] if a.live else P.get("layers", []); ends = []; over = {}; lid = {}
    for l in sorted(layers, key=lambda l: (l["z"], l["tl_in"])):
        k = next((i for i, (z, e) in enumerate(ends) if z == l["z"] and e <= l["tl_in"]), None)
        if k is None: ends.append(None); k = len(ends) - 1
        ends[k] = (l["z"], l["tl_in"] + l["frames"]); l["lane"] = k + 1; host = max((q for q in P["shots"] if q["tl_in"] <= l["tl_in"]), key=lambda q: q["tl_in"]); i = lid.setdefault(l["file"], (f"v{len(lid) + 1}", l))[0]
        over.setdefault(host["n"], []).append(f'<asset-clip lane="{l["lane"]}" ref="{i}" name="{escape(l["name"], {chr(34): "&quot;"})}" offset="{sec(fr(l["tl_in"] - host["tl_in"]))}" start="0s" duration="{sec(fr(l["frames"]))}" srcEnable="video"/>')
    for i, s in enumerate(P["shots"]):
        L = s["frames"]; up_ = "".join(over.get(s["n"], []))
        if not a.live:
            name = s["clip"]; out.append(f'<asset-clip name="s{s["n"]:02d} {escape(name, {chr(34): "&quot;"})}" ref="b{s["n"]}" offset="{sec(base + fr(s["tl_in"]))}" start="0s" duration="{sec(fr(L))}" srcEnable="video">{up_}{sound if i == 0 else ""}<marker start="0s" duration="{sec(Fr(1, fps))}" value="{"DROP" if s["tl_in"] in P["drops"] else "CUT"} {s["n"]:02d}"/></asset-clip>'); continue
        c = C[s["file"]]; aid, fid, st, name, ph, dur = asset(c)
        head = f'name="s{s["n"]:02d} {escape(name, {chr(34): "&quot;"})}" ref="{aid}" offset="{sec(base + fr(s["tl_in"]))}" start="0s" duration="{sec(fr(L))}"'
        rest = (sound if i == 0 else "") + f'<marker start="0s" duration="{sec(Fr(1, fps))}" value="{"DROP" if s["tl_in"] in P["drops"] else "CUT"} {s["n"]:02d}"/>'
        if ph: out.append(f"<video {head}>{transform(s)}{rest}</video>"); continue
        k = sorted({0, L} | set(range(0, L + 1, a.every)))
        val = [float(source_time(s, x / fps, fps)) for x in k]
        val = [min(max(0., v), float(dur) - .5 / fps) for v in val]
        flow = "optical-flow" if any("Optical Flow" in w for w in s["warn"]) or s.get("swing") or s.get("graph") else "nearest-neighbor"
        tm = f'<timeMap frameSampling="{flow}">' + "".join(f'<timept time="{sec(fr(x))}" value="{sec(st + src(v))}" interp="linear"/>' for x, v in zip(k, val)) + "</timeMap>"
        out.append(f'<asset-clip {head} srcEnable="video">{tm}{locked(c, k, val) if c.get("track") else transform(s)}{rest}</asset-clip>')
    res = [seq]
    for (w, h, f), i in fmt.items(): res.append(f'<format id="{i}"' + (f' frameDuration="{sec(frame_dur(f))}"' if f else ' name="FFVideoFormatRateUndefined"') + f' width="{w}" height="{h}"/>')
    if not a.live:
        for s in P["shots"]: res.append(f'<asset id="b{s["n"]}" name="{s["baked"]}" src="{escape(url(a.folder, "shots/" + s["baked"]))}" start="0s" duration="{sec(fr(s["frames"]))}" hasVideo="1" format="r0"/>')
        for i, l in lid.values(): res.append(f'<asset id="{i}" name="{escape(l["file"])}" src="{escape(url(a.folder, "layers/" + l["file"]))}" start="0s" duration="{sec(fr(l["frames"]))}" hasVideo="1" format="r0"/>')
    for i, fid, st, name, ph, dur in assets.values():
        res.append(f'<asset id="{i}" name="{escape(name, {chr(34): "&quot;"})}" src="{escape(url(a.media, name))}" start="{sec(st)}" duration="{sec(dur)}" hasVideo="1" format="{fid}"/>')
    for u, (i, name) in snd.items(): res.append(f'<asset id="{i}" name="{escape(name)}" src="{escape(u)}" start="0s" duration="{sec(src(P["music_start_s"]) + fr(P["frames"]) if i == "s1" and a.song else src(sizes.get(name, 2)))}" hasAudio="1" audioSources="1" audioChannels="2" audioRate="48000"/>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n<fcpxml version="1.8">\n<resources>\n' + "\n".join(res) + "\n</resources>\n<library><event name=\"dav\"><project name=\"beat_cuts\">\n"
           f'<sequence format="r0" duration="{sec(fr(P["frames"]))}" tcStart="{sec(base)}" tcFormat="NDF" audioLayout="stereo" audioRate="48k"><spine>\n' + "\n".join(out) + "\n</spine></sequence>\n</project></event></library>\n</fcpxml>\n")
    Path(a.out).write_text(xml, encoding="utf-8"); stamped = [v[3] for f, v in assets.items() if C[f].get("timecode")]
    if stamped:
        print("These clips carry a camera timecode, which can make Resolve lose the match. Copy them without it first (no quality loss), then rescan:")
        for n in stamped: print(f'  ffmpeg -i "{n}" -map 0:v -map 0:a? -c copy -map_metadata -1 -write_tmcd 0 "clean_{n}"')
    if not a.live: json.dump(P, open(a.plan, "w"), indent=1)
    print(f"{a.out}: {len(out)} shots, {len(layers)} light, word and effect layers on {len(ends)} tracks above them, {len(snd)} sound files, {P['frames']} frames at {fps} fps")
    if not a.live: print("On the laptop it needs: " + ", ".join(["the shots folder"] + (["the layers folder"] if layers else []) + (["the song"] if a.song else []) + (["the SFX"] if a.sfx else []) + ["this file"]))
