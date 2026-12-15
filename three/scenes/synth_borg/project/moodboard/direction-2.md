# Art direction 2 of the user (mood board version 2, 2026-12-15 23:30)

Source: the user pasted the direction text of the mood board into the lead pane (evidence level 4: the user's own marks and axes). The board is the artifact `4e2723f6-4a52-4851-958e-bd539c4defb6`, version 2 with 56 pictures. The picture files are in `moodboard/artifacts/board/` (ids in `pictures.json`). This file replaces `direction-1.md`.

Aspects: none ticked, so each mark means the whole picture ("all aspects"). Notes: none.

## Look axes (0 is the left end, 100 is the right end)

| Axis | Value | The user's text |
|---|---|---|
| Stylized to Hyperreal | 69 | toward hyperreal |
| Clear air to Thick haze | 62 | toward thick haze |
| Soft contrast to Deep black, hard contrast | 60 | toward deep black, hard contrast |
| Calm sky to Busy traffic | 80 | Busy traffic |

The text names these four axes only.

## Target pictures (39)

| Height band | Count | Pictures |
|---|---|---|
| orbit | 2 | `mood-09` Coruscant from orbit; `film-18` Andor, Coruscant from orbit |
| high flight | 12 | `mood-03` Coruscant, Galaxies Opera House; `mood-04` Coruscant by day; `film-01` Blade Runner, city overview; `film-06` Blade Runner, opening city, large; `film-07` Blade Runner, pyramid and spinner; `film-08` Blade Runner, police tower from above; `film-09` Blade Runner 2049, spinner over the grey city; `film-04` Coruscant, night chase; `film-19` Coruscant, senate towers at night; `film-20` Coruscant, temple and lights; `coruscant-01` Coruscant towers at night; `blender-c` Blender, towers from above |
| roof height | 12 | `mood-01` Blue fog city, flying car; `mood-05` Blade Runner, sign tower; `mood-08` Coruscant towers at dusk; `film-10` Blade Runner 2049, towers in green haze; `film-11` Blade Runner, wet roof edge; `film-12` Blade Runner, roof in rain, sign; `film-21` Coruscant, balcony at night; `film-22` Coruscant, apartment view, towers; `film-23` Coruscant, terrace and skyline; `film-24` Coruscant, green towers; `film-25` Coruscant, sign wall and speeder; `coruscant-02` Coruscant concept art |
| street | 11 | `mood-02` Blade Runner fan art, wet street; `mood-11` Blade Runner 2049, orange haze; `film-02` Blade Runner 2049, street in fog; `film-03` Blade Runner 2049, signs; `film-13` Blade Runner, street signs from above; `film-14` Blade Runner, street in steam; `film-15` Blade Runner, street machines; `film-16` Blade Runner, deep street, towers; `film-17` Blade Runner 2049, street in rain; `film-05` Coruscant, night street; `blender-b` Blender, platform in rain |
| no band (vehicles) | 2 | `mood-07` Flying police car; `mood-10` Car concept art |

## Avoid pictures (1)

- `mood-06` Interior concept art.

## Change from direction 1

- All 19 targets of direction 1 stay. The 20 new film pictures of version 2 (`film-06` to `film-25`) are all targets. The one picture to avoid is the same.
- Four axes are set. Direction 1 had no axis.

## Reading of the lead (not the user's words)

- The target is the film look of Coruscant and of the Blade Runner city at every height. The real night photographs are not a target.
- Hyperreal 69, not 100: the look of a film picture (a film still, a matte painting), not the look of a photograph.
- Busy traffic 80 is the axis that is farthest from the middle: many vehicles with their own light in the sky, at each height. This gives weight to the item `moving-parts`, and vehicles are targets too (`mood-07`, `mood-10`, `film-07`, `film-09`, `film-25`).
- Thick haze 62 and deep black 60: haze with depth, and black that stays black. The first look had no haze (`first-look-round1.md`).
- Orbit has two targets now. Rain, steam, wet surfaces and signs are in many targets (`film-11`, `film-12`, `film-14`, `film-17`, `film-03`, `film-13`, `blender-b`).
- Three targets are not night pictures (`mood-04` day, `mood-11` orange haze, `mood-01` blue fog): note of the reviewer of `references`, round 3.

## Open after this direction

- The index and the statistics of the accepted item `references` hold the marks of direction 1 (`references/local_pictures.json`, `proof/INDEX.md`). The band ranges of the targets must be made again from direction 2 before the item `look-review` uses them.
- `tools/approach_targets.py` holds the target list of direction 1 for orbit and high flight.
