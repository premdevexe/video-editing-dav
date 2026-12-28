# Looks: speed graph, motion blur, 3D words, neon, light

What the user's reference reels do, measured frame by frame, and the settings that reproduce it. Everything here is written in one file,
`looks.json`, and made by `build.py`. Nothing is masked, tracked or typed in the editing app.

**Contents:** 1 What the references have, 2 Speed graph and blur, 3 Moves into the cuts and the shot's own camera, 4 Words, 5 Light and neon, 6 Fire and other elements,
7 Picture effects and special cuts, 8 A full example, 9 Checks

## 1. What the references have

Use this list when the user says "like that one". An edit that leaves out the words and the light of its reference looks unfinished, however
good the cuts are; that was the user's own complaint about the first version of this skill.

| Reference | Words | Light | Settings |
|---|---|---|---|
| Porsche lyric reel, 1.0-2.2 s | round a headlight, letter by letter | soft white glow | `solid` + `arc`, in `letters`; outline looks are too thin at this size |
| 2.4-4.4 s | in the sky and on the bumper, stuck to the scene | glow | `solid` with a serif font + `track`, or `quad` |
| **7.1-9.0 s** | **one huge outline word at a time behind the car**, 81% of the width, 37% of the height, 0.13-0.27 s each; letters slide in with blur, the last lands 0.1 s after the first | thin white tube, small glow | `neon` + `behind` |
| 8.0-8.5 s | red accent word above, then on the ground in front | wide red glow, dark red fill | `neonfill`, `floor` |
| **Train reel, 0.45-2.6 s** | **3D title: letters tumble in from the left, all in place after 1.1 s**, grow 10% while held, tumble out; 52% of the width | blue faces, silver edges, dark blue halo | `blue3d` |
| 7.3-7.9 s | | yellow line draws itself round the engine, background half dark | `outline` with `draw`, `dim` |
| **KTM reel, 5.4-6.5 s** | | streaks of light shoot up from the bike, dark field | `pillars` |
| 8.1-9.3 s | brand name glowing behind the bike | dark room, light only round the bike | `backlight`, plus `neon` or `light` words + `behind` |
| **GT3 reel, 0.55-1.2 s** | badge lights up letter by letter on a dark panel | warm glow that lights the panel | `light` + `quad` |
| **Event reel, 8.7-10.2 s** | red words on black, each starts at half size with wide spacing and closes up in 0.5 s | faint red glow | `solid3d`, in `cascade` |
| 0-2.5 s | two-line caption, one word yellow | small shadow | `solid` with `{word}` |
| **Green BMW reel, 3.7-13 s** | | white-to-orange line round the car | `outline`, `"#ffffff,#ff7a1a"` |
| 16.9-18.6 s | 3D names on black: 4x too large to full size in 0.5 s, letters still turning until 1.1 s, a sweep of light, fade 0.3 s | gold edges, dark faces | `gold3d` |
| **BMW graph reel, whole** | | | the speed graphs of section 2; plain cuts, no words needed |
| **Orange M5 reel (24 Dec), 0-2.4 s** | one more thick white word with red sides on every sung word, standing in the showroom at different depths while the camera falls back; then the camera shoots through them | | `scene3d`, shot graph `dolly`, `"cam": {"zoom": 0.6}` |
| 2.4-3.9 s | | headlights light up | push in and back with a 10-15 degree lean; the front car stays before the next shot, out of focus, and drops out: `cam`, `carry` with `lamps` |
| 3.5-5.4 s | | blue ribbon and lightning on the floor, green strokes along the side, blue haze with big arcs | `energy`, `slash`, `arcs` |
| 4.7-5.6 s | | | the old shot seen through the next car's headlight, the camera backing out of it: `portal` |
| 5.6-6.9 s | | | paint runs off the car and up from the lamps, then the room bends: `drip`, `warp` |
| 7.6-9.3 s | | columns of light fall from above | the car alone in a dark stone yard, its bumper piling up on the half beats: `world`, `stack`, `curtain` |
| 9.3-11.7 s | | | plain there-and-back shots, one a beat, no effects: the rest the eye needs |
| **Grey M4 reel (24 Dec), 0.1-1.5 s** | | white all over on every hit, glowing veins left in the ground | the car drops into its empty place and bounces three times, landing lower each time: `drop` |
| 1.6-2.0 s | | | the old shot inside the next car's wheel, then the rim rolls in and closes it: `portal` with `rim` |
| 2.3-2.7 s | | | the next car rises over the wheel shot, then the background changes under it: `rise` |
| 2.7, 4.5, 6.4, 8.35 s | | soft light on the wave | a ripple through the picture right after the cut: `ripple` |
| 3.4-5.9 s | | one lamp, the badge, the other lamp; the sill badge pink, then blue | nothing else moves: `glow` with `times` and `colors` |
| 7.1-8.2 s | | sparks from one pipe, then the other; a pink line on the ground | `sparks`, `beam` |
| 9.0-10.1 s | | the headlight comes on part by part, flares up, and the next car grows out of it into a white flash | `glow` with `hold` and `burst`, `emerge`, next shot `fx` `flash` |
| 10.5-17.5 s | | | details, 0.4-0.5 s each, only ramps and blur; near the end one zoom onto the rim and back: `cam` zoom 2 on an `arch` with `dark` |

## 2. Speed graph and blur

Made by `bake_shots.py` for every shot, without being asked. The graphs come from the user's **BMW graph reel** (24 Dec 2026, 98.6 BPM), which shows the time-remap
curve of every shot under the picture. The curves were read off with their handles, and the picture was measured against them: on the there-and-back
curves, frames at the same height of the curve show the same picture, nearly always within two frames. Most shots are one beat long, cut within 0.06 s of the beat.

Time runs left to right, the place in the footage upwards. Steep = fast, flat = standing still. Handles are fractions of the curve's own box.

| Graph | What it looks like | Keys and handles | Use |
|---|---|---|---|
| `arch-a` | rushes in, turns in the middle, comes back three quarters of the way | (0,0) (.50,1) (1,.245); flat handles at the top reach .93 and .80 of the way to the neighbours; hardly any handle at the ends | the reel's basic shot |
| `arch-b` | the same, mirrored | (0,.245) (.50,1) (1,0) | after an `arch-a` |
| `arch` | all the way there and back | (0,0) (.52,1) (1,0) | both cuts must show the same pose |
| `dip` | an arch upside down: back first, then forward | (0,.92) (.50,0) (1,1) | between arches |
| `through` | straight through, fast at both cuts, the middle keeps moving at about half the average | (0,0) out (.08,.52); in (.94,.46) (1,1) | driving, walking, a long pass |
| `soft` | the same, calmer at the cuts | out (.08,.40); in (.94,.58) | in the loud part, between arches |
| `easy` | nearly even | out (.08,.36); in (.89,.67) | shots of half a beat or less |
| `wave` | back, forward, back in one beat | (0,1) (.29,.30) (.58,1) (1,0), flat at the turns | an accent before a hold |
| `launch` | jumps in, hitches back, shoots on, then coasts to a stop | (0,0) (.10,.46) (.22,.27) (.36,.60) (1,1) | shots of two beats or more, the last shot |
| `dolly` | falls back fast, creeps, shoots forward again in the last tenth | (0,0) (.36,1) (.90,1) (1,.10) | the shot that carries `scene3d` words |
| `glide` | arrives fast and coasts to a stop | (0,0) (.40,1) (1,1) | after `carry` and `portal`, whose own movement starts the shot |
| `settle` | the older one: peak at the cut, a quarter after 0.1 s, almost still in the middle | measured over 70 shots in eight other reels | loops, photos, one-way holds |

`through-back`, `soft-back` and `easy-back` play the piece backwards.

**What the planner does by itself** (`--graphs reel`): the reel's order `arch-a, arch-b, arch-a, arch-b, wave, soft, soft-back, arch, dip, arch, through, dip, through-back`,
`launch` on long shots, `easy` on half beats, `arch` for clips with both `swing` and `box`. Read the chosen graph in the sheet's Camera column.

- Look at every clip before planning. **Backwards playback looks wrong on driving cars, turning wheels, walking people, smoke and water**: put `"one_way": true` in those
  clips' entries, and they only get graphs that run forward.
- `"graph": "wave"` in a clip's entry fixes its graph. `--graphs arch-a,through` repeats a list, `--graphs settle` brings the old look back.
- The camera has to move in the clip: an arc round the car or a push past it. The graph only bends movement that is there.
- Don't turn an arch into a rounded speed curve by hand: the handles at the cuts are almost zero, which is what makes the cut hit.
- **Blur is as long as the movement.** What moves 40 px between two frames is smeared 40 px (0.75 to 1.1 times, in six reels). That is twice the
  usual editing default, and it is what makes fast frames look smooth instead of jumpy. The still middle is sharp.

| Option of `plan_edit.py` | Does |
|---|---|
| `--graphs reel` | see above |
| `--fast 600` | how much footage each shot runs through. 400 calmer, 900 wilder. Limited by how much clip there is |
| `--settle 82` | `settle` graph and moves into the cuts: how long the rush lasts, in ms. 60 snappy, 110 soft |

A clip needs about 1 to 1.5 s of steady camera movement for a one-beat shot, about half of that for an arch. If the sheet says a clip is short, use a longer piece.

## 3. Moves into the cuts

`"shots": {"5": {"in": "whip-left", "fx": ["rgb", "bulge"], "strength": 1}}`. `in` moves the end of shot 4 and the start of shot 5 as one move.

| `in` | Feels like | Use |
|---|---|---|
| `push`, `pull` | a soft zoom carried across the cut | default between shots that run forward |
| `zoom` | a hard zoom through the cut | into a hold, into the drop |
| `whip-left` ... `whip-down` | the camera is thrown aside | go the way the subject faces or the camera already moves |
| `spin` | a turn through the cut | once or twice in a reel |
| `none` | plain | default for every graph that turns back, and for `swing` and `box` shots. The graph reel has plain cuts there. Give some of these a move as well |

**The shot's own camera:** `"4": {"cam": {"zoom": 1.4, "roll": 10}}` pushes in by 1.4 and leans 10 degrees along the shot's speed graph, so on an `arch` it goes in and comes back.
Below 1 it backs away (0.6 for word shots). In the M5 reel nearly every shot has this on top of the ramp: 1.2 to 1.6 in, or 0.6 to 0.9 out, with a lean on two or three. It is what makes
flat photos and short clips feel like speed-ramped footage. A lean needs a slightly closer picture, which is added by itself.

`fx` at the start of a shot: `flash` on the drop, `rgb` + `bulge` when something lands, `shake` on an impact, `dark` for a light reveal, `glitch`
on a word or a stutter in the song. Not two of the same in a row. No more than three flashes in any second.

Where a move slides the picture past its own edge, the edge is drawn out into speed lines. A car cut off by the frame's edge is drawn out too, so for whips
prefer shots with nothing important there, or film a little wider.

## 4. Words

`python3 scripts/make_text.py plan/plan.json looks.json --draft --sheet text.jpg` shows every word at six moments in seconds. Settle wording,
size and place there; `build.py` renders them.

```json
{"text": "SPK\nEDIZ", "look": "blue3d", "from": "s1+0.15", "to": "e1-0.05", "box": [0.12, 0.10, 0.76, 0.20]}
```

- **Times** are exact by construction: `"s4"` starts with shot 4, `"e4"` ends with it, `"b8.5"` is beat 8.5 in the sheet's Beat column.
- **Place:** `box` = left, top, width, height as shares of the frame; the words fill it. `quad` = four corners, clockwise from top left, to lie on
  a wall, bonnet or bumper; read them off a still. `floor: true` lays the box on the ground. `arc: {"center": [0.42, 0.38], "radius": [0.16, 0.12],
  "height": 0.035, "start": -90}` runs round an oval such as a headlight.
- **`behind: true`** puts them behind the subject. Large, so the subject hides a part and the word still reads: top of the letters free, and at most
  about a third covered. **`track: true`** sticks them to the scene while the camera moves; only in calm stretches.
- **Entrances:** `assemble` `fly` `cascade` `letters` `flicker` `write` `pop` `fade` `none`; exits: `scatter` `fade` `letters` `none`. Each look has the
  one from its reference. `in_time`, `out_time` in seconds.
- **More:** `color`, `accent` for `{word}`, `glow` 0-2, `font` (a file, or Anton, BebasNeue, Montserrat-Black, Cinzel-Black, PermanentMarker, Yellowtail),
  `depth`, `tilt: [x, y, z]` in degrees, `sweep: [1.0]` for a light passing over the letters at that second, `spacing`, `stretch`, `seed` for another tumble.
- **Tamil, English and the rupee sign** mix freely in every look. Letters the chosen font lacks come from Baloo Thambi at matching height, and each Tamil letter keeps its
  signs. Copy the spelling from the user.

**`scene3d`, words standing in the scene** (M5 reel):

```json
{"look": "scene3d", "from": "s1", "to": "e1", "words": ["EVERY", "CUT", {"t": "ON", "at": "b1.5"}, "THE", {"t": "BEAT", "at": "b2.5"}]}
```

- One entry, all its words. Each takes the next of the reel's nine places: behind the subject, left, right, in front, then closer and closer to the camera. Change a word with `x` `y` `w` `h` `near`
  `yaw` `roll` `behind` `face` `side`. Set `at` for each word from the audited hits, so it lands with the voice; without it they are spread evenly.
- Shot: two to four beats, the subject whole, in the middle and about half the width; graph `dolly` in its `clips.json` entry and `"cam": {"zoom": 0.6}`. The words follow the shot's real camera movement, near ones faster.
- Four to seven short words. Behind the subject (the first one) use a wide word: a low or short one disappears. `"side"` in the brand's colour. Follow it with a shot whose `in` is `zoom`.
- With a real song: the words the user gives, or their own slogan. Lyrics only as `style-lyric.md` says.

How many: a title in the first two seconds, one run of neon words, one accent word on the ground or in the scene, a name at the end. That is what the
references carry in 15 to 20 s. One look per run of words, never two words at the same place at once. Leave the top 12% and bottom 20% free of small text;
Instagram covers them. Shortest: 0.13 s for one huge word in a run, 0.6 s for a line to be read. Use the user's words, name or place; song lyrics only as
`style-lyric.md` says.

## 5. Light and neon

| `kind` | What | Main settings |
|---|---|---|
| `outline` | a line of light round the subject | `color` top,bottom; `draw` seconds to run round it; `dim` darkens the rest |
| `backlight` | dark room, coloured light behind the subject | `color`, `dim` |
| `neon` | tubes standing behind the subject, with their light on the ground | `shape`: ring frame triangle bars arrow; `color` left,right; `box` |
| `pillars` | blocks of light with ragged tops shooting up from its top edge, as on the KTM | `color`, `dim`, `height` as a share of the frame (0.23) |

All of them take `shot`, `from`, `to`, `power` 0.5-2, and `pulse` 0-1, the jump on every beat. The subject is cut out automatically, so choose shots in
which it is whole and clear of others. `plan/mattes/s05.jpg` shows the cutout; if a neighbour is in it, give the shot `"region": [left, top, width, height]` in the `shots`
part. Tried on about a dozen car shots, a motorbike and a train: cars come out clean, the spokes and thin parts of a bike only partly. Not tried on houses or people, so look closely there. Where it
fails, put the `neon` words above the subject instead of behind it.

Two or three lit shots in a reel, on the drop and on the hero shots, each a different kind. The rest stays natural, or nothing stands out. Dark or
evening shots carry neon best; on a bright sky raise `dim` to 0.7. One colour pair for the whole reel, taken from the car, the product or the brand.
The first neon word and the first neon light switch on with a buzz, if the SFX folder has a file with "buzz" or "neon" in its name.

## 6. Fire and other elements

`"elements": [{"kind": "fire", "shot": 8, "from": "s8+0.5", "seconds": 0.6, "at": "0.38,0.61;0.62,0.61", "angle": 90, "length": 0.16}]`. Kinds: fire,
sparks, smoke, streaks, dust, ring, and from the M5 reel `energy` (ribbon and lightning on the ground, `at` its centre under the car, `length` 0.3, 0.75 s, `behind`), `slash` (strokes of light
along the side, `angle` that of the body line), `arcs` (coloured haze and sweeping arcs, `"from": "e3-0.45"`, `past_cut`, to lead into a cut) and `curtain` (light columns from above, `length` 0.3, `behind`; dark shots only). From the M4 reel `cracks` (light veins in the ground, `at` where the car stands) and `beam` (a line of light across the ground, pink unless `color` says otherwise). An element ends with its shot; `"past_cut": true` lets it run on over the next one. Read `at` off a still of the
finished shot, for exhausts the middle of the pipes; a hand's width off and the fire hangs in the air. Fire also lights the car and the ground (`shine` 0-2). `effects-vfx.md` says how to make them belong.

## 7. Picture effects and special cuts

`"effects": [...]` in `looks.json`. They are laid over the shots as clips of their own; `plan/effects.jpg` shows six moments of each.

| `kind` | What happens | Settings |
|---|---|---|
| `carry` | the car of the shot before stays in front of shot N, blurred, then drops out | `shot` N, `seconds` 0.6, `tilt`, `scale`, `shift`, `lamps`: its headlights in the old shot's last frame |
| `portal` | the old shot is seen through a gap in the new car; the camera backs out of it | `shot` N, `at` = the headlight, window or grille in shot N, read off a still of it. A gap at least a fifth of the frame wide looks best |
| `portal` on a wheel | the same, then the rim rolls in from the side and fills the gap | `at` = the rim's box, `"rim": true`, `seconds` 0.6, `side`. Needs a close-up of the wheel from the side |
| `rise` | the car of shot N comes up over the old shot and is in place at the cut | `shot` N, `seconds` 0.45, `move`. Follow with a `ripple` |
| `emerge` | the car of shot N grows out of a lamp as lines of light | `shot` N, `at` = the lamp in the old shot's last frame, `seconds` 0.16. Give shot N `"in": "none", "fx": ["flash"]` |
| `drop` | the car falls into its empty place and bounces, a white flash and glowing veins on every hit | `steps` = the hits, `height`, `flash`, `cracks`, `plate` |
| `ripple` | a wave runs through the picture | `at`, `from`, `seconds` 0.45, `power` |
| `glow` | lamps, badges, logos light up in their own shape | `at` one box or several, `times` or `step`, `colors`, `seconds`, `hold`, `burst` |
| `world` | the subject stands somewhere else | `file`: photo or video, or `"night"`; `dim` 0.5. Match the camera height and the direction of the floor |
| `stack` | the lower edge of the car piles up on the half beats | `steps` for exact times, `max` 3, `slice` 0.05. Rear or front seen straight on |
| `drip` | lights run up, the lower edge runs down like paint, and all snaps back | `from`, `seconds` 0.4, `power` |
| `warp` | the room bends like liquid and springs back | `from`, `seconds` 0.6, `power` |

**`drop`:** two and a half beats or more, the whole car on open ground, camera almost still (graph `glide`, `"in": "none"`), no neighbour touching it. The empty place is made up from the floor and
wall around the car. That works in front of something plain; look at the first frame, and if it shows, ask the user for a photo of the place without the car and pass it as `plate`. At most three
flashes in any second, so no `flash` right before or after it.

**`glow`:** boxes tight round each lamp, read off a still. It lights what stands out in the box, so a box full of bodywork glows wrongly.

`world`, `stack`, `drip`, `drop`, `rise`, `emerge` and `carry` need a clean cutout: look at `plan/mattes/`. Several on one shot are worked together in the order written. Give the shot after a `carry`, `portal`, `rise` or `emerge` `"in": "none"` and the graph `glide`.
`world` with a file needs the subject whole and not cut by a neighbour, whose piece would come along; use `region`.
Use only backgrounds the user owns or may use.

**How the M4 reel spends them:** everything in the first ten seconds, one idea a beat, and each hides the cut to the next shot: `drop`, `portal`, `rise`, `ripple`, `glow`, `ripple`, `glow`, `ripple`, sparks, `ripple`, `glow`, `emerge`.
Then seven seconds of plain details. No words. Colour: grey and dark, only lamps, brakes and badges keep theirs.

**How the M5 reel spends them:** the words first, then a different effect on nearly every beat up to the middle, then two seconds of plain ramps. Never two of the same, never two special cuts in a row without a plain half beat between.
For 12 to 15 seconds: one word shot, one `carry` or `portal`, one or two light elements, one `drip` or `warp`, one dark `world` shot, and the rest plain.

## 8. A full example

Ten seconds, nine shots, 100 BPM. Every reel needs its own version: other words, other shots, other colours.

```json
{"shots": {"2": {"in": "whip-left", "fx": ["flash"]}, "3": {"in": "whip-right"}, "4": {"in": "zoom", "fx": ["rgb", "bulge"]},
           "6": {"in": "whip-up"}, "7": {"in": "spin", "fx": ["shake"]}, "8": {"in": "zoom"}},
 "light": [{"kind": "backlight", "shot": 1, "color": "#ff7a14"}, {"kind": "pillars", "shot": 2, "color": "#ff9a1e"},
           {"kind": "neon", "shot": 5, "shape": "ring"}, {"kind": "outline", "shot": 6, "draw": 0.3}],
 "elements": [{"kind": "fire", "shot": 8, "from": "s8+0.55", "seconds": 0.6, "at": "0.376,0.612;0.624,0.612", "angle": 90, "length": 0.16}],
 "text": [{"text": "SPK\nEDIZ", "look": "blue3d", "from": "s1+0.15", "to": "e1-0.05", "box": [0.12, 0.10, 0.76, 0.20]},
          {"text": "CUT", "look": "neon", "from": "b5", "to": "b5.5", "box": [0.06, 0.19, 0.88, 0.36], "behind": true},
          {"text": "BEAT", "look": "neon", "from": "b5.5", "to": "b6.5", "box": [0.06, 0.19, 0.88, 0.36], "behind": true},
          {"text": "SPK", "look": "neonfill", "from": "b7", "to": "e4", "box": [0.12, 0.66, 0.76, 0.15], "floor": true},
          {"text": "EVERY {FRAME}\nON THE BEAT", "look": "solid", "from": "s8+0.1", "to": "e8", "box": [0.12, 0.76, 0.76, 0.09]},
          {"text": "SPK EDIZ", "look": "gold3d", "from": "s9", "to": "e9", "box": [0.12, 0.44, 0.76, 0.12], "sweep": [1.0]}]}
```

A name on black: put a black picture last in `clips.json` as a photo entry, and plan with `--keep-order`.

## 9. Checks

Look at `plan/look.jpg` and play `plan/preview.mp4` before opening the editing app:

- every line of `preview.py`'s yes/NO list is a yes, or a choice you can defend
- each word can be read in the time it has, is spelled right, and doesn't cover a face or number plate that matters
- words behind the subject: no rough edge or glow on the subject's front; the word is still readable
- light: the cutout keeps its shape for the whole shot, mirrors and wheels included
- put a frame of the reference beside the same kind of frame of the edit. If the reference looks richer, something from section 1 is missing
