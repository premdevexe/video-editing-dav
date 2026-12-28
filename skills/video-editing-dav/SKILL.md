---
name: video-editing-dav
description: Edits videos in DaVinci Resolve or Adobe Premiere Pro on the user's own laptop with computer use. Asks first which of the two to use, then edits in that app, cutting to an audited music track in a beat-synced cinematic style. Makes exact speed ramps with real motion blur, 3D titles, neon words behind the subject, neon and glow backgrounds, light outlines, fire, smoke and sparks, whips, zooms and there-and-back camera swings, masking and cutouts, cut on action, subject lock, line-ups, lyric text and SFX, from video clips or still photos. Use whenever the user wants a reel, car, product, property or cinematic video edited, says "edit this video", "speed ramp", "3D text", "neon", "motion blur", "masking", "beat sync", "VFX", "edit it like this video", "edit in DaVinci Resolve", "edit in Premiere Pro", or gives clips or photos plus a song or a reference reel, even if they do not name this skill.
---

# Video editing in DaVinci Resolve or Premiere Pro

The user supplies clips or photos and a song (or a reference reel). You audit the audio, plan every cut from it, have the scripts make the
moving parts to the exact frame, then assemble, grade and export in the app they chose, on their laptop with computer use. Reply in the language they
write in.

**ask the app > audio audit > plan > looks > build > edit in that app > measured check.** The music decides where cuts go, so a cut placed before the audit is a guess.
Clicking can't place a speed graph, a neon word or a cutout to the frame, so the scripts do that and clicks are kept for what only the app can do.

## Hard requirements

- **Ask which app before anything else**, and wait for the answer: step 0.
- **The app they chose does the edit.** The scripts measure, plan, and make the pieces: finished shots, words and light as clips with transparency.
  The app gets them as separate clips on separate tracks and does the assembly, grade, sound and export. Never hand over `preview.mp4` as the edit. If
  the app is missing or can't be reached, stop, say what is missing, never switch to the other one without asking, and still give the pieces, the timeline file and the cut sheet.
- **Computer use drives it.** Read the `computer-use` skill first when it is listed, and follow its access flow. With no
  computer-use tools and no way to enable them, tell the user: open the Claude desktop app on the laptop, turn on
  Computer use in Settings, keep the laptop awake, then retry.
- **Nothing gets skipped silently.** The user judges the result against the reference. Words, neon, light, moves, blur and sound are part of the
  edit, not extras; `preview.py` lists which of them are there. Leave one out only for a reason you tell the user.
- **Keep their work safe.** Make a new project (`<name>_dav_v1`); never edit an existing project, delete media or
  overwrite an export unless they ask. Don't install or buy software, start a
  trial, sign in, or post the video.

## Step 0: Ask which app

Before collecting, auditing or planning, ask one short question and wait for the answer, with a question card if there is one:

> Which app should I edit this in: **DaVinci Resolve** or **Premiere Pro**?

- If their laptop is connected, look first which of the two is installed and say so in the question. Still ask: installed doesn't mean preferred.
- Skip the question only if they named the app for this edit. An app from an earlier job, or this skill's name, doesn't count.
- **Neither installed:** say so, and suggest Resolve, whose free version is enough. They install it themselves.
- **Another app** (CapCut, Final Cut, After Effects): say this skill edits only in these two, and offer them.

From here on "the app" is the one they chose. It decides three things; the rest is the same for both:

| | DaVinci Resolve | Premiere Pro |
|---|---|---|
| Build with | `--app resolve` | `--app premiere` |
| Timeline file | `timeline.fcpxml` | `timeline.xml`, with the sound in `audio` |
| Read before the first click | `references/resolve-steps.md` | `references/premiere-steps.md` |

If they change their mind after the build, run `build.py` again with the other `--app`: the finished shots, words and light are used again.

## Step 1: Collect

Needed: the clips or photos folder, the audio, the words for the title and the ending, and where it will be posted. Look for them before asking. Ask one
message at most, only for what is truly missing. Defaults: 9:16, 1080x1920, 60 fps if most clips are 50 fps or more, otherwise 30; length 15 s; the
user's brand name as title and ending.

- **Song given:** audit the song.
- **Only a reference reel given:** audit the reel's audio, and tell the user it has the creator's SFX baked in, so the
  clean song is better. Read its rhythm with `check_sync.py`.
- **Talking or voice-over video:** speech decides the cuts, not beats. Cut the talking clips on sentence ends in the app itself, at 100% speed with their
  sound. The finished shots `build.py` makes are silent and ramped, so use them only for b-roll between.

Run the scripts wherever the files are readable: in a shell on the laptop if there is one, else on copies brought into the
workspace. Needs `ffmpeg`, `numpy`, `pillow`, `opencv-python-headless`, and `onnxruntime` for cutouts.

**Pick the style:**

| Source | Style | Read |
|---|---|---|
| Video clips, nothing special | Speed-ramp reel | `references/style.md` |
| Many similar subjects: a row of cars, houses, plots, products, people | Line-up reel | `references/style-lineup.md` |
| Driving or action clips of one subject, and they want fire, smoke, glow | VFX action reel | `references/style-vfx.md` |
| An event or a big set of clips, with a build-up, a quiet moment and a drop | Layered event reel | `references/style-layered.md` |
| Phone clips from travel, streets, trains, people | Travel ramp reel | `references/style-travel.md` |
| One small or ordinary object, many angles | Object-lock reel | `references/style-object.md` |
| Still photos of one subject with strong parts (car, watch, phone) | Photo motion reel | `references/style-photo.md` |
| Clips where the camera rises or sinks past a subject, or photos with open background | Floating-subject reel | `references/style-parallax.md` |
| A song with vocals, and the words should appear | Lyric reel (adds to any style above) | `references/style-lyric.md` |

If their clips can't give the look they want, say what is missing and send them the matching part of `references/shooting.md`; most of these
styles need short clips in which the camera moves round a subject. **Only photos?** `photo_to_clip.py` turns each into a clip in which the camera
travels round the subject:

```bash
python3 scripts/photo_to_clip.py photos/*.jpg -o clips
```

If the user names a look or a reference, that wins over the table. When two fit equally well, say which you chose in one line and go on.

## Step 2: Audit the audio

```bash
python3 scripts/audit_audio.py SONG -o audit.json --click click.wav
```

It reports BPM, every beat, the song's real hits, bar starts, low/mid/high sections, drops, loudness and problems. Then
judge it; don't just pass it on:

1. **Is the grid right?** Confidence under 0.2, or a BPM that is half or double what the song feels like, needs a check.
   Send `click.wav` and ask if the ticks sit on the beat. Rerun with `--bpm N` if not. When confidence is good, carry on
   without asking.
2. **Which part of the song?** Choose the window whose drop lands about 20-40% into the edit, so there is a build-up and
   enough video after it. Start on a bar start. That is `--start`.
3. **Fix each issue listed**: silence at the start, clipping, high true peak, tempo drift.

Tell the user in two or three lines: BPM, where the drop is, which part you will use, any problem.

## Step 3: Scan clips and plan the cuts

```bash
python3 scripts/make_sfx.py -o sfx                    # only if the user has no SFX folder
python3 scripts/scan_clips.py CLIPS_FOLDER -o clips.json --sheet sheet.jpg
python3 scripts/plan_edit.py audit.json clips.json --fps 60 --length 15 --start 0 --sfx sfx -o plan
```

Look at `sheet.jpg`. The scanner knows sharpness and movement but not meaning, so correct what it can't see: drop bad or
duplicate clips, put the strongest shot first and the hero shot on the drop, end on a clean full view. Reorder `clips.json`
and rerun with `--keep-order`, and change a clip's `hero` time if a better moment is visible.

**Rhythm.** Take it from the style file, or from the reference if there is one:

| Option | Cuts |
|---|---|
| `--pattern 1.5,.5,.5,.5,1` | repeats these shot lengths, in beats. `check_sync.py REFERENCE` prints a reel's own pattern, ready to paste. `--pattern-from SECONDS` sets where in the song it begins. A list as long as the edit sets every shot by itself |
| `--style smooth` | one move per beat; the default when every file is a photo |
| `--style standard` | one per beat, half-beat pairs on drops; the default otherwise |
| `--style calm` / `hard` | about every 2 beats / many half beats |
| `--style hits` | on the song's own attacks, on or off the beat. `--hit-min` 0.4 gives more cuts, 0.7 fewer |
| add `--loop` / `--finale` | repeats without a visible join / rapid montage and a long closing shot |

Give the title shot and the neon-word shot two to four beats; words need time.

**Speed graphs.** Each shot gets a time-remap curve from the user's graph reel by itself; the sheet's Camera column names it. `--graphs` changes the choice.

**Facts only you can see.** Look at the clips, add these to their entries in `clips.json`, and rerun:

| Add | When |
|---|---|
| `"swing": [pose, turn]` | The camera moves round or over a subject that stays put. The two times, in seconds, where the subject is straight on and where the view has turned furthest. The shot then plays there and back, so both cuts show the same pose. Clips from `photo_to_clip.py`: `[0.02, 1.15]` |
| `"box": [left, top, width, height]` | The same kind of subject appears in several shots and must land on the same spot. Fractions of the picture, measured to the same points every time, such as tyre to tyre and roof to ground. Draw the boxes on a preview to check them; a sloppy box shows up as a jump. `--anchor 0.5,0.55,0.6` sets where it lands: centre x, centre y, width |
| `"box"`, then run `python3 scripts/lock_subject.py clips.json --preview lock.jpg` | Handheld or moving clips whose subject should hang still while the world moves. Look at the preview: the subject must not wander |
| `"one_way": true` | Something in the clip must not run backwards: a driving car, turning wheels, walking people, smoke, water. The graph reel's there-and-back curves are then left out for it |
| `"graph": "launch"` | This clip should get one particular speed graph. Names and shapes: `references/looks.md`, section 2 |
| `"cutout": true` | The subject should arrive before its background. The sheet lists when it enters, lands and gets its background |

`plan.md` is the cut sheet, with the beat number of every shot. In most of the ten reels measured for this skill, cuts fell between the hit itself and
30 ms before it: early is fine, late is not.

## Step 4: Choose the looks and build

Read `references/looks.md` now, every time. It lists the words, light and motion found in each of the user's references, and how to ask for them. Then
write `looks.json` with five parts: `shots` (moves into the cuts, the shot's own camera, hits), `effects` (special cuts and picture effects), `light`, `elements`, `text`. Go through the reference, or the closest one in that
list, moment by moment, and give each moment its counterpart. Without a reference, a 15 s reel wants at least: a 3D title in the first two seconds, one run of
neon words behind the subject, two or three lit shots with the drop among them, strong moves into about half the cuts, and a name at the end.

```bash
python3 scripts/make_text.py plan/plan.json looks.json --draft --sheet text.jpg      # seconds: settle the words first
python3 scripts/build.py plan/plan.json clips.json looks.json --app resolve --song SONG --sfx sfx --folder "C:\Users\me\Videos\job1"
```

`build.py` makes the shots, cutouts, light, elements and words, then `plan/preview.mp4`, `plan/look.jpg` and the timeline file. Give `--app` the app they chose. `--folder` is where
the `plan` folder's contents, the song and the SFX will lie on the laptop. It takes minutes, so run it in the background and don't let the shell's time limit
cut it off. After a change, run it again: only what changed is made anew.

Look at `look.jpg` and at frames of the preview yourself, go through the checks at the end of `looks.md`, and correct. Then show the user the preview and say
that it is the plan in motion, before grade and final sound. If they said not to stop, go on.

For transitions the scripts don't make (slide-in cutouts, pulling out through a headlight, natural wipes), read `references/effects.md` and build them in
the app on top. `references/effects-vfx.md` has chrome, new worlds and how to make fire belong.

## Step 5: Assemble in the app

Read `references/resolve-steps.md` or `references/premiere-steps.md` before the first click. In short:

1. Copy `shots`, `layers`, the timeline file and the sound to the folder on the laptop: for Resolve the song and the SFX, for Premiere the `audio` folder.
2. New project, then import the timeline: File > Import > Timeline in Resolve, after the project settings; File > Import in Premiere. Every clip, word and light lands on its frame.
3. Check it against the sheet and `look.jpg`. If the import is wrong after one retry, place the clips by hand; they already have the right length, so
   appending them in order is the whole cut.
4. Transitions by hand if any, SFX levels, grade. Save after every step.

Work from what is on screen. Both apps move menus between versions, so take a screenshot after every action that changes
the timeline and confirm it did what you meant before the next one. Prefer typed timecodes and menu values to dragging: a
drag is rarely frame-accurate. If the same action fails twice, undo, and use the other route listed in the reference.

## Step 6: Export and check

Export H.264 MP4 at the timeline's size and fps to a new file, then:

```bash
python3 scripts/check_sync.py EXPORT.mp4 --audit audit.json --start START --plan plan/plan.json --preview plan/preview.mp4
```

Good means: no part differs from the preview (a missing word or light is named with its time), typical miss 35 ms or less, no black frames that weren't
planned, true peak at or below -1 dB. The script flags shots that are off; look at each one. Fix real misses and export again. Also look at the frames
around every transition yourself.

Finish with the file, one line on what was made, and anything not done. Say plainly if a step was skipped or replaced.

**When the user says the result isn't what they expected,** ask for the export or find it, put its frames beside the reference's at the same kind of moment,
and name the difference (missing words, weak light, wrong speed graph) before changing anything.

## When the user gives a new reference to learn from

Measure it before describing it:

1. `audit_audio.py` and `check_sync.py` on it (with `--crop` if the edit sits in a panel). The second prints the shot lengths in
   beats and the repeating pattern.
2. Pull strips of about 10 consecutive frames across every motion burst and look at them. Contact sheets a quarter second
   apart miss what happens inside a transition.
3. **List every word and every light in it**: what it says, look, colour, share of the frame, in front of or behind the subject, stuck to the scene or
   the screen, first and last frame, how it comes and goes. Match each to a look in `looks.md`; what has no match is the part worth adding.
4. Compare the first, middle and last frame of a few shots. If the *view* of the subject changes, it is moving footage, maybe
   played there and back; if only size and position change, it is a photo. This decides what the user has to shoot.
5. Work out: which effect sits on which beat, where the drop and reveal fall, how it ends.

**If the reference shows an editing timeline, read that first**; it says how an effect was made, where the picture only
shows the result. Crop the panel at full resolution, enlarge it 2x and brighten it, at several times because panels scroll.
Find the time scale from the playhead: its distance from the timeline start divided by the video time at that frame,
checked at two moments. Then note layer names, bar starts and ends, and key positions, and compare each with the picture at
that time. Say which facts were read and which were judged by eye. The creator's app may be another one; section 4 of `resolve-steps.md` or
`premiere-steps.md` has the translation.

If it matches an existing style, use that. If it is new, use what you measured for this edit and offer to add it to the skill
as its own style file.
