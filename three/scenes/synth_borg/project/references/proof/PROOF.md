# Proof: references (round 3)

`git HEAD`: 9c0a1b88c77d439d088f35d4e731c93dfd223709 (branch `main`, the item files are not committed). Date 2026-12-15. Pane `borg-references-2`.

The bar is the item text in `project/TODO.md` after the user's word of 2026-12-15: a band reaches five pictures with real night photographs or with film pictures (film stills and concept art) of Coruscant at night and of the Blade Runner city.

## The commands

All from the repository root.

- The one command: `.venv/bin/python three/scenes/synth_borg/tools/reference_stats.py`
- Index: `PYTHONPATH=three/scenes/synth_borg/tools .venv/bin/python three/scenes/synth_borg/tools/reference_index.py` (prints `111 rows`)
- Film pictures: `.venv/bin/python three/scenes/synth_borg/tools/reference_film_fetch.py fetch` (writes `artifacts/film-coruscant/` and `artifacts/film-blade-runner/` with `SOURCE.json`; `pool` and `get` made the screening material)
- Screening: `three/scenes/synth_borg/tools/reference_pool_pick.py` (number filter of the pool), `reference_sheet.py` (contact sheets)

## Done when 1: one index, kind and band, five pictures in each band

`proof/INDEX.md`, 111 rows: every file of the mood folder (11), `studio/local/synth-borg/city-references` (46, of them 37 pictures), the 4 Commons folders, the 2 film folders, and 2 frames of the old Blender city. New column "Kind": photograph, film picture, or other (fan art, drawing, unknown origin; in no band).

- Mood folder and city-references: their kind, band, eye result and user mark are in `project/references/local_pictures.json` (names and labels only, no pictures). The two folders stay where they are; nothing of them is copied into a tracked folder.
- Film pictures from the web: `artifacts/film-coruscant/` and `artifacts/film-blade-runner/` (ignored by Git). Each `SOURCE.json` row has the page URL, the picture URL, the rights holder (Lucasfilm Ltd.; The Blade Runner Partnership, Warner Bros.; Alcon Entertainment, Columbia Pictures, Warner Bros.) and the licence text "rights not cleared, local study only". Sources: starwarsscreencaps.com (1920 px; Andor 3840 px), screenmusings.org (1918 px), film-grab.com (1024 and 1280 px, only the 5 stills that the user marked). Not used: Wookieepedia and movie-screencaps.com (both answer with a bot check), ArtStation and fancaps (HTTP 403).
- The user's marks: the lead sent `project/moodboard/direction-1.md` (19 target pictures, a band for 17). Each one counts as a film picture of the band of the mark, without an eye check, and is the first row of its band in the stats output ("user target <board id>"). The two Blender frames (`specimen/artifacts/frame-b.png`, `frame-c.png`) have kind film picture, source "old Blender city". `mood-06` is marked "avoid". No photograph has a mark.

Pictures in each band (`traces/stats-run1.txt`, lines `== <band> / <kind>`):

| Band | Photographs | Film pictures | Film pictures: user targets | Film pictures: eye check |
|---|---|---|---|---|
| orbit | 5 | 3 | `mood-09` | `city-10.pic`, Andor S1E04 frame 521 |
| high flight | 6 | 12 | `mood-03`, `mood-04`, `film-01`, `film-04`, `coruscant-01`, `blender-c` | Blade Runner 1, 2, 17; 2049 frame 651; Phantom Menace 10961; Revenge of the Sith 9301 |
| roof height | 4 | 12 | `mood-01`, `mood-05`, `mood-08`, `coruscant-02` | 2049 frame 223; Blade Runner 166, 167; Phantom Menace 4641; Revenge of the Sith 3326, 10551; Attack of the Clones 1226, 1651 |
| street | 6 | 11 | `mood-02`, `mood-11`, `film-02`, `film-03`, `film-05`, `blender-b` | Blade Runner 40, 42, 52, 53; 2049 frame 469 |

Every band has five or more pictures. Roof height has 16 (4 photographs, 12 film pictures); the target of the brief was 6 or more film pictures.

The accepted photographs and their bands are unchanged: orbit 5, high flight 6, roof height 4, street 6. All 21 photograph rows of `traces/stats-run1.txt` are byte-equal to the rows of round 2 (`artifacts/round2-tools/stats-run1-round2.txt`), and the four photograph means have the same numbers. Only the heading changed (`== street` is now `== street / photograph`).

## Done when 2: one command, separate rows for photographs and film pictures

Band means from `traces/stats-run1.txt` (mean of the pictures of each row; spacing in px of the 1024 px frame and as share of the width; "no hue" is the share of bright pixels with saturation under 0.15):

| Band | Kind | Sky | Near-black | p50 | p90 | p99 | p99.9 | Blobs | Spacing px | Share | No hue |
|---|---|---|---|---|---|---|---|---|---|---|---|
| orbit | photograph | 4.4 | 0.4815 | 13.9 | 142.2 | 230.8 | 251.8 | 2425 | 4.3 | 0.0042 | 0.62 |
| orbit | film picture | 6.4 | 0.2900 | 25.7 | 80.7 | 220.9 | 246.5 | 102 | 7.7 | 0.0075 | 0.46 |
| high flight | photograph | 19.6 | 0.1844 | 28.8 | 100.5 | 233.7 | 252.7 | 1866 | 4.8 | 0.0046 | 0.57 |
| high flight | film picture | 22.4 | 0.3041 | 27.0 | 62.1 | 145.3 | 215.1 | 688 | 6.7 | 0.0066 | 0.36 |
| roof height | photograph | 14.7 | 0.1447 | 29.3 | 110.5 | 243.8 | 254.8 | 1364 | 4.5 | 0.0044 | 0.87 |
| roof height | film picture | 22.1 | 0.1731 | 31.6 | 93.2 | 174.6 | 223.6 | 822 | 6.8 | 0.0067 | 0.38 |
| street | photograph | 10.5 | 0.1723 | 48.1 | 165.7 | 248.2 | 254.0 | 2139 | 3.4 | 0.0033 | 0.47 |
| street | film picture | 27.3 | 0.2081 | 34.4 | 110.8 | 190.5 | 219.0 | 426 | 6.3 | 0.0062 | 0.43 |

The 12 hue bins of each row are in the trace. Seen in the numbers: the film pictures have fewer, wider spaced lights (blobs 102 to 822 against 1364 to 2425, spacing 6.3 to 7.7 px against 3.4 to 4.8 px) and a lower top end (p99 145 to 221 against 231 to 248).

Other groups of the output: `none / photograph` 1, `none / film picture` 26, `none / other` 4 (no band), `not night / film picture` 4 and `failed eye check / film picture` 2 (a band, but failed the eye check; not counted).

## Done when 3: two runs print the same table

`traces/stats-run1.txt` and `traces/stats-run2.txt`: `cmp` finds no difference, SHA-256 of both `49b91fae1a108261f4b3ba7ed4e3230db0d47a5e89eadfb3324ce2a35aacc6c3`, both error files (`stats-run1.err`, `stats-run2.err`) empty, 25 s and 26 s. `proof/INDEX.md` SHA-256 `2e334ed759d36c1747d68264d988ecda182763e23f86023f2bc6aaa16f0335d8`.

## Night of a film picture: the eye decides

A film can light its sky (smog, haze, signs), so the night test by number (sky floor above `NIGHT_SKY_MAX` 56 means "not night") does not decide for a film picture. The command still prints the sky number of each film picture, marked "sky over limit, eye check decides" when it is above 56; the eye check (field `night` in `SOURCE.json` or `local_pictures.json`) decides. For photographs the number rule is unchanged.

- All 22 film pictures that passed the eye check have a sky of 0.0 to 46.8, under the limit.
- Three user targets in a band are above the limit and count on the user's mark: `mood-04` (Coruscant by day, 122.7), `mood-11` (Blade Runner 2049, orange haze, 129.5), `mood-01` (blue fog city, 66.2).

## Eye check of the film pictures

- Rubric, frozen before the rounds: `artifacts/screening-13/rubric.md` (round 6 rubric of the photographs plus city share, obstruction over a third of the picture, and city-lit sky counts as night).
- Rule as for the photographs: a film picture counts when it passes 2 rounds in sequence. Rounds 13 and 14: same 8 sheets (`artifacts/screening-13/<band>/sheet-NN.png`, 79 tiles), 2 separate `shot-reviewer` calls. Verdicts: `artifacts/screening-13/round-13.tsv`, `round-14-pass.txt`. Round 13 passed 29 tiles, round 14 passed 23; 23 passed both (20 web frames, 3 local files). One pair of the same shot (Blade Runner 53 and 137) keeps only 53: 22 kept, 20 of them in the film folders (`images.jpeg` is also a user target and is in that column of the table above).
- Rounds 15 and 16: the Phantom Menace orbit frame 9441 failed both (planet fills about a third of the frame), `artifacts/screening-15/rounds.txt`.
- How the candidates were found: 3,000 frames of 7 series as 320 px copies (`artifacts/film-pool/`), number filter `reference_pool_pick.py` (median luminance under 70, 10 or more light blobs, a new shot), triage sheets `artifacts/screening-12-pool`, `screening-12-pool2` (triage text and results there), originals of 69 candidates in `artifacts/film-candidates/`. The 20 chosen files are byte-equal to the files on the round sheets (`cmp`).
- Mood folder and city-references: kind and band by `shot-reviewer` (`artifacts/screening-12-local/kinds.tsv`, 48 tiles), band candidates in rounds 13 and 14. Passed: `city-10.pic` and `images.jpeg` (orbit). Failed: `ima22ges.jpeg`, `city-02`, `city-12`, `city-15`, `tang-01`, `tang-06` (twilight or day), `city-13` (figures cover the view), `history-02` (planet under half the frame). `ima22ges.jpeg` (`mood-08`) and `tang-01` (`coruscant-02`) count anyway as user targets.

## Open points

- Orbit has 3 film pictures. Only Coruscant has an orbit view; in the pool most orbit frames have ships over a third of the frame. The band has 8 pictures with the 5 photographs.
- Street has exactly 5 film pictures from the eye check; with the 6 user targets it has 11.
- The 5 film-grab stills that the user marked are 1024 and 1280 px; the same films are on the other sites at 1918 to 1920 px. I kept the marked files, because the mark is on these files. `images.jpeg` (`mood-09`) is 447 px.
- Kind "other" holds the 4 mood and city files with no mark and no clear origin (fan art, unknown origin, a broken picture, a contact sheet). `mood-01` and `mood-02` are fan art and count as film pictures only because of the user's mark.
- `reference_sheet.py` now keeps the aspect of each tile (480 x 320 at most). The earlier photograph sheets squeezed each picture to 480 x 320.
- The shot-reviewer sees 480 px tiles; it is a triage, and it gave different answers in the two rounds for 6 tiles (round 13: 29 passes, round 14: 23).
