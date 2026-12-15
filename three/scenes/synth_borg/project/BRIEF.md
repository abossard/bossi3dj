# SYNTH-BORG in Three.js: one city, one renderer

The user accepted this brief on 2026-12-15. The open items and their proofs are in [TODO.md](TODO.md). Where this brief and an item differ, the item's "Done when" lines hold.

Changed on the user's word of 2026-12-15, "we will abandon blender entirely and focus solely on Three.js". Three.js is the only renderer of this city. The lines on a Blender baseline, a Blender profile, a material description for two graphs, a path-traced reference and a Blender build from the package are removed. The reference pictures can be film pictures of Coruscant at night and of the Blade Runner city.

Changed on the user's words of 2026-12-15, 23:00 and 23:16. Rain and steam are in. The feature set is [FEATURES.md](FEATURES.md), and `tools/feature_check.py` says when it is complete. The foundation comes first; a frame time is a reported number, not a gate; optimization is the last item. The look target is the set of pictures that the user marked on the mood board ([moodboard/direction-1.md](moodboard/direction-1.md)).

Analyze the SYNTH-BORG city as a rendering engineer, a technical artist and a performing VJ.
Build the city in Three.js on `three/kit`. It must reach the look of the target pictures. The target of 60 fps at 1920 x 1080 on this M1 Max is the bar of the last item, `optimization`.
The old Blender city is a source of knowledge, not a bar: read its materials, lights, maps and results, and run it for screenshots when that helps. The result must be of much higher quality than the Blender output.
The goal is hyperrealism (the user's word of 2026-12-15): realistic lighting, surface relief from normal or bump maps, and rooms behind the windows by interior mapping.
Keep one generator and one simulation.
Go deeper, not wider. Add no feature that the old plan and the generators do not hold. Rain and steam are in.

## 1. Start from the raw material

- Read the generator modules in `blender/scenes/synth_borg/` and the arrays they make. Use `docs/synth-borg.md` as a log, not as a source.
- The built Blender scene is recorded as data (item `scene-readout`, accepted). Run Blender again only for a readout or for screenshots.
- Study the reference originals at their own aspect ratios: `studio/local/synth-borg/city-references` and the mood folder (path: open input).
- The reference pictures for four height bands (orbit, high flight, roof height, street) are indexed (item `references`, accepted). The targets are the 39 pictures that the user marked (`moodboard/direction-2.md`, with four look axes); no real night photograph is a target. Keep all references local.

## 2. Measure before the design

- Measure the frame budget of the kit's Syphon path and report it with the machine load. No item waits for it.
- Each proof reports the price of its effect in milliseconds. A price is a report, not a gate: a number over the budget, or a missing budget, is a warning in the proof. When documents cannot decide, build two candidates and keep the measured one.
- Change physics, motion or control only where a measurement shows the cost or the gain.

## 3. One city package

- Define a renderer-neutral city package: geometry batches, stable IDs, lamp runs, the city section, material recipes in metres, control ranges and simulation events. Three.js reads the package.
- Derive the far lights from the package, not from a built Blender scene.
- Build the materials as TSL graphs from the material recipes of the package, in metres.
- Run the simulation with a fixed step and interpolate for the picture. Prove a port against state traces of `Fabric` at a diagnostic seed.
- Write a kit scene module. Add its rows to `osc/contract.json` first. Ask the kit's writer for what is missing.

## 4. The Approach first

- Solve scale first: depth from 0.18 m to 180 km, positions relative to the camera.
- Make each coarser detail level the filtered sum of the finer one: same light flux, mass, positions and IDs. Use one atmosphere from orbit to street.
- Build one continuous Approach from orbit to Night Exchange and back. Then the eight held views (Orbit, Night Exchange, Ride, Street, Platform, Swarm, Skyline, Power grid) from the same package.
- Free flight must hold on every side of the Planet.

## 5. Proof that does not depend on the builder or the user

- References: compare statistics for each height band: share of near-black pixels, luminance spread, spacing and colour of lights.
- Approach: on one descent with frozen inputs, measure the light flux of each district at each detail level, the screen track of `landmark:exchange`, and the difference of each detail pair at its switch distance.
- Motion: judge recordings, not stills. Report flicker numbers for locked shots, slow pans and the Approach.
- Repetition: for every view, report the autocorrelation peaks of the frame and the count of reused modules in view. Two starts must give different pictures on the same geography.
- Unseen poses: after the freeze, an independent session selects new routes on every side of the Planet. Fix causes in the generator, never for one view.
- Judge: the Copilot worker with one frozen rubric for each round. First measure its detection rate on frames with planted faults: a forced detail pop, a tiled texture, a missing shadow, a floating part. Count a verdict only when it names pose, crop and fault, and a number or a matched crop confirms it.
- Delivery: measure the frames that arrive in Magic through Syphon. Report the median, 95th and 99th percentile interval and a 10-minute run. Publish frame rates only when `make status` says `fps_trustworthy`.

## 6. Deliver

- First the package definition and the proof plan (done). Then the Approach and what it needs. Then surfaces, lights, moving parts, rain, steam and the other views. Optimization last.
- Mark each finding with its evidence level or its source. Catalog each assumption with the test that can remove it.
- Keep review scripts in the repository. Keep captures and references out of Git. Use test ports and test Syphon names only.
