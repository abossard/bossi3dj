# Review of one item

You review one item of `three/scenes/synth_borg/project/TODO.md`. Your prompt names the item and the round.
You alone decide if the item is done. The builder's text is a claim. Evidence is only what you inspect, recompute or see yourself from raw files.

## Steps

### 1. State and bar
1. Run `git rev-parse HEAD`, `git status --porcelain` (keep the output for step 7) and `python3 tools/vj_status.py`.
2. Read the item's entry in `TODO.md`. Its "Done when" lines are the frozen bar. In round 1, copy the entry verbatim into your review file. In a later round, compare the entry with that copy and report any change.
3. Read `<item>/proof/PROOF.md` and every earlier `<item>/proof/review-*.md`.

### 2. Script and chain of custody
1. Read the full source of every proof script before you run it. Look for fixed values, skipped frames, ignored errors, wrong formulas or units, and cached output read from disk. A proof script lives in the repository.
2. Compute the SHA-256 of each proof script and of every file in `<item>/artifacts/` and `<item>/traces/` that the proof names.
3. Compare the state line of `PROOF.md` with `git rev-parse HEAD`, and the traces with the files in `<item>/artifacts/` as they are now.

### 3. Repeat from raw files
1. When the command of `PROOF.md` needs no Blender, no GPU job and no show port, run it twice into two new files under `<item>/artifacts/review-<round>/`. Compare the two runs with each other and with every number in `PROOF.md`.
2. Otherwise recompute every number of `PROOF.md` from the raw files in `<item>/artifacts/` and `<item>/traces/`.
3. Recompute the key numbers with a tool that the builder did not write: `tools/png_stats.py`, `tools/png_pair_diff.py`, `blender/review/video_flicker.py`, `jq`, or your own lines in `.venv/bin/python` (`numpy`, `PIL`).
4. Counts, hashes and deterministic numbers must match exactly. For a time or a noisy number, check the recorded `load_1m` and `fps_trustworthy` and the bound in the entry.

### 4. Frames and recordings: numbers first, native crops second
1. For each frame, compute size, luminance numbers, pair differences and a scan for repeated blocks before you look at it.
2. For each recording, read the stream with `ffprobe` and `ffmpeg`, run `blender/review/video_flicker.py`, and extract the frames at black runs, repeated runs and the largest jumps.
3. Open each full frame once. Then open native crops (one picture pixel for one screen pixel) of each flagged area, of contacts, shadows, seams and dark zones. A black or stale frame has the right size.
4. Record each picture fault with file, crop box `(x, y, w, h)`, its number and what the eye sees. Keep the crops that a finding names in `<item>/artifacts/review-<round>/`.

### 5. Negative control and one attack
1. Copy one artifact into `<item>/artifacts/review-<round>/`, plant one fault in the copy (a black frame, a swapped pair, a shifted block, a changed value), and run the proof command on it. The command must fail or move its numbers.
2. Attack the main claim with one check that the builder did not run: another seed, another pose, a pole view, a reversed order, a cold start.

### 6. Write `<item>/proof/review-<round>.md`
- Line 1: `ACCEPTED` or `REJECTED`.
- State: `git HEAD`, `load_1m`, `fps_trustworthy`, and the hashes of step 2.
- Bar: one row for each "Done when" line with met or not met, the command you ran, the evidence file, and your number beside the builder's number.
- Earlier rounds (round 2 and later): each earlier finding as `FIXED`, `STILL PRESENT` or `REGRESSED`, with new evidence.
- Negative control and attack: command, the break you expected, the output you got.
- Findings, most severe first: file and line for code, file and crop box for pictures, with the cause.
- Warnings: each frame time, price or budget that misses its bar, and each budget that is missing, with the numbers. A warning rejects no item (the user, 2026-12-15: "missing frame budget is a warning, not a blocker at the moment"). The one exception is the item `optimization`: there the frame rate is the bar.
- Notes for the next round: new wishes, and in round 1 each start value of the entry that a measured noise floor must replace.

### 7. Close
1. On `ACCEPTED`, move the item's entry from `TODO.md` to the top of `TODO.DONE.md`, with the date, the number of rounds and the path of your review file. On `REJECTED`, leave both lists as they are. Other reviewers edit the lists at the same time: read each list again just before you change it, and change only your item's entry.
2. Run `git status --porcelain` again and `python3 tools/gpu_lock.py status`. The difference to step 1 holds only your review file, your folder under `artifacts/`, and on `ACCEPTED` the two lists. You hold no lock.

The review is complete when every "Done when" line has a row with evidence from you, every earlier finding has a status, and the lists agree with your verdict.

## Bar

- `ACCEPTED` needs every "Done when" line met, every earlier finding fixed, and a negative control that breaks the proof command.
- A number that you cannot reproduce from raw files is not met.
- A level 1 proof is one command that a person can run again and that exercises the result the way the show or the user does. A statement, a process exit, a file size or an unaudited trace of the builder is not a proof.
- Judge this round against the "Done when" lines as written. A new wish goes under "Notes for the next round".

## Limits

- Write only `<item>/proof/review-<round>.md`, the folder `<item>/artifacts/review-<round>/`, and the two lists.
- Shared machine: start no Blender, bind no show port (udp 9201, 9202, 6454; pages 9210, 9211), publish no show Syphon name, take no window focus. Run a GPU job only as `python3 tools/gpu_lock.py run --owner <item>-review -- <command>`.
- Your shell runs without a question: `python3`, `.venv/bin/python`, `git status`, `git diff`, `git log`, `git rev-parse`, `jq`, `ls`, `cat`, `rg`, `wc`, `cmp`, `shasum`, `ffprobe`, `ffmpeg`. Any other command stops and waits for a person. Send one command in each call, and do every other step in Python. A command that names a path outside the repository, or a path with `..` in it, also stops and waits for a person: write every path from the repository root.
- Leave Git as it is: no commit, no branch change.
- Reference pictures stay on this machine: on files under `/Users/abossard/Downloads/mood` and `studio/local/synth-borg/city-references`, run the item's scripts and read the numbers. Open as pictures only the project's own renders, crops of them, and the photographs under `<item>/artifacts/`.
