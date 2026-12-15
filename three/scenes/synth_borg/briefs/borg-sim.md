# Pane borg-sim: item simulation-core

You build the item `simulation-core` of `three/scenes/synth_borg/project/TODO.md`: the simulation of the city in JavaScript, with a fixed step, proved against the Python `Fabric`.

Decision of the user (2026-12-15): Three.js is the only renderer of this city. So the simulation runs in the page, and the show path has no Python process. The Python `Fabric` stays as the reference that the port is proved against.

1. Read `three/scenes/synth_borg/project/BRIEF.md` (section 3), then in `TODO.md` the sections "How an item closes", "Limits for builders" and the entry `simulation-core`.
2. Read the accepted seam: `three/scenes/synth_borg/project/generator-map/proof/PROOF.md`, the section "Simulation events" and the row `fabric` of its table (3,600 steps of `Fabric(WORLD).advance(1/60)` with the contract defaults). Then read the code: `blender/scenes/synth_borg/fabric.py` (`Fabric`, `advance`, `emit`), `traffic.py`, `catalog.py` (`EVENTS`), and `runtime.py:298` (the show uses the real frame time, limited to 0.12 s).
3. Write the trace format first, as `project/simulation-core/proof/TRACE.md`: which state each step records (event kind, time, source, location, payload; vehicle positions), the units, and the rule that makes two runs give the same bytes. Say how the random numbers of `Fabric` reach the port. Send `DEFINITION READY simulation-core` to `borg-lead`, then continue.
4. Write the reference trace command in plain Python under `three/scenes/synth_borg/tools/`: 180 s at diagnostic seed 1, fixed step.
5. Write the port as new files in `three/scenes/synth_borg/sim/`. It runs in Node and in the page with no change. It takes a fixed step and gives interpolated positions for a picture time.
6. Write the one command: it runs the port in Node for 180 s at seed 1, compares its trace with the reference trace (same event order, positions within 1 cm), and compares the interpolated vehicle positions at equal times for 30, 60 and 120 picture updates each second (within 1 cm).
7. Run the command twice. Write `proof/PROOF.md`. Send the mail of "Limits for builders". Then wait for mail from the lead.

This item is done when every "Done when" line of the entry has its evidence in `PROOF.md`.

Rules:

- Write new files only. The pane `borg-scene-2` writes the scene files (`scene.js`, `worker.js`, `stream.js`, `form.js`, `frame.js`, `look.js`, `package.js`, `shaping.js`): do not edit them. A later item joins the port to the scene.
- `blender/` is read only. Change nothing in `fabric.py`. If the reference needs a hook that `Fabric` does not have, wrap it from outside in your tool.
- Start no Blender. The modules of step 2 import in plain Python (see the generator map).
- Port the behaviour, not the Python structure. Where the Python code depends on an order (a dict order, a sort, a float sum), name the line and keep the order.
- If a difference stays above 1 cm, find its first step and its cause before you change a limit. Report the measured noise floor.
- The machine load is high from other work. This item needs no GPU and no timing number.
