# Hand-over of the pane borg-plan (2026-12-15, 23:22)

Brief: `briefs/borg-plan.md`. All five parts are written. Nothing is committed: the lead commits by path.

## State

| Part | File | State |
|---|---|---|
| Feature set | `project/FEATURES.md` | 140 rows: 74 `none`, 65 `partial`, 1 `done` |
| Check | `tools/feature_check.py` | two runs with the same output, `RESULT OK`, exit 0 |
| Open items | `project/TODO.md` | 29 open items, 16 of them new |
| Root plan | `PLAN.md` | rewritten for the Three.js city, 21 numbered lines |
| Brief | `project/BRIEF.md` | 8 places changed, one paragraph added |

## Commands

```sh
.venv/bin/python three/scenes/synth_borg/tools/feature_check.py              # coverage, exit 1 on a fault
.venv/bin/python three/scenes/synth_borg/tools/feature_check.py --complete   # also fails unless every feature is done
.venv/bin/python three/scenes/synth_borg/tools/feature_check.py --features <copy>   # negative control on a planted copy
```

Output of the runs: `project/plan/traces/run-1.txt`, `run-2.txt` (equal by `cmp`), `negative-control.txt` (a copy with one row removed and one wrong item name: 4 faults, exit 1), `complete.txt` (exit 1, "not complete"). The folder is ignored by Git.

The check needs two files that Git ignores: `scene-readout/artifacts/run-1/readout.json` and `city-package/artifacts/package/` (`manifest.json`, `lights/fixtures.json`). If one is missing, it stops with exit 2 and names the tool that makes it. It reads the old plan with `git show 3a80cbe4:PLAN.md`.

## New items (16)

`geometry-coverage`, `far-lights`, `atmosphere`, `anti-aliasing`, `lighting`, `rain`, `steam`, `live-controls`, `look-review`, `scene-page`, `show-package`, `camera-weight`, `swarm-flight`, `subject-choice`, `optimization`, `focus`.

## Changes to items that existed

- In work, one change: `approach` got one "After" line (`geometry-coverage`, `far-lights`, `atmosphere`). `frame-budget`, `kit-scene`, `judge-calibration` and `planet-scale` have no change. The reviewer's removal of `references` stays.
- `effect-prices`: the sum is a report, and it does not wait for `frame-budget` (mail 104).
- `delivery`: it does not wait for `fps_trustworthy`, a false value is a warning; 60 fps is the bar of `optimization`; "After" has `package-serving` too (mail 109).
- `materials`: three lines added (graphs for `mass`, `planet` and the lamp glass with window light; pools by height; the feature rows).
- `director`: the ten entries of `SHOTS` by name; no zoom on a pulse; the Ride camera stays out of the blocks; the feature rows.
- `moving-parts`: four lines added (each event kind in the played trace; vehicle detail levels and afterglow; vehicle and lift lights; the feature rows). The sentence on rain, steam and focus is corrected.
- `views`: the eight held views of `SHOTS` by name; a report of the GPU time; the feature rows; "After" has `lighting`, `rain`, `steam`, `live-controls` too.
- `free-flight`: one line added (a free pose from outside).
- Rules: the paragraph on `FEATURES.md` at the top; step 6 (the lead sets the rows to `done`); the order list with the warning rule of mail 109; four rows in "Assumptions".

## Findings (evidence level 3 unless a level is given)

- 15 of the 25 control rows of the old city have no `three.scenes` entry for `synth_borg` (`osc/contract.json`, by `jq`).
- The proved trace of `simulation-core` holds 6 of the 12 event kinds: no `closure`, no `boarding`, no effect kind (`simulation-core/proof/PROOF.md`, level 1). `boarding` comes from `catalog.py:213`; `sim/` holds no catalog.
- The old city has no steam and no smoke (no material, no ribbon: `build.py:218`, `build.py:294-297`). The vents and stacks exist as positions (`section.py:118`, `high_city.py:204`), but the package does not hold them.
- The rain of the old city is fixed to the camera (`runtime.py:240-248`).
- `night_blocks` is in the package and no material reads it.
- No item held: the lights, the far lights, the air, the live wiring of the control rows, the old scene page, the show package.

## Open points

- The rows of an accepted item must go to `done`, or the check fails (rule: `done` only with an item in `TODO.DONE.md`, and the reverse). Today all rows of accepted items agree.
- `REVIEW.md` is not changed. The warning rule of mail 109 asks the reviewer to copy warnings to the review file: the lead decides if `REVIEW.md` gets that line.
- `AGENTS.md` and the briefs of the other panes are not changed.
- Open decisions for the user: the list in `PLAN.md`, "Open decisions for the user".
