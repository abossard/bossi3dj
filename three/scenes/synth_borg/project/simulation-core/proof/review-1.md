ACCEPTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### simulation-core
The simulation in JavaScript with a fixed step, proved against `Fabric`.
- Done when: one command runs the simulation that feeds Three.js for 180 s at diagnostic seed 1 and compares its state trace with the trace of `Fabric`: same event order, positions within 1 cm.
- Done when: at 30, 60 and 120 picture updates each second, the interpolated vehicle positions at equal times agree within 1 cm.
- After: `generator-map`.
```

## State

- `git HEAD`: `7754288f48ef7149a2e82b0e16a4f605b770720d`. Matches `PROOF.md` (`7754288f`) and `traces/run-{1,2}/report.json` (`git`).
- `load_1m`: `39.7` (`python3 tools/vj_status.py`).
- `fps_trustworthy`: `false`. This item has no frame-rate bar line; all checked outputs are deterministic traces and distances, and wall times are not part of the bar.
- Node version: builder ran `v24.22.1`; reviewer ran `v26.15.0`. All 10 trace files and `noise.log` matched byte-for-byte across both versions.

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/sim_check.mjs` | `cdf3d5ef0c25d51f32f5729a384acf130882b729b863b96b120f3bf478d0a838` |
| `three/scenes/synth_borg/tools/sim_trace.py` | `bdf3a0750db2e339f36fbd2e52c0423f92457d6341162fc835f1ae22c51145c7` |
| `three/scenes/synth_borg/tools/sim_noise.mjs` | `f5f561d72334609599f713e44e3533f2f017ebb021ffbdcd969d057a3010b94a` |
| `three/scenes/synth_borg/sim/python.js` | `597f75990f171d34749095e64fe471e30fa62af53e6e7a8ba00e11bedec34dbf` |
| `three/scenes/synth_borg/sim/traffic.js` | `103954de7d5a8f18d7ed29a495eed26ff3fcaf5f095274025e8a59be4fa6b4b6` |
| `three/scenes/synth_borg/sim/transfer.js` | `95c1d3ade48a5fb862edc9424c73017ab58fddad1d3eafcd240d69426035628d` |
| `three/scenes/synth_borg/sim/fabric.js` | `0b37803fb693ba0cfdc03640f4975c106034fe0ac6ae62513ce3bb40841b2d32` |
| `blender/scenes/synth_borg/fabric.py` | `fe7b9d77fdd28fcc780e575711ec415ab5dbb099d42dd4af97c40aaff0153fe7` |
| `blender/scenes/synth_borg/traffic.py` | `ee72db0ff321010901c4d785f2d5aac1c98c0c3a0c56b88b8accf80200c31a43` |
| `blender/scenes/synth_borg/transfer.py` | `c67f5c78a9804efa3e4fd72ef8f8cfc103d45a88c05e27b3fe64a3f1f29e66df` |
| `osc/contract.json` | `e23db0b8cd2ca7e0ef9c98c439ae840895aa2d462a31a12b336f96a7cd14aac8` |
| `three/scenes/synth_borg/project/simulation-core/proof/PROOF.md` | `ba35c798608495206bd9f02ba1b41f7de31a76341170a74d273f8674a5b1709e` |
| `three/scenes/synth_borg/project/simulation-core/proof/TRACE.md` | `9cc9666edb110a05550210511ed6264b3db60c533e8cf92d4109d55215499973` |
| `three/scenes/synth_borg/project/simulation-core/traces/noise.log` | `e6f79103d1b290e4aac64ee65099b8bcb5799872b06107195a3514459af34b48` |
| `three/scenes/synth_borg/project/simulation-core/traces/run-1.log` | `d9cdf0cb95e21474518156fa9d6115d0dc3d259bbf7eff33810341584464df46` |
| `three/scenes/synth_borg/project/simulation-core/traces/run-2.log` | `3b6c9192f9d4be0613996a6d686bab2170ade3e8569647f3c8be0a3e4935d3b8` |
| `three/scenes/synth_borg/project/simulation-core/traces/run-1/report.json` | `6c8c1a8fb54f59bd48411c0fa1e17c3286126ef7fb8a246a95aa99bb8f72d8e1` |
| `three/scenes/synth_borg/project/simulation-core/traces/run-2/report.json` | `9fc6086f158420e17bb17ed3b9ccf051217c0e0b02063521bc3f2b7b01284dd0` |
| `traces/run-{1,2}/reference/events.jsonl` and `artifacts/review-1/run-{1,2}/reference/events.jsonl` | `75c4e86da0ffef321cbf34d3058fdd9723f9685d666329e69041d5cfc77e93c8` |
| `traces/run-{1,2}/reference/flocks.f64` and `artifacts/review-1/run-{1,2}/reference/flocks.f64` | `be27db05e877f5e8a86a2ffe4b16483fb99699e123cd7b4e25c0d6a94043e03c` |
| `traces/run-{1,2}/reference/header.json` and `artifacts/review-1/run-{1,2}/reference/header.json` | `e69aeb13c017bcee99577487a5970a83b6a9d3dcb7b864657750a5489c77888b` |
| `traces/run-{1,2}/reference/swarm.f32` and `artifacts/review-1/run-{1,2}/reference/swarm.f32` | `3970ef00c1a75b69b001fbe5ba37c00650885ebbd1bf3265169134978438f08b` |
| `traces/run-{1,2}/reference/vehicles.f64` and `artifacts/review-1/run-{1,2}/reference/vehicles.f64` | `13d488076e8efab4ddf9ec1a1062b1974af083c3d192a155c1df226ca1d2e93a` |
| `traces/run-{1,2}/port/events.jsonl` and `artifacts/review-1/run-{1,2}/port/events.jsonl` | `8722bae846b292d2ff46806aac0201686a00423a49f7868ae1a99bf78c8c15a7` |
| `traces/run-{1,2}/port/flocks.f64` and `artifacts/review-1/run-{1,2}/port/flocks.f64` | `be27db05e877f5e8a86a2ffe4b16483fb99699e123cd7b4e25c0d6a94043e03c` |
| `traces/run-{1,2}/port/header.json` and `artifacts/review-1/run-{1,2}/port/header.json` | `409e78d52e42de00d53c39dee5c8e350dcf951181cc9ca3aa62bd23a1bd65a50` |
| `traces/run-{1,2}/port/swarm.f32` and `artifacts/review-1/run-{1,2}/port/swarm.f32` | `cb6775a0fda48db4a3c893d73dcd069e26ee7311ec5ba460a1a932022bf1e751` |
| `traces/run-{1,2}/port/vehicles.f64` and `artifacts/review-1/run-{1,2}/port/vehicles.f64` | `8efb470d9c452bc4b63706259e509bffc971f01767c8586d70b84d948bf5ca2e` |
| `artifacts/review-1/run-1.log` | `a4eff47ee545d0289a78fd4dbadb5ca959ea319cc1f5824091bf7344ea18b26a` |
| `artifacts/review-1/run-2.log` | `7ec769d74f77baf5f6afe794a9868a9f070a13e6ef3ebbac87cc98f0fd341ae0` |
| `artifacts/review-1/noise.log` | `e6f79103d1b290e4aac64ee65099b8bcb5799872b06107195a3514459af34b48` |
| `artifacts/review-1/run-1/report.json` | `5d4fcb7752e3ce4320f8ee3b59735ad1be3a055aa5a47f14981a66887bf57a5c` |
| `artifacts/review-1/run-2/report.json` | `33e125447f5155a2390164eae2657d60fe940c7c8f9131ef2c68e86f08dcd3d2` |
| `artifacts/review-1/independent_recompute.json` | `9ee5ab9df33bc430b1291e023509e28924cb6fcb4c5e02e050320fbe270504db` |
| `artifacts/review-1/neg_and_attacks.json` | `666aa409d1067428cf025f04b0627a9f9b8c966c911bb361c4bd5450302615c4` |
| `artifacts/review-1/seed_highbit_diagnosis.json` | `630a73363b2e1a6f76dc7e44facf13b639698121ca69c2e4d2c73f9ad49175ae` |
| `artifacts/review-1/recompute.py` | `6f94743f094b0ca51a893e4e2af6a8e5c5b4141445ddc3917f04f8386e4bdb78` |
| `artifacts/review-1/neg_and_attacks.py` | `244a51183e767fe214a40fd4819754bdf20c512b5958277f7400308e86d8c524` |
| `artifacts/review-1/fault_hook.mjs` | `5c0a14fd22b4ba8cbe9b1c69b918f5ef9ad88b85b0d4d38d330fb4686d693e67` |

### Script audit and frame note

- All three proof scripts (`sim_check.mjs`, `sim_trace.py`, `sim_noise.mjs`) and all four port modules (`sim/{python,traffic,transfer,fabric}.js`) live in the repository and were read in full against `blender/scenes/synth_borg/{fabric,traffic,transfer}.py` and `osc/contract.json` before execution.
- `sim_trace.py` sets `sys.dont_write_bytecode = True`, imports `synth_borg.fabric` in plain Python with no Blender, binds no port, uses no GPU, and reads no cached trace data.
- `sim_check.mjs` runs `sim_trace.py` fresh on every invocation, runs the JavaScript `Fabric` fresh in Node, reads the written files back, runs the 30/60/120 Hz interpolation loops fresh, and exits `1` when `report.pass` is false. No `node:`, `require(`, `process.`, or `Buffer.` token appears in `sim/*.js`.
- Two defects found during the audit and confirmed by tests are recorded in Findings below: signed 32-bit XOR on `seed >= 2^31` in `sim/fabric.js:39`, and silent acceptance of `NaN` in `sim_check.mjs` (`positions`, `pictures`, `compareEvents`). Neither fires on the verified clean traces (`0` non-finite values confirmed independently by NumPy).
- Frames and recordings (Step 4): not applicable. This item produces numeric traces only and writes no rendered frames or recordings.

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One command runs the simulation that feeds Three.js for 180 s at diagnostic seed 1 and compares its state trace with the trace of `Fabric`: same event order, positions within 1 cm. | met | Two fresh runs of `node three/scenes/synth_borg/tools/sim_check.mjs` redirected into `artifacts/review-1/run-1` and `artifacts/review-1/run-2`, plus `sim_noise.mjs` and independent Python/NumPy recomputation (`artifacts/review-1/recompute.py`) over all raw trace files | `artifacts/review-1/run-1.log`, `artifacts/review-1/run-2.log`, `artifacts/review-1/run-1/report.json`, `artifacts/review-1/run-2/report.json`, `artifacts/review-1/noise.log`, `artifacts/review-1/independent_recompute.json` | Exit `0` on both runs (`12.362 s` + `1.976 s`; `15.377 s` + `4.097 s`); all 10 trace files byte-identical across all 4 runs (2 builder + 2 reviewer); `noise.log` byte-identical; `0` non-finite values in all arrays. Events: `13,086` vs `13,086` (`pulse 12,558`, `arrival 215`, `departure 211`, `signal 90`, `reroute 9`, `transfer 3`), monotonic ticks, `0` mismatches, max location `0.0 m`, time `0.0 s`, payload `0.0`. Vehicles (`5,401 x 144 x 3`, max motion `3,201.1 m`): max `2.2737367544323206e-13 m` (row `112`, item `40`), `0` over 1 cm. Flocks (`5,401 x 12 x 3`, max motion `2,094.8 m`): `0.0 m` (byte-identical), `0` over 1 cm. Swarm (`181 x 1,536 x 3`, max motion `2,130.2 m`): max `1.220703125e-4 m` (row `18`, item `719`), `0` over 1 cm. | Exit `0` on both runs; `13,086` vs `13,086` events (`pulse 12,558`, `arrival 215`, `departure 211`, `signal 90`, `reroute 9`, `transfer 3`), max location `0 m`, time `0 s`, payload `0`; vehicles `2.27e-13 m` (row `112`, item `40`); flocks `0 m` (byte-identical); swarm `1.22e-4 m` (row `18`, item `719`); `0` rows over 1 cm. |
| At 30, 60 and 120 picture updates each second, the interpolated vehicle positions at equal times agree within 1 cm. | met | `sim_check.mjs` runs 1 and 2, plus independent Node position dump compared in Python/NumPy (`artifacts/review-1/recompute.py`) against `reference/vehicles.f64` using both exact rational frame indexing and `sim_check.mjs`'s float formula, and cross-rate diffs across all shared timestamps (`0` to `180 s`) | `artifacts/review-1/run-1/report.json`, `artifacts/review-1/run-2/report.json`, `artifacts/review-1/independent_recompute.json` | All arrays finite. Against reference (`sim_check.mjs` formula): `30/s` (`5,400` pictures) `1.1368683772161603e-12 m` (frame `4103`, vehicle `61`), `60/s` (`10,800`) `1.6768808563938364e-12 m` (frame `8521`, vehicle `61`), `120/s` (`21,600`) `1.7053025658242404e-12 m` (frame `20747`, vehicle `132`), `0` over 1 cm. Exact rational formula: `2.2737367544323206e-13 m` at all three rates, `0` over 1 cm. Cross-rate at equal times: `60 vs 30` `0.0 m`, `120 vs 30` `0.0 m`, `120 vs 60` `0.0 m`. | `30/s`: `5,400` pictures, `1.14e-12 m`, `0` over 1 cm; `60/s`: `10,800` pictures, `1.68e-12 m`, `0` over 1 cm; `120/s`: `21,600` pictures, `1.71e-12 m`, `0` over 1 cm; `60 vs 30`, `120 vs 30`, `120 vs 60` all `0 m`. |

## Earlier rounds

None (round 1).

## Negative control and attack

All negative controls and attacks were executed by `artifacts/review-1/neg_and_attacks.py` and recorded in `artifacts/review-1/neg_and_attacks.json` and `artifacts/review-1/seed_highbit_diagnosis.json`.

### Negative control 1 (1.5 cm vehicle position fault through unmodified `sim_check.mjs`)
- Command: `FAULT_MODE=pos_15mm node --import .../artifacts/review-1/fault_hook.mjs three/scenes/synth_borg/tools/sim_check.mjs --label ... --seed 1 --seconds 10` (adds `+0.015 m` to vehicle 0 `x` in `Fabric.prototype.sample` on tick `100`).
- Expected break: `sim_check.mjs` must exit `1` and fail `vehicle positions within 1 cm` at row `100` and `interpolated positions within 1 cm at 30, 60, 120`.
- Output (`neg_and_attacks.json`, `neg_1_pos_15mm`): exit code `1`, `pass: false`; `vehicles`: `max_m = 0.015`, `max_row = 100`, `max_item = 0`, `first_row_over_limit = 100`, `pass: false`; `rates` failed at `30/s` (`1` over 1 cm), `60/s` (`1` over 1 cm), `120/s` (`3` over 1 cm).

### Negative control 2 (1.5 cm interpolation-only fault through unmodified `sim_check.mjs`)
- Command: `FAULT_MODE=interp_only_15mm node --import .../artifacts/review-1/fault_hook.mjs three/scenes/synth_borg/tools/sim_check.mjs --label ... --seed 1 --seconds 10` (leaves `sample()` intact; adds `+0.015 m` to vehicle 0 `x` in `vehiclePositions()` only on mid-step frames with `this.rest > 1e-6` at tick `100`).
- Expected break: step trace checks and `30/s` pass, while `60/s`, `120/s`, and `interpolated positions within 1 cm at 30, 60, 120` fail with exit code `1`.
- Output (`neg_and_attacks.json`, `neg_2_interp_only_15mm`): exit code `1`, `pass: false`; `same event order`, `vehicles`, `flocks`, `swarm`, and `30/s` all passed (`0` over 1 cm); `60/s` failed (`1` over 1 cm, frame `201`) and `120/s` failed (`3` over 1 cm, frame `401`).

### Negative control 3 (corrupted event kind through unmodified `sim_check.mjs`)
- Command: `FAULT_MODE=event_corrupt node --import .../artifacts/review-1/fault_hook.mjs three/scenes/synth_borg/tools/sim_check.mjs --label ... --seed 1 --seconds 10` (changes the 10th emitted event `kind` to `"corrupted_kind"`).
- Expected break: `sim_check.mjs` must exit `1` and fail `same event order` at index `9`.
- Output (`neg_and_attacks.json`, `neg_3_event_corrupt`): exit code `1`, `pass: false`, `same event order: false`, `events_first_diff_index: 9`.

### Negative controls 4 and 5 (`NaN` fault injection into `vehicles` and `swarm` through unmodified `sim_check.mjs`)
- Command: `FAULT_MODE=nan_vehicle` (sets vehicle 0 `x = NaN` on tick `100`) and `FAULT_MODE=nan_swarm` (sets `swarm[0] = NaN` on tick `60`, which writes into `swarm.f32` row `2`) against unmodified `sim_check.mjs`.
- Expected break: both runs must fail their respective position checks and exit `1`.
- Output (`neg_and_attacks.json`, `neg_4_nan_vehicle`, `neg_5_nan_swarm`):
  - `nan_vehicle`: `vehicles.pass` was `true` and `rates[0..2].pass` were all `true`; only `cross.pass` became `false` (`null <= 0.01` is false), giving exit code `1` incidentally.
  - `nan_swarm`: exit code `0`, `pass: true`, `swarm.pass: true` despite `NaN` in `swarm.f32` (Finding 2).

### Negative control 6 (corrupted copy of trace files on disk)
- Command: copied `traces/run-1/{reference,port}` to `artifacts/review-1/neg_6_copied_trace/`, shifted vehicle 0 `x` at row `100` by `+0.015 m` in `port/vehicles.f64`, and swapped lines `10` and `11` of `port/events.jsonl`.
- Expected break: independent comparison must detect the `0.015 m` shift and event mismatch at line `10`.
- Output (`neg_and_attacks.json`, `neg_6_copied_trace`): `planted_vehicle_shift_max_m: 0.014999999999986358`, `planted_event_swap_first_mismatch: 10`.

### Attack 1 (other seeds across the 32-bit range, including seeds `>= 2^31`)
- Command: ran unmodified `sim_check.mjs` on seeds `0`, `2`, `1979`, `2147483648`, `3000000000`, `4294967295` for `30 s`, and seed `42` for the full `180 s`.
- Expected check: parity must hold on other seeds, proving the port computes live from the seed and testing the unsigned 32-bit seed range `[0, 2^32 - 1]`.
- Output (`neg_and_attacks.json`, `attack_1_other_seeds`; `seed_highbit_diagnosis.json`):
  - Seeds `0` (`1,957` events), `2` (`2,003`), `42` (`13,780` over `180 s`), and `1979` (`2,301`) all passed with exit `0`: `0` event diffs, vehicles `2.27e-13 m`, flocks `0 m`, swarm `<= 1.26e-4 m`, cross-rate `0 m`.
  - Seeds `2147483648`, `3000000000`, and `4294967295` all failed with exit `1`: events diverged (`first_event_diff: 0`, `138`, `0`), flocks diverged by `1,400.9` to `1,797.0 m`, swarm diverged by `1,402.0` to `1,797.1 m`, while vehicles still matched at `2.27e-13 m` (Finding 1).

### Attack 2 (cues, disturbances, closures, riders, effects, and elevated controls)
- Command: ran Python `Fabric(1)` and JS `new Fabric(1)` for `60 s` (`1,800` steps) with `bass=0.8`, `energy=0.9`, `traffic=0.9`, `resonance=0.95`, `memory=0.1`, `level=0.9`, firing `cue("disrupt", 1.0)` at step `150`, `cue("shock", 0.85, "stop:night_exchange", 7)` at step `360`, `cue("hit", 0.7)` at step `600`, `cue("signal", 0.9, "stop:west_works")` at step `900`, and `effect("explosion", "test:0", [100, 200, 50], 0.8)` at step `1200`.
- Expected check: verify the unexercised cue, closure, reroute, rider, and effect paths against Python `Fabric`.
- Output (`neg_and_attacks.json`, `attack_2_cues_and_extremes`): `10,068` vs `10,068` events with `0` diffs across all 9 kinds (`signal 47`, `pulse 9,758`, `closure 6`, `reroute 19`, `arrival 122`, `departure 111`, `particles 2`, `transfer 2`, `explosion 1`); end vehicle positions max `2.27e-13 m`, heading `0.0 rad`, bank `1.11e-16 rad`, pitch `5.55e-17 rad`, state/load mismatches `0`; `field`, `current`, `heat` max diff `0.0`; swarm max `6.10e-5 m`.

### Attack 3 (non-harmonic picture rates `24`, `90`, `144` Hz for `180 s` and variable frame-time jitter)
- Command: ran JS `Fabric(1)` at `24`, `90`, and `144` calls/s for `180 s` and compared against exact rational interpolation of `reference/vehicles.f64`; ran `1,000` frames of uniform random `dt` in `[0.004, 0.12] s` (`60.64 s` total) through both Python `Fabric(1)` and JS `new Fabric(1)`.
- Expected check: verify `this.rest` does not drift on non-binary divisors of `1/30 s` or under variable real-time frame steps capped at `0.12 s`.
- Output (`neg_and_attacks.json`, `attack_3_rates_and_jitter`):
  - `24 Hz` (`4,320` frames): `0` tick mismatches, max rest drift `2.27e-14 s`, max error `3.23e-13 m`, `0` over 1 cm.
  - `90 Hz` (`16,200` frames): `0` tick mismatches, max rest drift `1.96e-14 s`, max error `2.27e-13 m`, `0` over 1 cm.
  - `144 Hz` (`25,920` frames): `0` tick mismatches, max rest drift `4.09e-14 s`, max error `9.09e-13 m`, `0` over 1 cm.
  - Variable `dt` (`1,000` frames): `1,819` vs `1,819` ticks, rest diff `0.0 s`, `4,473` vs `4,473` events exact match, end vehicle position max diff `2.84e-14 m`.

### Attack 4 (full non-position vehicle and field state at seed 1, `180 s`)
- Command: compared vehicle `heading`, `bank`, `pitch`, `speed`, `acceleration`, `load`, `state`, and `Fabric` arrays (`field`, `current`, `feed`, `traction`, `drive`, `heat`, `passenger`) at step `5,400`.
- Expected check: confirm fields not written to `vehicles.f64` also match Python `Fabric`.
- Output (`neg_and_attacks.json`, `attack_4_seed1_full_state_180s`): `heading` `5.55e-17 rad`, `bank` `1.39e-16 rad`, `pitch` `2.78e-17 rad`, `speed` `0.0 m/s`, `acceleration` `0.0 m/s^2`, `0` state/load mismatches, `field`/`current`/`feed`/`traction`/`drive`/`heat` all `0.0`, `passenger` phase exact match and position diff `0.0 m`.

## Findings

All findings below are non-blocking for round 1. Both frozen "Done when" lines of `simulation-core` passed independent recomputation from raw files.

1. **Signed 32-bit XOR in `Fabric` constructor breaks `power_rng` parity for all seeds `>= 2^31`** (`three/scenes/synth_borg/sim/fabric.js:39`, interacts with default seed at `three/scenes/synth_borg/sim/fabric.js:29`)
   - Cause: line 39 runs `new PyRandom(seed ^ 74359)`. In JavaScript, `^` yields a signed 32-bit integer, so any seed in `[2^31, 2^32 - 1]` (half of the default range `Math.floor(Math.random() * 2 ** 32)` on line 29 and Python `secrets.randbits(32)` at `fabric.py:46`) produces a negative value whose `Math.abs` in `PyRandom` seeds a different MT19937 stream than Python `seed ^ 74359` (and collides distinct 32-bit seeds onto the same `power_rng` stream). Verified in `seed_highbit_diagnosis.json`: `PyRandom(seed)` and `numpyUniform(seed)` match Python bit-for-bit at `2147483648`, `3000000000`, and `4294967295`, while `seed ^ 74359` fails all three and `(seed ^ 74359) >>> 0` matches Python on all three. Does not affect diagnostic seed `1` or any seed in `[0, 2^31 - 1]`.

2. **`sim_check.mjs` silently passes `NaN` in position and event comparisons** (`three/scenes/synth_borg/tools/sim_check.mjs:90-93`, `121-125`, `150`)
   - Cause: `positions()` (`d > max`, `d > LIMIT`), `pictures()` (`d > LIMIT`), and `compareEvents()` (`dt > TIME_LIMIT`, `dl > LIMIT`, `dp.max > PAYLOAD_LIMIT`) rely on `>` comparisons that evaluate to `false` for `NaN`. In Negative Control 5 (`neg_5_nan_swarm`), writing `NaN` to `swarm[0]` at tick `60` returned exit code `0` with `PASS swarm positions within 1 cm`. In Negative Control 4 (`neg_4_nan_vehicle`), `vehicles.pass` and `rates[0..2].pass` stayed `true` and only `cross.pass` (`m <= LIMIT`) failed. Independent NumPy checks confirmed `0` non-finite values in all real traces and interpolation runs.

3. **Hardcoded trace output directory and float frame-index formula in `sim_check.mjs`** (`three/scenes/synth_borg/tools/sim_check.mjs:25`, `142`)
   - Cause: line 25 always joins `args.label` under `project/simulation-core/traces/` with no `--out` flag. Line 142 computes `u = frame / rate / STEP` in floating point instead of exact integer quotient/remainder `(frame * 30) / rate`, introducing ~`9e-13` step-fraction error that inflates reported `30/60/120` max diffs from the true `2.27e-13 m` (`recompute.py`) to `1.14e-12`..`1.71e-12 m`.

## Notes for the next round

- Start values to replace with a measured noise floor (round 1):
  - Frozen bar start value: `1 cm` (`1e-2 m`) for trace positions and for `30`/`60`/`120` Hz interpolated vehicle positions.
  - Measured noise floors (seed `1` `180 s`, confirmed across seeds `0`, `2`, `42`, `1979`, cues, and `24`/`30`/`60`/`90`/`120`/`144` Hz):
    - Events: `0 m` location, `0 s` time, `0` payload.
    - Flocks: `0 m` (byte-identical).
    - Vehicles (step trace and exact-rational `30`/`60`/`120` Hz interpolation): `2.27e-13 m` (1 float64 ULP at ~`2,000 m`; `1.71e-12 m` under `sim_check.mjs`'s float time formula; `9.09e-13 m` at `144` Hz).
    - Cross-rate agreement (`60 vs 30`, `120 vs 30`, `120 vs 60`): `0 m`.
    - Swarm (float32): `1.22e-4 m` at seed `1` (`1.26e-4 m` at seed `0`; 2 float32 ULPs at ~`1,000 m`).
  - Replacement bounds for downstream regressions: `5e-4 m` (`0.5 mm`) as one shared position limit across all three arrays (`4x` headroom over the measured `1.26e-4 m` float32 swarm floor), or split bounds of `1e-9 m` (`1 nm`) for float64 vehicles, flocks, and vehicle interpolation and `5e-4 m` (`0.5 mm`) for float32 swarm.
- Item accepted; no next round is required for `simulation-core`.
- Wishes before or during `views` (when `sim/` connects to Three.js):
  - Fix `three/scenes/synth_borg/sim/fabric.js:39` to `new PyRandom((seed ^ 74359) >>> 0)` (or BigInt XOR if seeds above `2^32 - 1` are ever needed) so all 32-bit random seeds match Python `Fabric`.
  - Add `!Number.isFinite(d)` guards in `sim_check.mjs` (`positions`, `pictures`, `compareEvents`, `payloadDiff`), add `--out`, and use exact rational `(frame * 30) / rate` in `pictures()`.
