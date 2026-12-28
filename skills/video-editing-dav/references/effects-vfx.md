# VFX: fire, light, chrome, new worlds

From the green BMW reel (`style-vfx.md`); times refer to it. Frame counts are for 60 fps. Masks: `effects.md`, section 2.

**Contents:** 1 Elements from the script, 2 Making them belong, 3 Subject effects, 4 Transitions, 5 Frame and ending, 6 Checks

## 1. Elements from the script

`make_elements.py` renders fire, sparks, smoke, light streaks, dust and a shock ring, full frame, with transparency, already in position. Write them in the `elements` list of
`looks.json`; `build.py` renders them and the timeline file puts them above their shot.

**Find the position first.** Take the first, middle and last frame of the finished shot (`plan/shots/s05.mp4`) and read the point as fractions of the frame, left to right and top to
bottom. Give it as a path when it moves; the numbers before the colon are frames of the element:

```json
"elements": [
 {"kind": "fire", "shot": 5, "from": "s5+0.1", "seconds": 0.9, "at": "0:0.31,0.66>54:0.35,0.67;0:0.69,0.65>54:0.73,0.66", "angle": 90, "length": 0.22},
 {"kind": "fire", "shot": 6, "seconds": 0.5, "at": "0.16,0.55", "angle": 185, "length": 0.2},
 {"kind": "sparks", "shot": 7, "seconds": 0.9, "at": "0:0.30,0.71>54:0.38,0.71", "angle": 200},
 {"kind": "smoke", "shot": 7, "seconds": 1.2, "at": "0.45,0.62", "angle": 215, "length": 0.3, "hold": true, "behind": true},
 {"kind": "streaks", "shot": 3, "at": "0.12,0.56;0.5,0.46;0.88,0.55", "length": 0.36, "color": "#3ccdd7", "behind": true},
 {"kind": "ring", "shot": 8, "seconds": 0.4, "at": "0.5,0.62", "flat": 0.4}]
```

In order: two exhausts of a car drifting right; a headlight flame to the left (one entry per side, angle 185 and -5); sparks under a tyre; smoke that rises behind the car; ribbons from the roof
line in the car's own colour; a shock ring on the ground. With `behind`, the subject of that shot is cut out automatically.

Elements die out by themselves at the end unless `hold` is true. `seed` gives another version of the same thing. Look at the preview, and correct the
numbers rather than dragging in Resolve.

If the user owns real fire or smoke footage on black, that looks better: put it on the track above the shot with Composite Mode Add, or Screen for smoke.

## 2. Making them belong

An element laid on top looks pasted until these are done. They matter more than the element itself.

1. **Its light falls on the subject.** Fire does this by itself: a second layer, `fire light`, warms the shot round the flames, bumper and road
   included, and flickers with them. `shine` 0-2 sets how strongly, 0 leaves it out. For sparks or real fire footage do it by hand: copy the shot above
   itself, push it to orange and brighter, mask it softly to the area nearest the light, 50-70% opacity, and end it with the element.
2. **Something is in front of it.** `behind` for smoke and streaks; sparks start under the
   tyre. One element between two layers gives more depth than three on top.
3. **It starts and stops on hits,** and grows for 8-10 frames instead of appearing at once.
4. **The background gives way.** Streaks and glow vanish against a white sky. Darken and grey the background for that shot, or
   keep them over dark areas.
5. **Same blur, same shake.** Put a punch or shake on a compound clip holding both the shot and its element.

## 3. Subject effects

**Chrome subject (0-3.5 s).** `python3 scripts/make_elements.py chrome -o chrome.cube` writes a look that folds brightness several
times, which turns paint into liquid metal. Two copies of the shot; mask the subject on the top one and apply the look there: a
File LUT node on the Fusion page, or LUTs > import on the Color page. Lower the top copy's saturation to about 10%. The quickest mask is `make_matte.py --cutout` of
that shot as the top copy. Too noisy on foliage or gravel: blur the copy by 2-3 px before the look.

**Reveal (3.4-3.8 s).** Over 12 frames before the marker: zoom in to 1.4 with zoom blur, exposure up 2-3 stops, chrome copy fading out. On
the marker the clean shot starts overexposed and settles in 8 frames.

**Light streaks (3.7-4.5 s).** `streaks` along the roof line, `behind`, over a greyed background. With `dust` for the same time. For straight shafts of light instead of
ribbons, `pillars` in the `light` list.

**Outline glow (most of 3.7-13 s).** `outline` in the `light` list, `"#ffffff,#ff7a1a"`, over several shots in a row.

**Flare lamps (5.2 s).** A bright, saturated copy of the lamps only, 0 to 100% in 3 frames, glow, down to 60% within a beat.

## 4. Transitions

**Ball of light (4.15-4.45 s).** The next subject's cutout flies in from the side for 12-18 frames, so blurred, bright and tinted with its own
colour that it reads as a glowing ball; 40% size growing to 100%. Blur and glow drop to nothing in the last 6 frames, on the hit. Its
background dissolves in afterwards, over 12 frames.

**Small one in front (6.5-6.9 s).** The next subject's cutout appears at about 45% size *in front of* the current one, nearly black.
On the marker its own background arrives with a blurred punch and it brightens to normal over 12 frames.

**Focus hand-over (7.5-8.5 s).** Two shots of the same subject, one near and one far. The far one fades up in the upper part of the
frame behind the near one's cutout. Then blur the near one from 0 to about 25 px over 20 frames while it grows 10%. On the next marker the
near one slides down and out, and the far one grows into the main place.

**World swap (8.4-8.7 s).** The subject stays, its world changes. Subject cutout on top; during a 10-frame blurred push, the old background is
replaced by a new scene. Give the new scene the same horizon height and camera height, or the subject floats. Then tint the
subject's edges with the new scene's colour, and darken the ground under it with a soft ellipse. The scene is one large still, moved
slowly behind the subject.

**Through the window (10.9-11.8 s).** Mask the side window's glass on the current shot, with the next shot below it. Glass opacity
goes 100 to 0 in 8 frames, so the next scene appears inside the car. Then zoom the current shot on the window's centre until the frame
has left the picture, turning about 25 degrees, over 40-50 frames, fastest on the marker. The next shot grows slightly at the same time.
Edges blur as they come close.

**Wheel ring (12.6-13.2 s).** Like *Pull out through the object* (`effects.md`, section 3) with a tyre. The hole is the rim's opening. It
shrinks for 30 frames; for the last 8 the rim slides up into it from below with strong vertical blur, as if spinning, and
locks on the hit.

**Shock ring (13.5 s).** `"in": "spin"` with `bulge`, and a `ring` element from the first frame of the new shot.

## 5. Frame and ending

**Frame tilt.** Zoom the finished shot so the picture is 80-85% of the frame height and wider than the frame; black shows above and
below. On a hit, Rotation Angle goes to 8-9 degrees in 8-12 frames, eased; on the next it returns to 0, or swings to the other side. Do
it on a compound clip so elements tilt too. Keep one direction per two beats.

**Clean rest.** The last two shots: plain ramps, no elements, lamps glowing, slower.

**Name ending (16.9-18.6 s).** `gold3d` on a black last shot, with `sweep` and the user's name. This is planned black, so `check_sync.py` may mention it.

## 6. Checks

- the element touches its source in every frame: step through and compare, and give `at` more points if it slips
- nothing glows over an area that should cover it, such as fire seen through a wheel
- no more than one effect starts on the same hit, unless one belongs to the other
- brightness doesn't jump up and down more than three times a second over a large part of the frame, which can trigger seizures
