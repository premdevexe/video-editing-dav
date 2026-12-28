# Premiere Pro by computer use

For when the user chose Premiere Pro (just "Premiere" in newer versions). Shortcuts are the Windows defaults; on a Mac use Cmd for Ctrl and Option for Alt.
If one does nothing, click the panel it belongs to and retry, then use the menu. The checks matter more than the exact menu wording, which changes between versions.

**Contents:** 1 Setup, 2 Import the timeline, 3 Placing the clips by hand, 4 Transitions and effects, 5 Sound, 6 Grade, 7 Export,
8 If the user wants to change speed or words inside Premiere, 9 Problems

**Not yet seen working:** the timeline file follows the format's published rules and was checked by reading the edit back from it, but it has not been opened in
Premiere itself. Do the checks in section 2 every time, and tell the user if something had to be placed by hand.

## 1. Setup

1. Build with `build.py ... --app premiere`. Copy the `plan` folder's `shots`, `layers`, `audio` and `timeline.xml` into one folder on the laptop, for example
   `C:\Users\me\Videos\job1`. It must be the folder given as `--folder`. If the path has to change, run `make_timeline.py --app premiere` again rather than editing the file.
   Check free disk space first; a 15 s reel needs about 1 GB with room to export.
2. Open Premiere. Note the version (Help > About). Don't update, sign in, or start a trial or subscription; if it asks for one of these, stop and tell the user.
3. File > New > Project, name `<name>_dav_v1`, in the job folder. Skip any import page: the timeline file brings everything.

If a connector for Premiere is already installed and working in this session, it may do the steps below instead of clicks. Don't install one yourself: those made by
other people are third-party code, so name it and let the user decide.

**Going to an exact frame:** click the blue timecode at the top left of the Timeline panel, type it, press Enter, and read it back. Left/Right moves one frame.

## 2. Import the timeline

`timeline.xml` (Final Cut Pro 7 XML) places every shot, word, light, element, the song and the SFX. Premiere can't open the `.fcpxml` made for Resolve. Everything
in it runs at 100% speed: speed graphs, blur and moves are already in the shots.

1. File > Import (Ctrl+I), choose `timeline.xml`. If files are reported missing, Locate one in the job folder; the others follow.
2. Double-click the sequence `beat_cuts` in the Project panel.
3. **Check before trusting it:**
   - Sequence > Sequence Settings: the plan's size and frame rate, square pixels, no fields
   - as many clips on V1 as the sheet has shots, as many above as `build.py` said, nothing offline
   - cuts 1, 2, 3, one in the middle and the last sit on the sheet's timecodes
   - three moments beside `look.jpg`: the title, the words behind the subject, a lit shot
   - play the first five seconds: the song starts at the right place, on both sides
4. Fix only what is wrong:

| Wrong | Do |
|---|---|
| Words appear on a black picture | Select the file in the Project panel, Clip > Modify > Interpret Footage: Ignore Alpha Channel must be off |
| Dark or bright fringe round words and glow | The same dialog: choose straight alpha if it is offered, and compare |
| Pictures too large or small | Select the clips, Effect Controls > Motion: Scale 100, position in the centre |
| Song silent on one side, or missing | Delete it from its tracks, drag `audio/song.wav` to A1. Trim its head to the plan's song start, cut off the end |
| Tracks in the wrong order | From the bottom: picture effects, fire light, light, elements behind the subject, words behind the subject and outlines, fire, `carry`, `portal`, `rise` and `emerge`, words in front |
| Import error, or cuts in the wrong places | Delete that sequence and use section 3 |

The song and SFX lie on two tracks each, left and right. That is how this format carries stereo.

## 3. Placing the clips by hand

The shots are finished and exactly as long as they should be, so this is short.

1. Ctrl+I, import all files in `shots`, `layers` and `audio`.
2. File > New > Sequence (Ctrl+N) > Settings tab: Editing Mode Custom, the plan's frame rate and size, square pixels, no fields.
3. Project panel in list view, sorted by name. Click `s01`, Shift+click the last shot, drag them to the start of V1. They land in order, without gaps: that is
   the whole cut. If a dialog offers to change the sequence settings, keep the existing ones. Check that the sequence is as long as the sheet says.
4. For each file in `layers`: playhead to its start, drag it to the next free track above at the playhead, with Snap on (S). Starts are in `plan.json` under `layers`
   (`tl_in`, in frames). Go from the lowest track upward: `l` light, `e` elements, `t` words.
5. `song.wav` on A1 at the start, in point at the plan's song start. Lock the track.

## 4. Transitions and effects built in Premiere

Only what the scripts don't make: slide-in cutouts, pull-outs through a headlight, natural wipes, shatter, colour looks on part of a picture. Build them after the
rest sits right, one at a time, saving after each. `effects.md` and `effects-vfx.md` give the timing and the look; their steps name Resolve's tools. The same parts here:

| In those steps | In Premiere |
|---|---|
| Inspector: Zoom, Position, Rotation, Opacity | Effect Controls > Motion and Opacity |
| Polygon mask on the Fusion page | The pen under Effect Controls > Opacity: a mask with Feather and Expansion; its Mask Path can be keyed or tracked |
| Smooth keys, S-shape in the curve editor | Right-click the keys > Temporal Interpolation > Ease In / Ease Out, then shape the curve |
| Compound clip | Right-click > Nest |
| Adjustment Clip | Project panel > New Item > Adjustment Layer |
| Freeze Frame | Clip > Video Options > Frame Hold |
| Motion blur on a move | Transform effect: move with it instead of Motion, Use Composition's Shutter Angle off, Shutter Angle 180-360 |
| Black-and-white clip as a mask, such as `make_shatter.py` | Track Matte Key on the shot, matte track chosen, Composite Using Matte Luma, and the mask clip on that track |
| `.cube` look on part of a picture | Lumetri Color > Creative > Look, with a mask on that effect |
| Paste Attributes | The same name (Ctrl+Alt+V) |

For a subject cutout, take `make_matte.py --cutout` rather than drawing a mask. A Cross Dissolve needs spare picture on both sides, and the finished shots have none:
use a cut, or build it from the original clips. Extruded letters and real 3D scenes aren't Premiere's strength, so keep those words from `make_text.py`.

## 5. Sound

The import places the SFX: whoosh, riser and impact on their own tracks, loudest point on the marker. By hand, follow the SFX table in the sheet: place each
file at **Clip start**, removing **Trim from head** first if it is above 0.

Set clip levels from `style.md` with Clip > Audio Options > Audio Gain (G) or the volume line, both sides alike. Fade every SFX tail and the music's last 10-15 frames
with a Constant Power transition at the clip's end. Play the loudest part and watch the Audio Meters: nothing reaches 0.

## 6. Grade

Lumetri Color panel. Match exposure and white balance shot by shot first, then one light look over everything on an adjustment layer **below** the words and light,
so whites and neon keep their colour. If the tracks above V1 leave no room, add one with Sequence > Add Tracks, after Video 1. Check skin and paint colours still look
real. A darker, slightly cooler picture under neon makes it glow more than turning the neon up.

## 7. Export

File > Export > Media (Ctrl+M): H.264, a Match Source preset, then read the values back: 1080 x 1920, the sequence's frame rate, target bitrate about 20-30 Mbps,
audio AAC 48 kHz. New filename in the folder the user chose. Range: Entire Source, which is the edit. Export, wait until it says it is finished, and check the file.

## 8. If the user wants to change speed or words inside Premiere

The finished shots and words are pictures: their graph, text and colour are changed in the plan or `looks.json` and made again, which takes a minute per shot and
stays exact. Offer that first. If they want to work on it by hand:

- **Editable speed ramps.** Put the original clip on the track above. Right-click its fx badge > Time Remapping > Speed. Ctrl+click the line at the sheet's **Points**, drag
  each part to the sheet's speed, fast parts first, then pull the two halves of a key apart for a smooth ramp. Clip > Video Options > Time Interpolation > Optical Flow for
  slow parts. Check the length against Final frames; dragging never matches the sheet to the frame. There is no motion blur in this version.
- **Editable words.** Type tool (T) on the Program Monitor, then Properties or Essential Graphics for font, stroke, fill and shadow. Flat words only. To put them behind the
  subject, place the `make_matte.py --cutout` clip on the track above.

## 9. Problems

| Seen | Do |
|---|---|
| Typing does nothing | Focus is in another panel; click the one you need, its edge turns blue |
| Everything drifts off the beat | The sequence's frame rate isn't the plan's; import again, or make a new sequence with the right one |
| Playback stutters | Program Monitor > playback resolution 1/2 or 1/4, or Sequence > Render In to Out; judge timing from an export |
| Clip shows Media Offline | File is still in a cloud folder, moved, or not fully copied; check its size, then right-click > Link Media |
| Dialog not covered here | Read it. Cancel if it deletes, overwrites, updates or pays; otherwise choose what keeps the project as is |
| Premiere stops responding | Wait 60 s and look again before reopening; save after each step |
