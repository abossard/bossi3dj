# Proof of item far-lights, round 2

Panes `borg-far`: first (to 01:42), second (01:44 to 04:04), third (from 04:05) on 2026-12-16. State of the earlier panes: [HANDOVER.md](HANDOVER.md). Round 1 was rejected: [review-1.md](review-1.md). This proof is on runs 9 and 10. Runs 5 and 6 (round 1) and 7 and 8 (round 2 before the lead's line of 06:40) stay in `artifacts/`.

## The bar (TODO.md, entry `far-lights`, copied)

- Done when: the ground, the planet batches and the coarse batches show the far light of `far/orbital.bin` and the district light as TSL graphs made from `materials.py:236-259` and `materials.py:455-463`, and the street shows its glow from a distance (`materials.py:591-608`).
- Done when: one command renders 30 heights from 30 km to 2 km with frozen inputs. At each height the lit pixels of the frame, projected to Planet directions, agree with the orbital image: correlation 0.8 or more. The frame at 19 km holds 200 or more separate light spots. The first look had none.
- Done when: the amber trunk keeps its place: its centre line in the frames of the 30 heights, projected to the Planet, moves by less than 50 m.
- Done when: for the map `night_blocks`, which no material of the old city reads, the proof gives frames with and without a graph that reads it, at the same poses from orbit to roof height, and their visual rating. The rating decides if the graph stays or the package drops the map.
- Done when: the proof reports the scene GPU time with this part off and on: median and 95th percentile of 600 frames, with the machine load.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- Changed by the lead, 01:10: one view weight g(view angle), four conditions (section "View weight g").
- Changed by the lead, 01:52: `night=1` is the default; the trunk line is measured from 30 km down to the first fine patch in view; the numbers of all 30 heights stay in the proof.
- Changed by the lead, 04:05: (a) correlation and trunk on the linear light of the frame, with the noise floor and the tone-mapped numbers as a second table; (b) the street glow takes its factors from the Blender source; (c) `DISTRICT` gets a source.
- Changed by the lead, 05:36: the correlation for the whole frame and without the Night Exchange cluster (a mask the proof defines), and at a second place away from Night Exchange at 3 heights; the lit mask in linear light.
- Changed by the lead, 06:40: the correlation line is measured on the far light before the four look parts that change brightness and not place (gain of A, district light, `night_blocks`, view weight g), at each height where w at the nadir is 0.5 or more: whole frame, without the cluster, and at the second place, each 0.8 or more. The full look is a second table. Heights with w at the nadir under 0.5 go to the warning for `approach` and `city-package`. The trunk line stays on the full look.

## Answers to review-1

| Finding | Change | Where | Number (run 9) |
|---|---|---|---|
| 1: street glow counted `city_glow` twice and took `look.emission` | The glow is added after `x look.emission`, with `x (1 - w)`; its control factors are only those of `materials.py:608` | `look.js:66-70` | glow against `glow=0`: 155 pixels over 0.01 at street, 27 at roof |
| 2: mipmaps on the distance field `guide` | No mipmaps, linear filter: a mean of distances is no distance | `far.js:128-131` | street: 155 pixels over 0.01 (run 5: 127), largest 0.0516 (run 5: 0.0443) |
| 3: probe ceiling under tall towers | Ceiling 16 000 + 4 400 m: over the tallest city vertex (4 022 m, review-1) and under the Limb (manifest.json `bodies`, radius 20 820 m) | `tools/far_lights_page.mjs:107-109` (lead, mail 328) | |
| 4: correlation carried by the Night Exchange cluster | Measures of 05:36 and 06:40 (section "Line 2") | `tools/far_lights.py` | smallest 0.8612 without the cluster |
| 5: lines out of the exit status | `switch`, `features`, `night`, `control_far_off` are lines of `far_lights.json` and in the exit status; `far_lights_switch.py` exits 1 on an empty directory; negative controls in `tools/far_lights_negative.py` | `tools/far_lights.py` `gates`, `tools/far_lights_switch.py` | `traces/negative-2.json` (on run 9): the clean copy exits 0; the swapped switch fails only `switch`, the zero glow and district case fails only `features`; both exit 1 (`traces/negative-1.json`: the same on run 7) |
| 6: descent sentence | Corrected (section "Output of two runs") | | |
| 6: amber gain on cold windows | The gain adds amber light of GAIN x (A - 0.015) x the luminance of the light: the same luminance factor for every tint | `far.js` `gainAt` | trunk 36.92 m |
| 6: which run the rating used | Round 2 of the rating used run 3 (section "Line 4") | | |

## The one command

```sh
.venv/bin/python three/scenes/synth_borg/tools/far_lights.py --out three/scenes/synth_borg/project/far-lights/artifacts/run-N [--floor three/scenes/synth_borg/project/far-lights/artifacts/run-M]
```

Steps, each with its raw output in `artifacts/run-N/`: `build.txt` (kit build), `unit.txt` (`tests/kit_scene.test.mjs`), `frames/` (`tools/far_lights_page.mjs`, one plan `plan.json`, frozen inputs `seed=7`, `sway=0`, default controls), `measure/` (`tools/borg_page.mjs --measure 600`, `far=0` and default), `switch.json` (`tools/far_lights_switch.py`), `far_lights.json` (all numbers, one entry for each line in `lines`). Log: `traces/run-N.txt`. `--floor` adds the noise floor against another run on the same files. The command exits 0 only when every step exits 0 and every line of `lines` is met: `correlation`, `correlation_east`, `spots_19km`, `trunk`, `switch`, `features`, `night`, `control_far_off`.

Measures (lead, mail 328; each with its source):
- Channels: the correlation uses RGB (luminance of the frame and of the far image); the trunk uses A (network exposure): its centre line is the difference of the frames with and without the gain of A (`?trunk=0`).
- Light: linear radiance of the frame before exposure and tone mapping (`<shot>.lin.f32`, `far_lights_page.mjs`); tone-mapped code values as a second table.
- Lit pixel: linear luminance over 0 (`far_lights.py` `correlation`).
- Night Exchange cluster: the footprint of the built streets of `atlas._exchange` (`blender/scenes/synth_borg/atlas.py:139-150`): the Planet directions whose survey chart point (`layout.survey`) has max(|x|, |y|) of 3 950 m or less (`far_lights.py` `outside_exchange`, `EXCHANGE_HALF`).
- w at the nadir: the far weight of `far.js` (`weightNode`: smoothstep of the ground size of a screen pixel over `W_RANGE`, 0.1 to 0.3 far pixels) at the nadir of the descent frame on the upper street level (`far_lights.py` `nadir_weight`, constants read from `far.js` and `frame.js`). It is 0.5 or more from 9 783 m up.
- Far light before the look parts: the same pose with `?trunk=0&district=0&night=0&far_view=0` (`far_lights.py` `PLAIN`).
- Second place: over the trunk at longitude +35 degrees (`atlas._trunk`), 30 000, 15 000 and 11 000 m over its upper street level (w at the nadir 1, 1, 0.69).

Runs: run 9 (06:39 to 06:51) and run 10 (06:51 to 07:04), `traces/run-{9,10}.txt`, on `git HEAD` b62dc1ba plus the uncommitted files of `three/scenes/synth_borg/`. Run 10 with `--floor run-9`.

## Output of two runs

Both runs exit 0: every step exits 0 (the unit test passes 49 of 49) and every line is met.

| Line | Run 9 | Run 10 |
|---|---|---|
| correlation, far light before the look parts, 13 heights with w at the nadir 0.5 or more: whole / without the cluster | 0.9164 / 0.8612 | 0.9164 / 0.8612 |
| correlation at the second place (3 heights): whole / without the cluster | 0.9132 / 0.8656 | 0.9132 / 0.8656 |
| spots at 19 km (air on) / with `far=0` | 1 315 / 0 | 1 315 / 0 |
| trunk spread (linear, full look) down to the first fine patch | 36.92 m | 36.92 m |
| switch: ratio geometry / far before g < after g <= 1, six heights | met | met |
| features: district share at four stored poses and glow pixels at street and roof, all over 0 | met | met |
| night: pairs differ only in `night`, the orbit frame changes | met | met |
| control `far=0`: spots | 0 | 0 |

Noise floor (run 10 against run 9, `far_lights.json` `noise_floor`): 0 for every number: the correlation (far light before the look parts, full look, tone-mapped; all heights and the second place), the trunk centre line in each bin and height, and the largest trunk spread.

Between two runs the `.dir.f32` files are equal byte for byte (39 of 39 in runs 7 and 8). The descent `.lin.f32` and `.png` files are not: in runs 7 and 8, 45 of 60 `.lin.f32` files differ (largest 0.010, 103 values over 0.001) and 46 of 60 `.png` files differ (493 pixels in all, largest 28 codes). Review-1 found the same between runs 5 and 6. The rounded numbers of the lines do not change.

## Line 1: the graphs

`far.js` and `look.js`. The far image (`far/orbital.bin`, RGB) on every shell face of the ground, planet, coarse, fine and local batches with weight w; the windows and the lamps with 1 - w (rule 1 of `approach/proof/STAGE1C.md`); no exposure and no tone mapping in the graphs (the kit post does both once). District light from `materials.py:236-259` (`districtLight`), orbit light from `materials.py:455-463` (the far image itself, `farLight`), street glow from `materials.py:591-608` (`streetGlow`, UV set `Metres`, map `guide`). The shell emission (`look.js:66-70`): (windows x gain and far light, mixed by w) x `look.emission` + street glow x (1 - w) + district light.

### Street glow: the factors of the source (lead, 04:05 (b))

`far.js` `streetGlow` = middle x glow x brightness x attenuation x fixtures x (0.17 + dust) x (0.52 + street), the product of `materials.py:608`. It is not multiplied by `look.emission` (review-1 finding 1).

| Factor | Source | In `far.js` |
|---|---|---|
| middle (three pools: spine amber 1.94, amber 0.56, blue 0.79) | `materials.py:594, 596-599, 604-606` | the same |
| glow | band 3 G = 0.17 + `city_glow` x 1.7 (`runtime.py:196`, `materials.py:475`) | `far.cityGlow`, from the controls |
| brightness | band 0 B = 0.45 + `intensity` x 1.13 (`runtime.py:193`, `materials.py:472`) | `far.brightness`, from the controls |
| attenuation | sat(0.0031 x (distance - 83)) (`materials.py:607`) | the same |
| fixtures | 0.19 + 1.8 x (0.5 + 0.5 cos(2π (x + y) / 17))^5 (`materials.py:600-602`) | the same |
| dust | G of the image `noise` at metres x 0.017 (`materials.py:603`); `noise` is `Borg.Cloud` (`materials.py:58`), the package map `cloud` (REPEAT) | map `cloud`, G |
| street | `g.field(pos)[2]` (`materials.py:546`): the light field of the simulation, fed by traffic events and decaying to 0 (`fabric.py:57, 250-251`) | 0: the frozen scene has no events (lead, mail 278) |

The `guide` map (`atlas.py:301`, a distance field) has no mipmaps (review-1 finding 2). The controls reach `far.js` by the hook line `scene.js:260`, `updateFar(frame.eye, f.c);` (lead, mail 278). At the default controls (`city_glow` 0.46, `intensity` 0.5) glow x brightness x (0.52 + street) = 0.952 x 1.015 x 0.52 = 0.502; the mean of the dust factor is 0.17 + 0.455 = 0.625 (map `cloud`, G mean 0.4545).

Glow against `?glow=0`, same pose, linear radiance (run 9, `far_lights.json` `features`):

| Pose | Pixels where the glow adds more than 0.01 | Largest addition | Frame median | Pixels 5 % brighter or more |
|---|---|---|---|---|
| street | 155 | 0.0516 | 1.757 | 872 |
| roof | 27 | 0.0800 | 1.098 | 75 |
| high | 0 | 0.0011 | 0.060 | 0 |

### District light: the Lambert rule (lead, 04:05 (c))

Source: the Lambert rule, factor 1 (`DISTRICT = 1`, `far.js`). Reflected radiance = albedo x L x (1 - n·up) / 2: (1 - n·up) / 2 is the share of the view of a face that the lower half space fills, and L is the mean radiance of the lower half space, read from the package light at the face: the far image (`far/orbital.bin`, the mean radiance of the ground) at mip level 3 over the footprint of a screen pixel (at least 8 far pixels, 393 m), with its window tint and the gain of A, x `look.emission` (the source as it emits in the frame). The bounce map of the package (`far/bounce.bin`) is not used: it covers 6.1 km round the Exchange only (`irradiance.py:8-12`) and its values are a compressed field (`irradiance.py:61, 75`), not radiance.

Share of the district light in the linear light (`?district=0` against default, same pose, run 9):

| Pose | Share of the linear light | Pixels 5 % brighter or more | Mean code off / on |
|---|---|---|---|
| street | 0.957 | 1 539 698 | 2.39 / 51.99 |
| roof | 0.631 | 1 296 903 | 9.49 / 26.64 |
| high | 0.659 | 1 021 301 | 5.27 / 17.83 |
| orbit | 0.017 | 485 839 | 24.30 / 25.03 |
| descent 30 km (air off, code values only) | | | 4.29 / 4.84 |

## Line 2: correlation and spots

Pearson of the logarithms by far pixel: each lit pixel gets the far image at its Planet direction (bilinear); both are averaged by far pixel. Columns: the far light before the look parts (the line, lead 06:40) and the full look (second table, lead 06:40), each for the whole frame and without the Night Exchange cluster; the full look tone-mapped (second table, lead 04:05). Run 9 (`far_lights.json` `heights`):

| Height over the upper street level, m | w at the nadir | Fine patches | Far light: whole | Far light: without the cluster | Full look: whole | Full look: without the cluster | Full look tone-mapped: whole |
|---|---|---|---|---|---|---|---|
| 30000 | 1.0 | 0 | 0.9164 | 0.8612 | 0.8531 | 0.7599 | 0.8175 |
| 27325 | 1.0 | 0 | 0.9216 | 0.8685 | 0.8573 | 0.7653 | 0.8247 |
| 24889 | 1.0 | 0 | 0.928 | 0.8775 | 0.863 | 0.7722 | 0.8312 |
| 22670 | 1.0 | 0 | 0.9318 | 0.8827 | 0.8667 | 0.7766 | 0.8366 |
| 20649 | 1.0 | 0 | 0.9385 | 0.8923 | 0.8727 | 0.783 | 0.8445 |
| 18808 | 1.0 | 0 | 0.9448 | 0.9014 | 0.8784 | 0.7897 | 0.8515 |
| 17131 | 1.0 | 0 | 0.9497 | 0.9086 | 0.882 | 0.7929 | 0.8553 |
| 15604 | 1.0 | 0 | 0.9613 | 0.927 | 0.8933 | 0.8078 | 0.8689 |
| 14213 | 0.9951 | 0 | 0.97 | 0.9406 | 0.902 | 0.8166 | 0.8791 |
| 12946 | 0.9223 | 0 | 0.9758 | 0.9497 | 0.9073 | 0.8187 | 0.8856 |
| 11792 | 0.7971 | 0 | 0.9794 | 0.955 | 0.9113 | 0.8194 | 0.8915 |
| 10740 | 0.6517 | 0 | 0.9814 | 0.9571 | 0.9161 | 0.8218 | 0.8984 |
| 9783 | 0.5064 | 0 | 0.9796 | 0.9499 | 0.9183 | 0.8185 | 0.901 |
| 8911 | 0.3734 | 0 | 0.974 | 0.9329 | 0.9192 | 0.8142 | 0.9028 |
| 8116 | 0.2591 | 0 | 0.965 | 0.9055 | 0.9191 | 0.8054 | 0.9028 |
| 7393 | 0.1664 | 0 | 0.9515 | 0.8629 | 0.917 | 0.789 | 0.8991 |
| 6734 | 0.0957 | 0 | 0.9333 | 0.8039 | 0.9134 | 0.7631 | 0.8967 |
| 6133 | 0.0461 | 0 | 0.9087 | 0.7429 | 0.9023 | 0.73 | 0.8848 |
| 5586 | 0.0154 | 0 | 0.877 | 0.6718 | 0.885 | 0.6866 | 0.8654 |
| 5088 | 0.0015 | 0 | 0.8387 | 0.6152 | 0.8569 | 0.6474 | 0.8345 |
| 4635 | 0.0 | 0 | 0.7996 | 0.5667 | 0.8215 | 0.6066 | 0.794 |
| 4222 | 0.0 | 0 | 0.7662 | 0.5353 | 0.7861 | 0.5786 | 0.7536 |
| 3845 | 0.0 | 1 | 0.717 | 0.4879 | 0.7438 | 0.5455 | 0.7127 |
| 3502 | 0.0 | 1 | 0.6677 | 0.4608 | 0.6896 | 0.513 | 0.6571 |
| 3190 | 0.0 | 1 | 0.6098 | 0.4204 | 0.6251 | 0.4693 | 0.5936 |
| 2906 | 0.0 | 1 | 0.4985 | 0.3667 | 0.5217 | 0.4215 | 0.4975 |
| 2647 | 0.0 | 3 | 0.3107 | 0.2502 | 0.3713 | 0.3237 | 0.3612 |
| 2411 | 0.0 | 4 | 0.2182 | 0.206 | 0.2917 | 0.2846 | 0.2913 |
| 2196 | 0.0 | 4 | 0.1905 | 0.1862 | 0.274 | 0.27 | 0.2724 |
| 2000 | 0.0 | 5 | 0.1658 | 0.1652 | 0.2395 | 0.239 | 0.2475 |

**Line (heights with w at the nadir 0.5 or more, 30 000 to 9 783 m, 13 heights): met.** Smallest: whole 0.9164, without the cluster 0.8612 (both at 30 000 m).

Second place, over the trunk at longitude +35 degrees (`far_lights.json` `east`):

| Height, m | w at the nadir | Far light: whole | Far light: without the cluster | Full look: whole | Full look: without the cluster |
|---|---|---|---|---|---|
| 30000 | 1.0 | 0.9132 | 0.8656 | 0.8424 | 0.7557 |
| 15000 | 1.0 | 0.965 | 0.9396 | 0.8892 | 0.8066 |
| 11000 | 0.6895 | 0.9783 | 0.9604 | 0.903 | 0.8108 |

**Met.** Smallest: whole 0.9132, without the cluster 0.8656 (30 000 m).

The four look parts lower the correlation without the cluster: at 30 km each takes 0.025 to 0.04, all four together 0.10 (full look 0.7599 against 0.8612). By part, at 30 000 m / 10 740 m (`tools/far_lights_parts.py`, `artifacts/parts-1/parts.json`, on the files of run 7): default 0.760 / 0.822; gain of A off 0.786 / 0.849; district light off 0.787 / 0.841; `night_blocks` off 0.787 / 0.885; g = 1 0.798 / 0.843; all four off 0.861 / 0.957. Each part has its own check: the rating of `night_blocks` (Line 4), the conditions of g (section "View weight g"), the district share (Line 1), the trunk (Line 3).

Spots at 19 km (stored orbit pose, air on): 1 315; control, the same frame with `far=0`: 0. Bar 200: met. Measure: 8-connected groups of pixels of code 48 or more, 2 x the median of their 31 x 31 neighbourhood and 2 x the same pixel with `far=0`.

## Line 3: the amber trunk

Centre line of the trunk (A) in 8 bins of 500 m along it, signal-weighted mean across offset within 400 m, at the 30 heights, full look (lead 06:40). Run 9 (`far_lights.json` `trunk`):

| Light | Largest spread, 30 km to the first fine patch (22 heights) | With fine patches (8 heights) | All 30 heights | Spread by bin, all heights, m |
|---|---|---|---|---|
| linear | **36.92 m, met** | 56.07 m | 56.07 m | 56.1, 54.9, 38.6, 19.7, 26.7, 8.9, 43.7, 54.9 |
| tone-mapped | 48.43 m | 65.42 m | 69.25 m | 69.3, 62.6, 50.6, 38.8, 35.6, 11.9, 49.0, 56.9 |

## Line 4: `night_blocks`

Graph: `far.js` `pattern`: the road and roof lights of `night_blocks` (R + G, mean 1 over the tile) at the footprint, divided by their mean over one far pixel, so the light moves inside each far pixel and the flux of each far pixel stays (rule 2). Default since the lead word of 01:52 (`?night=0` takes it out).

- Round 1 of the rating (old pattern, mean 1 over the 4 km tile only, frames of `artifacts/rating-1`): `../night-blocks-round1.md`: with the graph 2, without 0, equal 4.
- Round 2 of the rating used the frames of **run 3** (`artifacts/run-3/frames/night{0,1}-*.png`: `DISTRICT` 0.25, the old street glow and gain): `../night-blocks-round2.md`: with the graph 2, without 0, equal 4. The graph stays (lead, 01:52 and 04:05). Run 9 has the same pairs on the files of this round; they are not rated again.

The two sets differ only in the query `night` (`far_lights.json` `night`, `query_difference`, a line of the exit status). Numbers (run 9):

| Pose | Spots | Mean code without / with | Mean abs Laplacian without / with | Pixels changed |
|---|---|---|---|---|
| orbit | 948 / 1 315 | 25.25 / 25.03 | 4.316 / 5.683 | 190 184 |
| high |  | 17.83 / 17.83 | 5.834 / 5.834 | 0 |
| roof |  | 26.64 / 26.64 | 3.244 / 3.244 | 0 |
| h30000 |  | 13.60 / 13.59 | 3.883 / 4.144 | 37 727 |
| h10000 |  | 32.73 / 31.68 | 5.669 / 9.877 | 605 060 |
| h04000 |  | 17.08 / 16.12 | 4.146 / 6.106 | 437 212 |

`high` and `roof` are equal pixel for pixel: there w = 0, so no far light and no pattern.

Faults of the judge in both rating rounds, by owner:
- `high` and `roof` without light, and the mirrored swirl at `high`: w = 0 there, so these frames hold no far light. The light there is the window stand-in (item `materials`) and the district light (this item: 0.631 and 0.659 of the linear light at roof and high). The swirl is geometry (my reading, not measured: `geometry-coverage`).
- Lattice at 30 and 10 km: (a) this item, fixed in round 1: the mip level now comes from the ground footprint, not from screen derivatives (`artifacts/honeycomb-{1,2}`); (b) the package: the far image holds a lattice, autocorrelation 0.40 at 245 m (`tools/far_lights_lattice.py`, `traces/lattice-{1,2}.json`).
- Flat roof polygons at 4 km: geometry and window light (`materials`), not this item (my reading).
- Faint honeycomb of dark gaps at orbit (round 2): cause not found; open.

## Line 5: GPU time

`tools/borg_page.mjs --measure 600`, scene GPU time, `far=0` against default (`far_lights.json` `gpu`):

| Pose | Run 9 off median / p95 ms | Run 9 on median / p95 ms | Run 9 load_1m (off; on) | Run 10 off; on, median / p95 ms | Run 10 load_1m (off; on) |
|---|---|---|---|---|---|
| street | 10.304 / 10.793 | 12.243 / 12.318 | 8.6-8.6; 8.7-7.5 | 10.319 / 10.369; 12.221 / 12.281 | 32.7-26.2; 21.3-20.1 |
| roof | 10.219 / 10.632 | 12.115 / 12.186 | 8.6-10.4; 7-6.1 | 10.218 / 10.435; 12.078 / 12.15 | 26.2-25; 20.3-18.3 |
| high | 12.37 / 12.43 | 14.49 / 14.968 | 10.8-9.4; 6.1-7.1 | 12.379 / 12.452; 14.488 / 14.6 | 23.7-19.4; 18.3-16.2 |
| orbit | 18.893 / 19.256 | 21.481 / 21.927 | 9-9; 7.6-7.5 | 18.978 / 19.37; 21.569 / 22.2 | 20.5-18.8; 16.5-16.4 |

`fps_trustworthy` is true in 6 of 8 measures of run 9 (false: far off at roof and high) and in 0 of 8 of run 10. The far lights add 1.9 to 2.6 ms (median). Since run 6 every time is about 2 x the time of run 5 (street off: 5.14 ms in run 5, 10.3 ms in runs 7, 8 and 9), with far off as well as on and with p95 near the median. This item did not change between run 5 and run 6. Cause not measured.

## Line 6: FEATURES rows

| Row | Number (run 9) |
|---|---|
| Far lights from orbit, from the real lamp and window polygons | spots at 19 km 1 315, with `far=0` 0 |
| District light: far light on roofs and walls of each district | Lambert rule, factor 1: 0.957, 0.631, 0.659, 0.017 of the linear light at street, roof, high, orbit |
| Street glow from a distance, broken into lamps, pools and dark gaps | against `glow=0`: 155 pixels (street) and 27 pixels (roof) brighter by more than 0.01, largest 0.052 and 0.080 |
| Night blocks: courtyards, roof lights and service roads for a far viewer | graph reads the map; rating round 2: with 2, without 0, equal 4; spots 948 without, 1 315 with |

## View weight g (lead, 01:10, four conditions)

1. One g for all districts and heights, a function of the view angle only: `far_view.js`, 64 angles, `far.js` `viewNode`.
2. A tool fits g from the package geometry: `tools/far_lights_view.py`; two runs give the same bytes (`traces/view-run-{1,2}.json`, `traces/far_view-run-{1,2}.js`; review-1 ran it twice more, same bytes). g = 0.097 at the vertical, capped at 1/ρ = 0.146 (ρ = 6.8, emitting face area per lit ground area).
3. Step of the picture at the switch, geometry only (`far_w=0`) against far only (`far_w=1`), same pose, six heights, in linear radiance (`tools/far_lights_switch.py`, run 9 `switch.json`, a line of the exit status). Ratio geometry / far over all pixels:

| Height over the radius | Before g (`far_view=0`) | After g |
|---|---|---|
| 4000 | 0.0816 | 0.4874 |
| 7000 | 0.0602 | 0.3625 |
| 12000 | 0.0571 | 0.3464 |
| 19000 | 0.0647 | 0.3957 |
| 30000 | 0.0657 | 0.404 |
| 48000 | 0.0671 | 0.4143 |

   g acts as written: far with g / far with g = 1, median by bin, 0.153 to 0.246 against the table 0.137 to 0.146 (the district light is in both frames and is not scaled by g). The step after g is still 0.35 to 0.49 (far 2.0 to 2.9 x brighter).
4. Flux that g sends to the upper half space: 0.145 of the flux; the geometry (faces that do not hide each other): 0.522; difference -0.377 (`traces/view-run-1.json`).

A fit of g from rendered frames (lead, mail 209: allowed, then not used): `tools/far_lights_view_fit.py`, `artifacts/view-fit-1/view_fit.json`. Rendered g: 0.015 at the vertical, 0.03 at 40 degrees, 0.07 to 0.10 over 75 degrees. It would be a flux factor, which rule 2 forbids; the lead kept the geometric g.

## Warnings

- **Heights with w at the nadir under 0.5 (for `approach` and `city-package`, lead 06:40).** From 8 911 m down the frame shows mostly geometry. The far light before the look parts, without the cluster: 0.9329 (8 911 m), 0.8039 (6 734 m), 0.7429 (6 133 m), 0.6152 (5 088 m), 0.5353 (4 222 m), 0.1652 (2 000 m); for the whole frame 0.8 or more down to 5 088 m (0.7996 at 4 635 m). With all four look parts off the low heights stay low (0.615 at 5 088 m, `parts-1`): the geometry layout does not match the far image away from Night Exchange.
- **The step at the first fine patch (for `approach`, lead 01:52).** At 3 845 m the first fine patch comes into view; the trunk line moves by up to 56.1 m in the outer bins within the fine heights. 67 % of the fine window flux is in families with no coarse form.
- **The full look lowers the correlation without the cluster under 0.8** at 30 000 to 17 131 m (0.7599 to 0.7929) and at the second place at 30 km (0.7557): the four look parts, 0.025 to 0.04 each (Line 2).
- **The district light is most of the light at street, roof and high:** 0.957, 0.631, 0.659 of the linear light. Without it the street frame has a mean code of 2.39. L is the mean of the far image over at least 393 m: a face sees the city round it as one even ground of that radiance. The far image stores the flux of the emitting faces per ground area (6.8 x the lit ground area, review-1), so this L can be too high for a face near the ground. Near faces are not in it, and faces that hide the lower half space are not taken out.
- **Street glow is small.** It adds more than 0.01 at 155 pixels of the street frame, largest 0.052 against a frame median of 1.76. The street field is 0 in a frozen scene; with traffic events the factor (0.52 + street) grows.
- **Flux gap between the far image and the drawn geometry (for `approach` and `geometry-coverage`).** At the switch the geometry gives 0.35 to 0.49 of the far light after g, 0.06 to 0.08 before g. Cause not measured. My reading: faces hide other faces, or faces are culled.
- **Lattice in the far image (for `city-package`, `approach` stage 2).** Autocorrelation 0.40 at 245 m (`traces/lattice-1.json`): each polygon puts its flux at its centre.
- **GPU time:** no budget for this part; `fps_trustworthy` true in 6 of 8 measures of run 9, 0 of 8 of run 10; all times about 2 x those of run 5 since run 6 (Line 5).

## Changes of this item in the scene

- `far.js` (new, owner `borg-far`): far image, maps `guide` (no mipmaps), `night_blocks` and `cloud`, weight w, view weight g, window tint, gain of channel A (`gain`: amber light by luminance), district light (Lambert, `DISTRICT` 1), street glow (factors of `materials.py:608`). Queries: `far=0`, `far_w=0|1`, `night=0`, `trunk=0`, `far_view=0`, `district=0`, `glow=0` (or a scale, a test), `far_probe=1`.
- `far_view.js` (new): the table of g, written by `tools/far_lights_view.py`.
- `look.js` (owner `borg-far`): shell emission (windows x gain and far light, mixed by w) x `look.emission` + street glow x (1 - w) + district light; lamps: gain of (lamp x (1 - w)).
- `scene.js` (owner `borg-air`), 3 hook lines (lead, mails 136 and 278): line 21 `import { loadFar, updateFar } from "./far.js";`, line 138 `await loadFar(base);`, line 260 `updateFar(frame.eye, f.c);`.
- `shaping.js` (no owner), one line (lead, mail 140): line 25 `s.exposure = 0.02 * 2 ** ((c.intensity - 0.5) * 3);`.
- Tools: `tools/far_lights.py` (the one command), `far_lights_page.mjs` (frames, Planet directions, linear radiance; probe ceiling 4 400 m), `far_lights_switch.py`, `far_lights_negative.py` (negative controls), `far_lights_parts.py` (correlation by look part), `far_lights_view.py`, `far_lights_view_fit.py` (not used in the scene), `far_lights_lattice.py`, `far_lights_crops.py`, `far_lights_glow.py` (a test).

## After round 2

Review: [review-2.md](review-2.md), ACCEPTED. The three small findings, fixed in files of this item (no GPU job; numbers on the frames of run 9):

1. `PROOF.md` Line 5 and Warnings said `fps_trustworthy` was false in every measure. Run 9: true in 6 of 8 measures (false: far off at roof and high); run 10: 0 of 8 (`far_lights.json` `gpu`). Corrected.
2. `tools/far_lights_page.mjs:12-13`: the docstring said 3 km; the probe ceiling is 4.4 km (line 109). Corrected.
3. `control_far_off` compared `orbit-far0.png` with itself, which gives 0 spots for any image. Now (`tools/far_lights.py` `spots`, `numbers`, `gates`): the far-off frame is counted with the spot rules without the far-off ratio (code 48 or more, 2 x the median of the 31 x 31 neighbourhood), beside the frame with far on under the same rules; the line is met when the far-off frame holds fewer spots than the bar (200). Run 9 frames: far off 10 spots, far on 1 329 spots under the same rules. The review's negative control 7 is now a case of `tools/far_lights_negative.py` (`orbit_far0_eq_orbit`: `orbit-far0.png` replaced by `orbit.png`): `traces/negative-3.json`: the clean copy of run 9 exits 0; `orbit_far0_eq_orbit` exits 1 with `control_far_off` not met (1 329 spots) and `spots_19km` not met (0); `swapped_switch_19k` and `zero_glow_district` exit 1 on their own lines as before.
