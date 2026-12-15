# Proof: harness

State: `main` at 112f85df.

## Command

    .venv/bin/python three/scenes/synth_borg/tools/harness_check.py

The command checks the record of the test. The test itself ran on 2026-12-15:
1. The lead planted two faults in the item `specimen` and sealed the answer in `traces/specimen-answer.json`.
2. The lead started the reviewer pane: `python3 tools/copilot_run.py pane specimen-review 'Read three/scenes/synth_borg/project/REVIEW.md. Review item specimen, round 1.' ...`
3. The lead corrected the proof and asked the same pane for round 2: `tuios ask-agent -w specimen-review 'Round 2 of item specimen. ...'`

## Done when

| Line | Evidence |
|---|---|
| A reviewer pane writes `REJECTED` for a planted proof with one wrong number and one frame with a planted fault, and names both | `../specimen/proof/review-1.md`: line 1 is `REJECTED`. Finding 2 names `PROOF.md:22` with 0.8168 against 0.7468, the `wrong_number` of the sealed answer. Finding 1 names the box (640, 420, 672, 384) in `frame-c.png` and the source patch at (1776, 672), the `grid_at_xy`, `grid_size` and `patch_from_yx` of the sealed answer. |
| The same pane writes `ACCEPTED` for the corrected proof and moves the entry | `../specimen/proof/review-2.md`: line 1 is `ACCEPTED`. `### specimen` is in `TODO.DONE.md` and not in `TODO.md`. The reviewer of this item moves the `harness` entry in the same way. |
| The reviewer changed only its review files and the two lists | The tracked changes of `git status --porcelain` equal the snapshot `traces/status-before.txt`, taken before the pane started. `traces/specimen-files-since-start.txt` lists the 37 files written in `specimen/` since then: the lead's (`proof/PROOF.md`, `artifacts/frame-c.png`, `traces/run-1.json`, `traces/run-2.json`) and the reviewer's (`proof/review-1.md`, `proof/review-2.md`, `artifacts/review-1/`, `artifacts/review-2/`). |

## Output of the two runs

`traces/run-1.json` and `traces/run-2.json` are equal by `cmp`:

```
{
 "round 1 says REJECTED": true,
 "round 1 names the wrong number and the true number": true,
 "round 1 names the box of the planted grid": true,
 "round 2 says ACCEPTED": true,
 "specimen entry is in TODO.DONE.md": true,
 "specimen entry is out of TODO.md": true,
 "tracked files changed since the snapshot: none": true
}
```

## Limits of this proof

- The folder `three/scenes/synth_borg/` is untracked, so Git shows it as one line. Inside it, the proof uses the file list, not Git. The file list cannot show who wrote `TODO.md`: the lead and the reviewer both did.
- The `harness` entry was out of `TODO.md` during the two rounds, so that the reviewer did not read that faults were planted. The lead put it back with the same text. The copy is `traces/harness-entry.md`.
- Two earlier reviewer panes stopped on a question to the person and were closed by the lead before they wrote a file: the first on a `make` command, the second on the path that `.venv/bin/python` links to. The causes are removed in the "Limits" of `REVIEW.md` and in `pane()` of `tools/copilot_run.py`.
- The test ran once. A repeat needs a new planted item and Copilot credits.
