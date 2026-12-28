# VFX action reel, measured from the green BMW reference

19 s, 1080 x 1920, 30 fps. Real driving clips of one car from about a dozen angles, with fire, light, smoke and a new world
added. Times are measured; how each effect was made is judged from the picture.

| What | Measured |
|---|---|
| Tempo | 143.2 BPM, one beat = 0.42 s |
| Drop | 3.1 s, +8.8 dB; the car is revealed one beat later |
| Rhythm | **something big every 2 beats (0.84 s)**, exactly 32 beats from the reveal to the black ending |
| Fast against slow motion | about 26x |
| Mix | -14.0 LUFS, true peak -3.9 dB |

## Beat by beat

| Time | What happens | Effect |
|---|---|---|
| 0-3.5 s | the car is liquid metal, slowing down on a road, one line of text in a bar | chrome subject |
| 3.55 s | white blurred zoom, and it is the real car | reveal |
| 3.7-4.5 s | ribbons of light shoot up from the roof, bright flecks drift | light streaks, dust |
| 4.37 s | a ball of teal light flies in from the left and becomes the car from the front | ball of light |
| 4.78 s | flames burst sideways from both headlights; the whole picture tilts | fire, frame tilt |
| 5.2 s | rear view, tail lights flare, the picture levels out | |
| 6.05, 6.46 s | two punches with a tilt; sparks fall from the bumper; a small car appears in front | sparks, small cutout |
| 6.88 s | that small car is now the main one, on its own road | two-layer cutout |
| 7.7 s | a second car fades up behind; the front one goes out of focus | focus hand-over |
| 8.54 s | the front car slides away, and the road has become a red, burning world | world swap |
| 9.4, 9.8 s | sun flare as the view shifts; back on the road through a warped flash | |
| 10.3 s | side view, whipped in from the left | |
| 10.9-11.8 s | the side window clears, the next shot is inside it, and we fly through | through the window |
| 11.7-12.6 s | flames from the exhausts grow; bumper and plate turn gold in their light | fire with light |
| 12.6-13.2 s | all of that was inside a tyre; the rim rises and closes it | wheel ring |
| 13.53 s | twist and a ring of light; rear wheel | shock ring |
| 13.6-15 s | sparks under the tyre, punch in with colour split, smoke grows behind the wheel | sparks, smoke |
| 15.2-16.8 s | two clean driving shots, no effects, lamps glowing | rest |
| 16.87 s | hard cut to black; the makers' names fly in as glowing outlines, fade at 18.6 s | name ending |

## What to copy

- **Hide it, then show it.** The chrome opening makes people wait for the car. The drop pays it off.
- **One effect at a time, two beats each,** then gone. They build: light, fire, sparks, another world, fire again, smoke. The last
  two shots have none, and that calm makes the rest feel big.
- **Fire lights things.** The bumper and number plate turn gold while the exhausts burn. Without this, fire looks stuck on.
- **The picture itself moves.** It fills only 75-95% of the frame height, with black above and below, so tilts of about 9 degrees
  and small zooms are visible. It levels out on the next hit.
- **Outline glow** on the car, white along the top and orange along the bottom, for most of 3.7-13 s. It joins the effects into
  one look and hides mask edges, so masks needn't be perfect.
- **Grade:** the car's colour strong, everything else nearly grey, orange only in fire and leaves.

## What not to copy

- **"Press the like button to reveal the car."** Instagram lists engagement bait among the things it avoids recommending, and has
  said that content explicitly asking for likes, comments or shares won't be recommended (help.instagram.com/313829416281232, checked
  December 2026). Use a line that makes people curious without asking for anything: "Wait for the drop", "Which car is this?"
- The red world uses a figure and an eye that look taken from a known cartoon. Make or choose a scene of the user's own.
- Other makers' names. The ending carries the user's name or their client's, with permission.

## Plan

`--pattern 2 --pattern-from REVEAL_SECONDS --keep-order`, song window chosen so the drop lands 3-3.5 s in. About 12 clips, each at
least 2 s of steady movement. Then put accents on the strong hits between cuts with `from` in `looks.json`: flames, light, words.

What costs how much:

| Effort | Effects |
|---|---|
| None: written in `looks.json` | fire, sparks, smoke, light streaks, dust, shock ring, outline glow, dark room, pillars, neon behind the car, 3D names, whips, zooms, spins, bulge, colour split |
| Some clicks in Resolve, with a cutout from `make_matte.py --cutout` | chrome opening, small cutout in front, world swap, frame tilt |
| Many clicks | wheel ring, through the window, focus hand-over |

Everything in the first row that the reference has belongs in the first version; one or two from the second make it special. How to build those: `effects-vfx.md`.
