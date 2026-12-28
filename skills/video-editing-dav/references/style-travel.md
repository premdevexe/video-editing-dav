# Travel ramp reel, measured from the Indian Railways reference

13.3 s of ordinary phone clips from a train, 1080 x 1920, 60 fps. Shows that everyday footage works
when ramps, matching and grade are strong.

| What | Measured |
|---|---|
| Tempo | 89.8 BPM, one beat = 0.67 s |
| Cuts | clean cuts mostly within 1-2 frames of a beat or half beat; the clean ones run about 30 ms early |
| Speed contrast | about 5x |
| Mix | -14.1 LUFS, but true peak +0.1 dB with clipped samples. Don't copy that; stay at -1 dB |

**Structure.** 0-2.4 s: one continuous shot, tilting up from feet at the door to the open track, while the
title's broken letters assemble. No cut in the first 2 seconds, so the title can be read. 2.7 s: first
train with a light line running over it. 4.0-5.0 s: yo-yo ramp on an approaching engine. 7.3-7.9 s:
second engine grows towards us with a glow outline, background dimmed. 8-11.9 s: people, signs, tracks,
one per beat. 12-13.3 s: yo-yo ramp again to finish.

**What to copy**

- **Same place in the frame.** Two yellow signs, then a walking man, then another, each lands where the
  last one was. Position and zoom each clip so its subject sits on the same spot, slightly below centre.
  This does more than any effect.
- **Side motion joins shots.** Footage from a moving vehicle already slides sideways; ramp it at the cuts
  and keep the direction the same.
- **Two or three highlight effects only**, on the biggest subjects. The rest are plain ramp cuts.
- **Grade:** teal sky, warm orange ground, slightly faded, darkened edges and bottom.

**Plan with** `--style standard`. Title: `blue3d`, 0.45 s in, over the first shot (`looks.md`). Engine or bus: `outline` with `"draw": 0.45, "dim": 0.45`. Phone clips are often 30 fps; the sheet
warns when one is stretched a lot, and then check fences, wires and tracks for wobble, where it shows first. If a clip shakes, stabilise it *before* planning: `lock_subject.py`,
or Resolve's Inspector > Stabilization and an export. Show strangers' faces only briefly; ask the user about close-ups of people.
