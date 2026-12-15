# Pane borg-package: item city-package

You build the item `city-package` of `three/scenes/synth_borg/project/TODO.md`: one renderer-neutral package of the city that Three.js reads now and Blender reads later.

1. Read `three/scenes/synth_borg/project/BRIEF.md` (sections 3 and 4), then in `TODO.md` the sections "How an item closes", "Limits for builders" and the entry `city-package`.
2. Read the accepted seam: `three/scenes/synth_borg/project/generator-map/proof/PROOF.md` (section "The seam") and the wishes in `generator-map/proof/review-1.md`. Read the scene as built: `scene-readout/proof/PROOF.md`. Then read the generator code that the seam names. `three/scenes/synth_borg/tools/generator_map.py` shows how to call every builder with no Blender.
3. Write the package definition first, as `three/scenes/synth_borg/project/city-package/proof/PACKAGE.md`: every file of the package, its arrays with type, shape and unit, and the rule that makes its bytes the same in every run. Send `DEFINITION READY city-package` to the lead and go on; the lead may answer with changes.
4. Write the one command as `three/scenes/synth_borg/tools/city_package.py`. It writes the package to `three/scenes/synth_borg/project/city-package/artifacts/package/` with no Blender.
5. Write the reader test for Node under `three/scenes/synth_borg/tests/`. It loads every file and checks the counts and IDs against the numbers that the generators report.
6. Run the command twice into two folders and compare the file hashes. Write `proof/PROOF.md`. Send the mail of "Limits for builders". Then wait for mail from the lead.

This item is done when every "Done when" line of the entry has its evidence in `PROOF.md`.

What the package must carry, and the rules for it:
- **Geometry batches** for every family of the seam, in metres. Store positions as 32-bit floats relative to an origin of the batch, and the origin as 64-bit floats, so that a renderer can place a batch relative to the camera on a Planet of 16 km radius. Say in `PACKAGE.md` where the flat survey becomes the curved Planet, and keep enough data for both forms.
- **Detail levels** as the generators make them (the fine patch, its coarse body, the Planet blocks), addressed by the same cell address, so that a renderer can stream by address. All 600 patches are in the package.
- **Stable IDs** down to the polygon: the Blender build drops them today; the package keeps them. The fine and the coarse form of a parcel keep one ID.
- **Normals, UV sets in metres and the lamp lens UV**, computed in plain Python with the same rules as `build.py:40-69`. For the sharp edges, write the rule in `PACKAGE.md` and test it against the numbers of the readout where you can.
- **Lamp runs, fixtures and lamp sockets**, each with position, direction, colour, power and its ID.
- **Far lights**, derived from the lamp and window polygons of the batches, not from a built Blender scene. Compare the result with the orbital image of the built scene if `scene-readout` holds it; state the difference.
- **The city section** volumes, **material recipes** (the 18 shell keys, the 15 lamp keys, every map, and every metre scale that is inline in `materials.py` today, each with the line it comes from), and **control ranges** from `osc/contract.json`.
- Simulation events are not in this item. Leave a named place for them in `PACKAGE.md`.

Rules of this item:
- The generators stay the one source. Call them; add no second copy of a generation rule. Where a rule lives only inside a Blender function today (the Planet curve, the UV layers, the far lights), put its plain form in `city_package.py`, and list each such rule in `PACKAGE.md` with the Blender line that it copies. The later item `blender-reads-package` removes the Blender copy.
- `blender/` is read only. No Blender and no GPU job in this item.
- Choose the file format by a measurement: load time and memory of one fine patch in Node for two candidates. Raw typed arrays with a JSON manifest are the default candidate. Record the numbers.
- The package goes to `artifacts/` (ignored by Git). State its size.
