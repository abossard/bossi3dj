# Robot stream hand-over: vork render path, look round 2 next (#33)

State at 29d1d9aa (2026-12-02 evening, branch `integration/presentable`, not pushed). Before: `docs/handover/robot-motion-rebuild.md` (step 1, motion).

## Done

- `robot/build/robot.blend` rebuilt with the new motion (14:44, 7.4 min); `build_robot.py check` passes on 40 Moves. `motion_retarget.py` and `mocap_check.py` deleted.
- Step 2a, glTF (cf205bfd): `robot/build/export_gltf.py` writes `robot/build/gltf/{android.glb, giant.glb, cameras.json}` (glb git-ignored; one 3-min headless Blender run). Parity in `robot/build/gltf/NOTES.md`: points 0.12 mm, Clip Data 0.10 px, GPU silhouette IoU 0.9999. Clip Data of the new motion for every Clip: `robot/build/probe/gltf/pkg/clip_data/` (git-ignored; the driver copies a Clip's file into v1 when it renders it).
- Step 2b, vork render (19edcf2a): `robot/vork/` (see its `NOTES.md`). `mocap_uppercut_jab__front` and `__side` are in `robot/package/v1` at `quality: high`; Manifest `quality: mixed`. Validator ok, `robot.magic` byte-identical and `magicproj check` clean, projection 0 of 580 points off, seams under 2/255. 8.2 to 10.0 s per frame render plus 1.4 encode (std/path 64, shutter 0.20, no DoF).
- `robot/CONTRACTS.md`: the Shadow Pass is 1 = no shadow (Magic's Blend Multiply). Old Blender Clips hold coverage.
- Shot review round 1 (`robot/build/review/rubric-vork-r1.md`, frozen): fail on the look on every shot, beats the old frames; edges, seams, reach pass.

## Found

- `Mask.fs` multiplies by the whole mask pixel, and `robot.magic` masks beauty with itself: Magic shows rgb² and a². This darkened the old Blender Clips too. Round 2 compensates in the encoder (beauty carries √rgb, √a) so `robot.magic` stays unchanged. The cleaner fix, a Mask with the matte pass or none, changes `robot.magic` and needs the user's OK.
- Std/final and std/path give the same numbers at the same samples here. DoF at these lenses is under 0.6 px at f/2.8. Stillness noise 2.1/255 does not drop with samples (capture micro-motion).
- Hard-keyed Exchanges have a 113° forearm turn in one frame (`core_strike`); the giant glb has a 61 mm vertex error on one piece. Both before any Exchange renders.

## Running or next

1. Look round 2, stage A done (29d1d9aa): `encode.compensate_mask_rgba8` writes beauty so that Magic's self-Mask shows the intended straight-over picture (1.0/255 solid, 1.75/255 edges with the 8-bit buffer, tests in `robot/vork/tests/`), `magic_composite.py` models the 8-bit buffer (`fbo_8bit`), `audit_r2.py` holds the primary-source audits (outputs in `robot/build/probe/vork/r2/`). The worker stopped when the GPU locked up at 17:56 (credits 359.3, metaprompt 181.1; not yet in #33). Not done: lookdev (materials, rims, visor, haze), the shadow grain fix, the Hit 87 foot table, the plate proposal, the re-render and sheets.
   Restart: a fresh Copilot worker on `docs/port/briefs/robot-vork-look-r2-deep.md` with this line added to its Where things stand: "Stage A is committed in 29d1d9aa (Mask compensation, audits in robot/build/probe/vork/r2/); continue from the lookdev." and the new GPU rule in its Rules (below). Command:
   `python3 tools/copilot_run.py work docs/port/briefs/robot-vork-look-r2-deep.md 'shell(vork:*)' 'shell(.venv/bin/python:*)' 'shell(ffprobe:*)' 'shell(ffmpeg:*)' 'shell(nice:*)' 'shell(python3 tools/gpu_lock.py:*)'`
   Then `vork_sheets.py` on both Clips (and over the plate proposal) to the `shot-reviewer` with `robot/build/review/rubric-vork-r1.md` unchanged.
2. GPU rule (the user, 2026-12-02): one GPU-heavy job at a time. Every vork render runs as `python3 tools/gpu_lock.py run --owner robot -- <command>`, held per Clip and Angle (or per wedge), not per round.
3. When the look passes: the rest of the solo library, `nice -n 5 .venv/bin/python -m robot.vork.render_clips <ids>` (about 80 Clips, about 15 GPU hours; resumable). Ask the user before a run that long on the shared GPU.
4. Exchanges: fix the giant export and a duel light rig first.
5. Decisions for the user (asked in #33, items 5 to 8, no answers yet): the Mask fix in `robot.magic` (A) or keep the encoder compensation (B); a Robot A Backdrop plate (round 2 makes a proposal in `robot/build/probe/vork/r2/plates/`); floor reflections need a new Pass or the plate.

## Pitfalls

- `pgrep -f PATTERN` inside an `until` loop matches the loop's own shell. Wait on a DONE file or the task notification.
- Copilot workers stop on "Timed out after 600s waiting for background tasks": tell them to run long jobs in the foreground.
- ffmpeg 9.1 rejects `-colorspace gbr` (use `rgb` with `-movflags +write_colr`); Pillow 13 rejects `fromarray(..., mode=)`.
- The user's rules today: no windows or focus changes; no Blender if avoidable; shared GPU.

## Credits

Metaprompt 210.9 + worker 798.6 (glTF); metaprompt 144.4 + worker 1869.4 (render); metaprompt 181.1 + worker 359.3 (look round 2, stopped); 1 premium request each.
