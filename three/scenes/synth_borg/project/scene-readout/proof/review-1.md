ACCEPTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### scene-readout
The built Blender scene as data.
- Done when: one command builds the scene without a window and writes one JSON: each material with its nodes and links, each light with type and power, each mesh with its vertex and face counts.
- Done when: the object and face totals equal the totals in the build log of the same run.
- Done when: two runs give the same JSON hash.
- Needs: Blender. One batch with `blender-baseline` and `blender-cost-split`.
```

## State

- `git HEAD`: `112f85dfc7a9461c7d749b4427cf2b31a660775a` (matches `PROOF.md` line 7)
- `git diff blender/scenes/synth_borg` SHA-256: `768eca4b80e3911074138ffe55b30d50073b86fed5a4cee22e5eaedb3ae498e9` (matches `PROOF.md` line 19; `git diff --stat` matches lines 10 to 16: 5 files changed, 55 insertions(+), 10 deletions(-))
- `load_1m`: `10.8` (`python3 tools/vj_status.py`)
- `fps_trustworthy`: `false` (no frame-rate or timing number is part of this item)

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/borg_readout.py` | `5923999e7c4a74d96016de1c8c954397faef2e838d759d901c8e25ad7c20ef31` |
| `three/scenes/synth_borg/project/scene-readout/artifacts/run-1/readout.json` | `4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e` |
| `three/scenes/synth_borg/project/scene-readout/artifacts/run-1/synth_borg.blend` | `3ceacfdcb83a8d43b137b7920c8b2c5aeaadd5578259493361d90c49744149a2` |
| `three/scenes/synth_borg/project/scene-readout/artifacts/run-2/readout.json` | `4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e` |
| `three/scenes/synth_borg/project/scene-readout/artifacts/run-2/synth_borg.blend` | `ae2fc7c63f2a6c044a328a4e3de7d9c6c3e668356894f1fed0bb4e615317a885` |
| `three/scenes/synth_borg/project/scene-readout/traces/command-output.txt` | `b39f15b1de44a2354e02f04c2b64fe310fc40c074931a07209d03ed788af4a80` |
| `three/scenes/synth_borg/project/scene-readout/traces/run-1.log` | `4ac3a4941152925cfc2b2da06a69cd256343c808d15fa242fdb037cc8c420e2d` |
| `three/scenes/synth_borg/project/scene-readout/traces/run-2.log` | `a3e67ff352bf6f505aecb34f90875197220ebabeeab5cb32ec6cba145800aedf` |
| `blender/scenes/synth_borg/irradiance.py` (untracked build dependency) | `a44a0bc51d6d0f4aff72dd8b6d7465cd2223ef9c90f5146d0cbe76ff9c2bcad1` |

File mtimes confirm the chain of custody: the five modified files and untracked `irradiance.py` in `blender/scenes/synth_borg/` were last modified `06:32:02` to `06:34:38`; `borg_readout.py` at `15:13:09`; `run-1` artifacts/log at `15:14:51` to `15:14:58`; `run-2` artifacts/log and `command-output.txt` at `15:16:39` to `15:16:45`; `PROOF.md` at `15:23:49`.

Script audit (`three/scenes/synth_borg/tools/borg_readout.py`, lines 1 to 162): invokes Blender headless (`-b --factory-startup --disable-autoexec --python-exit-code 1`), calls `synth_borg.build.build(blend)`, logs `scene.statistics(bpy.context.view_layer)`, traverses `scene.objects`, unique meshes, lights, used materials (sorted node trees using socket identifiers), node groups, images (`foreach_get` pixel SHA-256), world, compositor, and EEVEE properties, and writes sorted JSON with floats rounded to 6 places. Unlinks any prior `readout.json` before each run and reads no cached data from disk. No frames or recordings exist in this item (Step 4 is not applicable).

Because `scene-readout` requires Blender and review limits forbid starting Blender, every number in `PROOF.md` was independently recomputed from `artifacts/run-1/readout.json`, `artifacts/run-2/readout.json`, `traces/run-1.log`, `traces/run-2.log`, and by decoding Blender 5.3 `DNA1` structs directly from `artifacts/run-1/synth_borg.blend` and `artifacts/run-2/synth_borg.blend` via `zstd -dc` without launching Blender.

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One command builds the scene without a window and writes one JSON: each material with its nodes and links, each light with type and power, each mesh with its vertex and face counts. | met | `jq` full query on `artifacts/run-1/readout.json`; `.venv/bin/python` `node_audit`, `scene_audit`, and independent Blender 5.3 `DNA1` binary decoder on `artifacts/run-1/synth_borg.blend` and `artifacts/run-2/synth_borg.blend` | `artifacts/review-1/scene_audit.json`, `artifacts/review-1/node_audit.json`, `artifacts/review-1/blend_ids.json`, `artifacts/review-1/blend_binary_verify.json` | File size `3,886,621` bytes each; `39` materials (`8,089` nodes, `9,826` links, `0` diffs vs `.blend` `MA`/`bNodeTree` `ListBase`, `0` bad links, `0` empty trees); `208` lights (`187` AREA, `12` POINT, `8` SPOT, `1` SUN; `0` diffs vs `.blend` `Lamp.type`/`energy_new`/`r,g,b`; `Borg.Amber trim -106` is `AREA`, `8696.173828`); `1,351` unique meshes in `.meshes` serving all `1,496` mesh objects (`0` diffs vs `.blend` `Mesh.totvert`/`totpoly`/`totloop`; `7/7` analytical `build.py` mesh counts match) | `3,886,621` bytes each; `39` materials (`8,089` nodes, `9,826` links); `208` lights (`187` AREA, `12` POINT, `8` SPOT, `1` SUN; `Borg.Amber trim -106` `AREA`, `8696.173828`); `1,496` mesh objects with meshes in `.meshes` |
| The object and face totals equal the totals in the build log of the same run. | met | `jq` recomputation on `artifacts/run-1/readout.json`, regex parse of `traces/run-1.log` and `traces/run-2.log`, `DNA1` `.blend` binary verification, and triangle identity `sum(loops - 2 * faces)` | `artifacts/review-1/scene_audit.json`, `artifacts/review-1/blend_binary_verify.json` | Run 1 & Run 2: `1705` objects (`log` = `1705`, `json` = `1705`, `.blend` `OB` = `1705`); `701` visible objects (`log` = `701`, `json` = `701`); `3,554,475` visible unique-mesh faces (`log` = `3,554,475`, `jq` = `3,554,475`, `.blend` = `3,554,475`); bonus log cross-checks: `5,142,259` visible unique-mesh verts (`log` = `5,142,259`), `8,177,820` tris (`log` = `8,177,820`); `visible_faces` = `3,625,729`, `faces` = `6,888,915`; `65` visible `Borg.car.0` and `2` visible `Borg.Lift cage` | Run 1 & Run 2: `1705` objects, `701` visible objects, `3,554,475` visible unique-mesh faces, `3,625,729` visible faces, `6,888,915` all faces, `65` visible cars on `Borg.car.0`, `2` lift cages |
| Two runs give the same JSON hash. | met | `shasum -a 256` and `cmp -l` on `artifacts/run-1/readout.json` and `artifacts/run-2/readout.json`; raw IEEE-754 float32 comparison across `run-1/synth_borg.blend` and `run-2/synth_borg.blend` | `artifacts/review-1/attack_blend_float32.json` | `cmp -l` exit `0` (byte-identical); both SHA-256 = `4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e`; `traces/command-output.txt` matches `PROOF.md` verbatim (`same_hash: true`, `totals_equal: true`) | Both SHA-256 = `4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e`; `{"same_hash": true, "totals_equal": true}` |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative controls (through `borg_readout.check()` on isolated copies under `artifacts/review-1/`)
Because `borg_readout.check()` spawns `BLENDER` and writes under `ITEM`, we imported `three/scenes/synth_borg/tools/borg_readout.py` in `.venv/bin/python`, redirected `ITEM` into a temporary folder under `artifacts/review-1/`, pointed `BLENDER` at a local Python shim that replayed copied `run-1.log` and `readout.json` files without starting Blender, and ran `check(1)` and `check(2)` across four cases (saved in `artifacts/review-1/neg_control_results.json`):

1. **Clean baseline copy**:
   - Expected: matches the proof output (`objects_equal: true`, `faces_equal: true`, `same_hash: true`, `totals_equal: true`, SHA-256 `4d593d49...`).
   - Output: `objects_equal: true`, `faces_equal: true`, `same_hash: true`, `totals_equal: true`, SHA-256 `4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e`.
2. **Negative control 1 (planted `+1` face fault in copied `run-1/readout.json` `totals.visible_unique_mesh_faces`)**:
   - Expected break: `faces_equal` flips to `false`, `totals_equal` flips to `false`, `same_hash` flips to `false`, and run 1 SHA-256 changes.
   - Output: run 1 reported `json_visible_unique_mesh_faces: 3554476`, `faces_equal: false`, `json_sha256: fc391e1a07524859413fa1743227633fe874fdb3ca0f6783a03f1d75d4eb1e6f`; summary flipped to `{"same_hash": false, "totals_equal": false}`.
3. **Negative control 2 (planted `-1` object fault in copied `traces/run-1.log`: `1705` -> `1704`)**:
   - Expected break: `objects_equal` flips to `false`, `log_objects` moves to `1704`, and `totals_equal` flips to `false`.
   - Output: run 1 reported `log_objects: 1704`, `objects_equal: false`; summary flipped to `{"same_hash": true, "totals_equal": false}`.
4. **Negative control 3 (planted `+0.001` W light power drift on `Borg.Amber trim -106` in copied `run-2/readout.json`)**:
   - Expected break: `totals_equal` stays `true`, `same_hash` flips to `false`, and run 2 SHA-256 changes.
   - Output: run 2 SHA-256 moved to `7f98ade60817c0e7bf67db26a98ab3610471c093901ad2f27c9ff1cf9ede3c4a`; summary flipped to `{"same_hash": false, "totals_equal": true}`.

### Attack 1 (bit-for-bit raw IEEE-754 float32 determinism across `.blend` binaries)
- Command: `.venv/bin/python` `DNA1` binary extractor comparing unrounded float32 bytes of all `208` `Lamp` blocks (`type`, `energy_new`, `r,g,b`, `area_size`, `area_sizey`), all `1,705` `Object` transforms (`loc`, `rot`, `quat`, `size`), and all `1,351` `Mesh` counts between `artifacts/run-1/synth_borg.blend` and `artifacts/run-2/synth_borg.blend`.
- Expected check: verify whether `round(v, 6)` in `borg_readout.py:25` hides float jitter between the two runs (whose `.blend` files differ in size by 14,111 bytes).
- Output (`artifacts/review-1/attack_blend_float32.json`): `0` light float32 byte diffs across `208` lights, `0` object transform float32 byte diffs across `1,705` objects, and `0` mesh count diffs across `1,351` meshes. `round(v, 6)` does not mask build drift.

### Attack 2 (tampered mesh face count without updating `totals` in `readout.json`)
- Command: planted `+1000` faces on `meshes["Borg.Night"]["faces"]` in both copied JSONs while leaving `totals.visible_unique_mesh_faces` unchanged, then ran `borg_readout.check(1)` and `check(2)`.
- Expected check: test whether `borg_readout.check()` independently recomputes totals from `objects` and `meshes` or trusts the JSON's own `totals` block.
- Output (`artifacts/review-1/neg_control_results.json`, `attack_mesh_without_totals`): `borg_readout.check()` reported `faces_equal: true` and `totals_equal: true` (SHA-256 shifted to `a29e08e8...`). The independent `jq` and `.blend` binary checks closed this gap for round 1 and confirmed `0` discrepancies.

## Findings

No blocking findings against the frozen bar. Non-blocking observations:

1. **`borg_readout.py` exits `0` on failure and trusts `data["totals"]` in `check()` (low)**
   - File and line: `three/scenes/synth_borg/tools/borg_readout.py:145-162`.
   - Cause: `__main__` prints `same_hash` and `totals_equal` as JSON without raising `SystemExit(1)` when either is `false`, and `check()` compares log numbers against `data["totals"]` without recomputing from `data["objects"]` and `data["meshes"]`.
2. **`totals.meshes` counts mesh objects while `.meshes` stores unique mesh datablocks (low)**
   - File and line: `three/scenes/synth_borg/tools/borg_readout.py:75,110`.
   - Cause: `totals["meshes"]` is `1496` (`sum(o["type"] == "MESH" for o in objects)`), whereas `len(data["meshes"])` is `1351` (`145` shared references across `11` shared meshes). `PROOF.md` describes this accurately ("1,496 mesh objects, each with its mesh in `.meshes`"), so the bar is met, though downstream readers should not assume `totals.meshes == len(meshes)`.
3. **Untracked build dependency omitted from `git diff` hash in `PROOF.md` (info)**
   - File: `blender/scenes/synth_borg/irradiance.py` (SHA-256 `a44a0bc51d6d0f4aff72dd8b6d7465cd2223ef9c90f5146d0cbe76ff9c2bcad1`, mtime `06:32:02`).
   - Cause: `git diff blender/scenes/synth_borg` covers only tracked files, so the untracked `irradiance.py` imported by `build.py` and `materials.py` is not part of `PROOF.md`'s diff hash.
4. **Unused `Borg.dust` material and missing `Lens` UV layer on `Borg.swarm` in the scene itself (info, not a readout defect)**
   - Files and lines: `blender/scenes/synth_borg/build.py:39,159`; `blender/scenes/synth_borg/materials.py:440`.
   - Cause: `build.py` creates `Borg.dust` with zero users (stripped by Blender on `.blend` save, leaving `39` materials in both `.blend` and `readout.json`), and `data()` skips UV generation for `name == "swarm"` even though `Borg.swarm` uses `Borg.tail` (which references UV map `"Lens"`).

## Notes for the next round

- Item accepted; no next round required for `scene-readout`.
- Start values to replace with a measured noise floor: none. The `scene-readout` entry contains only exact equality checks.
- Wishes for downstream items (`material-trial`, `blender-reads-package`):
  - Make `borg_readout.py` exit non-zero when `same_hash` or `totals_equal` is `false`, and recompute totals from `objects` and `meshes` inside `check()`.
  - Add light orientation (`rotation_euler` or `rotation_quaternion`) and `use_custom_distance`/`cutoff_distance` to `lights`, and note that Blender `SUN` `energy` (`Borg.Moonlight`, `1.42`) is in W/m^2 rather than W.
  - If future materials add `ShaderNodeValToRGB` (`color_ramp`) or curve nodes (`mapping`), extend `node_record()` in `borg_readout.py:48-49` so those `POINTER` properties are serialized instead of skipped (`0` such nodes exist in this build).
