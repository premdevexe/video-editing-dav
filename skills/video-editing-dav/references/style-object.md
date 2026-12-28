# Object-lock reel, measured from the white chair reference

11.2 s of one plastic chair in a red quarry, 1440 x 2560, 30 fps. No special subject, no text, no masks to
speak of. The idea carries it.

These are filmed moves, not photos: the camera circles the chair or runs towards it, and the chair is locked to one spot. In arcs
its shape turns and the ground smears in circles; in pushes the chair grows while the hills behind keep their size.

| What | Measured |
|---|---|
| Tempo | 98.6 BPM, one beat = 0.61 s |
| Shots | about 22 hard cuts in 11.2 s, most shots 0.3-0.6 s |
| Sync | cuts sit about 70-100 ms before the detected beat |
| Speed contrast | about 6x |
| Colour | strongly saturated, warm; white object on red ground |

The early cuts may be the creator's choice or the detector reading this song late. For new edits cut on
the marker, and compare with the user by ear if it feels late.

**What to copy**

- **The object is an anchor.** It stays near the centre in every shot while angle, distance and background
  change around it. Align each shot by the object's centre, never by the frame.
- **Constant change of angle:** front, side, back, underneath, lying down, upside down.
- **Each cut continues one move:** zoom, or rotation up to 180 degrees (`effects.md`, spin through a cut).
  Do three or four of one kind, then change.
- **Background blur, sharp object.** Ground smears in circles or towards the object.
- **Strongest colour contrast available** between object and place.
- **Calm ending.** The last 0.8 s settles on a straight, clean front view, growing slowly, then stops.

**To shoot it** (`shooting.md`): 15-20 clips of 1-2 seconds, arcs and pushes, same object, same light, object about a third of the
frame height with plenty of space around, because rotation needs it. Lay it down, turn it over, go behind it.

**Plan with** `--style hard`, or `--pattern 1,.5,.5,.5,.5,.5,.5`, which fits the reference at 88%. Add `box` to every clip and run
`lock_subject.py`; use `swing` on the arcs. At 30 fps moves are only 3-5 frames, so motion blur
is essential; 60 fps looks smoother.
