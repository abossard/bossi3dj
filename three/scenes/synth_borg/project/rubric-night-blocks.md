# SYNTH-BORG in Three.js: rubric of the `night_blocks` rating

Frozen on 2026-12-16, 01:40, before the rating, for the item `far-lights` (its "Done when" line on `night_blocks`). The line of the question is from `borg-far` (mail 170). The target look: `moodboard/direction-2.md` (hyperreal, thick haze, deep black, busy traffic).

Each sheet is one camera pose with two frames, A and B, of the same scene at the same pose. One of them has a graph that reads the map `night_blocks`, the other has not. Which one is A is shuffled for each pose; the key is not given to the judge. Tiles of each sheet: row 1, A and B whole (scaled to 480 x 270); rows 2 and 3, A and B at full size (crops of 480 x 270 pixels at the centre and at 70 % of the frame height).

For each sheet answer:

| Line | Question |
|---|---|
| choice | Which frame reads more like the lights of a real night city seen from this height in a film still: separate points of light along streets and blocks, and no pattern that repeats or tiles? Answer `A`, `B` or `equal`. |
| box | The tile and the pixel box (in that tile) of the part that decides. For `equal`, the part that you compared. |
| faults | For each frame, a fault that a viewer sees (a repeated pattern, a tiled texture, a uniform grid of equal dots, clipped white areas), or `none`. |
| reason | One sentence. |

Sheets: `far-lights/artifacts/rating-1/sheet-<pose>.png`, made by `tools/ab_sheets.sh` from `far-lights/artifacts/run-1/frames/night0-*.png` and `night1-*.png`. The key: `far-lights/artifacts/rating-1/key.json`.
