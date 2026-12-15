REJECTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### references
The pictures that the result is judged against.
- Done when: one index lists every reference file with source, licence, height band (orbit, high flight, roof height, street) and camera data where known. Each band has five or more real night photographs.
- Done when: one command prints for each band the share of near-black pixels, the luminance spread, and the spacing and colour of lights.
- Done when: two runs print the same table.
- Sources: the mood folder `/Users/abossard/Downloads/mood` (11 files) and `studio/local/synth-borg/city-references`.
```

## State

- `git HEAD`: `112f85dfc7a9461c7d749b4427cf2b31a660775a` (branch `main`). `proof/PROOF.md` line 3 states only the date `2026-12-15` and omits `git HEAD`.
- `load_1m`: `10.3` (`python3 tools/vj_status.py`).
- `fps_trustworthy`: `false` (no frame-rate measurement belongs to this item).

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/reference_fetch.py` | `38d7712863b8265b5306a6a98cae1fe73ea29ad99938f1c61a1b0d49983ccbfa` |
| `three/scenes/synth_borg/tools/reference_index.py` | `3e9fe98f8b4572400d0e88dfca5bed50680d78ec925400ce3c31575a41984c76` |
| `three/scenes/synth_borg/tools/reference_stats.py` | `ffcf1e58e07b49d0c63340a7d1c1d361ac78bdbafbe065d615b7c99bb190f322` |
| `proof/PROOF.md` | `15b073085d3944054713628d2a6166eb4de91638a067bb5f3df9ec1527bcd1a8` |
| `proof/INDEX.md` | `7d3e33775748bb179b9996c895c8c5a4a5fd3a23a1bfb505dd280cd222b4d12a` |
| `traces/stats-run1.txt` | `051ea7a5ee8ced66f6d4951320738ee2fefd9a730fe6ed3f2cff44155c3fc290` |
| `traces/stats-run2.txt` | `051ea7a5ee8ced66f6d4951320738ee2fefd9a730fe6ed3f2cff44155c3fc290` |
| `traces/stats-run1.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `traces/stats-run2.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `artifacts/review-1/stats-run1.txt` | `051ea7a5ee8ced66f6d4951320738ee2fefd9a730fe6ed3f2cff44155c3fc290` |
| `artifacts/review-1/stats-run2.txt` | `051ea7a5ee8ced66f6d4951320738ee2fefd9a730fe6ed3f2cff44155c3fc290` |
| `artifacts/commons-iss-night/ISS-30_City_lights_of_Dubai,_United_Arab_Emirates.jpg` | `4caf212eed977ecbc948dd5339e2a6dab99efe1a24d34f8d0a87b8eac4074e6a` |
| `artifacts/commons-iss-night/ISS-53_New_York_City,_Night_Lights.jpg` | `08184143b9efb223714d10784795ca61bfe879fd6299acce069fc700a76e790f` |
| `artifacts/commons-iss-night/ISS-62_City_lights_of_Mumbai_to_Goa,_India.jpg` | `6629e0d2d8bcbac48183cf6b352ce268f1364e4f8de1cd7afa5b4e9e5e493f6c` |
| `artifacts/commons-iss-night/ISS-67_City_lights_of_Curitiba,_Brazil.jpg` | `b7b147478a65d65c6d4b8ecd4b520715dfd52ec29548c28942e2f6fd3116d596` |
| `artifacts/commons-iss-night/ISS-67_City_lights_of_Rio_De_Janeiro,_Brazil.jpg` | `d80952eb76797c77fa71065a8884989ac223cd580f7b149b51c54d6bc1a5abcf` |
| `artifacts/commons-iss-night/SOURCE.json` | `8fd343e66bd864dee988769f7b69d7dcb5732602008fea925c461e5cd66140b9` |
| `artifacts/commons-iss-night/The_city_lights_of_Miami,_Florida_(iss072e399013).jpg` | `ab9818d62c7931faeedede51c58cd9a9d4279ec804670b7886fe583ba1067ab3` |
| `artifacts/commons-iss-night/Windy_City_of_Lights_(153622).jpg` | `22f7b7aa8a93f885780d092772ad65fdbe7551cfa2d529ffffa2dd0fe3f29594` |
| `artifacts/commons-overflight-night/20231101_night_overflight_Taiwan_cities_10.jpg` | `ad0c4d2aadad24763337bce80a8ab2ede1f28898fa36adc488f1618e6c6fe2ac` |
| `artifacts/commons-overflight-night/20231101_night_overflight_Taiwan_cities_11.jpg` | `8e70aa82db0a50cc531d09cee50d2c6184d129aaf1a67ca810ecf7626d76661e` |
| `artifacts/commons-overflight-night/20231101_night_overflight_Taiwan_cities_12.jpg` | `cbbb963c67a527d29854681852ce61673b77997d9707134fd8768b619a330464` |
| `artifacts/commons-overflight-night/20231101_night_overflight_Taiwan_cities_13.jpg` | `ae58a4489cc49a3f3ea313802289601bb3cd1b9af7437854857a65bd2bbe812b` |
| `artifacts/commons-overflight-night/20231101_night_overflight_Taiwan_cities_21.jpg` | `06b79e9c89acd460867fbd5e7b435a6a0547a41aa9b88aa0a1fa5473c640e340` |
| `artifacts/commons-overflight-night/Night_aerial_view_of_illuminated_city_streets_from_airplane_01.jpg` | `4cc38ea3f23aed936ab9c745b6ba9dd966df877cda7ee80d1cf1db9a30e18222` |
| `artifacts/commons-overflight-night/Night_aerial_view_of_illuminated_city_streets_from_airplane_02.jpg` | `ce4dd2a79c6426e22c7e0702f07a1605dc41651de971c6d598dd1bb14b39058f` |
| `artifacts/commons-overflight-night/SOURCE.json` | `fecfa607d0e4b55e21c3778d31895a53624de10221818cdad490ed1fdcfc74b9` |
| `artifacts/commons-rooftop-night/Como_skyline_at_night_from_rooftop.jpg` | `a3c42c6eabf1aef58979311f0f75260e91da75ee32a7f583cf6eb3aaeccd93f4` |
| `artifacts/commons-rooftop-night/DFC_5166_Rooftop_lounge_glow_overlooking_Pattayas_coastline_at_night_-_city_lights_stretching_into_the_horizon.jpg` | `699067a03087d63f642bdee8b6764c06e0336a6e740121afe84315fa8a2be141` |
| `artifacts/commons-rooftop-night/Marina_City_rooftop_view_(14103615149).jpg` | `a907fe4758976dfd07589725c30da603fafc857b0342c7a179beff562de32179` |
| `artifacts/commons-rooftop-night/Night_view_from_rooftop_bar_232040.jpg` | `8b5bb6dc1cdb6f4128a263bfcfd98f9e05e370716bde3db808c88249e065edd8` |
| `artifacts/commons-rooftop-night/Rooftop_view_of_Union_Station,_Toronto,_at_night.jpg` | `aee0093bfde82623e42f1e16bd840a0a8c0c56989a194bd4bcc2051846594b5f` |
| `artifacts/commons-rooftop-night/SOURCE.json` | `4fa7b1fa00b8d9f53dd55df4fa617eb3c83a06b289daa88c7a6dadaca33635c2` |
| `artifacts/commons-rooftop-night/Singapore_skyline_at_night.jpg` | `59b38e2e3b7f2290453c6e573a0cf748838ff7c0050207728e83a5bc5ebdc6e1` |
| `artifacts/commons-street-night/Colorful_neon_street_signs_in_Kabukichō,_Shinjuku,_Tokyo.jpg` | `4a29667ccfe33d889502ec4fbced0c8e92157d03ba3aa482ae5ee620cc5be4ee` |
| `artifacts/commons-street-night/Dotonbori,_Osaka,_at_night,_November_2016.jpg` | `85fa0bef139d3ec43237b69b5146e6635e3377d8cbac5e16343d2189800dff19` |
| `artifacts/commons-street-night/Kabukicho_red_gate_and_colorful_neon_street_signs_at_night_01.jpg` | `48c31c525d1d78dfcfc3036bc249b241ee1919f603b4672267fed358f9b1ce63` |
| `artifacts/commons-street-night/Kabukicho_red_gate_and_colorful_neon_street_signs_at_night_02.jpg` | `79c3e8e85fcd14abcf07ce787617ae6aab97eec8046633cdf89709652e3c6457` |
| `artifacts/commons-street-night/LED_and_neon_signs_on_Portland_Street_at_night.jpg` | `67075c2da33169c020dd9c978dc8e3cc984859dfb5a7ab228d061c96fd6a5eb1` |
| `artifacts/commons-street-night/SOURCE.json` | `80f278b4b6b918eb41f260a6e774775831442ab4154a80e0a32046cfaf7bf988` |
| `artifacts/commons-street-night/Yasukuni-dori_Avenue_at_night_with_taxis_and_colorful_neon_street_signs,_Shinjuku,_Tokyo,_Japan.jpg` | `9bc1a54d13563d6ac5ed46ea01767dd07ccf4b279accc97c02a1ad8c842464be` |
| `artifacts/commons-street-night/Yasukuni-dori_Avenue_at_night_with_vehicles_and_colorful_neon_street_signs,_Shinjuku,_Tokyo,_Japan.jpg` | `5b4926c3f8a21232f2ab96418e23703891f98427586e46b1e5b16906df38dfac` |

Script audit:

- `reference_stats.py` reads the files fresh from disk with no cached output. It has formula and scope defects in lines 45, 88, 91, 96, and 106 (detailed under Findings).
- `reference_index.py` reproduces `proof/INDEX.md` byte-for-byte in memory (`7d3e3377...`). It writes wrong source URLs for `tang-01.pic` through `tang-06.pic` (line 52), mislabels `section.json` (line 62), drops known camera facts in `Windy_City_of_Lights_(153622).jpg` (lines 65 to 66), and prints `89 rows` instead of `88` (line 78).
- `reference_fetch.py` docstring (line 5) states `2560 px wide at most`, while 18 of 27 saved photographs measure `3840 px` wide because Wikimedia Commons returned `3840px` thumbnails.

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One index lists every reference file with source, licence, height band (orbit, high flight, roof height, street) and camera data where known. Each band has five or more real night photographs. | not met | File coverage and hash audit in `.venv/bin/python`, `jq` audit on all four `SOURCE.json` files, `.list` and `section.json` check, and full-frame visual check of all 27 artifact photographs | `artifacts/review-1/city_index_audit.json`, `artifacts/review-1/local_sources_meta.json`, `artifacts/review-1/artifact_custody.json`, `artifacts/review-1/sheet_orbit.png`, `artifacts/review-1/sheet_high_flight.png`, `artifacts/review-1/sheet_roof_height.png`, `artifacts/review-1/sheet_street.png` | `88` rows cover all `88` files (`11` mood, `46` city-references, `31` artifacts); real night counts: orbit `7`, high flight `7`, roof height `6`, street `7`; `6` wrong `tang-*.pic` source URLs (favicons and touch icons), `1` wrong `section.json` source (`36` `.pic` records, `0` `section.jpg` records), `1` photograph (`Windy_City_of_Lights_(153622).jpg`) with `Nikon D5` and `400 mm` in `SOURCE.json` marked `none in the source` | `PROOF.md` lines 13 to 25: `88` rows, `7`/`7`/`6`/`7` photographs, `24 of 27` with EXIF camera data |
| One command prints for each band the share of near-black pixels, the luminance spread, and the spacing and colour of lights. | not met | `.venv/bin/python three/scenes/synth_borg/tools/reference_stats.py`, independent BFS and exact-HSV recomputation in `.venv/bin/python`, neon-exclusion audit, and native 1:1 crop inspection | `artifacts/review-1/stats-run1.txt`, `artifacts/review-1/independent_recompute.json`, `artifacts/review-1/neon_and_wingtip_audit.json`, `artifacts/review-1/attacks.json`, `artifacts/review-1/crop_kabukicho02_red_gate.png`, `artifacts/review-1/crop_yasukuni_green_red_neon.png`, `artifacts/review-1/crop_portland_red_neon.png` | Script numbers reproduce every `PROOF.md` table value (`orbit` `0.5058`, `high flight` `0.3140`, `roof height` `0.0781`, `street` `0.1821`, `none` `0.1753`), but the light-colour formula captures `0 / 230,160` vivid red neon pixels and `0 / 74,194` vivid green, cyan, and blue neon pixels across all `7` `street` photographs (`0.91` white, `0.00` red/green/cyan/blue/magenta), and shifts exact `60` degree yellow into the `30` to `60` degree orange bin (`street` orange `0.07` with Pillow HSV against `0.04` exact HSV) | `PROOF.md` lines 29 to 40: band means table with `street` white share `0.91` and orange `0.07`, `roof height` orange `0.28` |
| Two runs print the same table. | met | Two fresh runs of `.venv/bin/python three/scenes/synth_borg/tools/reference_stats.py` into `artifacts/review-1/stats-run1.txt` and `stats-run2.txt`, checked with `cmp -l` and `shasum -a 256` | `artifacts/review-1/stats-run1.txt`, `artifacts/review-1/stats-run2.txt` | All four files (`traces/stats-run1.txt`, `traces/stats-run2.txt`, `review-1/stats-run1.txt`, `review-1/stats-run2.txt`) match byte-for-byte with SHA-256 `051ea7a5ee8ced66f6d4951320738ee2fefd9a730fe6ed3f2cff44155c3fc290` (`cmp` exit `0`, SHA-1 `33b9b84955a8e01e0469bcb89b7a44452e088f97`, run times `28.54 s` and `29.90 s`) | `PROOF.md` lines 43 to 44: `cmp` shows no difference, SHA-1 `33b9b84955a8e01e0469bcb89b7a44452e088f97`, about `14 s` |

## Earlier rounds

None (round 1).

## Negative control and attack

### Negative control (all-black copy placed in `artifacts/review-1/`)
- Command: write an all-zero RGB JPEG copy of `ISS-30_City_lights_of_Dubai,_United_Arab_Emirates.jpg` (`3840x2555`) to `artifacts/review-1/neg_black_temp.jpg`, run `.venv/bin/python three/scenes/synth_borg/tools/reference_stats.py`, save output to `artifacts/review-1/neg_control_cmd_output.txt`, then remove the temporary JPEG and keep `artifacts/review-1/neg_black_copy.png`.
- Expected break: the command includes the black copy and moves its band numbers.
- Output (`artifacts/review-1/neg_control_cmd_output.txt`, `artifacts/review-1/attacks.json`): `neg_black_temp.jpg` printed `black 1.0000`, `p50/90/99/99.9 0.0 0.0 0.0 0.0`, `blobs 0`, `spacing nanpx nanw`, and all hue bins `0.00`. Band `none` changed from `48` to `49` pictures (`near_black 0.1753 -> 0.1922`, `p50 57.9 -> 56.7`). This confirms that the command reacts to pixel changes and also exposes a scope bug: `ARTIFACTS.rglob("*")` sweeps any unindexed JPEG under `artifacts/` into band `none`. After removing `neg_black_temp.jpg`, a clean run restored SHA-256 `051ea7a5...`.

### Attack 1 (pure red and pure blue neon lights on a black night sky)
- Command: call `reference_stats.measure()` on `artifacts/review-1/attack_red_blue_neon.png` (`1024x768`, `200` lights of `RGB (255, 0, 0)` and `200` lights of `RGB (0, 0, 255)` on black).
- Expected check: a valid light detector finds `400` lights and reports red and blue hues.
- Output (`artifacts/review-1/attacks.json`): `blobs: 0`, `spacing_px: NaN`, and `hue: [0.0, ..., 0.0]`. Rec. 709 luminance assigns `54.21` to pure red and `18.41` to pure blue, so both sit below `BRIGHT_FLOOR = 64` and vanish completely.

### Attack 2 (vivid neon signs next to clipped white lights)
- Command: call `reference_stats.measure()` on `artifacts/review-1/attack_clipped_white_plus_neon.png` (`1024x768`, four `300x120` vivid red, green, blue, and yellow signs plus one `100x100` white billboard covering `1.27%` of pixels).
- Expected check: coloured neon signs appear in the hue histogram and the white billboard counts as at least `1` blob.
- Output (`artifacts/review-1/attacks.json`): `p99: 255.0`, `hue: [0.0, ..., 0.0, 1.0]` (`100%` white, `0%` coloured), and `blobs: 0` (also exposing the 1-blob count bug at `reference_stats.py:96`).

### Attack 3 (exact 60-degree yellow bin-boundary shift)
- Command: call `reference_stats.measure()` on `artifacts/review-1/attack_pure_yellow_bin_shift.png` (`1024x768`, two pure yellow `(255, 255, 0)` lights on black).
- Expected check: exact `60` degree yellow falls into bin 2 (`60` to `90` degrees).
- Output (`artifacts/review-1/attacks.json`): `hue: [0.0, 1.0, 0.0, ...]` (`100%` in bin 1, `30` to `60` degrees orange). Pillow 8-bit HSV encodes `60` degrees as `42`, and `42 / 256 * 360 = 59.06` degrees.

## Findings

1. **Bright-light mask excludes coloured neon lights (blocker, fails Done when 2)**
   - Code: `three/scenes/synth_borg/tools/reference_stats.py:88`.
   - Pictures and native crops:
     - `artifacts/commons-street-night/Kabukicho_red_gate_and_colorful_neon_street_signs_at_night_02.jpg`, box `(1100, 950, 960, 720)` (`artifacts/review-1/crop_kabukicho02_red_gate.png`). Numbers: `p99 = 254.5`, `0 / 42,197` vivid red pixels captured, reported hue `0.00` across all `12` colour bins and `1.00` white. The eye sees bright glowing red LED strips and red neon lettering on the Kabukicho gate.
     - `artifacts/commons-street-night/Yasukuni-dori_Avenue_at_night_with_taxis_and_colorful_neon_street_signs,_Shinjuku,_Tokyo,_Japan.jpg`, box `(500, 450, 960, 800)` (`artifacts/review-1/crop_yasukuni_green_red_neon.png`). Numbers: `p99 = 240.8`, `0 / 22,523` vivid red and `0 / 11,419` vivid green, cyan, and blue pixels captured, reported `0.00` red, `0.00` green, `0.95` white. The eye sees large bright green and red illuminated billboards.
     - `artifacts/commons-street-night/LED_and_neon_signs_on_Portland_Street_at_night.jpg`, box `(850, 850, 960, 720)` (`artifacts/review-1/crop_portland_red_neon.png`). Numbers: `p99 = 240.6`, `0 / 45,181` vivid red and `0 / 1,966` vivid green, cyan, and blue pixels captured, reported `0.00` red, `0.00` green, `0.00` blue. The eye sees bright red LED characters, blue LED border bulbs, and green neon tubing.
   - Cause: line 88 defines `bright = lum >= max(np.percentile(lum, 99), BRIGHT_FLOOR)` on Rec. 709 luminance (`0.2126 R + 0.7152 G + 0.0722 B`). Pure red has luminance `54.21 < 64` and pure blue has luminance `18.41 < 64`. When `p99 >= 252.2` (`Kabukicho 01`, `Kabukicho 02`, `Marina City`), no pixel with HSV saturation `>= 0.15` can reach `lum >= p99` (maximum luminance at `S >= 0.15` is `252.18`). Across all `7` `street` photographs, the script captures `0 / 230,160` vivid red pixels and `0 / 74,194` vivid green, cyan, and blue pixels, and reports `0.91` white for the band.

2. **Wrong source URLs and wrong file description in `INDEX.md` (blocker, fails Done when 1)**
   - Code and output: `three/scenes/synth_borg/tools/reference_index.py:52,62` and `three/scenes/synth_borg/project/references/proof/INDEX.md:57-63`.
   - Evidence (`artifacts/review-1/city_index_audit.json`):
     - `INDEX.md:58-63` maps `tang-01.pic` through `tang-06.pic` (JPEGs of sizes `1334x566`, `1456x1642`, `1456x1694`, `1334x566`, `1456x1227`, and `1047x566`) to `twitter.jpg`, `favicon-16x16.png`, `favicon-32x32.png`, `favicon-48x48.png`, `apple-touch-icon-57x57.png`, and `apple-touch-icon-60x60.png`.
     - `INDEX.md:57` labels `section.json` as `section.jpg data (no source recorded)`. In fact `section.json` holds `36` pixel-statistic records for `city-02.pic` through `tang-06.pic` and contains `0` entries for `section.jpg`.
   - Cause: `reference_index.py:52` assumes that file index `N` equals raw line `N` of `<kind>.list`, which fails on `tang.list` because `<head>` icons occupy lines `1` to `15`. Line 62 hardcodes the wrong description for `section.json`.

3. **Known camera data omitted and author truncated for `Windy_City_of_Lights_(153622).jpg` (fails Done when 1)**
   - Code and output: `three/scenes/synth_borg/tools/reference_index.py:65-66`, `three/scenes/synth_borg/project/references/proof/INDEX.md:72`, and `artifacts/commons-iss-night/SOURCE.json`.
   - Cause: `SOURCE.json` stores `camera: {}` because the Commons file lacked EXIF metadata, while its `author` string states `acquired on March 1, 2024, with a Nikon D5 digital camera using a focal length of 400 millimeters`. `reference_index.py:65-66` cuts `author` to `60` characters (`...acquired on March 1`) and prints `none in the source` in the Camera data column.

4. **Hue bin shift from Pillow 8-bit HSV divided by `256` (fails Done when 2)**
   - Code: `three/scenes/synth_borg/tools/reference_stats.py:91`.
   - Numbers (`artifacts/review-1/attacks.json`, `artifacts/review-1/independent_recompute.json`): Pillow maps `60` degree yellow to `H = 42`, and `42 / 256 * 360 = 59.06` degrees places `100%` of exact yellow into bin 1 (`30` to `60` degrees orange) instead of bin 2 (`60` to `90` degrees). This inflates the orange bin on `street` (`0.07` against `0.04` exact float HSV) and `roof height` (`0.28` against `0.26`).
   - Cause: using quantized 8-bit Pillow HSV with denominator `256` instead of exact float RGB-to-HSV conversion.

5. **`ARTIFACTS.rglob("*")` sweeps unindexed files into band `none` (script defect)**
   - Code: `three/scenes/synth_borg/tools/reference_stats.py:45`.
   - Evidence (`artifacts/review-1/neg_control_cmd_output.txt`): any `.jpg`, `.jpeg`, `.webp`, `.avif`, or `.pic` placed under `artifacts/` outside `SOURCE.json` (including inside `artifacts/review-<round>/`) enters band `none` without appearing in `INDEX.md`, and `reference_stats.py` accepts no CLI path arguments.
   - Cause: scanning all of `ARTIFACTS` with `rglob("*")` instead of reading only the paths listed in `SOURCE.json` (or explicit CLI paths).

6. **Heavy airplane-window distortion and burst duplication in `high flight` band (quality finding)**
   - Pictures and native crops:
     - `artifacts/commons-overflight-night/20231101_night_overflight_Taiwan_cities_10.jpg`, box `(0, 1300, 1100, 900)` (`artifacts/review-1/crop_taiwan10_window_glare.png`). Numbers (`artifacts/review-1/photo_numbers.json`): `Taiwan_cities_10` through `13` span `37 s` (`19:42:04` to `19:42:41`), correlate at `0.52` to `0.76`, and have milky mid-frame luminance (`84.3` to `97.9`) with `near_black` `0.15` to `0.19`. The eye sees a solid black curved airplane window bezel in the lower left, heavy cabin-glass glare, and severe camera-shake streaking on every city light.
     - `artifacts/commons-overflight-night/20231101_night_overflight_Taiwan_cities_21.jpg`, box `(0, 0, 1100, 700)` (`artifacts/review-1/crop_taiwan21_red_wingtip.png`). The eye sees an aircraft wing and a bright red-lit winglet across the top edge. The winglet contributed `0` bright pixels only because the current script ignores pure red; fixing Finding 1 will make this winglet contaminate the band unless replaced.
   - Cause: all `7` `high flight` files come from only `2` airplane-window bursts (`5` by Jidanni, `2` near-identical frames by Gkm563), without visual screening before acceptance.

7. **Minor script, proof, and photo findings**
   - `PROOF.md:3`: omits `git HEAD` (`112f85dfc7a9461c7d749b4427cf2b31a660775a`), which `REVIEW.md` step 2.3 checks.
   - `reference_stats.py:106`: `f"{name:<60.60}"` truncates filenames to `60` characters, causing two distinct pairs of photographs (`Night_aerial_view...01/02` and `Kabukicho_red_gate...01/02`) to print identical row labels in `stats-run1.txt`.
   - `reference_stats.py:96`: `"blobs": int(len(gaps))` reports `0` when `1` blob exists (`attack_clipped_white_plus_neon.png`).
   - `reference_index.py:78`: prints `89 rows` for an `88`-row table (`len(lines) - 7` on an `8`-line header).
   - `artifacts/commons-rooftop-night/DFC_5166_Rooftop_lounge_glow_overlooking_Pattayas_coastline_at_night_-_city_lights_stretching_into_the_horizon.jpg`, box `(2100, 1650, 1100, 850)` (`artifacts/review-1/crop_pattaya_lounge_interior.png`): a brightly lit rooftop lounge interior with lamps, tables, and a seated patron occupies the bottom third of the frame.
   - `artifacts/commons-iss-night/ISS-53_New_York_City,_Night_Lights.jpg`, box `(2600, 200, 700, 700)` (`artifacts/review-1/crop_iss53_dark_noise.png`): heavy ISO `40000` speckle noise makes `near_black (<12)` drop from `0.387` at native resolution (`3840x2560`) to `0.1182` after downscaling to `1024 px` wide.
   - `studio/local/synth-borg/city-references/`: `tang-01.pic` and `tang-04.pic` are byte-identical (`SHA-256 2005b131...`), and `tang-02.pic`, `tang-03.pic`, and `tang-05.pic` are white-background line images (`p50 = 252.9` to `255.0`) that produce `9,523` to `13,458` bright blobs in band `none`.

## Notes for the next round

- Start values to replace with a measured noise floor: none. The `references` entry uses an exact minimum count (`five or more real night photographs`) and an exact determinism check (`same table`), with no numeric noise tolerance.
- Required fixes for round 2:
  1. Fix light detection and hue calculation in `reference_stats.py` so saturated red, green, cyan, and blue lights are measured (for example, using HSV value `max(R, G, B)` or a non-clipped luminance/chroma band and exact float RGB-to-HSV conversion). Verify on the street photographs and on synthetic red/blue/yellow light cases.
  2. Fix `reference_index.py` and regenerate `INDEX.md`: remove the false favicon and touch-icon URLs on `tang-01.pic` through `tang-06.pic` (mark picture URL unknown unless verified), describe `section.json` accurately as pixel statistics for the `36` `.pic` files, capture the known `Nikon D5` / `400 mm` / `2024-03-01` camera facts for `Windy_City_of_Lights_(153622).jpg`, and fix the off-by-one row count print.
  3. Restrict `reference_stats.py` to indexed `SOURCE.json` files under `artifacts/` (never `ARTIFACTS.rglob("*")`), avoid `60`-character filename collisions in the printed table, fix the 1-blob count bug, and record `git HEAD` in `PROOF.md`.
- Wishes for a stronger reference set (recommended for round 2, especially before `approach` uses these band numbers): replace the blurred cabin-window burst (`Taiwan_cities_10` through `13` and wingtip-obstructed `Taiwan_cities_21`) with clear, diverse high-altitude night overflights, replace `DFC_5166` (lounge interior foreground) with a clear rooftop cityscape, and avoid near-duplicate burst pairs in `street` (`Kabukicho 01/02`, `Yasukuni-dori taxis/vehicles`).
