# Effects: masking, action cuts and transitions

**Contents:** 1 Choosing, 2 Cutting out a subject, 3 Masked transitions, 4 Cut on action, 5 Other effects,
6 Moving parts and light, 7 Assembly and backgrounds, 8 Text, 9 Checks

Fire, smoke, sparks, chrome, glow and new worlds are in `effects-vfx.md`.

**The scripts already make these, exactly and with real motion blur; don't build them by clicking:** speed ramps, zoom, push, whip and spin through a cut, colour
split, lens bulge, shake, flash, light reveal, there-and-back, subject lock, movement from a photo, glow outline, light pillars, light behind the subject, fire, smoke, sparks,
and every kind of text. They are asked for in `looks.json` (`looks.md`). This file is for what is left: transitions that depend on a particular part of the picture.

"Marker" means the beat marker where the next shot takes over. Frame counts are for 60 fps; halve
them at 30 fps. Tool names are from Resolve's Fusion page and Inspector; find them on screen, since labels
vary by version. In Premiere Pro, use the same timing with the tools in the table of `premiere-steps.md`, section 4.

## 1. Choosing

Write one effect beside each cut in the cut sheet before building. Pick by what the footage has:

| The shots have | Use |
|---|---|
| Next subject has a clean outline | Slide-in cutout or pop-out |
| Next shot is a close-up with a round or enclosed part (headlight, wheel, window, ring, cup) | Pull out through the object |
| Something passes close to the lens (pillar, person, car side) | Natural wipe |
| A person or object is mid-movement in both shots | Cut on action |
| Same subject at a similar size in both shots | Match cut |
| The camera moves round or over a subject that stays put | There and back, section 4 |
| A sharp still photo with separate parts (rim, lamp, badge, logo) | Moving part or light effect, section 6 |
| None of these | Plain ramp cut |

About half the cuts in the reference have only the ramp and a push. If a clip can't support a masked effect, say so and use a
strong `in` move instead; a rough mask looks worse than none.

## 2. Cutting out a subject

**First choice, moving or still:** `python3 scripts/make_matte.py plan/plan.json --shots 8 --cutout` writes `layers/s08_cutout.mov`, the subject of that finished shot with
transparency and its blur, frame for frame. Put it on the track above. The steps below are for a subject the script can't find, or a single part such as a rim.

**Use a frozen frame whenever the cutout is on screen under about 20 frames.** One still needs one
mask, while a moving subject needs the mask redrawn every few frames. The reference's cutouts look
almost still while they slide.

1. Finish the next shot (`s08`) in its place, starting on its marker.
2. Copy it to the track above. On the copy, playhead on its first frame, Clip > Freeze Frame
   (Shift+R), and trim it so it covers only the lead-in, ending exactly on the marker. The live shot
   then starts on the same picture the cutout ended on, so the swap can't be seen.
3. Open the copy on the Fusion page. Select MediaIn, add a **Polygon** mask.
4. Click round the subject in the viewer: 15-30 points, close together on curves, far apart on
   straight edges, slightly *inside* the outline. Click the first point to close it. Zoom the viewer
   in for wheels and mirrors. Take a screenshot and fix points that miss.
5. Soft Edge very low (about 0.002-0.005), so it isn't a paper cut and has no halo. If a strip of old
   background shows, pull the edge in with a slightly negative Border Width.
6. Include the ground shadow only if it is dark and tight; otherwise leave it out.

**Moving subject, when a freeze won't do:** with Studio, use Magic Mask on the subject and check it
every 5 frames. In the free version, keyframe the Polygon: fix the shape on the first and last frame,
then the middle, then halve the gaps until the edge holds. Usually every 4-8 frames.

**Subject in front of text:** same shot on two tracks, title between them, subject masked on the top
copy.

## 3. Masked transitions

### Slide-in cutout (reference 2.2-2.6 s, 9.5-9.8 s, 13.05-13.35 s)

The next car slides over the current shot from one side; then its real background arrives.

1. Make the cutout (section 2), 16-20 frames long.
2. Animate Position X from just off the frame edge to its true position, reached on the marker. Ease
   so it creeps in for the first third and is fastest near the marker.
3. Enter from the side the subject faces away from, so it seems to drive in. Follow the outgoing
   camera direction.
4. Motion Blur on in that node's Settings tab, Shutter Angle 360.
5. On the marker, the full shot takes over: hard cut, or a 3-6 frame dissolve as at 2.55 s.

### Two-layer cutout with a waiting corner (event reel 3.5-6.5 s)

The strongest form of the slide-in. Read from the creator's timeline.

1. Two copies of the next shot: full picture below, cutout above, **identical speed changes**. Ramp first, make a compound
   clip, then duplicate it, so they can't differ.
2. Move 1: cutout goes from outside the frame to a corner, about 45% of its final size (seen), and waits while the current
   shot is still being watched. Two eased keys on Position, Rotation and Size, same frames.
3. Move 2: corner to full place and size, about two beats long, centred on the marker. Over the same keys the old shot is
   scaled up, turned a few degrees and pushed out the other way.
4. The full picture dissolves in under the cutout, 0.35-0.6 s, centred on the marker, when everything is moving fastest.
   It needs the same Move 2 as the cutout, or the car doubles.
5. The following cutout enters its corner during this landing.

The cut sheet lists these times when the entry has `"cutout": true`. The cutout is on screen for over a second, so a frozen
frame only works for a photo or a subject that hardly moves; otherwise mask the moving subject.

### Pop-out (reference 4.62-4.8 s, 12.05-12.2 s)

The next car starts tiny inside a wheel or headlight of the current shot and grows to full size.

1. Cutout as above, 14-18 frames.
2. First frame: Size about 0.1, centred on the wheel or headlight; rotated 60-120 degrees for a spin,
   or 0 for a straight pop.
3. Marker: true size, position and angle. Size eases slow to fast.
4. For the first 4-6 frames keep it inside the object with an Ellipse mask, so it comes *out of* the
   wheel rather than appearing on top of it.
5. This lands hard, so it earns an RGB split and lens bulge on the marker, plus an impact sound.

**Out of a badge (car meet reel 3.4-3.7 s, 5.6-5.8 s, 7.7-8.0 s).** Same idea with both subjects at the same size and
place. The next one starts on the badge at about 0.05 size and grows for 0.2-0.25 s, accelerating: roughly 5, 8, 13, 22,
40, 70, 100%. No rotation. The background stays the old one until it lands, then swaps in a single frame.

### Pull out through the object (reference 5.5-6.9 s)

The current shot turns out to be inside the next car's headlight. The camera pulls back.

1. The **next** shot goes on the track *above* the current one, and starts before the marker.
2. On the next shot, a Polygon round the headlight glass, inverted, so the glass is a hole and the
   current shot shows through.
3. Set the next shot's pivot to the centre of the hole. Scale it so large that the hole is bigger than
   the frame: only the current shot is seen.
4. Ease that scale down to normal so the headlight shrinks into place, fastest on the marker.
5. Scale the current shot down with it, so it seems fixed inside the lamp. Without this it looks like a
   window, not a reflection.
6. Fade the hole shut over 6-10 frames, or on the next beat, to show the real headlight.

Scaling a clip up this far shows softness. Use 4K source, or hide it in motion blur.

**Push in** is the same thing backwards: hole in the *current* shot, next shot below, scale up until the
hole passes the frame edges on the marker.

### Natural wipe

Something in the current shot crosses the whole frame. Put the next shot below, and on the current
shot keyframe a Polygon that follows the trailing edge of the passing object, 4-8 frames, one keyframe
per frame, Soft Edge matching its blur. The marker goes where it covers the middle of the frame.

## 4. Cut on action

The cut happens *during* a movement and the next shot continues it, so the eye follows the action and
misses the cut. The reference does this with camera movement; with people it is a hand, a turn, a
step, a door.

1. **Find the pair.** The same movement in two angles or sizes, or two movements with the same
   direction and speed: door opening then another door opening, a hand reaching then a hand
   gripping. Step through the frames in the source viewer.
2. **Find the peak**, the frame where the movement is fastest, in both clips.
3. Cut out of shot A about a third of the way into the movement, never before it starts or after it
   stops. Start shot B at the same point of its movement.
4. Overlap 2-3 frames: repeat a touch of the action in B. A frame-exact join often looks like a jump.
5. **Put the peak on the marker**, and move the source in/out to suit. The marker doesn't move.
6. Keep both sides moving the same way on screen. If B goes the other way, flip it horizontally only
   when no text, number plate or steering wheel is visible.
7. Change angle or size clearly (wide to close). Nearly the same framing looks like a mistake.

With a speed ramp: the fast part must cover the action on both sides. If the hands or face matter, keep
that part at 100% and use the cut alone.

**There and back** (line-up reels, every shot). For clips where the camera moves round a subject. Play the move forward, then
backward, so the shot begins and ends on the same straight-on pose and turns to the side in between. When neighbours do
this with the same framing, each cut joins two identical poses at top speed. Fast at both ends, slowest at the turn. Set it with
`"swing"` in `clips.json`.

**Match cut** is the same idea with shape: put B on a track above at 50% opacity, line up the subject
with Position, Zoom and Rotation, then restore 100%.

**Impact cut:** contact frame (door shut, foot down, engine start) on the marker with an impact sound,
then 2-4 frames of shake.

## 5. Other effects

**Asked for in `looks.json`:** push, zoom, whip, spin, `rgb`, `bulge`, `shake`, `flash`, `dark`, `glitch`. Shake grows more effective when the first half has none, and
flashes stay under three in any second: fast repeated flashes can trigger seizures.

**Freeze hit.** Freeze Frame for half a beat on a strong pose, then a fast ramp out.

**Flying objects.** Cut out a badge once, copy it 10-20 times at different sizes, angles and blur, moving
outward from the subject on the drop.

## 6. Moving parts and light

From the GT3 photo reel; times refer to it. These need a still picture, or a frozen frame of video.
Every one is two or three layers of the **same** picture, so nothing has to line up by eye.

**The base setup, part and hole.** Three layers, bottom to top:

1. what is seen through the hole: the previous or next shot
2. the picture with the part's area cut out (Polygon or Ellipse, inverted)
3. the part alone (the same mask, not inverted), with its own Transform, pivot at the part's centre

With layer 3 at rest the picture looks untouched. Put one shared Transform after layers 2 and 3 for the
camera move, so the part stays attached while everything zooms.

**Lens closes (4.0-4.25 s).** Just after a pull-out through a headlight, the lamp's glass slides down from
the top of the hole and shuts it. Layer 3 Position Y from one part-height above to rest, 10-14 frames,
clipped by the hole's mask. **Opens (4.6-4.8 s):** the glass slides out downward, and the next shot is
already behind it.

**Rim rolls in (6.4-6.7 s).** (`portal` with `rim` makes this.) The wheel opening shows the last shot; the rim enters from one side and
settles into the tyre. Position X from one rim-width off to rest, and rotation in the same direction,
16-20 frames, both eased together. For believable rolling, degrees = 115 x distance / rim diameter
(one full diameter of travel is about 115 degrees). Motion Blur on, clipped by the tyre's inner edge.

**Part pops on (5.0-5.35 s).** The badge is missing from the bonnet, then grows in on the beat. The part
needs a clean picture under it: paint it out first with the Clone tool in a Fusion Paint node. Size 0
to 1 over 12-16 frames.

**Logo lights up (0.5-0.8 s).** (`glow` with a `color` makes this.) On a darkened picture, mask the logo as its own layer, warm colour, bright.
Reveal it with a rectangle mask sweeping along the letters, 16-20 frames, or the Write On control of a
Polygon stroke. Add a Glow on that layer only, wide and soft, so light falls on the metal around it.

**Lights come on in the room (2.1-2.35 s).** Subject lit and cut out over a near-black copy of its own
background. Bring the background up in steps: ceiling lamps nearest the back first, then the next rows, 3
frames apart, then the walls and floor all at once on the drop. Each step is a mask over the bright
copy. Overshoot the brightness slightly for 3 frames and settle.

**Headlights on (2.95-3.1 s).** (`glow` with `hold` makes this.) On the beat, drop room exposure about a third, brighten the lamp area with a
soft mask, and add a horizontal flare on each lamp. The darker room is what makes the lamps look on.

**Light sweep (8.45-8.85 s).** A narrow, blurred white bar, angled 15-25 degrees, crosses one part (the
mirror) in about 24 frames, blended with Screen or Add and masked to that part. Good for a shot that
has no other movement.

## 7. Assembly and backgrounds

**From the scripts:** movement round the subject from one photo (`photo_to_clip.py`; the KTM reel's rise and sink are `--move rise` and `--move sink`), the glow line that
draws itself round the subject (train reel 7.3-7.9 s, `outline` with `draw`), light pillars (KTM reel 5.4-6.5 s, `pillars`), a logo or word behind the subject in a dark room (KTM reel
8.1-9.3 s, `backlight` and a word with `behind`).

**Build-up of parts (lyric reel 14.8-15.4 s).** The next car assembles over the current shot: one part
appears first (bonnet), the rest flashes in white and settles to its real colour in 6-8 frames, then the
full shot takes over. Each part is a mask of the same picture, revealed 6-10 frames apart.

**Ring build (16.0-17.1 s).** While pulling out through a wheel, the wheel fills from the centre: hub cap
grows from size 0, then rim, each a round mask of the finished picture. The last ring closes on the beat.

**Corner cutouts (11.2-12.2 s).** Two more cutouts slide into opposite corners over the current shot, one
beat apart, before the background changes. The frame fills up, then clears on the third beat.

**Torn background (11.8-12.4 s).** The old background breaks into irregular pieces that shrink away in 8-12
frames and show the new one. Use a rough-edged mask: Fast Noise, high contrast, brightness animated, as
the mask of the top layer.

**Fly-through (car meet reel 0.3-1.4 s, classic cars reel 1.75-2.95 s).** Over a still wide shot, a cut-out subject shoots across the frame. Three
passes on three hits: left to right high up, right to left lower, then in from the left to land.

1. Cutout from the *next* shot, tilted 10-15 degrees, about 60% of the frame width.
2. Each pass takes 0.2-0.25 s. Position X from fully outside to fully outside. Fastest in the middle, slowing as it leaves
   the first time and entering slowly the second time, so it reads as one object turning round off screen.
3. Strong motion blur on it. Shake the wide shot sideways a little for 2 frames as it passes.
4. Third pass: it ends exactly where the subject sits in the next shot. Then the overexposed landing.

**Drive-over (classic cars reel 7.45-7.7 s).** The third pass on its own. The next subject's cutout drives in from the side at road
level, slowly for 10 frames, then fast, until it covers the current subject. On the marker the full shot takes over, overexposed.

**Overexposed landing.** First frame of the new shot about 2 stops too bright with a wide blur, second frame half of
that, third normal. Softer than a white flash. Keep it for landings, two or three in a reel.

**Part scan (event reel 17.8-19.0 s).** One shot held three beats while its parts flash white one after another: lamps,
mirrors, grille, windscreen, bonnet, front wheel, rear wheel, air intakes, then the whole car.

1. One mask per part over a pure white, softly glowing copy of the shot. Left and right parts go together.
2. Start times read from the timeline, from the first flash: 0, 0.15, 0.32, 0.44, 0.59, 0.69, 0.86, 0.89 s. Each is up in about 3
   frames and fades within 0.2-0.35 s, overlapping the next.
3. Then the whole subject flashes for 6-8 frames, and the cut to the next shot comes out of that flash.
4. Order follows the eye: front to back, or top to bottom. Six parts are enough. For a house: door, windows, balcony, roof.

**Flicker background (20.1-21.2 s, 26.1-27.6 s).** The subject stays locked and in colour while the background becomes high-contrast
black-and-white close-ups, a new one every 5-6 frames, drifting and blurred. Cutout on top, 8-12 pictures below as short clips,
saturation 0, contrast high, optional dot pattern. Enter with an exposure flash. At most two beats. This changes brightness
quickly, so keep neighbouring pictures close in overall brightness and no faster than every 5 frames at 60 fps: flashing at
more than about three times a second over a large area can trigger seizures. If the user wants it safer, change once per half beat.

**Wheel tunnel (21.4-23.4 s).** A wheel with its rim cut out closes around the current shot like a frame, then the rim appears
and fills the hole. Then other wheels replace it every 0.11 s, nine in the reference, all with the same centre and
diameter (use `box` on the wheel for the sizes). Each wheel is two masks: outside the rim, and the rim itself.

**Shatter (7.0-8.5 s).** Make the matte: `python3 scripts/make_shatter.py -o shatter.mov --size 1080x1920 --fps 60 --seconds 1.5
--centre 0.5,0.55`. The centre goes on the subject. In Fusion, bring it in from the Media Pool and connect it to the shot's mask input
through a Bitmap mask set to Luminance; black or the next shot lies below. The matte only cuts the picture; pieces don't carry it
with them as in After Effects, but at this speed it reads the same. Start it on a hard hit, with a glass sound, and fade to black
over the last half.

**Word-by-word on black (8.6-10.2 s).** After the shatter. Each word starts at about half size with wide letter spacing and closes up over
0.5 s, in one strong colour. Four or five words. The next shot fades up behind them.

**Lamp comes on.** (`glow` makes this.) Tail light or screen: bright saturated copy of that area only, 0 to 100% in 3 frames,
glow, settling to 70%.

**Yo-yo ramp (train reel 4.0-5.0 s, 12.1-13.2 s).** The same clip rushes forward, then back, then forward,
turning on beats or half beats. Retime Controls: split at the turning points and use Reverse Segment on
the middle one, 300-400% at each turn. Or place the clip three times with the middle copy reversed.
Works when something approaches the camera. Two or three passes, then move on.

**Spin through a cut (chair reel 1.8-3.2 s).** Rotate the outgoing shot 90-180 degrees over its last 5
frames, start the next one rotated by the matching amount and bring it to its angle in 5 frames, same
direction. Pivot on the subject, not the frame centre. Zoom about 1.8 or mirrored edges are needed to
avoid black corners, so frame the subject small.

**Background-only spin or zoom blur.** Radial or zoom blur centred on the subject, with the subject's
cutout sharp on top. It makes a plain place look fast.

## 8. Text

All words come from `make_text.py`: looks, places and timing are in `looks.md`, section 4. Check spelling, Tamil included, against what the user sent. Text in the
Resolve timeline itself is only for words the user must be able to retype (`resolve-steps.md`, section 8).

## 9. Checks

For every masked effect, step through each frame and look for:

- old background along the edge, or missing pieces such as mirrors, wheels, fingers
- the subject jumping in size or place when the full shot takes over; if so, compare the last cutout
  frame with the first live frame and match them
- black corners after zoom, rotation or shake
- the landing: the full shot starts exactly on the marker

If a mask still looks rough after two tries, replace it with a plain ramp cut and tell the user which
shot and why.
