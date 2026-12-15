# Pane borg-plan: rewrite the plan for a complete Three.js city

The user's words (2026-12-15, 23:00): "fully rewrite the plan to make sure Three.js will be 100% complete with the full verified feature set. Yes to Rain, Steam. And now work on the approach".

You write documents and one check command. You change no scene code.

## Decisions of the user that hold

- Three.js on `three/kit` is the only renderer of this city. The old Blender city is a source of knowledge, not a bar: read all of it, and run Blender for a readout or a screenshot when that helps (one instance, through `tools/gpu_lock.py`, no dialog for the user).
- The goal is hyperrealism: realistic lighting, surface relief, rooms behind the windows. The result must be of much higher quality than the Blender output. The target is 60 fps at 1920 x 1080 on this M1 Max, so each effect gets a price in milliseconds before it enters the scene.
- Rain and steam are in. The focus and tilt-shift controls (old plan, item 20) are not decided: put them in the plan, last in the order, marked as "the user decides".
- The Approach comes first in the order. The pane `borg-approach` works on its first stage now.
- All work is in the main checkout on `main`. The lead commits an item right after its review accepts it.

## Read

1. `three/scenes/synth_borg/project/HANDOVER.md`, `BRIEF.md`, `TODO.md`, `TODO.DONE.md`, `REVIEW.md`, `first-look-round1.md`.
2. The old plan: the root `PLAN.md` (all of it), `GOAL.md`, `GLOSSARY.md`, `docs/synth-borg.md` (a log, not a source).
3. What the city is made of: `project/generator-map/proof/PROOF.md` (each generator module), `project/city-package/proof/PACKAGE.md` (also "Not in the package"), `project/scene-readout/proof/PROOF.md` and its JSON (39 materials, 208 lights), `blender/scenes/synth_borg/` (`catalog.py` `EVENTS`, `camera.py` `SHOTS`, `runtime.py` for what Blender writes in each frame, `materials.py`, `lighting.py`), the rows of the scene `borg` in `osc/contract.json`.
4. What Three.js has now: the scene files in `three/scenes/synth_borg/`, `sim/`, `project/kit-scene/proof/HANDOVER.md`.

## Write

1. `three/scenes/synth_borg/project/FEATURES.md`: the full feature set, one row for each feature. A feature is one thing that a viewer or the performer can see, hear the effect of, or control: a surface kind, a light kind, a moving part, a weather part, a view, a control row, an event kind, a detail level, a lens part. Columns: name (words, no short codes), source (file and line, or the old plan item), state in Three.js (`none`, `partial`, `done`) with the evidence and its level, and the item of `TODO.md` or `TODO.DONE.md` that proves it.
2. `three/scenes/synth_borg/tools/feature_check.py`: one command that fails when a source entry has no feature row or a feature row names no existing item. Source entries: each control row of the scene, each event kind, each material of the readout, each map and each light group of the package, each generator module of the generator map, each shot of `camera.py`, each item of the old plan. Run it twice. "100 % complete" must be a result of this command, not a sentence.
3. `TODO.md`: every feature belongs to exactly one item. Add the missing items (rain, steam and the others that the check finds). Each item has "Done when" lines that one command can show, with numbers. Give the order with "After" lines; the Approach and what it needs come first. Do not change the text of the items that are in work or in review now (`kit-scene`, `references`, `judge-calibration`, `frame-budget`, `approach`, `planet-scale`), except to add a line that a missing feature needs; say each such change in your mail. Do not touch `TODO.DONE.md`.
4. The root `PLAN.md`: rewrite it for the Three.js production. Keep its form (the links at the top, short numbered lines with an evidence mark, "Work in order", "Acceptance") and the parts that do not depend on the renderer. It is the short plan for the user; it links to `FEATURES.md` and `TODO.md` and repeats no table of them.
5. `BRIEF.md`: only the lines that the new plan makes wrong.

## Rules

- All text is Simplified Technical English, short. Mark each finding with its evidence level (1 to 4) or its source. Catalog each assumption with the test that can remove it.
- Do not invent a feature. A feature needs a source. Add no feature that the old plan and the generators do not hold, except what the user's words above name.
- Use `jq` on JSON, not `grep`.
- At 300k tokens of context write `project/plan/HANDOVER.md` and mail `HANDOVER plan`.

## Done

Mail `PLAN READY` to `borg-lead` with: the count of features and how many have the state `none`, `partial`, `done`; the new items; the output of the two runs of the check; each change to an item in work; the open decisions for the user.
