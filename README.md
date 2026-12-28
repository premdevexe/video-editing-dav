<p align="center">
  <img src="docs/banner.png" alt="Video Editing DAV: beat-synced cinematic reels in DaVinci Resolve or Premiere Pro" width="100%">
</p>

# video-editing-dav

**A Claude skill that edits your reel in DaVinci Resolve or Premiere Pro, on your own computer, cut to the beat.**

Give Claude your clips or photos and a song. It measures the music, plans every cut from it, renders the speed ramps, 3D titles, neon and effects to the exact frame, then assembles, grades and exports the edit using computer use.

**It asks first:** DaVinci Resolve or Premiere Pro? Then it edits in the one you choose.

[What it makes](#what-it-makes) · [How it works](#how-it-works) · [Requirements](#requirements) · [Install](#install) · [Use it](#use-it) · [Run the scripts yourself](#run-the-scripts-yourself) · [Limits](#limits)

## What it makes

| | |
|---|---|
| **Beat-synced cuts** | Tempo, beats, bar starts, drops and the song's real hits are measured before the first cut is placed |
| **Speed ramps** | Time-remap curves with real motion blur, fastest at the cut |
| **Words** | 3D titles, neon words behind the subject, words on the ground or standing in the scene. English, Tamil and ₹ mix freely |
| **Light** | Outlines that draw themselves round the subject, backlight, neon shapes, pillars of light |
| **Elements** | Fire, smoke, sparks, light streaks, dust, shock rings, energy ribbons, beams |
| **Transitions** | Whips, zooms, spins, portals through a headlight or wheel, there-and-back camera swings |
| **Subject work** | Automatic cutouts, subject lock, line-ups that land on the same spot |
| **Sound** | A song audit, plus a basic set of generated whooshes, risers and impacts if you have no SFX |

### Nine reel styles

Claude picks one from your footage, or you can name it.

| You have | Style | Guide |
|---|---|---|
| Ordinary video clips | Speed-ramp reel | [style.md](skills/video-editing-dav/references/style.md) |
| Many similar subjects: cars, houses, plots, products | Line-up reel | [style-lineup.md](skills/video-editing-dav/references/style-lineup.md) |
| Driving or action clips of one subject | VFX action reel | [style-vfx.md](skills/video-editing-dav/references/style-vfx.md) |
| An event, or a big set of clips with a drop | Layered event reel | [style-layered.md](skills/video-editing-dav/references/style-layered.md) |
| Phone clips from travel, streets, trains | Travel ramp reel | [style-travel.md](skills/video-editing-dav/references/style-travel.md) |
| One object from many angles | Object-lock reel | [style-object.md](skills/video-editing-dav/references/style-object.md) |
| Still photos of one subject | Photo motion reel | [style-photo.md](skills/video-editing-dav/references/style-photo.md) |
| Clips that rise or sink past a subject | Floating-subject reel | [style-parallax.md](skills/video-editing-dav/references/style-parallax.md) |
| A song with vocals | Lyric reel, added to any style above | [style-lyric.md](skills/video-editing-dav/references/style-lyric.md) |

## How it works

```mermaid
flowchart LR
    Q{"Resolve or<br/>Premiere?"} --> A["Clips or photos<br/>+ song"]
    A --> B["Audit<br/>the audio"]
    B --> C["Plan cuts<br/>on the beat"]
    C --> D["Choose looks:<br/>words, light, motion"]
    D --> E["Build shots<br/>and layers"]
    E --> F["Assemble and grade<br/>in your app"]
    F --> G["Export"]
    G --> H{"Sync check"}
    H -- "real misses" --> F
    H -- "passes" --> I["Finished reel"]
```

The scripts make everything that must be exact to the frame. Your editing app gets those pieces as separate clips on separate tracks, so you can still change the edit afterwards.

After export, the video is measured against the plan. A good result has a typical miss of 35 ms or less, no unplanned black frames, true peak at or below -1 dB, and no word or light missing.

**Your work stays safe.** Claude makes a new project, and does not edit your existing projects, delete media or overwrite an export unless you ask.

## Requirements

- **One editing app** on Windows or Mac:
  - **DaVinci Resolve.** The free version is enough.
  - **Adobe Premiere Pro.** Needs your own Adobe subscription.
- **Claude desktop app** with Computer use turned on in Settings. Keep the computer awake while it works.
- **Python 3** and **[FFmpeg](https://ffmpeg.org/download.html)**, both available from the command line.
- **Python packages:**

  ```bash
  pip install numpy pillow opencv-python-headless onnxruntime
  ```

- **Disk space:** about 1 GB for a 15-second reel.

The first cutout downloads a 170 MB model once from the [rembg](https://github.com/danielgatis/rembg) project.

## Install

Clone the repository, then copy the skill into your personal Claude Code skills folder.

**Windows (PowerShell)**

```powershell
git clone https://github.com/premdevexe/video-editing-dav.git
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse video-editing-dav\skills\video-editing-dav "$HOME\.claude\skills\"
```

**Mac**

```bash
git clone https://github.com/premdevexe/video-editing-dav.git
mkdir -p ~/.claude/skills
cp -R video-editing-dav/skills/video-editing-dav ~/.claude/skills/
```

Start a new Claude session afterwards so it finds the skill.

> If Git on Windows reports "Filename too long", clone into a short path such as `C:\dev`, or run `git config --global core.longpaths true` first.

## Use it

Ask in your own words. Give the folder, the song, and the words you want on screen. Name the app too, or Claude will ask.

```text
Edit a 15 second reel in Premiere Pro from the clips in D:\shoots\car with song.mp3.
Title: MIDNIGHT RUN. Neon words behind the car on the drop.
```

```text
Turn these photos into a cinematic reel, synced to the beat.
```

```text
Make my clips look like this reference reel: reference.mp4
```

Unless you say otherwise, you get a vertical 1080 × 1920 reel, 15 seconds long, at 60 fps for high-frame-rate clips and 30 fps for the rest.

**Shooting something new?** The best clips have a moving camera and a still subject: one steady move, 1 to 2 seconds, 60 fps. See [What to shoot](skills/video-editing-dav/references/shooting.md).

## Run the scripts yourself

Claude normally runs these for you. To do it by hand, start in `skills/video-editing-dav`. On Windows, use `python` if `python3` isn't found.

```bash
# 1. Measure the song
python3 scripts/audit_audio.py song.mp3 -o audit.json --click click.wav

# 2. Scan the clips
python3 scripts/scan_clips.py clips -o clips.json --sheet sheet.jpg

# 3. Plan the cuts
python3 scripts/make_sfx.py -o sfx
python3 scripts/plan_edit.py audit.json clips.json --fps 60 --length 15 --start 0 --sfx sfx -o plan

# 4. Build shots, light, words, preview and timeline
python3 scripts/build.py plan/plan.json clips.json looks.json --app resolve --song song.mp3 --sfx sfx --folder "C:\Users\me\Videos\job1"

# 5. Check the video you exported
python3 scripts/check_sync.py export.mp4 --audit audit.json --start 0 --plan plan/plan.json --preview plan/preview.mp4
```

For Premiere Pro, use `--app premiere` in step 4. `--folder` is where the contents of the `plan` folder will be when you import the timeline.

| App | Timeline file | Import it with |
|---|---|---|
| DaVinci Resolve | `plan/timeline.fcpxml` | File > Import > Timeline |
| Premiere Pro | `plan/timeline.xml` | File > Import |

Step 4 needs a `looks.json` that you write. A small one:

```json
{
  "shots": { "2": { "in": "whip-left" }, "5": { "in": "zoom", "fx": ["shake"] } },
  "light": [{ "kind": "outline", "shot": 4, "color": "#ffffff,#ff7a1a", "draw": 0.45, "dim": 0.45 }],
  "text": [{ "text": "MIDNIGHT\nRUN", "look": "blue3d", "from": "s1+0.15", "to": "e1-0.05", "box": [0.12, 0.10, 0.76, 0.20] }]
}
```

Every option is in [looks.md](skills/video-editing-dav/references/looks.md).

<details>
<summary><b>All scripts</b></summary>

| Script | What it does |
|---|---|
| `audit_audio.py` | Finds tempo, beats, bars, drops, loudness and problems in a song |
| `scan_clips.py` | Finds each clip's length, frame rate, sharpest moment and camera direction |
| `plan_edit.py` | Turns the audit and the clips into a cut sheet |
| `build.py` | Runs every build step in order and redoes only what changed |
| `bake_shots.py` | Renders finished shots with speed curves and motion blur |
| `make_text.py`, `make_words3d.py` | Make 3D, neon and in-scene words |
| `make_light.py` | Makes outlines, backlight, neon and pillars |
| `make_elements.py` | Makes fire, smoke, sparks, streaks and beams |
| `make_effects.py` | Makes picture effects and special cuts |
| `make_matte.py` | Cuts out the subject |
| `make_shatter.py` | Makes a glass-shatter mask |
| `make_sfx.py` | Generates basic sound effects |
| `photo_to_clip.py` | Turns a photo into a short clip with a moving camera |
| `lock_subject.py` | Holds a moving subject on one spot |
| `make_timeline.py`, `premiere_xml.py` | Write the timeline file for Resolve or Premiere Pro |
| `preview.py` | Joins everything into a quick preview |
| `check_sync.py` | Measures a video's cuts against the beat |
| `motion.py` | Speed curves shared by the other scripts |

</details>

## What's in the repository

```text
.claude-plugin/plugin.json      Plugin name and description
skills/video-editing-dav/
├── SKILL.md                    Instructions Claude follows
├── references/                 Styles, looks, effects, shooting, Resolve and Premiere steps
├── scripts/                    Python tools
└── assets/fonts/               Bundled fonts and their licences
docs/banner.png                 The picture above
LICENSE                         MIT License
```

## Limits

- **Timeline import is not proven inside either app yet.** Both files have been checked against their format's rules, but not opened in Resolve or Premiere Pro. If the import goes wrong, the finished clips can be placed by hand, in order.
- **Cutouts vary.** Cars come out clean. Thin parts such as bike spokes come out only partly. Houses and people have not been tried.
- **Photos have less depth.** The photo tool imitates about 10 degrees of camera movement, so real clips look richer.
- **Building takes time.** Expect about a minute per second of reel on a 2-core machine the first time.
- **Menus move.** Both apps change their menus between versions, so Claude checks the screen as it works.

## Licences

This project is released under the [MIT License](LICENSE).

The bundled fonts are not covered by it. They keep their own open licences, SIL Open Font License 1.1 and Apache License 2.0: see [LICENSES.txt](skills/video-editing-dav/assets/fonts/LICENSES.txt).

Use music and footage you have the right to use.

DaVinci Resolve is a trademark of Blackmagic Design. Premiere Pro is a trademark of Adobe. This project is not affiliated with or endorsed by either company.
