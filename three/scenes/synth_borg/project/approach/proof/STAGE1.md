# Approach, stage 1: the frozen path and the measurements on the package (2026-12-15, pane borg-approach)

Brief: `briefs/borg-approach.md`. Item: `approach` in `TODO.md`. No Blender, no GPU job.
Evidence levels: **L1** is a number that a command in this file prints or writes. **L3** is a statement from the code, with its file and line. Decisions: **D1** decided by information, **D3** assumed and listed in the last section.

## Commands

```sh
.venv/bin/python three/scenes/synth_borg/tools/approach_path.py --out three/scenes/synth_borg/project/approach/traces/path-run-1.json
.venv/bin/python three/scenes/synth_borg/tools/approach_measure.py --path three/scenes/synth_borg/project/approach/traces/path-run-1.json --label run-1
.venv/bin/python three/scenes/synth_borg/tools/approach_targets.py    # tiles for the shot-reviewer, the list of lacks
```

Two runs of each command, in two processes with `PYTHONHASHSEED` 1 and 2, give the same bytes (L1, `cmp` of each pair; sums in `traces/shasum.txt`):

| File | SHA-256 |
|---|---|
| `traces/path-run-{1,2}.json` | `35bb4c71…6a4c22` |
| `traces/run-{1,2}-flux.json` | `40621f11…41ed` |
| `traces/run-{1,2}-track.json` | `6e1ad5bf…8720` |
| `traces/run-{1,2}-switch.json` | `3eba5be9…b3e2` |

The printed tables are in `traces/run-1.log` and `traces/run-2.log` (same bytes). The measure run takes 18 s.

## 1. The path

The Approach is the shot `Approach` of the camera generator: `camera.descent(q, t)` (`blender/scenes/synth_borg/camera.py:20-29`, L3). The Director plays it after Orbit for 23 s with `q = 1 - ease(age / 23)` (`camera.py:138`, `141`, `149-150`, L3). Its end aims at Night Exchange (`home = project(120, -83, 143)`, `camera.py:26`).

`tools/approach_path.py` writes `traces/path-run-1.json`:
- 2761 picture updates at 60 each second, 46 s: down in 23 s, then back in 23 s (L1).
- Each row: time, q, height, eye (x, y, z) and aim (x, y, z) in 64-bit world metres (Python float text, exact), lens in mm, roll in rad.
- Frozen inputs in the file: seed 1979 (`manifest.seed`), every control default of `controls.json` of the package, rate 60, length 23 s, Director time at start 0, time scale 1.0 (`.45 + 2.2 * cam_speed` at the default 0.25, `camera.py:122`), and the SHA-256 of `camera.py`, `fabric.py` and `controls.json`.

| Update | Time s | Height m (L1) |
|---|---|---|
| 0 | 0.0 | 32 354 |
| 201 | 3.35 | 22 509 |
| 402 | 6.70 | 8 848 |
| 570 | 9.50 | 3 061 |
| 726 | 12.10 | 1 086 |
| 1380 | 23.00 | 71 (lowest; eye about 460 m west of the Exchange) |
| 2760 | 46.00 | 32 354 |

## 2. Light flux of each district at each detail level

District = one patch of the package (10 x 10 cells, 600 patches, the window of `neighbourhood.district`, `neighbourhood.py:18-32`). Flux = emitting area x radiance of the key, the rule of `lights/emission.bin` (PACKAGE.md 6.5), reduced to one number by the luminance weights of linear Rec. 709 (D3). Trace: `traces/run-1-flux.json` (every district, RGB and luminance at each level, the ratios).

Levels in each district:
- `fine`, `coarse`, `planet`: the cell sums of `lights/emission.bin`.
- `local`: the static batches have no rows in the emission table. The command sums them by the same rule from their batch files (polygon area by Newell's rule).
- `far`: the sum of `far/orbital.bin` over the pixels whose nearest cell is in the district (the footprint rule of `city_package.footprints`). Its unit is not the unit of the other levels, so it is compared as a share of its total.

Totals (L1): fine 4.513e9, coarse 4.399e9, planet 2.962e9, local 1.190e9. Coarse / fine over the whole Planet: 0.975.

| Pair (bar 5 %) | Districts | Over the bar (L1) | p05 | Median | p95 |
|---|---|---|---|---|---|
| coarse / fine | 600 | 435 | 0.783 | 0.974 | 1.291 |
| what the scene shows: (planet + coarse + local) / (planet + fine + local) | 600 | 321 | 0.858 | 0.984 | 1.148 |
| far share / (planet + coarse + local) share | 600 | 565 | 0.421 | 0.826 | 2.581 |

Extremes of coarse / fine (L1): `patch.zenith.7.1` 0.603, `patch.zenith.3.8` 0.682, `patch.south.8.9` 0.685; `patch.zenith.4.3` 1.906, `patch.zenith.3.4` 1.938, `patch.zenith.6.4` 2.769. The one district that switches on the path, `patch.zenith.3.3`: coarse / fine 1.617, what the scene shows 1.061, far share 0.521.

By level, family of ID and kind (L1, luminance):

| Level | Windows | Lamps |
|---|---|---|
| fine | precinct 2.388e9, soffit 1.381e9, streetside 6.26e8, headland 6.86e7, headland-plot 4.71e7 | 2.39e6 in all (batch 7.9e5, headland-plot 7.1e5, soffit 3.6e5, streetside 2.8e5, headland 2.5e5) |
| coarse | precinct 4.399e9 | 0 |
| planet | batch 7.02e8, district 1.168e9, surface 1.071e9, terrace 1.8e7 | 2.6e6 |

Same precinct parcel, windows only, coarse / fine (L1): 284 577 parcels in both levels, none in one level only, 268 321 over the bar, p05 1.043, median 2.082, p95 5.334.

Two errors of opposite sign cancel on the total and not in each district. Causes in the generator (L3):

1. **Coarse parcels emit about two times the fine parcels.** `midrise.build` gives every parcel 5 quads with no material list (`midrise.py:66`: `GlobeBatch(..., None, None, districts)`), so all 5 quads, the roof included, take the key `mass` (`neighbourhood.py:48-49`, weight 0.41, `beacons.py:65`). The fine parcel `precinct.build` gives 4 `iron`, 8 `industrial` (0.24), 8 walls of `("industrial", "tower", "panel")[style]` (`panel` does not emit), 8 `hull` when tall and 4 roof quads that do not emit (`precinct.py:275-278`). The shapes differ too: 4 fitted corners against the chamfered rings of `precinct._model` (`midrise.py:12-33`).
2. **Fine districts hold families that the coarse level has not.** `neighbourhood.district` joins `precinct`, `streetside` and `headland` (`neighbourhood.py:19`); `midrise.build` has only the precinct parcels (`midrise.py:34-66`). Soffit, streetside and headland carry 2.12e9 of the 4.51e9 fine flux.
3. **The coarse level has no lamps.** `midrise.py:66` makes no lamp polygon; the fine lamps (`precinct.py:283-298`, `streetside.py:33-35`, `headland.py:9`) have no coarse form. In the windows-and-lamps sum this is small (0.05 %). In the scene it is all the flux: see section 5, lack 3.
4. **The far lights are not the filtered sum of the geometry.** `beacons.collect` takes from a coarse batch only every fifth polygon, the roof (`beacons.py:72`); it scales each lamp colour to a peak of 1 (`beacons.py:64`); it caps the gain of a polygon at 1.14 (`beacons.py:78-79`); then it divides by the local peak (`beacons.py:97`), multiplies by an exposure of the supply network (`beacons.py:90-99`) and compresses (`expose`, `beacons.py:45-47`, `101`). None of these steps keeps flux.
5. **The far lights add to the geometry; they do not replace it.** `district_light` adds the far image to the shells above 3280 m (`materials.py:241-243`, `257`), and `orbit_light` blends ground and street into it above 8310 m (`materials.py:455-463`). So in Blender the flux grows with height in the fade band.

No factor in the reader hides any of these: the reader sums the package data as it is.

## 3. Screen track of `landmark:exchange`

Point: the centre of the bounding box of batch `local/Exchange` (ID table entry 0, `landmark:exchange`), world (120.153, -114.847, 157.473) (D3). Camera: `(aim - eye).to_track_quat('-Z', 'Y')` and the roll about the view axis (`runtime.py:177-179`, L3); 1920 x 1080; focal length in px = lens / 36 x 1920. Projection in 64-bit floats. Trace: `traces/run-1-track.json` (u, v and depth of each update, the step of each pair).

| Measure (L1) | Value |
|---|---|
| Updates in the frame | 2761 of 2761 |
| Steps over 2 px | 0 |
| Largest step | 1.131 px, update 430 to 431 (7.18 s, 7483 m) |
| Screen area of the track | u 960.8 .. 1056.1, v 275.7 .. 543.6 |
| Nearest depth | 465 m |

The path meets the bar of 2 px. This holds for the path data only: the frame of the scene (`frame.js`) and its jitter are stage 2.

## 4. Where each pair of detail levels switches on the path

Rules of the scene (L3): fine within 2210 m of the coarse box, kept to 2370 m, 16 nearest (`stream.js:8`, `69`); coarse while over the horizon, 420 nearest (`stream.js:61`, `scene.js:21`); a new plan after 80 m of travel (`stream.js` `tick`); planet batches by the horizon rule (`scene.js:251-257`). The measure takes loads as instant (no Worker time) (D3). The Blender height fades are listed too: the scene has none of them (`look.js`). Trace: `traces/run-1-switch.json` (each event: update, time, height, key, distance; the shown counts of each update).

| Pair (L1) | Events | First s | Last s | Height m | Distance m |
|---|---|---|---|---|---|
| coarse -> fine | 2 | 9.50 | 34.65 | 1 465 .. 3 061 | 2 181 .. 2 206 |
| fine -> coarse | 2 | 12.10 | 36.83 | 1 086 .. 3 492 | 2 388 .. 2 404 |
| coarse over the horizon | 614 | 0.00 | 45.48 | 145 .. 32 354 | |
| coarse under the horizon | 285 | 0.55 | 22.20 | 72 .. 32 011 | |
| planet over the horizon | 741 | 0.00 | 45.05 | 83 .. 32 354 | |
| planet under the horizon | 304 | 0.97 | 20.70 | 83 .. 31 320 | |
| Blender: far lights on shells, 3280 m | 2 | 9.33 | 36.68 | 3 269 / 3 291 | |
| Blender: far lights on shells full, 11 092 m | 2 | 6.02 | 40.00 | 11 083 / 11 142 | |
| Blender: ground and street to far lights, 8310 m | 2 | 6.88 | 39.13 | 8 310 / 8 358 | |
| Blender: ground and street all far lights, 22 510 m | 2 | 3.35 | 42.67 | 22 509 / 22 586 | |

Findings (L1):
- Only one district, `patch.zenith.3.3`, takes its fine form on the path: on at 9.50 s (3061 m), off at 12.10 s, on again at 34.65 s, off at 36.83 s. The 4 districts round the Exchange (`patch.zenith.4.4`, `5.4`, `4.5`, `5.5`) have no fine and no coarse form: the local batches cover them. At the lowest point the nearest coarse box is 2904 m away. So the fine level is not a part of the Approach below 1086 m.
- At this one switch the windows-and-lamps flux of what the scene shows changes by 6.1 % (bar 5 %), cause 1 and 2 of section 2.
- The coarse slots do not fill: at most 329 coarse forms show (420 slots), 333 districts are over the horizon at 32 354 m.
- Coarse and planet batches leave under the horizon down to 72 m and 83 m: these switches are at the horizon and not in view if the margin (`ROOF` 0.16 rad, `horizon` + 0.06) holds. Stage 2 must check it with frames.

## 5. What the scene lacks for the Approach

Sources: the first look (`first-look-round1.md`: no lights at orbit, a ragged limb, no atmosphere), the targets of the user for orbit and high flight (`moodboard/direction-1.md`: `mood-09`; `mood-03`, `mood-04`, `film-01`, `film-04`, `coruscant-01`, `blender-c`), compared by the `shot-reviewer` with the frozen rubric `rubric-stage1-targets.md` against the frames `orbit` and `high` (verdict: `traces/targets-round-1.json`), and the code of the scene. The scene reads today `manifest.json`, `materials.json`, the moon of `lights/fixtures.json` and the maps `alloy`, `paving`, `plates` (`scene.js:110-131`, `look.js:11`, L3).

| # | Lack | What the targets show (shot-reviewer) | Package data that feeds it | Owner in `TODO.md` |
|---|---|---|---|---|
| 1 | No city light from orbit and from high flight. Lamp polygons are below one pixel at 19 km (kit-scene HANDOVER). | `mood-09`: 30 to 35 warm copper hubs with spokes over about 60 % of the disc. `film-01`: thousands of warm points over 30 to 40 % of the city. | `far/orbital.bin` (2048 x 1024, the rule of `beacons.collect`); the Blender terms `district_light` and `orbit_light` (`materials.py:236-258`, `455-463`). Not read by the scene. | No item names the far lights. Nearest: `materials` (the terms are in the shell, ground and street materials); price in `effect-prices` (many lights). The lead decides. |
| 2 | Far lights do not keep flux (section 2, cause 4 and 5). | | `far/orbital.bin`, `lights/emission.bin` | `approach` (Done when: flux within 5 %). A fix is in `beacons.py`, a generator file. |
| 3 | Windows do not emit. The shell material has no emission (`look.js:54-63`); only lamp keys emit (`look.js:67-70`). So in the scene the coarse level emits nothing, and the switch coarse -> fine adds all lamp light at once. | `film-04`: window grids. `blender-c`: 300 to 500 window points in 7 colours. `coruscant-01`: window dashes. | `maps/windows`, `maps/rooms`, `maps/lens`; the window weights of the keys `tower`, `industrial`, `mass` (`lights/emission.bin` radiance); the `mass` graph (`materials.py:477-489`). | `materials` (rooms behind the windows). |
| 4 | One cold light colour; few lights at high flight (15 to 20 dots at 3750 m). | `mood-03`: 5 colours. `blender-c`: 7 colours, neon strips. `coruscant-01`: amber street grid. | `lights/runs.bin` (344 lamp runs), `lights/posts.bin` (7780 lamp posts), the lamp sockets in the fine and Landings batches with the socket table (`manifest.lights.sockets`), `lights/fixtures.json` (fixed and runtime lights), the lamp colours of `materials.json` (`lamp`). The scene uses only the lamp colours on lamp polygons. | `effect-prices` (many lights); vehicle lamps: `moving-parts`. |
| 5 | Ragged limb, no clean edge. | `mood-09`: clean round limb, bright blue-white soft rim. | `manifest.bodies.Limb` (radius 20 820 m, grid 384, material `limb`, `materials.py:513`); `Relay` and `Ember`. The scene draws no body (`scene.js`, L3). | No item names the bodies. Nearest: `planet-scale` (stable pictures from 0.18 m to 180 km). |
| 6 | No atmosphere: no haze, no sky band, no depth fade. | `mood-09`: blue-white limb haze, cloud bands. `film-01`, `coruscant-01`: haze bands, warm low haze. `blender-c`: purple sky glow. | The Blender rule `atmosphere` (`materials.py:219-234`, its inputs `band(1)`: fog, front, space) and the sky `sky` (`materials.py:624-640`); `maps/cloud`; `manifest.bodies.Limb`. No recipe of the atmosphere is in `materials.json`. | `effect-prices` (atmosphere). BRIEF.md 4: "one atmosphere from orbit to street". |
| 7 | No glow on the ground, no bounce light. The ground is a plain shell. | `film-01`: haze glows over the lights. `coruscant-01`: orange glow at street level. | `maps/service`, `maps/plates`, `maps/relief`, `maps/network` (`city_ground`, `materials.py:428-446`); `far/bounce.bin` (2304 x 1536, `irradiance.solve`). | `materials` (ground recipe); bounce: `effect-prices` (ambient light). |
| 8 | No bloom. | All targets but `mood-04` (daylight). | none (a post effect) | `effect-prices` (lens). |
| 9 | Forms do not read at 3750 m: the high frame looks like a close hull of slabs. | `blender-c`, `mood-03`: towers, canyons, domes. | the batches as they are; the pose `high` of `frame.js` is not a pose of the path. | Stage 2 of `approach`: frames on the path, not on the pose `high`. |

## Assumptions (D3)

| Assumption | Test that can remove it |
|---|---|
| The way back is the down rule mirrored, `q = ease(age / 23)`. The generator has no way back. | The user's word, or a rule in `camera.py`. |
| The Director time is 0 at the start of the shot (it moves only the roll, `.043 sin(.12 t)(1 - q)`). | The user's word. |
| One number for the flux of an RGB sum: luminance with the Rec. 709 weights. | The per-channel sums are in `run-1-flux.json`; a check per channel gives the same count over the bar or not. |
| The track point of `landmark:exchange` is the centre of the bounding box of `local/Exchange`. | Another point (the area-weighted centre of its polygons) changes the largest step by less than the bar, or not. |
| The far level compares by share, because `orbital.bin` has no flux unit. | A far-light rule that keeps flux in m² x radiance. |
| Loads are instant in the switch measure. | Stage 2: the scene's own stream with the Worker, on the path. |
