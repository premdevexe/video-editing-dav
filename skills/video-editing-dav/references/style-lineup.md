# Line-up reel, measured from two references

A row of similar things, each landing on the same spot: cars, bikes, plots, houses, products in different colours, team
members. Two reels by different rhythms of music turned out to be built the same way.

| | Car meet | Classic cars |
|---|---|---|
| Length, size | 10.2 s, 1440 x 2560, 30 fps | 10.2 s, 1440 x 2560, 60 fps |
| Tempo | 109.3 BPM, beat 0.55 s | 100.2 BPM, beat 0.60 s |
| Repeating pattern, in beats | **1.5, 0.5, 0.5, 0.5, 1** (fits 97%) | **1.5, 0.5, 0.5, 0.5, 1** (fits 91%) |
| Fast against slow motion | about 18x | about 10x |
| Mix | -14.1 LUFS, true peak -3.9 dB | -14.0 LUFS, true peak -3.4 dB |

## The rhythm

Four beats, repeated: a **hold** of 1.5 beats, a **run** of three half-beat shots, and a **link** of 1 beat. During the link the
next hold's subject already arrives. The hold rests the eye, so the run feels fast. Every shot the same length, even on
the beat, feels flat beside it.

Before the first phrase: one wide shot of the whole row (car meet), or five subjects from the side, one per beat (classic
cars).

## There and back: how each shot moves

These are **moving shots, not photos**. The camera swings round each car, and the clip is played forward, then backward:

- At both cuts the car is seen straight on, centred, same size. That is where all cars look most alike.
- In the middle it has turned to a three-quarter view, almost still and sharp.
- So speed and blur are greatest exactly at the cut, and one car seems to turn into the next.

**Each run keeps one kind of move,** so the blur runs the same way on both sides of every cut. Classic cars: sideways, then
up and down, then sideways. Car meet: sideways, up and down twice, then with a tilt.

The car stays much sharper than the field around it, because the camera circles it and the shot is locked to it.

## Beat by beat, classic cars

| Time | What happens |
|---|---|
| 0-2.9 s | black, white, blue, red, silver from the side, same length on the same spot; only trees and grass slide past |
| 1.75, 2.3, 2.9 s | fly-through on three hits: a silver car crosses the sky to the right, comes back lower to the left, then drives in from the left, covers the frame, and we are in front of it |
| 2.9-5.3 s | phrase 1, sideways: silver held; white, cream, red; blue as the link, and a small black car grows out of its grille |
| 5.3-7.7 s | phrase 2, up and down: black held; grey, silver, black; red bus as the link, until a dark jeep drives in from the left and covers it |
| 7.7-10.1 s | phrase 3, sideways: jeep held; silver, black, red; white as the link, cut off in mid-blur |

Every hold begins with an overexposed landing. The car meet reel does the same with a fly-through and three pop-outs from
the badge.

## What to copy

- **Subject lock.** Same spot, same width, wheels on the same line. Without this the style doesn't work at all.
- **Special transitions only into a hold,** never inside a run. Three or four in ten seconds.
- **Next-door colours should differ.** Two similar ones in a row look like no cut.
- **Runs need little blur:** one or two blurred frames each side of a cut at 30 fps, three or four at 60.

## What it needs

Clips made as in `shooting.md`: an **arc** round each subject, and for one group a **rise or sink** instead. 12-16 subjects or views for
ten seconds; a subject may come back with another move. For land or houses, use the gate, the name board or the front door
as the subject. From photos, `photo_to_clip.py` makes the arc (`--move left` or `right`) and the rise.

## Plan

`--pattern 1.5,.5,.5,.5,1 --keep-order`, with `box` and `swing` for each clip, then `lock_subject.py` (SKILL.md, step 3).
Measure the box at the pose frame, since both cuts show it. Order the clips by phrase: hold, three for the run, link. The `Role` column names each.

Fly-through, drive-over, pop-out and overexposed landing: `effects.md`, sections 3 and 7.
