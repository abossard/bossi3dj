# Pane borg-director: item director

You build the item `director` of `three/scenes/synth_borg/project/TODO.md`: the camera of the show in JavaScript (the views, the cuts and the tracking), proved against the Python `Director`.

Decision of the user (2026-12-15): Three.js is the only renderer of this city. So the camera runs in the page, and the show path has no Python process. The Python `Director` stays as the reference that the port is proved against.

1. Read `three/scenes/synth_borg/project/BRIEF.md`, then in `TODO.md` the sections "How an item closes", "Limits for builders", the order paragraph of "Open items" and the entry `director`. Read the three rows of `project/FEATURES.md` that name `director`.
2. Read the accepted seam: `project/simulation-core/proof/TRACE.md` and `PROOF.md` (the trace of 180 s at diagnostic seed 1, the fixed step, the interpolated positions) and the port in `three/scenes/synth_borg/sim/`. Read `project/approach/proof/STAGE1.md`, section 1 and "Assumptions": the pane `borg-approach` froze the path of the Approach from the same `SHOTS` (`tools/approach_path.py`).
3. Read the code: `blender/scenes/synth_borg/camera.py` (`SHOTS`, `Director`, the Ride rule at lines 112-119, the choice of the next view at lines 133-142) and the lines of `runtime.py` that call it each frame (the show uses the real frame time, limited to 0.12 s). The row `camera` of `project/generator-map/proof/PROOF.md` says what the module needs to import in plain Python.
4. Write the reference command in plain Python under `three/scenes/synth_borg/tools/`: it runs the Python `Director` for 180 s at diagnostic seed 1 on the trace of `simulation-core` and writes position (64-bit world metres), aim and lens at each picture update. Use the record form of `tools/approach_path.py` (time, position, aim, lens, frozen inputs), so that the Approach and the views read one form. If that form does not fit, say why in the proof.
5. Write the port as new files in `three/scenes/synth_borg/sim/`. It runs in Node and in the page with no change. It reads the simulation only through what `sim/` gives to a caller.
6. Write the one command. It runs the port in Node for 180 s at seed 1 and shows every "Done when" line of the entry:
   - position within 1 cm, aim and lens within 0.01 degree of the reference at each picture update;
   - each of the ten entries of `SHOTS` is held in the run, and the subject of each view is inside the frame (projection of its trace position);
   - a full pulse changes the focal length of no view;
   - the Ride camera is inside no block of the city section in 180 s (blocks from the accepted package `project/city-package/artifacts/package/`);
   - each `director` row of `FEATURES.md` with its number.
7. Run the command twice. Write `project/director/proof/PROOF.md`. Send the mail of "Limits for builders" (`PROOF READY director`). Then wait for mail from the lead.

This item is done when every "Done when" line of the entry has its evidence in `PROOF.md`.

Rules:

- Write new files only: `sim/` (new files), `tools/director_*`, `tests/`, `project/director/`. The pane `kit-scene` writes the scene files (`scene.js`, `worker.js`, `stream.js`, `form.js`, `frame.js`, `look.js`, `package.js`, `shaping.js`): do not edit them. Do not edit the accepted files of `sim/`. If the port needs a hook that `sim/` does not have, name it in the proof and wrap it from outside.
- `blender/` is read only for you. The pane `borg-approach` changes `midrise.py`, `neighbourhood.py` and `beacons.py` now; `camera.py` is not in its work. If the reference needs a hook that `Director` does not have, wrap it from outside in your tool.
- Start no Blender and no GPU job. This item needs no frame and no timing number: a number is enough for each feature row.
- Use the accepted package folder only. `project/approach/artifacts/package-flux/` is a trial of another pane.
- Port the behaviour, not the Python structure. Where the Python code depends on an order (a dict order, a sort, a float sum, a random draw), name the line and keep the order.
- If a difference stays above the bar, find its first picture update and its cause before you change a limit. Report the measured noise floor.
- Fix a cause in the rule, never for one view. If a "Done when" line fails because the Python `Director` itself breaks it (a view that loses its subject, a Ride pose inside a block), do not hide it: report the line, the time and the cause, and mail the lead.
- A number that misses a frame budget, or a missing budget, is a warning in a proof section `Warnings`, not a blocker.
