ACCEPTED

## Bar check against round 1

The `### kit-scene` entry in `three/scenes/synth_borg/project/TODO.md` matches the verbatim copy in `proof/review-1.md` with no change:

```markdown
### kit-scene
The scene runs on the kit.
- Done when: `node three/kit/build.mjs three/scenes/synth_borg` builds, and `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` reports an effect for every row of the scene.
- Done when: a Syphon grab on the test name shows the city, by a pixel check.
- After: `city-package`. Needs: the kit's writer for the contract rows and for `project` in the skip list of `three/kit/build.mjs`.
```

## State

- `git HEAD`: `2928fe6d5b6c6710e1b709e12b8edefa8d93145b`. Commits between `44635b6b` and `2928fe6d` (`a68c4eeb`..`2928fe6d`) change no runtime or proof file of `kit-scene`. Uncommitted files include `three/scenes/synth_borg/`, `three/kit/build.mjs`, and `osc/contract.json` with `make osc-sync` outputs.
- `load_1m`: `59.8` at Step 1 (`python3 tools/vj_status.py`).
- `fps_trustworthy`: `false` (`load_1m` 59.8, no Blender or Godot running).
- `dist/` parity: all `10` `.js` files in `three/scenes/synth_borg/dist/scene/` match their sources byte-for-byte; `dist/kit/rows.js` matches all `16` contract rows of `osc/contract.json`; `dist/scene/project/` does not exist.
- Traces match artifacts: `traces/run-{1,2}-proof.txt` match `artifacts/run-{1,2}/proof.json` (plus trailing `proof exit 0`), `traces/coverage.txt` matches `artifacts/coverage/coverage.json`, `traces/roof-pick.txt` matches `artifacts/roof-pick/roof_pick.json` (plus trailing `exit 0`), and `traces/run-{1,2}-cold.txt` confirm `"alive": false` and `"running": false` before and `"alive": false` after both runs. `package_server.py status` at review start was `"alive": false`.

### SHA-256 chain of custody

Full manifest of 13 scripts, 15 traces, and 124 artifacts is saved in `artifacts/review-2/hashes.json`. Key files named in `PROOF.md`:

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/kit_scene_proof.py` | `7a0a4c610c44c14716297e44985eeb0ef4c0e69583e37b23b89eea87faf0488c` |
| `three/scenes/synth_borg/tools/kit_scene_grab.py` | `7fb124027cd90267ee7fdef96542ccf9032cc4a2ce5d9135097868096a6e8e47` |
| `three/scenes/synth_borg/tools/borg_page.mjs` | `94e594e26a875688df476c140f8aba67e570b97779b1eb371aa2453d582db2ec` |
| `three/scenes/synth_borg/tools/kit_scene_numbers.py` | `23c50d19cf5f9d5e68bf04530876ef4a3a1ee566e81f2dbeb9a53f9a2daca935` |
| `three/scenes/synth_borg/tools/kit_scene_coverage.py` | `b4a7582e84b47cc68ad83530fc07c74acddaba1d1ee38b5def9127f12b16bc66` |
| `three/scenes/synth_borg/tools/kit_scene_roof_pick.py` | `ce9208d43d6d2bc7097174869acec35ea747a4c5f2d402320356be3203bb9845` |
| `three/scenes/synth_borg/tools/package_server.py` | `9193c9b5835b92e9977f77ef2fa0b7f7d203ddcbc5b822d90a48e62fbc1db127` |
| `three/tests/kit_conformance.py` | `2385be7d0601f603ddba4a3f9e4ecf75382791c871bce068d42850a138497013` |
| `three/kit/build.mjs` | `a4512b2d019b845ef1d1b018a53b8d8e3bea294de56ac4de574c14c6bea74be6` |
| `three/scenes/synth_borg/tests/kit_scene.test.mjs` | `b94ea3fa3c6f20ba90ebdd38ebe24c37a19a3abc1e5fa154b3d6d450167385b9` |
| `three/scenes/synth_borg/tests/kit_scene_gates_test.py` | `5ec4fc6027a4347dd674dd7a940a4bea40d9e35a45fa98f632bf176fffb5c49a` |
| `three/scenes/synth_borg/scene.js` | `aaeb8a4830912e41be5914233bb3550ecaadc4f688b593351cccc7185f14c1db` |
| `three/scenes/synth_borg/frame.js` | `3ca9acd9f46c240f0af3d42827ddf816913c71090a9d44664f372a8aed4d0514` |
| `traces/run-1-proof.txt` | `539c7fdadeaff664afdcc64b2e04eac1a42874bbdaa99edd24c8d2376c8d30e6` |
| `traces/run-2-proof.txt` | `920eeaddf694a1d11eb436e828c57c4a4047e32cb7cdcd4a6a6c4a94da4e7b72` |
| `traces/run-1-cold.txt` | `92df4d76f2eb6ca4b43d0c7f633f00022a25d08a21410d29bc4723172cca8ef0` |
| `traces/run-2-cold.txt` | `dab6ba4c001ccf7811aefbf4f8ca260d97b8293ee77c843d703176a7baa7e4db` |
| `traces/gates.txt` | `2e0712f621a09029b4d4ea53b632bb487bd1355105f722f81125ecfa54201877` |
| `traces/coverage.txt` | `a1ab9d5c2b0a35f85aed41a5f0866975f6cf84fd862757f0445a90c3d5c57317` |
| `traces/roof-pick.txt` | `83a4270b02219ee5c3cb1a637460d515caf515522102bfbbd05b37ed595025f3` |
| `traces/run-1-numbers.json` | `3529dfa21f57a62c6d8e9104a160b2dce35f387de9e4352a1c1ca25f7f34d618` |
| `traces/run-2-numbers.json` | `9a7ae06643d9ca03567aa20afd330fe747e619841a84c03a108732ac519d1e1b` |
| `artifacts/run-1/proof.json` | `dd4c53268e639411b2d78cd56e35f51112d22e279bed3030731820a4ffba4f0c` |
| `artifacts/run-1/conformance.json` | `0eb9180018f41f970633da378cbd361e60e157986f9893719231138a4e6ca1f5` |
| `artifacts/run-1/grab/grab.json` | `e1eed35c4d89ccd0704282936e93c33cd903570e72ac4405fc1aaddd0f16de50` |
| `artifacts/run-1/grab/street.png` (same in run 2) | `b109f747b9abbd3a0394fbeed551dbca8ddb64bbba15340dbe42ee5cd568bcef` |
| `artifacts/run-1/grab/roof.png` (same in run 2) | `4f7527e0a0ccf748590d4f558dde71cdbbfd2c37dd15b3f6a9bde9ee438c4074` |
| `artifacts/run-1/grab/high.png` (same in run 2) | `8aee1ddb87d31b995495b77fe00fbeaaf8e78f840ef5f341bee1828a640f8b18` |
| `artifacts/run-1/grab/orbit.png` (same in run 2) | `2cf9d771f3c90e5b7d39e301dfcea5a52349ba4b08acb91fc2bcca28c090242d` |
| `artifacts/run-1/grab/control.png` | `1f34dc8c5d4aac902b3af29e4d42bb76839ae8b1279bab7dc5680436b750e4a3` |
| `artifacts/run-1/stills/street.png` (same in run 2) | `6f19a0065c947d80a35d81211a1baa4b9058cb4dd823573642c1e52344d56b64` |
| `artifacts/run-1/stills/roof.png` (same in run 2) | `8d2d2d0b649f64de551e5903bb96ce68fbba28e1c0734ac55528f14f7c8f767c` |
| `artifacts/run-1/stills/high.png` (same in run 2) | `ffa40c47cab3c86a9c834b422561f38f7a0b454444e9c3151be7142a942a6626` |
| `artifacts/run-1/stills/orbit.png` (same in run 2) | `36a38953bfc3933912ca9022e7a9169d82d29c785647b68d62bb572c9ef90db9` |
| `artifacts/run-2/proof.json` | `d9f0317663a8630c7cc90f1d07c95af2485ef2340a5bf3a47416d410dde85ca4` |
| `artifacts/run-2/conformance.json` | `660bbd05772afcd0d62bcffe78ca8cbd6a870caf8a8791854faeff2fa1c18ce9` |
| `artifacts/run-2/grab/grab.json` | `a2cc4e46260a5bc1e19769bd16702bd1cf2a5b4a07686a7419609fdf96a56996` |
| `artifacts/run-2/grab/control.png` | `a97335083fa9050cb196bc0931568b0dc2caf8d116c410ee347261aeb7d281fc` |
| `artifacts/coverage/coverage.json` | `b21746011335e525173e7c854027fa486226ee4ae1439103a9f1b8066907f35e` |
| `artifacts/roof-pick/roof_pick.json` | `0abbdcf6266ec12fb1497d18cf6409b99aaddf9f06b6768914ca480d421ba7eb` |

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| `node three/kit/build.mjs three/scenes/synth_borg` builds, and `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` reports an effect for every row of the scene. | met | Independent check of `dist/scene/*.js` and `dist/kit/rows.js` vs `osc/contract.json`, recomputation of `run-{1,2}/conformance.json` and `traces/run-{1,2}-cold.txt`, two independent runs of `kit_scene_gates_test.py`, and planted-fault negative controls on `kit_scene_proof.verdict` | `artifacts/review-2/recomputed.json`, `artifacts/review-2/gates_run1.txt`, `artifacts/review-2/gates_run2.txt`, `artifacts/review-2/neg_ctrl/neg_results.json`, `traces/run-1-cold.txt`, `traces/run-2-cold.txt` | `10/10` `dist/scene/*.js` byte-identical to source, `16/16` contract rows in `dist/kit/rows.js`, no `project/` copy. Both runs started cold (`alive: false`, `running: false`, `package_server_started_here: true`) and stopped the server after. Both runs: build `0`, unit `0`, conformance `0`, `pass: true`, `replay_pass: true`, `pulse_pass: true`, `/vj/takeover` `kit_control` + `verified: true`, `15/15` scene rows `effect` (`syphon_direct_effect: 15`, ratios `4.83..3452.28` run 1, `3.90..2534.76` run 2; `host_check_effect`: `15` run 1, `12` run 2). Gate test ran twice: `3/3` OK, `rc=0`. | `run-1` and `run-2`: exit codes `0, 0, 0, 0, 0`, `package_server_started_here: true`, `16` rows, `15/15` `effect` (`4.83..3452` run 1, `3.90..2535` run 2), `/vj/takeover` `verified`, `gates` `3` tests OK. |
| A Syphon grab on the test name shows the city, by a pixel check. | met | Independent NumPy/PIL recomputation of all `run-{1,2}` PNGs, `tools/png_stats.py`, `tools/png_pair_diff.py`, 64x64 and 32x32 repeated-block scans, full-frame and native 1:1 crop visual checks, cold-start live run of `kit_scene_grab.py`, and `seed=42, t=5` reversed-order Chrome attack | `artifacts/review-2/recomputed.json`, `artifacts/review-2/png_stats_run1.json`, `artifacts/review-2/png_pair_diff.jsonl`, `artifacts/review-2/crops/*.png`, `artifacts/review-2/cold_grab/grab.json`, `artifacts/review-2/seed42_attack.json` | Exact match to every number in `PROOF.md`: `1920x1080`, `0` repeated non-black 64x64/32x32 blocks across all city poses; `street` edges `0.0160`, lit `0.4515`, ref diff `0.0000` (max `0.72`); `roof` `0.0151`, `0.5435`, ref diff `0.0000` (max `0.72`); `high` `0.0591`, `0.7035`, ref diff `0.0000` (max `0.72`); `orbit` `0.2778`, `0.2133`, ref diff `0.0000` (max `4.65`); `control` edges `0.0021`, lit `1.0`, ref diff `157.352`/`157.350`, `city: false`. `grab` vs `stills` `share_over_12 = 0.0` and `ref_changed_gt8 = 0.0` on all 4 poses. All `page-<pose>.json` report `complete: true`, `errors: 0`, and `shown` identical to Chrome stills. Live cold-start `kit_scene_grab.py` attack: exit `0`, `pass: true`, `1560` frames, `0.0` ref diff on all 4 poses. | `run-1` / `run-2`: all 4 poses `complete: true`, `city: true`, ref diff `0.000` (`REFERENCE_MAX = 1.0`), `control` `city: false`; `1479` / `1600` frames published, `0` slot errors. |

## Earlier rounds (round 1 findings)

1. **Streamed batches not placed on upload (`scene.js:153-167, 207-218`)**: `FIXED`.
   - Code: `scene.js:150, 167-169, 225-230` now places each uploaded slot immediately (`offsetOf(o, frame.eye, offset)`) and runs `this._stream.tick()` before positioning `placed`.
   - Evidence: `grab` vs `stills` mean abs luma difference dropped to `0.0000` (`0` pixels over `8` luma) on all 4 poses in both runs (`artifacts/review-2/recomputed.json`, `png_pair_diff.jsonl`). Native 1:1 crops of every round-1 fault zone (`artifacts/review-2/crops/street_r1_zone_still.png`, `high_r1_zone_still.png`, `orbit_south_still.png`, `roof_new_center_grab.png`, `roof_new_bottom_grab.png`) show zero misplaced `[0, 0, 0]` geometry. Recomputed `coverage` (`orbit` black `0.7867`, `no_geometry 0.5313`, `culled 0.0`, `unlit 0.2554`) and `roof-pick` (`rise.json tower-roof` top at `lit 0.5435`, `edges 0.0151`, `score 0.00821`) match `PROOF.md`. Attack 2 (`seed=42, t=5`) gives `still=1` vs `fixed=1` difference `0.0000` mean, `0.00` max on both `orbit` and `roof`.
2. **Cold start failed (`kit_scene_proof.py:40-49`)**: `FIXED`.
   - Code: `kit_scene_proof.py:49-57` starts `package_server.py` before step 3 (`conformance`) and stops it in `finally` when it started it. `PROOF.md` documents the `package_server.py start` precondition for standalone `kit_conformance.py` until item `package-serving` moves serving into `three-host`.
   - Evidence: `traces/run-1-cold.txt` and `traces/run-2-cold.txt` record `alive: false` and `running: false` before and `alive: false` after; `proof.json` records `package_server_started_here: true` with exit `0` on all 5 steps; live Attack 1 ran `kit_scene_grab.py` from cold (`alive: false`, `running: false`) to exit `0`, `pass: true`.
3. **Proof gates accepted failed conformance, failed unit tests, and missing reference stills (`kit_scene_proof.py:60`, `kit_scene_grab.py:86`)**: `FIXED`.
   - Code: `kit_scene_proof.py:82-101` gates line 1 on `build`, `unit`, `conformance` exit `0`, `conf["pass"] is True`, `takeover_verified is True`, and all scene rows `"effect"`; line 2 gates on `stills` and `grab` exit `0`, `grab["pass"] is True`, all 4 stills present, `complete`, and `0` console errors. `kit_scene_grab.py:87-91` raises `SystemExit` on missing reference PNGs and tightens `REFERENCE_MAX` to `1.0`.
   - Evidence: two independent runs of `kit_scene_gates_test.py` (`artifacts/review-2/gates_run1.txt`, `gates_run2.txt`, `rc=0`, 3 tests OK) and Negative control 1 (`artifacts/review-2/neg_ctrl/neg_results.json`), where every planted fault fails with `rc=1`, `city: false`, or `SystemExit`.
4. **`settle()` ignored `__borg.complete` and spun on animated `control`; `PROOF.md` omitted `max_signed_bias` (`kit_scene_grab.py:55-68, 113`)**: `FIXED`.
   - Code: `scene.js:197-204` writes `__borg` (`complete`, `pose`, `shown`, `errors`) via `write_page_report` once a second outside `update`; `kit_scene_grab.py:57-79, 120-122` waits for `complete` at the expected `pose` before grabbing and grabs `control` once `3 s` after load. `PROOF.md` lists all four idle floor metrics (`mad`, `max_tile_delta`, `changed_frac`, `max_signed_bias`).
   - Evidence: `artifacts/run-{1,2}/grab/page-<pose>.json` match `stills/<pose>.json` `shown` counts on all 4 poses with `complete: true` and `errors: 0`; live Attack 1 settled all 4 poses in `3.9` to `10.3 s` and grabbed `control` cleanly.

## Negative control and attack

### Negative control 1 (planted faults on `kit_scene_grab.numbers` and `kit_scene_proof.verdict`)
- Command: `.venv/bin/python` inline script running `kit_scene_grab.numbers` on faulted copies of `run-1/grab/roof.png` (`roof_black.png`, `roof_shift_20px.png`, `roof_swapped_high.png`, missing reference PNG) and `kit_scene_proof.verdict` on faulted copies of `run-1` JSONs under `artifacts/review-2/neg_ctrl/`.
- Expected break: clean copies pass; every fault flips `city` to `false`, raises `SystemExit`, or returns `rc=1` with `met: false`.
- Output (`artifacts/review-2/neg_ctrl/neg_results.json`):
  - `grab_clean_roof`: `city: true` (`edges: 0.0151`, `lit: 0.5435`, `reference_difference: 0.0`).
  - `grab_fault_black`: `city: false` (`edges: 0.0`, `lit: 0.0`, `reference_difference: 13.694`).
  - `grab_fault_shift_20px`: `city: false` (`reference_difference: 4.583 > 1.0`; caught by the tightened round-2 ceiling).
  - `grab_fault_swapped_high`: `city: false` (`reference_difference: 12.598 > 1.0`).
  - `grab_fault_missing_ref`: raised `SystemExit("reference still missing: ...")`.
  - `verdict_clean`: `rc: 0, met: true`.
  - `verdict_r1_replay_takeover_fail`, `verdict_unit_fail`, `verdict_conformance_exit1`: `rc: 1, line1_met: false, met: false`.
  - `verdict_stills_exit1`, `verdict_still_console_err`, `verdict_missing_still`: `rc: 1, line2_met: false, met: false`.

### Negative control 2 (`kit_scene_numbers.py` on 5x faulted measure copy)
- Command: `.venv/bin/python` invoking `kit_scene_numbers.py` on `artifacts/review-2/neg_measure/` (`roof-measure.json` with all `scene` GPU samples multiplied by `5.0`).
- Expected break: `scene_gpu_ms_median` and `scene_gpu_ms_p95` move 5x.
- Output (`artifacts/review-2/neg_ctrl/neg_results.json`): exit `0`; `scene_gpu_ms_median` moved `4.291 -> 21.456`, `scene_gpu_ms_p95` moved `6.351 -> 31.753`.

### Attack 1 (live cold-start Syphon grab on `THREE_TEST_BORG`)
- Command: `python3 tools/gpu_lock.py run --owner kit-scene-review -- .venv/bin/python` confirming `package_server.py` (`alive: false`) and `three_host.py` (`running: false`), running `kit_scene_grab.py --out three/scenes/synth_borg/project/kit-scene/artifacts/review-2/cold_grab --reference three/scenes/synth_borg/project/kit-scene/artifacts/run-1/stills`, and stopping `package_server.py` in `finally`.
- Expected check: verify cold-start Syphon capture, `page-<pose>.json` completion gating, and `0.000` match to Chrome stills end to end.
- Output (`artifacts/review-2/cold_grab/run.log`, `artifacts/review-2/cold_grab/grab.json`): exit `0`, `pass: true`, `1560` frames published, `slot_errors: []`, `settled_s`: `street 4.1`, `roof 3.9`, `high 6.0`, `orbit 10.3`; `reference_difference: 0.0` on all 4 poses; `control.city: false`; `three-host` stopped cleanly and `package_server.py` restored to `alive: false`.

### Attack 2 (fresh seed `seed=42`, time `t=5`, reversed pose order `orbit` then `roof`)
- Command: `python3 tools/gpu_lock.py run --owner kit-scene-review -- .venv/bin/python` capturing `?still=1&t=5&seed=42&sway=0` and `?fixed=1&seed=42&sway=0` for `orbit` (`cam:3`) then `roof` (`cam:1`) in headless Chrome (`tools/chrome_shared.py`).
- Expected check: verify no residual placement bug or order dependence at a different seed and timestamp.
- Output (`artifacts/review-2/seed42_attack.json`):
  - `orbit`: `still` vs `fixed` mean `0.0000`, max `0.00`; `still` vs `run-1/grab/orbit.png` mean `0.0000`, max `4.65`; `complete: true`, `shown: {coarse:291, fine:0, planet:390, local:100, ground:1}`.
  - `roof`: `still` vs `fixed` mean `0.0000`, max `0.00`; `still` vs `run-1/grab/roof.png` mean `0.0000`, max `0.72`; `complete: true`, `shown: {coarse:68, fine:1, planet:178, local:100, ground:1}`.

## Findings

No blocking findings remain. Two minor non-blocking hygiene notes:

1. **`kit_scene_grab.py` does not gate `complete` on `page.errors == 0` and leaves `package_server.py` running if invoked standalone**
   - Code: `three/scenes/synth_borg/tools/kit_scene_grab.py:72, 109, 134`.
   - Impact on this round: none. Every `page-<pose>.json` in `run-1`, `run-2`, and Attack 1 recorded `errors: 0`, and `kit_scene_proof.py` owns starting and stopping `package_server.py` on proof runs.

2. **Unclosed file handles in `kit_scene_proof.py:75, 89, 90`**
   - Code: `three/scenes/synth_borg/tools/kit_scene_proof.py:75, 89, 90`.
   - Evidence: `artifacts/review-2/gates_run1.txt` prints `ResourceWarning: unclosed file` under `unittest`. No effect on verdicts or exit codes.

## Warnings

- **Untrustworthy base timings (missing quiet-machine baseline)**: all 8 pose measures (`run-1` and `run-2`) ran with `fps_trustworthy: false` (`load_1m` `67.4` to `149.3`). Recomputed numbers match `traces/run-{1,2}-numbers.json` exactly:
  - `orbit`: `1566` draw calls, `11,032,880` triangles, scene GPU median `8.030` / `8.197 ms`, p95 `11.584` / `12.092 ms`, total GPU p95 `12.058` / `12.607 ms`, JS heap `1270.1` / `1255.3 MB`, GPU buffers `1121.0 MB`, first full frame `16448.6` / `10975.2 ms`.
  - `high`: `216` draw calls, `6,641,728` triangles, scene GPU median `4.755` / `4.664 ms`, p95 `7.240` / `7.246 ms`, total GPU p95 `7.859` / `7.869 ms`, JS heap `1138.3` / `1140.6 MB`, first full frame `11715.4` / `5347.3 ms`.
  - `roof`: `130` draw calls, `6,364,252` triangles, scene GPU median `4.291` / `4.177 ms`, p95 `6.351` / `6.353 ms`, total GPU p95 `6.885` / `6.880 ms`, JS heap `1138.3` / `1137.6 MB`, first full frame `12190.0` / `4366.5 ms`.
  - `street`: `156` draw calls, `6,313,674` triangles, scene GPU median `4.440` / `4.216 ms`, p95 `6.587` / `6.583 ms`, total GPU p95 `7.138` / `7.131 ms`, JS heap `2299.5` / `1143.7 MB`, first full frame `3833.5` / `3543.5 ms`.
- **Host internal 60 Hz check misses 3 of 15 scene rows in run 2**: `host_check_verdict` passed `15/15` in `run-1` and `12/15` in `run-2` (`no_effect` on `/vj/bass`, `/vj/drop_env`, `/vj/hit`), while external `syphon_direct_effect` passed all `15/15` in both runs (`ratio 4.83..3452.28` run 1, `3.90..2534.76` run 2).

## Notes for later items

- Remeasure the 600-frame base timings on a quiet machine (`fps_trustworthy: true`) as input to `effect-prices`.
- `package-serving` will remove the `package_server.py` precondition on standalone `kit_conformance.py`.
- `planet-scale` will replace the height-scaled near-plane fallback (`frame.js:61`) with a reversed depth buffer.
- Consider adding `p["page"]["errors"] == 0` to `kit_scene_grab.py:134` and stopping `package_server.py` on standalone `kit_scene_grab.py` exit.
