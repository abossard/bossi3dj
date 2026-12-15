# Pane borg-blender: items scene-readout, blender-baseline, blender-cost-split

You build three items of `three/scenes/synth_borg/project/TODO.md` as one Blender batch. The user allows Blender today, one instance on the machine.

1. Read `three/scenes/synth_borg/project/BRIEF.md`, then in `TODO.md` the sections "How an item closes", "Limits for builders" and the three entries.
2. Read before you design a command, and reuse what exists: `blender/GUIDELINES.md`, `blender/scenes/synth_borg/build.py`, `runtime.py`, `neighbourhood.py`, `server.py`, `tools/borg_check.py`, `blender/review/borg_mcp.py`, `blender/review/borg_frames.py`, `blender/review/video_flicker.py`, and the "Rehearsal and inspection" part of `docs/synth-borg.md`.
3. Name the state that you measure. The checkout holds uncommitted changes in `blender/scenes/synth_borg/` from another session. Leave them. Put `git rev-parse HEAD` and `git diff --stat blender/scenes/synth_borg` into each `PROOF.md`.
4. `scene-readout`: build the scene without a window and write the JSON of the entry.
5. `blender-baseline`: run the live scene on the test setup (`BOSSI3DJ_BORG_TEST=1`: udp 19472, page 19473, Syphon `BORG_TEST`). Replay `docs/port/osc/show__drowning.jsonl.gz`. Record 1920 x 1080 sequences on the stored poses of `studio/local/synth-borg/flight` and on the Approach. Keep the pose list and the replay window with each sequence, so that the Three.js version can fly the same path later.
6. `blender-cost-split`: profile the live show for 60 s on the same setup. Time the parts of `Display.tick` (simulation, Python scene updates, mesh uploads, detail streaming) from inside Python. Get draw and effects, interface and Syphon from what Blender and a macOS `sample` of the process expose. Write the split, the ranking, and the mark for each cause.
7. For each item: raw output to its `traces/`, recordings and frames to its `artifacts/`, then its `proof/PROOF.md`, then the mail of "Limits for builders".
8. Close the Blender instance that you started. Then wait for mail from the lead.

Each item is done when every "Done when" line of its entry has its evidence in its `PROOF.md`.

Rules of this batch:
- Run `make status` first. Start Blender only when no Blender runs.
- `blender/` is read only for you. New scripts go to `three/scenes/synth_borg/tools/`.
- A frame time is a number only when `make status` says `fps_trustworthy`. Otherwise state the ranking and the machine load.
- Send images to no reviewer yourself. The lead starts the review.
