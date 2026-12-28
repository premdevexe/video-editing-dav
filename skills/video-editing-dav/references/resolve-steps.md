# DaVinci Resolve by computer use

For when the user chose Resolve; for Premiere Pro read `premiere-steps.md` instead.

Shortcuts are the Windows defaults; on a Mac use Cmd for Ctrl. If one does nothing, click an empty
part of the timeline to give it focus and retry, then use the menu. If the user remapped keys, use
menus. The checks matter more than the exact menu wording, which changes between versions.

**Contents:** 1 Setup, 2 Import the timeline, 3 Placing the clips by hand, 4 Transitions and effects, 5 Sound, 6 Grade, 7 Export,
8 If the user wants to change speed or words inside Resolve, 9 Problems

**Seen working in an earlier session on the user's laptop** (free version 21.2.2, December 2026): importing with Ctrl+I and typing the full path into
the File name box; selecting a clip in the Media Pool and pressing F12 to put it on a new track above, at the playhead; ProRes 4444 overlays with
transparency made by ffmpeg, the same kind this skill makes. Importing a timeline file has not been tried there yet.

## 1. Setup

1. Copy the build to the laptop as one folder, for example `C:\Users\me\Videos\job1`, with `shots`, `layers`, `timeline.fcpxml`, the song and the
   SFX in it. It must be the folder given to `build.py` as `--folder`. If the path has to change, run `make_timeline.py` again rather than editing the file.
   Check free disk space first; a 15 s reel needs about 1 GB with room to export. Words and light are large files, about 25 MB per second of reel: if they were made
   somewhere else and sent over, compare the file sizes before going on.
2. Open Resolve. Note the version and whether it is free or Studio (Help/About). Don't install updates.
3. Project Manager > New Project > `<name>_dav_v1`.
4. **Before importing anything**, File > Project Settings > Master Settings: resolution 1080 x 1920
   (Custom), timeline frame rate from the plan, playback frame rate the same. The frame rate locks
   once media is on a timeline, so read the values back in a screenshot.
5. If a dialog offers to change the project frame rate at any point, choose **Don't Change**.

**Going to an exact frame:** click the timecode at the top right of the timeline viewer, type the
eight digits, press Enter, and read it back. Left/Right moves one frame.

## 2. Import the timeline

One file (Final Cut Pro X XML) places every shot, word, light, element, the song and the SFX. Everything in it runs at 100% speed with nothing to convert:
speed graphs, blur and moves are already in the shots. Resolve's manual lists alpha channels in ProRes 4444 as supported for this kind of
file. The file has been checked against the format's own rules and by rebuilding the edit from it, but not inside Resolve, so verify before building on it.

1. File > Import > Timeline, choose `timeline.fcpxml`. In the dialog: keep the project's settings, import source clips into the Media Pool. If it can't find
   clips, point it to the folder.
2. **Check before trusting it:**
   - as many clips on V1 as the sheet has shots, as many above as `build.py` said, nothing Media Offline
   - cuts 1, 2, 3, one in the middle and the last sit on the sheet's timecodes
   - three moments beside `look.jpg`: the title, the words behind the subject, a lit shot
   - play the first five seconds: the song starts at the right place
3. Fix only what is wrong:

| Wrong | Do |
|---|---|
| Dark or bright fringe round words and glow | Select the clips from `layers` in the Media Pool, Clip Attributes > Alpha Mode: Straight. If it already says Straight, try Premultiplied and compare |
| Words appear on a black picture | The same place: Alpha Mode is None |
| Pictures too large, small or off centre | Import again without sizing information |
| Song missing or shifted | Place it by hand: A1, 01:00:00:00, in point at the plan's song start |
| Tracks in the wrong order | From the bottom: picture effects, fire light, light, elements behind the subject, words behind the subject and outlines, fire, `carry`, `portal`, `rise` and `emerge`, words in front |
| Cuts in the wrong places, or a crash | Delete that timeline and use section 3 |

## 3. Placing the clips by hand

The shots are finished and exactly as long as they should be, so this is short.

1. Ctrl+I, import all files in `shots`, `layers`, the song and the SFX. New timeline (Ctrl+N), start timecode 01:00:00:00.
2. Sort the bin by name. Click `s01`, Shift+click the last shot, Edit > Append to End of Timeline (Shift+F12). They land in order, without gaps: that is the
   whole cut. Check that the timeline is as long as the sheet says.
3. For each file in `layers`: playhead to its start, select it in the Media Pool, Place on Top (F12). Starts are in `plan.json` under `layers` (`tl_in`, in
   frames); turn them into timecode with the timeline's fps. Go from the lowest track upward: `l` light, `e` elements, `t` words.
4. Song on A1 at the start, in point at the plan's song start. Lock the track.
5. Markers, if wanted: Media Pool > right-click the timeline > Timelines > Import > Timeline Markers from EDL > `markers.edl`.

## 4. Transitions and effects built in Resolve

Only what the scripts don't make: slide-in cutouts, pull-outs through a headlight, natural wipes, shatter, colour looks on part of a picture. Build them after the
rest sits right, one at a time, saving after each. `effects.md` and `effects-vfx.md` have the steps. For a subject cutout, take
`make_matte.py --cutout` rather than drawing a mask.

**From After Effects to Resolve.** Many references are made in After Effects. The same parts here:

| After Effects | Here |
|---|---|
| Time Remap with a graph, motion blur switch | `bake_shots.py` |
| Null controlling layers | the shot's `in` move; or keys on their compound clip |
| Text layer with 3D extrusion, Element 3D | `make_text.py`; or Text3D on the Fusion page, section 8 |
| Saber, Glow, Stroke on a mask | `make_light.py`, `neon` looks |
| Camera tracker with text | `track` or `quad` in `looks.json` |
| Easy Ease (hourglass keys) | Smooth keys with an S-shape in the curve editor |
| Adjustment layer | Adjustment Clip from the Effects panel, above the cut |
| Roto layer | `make_matte.py`; Polygon mask; Magic Mask in Studio |
| S_Shake | `shake` in `looks.json` |
| Exposure | Adjustment Clip, then Gain or Offset keys on the Color page |
| S_Dissolve | Cross Dissolve, or Opacity keys |
| Shatter | `scripts/make_shatter.py` |

A Cross Dissolve needs spare picture on both sides, and the finished shots have none. Use a cut, or build it from the original clips.

**Same move on many clips:** build it once, copy that clip (Ctrl+C), select the others, Edit > Paste Attributes (Alt+V), and tick only
what should carry over. Check the last one, since shorter clips can cut keys off.

## 5. Sound

The import places the SFX: whoosh, riser and impact on their own tracks, loudest point on the marker. By hand, follow the SFX table in the sheet: place each
file at **Clip start**, removing **Trim from head** first if it is above 0.

Set clip levels in the Inspector from `style.md`. Fade every SFX tail and the music's last 10-15
frames. On the Fairlight page, play the loudest part and watch the meters: nothing reaches 0.

## 6. Grade

Color page (Shift+6). Match exposure and white balance shot by shot first, then one light look over everything on an adjustment clip **below** the words and
light, so whites and neon keep their colour. Check skin and paint colours still look real. A darker, slightly cooler picture under neon makes it glow
more than turning the neon up.

## 7. Export

Deliver page (Shift+8): Custom Export, MP4, H.264, 1080 x 1920, timeline frame rate, quality
restricted to about 20000-30000 Kb/s, audio AAC. New filename in the folder the user chose. Set the
range to the edit only (In at 01:00:00:00, Out on the last frame). Add to Render Queue > Render All, wait for the job to say completed, and check the file.

## 8. If the user wants to change speed or words inside Resolve

The finished shots and words are pictures: their graph, text and colour are changed in the plan or `looks.json` and made again, which takes a minute per shot and
stays exact. Offer that first. If they want to work on it by hand:

**Editable speed ramps.** `make_timeline.py ... --live --media "C:\...\Clips" -o live.fcpxml` places the original clips with speed points and zoom keys, to adjust with
Retime Curve (right-click a clip). It carries the same graph, but no motion blur, no moves into the cuts, and no words behind the subject. Resolve turns imported
speed changes into one point per frame, so the curve has many points. Without the import, for one shot: put the clip on empty timeline space, Ctrl+R, add speed points at the
sheet's **Points**, set the sheet's speeds from the small arrow's menu, fast parts first, then smooth the points in Retime Curve. Dragging the curve by hand never matches
the sheet to the frame, so check the length against Final frames.

**Editable 3D words, Fusion page.** On a Fusion Composition clip above the shot:

1. Nodes, left to right: Text3D > Merge3D > Renderer3D > Soft Glow > MediaOut. Camera3D and a Directional or Spot Light also go into Merge3D.
2. Text3D: type the words, choose the font. Under Extrusion raise Extrusion Depth above 0, then Bevel Depth and Bevel Width; the bevel shows only once there is depth.
3. Move the camera back until the words fit. Renderer3D: Lighting > Enable Lighting; Settings tab > Motion Blur on, Shutter Angle 360.
4. Animate: keys on the Text3D's rotation, or a Follower modifier on the text for letters one after another.
5. Behind the subject: put the `make_matte.py --cutout` clip on the track above.

This needs many clicks and looks plainer than `blue3d` or `gold3d`; use it when the user must be able to retype the words.

## 9. Problems

| Seen | Do |
|---|---|
| Typing does nothing | Focus is in another panel; click empty timeline space |
| Everything drifts off the beat | Project frame rate isn't the plan's; start a new project with the right one |
| Playback stutters | Playback menu > Timeline Proxy Resolution > Half or Quarter, or render cache Smart; judge timing from an export |
| Clip shows Media Offline | File is still in a cloud folder, moved, or not fully copied; check its size against the original |
| "Studio" prompt or watermark | Cancel, use the free route above, tell the user |
| Dialog not covered here | Read it. Cancel if it deletes, overwrites, updates or pays; otherwise choose what keeps the project as is |
| Resolve stops responding | Wait 60 s and look again before reopening; the project is saved after each step |
