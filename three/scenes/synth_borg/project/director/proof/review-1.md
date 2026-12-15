ACCEPTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### director
The camera of the show in JavaScript: the views, the cuts and the tracking.
- Done when: one command runs the camera port for 180 s at diagnostic seed 1 on the trace of `simulation-core` and compares position, aim and lens at each picture update with the Python `Director`: within 1 cm and 0.01 degree.
- Done when: the run holds each of the ten entries of `camera.py` `SHOTS` (Director, Orbit, Approach, Night Exchange, Ride, Street, Platform, Swarm, Skyline, Power grid), and the subject of each view is inside the frame, by a projection of its trace position. For the Swarm view the proof reports how much of the flock is inside the frame (its centre, its newest wake point, the share of its points); the bar "the centre of the flock is inside the frame" belongs to `swarm-flight`.
- Done when: a full pulse changes the focal length of no view (0 %), and the Ride camera is inside no block of the city section in 180 s.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `simulation-core`.
- Added by the lead on 2026-12-15 from the root `PLAN.md` (items 15 and 17): `views` needs the camera, and no item held it.
- Changed by the lead on 2026-12-15, before the first review round: the Swarm sentence of the second line. The Python `Director` itself puts the centre of flock 0 outside the frame in 344 of 357 Swarm updates (`director/proof/PROOF.md`, line 2: the camera flies inside the tail of the flock, `camera.py:54-61`). This item is a port and changes no motion. The lack is a warning here and a bar in `swarm-flight`.
```

## State

- `git HEAD`: `44635b6ba054a0c6d1d0343f2a0e216b49b685ba`. `PROOF.md` records `9ab46ccc18ab30a08cf4d6625a8309e133a69572`, which is one commit earlier. `git log 9ab46ccc..HEAD --stat` shows that commit `44635b6b` changed only `three/scenes/synth_borg/project/HANDOVER.md`.
- `load_1m`: `83.9` (`python3 tools/vj_status.py`).
- `fps_trustworthy`: `false`. This item has no frame-rate bar. Every checked output is deterministic.
- Node version: the builder ran `v24.22.1`, and the reviewer ran `v26.15.0`. Every pose file and binary trace matched byte-for-byte across both versions.

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/director_check.mjs` | `e4b62f169e4e2c497062544fbd9f9f22d76c3c1fdb7dfdc5ae22e24bec206b9f` |
| `three/scenes/synth_borg/tools/director_reference.py` | `b6e0255f9d5e213aaff5d686324a9b1ba146bd24e6a3a4c490f7d1f4d69c7caa` |
| `three/scenes/synth_borg/tools/director_held.json` | `3b46eaf02eeabcb837787488dec73ff648da1b0872d41402018ba861d315a1d4` |
| `three/scenes/synth_borg/tools/sim_trace.py` | `bdf3a0750db2e339f36fbd2e52c0423f92457d6341162fc835f1ae22c51145c7` |
| `three/scenes/synth_borg/sim/director.js` | `509de981be13f95fd86978e2226d632796337fb517c980ca9b29f58f2738bf91` |
| `three/scenes/synth_borg/sim/survey.js` | `d7eefaa8fe16041776f4f63c4fb7782db22f634196375340e5b6d2bfe2ff2012` |
| `three/scenes/synth_borg/sim/fabric.js` | `afd51e2ee21b28a8e7cde04ca01ed2830d21ba634d81359a03ec3edc6dfb00a1` |
| `three/scenes/synth_borg/sim/traffic.js` | `103954de7d5a8f18d7ed29a495eed26ff3fcaf5f095274025e8a59be4fa6b4b6` |
| `three/scenes/synth_borg/sim/transfer.js` | `95c1d3ade48a5fb862edc9424c73017ab58fddad1d3eafcd240d69426035628d` |
| `three/scenes/synth_borg/sim/python.js` | `597f75990f171d34749095e64fe471e30fa62af53e6e7a8ba00e11bedec34dbf` |
| `blender/scenes/synth_borg/camera.py` | `263868b272fb3c85400ff62904457f1fc7e006273b7ad064c52621915d1bf433` |
| `blender/scenes/synth_borg/fabric.py` | `fe7b9d77fdd28fcc780e575711ec415ab5dbb099d42dd4af97c40aaff0153fe7` |
| `blender/scenes/synth_borg/traffic.py` | `ee72db0ff321010901c4d785f2d5aac1c98c0c3a0c56b88b8accf80200c31a43` |
| `blender/scenes/synth_borg/layout.py` | `e303ee9e258721709cf90877c41fbea3db272d24756074b89414670e1c3993b1` |
| `blender/scenes/synth_borg/section.py` | `9ae6891875de4f7500e2d037922979602afa7a4d8aa603b312f16d6a7a6ef217` |
| `osc/contract.json` | `e23db0b8cd2ca7e0ef9c98c439ae840895aa2d462a31a12b336f96a7cd14aac8` |
| `three/scenes/synth_borg/project/city-package/artifacts/package/section.json` | `bb4637720b04ac2b17d9ff5157f8671bf7b87440c36bb564cb1ab4542721514e` |
| `three/scenes/synth_borg/project/director/proof/PROOF.md` | `693116c86da21daa9e3b1dc90f1c6d460b4de4d35c4a61c7669f728c403af84c` |
| `traces/run-{1,2}/port-main/poses.json` and `artifacts/review-1/run-{1,2}/port-main/poses.json` | `0473c3d7fe3623659e48d09b8635c7e2c0c0b6973d86607fc151412ba3996a9c` |
| `traces/run-{1,2}/reference-main/poses.json` and `artifacts/review-1/run-{1,2}/reference-main/poses.json` | `c5b5dfa10787722a2d808769367062e095404f11147eb5457704f911ca0b0d81` |
| `traces/run-{1,2}/reference-main-wake64/poses.json` and `artifacts/review-1/run-{1,2}/reference-main-wake64/poses.json` | `9083a29b7937a715a84f706114c3aadfa0a69b2e8f5f2212c59d2907f44953da` |
| `traces/run-{1,2}/port-rate-60/poses.json` and `artifacts/review-1/run-{1,2}/port-rate-60/poses.json` | `3346ebc776bb05db99f04b4d29215f8ace29958a60bb6c1f9ca524fd9c0f1737` |
| `traces/run-{1,2}/reference-rate-60/poses.json` and `artifacts/review-1/run-{1,2}/reference-rate-60/poses.json` | `19a63a05b6c8a501b11d278d958dfdd7fc72479ba027d3e9cf9e59c5ad9062d8` |
| `traces/run-{1,2}/port-held/poses.json` and `artifacts/review-1/run-{1,2}/port-held/poses.json` | `b7ee773efd79df9c29bba56827d94d35de766356a967033ca19a3ca9ec6374ec` |
| `traces/run-{1,2}/reference-held/poses.json` and `artifacts/review-1/run-{1,2}/reference-held/poses.json` | `2c0aff04f5e86bb20680d2019ab549efdc52663513fcb0f008f66848ea9ffd19` |
| `traces/run-{1,2}/reference-{main,main-wake64,rate-60}/vehicles.f64` (same in `artifacts/review-1/run-{1,2}/`) | `13d488076e8efab4ddf9ec1a1062b1974af083c3d192a155c1df226ca1d2e93a` |
| `traces/run-{1,2}/reference-{main,main-wake64,rate-60}/flocks.f64` (same in `artifacts/review-1/run-{1,2}/`) | `be27db05e877f5e8a86a2ffe4b16483fb99699e123cd7b4e25c0d6a94043e03c` |
| `traces/run-{1,2}/reference-{main,main-wake64,rate-60}/flock0.f64` (same in `artifacts/review-1/run-{1,2}/`) | `70bb3fc7122d9b4869ca32e72190946e7bb51ba3c6e0cd9750b6591519ccf797` |
| `traces/run-{1,2}/reference-held/vehicles.f64` (same in `artifacts/review-1/run-{1,2}/`) | `eeeae2e65107880ec29bf2a15a410ab18a55dc288a3ee1f02272bb1797f8e1e6` |
| `traces/run-{1,2}/reference-held/flocks.f64` (same in `artifacts/review-1/run-{1,2}/`) | `0f40f847507a8991beb10dd6dda53d4f15b9b22e12caa136face7146332be465` |
| `traces/run-{1,2}/reference-held/flock0.f64` (same in `artifacts/review-1/run-{1,2}/`) | `b04fa303ac2e6313b7b99345c31051d374a344d3f5869353c73669feeaa904f3` |
| `traces/run-1/report.json` | `d389ff36e52fe41eb04f0e0a9358167bdfde57863d79535bb06938a2c3988a2e` |
| `traces/run-2/report.json` | `a2c51fcb569ca43148b0aecfdc07c92afb00155f4f8a46485c46ab8550e8ada0` |
| `traces/run-1.log` | `18b9e62c0510750618847fdb0dad471e11a0c4864a556fdfbaf5728b871c99d9` |
| `traces/run-2.log` | `5759605f831b72252ca0acf05d7c20c88c15b4ad4ba094624ab6dc2cba56d3a8` |
| `artifacts/review-1/run-1/report.json` | `ad775cba1d5ac960821cb395ba4098529167fbbcef98df23cddefbd699e1a5d4` |
| `artifacts/review-1/run-2/report.json` | `afb06debd2bb36dbc7c491a5fb98d3bf2c23378c3ee1c0beb90f27f104026b56` |
| `artifacts/review-1/run-1.log` | `58fb3b9742fe7f5ab982db96431d1563eeabb5a41d575dd78db519ce2bde0a00` |
| `artifacts/review-1/run-2.log` | `929bce36ed7ade1c51fdfa4f949da3947d7213500a50600b4d60a8ff7b4cfaff` |
| `artifacts/review-1/audit_and_repeat.py` | `6263f70f7f6ddafcd2917eb3628eead02d5a1c0b71b647aaff842ad0f8472f49` |
| `artifacts/review-1/audit_and_repeat.json` | `fe2376a95126778a9d369f9c433c655df1f048cb7d310876ec4563a63b739b23` |
| `artifacts/review-1/controls_and_attacks.py` | `d31775c17462c4d46725f2db8aa3967734ee44fe6fbb5d933ccefee424834c37` |
| `artifacts/review-1/controls_and_attacks.json` | `e4fc1a61d0d104be9f29c62b8e72a3ba2350becedd5337ebf15ce300a9b73de1` |
| `artifacts/review-1/fault_hook.mjs` | `7790c1da565c9ced24bdfcb2f40a126ea7b2f1bdeecfa78991486914e02b16b0` |

### Script audit and frame note

- I read the full source of `director_check.mjs`, `director_reference.py`, `director_held.json`, `sim_trace.py`, `sim/director.js`, and `sim/survey.js` against `camera.py`, `fabric.py`, `layout.py`, `section.py`, `runtime.py`, and `osc/contract.json` before running any command (level 3).
- `director_reference.py` sets `sys.dont_write_bytecode = True`, runs plain Python with no Blender, binds no port, uses no GPU, and reads no cached trace.
- `director_check.mjs` runs `director_reference.py` fresh, runs `sim/fabric.js` and `sim/director.js` fresh in Node, checks all assertions, and exits with `1` when any check fails. Neither `sim/director.js` nor `sim/survey.js` contains any Node-only import or global (`browser_purity` in `controls_and_attacks.json`, level 2).
- Step 4 (frames and recordings) does not apply. This item outputs numeric camera pose traces and writes no rendered frames or recordings.

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One command runs the camera port for 180 s at diagnostic seed 1 on the trace of `simulation-core` and compares position, aim and lens at each picture update with the Python `Director`: within 1 cm and 0.01 degree. | met | Two runs of unmodified `node three/scenes/synth_borg/tools/director_check.mjs` moved into `artifacts/review-1/run-1` and `artifacts/review-1/run-2`, plus independent Python and NumPy recomputation (`audit_and_repeat.py`) | `artifacts/review-1/run-1.log`, `artifacts/review-1/run-2.log`, `artifacts/review-1/run-1/report.json`, `artifacts/review-1/run-2/report.json`, `artifacts/review-1/audit_and_repeat.json` | Exit `0` on both runs; all 20 run files byte-identical across builder and reviewer runs; `0` non-finite values; `vehicles.f64` (`13d48807...`) and `flocks.f64` (`be27db05...`) match `simulation-core`; `0` view or step diffs; `0` updates over limit. `main` (5,400 updates): eye `2.383e-3 m`, aim `3.366e-4 deg`, lens `0.0 deg`, roll `1.590e-15 deg`. `rate-60` (10,800): eye `2.383e-3 m`, aim `3.535e-4 deg`, lens `0.0 deg`, roll `1.590e-15 deg`. `held` (2,700): eye `1.747e-3 m`, aim `1.504e-4 deg`, lens `0.0 deg`, roll `3.081e-15 deg`. Float64 wake floor: eye `4.456e-12 m`, aim `4.494e-12 deg`, Swarm eye `6.431e-13 m` (level 1). | Exit `0` on both runs; `simulation-core` SHA-256 match; `0` diffs and `0` over limit. `main`: `2.38e-3 m`, `3.37e-4 deg`, `0 deg`, `1.6e-15 deg`. `rate-60`: `2.38e-3 m`, `3.54e-4 deg`, `0 deg`, `1.6e-15 deg`. `held`: `1.75e-3 m`, `1.50e-4 deg`, `0 deg`, `3.1e-15 deg`. Float64 wake floor: `4.46e-12 m`, `4.49e-12 deg`, Swarm `6.43e-13 m`. |
| The run holds each of the ten entries of `camera.py` `SHOTS` (Director, Orbit, Approach, Night Exchange, Ride, Street, Platform, Swarm, Skyline, Power grid), and the subject of each view is inside the frame, by a projection of its trace position. For the Swarm view the proof reports how much of the flock is inside the frame (its centre, its newest wake point, the share of its points); the bar "the centre of the flock is inside the frame" belongs to `swarm-flight`. | met (one warning, owner `swarm-flight`) | `director_check.mjs` runs 1 and 2, plus independent quaternion camera basis (`to_track_quat("-Z","Y") @ Euler((0,0,roll))`) and Python 128-point Swarm projection (`audit_and_repeat.py`) | `artifacts/review-1/audit_and_repeat.json`, `artifacts/review-1/run-1/report.json` | All 10 entries held in `main` (Director 5,400, Orbit 581, Approach 1,380, Night Exchange 240, Ride 673, Street 346, Platform 319, Swarm 357, Skyline 816, Power grid 688; 15 cuts in exact Python order) and in `held` (990, 200, 270, 518, 495, 180, 180, 180, 497, 180). Outside count is `0` for every non-Swarm view in `main`, `rate-60`, and `held` (trace row and picture row). Swarm flock 0 in `main`: centre outside `344/357`, newest wake point outside `31/357`, 128-point share worst `31.25 %` and average `43.12 %` (`rate-60`: `688/714`, `57/714`, `31.25 %`, `43.22 %`; `held`: `180/180`, `101/180`, `24.22 %`, `37.24 %`). Python `Director` gives identical outside counts (level 1). | All 10 entries held in `main` (same counts and 15 cuts) and `held`. Non-Swarm outside `0`. Swarm `main`: centre `344/357`, newest wake `31/357`, share `31.3 %` worst and `43.1 %` average (`rate-60`: `688/714`, `57/714`, `31.3 %`, `43.2 %`; `held`: `180/180`, `101/180`, `24.2 %`, `37.2 %`). Python `Director` matches. |
| A full pulse changes the focal length of no view (0 %), and the Ride camera is inside no block of the city section in 180 s. | met | `director_check.mjs` runs 1 and 2, independent Python full-pulse simulation (`audit_and_repeat.py`), and Ride check against all 14,506 volumes of both `section.json` and Python `section.sections()` (`controls_and_attacks.py`) | `artifacts/review-1/audit_and_repeat.json`, `artifacts/review-1/controls_and_attacks.json` | 36 pulses (`shock` `0.000` to `0.929`, `flash` `0.258` to `0.732`, `0` view diffs): `0.0 %` focal length change across all 9 views. `section.json` matches all 14,506 unique volumes of Python `section.sections()` as an exact multiset. Ride inside blocks: `0/673` in `main` (nearest `30.082 m`, `bank:3,-1:0`, update `2452`), `0/1352` in `rate-60` (nearest `30.082 m`, update `4906`), `0/495` in `held` (nearest `12.366 m`, `exchange:canopy`, update `901`), identical for port and Python poses (level 1). | 36 pulses (`shock` `0.000` to `0.929`, `flash` `0.258` to `0.732`, `0` view diffs): `0 %` in all 9 views. Ride inside `0` of 14,506 volumes: `main` nearest `30.08 m` (`bank:3,-1:0`, update `2452`), `rate-60` `30.08 m` (update `4906`), `held` `12.37 m` (`exchange:canopy`, update `901`). |
| The proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number. | met | Direct search of `three/scenes/synth_borg/project/FEATURES.md` for rows with Item `director`, cross-checked against `PROOF.md` Line 4 and recomputed numbers | `three/scenes/synth_borg/project/FEATURES.md` (lines 70, 80, 81), `artifacts/review-1/audit_and_repeat.json` | Exactly 3 rows name `director`: `Director: the automatic choice of the next view` (15 cuts, 9 views, Python order), `Steady lens: a pulse changes no focal length` (`0 %`, 36 pulses), and `Ride camera stays out of the blocks` (`0/673` inside 14,506 volumes, nearest `30.082 m`). All 3 rows appear in `PROOF.md` with verified numbers (level 1). | 3 rows listed in `PROOF.md` Line 4 with matching numbers. |

## Earlier rounds

None (round 1).

## Negative control and attack

`.venv/bin/python three/scenes/synth_borg/project/director/artifacts/review-1/controls_and_attacks.py` ran all negative controls and attacks and wrote `artifacts/review-1/controls_and_attacks.json` (level 1).

### Negative controls

1. **Planted block in a copy of `section.json` (`neg_4_ride_in_block`)**:
   - Command: copied `section.json` to `artifacts/review-1/neg_4_section/section.json`, added a 20 m x 20 m x 10 m volume (`planted:ride_collision_block`) centred at the Ride camera position of update 2,452, and ran unmodified `director_check.mjs` with `fault_hook.mjs` redirecting only reads of `section.json` to that copy.
   - Expected break: `director_check.mjs` exits `1` and fails the Ride-in-blocks check with `inside >= 1`.
   - Output: exit `1`; failed `main` and `rate-60` Ride-in-blocks checks (`main_ride.inside = 50`, first hit at update `2422` in `planted:ride_collision_block`; `volumes = 14507`).
2. **Planted 1.5 cm eye shift (`neg_1_eye_15mm`)**:
   - Command: `DIRECTOR_FAULT_MODE=eye_15mm node --import .../fault_hook.mjs three/scenes/synth_borg/tools/director_check.mjs ...` (adds `+0.015 m` to `eye[0]` on update 100).
   - Expected break: exits `1` and fails `main` agreement with `eye_m = 0.015 m`.
   - Output: exit `1`; failed `main` agreement (`eye_m = 0.015 m`, `over = 1`).
3. **Planted 0.02 deg aim shift (`neg_2_aim_002deg`)**:
   - Command: `DIRECTOR_FAULT_MODE=aim_002deg` on unmodified `director_check.mjs` (rotates aim vector by `0.02 deg` on update 100).
   - Expected break: exits `1` and fails `main` agreement with `aim_deg > 0.01`.
   - Output: exit `1`; failed `main` agreement (`aim_deg = 0.01998 deg`, `over = 1`).
4. **Planted 1 % focal length pulse change (`neg_3_pulse_lens_1pct`)**:
   - Command: `DIRECTOR_FAULT_MODE=pulse_lens_1pct` on unmodified `director_check.mjs` (scales `lens` by `1.01` only when `c.beat === 1`).
   - Expected break: quiet runs pass, and the full-pulse check fails with exit `1`.
   - Output: exit `1`; only `a full pulse changes the focal length of no view (0 %)` failed, reporting `1.0 %` lens change across all 9 views.
5. **Planted subject outside frame (`neg_5_street_subject_outside`)**:
   - Command: `DIRECTOR_FAULT_MODE=street_subject_outside` on unmodified `director_check.mjs` (flips Street aim 180 degrees).
   - Expected break: exits `1` and fails both agreement and Street subject-in-frame checks.
   - Output: exit `1`; failed agreement and subject-in-frame in `main` (`Street 346/346`), `rate-60` (`691/691`), and `held` (`180/180`).
6. **Planted `NaN` in Ride eye (`neg_6_nan_ride_eye`)**:
   - Command: `DIRECTOR_FAULT_MODE=nan_ride_eye` on unmodified `director_check.mjs` (sets `eye[0] = NaN` on first Ride update).
   - Expected break: exits `1` and fails agreement, subject-in-frame, and Ride-in-blocks checks.
   - Output: exit `1`; `main` agreement (`eye_m = Infinity`, `over = 1`) and `main` subject-in-frame (`Ride 1/673`) failed, but `main_ride.inside` stayed `0` (see Finding 2).
7. **Planted pulse view switch with 25 % lens shift (`neg_8_pulse_view_switch_and_lens`)**:
   - Command: `DIRECTOR_FAULT_MODE=pulse_view_switch_and_lens` on unmodified `director_check.mjs`.
   - Expected break: exits `1` and fails the pulse check.
   - Output: exit `1`; failed `a full pulse changes the focal length of no view (0 %)` (`updates_with_other_view = 4654`).
8. **Corrupted copy of `poses.json` (`neg_7_copied_poses`)**:
   - Command: copied `traces/run-1/port-main/poses.json` to `artifacts/review-1/neg_7_copied_poses/poses.json`, swapped rows 100 and 101, and scaled `lens` by `1.01` on row 500, then compared against `reference-main/poses.json`.
   - Expected break: independent comparator flags both faults.
   - Output: `step_or_view_diffs = 2`, `max_eye_m = 0.0695 m`, `max_lens_deg = 0.4655 deg`.

### Attacks

1. **Other seeds across the 32-bit unsigned range (`attack_1_other_seeds`)**:
   - Command: compared JS `Fabric` and `Director` against Python `Fabric` and `Director` for 60 s (1,800 updates) on seeds `0`, `2`, `42`, `1979`, `2147483648`, and `4294967295`.
   - Expected check: parity holds within 1 cm and 0.01 deg (including high-bit seeds `>= 2^31`), and Ride stays out of all 14,506 blocks.
   - Output: `0` view diffs on all 6 seeds; max eye `<= 2.302e-3 m` (Swarm float32 wake on seeds `1979` and `4294967295`, `<= 4.456e-12 m` on the other 4 seeds), max aim `<= 2.00e-4 deg`, max lens `0.0 deg`, max roll `<= 1.59e-15 deg`; Ride inside blocks `0` on all 6 seeds (nearest `12.021 m` on seed `2`).
2. **All 144 riders in Ride view (`attack_2_all_144_riders`)**:
   - Command: held `city_view = 4` across all 144 riders (`rider = 0..143`) for 60 s at seed 1 (`259,200` Ride updates), checking every update against all 14,506 blocks and comparing 60 sampled updates per rider against Python `Director`.
   - Expected check: `Director.follow()` matches Python across every vehicle kind and keeps the camera outside all blocks.
   - Output: `0` inside hits out of `259,200` Ride updates (nearest block `6.598 m`); parity against Python across all 144 riders: max eye `3.754e-12 m`, max aim `8.878e-12 deg`, max lens `0.0 deg`, max roll `4.125e-15 deg`.
3. **Cold start (`dt = 0`), variable frame times up to `0.12 s`, extreme controls, and all four triggers (`attack_3_variable_dt_cold_start_and_extremes`)**:
   - Command: stepped JS and Python through 600 updates starting with `dt = 0.0` (matching `build.py:303`), followed by mixed `dt` in `{0, 1/120, 1/60, 1/30, 0.05, 0.083, 0.12}` (up to 11 Ride spring sub-steps), `cam_speed` `0.0` and `1.0`, `height` `0.0` and `1.0`, `energy = 1.0`, `traffic = 1.0`, and cues `shock = 1.5`, `disrupt = 1.0`, `hit = 1.0`, and `signal = 1.0`.
   - Expected check: exact parity, `0` non-finite values, and `0 %` focal length deviation from each view's nominal lens even when `disrupt` drives `tear = 1.0`.
   - Output: `cold_start_dt0_eye_m = 0.0 m`, `0` view diffs, `0` non-finite values, max eye `5.797e-13 m`, max aim `7.202e-13 deg`, max lens `0.0 deg`, max roll `1.988e-16 deg`, `peak_tear = 1.0`, `peak_shock = 1.5`, `max_lens_deviation_from_nominal_pct = 0.0 %`.

## Findings

No blocker prevents acceptance. Three minor findings sit in the proof script:

1. **`director_check.mjs` crashes when `--label` contains a path separator (`three/scenes/synth_borg/tools/director_check.mjs:306`)**:
   - Cause: line 42 computes `out = join(SCENE, "project/director/traces", args.label)`, and line 306 writes the log to `join(out, "..", `${args.label}.log`)`. Any `--label` containing `/` (for example `../artifacts/review-1/run-1` or `sub/run-1`) duplicates the prefix and fails with `ENOENT` (reproduced in `controls_and_attacks.json`, `label_path_bug`). Does not affect the default `--label run-1` invocation or any proof number.
2. **`ride()` in `director_check.mjs` does not fail on `NaN` coordinates (`three/scenes/synth_borg/tools/director_check.mjs:208`)**:
   - Cause: `ox <= 0 && oy <= 0 && oz <= 0` evaluates to `false` when `unproject(eye)` returns `NaN`, so `ride()` reports `inside: 0` on a `NaN` Ride eye (`neg_6_nan_ride_eye`). The overall command still exits `1` because `compare()` and `subjects()` map `NaN` to `Infinity` via `finite()`. Clean traces have `0` non-finite values (confirmed independently by NumPy).
3. **Ride subject label in `held` log stays `vehicle 0` after `/vj/rider` changes (`three/scenes/synth_borg/tools/director_check.mjs:184`)**:
   - Cause: `subjects()` initializes `v.subject` once from the first update of the view (`now.name`), so the `held` log prints `Ride (vehicle 0)` even though updates 991 to 1,080 project `vehicle 17`. The projection calculation itself uses `extra[i].rider` (`17`), which independent recomputation verified.

## Warnings

- **Swarm view framing (owner: `swarm-flight`)**: the centre of flock 0 lies outside the frame in `344/357` Swarm updates in `main` (`688/714` in `rate-60`, `180/180` in `held`). The newest wake point lies outside in `31/357` (`57/714`, `101/180`). The share of the 128 flock points inside the frame is `31.3 %` at the worst update and `43.1 %` on average (`31.3 %` and `43.2 %` in `rate-60`; `24.2 %` and `37.2 %` in `held`). The Python `Director` produces the same counts because the camera flies inside the flock tail (`camera.py:54-61`, `fabric.py:90`, `fabric.py:221`). This is a recorded warning by the lead's 2026-12-15 change to the entry.
- **Missing frame and CPU budget**: no per-update millisecond budget exists for `director`. For scale (measured at `load_1m = 83.9`, `fps_trustworthy = false`, level 2): Node ran 180 s of `Fabric` and `Director` (`main`, 5,400 updates) in `1.362 s` (run 1) and `1.435 s` (run 2), about `0.25 to 0.27 ms` per update including simulation; `rate-60` (10,800 updates) took `2.228 s` and `2.346 s`.

## Notes for the next round

- **Measured noise floor (round 1)**: with a float64 wake in Python, the measured parity floor across all views is `4.46e-12 m` eye and `4.49e-12 deg` aim (`6.43e-13 m` in Swarm). With Python's native NumPy float32 wake in Swarm, the measured difference is `2.38e-3 m` eye and `3.54e-4 deg` aim, which sits 4.2 times below the `1 cm` limit and 28 times below `0.01 deg`. The entry limits need no loosening.
- **`FEATURES.md` state sync**: after moving `director` to `TODO.DONE.md`, update the three `director` rows in `three/scenes/synth_borg/project/FEATURES.md` (lines 70, 80, 81) to `done` so `three/scenes/synth_borg/tools/feature_check.py` passes. The reviewer may not edit `FEATURES.md`.
- **Downstream items**: `sim/director.js` has not yet run inside a browser or wired into Three.js rendering (owned by `views`), and the Swarm flock framing belongs to `swarm-flight`.
