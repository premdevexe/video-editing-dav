# Layered event reel, read from the creator's own timeline

29.3 s from a car show, 1440 x 2560, 60 fps, made in After Effects. The lower half of the video shows the project
timeline scrolling by, so layer names, keyframe times and effect names below are **read from it**. Values (how far, how
strong) are not visible there; those marked "seen" are judged from the picture. The end of the timeline, after about
24 s, is never shown.

109.3 BPM, one beat = 0.55 s. Drops at 4.1, 9.6 and 18.4 s. Loudness range 11 LU: it really goes quiet before the drop.

## How it is built

**1. Every special shot is two layers.** `ORIGINAL` is the full shot, `ROTO` is the same shot with only the car. Both carry
the **same speed keyframes at the same times**, so they never separate. That lets the car arrive before its own background.

**2. Moves sit on controllers, not on the clips.** Null layers (empty controllers) hold Position, Rotation and Scale, always
**two eased keys, all three on the same two frames**. One controller per move. The car's cut-out is moved by one, the old
shot leaving is moved by another.

**3. Cutouts overlap in a chain.** Measured on the first three:

| | Car 1 (green) | Car 2 (orange) | Car 3 (blue) |
|---|---|---|---|
| Enters from the edge to a corner | 2.89-4.05 | 3.81-4.98 | 4.80-5.82 |
| Corner to full place, old shot pushed away | 3.81-4.98 | 4.86-5.82 | 5.60-6.60 |
| Its background dissolves in | 4.14-4.74 | 5.16-5.54 | 5.98-6.32 |

The dissolve is centred on the middle of the landing move, where an eased move is **fastest**. That hides it completely.
Each landing starts before the previous one is over, and the next car is already waiting in the corner. The three
landings are 0.95 s then 0.75 s apart: the pace tightens.

**4. Speed keys sit on beats.** One-beat clips have 2 eased keys, two-beat clips have 4: fast in, slow, slow, fast out.

**5. Effects live on adjustment layers above the cut,** never on the clips:

| Effect | When | Keys |
|---|---|---|
| Shake | each of the last three build-up beats, and every cut from 19.0 s | start strong, gone in one beat |
| Exposure flash | 19.0, 20.1 and 21.2 s | up and back within 0.07-0.28 s |
| Shatter | 7.0-7.35 s | the force, two or three keys |

From 10.3 to 17.3 s there is **no shake or flash at all**. They come in at 19 s, so the last third feels bigger.

## Beat by beat

| Time | What happens |
|---|---|
| 0-3.5 s | three calm shots, title "THE BEST PHONK 2026" growing very slowly, fading 3.5-4.4 s |
| 3.5-6.5 s | the cutout chain above |
| 6.5-7.0 s | last car settles in its hall |
| 7.0-8.5 s | the picture shatters from the centre and fades to black |
| 8.6-10.2 s | black, almost silent: "WAKE UP TO REALITY" in red, word by word, letters starting small and spread |
| 9.95 s | next shot fades up behind the words over 0.3 s, words fade 10.5-10.9 s |
| 10.3-17.3 s | plain speed-ramp cuts, one per beat, with three two-beat shots at 9.9, 11.3 and 13.0 s |
| 17.3-19.0 s | one three-beat shot: parts light up in turn (part scan) |
| 19.0-20.1 s | two cuts with shake and flash |
| 20.1-21.2 s | car stays, background becomes flickering black-and-white pictures |
| 21.2-23.4 s | wheel tunnel: a wheel closes round the shot, then nine wheels replace each other every 0.11 s |
| 23.4-25.3 s | plain cuts, then a small green car grows out of a headlight |
| 26.1-27.6 s | flicker background again under two cars |
| 27.7 s | hard cut to black, small creator name |

## What to copy

- **Quiet, black, then the drop.** Shatter, a second of black with a few words, then the hardest part.
- **Keep the plain cuts plain.** Half the reel has no effect but the ramp. The effects are spaced 2-7 s apart.
- **Save effects for later.** Each third adds something the earlier one didn't have.
- **Wheels as a match cut.** Same size, same centre; colour and spokes change.
- **End on black** for half a second with only a small name: the user's, never this creator's.

**Plan with** `--style smooth` and mark the photos or clips used as cutouts with `"cutout": true` in `clips.json`; the sheet
then lists every layer's times. Three cutouts in a row, just before the quiet part, are enough. Effects are in `effects.md`:
two-layer cutouts in section 3; part scan, flicker background, wheel tunnel and shatter in section 7. The timeline
panel is the creator showing their work; leave it out.
