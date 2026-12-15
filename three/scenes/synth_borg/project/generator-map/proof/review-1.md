ACCEPTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### generator-map
Each generator module with its inputs, its arrays and its need for Blender.
- Done when: one command imports each module of `blender/scenes/synth_borg/` in plain Python and runs each builder that needs no Blender data.
- Done when: its table gives module, function, array shapes, hash, seconds, and for each Blender need the line that causes it.
- Done when: two runs give the same hashes.
- Area: `blender/` read only.
```

## State

- `git HEAD`: `112f85dfc7a9461c7d749b4427cf2b31a660775a` (branch `main`; `PROOF.md` has no `git HEAD` state line, and records `source_digest` `8ddda8100e251146487df6722a6fdba87558fcca5695884e00b366bb48df13e6` instead because 5 tracked files in `blender/scenes/synth_borg/` are modified and `irradiance.py` is untracked; all 39 source file SHA-256 hashes on disk match `traces/run-1.json` and `traces/run-2.json` with `0` changed files)
- `load_1m`: `23.3` (`python3 tools/vj_status.py`)
- `fps_trustworthy`: `false` (this item has no frame-rate measurement; wall seconds are non-deterministic timings and are not part of the determinism claim)

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/generator_map.py` | `50a6b89c66a227efcd6c03bf457f888d86630d565113313d2556488bc2ff7711` |
| `three/scenes/synth_borg/project/generator-map/proof/PROOF.md` | `b43a5d4f2513c97e8a6475462e44d79eac55deb4b2b4b44ebdc49fc4d399a525` |
| `three/scenes/synth_borg/project/generator-map/traces/run-1.json` | `0eb347de771b362412404001bb40b67c2bb9a766f970b7744ba12d25e7279d59` |
| `three/scenes/synth_borg/project/generator-map/traces/run-1.log` | `1764ded6264ae57662b1049b77d899532ce3195b7a97f89297d1bf71a34a4958` |
| `three/scenes/synth_borg/project/generator-map/traces/run-1.md` | `20900990202d20ebf532a90f063aed9d1221463517065ab47456b0eadf247be4` |
| `three/scenes/synth_borg/project/generator-map/traces/run-2.json` | `1a06fef2a6a2d8e2b8c8eac303ecab7934c733a86c2480be9cc2203bfd4c2eba` |
| `three/scenes/synth_borg/project/generator-map/traces/run-2.log` | `2b188ce4d6ee99d5cd3b12e37b242ebd601aec5075624edc01b5aa09d34e4614` |
| `three/scenes/synth_borg/project/generator-map/traces/run-2.md` | `b1dd114f08b440cf6cb24c018cfc286bdc46de3282442edbd443c76d06414fdb` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/run-1.json` | `3bf694273b600b04f6e228d394e7be3d1e8d0d5d17c06afdb9a4319e329ff085` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/run-1.md` | `f3cb8ffb091dfb69789f14827944d0d53183d3d0bb37473344bc26f2f163b781` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/run-1.log` | `b3b303ecc0d0a691b1da57e99db0ba4b630a6ababebf232bc1daf7b6311e5776` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/run-2.json` | `e8ef841dc5f7f0bd3d180a2468eb4efe92884c3ef1c052797b9f3406b7bc5c38` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/run-2.md` | `2bbabe44485ca731af9c876234966830b5619bc0e9d2125fd5507e91cd5df8fb` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/run-2.log` | `1cbcf00d2e3712b4f2edd2981293c6e49a62c431f517e8b845a46778fd8ac4dc` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/independent_checks.json` | `b7a99a4369bcee97045888dce1d3638580d95f0f8972adcb9703200349e27e09` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/attacks_part1.json` | `63cbb73e84f77f998fc463b73e2228197d2428dcb40f41f86d97889111c60fbe` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/neg-value.json` | `44fb00a687869b24c33fd62ea5519c74f877924c7b36a56666c1c419d8364988` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/neg_value_diff.json` | `41d914c00687b6063546df672a489255ee99cd3aa14d5f0e725638c6ae7aef00` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/neg_bug_lens.json` | `0f8fb0357ae651da9e4baf8c953c8868f7ca45d5f9996f4a04c0408dbd164c86` |
| `three/scenes/synth_borg/project/generator-map/artifacts/review-1/neg_bug_import_and_digest.json` | `90cf46f4c9b94dac07014eb0ab8685a27a1934ab12af1e97faf74553edf8e586` |

Script audit (`three/scenes/synth_borg/tools/generator_map.py`, lines 1 to 543): sets `sys.dont_write_bytecode = True`, adds `blender/scenes` and `blender` to `sys.path`, imports all 39 `.py` modules of `blender/scenes/synth_borg/`, runs 77 plain-Python builders plus 4 plain helpers in an inert-`bpy` pass, hashes arrays with SHA-256 of key, dtype, shape, and contiguous bytes (or UTF-8 JSON for `Record`), binds no ports, starts no Blender, and reads no cached outputs from disk. Its error-handling and CLI weaknesses are listed in Findings below; none of those weaknesses fired on the real codebase, where all 17 `stopped` rows are verified `ModuleNotFoundError("bpy")` (5 rows) or `BlenderNeed` (12 rows).

Note on frames and recordings: not applicable. This item has no images or video recordings (`generator-map/artifacts/` was empty).

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One command imports each module of `blender/scenes/synth_borg/` in plain Python and runs each builder that needs no Blender data. | met | Two fresh-process runs of `generator_map.main()` redirected to `artifacts/review-1/` (`run-1`, `run-2`), plus independent plain-Python import loop and AST scan across all 39 `.py` files, and direct builder recomputation without `generator_map.py` | `artifacts/review-1/run-1.json`, `artifacts/review-1/run-2.json`, `artifacts/review-1/independent_checks.json` | `39` modules, `39` with rows, `140` rows (`120` ran: `35` plain imports, `77` plain calls, `4` inert imports, `4` inert calls; `17` stopped: `4` plain `import bpy`, `3` plain calls, `10` inert calls; `0` errors; `3` not run: `irradiance.solve`, `server.Server`, `runtime.start`). Independent plain import confirmed `35` ok and `4` `ModuleNotFoundError: No module named 'bpy'` (`build.py:8`, `lighting.py:5`, `materials.py:2`, `runtime.py:10`). `blender/` read-only confirmed (`0` modified files). | `traces/run-1.json` `.summary`: `39` modules, `39` with rows, `140` rows, `120` ran, `17` stopped, `0` errors, `3` not run; `35` plain imports ok, `4` stop at `import bpy`. |
| Its table gives module, function, array shapes, hash, seconds, and for each Blender need the line that causes it. | met | Exact line-by-line diff of `traces/run-1.md` against `PROOF.md` appendix, `jq` inspection of all 20 non-`ran` rows, automated check of all 65+ `file:line` references in `PROOF.md`, and full cross-check of all array shapes and counts in `PROOF.md` prose (including `static_batches` min polygon sides = `4`) | `artifacts/review-1/run-1.md`, `artifacts/review-1/run-1.json`, `artifacts/review-1/independent_checks.json` | `142` markdown table lines match `PROOF.md` appendix (`exact_match: true`); all `17` `stopped` rows carry verified `file:line` and code (`5` `ModuleNotFoundError: No module named 'bpy'`, `12` `BlenderNeed`); all `65+` line citations and prose counts match source files and `run-1.json`; independent SHA-256 recomputation matched `atlas` (`60e5e71572b61cee...`), `windows` (`9a58769ab936b0c1...`), `skin` (`11e1fd93603131d6...`), and `irradiance.occupied` (`aa0c17e4b2b1bded...`). | `PROOF.md` appendix copied from `traces/run-1.md`, `140` data rows, `81` hashes (`79` distinct, `2` intentional pairs: `atlas`/`network`, `crowns`/`towers`). |
| Two runs give the same hashes. | met | Two fresh-process reviewer runs (`run-1`, `run-2`) compared with builder `traces/run-1.json` and `traces/run-2.json`, independent `jq` and SHA-256 digest recomputation, plus explicit `PYTHONHASHSEED=1` vs `PYTHONHASHSEED=2` subprocess check | `artifacts/review-1/run-1.json`, `artifacts/review-1/run-2.json` | All 4 runs (builder `run-1`, builder `run-2`, reviewer `run-1` `179.4 s`, reviewer `run-2` `154.5 s`) match on all `140` rows (status, shapes, hashes, stop lines), all `81` row hashes, `source_digest` `8ddda8100e251146487df6722a6fdba87558fcca5695884e00b366bb48df13e6`, and `output_digest` `9ab59c03af048f94cb21237341002df1af029f0bebd32c3c13476fd2c78491ba`. `PYTHONHASHSEED=1` vs `2` gave identical hashes on all 8 tested `Record`/set builders. | `traces/run-1.json` (`163.0 s`) and `traces/run-2.json` (`148.1 s`): `source_digest` `8ddda810...`, `output_digest` `9ab59c03...`, `jq` row diff `IDENTICAL`. |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative control 1 (planted value change in copied `surface.py`)
- Command: copied all 39 `.py` files and `control.html` from `blender/scenes/synth_borg/` plus `osc/contract.json` into `artifacts/review-1/neg_value/`, changed `WINDOW_SIZE` in `neg_value/blender/scenes/synth_borg/surface.py:27` from `(64*2.68,64*3.58,1.)` to `(64*2.69,64*3.58,1.)`, pointed `generator_map.SCENE`, `generator_map.OUT`, and `sys.path[0]` at the copy, and ran `generator_map.main()` with `--label neg-value`.
- Expected break: `source_digest`, the `surface.SHELL, WINDOW_SIZE` row hash, and `output_digest` must change while the unchanged 38 modules stay intact.
- Output (`artifacts/review-1/neg-value.json`, `artifacts/review-1/neg_value_diff.json`): exit code `0`; `source_digest` moved from `8ddda8100e251146...` to `3fadeec389aedd06...` (only `surface` changed in `sources`); `surface.SHELL, WINDOW_SIZE` hash moved from `e02915cd1fd05c32...` to `c7159924d34e3504...`; `output_digest` moved from `9ab59c03af048f94...` to `1eae4d4638652de7...`.

### Negative control 2 (planted non-Blender runtime error and syntax error in copied scene)
- Command: inserted `1 / 0` into `def lens(size=512):` in `artifacts/review-1/neg_bug/blender/scenes/synth_borg/surface.py:74` and ran `generator_map.run('surface', 'lens()', ...)` against the copy; also created a temporary `zz_broken_syntax.py` with a `SyntaxError` inside `neg_bug` and ran `generator_map.imports(['zz_broken_syntax'])`.
- Expected break: a sound error check should mark both rows `status: "error"`, increment `summary.errors`, and return exit code `1`.
- Output (`artifacts/review-1/neg_bug_lens.json`, `artifacts/review-1/neg_bug_import_and_digest.json`): `ZeroDivisionError` in `surface.lens()` was classified as `status: "stopped"`, rendered as `` `surface.py:74` `1 / 0` `` in the Blender-need column, left `summary_errors: 0`, and yielded `would_exit: 0`. The `SyntaxError` module import was classified as `status: "stopped"`, `stop: null`, rendered as `none`, with `summary_errors: 0` and `would_exit: 0`.

### Attack 1 (seed sensitivity `1980` vs `1979`, and explicit `PYTHONHASHSEED=1` vs `2`)
- Command: ran `atlas.atlas(..., 512)`, `surface.finishes(...)`, and 600 frames of `fabric.Fabric(...).advance(1/60)` with seed `1980` vs `1979`; ran 8 `Record`/set-bearing builders (`make_stops`, `NODES/OPEN_LINKS`, `wards.neighbours`, `wards.plots`, `architecture.districts`, `relief.galleries`, `vehicles.lamp_mounts`, `server._street_map`) in two subprocesses with `PYTHONHASHSEED=1` and `PYTHONHASHSEED=2`.
- Expected check: seed `1980` must produce different hashes than `1979` (proving hashes depend on live generator outputs, not fixed values); `PYTHONHASHSEED=1` and `2` must match identically (proving no dict/set order leakage).
- Output (`artifacts/review-1/attacks_part1.json`): seed `1980` changed every tested hash (`atlas`: `b21f761790f5ee5f` vs `9c8108e12b5da555`; `fabric`: `5f945f7c5289ede3` vs `c90b5e894f12bcb9`; `finishes`: `8cdd0e37d8d20b60` vs `0be098b2f24710dc`). `PYTHONHASHSEED=1` and `2` produced identical hashes on all 8 builders, matching `traces/run-1.json`.

### Attack 2 (plain-Python `irradiance.solve` and unmapped functions)
- Command: ran `irradiance.solve(irradiance.sources(), pts, wts)` twice in plain Python (with zero `bpy` or `mathutils`) using lamp positions and watts computed from `roofscape.lamps()` and `fabric.project`; also checked `lower_links.centrelines`, `section.portals`, `section.ceiling_lights`, and tested 9 unmapped functions in `build`, `materials`, `runtime`, and `lighting` under inert `bpy`.
- Expected check: verify whether `irradiance.solve` itself needs Blender data, and locate exact stop lines for functions omitted from the table.
- Output (`artifacts/review-1/independent_checks.json`, `artifacts/review-1/attacks_part1.json`): `irradiance.solve` ran cleanly in plain Python and returned deterministic `image 1536x2304x4 f32` (`min: 0.0`, `max: 0.738064`, `4,190,358` nonzero RGB values, SHA-256 `4f67c0281fc41a1b...` on both runs). Unmapped plain helpers: `lower_links.centrelines` yielded `43` links at width 512, `section.portals` yielded `1632` entries, `section.ceiling_lights` yielded `1632` lights. Unmapped inert-`bpy` stops: `build.sphere` (`build.py:87`), `build.ribbon` (`build.py:26`), `build.gliders` (`build.py:26`), `build.compositor` (`build.py:157`), `build.add` (`build.py:75`), `build.loader` (`build.py:311`), `materials.image` (`materials.py:21`), `runtime.streaks` (`runtime.py:48`), `lighting.illuminate` (`lighting.py:164`).

### Attack 3 (`output_digest` sensitivity to stop lines)
- Command: recomputed `generator_map.py:526` `output_digest` on two synthetic `stopped` rows with different `stop.line` values (`625` vs `999`).
- Expected check: test whether `output_digest` alone detects moved Blender stop lines.
- Output (`artifacts/review-1/neg_bug_import_and_digest.json`): `output_digest_ignores_stop_line: true`. (`PROOF.md` mitigates this by comparing `stop.file` and `stop.line` with `jq` across all 140 rows.)

## Findings

All findings below are non-blocking weaknesses in the proof script or documentation. Every frozen bar line of `### generator-map` passed independent verification on the raw files.

1. **Catch-all `except Exception` classifies non-Blender bugs inside `blender/scenes/synth_borg/` as Blender needs with exit code `0`** (`three/scenes/synth_borg/tools/generator_map.py:153-157`, `182-184`)
   - Cause: `run()` marks any exception with a traceback frame in `SCENE` as `status = "stopped"` instead of checking `isinstance(error, (BlenderNeed, ModuleNotFoundError))` (and `error.name in ("bpy", "mathutils")` for `ModuleNotFoundError`). `imports()` unconditionally sets `status = "stopped"` even when `stop_of(error)` is `None` (`SyntaxError`). As shown in Negative Control 2 (`neg_bug_lens.json`, `neg_bug_import_and_digest.json`), a `ZeroDivisionError` in a plain builder or a `SyntaxError` in a module leaves `errors = 0` and exits `0`. Does not affect the current proof because all 17 actual stops in `run-1.json` were verified to be genuine `bpy`/`mathutils`/`BlenderNeed` stops.

2. **`irradiance.solve(grid, points, watts)` is marked `not run` even though the function itself is plain NumPy** (`three/scenes/synth_borg/tools/generator_map.py:378-379`, `three/scenes/synth_borg/project/generator-map/proof/PROOF.md:72`, `105`)
   - Cause: `build.py:237-242` populates `bounce` through `beacons.collect(scene, ...)` (Blender `scene.objects`) and passes `points`/`watts` from `lighting.anchors()` (`mathutils.Vector`, whose quaternion `build.py:241` discards). Because the show `bounce` grid comes from `beacons.collect`, the builder skipped `solve()` and documented its shape (`1536x2304x4 f32`) at L3 from `irradiance.py:74`. Independent testing (`attacks_part1.json`) confirmed `irradiance.solve` runs in plain Python on `irradiance.sources()` plus `roofscape.lamps()` points and watts (`4f67c0281fc41a1b...`). Downstream `city-package` can call `irradiance.emit` and `irradiance.solve` directly without Blender once `beacons.collect` reads batch polygons instead of `scene.objects`.

3. **Hardcoded `OUT` and `SCENE` paths prevent running negative controls from the CLI without Python overrides** (`three/scenes/synth_borg/tools/generator_map.py:33-34`, `514-516`)
   - Cause: `generator_map.py` accepts only `--label` and always reads `blender/scenes/synth_borg/` and writes `project/generator-map/traces/`. Reviewer repeats and negative controls required importing `generator_map` in Python and overriding `mod.OUT`, `mod.SCENE`, and `sys.path`.

4. **`output_digest` omits `stop.file`, `stop.line`, and array shapes for non-hashed rows** (`three/scenes/synth_borg/tools/generator_map.py:526`)
   - Cause: line 526 hashes `"".join(r.get("hash", r["status"]) for r in ROWS)`, so any `stopped` row hashes only `"stopped"`. Moving a Blender stop line does not move `output_digest` (`neg_bug_import_and_digest.json`). The `jq` comparison in `PROOF.md` covers `stop.file`, `stop.line`, and `arrays`.

5. **Minor metadata and reporting slips**
   - `three/scenes/synth_borg/project/generator-map/proof/PROOF.md`: has no `git HEAD`, `load_1m`, or `fps_trustworthy` state line (records `source_digest` instead).
   - `three/scenes/synth_borg/tools/generator_map.py:161`: `skip()` hardcodes `phase="plain"`, which mislabels `runtime.start(scene)` called inside `inert_builders()` (`generator_map.py:459`).
   - `three/scenes/synth_borg/project/generator-map/proof/PROOF.md:23`: refers to `.summary.ran` (`120`) and `.summary.stopped` (`17`) as `"120 calls ran, 17 calls stopped"`, whereas those totals include the 43 `(import)` rows (`81` non-import calls ran, `13` stopped, `3` not run).

## Notes for the next round

- Start values to replace with a measured noise floor: none. The `generator-map` entry contains no numeric tolerance start values (all three lines are exact checks).
- Item accepted; no next round is required for `generator-map`.
- Wishes if `generator_map.py` is reused in `city-package` or `blender-reads-package`: narrow `except Exception` in `run()` and `imports()` to `(BlenderNeed, ModuleNotFoundError)` for `bpy`/`mathutils` so real generator bugs fail with `status="error"` and exit code `1`; add `--out` and `--scene` CLI flags; include `stop.file`/`stop.line` in `output_digest`; pass `phase="inert bpy"` for `runtime.start`; and optionally add a lamp-only plain run of `irradiance.solve`.
