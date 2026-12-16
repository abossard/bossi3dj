ACCEPTED

## Bar changes since round 1

The first `13` lines of `### far-lights` in `three/scenes/synth_borg/project/TODO.md` match the verbatim copy in `review-1.md` byte for byte (level 1, `artifacts/review-2/step2_custody.json`). Two lines were appended for round 2 (commits `00c52bc4` and `ca4ed6e2`):

```markdown
- Changed by the lead on 2026-12-16, 05:36, for round 2 (finding 4 of `far-lights/proof/review-1.md`; decision by information, the same reason as (b) of 01:52): the correlation line holds at each height where the far weight w is over 0; a height with w = 0 shows only geometry, and its numbers go to the warning for `approach`. No bright cluster may carry the number: the proof gives at each height the correlation of the whole frame and of the frame without the Night Exchange cluster (a mask that the proof defines), both 0.8 or more, and the same at a second place away from Night Exchange (for example lon +35 degrees) at 3 heights with w over 0. The lit-pixel mask is defined in linear light, not by a code value.
- Changed by the lead on 2026-12-16, 06:40, for round 2 (mail 344, `tools/far_lights_parts.py`, `artifacts/parts-1/parts.json`, level 2; decision by information): the correlation line tests the place of the far light, so it is measured on the far light before the four look parts that change brightness and not place (gain of channel A, district light, `night_blocks`, view weight g), at each height where w at the nadir is 0.5 or more: whole frame, without the Night Exchange cluster, and at the second place, each 0.8 or more. The four parts keep their own checks (the `night_blocks` rating, the conditions of g of 01:10, the district share). The proof also gives the correlation with all parts on, for each height, as a second table. Heights with w at the nadir under 0.5 show mostly geometry: their numbers go to the warning for `approach` and `city-package` (the geometry layout does not match the far image away from Night Exchange). The trunk line stays on the full look.
```

## State

- `git HEAD`: `b62dc1ba94c0e7d5e095d615d7d0fb5fa20437c5` (level 1). This matches `PROOF.md` (`b62dc1ba` plus the uncommitted files of `three/scenes/synth_borg/`).
- `load_1m`: `20.2` at Step 1 (`python3 tools/vj_status.py`, level 1).
- `fps_trustworthy`: `false` at review start (Blender pid `1961` running without runtime, load `20.2`; this item has no frame-rate bar).
- Built files against source on disk: `dist/scene/{far,far_view,look,scene,shaping,frame}.js` match their source files in `three/scenes/synth_borg/` byte for byte (level 1, `artifacts/review-2/step2_custody.json`).
- Traces against artifacts: `traces/run-9.txt` and `traces/run-10.txt` match `artifacts/run-{9,10}/far_lights.json` (`lines` and `gpu` exact equality). All `141` shot JSON files in `run-9` and all `141` in `run-10` record `ok: true`, `complete: true`, and `0` console or streaming errors. All `16` measure JSON files hold `600` non-null `scene` samples and `0` errors (level 1).

### SHA-256 chain of custody

The full manifest of `20` scripts and docs, `50` traces, and `2,463` artifacts sits in `artifacts/review-2/step2_custody.json` and `artifacts/review-2/artifact_hashes.json` (level 1). Key files:

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/far_lights.py` | `e08c666fa36b875116517b27c868afca96b40e1265f99b10ab43c146bb3fbad7` |
| `three/scenes/synth_borg/tools/far_lights_page.mjs` | `fd4637fa123906eb0af3d3f053513395381f2fefbf1b323d1aa9aabbbfe1e363` |
| `three/scenes/synth_borg/tools/far_lights_switch.py` | `9a20dcbb08d263008ec3eba7f1c23e3520b1c3b272048cf26e1dc57070cfc82d` |
| `three/scenes/synth_borg/tools/far_lights_negative.py` | `388d2ee8f50416658944dbc2e23e9ea6b7e4770dc38b3be3ea156858973bb8b0` |
| `three/scenes/synth_borg/tools/far_lights_parts.py` | `e6d4499bee899d14b0aeb7df3a899483b3d272493e6e43253f46588847674178` |
| `three/scenes/synth_borg/tools/far_lights_view.py` | `4b4be012eda6de6467da1e648bcf23177f5be339a6a971a9fe0f1e0029a76c66` |
| `three/scenes/synth_borg/tools/far_lights_lattice.py` | `9482ab226b99e0fab5df842aedeb223d53ed22425578eacd11e6990598735b61` |
| `three/scenes/synth_borg/far.js` | `6533a1cbd95c76ac6e34098fe8b6d2983f3ea1776549e6be6a676c12a55e50aa` |
| `three/scenes/synth_borg/far_view.js` | `9816c6b91f3c23c0a9a8a804d5657462f06c75c046c379d6fdcf338556ec5b80` |
| `three/scenes/synth_borg/look.js` | `b1285a894c4f19acaabffd77c0d02dc4dfe137eaa586c190e17f87abac07a9de` |
| `three/scenes/synth_borg/scene.js` | `485b138a35ec3ab159a9170c825004ed5cdc41c32ba317c05e2267ec2ac2fde6` |
| `three/scenes/synth_borg/shaping.js` | `c23365d3fc8e4330b6592699388ba921bd70ffeb30dbfc54e1280fb4e432ac87` |
| `three/scenes/synth_borg/tests/kit_scene.test.mjs` | `ff319625cf33813e6bec0753acd48fe71bca4a47e21b5398cd585461b08bdffd` |
| `proof/PROOF.md` | `b3aeb2feaa0053daa393b5694e637dd9d5c88a2f666c4f24dc976f8954a81b66` |
| `traces/run-9.txt` | `661664834a4614151785fb33f81f0bb2e2f16a1aee9d576773751da7392970f0` |
| `traces/run-10.txt` | `1cdfa28b5f889ef292f97f3b8174c4c5ac7c88277d237bd050f31c4332ab98a2` |
| `traces/negative-2.json` | `427f847907a8e56db5b4c19358661744811d788073b95539cdb2dd682acce9d4` |
| `traces/parts-1.txt` | `75e6b07228d686d218ec81367af08899e96a397eb98ef7bb4072c410f4a18014` |
| `artifacts/run-9/far_lights.json` | `5521570c8dec432ab8a6c5afd55e0cc11ca79b43bdfbbf414226efc938736414` |
| `artifacts/run-10/far_lights.json` | `b765b66affc184b75b0971460a65a58f17302b7688c8aed96c190537383aae0c` |
| `artifacts/run-{9,10}/switch.json` | `e59cf1e31456f63ba66e61b1723d7782318d7d903c5a6847de3aa1b283c961d2` |
| `artifacts/parts-1/parts.json` | `2426351bdec98e113b14295b72cdbe565d00719bb9560f46761a517b15cc4f32` |
| `artifacts/run-9/frames/orbit.png` | `4109a1f63aed543d41c783c58a40e6b48070a9b3ad0acf07e4e19ab8fb492bbf` |
| `artifacts/run-9/frames/orbit-far0.png` | `17b0c428612c9a38e65d90ed370b5a90597d59b4b59fb7991f9d09d674f502` |
| `artifacts/run-9/frames/h30000-plain.png` | `707ed1f6cfb387ab12d0e6d05b4a45bc051be0d3bee6dd956a5d6a4ccc8e2530` |
| `artifacts/run-9/frames/e30000-plain.png` | `cec7b1ece0529a8893e7df0cb4bb9e92924245f72b38ebec979899bb66b1c650` |
| `artifacts/run-9/frames/base-street.png` | `086cf655006bea3502e2972ea622056b34993e4b96a0619074cbeae5f88a03b3` |
| `artifacts/run-9/frames/glow0-street.png` | `d14c49c534113c81b5d51926db3041653c765c73303b281de38c6bb1b1e8ac44` |
| `artifacts/run-9/frames/district0-street.png` | `ff8d3cfdae3ddc54bb9335c098a004e76367a791abe67e79dbc7748bb0c74bdf` |

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| Ground, planet, and coarse batches show `far/orbital.bin` far light and district light as TSL graphs, and the street shows its glow from a distance (`materials.py:591-608`); lead 04:05 (b) street glow factors from Blender source; lead 04:05 (c) `DISTRICT` Lambert rule and shares at each stored pose. | met | Source audit of `far.js`, `look.js`, `scene.js`, `materials.py`, and `runtime.py`; independent recomputation of `features`; live `/vj/city_glow` (`0` and `1`) and `/vj/level` (`0` and `1`) sweeps under `gpu_lock.py`; native 1:1 crop inspection. | `artifacts/review-2/step3_recomputed.json`, `artifacts/review-2/attack_b/results.json`, `artifacts/review-2/crops/sheet2_native_r2.png` | All shell batches (`ground`, `planet`, `coarse`, `fine`, `local`) use `farLight` and `districtLight`. `look.js:68-69` adds `streetGlow * street * (1 - w)` after `.mul(look.emission)` and `far.js:128-131` disables mipmaps on `guide`. Live `/vj/city_glow` `0 -> 1` scales `streetGlow` by `10.9999 x` (`max: 10.9978 x`, exact match to Blender `11.0 x`), and `/vj/level` `0 -> 1` scales `streetGlow` by `1.0000 x` while scaling base city light `6.8815 x`. Glow pixels over `0.01`: `street 155` (max `0.0516`), `roof 27` (max `0.0800`), `high 0` (max `0.0011`). District linear shares: `street 0.9570`, `roof 0.6312`, `high 0.6589`, `orbit 0.0166` (`0` mismatches). Level 1. | `street 155` (max `0.0516`), `roof 27` (max `0.0800`), `high 0` (max `0.0011`); district shares `0.957`, `0.631`, `0.659`, `0.017`. |
| One command renders 30 heights from 30 km to 2 km with frozen inputs; linear correlation `0.8` or more on far light before the four look parts where `w` at nadir `>= 0.5`, whole frame, without Night Exchange cluster, and at a second place (`lon +35 deg`, 3 heights), linear lit mask (lead 05:36, 06:40); full-look and tone-mapped tables and noise floor included; frame at 19 km holds `200` or more separate light spots. | met | Independent NumPy and PIL recomputation from raw `run-9`, `run-10`, and `parts-1` files; independent flood-fill spot counter; `tools/png_stats.py` and `tools/png_pair_diff.py`; visual verification of `outside_exchange` mask overlay; live `PLAIN` Attack B on North Pole, Antipode, and Southern Hemisphere. | `artifacts/review-2/step3_recomputed.json`, `artifacts/review-2/step4_numbers.json`, `artifacts/review-2/attack_b/results.json`, `artifacts/review-2/crops/sheet2_native_r2.png` | `0` mismatches across all `30` descent heights, all `3` east heights, both `run-9` and `run-10`, and all `18` `parts-1` rows. Descent (`13` heights with `w_nadir >= 0.5`, `30 km` to `9,783 m`): smallest `plain` whole `0.9164`, outside Exchange `0.8612`. East `+35 deg` (`3` heights): smallest `plain` whole `0.9132`, outside Exchange `0.8656`. Noise floor `0.0000` on every table. Orbit spots: `1,315` in both runs (`control_far_off: 0`). Untested global `PLAIN` Attack B: North Pole `0.9742`, Antipode `0.8955` (`0` seam), Southern Hemisphere `0.9277`. Level 1. | Descent `13` heights `0.9164 / 0.8612`; East `3` heights `0.9132 / 0.8656`; floor `0`; orbit spots `1,315` (control `0`). |
| Amber trunk keeps its place: centre line across heights down to the first fine patch moves by less than `50 m` (linear, full look, lead 01:52, 04:05, 06:40), with noise floor and tone-mapped table. | met | Independent recomputation of all `8` bins across all `30` heights in `run-9` and `run-10`, plus `h09783` trunk RGB hue purity check and native 1:1 diff crop. | `artifacts/review-2/step3_recomputed.json`, `artifacts/review-2/step4_numbers.json`, `artifacts/review-2/crops/native_h09783_trunk_diff_r2.png` | `0` mismatches across all `480` bin values in both runs. Linear spread without fine: `36.92 m` (`< 50 m`), with fine `56.07 m`, all `30` heights `56.07 m`, noise floor `0.000 m`. Tone-mapped without fine: `48.43 m`, all `69.25 m`, floor `0.000 m`. Trunk gain hue check: `0` green pixels (`R/G` p50 `5.890`, p95 `6.056` against amber `6.056`). Level 1. | Linear `36.92 m` without fine (`56.07 m` with fine and all, floor `0`); tone-mapped `48.43 m` (`69.25 m` all, floor `0`). |
| `night_blocks`: frames with and without the graph at the same poses from orbit to roof height, and their visual rating (lead 01:52, 04:05: graph stays as default). | met | Independent recomputation of all `6` `night` pairs in `run-9` and `run-10`, verification of `night` gate, and round-2 rating provenance check (`run-3` frames noted explicitly in `PROOF.md`). | `artifacts/review-2/step3_recomputed.json`, `artifacts/review-2/neg_ctrl/results.json` | `night=1` is default (`far.js:46`). Blind `shot-reviewer` rounds `1` and `2` both recorded `with 2, without 0, equal 4`. `run-9` pairs differ only in `night=0` against `night=1`: `orbit` spots `948 / 1,315`, Laplacian `4.316 / 5.683`, `190,184` pixels over `4`; `h10000` Laplacian `5.669 / 9.877`; `high` and `roof` `0` changed pixels. Level 1. | Rating rounds `1` and `2`: with `2`, without `0`, equal `4`; `orbit` spots `948 / 1,315`, `190,184` pixels over `4`, `high` and `roof` `0`. |
| Scene GPU time with this part off and on: median and 95th percentile of `600` frames, with machine load. | met | Independent NumPy recomputation from all `16` raw `measure/{off,on}/*-measure.json` files in `run-9` and `run-10`, plus `fps_trustworthy` check. | `artifacts/review-2/step3_recomputed.json`, `artifacts/review-2/step2_custody.json` | `0` mismatches across all `16` files (`600` samples and `0` errors each). `run-9` off / on median (p95) ms: `street 10.304 (10.793) / 12.243 (12.318)`, `roof 10.219 (10.632) / 12.115 (12.186)`, `high 12.370 (12.430) / 14.490 (14.968)`, `orbit 18.893 (19.256) / 21.481 (21.927)`. `run-9` holds `6/8` `fps_trustworthy: true` (`run-10`: `0/8`; see Finding 1). Level 1. | Exact match on all `run-9` and `run-10` medians, p95 values, and `load_1m` ranges. |
| Proof shows each row of `FEATURES.md` that names `far-lights`, with a frame crop or a number. | met | Grep of `FEATURES.md` and verification of all `4` named rows against recomputed `run-9` numbers. | `artifacts/review-2/step3_recomputed.json` | All `4` rows in `FEATURES.md` (`160..163`) appear in `PROOF.md` Line 6 with exact reproduced `run-9` numbers. Level 1. | All `4` rows covered with `run-9` numbers. |
| View weight `g` (lead 01:10, 4 conditions): one `g(view angle)` table, deterministic fit tool, switch step before and after `g` at 6 heights, upward flux share against geometry with difference. | met | Hash check against unchanged `far_lights_view.py` and `far_view.js`; two fresh runs of `far_lights_switch.py` on `run-9/frames` plus empty-dir exit check. | `artifacts/review-2/switch-repeat-{1,2}.json`, `artifacts/review-2/step3_recomputed.json` | `far_lights_view.py` and `far_view.js` SHA-256 hashes match Round 1 byte-identical repeats. Both fresh runs of `far_lights_switch.py` match `run-9/switch.json` byte for byte (`before g`: `0.0816..0.0571`; `after g`: `0.4874..0.3464`); empty directory exits `1`. Upward share `0.14523` against `0.521997` (`diff -0.376767`). Level 1. | Byte-identical `g`, switch ratios `0.0571..0.0816` before and `0.3464..0.4874` after, upward share `0.145` against `0.522` (`diff -0.377`). |

## Earlier rounds

All `6` findings from `review-1.md` are resolved (level 1):

1. **`streetGlow` double-counted `/vj/city_glow` and applied `look.emission` (round-1 blocker)**: **FIXED**. `look.js:68-69` now adds `streetGlow(uv()).mul(street).mul(float(1).sub(w))` after `.mul(look.emission)`. Live Attack B (`artifacts/review-2/attack_b/results.json`) measured `/vj/city_glow` `0 -> 1` scaling at `10.9999 x` in sum and `10.9978 x` in peak (exact match to Blender `11.0 x`), and `/vj/level` `0 -> 1` scaling on `streetGlow` at `1.0000 x` while base city light scaled `6.8815 x`.
2. **Mipmapping the `guide` distance field (`far.js:116`)**: **FIXED**. `far.js:128-131` sets `guide.value.generateMipmaps = false` and `guide.value.minFilter = THREE.LinearFilter` with `0` WebGPU console errors. `street` glow rose `127 -> 155` pixels over `0.01` (`max 0.0443 -> 0.0516`) and `roof` rose `26 -> 27` (`max 0.0749 -> 0.0800`).
3. **Probe ceiling `16000 + 3000` dropped `115` batches of tall towers (`far_lights_page.mjs:100`)**: **FIXED**. `far_lights_page.mjs:109` raises the ceiling to `16000 + 4400` (above the tallest city vertex `4,021.6 m` and below the Limb at `20,820 m`). Dropped bright pixels fell from `1,508` (`h30000`) and `5,498` (`h09783`) to `0` across `h30000`, `h09783`, `h04222`, `e30000`, `e15000`, `e11000`, and all `3` global Attack B poses (`1` single pixel at `h18808`), visually confirmed in `artifacts/review-2/crops/native_h09783_probe4400_check.png` (`0` magenta pixels at box `(1396, 140, 480, 360)`).
4. **Correlation carried by Night Exchange and `code >= 12` mask**: **FIXED**. Lead lines `05:36` and `06:40` froze the linear lit mask (`lin > 0`), `outside_exchange` mask (`max(|x|, |y|) > 3,950 m`, verified visually in `native_h30000_exchange_mask.png` and `native_e30000_exchange_mask.png`), second place (`lon +35 deg`), and `PLAIN` far-light bar at `w_nadir >= 0.5`. All `13` descent heights (`>= 0.8612` outside Exchange), all `3` east heights (`>= 0.8656`), and all `3` untested global Attack B poses (`0.8955..0.9742`) pass `0.8`.
5. **Ungated `switch`, `features`, `night`, and `control_far_off` lines, plus empty-dir `far_lights_switch.py`**: **FIXED**. `far_lights.py:372-391` gates all `4` lines in the exit status and `far_lights_switch.py:62-63` exits `1` on an empty directory (verified: `rc = 1`). All `7` faulted negative controls in `artifacts/review-2/neg_ctrl/results.json` exit `1` on their target lines.
6. **Minor factual, tint, and rating-currency items**: **FIXED**. `PROOF.md:65` corrects the descent frame difference statement; `far.js:176-179` (`gainAt`) adds pure amber proportional to luminance (`0` green pixels in `h09783` trunk diff, `native_h09783_trunk_diff_r2.png`, trunk spread improved `40.45 -> 36.92 m`); `PROOF.md:187` explicitly states that rating round 2 used `run-3` frames.

## Negative control and attack

### Negative controls (real proof command on faulted copies of `run-9`)

- Command: `.venv/bin/python three/scenes/synth_borg/tools/far_lights.py --out three/scenes/synth_borg/project/far-lights/artifacts/review-2/neg_ctrl/<case> --skip-frames --skip-measure` on `8` hardlinked copies of `run-9` (level 1, output in `artifacts/review-2/neg_ctrl/results.json`).
- Expected break: `0_clean` exits `0` with `0` failed lines; every faulted copy exits `1` and fails the targeted line.
- Output:
  - `0_clean`: exit `0`, `failed_lines: []`.
  - `1_swapped_switch_19k` (`w0-h19000.lin.f32` swapped with `w1-h19000.lin.f32`): exit `1`, `failed_lines: ["switch"]`, `ratio_all: 0.3957 -> 2.527`.
  - `2_zero_glow_district` (`base-street` overwritten with `glow0-street`, `base-roof` overwritten with `district0-roof`): exit `1`, `failed_lines: ["features"]` (`roof: 0.0`, `street glow: 0`).
  - `3_black_e30000_plain` (all-zero `e30000-plain.lin.f32`): exit `1`, `failed_lines: ["correlation_east"]`.
  - `4_black_h09783_plain` (all-zero `h09783-plain.lin.f32`): exit `1`, `failed_lines: ["correlation"]`.
  - `5_tampered_night_query` (`night=0` changed to `night=1` in `night0-orbit.json`): exit `1`, `failed_lines: ["night"]`.
  - `6_shifted_h09783_trunk` (`h09783.lin.f32` rolled down `20 px`): exit `1`, `failed_lines: ["trunk"]`, `largest_spread_m_without_fine: 36.92 -> 75.21 m`.
  - `7_orbit_far0_eq_orbit` (`orbit-far0.png` overwritten with `orbit.png`): exit `1`, `failed_lines: ["spots_19km"]` (`count: 0`; `control_far_off` stayed `0`, see Finding 3).

### Attack (live GPU: `/vj/city_glow` and `/vj/level` isolation on `streetGlow`, plus 3 untested global `PLAIN` poses)

- Command: `python3 tools/gpu_lock.py run --owner far-lights-review -- node three/scenes/synth_borg/tools/far_lights_page.mjs three/scenes/synth_borg/project/far-lights/artifacts/review-2/attack_b/plan.json` (11 shots, all `ok: true` and `0` errors; level 1, `artifacts/review-2/attack_b/results.json`).
- Expected check: verify exact linear `/vj/city_glow` scaling (`11.0 x`), zero `/vj/level` bleed into `streetGlow` (`1.0 x`), and global `PLAIN` far-light alignment across untested polar, antipodal (`+-180 deg` seam), and southern-hemisphere views with `0` dropped tall-tower pixels.
- Output:
  - `/vj/city_glow` `0 -> 1` on `street`: `sum_glow` `1.0037 -> 11.0406` (**`10.9999 x`**), `max_glow` `0.00922 -> 0.10140` (**`10.9978 x`**), matching Blender `11.0 x`.
  - `/vj/level` `0 -> 1` on `street`: `sum_glow` `5.6207 -> 5.6207` (**`1.0000 x`**), `max_glow` `0.05162 -> 0.05162` (**`1.0000 x`**), while `base_sum` scaled `6.8815 x`.
  - `pole-n-19k-plain` (`lat 89.5 deg`, `19 km`): `pearson_log = 0.9742` (`325,069` texels, `100 %` outside Exchange, `0` dropped `nohit` pixels).
  - `antipode-180-19k-plain` (`lon 180 deg, lat 0`, `19 km`): `pearson_log = 0.8955` (`182,600` texels, `0` dropped pixels, `0` wrap seam across `1,018` seam edges: `seam_mean_diff 0.7286` against `non_seam 0.8021`).
  - `south-w110-15k-plain` (`lon -110 deg, lat -35 deg`, `15 km`): `pearson_log = 0.9277` (`180,595` texels, `0` dropped pixels).

## Findings

No blocker prevents acceptance. Three minor non-blocking notes sit in prose, a docstring, and a control helper:

1. **`PROOF.md:214` overstates `fps_trustworthy: false` for `run-9`**
   - File and line: `three/scenes/synth_borg/project/far-lights/proof/PROOF.md:214`.
   - Evidence: `artifacts/review-2/step2_custody.json` and `traces/run-9.txt`. `PROOF.md:214` writes "`fps_trustworthy` is false in every measure", whereas `6` of `8` `run-9` measures (`off/street`, `off/orbit`, and all `4` `on/*` poses; `load_1m` `6.1..9.0`) record `fps_trustworthy: true`. All `8` `run-10` measures record `false` (`load_1m` `16.2..32.7`).
2. **Stale docstring line in `far_lights_page.mjs:14`**
   - File and line: `three/scenes/synth_borg/tools/far_lights_page.mjs:14`.
   - Cause: the header comment still states `within 3 km of the Planet surface`, while line `109` uses `16000 + 4400` (`4.4 km`).
3. **`control_far_off` gate compares `orbit-far0.png` against itself (`far_lights.py:338, 381`)**
   - File and line: `three/scenes/synth_borg/tools/far_lights.py:338, 381`.
   - Evidence: negative control `7_orbit_far0_eq_orbit` (`artifacts/review-2/neg_ctrl/results.json`). Calling `spots(png, png)` returns `0` for any image because `code >= 2 * off` is always false when `code == off`. The companion `spots_19km` gate still catches a lit `orbit-far0.png` (`exit 1`, `spots: 0`).

## Warnings

- **No frame budget and elevated baseline GPU time**: `far-lights` has no GPU budget. In `run-9` (`6/8` `fps_trustworthy: true`) and `run-10` (`0/8`), `far=1` adds `+1.86` to `+2.59 ms` median (`street 10.30 -> 12.24 ms`, `roof 10.22 -> 12.12 ms`, `high 12.37 -> 14.49 ms`, `orbit 18.89 -> 21.48 ms`). As `PROOF.md` notes, baseline GPU times (`far=0`) doubled between `run-5` (`5.14 ms`) and `run-6..10` (`10.3 ms`) from an unmeasured external change. Quiet-machine budgeting belongs to `effect-prices` and `optimization`.
- **Heights with `w` at nadir under `0.5` (for `approach` and `city-package`, lead 06:40)**: below `9,783 m`, `plain` correlation without Night Exchange falls from `0.9329` (`8,911 m`) to `0.5353` (`4,222 m`) and `0.1652` (`2,000 m`) because drawn geometry replaces the far image.
- **Full-look correlation without Night Exchange**: under all four look parts, high-altitude correlation outside Exchange sits at `0.7599..0.7929` (`30..17 km`) and `0.7557` (`e30000`), as decomposed and independently verified in `artifacts/parts-1/parts.json` (`0` mismatches).
- **Close-range district light dominance (`95.7 %` at `street`)**: unchanged (`base-street.png` mean luma `52.1`, `flat_black_bottom = 0.835`, `tools/png_stats.py`); `lighting` and `materials` will balance close-range indirect light.
- **Fine-patch switch step (`approach`)**: trunk spread reaches `56.07 m` across the `8` heights with fine patches (`3,845..2,000 m`).
- **Switch flux gap (`approach`, `geometry-coverage`)**: after `g`, `geometry / far` stays `0.3464..0.4874` (`far` is `2.0..2.9 x` brighter than drawn geometry).
- **Far-image lattice (`city-package`, `approach` stage 2)**: autocorrelation `0.402` at `245.4 m` (`traces/lattice-1.json`).

## Notes for the next round

- **Measured noise floor (round 2, `run-10` against `run-9`)**: `0.0000` across all `30` descent heights and `3` east heights for `plain`, `linear`, and `tone_mapped` correlation (whole and outside Exchange); `0.000 m` across all `30` heights and `8` bins for both linear and tone-mapped trunk centre lines; `0` spots on `orbit` (`1,315` in both runs).
- **Post-acceptance housekeeping (wish)**: update the `4` `far-lights` rows in `three/scenes/synth_borg/project/FEATURES.md` (lines `160..163`) to `done`, fix the stale `3 km` comment in `far_lights_page.mjs:14`, and correct the `fps_trustworthy` sentence in `PROOF.md:214` (the reviewer does not edit `FEATURES.md`, proof scripts, or `PROOF.md`).
