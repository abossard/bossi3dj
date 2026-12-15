# Pane borg-approach: item approach, stage 1

The user's word (2026-12-15, 23:00): "now work on the approach". The item `approach` of `three/scenes/synth_borg/project/TODO.md` waits for items that are not accepted yet. Stage 1 is the part of the Approach that needs none of them: the frozen path and the measurements on the city package. The lead mails stage 2 (the look in the scene) when `kit-scene` is accepted.

1. Read `project/BRIEF.md` (sections 4 and 5), in `TODO.md` the sections "How an item closes" and "Limits for builders" and the entries `approach`, `planet-scale`, `effect-prices` and `materials`. Read `project/first-look-round1.md`, `project/kit-scene/proof/HANDOVER.md` and `project/city-package/proof/PACKAGE.md` (sections 3, 6 and 7).
2. The path. Find the Approach in the generators (`blender/scenes/synth_borg/camera.py`, `SHOTS`) and the stored poses in `studio/local/synth-borg/flight`. Write one command, `three/scenes/synth_borg/tools/approach_path.py`, that writes the path from orbit to Night Exchange and back as data: time, position in 64-bit world metres, aim, lens, and the frozen inputs (seed, controls). Two runs give the same bytes.
3. Measure on the package alone, with no GPU:
   - the light flux of each district at each detail level (the bar of the item is 5 %): the table, and for each difference above the bar its cause in the generator;
   - the screen track of `landmark:exchange` along the path at 60 picture updates each second, by projection in 64-bit numbers (the bar is a step of 2 px);
   - the places on the path where each pair of detail levels switches.
4. Write `project/approach/proof/STAGE1.md`: the path, the three tables with their trace files, and the list of what the scene lacks for the Approach. For each lack name the package data that feeds it (far lights, bounce atlas, lamp colours, the maps) and the item of `TODO.md` that owns it. The first look says: no lights at orbit, a ragged limb, no atmosphere.
5. Mail `STAGE1 READY approach` to `borg-lead`. Then wait for mail.

Rules:

- Write new files only: `tools/approach_*`, `project/approach/`. The pane `kit-scene` writes the scene files; do not edit them in stage 1.
- No Blender and no GPU job in stage 1. `blender/` is read only.
- If the flux of a district differs between levels, do not hide it with a factor in the reader: name the generator line.
- The pane `borg-plan` rewrites the plan now. If it changes the entry `approach`, the lead tells you.
