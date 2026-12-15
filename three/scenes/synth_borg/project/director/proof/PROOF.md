# Proof of item director

The camera of the show in JavaScript (the views, the cuts and the Ride tracking), proved against the Python `Director` (`blender/scenes/synth_borg/camera.py`).

Evidence levels: L1 is a command that a person can run again and whose output shows the claim; L3 is code and reasoning about it. Decisions: D1 by information, D2 by building the options, D3 assumed and cataloged.

State: `git rev-parse HEAD` = `9ab46ccc18ab30a08cf4d6625a8309e133a69572` (both runs, `report.json` `git`). The files of this item are not committed.

**Result: the four "Done when" lines pass. The Swarm view puts the centre of its flock outside the frame; by the entry (changed by the lead on 2026-12-15) this is a warning with the owner `swarm-flight` (section "Warnings"). The Python `Director` does the same, at the same updates.**

## The one command

```
node three/scenes/synth_borg/tools/director_check.mjs --label run-1
node three/scenes/synth_borg/tools/director_check.mjs --label run-2
```

Each run:

1. runs `tools/director_reference.py` (plain Python, no Blender): `Fabric(1)` and `Director(1)` as `Display.frame` calls them (`runtime.py:169-177`): at each picture update `fabric.advance(1/30, c)`, then `director.frame(1/30, fabric, c)`, with the contract defaults, 5,400 updates (180 s). It writes `poses.json` and the trace files `vehicles.f64`, `flocks.f64` and `flock0.f64`. The SHA-256 of `vehicles.f64` and `flocks.f64` must equal the accepted trace of `simulation-core` (`13d48807…`, `be27db05…`, `simulation-core/proof/PROOF.md`);
2. runs the port `sim/fabric.js` with `sim/director.js` in Node in the same way, and writes its poses in the same form;
3. does the same two runs at 60 updates each second (`rate-60`), and for 90 s on the held-view inputs `tools/director_held.json` (`held`: each value of `/vj/city_view` for 6 s, `/vj/rider` 17, `/vj/height` 0.3, 0.8 and 0.1, then the Director);
4. compares each picture update, counts the held entries, projects the subjects, applies full pulses, tests the Ride eye against the blocks, and runs the reference once more with a float64 wake (noise floor);
5. writes `traces/<label>/report.json` and `traces/<label>.log`, prints the result, and exits with 1 when a check fails.

Both runs exited with 0. Run time of one run: about 23 s (four reference runs of 3 to 6.7 s, port 1.28 s for `main`; `seconds_reference`, `seconds_port` in `report.json`). Node v24.22.1.

## Done when

### Line 1. Position within 1 cm, aim and lens within 0.01 degree at each update (L1): PASS

"One command runs the camera port for 180 s at diagnostic seed 1 on the trace of `simulation-core` and compares position, aim and lens at each picture update with the Python `Director`: within 1 cm and 0.01 degree."

- Aim: the angle between the two view directions (aim minus eye). Lens: the difference of the horizontal field angle, `2 atan(18 / lens)`. Roll is compared too, in degrees. The view and the step must be equal at each update.
- The reference ran on the `simulation-core` trace: PASS (`trace_is_simulation_core`, the two SHA-256 values above).

| Run | Updates | Views or steps that differ | Largest eye | Largest aim | Largest lens | Largest roll | Updates over the limit |
|---|---|---|---|---|---|---|---|
| `main`, 30/s, 180 s | 5,400 | 0 | 2.38e-3 m | 3.37e-4 deg | 0 deg | 1.6e-15 deg | 0 |
| `rate-60`, 60/s, 180 s | 10,800 | 0 | 2.38e-3 m | 3.54e-4 deg | 0 deg | 1.6e-15 deg | 0 |
| `held`, 30/s, 90 s | 2,700 | 0 | 1.75e-3 m | 1.50e-4 deg | 0 deg | 3.1e-15 deg | 0 |

By view, `main` (`runs.main.agreement.views`):

| View | Updates | Eye | Aim |
|---|---|---|---|
| Night Exchange | 240 | 2.8e-14 m | 7.1e-15 deg |
| Ride | 673 | 3.8e-12 m | 4.5e-12 deg |
| Platform | 319 | 0 m | 0 deg |
| Street | 346 | 4.6e-14 m | 2.1e-14 deg |
| Skyline | 816 | 3.7e-12 m | 8.6e-14 deg |
| Orbit | 581 | 4.1e-12 m | 5.7e-15 deg |
| Approach | 1,380 | 4.5e-12 m | 1.3e-13 deg |
| Swarm | 357 | 2.4e-3 m | 3.4e-4 deg |
| Power grid | 688 | 3.5e-13 m | 4.4e-15 deg |

### Line 2. Each of the ten entries of `SHOTS` is held, and the subject of each view is inside the frame (L1): PASS, one warning

"The run holds each of the ten entries of `camera.py` `SHOTS` (Director, Orbit, Approach, Night Exchange, Ride, Street, Platform, Swarm, Skyline, Power grid), and the subject of each view is inside the frame, by a projection of its trace position. For the Swarm view the proof reports how much of the flock is inside the frame (its centre, its newest wake point, the share of its points); the bar "the centre of the flock is inside the frame" belongs to `swarm-flight`."

**Held entries: PASS.** With the contract defaults, `/vj/city_view` is 0: the Director chooses for all 5,400 updates, and in 180 s it chooses each of the nine views. The port makes the same 15 cuts as the Python `Director` (check "same cuts").

| Entry | Updates in `main` (of 5,400) | Updates in `held` (of 2,700) |
|---|---|---|
| Director (`city_view` 0) | 5,400 | 990 |
| Orbit | 581 | 200 |
| Approach | 1,380 | 270 |
| Night Exchange | 240 | 518 |
| Ride | 673 | 495 |
| Street | 346 | 180 |
| Platform | 319 | 180 |
| Swarm | 357 | 180 |
| Skyline | 816 | 497 |
| Power grid | 688 | 180 |

Order in `main`: Night Exchange > Ride > Platform > Street > Skyline > Orbit > Approach > Ride > Orbit > Approach > Swarm > Skyline > Power grid > Skyline > Power grid > Ride.

**Subjects.** The camera basis is the one of `to_track_quat("-Z", "Y")` and the roll about the view axis (`runtime.py:177-179`), the frame 1920 x 1080 on the 36 mm sensor fit to the width. "Reach" is the larger of the horizontal and vertical offset as a share of the half frame: 1 is the edge, `Infinity` is behind the camera. The subject is projected at the trace row that the Director reads (the step after `advance`). The subjects are a D3 decision (section "Subjects").

| View | Subject | Outside in `main` | Largest reach | Outside in `held` |
|---|---|---|---|---|
| Orbit | `stop:night_exchange` | 0 of 581 | 0.479 | 0 of 200 |
| Approach | `stop:night_exchange` | 0 of 1,380 | 0.492 | 0 of 270 |
| Night Exchange | `stop:night_exchange` | 0 of 240 | 0.720 | 0 of 518 |
| Ride | vehicle 0 (`vehicles.f64`) | 0 of 673 | 0.185 | 0 of 495 (vehicles 0 and 17) |
| Street | street point (-55, -13, 4.62) | 0 of 346 | 0.061 | 0 of 180 |
| Platform | `stop:night_exchange` | 0 of 319 | 0.221 | 0 of 180 |
| **Swarm** | **centre of flock 0** (`flock0.f64`) | **344 of 357** | **Infinity** | **180 of 180** |
| Skyline | `core:4,1`, centre of its box | 0 of 816 | 0.314 | 0 of 497 |
| Power grid | `stop:night_exchange` | 0 of 688 | 0.007 | 0 of 180 |

`rate-60` gives the same picture: Swarm 688 of 714 outside, all other views 0. Checks "the subject of each view but Swarm is inside the frame": PASS in `main`, `rate-60` and `held`.

**How much of the flock the Swarm view shows** (the report that the entry asks for; also in "Warnings"):

| Run | Centre of flock 0 outside | Newest wake point outside | Share of its 128 points inside: worst update | Share: average |
|---|---|---|---|---|
| `main` | 344 of 357 | 31 of 357 | 31.3 % | 43.1 % |
| `rate-60` | 688 of 714 | 57 of 714 | 31.3 % | 43.2 % |
| `held` | 180 of 180 | 101 of 180 | 24.2 % | 37.2 % |

**The Python `Director` does the same:**

- Time: from the first Swarm update. `main`: update 3,705, 123.500 s; `held`: update 361, 12.033 s. The Python poses put the same centres and newest wake points outside (check "port and Python Director put the same subjects outside the frame (Swarm included)": PASS in all three runs).
- Cause (L1 for the numbers, line `main flock 0` of the log and `runs.main.swarm_flock` of `report.json`; L3 for the rule): the swarm points of a flock sit on its wake at `head - order`, with `order = noise^1.38 x 93` (`fabric.py:90`, `fabric.py:221`): 0 to 92 wake steps behind the newest point, 37.0 on average. The wake of 100 steps is 300.9 m long on average in the Swarm updates, so the centre of the flock is about 110 m behind the newest point. The view puts the camera 54 ± 12 m behind the wake point 19 steps back, 32 ± 5 m above it, and aims 4 m in front of that point (`camera.py:54-61`). The depth of the flock centre along the view is -22.7 to 67.9 m: the centre is behind the camera or beside the frame. The camera flies inside the tail of the flock and looks at its front third.
- This is a rule of the generator, not of the port. This item is a port and changes no motion (the lead's decision of 2026-12-15, 23:44). The later item `swarm-flight` has the line "the Swarm view keeps the measured centre of the flock inside the frame".

### Line 3. A full pulse changes no focal length; the Ride camera is inside no block (L1): PASS

"A full pulse changes the focal length of no view (0 %), and the Ride camera is inside no block of the city section in 180 s."

**Full pulse.** The port runs `main` again with a full pulse every 5 s: `fabric.cue("signal", 1)` and the music peak `beat`, `bass` and `level` at 1 for 0.5 s (D3, section "Decisions"). It compares each update with the quiet run.

- 36 pulses. The pulses reach the state: the largest `shock` rises from 0.000 to 0.929, the largest `flash` from 0.258 to 0.732. No update shows another view.

| View | Pulses while held | Largest focal length change | Largest eye change |
|---|---|---|---|
| Night Exchange | 2 | 0 % | 0 m |
| Ride | 4 | 0 % | 0 m |
| Platform | 3 | 0 % | 0 m |
| Street | 2 | 0 % | 0 m |
| Skyline | 5 | 0 % | 0 m |
| Orbit | 5 | 0 % | 0 m |
| Approach | 9 | 0 % | 0 m |
| Swarm | 2 | 0 % | 2.1 km |
| Power grid | 4 | 0 % | 0 m |

The Swarm eye moves because the flock flies another route: `flash` adds to the flock energy (`fabric.py:287`), so the flock reaches its junctions at other times and draws other turns. The camera follows the flock; its lens stays 29 mm.

**Ride in the blocks.** Each Ride eye goes back to survey metres (`unproject`) and is tested against each of the 14,506 volumes of `section.json` of the accepted package (`project/city-package/artifacts/package/`), box `x ± width/2`, `y ± depth/2`, `bottom` to `top`.

| Run | Ride updates | Inside a volume | Nearest volume |
|---|---|---|---|
| `main` | 673 | 0 | 30.08 m, `bank:3,-1:0`, update 2,452 |
| `rate-60` | 1,352 | 0 | 30.08 m, `bank:3,-1:0`, update 4,906 |
| `held` | 495 | 0 | 12.37 m, `exchange:canopy`, update 901 |

The port and the Python poses differ by 3.8e-12 m at most in the Ride (line 1), so the Python `Director` gives the same counts.

### Line 4. The rows of `FEATURES.md` that name this item (L1)

| Row | Number | Source |
|---|---|---|
| Director: the automatic choice of the next view (`camera.py:133-142`) | 15 cuts in 180 s, each of the nine views chosen, the same order as the Python `Director` | `runs.main.held`, check "same cuts" |
| Steady lens: a pulse changes no focal length | 0 % in each of the nine views, 36 full pulses | `pulse.views` |
| Ride camera stays out of the blocks (`camera.py:112-119`) | 0 of 673 Ride updates inside one of 14,506 volumes; nearest 30.08 m | `runs.main.ride` |

## Noise floor (L1)

The port computes in float64. The Python `Director` reads the flock wake as NumPy float32 values, and NumPy 2 keeps float32 through `plane` and `project` (NEP 50; `camera.py:55-56`). The probe runs the reference once more with the wake as float64 (`--wake-float64`, a wrapper in the tool; `camera.py` is not changed):

| Compared | Largest eye | Largest aim |
|---|---|---|
| Port and reference, float32 wake (Swarm) | 2.38e-3 m | 3.37e-4 deg |
| Port and reference, float64 wake (all views) | 4.46e-12 m | 4.49e-12 deg |
| Swarm only, float64 wake | 6.43e-13 m | |

So the float32 wake is the full cause of the Swarm difference. Without it, the noise floor is 4.5e-12 m: 1 ulp differences of `sin`, `cos`, `atan2` and `exp` between Node and Python (`simulation-core/proof/PROOF.md`, "Noise floor"). The limit of 1 cm is 4.2 times the Swarm difference and 2 x 10^9 times the float64 floor. No limit was changed. The port keeps float64 (D1: it is nearer to the exact values; the difference is under the bar).

## Two runs give the same bytes (L1)

`cmp` finds no difference between run-1 and run-2 for each `poses.json` (port and reference, three runs each) and for `vehicles.f64`, `flocks.f64` and `flock0.f64`. The two `report.json` files differ only in `date`, `label` and the run times (`diff` after `jq 'del(.date, .label, .runs[].seconds_reference, .runs[].seconds_port)'` is empty). `run-1.log` and `run-2.log` differ only in line 1 (the label).

| File | SHA-256 |
|---|---|
| `port-main/poses.json` | `0473c3d7fe3623659e48d09b8635c7e2c0c0b6973d86607fc151412ba3996a9c` |
| `reference-main/poses.json` | `c5b5dfa10787722a2d808769367062e095404f11147eb5457704f911ca0b0d81` |
| `port-rate-60/poses.json` | `3346ebc776bb05db99f04b4d29215f8ace29958a60bb6c1f9ca524fd9c0f1737` |
| `reference-rate-60/poses.json` | `19a63a05b6c8a501b11d278d958dfdd7fc72479ba027d3e9cf9e59c5ad9062d8` |
| `port-held/poses.json` | `b7ee773efd79df9c29bba56827d94d35de766356a967033ca19a3ca9ec6374ec` |
| `reference-held/poses.json` | `2c0aff04f5e86bb20680d2019ab549efdc52663513fcb0f008f66848ea9ffd19` |
| `sim/director.js` | `509de981be13f95fd86978e2226d632796337fb517c980ca9b29f58f2738bf91` |
| `sim/survey.js` | `d7eefaa8fe16041776f4f63c4fb7782db22f634196375340e5b6d2bfe2ff2012` |
| `tools/director_check.mjs` | `e4b62f169e4e2c497062544fbd9f9f22d76c3c1fdb7dfdc5ae22e24bec206b9f` |
| `tools/director_reference.py` | `b6e0255f9d5e213aaff5d686324a9b1ba146bd24e6a3a4c490f7d1f4d69c7caa` |
| `tools/director_held.json` | `3b46eaf02eeabcb837787488dec73ff648da1b0872d41402018ba861d315a1d4` |

## Output of the two runs

`traces/run-1.log` (run-2 is the same except the label on line 1; the agreement lines by view are in the tables above):

```
director run-1: seed 1, 180 s, report three/scenes/synth_borg/project/director/traces/run-1/report.json
main     30/s, 180 s, 5400 updates: largest eye 2.383e-3 m, aim 3.366e-4 deg, lens 0.000e+0 deg, roll 1.590e-15 deg; views differ 0, updates over the limit 0, first null
rate-60  60/s, 180 s, 10800 updates: largest eye 2.383e-3 m, aim 3.535e-4 deg, lens 0.000e+0 deg, roll 1.590e-15 deg; views differ 0, updates over the limit 0, first null
held     30/s, 90 s, 2700 updates: largest eye 1.747e-3 m, aim 1.504e-4 deg, lens 0.000e+0 deg, roll 3.081e-15 deg; views differ 0, updates over the limit 0, first null
trace    reference vehicles.f64 13d488076e8efab4ddf9ec1a1062b1974af083c3d192a155c1df226ca1d2e93a, flocks.f64 be27db05e877f5e8a86a2ffe4b16483fb99699e123cd7b4e25c0d6a94043e03c: same as simulation-core true
held     main: Director 5400, Orbit 581, Approach 1380, Night Exchange 240, Ride 673, Street 346, Platform 319, Swarm 357, Skyline 816, Power grid 688; 15 cuts
WARNING  main: Swarm, centre of flock 0 outside in 344 of 357, newest wake point outside in 31 of 357, share of its points inside 31.3 % at the worst update and 43.1 % on average (owner: swarm-flight)
         main Python Director: Swarm 344/357 outside, first at update 3705 (123.500 s)
         main flock 0: wake steps behind the newest point 0 to 92, mean 37.0; wake of 100 steps 300.9 m on average; depth of the flock centre in the view -22.7 to 67.9 m
WARNING  rate-60: Swarm, centre of flock 0 outside in 688 of 714, newest wake point outside in 57 of 714, share of its points inside 31.3 % at the worst update and 43.2 % on average (owner: swarm-flight)
         rate-60 Python Director: Swarm 688/714 outside, first at update 7405 (123.417 s)
WARNING  held: Swarm, centre of flock 0 outside in 180 of 180, newest wake point outside in 101 of 180, share of its points inside 24.2 % at the worst update and 37.2 % on average (owner: swarm-flight)
         held Python Director: Swarm 180/180 outside, first at update 361 (12.033 s)
pulse    36 full pulses (cue signal 1, beat, bass, level 1 for 0.5 s); shock 0.000 -> 0.929, flash 0.258 -> 0.732; updates with another view 0; largest eye change 2.114e+3 m
ride     main: 673 Ride updates against 14506 section volumes: inside 0, first null; nearest 30.082 m (bank:3,-1:0, update 2452)
ride     rate-60: 1352 Ride updates against 14506 section volumes: inside 0, first null; nearest 30.082 m (bank:3,-1:0, update 4906)
ride     held: 495 Ride updates against 14506 section volumes: inside 0, first null; nearest 12.366 m (exchange:canopy, update 901)
noise    port against the reference with a float64 wake: largest eye 4.456e-12 m, aim 4.494e-12 deg; Swarm eye 6.431e-13 m (float32 wake: 2.383e-3 m)
PASS  main: same view and step, eye within 0.01 m, aim, lens and roll within 0.01 deg at each update
PASS  main: the reference ran on the simulation-core trace (SHA-256 of vehicles.f64, flocks.f64)
PASS  rate-60: same view and step, eye within 0.01 m, aim, lens and roll within 0.01 deg at each update
PASS  held: same view and step, eye within 0.01 m, aim, lens and roll within 0.01 deg at each update
PASS  main: each of the ten entries of SHOTS is held (Director: updates with city_view 0)
PASS  main: the Director makes the same cuts as the Python Director
PASS  main: the subject of each view but Swarm is inside the frame at each update
PASS  main: port and Python Director put the same subjects outside the frame (Swarm included)
PASS  rate-60: the subject of each view but Swarm is inside the frame at each update
PASS  rate-60: port and Python Director put the same subjects outside the frame (Swarm included)
PASS  held: the subject of each view but Swarm is inside the frame at each update
PASS  held: port and Python Director put the same subjects outside the frame (Swarm included)
PASS  a full pulse changes the focal length of no view (0 %)
PASS  main: the Ride camera is inside no block of the city section
PASS  rate-60: the Ride camera is inside no block of the city section
PASS  held: the Ride camera is inside no block of the city section
```

The full log, with the lines by view and the subject lines, is `traces/run-1.log`.

## The record form

`poses.json` has the form of `tools/approach_path.py`: `format`, `made_by`, `rule`, `frozen` (seed, controls, input changes, rate, seconds, Director time at start, time scale), `frames`, `sources` (SHA-256 of the source files), `columns` and `rows`, JSON with sorted keys. One row for each picture update: `time, step, view, eye_x, eye_y, eye_z, aim_x, aim_y, aim_z, lens, roll`, eye and aim in 64-bit world metres (planet centre (0, 0, -16000)), lens in mm, roll in rad. The columns `q` and `height` of the Approach path are not here, because only the Approach has them; `view` (index into `SHOTS`) and `step` (the trace row) are new, because the views need them. Added keys: `shots` and, in the reference, `trace` (SHA-256 of the trace files).

## Port rules that keep the Python order (L3)

| Python | Port |
|---|---|
| `Random(seed ^ 11209)` (`camera.py:75`) | `new PyRandom((seed ^ 11209) >>> 0)`; `uniform(7, 12)` at a mode change (`camera.py:132`), then `choice` and `uniform(6, 12)` at a cut (`camera.py:140-141`), in this order |
| `[i for i in (1,3,4,4,5,7,8,9) if i != old]` (`camera.py:140`) | the same list in the same order, 4 twice |
| the cut rules in order: after Orbit, Platform, Ride after Night Exchange, Swarm on `tear > .38`, then random (`camera.py:136-140`) | the same `if` chain; the rider of the cut rule is always vehicle 0, the Ride follows `/vj/rider` |
| `ceil(dt * 90)` spring steps; all of `velocity` before all of `rig` (`camera.py:107-111`) | the same; `omega**2 * (desired - rig) - 1.92 * omega * velocity`, `force * dt / steps` as written |
| `round(x / 240)` half to even, `copysign` (`camera.py:113-118`) | `sim/python.js` `round`, a `copysign` with the sign of -0 |
| `math.hypot` (`camera.py:43`, `layout.py:16`) | `sim/python.js` `hypot` (the CPython algorithm) |
| `math.radians(x)`: `x * (pi / 180)` | `x * (Math.PI / 180)` |
| `max(core.top)` over `towers()` keeps the first of equal tops (`camera.py:62`) | `cityMarks`: the first `core:` volume of the section with the largest top; the largest top 3,540.62 m is unique |

## What was built

| File | Content |
|---|---|
| `three/scenes/synth_borg/sim/survey.js` | `plane`, `survey` (scalar paths of `layout.py`), `project`, `unproject` (`fabric.py:24-33`) |
| `three/scenes/synth_borg/sim/director.js` | `SHOTS`, `ease`, `descent`, the held views, `Director` (`frame`, `follow`), `cityMarks(section)` |
| `three/scenes/synth_borg/tools/director_reference.py` | the reference writer, with the probe `--wake-float64` |
| `three/scenes/synth_borg/tools/director_check.mjs` | the one command |
| `three/scenes/synth_borg/tools/director_held.json` | the frozen inputs of the held-view run |

No file outside `three/scenes/synth_borg/` changed. No accepted file of `sim/` and no scene file changed. `sim/director.js` and `sim/survey.js` import only `sim/` modules and use no Node API (L3: no `node:` import, no `process`, no `require`).

What the port reads from the simulation, all through what `sim/fabric.js` gives to a caller: `fabric.traffic.vehicles[k]` (`id`, `x`, `y`, `h`, `heading`, `bank`, `pitch`, `speed`, `acceleration`, `length`, `load`, `capacity`, `mass_kg`, `destination`, `state`), `fabric.traffic.stops`, `fabric.wake`, `fabric.head` and `fabric.tear`. No hook was needed. From the package it reads two volumes of `section.json`: `core:4,1` (the highest tower) and `roof:0,0:0` (the roof of the Exchange ward). The Python `Director` reads them from `towers()` and `wards()[EXCHANGE].lid`; the Skyline, Power grid and Night Exchange poses, which use them, agree within 3.7e-12 m (line 1, L1).

## Decisions

| Decision | Kind | Evidence |
|---|---|---|
| The Director reads the simulation state after the step, as Python does, not the interpolated picture positions. | D1 | Line 1 needs the Python poses; the interpolated positions would differ by up to one step. The subject projected at the picture row (one step earlier) gives the same counts: 0 outside, except Swarm 345 of 357 (`picture_outside` in `report.json`). |
| The port keeps float64 for the wake, not the float32 of NumPy. | D1 | Noise floor section: 2.38e-3 m with float32 in Python, 6.4e-13 m when Python reads float64. |
| A full pulse is `cue("signal", 1)` with `beat`, `bass` and `level` at 1 for 0.5 s, every 5 s. | D3 | The old plan item 7 tested "the exact same pose at quiet and peak signal" (`git show 3a80cbe4:PLAN.md`, line 20). Test that can remove it: the user names another pulse; the command changes `PEAK` and `PULSE_EVERY`. |
| The "Director" entry is held when `/vj/city_view` is 0 (it is a mode, not a pose; `Director.which` is never 0). | D3 | `camera.py:123-142`. Test that can remove it: the reviewer's reading of the line. |
| The comparison runs at 30 updates each second (the line), and also at 60 and on held inputs. | D1 | The show calls `advance` with the real frame time (`runtime.py:298`); the 60 run and the held run test the paths that 30 at the defaults does not use (`mode` changes, the height glide, another rider). |

## Subjects (D3)

The code of a view names its subject only for Ride (the vehicle) and Swarm (flock 0). For the other views this proof selects the place that the view is built around. Test that can remove it: the item `subject-choice`, which scores subjects from the scene state.

| View | Subject | Why |
|---|---|---|
| Orbit, Approach, Power grid | `stop:night_exchange` (120, -26, 78) | The Approach ends at Night Exchange (`camera.py:26`); Orbit and Power grid look at the city centre (`camera.py:36`, `camera.py:70`) |
| Night Exchange, Platform | `stop:night_exchange` | The views are built from the terminal and the platform of this stop (`camera.py:40-47`, `camera.py:52`) |
| Ride | the vehicle of `/vj/rider` at its trace row | `camera.py:145` |
| Swarm | the centre of flock 0: the mean of its 128 swarm points | FEATURES row "View Swarm: follows the centre of one flock" |
| Skyline | the box centre of `core:4,1` | "around the highest tower" (`camera.py:62-69`) |
| Street | the street point (-55, -13, 4.62) | The view has no entity in its code; this is its aim without the sway (`camera.py:50`) |

## Open points and assumptions

| Assumption | Test that can remove it |
|---|---|
| The page shows the vehicles one step after the simulation (`vehiclePositions`, `simulation-core`), but the camera reads the step state, as in Blender. At 30 updates each second the Ride car is drawn one step behind the state that the camera follows. The subject counts are the same for the picture row (Decisions). | The item that joins the camera to the scene (`views`): the Ride recording shows the car still in the frame. |
| `Display.frame` uses `self.director.name` for the page (`runtime.py:290`); the port gives `director.name` and `director.which`. | A caller in the Three.js scene. |
| The run uses frame times of 1/30 s and 1/60 s only. The show uses the real frame time, limited to 0.12 s; the Ride spring then makes up to 11 sub-steps. | A run with frame times from a recorded show, compared with the Python `Director` that gets the same times. |
| `sim/director.js` has not run in a browser. | The item that joins the camera to the scene. |
| The test of the blocks uses the section volumes as boxes in survey metres; Python `section.py` uses the same boxes (`Volume.bounds`, `section.py:26-29`). | none needed; the box rule is the same. |

## Warnings

- Swarm view, owner `swarm-flight` (the entry's second line): the centre of flock 0 is outside the frame in 344 of 357 Swarm updates of `main` (688 of 714 in `rate-60`, 180 of 180 in `held`); the newest wake point is outside in 31 of 357 (57 of 714, 101 of 180); 31.3 % of the 128 points of the flock are inside at the worst update and 43.1 % on average (31.3 % and 43.2 %; 24.2 % and 37.2 %). The Python `Director` gives the same counts. Cause: the camera flies inside the tail of the flock (`camera.py:54-61`, `fabric.py:90`, `fabric.py:221`; section "Line 2"). Source: `WARNING` lines of `traces/run-1.log`, `warnings` of `report.json`.
- No price in milliseconds is measured for the camera: the brief of this item asks for no timing number, and no budget of the camera exists. One number for scale (L2, Node, machine load not recorded): the port runs 180 s of simulation and camera at 30 updates each second in 1.28 s, 0.24 ms for each update, simulation included.
