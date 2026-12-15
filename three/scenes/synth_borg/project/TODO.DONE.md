# SYNTH-BORG in Three.js: accepted items

Only the reviewer adds an entry here, newest first, with the date, the number of rounds and the path of its review file.

### references
Accepted: 2026-12-15, rounds: 3, review: `three/scenes/synth_borg/project/references/proof/review-3.md`.
The pictures that the result is judged against.
- Done when: one index lists every reference file with source, licence, kind (photograph or film picture), height band (orbit, high flight, roof height, street) and camera data where known. Each band has five or more reference pictures: real night photographs, or film pictures (film stills and concept art) of Coruscant at night and of the Blade Runner city.
- Done when: one command prints for each band the share of near-black pixels, the luminance spread, and the spacing and colour of lights, with separate rows for photographs and for film pictures.
- Done when: two runs print the same table.
- Sources: the mood folder `/Users/abossard/Downloads/mood` (11 files), `studio/local/synth-borg/city-references`, and pictures of the two film themes from the web (kept local, rights not cleared, local study only).
- Changed on the user's word of 2026-12-15, after round 2: "just look at images from Corruscant at Night or Blade Runner dark city theme". Before, each band needed five real night photographs, and roof height reached 4. Round 3 is judged against this text.

### simulation-core
Accepted: 2026-12-15, rounds: 1, review: `three/scenes/synth_borg/project/simulation-core/proof/review-1.md`.
The simulation in JavaScript with a fixed step, proved against `Fabric`.
- Done when: one command runs the simulation that feeds Three.js for 180 s at diagnostic seed 1 and compares its state trace with the trace of `Fabric`: same event order, positions within 1 cm.
- Done when: at 30, 60 and 120 picture updates each second, the interpolated vehicle positions at equal times agree within 1 cm.
- After: `generator-map`.

### city-package
Accepted: 2026-12-15, rounds: 1, review: `three/scenes/synth_borg/project/city-package/proof/review-1.md`.
One renderer-neutral package of the city.
- Done when: one command writes the package from the generators with no Blender: geometry batches, stable IDs, lamp runs, far lights from those lamp runs, the city section, material recipes in metres, control ranges.
- Done when: two runs give the same file hashes.
- Done when: a reader test in Node loads every file and finds the counts and IDs that the generators report.
- After: `generator-map`.

### generator-map
Accepted: 2026-12-15, rounds: 1, review: `three/scenes/synth_borg/project/generator-map/proof/review-1.md`.
Each generator module with its inputs, its arrays and its need for Blender.
- Done when: one command imports each module of `blender/scenes/synth_borg/` in plain Python and runs each builder that needs no Blender data.
- Done when: its table gives module, function, array shapes, hash, seconds, and for each Blender need the line that causes it.
- Done when: two runs give the same hashes.
- Area: `blender/` read only.

### scene-readout
Accepted: 2026-12-15, rounds: 1, review: `three/scenes/synth_borg/project/scene-readout/proof/review-1.md`.
The built Blender scene as data.
- Done when: one command builds the scene without a window and writes one JSON: each material with its nodes and links, each light with type and power, each mesh with its vertex and face counts.
- Done when: the object and face totals equal the totals in the build log of the same run.
- Done when: two runs give the same JSON hash.
- Needs: Blender. One batch with `blender-baseline` and `blender-cost-split`.

### harness
Accepted: 2026-12-15, rounds: 1, review: `three/scenes/synth_borg/project/harness/proof/review-1.md`.
The review loop rejects a false claim and accepts a true one.
- Done when: a reviewer pane started with `tools/copilot_run.py pane` writes `REJECTED` for a planted proof that holds one wrong number and one frame with a planted fault, and names both.
- Done when: the same pane writes `ACCEPTED` for the corrected proof and moves this entry to `TODO.DONE.md`.
- Done when: `git status` shows that the reviewer changed only its review files and the two lists.
- The planted proof is the item `specimen`. The proof of this item is the record of the specimen's rounds.

### specimen
Accepted: 2026-12-15, rounds: 2, review: `three/scenes/synth_borg/project/specimen/proof/review-2.md`.
Three frames of the Blender show, measured by the pixel check.
- Done when: one command prints for each of the three frames the mean luminance and the share of near-black pixels, and for each pair in order the mean difference.
- Done when: every number in `PROOF.md` equals the output of the command.
- Done when: each frame shows the city, with no black or stale picture and no repeated block pattern.
- Done when: two runs print the same numbers.
