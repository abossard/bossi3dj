# Proof of item simulation-core

The simulation of the city in JavaScript, with a fixed step, proved against the Python `Fabric`. The trace format is [TRACE.md](TRACE.md).

Evidence levels: L1 is a command that a person can run again and whose output shows the claim; L3 is code and reasoning about it. Decisions: D1 by information, D2 by building the options, D3 assumed and cataloged.

## The one command

```
node three/scenes/synth_borg/tools/sim_check.mjs --label run-1
node three/scenes/synth_borg/tools/sim_check.mjs --label run-2
```

Each run:

1. runs `tools/sim_trace.py` (plain Python, no Blender, no port): `Fabric(1)` with the contract defaults, one `advance(1/30)` for each step, 5,400 steps (180 s), into `traces/<label>/reference/`;
2. runs the port `sim/fabric.js` in Node the same way, into `traces/<label>/port/`;
3. compares the two traces;
4. runs the port again at 30, 60 and 120 picture updates each second (`advance(1/rate)`), and compares the interpolated vehicle positions with the reference rows interpolated at the same picture time, and the rates with each other;
5. writes `traces/<label>/report.json`, prints the result, and exits with 1 when a check fails.

Both runs exited with 0. Run time of one run: about 6 s for the reference, 1.3 s for the port (`seconds_reference`, `seconds_port` in the reports). Git `7754288f` (`report.json`, `git`); the files of this item are not committed.

## Done when

### 1. Same event order, positions within 1 cm (L1)

"One command runs the simulation that feeds Three.js for 180 s at diagnostic seed 1 and compares its state trace with the trace of `Fabric`: same event order, positions within 1 cm."

| Measure | run-1 | run-2 | Source in `report.json` |
|---|---|---|---|
| Events, reference and port | 13,086 and 13,086 | 13,086 and 13,086 | `events.reference_count`, `events.port_count` |
| Events by kind | pulse 12,558, arrival 215, departure 211, signal 90, reroute 9, transfer 3 | same | `events.kinds` |
| First event line that differs (kind, source, step, time, location, payload) | none | none | `events.first_difference` |
| Largest event location difference | 0 m | 0 m | `events.max_location_m` |
| Largest event time difference | 0 s | 0 s | `events.max_time_s` |
| Largest payload number difference | 0 | 0 | `events.max_payload` |
| Vehicle positions, 5,401 rows x 144 | largest 2.27e-13 m, no row over 1 cm | same | `vehicles` |
| Flock positions, 5,401 rows x 12 | 0 m, no row over 1 cm | same | `flocks` |
| Swarm positions, 181 rows x 1,536 | largest 1.22e-4 m, no row over 1 cm | same | `swarm` |

The flock files of reference and port have the same bytes (SHA-256 `be27db05…` on both sides, below).

### 2. Interpolated positions at 30, 60 and 120 pictures each second (L1)

"At 30, 60 and 120 picture updates each second, the interpolated vehicle positions at equal times agree within 1 cm."

| Rate | Pictures | Largest difference from the reference at the same picture time | Pictures over 1 cm |
|---|---|---|---|
| 30 | 5,400 | 1.14e-12 m | 0 |
| 60 | 10,800 | 1.68e-12 m | 0 |
| 120 | 21,600 | 1.71e-12 m | 0 |

| Rates at equal times | Largest difference |
|---|---|
| 60 and 30, at each 1/30 s | 0 m |
| 120 and 30, at each 1/30 s | 0 m |
| 120 and 60, at each 1/60 s (halfway between two steps) | 0 m |

Source: `rates` and `cross` in `traces/run-1/report.json` and `traces/run-2/report.json`, the same numbers in both.

The rule of the picture time (L3, `sim/fabric.js`, `vehiclePositions`): `advance(dt)` collects `dt` and makes the steps that fit, as `Fabric.advance` (`fabric.py:232-235`). The vehicles are shown between the state before and after the last step, at the fraction `rest / STEP`. So the picture shows the city one step (1/30 s) after the simulation time. The reference rows are interpolated by the same rule.

## Two runs give the same bytes (L1)

The SHA-256 of each trace file, from `report.json` of run-1. run-2 gives the same values (`diff` of the two `sha256` objects is empty, and `cmp` of each file pair finds no difference).

```
reference/events.jsonl 75c4e86da0ffef321cbf34d3058fdd9723f9685d666329e69041d5cfc77e93c8
reference/flocks.f64   be27db05e877f5e8a86a2ffe4b16483fb99699e123cd7b4e25c0d6a94043e03c
reference/header.json  e69aeb13c017bcee99577487a5970a83b6a9d3dcb7b864657750a5489c77888b
reference/swarm.f32    3970ef00c1a75b69b001fbe5ba37c00650885ebbd1bf3265169134978438f08b
reference/vehicles.f64 13d488076e8efab4ddf9ec1a1062b1974af083c3d192a155c1df226ca1d2e93a
port/events.jsonl      8722bae846b292d2ff46806aac0201686a00423a49f7868ae1a99bf78c8c15a7
port/flocks.f64        be27db05e877f5e8a86a2ffe4b16483fb99699e123cd7b4e25c0d6a94043e03c
port/header.json       409e78d52e42de00d53c39dee5c8e350dcf951181cc9ca3aa62bd23a1bd65a50
port/swarm.f32         cb6775a0fda48db4a3c893d73dcd069e26ee7311ec5ba460a1a932022bf1e751
port/vehicles.f64      8efb470d9c452bc4b63706259e509bffc971f01767c8586d70b84d948bf5ca2e
```

The two `events.jsonl` files differ in bytes, because Python and JavaScript print some numbers in other text (`100.0` and `100`); the comparison reads the numbers (TRACE.md, "Same bytes for two runs").

## Output of the two runs

`traces/run-1.log` (run-2 is the same, except the label and the report path on line 1; the 10 `sha256` lines are above):

```
simulation-core run-1: seed 1, 180 s, 5400 steps, report .../simulation-core/traces/run-1/report.json
events     reference 13086, port 13086, {"signal":90,"pulse":12558,"arrival":215,"departure":211,"transfer":3,"reroute":9}
           largest location 0.00 mm, time 0 s, payload 0
vehicles   largest 2.27e-10 mm (row 112, item 40), first row over 1 cm: null
flocks     largest 0.00 mm (row null, item null), first row over 1 cm: null
swarm      largest 0.122 mm (row 18, item 719), first row over 1 cm: null
pictures   30/s: 5400 pictures, largest 1.14e-9 mm against the reference, 0 over 1 cm
pictures   60/s: 10800 pictures, largest 1.68e-9 mm against the reference, 0 over 1 cm
pictures   120/s: 21600 pictures, largest 1.71e-9 mm against the reference, 0 over 1 cm
rates      at 1/30 s: 60 vs 30 0.00 mm, 120 vs 30 0.00 mm; at 1/60 s: 120 vs 60 0.00 mm
PASS  same event order
PASS  vehicle positions within 1 cm
PASS  flock positions within 1 cm
PASS  swarm positions within 1 cm
PASS  interpolated positions within 1 cm at 30, 60, 120
```

## Noise floor

The measured differences between port and reference: events 0, flocks 0, vehicles 2.27e-13 m, swarm 1.22e-4 m (L1, `report.json`). The limit of 1 cm is 4 x 10^10 times the vehicle difference and 82 times the swarm difference. No limit was changed.

The cause (L1 for the counts, L3 for the link to the trace): Node `Math` and the Python `math` and NumPy functions give other results in the last place for some inputs. `node three/scenes/synth_borg/tools/sim_noise.mjs` (output in `traces/noise.log`) sends the same 100,000 inputs to both:

```
sin     float64  differs 4571 of 100000, largest 1 ulp
cos     float64  differs 4335 of 100000, largest 1 ulp
atan2   float64  differs 18009 of 100000, largest 1 ulp
exp     float64  differs 9884 of 100000, largest 1 ulp
hypot   float64  differs 33565 of 100000, largest 2 ulp
sim/python.js hypot float64  differs 0 of 100000, largest 0 ulp
sin32   float32  differs 15718 of 100000, largest 1 ulp
cos32   float32  differs 16500 of 100000, largest 1 ulp
pow62   float32  differs 716 of 100000, largest 1 ulp
pow138  float32  differs 648 of 100000, largest 1 ulp
```

- Vehicles: `pose` uses `sin`, `cos` and `atan2` (`traffic.py:243-267`). A difference of 1 ulp at about 2,000 m is about 2e-13 m.
- Swarm: `_cloud` uses NumPy float32 `sin`, `cos` and `**` (`fabric.py:219-225`). One float32 ulp at 1,000 m is 6.1e-5 m; 1.22e-4 m is 2 such ulps.
- `math.hypot` differs from `Math.hypot` (line `hypot` above). The port has the CPython algorithm (`sim/python.js`, `hypot`), because `hypot` sets the weights of random choices (`traffic.py:308`) and the nearest vehicle of a signal (`fabric.py:119-120`).

## What was built

| File | Content |
|---|---|
| `three/scenes/synth_borg/sim/python.js` | CPython `random.Random` (MT19937, CPython seeding, `random`, `getrandbits`, `randint`, `choice`, `choices`, `uniform`, `shuffle`), NumPy `default_rng(seed).uniform` (SeedSequence, PCG64), `round` half to even, `math.remainder`, `math.hypot` and `math.dist`, `bisect_right`, `accumulate`, a heap with tuple order |
| `three/scenes/synth_borg/sim/traffic.js` | port of `traffic.py`: stops, street plan, paths, vehicles, junction reservations, arrivals, departures, reroutes, disturbance closures |
| `three/scenes/synth_borg/sim/transfer.js` | port of `transfer.journey` |
| `three/scenes/synth_borg/sim/fabric.js` | port of `Fabric`: `advance`, `emit`, `subscribe`, `signal`, `cue`, `effect`, waves, flocks, swarm; `vehiclePositions` for a picture time |
| `three/scenes/synth_borg/tools/sim_trace.py` | the reference trace writer |
| `three/scenes/synth_borg/tools/sim_check.mjs` | the one command |
| `three/scenes/synth_borg/tools/sim_noise.mjs` | the noise floor measure |

No file outside `three/scenes/synth_borg/` changed. No scene file (`scene.js`, `worker.js`, `stream.js`, `form.js`, `frame.js`, `look.js`, `package.js`, `shaping.js`) changed.

## Decisions

| Decision | Kind | Evidence |
|---|---|---|
| The port makes the random numbers itself from the seed (MT19937 and PCG64), not from a table that Python writes. | D1 | The show path has no Python process (the user's decision of 2026-12-15), and `Fabric` draws during the whole run, not only at the start (`fabric.py:113`, `fabric.py:202`, `fabric.py:281-283`, `traffic.py:401-406`). L1: event order and flock bytes equal for 180 s. |
| The port keeps the CPython `hypot`, not `Math.hypot`. | D1 | `sim_noise.mjs`: `Math.hypot` differs from `math.hypot`, the port `hypot` does not (lines `hypot` and `sim/python.js hypot`). |
| The port keeps `Math.sin`, `Math.cos`, `Math.atan2`, `Math.exp`. | D1 | They differ by 1 ulp at most (`sim_noise.mjs`), and the event order stays the same for 180 s (L1). |
| Interpolation between the last two steps, one step late; no extrapolation. | D3 | The standard rule for a fixed step. Test that can remove it: the Approach and the views item judge the motion in recordings. |
| The trace records vehicle positions `x, y, h` in the street frame, not heading, bank, pitch or the Planet position. | D3 | The "Done when" lines name positions. Test that can remove it: the item that joins the port to the scene. |

## Open points and assumptions

| Assumption | Test that can remove it |
|---|---|
| The paths of a cue are ported but the trace does not run them: `cue("disrupt")` with `Traffic.disturb` and the closures and reroutes that follow, `cue("shock" / "hit" / "signal")` with a rider, `effect`. The 180 s run has no closure event and no effect event. | A second trace with a fixed list of cues, compared the same way. |
| The page calls `advance` with the real frame time, limited to 0.12 s (`runtime.py:298`). The proof uses only 1/30, 1/60 and 1/120 s. | A run with frame times from a recorded show, compared with `Fabric` that gets the same times. |
| `sim/` runs in the page with no change: it imports only its own modules and uses no Node API (L3: no `node:` import, no `process`, no `require` in `sim/`). It has not run in a browser. | The item that joins the port to the scene (`kit-scene` or later). |
| `Fabric.summary`, `Traffic.close` and `Traffic.surge` are not ported. `summary` feeds the Blender scene page (`server.py:316`); `close` and `surge` have no caller. The show changes the simulation only through `cue` (`server.py:286`). | A caller in the Three.js scene. |

## After round 1

Round 1 accepted the item ([review-1.md](review-1.md)). This section removes the causes of its three findings and takes the measured limits of its "Notes for the next round". The files that changed: `sim/fabric.js` (one line) and `tools/sim_check.mjs`. Git `44a00ff8` (`report.json`, `git`); the changes are not committed.

| Finding | Cause removed | Evidence |
|---|---|---|
| 1. A seed from 2^31 gives a different `power_rng` | `sim/fabric.js`: `new PyRandom((seed ^ 74359) >>> 0)`. JavaScript `^` gives a signed 32-bit number; `>>> 0` makes it the Python value for a seed below 2^32. | L1: seeds 2^31 and 2^32 - 1, 30 s, pass every check (below). In round 1 the same two seeds ended with exit code 1 (`artifacts/review-1/neg_and_attacks.json`, `attack_1_other_seeds`). |
| 2. `sim_check.mjs` passes `NaN` | A difference that is not a number counts as infinite, so it fails every limit: positions, pictures, rates, event location and time, payload numbers. An event location or time that is not a number in the port trace also fails. | L1: negative controls 4 and 5 of the review, with its hook `artifacts/review-1/fault_hook.mjs`, now end with exit code 1 (below). |
| 3. Float frame index, no output flag | `pictures()` takes the picture time in steps as `(frame * 30) / rate`: integer quotient and remainder. `--out DIR` writes the run into `DIR`. | L1: the largest picture difference is now 2.27e-13 m at each rate, the same as the step trace (round 1: 1.14e-12 to 1.71e-12 m). |

Limits, from the noise floor that round 1 measured (start value 1 cm before):

| Compared | Limit | Largest difference, seed 1, 180 s |
|---|---|---|
| Vehicle positions | 1e-9 m | 2.27e-13 m |
| Flock positions | 1e-9 m | 0 m |
| Interpolated vehicle positions at 30, 60, 120, and rates with each other | 1e-9 m | 2.27e-13 m; rates 0 m |
| Swarm positions (float32) | 5e-4 m | 1.22e-4 m |
| Event locations | 0.01 m (not named in the notes, kept) | 0 m |

### The one command, two runs

```
node three/scenes/synth_borg/tools/sim_check.mjs --label after-round-1-run-1
node three/scenes/synth_borg/tools/sim_check.mjs --label after-round-1-run-2
```

Both exited with 0. `traces/after-round-1-run-1.log` (run-2 is the same, except the label and the path on line 1):

```
simulation-core after-round-1-run-1: seed 1, 180 s, 5400 steps, report .../simulation-core/traces/after-round-1-run-1/report.json
events     reference 13086, port 13086, {"signal":90,"pulse":12558,"arrival":215,"departure":211,"transfer":3,"reroute":9}
           largest location 0.00 mm, time 0 s, payload 0
vehicles   largest 2.27e-10 mm (row 112, item 40), first row over 1e-9 m: null
flocks     largest 0.00 mm (row null, item null), first row over 1e-9 m: null
swarm      largest 0.122 mm (row 18, item 719), first row over 0.0005 m: null
pictures   30/s: 5400 pictures, largest 2.27e-10 mm against the reference, 0 over 1e-9 m
pictures   60/s: 10800 pictures, largest 2.27e-10 mm against the reference, 0 over 1e-9 m
pictures   120/s: 21600 pictures, largest 2.27e-10 mm against the reference, 0 over 1e-9 m
rates      at 1/30 s: 60 vs 30 0.00 mm, 120 vs 30 0.00 mm; at 1/60 s: 120 vs 60 0.00 mm
PASS  same event order, event locations within 0.01 m
PASS  vehicle positions within 1e-9 m
PASS  flock positions within 1e-9 m
PASS  swarm positions within 0.0005 m
PASS  interpolated positions within 1e-9 m at 30, 60, 120
```

The two `report.json` files are the same except `date`, `seconds_reference`, `seconds_port` and `label` (`diff` of the two after `jq 'del(...)'` is empty). The 10 SHA-256 values are the same in both runs, and the same as in round 1 (section "Two runs give the same bytes"): the seed fix does not change seed 1.

### Seeds from 2^31

```
node three/scenes/synth_borg/tools/sim_check.mjs --seed 2147483648 --seconds 30 --out three/scenes/synth_borg/project/simulation-core/traces/after-round-1-seed-2147483648
node three/scenes/synth_borg/tools/sim_check.mjs --seed 4294967295 --seconds 30 --out three/scenes/synth_borg/project/simulation-core/traces/after-round-1-seed-4294967295
```

| Seed | Exit code | Events, reference and port | Vehicles | Swarm | Pictures |
|---|---|---|---|---|---|
| 2147483648 (2^31) | 0 | 2,232 and 2,232, same order | 2.27e-13 m | 1.22e-4 m | 2.27e-13 m |
| 4294967295 (2^32 - 1) | 0 | 1,705 and 1,705, same order | 2.27e-13 m | 1.22e-4 m | 2.27e-13 m |

Flocks 0 m and rates 0 m for both. Logs: `traces/after-round-1-seed-*.log`.

### Negative controls 4 and 5 of the review

```
FAULT_MODE=nan_vehicle node --import <...>/artifacts/review-1/fault_hook.mjs three/scenes/synth_borg/tools/sim_check.mjs --seconds 10 --out three/scenes/synth_borg/project/simulation-core/traces/after-round-1-nan_vehicle
FAULT_MODE=nan_swarm   node --import <...>/artifacts/review-1/fault_hook.mjs three/scenes/synth_borg/tools/sim_check.mjs --seconds 10 --out three/scenes/synth_borg/project/simulation-core/traces/after-round-1-nan_swarm
```

| Control | Fault | Exit code round 1 | Exit code now | Checks that fail now |
|---|---|---|---|---|
| 4 | vehicle 0 `x = NaN` at step 100 | 1, only from the rate comparison | 1 | vehicle positions (first row 100, largest `Infinity`), interpolated positions (30/s: 2, 60/s: 4, 120/s: 8 pictures over the limit; rates `Infinity`) |
| 5 | `swarm[0] = NaN` at step 60 | 0 | 1 | swarm positions (first row 2, largest `Infinity`) |

The other checks of each control pass. Logs: `traces/after-round-1-nan_vehicle.log`, `traces/after-round-1-nan_swarm.log`. `report.json` writes an infinite difference as `"Infinity"`.
