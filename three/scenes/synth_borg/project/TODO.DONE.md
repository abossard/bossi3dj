# SYNTH-BORG in Three.js: accepted items

Only the reviewer adds an entry here, newest first, with the date, the number of rounds and the path of its review file.

### planet-scale
Accepted: 2026-12-16, rounds: 1, review: `three/scenes/synth_borg/project/planet-scale/proof/review-1.md`.
Stable pictures from 0.18 m to 180 km.
- Done when: one command renders a locked camera 1 m from a wall on the far side of the Planet, and the same camera in orbit. Consecutive frames differ by less than the noise floor.
- Done when: the frames of an orbit-to-street descent hold no depth-fight pixels, by a check of consecutive frames with the camera stopped at 20 heights.
- After: `kit-scene`.
- Needs: one kit change, found by `kit-scene`: the kit passes `reversedDepthBuffer` to the renderer when a scene asks for it (`three/kit/runtime/kit.js:67`), with float depth targets in `post.js`. It is off for every other scene, and the kit tests and the conformance of `swarm` and `gravity_lattice` still pass.

### geometry-coverage
Accepted: 2026-12-16, rounds: 1, review: `three/scenes/synth_borg/project/geometry-coverage/proof/review-1.md`.
Every part of the city form is in the picture, with no hole.
- Done when: one command loads the scene at the four stored poses and prints, for each level (ground, planet, local, coarse, fine), the drawn triangles and the triangles of the package batches that the streaming rule selects for that pose. The two counts are equal.
- Done when: each batch family of the package (`manifest.json`, `report.families`: ground, globe, terraces, upper, motorway, landings, rim, static, coarse, fine) shows in one frame or more, by a pixel difference against the same frame with that family off.
- Done when: frames with flat light (`?flat=1`) at the four poses hold no pixel below the horizon with no geometry. For each black area that `first-look-round1.md` names, the proof says "unlit" or "missing", with the triangle count of that area.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `kit-scene`.
- Added by the plan on 2026-12-15. Source: `first-look-round1.md`, "Not decided by this look".

### kit-scene
Accepted: 2026-12-16, rounds: 2, review: `three/scenes/synth_borg/project/kit-scene/proof/review-2.md`.
The scene runs on the kit.
- Done when: `node three/kit/build.mjs three/scenes/synth_borg` builds, and `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` reports an effect for every row of the scene.
- Done when: a Syphon grab on the test name shows the city, by a pixel check.
- After: `city-package`. Needs: the kit's writer for the contract rows and for `project` in the skip list of `three/kit/build.mjs`.

### director
Accepted: 2026-12-15, rounds: 1, review: `three/scenes/synth_borg/project/director/proof/review-1.md`.
The camera of the show in JavaScript: the views, the cuts and the tracking.
- Done when: one command runs the camera port for 180 s at diagnostic seed 1 on the trace of `simulation-core` and compares position, aim and lens at each picture update with the Python `Director`: within 1 cm and 0.01 degree.
- Done when: the run holds each of the ten entries of `camera.py` `SHOTS` (Director, Orbit, Approach, Night Exchange, Ride, Street, Platform, Swarm, Skyline, Power grid), and the subject of each view is inside the frame, by a projection of its trace position. For the Swarm view the proof reports how much of the flock is inside the frame (its centre, its newest wake point, the share of its points); the bar "the centre of the flock is inside the frame" belongs to `swarm-flight`.
- Done when: a full pulse changes the focal length of no view (0 %), and the Ride camera is inside no block of the city section in 180 s.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `simulation-core`.
- Added by the lead on 2026-12-15 from the root `PLAN.md` (items 15 and 17): `views` needs the camera, and no item held it.
- Changed by the lead on 2026-12-15, before the first review round: the Swarm sentence of the second line. The Python `Director` itself puts the centre of flock 0 outside the frame in 344 of 357 Swarm updates (`director/proof/PROOF.md`, line 2: the camera flies inside the tail of the flock, `camera.py:54-61`). This item is a port and changes no motion. The lack is a warning here and a bar in `swarm-flight`.

### frame-budget
Accepted: 2026-12-15, rounds: 1, review: `three/scenes/synth_borg/project/frame-budget/proof/review-1.md`.
The scene GPU time that the kit's Syphon path carries at 60 fps and at 30 fps.
- Done when: `three/scenes/synth_borg/tools/frame_budget.py` runs twice at internal resolution 1.0. Each tier records the machine load before and after it.
- Done when: the result names, for each rate, the largest scene GPU time with no missed frame in 60 s.
- Needs: an unlocked screen: `three-host` renders 0 frames on a locked screen.
- Changed on the user's word of 2026-12-15, before the first review round: "ignore the load, jus tdo the runs". The runs do not wait for `fps_trustworthy`. The proof states the load of each run, and the budget holds for a machine at that load.
- Changed by the lead on 2026-12-15, before the first review round: `frame_budget.py` replaces `kit_capture_measure.py` (finer load steps, 30 fps included, shorter attended time).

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
