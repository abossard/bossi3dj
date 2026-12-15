REJECTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### kit-scene
The scene runs on the kit.
- Done when: `node three/kit/build.mjs three/scenes/synth_borg` builds, and `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` reports an effect for every row of the scene.
- Done when: a Syphon grab on the test name shows the city, by a pixel check.
- After: `city-package`. Needs: the kit's writer for the contract rows and for `project` in the skip list of `three/kit/build.mjs`.
```

## State

- `git HEAD`: `44635b6ba054a0c6d1d0343f2a0e216b49b685ba`. Commits between `15c6fa70` and `44635b6b` (`a42ac973`..`44635b6b`) change no runtime file of `kit-scene`. Uncommitted files include `three/scenes/synth_borg/`, `three/kit/build.mjs` (adds `"project"` to `NOT_RUNTIME`), and `osc/contract.json` (adds `"three"` block to `/vj/city_glow`, synced by `make osc-sync`).
- `load_1m`: `88.1` at Step 1 (`python3 tools/vj_status.py`).
- `fps_trustworthy`: `false` (Blender pid `64325` running without runtime, high machine load).
- Traces match current artifact files: `traces/run-1-proof.txt` and `traces/run-2-proof.txt` match `artifacts/run-{1,2}/proof.json` plus a trailing `proof exit 0` line; `traces/coverage.txt` matches `artifacts/coverage/coverage.json`; `traces/roof-pick.txt` matches `artifacts/roof-pick/roof_pick.json`.

### SHA-256 chain of custody

Full manifest of all 10 scripts, 12 traces, and 116 artifacts is saved in `artifacts/review-1/hashes.json`. Key files named in `PROOF.md`:

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/kit_scene_proof.py` | `dfa1dca4a6f528e0e776a9d130b15c3fda98fe862fcbd154ffc2292008284e24` |
| `three/scenes/synth_borg/tools/kit_scene_grab.py` | `746ed912fd69a2084165a17bd34b47582a2ad4404313835f0d8fe0e28f55c027` |
| `three/scenes/synth_borg/tools/borg_page.mjs` | `94e594e26a875688df476c140f8aba67e570b97779b1eb371aa2453d582db2ec` |
| `three/scenes/synth_borg/tools/kit_scene_numbers.py` | `23c50d19cf5f9d5e68bf04530876ef4a3a1ee566e81f2dbeb9a53f9a2daca935` |
| `three/scenes/synth_borg/tools/kit_scene_coverage.py` | `b4a7582e84b47cc68ad83530fc07c74acddaba1d1ee38b5def9127f12b16bc66` |
| `three/scenes/synth_borg/tools/kit_scene_roof_pick.py` | `ce9208d43d6d2bc7097174869acec35ea747a4c5f2d402320356be3203bb9845` |
| `three/scenes/synth_borg/tools/package_server.py` | `9193c9b5835b92e9977f77ef2fa0b7f7d203ddcbc5b822d90a48e62fbc1db127` |
| `three/tests/kit_conformance.py` | `2385be7d0601f603ddba4a3f9e4ecf75382791c871bce068d42850a138497013` |
| `three/kit/build.mjs` | `a4512b2d019b845ef1d1b018a53b8d8e3bea294de56ac4de574c14c6bea74be6` |
| `three/scenes/synth_borg/tests/kit_scene.test.mjs` | `b94ea3fa3c6f20ba90ebdd38ebe24c37a19a3abc1e5fa154b3d6d450167385b9` |
| `traces/run-1-proof.txt` | `94b119adb83415204ff825ef719b769c976325106e1334c75054cd6b9b1a39fd` |
| `traces/run-2-proof.txt` | `cd87bac69e1233080631268142999b284272293132326cf73dd91c939d22b9b7` |
| `traces/run-1-numbers.json` | `c33b212d83647718146dd7fbf8cdf2e737aedb17bc5b0ea9cc897de1af2a334d` |
| `traces/run-2-numbers.json` | `93e9551c8652eed028d1fc3dd21856e53005cf7481c48437dea52f56b6dcfad3` |
| `traces/coverage.txt` | `7eb088bf2db17c286ac176a0fb1f5eb3d269d657978bee3c8a3e0454fd047b6e` |
| `traces/roof-pick.txt` | `c6abbc0b4568c451bc1b7ad787eab46d4914e043b8e4891d3c79d6c1b57c967e` |
| `artifacts/run-1/proof.json` | `ab19601dd73dedbb33087dc0b5c3303d2063dd25e580be102e84172e722d27f8` |
| `artifacts/run-1/build.txt` | `3ad008c69247a2bbd0bd6cf552049b69bf88774a4967ce4ce6e7c16c19d54879` |
| `artifacts/run-1/unit.txt` | `c90946c473cdcdadffec2070e29b9192999a26f0d8451a7df9cfd43db79d1758` |
| `artifacts/run-1/conformance.json` | `b0bd14883e8f1a4cc4ea0647116a03d81d8c4cb65717e021b49d61f88d5170a3` |
| `artifacts/run-1/grab/grab.json` | `1c520abf464cc61eaa25c67b4c347d1a0e6514401ae017d982119c90f4a5e345` |
| `artifacts/run-1/grab/street.png` | `b109f747b9abbd3a0394fbeed551dbca8ddb64bbba15340dbe42ee5cd568bcef` |
| `artifacts/run-1/grab/roof.png` | `c145d3479c1fa12828d1166a3cc79c90c2a34a67d139cecc4dbc178c7fd87bfb` |
| `artifacts/run-1/grab/high.png` | `8aee1ddb87d31b995495b77fe00fbeaaf8e78f840ef5f341bee1828a640f8b18` |
| `artifacts/run-1/grab/orbit.png` | `2cf9d771f3c90e5b7d39e301dfcea5a52349ba4b08acb91fc2bcca28c090242d` |
| `artifacts/run-1/grab/control.png` | `0d60cec0f5f3b9793f953d30ca1f650350fa199d6593870e9072952e3ae3f43b` |
| `artifacts/run-1/stills/street.png` | `fafa6a8f9e061ad37ad63deaa084ccdaf9a2d284e5cfca7a89b73bad50677681` |
| `artifacts/run-1/stills/roof.png` | `49fba592a51e916a25ba74c1bd932ad73fa4b6613230d835afd131e54fb42c61` |
| `artifacts/run-1/stills/high.png` | `6144126c18b3100003086492a49b092256b5c532b2999fb1ab768a12afeefb46` |
| `artifacts/run-1/stills/orbit.png` | `8a141d4ec203e52b8f622a7ee2c60829071edebd97574227bc69eaac6928195b` |
| `artifacts/run-2/proof.json` | `79865ff9a3bd5280ebbaca872baf3841fc25510f62e233199f067ee87b3cfed9` |
| `artifacts/run-2/build.txt` | `3ad008c69247a2bbd0bd6cf552049b69bf88774a4967ce4ce6e7c16c19d54879` |
| `artifacts/run-2/unit.txt` | `beea5659f7626c76cea3caa947666f67efccc4cd562b9ba722f7f4cb4a0a1400` |
| `artifacts/run-2/conformance.json` | `d660b8cb58eea2e1b76b4c060de945c99428a4c1ec53b949e580c7d34cd64ca0` |
| `artifacts/run-2/grab/grab.json` | `2019fafed460b56f7fc53c770f9e40e4927504ba8374f124b455525575e74b36` |
| `artifacts/run-2/grab/street.png` | `54ad9b092abe59c3a276671c509097d8658b18d29e4729d40045a13d6e4d2a9e` |
| `artifacts/run-2/grab/roof.png` | `c145d3479c1fa12828d1166a3cc79c90c2a34a67d139cecc4dbc178c7fd87bfb` |
| `artifacts/run-2/grab/high.png` | `8aee1ddb87d31b995495b77fe00fbeaaf8e78f840ef5f341bee1828a640f8b18` |
| `artifacts/run-2/grab/orbit.png` | `2cf9d771f3c90e5b7d39e301dfcea5a52349ba4b08acb91fc2bcca28c090242d` |
| `artifacts/run-2/grab/control.png` | `f64d77c101e56b637e53be064ffeda86a7a66744c4db620d2003a2240e8ad52b` |
| `artifacts/run-2/stills/street.png` | `fafa6a8f9e061ad37ad63deaa084ccdaf9a2d284e5cfca7a89b73bad50677681` |
| `artifacts/run-2/stills/roof.png` | `49fba592a51e916a25ba74c1bd932ad73fa4b6613230d835afd131e54fb42c61` |
| `artifacts/run-2/stills/high.png` | `06e523bd8540721aeaee850739ce13af5f85a67be6b5947cbb0bd8b7391d028b` |
| `artifacts/run-2/stills/orbit.png` | `416da10d413b08e1bfea9729610a8328fc4d88d9d291623cca3abbf497eed57f` |
| `artifacts/coverage/coverage.json` | `6107f989d93f3fc78c2637833453aaaf3d7ecbacd2e24874e9ca62004abede09` |
| `artifacts/roof-pick/roof_pick.json` | `7f237dfef0092b88f144f8e46995986d164af3a926855f260c555a4de06f2653` |

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| `node three/kit/build.mjs three/scenes/synth_borg` builds, and `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` reports an effect for every row of the scene. | not met | Independent audit of `dist/kit/rows.js` vs `osc/contract.json`, recomputation of `run-{1,2}/conformance.json`, negative control on `kit_scene_proof.py:60` gate, and cold-start run of `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` under `gpu_lock.py` with `package_server.py` stopped | `artifacts/review-1/recomputed.json`, `artifacts/review-1/conformance_summary.json`, `artifacts/review-1/cold_conformance.log`, `artifacts/review-1/neg_ctrl/neg_results.json` | `dist/kit/rows.js` matches all `16` contract rows (`0` `project/` copy). Stored runs pass (`pass: true`, `15/15` `syphon_direct_effect`, `1` `kit_control` verified, replay and pulse pass). **Cold start fails** (Finding 2): exit `1`, timeout after `25.0 s`, `kit.connected: false`, `frames: 0`, because neither `kit_conformance.py` nor `kit_scene_proof.py` starts `package_server.py` before step 3. Proof gate (`kit_scene_proof.py:60`) ignores `conformance` exit, `pass`, and `/vj/takeover` verification (Finding 3). | `run-1` and `run-2`: build exit `0` (`16` rows), conformance exit `0`, `15/15` `effect` (`syphon_ratio` `5.49..3446` run 1, `2.87..2329` run 2), `/vj/takeover` `kit_control`. |
| A Syphon grab on the test name shows the city, by a pixel check. | not met | Independent NumPy/PIL recomputation, `tools/png_stats.py`, `tools/png_pair_diff.py`, 64x64 and 32x32 repeated-block scan, full-frame and native 1:1 crop inspection, and live `fixed=1` Chrome attack (`orbit`, `high`, `roof`, `street`) | `artifacts/review-1/recomputed.json`, `artifacts/review-1/png_stats_run1.json`, `artifacts/review-1/png_pair_diff.jsonl`, `artifacts/review-1/diff_info.json`, `artifacts/review-1/fixed_vs_still_attack.json`, `artifacts/review-1/crops/*.png` | All recomputed `grab/*.png` numbers match `PROOF.md` (`1920x1080`, `0` repeated non-black 64x64/32x32 blocks in city poses; `street` edges `0.0160`, lit `0.4515`; `roof` `0.0164`, `0.4309`; `high` `0.0591`, `0.7035`; `orbit` `0.2778`, `0.2133`; `control` `0.0015`, `1.0`). **Reference stills (`stills/*.png`) are corrupted by a scene positioning bug** (`scene.js:153-167, 207-218`, Finding 1): every streamed batch renders at world origin `[0,0,0]` in `?still=1`, producing up to `354,305` wrong pixels (`17.09%`, mean diff `6.217` on `orbit`, floating polygon on `roof`, canyon mass on `high`, bridge mass on `street`), invalidating `stills/`, `coverage/`, and `roof-pick/`, and flashing every streamed batch at the wrong origin for 1 frame in live play. Live `fixed=1` Chrome matches `grab/*.png` to `0.0000` mean luma diff on all `4` poses. | `run-1` / `run-2` `grab.json`: all 4 poses `city: true`, `control` `city: false`; `reference_difference`: `street 0.12`, `roof 0.65`, `high 0.20`, `orbit 6.22` (open, cause not found). |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative control 1 (faulted copies of Syphon grabs tested with `kit_scene_grab.numbers`)
- Command: `.venv/bin/python` inline script importing `three/scenes/synth_borg/tools/kit_scene_grab.py` (`numbers`) on copies under `artifacts/review-1/neg_ctrl/` (`street_black.png`, `street_flat.png`, `street_swapped_orbit.png`, `street_shifted.png`).
- Expected break: each planted fault flips `city` from `true` to `false`.
- Output (`artifacts/review-1/neg_ctrl/neg_results.json`):
  - `clean_street`: `city: true` (`edges: 0.016`, `lit: 0.4515`, `control_difference: 157.915`, `reference_difference: 0.116`).
  - `fault_black`: `city: false` (`edges: 0.0`, `lit: 0.0`, `reference_difference: 15.066`).
  - `fault_flat_grey`: `city: false` (`edges: 0.0`, `lit: 1.0`, `reference_difference: 85.664`).
  - `fault_swapped_orbit`: `city: false` (`reference_difference: 17.681 > 10.0`).
  - `fault_shifted_120px`: `city: false` (`reference_difference: 11.116 > 10.0`).

### Negative control 2 (faulted measure copy tested with `kit_scene_numbers.py`)
- Command: `.venv/bin/python -c "... [sys.executable, 'three/scenes/synth_borg/tools/kit_scene_numbers.py', 'three/scenes/synth_borg/project/kit-scene/artifacts/review-1/neg_measure']"` with all `scene` GPU samples multiplied by `10.0` in copied `street-measure.json`.
- Expected break: `scene_gpu_ms_median` and `scene_gpu_ms_p95` move by 10x.
- Output: exit `0`; `scene_gpu_ms_median` moved from `6.17` to `61.704`, `scene_gpu_ms_p95` moved from `7.102` to `71.022`.

### Negative control 3 (faulted copies of `conformance.json` tested against `kit_scene_proof.py:60`)
- Command: same script in `artifacts/review-1/neg_ctrl/` evaluates `kit_scene_proof.py:60` on two faulted copies of `run-1/conformance.json`.
- Expected break: both a `"no_effect"` row and a `pass: false` replay/pulse/takeover failure flip `line1["met"]` to `false`.
- Output (`artifacts/review-1/neg_ctrl/neg_results.json`):
  - `conformance_no_effect.json` (`/vj/city_glow` set to `"no_effect"`): `met: false`, `rows_without_effect: ["/vj/city_glow"]` (caught).
  - `conformance_replay_fail.json` (`pass: false`, `recording_replay.pass: false`, `pulse_conformance.pass: false`, `/vj/takeover.verified: false`): `met: true`, `rows_without_effect: []` (**not caught**, Finding 3).

### Attack 1 (cold start of Done-when line 1 without pre-started `package_server.py`)
- Command: `python3 tools/gpu_lock.py run --owner kit-scene-review -- .venv/bin/python` stops `package_server.py` (confirming `"alive": false`), runs `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg --out three/scenes/synth_borg/project/kit-scene/artifacts/review-1/cold_conformance.json`, logs output to `artifacts/review-1/cold_conformance.log`, and restores `package_server.py` in `finally`.
- Expected check: verify whether the bar command and proof step 3 work from a cold start.
- Output (`artifacts/review-1/cold_conformance.log`): exit `1`, `cold_conformance.json` not written; `three_host.HostError: timed out after 25.0s waiting for slot on port 19210 gen>=1` (`kit.connected: false`, `frames: 0`, `total_frames_published: 0`). Finding 2.

### Attack 2 (live `fixed=1` Chrome render of all 4 poses vs `grab/*.png` and `stills/*.png`)
- Command: `python3 tools/gpu_lock.py run --owner kit-scene-review -- .venv/bin/python` serves the repo root on a local port, opens `dist/index.html?fixed=1&seed=7&sway=0&c=cam:{0..3}` in shared headless Chrome (`tools/chrome_shared.py`), waits for `__kit.ready && __borg.complete` plus 5 update frames, saves `artifacts/review-1/<pose>_chrome_fixed.png`, and computes mean and max abs luma difference against `run-1/grab/<pose>.png` and `run-1/stills/<pose>.png`.
- Expected check: prove whether `orbit`'s `6.22` difference and the visual artifacts in `stills/*.png` are caused by `still=1` failing to position streamed slots after upload.
- Output (`artifacts/review-1/fixed_vs_still_attack.json`):
  - `street`: diff vs `grab` `0.0000` (max `0.72`), diff vs `stills` `0.1160` (max `50.48`), `complete: true`, `shown: {coarse:32, fine:1, planet:110, local:100, ground:1}`.
  - `roof`: diff vs `grab` `0.0000` (max `1.28`), diff vs `stills` `0.6450` (max `79.09`), `complete: true`, `shown: {coarse:49, fine:0, planet:144, local:100, ground:1}`.
  - `high`: diff vs `grab` `0.0000` (max `0.72`), diff vs `stills` `0.1985` (max `186.90`), `complete: true`, `shown: {coarse:157, fine:0, planet:263, local:100, ground:1}`.
  - `orbit`: diff vs `grab` `0.0000` (max `4.65`), diff vs `stills` `6.2170` (max `223.52`), `complete: true`, `shown: {coarse:291, fine:0, planet:390, local:100, ground:1}`.

## Findings

1. **Streamed batches never update `mesh.position` on upload: every `?still=1` frame places all streamed batches at `[0, 0, 0]`, and live mode flashes every new/recycled batch at the wrong position for 1 frame**
   - Code: `three/scenes/synth_borg/scene.js:153-167` (`hooks.upload`) and `three/scenes/synth_borg/scene.js:207-218` (`update`).
   - Cause: `hooks.upload` writes `r.origin` into `slotOrigin[level][k]` and never updates `slotsOf[level][k].position`. Only `scene.update()` sets `mesh.position = origin - eye`, and it runs the `placed` loop (`lines 207-210`) before `this._stream.tick()` (`line 218`). In `?still=1` (`three/kit/runtime/kit.js:167-177`), `scene.update()` runs synchronously to `t = 2` while `slotOrigin` is `[0, 0, 0]` (`mesh.position = -eye`) and never runs again; when Workers finish, `stream.receive(..., still=true)` uploads and shows every coarse and fine batch while `mesh.position` stays frozen at `-eye` (world `[0, 0, 0]`). In live mode, `stream.tick()` uploads and reveals slots after `placed` was positioned, so every newly uploaded or recycled slot renders for 1 frame at `[0, 0, 0]` or the evicted patch's origin.
   - Picture faults (all 4 reference stills in `run-1` and `run-2`, kept native 1:1 crops in `artifacts/review-1/crops/`):
     - `artifacts/run-1/stills/orbit.png` vs `artifacts/run-1/grab/orbit.png`, crops `(720, 720, 480, 360)` (`orbit_south_still.png` vs `orbit_south_grab.png`) and `(720, 360, 480, 360)` (`orbit_center_still.png` vs `orbit_center_grab.png`), full diff box `(405, 14, 1117, 1066)`: `354,305` pixels (`17.09%`) differ by over `8` luma, mean diff `6.217`, max `223.52`, peak 400x300 diff `34.12` at `(720, 760, 400, 300)`. The eye sees all 291 coarse city-block batches absent from the planet surface in `stills/orbit.png`, leaving smooth bare `ground/Night` facets and sparse `planet` pieces with a pileup around `[0, 0, 0]`, while `grab/orbit.png` (and `orbit_chrome_fixed.png`, `0.0000` mean diff) shows dense city blocks across the globe.
     - `artifacts/run-1/stills/roof.png` vs `artifacts/run-1/grab/roof.png`, crop `(800, 560, 460, 360)` (`roof_diff_still.png` vs `roof_diff_grab.png`), diff box `(893, 615, 316, 204)`: `34,250` pixels (`1.65%`) differ by over `8` luma, mean diff `0.645`, max `79.09`, peak 400x300 diff `11.14` at `(840, 560, 400, 300)`. The eye sees a large smooth-shaded blue-grey polygon floating across the dark textured building wall in `stills/roof.png` (49 coarse batches piled at `[0, 0, 0]`, `718.6 m` ahead of the camera) that is absent in `grab/roof.png` and `roof_chrome_fixed.png`.
     - `artifacts/run-1/stills/high.png` vs `artifacts/run-1/grab/high.png`, crop `(760, 340, 420, 360)` (`high_diff_still.png` vs `high_diff_grab.png`), diff box `(879, 368, 446, 284)`: `15,999` pixels (`0.77%`) differ by over `8` luma, mean diff `0.198`, max `186.90`, peak 400x300 diff `3.39` at `(840, 360, 400, 300)`. The eye sees smooth-shaded grey mass polygons blocking the central canyon in `stills/high.png` where `grab/high.png` and `high_chrome_fixed.png` show sharp building structures and lamps.
     - `artifacts/run-1/stills/street.png` vs `artifacts/run-1/grab/street.png`, crop `(860, 120, 480, 360)` (`street_diff_still.png` vs `street_diff_grab.png`), diff box `(970, 82, 162, 240)`: `9,132` pixels (`0.44%`) differ by over `8` luma, mean diff `0.116`, max `50.48`, peak 400x300 diff `2.00` at `(760, 40, 400, 300)`. The eye sees a smooth blue-grey mass behind the illuminated skybridge in `stills/street.png` that occludes the vertical architectural towers visible in `grab/street.png` and `street_chrome_fixed.png`.
   - Downstream proof impact: `kit_scene_coverage.py` and `kit_scene_roof_pick.py` both run `borg_page.mjs` in `?still=1` mode, so all reported coverage shares (`orbit` `black 0.8367` vs live `0.7867`) and all seven roof-pick candidate scores were measured on broken geometry.
   - Clean grab checks: native crops of `grab/street.png` `(200, 620, 560, 320)` (`street_lamps_contact_grab.png`) and `grab/roof.png` `(520, 0, 560, 420)` (`roof_seams_grab.png`) show grounded pillar-to-pedestal-to-kerb contact, clean alloy/paving/plate finish textures, crisp lamp strips, and no floating gaps or z-fighting.

2. **Cold start fails on Done-when line 1 and on the proof command (`kit_scene_proof.py`)**
   - Code: `three/scenes/synth_borg/tools/kit_scene_proof.py:40-49`, `three/scenes/synth_borg/scene.js:25-29`, `three/scenes/synth_borg/tools/kit_scene_grab.py:104`.
   - Evidence: Attack 1 (`artifacts/review-1/cold_conformance.log`). With `package_server.py` stopped, `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` exits `1` after timing out `25.0 s` (`kit.connected: false`, `frames: 0`).
   - Cause: inside `three-host` (`tauri://`), `scene.js` reads the package from `http://127.0.0.1:19280/`. Neither `kit_conformance.py` nor `kit_scene_proof.py` starts `package_server.py` before step 3 (`conformance`); only step 5 (`kit_scene_grab.py`) starts it. Both `run-1` and `run-2` succeeded only because `package_server.py` (`pid 94540`) had been left running beforehand.

3. **Proof gates accept failed conformance, failed unit tests, and missing reference stills**
   - Code: `three/scenes/synth_borg/tools/kit_scene_proof.py:60, 75` and `three/scenes/synth_borg/tools/kit_scene_grab.py:86-88`.
   - Evidence: Negative control 3 (`artifacts/review-1/neg_ctrl/neg_results.json`, `proof_line1_fault_replay_pulse_takeover_fail`).
   - Cause: `kit_scene_proof.py:60` sets `line1["met"] = exits["build"] == 0 and bool(scene_rows) and not line1["rows_without_effect"]`, ignoring `exits["conformance"] == 0`, `conf.get("pass")`, `/vj/takeover` `verified`, `exits["unit"] == 0`, and `exits["stills"] == 0`. `kit_scene_grab.py:86` skips `reference_difference` whenever the reference PNG is absent (`out.get("reference_difference", 0) <= REFERENCE_MAX` becomes `0 <= 10`, passing silently).

4. **`kit_scene_grab.py` `settle()` polls the animated control scene for stillness and never verifies `__borg.complete`; `PROOF.md` omits `max_signed_bias` from the idle floor text**
   - Code: `three/scenes/synth_borg/tools/kit_scene_grab.py:55-68, 113` and `proof/PROOF.md:57`.
   - Evidence: `run-1/grab/grab.json` (`control.settled_s = 150.2`, `44` grabs), `run-2/grab/grab.json` (`control.settled_s = 118.3`, `28` grabs), and `artifacts/review-1/conformance_metrics.txt`.
   - Cause: `three/kit/smoke` animates continuously, so polling for `< 0.2` mean luma change wastes 2 to 2.5 minutes per run waiting for random phase alignment. On `synth_borg` poses, `settle()` relies only on a `< 0.2` pixel step without checking `__borg.complete`. In `PROOF.md:57`, the idle floor text lists `mad = 0.41` and `changed_frac = 0.011`, whereas every `syphon_ratio` in the table is computed on `max_signed_bias` (`0.0066` in run 1, `0.0149` in run 2).

## Warnings

- **Untrustworthy base timings (no quiet-machine budget baseline yet)**: all 8 pose measures (`run-1` and `run-2`) ran with `fps_trustworthy: false` (`load_1m` `31.5` to `36.3` in run 1, `80.8` to `103.6` in run 2; Blender running during parts of the runs). Recomputed numbers match `traces/run-{1,2}-numbers.json` exactly:
  - `orbit`: `1566` draw calls, `11,032,880` triangles, scene GPU median `7.559` / `8.113 ms`, p95 `9.435` / `10.668 ms`, total GPU p95 `9.870` / `11.324 ms`, JS heap `1147.5` / `1163.1 MB`, GPU buffers `1121.0 MB`, first full frame `6625.4` / `7152.1 ms`.
  - `high`: `216` draw calls, `6,641,728` triangles, scene GPU median `6.149` / `5.045 ms`, p95 `7.517` / `7.456 ms`, total GPU p95 `9.139` / `8.076 ms`, JS heap `1149.7` / `1140.3 MB` (first sample `2396.3 MB` in run 2), first full frame `4315.4` / `4779.1 ms`.
  - `roof`: `208` draw calls, `6,696,236` triangles, scene GPU median `5.556` / `5.457 ms`, p95 `8.311` / `7.718 ms`, total GPU p95 `9.220` / `8.266 ms`, JS heap `1138.2` / `1157.4 MB` (first sample `3452.5 MB` in run 2), first full frame `2612.1` / `3091.4 ms`.
  - `street`: `156` draw calls, `6,313,674` triangles, scene GPU median `6.170` / `5.253 ms`, p95 `7.102` / `7.255 ms`, total GPU p95 `8.609` / `7.895 ms`, JS heap `1173.1` / `1172.2 MB`, first full frame `2370.8` / `2938.4 ms`.
- **Host internal 60 Hz check misses 3 of 15 scene rows**: in both `run-1` and `run-2`, `host_check_verdict` reports `no_effect` for `/vj/bass` (`ratio 1.97` / `1.89`), `/vj/drop_env` (`2.07` / `2.01`), and `/vj/hit` (`2.47` / `2.38`), while `syphon_direct_effect` reports `effect` for all 15 rows via `max_signed_bias` (`ratio 2.87` to `3446.48`).

## Notes for the next round

- Fix `scene.js` so `hooks.upload` updates `mesh.position` immediately (`offsetOf(o, this._frame.eye, offset)`) and `scene.update()` runs `this._stream.tick` before positioning `placed`, then re-run `stills`, `coverage`, `roof-pick`, and both `kit_scene_proof.py` runs.
- Start `package_server.py` at the start of `kit_scene_proof.py` (before step 3 `conformance`, stopping it in `finally` if `kit_scene_proof.py` started it), and verify `kit_scene_proof.py` from a cold start with `package_server.py` stopped beforehand. Note the `package_server.py` precondition in `PROOF.md` for standalone `kit_conformance.py` until item `package-serving` replaces it.
- Tighten `kit_scene_proof.py:60` to require `exits["conformance"] == 0`, `conf.get("pass") is True`, `exits["unit"] == 0`, `exits["stills"] == 0`, and `/vj/takeover` `verified is True`; require every reference PNG to exist when `kit_scene_grab.py` is called with `--reference`.
- Measured noise floors to replace start values in round 2:
  - Chrome vs Syphon grab difference (with streamed batches properly positioned, Attack 2): `0.0000` mean abs luma across all 4 poses, max pixel diff `0.72` (`street`, `high`), `1.28` (`roof`), `4.65` (`orbit`). Replace `REFERENCE_MAX = 10.0` in `kit_scene_grab.py` with a tighter ceiling (for example `1.0` mean luma difference).
  - Run-to-run Syphon grab repeatability (`run-1` vs `run-2`): `0.0000` mean abs luma across all 4 poses (`max 0.0` on `roof`, `high`, `orbit`; `0.21` on `street`).
  - Conformance idle floor (`street` with default sway): `mad` `0.4068` to `0.6110`, `max_tile_delta` `2.6825` to `4.1150`, `changed_frac` `0.0107` to `0.0182`, `max_signed_bias` `0.0066` to `0.0149`.
- Skip the 3-second stillness wait on the animated `control` smoke scene in `kit_scene_grab.py` (grab one frame after load).
