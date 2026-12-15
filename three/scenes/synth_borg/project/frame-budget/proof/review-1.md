ACCEPTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### frame-budget
The scene GPU time that the kit's Syphon path carries at 60 fps and at 30 fps.
- Done when: `three/scenes/synth_borg/tools/frame_budget.py` runs twice at internal resolution 1.0. Each tier records the machine load before and after it.
- Done when: the result names, for each rate, the largest scene GPU time with no missed frame in 60 s.
- Needs: an unlocked screen: `three-host` renders 0 frames on a locked screen.
- Changed on the user's word of 2026-12-15, before the first review round: "ignore the load, jus tdo the runs". The runs do not wait for `fps_trustworthy`. The proof states the load of each run, and the budget holds for a machine at that load.
- Changed by the lead on 2026-12-15, before the first review round: `frame_budget.py` replaces `kit_capture_measure.py` (finer load steps, 30 fps included, shorter attended time).
```

## State

- `git HEAD`: `bd7dd13a3a5df878c86381402797f97adac07202` (branch `main`). `proof/PROOF.md` lists SHA-256 hashes for both scripts and omits `git HEAD` (Finding 4).
- `load_1m`: `60.3` at Step 1 (`python3 tools/vj_status.py`).
- `fps_trustworthy`: `false`. The user removed the `fps_trustworthy` requirement for this item on 2026-12-15 (`TODO.md`).
- Process `72679` that `tools/vj_status.py` listed under `blender_pids` had already exited before inspection, and no Blender executable ran during `run-2`, `run-3`, or the live attack.

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/frame_budget.py` | `ff12e77d2e091571816a14c76ba877ae65454fa261ea7f54e8f6ccfba71c2d32` |
| `three/scenes/synth_borg/tools/syphon_arrivals.m` | `0ab10a2093433905c03bff398e2814686078624f322602d67c63c16194403fc2` |
| `three/tests/webgpu_probe/scene.js` | `dadf6c364e8c646e8c68f81777f9ac99cb88e08fd48a7b0554412b65a281353a` |
| `artifacts/bin/syphon_arrivals` | `9803d556efcda7f51b3b8cc2f6f6dda73aa958ef70f0e2bbaee944f6be6bc95b` |
| `proof/PROOF.md` | `2be3a35e341f4fdca4b56ee12ab7b77ae667bc3a1c54522788606b1c925de8ff` |
| `traces/run-2/calibration.json` | `4f52d7b3d973b42f33e5ba2289130325074c33827257dc318251da51b1d37827` |
| `traces/run-2/result.json` | `fd8ce6cc74513b9739a81162bc494ddd02ccae7a6c1a88c07c3d9a70f7af0bfb` |
| `traces/run-2/run.log` | `516400c3458f105ff593e3d31c7915757cf993a71a9aca21e2817d61a0bc17c9` |
| `traces/run-2/page-report.json` | `b70fcbab0ce4e335c5f5e3fbb192b37c36ac9051b268147bb0d94b9e7849691c` |
| `traces/run-2/locked_02ms.json` | `4457de5d7155df9485b9b7eb3f2d1f676bb72d98a7c423016df54f67787b42d3` |
| `traces/run-2/locked_09ms.json` | `70f96876cf47ae73c3312bac6ff55da84aba875d53ba869204618164c47e6826` |
| `traces/run-2/locked_10ms.json` | `c67355f439a374ae589bbd0b39d63160f3ceccdde05092abad0cc892b7f20b22` |
| `traces/run-2/locked_11ms.json` | `53a5511e279c6a33455c5125b93c4ba3f01791ab1ad21c9b6c33c3e5063612ea` |
| `traces/run-2/locked_12ms.json` | `65ffdee3f9df93fd9577096188a09988f9fda8f191f0255e7f571d651fa214b6` |
| `traces/run-2/locked_16ms.json` | `bae080083de41005d810b75e26ae59e18ae51da147b55543e3e36b75d29ee43c` |
| `traces/run-2/locked_30ms.json` | `570eaa483b22349cc0c33ee3035fa83e0e3f2da2763dcf2a9e6b40f36ea1da2f` |
| `traces/run-3/calibration.json` | `3bdb2b860e9dfedd1df0ca33f37fe2f0a3b2a636892737a5fc243e1e6006771e` |
| `traces/run-3/result.json` | `38713f929857663624e25583ed70242614a04b4b6b3d3d4f008b83b001f413c0` |
| `traces/run-3/run.log` | `295a2e8fda445f382ddeac86d4ec8957d4c7f3c82612541dbe538ed4284c5702` |
| `traces/run-3/page-report.json` | `7884647a680e0348f7043210189b08f30d30c9ad436166eb64404c0037ec4cdb` |
| `traces/run-3/locked_02ms.json` | `d0b28dc4924914102cf5f180ea134b494f43dd226f55de979f085710a16a5c08` |
| `traces/run-3/locked_05ms.json` | `0b0b59da1b8e086f43db6be6083733c1c9a8ec896e1f86cc2856dd63dabd8c4a` |
| `traces/run-3/locked_07ms.json` | `8ca73408ccb6db5355bf6a7bd2c55e4b8a6f3b7156a3396822e35e5856a8bdbc` |
| `traces/run-3/locked_08ms.json` | `8b706deae49dc5c522ced2e310d10bea41531b9b85e5f292cfc0b83b21ed99d8` |
| `traces/run-3/locked_09ms.json` | `825fb96a0077df62bc318d9cfa0595cad5b48ee21c7bea9ddb27a4df0990f2e6` |
| `traces/run-3/locked_16ms.json` | `a1bad3b1d3fd03b174a43397d8beb3fc839abca62a3a21a7603682b3e0550189` |
| `traces/run-3/locked_30ms.json` | `4df0891f4e2ed8ccb1c4d4ab92318edfe794d573304de0197144c68c91f7ae39` |
| `artifacts/review-1/recompute_and_controls.py` | `a296894d418f6502e24042759988e1fcc31a4c567212c17f345fb7c3420d891f` |
| `artifacts/review-1/recompute_summary.json` | `3a39ad0cba0cf157c5e1323abec135417fdf9ba93bc01647a51e3704cdfe20df` |
| `artifacts/review-1/neg_locked_11ms_stall.json` | `19fa3d0dec0494f84ae17d9723b7cd2f575775ebab4a9dffa1a8f80103a45995` |
| `artifacts/review-1/neg_locked_11ms_start_edge.json` | `dd6974bc97c7cef549db36deb1a6f1c85bd63b501e4ae9db333262afcffc5767` |
| `artifacts/review-1/live_attack.py` | `54d8508e5d90ecce8a27ed1724d5278b087f6c651941e0171fdc51890a6808fa` |
| `artifacts/review-1/attack_iters0.json` | `1eb7568b9a12cf004778a9222bc70410543ef4a6a769be5aba812daa3661c0ba` |
| `artifacts/review-1/attack_page_report.json` | `9b87a3631022601a61147358590f01681c4cb02630b84d52f2eed3a7c54e273f` |
| `artifacts/review-1/attack_iters0_grab.png` | `1da6f88b942d2f00fce5d76dc2023243a0cfbfe0321c1de3b9cc0389e12ec96e` |
| `artifacts/review-1/attack_iters3_grab_a.png` | `14a4cbed6aad41a2f5696f2f726c4f27370c38a0fb3475b2e7de6102cab4394b` |
| `artifacts/review-1/attack_iters3_grab_b.png` | `1e0a97c35bcb83ab7c7995eabd846b5d42c7d6654ffa22359f38e8e5b70961bd` |

### Script audit and frame note

- I read the full source of `frame_budget.py`, `syphon_arrivals.m`, `three/tests/webgpu_probe/scene.js`, `tools/three_host.py`, `tools/gpu_lock.py`, `tools/vj_status.py`, and the kit runtime files (`kit.js`, `post.js`, `post/timing.js`, `post/scaler.js`, `capture.js`).
- Both script SHA-256 hashes in `PROOF.md` match the files in the repository. `artifacts/bin/syphon_arrivals` and `three/host/target/release/three-host` are newer than their sources.
- `three/tests/webgpu_probe/dist/` is stale from `2026-12-02 19:24:29`, before commit `844e2162` updated `kit.js` and `post/timing.js` (Finding 1). Every other runtime file in `dist/` (`index.html`, `capture.js`, `post.js`, `passes.js`, `bloom.js`, `scaler.js`, `controls.js`, `replay.js`, `scene/scene.js`, and `vendor/three.{webgpu,tsl,core}.js`) is byte-identical to HEAD. Because `webgpu_probe` renders one scene pass and `scale=1` locks the scaler, `scene_gpu_ms` (`post.passes.scene`) and the Syphon arrivals are unaffected.
- This item writes arrival traces and no video recordings or image artifacts. I grabbed three live `1920 x 1080` Syphon frames from `THREE_TEST_BUDGET` during the live GPU attack to check that published frames are neither black nor stale.

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| `three/scenes/synth_borg/tools/frame_budget.py` runs twice at internal resolution 1.0. Each tier records the machine load before and after it. | met | Independent NumPy recomputation (`recompute_and_controls.py`), `jq` audit on both `result.json` files, and verbatim check of `PROOF.md` against `run.log` | `artifacts/review-1/recompute_summary.json`, `traces/run-2/result.json`, `traces/run-3/result.json`, `traces/run-2/run.log`, `traces/run-3/run.log` | `2` runs (`run-2` pid `8027`, `run-3` pid `34166`), `7` tiers each, `single_host_pid: true` in both; `post_scale_samples` equals `[1]` in every sample (`59` to `61` samples per tier, `0` missing); `syphon_size` equals `[1920, 1080]`, `window_not_rendering: false`, `page_errors: 0`, `blender_pids: []`, `screen_locked: false` in all `14` tiers; `load_1m` before and after in all `14` tiers (`run-2`: `22.6` to `59.5`; `run-3`: `9.9` to `45.1`); `0` mismatches across all fields; both `run.log` tables appear verbatim in `PROOF.md`. | `traces/run-2/` and `traces/run-3/`: exit `0` each, `7` tiers each, `post_scale_samples = 1` in every tier, `load_1m` `22.6` to `59.5` (`run-2`) and `9.9` to `45.1` (`run-3`), single host pid `8027` and `34166`. |
| The result names, for each rate, the largest scene GPU time with no missed frame in 60 s. | met | Independent NumPy recomputation of `frames`, `fps`, `missed_60hz`, `missed_30hz`, `p50`, `p95`, `p99`, `max`, and `edge_gaps_ms` from all `14` raw `arrivals_ms` arrays, `jq` check of `budget.locked`, and live `iters=0` 60 s GPU attack (`live_attack.py`) | `artifacts/review-1/recompute_summary.json`, `artifacts/review-1/attack_iters0.json`, `artifacts/review-1/attack_iters3_grab_a.png` | `0` non-monotonic pairs and `0` mismatches on every recomputed count and percentile in all `14` tiers. `60 fps`: `none` in both runs (`run-2` tier `2`: `1.6969 ms`, `107` missed; `run-3` tier `2`: `1.5983 ms`, `344` missed), confirmed by the live `iters=0` attack (`0.9266 ms`, `75` missed in `60.017 s`). `30 fps`: `run-2` `10.2751 ms` (tier `11`, `0` missed; tier `12` `12.3075 ms`, `1` missed of `52.908 ms` at `1.43 s`), `run-3` `7.7523 ms` (tier `8`, `0` missed; tier `9` `8.5925 ms`, `22` missed during `48.5` to `55.7 s` as load rose `9.9` to `27.4`), conservative budget `7.75 ms`. | `60 fps`: `none` (`107` missed at `1.6969 ms` in `run-2`, `344` missed at `1.5983 ms` in `run-3`). `30 fps`: `10.28 ms` (`10.2751 ms`, tier `11`) in `run-2`, `7.75 ms` (`7.7523 ms`, tier `8`) in `run-3`, budget `7.75 ms`. |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative control 1 (mid-stream stall planted in a copied raw trace)
- Command: `.venv/bin/python -c "import runpy; runpy.run_path('three/scenes/synth_borg/project/frame-budget/artifacts/review-1/recompute_and_controls.py', run_name='__main__')"` copies `traces/run-2/locked_11ms.json` to `artifacts/review-1/neg_locked_11ms_stall.json`, removes arrival indices `1805`, `1806`, and `1807`, and calls `frame_budget.interval_stats()` and `frame_budget.budget()`.
- Expected break: `missed_30hz` moves above `0` and the `run-2` 30 fps budget drops from tier `11` (`10.2751 ms`) to tier `10` (`9.4014 ms`).
- Output (`artifacts/review-1/recompute_summary.json`, `neg1_mid_stall`): `missed_30hz` moved from `0` to `1` (`max = 69.275 ms`), and `largest_passing_tier` dropped from tier `11` (`10.2751 ms`) to tier `10` (`9.4014 ms`).

### Negative control 2 (start-edge stall planted in a copied raw trace)
- Command: same script copies `traces/run-2/locked_11ms.json` to `artifacts/review-1/neg_locked_11ms_start_edge.json`, deletes the first `4` arrivals, and calls `frame_budget.interval_stats()`.
- Expected break: window-edge checking catches the start stall and moves `missed_30hz` above `0`.
- Output (`artifacts/review-1/recompute_summary.json`, `neg2_start_edge_stall`): `edge_gaps_ms[0]` moved from `5.412 ms` to `83.142 ms`, and `missed_30hz` moved from `0` to `1`.

### Negative control 3 (missing Syphon server on the native capture binary)
- Command: `artifacts/bin/syphon_arrivals --server NONEXISTENT_REVIEW_SERVER --duration 1 --timeout 1` (invoked by `recompute_and_controls.py`).
- Expected break: the binary exits non-zero with an error instead of returning an empty `0`-frame JSON result.
- Output (`artifacts/review-1/recompute_summary.json`, `neg3_missing_syphon_server`): exit code `1`, `stderr: "syphon_arrivals: server NONEXISTENT_REVIEW_SERVER not found"`, empty `stdout`.

### Attack 1 (live GPU test of the untested `0 ms` floor at `iters=0` plus Syphon pixel check)
- Command: `python3 tools/gpu_lock.py run --owner frame-budget-review -- .venv/bin/python -c "import runpy; runpy.run_path('three/scenes/synth_borg/project/frame-budget/artifacts/review-1/live_attack.py', run_name='__main__')"` runs `scale=1&iters=0` for `60 s` on `THREE_TEST_BUDGET`, grabs `attack_iters0_grab.png`, switches to `scale=1&iters=3`, and grabs `attack_iters3_grab_a.png` and `attack_iters3_grab_b.png` `0.5 s` apart.
- Expected check: test whether `iters=0` (below the script's `--tiers 2:30:1` floor) passes 60 fps, and verify that `THREE_TEST_BUDGET` publishes real, non-black, animated `1920 x 1080` frames.
- Output (`artifacts/review-1/attack_iters0.json`, `tools/png_stats.py`, `tools/png_pair_diff.py`, visual check of `attack_iters3_grab_a.png`):
  - At `iters=0` (`load_1m` `37.1 -> 28.4`, `scene_gpu_ms.p50 = 0.9266 ms`, `p95 = 1.8807 ms`, `post_scale = [1]`, `dropped_readback = 0`, `dropped_ipc = 0`, `page_errors = 0`): `3602` frames in `60.017 s` (`60.02 fps`), `missed_60hz = 75`, `missed_30hz = 0`, intervals `p50/p95/p99/max = 16.806/23.036/26.130/35.611 ms`. This confirms `60 fps: none` down to zero scene load at elevated machine load.
  - Pixel check on `attack_iters0_grab.png` and `attack_iters3_grab_a.png`: `1920 x 1080`, `luma_mean = 35.6` (`iters=0`) and `93.2` (`iters=3`), primary patches `[221.0, 91.5, 73.0]`, `[133.1, 201.0, 101.0]`, `[51.7, 102.9, 221.9]` match the `webgpu_probe` AgX targets within `0.5/255`, top-left white `[254.6, 254.6, 254.6]` with black notch `[0.0, 0.0, 0.0]`. Pair diff between `attack_iters3_grab_a.png` and `attack_iters3_grab_b.png`: `mean_abs_luma_diff = 18.2`, `share_over_12 = 0.536`, `changed_pixel_fraction = 0.8225`.

### Attack 2 (non-monotonicity check against `largest_passing()` and `budget()["pass_above_fail"]`)
- Command: `recompute_and_controls.py` (`monotonicity_attack`) feeds a non-monotonic 30 Hz curve (`tiers 2..8` pass, `tier 9` fails, `tiers 10..11` pass, `tiers 12..30` fail; all tiers fail 60 Hz) into `frame_budget.largest_passing()` and `frame_budget.budget()`.
- Expected check: check whether `pass_above_fail` detects passing tiers above a failing tier when `60 fps` fails at tier `2`.
- Output (`artifacts/review-1/recompute_summary.json`, `monotonicity_attack`): bisection probed the exact `7` tiers of `run-3` (`[2, 5, 7, 8, 9, 16, 30]`), returned tier `8`, missed passing tiers `10` and `11`, and reported `pass_above_fail: false` (Finding 2).

## Findings

1. **`ensure_built()` leaves a stale `webgpu_probe/dist/` bundle on disk, which triple-counts `total_gpu_ms` and breaks `--modes free`**
   - Code: `three/scenes/synth_borg/tools/frame_budget.py:182-184`.
   - Evidence: `three/tests/webgpu_probe/dist/index.html` and `dist/kit/post/timing.js` have timestamp `2026-12-02 19:24:29`, before commit `844e2162` (`2026-12-02 20:19:22`) changed `three/kit/runtime/post/timing.js` and `three/kit/runtime/kit.js`. In `traces/run-2/page-report.json`, `passes` holds `scene = 10.072917`, `composite = 10.145125`, `output = 10.332167`, and `totalGpuMs = 30.550209` (their exact sum instead of the frame span). Every tier JSON in `run-2` and `run-3` therefore records `total_gpu_ms` at `3.0` to `3.5` times `scene_gpu_ms`.
   - Cause: `ensure_built()` checks only `os.path.exists(os.path.join(PROBE_DIST, "index.html"))` and never compares timestamps against `three/kit/runtime/` or `three/tests/webgpu_probe/scene.js`.
   - Impact on this round: none for the bar lines. `webgpu_probe` renders one scene pass (so `post.passes.scene` is unchanged), `scale=1` locks the scaler in `--modes locked`, and `capture.js`, `post.js`, `scene.js`, and `vendor/` are byte-identical to HEAD. Future `--modes free` runs would trap the scaler at `0.75` until `dist/` is rebuilt.

2. **`pass_above_fail` for 30 fps is a tautology when 60 fps fails at tier 2**
   - Code: `three/scenes/synth_borg/tools/frame_budget.py:98-137`.
   - Evidence: `monotonicity_attack` in `artifacts/review-1/recompute_summary.json`. `PROOF.md` lists `pass_above_fail: false, false` in its Checks and Decisions tables as evidence that bisection saw no violation.
   - Cause: when 60 fps fails at index `0`, the 60 Hz search probes only indices `hi` and `0`. The 30 Hz bisection then maintains the invariant `max(passing) <= lo < hi <= min(failing)` at every step, so `pass_above_fail` for 30 fps can never become `true`. Actual load noise is non-monotonic: `iters=13` (`8.59 ms`) passed 30 Hz in `run-2` and missed `22` frames in `run-3` during a load rise from `9.9` to `27.4`, and 60 Hz misses in `run-3` were higher at `1.60 ms` (`344`) than at `4.91 ms` (`82`).
   - Impact on this round: `PROOF.md` already reports the `run-2` versus `run-3` disagreement and adopts the smaller 30 fps budget (`7.75 ms`).

3. **Default `--tiers 2:30:1` leaves the `[0, 1.6 ms)` load range untested**
   - Code: `three/scenes/synth_borg/tools/frame_budget.py:303`.
   - Evidence: `run-2` started at `iters=3` (`1.6969 ms`) and `run-3` started at `iters=2` (`1.5983 ms`), leaving `iters=0` (`0.32` to `0.99 ms`) and `iters=1` untested while reporting `60 fps: none`.
   - Impact on this round: Attack 1 tested `iters=0` (`0.9266 ms`) for `60 s` and recorded `75` missed frames at 60 Hz, confirming `60 fps: none` at current load. On an idle machine, `0` to `1 ms` could pass where `2 ms` fails.

4. **`PROOF.md` omits the `git rev-parse HEAD` state line**
   - File: `three/scenes/synth_borg/project/frame-budget/proof/PROOF.md`.
   - Evidence: `PROOF.md` includes script SHA-256 hashes, timestamps, and host PIDs, but no `git HEAD` hash.

5. **Minor measurement edge cases in `syphon_arrivals.m` and `frame_budget.py`**
   - Code: `three/scenes/synth_borg/tools/syphon_arrivals.m:52-60,82` and `three/scenes/synth_borg/tools/frame_budget.py:255`.
   - Cause: `syphon_arrivals.m` reads `ts = now_ms()` before acquiring `lock`, which allows a negative `arrivals_ms[0]` if a callback races `started = YES; startMs = now_ms();` (`run-3/locked_08ms.json` had `arrivals_ms[0] = 0.055 ms`). Line 82 rounds `duration_s` to `1 ms` while `arrivals_ms` has `0.001 ms` precision, adding up to `0.5 ms` error to `edge_gaps_ms[1]`. `frame_budget.py:255` falls back silently to `{}` when `read_report()` returns `None`.
   - Impact on this round: none triggered in `run-2`, `run-3`, or Attack 1 (`0` non-monotonic pairs, `0` missing scale or GPU fields, and no `edge_gaps_ms[1]` within `0.5 ms` of `25 ms` or `50 ms`).

## Notes for the next round

- Idle-machine rerun (`--require-quiet`) and `--modes free`: rebuild `three/tests/webgpu_probe/dist/` whenever `three/kit/runtime/` or `three/tests/webgpu_probe/scene.js` is newer than `dist/index.html`, start `--tiers` at `0` (or test `iters=0` when `targets[0]` fails), and rerun on a quiet machine (`load_1m < 10`) to obtain the show-machine 60 fps and 30 fps budgets.
- Measured noise floor replacing start values: at load `10` to `60` with `scale=1`, the Syphon arrival jitter floor at `iters=0` (`0.93 ms` scene GPU, `0` readback drops, `0` IPC drops, `60.02 fps`) is `p95 = 23.04 ms`, `p99 = 26.13 ms`, `max = 35.61 ms` (`75` intervals `>= 25 ms` in `60 s`). Under the `round(dt / P) - 1` rule, 60 fps holds `0 ms` (`none`) at this load, and 30 fps carries a conservative `7.75 ms` budget (`effect-prices` ceiling at load `10` to `60`), with a `2.5 ms` run-to-run spread (`7.75 ms` versus `10.28 ms`). Under `syphon_probe.m`'s count rule (`expected - received`), `run-2` tiers `2` to `12` (`1.70` to `12.31 ms`) all have `0` dropped frames at 60 Hz; under a `>= 2P` (`33.33 ms`) rule, tiers `2` to `11` still see `4` to `18` intervals over `33.33 ms`.
- If bisection stays in `frame_budget.py`, verify at least one tier above the passing tier and one tier below the failing tier (or sweep `7` to `13 ms` around the knee) rather than relying on `pass_above_fail`.
