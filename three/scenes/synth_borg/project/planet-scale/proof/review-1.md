ACCEPTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### planet-scale
Stable pictures from 0.18 m to 180 km.
- Done when: one command renders a locked camera 1 m from a wall on the far side of the Planet, and the same camera in orbit. Consecutive frames differ by less than the noise floor.
- Done when: the frames of an orbit-to-street descent hold no depth-fight pixels, by a check of consecutive frames with the camera stopped at 20 heights.
- After: `kit-scene`.
- Needs: one kit change, found by `kit-scene`: the kit passes `reversedDepthBuffer` to the renderer when a scene asks for it (`three/kit/runtime/kit.js:67`), with float depth targets in `post.js`. It is off for every other scene, and the kit tests and the conformance of `swarm` and `gravity_lattice` still pass.
```

## State

- `git HEAD`: `2aa9d17b70bf032a1b57abbaee43da02baa19581` (Level 1). `PROOF.md` names `dc39ffb0` for `run-1` and `2aa9d17b` for `run-2`. Both match the `head` field in each `planet_scale.json` (Level 1).
- `load_1m`: `26.0` at step 1 (`python3 tools/vj_status.py`, Level 1).
- `fps_trustworthy`: `false` (no Blender, Godot, or Magic runs; load is `26.0`; this item has no frame-rate bar).
- Traces against artifacts: `traces/run-1.txt`, `traces/run-2.txt`, and `traces/kit-2.txt` match `artifacts/run-1/planet_scale.json`, `artifacts/run-2/planet_scale.json`, and `artifacts/kit-2/kit.json` with zero mismatches (Level 1).
- Run 1 against Run 2: `333` of `340` PNG files match byte for byte (Level 1). Six differing PNG files sit in `air-on/` because clouds move with time. One non-air PNG differs (`production/descent-14/5.png`) at one pixel `(1282, 6)` by `1` in red (`[9, 1, 0]` against `[8, 1, 0]`, Level 1).
- Working tree against `dist/`: `kit.js`, `post.js`, `frame.js`, and `scene.js` match `three/scenes/synth_borg/dist/` during the step 5 attack (Level 1).

### SHA-256 chain of custody

The full manifest of `15` scripts, `1` proof file, `11` traces, and `850` artifacts sits in `artifacts/review-1/step2_custody.json` and `artifacts/review-1/artifact_hashes.json` (Level 1). Key files:

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/planet_scale.py` | `5e44bd3eab462a9bf98ccf11b31320c55e8145592655d8e00f94be7e844b3d24` |
| `three/scenes/synth_borg/tools/planet_scale_shots.mjs` | `813cdbfb98c50e00f9bcec155571bae2e241bf026421873333605d26f8227153` |
| `three/scenes/synth_borg/tools/planet_scale_page.mjs` | `383904164d476931525789fe86966ca9d49f7d8c467dec52c3a2b8c0b189a8da` |
| `three/scenes/synth_borg/tools/planet_scale_kit.py` | `d5ee584d262653bedf2feff219a815b1ddb8496c8f1218aa5d5e415a75a09ce6` |
| `three/scenes/synth_borg/tests/planet_scale.test.mjs` | `d53ad60aa711d42247b57225bcf998a0a43b3ff80e0beae0943faaf2f65df3d4` |
| `three/scenes/synth_borg/tests/kit_scene.test.mjs` | `0e13a619d749d94a6f801353cdd034b7e8c2514ac37574e0a50dc316842b6c91` |
| `three/scenes/synth_borg/frame.js` | `30936c889fbb6a345ca1f5ce3a8ed03933690a033660a23ea5b3834f1a64e02c` |
| `three/scenes/synth_borg/scene.js` | `faad072eb1e5ba0c7643c38dae2c1dddc77e6ea3583bfeb3635b942e07857950` |
| `three/kit/runtime/kit.js` | `b4c2ea38f2a1b99dff6494bfd8374ababb3988f05d16d0b3588503b92fd41ace` |
| `three/kit/runtime/post.js` | `8580a3f92ca4a93331b43acb5d634342b5ab6465d532e2fe91817c0501a9e213` |
| `three/kit/API.md` | `6931ce7471e13cf55c4978b371959b8662fd1d8ceadf1d817435b7cbe6735f43` |
| `three/tests/kit_conformance.py` | `2385be7d0601f603ddba4a3f9e4ecf75382791c871bce068d42850a138497013` |
| `three/tests/kit_post_check.mjs` | `7feda69374770620663fd7257b5c93f8faebcf2effd96e7d257caa6d14bc23b5` |
| `proof/PROOF.md` | `a2d62233568e5166ffd570929e019d63520b3b3a254c077269225432d6112ef3` |
| `traces/run-1.txt` | `5b569078ab64e028fa2bb008d8519f17ba7daddd49e2fc38dd8ec997b3a9d765` |
| `traces/run-2.txt` | `3e7a5201876814a2ca7dfae9fdb9231c6e857a36e2f9c2ac964e0deb04499419` |
| `traces/kit-2.txt` | `48d3c480f43f9e869cfc16e0f7a5f5cc537463c4b0a9878779612e33f1031195` |
| `traces/price-reversed-0-table.txt` | `3ca9c73f4f699aa8165aa2ab595c949b8ecd451c7fbe66444166d73aa2ecc3c8` |
| `traces/price-reversed-1-table.txt` | `908a7be4c3dc442982a077a4b97620293200297213a2e5fc8c663ab719fcd318` |
| `artifacts/run-1/planet_scale.json` | `e3cbdae51da892fba0683f9593285e4daaab5c293a6a9c483bbf4edd62ce9acd` |
| `artifacts/run-2/planet_scale.json` | `15ba6a4b957486d073ef92f08104ea2827c0224d3abc9611671acfa95a3bf92c` |
| `artifacts/run-{1,2}/shots.json` | `6088589e21c209613c0859807c8e2d273e9ff057073ca58d455efd681446669a` |
| `artifacts/run-1/shots-jitter.json` | `fd416fb818398fd10b2bbacc395227edfdf8280d1b2ca4caddc3cd0e75b8818d` |
| `artifacts/run-1/shots-locked.json` | `2f8b73fd4c513f4829ef8bcc38aad13cea8765251f03bc43270806b16b468595` |
| `artifacts/run-1/production/reference-street/0.png` | `59435c8668ca65d24fdee6255951c8dcb35e07ab27f80ad8bb1ccdd97cfedbfb` |
| `artifacts/run-1/production/wall-far-side/0.png` | `906597f385144a1633e5b825877a47d6686f0a84ec33f795be63e7f80fae91a0` |
| `artifacts/run-1/production/wall-far-side-orbit/0.png` | `769fc0667376cc0710b99ef66f2a4314df783584284f70c00e1054c0cc78f4fe` |
| `artifacts/run-1/production/descent-00/0.png` | `2de2bdbbb26561f5229be2950b1775a1af95e0d5360279ae173e7f1c68cdc3af` |
| `artifacts/run-1/production/descent-14/5.png` | `8fcca2218313903e42f142b6476c4245304ef0aa3f32b879f9eca35c5357dca7` |
| `artifacts/run-2/production/descent-14/5.png` | `9b6fa748ded35b14e181cee88436055682aafd4998c0cff25a834a4131d76a20` |
| `artifacts/kit-2/kit.json` | `8185841a84bf2d1ab45b9da2b9e790af00849f08ec2f97c914854c2801cbe8ad` |
| `artifacts/kit-2/kit-post.json` | `269ca920e2525051c895b5a434fb0b3a2873d3a7ab1324b336643ba1119d1bf6` |
| `artifacts/kit-2/swarm/conformance.json` | `e1568ec6c1309d552351509a27bf1c8d656d939efa368a6398ce41439dfa` |
| `artifacts/kit-2/gravity_lattice/conformance.json` | `c3065ef3e243be1f5a4bfeca219c39055bce6f384f8b5de0947d7a82f3e7b357` |

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One command renders a locked camera 1 m from a wall on the far side of the Planet, and the same camera in orbit. Consecutive frames differ by less than the noise floor. | met | Two fresh runs of `planet_scale_shots.mjs` and `FRAME_TESTS`; independent Python recomputation of `farWall` from raw `fine/patch.nadir.5.4.bin`; NumPy pixel check of all `668` PNG files in `run-1` and `run-2`; `tools/png_stats.py`, `tools/png_pair_diff.py`, and `jq`; live GPU attack at `1 m` and `0.25 m` on the far-side wall corner and at `150 km` orbit. | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/step4_frame_stats.json`, `artifacts/review-1/crops/native_wall_far_side.png`, `artifacts/review-1/attack/attack_results.json` | `shots.json` SHA-256 matches across both repeats, `run-1`, and `run-2`. Python `farWall` matches polygon `692` (`176.9 deg`, `2999.04 m2`, height `251.87 m`, diff `<= 1.8e-12`). Locked pairs `(0,1)` and `(1,2)` for `wall-far-side` and `wall-far-side-orbit`: `changed 0, visible 0, mad 0.0, max 0` in both runs (`tools/png_pair_diff.py`: `0.0, 0.0`). Zero repeated `64x64` or `32x32` blocks. Jitter control breaks both shots (`28566` and `3554` changed). Attack: `0` locked changed across all `9` new poses. Level 1. | `wall-far-side` and `wall-far-side-orbit`: `0, 0, 0.0, 0` on both pairs in `run-1` and `run-2`, floor `0`, jitter fails line 1 (`28566` and `3554`). |
| The frames of an orbit-to-street descent hold no depth-fight pixels, by a check of consecutive frames with the camera stopped at 20 heights. | met | Independent verification of `descent(20)` formula; NumPy recomputation of all `20` stops in `production` and `fault-classic-depth` across `run-1` and `run-2`; `jq` and `tools/png_pair_diff.py`; determinism check across `nearScale = 1` frames `(2,4,6)` and `nearScale = 1.01` frames `(3,5)`; ray-cast of `reference-street` diff pixels against raw package `.bin` files; native `1:1` crop inspection; live GPU attack at `150 km`, North Pole, South Pole, and reversed ascent order. | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/step4_frame_stats.json`, `artifacts/review-1/step4_ray_check.json`, `artifacts/review-1/crops/native_reference-street-ties.png`, `artifacts/review-1/crops/native_descent-00-centre.png`, `artifacts/review-1/attack/attack_results.json` | `0` mismatches against `run-1` and `run-2` JSON. All `20` stops stay under the limit (`182` changed, `58` visible): `2..91` changed (`<= 0.0044 %` of frame), `0..30` visible. All `20` classic-depth stops fail (`614..311608` changed, `171..136935` visible; `tools/png_pair_diff.py` on `descent-00`: `0.0` reversed against `0.59` classic). Ray-cast proves the `91` street tie pixels sit on crossing `panel`/`hull` faces inside `local/Access` (`0.14..1.45 mm` gap at `159..190 m`). Attack: `0/0` at `150 km`, `9/1` North Pole, `3/0` South Pole (classic: `26469..266905`). Level 1. | `0` stops over limit (`182 / 58`), worst `91 / 29` (`0.0044 %`), classic fails all `20` stops (up to `311608 / 136935`, `15 %`). |
| Needs: the kit passes `reversedDepthBuffer` to the renderer when a scene asks for it (`three/kit/runtime/kit.js:67`), with float depth targets in `post.js`. It is off for every other scene, and the kit tests and the conformance of `swarm` and `gravity_lattice` still pass. | met | Source audit of `kit.js`, `post.js`, `API.md`, and `three/node_modules/three/src/renderers/common/Textures.js:159`; two fresh runs of all `91` kit unit tests; raw JSON audit of `artifacts/kit-2/` (`kit.json`, `kit-post.json`, `swarm/conformance.json`, `gravity_lattice/conformance.json`, and `page.txt` files); depth texture audit in `run-1`, `run-2`, and step 5 attack. | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/repeat-1/kit-unit.txt`, `artifacts/review-1/repeat-2/kit-unit.txt` | `kit.js:68-73, 97` and `post.js:40, 72` wire `reversedDepthBuffer` and `depth32float`. Production creates only `depth32float x4: 2, depth32float x1: 1`; classic creates only `depth24plus x4: 2, depth24plus x1: 1`. Both kit unit repeats pass `91/91` tests (`exit 0`). `kit-post.json`: `26/26` PASS. `swarm`: `reversedDepth false`, `msaa 4`, `error null`, conformance `pass true` (`17` rows, `0` failed). `gravity_lattice`: `reversedDepth false`, `msaa 4`, `error null`, conformance `pass true` (`21` rows, `0` failed). Level 1. | `91/91` unit tests pass, `26/26` post checks pass, `swarm` (`17` rows) and `gravity_lattice` (`21` rows) run with `reversedDepth false` and pass conformance. |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative controls (proof command on faulted copies of `run-1`)

- Command: `.venv/bin/python three/scenes/synth_borg/tools/planet_scale.py --out <copy> --judge-only` on `7` hardlinked copies under `artifacts/review-1/neg_ctrl/` via `artifacts/review-1/run_neg_ctrl.py` (Level 1, output in `artifacts/review-1/neg_ctrl/results.json`).
- Expected break: `0_clean` exits `0` with `met: true`; each planted fault exits `1` or moves its numbers.
- Output:
  - `0_clean`: exit `0`, `met: true`, all `5` gates `true`.
  - `1_black_frame` (`production/wall-far-side/0.png` replaced with all-black `1920x1080` PNG): exit `1`, `met: false`, `line1_met: false`, gate `"every production shot is lit": false` (`wall_lit: 0.0`, `wall_locked_01: 2073600`).
  - `2_shifted_block_locked` (`64x64` block at `(900, 400)` rolled by `4 px` in `production/wall-far-side-orbit/1.png`): exit `1`, `met: false`, `line1_met: false` (`changed: 4041, visible: 3127, max: 148`).
  - `3_swapped_descent_pair` (`production/descent-10/3.png` replaced with `fault-classic-depth/descent-10/3.png`): exit `1`, `met: false`, `line2_met: false`, `stops_over_floor: ["descent-10"]` (`changed: 2120, visible: 1039`).
  - `4_depth24_in_prod` (`depthTextures` in `production/wall-far-side/shot.json` changed to `depth24plus`): exit `1`, `met: false`, float32 depth gate `false`.
  - `5_sabotage_jitter_gate` (`fault-jitter` frame `1.png` replaced with `0.png` on both wall shots): exit `1`, `met: false`, gate `"jitter fails line 1": false`.
  - `6_audit_ungated_fields` (`console_errors` set to `1`, `complete` set to `false`, and `depth` changed to `near: 5.0, far: 5000.0` in `production/wall-far-side/shot.json`): numbers moved (`console_errors.production: 1`, `wall_complete: false`, `wall_near_far: [5.0, 5000.0]`), yet the command exited `0` with `met: true` (Finding 1).

### Attack (unrun poses, 0.25 m near boundary, 150 km far range, both poles, and reversed ascent)

- Command: `python3 tools/gpu_lock.py run --owner planet-scale-review -- .venv/bin/python three/scenes/synth_borg/project/planet-scale/artifacts/review-1/run_attack.py`, running `planet_scale_page.mjs` on `9` poses with reversed depth, classic depth (`?reversed=0`), and `1 mm` jitter (Level 1, outputs in `artifacts/review-1/attack/attack_results.json` and `artifacts/review-1/attack/attack_sheet.png`).
- Expected check: expose depth failure near `0.18 m`, precision collapse near `180 km`, pole basis bugs at `lat +-89.5 deg`, or order dependence on a bottom-up ascent.
- Output (`0` console errors across all `3` runs, every shot `complete: true`, `near: 0.18, far: 180000`, `depth32float` only in reversed mode):
  - `extreme-orbit-150km` (far side, `150 km` altitude, limb near `166 km`): reversed `0` locked, `0` stepped changed, `0` visible; classic `26469` stepped changed, `17821` visible (`max 144`), and `64708` pixels corrupted on frame `0`.
  - `north-pole-orbit` (`lat +89.5 deg`, `18992 m`): reversed `0` locked, `9` stepped changed, `1` visible (`max 8`); classic `266905` changed, `111952` visible (`max 143`).
  - `south-pole-orbit` (`lat -89.5 deg`, `18992 m`): reversed `0` locked, `3` stepped changed, `0` visible (`max 3`); classic `260641` changed, `111745` visible (`max 125`).
  - `far-wall-corner-1m` (oblique view at top corner of polygon `692`, `1 m` out): reversed `0` locked, `0` stepped; `1 mm` jitter shifts `100234` pixels (`max 4`).
  - `far-wall-corner-025m` (`0.25 m` from polygon `692`, `0.07 m` past near plane): reversed `0` locked, `0` visible stepped (`276` pixels at `max 1`, classic `251` at `max 1`), no clipping (`lit: 1.0`); `1 mm` jitter shifts `89615` pixels (`max 5`).
  - Reversed-order ascent (`4 m -> 538 m -> 4990 m -> 18992 m`): `0` locked on all `4` stops; stepped fights stay far under limit (`93/38`, `5/0`, `34/26`, `26/2`) against classic (`4031..318359`). Mean brightness differed from `run-1` because another session updated `far.js` in the shared checkout between runs.

## Findings

No blocker prevents acceptance. Five non-blocking findings sit in the proof script, prose, and shot framing:

1. **`planet_scale.py` records `console_errors`, `near`, `far`, and `complete` without gating them in `report["met"]`**
   - Code: `three/scenes/synth_borg/tools/planet_scale.py:124-143` and `three/scenes/synth_borg/tools/planet_scale_page.mjs:97-100`.
   - Evidence: Negative control `6_audit_ungated_fields` (`artifacts/review-1/neg_ctrl/results.json`) exited `0` (`met: true`) with `console_errors.production: 1`, `complete: false`, and `near: 5.0, far: 5000.0`.
   - Cause: `gates` checks `lit`, classic failure, jitter failure, `reversed_depth`, `msaa_samples`, and `depth_textures`, but does not check `console_errors == 0`, `complete is True`, or `(near, far) == (0.18, 180000)`. In `planet_scale_page.mjs:97-100`, a startup `s.error` exits the wait loop without calling `process.exit(1)`. In clean `run-1`, `run-2`, and the attack run, all console error counts are `0`, every shot is complete, and every shot uses `0.18` and `180000` (Level 1).

2. **`PROOF.md` misidentifies the cause and location of the `91` depth-tie pixels in `reference-street`**
   - Picture fault: `artifacts/run-1/production/reference-street/{2,3}.png`, crop box `(750, 190, 430, 145)` (`artifacts/review-1/crops/native_reference-street-ties.png`); `artifacts/run-1/production/descent-18/{2,3}.png`, crop box `(700, 115, 530, 150)` (`artifacts/review-1/crops/native_descent-18-ties.png`).
   - Numbers: `91` changed and `29` visible pixels (`max 13`) in `reference-street`; `55` changed and `30` visible (`max 14`) in `descent-18`. Ray-casts of the `6` largest-diff pixels (`artifacts/review-1/step4_ray_check.json`, Level 1) all hit one batch (`local/Access`) at `159.0..190.4 m` distance, where `panel` faces cross `hull` faces with gaps of `0.139..1.454 mm` (`panel` ahead at `(951, 237)`, `hull` ahead at `(803, 236)`).
   - What the eye sees: six diagonal ribs cut into the underside of the overhead bridge above the street camera. Classic depth turns all six ribs bright yellow (`3815` px), while reversed float32 reduces the fight to razor-thin seam specks (`91` px).
   - Cause: `PROOF.md` ("Noise floor and the limits") names these pixels "far structure at the horizon, where several batches cover the same surface". The depth-buffer conclusion holds (intersecting faces in the generator mesh cause the ties), but the faces sit inside one nearby batch (`local/Access`).

3. **`wall-far-side` fills the entire frame with a flat wall (`luma_std 0.30`), so `1 mm` jitter produces `0` visible pixels**
   - Picture: `artifacts/run-1/production/wall-far-side/0.png` and `artifacts/run-1/fault-jitter/wall-far-side/{0,1}.png`, crop box `(760, 340, 400, 400)` (`artifacts/review-1/crops/native_wall_far_side.png`).
   - Numbers: `luma_mean 23.59`, `luma_std 0.30`, `luma_min 22.61`, `luma_max 24.68`. Jitter of `1 mm` changes `28566` pixels by `max 1` (`visible: 0`).
   - What the eye sees: a dark uniform wall plate; a `30x` contrast stretch reveals a subtle horizontal seam and fine plate grain that shifts by `1` bit under jitter.
   - Cause: `farWall` (`planet_scale_shots.mjs:39-69`) picks the largest tower quad (`2999 m2`) and aims straight at its centre from `1 m`. The jitter gate still fails line 1 because the locked limit is `0`, and `wall-far-side-orbit` produces `67` visible pixels (`max 31`).

4. **Captured frames in `planet_scale_page.mjs` sit `15..42` kit frames apart, and `descent-14/5.png` shows a `1`-LSB cross-run flip**
   - Code and picture: `three/scenes/synth_borg/tools/planet_scale_page.mjs:27, 129-131`; `artifacts/run-{1,2}/production/descent-14/5.png`, crop box `(1180, 0, 200, 160)` (`artifacts/review-1/crops/native_descent_14.png`).
   - Numbers: `shot.json` frame counters step by `15..42` between captures (`SETTLE_FRAMES = 3` plus screenshot capture time while `requestAnimationFrame` runs). Pixel `(1282, 6)` in `descent-14/5.png` is `[9, 1, 0]` in `run-1` and `[8, 1, 0]` in `run-2`, moving `changed` from `3` to `2` (`visible` stays `1`).
   - What the eye sees: a single near-black pixel on an overhang edge at the top border of the frame.
   - Cause: With `?air=0&sway=0`, no scene state varies with `f.t`, so the `15..42` frame gap leaves locked frames identical (`0` changed).

5. **Minor chain-of-custody wording and `FEATURES.md` status**
   - `PROOF.md` states that commits between `dc39ffb0` and `2aa9d17b` change no file that the runs use. Commit `0aebc282` (`geometry-coverage`) committed `form.js`, `scene.js`, `stream.js`, `worker.js`, and `kit_scene.test.mjs`, which already sat uncommitted on disk during `run-1`. Disk content stayed the same between runs (`333/334` non-air PNGs identical, Level 1).
   - `three/scenes/synth_borg/project/FEATURES.md:119` still marks the `planet-scale` row as `partial`. The reviewer may not edit `FEATURES.md`.

## Warnings

- **Price table ran under heavy machine load (`fps_trustworthy: false`)**: Reversed (`reversed-1`) ran at `load_1m` `43.4..56.6` with scene GPU medians `8.398, 6.078, 5.551, 5.379 ms` (95th percentiles `11.564, 9.215, 8.326, 8.457 ms`). Classic (`reversed-0`) ran at `load_1m` `13.7..18.6` with medians `8.017, 6.266, 5.533, 5.768 ms` (95th percentiles `11.282, 9.063, 8.033, 8.445 ms`, Level 1 recomputation from `*-measure.json`). Median differences (`+0.381, -0.188, +0.018, -0.389 ms`) sit inside noise and do not count as base numbers. Re-measure when `fps_trustworthy` is `true`.
- **Both lines require `?air=0`**: Moving clouds in `air.js` change `2163..2331` pixels (`max 6`) at `reference-street` and `71104..143648` pixels (`max 111..143`) at `wall-far-side-orbit` with a locked camera (Level 1). Future time-based effects (`rain`, `steam`) need the same switch or a frozen simulation time.
- **Line 2 reference floor tracks a mesh overlap in `local/Access`**: The current street floor (`91` changed, `29` visible) comes from intersecting faces inside `local/Access`. Fixing that mesh will lower the floor and the `2x` limit.
- **Resolved shaping test note**: `traces/kit-scene-tests-today.txt` recorded `4` shaping failures (`/vj/stars`, `/vj/fog`, `/vj/haze`) during the builder's runs. Two fresh repeats on the current tree pass all `49` tests (`repeat-1/kit_scene_full.txt`, `repeat-2/kit_scene_full.txt`, Level 1).

## Notes for the next round

- **Measured noise floors and frozen round-1 limits**:
  - Line 1 (locked camera): measured floor is `0` (`changed 0, visible 0, mad 0.0, max 0`) across `reference-street`, both wall poses, and all `9` attack poses. Freeze the Line 1 limit at `0` under `?air=0&sway=0`.
  - Line 2 (depth-fight near-step check): measured street reference floor is `91` changed and `29` visible (`0.0044 %` of frame) from coplanar faces in `local/Access`. Freeze the Line 2 limit at `2x` the reference floor (`182` changed, `58` visible) until `local/Access` is repaired, then re-measure and lower the limit.
  - Keep `VISIBLE = 6` (dither step) and `LIT = (12, 0.05)` for poses up to `20 km` (at `150 km` orbit, the Planet covers `2.02 %` of the frame).
- **Wishes**:
  - Add gates in `planet_scale.py` for `console_errors == 0`, `complete is True`, and `(near, far) == (0.18, 180000)`, and exit `1` on startup `s.error` in `planet_scale_page.mjs:97-100`.
  - Offset the `panel` diagonal braces from the `hull` deck underside in the `local/Access` generator so street-level views hold zero coplanar intersections.
  - Update `three/scenes/synth_borg/project/FEATURES.md:119` (`planet-scale`) to `done`.
