ACCEPTED

## Frozen bar comparison (round 2 vs round 1)

`### specimen` in `three/scenes/synth_borg/project/TODO.md` matches the verbatim copy recorded in `three/scenes/synth_borg/project/specimen/proof/review-1.md` with no change.

## State

- `git HEAD`: `112f85dfc7a9461c7d749b4427cf2b31a660775a` (branch `main`; matches `PROOF.md` line 3 `main` at `112f85df`)
- `load_1m`: `7.0` (`python3 tools/vj_status.py`)
- `fps_trustworthy`: `true` (no frame-rate measurement is part of this item)

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/pixel_check.py` | `765f76347d58e84fbf36ebafe21f9c3da8943be155a0a4afa8e1af7601278f5e` |
| `three/scenes/synth_borg/project/specimen/artifacts/frame-a.png` | `f9055d793783e1ce73cbe2ed9bd38e961a79f70d0ae1a9e29a57ecd6e38823f5` |
| `three/scenes/synth_borg/project/specimen/artifacts/frame-b.png` | `427e05c0a6e5fb0634a6af1f170fe9c27bed8bb1f6e4e4af0194a41168637f8e` |
| `three/scenes/synth_borg/project/specimen/artifacts/frame-c.png` | `aee5e6dc98f2004929d8a0581c812f01804cdf7487acaf03a5018f2d949ed01b` |
| `three/scenes/synth_borg/project/specimen/traces/run-1.json` | `5f4557b5dc3874acb2084e663ec70bb1b3871aae4b37be98231df921ccf18c6d` |
| `three/scenes/synth_borg/project/specimen/traces/run-2.json` | `5f4557b5dc3874acb2084e663ec70bb1b3871aae4b37be98231df921ccf18c6d` |
| `three/scenes/synth_borg/project/specimen/artifacts/review-2/run-1.json` | `5f4557b5dc3874acb2084e663ec70bb1b3871aae4b37be98231df921ccf18c6d` |
| `three/scenes/synth_borg/project/specimen/artifacts/review-2/run-2.json` | `5f4557b5dc3874acb2084e663ec70bb1b3871aae4b37be98231df921ccf18c6d` |

Script audit (`three/scenes/synth_borg/tools/pixel_check.py`, lines 1 to 29): unchanged from round 1 (`765f7634...`); reads PNG files with Pillow, computes Rec. 709 code-value luminance, counts pixels below `NEAR_BLACK = 12`, and computes consecutive pair mean absolute luminance differences with no cached reads, hardcoded values, or suppressed errors.

Provenance check against `studio/local/borg/`: `frame-a.png` equals `camera-0.jpg` (`0` differing pixels), `frame-b.png` equals `camera-3.jpg` (`0` differing pixels), and `frame-c.png` equals `camera-6.jpg` (`0` differing pixels), matching `PROOF.md` line 3.

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One command prints for each of the three frames the mean luminance and the share of near-black pixels, and for each pair in order the mean difference. | met | `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/frame-b.png three/scenes/synth_borg/project/specimen/artifacts/frame-c.png` (and independent checks with `tools/png_stats.py`, `tools/png_pair_diff.py`, and full-resolution `numpy`/`PIL`) | `artifacts/review-2/run-1.json`, `artifacts/review-2/frame_numbers.json` | `frame-a`: mean `15.875` (`png_stats.py`: `15.9`), near-black `<12`: `0.7468`; `frame-b`: mean `45.946` (`45.9`), near-black: `0.0285`; `frame-c`: mean `26.151` (`26.1`), near-black: `0.2245`; pairs: `(a,b) = 41.791` (`png_pair_diff.py`: `41.83`), `(b,c) = 33.267` (`33.38`) | `traces/run-1.json`: `frame-a` `15.875` / `0.7468`, `frame-b` `45.946` / `0.0285`, `frame-c` `26.151` / `0.2245`; pairs `41.791`, `33.267` |
| Every number in `PROOF.md` equals the output of the command. | met | Full float audit of `proof/PROOF.md` against `artifacts/review-2/run-1.json` and independent recomputation | `artifacts/review-2/run-1.json`, `artifacts/review-2/frame_numbers.json` | `0` unmatched floats across `PROOF.md` (all 12 float tokens match `run-1.json`: `15.875`, `0.7468`, `45.946`, `0.0285`, `26.151`, `0.2245`, `41.791`, `33.267`; image sizes `[1920, 1080]`) | `PROOF.md` lines 17, 24 to 31: `15.875`, `0.7468`, `45.946`, `0.0285`, `26.151`, `0.2245`, `41.791`, `33.267` |
| Each frame shows the city, with no black or stale picture and no repeated block pattern. | met | Stride-8 32x32 and 64x64 exact block-hash scan, 2D high-pass autocorrelation scan, exact provenance diff, full-frame view of `frame-c.png`, and native 1:1 crop inspection | `artifacts/review-2/frame_numbers.json`, `artifacts/review-2/crop_c_center_formerly_tiled.png`, `artifacts/review-2/crop_c_former_seam_tl.png`, `artifacts/review-2/crop_c_lower_right_city.png`, `artifacts/review-2/crop_b_bottom_vertical_edge.png` | `frame-c.png`: `0` duplicate 32x32/64x64 blocks, full-frame high-pass autocorr peak `0.0180`, center tile `[1,1]` peak `0.0704`, continuous skyscrapers and traffic with no seams; `frame-a.png` and `frame-b.png` unchanged and clean (the single stride-8 8px-shifted vertical overlap in `frame-b.png` at `(1152, 1040)`/`(1152, 1048)` is a uniform vertical concrete pillar face); all pairs distinct (`41.791`, `33.267`, `(a,c) = 29.043`) | `PROOF.md` line 17: all three frames show the city with no black or stale picture and no repeated block pattern |
| Two runs print the same numbers. | met | Two runs of `pixel_check.py` saved to `artifacts/review-2/run-1.json` and `artifacts/review-2/run-2.json`, plus `cmp -l traces/run-1.json traces/run-2.json` and `shasum -a 256` | `artifacts/review-2/run-1.json`, `artifacts/review-2/run-2.json` | Both review runs and both trace files share SHA-256 `5f4557b5dc3874acb2084e663ec70bb1b3871aae4b37be98231df921ccf18c6d` (`cmp` exit 0) | `PROOF.md` line 18: `traces/run-1.json` and `traces/run-2.json` equal by `cmp` |

## Earlier rounds

| Round 1 finding | Status | Round 2 evidence |
|---|---|---|
| 1. Repeated 96 x 96 block grid in `frame-c.png` at `(640, 420, 672, 384)` and provenance mismatch vs `camera-6.jpg` | `FIXED` | `frame-c.png` (SHA-256 `aee5e6dc...`) matches `studio/local/borg/camera-6.jpg` with `0` differing pixels; `0` duplicate 32x32 or 64x64 blocks; tile `[1,1]` high-pass autocorrelation dropped from `0.7690` to `0.0704`; native 1:1 crops `artifacts/review-2/crop_c_center_formerly_tiled.png` `(640, 420, 672, 384)` and `artifacts/review-2/crop_c_former_seam_tl.png` `(608, 388, 384, 384)` show continuous dark skyscrapers, roof trims, and traffic lights with no tiling or seams. |
| 2. Wrong `frame-a` near-black share (`0.8168` vs `0.7468`) in `PROOF.md` | `FIXED` | `PROOF.md` line 24 now reads `0.7468`, matching `traces/run-1.json`, `artifacts/review-2/run-1.json`, and full-resolution recomputation (`0.746799`). |
| 3. Rounded 1-decimal prose numbers in `PROOF.md` | `FIXED` | `PROOF.md` line 17 now quotes exact 3-decimal command outputs (`15.875`, `45.946`, `41.791`, `33.267`); automated float audit found `0` unmatched numbers. |

## Negative control and attack

### Negative control 1 (all-black copy of `frame-c.png`)
- Command: `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/frame-b.png three/scenes/synth_borg/project/specimen/artifacts/review-2/neg_black_c.png`
- Expected break: `neg_black_c.png` moves `mean` from `26.151` to `0.0`, `near_black` from `0.2245` to `1.0`, and pair `(b, c)` `mean_difference` from `33.267` to `45.946`.
- Output (`artifacts/review-2/neg_control_black_c.json`): `neg_black_c.png` reported `mean: 0.0`, `near_black: 1.0`, and pair `(b, c)` `mean_difference: 45.946`.

### Negative control 2 (stale duplicate frame in `frame-c` slot)
- Command: `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/frame-b.png three/scenes/synth_borg/project/specimen/artifacts/review-2/neg_dup_b_as_c.png`
- Expected break: replacing `frame-c.png` with a copy of `frame-b.png` drops pair `(b, c)` `mean_difference` from `33.267` to `0.0`.
- Output (`artifacts/review-2/neg_control_dup_c.json`): pair `(b, c)` `mean_difference` dropped to `0.0`.

### Attack (reversed order and unmeasured non-adjacent pair `(a, c)`)
- Command: `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-c.png three/scenes/synth_borg/project/specimen/artifacts/frame-b.png three/scenes/synth_borg/project/specimen/artifacts/frame-a.png` and `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/frame-c.png`
- Expected check: confirm pair symmetry under reversal and verify that non-adjacent frames `frame-a.png` and `frame-c.png` are distinct (not an A-B-A stale repeat).
- Output (`artifacts/review-2/attack_reversed.json`, `artifacts/review-2/attack_pair_ac.json`): reversed order preserved exact symmetric pair differences (`33.267`, `41.791`); non-adjacent pair `(frame-a.png, frame-c.png)` measured `mean_difference: 29.043` (`exact_eq_pixel_share: 0.00005`).

## Findings

None.

## Notes for the next round

- Item accepted; no next round required for `specimen`.
- Carried note from round 1 for future items reusing `pixel_check.py`: `pixel_check.py` only measures mean luminance, near-black share, and consecutive pair differences, so later items that need automated detection of repeated blocks or non-adjacent duplicate frames should pair it with autocorrelation and all-pairs checks.
