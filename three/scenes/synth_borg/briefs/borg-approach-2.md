# Pane borg-approach-2: item approach, stage 1c

You take over the item `approach` of `three/scenes/synth_borg/project/TODO.md` from the pane `borg-approach` (closed at its context limit). Stage 1c finishes the flux line of the item at its source in the generators: "the light flux of each district is equal at every detail level within 5 %". It needs no scene file and no GPU. Stage 2 (the look in the scene) comes later by mail.

The user's words of 2026-12-15: "we can always opimize later, of the foundation is solid". Hyperrealism is the goal. The target pictures and the look axes are in `project/moodboard/direction-2.md`.

1. Read `project/approach/proof/HANDOVER.md`, `STAGE1B.md` (all) and `STAGE1.md` (sections 2 and 5). Read in `TODO.md` the sections "How an item closes" and "Limits for builders", the order paragraph of "Open items" and the entries `approach` and `far-lights`. Read section 6 of `project/city-package/proof/PACKAGE.md` (the light files).
2. Cause 4, the far image. Today the far share differs from the geometry share in 552 of 600 districts: `beacons.collect` scales lamp colours to a peak of 1, limits the gain, divides by the local peak, multiplies by the network exposure and compresses (`expose`). None of these steps keeps flux. Two designs can remove this. Build both far enough to measure them, and keep the one that the numbers support (decision by options):
   - Design A: keep the look steps in the image, then scale each district of the image back to its geometry flux. Measure the step of the scale factor across each district border too: a visible border in the orbit image is a fault.
   - Design B: the far image is the filtered linear sum of the geometry emission, by the same rule as `lights/emission.bin`, in a number form that holds its range (name the unit and the encoding). The look steps leave the data: the scene applies exposure and tone mapping to all levels alike. If the network exposure holds information that the geometry does not hold, keep it as a separate layer and say what it means.
   The lead expects design B to be the foundation, because one linear quantity through all levels keeps the brightness at each level switch. Show it or refute it with the numbers.
3. `patch.zenith.7.1`: the coarse proxies are too small for the fine flux (`midrise._corners`, `midrise.py:12-33`). Remove the cause. `patch.zenith.6.4` is over the bar by the last proxy step: remove it or show why the rule cannot.
4. Build the package to `project/approach/artifacts/package-flux/` again (`tools/city_package.py --out ... --label flux-run-3`). Do not write to `project/city-package/artifacts/package/`: other panes do their runs on it. Then, each to a new label:
   - the flux command twice (`tools/approach_measure.py --package ...`): the three pairs of the table of `STAGE1B.md` against the bar of 5 %;
   - the reader test on the new folder (`CITY_PACKAGE=... node --test three/scenes/synth_borg/tests/city_package.test.mjs`);
   - the ID check (`tools/approach_ids.py`): the stable IDs stay equal;
   - `make test` (the error of `robot/package/v1` is known and not yours);
   - the command of `generator-map` to a new label, so that the source hashes of the reader test agree with the new sources. Do not write over `generator-map/traces/run-1.json`.
5. If the form of `far/orbital.bin` changes, write the new definition in section 6 of `PACKAGE.md` with the line "changed by `approach`, stage 1c". The item `city-package` gets one more review round when the lead puts the new package in its folder.
6. Write `project/approach/proof/STAGE1C.md`: the decision between A and B with its numbers, the table before and after, each district that stays over the bar with its cause, the checks, your hunks, and the rule that stage 2 and the item `far-lights` must follow in the scene (cause 5 of `STAGE1B.md`: the far lights replace the geometry light, they do not add to it). Mail `STAGE1C READY approach` to `borg-lead`. Then wait for mail.

Rules:

- You may change `blender/scenes/synth_borg/beacons.py`, `midrise.py`, `neighbourhood.py`, what they need, and the plain copy of the loop in `tools/city_package.py`. The user allowed changes there (22:22: "you can change and adapt"). `beacons.py` holds changes of another session that are not committed (the `irradiance` import, the `bounce` argument, the bounce block): keep them, and list your own hunks so that the lead can commit by hunk. The work of stages 1 and 1b is committed (`a42ac973`).
- Write no scene file (`scene.js`, `worker.js`, `stream.js`, `form.js`, `frame.js`, `look.js`, `package.js`, `shaping.js`): the pane `kit-scene` writes them. Do not edit `tools/approach_targets.py` now: stage 2 changes it to `direction-2.md`.
- Start no Blender and no GPU job.
- Fix a cause in the rule, never for one district. Hide no difference with a factor in the reader.
- A number that misses a frame budget, or a missing budget, is a warning in a proof section `Warnings`, not a blocker. The build time of the package is such a number: report it.
