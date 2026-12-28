# Floating-subject reel, measured from the KTM reference

14.5 s of a motorbike in a field, 1080 x 1920, 60 fps. Softer and moodier than the GT3 reel: depth and atmosphere instead of trick
masks. The bike hangs still while the horizon rushes up or down behind it.

**How it is made.** Filmed: the camera rises or sinks and the bike is locked to one spot. The strip of field between bike and trees widens as
the camera rises, which a single photo pushed sideways can't do. So the best source is short rise-or-sink clips (`shooting.md`) with `box` and
`lock_subject.py`. With photos only, `photo_to_clip.py --move rise` and `--move sink` imitate it.

| What | Measured |
|---|---|
| Tempo | 89.8 BPM, one beat = 0.67 s |
| Sync | typical miss 13 ms; from 6.7 s most cuts are within 1 frame of the beat |
| Rhythm | one shot per beat, two effect shots of about 1.2 s, then a montage of quarter-beat cuts |
| Speed contrast | about 17x |
| Mix | -14.1 LUFS, true peak -5.7 dB, quiet dip before the drop |

| Time | What happens |
|---|---|
| 0-4 s | details: grip, wheel, seat, number, one per beat, background sliding behind each |
| 4-5.2 s | music dips, picture darkens, small bike appears on the front plate |
| 5.4-6.5 s | **drop:** full bike, glowing light pillars rise from it |
| 6.7-8 s | details again |
| 8.1-9.3 s | second peak: brand logo glows behind the bike |
| 9.4-11.7 s | details, one per beat |
| 11.7-13.3 s | montage: a cut about every 0.17 s, heavy blur |
| 13.35-14.5 s | silhouette at dusk, almost still |

**What to copy**

- **Every shot has depth.** Background and subject move separately, up in one shot and down in the next.
- **Hold the two big effects for more than a beat.** They need 1.2 s to be seen; details need 0.6 s.
- **Follow the music's dip:** darken and slow down where it goes quiet, so the drop feels bigger.
- **Fast then still.** The montage makes the quiet last shot land. This one doesn't loop.
- **Grade:** low light, muted greens and browns, one strong colour (orange) kept bright, slight haze.

**Plan with** `--style smooth --finale`. Give the drop and the logo shot two beats each by joining their
rows in the sheet with the row after. Needs about 12-16 clips; reuse details in the montage. From photos, about 18-22. The two peaks come from
`looks.json`: `pillars` with `"dim": 0.65` on the drop, `backlight` with a `neon` word `behind` on the second.
