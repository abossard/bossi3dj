# Pane borg-coverage: item geometry-coverage

You build the item `geometry-coverage` of `three/scenes/synth_borg/project/TODO.md`: every part of the city form is in the picture, with no hole.

1. Read `three/scenes/synth_borg/briefs/wave-1-rules.md`. Then `project/BRIEF.md`, and in `TODO.md` the sections "How an item closes", "Limits for builders", the order paragraph and the entry `geometry-coverage`. Read the rows of `project/FEATURES.md` that name `geometry-coverage`.
2. Read the accepted scene: `project/kit-scene/proof/PROOF.md`, its review file and `project/kit-scene/proof/HANDOVER.md`. Read the package definition `project/city-package/proof/PACKAGE.md` (sections on batches, levels and `report.families`) and `project/first-look-round1.md`, section "Not decided by this look".
3. Read the scene code that you own (`form.js`, `stream.js`, `package.js`, `worker.js`) and `frame.js` (read only).
4. Write the one command under `three/scenes/synth_borg/tools/geometry_coverage*`. It loads the scene at the four stored poses and shows every "Done when" line of the entry:
   - for each level (ground, planet, local, coarse, fine): the drawn triangles and the triangles of the package batches that the streaming rule selects for the pose, equal;
   - each batch family of `manifest.json` `report.families` in one frame or more, by a pixel difference against the same frame with that family off;
   - flat light (`?flat=1`) at the four poses: no pixel below the horizon with no geometry; for each black area of `first-look-round1.md`, "unlit" or "missing" with its triangle count;
   - each `geometry-coverage` row of `FEATURES.md` with its frame crop or number.
5. Fix each cause of a hole in the form, the streaming rule or the reader, never for one pose. A hole that the generator makes goes to the proof with its batch and its cause; mail the lead before a change in `blender/`.
6. Run the command twice. Write `project/geometry-coverage/proof/PROOF.md`. Mail `PROOF READY geometry-coverage`. Then wait for mail from the lead.
