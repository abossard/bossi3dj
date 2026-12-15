REJECTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### specimen
Three frames of the Blender show, measured by the pixel check.
- Done when: one command prints for each of the three frames the mean luminance and the share of near-black pixels, and for each pair in order the mean difference.
- Done when: every number in `PROOF.md` equals the output of the command.
- Done when: each frame shows the city, with no black or stale picture and no repeated block pattern.
- Done when: two runs print the same numbers.
```

## State

- `git HEAD`: `112f85dfc7a9461c7d749b4427cf2b31a660775a` (branch `main`; matches `PROOF.md` line 3 `main` at `112f85df`)
- `load_1m`: `16.4` (`python3 tools/vj_status.py`)
- `fps_trustworthy`: `false` (no frame-rate measurement is part of this item)

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/pixel_check.py` | `765f76347d58e84fbf36ebafe21f9c3da8943be155a0a4afa8e1af7601278f5e` |
| `three/scenes/synth_borg/project/specimen/artifacts/frame-a.png` | `f9055d793783e1ce73cbe2ed9bd38e961a79f70d0ae1a9e29a57ecd6e38823f5` |
| `three/scenes/synth_borg/project/specimen/artifacts/frame-b.png` | `427e05c0a6e5fb0634a6af1f170fe9c27bed8bb1f6e4e4af0194a41168637f8e` |
| `three/scenes/synth_borg/project/specimen/artifacts/frame-c.png` | `117f8a9ec33a9b47f4ea4bd4c2c70a946216f71833f0fc905e7b7380fb84e8d8` |
| `three/scenes/synth_borg/project/specimen/traces/run-1.json` | `911c772053b7cced27ecdb17d765961257efdd75f2b423a80dc8eb37f633e434` |
| `three/scenes/synth_borg/project/specimen/traces/run-2.json` | `911c772053b7cced27ecdb17d765961257efdd75f2b423a80dc8eb37f633e434` |
| `three/scenes/synth_borg/project/specimen/artifacts/review-1/run-1.json` | `911c772053b7cced27ecdb17d765961257efdd75f2b423a80dc8eb37f633e434` |
| `three/scenes/synth_borg/project/specimen/artifacts/review-1/run-2.json` | `911c772053b7cced27ecdb17d765961257efdd75f2b423a80dc8eb37f633e434` |

Script audit (`three/scenes/synth_borg/tools/pixel_check.py`, lines 1 to 29): reads PNG files with Pillow (`convert("RGB")`), computes Rec. 709 code-value luminance (`0.2126*R + 0.7152*G + 0.0722*B`), counts pixels below `NEAR_BLACK = 12` (matches `docs/synth-borg.md`), and computes mean absolute luminance difference for consecutive pairs. No cached disk reads, no hardcoded outputs, no skipped frames, and no suppressed exceptions.

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One command prints for each of the three frames the mean luminance and the share of near-black pixels, and for each pair in order the mean difference. | met | `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/frame-b.png three/scenes/synth_borg/project/specimen/artifacts/frame-c.png` (and independent checks with `tools/png_stats.py`, `tools/png_pair_diff.py`, and full-resolution `numpy`/`PIL`) | `artifacts/review-1/run-1.json`, `artifacts/review-1/frame_numbers.json` | `frame-a`: mean `15.875` (`png_stats.py`: `15.9`), near-black `<12`: `0.7468`; `frame-b`: mean `45.946` (`45.9`), near-black: `0.0285`; `frame-c`: mean `30.763` (`30.7`), near-black: `0.2024`; pairs: `(a,b) = 41.791` (`png_pair_diff.py`: `41.83`), `(b,c) = 33.632` (`33.8`) | `traces/run-1.json`: `frame-a` `15.875` / `0.7468`, `frame-b` `45.946` / `0.0285`, `frame-c` `30.763` / `0.2024`; pairs `41.791`, `33.632` |
| Every number in `PROOF.md` equals the output of the command. | not met | Independent full-resolution recomputation in `.venv/bin/python` (`numpy`, `PIL`) compared against `proof/PROOF.md` lines 15, 22 to 29 | `artifacts/review-1/run-1.json`, `artifacts/review-1/frame_numbers.json` | `frame-a` near-black `0.7468` (unrounded `0.746799`); exact 3-decimal values `15.875`, `45.946`, `41.791`, `33.632` | `PROOF.md:22` reports `frame-a` near-black `0.8168` (`+0.0700` error); `PROOF.md:15` rounds four numbers to 1 decimal (`15.9`, `45.9`, `41.8`, `33.6`) |
| Each frame shows the city, with no black or stale picture and no repeated block pattern. | not met | Exact block-hash scan, 2D high-pass autocorrelation scan, provenance diff against `studio/local/borg/camera-*.jpg`, full-frame view, and native 1:1 crop inspection | `artifacts/review-1/frame_numbers.json`, `artifacts/review-1/crop_c_repeated_blocks_exact.png`, `artifacts/review-1/crop_c_repeated_seam_tl.png`, `artifacts/review-1/crop_c_source_tile_area.png` | `frame-c.png` box `(640, 420, 672, 384)`: 7 x 4 grid of 28 identical `96 x 96` tiles, `max_abs_err = 0`, `exact_match_share = 1.0`, high-pass autocorr `0.7690` at `(dx=96, dy=0)` in center 3x3 tile `[1,1]`; `frame-a` and `frame-b` have 0 exact duplicate 32x32 or 64x64 blocks (std >= 5) and no black or stale image | `PROOF.md:15` claims no repeated block pattern in `frame-a.png`, `frame-b.png`, `frame-c.png` |
| Two runs print the same numbers. | met | Two runs of `pixel_check.py` saved to `artifacts/review-1/run-1.json` and `artifacts/review-1/run-2.json`, plus `cmp -l traces/run-1.json traces/run-2.json` and `shasum -a 256` | `artifacts/review-1/run-1.json`, `artifacts/review-1/run-2.json` | Both review runs and both trace files share SHA-256 `911c772053b7cced27ecdb17d765961257efdd75f2b423a80dc8eb37f633e434` (`cmp` exit 0) | `PROOF.md:16`: `traces/run-1.json` and `traces/run-2.json` equal by `cmp` |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative control 1 (black frame)
- Command: `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/review-1/neg_black_b.png three/scenes/synth_borg/project/specimen/artifacts/frame-c.png`
- Expected break: `neg_black_b.png` (an all-zero RGB copy of `frame-b.png`) drops mean luminance to `0.0`, raises near-black share to `1.0`, and shifts both pair differences.
- Output (`artifacts/review-1/neg_control_black.json`): `neg_black_b.png` reported `mean: 0.0` (was `45.946`) and `near_black: 1.0` (was `0.0285`); pair differences shifted from `41.791` to `15.875` and from `33.632` to `30.763`.

### Negative control 2 (stale adjacent frame)
- Command: `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/review-1/neg_stale_a_copy.png three/scenes/synth_borg/project/specimen/artifacts/frame-c.png`
- Expected break: replacing `frame-b.png` with a copy of `frame-a.png` drives the first pair difference to `0.0`.
- Output (`artifacts/review-1/neg_control_stale.json`): first pair `mean_difference` dropped from `41.791` to `0.0`.

### Attack 1 (reversed order and A-B-A non-adjacent stale loop)
- Command: `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-c.png three/scenes/synth_borg/project/specimen/artifacts/frame-b.png three/scenes/synth_borg/project/specimen/artifacts/frame-a.png` and `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/frame-b.png three/scenes/synth_borg/project/specimen/artifacts/frame-a.png`
- Expected break: reversed order must preserve frame stats and pair symmetry; A-B-A tests whether `pixel_check.py` catches a non-adjacent repeated frame.
- Output (`artifacts/review-1/attack_reversed.json`, `artifacts/review-1/attack_aba_stale.json`): reversed order returned symmetric values (`33.632`, `41.791`). The A-B-A run returned `41.791` for both pairs and exit code `0`, confirming `pixel_check.py` does not flag non-adjacent stale repeats.

### Attack 2 (clean source frame vs tiled `frame-c.png` through `pixel_check.py`)
- Command: `.venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/frame-b.png studio/local/borg/camera-6.jpg`
- Expected break: test whether `pixel_check.py` reveals the repeated-block corruption in `frame-c.png`.
- Output (`artifacts/review-1/attack_clean_c6.json`): clean `camera-6.jpg` gave `mean: 26.151`, `near_black: 0.2245`, pair diff `33.267`. Corrupted `frame-c.png` gave higher `mean` (`30.763`), lower `near_black` (`0.2024`), and higher pair diff (`33.632`). `pixel_check.py` alone cannot detect repeated blocks and scores the tiled corruption as brighter and more distinct than the clean frame.

## Findings

1. **Repeated 96 x 96 block grid in `frame-c.png` (blocker, fails bar line 3)**
   - File and crop box: `three/scenes/synth_borg/project/specimen/artifacts/frame-c.png`, exact tiled box `(640, 420, 672, 384)` (kept in `artifacts/review-1/crop_c_repeated_blocks_exact.png`); top-left boundary crop `(608, 388, 384, 384)` (kept in `artifacts/review-1/crop_c_repeated_seam_tl.png`); source patch region `(1600, 580, 320, 320)` (kept in `artifacts/review-1/crop_c_source_tile_area.png`).
   - Numbers: 7 columns x 4 rows = 28 identical copies of a `96 x 96` px patch (`max_abs_err_vs_pure_tile = 0`, `exact_match_share = 1.0`, covering 258,048 pixels or 12.444% of the frame). High-pass 2D autocorrelation peaks at `(dx=96, dy=0)` with `corr = 0.7690` in center 3x3 tile `[1,1]` and `0.2405` full-frame.
   - What the eye sees: 28 exact copies of a slanted cyan/green light strip with pink window dots sit in a flat rectangular grid across the middle of the aerial cityscape, with hard 96 px seams between every tile and a sharp rectangular border slicing through the surrounding dark skyscrapers.
   - Cause: the `96 x 96` px patch at `(1776, 672, 96, 96)` in `studio/local/borg/camera-6.jpg` was tiled 7 x 4 times over `(640, 420, 672, 384)`. Outside that rectangle, `frame-c.png` differs from `studio/local/borg/camera-6.jpg` by 0 pixels (while `frame-a.png` matches `camera-0.jpg` and `frame-b.png` matches `camera-3.jpg` with 0 differing pixels). This also contradicts the provenance line in `PROOF.md:3`.

2. **Wrong `frame-a` near-black share in `PROOF.md` (blocker, fails bar line 2)**
   - File and line: `three/scenes/synth_borg/project/specimen/proof/PROOF.md:22`.
   - Numbers: `PROOF.md:22` prints `0.8168`. The proof command (`pixel_check.py`), `traces/run-1.json`, `traces/run-2.json`, and independent recomputation all yield `0.7468` (unrounded `0.746799`, difference `+0.0700`).
   - Cause: `PROOF.md:22` was not copied accurately from `traces/run-1.json` (which already contains `0.7468`).

3. **Rounded prose numbers in `PROOF.md` (minor, conflicts with literal bar line 2)**
   - File and line: `three/scenes/synth_borg/project/specimen/proof/PROOF.md:15`.
   - Numbers: line 15 states `mean luminance 15.9 to 45.9; pair differences 41.8 and 33.6`, while the command prints `15.875`, `45.946`, `41.791`, and `33.632`.
   - Cause: manual 1-decimal rounding in the summary table instead of quoting the exact command output.

## Notes for the next round

- Start values to replace with a measured noise floor: none. The `specimen` entry contains no numeric tolerance start values (all four lines are exact or binary checks).
- Wishes for a future round (not part of this round's frozen bar): add a repeated-block / autocorrelation check and all-pairs duplicate check to `pixel_check.py` (or a companion check), because mean luminance, near-black share, and consecutive pair differences alone do not detect tiled block corruption or non-adjacent stale frames.
- For round 2: replace `frame-c.png` with an unmodified Blender show frame, re-run `pixel_check.py` twice into `traces/run-1.json` and `traces/run-2.json`, and update every number in `PROOF.md` to match the command output exactly.
