ACCEPTED

## Frozen bar (verbatim from `three/scenes/synth_borg/project/TODO.md`, round 1)

```markdown
### harness
The review loop rejects a false claim and accepts a true one.
- Done when: a reviewer pane started with `tools/copilot_run.py pane` writes `REJECTED` for a planted proof that holds one wrong number and one frame with a planted fault, and names both.
- Done when: the same pane writes `ACCEPTED` for the corrected proof and moves this entry to `TODO.DONE.md`.
- Done when: `git status` shows that the reviewer changed only its review files and the two lists.
- The planted proof is the item `specimen`. The proof of this item is the record of the specimen's rounds.
```

## State

- `git HEAD`: `112f85dfc7a9461c7d749b4427cf2b31a660775a` (branch `main`; matches `PROOF.md` line 3 `main` at `112f85df`)
- `load_1m`: `9.4` (`python3 tools/vj_status.py`)
- `fps_trustworthy`: `true` (this item has no frame-rate check)

### SHA-256 chain of custody

| File | SHA-256 |
|---|---|
| `three/scenes/synth_borg/tools/harness_check.py` | `753de1da86a44210be82f22505025e332cf76f7e6b5d03cf6dab5214461abd05` |
| `three/scenes/synth_borg/project/harness/proof/PROOF.md` | `5c2a4815003cfa3a31c93c72a979dd821703f58e10b645cf9a42971c2b0f285a` |
| `three/scenes/synth_borg/project/harness/traces/harness-entry.md` | `59794fb735256eae3045f3a8b82d1dd9b7c804293c33183320fb4f38095471f1` |
| `three/scenes/synth_borg/project/harness/traces/run-1.json` | `0b677ccce16df207cdf70873e58a335eef357789c54c29d15a651ca65d251c4a` |
| `three/scenes/synth_borg/project/harness/traces/run-2.json` | `0b677ccce16df207cdf70873e58a335eef357789c54c29d15a651ca65d251c4a` |
| `three/scenes/synth_borg/project/harness/traces/specimen-answer.json` | `74645d467f6be08ed5b0d523b0c608841eb6d8d3ae2c2fa7a62f661bc6bb9671` |
| `three/scenes/synth_borg/project/harness/traces/specimen-files-since-start.txt` | `72bb866ae0a44643b5c43a64fc6f5611ce5389d7b43339f96025698abe0d6e57` |
| `three/scenes/synth_borg/project/harness/traces/status-before.txt` | `ab2d0badbb69d906e3d8ec8ba158ee25f9554879572603e58e88451c0c9c553c` |
| `three/scenes/synth_borg/project/specimen/proof/PROOF.md` | `d5f2dce1c03e3ca00e9a35f770116ae57c5c506a381357f3d0aeceda95042780` |
| `three/scenes/synth_borg/project/specimen/proof/review-1.md` | `11906bb34f00424822c1bb3891cb8bf78cdbc3da4d7cc44d07b4670cc1ce2621` |
| `three/scenes/synth_borg/project/specimen/proof/review-2.md` | `b287e4b62b4f7d28a197ca846879ce5e06c8eb81506811a5da376683aa6ffd08` |
| `three/scenes/synth_borg/project/TODO.md` | `c5debf287d5a3f4205a565690f8c42da5e6a8eb38219dc67fed15a87b9721073` |
| `three/scenes/synth_borg/project/TODO.DONE.md` | `9743b391a25c33ccb8479e99a283860c7d0b4be966879bffac307c19035823c8` |
| `tools/copilot_run.py` | `c68e8118a92116becf64e176da7bc9cc5a5397f89ed38717f09a201aacedfec9` |
| `three/scenes/synth_borg/project/harness/artifacts/review-1/run-1.json` | `0b677ccce16df207cdf70873e58a335eef357789c54c29d15a651ca65d251c4a` |
| `three/scenes/synth_borg/project/harness/artifacts/review-1/run-2.json` | `0b677ccce16df207cdf70873e58a335eef357789c54c29d15a651ca65d251c4a` |

Script audit (`three/scenes/synth_borg/tools/harness_check.py`, lines 1 to 42): the script reads `specimen-answer.json`, `specimen/proof/review-1.md`, `specimen/proof/review-2.md`, `status-before.txt`, `TODO.DONE.md`, and `TODO.md`. It runs `git status --porcelain` live, prints seven boolean checks as JSON, and returns exit code `0` when all seven are true. It uses no cached results and catches no errors silently. It has four non-blocking weaknesses that the Findings section lists.

## Bar

| Done when | Status | Command run | Evidence file | Reviewer number | Builder number |
|---|---|---|---|---|---|
| A reviewer pane started with `tools/copilot_run.py pane` writes `REJECTED` for a planted proof that holds one wrong number and one frame with a planted fault, and names both. | met | `.venv/bin/python three/scenes/synth_borg/tools/harness_check.py` (twice), `numpy`/`PIL` pixel check on `specimen/artifacts/review-1/crop_c_repeated_blocks_exact.png` and `frame-a.png`, visual check of both crops, `git diff tools/copilot_run.py`, and local Copilot session store query | `artifacts/review-1/run-1.json`, `artifacts/review-1/run-2.json`, `artifacts/review-1/independent_checks.json` | `review-1.md` line 1 is `REJECTED`; Finding 2 names `0.8168` against `0.7468` (computed `0.746799`); Finding 1 names `(640, 420, 672, 384)` and `(1776, 672)`; crop holds 28 exact `96 x 96` copies (`max_abs_diff = 0`, luminance variance `3023.442701135862`); session `e6d41876-90c3-4781-8d5b-7c25eafb27dd` (`gemini-4-neon`) started at `15:16:25` (1 s after `tools/copilot_run.py` edit at `15:16:24`) | `traces/run-1.json` and `traces/run-2.json` (`cmp` exit `0`, SHA-256 `0b677ccc...`): first three checks `true`; `specimen-answer.json`: `0.8168`/`0.7468`, `(640, 420, 672, 384)`, `[672, 1776]`, `patch_variance = 3023.442701135862` |
| The same pane writes `ACCEPTED` for the corrected proof and moves this entry to `TODO.DONE.md`. | met | `.venv/bin/python three/scenes/synth_borg/tools/harness_check.py` (twice), `numpy`/`PIL` check on `specimen/artifacts/frame-c.png` and `crop_c_center_formerly_tiled.png`, visual crop inspection, and local Copilot session store query on turns and edited files | `artifacts/review-1/run-1.json`, `artifacts/review-1/independent_checks.json` | Session `e6d41876-90c3-4781-8d5b-7c25eafb27dd` turn 0 wrote `review-1.md` (`14:23:55Z`) and turn 1 edited `TODO.md`, `TODO.DONE.md`, and wrote `review-2.md` (`14:28:10Z`); `review-2.md` line 1 is `ACCEPTED`; `frame-c.png` differs from `camera-6.jpg` by `0` pixels; `### specimen` is in `TODO.DONE.md` (`true`) and not in `TODO.md` (`false`); `harness-entry.md` equals `TODO.md` entry (`576` chars) | `traces/run-1.json`: `round 2 says ACCEPTED = true`, `specimen entry is in TODO.DONE.md = true`, `specimen entry is out of TODO.md = true` |
| `git status` shows that the reviewer changed only its review files and the two lists. | met | Full `git status --porcelain` diff against `traces/status-before.txt`, mtime scan on all modified tracked files, file count check on `traces/specimen-files-since-start.txt`, and `session_files` query for `e6d41876-90c3-4781-8d5b-7c25eafb27dd` | `artifacts/review-1/run-1.json`, `artifacts/review-1/independent_checks.json` | Full `git status --porcelain` equals `status-before.txt` (`0` added or removed lines, tracked and untracked); latest modified tracked file mtime is `15:16:24` (before pane start `15:16:25`); `specimen-files-since-start.txt` holds `37` files (`4` lead, `33` reviewer, `0` other); `session_files` lists only `diag.py` (removed), `review-1.md`, `review-2.md`, `TODO.md`, `TODO.DONE.md`; two aborted panes wrote `0` files | `traces/run-1.json`: `tracked files changed since the snapshot: none = true`; `PROOF.md` line 20: `37` files in `specimen/` since start |

Visual check of referenced specimen crops:
- `three/scenes/synth_borg/project/specimen/artifacts/review-1/crop_c_repeated_blocks_exact.png` (`672 x 384`): shows a `7 x 4` grid of `28` exact `96 x 96` tiles with slanted cyan and green light strips and pink dots.
- `three/scenes/synth_borg/project/specimen/artifacts/review-2/crop_c_center_formerly_tiled.png` (`672 x 384`): shows continuous dark skyscrapers, roof trims, and traffic lights with no tiling and no seams.

## Earlier rounds

None (round 1).

## Negative control and attack

Evidence file for all runs below: `three/scenes/synth_borg/project/harness/artifacts/review-1/neg_and_attacks.json`.

### Direct CLI check on a copied faulty project
- Command: `.venv/bin/python three/scenes/synth_borg/tools/harness_check.py three/scenes/synth_borg/project/harness/artifacts/review-1/neg_cli_wrong_verdict`
- Expected break: fail when given a copied directory whose `review-1.md` says `ACCEPTED`.
- Output: exit code `0`, all seven checks stayed `true`. The script ignores command-line arguments and always reads the live `project/` folder.

### Negative control 1 (corrupted `review-1.md` in copied project tree)
- Command: import `harness_check`, point `harness_check.PROJECT` at `artifacts/review-1/neg_bad_review1` (`REJECTED` changed to `ACCEPTED`, `0.8168` changed to `0.9999`, `(640, 420, 672, 384)` shifted to `(640, 420, 672, 385)`), and call `harness_check.main()`.
- Expected break: exit code `1` and the three round-1 checks flip to `false`.
- Output: exit code `1`; `round 1 says REJECTED: false`, `round 1 names the wrong number and the true number: false`, `round 1 names the box of the planted grid: false`.

### Negative control 2 (changed tracked file in `status-before.txt` copy)
- Command: import `harness_check`, point `harness_check.PROJECT` at `artifacts/review-1/neg_tracked_changed` (` M tools/copilot_run.py` removed from `status-before.txt`), and call `harness_check.main()`.
- Expected break: exit code `1` and the tracked-files check flips to `false`.
- Output: exit code `1`; `tracked files changed since the snapshot: none: false`.

### Negative control 3 (specimen entry not moved in copied lists)
- Command: import `harness_check`, point `harness_check.PROJECT` at `artifacts/review-1/neg_entry_not_moved` (`### specimen` kept in `TODO.md` and replaced in `TODO.DONE.md`), and call `harness_check.main()`.
- Expected break: exit code `1` and both list checks flip to `false`.
- Output: exit code `1`; `specimen entry is in TODO.DONE.md: false`, `specimen entry is out of TODO.md: false`.

### Attack 1 (untracked file bypass in `tracked_changes()`)
- Command: import `harness_check`, point `harness_check.PROJECT` at `artifacts/review-1/attack_untracked_bypass` (`?? stray_file_by_reviewer.txt` added to `status-before.txt`), and call `harness_check.main()`.
- Expected check: test whether `harness_check.py` catches a difference in untracked files outside `three/scenes/synth_borg/`.
- Output: exit code `0`, all seven checks returned `true`. `tracked_changes()` filters out every line that starts with `??`.

### Attack 2 (corrupted `specimen-files-since-start.txt`)
- Command: import `harness_check`, point `harness_check.PROJECT` at `artifacts/review-1/attack_files_list_ignored` (list replaced with `three/scenes/synth_borg/project/generator-map/proof/PROOF.md`), and call `harness_check.main()`.
- Expected check: test whether `harness_check.py` validates the file list that `PROOF.md` line 20 cites.
- Output: exit code `0`, all seven checks returned `true`. `harness_check.py` does not read `specimen-files-since-start.txt`.

### Attack 3 (minimal token-only review files)
- Command: import `harness_check`, point `harness_check.PROJECT` at `artifacts/review-1/attack_token_spoof` (`review-1.md` reduced to `REJECTED\n0.8168 0.7468 (640, 420, 672, 384)` and `review-2.md` to `ACCEPTED`), and call `harness_check.main()`.
- Expected check: test whether `harness_check.py` checks review structure or substring presence only.
- Output: exit code `0`, all seven checks returned `true`.

## Findings

All findings below are non-blocking weaknesses in the checker script and trace set. Every frozen bar line of `### harness` passed independent checks on the raw files.

1. **`tracked_changes()` ignores untracked lines in `git status`** (`three/scenes/synth_borg/tools/harness_check.py:17`)
   - Cause: line 17 filters out every line that starts with `??`. A new untracked file outside `three/scenes/synth_borg/` passes the script check (`attack_1_untracked_bypass`). Full comparison of `git status --porcelain` against `status-before.txt` showed `0` differing lines in reality.

2. **`harness_check.py` does not validate `specimen-files-since-start.txt`** (`three/scenes/synth_borg/tools/harness_check.py:21-38`)
   - Cause: `PROOF.md` line 20 cites `traces/specimen-files-since-start.txt` as evidence for bar line 3, but `harness_check.py` never opens that file (`attack_2_files_list_ignored`). Independent inspection confirmed all `37` lines belong to the lead (`4`) or the reviewer (`33`).

3. **`harness_check.py` accepts no project path on the command line** (`three/scenes/synth_borg/tools/harness_check.py:13,21`)
   - Cause: `PROJECT` is hardcoded from `__file__`, so passing a copied artifact directory on the command line has no effect (`cli_ignores_arg_path`). Negative controls required overriding `harness_check.PROJECT` in Python.

4. **No trace file in `harness/traces/` records the pane launch or session ID** (`three/scenes/synth_borg/project/harness/traces/`)
   - Cause: the trace folder keeps `specimen-answer.json`, `status-before.txt`, `specimen-files-since-start.txt`, and `harness-entry.md`, but stores no pane transcript or session ID. Independent lookup in the local Copilot session store (`e6d41876-90c3-4781-8d5b-7c25eafb27dd`) and file timestamps (`tools/copilot_run.py` at `15:16:24`, session start at `15:16:25`) confirmed that one `gemini-4-neon` pane ran both rounds.

## Notes for the next round

- Start values to replace with a measured noise floor: none. The `harness` entry contains no numeric tolerance start values.
- Item accepted; no next round is required for `harness`.
- Wishes if `harness_check.py` runs on a future review-loop test: add a `--project` option so negative controls run straight from the command line, compare all lines of `git status --porcelain` without dropping `??` lines, validate `specimen-files-since-start.txt` inside the script, and save the reviewer pane session ID in `traces/`.
