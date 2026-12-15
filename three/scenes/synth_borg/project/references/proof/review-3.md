ACCEPTED

## Frozen bar (updated for round 3, verbatim from `three/scenes/synth_borg/project/TODO.md`)

Change since round 1 and round 2: the user widened the item text on `2026-12-15` after round 2 so that film pictures (film stills and concept art) of Coruscant at night and of the Blade Runner city count toward the five pictures in each band, `INDEX.md` carries a `Kind` column, and the command prints separate rows for photographs and for film pictures.

```markdown
### references
The pictures that the result is judged against.
- Done when: one index lists every reference file with source, licence, kind (photograph or film picture), height band (orbit, high flight, roof height, street) and camera data where known. Each band has five or more reference pictures: real night photographs, or film pictures (film stills and concept art) of Coruscant at night and of the Blade Runner city.
- Done when: one command prints for each band the share of near-black pixels, the luminance spread, and the spacing and colour of lights, with separate rows for photographs and for film pictures.
- Done when: two runs print the same table.
- Sources: the mood folder `/Users/abossard/Downloads/mood` (11 files), `studio/local/synth-borg/city-references`, and pictures of the two film themes from the web (kept local, rights not cleared, local study only).
- Changed on the user's word of 2026-12-15, after round 2: "just look at images from Corruscant at Night or Blade Runner dark city theme". Before, each band needed five real night photographs, and roof height reached 4. Round 3 is judged against this text.
```

## State

- `git HEAD`: `9c0a1b88c77d439d088f35d4e731c93dfd223709` (branch `main`; matches `proof/PROOF.md` line 3).
- `load_1m`: `12.0` (`python3 tools/vj_status.py`).
- `fps_trustworthy`: `false` (no frame-rate measurement belongs to this item).

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/reference_fetch.py` | `f5fa6faba14d0664cb24dbcb6bf01cef88a84708a00bdbb11f04eb9fac7334b9` |
| `three/scenes/synth_borg/tools/reference_film_fetch.py` | `7547e1d745422dba173f495022413c9903bb4781556f841d6ea4b93a55b9feed` |
| `three/scenes/synth_borg/tools/reference_index.py` | `f8fbdb4680c82f404fcb1f824169874294b28664152767dcdac88b2c2a97426c` |
| `three/scenes/synth_borg/tools/reference_pool_pick.py` | `6f2f4a9d74396f7a5bc713c9a31667b5efb03714a464706d6e7cc22de00e912f` |
| `three/scenes/synth_borg/tools/reference_sheet.py` | `b21841f08a9524202c895b6f3282415afa6ecaae1ca14ba7370413ba864e1fa2` |
| `three/scenes/synth_borg/tools/reference_stats.py` | `de9a20e29cfc4a9be9ca4e99ee8e789694e7e5f1990ac40c08636a5720db3e00` |
| `local_pictures.json` | `33184afcda74bbfa1405fce6479f32c8d79983a8ed3f432527411865efcd6531` |
| `proof/PROOF.md` | `8d4ee190f1dfab356e6410a7bdf08c79452fdb0d8ee869bebc2d1ac1a2d201bf` |
| `proof/INDEX.md` | `2e334ed759d36c1747d68264d988ecda182763e23f86023f2bc6aaa16f0335d8` |
| `traces/stats-run1.txt` | `49b91fae1a108261f4b3ba7ed4e3230db0d47a5e89eadfb3324ce2a35aacc6c3` |
| `traces/stats-run2.txt` | `49b91fae1a108261f4b3ba7ed4e3230db0d47a5e89eadfb3324ce2a35aacc6c3` |
| `traces/stats-run1.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `traces/stats-run2.err` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `artifacts/review-3/stats-run1.txt` | `49b91fae1a108261f4b3ba7ed4e3230db0d47a5e89eadfb3324ce2a35aacc6c3` |
| `artifacts/review-3/stats-run2.txt` | `49b91fae1a108261f4b3ba7ed4e3230db0d47a5e89eadfb3324ce2a35aacc6c3` |
| `artifacts/commons-iss-night/ISS-30_City_lights_of_Dubai,_United_Arab_Emirates.jpg` | `4caf212eed977ecbc948dd5339e2a6dab99efe1a24d34f8d0a87b8eac4074e6a` |
| `artifacts/commons-iss-night/ISS-53_New_York_City,_Night_Lights.jpg` | `08184143b9efb223714d10784795ca61bfe879fd6299acce069fc700a76e790f` |
| `artifacts/commons-iss-night/ISS-67_City_lights_of_Curitiba,_Brazil.jpg` | `b7b147478a65d65c6d4b8ecd4b520715dfd52ec29548c28942e2f6fd3116d596` |
| `artifacts/commons-iss-night/ISS-67_City_lights_of_Rio_De_Janeiro,_Brazil.jpg` | `d80952eb76797c77fa71065a8884989ac223cd580f7b149b51c54d6bc1a5abcf` |
| `artifacts/commons-iss-night/SOURCE.json` | `60e0557d30a2b84ccee6624d29aab40bf86759b82adbe1d1be2761d15b6bff38` |
| `artifacts/commons-iss-night/Windy_City_of_Lights_(153622).jpg` | `22f7b7aa8a93f885780d092772ad65fdbe7551cfa2d529ffffa2dd0fe3f29594` |
| `artifacts/commons-aerial-night/Aerial_view_of_Tokyo_at_night;_2017_(1).jpg` | `fc2e45b429c84abdd239e071a79e351b11eaeda5607bc4fb41e6af82c666c2bd` |
| `artifacts/commons-aerial-night/Drone_shot_of_Akihabara_Station_at_night.jpg` | `2b3b7adc3b794e9700c3878d00356e1899ac144efa950a6327203dfeed0872a6` |
| `artifacts/commons-aerial-night/Drone_shot_of_Kanda_River_at_night,_facing_east.jpg` | `79d80a6a460298ea6f78d9a0915fa52006f51efdd109bcdb6b40fa1db6ba5be0` |
| `artifacts/commons-aerial-night/Roppongi_aerial_at_night.jpg` | `41282003ca3e6af913f7608ded7c282e96a8113f26c64f82fcf89efd0376ad91` |
| `artifacts/commons-aerial-night/SOURCE.json` | `d7614dfc54f95774a41546f6be681ced1cd59b634ee7f1e24e6628fe587d2ed5` |
| `artifacts/commons-aerial-night/Shinjuku_station_-_aerial_night.jpg` | `8c77eaf018bffe09b4ab29e0af91c03409fc9f3fcce2cb6817b5a92b92118a7e` |
| `artifacts/commons-aerial-night/Tokyo_Dome_night.jpg` | `28938b1135562679c622155c2a224d65e9c8239971d2bf044673e097d9e7f414` |
| `artifacts/commons-rooftop-night/Marina_City_rooftop_view_(14103615149).jpg` | `a907fe4758976dfd07589725c30da603fafc857b0342c7a179beff562de32179` |
| `artifacts/commons-rooftop-night/SOURCE.json` | `43572c76740d048b3b56af4199430e405b5e3363c7d2df0df46cf46fbd2a9628` |
| `artifacts/commons-rooftop-night/SanLiTun_三里屯_at_night_from_Migas_rooftop_-_panoramio.jpg` | `f106bae27e665f3e644d8906994a922d4ab3426d47d6aca78d04a30a7dab3415` |
| `artifacts/commons-rooftop-night/West_Jordan_viewed_from_West_Kowloon_Station_at_night.jpg` | `0b1aaf2f56e2303456695ee3dfe4b193c8c01c02eb9b57eb4303ddda4867f09f` |
| `artifacts/commons-rooftop-night/Xiqu_Centre_viewed_from_West_Kowloon_Station_at_night.jpg` | `f60020350d2b76d45551626c2af06115e4b8e1367473cf4195647c0722dd8893` |
| `artifacts/commons-street-night/Colorful_neon_street_signs_in_Kabukichō,_Shinjuku,_Tokyo.jpg` | `4a29667ccfe33d889502ec4fbced0c8e92157d03ba3aa482ae5ee620cc5be4ee` |
| `artifacts/commons-street-night/Dotonbori,_Osaka,_at_night,_November_2016.jpg` | `85fa0bef139d3ec43237b69b5146e6635e3377d8cbac5e16343d2189800dff19` |
| `artifacts/commons-street-night/Kabukicho_red_gate_and_colorful_neon_street_signs_at_night_01.jpg` | `48c31c525d1d78dfcfc3036bc249b241ee1919f603b4672267fed358f9b1ce63` |
| `artifacts/commons-street-night/Myeong-dong_street_by_night.JPG` | `2aff73f559bd466551a7ab454928d7a4ed6f291b06cd739adf9cf76141970902` |
| `artifacts/commons-street-night/Namdaemun-ro_and_Aloft_Seoul_Myeongdong_by_night.jpg` | `f798cca5c1f5bfe8037206be2b9fe8398202b44dcfd583132952d22b86e32a80` |
| `artifacts/commons-street-night/SOURCE.json` | `a96b6b794f22b590503bde0834f23f00300bf1ba103a781097ac38e191c180f6` |
| `artifacts/commons-street-night/Yasukuni-dori_Avenue_at_night_with_taxis_and_colorful_neon_street_signs,_Shinjuku,_Tokyo,_Japan.jpg` | `9bc1a54d13563d6ac5ed46ea01767dd07ccf4b279accc97c02a1ad8c842464be` |
| `artifacts/film-coruscant/SOURCE.json` | `ce2f143a382ae2cdf589aa624327d4059b68d057848adb959d377a4956ce9c26` |
| `artifacts/film-coruscant/andor-s01e04-00521.jpg` | `6784332c66b103596abcc54d6fe80f728c093194eee0f6c358a93f77b1775764` |
| `artifacts/film-coruscant/clones-01226.jpg` | `48a20e35728fe58ecd547bbe3dd7d69536a0abdef847387abe3cf6f465e671e8` |
| `artifacts/film-coruscant/clones-01651.jpg` | `ba1702139fd862750c8b08519b1744ffcfaf6d608944056b4b5ae98fd90c2012` |
| `artifacts/film-coruscant/grab-clones-Star_Wars_Attack_of_the_Clones_008.jpg` | `fefea5e606adfeb5862b05925a80e7a3f8f51607f828085ae1941a643d124907` |
| `artifacts/film-coruscant/grab-clones-Star_Wars_Attack_of_the_Clones_009.jpg` | `7b45f6cda8be40f3eafd031128fb8302550b438fd8186e541c1caa760d398300` |
| `artifacts/film-coruscant/menace-04641.jpg` | `8daf7d253c3a258e7dab6f9529fe321e9d050ad8d3553db67f612f0bdf06bced` |
| `artifacts/film-coruscant/menace-10961.jpg` | `5e498a02d995a67fca45127933b4adcd0738cc615ab330fb95f4940a96a2f44d` |
| `artifacts/film-coruscant/sith-03326.jpg` | `ee73af3f97768033e95bafb7cafde1b32c45348944ec8ea3b7fa451c7f8682e9` |
| `artifacts/film-coruscant/sith-09301.jpg` | `11151da1868bfbb5c342eaf7d60dd32e3b4f277e8e09bca04db896aec300556e` |
| `artifacts/film-coruscant/sith-10551.jpg` | `8c1cba5483c5e6a2a852daabed1515e1d852255b3f1b862adb6b32bc78eb83ee` |
| `artifacts/film-blade-runner/SOURCE.json` | `3d50be9a7e9a45a232a44a9054c68884f703f79f7115d408ca8f1b69212424da` |
| `artifacts/film-blade-runner/grab-2049-bladerunner009.jpg` | `8eac5227beb032d1ea85a1a99ffb217be684e967bd24f43431a4fa517c54088b` |
| `artifacts/film-blade-runner/grab-2049-bladerunner014.jpg` | `441d4bd2d1c647629b539bccd4036f61aa71283c8bef6655227a775747dca7a3` |
| `artifacts/film-blade-runner/grab-blade-runner-01_155.jpg` | `921026fbdc266ed488fa3492c810bdfa1de90a0c8943e33d68fc41d979b1001c` |
| `artifacts/film-blade-runner/musings-2049-00223.jpg` | `242f1cc39c6e9b50ab7ed5e006f22ce0d7471e0a1625076b4a98c4ec8cef640c` |
| `artifacts/film-blade-runner/musings-2049-00469.jpg` | `ad509cd4a24c072db295c37afcaa0e32303098847ba494d072c31a9e8c346e0c` |
| `artifacts/film-blade-runner/musings-2049-00651.jpg` | `fb047b4adae97b97b024c2556541890d46a548a2af3ab5248184ab5069ecd73d` |
| `artifacts/film-blade-runner/musings-blade-runner-00001.jpg` | `b44875571783a25a26c339940a66777241b683ca957b123da8f1ff5dfb567379` |
| `artifacts/film-blade-runner/musings-blade-runner-00002.jpg` | `d622033aabdce1942db65b176a87774ffd4dfbf59c3bfd38917b04c40182f08e` |
| `artifacts/film-blade-runner/musings-blade-runner-00017.jpg` | `61d311bbfc721529d9350aa96918480f2fc7217e85285956f8fdc520b14c39db` |
| `artifacts/film-blade-runner/musings-blade-runner-00040.jpg` | `a965f0a9abe5a20ebd52693646295625f29716baad95b4dc864b8fbeb63864f8` |
| `artifacts/film-blade-runner/musings-blade-runner-00042.jpg` | `c1494e249bc12fa5013541dbc078adf9e8c8bfc107e135b54bfb2ff63676d35a` |
| `artifacts/film-blade-runner/musings-blade-runner-00052.jpg` | `154fe6eaf83ed5b51fcb74127032242e76e74c87e88968de8c12e5acc0f0333b` |
| `artifacts/film-blade-runner/musings-blade-runner-00053.jpg` | `62ab9717aa61e742019463d1d1a2b0d8be8f3533050befd30d8a9e0cb2ce18a2` |
| `artifacts/film-blade-runner/musings-blade-runner-00166.jpg` | `f228d2f15c7f25bc79efc612e834a43ac04a2e602c4be428539e209c0b9260c9` |
| `artifacts/film-blade-runner/musings-blade-runner-00167.jpg` | `702e2eaf4228e17428a5533908b072de9541f3c03d57902bea635e1decac3ea5` |

Script audit:

- `reference_stats.py` reads all `96` pictures fresh from disk with no cached output, computes full-resolution Rec. 709 luminance (`sky` floor as 25th percentile of the top third, `near_black < 12`, percentiles `50/90/99/99.9`), scales to `1024 px` width for `max(R, G, B)` light blobs and exact float RGB-to-HSV hue, separates each band by `(band, kind)`, applies `NIGHT_SKY_MAX = 56` to photographs and `night == "DARK_NIGHT"` plus `eye == "pass"` to non-target film pictures, and puts user targets first in their marked band.
- `reference_index.py` reproduces `proof/INDEX.md` byte-for-byte (`2e334ed7...`, `111` six-column rows).
- `reference_fetch.py` and `reference_film_fetch.py` match all `52` files across the six source folders (`0` extras, `0` missing files, `0` byte differences between the `20` chosen film stills and `artifacts/film-candidates/`).

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| One index lists every reference file with source, licence, kind (photograph or film picture), height band (orbit, high flight, roof height, street) and camera data where known. Each band has five or more reference pictures: real night photographs, or film pictures (film stills and concept art) of Coruscant at night and of the Blade Runner city. | met | `reference_index.py` byte comparison, six-column `INDEX.md` audit, `SOURCE.json` and `local_pictures.json` audit against `moodboard/direction-1.md`, Step 4 numeric scan on all `46` artifact pictures, and visual check of all `6` new Commons photographs plus `2` native 1:1 crops | `artifacts/review-3/artifact_custody.json`, `artifacts/review-3/artifact_numbers.json`, `artifacts/review-3/attacks.json`, `artifacts/review-3/sheet_new_commons_photos.png`, `artifacts/review-3/crop_roppongi_top_right.png`, `artifacts/review-3/crop_xiqu_bottom_right.png` | `111` valid 6-column rows (`0` bad rows, `0` missing or extra files, `0` size mismatches); band counts (photographs + film pictures): orbit `5 + 3 = 8`, high flight `6 + 12 = 18`, roof height `4 + 12 = 16`, street `6 + 11 = 17`; all `19` user targets and `1` avoid mark match `direction-1.md`; `0` repeated 32x32 blocks across all `46` artifacts; all `6` new Commons photographs verified as clean dark-night views in their named bands | `PROOF.md` lines 16 to 34: `111` rows, `5+3`, `6+12`, `4+12`, `6+11`, `19` targets (`17` with band) |
| One command prints for each band the share of near-black pixels, the luminance spread, and the spacing and colour of lights, with separate rows for photographs and for film pictures. | met | `.venv/bin/python three/scenes/synth_borg/tools/reference_stats.py`, independent full-resolution luminance plus BFS and exact-HSV recomputation across all `96` pictures, and round2-tools photograph row comparison | `artifacts/review-3/stats-run1.txt`, `artifacts/review-3/independent_recompute.json` | All `8` `(band, kind)` mean rows match `PROOF.md` and `traces/stats-run1.txt` to the last printed digit (`orbit` photo `0.4815` / film `0.2900`; `high flight` `0.1844` / `0.3041`; `roof height` `0.1447` / `0.1731`; `street` `0.1723` / `0.2081`); all `21` photograph rows match `artifacts/round2-tools/stats-run1-round2.txt` byte-for-byte; `22` eye-passed film stills span sky `0.0` to `46.8`; targets print first in every section | `PROOF.md` lines 38 to 50 and 59: `8` `(band, kind)` mean rows and `0.0` to `46.8` sky range |
| Two runs print the same table. | met | Two fresh runs of `.venv/bin/python three/scenes/synth_borg/tools/reference_stats.py` into `artifacts/review-3/stats-run1.txt` and `stats-run2.txt`, checked with `cmp -l` and `shasum -a 256` | `artifacts/review-3/stats-run1.txt`, `artifacts/review-3/stats-run2.txt` | All four files (`traces/stats-run1.txt`, `traces/stats-run2.txt`, `review-3/stats-run1.txt`, `review-3/stats-run2.txt`) share SHA-256 `49b91fae1a108261f4b3ba7ed4e3230db0d47a5e89eadfb3324ce2a35aacc6c3` (`cmp` exit `0`, empty `.err`, run times `27.80 s` and `27.35 s`) | `PROOF.md` line 54: `cmp` finds no difference, SHA-256 `49b91fae1a108261f4b3ba7ed4e3230db0d47a5e89eadfb3324ce2a35aacc6c3`, `25 s` and `26 s` |

## Earlier rounds

| Round 2 finding | Status | Round 3 evidence |
|---|---|---|
| 1. `Blick_von_der_Fischerinsel_auf_Berlin` is a sunset photograph whose sky dominates its light statistics (`roof height`) | `FIXED` | Removed from `commons-rooftop-night`. All `4` rooftop photographs have dark night skies (`sky` `10.1` to `21.1`, verified visually in `artifacts/review-3/sheet_new_commons_photos.png`), `reference_stats.py` enforces `NIGHT_SKY_MAX = 56` on photographs, and `roof height` holds `4` photographs plus `12` film pictures (`16` total). |
| 2. `Berlin,_Nachts_überm_Alexanderplatz` is at 1-story pedestrian-walkway height, not roof height (`roof height`) | `FIXED` | Removed from `commons-rooftop-night` (together with dusk `Minneapolis_Skyline`). Replacement rooftop views (`West_Jordan`, `Xiqu_Centre`, `SanLiTun`) plus `Marina_City` are visually verified elevated dark-night rooftop views (`sheet_new_commons_photos.png`, `crop_xiqu_bottom_right.png`). |
| 3. Bright twilight frames in `high flight` (`Tokyo_tower_aerial_night.jpg`, `Vegas_From_Helicopter`) and `street` (`Myeongdong_at_night.jpg`) | `FIXED` | All three removed. `high flight` now holds `6` dark-night aerial photographs (`sky` `10.6` to `35.3`, new views verified in `sheet_new_commons_photos.png` and `crop_roppongi_top_right.png`) plus `12` film pictures; `street` holds `6` dark-night photographs (`sky` `3.1` to `16.1`) plus `11` film pictures. |
| 4. Wrong hue-bin colour labels in `PROOF.md:43` prose | `FIXED` | Miscounted hue-bin prose removed; `PROOF.md` refers directly to the `12` bins in `traces/stats-run1.txt`. |

## Negative control and attack

### Negative control 1 (unindexed files in `artifacts/review-3/` stay ignored)
- Command: write `neg_black_film.jpg` (`1920x816`, all zero) and `neg_bright_photo.jpg` (`1920x1080`, all `150`) into `artifacts/review-3/` with no `SOURCE.json`, then run `.venv/bin/python three/scenes/synth_borg/tools/reference_stats.py`.
- Expected result: stdout stays identical to `traces/stats-run1.txt`.
- Output: stdout matched SHA-256 `49b91fae1a108261f4b3ba7ed4e3230db0d47a5e89eadfb3324ce2a35aacc6c3`.

### Negative control 2 (planted black film picture and bright-sky photograph move separate rows)
- Command: add a temporary `artifacts/review-3/SOURCE.json` listing `neg_black_film.jpg` (`kind: film picture`, `band: roof height`, `night: DARK_NIGHT`, `eye: pass`) and `neg_bright_photo.jpg` (`kind: photograph`, `band: roof height`), run `.venv/bin/python three/scenes/synth_borg/tools/reference_stats.py`, save output to `artifacts/review-3/neg_control_cmd_output.txt`, delete the temporary `SOURCE.json` and JPEGs (keeping `neg_black_film.png` and `neg_bright_photo.png`), and re-run to confirm clean restoration.
- Expected break: `roof height / film picture` moves from `12` to `13` pictures (`near_black` rises from `0.1731` to `0.2367`), `roof height / photograph` stays unchanged (`4` pictures, `0.1447`), and `neg_bright_photo.jpg` (`sky 150.0 > 56`) routes to `not night / photograph`.
- Output (`artifacts/review-3/neg_control_cmd_output.txt`): `== roof height / photograph: 4 pictures` stayed at `black 0.1447`; `== roof height / film picture: 13 pictures` moved to `black 0.2367` and `p50 29.2` with `neg_black_film.jpg black 1.0000 blobs 0`; `== not night / photograph: 1 pictures` caught `neg_bright_photo.jpg sky 150.0`. After cleanup, a clean run restored SHA-256 `49b91fae...`.

### Attack (classification branches, sky range, target ordering, and `INDEX.md` schema)
- Command: test all `6` branches of `reference_stats.group()`, recompute sky values of all `22` eye-passed film stills, check target-first row order in `traces/stats-run1.txt`, compare `original_size` in both film `SOURCE.json` files against actual files on disk, and check all `111` rows of `INDEX.md` for `6` non-empty columns.
- Expected check: every `group()` branch routes accurately, eye-passed film stills sit within `0.0` to `46.8`, user targets print first in every section, `0` size mismatches, and `0` malformed `INDEX.md` rows.
- Output (`artifacts/review-3/attacks.json`): all `6` `group()` branch tests passed, `22` eye-passed film stills ranged from `0.0` (`city-10.pic`) to `46.8` (`musings-2049-00651.jpg`), targets printed first in every section (`True`), `0` `original_size` mismatches, and `111` valid 6-column rows in `INDEX.md`.

## Findings

None.

## Notes for the next round

- Item accepted; no next round is needed for `references`.
- Note for downstream item `approach`: `high flight / film picture` and `street / film picture` include three non-night user target frames (`mood-04` day `sky 122.7`, `mood-11` orange haze `sky 129.5`, and `mood-01` blue fog `sky 66.2`) per `moodboard/direction-1.md`, so compare night-sky targets with the photograph rows or per-picture film rows where needed.
