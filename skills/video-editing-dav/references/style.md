# Speed-ramp reel, measured from the user's first reference

A 14.7 s Porsche showroom edit made in DaVinci Resolve, 60 fps, shown inside a panel beside the
creator's curves and timeline. The numbers below come from the edit panel only.

| What | Measured |
|---|---|
| Tempo | 98.6 BPM, one beat = 0.61 s |
| Rhythm | about one new shot or camera move per beat; 28 motion bursts in 14.7 s |
| Sync | 21 of 23 beats have a burst within 80 ms; typical miss about 14 ms |
| Speed contrast | the fast parts move about 5x as much as the slow parts |
| Half-beat cuts | in short groups only (around 1.25-1.9 s, 3.7-4.3 s, 13.4-14.0 s) |
| Mix | -14.1 LUFS, true peak -4.5 dB, SFX over continuous music |

Copy the method, not the footage, logos or on-screen panels. The panel layout with the "KEYFRAMES"
and "SPEEDRAMP" labels is the creator showing their work; build one only if the user asks.

## What makes it feel good

**The ramp hides the cut.** Motion peaks exactly on the beat, where the cut is. Each shot arrives
fast, relaxes for the middle of the beat so the viewer can see the car, then speeds into the next
cut. Fast at both sides of a cut makes two shots feel like one camera move. So a slow start or slow
end next to a cut breaks the style even when the cut is on the beat.

**Speed and transform work together.** On top of the speed ramp the creator moves Zoom, Rotation and Position, almost all of it in the
last and first 5 frames at the cut, and in the same direction on both sides of it. That is what `in` does in `looks.json`: `push` and `pull` by
themselves, `zoom`, `whip` and `spin` where you ask for them.

**Blur belongs to the fast frames only.** The slow middle is sharp. The exact speed graphs, read off the creator's own curves, and the blur length are in
`looks.md`, section 2, and every shot gets them without asking.

**It isn't only cuts.** This reference has no words, but the user's others do, and a reel without a title, neon or any light effect has come back as "not
what I expected". Add them from `looks.md` unless the user wants it plain.

## Transitions, in the order to reach for them

Use the plain one most of the time. In the reference, special transitions sit on the bigger beats.

1. **Ramp cut** (default). Matching camera direction, `push` or `pull`, blur at the cut.
2. **Slide-in cutout.** The next car, masked out, slides over the current shot for 16-20 frames, then
   its real background arrives on the beat. Used three times or so.
3. **Pop-out.** The next car grows out of a wheel or headlight, sometimes spinning upright. Twice.
4. **Pull out through the object.** The current shot shrinks into the next car's headlight. Once.
5. **Cut on action and match cut.** Movement or shape carries across the cut.
6. **RGB split and lens bulge.** `fx: ["rgb", "bulge"]`, right after a hard beat, usually as a
   cutout lands. About three times.
7. **Flying objects.** Cut-out badges scatter on the drop. Once or twice.
8. **Light reveal.** Down to near-black with one subject lit, then full exposure on the beat. `backlight` on the shot before, or `dark`. Once.

1, 6 and 8 come from `looks.json`; 2, 3, 4 and 7 are built in the editing app with `effects.md`.

Two special transitions in a row cancel each other out; put a plain ramp cut between them.

## Sound

The creator stacks these under the music, each on its own track:

- **Whoosh** on ramp cuts, loudest point on the cut. Vary two or three files.
- **Riser** that ends exactly on the drop.
- **Impact** starting on the drop or on a big transition.
- **Small foley** (burn, tick, wind) on special transitions.

Starting levels, then judge by ear and meter: music -6 dB, whoosh 10-14 dB under the music, impact
4-8 dB under, riser rising to just under it. An SFX heard as a separate event is too loud. Final
mix about -14 LUFS with true peak at or below -1 dB.

## Grade

Neutral, slightly cool room, deep but not crushed blacks, one or two strong paint colours, clean
whites. Match exposure between neighbouring shots first; a jump in brightness reads as a bad cut.
