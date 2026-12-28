#!/usr/bin/env python3
"""The timeline file for Premiere Pro. Not run by itself: make_timeline.py --app premiere uses it.
Premiere can't open the .fcpxml that Resolve gets. It imports the older Final Cut Pro 7 XML (File > Import), which counts in whole frames. So that
the music still starts exactly where the plan says, the song is written again as a WAV without the odd part of a frame at its head, and the
sound effects as stereo WAVs beside it: plan/audio. Everything Premiere needs then lies in the plan folder."""
import subprocess, sys
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

def url(folder, name):                            # C:\job\shots\s01.mp4 -> file://localhost/C%3A/job/shots/s01.mp4
    p = folder.replace("\\", "/").rstrip("/") + "/" + name
    return "file://localhost" + ("" if p.startswith("/") else "/") + quote(p, safe="/")

def wav(source, target, skip=0.):                 # 48 kHz stereo, whatever the source is
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-vn", "-af", f"atrim=start={skip:.6f},asetpts=PTS-STARTPTS", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", str(target)], capture_output=True, text=True)
    if r.returncode: sys.exit(f"ffmpeg could not read {source}: {r.stderr.strip()[-300:]}")
    return (target.stat().st_size - 44) / (48000 * 4)

def tracks(items):                                # items that overlap can't share a track
    out = []
    for x in sorted(items, key=lambda x: x["start"]):
        t = next((t for t in out if t[-1]["start"] + t[-1]["frames"] <= x["start"]), None)
        if t is None: out.append([x])
        else: t.append(x)
    return out

def sounds(P, D, song, sfx):
    fps = round(P["fps"]); N = P["frames"]; (D / "audio").mkdir(exist_ok=True); out = []; made = {}
    if song:
        whole = int(P["music_start_s"] * fps + 1e-6); size = wav(song, D / "audio" / "song.wav", P["music_start_s"] - whole / fps); full = int(size * fps)
        if full <= whole: sys.exit("The song ends before the place where the edit starts. Check --song and the plan's --start.")
        out += [[{"file": "audio/song.wav", "name": "song", "start": 0, "in": whole, "frames": min(N, full - whole), "full": full}]]
    for kind in ("whoosh", "riser", "impact", "buzz"):
        items = []
        for x in P.get("sfx", []) if sfx else []:
            if x["kind"] != kind or x["start"] >= N: continue
            f = x["file"]; name = Path(f.replace("\\", "/")).name; src = Path(f) if Path(f).is_file() else Path(sfx) / name
            if name not in made: k = f"fx{len(made) + 1:02d}_{Path(name).stem}.wav"; made[name] = (k, int(wav(src, D / "audio" / k) * fps))
            k, full = made[name]; head = x.get("trim_head", 0); n = min(full - head, N - x["start"])
            if n > 0: items.append({"file": f"audio/{k}", "name": Path(name).stem, "start": x["start"], "in": head, "frames": n, "full": full})
        out += tracks(items)
    return out

def write(P, D, folder, out, song=None, sfx=None):
    fps = round(P["fps"]); W, H = P["size"]; N = P["frames"]; rate = f"<rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>"; files = {}; ids = iter(range(1, 10 ** 6))
    pic = f"<samplecharacteristics>{rate}<width>{W}</width><height>{H}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics>"
    def file(x, video):                           # described in full the first time, afterwards by its id
        if x["file"] in files: return f'<file id="{files[x["file"]]}"/>'
        i = files[x["file"]] = f"file-{len(files) + 1}"
        media = f"<video><duration>{x['full']}</duration>{pic}</video>" if video else "<audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount></audio>"
        return f'<file id="{i}"><name>{escape(Path(x["file"]).name)}</name><pathurl>{escape(url(folder, x["file"]))}</pathurl>{rate}<duration>{x["full"]}</duration><media>{media}</media></file>'
    def clip(x, i, inner): return f'<clipitem id="clip-{i}"><name>{escape(x["name"])}</name><enabled>TRUE</enabled><duration>{x["full"]}</duration>{rate}<start>{x["start"]}</start><end>{x["start"] + x["frames"]}</end><in>{x["in"]}</in><out>{x["in"] + x["frames"]}</out>{inner}</clipitem>'
    picture = lambda x, alpha: clip(x, next(ids), f"<alphatype>{alpha}</alphatype>{file(x, True)}<compositemode>normal</compositemode>")
    shots = [{"file": "shots/" + s["baked"], "name": f"s{s['n']:02d} {s['clip']}", "start": s["tl_in"], "in": 0, "frames": s["frames"], "full": s["frames"]} for s in P["shots"]]
    V = ["".join(picture(x, "none") for x in shots)]; L = P.get("layers", [])
    for z in sorted({l["z"] for l in L}):         # from the bottom up, as in the Resolve file
        V += ["".join(picture(x, "straight") for x in t) for t in tracks([{"file": "layers/" + l["file"], "name": l["name"], "start": l["tl_in"], "in": 0, "frames": l["frames"], "full": l["frames"]} for l in L if l["z"] == z])]
    A = []; S = sounds(P, D, song, sfx)
    for t in S:                                   # this format has one track per channel: left and right are two linked clips
        sides = ["", ""]
        for x in t:
            pair = (next(ids), next(ids)); link = "".join(f"<link><linkclipref>clip-{i}</linkclipref><mediatype>audio</mediatype></link>" for i in pair)
            for c in (0, 1): sides[c] += clip(x, pair[c], f"{file(x, False)}<sourcetrack><mediatype>audio</mediatype><trackindex>{c + 1}</trackindex></sourcetrack>{link}")
        A += [f"<track>{sides[c]}<outputchannelindex>{c + 1}</outputchannelindex></track>" for c in (0, 1)]
    marks = "".join(f"<marker><name>{'DROP' if s['tl_in'] in P['drops'] else 'CUT'} {s['n']:02d}</name><comment></comment><in>{s['tl_in']}</in><out>-1</out></marker>" for s in P["shots"])
    hour = P.get("tc_hour", 1)
    xml = (f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4">\n<sequence id="beat_cuts"><name>beat_cuts</name><duration>{N}</duration>{rate}'
           f"<timecode>{rate}<string>{hour:02d}:00:00:00</string><frame>{hour * 3600 * fps}</frame><displayformat>NDF</displayformat></timecode>\n<media><video><format>{pic}</format>\n"
           + "\n".join(f"<track>{v}</track>" for v in V) + "\n</video><audio><numOutputChannels>2</numOutputChannels><format><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics></format>\n"
           + "\n".join(A) + f"\n</audio></media>\n{marks}</sequence>\n</xmeml>\n")
    Path(out).write_text(xml, encoding="utf-8")
    print(f"{out}: {len(shots)} shots, {len(L)} light, word and effect layers on {len(V) - 1} tracks above them, {len({x['file'] for t in S for x in t})} sound files on {len(A)} audio tracks, {N} frames at {fps} fps")
    print(f"Premiere looks for the files in {folder}. It needs: " + ", ".join(["the shots folder"] + (["the layers folder"] if L else []) + (["the audio folder"] if S else []) + ["this file"]))
