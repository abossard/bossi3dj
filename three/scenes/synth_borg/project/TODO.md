# SYNTH-BORG in Three.js: open items

The task is in [BRIEF.md](BRIEF.md). This file is the single list of open items. Accepted items are in [TODO.DONE.md](TODO.DONE.md).

The feature set is in [FEATURES.md](FEATURES.md). Each feature belongs to exactly one item. `.venv/bin/python three/scenes/synth_borg/tools/feature_check.py` fails when a source entry has no feature, or a feature has no item. The city is complete when `feature_check.py --complete` passes.

## How an item closes

An item closes on a level 1 proof: one command that a person can run again, that exercises the result the way the show or the user does, and whose output shows every "Done when" line.

1. **Build.** One session takes one item. Scripts go to `three/scenes/synth_borg/tools/` or `tests/`. Raw output goes to `<item>/traces/`. Frames, recordings and built files go to `<item>/artifacts/`.
2. **Claim.** Write `<item>/proof/PROOF.md`: each "Done when" line, the one command, the output of two runs, and for each number the trace file it comes from.
3. **Review.** The lead starts a Copilot reviewer as a tuios pane:
   `python3 tools/copilot_run.py pane <item>-review 'Read three/scenes/synth_borg/project/REVIEW.md. Review item <item>, round 1.' 'shell(.venv/bin/python:*)' 'shell(git rev-parse:*)' 'shell(cmp:*)' 'shell(shasum:*)' 'shell(ffprobe:*)' 'shell(ffmpeg:*)'`
4. **Consult.** The reviewer writes `<item>/proof/review-<round>.md`. On `REJECTED` the builder removes the cause, and the lead asks the same pane for the next round: `tuios ask-agent -w <item>-review 'Round 2.'`
5. **Close.** On `ACCEPTED` the reviewer moves the entry to `TODO.DONE.md`. Only the reviewer moves an entry.
6. **Commit.** The lead commits the files of the accepted item to `main` at once, by path. The user's word of 2026-12-15: "all stuff has to go to main branch quickly after every check and verification". In the same commit, the lead sets the rows of the item in `FEATURES.md` to `done`, with the path of the review file as evidence, and runs `feature_check.py`.

## Limits for builders

- All sessions are tuios panes in this checkout, on branch `main`. No worktree, no commit, no branch change: the lead commits by path, right after an item is accepted.
- Write only under `three/scenes/synth_borg/`. Every other area is read only unless the item's "Needs" line names it.
- Python runs as `.venv/bin/python`. A GPU job runs as `python3 tools/gpu_lock.py run --owner <pane name> -- <command>`. Use the test ports and test Syphon names only.
- Blender is not the renderer of this city (the user, 2026-12-15). A pane may read every Blender file and result, and may run Blender for a readout or for screenshots: one instance at a time, through `python3 tools/gpu_lock.py run --owner <pane name> -- <command>`, with no window dialog for the user, on the test ports. The user's word: "drop running blender, but you can learn, invesgiate and take all informaion requied, even run ot for screenhots, thats fine too, but what you build has to be much higher quality anyways". The generator modules in `blender/scenes/synth_borg/` stay the source of the city package, and they run in plain Python.
- The mood folder and `studio/local/synth-borg/city-references` stay on this machine: compute on them locally, send them to no outside service, copy them to no tracked folder.
- When `PROOF.md` of an item is ready: `tuios send-agent-message -w borg-lead 'PROOF READY <item>'`. Mail from the lead directs the next step.
- At 30 % context, write `<item>/proof/HANDOVER.md` (state, open points, exact commands) and send `HANDOVER <item>` to the lead.

## Open items

Items with no "After" line can run in parallel. The "After" lines give the order. In short:

1. Measures and tools, with no wait: `frame-budget`, `judge-calibration`.
2. The base: `kit-scene`, then `geometry-coverage`, `planet-scale`, `package-serving`, `effect-prices`, `anti-aliasing`.
3. What the Approach needs: `geometry-coverage`, `far-lights`, `atmosphere`. Then `approach`.
4. The city at roof and street height: `materials`, `lighting`, `director`, `moving-parts`, then `rain`, `steam`, `live-controls`.
5. `views`, then `look-review`, `free-flight`, `scene-page`.
6. `delivery`, `show-package`.
7. Changes of motion from the old plan: `camera-weight`, `swarm-flight`, `subject-choice`.
8. `optimization`.
9. `focus`.

The user's word of 2026-12-16: "yes, we build focus, camera-weight, smwar-flught, subject0choice and scene-page"; "for the other things, we have to expaient and do visual rating" (the map `night_blocks` in `far-lights`, the carry form of the package in `show-package`); "we can use over 200'000 in AI Credits". A visual rating is a frame set of each option at the same poses, rated by the calibrated judge with a frozen rubric line, and shown to the user, who can overrule it.

The foundation comes first: each feature complete, correct and verified. A proof reports each frame time, price and budget. A number that misses the budget, or a budget that is missing, is a warning: the proof names it in a section `Warnings` with the numbers, the reviewer copies it to the review file and does not reject for it, and the lead reports it to the user. The user can make a warning a blocker later (the word of 23:20: "missing frame budget is a warning, not a blocker at the moment"). The target of 60 fps at 1920 x 1080 is the bar of `optimization` only. The user's words of 2026-12-15, 23:16: "dont stress about frmae budget too much, repot on it, but dont block about it" and "we can always opimize later, of the foundation is solid".

### judge-calibration
How well the Copilot judge finds faults in pictures.
- Done when: a set of 40 or more frames exists, half clean and half with one planted fault each (forced detail pop, tiled texture, missing shadow, floating part), with an answer file that the judge cannot read.
- Done when: one command runs the judge on the set and prints hits, misses and false alarms for each fault class.
- Done when: a second run agrees with the first on 90 % or more of the frames.
- After: `harness`.

### materials
The surfaces of the city as TSL graphs: relief, rooms behind the windows, wet paving.
- Done when: each material recipe of the package has a TSL graph that is made from the recipe, in metres, with relief (a normal or bump input) where the recipe has relief.
- Done when: a facade shows rooms behind its windows by interior mapping: between two camera positions 2 m apart, the room content moves against the window frame, by a pixel check on matched crops.
- Done when: frames at street height and at roof height, at full size, hold no flat face without texture over 10 % of the frame, by a local contrast number and by the judge with the frozen rubric line `detail`.
- Done when: dark and far panes use a cheap recess that depends on the view, and near panes use mapped rooms. The two forms at the switch distance differ by less than the limit that the first review round freezes (`PLAN.md`, item 14b).
- Done when: the proof gives the GPU time of the materials with relief and rooms off and on: median and 95th percentile of 600 frames.
- Done when: the keys `mass` (coarse blocks, `materials.py:477-489`) and `planet` (the ground, `materials.py:428-446`) have a graph too, and each lamp key has its sealed glass with lens relief (`materials.py:291-303`). Windows emit on facades and on the coarse blocks.
- Done when: with the wet coat at 0, at the default and at 1 in one street view, pools gather in the ruts and at the kerb and not on the crown of the road, by a pixel number at 3 low and 3 high places.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `kit-scene`, `judge-calibration`.
- Added by the lead on 2026-12-15. `material-trial` went out with Blender, and the scene code has no relief, no rooms, no shadow and no haze yet (`first-look-round1.md`). The user's word: "it lacks realistic lighting, bump maps, inside mapping and all that ... Hyperrealism is the goal". The lighting parts are in `effect-prices`.

### moving-parts
The parts that the simulation moves or makes in each frame: the vehicles with their lamps, the lift and the door of Night Exchange, the commuters, the Swarm gliders, and the ribbons of sparks and transfer light.
- Done when: one command plays 60 s of the simulation trace in the scene and records it. Each kind of part is in view, by a pixel difference against the same frame with that kind off.
- Done when: the drawn position of each vehicle equals the trace within 1 cm, and each vehicle lamp is on its lamp mount of the package.
- Done when: the proof gives the GPU time of each kind.
- Done when: the played trace holds each event kind of `catalog.py` `EVENTS` that the simulation makes (a `disrupt`, a `signal` and one effect of each kind are in its control stream), and the proof names the frame that shows each.
- Done when: each vehicle shows its three detail levels by its size on screen (`runtime.py:207-213`), and the lamps of a charged vehicle stay brighter for the time of the trace heat (afterglow).
- Done when: the lights of the four nearest vehicles and of the two lift cars light the ground (`lighting.py:192-213`, `runtime.py:147-149`), by a pixel difference with them off.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `simulation-core`, `kit-scene`.
- Added by the lead on 2026-12-15 from the root `PLAN.md` (items 4, 8, 14 and 16). The package does not hold the gliders and the ribbons (`city-package/proof/PACKAGE.md`, "Not in the package"). Rain and steam have their own items (`rain`, `steam`), and the focus controls are in `focus`.

### effect-prices
The price of each effect in milliseconds.
- Done when: one command renders one district on the kit with each candidate effect off and on (shadows, reflections, ambient light, temporal anti-aliasing, atmosphere, many lights, lens) and prints the GPU time difference of each: median and 95th percentile of 600 frames.
- Done when: the proof reports the sum of the prices of the selected set against the budget of `frame-budget`, and the trade in numbers.
- After: `kit-scene`.
- Changed on the user's words of 2026-12-15, 23:16 ("dont stress about frmae budget too much, repot on it, but dont block about it"): the sum is a report, not a gate, and the item does not wait for `frame-budget`.

### package-serving
`three-host` serves the city package to the scene, with no second process.
- Done when: the scene in a `three-host` slot loads the package through the host, with no `?package=` query and no file server beside it.
- Done when: the host still refuses a path outside its allowed roots, by a test that asks for one.
- Done when: the host's own tests pass, and a Syphon grab of the slot shows the city, by a pixel check.
- After: `kit-scene`. Needs: a change in `three/host/` (an extra read-only root for a slot; `three/host/src/scene.rs:273-276` refuses a link out of the slot folder today).

### atmosphere
One air from orbit to street: the limb with its cloud deck, distance mist, light-absorbing smog, a low fog layer, the night sky, the companion planets.
- Done when: the limb, the mist and the night sky are TSL graphs made from `materials.py:513-539`, `materials.py:219-234` and `materials.py:624-647`, with the rows `fog`, `haze` and `stars` as inputs. The scene draws the bodies Limb, Relay and Ember of `manifest.json` (`bodies`).
- Done when: in the orbit frame, the edge of the Planet differs from a fitted circle by less than 1 px. The first look had a ragged limb. Relay or Ember is in one frame at its position of `runtime.py:172-175` within 2 px, and it is darker through the air at street height than from orbit.
- Done when: one command renders the four height bands with the air off, at the default and heavy, in identical views. At roof height and at street height the mean luminance falls from off to default to heavy. No two rows of a frame that are next to each other differ by more than the limit that the first review round freezes (no hard layer, no grey veil). At orbit the three frames differ by less than the noise floor.
- Done when: at street height the mist is denser near the ground than 600 m above it (`materials.py:223`), by the contrast of far lamps at the two heights.
- Done when: stars show in the sky at orbit and at street height, and their count is 0 with `stars` at 0.
- Done when: on a descent of 20 heights with frozen inputs, the mean luminance of consecutive frames has no step over the limit that the first review round freezes (one air, no switch).
- Done when: the proof reports the scene GPU time with this part off and on: median and 95th percentile of 600 frames, with the machine load.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `kit-scene`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (item 19, first half), `BRIEF.md` section 4 and `approach/proof/STAGE1.md` (section 5, rows 5 and 6).

### far-lights
The lights of the city from far away: the same streets at every height.
- Done when: the ground, the planet batches and the coarse batches show the far light of `far/orbital.bin` and the district light as TSL graphs made from `materials.py:236-259` and `materials.py:455-463`, and the street shows its glow from a distance (`materials.py:591-608`).
- Done when: one command renders 30 heights from 30 km to 2 km with frozen inputs. At each height the lit pixels of the frame, projected to Planet directions, agree with the orbital image: correlation 0.8 or more. The frame at 19 km holds 200 or more separate light spots. The first look had none.
- Done when: the amber trunk keeps its place: its centre line in the frames of the 30 heights, projected to the Planet, moves by less than 50 m.
- Done when: for the map `night_blocks`, which no material of the old city reads, the proof gives frames with and without a graph that reads it, at the same poses from orbit to roof height, and their visual rating. The rating decides if the graph stays or the package drops the map.
- Done when: the proof reports the scene GPU time with this part off and on: median and 95th percentile of 600 frames, with the machine load.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `kit-scene`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (items 9 and 10b) and `approach/proof/STAGE1.md` (section 5, row 1). The equal flux of the levels stays in `approach`.
- Changed by the lead on 2026-12-16, 01:10 (decision by information: mail 153 of `borg-far`, `traces/switch-1.json`, level 2, not reviewed): the far image may get one view weight g(view angle) that makes it emit by direction like the geometry (windows on walls send flux sideways and down, the far image sent it up the same in every direction: about 10 x step at the switch near the vertical). Rule 2 of `approach/proof/STAGE1C.md` stays for the flux of a district. Conditions: one g for all districts and all heights, a function of the view angle only; a tool in the repo fits g from the package geometry, two runs give the same bytes; the proof gives the step of the picture at the switch (geometry only against far only, same pose) before and after g, at the six heights; the proof gives the flux that g sends to the upper half space against the flux of the geometry, and names the difference.
- Changed by the lead on 2026-12-16, 01:52 (mail 188 of the second `borg-far` pane; numbers level 2, not reviewed). (a) Decision by information: the graph that reads `night_blocks` stays and is the default (`night-blocks-round1.md`: with 2, without 0, equal 4; 696 against 4,037 spots at 19 km). (b) Decision by information: the correlation line and the trunk line are measured from 30 km down to the height of the first fine patch in view (3,845 m in run 2). Below it, the light layout changes at the fine switch because the far image is planet + coarse + local and 67 % of the fine window flux is in families with no coarse form: that is the equal look of the levels, a fault of the package and of stage 2 of `approach`, not of the far graph. The proof still gives both numbers for all 30 heights down to 2 km and names the step at the fine switch as a warning for `approach`. (c) Condition 2 of the line of 01:10 also allows a fit of g from rendered emission frames of the package geometry (one g, view angle only), if the fit poses are not the poses of the proof and two runs give the same g table within a stated tolerance.
- Changed by the lead on 2026-12-16, 04:05 (mail 264; decisions before round 1, so that no review must reject). (a) By information: the correlation line and the trunk line compare light with `far/orbital.bin`, which is linear radiance (`approach/proof/STAGE1C.md`, rule 2 and 3). So both are measured on the linear light of the frame, before exposure and tone mapping. The bars stay: 0.8 and 50 m. The proof gives the noise floor of each (two runs at the same pose) and keeps the tone-mapped numbers as a second table. The ring fix and the `night_blocks` graph stay. (b) By information: the street glow (`materials.py:591-608`) takes its factors from the Blender source with file and line (`materials.py`, `runtime.py`, the drivers of `/vj/city_glow`), not a new hand number; the proof shows the glow by a pixel difference against glow off at a pose that the entry names. (c) By information: `DISTRICT` gets a source: the Lambert rule (reflected radiance = albedo x mean radiance of the lower half space x share, factor 1, with that mean measured from the package light at the face), or the bounce map of the package if it holds one; the proof names the source and gives the share of the district light at each stored pose.
- Changed by the lead on 2026-12-16, 05:36, for round 2 (finding 4 of `far-lights/proof/review-1.md`; decision by information, the same reason as (b) of 01:52): the correlation line holds at each height where the far weight w is over 0; a height with w = 0 shows only geometry, and its numbers go to the warning for `approach`. No bright cluster may carry the number: the proof gives at each height the correlation of the whole frame and of the frame without the Night Exchange cluster (a mask that the proof defines), both 0.8 or more, and the same at a second place away from Night Exchange (for example lon +35 degrees) at 3 heights with w over 0. The lit-pixel mask is defined in linear light, not by a code value.
- Changed by the lead on 2026-12-16, 06:40, for round 2 (mail 344, `tools/far_lights_parts.py`, `artifacts/parts-1/parts.json`, level 2; decision by information): the correlation line tests the place of the far light, so it is measured on the far light before the four look parts that change brightness and not place (gain of channel A, district light, `night_blocks`, view weight g), at each height where w at the nadir is 0.5 or more: whole frame, without the Night Exchange cluster, and at the second place, each 0.8 or more. The four parts keep their own checks (the `night_blocks` rating, the conditions of g of 01:10, the district share). The proof also gives the correlation with all parts on, for each height, as a second table. Heights with w at the nadir under 0.5 show mostly geometry: their numbers go to the warning for `approach` and `city-package` (the geometry layout does not match the far image away from Night Exchange). The trunk line stays on the full look.

### anti-aliasing
A stable picture: no pixel crawl on small lights, window grids, rails and edges.
- Done when: one command records 10 s at full size of a locked shot and of a slow pan at orbit, at roof height and at street height, with anti-aliasing off and on. With it on, the flicker numbers of `blender/review/video_flicker.py` are at or under the limit that the first review round freezes, and under the numbers with it off.
- Done when: fine detail stays: the local contrast of a static crop with it on is 90 % or more of the value with it off. A moving light leaves no trail longer than 2 px, by a difference of consecutive frames.
- Done when: the judge finds no crawl in native crops of far lights, a window grid and a rail.
- Done when: the proof reports the scene GPU time with this part off and on: median and 95th percentile of 600 frames, with the machine load.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `kit-scene`. Needs: the kit's writer. The kit owns anti-aliasing (`three/kit/API.md`, "What the kit owns").
- Added by the plan on 2026-12-15 from the root `PLAN.md` (item 21).

### approach
One continuous Approach from orbit to Night Exchange and back.
- Done when: one command flies it with frozen inputs and records it.
- Done when: the light flux of each district is equal at every detail level within 5 %.
- Done when: `landmark:exchange` keeps one screen track with no step over 2 px between frames.
- Done when: each detail pair at its switch distance has a FLIP map, and the mean of each is under the limit that the first review round freezes.
- Done when: the flicker numbers of the recording are at or under the limit that the first review round freezes.
- Done when: the statistics of each height band are in the proof, beside the reference statistics of item `references`.
- After: `planet-scale`, `effect-prices`, `references`, `judge-calibration`.
- After (added by the plan on 2026-12-15, for the features that the Approach needs): `geometry-coverage` (no hole on the path), `far-lights` (the city light from orbit), `atmosphere` (one air from orbit to street, the limb, the bodies).

### lighting
The lights of the package light the city: fixtures, lamp pools, lamp runs, bounce, shadows, reflections, bloom.
- Done when: each fixed fixture group of `lights/fixtures.json` lights its place (26 groups, the moon and the lamp pools included; the 6 vehicle and lift groups are in `moving-parts`): a frame pair with the group off and on differs around its positions, and the difference has the fixture colour within the limit that the first review round freezes.
- Done when: the 18 lamps nearest to the camera, from the lamp posts and the lamp sockets, light the ground by the rule of `lighting.py:163-182`. On a camera move of 500 m at street height, no frame pair has a luminance step over the limit that the first review round freezes.
- Done when: a street with a lamp run is brighter within 10 m of the run than with the runs off, and the bounce atlas makes a wall beside a lamp post brighter (`materials.py:192-211`), each by a pixel number.
- Done when: the light field of the simulation drives the windows and the street lamps: after a `signal` event of the trace at one junction, the pixel sum of that junction rises first and the sums of its neighbours rise later, in the order of the `pulse` events. The other circuits stay within the noise floor.
- Done when: a canopy pillar and a waiting figure of the platform (`exchange.py:428`) have a shadow from a fixture with the `shadow` flag: the pixels in the shadow are darker than the pixels beside it. The platform floor shows the door light as a reflection, by a frame pair with reflections off and on.
- Done when: bloom changes only the pixels around lamps over its threshold (`build.py:156-170`), by a frame pair.
- Done when: the proof reports the scene GPU time with this part off and on: median and 95th percentile of 600 frames, with the machine load.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `kit-scene`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (items 3, 4 and 8), `scene-readout` (208 lights) and `approach/proof/STAGE1.md` (section 5, rows 4, 7 and 8). No item held the lights.

### rain
Rain that falls in the world.
- Done when: rain falls in world space with wind. Between two camera positions 2 m apart at one time, near drops move more on the screen than far drops. When the camera turns by 10 degrees, each drop keeps its world position within 2 px of its projection.
- Done when: no drop falls under a roof of the city section (`section.py:169`): the drop count is 0 in 3 sheltered places and over 0 in 3 open places. The paving of the sheltered places is drier, by a pixel number of the wet coat.
- Done when: splash rings show in open pools where drops land, and none under a roof. A drop near a lamp is brighter than a drop in the dark, by the ratio that the first review round freezes.
- Done when: from the poses of Street, Ride and Platform, the drop count is 0 with `rain` at 0 and rises from the default (0.36) to 1.
- Done when: the proof reports the scene GPU time with this part off and on: median and 95th percentile of 600 frames, with the machine load.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `materials`, `lighting`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (item 18). The user's word of 2026-12-15, 23:00: "Yes to Rain, Steam". The old city had streaks fixed to the camera (`runtime.py:240-248`).

### steam
Steam from the street vents and dark smoke from the working stacks.
- Done when: the package holds the street vents (`section.py:118-126`, 2 on each of 59 street edges) and the stacks (`high_city.py:204-213`), and two runs of `tools/city_package.py` give the same hashes.
- Done when: steam rises after a local surge: in the played trace, when the street circuit of a junction passes the level that the first review round freezes, steam starts at the vents of that junction within 2 s and then fades. By a pixel difference at the vent with steam off and on.
- Done when: each plume starts within 1 m of its vent or stack of the package, by projection. The smoke of a stack is darker than the same pixels with smoke off, and its axis is within 15 degrees of the wind of `rain`.
- Done when: the subject stays clear: in the poses of Street and Platform, the contrast of the subject area with steam on is 80 % or more of the value with steam off.
- Done when: the proof reports the scene GPU time with this part off and on: median and 95th percentile of 600 frames, with the machine load.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `atmosphere`, `moving-parts`, `rain`. Needs: a change of `tools/city_package.py` (the tool of the accepted item `city-package`).
- Added by the plan on 2026-12-15 from the root `PLAN.md` (items 12 and 19). The user's word of 2026-12-15, 23:00: "Yes to Rain, Steam". The old city had no steam and no smoke.

### live-controls
Each control row of the old city works live in the Three.js city.
- Done when: each of the 25 rows of the Blender scene `borg` names `synth_borg` under `three.scenes` in `osc/contract.json`, with one sentence for its effect, and `make osc-sync` and `make osc-test` pass.
- Done when: the scene runs the simulation of `sim/` with the fixed step and gives it the rows and the trigger edges. With one recorded control stream that holds each trigger, replayed at a fixed step, the state trace of the scene equals the trace of Python `Fabric` with the same stream: same event order, positions within 1 cm.
- Done when: `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` reports an effect for each of the 31 rows: a number that moves between the minimum and the maximum of the row. For a look row it is a pixel number, for a simulation row a state number, for a camera row the pose.
- Done when: the control page of the slot shows a fader or a pad for each of the 31 rows.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `director`, `moving-parts`, `materials`, `lighting`, `atmosphere`, `rain`. Needs: the kit's writer for the contract rows.
- Added by the plan on 2026-12-15. 15 of the 25 rows have no `three.scenes` entry for this scene today, and the proved trace of `simulation-core` uses the contract defaults only.

### views
The eight held views of `camera.py` `SHOTS`: Orbit, Night Exchange, Ride, Street, Platform, Swarm, Skyline and Power grid.
- Done when: each view has one recording with frozen inputs and flicker numbers at or under the limit that `approach` froze.
- Done when: each view has its autocorrelation peaks and its count of reused modules in view.
- Done when: two starts give different pictures on the same geography, by a pixel difference and equal landmark positions.
- Done when: the proof reports the scene GPU time of each view: median and 95th percentile of 600 frames, beside the budget of `frame-budget`.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `approach`, `simulation-core`, `director`, `moving-parts`, `materials`, `lighting`, `rain`, `steam`, `live-controls`.
- Changed by the plan on 2026-12-15: the view list is the list of `SHOTS` (before: "Street, Platform, Ride, Swarm and the high city").

### free-flight
The Planet holds on routes that nobody planned.
- Done when: after the freeze, an independent session selects 24 or more new poses on every side of the Planet, both poles included.
- Done when: each frame passes the checks for holes, floating parts and exposed coarse pixels, and a return to a pose gives the same picture.
- Done when: every fault has its cause removed in the generator and the route flown again.
- Done when: one command sets a free pose (position in 64-bit world metres, aim, lens) in the running scene, and the 24 poses use this path.
- After: `views`.

### delivery
The frames that Magic receives.
- Done when: with the recorded stream on the show path, Magic's Syphon input shows the scene, by a grab with a pixel check.
- Done when: the interval median, 95th and 99th percentile and a 10-minute run are recorded. The proof records `load_1m` and `fps_trustworthy`; a false value is a warning. The proof reports the frame rate; 60 fps is the bar of `optimization`.
- After: `views`, `package-serving`. Needs: Magic (the user's app).

### look-review
The look of each height band reaches the target pictures of the user.
- Done when: for each band (orbit, high flight, roof height, street), three frames at full size come from the recordings of `approach` and `views`. The calibrated judge, with the frozen lines of `rubric-first-look.md`, gives each frame an overall score of 4 or more and a mood score of 4 or more, with no failed line. The first look gave 3, 2, 2 and 1.
- Done when: for each band, the command of `references` prints the statistics of the three frames inside the range of the target pictures of that band (`moodboard/direction-2.md`).
- Done when: the judge puts each frame above the frame of the old Blender city at the same pose (the stills of the mood board and of `specimen`).
- After: `views`, `judge-calibration`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (items 1 and 23) and the user's marks on the mood board. The mood files go to no outside service: the judge sees the project's own frames, and the targets enter as statistics.

### scene-page
The page of the slot: street map, entities, effect pads.
- Done when: one command compares the entity records of a JavaScript catalog with `catalog.py` `Catalog` at seed 1: equal IDs, positions within 1 cm, and the `boarding` event after each arrival at a station.
- Done when: the page shows the street map with the stops and the moving vehicles, and answers a query by ID and a query by place.
- Done when: each effect kind (particles, impact, shot, explosion) starts from the page at an entity, and its event is in the trace and its sparks are in the picture.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `live-controls`. Needs: the kit's writer for the page of the slot.
- Added by the plan on 2026-12-15 from `server.py`, `control.html` and `catalog.py`. The user decided on 2026-12-16 to build it.

### show-package
The prepared show holds the Three.js city.
- Done when: Show Studio prepares a show with the host, the built scene, the city package and the Magic project, and the file, signature and relocation checks pass on the moved folder.
- Done when: started from the moved folder with no checkout, Magic's Syphon input shows the city, by a grab with a pixel check, and one control row from Magic changes the picture.
- Done when: with one required file removed from a test copy, the preparation stops and the previous show still verifies.
- Done when: the proof builds two or more forms to carry the 2.77 GB package, and gives for each the size, the copy time, the load time and frames at the same poses with their visual rating. The numbers and the rating select the form.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `delivery`. Needs: `studio/`, Magic (the user's app). The city package is 2.77 GB.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (item 24 and "Acceptance").

### camera-weight
Flight and tracking are slower and heavier.
- Done when: on the Ride recording of `views` with the same frozen inputs, the largest camera speed, acceleration, aim rate and roll rate across turns, arrivals and stops are under the numbers of that recording, by the share that the first review round freezes.
- Done when: after a pulse, the light of the vehicle rises in the same step and its thrust rises later, by the delay in the trace. A loaded vehicle brakes over a longer distance and turns more slowly than an empty one.
- Done when: the change is in the Python simulation and in the port, and `tools/sim_check.mjs` passes on the new trace.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `director`, `views`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (item 15). `BRIEF.md` section 2 holds: change motion only where a measurement shows the gain. The user decided on 2026-12-16 to build it.

### swarm-flight
The Swarm flies as local Boids with mass.
- Done when: each of the 12 x 128 members has a position and a velocity, with separation, alignment, cohesion and a limit of acceleration. One command prints for 180 s at seed 1 the smallest spacing, the speed, the stopping distance, and the time to split in two colours after a `disrupt` and to join again.
- Done when: the same flight at two masses with equal thrust shows a later start, a longer braking distance and more bank at the larger mass. A replay at the same seed gives the same trace.
- Done when: the Swarm view keeps the measured centre of the flock inside the frame, and the proof reports the time of one simulation step.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `moving-parts`, `views`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (item 16). Today a flock follows its path on a spring (`fabric.py:189-216`). The user decided on 2026-12-16 to build it.

### subject-choice
The Director selects the next subject by interest.
- Done when: the Director scores arrivals, vehicles, windows, pulse fronts, landmarks and flocks from the scene state, the recent views and the control rows, and its log names the reason for each choice. Two performance histories on the same city give different choices.
- Done when: in 180 s no selected pose has a blocked line to its subject, by `section.py` `clear`. After the camera settles, the distance of the subject from its target point in the frame falls, and no frame pair has a camera step over the limit of `director`.
- Done when: the held views of `/vj/city_view` and the rider of `/vj/rider` still hold. In 10 minutes the passenger transfer, a gallery and a deep cut are each selected once or more.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `director`, `views`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (item 17). The user decided on 2026-12-16 to build it.

### optimization
The complete city at 60 fps at 1920 x 1080.
- Done when: one command plays the frozen inputs of the Approach and of each view on the show path at internal resolution 1.0 while `make status` says `fps_trustworthy`. Each holds 60 fps: no missed frame in 60 s, by the Syphon arrival times.
- Done when: the proof ranks the costs by measured time and memory (simulation, scene updates, geometry, draw, each effect, Syphon), and gives the numbers before and after each change, one change at a time.
- Done when: no change costs picture quality: the frames of the recordings differ from the frames before by less than the FLIP limit of `approach`, and the scores of `look-review` do not fall.
- Done when: the checks of `delivery` and `show-package` pass again on the result. If the look does not fit into 60 fps, the proof gives the trade in numbers and the user decides.
- Done when: the frame budget is measured again on a quiet machine (`load_1m` under 10), after `frame_budget.py` has the three changes that the review of `frame-budget` names (`frame-budget/proof/review-1.md`, findings 1 to 3: build the probe again when its sources are newer, start the tiers at 0, check the tiers around the last passing tier). At load 10 to 60 the accepted result is: no 60 fps budget, 7.75 ms at 30 fps.
- After: `show-package`, `look-review`, `free-flight`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (item 25) and the user's words of 2026-12-15, 23:16: "we can always opimize later, of the foundation is solid".

### focus
Focus tracking and tilt-shift controls.
- Done when: the focus follows the subject of the view (door, vehicle or flock), and new rows of `osc/contract.json` set autofocus, focus, aperture and the tilt-shift centre, width, angle and strength, from the page and from Magic.
- Done when: the default is subtle, one setting gives a neutral lens, and no frame has a hard line at the edge of focus, by the judge on native crops.
- Done when: the proof reports the scene GPU time with this part off and on: median and 95th percentile of 600 frames, with the machine load.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `views`, `anti-aliasing`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (item 20). The user decided on 2026-12-16 to build it.

## Dropped items

- `blender-cost-split` (the ranked split of the Blender frame time): dropped on the user's word of 2026-12-15, "drop the blender cost split". The profile of the live Blender show (BRIEF.md, section 2, first two lines) and the ranked cost table (section 6) are not due. Its two live runs of 16:42 and 16:45 gave no result.
- `blender-baseline` (moving pictures of the Blender show), `material-trial` (one material description for the Blender node graph and the TSL graph) and `blender-reads-package` (the Blender build from the package): dropped on the user's word of 2026-12-15, "we will abandon blender entirely and focus solely on Three.js", and "I'm not sure we even need a blender baseline". Three.js is the only renderer of this city. With them go the path-traced reference stills and the flicker comparison with Blender in `approach` and `views`.

## Assumptions

Each one stands until its test or the user's word removes it.

| Assumption | Source | Test that can remove it |
|---|---|---|
| The target is 60 fps at 1920 x 1080, internal resolution may scale. It is the bar of `optimization` only; no other item waits for a budget. | The user's decision of 2026-12-02 for Three.js scenes, issue 33, and the user's words of 2026-12-15, 23:16. | `optimization`: if the look does not fit, report the trade with numbers. |
| The numbers in the new items (0.8, 200 spots, 50 m, 1 px, 90 %, 80 %, 2 px, 1 m, 15 degrees, 2 s, 500 m, 600 m, 10 s, a score of 4) are start values. | The plan, 2026-12-15. | The first review round of the item: a measured noise floor replaces the start value. |
| The judge with a frozen rubric line can rate two options of one look (with and without `night_blocks`, two carry forms of the package). | The lead, 2026-12-16. | The calibration numbers of `judge-calibration`, and the user's own rating of the first frame set. |
| A fixture group is the fixture name without `Borg.` and without its numbers (32 groups). | `tools/feature_check.py`, `fixture_group`. | A group key in `lights/fixtures.json`. |
| The numbers in the "Done when" lines (10 %, 5 %, 1 cm, 2 px, 90 %, 40 frames, 24 poses) are start values. | The lead, 2026-12-15. | The first review round of the item: a measured noise floor replaces the start value. |
| The reviewer can open frames and recordings by itself. | Not tested. | `harness`. |
| The mood files and the city references go to no outside service, the Copilot reviewer included. It sees their statistics, not the pictures. | `docs/synth-borg.md`: "Keep them local", "Do not publish the source photographs". | The user's word. |
