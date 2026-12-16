REJECTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### far-lights
The lights of the city from far away: the same streets at every height.
- Done when: the ground, the planet batches and the coarse batches show the far light of `far/orbital.bin` and the district light as TSL graphs made from `materials.py:236-259` and `materials.py:455-463`, and the street shows its glow from a distance (`materials.py:591-608`).
- Done when: one command renders 30 heights from 30 km to 2 km with frozen inputs. At each height the lit pixels of the frame, projected to Planet directions, agree with the orbital image: correlation 0.8 or more. The frame at 19 km holds 200 or more separate light spots. The first look had none.
- Done when: the amber trunk keeps its place: its centre line in the frames of the 30 heights, projected to the Planet, moves by less than 50 m.
- Done when: for the map `night_blocks`, which no material of the old city reads, the proof gives frames with and without a graph that reads it, at the same poses from orbit to roof height, and their visual rating. The rating decides if the graph stays or the package drops the map.
- Done when: the proof reports the scene GPU time with this part off and on: median and 95th percentile of 600 frames, with the machine load.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.
- After: `kit-scene`.
- Added by the plan on 2026-12-15 from the root `PLAN.md` (items 9 and 10b) and `approach/proof/STAGE1.md` (section 5, row 1). The equal flux of the levels stays in `approach`.
- Changed by the lead on 2026-12-16, 01:10 (decision by information: mail 153 of `borg-far`, `traces/switch-1.json`, level 2, not reviewed): the far image may get one view weight g(view angle) that makes it emit by direction like the geometry (windows on walls send flux sideways and down, the far image sent it up the same in every direction: about 10 x step at the switch near the vertical). Rule 2 of `approach/proof/STAGE1C.md` stays for the flux of a district. Conditions: one g for all districts and all heights, a function of the view angle only; a tool in the repo fits g from the package geometry, two runs give the same bytes; the proof gives the step of the picture at the switch (geometry only against far only, same pose) before and after g, at the six heights; the proof gives the flux that g sends to the upper half space against the flux of the geometry, and names the difference.
- Changed by the lead on 2026-12-16, 01:52 (mail 188 of the second `borg-far` pane; numbers level 2, not reviewed). (a) Decision by information: the graph that reads `night_blocks` stays and is the default (`night-blocks-round1.md`: with 2, without 0, equal 4; 696 against 4,037 spots at 19 km). (b) Decision by information: the correlation line and the trunk line are measured from 30 km down to the height of the first fine patch in view (3,845 m in run 2). Below it, the light layout changes at the fine switch because the far image is planet + coarse + local and 67 % of the fine window flux is in families with no coarse form: that is the equal look of the levels, a fault of the package and of stage 2 of `approach`, not of the far graph. The proof still gives both numbers for all 30 heights down to 2 km and names the step at the fine switch as a warning for `approach`. (c) Condition 2 of the line of 01:10 also allows a fit of g from rendered emission frames of the package geometry (one g, view angle only), if the fit poses are not the poses of the proof and two runs give the same g table within a stated tolerance.
- Changed by the lead on 2026-12-16, 04:05 (mail 264; decisions before round 1, so that no review must reject). (a) By information: the correlation line and the trunk line compare light with `far/orbital.bin`, which is linear radiance (`approach/proof/STAGE1C.md`, rule 2 and 3). So both are measured on the linear light of the frame, before exposure and tone mapping. The bars stay: 0.8 and 50 m. The proof gives the noise floor of each (two runs at the same pose) and keeps the tone-mapped numbers as a second table. The ring fix and the `night_blocks` graph stay. (b) By information: the street glow (`materials.py:591-608`) takes its factors from the Blender source with file and line (`materials.py`, `runtime.py`, the drivers of `/vj/city_glow`), not a new hand number; the proof shows the glow by a pixel difference against glow off at a pose that the entry names. (c) By information: `DISTRICT` gets a source: the Lambert rule (reflected radiance = albedo x mean radiance of the lower half space x share, factor 1, with that mean measured from the package light at the face), or the bounce map of the package if it holds one; the proof names the source and gives the share of the district light at each stored pose.
```

## State

- `git HEAD`: `42653b6dfc7bbd81f433658a77512c6746e584d6` (level 1). `PROOF.md` names `28e081d3` plus uncommitted files under `three/scenes/synth_borg/`. The four commits from `28e081d3` to `42653b6d` (`9c67c59b`, `775b3840`, `03b43a4f`, `42653b6d`) belong to `planet-scale` and `HANDOVER.md`.
- `load_1m`: `12.7` at Step 1 (`python3 tools/vj_status.py`, level 1).
- `fps_trustworthy`: `false` (no Blender, Godot, or Magic runs; machine load is `12.7`; other panes hold the GPU lock between jobs).
- Built files against source on disk: `dist/scene/{far,far_view,look,scene,shaping,frame}.js` match their source files in `three/scenes/synth_borg/` byte for byte (level 1, `artifacts/review-1/step2_custody.json`).
- Traces against artifacts: `traces/run-5.txt`, `traces/run-5-numbers.txt`, and `traces/run-6.txt` match `artifacts/run-{5,6}/far_lights.json`. All `105` shot JSON files in `run-5` and all `105` in `run-6` record `ok: true`, `complete: true`, and `0` console or streaming errors. All `8` measure JSON files in `run-5` and all `8` in `run-6` hold `600` non-null `scene` samples and `0` errors (level 1).
- Orientation check: `.png`, `.lin.f32`, and `.dir.f32` share top-down row order (`corr_png_vs_lin_asis`: `0.960..0.997` against `flipY`: `-0.096..0.583`; north sits at the top of `h30000.dir.f32`, level 1).

### SHA-256 chain of custody

The full manifest of `21` scripts and docs, `42` traces, and `953` artifacts sits in `artifacts/review-1/step2_custody.json` and `artifacts/review-1/artifact_hashes.json` (level 1). Key files:

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/far_lights.py` | `d782cabc9e5b66d5179aa850b27eed7ad3557b2f29e55cc040c0e4231cdc8630` |
| `three/scenes/synth_borg/tools/far_lights_page.mjs` | `9c9cc5fc0bb22bc6058d493471d825c3e6f31818c23964e8af2f757bdbc9fb80` |
| `three/scenes/synth_borg/tools/far_lights_switch.py` | `f1e35e3d1071cb1ec24e3907b7141e7e57ab47f5bbc9e4e475906ccb311e7c32` |
| `three/scenes/synth_borg/tools/far_lights_view.py` | `4b4be012eda6de6467da1e648bcf23177f5be339a6a971a9fe0f1e0029a76c66` |
| `three/scenes/synth_borg/tools/far_lights_view_fit.py` | `81b1f8e70fd4e79fdaa7935ccd10d2676b3bf1d8236d111d4c892749636c5fc3` |
| `three/scenes/synth_borg/tools/far_lights_lattice.py` | `9482ab226b99e0fab5df842aedeb223d53ed22425578eacd11e6990598735b61` |
| `three/scenes/synth_borg/tools/far_lights_crops.py` | `12ff00469314e37ed1ff89a048957b6755524a0f49638c66ef6b769f536cc200` |
| `three/scenes/synth_borg/tools/far_lights_glow.py` | `b38940015a259736da5269a6e54ab7ab8818881d4dc26beec33b8dd1cf65d371` |
| `three/scenes/synth_borg/tools/borg_page.mjs` | `94e594e26a875688df476c140f8aba67e570b97779b1eb371aa2453d582db2ec` |
| `three/scenes/synth_borg/far.js` | `f987ea4f126903cc4e95de8d81c951f505de1d713defbffdf3392aa3a281ad6b` |
| `three/scenes/synth_borg/far_view.js` | `9816c6b91f3c23c0a9a8a804d5657462f06c75c046c379d6fdcf338556ec5b80` |
| `three/scenes/synth_borg/look.js` | `451a17320a5fcba440c30b62bc31401430ab4728697b448205361fe951e785ef` |
| `three/scenes/synth_borg/scene.js` | `485b138a35ec3ab159a9170c825004ed5cdc41c32ba317c05e2267ec2ac2fde6` |
| `three/scenes/synth_borg/shaping.js` | `c23365d3fc8e4330b6592699388ba921bd70ffeb30dbfc54e1280fb4e432ac87` |
| `three/scenes/synth_borg/tests/kit_scene.test.mjs` | `ff319625cf33813e6bec0753acd48fe71bca4a47e21b5398cd585461b08bdffd` |
| `proof/PROOF.md` | `96c52521080cb32d03ee075aad5f3654835668d35b90307972da6bd68a72fdcd` |
| `traces/run-5.txt` | `f1f6696b932bb23f6362d9435f8a79914d98e31956af33d2a4c984da6ff7b56c` |
| `traces/run-5-numbers.txt` | `c2e9bcb414d92e271402caefdf7387cbe9d07dafe873975da53fa045bcd9b60a` |
| `traces/run-6.txt` | `0028f1fff4b6589bcf206ebf9a95b1e06c6104e72ff57d8afdfcd2a784afcee0` |
| `traces/view-run-{1,2}.json` | `7ad2c9ed3a5c93327dc79af8043ec76854233f93c495a80b1c2a2b45fd32fc28` |
| `traces/far_view-run-{1,2}.js` | `9816c6b91f3c23c0a9a8a804d5657462f06c75c046c379d6fdcf338556ec5b80` |
| `traces/lattice-{1,2}.json` | `b63a8a678cbd661d84c2571db545d307bfe636676b38d72e28318cb7a92a5104` |
| `traces/glow-1.json` | `4319e86937415a346f6971ec0db878d4eb4cc9984b233d53e816b29a84b00563` |
| `artifacts/run-5/far_lights.json` | `79cd793dffdcf7c1fc84b18671a85b25daea8424bb1172de99cd107f02d1686f` |
| `artifacts/run-6/far_lights.json` | `9c9f0783adc74bf28d0434583064b4604f1ac6bd0a4df4b6be48e07393327ad0` |
| `artifacts/run-5/switch.json` and `run-6/switch.json` | `e2a46d5bfe4a0ec24ea40813f1f923118bbd827becfe8a7dda4c15dac1a258d8` |
| `artifacts/run-5/frames/orbit.png` | `ad6ff6ec24f953db5602c6934557adf84699517ad2cda9403ae4b4dcf02545ee` |
| `artifacts/run-5/frames/orbit-far0.png` | `1eabc23b3a4c2227c665592ee1dcfcc8ccc48899b2c7c46be8ced35c01a7fc9a` |
| `artifacts/run-5/frames/h30000.png` | `77ffc04d53f6a6e1e7b6ccb8d7fd913911c2ed29dce867e164cab98cfc19c41b` |
| `artifacts/run-5/frames/h04222.png` | `0b34139292e1bdd1640262b0a9e5e1c82afeb3412e99e6b01bd07dddbb5259ae` |
| `artifacts/run-5/frames/base-street.png` | `45628ba8273cc04d28f0f51d842b2e9913cb3a38b0a80e6bc4cffbccab4f36eb` |
| `artifacts/run-5/frames/glow0-street.png` | `b1385232a63816b088756a12ff5597607b8e823ee52d056621eba12c0faf8b35` |
| `artifacts/run-5/frames/district0-street.png` | `a56a92c3012b8c1d7f65525758d87a4e2798b8e59eaa35aee5a3bc67b9a9eacd` |
| `artifacts/rating-2/key.json` | `e5b597a4d90803220354dbc7c2c6dcc9b440143c1be63146460c6107d6a22296` |
| `artifacts/view-fit-1/view_fit.json` | `a2fe91e42031d75eae23f9613efee4f47bab59040c87ed272af2110bb17bb726` |

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| Ground, planet, and coarse batches show `far/orbital.bin` far light and district light as TSL graphs, and the street shows its glow from a distance (`materials.py:591-608`); lead 04:05 (b) street glow takes its factors from the Blender source; lead 04:05 (c) `DISTRICT` uses the Lambert rule and reports shares at each stored pose. | not met | Source audit of `far.js`, `look.js`, `scene.js`, `shaping.js`, `materials.py`, `runtime.py`, and `fabric.py`; independent recomputation of `features`; `tools/png_pair_diff.py`; `guide` mipmap simulation; live `/vj/city_glow` sweep (`0` and `1`) under `gpu_lock.py`; native 1:1 crop inspection. | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/attack_a_cpu.json`, `artifacts/review-1/attack_b/results.json`, `artifacts/review-1/crops/sheet2b_native_street_roof_probe.png` | Far light and district light run on all shell batches (`ground`, `planet`, `coarse`, `fine`, `local`), and district shares reproduce identically (`street 0.9571`, `roof 0.6253`, `high 0.6636`, `orbit 0.0166`, level 1). **Street glow fails lead 04:05 (b)** (Finding 1): `look.js:66-67` multiplies `streetGlow` by `look.emission` on top of `far.cityGlow` and `far.brightness`. Live `/vj/city_glow` `0` to `1` scales `streetGlow` by `98.98 x` (`max: 99.08 x`) against the Blender source ratio `11.0 x`, and adds `level`, `beat`, `bass`, `strobe`, and triggers absent from `materials.py:608`. In addition, `far.js:116` generates mipmaps on the `guide` distance field (Finding 2), which reduces peak glow `8.6 x` at mip `2` and to `0.0` (`0` pixels over `0.01`) at mip `3` (`16 m/texel`), leaving `base-street` against `glow0-street` at `0.00` mean PNG luma diff (`10` pixels over `4` codes, `0` over `12`). Level 1. | `streetGlow` equals `materials.py:608` product; `glow0` pixels over `0.01`: `street 127` (max `0.0443`), `roof 26` (max `0.0749`), `high 0` (max `0.0011`); district linear share: `0.957`, `0.625`, `0.664`, `0.017`. |
| One command renders 30 heights from 30 km to 2 km with frozen inputs; linear correlation `0.8` or more down to the first fine patch (lead 01:52, 04:05); frame at 19 km holds `200` or more separate light spots; noise floor and tone-mapped table included. | met | Independent NumPy and PIL recomputation from raw `.lin.f32`, `.dir.f32`, `.png`, and `far/orbital.bin` for `run-5` and `run-6`; independent flood-fill spot counter; `tools/png_stats.py`; `tools/png_pair_diff.py`; alternative linear masks (`0.05`, `0.1`, `0.2`); live Attack B on untested poses. | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/step4_numbers.json`, `artifacts/review-1/attack_b/results.json`, `artifacts/review-1/crops/sheet2a_native_far_and_switch.png` | `0` mismatches across all `30` heights in `run-5` and `run-6` (`float32` `dir.f32`). All `22` heights without fine patches (`30 km` to `4,221.5 m`) pass: linear `pearson_log` `0.8067..0.9113` (noise floor `0.0000`). Pure linear thresholds `0.05`, `0.1`, `0.2` also pass all `22` heights (`min 0.8042..0.8195`). Orbit spots: `1,313` (`16,196` pixels) in both runs; control `far=0`: `0`. Tone-mapped table reproduces (`min 0.7730`, `19/30 >= 0.8`). Note Findings 3 and 4 (`> 3 km` probe cutoff and untested poses). Level 1. | `22` heights without fine, smallest `0.8067` (`4,222 m`), floor `0`; tone-mapped smallest `0.773` (`19/30`); spots `1,313` (control `0`). |
| Amber trunk keeps its place: centre line across heights down to the first fine patch moves by less than `50 m` (linear, lead 01:52, 04:05), with noise floor and tone-mapped table. | met | Independent recomputation of all `8` bins across all `30` heights (linear and tone-mapped) from raw `.lin.f32`, `.png`, `.dir.f32`, and `atlas._trunk`; live Attack B on eastern longitude `+35 deg` in reversed ascending order. | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/attack_b/results.json`, `artifacts/review-1/crops/native_h09783_trunk_diff.png` | `0` mismatches across all `480` bin values. Linear spread without fine: `40.45 m` (`< 50 m`), with fine `60.66 m`, all `30` heights `80.44 m`, noise floor `0.000 m`. Tone-mapped without fine `50.94 m`, all `88.02 m`, floor `0.010 m`. Attack B at `lon = +35 deg` (reversed order, `0` fine patches): spread `38.90 m` (`< 50 m`). Level 1. | Linear `40.45 m` without fine (`60.66 m` with fine, `80.44 m` all, floor `0 m`); tone-mapped `50.94 m` (`88.02 m` all, floor `0.01 m`). |
| `night_blocks`: frames with and without the graph at the same poses from orbit to roof height, and their visual rating (lead 01:52, 04:05: graph stays as default). | met | Audit of `rubric-night-blocks.md`, `night-blocks-round{1,2}.md`, and `rating-{1,2}/key.json`; independent recomputation of `night` pairs in `run-5` and `run-6`; pixel comparison of `run-3` against `run-5`; native 1:1 crop inspection. | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/step4_numbers.json`, `artifacts/review-1/crops/sheet2a_native_far_and_switch.png` | Blind `shot-reviewer` rounds `1` and `2` both record `with 2, without 0, equal 4`; `night=1` is default in `far.js:46`. `run-5` pairs differ only in `night=0` against `night=1`: `orbit` spots `948 / 1,313`, Laplacian `4.318 / 5.678`; `h10000` Laplacian `5.578 / 9.744` (`601,114` pixels over `4`); `high` and `roof` `0` changed pixels (`w = 0`). Note Finding 6 (`rating-2` rated `run-3` frames). Level 1. | Round 1 and 2: with `2`, without `0`, equal `4`; `orbit` spots `948 / 1,313`, `h10000` Laplacian `5.578 / 9.744`, `high` and `roof` `0` changed pixels. |
| Scene GPU time with this part off and on: median and 95th percentile of `600` frames, with machine load. | met | Independent NumPy recomputation from all `16` raw `measure/{off,on}/*-measure.json` files in `run-5` and `run-6`, plus timestamp and error audit. | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/step2_custody.json` | `0` mismatches across all `16` files (`600` samples and `0` errors each). `run-5` off / on median (p95) ms: `street 5.143 (7.488) / 6.428 (8.907)`, `roof 5.113 (7.520) / 6.076 (9.077)`, `high 5.459 (8.030) / 6.887 (9.842)`, `orbit 7.923 (11.060) / 8.408 (10.661)`. `fps_trustworthy: false` on all `16` (`load_1m` `10.3..22.7`, Warning). Level 1. | Exact match on all `run-5` and `run-6` medians, p95 values, and `load_1m` ranges. |
| Proof shows each row of `FEATURES.md` that names `far-lights`, with a frame crop or a number. | met | Grep of `three/scenes/synth_borg/project/FEATURES.md` and verification of every named row against recomputed `run-5` numbers. | `artifacts/review-1/step3_recomputed.json`, `artifacts/review-1/crops/sheet2b_native_street_roof_probe.png` | Exactly `4` rows in `FEATURES.md` (lines `160..163`) name `far-lights`. `PROOF.md` Line 6 covers all `4` rows with exact reproduced `run-5` numbers. (Row 3 numbers remain tiny until Findings 1 and 2 are fixed.) Level 1. | All `4` rows covered with `run-5` numbers. |
| View weight `g` (lead 01:10, 4 conditions): one `g(view angle)` table, deterministic fit tool, switch step before and after `g` at 6 heights, upward flux share against geometry with difference. | met | Two fresh runs of `far_lights_view.py` and `far_lights_switch.py`; independent `0..90 deg` integral check; byte comparison against `traces/view-run-{1,2}.json`, `far_view.js`, and `run-5/switch.json`. | `artifacts/review-1/view-repeat-{1,2}.json`, `artifacts/review-1/far_view-repeat-{1,2}.js`, `artifacts/review-1/switch-repeat-{1,2}.json`, `artifacts/review-1/attack_a_cpu.json` | `far.js` uses one 64-angle `viewNode` table (`far_view.js`). Both fresh runs of `far_lights_view.py` match each other, `traces/view-run-{1,2}.json`, and `far_view.js` byte for byte (`top = 0.146286`). Both runs of `far_lights_switch.py` match `run-5/switch.json` byte for byte (`before g`: `0.0818..0.0571`; `after g`: `0.4886..0.3464`). Upward flux share `0.14523` against `0.521997` (`diff -0.376767`; extending integration from `89 deg` to `90 deg` gives `0.145274`, delta `4.5e-5`). Level 1. | `g = 0.097..0.146`, byte-identical runs, switch ratios `0.0571..0.0818` before and `0.3464..0.4886` after, upward share `0.145` against `0.522` (`diff -0.377`). |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative controls (real proof command on faulted copies of `run-5`)

- Command: `.venv/bin/python three/scenes/synth_borg/tools/far_lights.py --out three/scenes/synth_borg/project/far-lights/artifacts/review-1/neg_ctrl/<case> --skip-frames --skip-measure` on `7` hardlinked copies of `run-5` (level 1, output in `artifacts/review-1/neg_ctrl/results.json`).
- Expected break: the clean copy exits `0` with identical numbers; every planted fault exits `1` or moves its reported metric.
- Output:
  - `0_clean`: exit `0`, all `3` gated lines `met: true` (`0.8067`, `1,313`, `40.45 m`, `switch` 19 km `0.396`).
  - `1_black_h30000` (all-zero `h30000.png` and `h30000.lin.f32`): exit `1`, `correlation.met: false` (`texels: 0`, `pearson_log: null`), `trunk.met: false`.
  - `2_black_orbit` (all-zero `orbit.png`): exit `1`, `spots_19km.met: false` (`count: 0`).
  - `3_shifted_h09783` (`h09783.png` and `h09783.lin.f32` rolled down `20 px`): exit `1`, `correlation.met: false` (`h09783`: `0.9034 -> 0.6553`), `trunk.met: false` (`largest_spread_m_without_fine`: `40.45 -> 90.39 m`).
  - `4_swapped_switch_19k` (`w0-h19000.lin.f32` swapped with `w1-h19000.lin.f32`): `switch` 19 km `ratio_all` moved `0.396 -> 2.525` (`ratio_all_before_g`: `0.0648 -> 0.1636`), but `far_lights.py` exited `0` (Finding 5).
  - `5_zero_glow_district` (`base-street` overwritten with `glow0-street`, `base-roof` overwritten with `district0-roof`): `glow0-street` `largest_added` dropped `0.0443 -> 0.0` (`pixels_added_over_0.01: 127 -> 0`) and `district0-roof` `linear_share` dropped `0.6253 -> 0.0`, but `far_lights.py` exited `0` (Finding 5).
  - `6_black_h30000_lin_only` (all-zero `h30000.lin.f32` only, `h30000.png` intact): exit `1`, `correlation.met: false` (`texels: 0`), `trunk.met: false`, while `tone_mapped` still read `0.773` from the PNG. This confirms that the gated metrics read `.lin.f32`.

### Attack A (CPU: `guide` mipmap chain, `0..90 deg` upward flux, `gainAt` tint asymmetry, and independent ray-sphere projection)

- Command: inline `.venv/bin/python` check on raw `maps/guide`, `far/orbital.bin`, `traces/view-run-1.json`, and `run-5/frames/h{30000,18808,09783}` (level 1, `artifacts/review-1/attack_a_cpu.json`).
- Expected check: test whether mipmapping `guide` erases `streetGlow`, whether stopping `g` integration at `89 deg` biases upward flux, whether `gainAt` preserves luminance across cold and warm tints, and whether ray-sphere projection agrees with `.dir.f32`.
- Output:
  - `guide` box-filter mipmaps at `250 m` (`street`), `600 m` (`roof`), and `3,750 m` (`high`): at `250 m`, peak glow falls `0.1016` (mip `0`) to `0.0118` (mip `2`, `8.6 x` drop) and `0.0` (mip `3`, `100 %` loss); at `600 m`, `0.2213` (mip `0`) to `0.00024` (mip `3`, `920 x` drop) and `0.0` (mip `4`).
  - Upward flux integral `0..89 deg` (`0.145230`) against `0..90 deg` (`0.145274`): delta `0.000045` (negligible).
  - `gainAt` component-wise multiplication (`1 + 2 * AMBER`) yields `4.128 x` luminance on warm windows against `2.047 x` on cold windows (`2.016 x` asymmetry, shifting cold windows olive-green in `artifacts/review-1/crops/native_h09783_trunk_diff.png`).
  - Flat ray-sphere projection (`R = 16,000 + 2,252.43 m`) drops correlation to `0.5203..0.5941` because tower parallax shifts tall buildings across 49 m texels, confirming that 3D fragment directions are required.

### Attack B (live GPU: eastern trunk `lon = +35 deg` in reversed ascending order, north pole `89.5 deg`, antipode `180 deg` seam, and `/vj/city_glow` sweep)

- Command: `python3 tools/gpu_lock.py run --owner far-lights-review -- node three/scenes/synth_borg/tools/far_lights_page.mjs three/scenes/synth_borg/project/far-lights/artifacts/review-1/attack_b/plan.json` (16 shots, all `ok: true` and `0` errors; level 1, `artifacts/review-1/attack_b/results.json` and `sheet_attack_b.png`).
- Expected check: test generalization to an untested longitude in reversed height order, polar and `+-180 deg` wrap-seam stability, and live `/vj/city_glow` scaling of `streetGlow`.
- Output:
  - **`/vj/city_glow` control sweep on `street` (`city_glow: 0` against `city_glow: 1`)**: `streetGlow` linear sum rose `0.1880 -> 18.6077` (**`98.977 x`**) and peak rose `0.00169 -> 0.16745` (**`99.083 x`**), matching the exact double-counted quadratic product `11.0 x 9.0 = 99.0` instead of Blender's `11.0 x` (Finding 1).
  - **Eastern trunk (`lon = +35 deg`, reversed ascending `4.5 -> 8 -> 15 -> 30 km`, `0` fine patches)**: trunk spread `38.90 m` (`< 50 m`, passes). Linear correlation: `30 km` `0.8070`, `15 km` `0.8628`, `8 km` `0.8943`, **`4.5 km` `0.4650`** (Finding 4).
  - **North pole (`lat = 89.5 deg`, `19 km`)**: clean radial render, `3,974` spots, linear correlation `0.7256` with `code >= 12` and **`0.8666`** with `lin > 0` (Finding 4).
  - **Antipode seam (`lon = 180 deg`, `lat = 0`, `19 km`)**: `1,767` spots, no visible wrap seam across `1,013` seam edges (`seam_mean_abs_lin_diff: 0.2072` against `non_seam: 0.1824`), linear correlation `0.5874` with `code >= 12` (`0.7209` with A-gain) and **`0.8707`** (`0.9038` with A-gain) at nadir with `lin > 0` (Finding 4).

## Findings

1. **`streetGlow` double-counts `/vj/city_glow` and applies `look.emission` (blocker, fails Bar Line 1 / lead 04:05 (b))**
   - Code: `three/scenes/synth_borg/look.js:65-67`, `three/scenes/synth_borg/far.js:138-139, 205-206`, `three/scenes/synth_borg/shaping.js:27-31`, and `three/scenes/synth_borg/project/far-lights/proof/PROOF.md:53-70`.
   - Evidence: Attack B (`artifacts/review-1/attack_b/results.json`). Moving `/vj/city_glow` from `0` to `1` scales `streetGlow` (`base - glow0`) by `98.977 x` in linear sum (`0.1880 -> 18.6077`) and `99.083 x` in peak (`0.00169 -> 0.16745`).
   - Cause: `far.js:205` multiplies `streetGlow` by `far.cityGlow` (`0.17 + city_glow * 1.7`, `runtime.py:196`) and `far.brightness` (`0.45 + intensity * 1.13`, `runtime.py:193`), matching `materials.py:608`. Then `look.js:66-67` places `streetGlow(uv()).mul(street)` inside `windows` before `.mul(look.emission)`. Because `look.emission` includes `(0.2 + 1.6 * city_glow)` along with `level`, `beat`, `bass`, `build`, `drop_env`, `strobe`, `breakdown`, and triggers, `/vj/city_glow` scales `streetGlow` quadratically (`11.0 * 9.0 = 99.0` against Blender's `11.0`). Even at default controls, `look.js:67` multiplies `streetGlow` by an unlisted factor `0.936`, contradicting the factor table in `PROOF.md:57-70`. Add `streetGlow(uv()).mul(street).mul(float(1).sub(w))` after `.mul(look.emission)`.

2. **Mipmapping the `guide` distance field crushes `streetGlow` at distance (high, couples with Bar Line 1)**
   - Code and pictures: `three/scenes/synth_borg/far.js:97-105, 116, 195-197`; `artifacts/run-5/frames/base-street.png` and `glow0-street.png` crop `(540, 620, 480, 360)` (`artifacts/review-1/crops/native_base_street_glow_zone.png`, `native_glow_diff_street_scaled.png`); `base-roof.png` crop `(380, 200, 480, 360)` (`native_glow_diff_roof_scaled.png`).
   - Numbers: `guide` (`atlas.py:301`) stores `distance / 48 m` on a `2 m/texel` grid (`98 %` of texels equal `1.0`). Box-filtering `guide` into mipmaps drops peak glow at `250 m` from `0.1016` (mip `0`) to `0.0118` (mip `2`, `8.6 x` loss) and `0.0` at mip `3` (`16 m/texel`, `100 %` loss); at `600 m` (`roof`), mip `3` drops peak glow `920 x` (`0.2213 -> 0.00024`). In `run-5`, `tools/png_pair_diff.py` reports `0.0` mean luma difference between `base-street.png` and `glow0-street.png` (`10` pixels over `4` codes, `0` over `12`; `roof`: `4` pixels over `4` codes; `high`: `0` pixels over `0.01`).
   - What the eye sees: `base-street.png` and `glow0-street.png` look identical in full frames. Only at `20 x` linear amplification (`native_glow_diff_street_scaled.png`) do faint dashed blue pools appear along the distant curb (`y = 776..814`), and at `12 x` amplification on `roof` only a tiny amber streak shows (`y = 353..384`).
   - Cause: `far.js:116` loads `guide` through `halfTexture(...)`, which sets `generateMipmaps = true` and `LinearMipmapLinearFilter`. Averaging a distance field before evaluating `exp(-0.5 * (48 * d / width)^2)` erases narrow lamp runs at the exact distances (`distance > 83 m`) where `streetGlow` activates. Sample `guide` without mipmaps (`generateMipmaps = false`, `minFilter = THREE.LinearFilter`, or `.level(0)`).

3. **Probe cutoff `16000 + 3000` silently drops `115` batches of tall towers from `correlation` and `trunk` (medium, proof script defect)**
   - Code and pictures: `three/scenes/synth_borg/tools/far_lights_page.mjs:100`; `artifacts/run-5/frames/h09783.png` and `h09783.dir.f32`, crop `(1396, 140, 480, 360)` (`artifacts/review-1/crops/native_h09783_over3km_raw.png`, `native_h09783_over3km_mask.png`).
   - Numbers: `115` package batches contain vertices above `3,000 m` over `RADIUS`, up to `4,021.6 m` (`planet/Globe.west.1.1`). The probe sets `dir.a = 0` on `1,508` lit pixels (`858` inside the planet disk) at `h30000` (max linear `24.74`, max code `158.0`) and `5,498` lit pixels (`2,512` inside the disk) at `h09783` (max linear `27.06`, max code `170.7`). At `h04222`, `0` pixels are dropped (`hit = 100 %`).
   - What the eye sees: in `native_h09783_over3km_mask.png`, tall lit tower spires inside the city skyline turn solid magenta because the probe marks them as sky.
   - Cause: `far_lights_page.mjs:100` compares fragment radius against `16000 + 3000` instead of a ceiling above the tallest city vertex (for example `16000 + 5000`, still below the air bodies).

4. **Linear correlation at `4.2..4.5 km` relies on Night Exchange in the frame edge, and `code >= 12` mask restricts range at non-Exchange orbital views (medium, Attack B finding)**
   - Code and evidence: `three/scenes/synth_borg/far.js:32` (`W_RANGE`), `three/scenes/synth_borg/tools/far_lights.py:148`, `artifacts/review-1/attack_b/results.json`, and `run-5` spatial split (`h04222..h09783`).
   - Numbers: at `lon = +35 deg`, `e35-h04500` (`4,500 m`, `0` fine patches, `w = 0`) drops to `pearson_log = 0.4650` (`0.5445` on `lin > 0`). In `run-5`, `h04222` (`0.8067` overall) scores `0.1880` in the central disk and `0.3911` on `x < 1200`, passing `0.8` only because the 50 x brighter Night Exchange cluster (`b_p99 = 54.4`) sits on the right edge (`0.8576`). At `19 km` (`w = 1`) away from Night Exchange, `pole-n-19k` scores `0.7256` (`0.8666` with `lin > 0`) and `antipode-180-19k` scores `0.5874` (`0.7561` with `lin > 0`, `0.8707` at nadir, `0.9038` with A-gain).
   - Cause: two mechanisms act together. Below `~5 km`, `w` reaches `0` and coarse/planet geometry does not match the point-splatted `far/orbital.bin` without a bright Exchange anchor. At `19 km` away from Exchange, the PNG `code >= 12` mask truncates the lower brightness tail and channel A gain adds uncorrelated variance to RGB.

5. **`far_lights.py` and `far_lights_switch.py` leave `switch`, `features`, `night`, and `control_far_off` ungated in the exit status (low, proof gate weakness)**
   - Code: `three/scenes/synth_borg/tools/far_lights.py:424` and `three/scenes/synth_borg/tools/far_lights_switch.py:34-61`.
   - Evidence: Negative controls `4_swapped_switch_19k` and `5_zero_glow_district` both exited `0` even though `switch` flipped to `2.525` and `glow0-street` / `district0-roof` dropped to `0`. Running `far_lights_switch.py` on an empty directory exited `0` with `[]`.
   - Cause: `far_lights.py:424` checks only `correlation`, `spots_19km`, and `trunk`.

6. **Minor factual, tint, and rating-currency discrepancies (low)**
   - `PROOF.md:130` states "The descent frames (air off) are equal in the two runs". Between `run-5` and `run-6`, all `36` `.dir.f32` files are byte-identical, but all `60` descent `.lin.f32` files (`<= 3e-5`, plus `15` pixels up to `0.01` at `h04222`) and `58` of `60` descent `.png` files (`1..11` pixels, up to `12` codes at `h04222`) differ slightly. `base-roof` (`still=1&t=2`) also differs by `187` PNG pixels (`max 140` codes, `16.61` linear) and `night0-h10000` differs by `5.51` mean codes (`air.js` and `moving.js` changed between runs). The rounded linear noise floor is still `0.0`.
   - `far.js:167-170` (`gainAt`) multiplies tinted windows by `1 + 2 * AMBER`, giving warm windows `4.13 x` luminance gain against `2.05 x` on cold windows (`2.02 x` ratio) and turning cold trunk pixels olive-green (`artifacts/review-1/crops/native_h09783_trunk_diff.png`).
   - `night-blocks-round2.md` rated `run-3` frames (`DISTRICT = 0.25`, old glow), whereas `run-5` (`DISTRICT = 1.0`, updated `air.js`) shifts `night{0,1}` mean codes by `2.4..15.6` (`PROOF.md` discloses that `run-3` was rated, and `night_blocks` acts only where `w > 0`).

## Warnings

- **No frame budget and untrustworthy GPU timing**: `far-lights` has no GPU budget. In `run-5`, `far=1` adds `+0.49` to `+1.43 ms` median (`street 5.143 -> 6.428 ms`, `roof 5.113 -> 6.076 ms`, `high 5.459 -> 6.887 ms`, `orbit 7.923 -> 8.408 ms`). Every measurement in `run-5` and `run-6` ran with `fps_trustworthy: false` (`load_1m` `10.3..22.7`), and `run-6` GPU times (`off 10.22..18.97 ms`, `on 8.53..16.16 ms`) overlapped concurrent GPU contention (`off` slower than `on`). Quiet-machine timing belongs to `effect-prices` and `optimization`.
- **District light dominates close-range views (`95.7 %` at `street`)**: `base-street.png` has `mean_rgb = [86.7, 47.7, 25.3]` with flat clay-orange walls and undersides and `flat_black_bottom = 0.835` (`tools/png_stats.py`, `artifacts/review-1/crops/sheet1b_full_features_night.png`, `sheet2b_native_street_roof_probe.png`). Because `far/orbital.bin` stores total emitting face flux divided by ground area (emitting face area is `6.84 x` lit ground area), using raw `orbital.bin` as lower-hemisphere radiance `L` overstates reflected radiance until `lighting` or `materials` replaces or balances close-range indirect light.
- **Step at the first fine patch (for `approach`)**: confirmed from raw `run-5` frames (`h04222 -> h03845 -> h02000`): linear correlation drops `0.8067 -> 0.7720 -> 0.0420` and trunk spread reaches `60.66 m` within fine heights (`80.44 m` across all `30`).
- **Remaining switch flux gap (for `approach` and `geometry-coverage`)**: even after `g`, `geometry / far` stays `0.3464..0.4886` (`far` is `2.0..2.9 x` brighter than drawn geometry) because `g` ignores occlusion by dark roofs and walls.
- **Package far-image lattice (for `city-package` / `approach` stage 2)**: confirmed byte-identically (`autocorrelation 0.402` at `245.4 m` over `9.42 km`; visible dot lattice in `artifacts/review-1/crops/native_h30000_cluster.png`).

## Notes for the next round

- **Measured noise floor against round-1 start values**:
  - Linear correlation noise floor (`run-6` against `run-5`, `30` heights): `0.0000` (all `30` heights and all `22` non-fine heights).
  - Linear trunk centre-line noise floor: `0.000 m` across all `30` heights and `8` bins (tone-mapped: `0.010 m` bin difference, `0.000 m` spread difference).
  - Orbit 19 km spot count noise floor: `0` spots (`1,313` in both `run-5` and `run-6`, despite `air.js` changing `28,589` pixels).
  - `LIT = 12` code threshold (`far_lights.py:64`): linear correlation passes all `22` non-fine heights across pure linear thresholds `0.05`, `0.1`, and `0.2` (`min 0.8042..0.8195`), while `code >= 12` introduces range restriction away from Night Exchange (Finding 4). Consider replacing the PNG `LIT = 12` mask with a pure linear threshold or `lin > 0` for the linear table.
- **Required fixes for round 2**:
  1. Fix Finding 1 (`look.js:66-67`): move `streetGlow(uv()).mul(street).mul(float(1).sub(w))` outside `.mul(look.emission)` so `/vj/city_glow` `0 -> 1` scales `streetGlow` by `11.0 x` (not `99.0 x`) and `streetGlow` matches `materials.py:608`.
  2. Fix Finding 2 (`far.js:116` or `195`): disable mipmaps on `guide` so distance-field mipmapping does not erase `streetGlow` at `distance > 83 m`, and re-run `far_lights.py` (at least two runs for the noise floor) to verify the new `glow0` pixel differences and updated `PROOF.md` numbers.
  3. Fix Finding 3 (`far_lights_page.mjs:100`): raise the probe radius ceiling from `16000 + 3000` to `16000 + 5000` so tall towers up to `4,021.6 m` stay in `.dir.f32`.
  4. Tighten Finding 5 (`far_lights.py:424`, `far_lights_switch.py`) and correct the "descent frames are equal" sentence in `PROOF.md:130` (Finding 6).
- **Wish (non-blocking)**: add a unit test in `tests/kit_scene.test.mjs` covering `far.js` constants and `far_view.js` monotonicity/bounds, and update the `4` `far-lights` rows in `FEATURES.md` to `done` after round 2 acceptance.
