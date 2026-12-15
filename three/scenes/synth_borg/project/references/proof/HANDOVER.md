# Handover: references

Date 2026-12-15. Branch `main`, nothing committed. Read [PROOF.md](PROOF.md) first (true counts, history of the eye rounds).

## State of each band

Folders are under `project/references/artifacts/`; each has a `SOURCE.json` (source page, author, licence, camera data).

- orbit, 5, `commons-iss-night`: `ISS-30_City_lights_of_Dubai...`, `ISS-53_New_York_City...`, `ISS-67_City_lights_of_Curitiba...`, `ISS-67_City_lights_of_Rio_De_Janeiro...`, `Windy_City_of_Lights_(153622)`. Target 6. `Lights_of_Java` passed one round and failed one.
- high flight, 6, `commons-aerial-night`: Drone shots of Akihabara Station, Kanda River, Tokyo Dome, Aerial view of Tokyo 2017 (1), Roppongi aerial at night, Shinjuku station aerial night.
- roof height, 4, `commons-rooftop-night`: `Marina_City_rooftop_view`, `West_Jordan_viewed_from_West_Kowloon_Station`, `Xiqu_Centre_viewed_from_West_Kowloon_Station`, `SanLiTun_at_night_from_Migas_rooftop`. Under the bar of 5.
- street, 6, `commons-street-night`: Kabukicho red gate 01, Yasukuni-dori with taxis, Dotonbori, Colorful neon street signs in Kabukicho, Myeong-dong street by night, Namdaemun-ro and Aloft.
- Group `none`: 11 mood files and 37 pictures of city-references (film stills, concept art). The user now lets film pictures of Coruscant and the Blade Runner city count for a band (see item `references` in `project/TODO.md`). The index and the stats still list them as band `none`. They have no band yet and no licence.

## Tools and the one command

All in `three/scenes/synth_borg/tools/`, run with `.venv/bin/python`:
- `reference_stats.py`: the one command. Prints, for each band and picture: sky number, near-black share, luminance percentiles, blobs, spacing, hue histogram. Night test: sky above `NIGHT_SKY_MAX` (56) goes to "not night". Reads only files listed in a `SOURCE.json` plus the two local folders (no recursion). Band of a picture: `band` field of its `SOURCE.json` row. For film pictures a new source file with a band must exist, or a band table in the script. Run time: 15 to 60 s on an idle machine; 40 min when the load was 700.
- `reference_index.py` (needs `PYTHONPATH=three/scenes/synth_borg/tools`): writes `proof/INDEX.md` (82 rows now). The film picture rows are built in the function `rows()`.
- `reference_fetch.py`: lists Commons titles in `SOURCES` (folder: band, titles), reads API data, saves pictures and `SOURCE.json`. It skips files that exist. Not needed for film pictures.
- `reference_sheet.py <dir>` (same `PYTHONPATH`): contact sheets of 480 px tiles for each band plus a `.txt` with tile numbers. It reads the band from `SOURCE.json`.

Run twice, raw output to `traces/stats-run1.txt` and `stats-run2.txt`, compare with `cmp`. Last hash `0f1c91e098a51a01f6b8a8ee4e252741a9e6296d9391bf9425444007701a2bde`.

## Eye check procedure

- Rubric, frozen: `artifacts/screening-6/rubric.md` (copies in `screening-8` to `screening-11`). For each tile: night (DARK_NIGHT, TWILIGHT, DAY), camera height (ok, too_low, too_high) in the terms of the band, obstruction. Pass = DARK_NIGHT, ok, none.
- Procedure: make sheets with `reference_sheet.py`, start the `shot-reviewer` subagent with the rubric path and the sheet paths. The reviewer sees 480 px tiles only: a triage. Same photograph gets different answers in different rounds. The lead's rule: a photograph counts when it passes the night number and 2 eye rounds in sequence (rounds 11 and 12 did this; sheets in `artifacts/screening-11`).
- Observation-deck views fail as "too high" for roof height. A roof or high-floor view among roofs is needed.
- For film pictures the rubric does not fit (no night number needed for stills, but check it): write a new frozen rubric for them first.

## Rejected candidates

About 70 photographs failed and were deleted from disk and from `reference_fetch.py`. Their verdicts are in the reviewer reports of the session record and in the sheets `artifacts/screening-2` to `screening-11` (sheets show the tiles that existed then). Reasons: twilight sky, aircraft wing or engine, camera too low (walkway, hillside, terrace), too high (observation decks), dark foreground over 20 percent, glare, faint city (orbit). The review round 1 and 2 files are `proof/review-1.md`, `proof/review-2.md`, crops in `artifacts/review-1`, `artifacts/review-2`.

## Rate limit facts (Wikimedia Commons)

- Search (`list=search`, `generator=search`) fails often with HTTP 200 and `cirrussearch-too-busy-error`, or empty results. Wait 60 to 120 s, spacing of 20 to 40 s between queries.
- Category listing (`generator=categorymembers`) works. Find category names with `list=search&srnamespace=14`. Good source: `Category:Night skylines`, `Category:Aerial photographs of Tokyo at night`, `Category:Views from ...`.
- Downloads of thumbnails give HTTP 429 in bursts; `reference_fetch.py` retries with growing waits and sleeps 2 s between files. A run of 20 files takes 5 to 10 min. Use User-Agent `reference-collector/1.0`.
- Commons returns thumbnails of 2560 or 3840 px width.
- Unsplash, Pexels and Flickr: not tried (key needed or pages block `curl`).

## Open faults

- Roof height 4 (bar 5), orbit 5 (target 6).
- `NIGHT_SKY_MAX` 56 is my choice from a gap in the measured values. It catches bright twilight, not blue hour with a dark sky.
- `Windy_City_of_Lights` has the camera only in the author text; `Vegas`-like frames with no camera data do not exist now. 20 of 21 photographs have EXIF data in `SOURCE.json`.
- Picture URLs of the `.pic` files are not recorded, except `city-02.pic`.
- The tang files: `tang-01` equals `tang-04` (byte-identical), `tang-02`, `tang-03`, `tang-05` are line drawings on white. They distort the group `none`.
- `proof/PROOF.md` is for round 3 and says "not complete". Round 3 has not been started with a reviewer.
- The stats script is slow on a loaded machine; no cache.
