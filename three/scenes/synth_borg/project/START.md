# SYNTH-BORG in Three.js: start here

Read this page first. It tells how the work is done and how to start it again. The detail is in the files that it names.

## Where the work stands (2026-12-16, 09:05, paused by the user)

- The user paused the work: "update the plan and refine it a bit, but then don't start any new work. We'll work on it later again."
- Accepted and committed: 13 items, the last ones `geometry-coverage`, `planet-scale` and `far-lights`. The list is [TODO.DONE.md](TODO.DONE.md). 35 of 140 features are done ([FEATURES.md](FEATURES.md)).
- The look is far from the target. [look-round3.md](look-round3.md): no frame over 3 of 5. Below orbit, the buildings have no lights and flat brown faces, and the street ground is flat black. The user: the composition of the street shots is good; from orbit the city does not look like Coruscant yet.
- Reviews when the work paused: `atmosphere` round 1 REJECTED (`atmosphere/proof/review-1.md`), `moving-parts` round 1 REJECTED (3 blockers in `moving-parts/proof/review-1.md`), `judge-calibration` round 1 running. `effect-prices`: `PROOF READY` at 09:20 (`borg-prices`), no reviewer started because of the pause: start it first (command of step 3 in `TODO.md`). The findings are not yet sent to the builders `borg-air` and `borg-moving`; their panes are open.
- Git history was rewritten on 2026-12-16 (the user's word): generated files (videos, renders, review frames, built `.blend` scenes, `robot/package/v1/`) are out of every commit and ignored (`.gitignore`, end). Commit IDs in the documents written before that day point to the old history. Other clones must clone again. Local deep clean-up the same day (the user's word): the local branches and the stale checkpoint refs are gone (`.git` 9.1 GB to 1.3 GB); deleted on disk: the `artifacts/` of all accepted items and of `blender-baseline`, the old packages (`city-package/artifacts/package-v1`, `package-run-2`, `review-1`), all `*.f32` files, old build and review output (`robot/build/probe`, `blender/review/out`, `blender/scenes/planet_proto/visual_check`, `robot/magic/decode`, `magic/showcase/review/local`) and old pane work folders. Kept: the live package `city-package/artifacts/package/`, `references/artifacts` (downloaded pictures), `moodboard/artifacts`, the artifacts of the open items. A proof of an accepted item now names frames that are gone: its command makes them again.
- The next items, in order: the fixes of `moving-parts`; `orbit-architecture` (new, the user's word); `lighting` and `materials` (the look below orbit); stage 2 of `approach`. The order of all items is in [TODO.md](TODO.md), section "Open items".
- The lead's notes (events, warnings, commands): [HANDOVER.md](HANDOVER.md).

## How to start again

1. Open a terminal tab in tuios session `session-1`, at the repo root, on `main`.
2. Start the lead: `tuios start-agent claude -s session-1 --name borg-lead --cwd "$PWD" --model opus --effort high --prompt "You are the pane borg-lead, the lead of SYNTH-BORG in Three.js. Read three/scenes/synth_borg/project/START.md, then HANDOVER.md, then continue as lead."`
3. The lead reads its mail, looks at the panes (`tuios list-agents -s session-1`), starts its watch loop, and goes on with the next step above.

## How the harness works

The harness is a loop of panes in tuios. Each pane is one Claude or Copilot session with one job.

```
user ── word ──> lead (borg-lead)
                  │ writes a brief, starts a builder pane
                  v
               builder (borg-<x>) ── builds, runs one command twice, writes PROOF.md
                  │ mail "PROOF READY <item>"
                  v
               lead ── starts a reviewer pane (Copilot)
                  v
               reviewer (<item>-review) ── writes review-N.md: ACCEPTED or REJECTED
                  │
        REJECTED  │  ACCEPTED: the reviewer moves the entry to TODO.DONE.md
   lead sends the │  lead commits the item by path, sets its features to done
   findings back  v
```

| Part | What it is | Where |
|---|---|---|
| Item | One piece of work with "Done when" lines | [TODO.md](TODO.md) |
| Brief | The start text of one builder pane: what to read, which files it may write, what to mail | `../briefs/borg-<x>.md` |
| Proof | The builder's claim: each "Done when" line, the one command, two runs, a trace file for each number | `<item>/proof/PROOF.md` |
| Review | The independent check: frozen bar, reruns, negative controls, findings, verdict | [REVIEW.md](REVIEW.md) (the rules), `<item>/proof/review-N.md` (the result) |
| Lead | Owns the lists, starts panes, decides questions of the builders, commits, reports to the user. Builds nothing | [HANDOVER.md](HANDOVER.md) |
| Judge | The Copilot model that rates frames. It finds tiled textures and detail pops, but almost never floating parts or missing shadows | `judge-calibration/proof/PROOF.md` |
| Look rating | `shot-reviewer` on a rubric frozen before the rating; images never enter the lead's context | `rubric-*.md`, `*-round*.md` |

Rules that make it work:

- One owner for each scene file at a time (`../briefs/wave-1-rules.md`). Another pane adds only an import and one call there, or asks the lead first.
- A question that changes a "Done when" line goes to the lead before the review. The lead writes a line "Changed by the lead" in the entry, with the reason and the kind of decision.
- The lead commits only after `ACCEPTED`, by path. A file that holds lines of other panes is committed by hunk.
- A missed frame budget is a warning, not a blocker.
- One GPU job at a time, through `tools/gpu_lock.py`. The lock has no queue: the panes take turns by mail (`GPU NEXT`, `GPU DONE`).
- Mail: `tuios send-agent-message -s session-1 -w <pane> '<text>'`; read it with `tuios read-agent-messages -s session-1 -w <pane> --unread`.

## Things that went wrong, and the fix

| What | Fix |
|---|---|
| The lead cleared itself with `/clear` and a queued prompt, and then nothing happened | The lead starts a new pane with `tuios start-agent` and closes the old one ([HANDOVER.md](HANDOVER.md), open point 4) |
| A reviewer pane stops on a permission prompt; only the user can answer | The reviewer start command allows `node` and `.venv/bin/python` ([TODO.md](TODO.md), step 3). A prompt that still comes: ask the user |
| The prompt of a new reviewer pane stays in the input box | Read the pane after the start and send `Enter` |
| A wait loop with `pgrep -f` found its own command line and never ended (the judge stalled for 6 hours) | Wait for a file, not for a process name |
| Five panes waited for one GPU | Turns by mail; a queue in `tools/gpu_lock.py` is not built (the user has not decided) |
