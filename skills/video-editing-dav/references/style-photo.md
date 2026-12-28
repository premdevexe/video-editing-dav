# Photo motion reel, measured from the user's second reference

An 11.9 s reel of one black car, 1080 x 1920, 59.94 fps. All the life comes from small camera moves, masked parts and light. Use it when
the user has good photos but little video, or wants a clean, premium look.

**Source.** The close-ups in the second half are slow filmed slides: reflections move and the rim narrows as the camera passes. The masked joins in the
first half look like single pictures with moving parts, and work from photos or frozen frames. So photos are enough, and 1-2 second slides
of the details (`shooting.md`) make it richer.

| What | Measured |
|---|---|
| Tempo | 100.2 BPM, one beat = 0.60 s |
| Rhythm | exactly one move per beat, no half-beat cuts |
| Sync | 17 of 19 beats have a burst within 80 ms; hard cuts land within 1 frame of the beat |
| Move length | about 0.2 s into the beat and 0.2 s out, almost still between |
| Speed contrast | about 39x fast to slow, against 5x in the video-clip style |
| Ends | last frame matches the first (0.99), so it loops |
| Mix | -14.1 LUFS, true peak -5.9 dB, one level all through after the drop |

## The structure, beat by beat

| Time | What happens | Job |
|---|---|---|
| 0.0 | steering wheel, already moving | hook, and the loop point |
| 0.55 | dark panel, "GT3" logo lights up letter by letter | tease |
| 1.25 | the car grows out of the logo, alone in the dark | build-up |
| 2.05-2.35 | ceiling lights switch on back to front, then the whole room | **reveal on the drop** |
| 3.0 | headlights on, room dims, flare | pay-off |
| 3.55 | camera pulls back: the scene was inside the headlight | masked |
| 4.15 | lamp glass slides shut over it | masked |
| 4.75 | glass slides open, bonnet is behind it | masked |
| 5.35 | push in through the lamp, badge pops on | masked |
| 5.95 | pull back: bonnet is inside a tyre | masked |
| 6.55 | rim rolls in from the left and fits | masked |
| 7.15 | car bursts out of the wheel hub into the full room | second peak |
| 7.75-11.3 | headlight, mirror with a light sweep, wing, wheel, brake, seat: simple moves | showcase |
| 11.35 | steering wheel again | loop |

## What to copy

**Every shot hands over to the next.** In the first 7 seconds no shot simply ends; each is found *inside* a
part of the next one, or comes out of it. Before building, go through the photos and list the parts that
can hold or launch a shot: headlights, wheels, badges, mirrors, windows, logos. Order the photos so
neighbours connect, wide > part > wide > part.

**Effort goes first.** About 60% is masked work, and the last 40% is cheap moves. Viewers who
stay past the middle will stay to the end, so spend building time on the first 7 seconds. The `Role`
column in the cut sheet follows this. "Masked effect" there is a slot, not an order: with no
suitable part, use a simple move.

**Dark to light.** The first 2.3 seconds hide the car. Light arrives with the drop. Showing the full, lit
subject in the first shot wastes the reveal.

**Stillness is part of it.** Between beats the picture almost stops (zoom drifts 1-2%). Constant drifting
looks like a slideshow.

**Two kinds of cut.** Masked and push-in joins accelerate on both sides of the beat. Showcase cuts are
still right up to the beat, then the new shot arrives already moving with heavy blur and settles in
6-9 frames. The second kind is easy to build; use it for the showcase.

**One look.** Same car, same room, same cold grade: black, blue-grey, with orange and red as the
only strong colours. Grade all the photos together before animating.

## Working with it

- Plan with `--loop`; all-photo folders use `smooth` automatically. About 12-16 photos for 12 s, though
  two or three may come back.
- Photos should be about 1600 x 2800 px or more, since zoom goes to 1.45. The sheet warns when one is
  too small. Pulling out of a headlight zooms much further, so use the sharpest file there.
- The logo that lights up is a `light` word with `quad` (`looks.md`). A lamp or badge that lights up is `glow`, a rim that rolls in is `portal` with `rim`, a car out of a headlight is `emerge` (`looks.md`, section 7).
  Other moving parts (lens, badge popping on) are in `effects.md`, section 6, and are built by hand on
  the Fusion page, many careful steps each: do the two or three that the photos suit best and carry the rest with `zoom` and `spin` moves.
- For the showcase shots, `photo_to_clip.py` gives a photo real depth: the camera travels round the car. Use it for whole-car photos; close-ups stay plain zooms.
- Choose parts by the user's subject. For food: steam, a lid, a plate. For land or property: a gate
  opening, windows lighting up. For a phone: the camera ring, the screen turning on.
- Copy the method, not the reference's photos, plates or logos.
