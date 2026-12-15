# SYNTH-BORG in Three.js: open items

The task is in [BRIEF.md](BRIEF.md). This file is the single list of open items. Accepted items are in [TODO.DONE.md](TODO.DONE.md).

## How an item closes

An item closes on a level 1 proof: one command that a person can run again, that exercises the result the way the show or the user does, and whose output shows every "Done when" line.

1. **Build.** One session takes one item. Scripts go to `three/scenes/synth_borg/tools/` or `tests/`. Raw output goes to `<item>/traces/`. Frames, recordings and built files go to `<item>/artifacts/`.
2. **Claim.** Write `<item>/proof/PROOF.md`: each "Done when" line, the one command, the output of two runs, and for each number the trace file it comes from.
3. **Review.** The lead starts a Copilot reviewer as a tuios pane:
   `python3 tools/copilot_run.py pane <item>-review 'Read three/scenes/synth_borg/project/REVIEW.md. Review item <item>, round 1.' 'shell(.venv/bin/python:*)' 'shell(git rev-parse:*)' 'shell(cmp:*)' 'shell(shasum:*)' 'shell(ffprobe:*)' 'shell(ffmpeg:*)'`
4. **Consult.** The reviewer writes `<item>/proof/review-<round>.md`. On `REJECTED` the builder removes the cause, and the lead asks the same pane for the next round: `tuios ask-agent -w <item>-review 'Round 2.'`
5. **Close.** On `ACCEPTED` the reviewer moves the entry to `TODO.DONE.md`. Only the reviewer moves an entry.
6. **Commit.** The lead commits the files of the accepted item to `main` at once, by path. The user's word of 2026-12-15: "all stuff has to go to main branch quickly after every check and verification".

## Limits for builders

- All sessions are tuios panes in this checkout, on branch `main`. No worktree, no commit, no branch change: the lead commits by path, right after an item is accepted.
- Write only under `three/scenes/synth_borg/`. Every other area is read only unless the item's "Needs" line names it.
- Python runs as `.venv/bin/python`. A GPU job runs as `python3 tools/gpu_lock.py run --owner <pane name> -- <command>`. Use the test ports and test Syphon names only.
- Blender is not the renderer of this city (the user, 2026-12-15). A pane may read every Blender file and result, and may run Blender for a readout or for screenshots: one instance at a time, through `python3 tools/gpu_lock.py run --owner <pane name> -- <command>`, with no window dialog for the user, on the test ports. The user's word: "drop running blender, but you can learn, invesgiate and take all informaion requied, even run ot for screenhots, thats fine too, but what you build has to be much higher quality anyways". The generator modules in `blender/scenes/synth_borg/` stay the source of the city package, and they run in plain Python.
- The mood folder and `studio/local/synth-borg/city-references` stay on this machine: compute on them locally, send them to no outside service, copy them to no tracked folder.
- When `PROOF.md` of an item is ready: `tuios send-agent-message -w borg-lead 'PROOF READY <item>'`. Mail from the lead directs the next step.
- At 30 % context, write `<item>/proof/HANDOVER.md` (state, open points, exact commands) and send `HANDOVER <item>` to the lead.

## Open items

Items with no "After" line can run in parallel.

### frame-budget
The scene GPU time that the kit's Syphon path carries at 60 fps and at 30 fps.
- Done when: `three/scenes/synth_borg/tools/frame_budget.py` runs twice at internal resolution 1.0. Each tier records the machine load before and after it.
- Done when: the result names, for each rate, the largest scene GPU time with no missed frame in 60 s.
- Needs: an unlocked screen: `three-host` renders 0 frames on a locked screen.
- Changed on the user's word of 2026-12-15, before the first review round: "ignore the load, jus tdo the runs". The runs do not wait for `fps_trustworthy`. The proof states the load of each run, and the budget holds for a machine at that load.
- Changed by the lead on 2026-12-15, before the first review round: `frame_budget.py` replaces `kit_capture_measure.py` (finer load steps, 30 fps included, shorter attended time).

### references
The pictures that the result is judged against.
- Done when: one index lists every reference file with source, licence, kind (photograph or film picture), height band (orbit, high flight, roof height, street) and camera data where known. Each band has five or more reference pictures: real night photographs, or film pictures (film stills and concept art) of Coruscant at night and of the Blade Runner city.
- Done when: one command prints for each band the share of near-black pixels, the luminance spread, and the spacing and colour of lights, with separate rows for photographs and for film pictures.
- Done when: two runs print the same table.
- Sources: the mood folder `/Users/abossard/Downloads/mood` (11 files), `studio/local/synth-borg/city-references`, and pictures of the two film themes from the web (kept local, rights not cleared, local study only).
- Changed on the user's word of 2026-12-15, after round 2: "just look at images from Corruscant at Night or Blade Runner dark city theme". Before, each band needed five real night photographs, and roof height reached 4. Round 3 is judged against this text.

### judge-calibration
How well the Copilot judge finds faults in pictures.
- Done when: a set of 40 or more frames exists, half clean and half with one planted fault each (forced detail pop, tiled texture, missing shadow, floating part), with an answer file that the judge cannot read.
- Done when: one command runs the judge on the set and prints hits, misses and false alarms for each fault class.
- Done when: a second run agrees with the first on 90 % or more of the frames.
- After: `harness`.

### simulation-core
The simulation in JavaScript with a fixed step, proved against `Fabric`.
- Done when: one command runs the simulation that feeds Three.js for 180 s at diagnostic seed 1 and compares its state trace with the trace of `Fabric`: same event order, positions within 1 cm.
- Done when: at 30, 60 and 120 picture updates each second, the interpolated vehicle positions at equal times agree within 1 cm.
- After: `generator-map`.

### kit-scene
The scene runs on the kit.
- Done when: `node three/kit/build.mjs three/scenes/synth_borg` builds, and `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` reports an effect for every row of the scene.
- Done when: a Syphon grab on the test name shows the city, by a pixel check.
- After: `city-package`. Needs: the kit's writer for the contract rows and for `project` in the skip list of `three/kit/build.mjs`.

### materials
The surfaces of the city as TSL graphs: relief, rooms behind the windows, wet paving.
- Done when: each material recipe of the package has a TSL graph that is made from the recipe, in metres, with relief (a normal or bump input) where the recipe has relief.
- Done when: a facade shows rooms behind its windows by interior mapping: between two camera positions 2 m apart, the room content moves against the window frame, by a pixel check on matched crops.
- Done when: frames at street height and at roof height, at full size, hold no flat face without texture over 10 % of the frame, by a local contrast number and by the judge with the frozen rubric line `detail`.
- Done when: dark and far panes use a cheap recess that depends on the view, and near panes use mapped rooms. The two forms at the switch distance differ by less than the limit that the first review round freezes (`PLAN.md`, item 14b).
- Done when: the proof gives the GPU time of the materials with relief and rooms off and on: median and 95th percentile of 600 frames.
- After: `kit-scene`, `judge-calibration`.
- Added by the lead on 2026-12-15. `material-trial` went out with Blender, and the scene code has no relief, no rooms, no shadow and no haze yet (`first-look-round1.md`). The user's word: "it lacks realistic lighting, bump maps, inside mapping and all that ... Hyperrealism is the goal". The lighting parts are in `effect-prices`.

### director
The camera of the show in JavaScript: the views, the cuts and the tracking.
- Done when: one command runs the camera port for 180 s at diagnostic seed 1 on the trace of `simulation-core` and compares position, aim and lens at each picture update with the Python `Director`: within 1 cm and 0.01 degree.
- Done when: the run holds each view (Street, Platform, Ride, Swarm, the high city), and the subject of each view is inside the frame, by a projection of its trace position.
- After: `simulation-core`.
- Added by the lead on 2026-12-15 from the root `PLAN.md` (items 15 and 17): `views` needs the camera, and no item held it.

### moving-parts
The parts that the simulation moves or makes in each frame: the vehicles with their lamps, the lift and the door of Night Exchange, the commuters, the Swarm gliders, and the ribbons of sparks and transfer light.
- Done when: one command plays 60 s of the simulation trace in the scene and records it. Each kind of part is in view, by a pixel difference against the same frame with that kind off.
- Done when: the drawn position of each vehicle equals the trace within 1 cm, and each vehicle lamp is on its lamp mount of the package.
- Done when: the proof gives the GPU time of each kind.
- After: `simulation-core`, `kit-scene`.
- Added by the lead on 2026-12-15 from the root `PLAN.md` (items 4, 8, 14 and 16). The package does not hold the gliders and the ribbons (`city-package/proof/PACKAGE.md`, "Not in the package"). Rain, steam and the focus controls (items 18 to 20) are open in `PLAN.md` and are not in this list: the user decides.

### effect-prices
The price of each effect in milliseconds.
- Done when: one command renders one district on the kit with each candidate effect off and on (shadows, reflections, ambient light, temporal anti-aliasing, atmosphere, many lights, lens) and prints the GPU time difference of each: median and 95th percentile of 600 frames.
- Done when: the prices of the selected set sum to less than the budget of `frame-budget`.
- After: `frame-budget`, `kit-scene`.

### planet-scale
Stable pictures from 0.18 m to 180 km.
- Done when: one command renders a locked camera 1 m from a wall on the far side of the Planet, and the same camera in orbit. Consecutive frames differ by less than the noise floor.
- Done when: the frames of an orbit-to-street descent hold no depth-fight pixels, by a check of consecutive frames with the camera stopped at 20 heights.
- After: `kit-scene`.
- Needs: one kit change, found by `kit-scene`: the kit passes `reversedDepthBuffer` to the renderer when a scene asks for it (`three/kit/runtime/kit.js:67`), with float depth targets in `post.js`. It is off for every other scene, and the kit tests and the conformance of `swarm` and `gravity_lattice` still pass.

### package-serving
`three-host` serves the city package to the scene, with no second process.
- Done when: the scene in a `three-host` slot loads the package through the host, with no `?package=` query and no file server beside it.
- Done when: the host still refuses a path outside its allowed roots, by a test that asks for one.
- Done when: the host's own tests pass, and a Syphon grab of the slot shows the city, by a pixel check.
- After: `kit-scene`. Needs: a change in `three/host/` (an extra read-only root for a slot; `three/host/src/scene.rs:273-276` refuses a link out of the slot folder today).

### approach
One continuous Approach from orbit to Night Exchange and back.
- Done when: one command flies it with frozen inputs and records it.
- Done when: the light flux of each district is equal at every detail level within 5 %.
- Done when: `landmark:exchange` keeps one screen track with no step over 2 px between frames.
- Done when: each detail pair at its switch distance has a FLIP map, and the mean of each is under the limit that the first review round freezes.
- Done when: the flicker numbers of the recording are at or under the limit that the first review round freezes.
- Done when: the statistics of each height band are in the proof, beside the reference statistics of item `references`.
- After: `planet-scale`, `effect-prices`, `references`, `judge-calibration`.

### views
Street, Platform, Ride, Swarm and the high city.
- Done when: each view has one recording with frozen inputs and flicker numbers at or under the limit that `approach` froze.
- Done when: each view has its autocorrelation peaks and its count of reused modules in view.
- Done when: two starts give different pictures on the same geography, by a pixel difference and equal landmark positions.
- After: `approach`, `simulation-core`, `director`, `moving-parts`, `materials`.

### free-flight
The Planet holds on routes that nobody planned.
- Done when: after the freeze, an independent session selects 24 or more new poses on every side of the Planet, both poles included.
- Done when: each frame passes the checks for holes, floating parts and exposed coarse pixels, and a return to a pose gives the same picture.
- Done when: every fault has its cause removed in the generator and the route flown again.
- After: `views`.

### delivery
The frames that Magic receives.
- Done when: with the recorded stream on the show path, Magic's Syphon input shows the scene, by a grab with a pixel check.
- Done when: the interval median, 95th and 99th percentile and a 10-minute run are recorded while `make status` says `fps_trustworthy`, and the run holds 60 fps.
- After: `views`. Needs: Magic (the user's app), a quiet machine.

## Dropped items

- `blender-cost-split` (the ranked split of the Blender frame time): dropped on the user's word of 2026-12-15, "drop the blender cost split". The profile of the live Blender show (BRIEF.md, section 2, first two lines) and the ranked cost table (section 6) are not due. Its two live runs of 16:42 and 16:45 gave no result.
- `blender-baseline` (moving pictures of the Blender show), `material-trial` (one material description for the Blender node graph and the TSL graph) and `blender-reads-package` (the Blender build from the package): dropped on the user's word of 2026-12-15, "we will abandon blender entirely and focus solely on Three.js", and "I'm not sure we even need a blender baseline". Three.js is the only renderer of this city. With them go the path-traced reference stills and the flicker comparison with Blender in `approach` and `views`.

## Assumptions

Each one stands until its test or the user's word removes it.

| Assumption | Source | Test that can remove it |
|---|---|---|
| The target is 60 fps at 1920 x 1080, internal resolution may scale. | The user's decision of 2026-12-02 for Three.js scenes, issue 33. | `frame-budget` and `effect-prices`: if the look does not fit, report the trade with numbers. |
| The numbers in the "Done when" lines (10 %, 5 %, 1 cm, 2 px, 90 %, 40 frames, 24 poses) are start values. | The lead, 2026-12-15. | The first review round of the item: a measured noise floor replaces the start value. |
| The reviewer can open frames and recordings by itself. | Not tested. | `harness`. |
| The mood files and the city references go to no outside service, the Copilot reviewer included. It sees their statistics, not the pictures. | `docs/synth-borg.md`: "Keep them local", "Do not publish the source photographs". | The user's word. |
