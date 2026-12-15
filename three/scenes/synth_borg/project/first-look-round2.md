# First look, round 2 (2026-12-16, 00:30)

Judge: `shot-reviewer`. Rubric: `rubric-first-look.md` (frozen, the same as round 1). Frames: `kit-scene/artifacts/run-1/grab/{street,high,orbit,roof}.png` of 00:18 and 00:19, the Syphon grabs after the fix of finding 1 of `kit-scene/proof/review-1.md` (streamed batches placed on upload). Each still frame of run 1 equals its grab (0.00 % of the pixels differ by more than 8 luma). Numbers: `tools/pixel_check.py`.

| Frame | Overall (1 to 5) | Mood (1 to 5) | Failed lines | Mean luminance | Near-black share | Round 1: overall, mood, mean, near-black |
|---|---|---|---|---|---|---|
| `street` | 2 | 2 | lights, repetition, detail | 15.0 | 55 % | 3, 2, 15.0, 55 % |
| `high` | 2 | 1 | city, lights, repetition | 18.5 | 30 % | 2, 2, 18.5, 30 % |
| `orbit` | 1 | 1 | whole, city, lights, depth | 8.3 | 79 % | 2, 1, 7.8, 84 % |
| `roof` | 2 | 2 | whole, lights, repetition, detail | 13.7 | 46 % | 1, 1, 29.1, 40 % |

Worst faults, in the judge's words:

- `street`: flat pure-black slab undersides over about 35 % of the frame; few lights, nearly one colour (cool white and cyan, one orange tick); the floor is blurry cloudy noise near the camera; a brick or tile grid repeats on the tower faces.
- `high`: does not read as a city (ribbed organic plates, no streets, no building masses); a few equal small orange and white rectangles are the only lights; the same oval-cavity plate repeats.
- `orbit`: ragged limb with spikes, a flat unshaded disc; black trenches read as holes in the shell; no coloured lights, one pale specular patch at the bottom.
- `roof`: pure-black areas that cannot be told from holes (lower left, a band between the towers); flat untextured tower faces; a few orange and cyan hairlines are the only lights; a tiled wavy texture on the decks.

Notes:

- `street` and `high` have the same pixel numbers as in round 1 (the fault of finding 1 changed them by 0.44 % and 0.77 % of the pixels), and the judge gave them one point less on one score: a spread of one point on the same picture. `judge-calibration` measures this spread.
- The roof frame of round 1 held the coarse batches stacked at the world centre (`kit-scene/proof/review-1.md`, finding 1): its "one flat, untextured blue face" is gone.
- Not decided by this look, as in round 1: whether a black area is unlit or missing geometry. Item `geometry-coverage` decides it with flat light and triangle counts.
