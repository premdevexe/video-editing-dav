# Lyric reel, measured from the Porsche typography reference

20 s, 1080 x 1920, 59.94 fps, 103.7 BPM. First half: the song's words appear in the scene. Second half:
words stop and part transitions take over. Lyrics can be added to any other style.

| What | Measured |
|---|---|
| Beat | 0.58 s |
| Drop | 10.7 s, +8 dB, exactly where the text ends and the second car appears |
| Loudness range | 7.8 LU, so the first half is clearly quieter |
| Speed contrast | about 10x; the text half moves gently |
| Colour | nearly grey (low saturation), white text, red for accent words only |

**How the words behave**

- **One word per syllable group**, appearing as it is sung, not whole lines at once.
- **Text belongs to the scene:** in perspective on the ground, curved round a headlight, on the bumper,
  inside a wheel, behind the car. It moves with the camera.
- **A new look for each line:** bold and condensed, serif with glow, round, neon outline. Within a line,
  one look.
- **Red means emphasis.** One word per line at most. The biggest one gets a single red flash and a car
  popping out of it, as the peak of the first half.
- **The picture is calm while text is on.** Slow moves, one shot for a full line. When the words stop at
  the drop, the masked effects start.
- **Last second:** four quick details, one per half beat.

**Getting the words right**

1. Ask the user for the lyrics of the part they are using, as text. Automatic hearing of sung Tamil or fast
   vocals is unreliable, so treat any transcription as a draft for them to correct.
2. Mark when each word starts: in the editing app, play the song at low speed or scrub with audio on, and press M on
   each syllable using a different marker colour from the cuts. Check by playing back.
3. Words follow the *voice*, cuts follow the *beat*. If a word falls within 80 ms of a cut, move it onto the
   cut.
4. Write a word sheet before building: word, start timecode, end timecode, look, place in the scene. Show it
   to the user, since changing it later is slow.

Write the words into the `text` list of `looks.json` with their times in seconds, one entry per word or line; `looks.md`, section 1, says which look each kind of line had in the
reference (round a lamp: `arc`; on the bumper: `quad` or `track`; behind the car: `behind`; accent on the ground: `neonfill` with `floor`). Check them with `make_text.py --draft`.
For a handwritten, calm lyric video the `lyrics-typo` skill fits better, if it is there. Song words belong
to their writers, and a business account may not be allowed to use a commercial song; mention it once if
the reel is for a business.

**Plan with** one `--pattern` list as long as the edit: shots of 2 to 4 beats up to the drop, of 1 and 0.5 after it, for example `4,2,3,2,1,1,.5,.5,1,1,.5,.5,1`.
