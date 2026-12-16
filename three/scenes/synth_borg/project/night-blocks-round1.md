# `night_blocks` rating, round 1

2026-12-16, 01:50. Rubric: [rubric-night-blocks.md](rubric-night-blocks.md) (frozen, `69f2c6d0`). Judge: `shot-reviewer`, blind; the key (`far-lights/artifacts/rating-1/key.json`) was applied after the verdict. `night1` has the graph that reads `night_blocks`, `night0` has not. Frames: `far-lights/artifacts/run-1/frames/` of `borg-far`.

| Pose | A | Choice | Winner | Reason of the judge (short) |
|---|---|---|---|---|
| orbit (19 km) | night1 | A | with the graph | many small separate points along block edges; without, the points merge into blurred blocks |
| h30000 | night0 | equal | none | no difference; both show the same honeycomb of equal dots in the bright cluster |
| high | night0 | equal | none | same frames, no light at all, a mirrored swirl of dark brown geometry |
| h10000 | night1 | A | with the graph | separate lights along the street; without, the lights run together |
| h04000 | night1 | equal | none | flat blue and orange block faces, no point lights in either |
| roof (535 m) | night1 | equal | none | one large dark brown face, no light in either |

Result: with the graph 2, without 0, equal 4. The graph stays (decision by information, level 2: this rating and `traces/night-spots-run-1.json`, 696 against 4,037 light spots at 19 km). Open: both wins name "the other frame is soft", so the proof must say whether `night_blocks` adds the detail or something else differs between the two runs.

Faults that the judge saw in both frames (not of `night_blocks`, for the look items):

- `high` and `roof`: no light at all. `high`: a mirrored, repeating swirl of dark brown geometry.
- `h30000` and `h10000`: a honeycomb of equal blue and orange dots in the bright cluster (repetition).
- `h04000`: flat-colour block faces, no point lights.
