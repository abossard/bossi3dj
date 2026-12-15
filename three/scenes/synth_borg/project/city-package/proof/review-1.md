ACCEPTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### city-package
One renderer-neutral package of the city.
- Done when: one command writes the package from the generators with no Blender: geometry batches, stable IDs, lamp runs, far lights from those lamp runs, the city section, material recipes in metres, control ranges.
- Done when: two runs give the same file hashes.
- Done when: a reader test in Node loads every file and finds the counts and IDs that the generators report.
- After: `generator-map`.
```

## State

- `git HEAD`: `112f85dfc7a9461c7d749b4427cf2b31a660775a`. This matches the state line in `PROOF.md`.
- `git diff blender/scenes/synth_borg` SHA-256: `768eca4b80e3911074138ffe55b30d50073b86fed5a4cee22e5eaedb3ae498e9`. This matches `PROOF.md`.
- `load_1m`: `15.1` (`python3 tools/vj_status.py`).
- `fps_trustworthy`: `false`. This item has no frame-rate bar line; only the format measurements in section 7 of `PROOF.md` are wall times.
- External inputs verified on disk:
  - `three/scenes/synth_borg/project/scene-readout/artifacts/run-1/synth_borg.blend`: `3ceacfdcb83a8d43b137b7920c8b2c5aeaadd5578259493361d90c49744149a2` (matches `PROOF.md` and `traces/run-1-blend.json`)
  - `three/scenes/synth_borg/project/scene-readout/artifacts/run-1/readout.json`: `4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e`
  - `three/scenes/synth_borg/project/generator-map/traces/run-1.json`: `0eb347de771b362412404001bb40b67c2bb9a766f970b7744ba12d25e7279d59`

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/city_package.py` | `a407d3e08c71dffc9fa390da734bcd825c55f1300e34df21783f55b39c8981c7` |
| `three/scenes/synth_borg/tools/city_package_compare.py` | `385d8b16f998babf0de6543ea08f7eedd3a3d675117c1c132ce930ae07e09c4b` |
| `three/scenes/synth_borg/tools/city_package_sharp_precision.py` | `23e7eb0c7805ebf2b11f9e1c763859637890a2ce882fe1a34c231db6cd579676` |
| `three/scenes/synth_borg/tests/city_package.test.mjs` | `8aef19f5a668eac124016f75e19164e1348c746d90391b384c8ba2a07d331b7d` |
| `three/scenes/synth_borg/tests/city_package_format.mjs` | `c423ff3e7620f118eb49b45395b27047e2b48675ba97b9c19eeea66d971129ad` |
| `three/scenes/synth_borg/project/city-package/proof/PROOF.md` | `3a3f666e480ae2fd18c1b76eba520a60b98ac7ac925ef8b63bf5248939c35345` |
| `three/scenes/synth_borg/project/city-package/proof/PACKAGE.md` | `543853ace15f09758ad165afe1c73b2353ceefd1341ad0b74d45384fc6570b45` |
| `three/scenes/synth_borg/project/city-package/proof/LEAD-ANSWER.md` | `cde992382339d53e1f065f560e9b335fe8b102a8d950d7f10fa971b07ce1f593` |
| `three/scenes/synth_borg/project/city-package/traces/run-1-summary.json` | `7166b13d07092a8ef23ddb30ebe4ac380ceb8a2142649eefefa06cc5fcf05aa8` |
| `three/scenes/synth_borg/project/city-package/traces/run-2-summary.json` | `4a409e5bdacf5241cdb5be9d697c81998e1818dd6b0b293110b666b30cd039ae` |
| `three/scenes/synth_borg/project/city-package/traces/run-1-checks.json` | `461413a6f9c8c31fbe647baa18f693201870ef174dedf107b490501864b06a03` |
| `three/scenes/synth_borg/project/city-package/traces/run-2-checks.json` | `461413a6f9c8c31fbe647baa18f693201870ef174dedf107b490501864b06a03` |
| `three/scenes/synth_borg/project/city-package/traces/run-1-files.json` | `7e6ac47795ed6b027cbb37ee2eed147154aeacbd11c2394f3ca12e8e48edee75` |
| `three/scenes/synth_borg/project/city-package/traces/run-2-files.json` | `7e6ac47795ed6b027cbb37ee2eed147154aeacbd11c2394f3ca12e8e48edee75` |
| `three/scenes/synth_borg/project/city-package/traces/run-1-shasum.txt` | `919973f77dadb4e7439d3e4c112ff5d07fad35583197f19a1dd8098be4ce8e70` |
| `three/scenes/synth_borg/project/city-package/traces/run-2-shasum.txt` | `919973f77dadb4e7439d3e4c112ff5d07fad35583197f19a1dd8098be4ce8e70` |
| `three/scenes/synth_borg/project/city-package/traces/run-1-blend.json` | `3b9f0e3d2d1be01835aecd79f8a09cd1d45a822769e30f82091aa38020f3e607` |
| `three/scenes/synth_borg/project/city-package/traces/sharp-precision.json` | `4ab04d495db81644074c8ca61d7d5fbab259cadb99975745243269bea8fd3543` |
| `three/scenes/synth_borg/project/city-package/traces/run-1-format.json` | `21d6fea9af07f341aff1f6dea4ad86273c09e4aaf8bed08cf6e93db2e1ac40f3` |
| `three/scenes/synth_borg/project/city-package/traces/run-1-status.json` | `db29571464d2c25b3eb6f8380f8d748bb2eb0a136432e077e2e863a40e2d24bb` |
| `three/scenes/synth_borg/project/city-package/traces/run-1.log` | `0100a64a586886e2f67704caadd973994c3e3f18230624cb8b0c9f2a256d3bd3` |
| `three/scenes/synth_borg/project/city-package/traces/run-2.log` | `a648f30f596c92693e43c2c7a75279327796d10aed2e98d61a416bd30e1b5a5a` |
| `three/scenes/synth_borg/project/city-package/traces/run-1-reader.log` | `3337f26c99afa18f15e79f3741486b2e9b042ad4af896bdcc84137f7f91b5013` |
| `three/scenes/synth_borg/project/city-package/traces/run-2-reader.log` | `4a458de91b40be24fedd0cb25db3138099e5f6f7ff00c413b130aed66b7857a7` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/review-1-run-1-summary.json` | `9659d1ffc4be391506473d4db9a3c2eb30f47d07c4e6165838fb2f27bc8093fc` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/review-1-run-2-summary.json` | `13a54c396962bcd0be06fb64a98a8fd90a7076319f34afa26fcaecc09ce857ff` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/package-run-1-shasum.txt` | `919973f77dadb4e7439d3e4c112ff5d07fad35583197f19a1dd8098be4ce8e70` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/package-run-2-shasum.txt` | `919973f77dadb4e7439d3e4c112ff5d07fad35583197f19a1dd8098be4ce8e70` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/run-1-reader.log` | `92947e299e8db5b3ac0a85cf56fe633abb36edcbde255e36ede573ecc5770e02` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/run-2-reader.log` | `f557efd35a74b82d8fdb5d822148232bb4daabc93be2ef4140c8f3052b80cc5c` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/review-1-blend.json` | `3b9f0e3d2d1be01835aecd79f8a09cd1d45a822769e30f82091aa38020f3e607` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/review-1-sharp-precision.json` | `4ab04d495db81644074c8ca61d7d5fbab259cadb99975745243269bea8fd3543` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/negative_controls.json` | `3132b1fc7b154b6f9403350b7be3ff040e366b70e3bc6cee6113cfe2d9fc2743` |
| `three/scenes/synth_borg/project/city-package/artifacts/review-1/attacks.json` | `3a530a90eaa2e4566b9c8da763d117c46200e1da5c2a9fc1c22d00a47eadf274` |

Both builder artifact trees (`artifacts/package/` and `artifacts/package-run-2/`) hold all 1,948 files on disk with 0 missing files, 0 extra files, 0 byte or SHA-256 mismatches against `traces/run-1-files.json`, `traces/run-2-files.json`, `traces/run-1-shasum.txt`, and `traces/run-2-shasum.txt`.

### Script audit and image check

- All five proof scripts live in the repository and were read in full before execution.
- `city_package.py` sets `sys.dont_write_bytecode = True`, puts a Python recorder in place of `bpy` and `mathutils`, starts no Blender, binds no port, uses no GPU, and reads no cached package data. Every copied rule in `PACKAGE.md` section 10 was audited line by line against `blender/scenes/synth_borg/{build,beacons,irradiance,neighbourhood,lighting,materials,surface,runtime,section,architecture,globe,terraces,motorway,lower_links,seam}.py`.
- All 33 rows of `SCALES` in `materials.json` match the formulas and lines of `materials.py`, `surface.py`, and `irradiance.py`.
- An independent Python audit over all 1,943 `.bin` files verified 0 array SHA-256 mismatches, 0 non-zero padding bytes, 0 overlapping arrays, 0 NaN or infinite floats, 0 zero-length normals, and a maximum unit-normal quantization error of `0.000026`.
- An independent brute-force test of `nearest_cells` over all 60,000 cube-sphere cells gave 0 mismatches across 2,046 directions (including all 26 cube corners, edges, faces, and jittered points).
- Frame and recording check: this item writes no rendered frames or video recordings. Its two far-light images (`far/orbital.bin` and `far/bounce.bin`) were exported to PNGs in `artifacts/review-1/` and compared independently against the packed PNGs in `synth_borg.blend` (found by raw PNG signature scan, not `city_package_compare.py`). `tools/png_stats.py` and `tools/png_pair_diff.py` gave `mean_abs_luma_diff = 0.0` and `share_over_12 = 0.0` on both pairs (`orbital`: `2048 x 1024`, `luma_mean = 0.8`, `95` pixels differ by max `1/255`; `bounce`: `2304 x 1536`, `luma_mean = 16.0`, `1,677` pixels differ by max `71/255`). Full images (`pkg_orbital.png`, `pkg_bounce.png`) and native 1:1 crops (`256 x 256` at `(1421, 1013, 256, 256)` around the largest bounce step) show coherent street and orbital light fields with no blank, banded, or corrupted regions; the bounce difference in that crop is one isolated 2-pixel dot.

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One command writes the package from the generators with no Blender: geometry batches, stable IDs, lamp runs, far lights from those lamp runs, the city section, material recipes in metres, control ranges. | met | `.venv/bin/python three/scenes/synth_borg/tools/city_package.py --label review-1-run-1 --out three/scenes/synth_borg/project/city-package/artifacts/review-1/package-run-1`, plus independent Python audit of all 1,943 `.bin` files, `fixtures.json`, `materials.json`, `section.json`, `controls.json`, `emission.bin`, `synth_borg.blend` PNG extraction, `city_package_compare.py`, and sharp-precision recomputation | `artifacts/review-1/review-1-run-1-summary.json`, `artifacts/review-1/review-1-run-1-checks.json`, `artifacts/review-1/review-1-blend.json`, `artifacts/review-1/review-1-sharp-precision.json`, `artifacts/review-1/attacks.json` | Exit `0` in `181.0 s`, no Blender; `1,948` files, `2,771,385,384` bytes; `1,924` batches; `142/142` copy checks passed; `344` lamp runs, `7,780` posts, `208` fixtures (`40` runtime); `1,084,206` emission rows across `58,887` cells (area diff `<= 1.91e-6`, flux diff `<= 1.37e-4`, `0` zero-pixel planet footprints); `far/orbital.bin` (`95` px diff, max `1/255`) and `far/bounce.bin` (`1,677` px diff, max `71/255`); `14,506` section volumes (`1,099` cells, `12,842` distinct IDs); `18` shell keys, `15` lamp keys, `14` maps, `33` metre scales; `25` control rows; `732/732` Blender meshes equal on counts and `sharp_face`; sharp-precision matches all `98` batches (`92` f64 equal, `93` f32 equal). | Exit `0` in `177.8 s` (`178.99 s` wall), `1,948` files, `2,771,385,384` bytes, `1,924` batches, `142` checks (`0` failed), `344` runs, `7,780` posts, `208` fixtures, `1,084,206` emission rows, `95` orbital / `1,677` bounce diff pixels, `14,506` volumes / `1,099` cells, `33` scales, `25` controls, `732` compared meshes equal. |
| Two runs give the same file hashes. | met | Two fresh-process runs of `city_package.py` into `artifacts/review-1/package-run-1` and `artifacts/review-1/package-run-2`, followed by independent full-tree SHA-256 scan and `filecmp` against `traces/run-1-files.json` and `traces/run-1-shasum.txt` | `artifacts/review-1/review-1-run-1-files.json`, `artifacts/review-1/review-1-run-2-files.json`, `artifacts/review-1/package-run-1-shasum.txt`, `artifacts/review-1/package-run-2-shasum.txt` | Both reviewer runs (`181.0 s` and `175.8 s`) produced `1,948` files, `files_digest` `387e731fc67129f685e6d57316756c2ab0d194f65587072280861c11133eddbb`, and `shasum` list SHA-256 `919973f77dadb4e7439d3e4c112ff5d07fad35583197f19a1dd8098be4ce8e70`. All four runs (two builder, two reviewer) are byte-for-byte identical. | `files_digest` `387e731fc67129f685e6d57316756c2ab0d194f65587072280861c11133eddbb`, `shasum` list SHA-256 `919973f77dadb4e7439d3e4c112ff5d07fad35583197f19a1dd8098be4ce8e70`, `cmp` identical. |
| A reader test in Node loads every file and finds the counts and IDs that the generators report. | met | `node --test three/scenes/synth_borg/tests/city_package.test.mjs` on builder `artifacts/package`, and with `CITY_PACKAGE` set to `artifacts/review-1/package-run-1` and `artifacts/review-1/package-run-2` | `artifacts/review-1/run-1-reader.log`, `artifacts/review-1/run-2-reader.log` | `10` tests, `10` pass, `0` fail on all three folders (`4,514 ms`, `5,796 ms`, `3,378 ms`). Reads all `1,948` files (`1` manifest, `1,924` batches, `4` lights, `2` far lights, `14` maps, `3` JSON recipes/section/controls) and matches both `manifest.report` and `generator-map/traces/run-1.json`. | `10` tests, `10` pass, `0` fail on `package` (`4,044 ms`) and `package-run-2` (`3,961 ms`). |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative control 1 (1-byte corruption in a batch file)
- Command: copied `artifacts/package` with symlinks into `artifacts/review-1/neg-1-corrupt-byte`, replaced `batches/fine/patch.zenith.8.7.bin` with a copy that flipped byte 0 (`^= 0xFF`), and ran `node --test three/scenes/synth_borg/tests/city_package.test.mjs` with `CITY_PACKAGE` set to that copy.
- Expected break: the Node reader test must fail with a non-zero exit code on the file SHA-256 assertion.
- Output (`artifacts/review-1/negative_controls.json`): exit code `1`, `ERR_ASSERTION` (`actual: b8cb68555acbcff0...`, `expected: f08113bf043ceafb...`), `0` pass, `1` fail.

### Negative control 2 (semantic ID edit with forged SHA-256 hashes)
- Command: copied `artifacts/package` into `artifacts/review-1/neg-2-forged-id`, edited one coarse ID in `batches/coarse/patch.zenith.8.7.bin` (`precinct:` to `PREcinct:`), updated both the array SHA-256 and the file SHA-256 in `manifest.json`, and ran `node --test three/scenes/synth_borg/tests/city_package.test.mjs`.
- Expected break: the Node reader test must fail on both the family ID digest check and the fine-to-coarse shared ID check.
- Output (`artifacts/review-1/negative_controls.json`): exit code `1`; failed both `the IDs of each family equal the generator IDs` and `the fine and the coarse form of a parcel keep one ID`.

### Negative control 3 (zeroed black orbital image against `city_package_compare.py`)
- Command: copied `artifacts/package` into `artifacts/review-1/neg-3-black-orbital`, replaced `far/orbital.bin` with zero bytes of the same length, and ran `.venv/bin/python three/scenes/synth_borg/tools/city_package_compare.py --package .../neg-3-black-orbital --label review-1-neg3`.
- Expected break: `pixels_different`, `largest_step`, and `package_sum_rgb` must move sharply from the clean values.
- Output (`artifacts/review-1/neg-3-black-orbital-blend.json`, `artifacts/review-1/negative_controls.json`): `pixels_different` moved from `95` to `983,871`, `largest_step` moved from `1` to `61`, and `package_sum_rgb` dropped from `[1875961, 1575569, 1743346]` to `[0, 0, 0]` (exit code remained `0`; see Finding 3).

### Negative control 4 (fault injection in `city_package.compare_data`)
- Command: called `city_package.compare_data` on `Door.1` with clean arrays, then with positions shifted by `1e-3 m`, then with `uv` shifted by `1e-3 m`.
- Expected break: clean must return `True`; each 1 mm shift must return `False`.
- Output (`artifacts/review-1/attacks.json`, `attack_2_copy_check_fault`): `clean: true`, `shifted_1mm: false`, `shifted_uv: false`.

### Attack 1 (different world seed, `1980` against `1979`)
- Command: ran `seam.build`, `surface.rooms`, `atlas.atlas(..., 512)`, and `midrise.build` for patch `(0, 8, 7)` with seed `1980` and compared with seed `1979`.
- Expected check: live generator outputs must change under seed `1980`, showing that the package command reads live generator math and not cached data.
- Output (`artifacts/review-1/attacks.json`, `attack_1_seed_1980`): every tested output changed (`rim_v_counts: [415656, 393148]`, `rim_v_equal: false`, `rooms_equal: false`, `atlas512_equal: false`, `coarse_patch_v_equal: false`, `coarse_patch_ids_equal: false`).

### Attack 2 (float32 bounce precision assumption and lamp-run contribution test)
- Command: recomputed `irradiance.emit` and `irradiance.solve` across all static batches three ways: float64 vertices (package rule), float32 vertices and float32 Newell face geometry (approximating Blender mesh storage), and float64 vertices with `Access` and `Vaults` (the batches that hold the `section.guides()` lamp runs) removed. Compared each result against Blender's `Borg.Bounce`.
- Expected check: float32 vertex quantization should reduce the 1,677-pixel bounce gap against Blender (testing the builder's unmeasured assumption in `PROOF.md` section 5), and removing `Access` and `Vaults` must strongly move `far/bounce.bin` (testing the bar claim "far lights from those lamp runs").
- Output (`artifacts/review-1/attacks.json`, `attack_3_bounce_f32_vs_blender`):
  - float64 against Blender: `1,677` differing pixels, max step `71` (matches `PROOF.md` exactly).
  - float32 against Blender: `977` differing pixels (a 42 % drop), max step `83`, confirming that float32 geometry quantization shifts individual polygons across 32 m cell boundaries.
  - Dropping `Access` and `Vaults`: `123,585` differing pixels, max step `222`, confirming that the lamp-run batches drive `far/bounce.bin`.

## Findings

All findings below are non-blocking. Every "Done when" line of `city-package` passed independent verification on raw files.

1. **`Borg.Moonlight` omits the `shadow` key in `lights/fixtures.json`, and `readout_fixtures` skips `Borg.Moonlight` during colour verification** (`three/scenes/synth_borg/tools/city_package.py:294`, `three/scenes/synth_borg/tools/city_package.py:552`)
   - Cause: `moon()` returns a dictionary without `"shadow": True`, although `PACKAGE.md` section 6.4 lists `shadow` as a fixture field and `scene-readout/artifacts/run-1/readout.json` records `"use_shadow": true` for `Borg.Moonlight`. In addition, `readout_fixtures()` filters `placed` to fixtures with `position is not None`, so `same_colour` skips `Borg.Moonlight` (`position` is `None`), and `readout_fixtures()` does not check `watts`, `size`, `size_y`, or `shadow`. Independent comparison against `readout.json` verified that all 168 fixed fixtures match on `type`, `color`, `size`, `size_y`, `use_shadow` (except the missing key on `Borg.Moonlight`), and `power_w` (for non-junction fixtures).

2. **`city_package_format.mjs` reports 11 accumulated conversions in `form_buffers_mb`, while `PROOF.md` section 7 quotes 2.6 MB without explaining the 27.39 MB trace value** (`three/scenes/synth_borg/tests/city_package_format.mjs:69-78`, `three/scenes/synth_borg/project/city-package/proof/PROOF.md:145`)
   - Cause: the sample loop runs `rendererForm(arrays)` 11 times before calling `process.memoryUsage()`, so `form_buffers_mb` records 11 uncollected allocations (`27.394 MiB` on the largest patch and `21.611 MiB` on the median patch, dropping to `13.753 MiB` when garbage collection ran mid-loop). One conversion allocates `2,611,312` bytes (`2.490 MiB` or `2.61 MB` decimal) on the largest patch. Also `rendererForm` does not split geometry by material slot or emit per-corner material indices.

3. **Proof scripts hardcode `traces/` and `artifacts/format/` output paths, and two error guards can exit `0`** (`three/scenes/synth_borg/tools/city_package.py:442`, `783`; `three/scenes/synth_borg/tools/city_package_compare.py:157-166`; `three/scenes/synth_borg/tools/city_package_sharp_precision.py:41`; `three/scenes/synth_borg/tests/city_package_format.mjs:89`)
   - Cause: `city_package.py` always writes `<label>-{checks,files,summary}.json` under `project/city-package/traces/` even when `--out` points elsewhere; `city_package_compare.py` and `city_package_sharp_precision.py` also write into `traces/`; `city_package_format.mjs` always writes deflate files into `artifacts/format/`. In `city_package.py:442`, `readout_image(...) in (None, ...)` passes silently if `readout.json` is absent (did not fire here: all 13 maps matched `readout.json`). In `city_package_compare.py:166`, the exit code checks mesh `problems` only, so a black `far/orbital.bin` still returns exit `0`.

4. **Minor gaps in `city_package.test.mjs` and one unit label in `materials.json`** (`three/scenes/synth_borg/tests/city_package.test.mjs:25-40`, `222-224`; `three/scenes/synth_borg/tools/city_package.py:689`)
   - Cause: `city_package.test.mjs` checks whole-file SHA-256 on all 1,948 files, but does not verify per-array `sha256`, zero alignment padding, non-overlapping array offsets, finite float values, unit-length normals, or the 33 rows of `materials.json` `scales` (all independently verified with 0 errors in this review). In `materials.json`, `"window sheet"` holds 3 values `[171.52, 229.12, 1.0]` from `surface.WINDOW_SIZE` while its `unit` string reads `"m per sheet (x, y)"`.

## Notes for the next round

- Start values to replace with a measured noise floor: none. The `city-package` entry has only exact checks and no numeric tolerance start values.
- Item accepted; no next round is required for `city-package`.
- Wishes for follow-up items (`kit-scene`, `blender-reads-package`):
  - Add `"shadow": True` to `moon()` in `city_package.py:294` and extend `readout_fixtures()` to check `Borg.Moonlight` and `size`/`size_y`/`shadow`.
  - Add a `--traces` flag to `city_package.py` and `city_package_compare.py` so reruns do not write into `project/city-package/traces/`.
  - Record single-conversion buffer bytes (with GC or explicit byte sum) in `city_package_format.mjs`, and consider the 7,126 concave polygons with more than 4 corners in `local` batches when `kit-scene` triangulates static meshes.
