#!/usr/bin/env python3
"""Put the finished shots, light, words, song and SFX together as one small video, to judge the look before Resolve is opened and to
compare Resolve's export with afterwards. It is a check, not the edit: colour, sound balance and the final file are made in Resolve.
  python3 preview.py plan/plan.json --song song.mp3 [--sfx SFX_FOLDER] [-o preview.mp4] [--full] [--sheet look.jpg]"""
import argparse, json, signal, subprocess, sys
from pathlib import Path

if __name__ == "__main__":
    if hasattr(signal, "SIGPIPE"): signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("plan"); ap.add_argument("--song"); ap.add_argument("--sfx"); ap.add_argument("-o", "--out"); ap.add_argument("--full", action="store_true", help="full size instead of half"); ap.add_argument("--sheet"); a = ap.parse_args()
    P = json.load(open(a.plan)); D = Path(a.plan).parent; W, H = P["size"]; fps = P["fps"]; w, h = (W, H) if a.full else (W // 4 * 2, H // 4 * 2); out = a.out or str(D / "preview.mp4"); T = P["frames"] / fps
    miss = [s["n"] for s in P["shots"] if not s.get("baked") or not (D / "shots" / s["baked"]).exists()]
    if miss: sys.exit(f"Shots not finished: {', '.join(map(str, miss))}. Run bake_shots.py.")
    (D / "shots.txt").write_text("".join(f"file 'shots/{s['baked']}'\n" for s in P["shots"])); inp = ["-f", "concat", "-safe", "0", "-i", str(D / "shots.txt")]; F = [f"[0:v]setpts=N/{fps:g}/TB,fps={fps:g},scale={w}:{h}:flags=area,format=gbrp[v0]"]; n = 1; v = "v0"
    for l in P.get("layers", []):
        if not (D / "layers" / l["file"]).exists(): sys.exit(f"Missing: layers/{l['file']}")
        inp += ["-i", str(D / "layers" / l["file"])]; t = l["tl_in"] / fps; F.append(f"[{n}:v]scale={w}:{h}:flags=area:in_color_matrix=bt709,format=gbrap,setpts=PTS-STARTPTS+{t:.6f}/TB[l{n}];[{v}][l{n}]overlay=format=gbrp:alpha=straight:eof_action=pass:enable='between(t,{t - .001:.5f},{t + (l['frames'] - .5) / fps:.5f})'[v{n}]"); v = f"v{n}"; n += 1
    A = []
    if a.song: inp += ["-ss", f"{P['music_start_s']:.4f}", "-t", f"{T:.4f}", "-i", a.song]; F.append(f"[{n}:a]aformat=sample_rates=48000:channel_layouts=stereo,afade=t=out:st={T - .2:.3f}:d=0.2[a{n}]"); A.append(f"[a{n}]"); n += 1
    for x in P.get("sfx", []) if a.sfx else []:
        g = {"whoosh": -12, "riser": -9, "impact": -6, "buzz": -13}.get(x["kind"], -9); inp += ["-ss", f"{x.get('trim_head', 0) / fps:.4f}", "-i", str(Path(a.sfx) / x["file"])]; F.append(f"[{n}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={g}dB,adelay={round(x['start'] * 1000 / fps)}:all=1[a{n}]"); A.append(f"[a{n}]"); n += 1
    if A: F.append("".join(A) + f"amix=inputs={len(A)}:normalize=0:duration=longest,alimiter=limit=0.84:level=0,atrim=0:{T:.4f}[a]")
    F.append(f"[{v}]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]"); r = subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(F), "-map", "[v]", *(["-map", "[a]", "-c:a", "aac", "-b:a", "192k"] if A else []), "-frames:v", str(P["frames"]), "-r", f"{fps:g}", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", out], capture_output=True, text=True); (D / "shots.txt").unlink()
    if r.returncode: sys.exit(r.stderr[-1500:])
    if a.sheet: subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vf", f"fps={24 / T:.4f},scale=200:-2,tile=8x3", "-frames:v", "1", a.sheet])
    L = P.get("layers", []); k = lambda s: [l for l in L if l["kind"] == s]; print(f"{out}: {T:.2f} s, {len(P['shots'])} shots")
    # what the reference reels always have, so nothing is left out without anyone noticing
    looks = {l["look"] for l in k("text")}; rows = [("3D words", any("3d" in x for x in looks)), ("a transition or picture effect", bool(k("effect"))), ("neon words", any("neon" in x for x in looks)), ("words behind the subject or on the ground", any(l["z"] == 2 or l.get("scene") for l in k("text"))), ("neon or light round the subject", bool(k("light"))),
        ("a strong move into at least a third of the cuts", sum(s.get("move_in", "none") != "none" for s in P["shots"]) * 3 >= len(P["shots"]) - 1 or any(s.get("swing") or s.get("graph") for s in P["shots"])), ("effects such as fire, sparks, streaks", bool(k("element"))), ("sound effects", bool(P.get("sfx")))]
    print("\n".join(f"  {'yes' if ok else 'NO '}  {t}" for t, ok in rows)); print("Every NO is a choice to make on purpose: add it, or say in one line why this edit doesn't need it.")
