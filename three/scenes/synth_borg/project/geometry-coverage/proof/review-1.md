ACCEPTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### geometry-coverage
Every part of the city form is in the picture, with no hole.
- Done when: one command loads the scene at the four stored poses and prints, for each level (ground, planet, local, coarse, fine), the drawn triangles and the triangles of the package batches that the streaming rule selects for that pose. The two counts are equal.
- Done when: each batch family of the package (`manifest.json`, `report.families`: ground, globe, terraces, upper, motorway, landings, rim, static, coarse, fine) shows in one frame or more, by a pixel difference against the same frame with that family off.
- Done when: frames with flat light (`?flat=1`) at the four poses hold no pixel below the horizon with no geometry. For each black area that `first-look-round1.md` names, the proof says "unlit" or "missing", with the triangle count of that area.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `kit-scene`.
- Added by the plan on 2026-12-15. Source: `first-look-round1.md`, "Not decided by this look".
```

## State

- `git HEAD`: `dc39ffb0eda5f4edaa10746cf73bd5aecbefb722` (level 1). `PROOF.md` names `c09947194d39c418a10af1d1bf8e7bb9d0cb0a52` (the `git_head` of `run-1`). `run-2` records `dc39ffb0eda5f4edaa10746cf73bd5aecbefb722`. Commit `dc39ffb0` changes only `three/scenes/synth_borg/project/HANDOVER.md`.
- `load_1m`: `19.1` at Step 1 (`python3 tools/vj_status.py`, level 1).
- `fps_trustworthy`: `false` (no Blender, Godot, or Magic runs; load is `19.1`; this item has no frame-rate bar).
- Scene files against disk: every file of `geometry-coverage` (`stream.js`, `form.js`, `worker.js`, `scene.js`, `frame.js`) matches `artifacts/run-1/scene_files.json` and `artifacts/run-2/scene_files.json` byte for byte (level 1). Two files of other panes changed on disk after `run-1`: `prices.js` changed between `run-1` and `run-2`, and `look.js` changed after both runs on line 66 (`varying(...)` around `street`, compared against `.work/geometry-coverage/synth_borg/look.js`, level 3).
- Traces against artifacts: `traces/run-1.txt`, `traces/run-2.txt`, `traces/far-fit.txt`, and `traces/slots-420.txt` match their `geometry_coverage.json` summary lines (level 1). All `776` PNG files in `run-1` match `run-2` byte for byte (`0` differing files). All `42` pose-pass folders in `run-1`, `run-2`, and `slots-420` and all `78` in `far-fit` record `ok: true`, `0` console errors, and identical camera state and visible mesh keys across `look`, `flat`, and `first` (level 1).

### SHA-256 chain of custody

The full manifest of `14` scripts, `17` traces, `2` proof files, and `4,326` artifacts sits in `artifacts/review-1/step2_custody.json` and `artifacts/review-1/artifact_hashes.json`. Key files:

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/geometry_coverage.py` | `54775f825af3ec64c0fdeaa53667c8d9176feb6b741294fb37818d037a9cad3c` |
| `three/scenes/synth_borg/tools/geometry_coverage_page.mjs` | `1807db1e7b00d55d63a5542003c24fea2363738942d328a150dd6231397a5184` |
| `three/scenes/synth_borg/tools/geometry_coverage_probe.js` | `25373342a561aa638a4cd05ca41b6f62c9dbae5aa5d97f0d978af0e0918a9ebc` |
| `three/scenes/synth_borg/tools/geometry_coverage_select.mjs` | `9998f587c4fcc154fdc33082b485a128a70ebea3946207d573e6d2f0b1ae6f21` |
| `three/scenes/synth_borg/tools/geometry_coverage_slots.mjs` | `c0607b0bc82eadef7b3ccde07e44d2b30e89db618fffe8fbba6bd0b828a3852c` |
| `three/scenes/synth_borg/tests/geometry_coverage.test.mjs` | `2bbb5ba1ff0a326d18680b1cf15d23568c8b0009b849c1899effe4aedbc1d3de` |
| `three/scenes/synth_borg/tests/geometry_coverage_gates_test.py` | `b25733df598887fad4a46f052eaea6debd9714170bd7d1a07b29e4eaf9817921` |
| `three/scenes/synth_borg/tests/kit_scene.test.mjs` | `2af12f03781f65e115d8af9c170f0b7fcae7156345b5e7b18177df0276342c80` |
| `three/scenes/synth_borg/stream.js` | `896eb922a065f8d5ad591d765cf1404e93b0cc4e2a0505521ff908110d14b6cd` |
| `three/scenes/synth_borg/form.js` | `8259734e6a3d48ce7173c91ccf3d8011fc189692e6c3a2e96239b704a88c3e39` |
| `three/scenes/synth_borg/worker.js` | `6f9aa076996c3ef95e9ceecce5ee137b42a89d3202413beafe9ea0cf530c0042` |
| `three/scenes/synth_borg/scene.js` | `faad072eb1e5ba0c7643c38dae2c1dddc77e6ea3583bfeb3635b942e07857950` |
| `three/scenes/synth_borg/frame.js` | `30936c889fbb6a345ca1f5ce3a8ed03933690a033660a23ea5b3834f1a64e02c` |
| `three/scenes/synth_borg/look.js` (disk; runs used `edf293b2dae2`) | `8d3a8ed9f96d94f61c1b7f2856fa42b49f4b375bfbfae9f29e408f057c99e83a` |
| `proof/PROOF.md` | `d85697e28fdcf24898769df19952fb77682bacc9a95ac4dd63c54245c37caa53` |
| `proof/far-fit-poses.json` | `5b2f51892b0e370ad8234a339ee5e4fe0fcbcc859fb238c1ef01c1b7d8710e96` |
| `traces/run-1.txt` | `a01141fd9127c8d785a63e2855b8f1021cdfeea49f882487398ee5e45d377f69` |
| `traces/run-2.txt` | `8b2b7de3239087c1466f2864d86b4136fbd9207e9cca02306738b6af70779293` |
| `traces/run-compare.txt` | `1e62381a741ff4ef8f5f2d019f2c9d54d083d43145be26da848707a04e82bc5e` |
| `traces/gates.txt` | `eef3610c8ffc6b046a2d957aa9be5a690f5de676babd5d9b77309dd681fed680` |
| `traces/unit.txt` | `cedca53b482cb87c9130201f886afe9f7c74d297dc724661850e7a2f40cbf72e` |
| `traces/slots-wanted.txt` | `cd3d43f82682827251b5f661141fc8a99b89cd65a812b8aac2766ad70261fc78` |
| `traces/far-fit.txt` | `9d6443581a78b66b18478d10e03ac8829b7b0ddd2293db728bb669b8910fe030` |
| `traces/slots-420.txt` | `50b7250dd9a1429205fc2fe1d3cbcacf9b070bb8ebbbe6527492ed77f34852dd` |
| `artifacts/run-1/geometry_coverage.json` | `943ed10af29f08a75ad0ce32691e5681b399c643d47a326fb9a6751d010e4a56` |
| `artifacts/run-2/geometry_coverage.json` | `39b86e6e134ea14fa213c7f65fd62783d7933fdc43d37048e21caee7886792f0` |
| `artifacts/run-{1,2}/selected.json` | `55d60e14fb4035991b90d26ff82cfc44f403fefbb4be531a5be5547e8de60fe4` |
| `artifacts/run-{1,2}/aimed.json` | `2f068987d4ebcfeb38a708f67a1106265af7cb2c4c7c062004ca1eea87c81b20` |
| `artifacts/run-1/scene_files.json` | `dc389fbbb8beeaab4671a2e0ecc945b30994f2738406010ced41e226b0aa1016` |
| `artifacts/run-2/scene_files.json` | `c9e10547c0b8c886e937d55bce51e3aaf543766a10e6dec07ac8d892732abdad` |
| `artifacts/far-fit/geometry_coverage.json` | `e6567ecd02c66fae7cc20fbff911ff505780ccf36f27c93ce05206cde52fa12c` |
| `artifacts/slots-420/geometry_coverage.json` | `857f859873e7a0d7a97d4b3c34c707fa7bba94d7b7a3ebaf8a9d23f84a2696e8` |
| `artifacts/run-{1,2}/look/street/lit.png` | `d3ac857e76476918015e2f69f5aa95426a7c88eaaf54a5674a996e6a05f1e993` |
| `artifacts/run-{1,2}/look/roof/lit.png` | `2ea05a3fbddede8e9c30f5431a86f9ecf27681bdfda20339ab3faecd64f3aa5c` |
| `artifacts/run-{1,2}/look/high/lit.png` | `4661e1a933494596dd4d2b5f2ed41dffbe33ffdd702c1975246e72298dd9997c` |
| `artifacts/run-{1,2}/look/orbit/lit.png` | `355207dbca147ff51b921a78fa029f59d5a6ee7d96b907721709859189d5898d` |
| `artifacts/run-{1,2}/flat/street/flat1.png` | `83e9558fc0d20fb3f2fb039583272d8b36e81aefb0c19b02b4257e004c61f0cc` |
| `artifacts/run-{1,2}/flat/roof/flat1.png` | `644c8a836bea5a5ec23dbd65a650fc04eb35db6d591b7169303eeb191255e30d` |
| `artifacts/run-{1,2}/flat/high/flat1.png` | `508a0854858e3cf42ab876e113a751b97fc6ffea36cd446a71827a76d993a9af` |
| `artifacts/run-{1,2}/flat/orbit/flat1.png` | `3b9d6e5649a96fb4ca443f007ed608d91b7847993b0525e126fd72e2972f0505` |
| `artifacts/run-{1,2}/first/street/lit1.png` | `ca15b5506538ac42290010999b04dfa09fff41ec95de80fc82ccd247bfb5647e` |
| `artifacts/run-{1,2}/first/roof/lit1.png` | `d00b7d616274b0fda9ae7a30abc0877589a7eb93236454bb7ca21b8e6150310d` |
| `artifacts/run-{1,2}/first/high/lit1.png` | `29be7743a8606666ac75a474b255c355021e9d07403af761a0db5905076d4e75` |
| `artifacts/run-{1,2}/first/orbit/lit1.png` | `cf9d4defcacccf4a8dea53744fb980bf54dc8803e626fd3e003695d777dd9dd6` |

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One command loads the scene at the four stored poses and prints, for each level (ground, planet, local, coarse, fine), the drawn triangles and the triangles of the package batches that the streaming rule selects for that pose. The two counts are equal. | met | Independent NumPy recomputation from raw `.bin` `sides` arrays, `selected.json`, `snapshot.json`, and `steps.json` across `run-1`, `slots-420`, and `far-fit`; two runs each of `geometry_coverage_select.mjs`, `geometry_coverage_slots.mjs`, `geometry_coverage.test.mjs`, and `geometry_coverage_gates_test.py`; `jq` hash check; Attack A on 13 unrun global poses | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/step3_repeats/summary.json`, `artifacts/review-1/attack_a/attack_a.json`, `artifacts/review-1/attack_a/attack_a_ext.json` | `0` mismatches across all `20` stored rows (`street`: `196,608 / 776,082 / 6,387,880 / 284,900 / 27,240`; `roof`: `196,608 / 1,217,576 / 6,387,880 / 513,520 / 27,240`; `high`: `196,608 / 1,960,664 / 6,387,880 / 999,840 / 0`; `orbit`: `196,608 / 3,081,700 / 6,387,880 / 1,680,130 / 0`), all `10` aimed poses, and all `12` `far-fit` poses. `same_keys: true`, overhead `1,986` (`3` calls: background sky sphere and post pass), `repeat_changed_px: 0`, `cull_exact_px: 0`. `jq` compare hash `0e7900bea8d6` matches on both runs. Widest coarse reach `0.755453 rad <= 0.76`. Rule oracle: `0` missing planet or coarse batches (`before-fix` had `4` street, `42` orbit). Level 1. | `20/20` stored rows equal (`same_batches: yes`), `0` repeat and culling changes, `jq` hash `0e7900bea8d6`, widest reach `0.7555 rad`, rule oracle `0` missing after fix (`4` street, `42` orbit before fix). |
| Each batch family of the package (`manifest.json`, `report.families`: ground, globe, terraces, upper, motorway, landings, rim, static, coarse, fine) shows in one frame or more, by a pixel difference against the same frame with that family off. | met | Independent NumPy diff of raw `lit.png`, `off_<h>.png`, and `only_<h>.png` across all `14` poses at thresholds `>8`, `>16`, and `>32`, plus `tools/png_pair_diff.py` on the best pose of each family | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/step4_numbers.json` | All `10` family batch counts match `manifest.json` (`1, 149, 149, 149, 117, 43, 1, 99, 596, 596`). Every family shows in `1..11` frames: `ground 39,054` (`aim-e661aba2cb-side`, `>32: 2,021`), `globe 145,279` (`orbit`, `>32: 23,763`), `terraces 84,942` (`aim-94b6e1aa69-down`, `>32: 57,647`), `upper 844,720` (`aim-3b3f750921-side`, `>32: 134,506`), `motorway 1,348` (`aim-3b3f750921-down`, `>32: 109`, `cover: 21,887`), `landings 11,034` (`aim-e661aba2cb-down`, `>32: 696`, `cover: 134,298`), `rim 568` (`orbit`, `>32: 187`, `cover: 632`), `static 2,000,892` (`aim-94b6e1aa69-side`, `>32: 1,654,771`), `coarse 283,411` (`orbit`, `>32: 48,490`), `fine 127,757` (`aim-3b3f750921-side`, `>32: 18,848`). Level 1. | All `10` families match `report.families` and show `568` to `2,000,892` changed pixels (`>8/255`, `>=100 px`). |
| Frames with flat light (`?flat=1`) at the four poses hold no pixel below the horizon with no geometry. For each black area that `first-look-round1.md` names, the proof says "unlit" or "missing", with the triangle count of that area. | met | Independent camera-ray horizon mask at `ERODE = 0, 1, 2`, NumPy check of raw `flat1.png`, `cover_both.png`, `cover_front.png`, and `first/lit1.png`, independent 2D triangle-box SAT projection from raw `.bin` files, `tools/png_stats.py`, repeated-block scan, and full-frame plus native 1:1 crop visual inspection | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/step4_numbers.json`, `artifacts/review-1/crops/sheet1_full_frames.png`, `artifacts/review-1/crops/sheet2_native_crops.png` | `0` dark flat pixels, `0` flat holes, `0` coverage holes, and `0` back-face-only pixels at all `4` stored poses (`street 582,450 px`, min `174.0`; `roof 2,073,600 px`, min `174.0`; `high 2,073,600 px`, min `174.0`; `orbit 656,748 px`, min `161.0`), even with `ERODE = 0`. `0` repeated non-constant `64x64` or `32x32` blocks across all `42` frames. All `11` areas of `first-look-round1.md` reproduce exact `black_share`, `unlit` verdict (`missing: 0.00`, `culled: 0.00`), and front, back, and near-crossing triangle counts (`0` mismatches). Whole-frame first-look missing below horizon is `0` on all `4` poses. Level 1. | `0` flat holes, `0` coverage holes, `0` back-face-only pixels at all `4` stored poses (`min 161.0..174.0`); all `11` areas `unlit` with exact front and back triangle counts. |
| The proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number. | met | Independent parse of `three/scenes/synth_borg/project/FEATURES.md`, verification of `ROWS` carrier prefixes against `manifest.json` and generator files (`build.py`, `architecture.py`, `seam.py`, `surface_city.py`), recomputation of triangles and changed pixels for all `16` rows, and visual inspection of all `16` native crops | `artifacts/review-1/step2_audit.json`, `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/crops/sheet3_row_crops_native.png` | Exactly `16` rows in `FEATURES.md` (lines `93..108`) name `geometry-coverage`; `ROWS` covers all `16` with `0` missing and `0` stale selectors and covers all `100` `local/` batches. All `16` table rows in `PROOF.md` match recomputed drawn triangles, changed pixels, best pose, and existing crop files (`<= 640x360`) with `0` mismatches. `report.brace` matches `20,564` footings, `24` bridges, `85` groups. Level 1. | All `16` rows of `FEATURES.md` shown with carrier batches, drawn triangles, changed pixels, and crops under `artifacts/run-1/crops/`. |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative controls (real proof command on faulted copies of `run-1`)

- Command: `.venv/bin/python three/scenes/synth_borg/tools/geometry_coverage.py --out <copy> --redo-analysis` on `7` hardlinked copies under `artifacts/review-1/neg_ctrl/` (level 1, output in `artifacts/review-1/neg_ctrl/results.json`).
- Expected break: the clean copy exits `0` with `met: true`; every planted fault exits `1` or moves its numbers.
- Output:
  - `0_clean`: exit `0`, `met: true`, all `5` lines `true`.
  - `1_hole_flat_and_cover` (`20x20` black box at `(950, 530, 20, 20)` in `flat/roof/flat1.png` and `flat/roof/cover_both.png`): exit `1`, `met: false`, `no_hole_below_horizon: false`, `flat1_holes: 400`, `cover_holes: 400`.
  - `2_all_black_flat1_only` (entire `1920x1080` `flat/roof/flat1.png` replaced with `[0, 0, 0]`, `flat/roof/cover_both.png` untouched): `flat1_dark_px` moved `0 -> 2,073,600` and `flat1_min_luminance_below_horizon` moved `174.0 -> 0.0`, but `flat1_holes` stayed `0`, `no_hole_below_horizon` stayed `true`, and the command exited `0` (Finding 1).
  - `3_family_globe_invisible` (`off_eee028ca3e.png` replaced with `lit.png` in every pose): exit `1`, `met: false`, `families_show: false`, `rows_shown: false`, `globe_shown_in: []`.
  - `4_shifted_block_culling` (`64x64` block shifted in `look/street/lit_nocull.png`): exit `1`, `met: false`, `no_hole_below_horizon: false`, `street_culling_px: 35`.
  - `5_draw_count_minus_1` (`drawn_local.triangles` reduced by `1` in `look/street/steps.json`): exit `1`, `met: false`, `counts_equal: false`, `street.counts.local.equal: false` (`6,387,879` against `6,387,880`).
  - `6_hide_seen_coarse_orbit` (one seen coarse mesh set to `visible: false` in `look/orbit/snapshot.json`): exit `1`, `met: false`, `counts_equal: false`, `rule_leaves_out_no_seen_batch: false`, `rule_oracle.coarse.missing: 1` (`coarse/patch.west.8.4`, `3,524` seen vertices).

### Attack (unrun global poles, antipode, grazing horizons, reversed order, multi-jump stream, and unselected triangle span)

- Command: I ran `geometry_coverage_select.mjs` forward and in reversed order on `13` unrun poses (`north` and `south` poles at `19 km` and `50 m`, antipode `nadir` at `10 m`, `50 km`, `150 km`, and `180 km`, east and west equatorial grazing, `nadir` tallest limb near `coarse/patch.nadir.5.9`, `180 km` zenith, and `1 m` street lookup). I then ran one `createStream` instance across all `20` poses, ran `rule_oracle` on raw package vertices, and checked whether any unselected `planet` or `coarse` batch projects a triangle into the viewport above the horizon at the `4` stored poses (level 1, `artifacts/review-1/attack_a/attack_a.json` and `attack_a_ext.json`).
- Expected check: expose any missing pole or antipode patch, slot-count overflow, slot reuse leak across jumps, or vertex-oracle blind spot.
- Output:
  - Forward and reversed pose order produced identical selections (`order_identical: true`).
  - Single long-lived `createStream` jumping across all `20` poses completed every stop with `0` mismatches, `0` dropped uploads, and `inFlight: 0` (`654` requested and uploaded).
  - `rule_oracle` reported `0` missing `planet` batches and `0` missing `coarse` batches across all `13` attack poses, including `north-pole-orbit` (`314` planet / `335` coarse seen), `south-pole-orbit` (`310` / `335` seen), and `antipode-orbit-150k` (`432` planet / `449` coarse seen, `462` coarse drawn, exceeding the old `420` slot limit).
  - Unselected viewport-spanning triangle check returned `[]` on all `4` stored poses (`street`, `roof`, `high`, `orbit`).

## Findings

No blocker prevents acceptance. Four non-blocking findings sit in the proof script, prose, and generator geometry:

1. **`flat1_holes` cannot fail `verdicts()` independently of `cover_holes`, and masks single-sided back-face holes below the horizon**
   - Code: `three/scenes/synth_borg/tools/geometry_coverage.py:600, 655-657`.
   - Evidence: Negative control `2_all_black_flat1_only` (`artifacts/review-1/neg_ctrl/results.json`). Replacing `flat/roof/flat1.png` with an all-black frame exited `0` (`met: true`, `flat1_holes: 0`).
   - Cause: `flat1_holes` computes `((flat < BLACK) & ~flat_cover & horizon).sum()`, which is always less than or equal to `cover_holes` (`(~flat_cover & horizon).sum()`). Because `flat_cover` reads the double-sided `cover_both.png`, an inverted-normal or single-sided back-face hole below the horizon renders black in `flat1.png` (`FrontSide`) yet passes both `flat1_holes == 0` and `cover_holes == 0`. Clean `run-1` and `run-2` frames have `0` dark flat pixels (`min >= 161.0`) and `0` back-face-only pixels at all `4` stored poses.

2. **`aim-3b3f750921-side` holds `5,852` back-face-only pixels above the horizon, omitted by one sentence in `PROOF.md`**
   - Picture fault: `artifacts/run-1/flat/aim-3b3f750921-side/flat1.png` and `look/aim-3b3f750921-side/cover_{front,both}.png`, crop box `(140, 0, 640, 380)` (`artifacts/review-1/crops/bf_aim_3b3f_flat.png`, `bf_aim_3b3f_overlay.png`).
   - Numbers: `5,852` pixels in bounding box `(119, 0, 1282, 379)` have back faces only (`below_horizon: 0`, `above_horizon: 5,852`; `flat1` luminance `0.0..59.1`, `first` luminance `0.0..9.4`).
   - What the eye sees: jagged pure-black gaps sit between and behind the upper-city tower shafts in `bf_aim_3b3f_flat.png`. Those same gaps light up magenta in `bf_aim_3b3f_overlay.png`.
   - Cause: `blender/scenes/synth_borg/terraces.py:471-480` gives full upper-city cells a top `deck` (`2,063..2,336 m`, outward normal dot radial up `+0.95..+1.00`) and a bottom `hull` at `UPPER_BASE = 1,225 m` with no side walls. In addition, `_piece` (`terraces.py:381-385`) skips cell-boundary edges (`same_side`). The aimed pose `aim-3b3f750921-side` stands at `2,109 m` inside that open band and views back faces of `planet/Upper.zenith.0.60` (`134/202` sampled hits, min depth `2,561 m`) and `planet/Upper.zenith.20.60` (`74/202`, min depth `1,373 m`). `PROOF.md` Line 3 writes "The 10 aimed poses and the 12 poses of `far-lights` (below) hold the same result" under a table with `back faces only = 0`. Zero holes holds on every pose, but `back_face_only_px` is `5,852` on `aim-3b3f750921-side` (and `1` on two `far-fit` poses noted later in `PROOF.md`).

3. **Three `FEATURES.md` row crops in `PROOF.md` show a point-blank blank wall, and `crop()` has a stale docstring**
   - Code and pictures: `three/scenes/synth_borg/tools/geometry_coverage.py:678`; `artifacts/run-1/crops/aim-94b6e1aa69-side/row-{upper-city-surface,roof-compounds,supports}*.png` (`artifacts/review-1/crops/sheet3_row_crops_native.png`, tiles `11, 12, 16`) and `row-arterial-motorway-beds-with-their-lamps.png` (tile `4`).
   - What the eye sees: `aim-94b6e1aa69-side` stands directly against a blank wall of `local/Upper city` (`cover_px: 2,073,600`, `100 %` of the frame), so the three selected crops show a uniform red wall. Stored-pose crops in `run-1/crops/high/` and `run-1/crops/roof/` show full city blocks with `1,714,504` to `1,843,490` changed pixels. The `motorway` crop (`1,348 px`) is very dim because `crop()` crops `lit1` at exposure `0.02`, while its docstring on line `678` states `exposure 1`.

4. **Minor state and test hygiene notes**
   - `PROOF.md` State line lists only `run-1` `git HEAD` (`c09947194`), while `run-2` ran on `dc39ffb0e` (`HANDOVER.md` only).
   - `three/scenes/synth_borg/tests/kit_scene.test.mjs:121` still passes `coarseSlots: 420` instead of `596` (all `4` stored poses want at most `356`, so tests pass).
   - `three/scenes/synth_borg/tools/geometry_coverage.py` opens several JSON files without `with` blocks (already noted in `PROOF.md` Warnings).

## Warnings

- **Missing quiet-machine GPU timing for the reach and slot increase**: `geometry-coverage` has no frame-rate bar, and all runs took place with `fps_trustworthy: false` (`load_1m` `22.6..79.9` in `run-1`, `79.9..16.2` in `run-2`, `19.1` at review start). The reach fix increases wanted coarse patches (`street 32 -> 68`, `roof 68 -> 115`, `high 157 -> 215`, `orbit 291 -> 356`) and raises `orbit` lit triangles from `11,231,104` (before-fix trace) to `11,544,544` (`+313,440` triangles, `+2.8 %`). Raising `COARSE_SLOTS` from `420` to `596` adds `71.5 MB` (`68.3 MiB`, exact buffer count: `1,121.0 MB -> 1,192.5 MB`) of GPU memory and `72..85 MB` of single-sample JS heap (`1,278..1,410 MB -> 1,359..1,483 MB`, noise unmeasured). Quiet-machine GPU timing belongs to `effect-prices` and `optimization`.
- **Four unrelated `shaping` failures in `tests/kit_scene.test.mjs`**: two fresh runs confirmed `46` pass and `4` fail (`step3_repeats/unit_kit_run{1,2}.txt`), all for `/vj/stars`, `/vj/fog`, and `/vj/haze` (owned by `atmosphere` and `live-controls`).

## Notes for the next round

- **Measured noise floor against round-1 start values**:
  - Repeat-frame noise floor across all `14` poses in both runs is `0` pixels at threshold `> 0/255` (`repeat_changed_px: 0`, `cull_exact_px: 0`, and `776/776` PNGs byte-identical between runs).
  - `MIN_DELTA = 8` and `MIN_PIXELS = 100` sit far above the `0`-pixel noise floor. Every family still exceeds `100` changed pixels even at `> 32/255` (smallest: `motorway 109 px`, `rim 187 px`).
  - `BLACK = 12` luminance sits far below the darkest flat pixel below the horizon across all `14` poses (`160.8..174.0`).
  - `ERODE = 2` px at the horizon edge had `0` holes even at `ERODE = 0` on all `14` `run-1` poses and all `12` `far-fit` poses; future runs can tighten `ERODE` to `0` or `1`.
- **Gate tightening (wish)**: in `three/scenes/synth_borg/look.js:66-72`, set `lamp.colorNode = vec3(0.5)` when `flat` is active so distant lamp polygons are not black in `?flat=1` frames. In `geometry_coverage.py:600, 656`, gate `verdicts()` on `flat1_dark_px == 0` (or compare against `cover_front` instead of `cover_both`) so an all-black `flat1.png` or a single-sided back-face hole below the horizon fails.
- **Generator note for `approach` and `free-flight` (wish)**: close or cap the open cell edges of `planet/Upper.*` between `UPPER_BASE = 1,225 m` and `highs_` (`blender/scenes/synth_borg/terraces.py:381-385, 471-480`) if any flight camera passes through that altitude band.
- **Crop selection and `FEATURES.md` sync**: prefer stored poses over wall-occluded aimed poses for representative row crops, fix the `crop()` docstring (`geometry_coverage.py:678`), and update the `16` `geometry-coverage` rows in `three/scenes/synth_borg/project/FEATURES.md` (lines `93..108`) to `done` (the reviewer may not edit `FEATURES.md`).
