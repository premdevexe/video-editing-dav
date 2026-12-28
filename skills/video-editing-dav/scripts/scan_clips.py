#!/usr/bin/env python3
"""Scan raw clips and photos: length, fps, size, steadiest sharp moment, camera direction.
  python3 scan_clips.py CLIP_OR_FOLDER... -o clips.json [--sheet sheet.jpg]
Needs opencv + numpy + ffprobe. The sheet shows 5 frames per clip; look at it before planning."""
import argparse, json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
EXT = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".mxf", ".webm", ".mts"}
PHOTO = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}

def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=avg_frame_rate,width,height:stream_side_data=rotation:stream_tags=timecode:format=duration:format_tags=timecode", "-of", "json", str(f)],
        capture_output=True, text=True)
    j = json.loads(r.stdout or "{}")
    if not j.get("streams"): return None
    s = j["streams"][0]; a, b = map(float, s["avg_frame_rate"].split("/"))
    w, h = s["width"], s["height"]
    if any(abs(int(d.get("rotation", 0))) % 180 == 90 for d in s.get("side_data_list", [])): w, h = h, w
    tcode = s.get("tags", {}).get("timecode") or j["format"].get("tags", {}).get("timecode")
    return {"duration": float(j["format"]["duration"]), "fps": round(a / b, 3) if b else 0, "width": w, "height": h,
            **({"timecode": tcode} if tcode else {})}

def scan(f, step=.1):
    if Path(f).suffix.lower() in PHOTO:
        im = cv2.imread(str(f))
        if im is None: return None, []
        h, w = im.shape[:2]; s = 240 / max(h, w)
        return {"photo": True, "duration": 1e6, "fps": 0, "width": w, "height": h, "file": str(f), "hero": 0,
                "camera_moves": "static", "motion": 0}, [cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)]
    m = probe(f)
    if not m or not m["fps"]: return None, []
    c = cv2.VideoCapture(str(f)); prev = None; rows = []; thumbs = []
    every = max(1, round(m["fps"] * step)); want = [m["duration"] * k for k in (.1, .3, .5, .7, .9)]; i = 0
    while c.grab():
        t = i / m["fps"]
        if i % every == 0:
            ok, fr = c.retrieve()
            if not ok: break
            h, w = fr.shape[:2]; s = 240 / max(h, w)
            sm = cv2.resize(fr, (max(8, int(w * s)), max(8, int(h * s))), interpolation=cv2.INTER_AREA)
            g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY); dx = dy = 0.
            if prev is not None:
                fl = cv2.calcOpticalFlowFarneback(prev, g, None, .5, 3, 21, 3, 5, 1.1, 0)
                dx, dy = map(float, np.median(fl.reshape(-1, 2), 0))
            rows.append((t, dx, dy, cv2.Laplacian(g, cv2.CV_64F).var())); prev = g
            while want and t >= want[0]: thumbs.append(sm); want.pop(0)
        i += 1
    if not rows: return None, []
    R = np.array(rows); mot = np.hypot(R[:, 1], R[:, 2])
    k = max(1, min(len(R), 5)); box = lambda v: np.convolve(v, np.ones(k) / k, "same")
    score = box(R[:, 3]) / (R[:, 3].max() + 1e-9) - .5 * box(mot) / (mot.max() + 1e-9)
    mid = (R[:, 0] > m["duration"] * .2) & (R[:, 0] < m["duration"] * .8)
    score = np.where(mid, score, -9) if mid.any() else score
    dx, dy = np.median(R[1:, 1:3], 0) if len(R) > 1 else (0, 0)
    d = "static" if np.hypot(dx, dy) < .3 else (("right" if dx < 0 else "left") if abs(dx) >= abs(dy)
                                               else ("down" if dy < 0 else "up"))
    m.update(file=str(f), hero=round(float(R[score.argmax(), 0]), 2), camera_moves=d,
             motion=round(float(mot.mean()), 2))
    return m, thumbs

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("inputs", nargs="+"); p.add_argument("-o", "--out", default="clips.json"); p.add_argument("--sheet")
    a = p.parse_args(); files = []
    for x in map(Path, a.inputs):
        files += sorted(q for q in x.iterdir() if q.suffix.lower() in EXT | PHOTO) if x.is_dir() else [x]
    out, strips = [], []
    for f in files:
        m, th = scan(f)
        if not m: print("skipped, unreadable:", f, file=sys.stderr); continue
        out.append(m)
        if m.get("photo"): print(f"{len(out):3d} {f.name}  photo {m['width']}x{m['height']}")
        else: print(f"{len(out):3d} {f.name}  {m['duration']:.1f}s {m['fps']}fps {m['width']}x{m['height']} "
                             f"hero {m['hero']}s camera {m['camera_moves']}")
        row = np.full((170, 5 * 170, 3), 30, np.uint8)
        for k, t in enumerate(th[:5]):
            s = 150 / max(t.shape[:2]); t = cv2.resize(t, None, fx=s, fy=s)
            row[18:18 + t.shape[0], k * 170:k * 170 + t.shape[1]] = t
        cv2.putText(row, f"{len(out)} {f.name}"[:80], (4, 13), 0, .42, (0, 255, 255), 1, cv2.LINE_AA); strips.append(row)
    if not out: sys.exit("No readable clips.")
    json.dump(out, open(a.out, "w"), indent=1)
    if a.sheet: cv2.imwrite(a.sheet, np.vstack(strips))
