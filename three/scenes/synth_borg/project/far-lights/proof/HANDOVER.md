# Handover of item far-lights (2026-12-16, pane borg-far)

Read first: `briefs/borg-far.md`, `briefs/wave-1-rules.md`, TODO.md entry `far-lights` (with the lead's "Changed by the lead" line on the view weight), `approach/proof/STAGE1C.md` last section.

## Files of this item

- `far.js` (new): far image, maps `guide` and `night_blocks`, weight `w`, view weight `g`, window tint, gain of channel A, district light, street glow. Queries: `far=0`, `far_w=0|1`, `night=1`, `trunk=0`, `far_probe=1`.
- `far_view.js` (new, written by `tools/far_lights_view.py`): the table of `g`.
- `look.js`: the shell emission (windows x (1 - w) + far x w, x look.emission, + district light) and the lamps x (1 - w) x gain.
- `scene.js`: 3 hook lines (lead, mail 136): line 19 import, `await loadFar(base);` after `createLook(...)`, `updateFar(frame.eye);` after `poseFrame(...)`. Owner of scene.js is borg-air.
- `shaping.js`: only the exposure line, `s.exposure = 0.02 * 2 ** ((c.intensity - 0.5) * 3)` (lead, mail 140).
- Tools: `tools/far_lights.py` (the one command), `tools/far_lights_page.mjs` (frames and the Planet-direction readout), `tools/far_lights_view.py` (fit of g), `tools/far_lights_switch.py` (picture step at the switch).

## Decisions and numbers so far

- Exposure 0.02: `traces/exposure-1.txt` (street p50 19.6 at 0.0125, 39.1 at 0.025; film pictures p50 27 to 34).
- Far flux is 99.9 % windows (emission table by key, planet/coarse/fine levels). The far image RGB is grey; the window tint (`temper` of beacons.py plus two short waves) gives colour at luminance 1.
- Window flux by facing (`traces/view.json`): planet 92 % walls, coarse 94 %, local 64 %. Geometry-only against far-only frames before g: 0.04 to 0.15 (`traces/switch-1.json`). Lead allowed g with 4 conditions (mail 154).
- g from geometry (`traces/view-run-{1,2}.json`, same bytes): 0.097 at the vertical, capped at 1/ρ = 0.146 (emitting face area 6.8 x the lit ground). Upward flux share of g 0.145 against 0.522 of the faces when no face hides another: difference 0.377.
- Heights of the descent are over the upper street level (2252 m over the radius at lon -25, lat -6.03; `strata.surface`); at 2 km over the radius the camera is inside the city. Measure frames use `?air=0` (the fog of air.js covers the far light).
- Correlation (RGB): Pearson of the logs by far pixel, frame against the bilinear far image: dev-4 about 0.84 to 0.91 from 30 km to 4.6 km, under 0.8 below about 4 km (geometry only: the far image puts the flux of a polygon at its centre; with 8 x 8 blocks 3.2 km gives 0.87).
- Trunk (A): difference of frames with and without the gain of A; dev-4 spread 20 to 98 m by 500 m bin.
- Spots at 19 km (stored orbit pose, air on): 696; the same frame with `far=0` gives 0 (dev-3).

## Runs of the one command (both done)

```sh
.venv/bin/python three/scenes/synth_borg/tools/far_lights.py --out three/scenes/synth_borg/project/far-lights/artifacts/run-N
```

Logs `traces/run-{1,2}.txt`, numbers `artifacts/run-{1,2}/far_lights.json`. Exit 1 in both (lines not met, unit test of borg-air rows).
- Correlation (RGB, Pearson of logs by far pixel): equal in both runs; at least 0.8 at 23 of 30 heights (30 km to 3845 m over the upper street level), 0.77 at 3502 m, 0.10 at 2000 m. Spearman in the same file.
- Spots at 19 km (stored orbit pose, air on): 696 (run 1), 606 (run 2); control with `far=0`: 0. The two runs differ: find why (air.js motion in the still? check `orbit.json` of both runs).
- Trunk (A): largest spread 98.39 m (outer bin), inner bins 20 to 60 m; bar 50 m not met.
- GPU scene time, far off / on, median and p95 (run 1, 600 frames): street 5.01/7.70 against 5.99/8.92 ms; roof 5.10/7.70 against 5.87/9.04; high 5.62/8.24 against 6.57/9.68; orbit 8.12/11.36 against 8.80/12.14. load_1m 9 to 17, fps_trustworthy false in 6 of 8. Run 2 in its own file.
- Switch step (lead condition 3): before g `traces/switch-1.json` (exposure 0.007: too dark, unreliable); after g, run 2 `artifacts/run-2/switch.json` geometry/far 0.19 to 0.35 at default exposure. Run 1 switch used intensity 0 by fault (near black, ignore). Not understood: g should bring the ratio near 1. Check first that `viewNode` acts (render far_w=1 with the table set to 1 and compare), and redo "before g" at the default exposure (VIEW_WEIGHT all 1) for a fair pair.

## night_blocks rating (lead, mails 171 and 173)

Rubric `project/rubric-night-blocks.md`, verdict `project/night-blocks-round1.md`: with the graph 2 wins, without 0, equal 4: the graph stays. Spots at 19 km 696 without, 4037 with (`traces/night-spots-run-1.json`). The proof must answer:
1. The only difference between night0 and night1 frames is the query `night=1` (same plan, same pages): the sharper look comes from night_blocks moving the far light into points inside each far pixel (pattern of mean 1).
2. Faults in both sets, by owner (my reading, verify): high and roof without light: geometry only there (w = 0), flat window stand-in and fog: the window light is item `materials`, w is far-lights. Honeycomb of equal dots at h30000/h10000: far-lights (magnified far pixels near Night Exchange, or the night_blocks tile); check the tile scale (NIGHT_TILE 4096 m). Flat block faces at h04000: window light, item `materials`.
3. Should night=1 become the default (far.js `far.night`)? Ask the lead.

## Open

1. Switch step (above). 2. Trunk over the bar: consider bins only where the trunk is in view at all heights, or a narrower window; report. 3. Correlation under 0.8 below 3.5 km: cause measured (far image puts the flux of a polygon at its centre; 8 x 8 blocks at 3.2 km give 0.87): propose to the lead a far image that spreads each polygon over its own area (city-package item). 4. FEATURES rows (4) with a crop or number. 5. PROOF.md, then `PROOF READY far-lights`.

## State of the second pane (2026-12-16, 04:10)

`PROOF.md` is written on runs 3 and 4 (`artifacts/run-{3,4}`). Changes since the first pane: mip level of the far image from the ground footprint (ring fix), `night=1` default with the pattern divided by its mean over one far pixel, switch step in linear radiance (`.lin.f32`), lines measured down to the first fine patch, queries `far_view=0`, `district=0`, `glow=N`. Open for the lead: correlation 0.786 at 30 km and trunk 51.67 m (both not met), street glow scale, district share, and the warnings in `PROOF.md`.

## Hand-over of the second pane (04:15): the lead's decisions of 04:05 (TODO.md far-lights, line "Changed by the lead ... 04:05", mail 268)

The lead did not start the review. Three tasks, then `PROOF READY far-lights` again (if a bar is still missed in linear light: mail the numbers with the noise floor to the lead first).

1. **Correlation and trunk on linear light.** `far_lights_page.mjs` already writes `<shot>.lin.f32` (linear radiance, RGBA f32, same pixel order as `.dir.f32`) for a shot with `"linear": true`; the page query needs `far_probe=1` (the descent pages have it; `descent-trunk-off` has not: add `far_probe=1` there). In `tools/far_lights.py`: set `linear: True` on the descent shots and the trunk-off shots; in `correlation()` and `trunk_frame()` read the linear luminance (`np.fromfile(...).reshape(H, W, 4)[..., :3] @ LUMA`, as `far_lights_switch.linear`) in place of `frame_linear`; "lit" in linear light needs a new threshold (for example linear luminance > 0, or the code-12 mask of the PNG kept as the mask: say which). Keep the tone-mapped numbers as a second table. Noise floor: render the same pose twice (two pages, or runs 5 and 6) and give the spread of the correlation and of the trunk line. Disk: 60 linear frames x 33 MB. Bars stay 0.8 and 50 m.
2. **Street glow factors from the source.** `materials.py:608`: `middle x glow x brightness x attenuation x fixtures x (0.17 + dust) x (0.52 + street)`. Sources: `glow` = band 3 G = `0.17 + city_glow x 1.7` (`runtime.py:196`); `brightness` = band 0 B = `0.45 + intensity x 1.13` (`runtime.py:193`); `street` = `g.field(pos)[2]` (`materials.py:546`, the light field of the simulation, runtime state, not in the package: use its mean or ask the lead); `dust` = G of `tex("noise", uv x 0.017)` (`materials.py:604`, map `noise` if the package holds it). far.js `streetGlow` today has none of these factors. Controls: `c.city_glow` (default 0.46 in shaping.js) and `c.intensity`. Show the glow by a pixel difference against `glow=0` at the pose that the entry names (street and roof are in the plan: `feature-glow0-*`). Tool for numbers: `tools/far_lights_glow.py` (frames with `glow=0` and `glow=100`).
3. **DISTRICT source.** Today `DISTRICT = 0.25` (far.js), no source; district light = albedo x far light (mip +3) x (1 - n·up)/2 x DISTRICT, 86 % of the linear light at street, 31 % roof, 35 % high (run 3 `features`). Lead: Lambert rule with factor 1 (albedo x mean radiance of the lower half space at the face x share), or the bounce map of the package (`far/bounce.bin`, PACKAGE.md 7: `Borg.Bounce`, 8 x 12 slices of 192 x 192 cells of 32 m, `irradiance.py:8-12`, used by `materials.py:192-211`). Name the source and give the district share at each stored pose (`feature_pairs` in `far_lights.py` does it for street, roof, high; add orbit).

Facts for the next pane:
- GPU lock: the lead ordered (mail 230) no waiting GPU job while borg-air waits; borg-air mails `GPU DONE` when it ends a job.
- Frames with air on differ between runs (air.js of borg-air changes); the descent uses `air=0` and is equal pixel for pixel between runs 3 and 4.
- The unit test fails 4 tests of `atmosphere` (not this item).
- Judge diagnoses 1 to 4 of the honeycomb: `artifacts/crops-1`, `crops-2`, `honeycomb-1`, `honeycomb-2` (the verdicts are summed up in PROOF.md, Line 4).
- `look.js:66`: the street flag is now a varying (it was read in the fragment stage); it did not change the glow numbers (glow-1 test after it).

## State of the third pane (2026-12-16, 05:00)

The three tasks of 04:05 are done; `PROOF.md` is on runs 5 and 6 (`artifacts/run-{5,6}`, both exit 0). Correlation and trunk on linear light (`<shot>.lin.f32`, lit mask: code 12 or more), tone-mapped numbers as a second table, noise floor by `--floor` (0 between runs 5 and 6). Street glow: the factors of `materials.py:608` (controls through `scene.js:260` `updateFar(frame.eye, f.c)`, lead mail 278; dust from map `cloud`; street field 0). District light: Lambert rule, `DISTRICT` 1, x `look.emission`. Run 6 GPU times are spoiled by a second GPU job (mails crossed): use run 5. Next: the lead's review.

## State of the third pane, round 2 (2026-12-16, 07:15)

Round 1 rejected (`review-1.md`); all six findings answered in `PROOF.md` ("Answers to review-1"). The lead's lines of 05:36 and 06:40 are in the one command: correlation on the far light before the four look parts (`PLAIN`), w at the nadir 0.5 or more, whole frame, without the Night Exchange cluster (`atlas._exchange` footprint), second place at lon +35. Runs 9 and 10 exit 0, noise floor 0. Negative controls: `tools/far_lights_negative.py`, `traces/negative-{1,2}.json`. Diagnosis by look part: `tools/far_lights_parts.py`, `artifacts/parts-1`. GPU times are 2 x those of run 5 since run 6, cause not measured. Next: review round 2.
