# Show preparation

[Goal](GOAL.md) · [Soundcheck and dependencies](docs/studio.md) · [Project terms](GLOSSARY.md) · [Current decisions](https://github.com/abossard/bossi3dj/issues/33)

SYNTH-BORG in Three.js: [Start here](three/scenes/synth_borg/project/START.md) · [Brief](three/scenes/synth_borg/project/BRIEF.md) · [Feature set](three/scenes/synth_borg/project/FEATURES.md) · [Open items](three/scenes/synth_borg/project/TODO.md) · [Accepted items](three/scenes/synth_borg/project/TODO.DONE.md) · [Look targets](three/scenes/synth_borg/project/moodboard/direction-2.md)

Evidence marks: [1] a proof by one command that a reviewer accepted. [2] a repeatable test, a frame or a log. [3] code and reasoning. [4] the user's word.

## Current production

- [1] [SYNTH-BORG / The inhabited night](docs/synth-borg.md) is the last prepared show, in Blender and Magic. [Show Studio](http://127.0.0.1:8770/#borg) prepared edition `7d295e5d7b95`. The downloaded ZIP passed the file, signature and relocation checks. The BlackHole soundcheck passed.
- [2] Test a cold start with **Start Show.app** and the venue audio path on the show Mac before a performance.
- [4] On 2026-12-15 the user decided: Three.js on `three/kit` is the only renderer of the new city. The Blender city is a source of knowledge, not a bar. The prepared Blender show stays intact until `show-package` replaces it.

## The city in Three.js

[4] The goal is hyperrealism: realistic lighting, surface relief, rooms behind the windows. The look target is the 39 pictures that the user marked on the mood board, with four axes (hyperreal 69, thick haze 62, deep black 60, busy traffic 80 of 100): the film look of Coruscant and of the Blade Runner city at every height, with rain, wet surfaces, fog and flying vehicles with lights. The result must be of much higher quality than the Blender output.

[4] The entire Planet must hold together under free flight, at any scale. Its visible surface is the upper city. Most of its depth comes from earlier cities beneath that surface. The city section governs the whole production. The street is a dark service level below several kilometres of inhabited structures. Every fixed part has a load path. Use the same coordinates for architecture, traffic, cameras, shelter, lighting, interaction surfaces and performance checks.

[4] The foundation comes first: each feature complete, correct and verified. Each proof reports its frame time. A missed or missing frame budget is a warning, not a blocker. Optimization is one item at the end. The user's words of 2026-12-15: "we can always opimize later, of the foundation is solid" and "missing frame budget is a warning, not a blocker at the moment".

[1] The feature set has 140 features from 221 source entries: the control rows, the event kinds, the materials and lights of the Blender scene, the maps and light files of the city package, the generator modules, the views and the 38 items of the old plan. `feature_check.py` found a feature for each entry and one item for each feature. 1 feature is done, 65 are in part there, 74 are not there.

Each line is one item of the [open items](three/scenes/synth_borg/project/TODO.md). Its "Done when" lines are there.

- [x] 1. `harness`, `specimen`: the review loop rejects a false claim and accepts a true one. [1] The reviewer found both planted faults.
- [x] 2. `scene-readout`: read the built Blender scene as data. [1] 39 materials, 208 lights, 3,554,475 visible faces.
- [x] 3. `generator-map`: map each generator module and its need for Blender. [1] 35 of 39 modules run in plain Python.
- [x] 4. `city-package`: write one renderer-neutral package of the city with no Blender. [1] Two runs gave the same file hashes.
- [x] 5. `simulation-core`: run the simulation in JavaScript with a fixed step. [1] 13,086 events in the same order as Python, positions within 1 cm.
- [x] 6. `references`: index the reference pictures and print their statistics for each height band. [1] Accepted in round 3.
- [ ] 7. `frame-budget` [1], `judge-calibration` (in review): measure the frame time that the Syphon path carries, and how well the judge finds planted faults. No item waits for the budget.
- [x] 8. `kit-scene`: run the city on the kit. [1] Accepted in round 2. The first look gave the four frames 3, 2, 2 and 1 of 5.
- [ ] 9. `geometry-coverage` [1], `planet-scale` [1], `package-serving`, `effect-prices`, `anti-aliasing`: show every part of the city form with no hole, hold a stable picture from 0.18 m to 180 km, serve the package from the host, report the price of each effect, remove pixel crawl.
- [ ] 10. `far-lights` [1], `atmosphere` (in review): show the city light from orbit and one air from orbit to street.
- [ ] 10a. `orbit-architecture`: make the city read as Coruscant from orbit and from high flight. [4] "The planet size orbit reveals that the city architecture is not aligned with the Coruscant style yet" (2026-12-16).
- [ ] 11. `approach`: fly one continuous Approach from orbit to Night Exchange and back. Equal light flux at each detail level, one screen track of the landmark, no visible step at a detail switch. [2] Stage 1 measured the path and the flux on the package.
- [ ] 12. `materials`, `lighting`: build the surfaces with relief, rooms and wet coats, and light the city with its fixtures, lamp pools, bounce light, shadows, reflections and bloom.
- [ ] 13. `director` [1], `moving-parts` (round 1 rejected): port the camera of the show, and draw the vehicles, lifts, door, commuters, gliders, sparks and transfer light from the simulation.
- [ ] 14. `rain`, `steam`: rain that falls in the world and stops at roofs; steam from the street vents and dark smoke from the stacks. [4] "Yes to Rain, Steam".
- [ ] 15. `live-controls`: make each of the 25 control rows of the old city work live. [3] 15 rows have no entry for this scene today.
- [ ] 16. `views`: record the eight held views with frozen inputs.
- [ ] 17. `look-review`, `free-flight`, `scene-page`: judge each height band against the target pictures, fly routes that nobody planned, show the street map and the effect pads on the page.
- [ ] 18. `delivery`, `show-package`: measure the frames that Magic receives, and prepare, move and verify a show that holds the city.
- [ ] 19. `camera-weight`, `swarm-flight`, `subject-choice`: the open changes of motion from the old plan (items 15 to 17).
- [ ] 20. `optimization`: hold 60 fps at 1920 x 1080 with no loss of picture quality.
- [ ] 21. `focus`: focus tracking and tilt-shift controls. [4] "yes, we build focus, camera-weight, smwar-flught, subject0choice and scene-page" (2026-12-16).

[4] Each item is a minimum. Reconsider the overall approach when the evidence warrants it. Fix causes in the generator, never for one view. Compare a new result with its predecessor on the same routes and on new routes chosen independently. Work in numerical order; the "After" lines of the items give the exact order. Ask what would make this moment feel inhabited. Add a detail with a physical or human cause. Keep it only if the comparison improves.

[3] Each item closes on a proof by one command and an independent review. The lead commits each accepted item separately and sets its features to `done`. No push without the user's word.

## Open decisions for the user

Decided by the user on 2026-12-16: `focus`, `camera-weight`, `swarm-flight`, `subject-choice` and `scene-page` are built. The Swarm view loses its flock (`director/proof/PROOF.md`): the fix is a line of `swarm-flight`. Budget: "we can use over 200'000 in AI Credits".

Decided by options (the user's word "we have to expaient and do visual rating"): each option is built, measured and rated visually (`TODO.md`, order paragraph). The rating comes back to the user.

- The map `night_blocks` is in the package, and no material of the old city reads it: `far-lights` makes frames with and without it.
- The city package is 2.77 GB: `show-package` builds two or more carry forms.

## Work in order

- [x] Design the soundcheck view. Show the picture, selected files, changes since rehearsal, next action and the reason a show can or cannot start.
- [x] Trace a Robot Scene Clip and the two slots in `three_show.magic` from source to Magic. Map the other project families and their limits.
- [x] Compare a local service with a Tauri control app. Decide what the show Mac must run after the preparation window closes.
- [x] Connect the view to the checkout. Use actual files, previews and build commands. Keep work separate from the show in use.
- [x] Prepare a portable show. Check dependencies in a new folder. Keep the previous show if a check fails.
- [x] Run the local workflow. Change one input, compare previews, rebuild, prepare, move and verify. Remove a required file from a test copy and repeat.
- [x] Record the evidence. Leave the application open for review. Specify the independent rehearsal and record which checks still need the show Mac.

## Acceptance

- [1 target] A VJ can prepare a show, move it to another Mac, run it offline with the listed prerequisites, see the expected response to music and recover the previous show.
- [2 target] Keep the build log, file hashes, failure results and screen checks. Distinguish a moving reference from a capture of the selected show.
- [3] Use repository code to explain the workflow. A successful process exit alone cannot prove that Magic can play the show.
- [4] The user approved a local build and live review. Keep the existing Magic controller and show connections.
- [1 target] The city is complete when `.venv/bin/python three/scenes/synth_borg/tools/feature_check.py --complete` passes: every feature is `done`, each by an accepted item.
- [1 target] The look is reached when `look-review` passes for each height band, and the user agrees on the mood board [4 target].
- [1 target] The show speed is reached when `optimization` holds 60 fps at 1920 x 1080 in Magic. Publish a frame rate only when `make status` says `fps_trustworthy`.

## Results on 2026-12-16

- [1] Accepted: `geometry-coverage`, `planet-scale` (reversed float depth in the kit for a scene that asks), `far-lights` (round 2). 35 of 140 features done.
- [2] Look round 3 (`look-round3.md`): no frame over 3 of 5. Best: the street event shots of `moving-parts`. Below orbit: no lights on the buildings, flat brown faces, a flat black ground. [4] The user: the composition of the shots is good; from orbit the city does not look like Coruscant yet.
- [2] `judge-calibration` (in review): the judge finds 10 of 24 planted faults (tiled texture 5 of 6, detail pop 4 of 6, missing shadow 1 of 6, floating part 0 of 6). Number checks must cover what the judge does not see.
- [4] The user paused the work at 09:05: "don't start any new work. We'll work on it later again."

## Results on 2026-12-15

- [1] `feature_check.py`, two runs with the same output: 221 of 221 source entries have a feature, 140 features, 29 open items, 7 accepted items, complete 0.7 %. A planted copy with one row removed and one wrong item name failed with 4 faults.
- [2] The first look at the Three.js city (`first-look-round1.md`): the judge gave the street 3, high flight 2, orbit 2 and roof height 1 of 5. The user agrees.

## Results on 2026-12-14

- [2] The browser built Three Show at a 40% mix, prepared a new folder and checked the saved `SceneMix` value. Removing the Swarm entry file blocked the next attempt. The previous launcher still verified 1,121 files.
- [2] The Magic test used separate OSC ports and Syphon names. After the warm-up check, all 360 frames passed the brightness check. All 71 sample pairs changed. The visual review found both scenes in all 12 samples.
- [2] The Robot Scene test rendered one Clip at 1920×1080. The original movie and the new movie have different hashes. The prepared movie matches the new one. All 84 preview posters passed visual review.
- [2] The release checkout built the island and checked its two textures. The Planet identified a missing external star map there. In the working checkout, all seven Planet maps resolved after a move.
- [1 target] The [independent rehearsal](docs/studio.md#independent-rehearsal) remains open. Only that rehearsal can confirm the second Mac, a live song, the controller, frame timing and recovery by another VJ.
