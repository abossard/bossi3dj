# Robot Clips in vork (#33, step 2b)

Renders package Clips from `robot/build/gltf/` (step 2a) with vork 0.6.3 into `robot/package/v1`, in the format of `robot/CONTRACTS.md`. No Blender. Brief: `docs/port/briefs/robot-vork-render-deep.md`.

```
uv pip install --python .venv/bin/python ~/.local/lib/vork/python          # once: the vork SDK
nice -n 5 .venv/bin/python -m robot.vork.render_clips CLIP_ID ... [--idle-seam] [--force]
.venv/bin/python -m unittest discover robot/vork/tests
.venv/bin/python robot/build/review/vork_projection.py CLIP_ID ...
.venv/bin/python robot/build/review/vork_sheets.py CLIP_ID ...              # sheets for the shot-reviewer
```

A Clip complete at `high` (`clip_complete.py` passes and `quality/<clip>` says `high`) is skipped. Per Clip: copy its Clip Data from `robot/build/probe/gltf/pkg/clip_data/`, render float EXR (colour, depth, shadow_catcher) to `robot/build/probe/vork/exr/<clip>/`, encode the three Passes, check, write the quality marker; at the end the Manifest's `quality` fields (only those). Timings go to `robot/build/probe/vork/timings.json`.

## Files

| File | Does |
|---|---|
| `scene_builder.py` | one scene per Clip: `android.glb` with the Move's animation, the Angle's camera from `cameras.json`, OpenPBR materials by glTF material name, a sculpted visor ribbon on the head track, the shared Robot A light rig, a 28 m shadow catcher floor |
| `encode.py` | EXR to Passes: unpremultiply, haze on the Android's pixels, AgX view, dithered 8-bit, qtrle beauty; Shadow Pass from shadow_catcher; Depth Pass |
| `magic_composite.py` | a NumPy copy of what `robot.magic` draws (Blend Multiply, Mask with Use Alpha, Transparency, the effect chain), for checks and sheets |
| `render_clips.py` | the resumable driver |
| `cal_probe.py`, `wedges.py` | calibration probes and look, quality, shutter and DoF wedges (outputs in `robot/build/probe/vork/`) |
| `textures.py`, `textures/` | small generated roughness and albedo maps |

## Calibration (`cal_probe.py`)

- vork's depth channel is planar camera Z (0.8 mm off planar, 230 mm off ray distance at 3 m). Background 1e10.
- shadow_catcher is a light ratio, 1 = unshadowed, exactly 1 on empty background; the encoder snaps values above 0.995 to 1.
- Shadow Pass polarity: Magic's Blend Mode 3 is a plain multiply, so the Pass must be 1 where there is no shadow. The contract said 0 = no shadow (the Blender encoder wrote coverage); it now says 1 = no shadow (`robot/CONTRACTS.md`). Old Blender Clips keep coverage until re-rendered.
- Magic's `Mask` with Use Alpha on beauty over itself squares colour and alpha; the composite copy does the same, and the sheets show it.

## Choices, with numbers

| Setting | Value | Why |
|---|---|---|
| Profile | `std/path`, 64 samples, OIDN, seed 42 | `std/final` gives the same numbers at the same samples (convergence MAD 2.13/255 at 64 against a 256-sample reference, 2.63 at 32, 1.81 at 128); 8.9 s per anchor frame, 17 s at 128 |
| Shutter | 0.20 frame, centred | Hits stay on the point at 0.0 to 0.35; seam MAD on frame 115 grows from 0.18 (0.0) to 1.35 (0.25) |
| Depth of field | off | at 32 and 35 mm and 3.7 m, f/2.8 blurs 0.54 px: invisible |
| Haze | Beer-Lambert, sigma 0.01 per m from 2.5 m, amber in-scatter, on the Android's pixels only | beauty keeps alpha 0 exact off the Android |
| Light rig | key 1200, amber rim 1500, cyan rim 580, floor bounce 180, overhead 440, dark warm world | drop grade clips 1.0 to 2.0 % of pixels, lit metal p5 23 to 26/255 |

## Measured on `mocap_uppercut_jab` (2026-12-02)

- Render 8.2 s per frame (front) and 10.0 s (side), encode 1.4 to 1.5 s per frame, 11.5 s per frame wall on an Apple M1 Max with other work on the GPU; 232 frames in about 45 min. Beauty 42.7 and 22.3 MB, shadow 4.7 and 5.5 MB, depth 9.1 and 7.0 MB.
- Package: validator ok (84 Clips), `robot.magic` byte-identical, `magicproj check` 0 errors 0 warnings, qtrle argb and ProRes 422 / 422 HQ at 1920x1080, 30 fps, 116 frames.
- Seams against `idle_guard` frame 0: MAD on the Android 0.02 (frame 0) and 1.1 to 1.2 (frame 115, motion blur of the last step), bar 2.
- Projection: 0 of 580 points off the Android on either Angle (alpha above 0.5 within 3 px). Depth surface minus point: head 9 cm (the point is the head centre), right hand 2 cm, feet 1 cm; left hand up to 42 cm where the guard hides it.
- Temporal: a still limb changes 2.10/255 per frame at 64 samples and 2.07 at 128: samples do not move it, so it is the capture's micro-motion (breathing, sway), not noise. The brief's 1.5 bar does not separate the two.

## Not done yet for Robot A

- Dark floor with reflections: the floor is a matte shadow catcher; the Android's reflection is in no Pass. Options: a reflection Pass (contract change), or reflections in the Backdrop plates.
- Volumetric dust and light shafts outside the Android, the opponent's scale through haze: belong in new Backdrop plates (the current plates are Blender renders of other looks).
- Bloom: none in render; Magic's drop tier adds its own.
- Exchanges: the giant needs the 61 mm vertex error fixed (`robot/build/gltf/NOTES.md`) and a duel light rig.

## Makefile (proposed)

```
venv:
	uv venv .venv
	uv pip install --python .venv/bin/python numpy pillow ~/.local/lib/vork/python

robot-vork:   # CLIPS="a__front a__side"
	nice -n 5 .venv/bin/python -m robot.vork.render_clips $(CLIPS)
```
