# Lead hand-over: SYNTH-BORG in Three.js

For a fresh lead session. Read `BRIEF.md`, then `TODO.md` (rules and open items), `TODO.DONE.md`, then this file. Written 2026-12-15, kept current by the lead.

## Role of the lead

- Owns the lists, starts builder panes and reviewer panes, relays review findings, and reports to the user. The lead builds no item except `harness`.
- The lead never moves an entry. Only a Copilot reviewer does.
- Pane name `borg-lead` in tuios session `session-1`. Builders mail to that name. Read mail: `tuios read-agent-messages -s session-1 -w borg-lead --unread`.

## The user's words of 2026-12-15

- "move all to main from integration/presentable": done locally. Checkout is on `main` at merge commit `112f85df` (tree of `integration/presentable` on top of `origin/main`). Not pushed. No push without the user's word.
- "no worktrees, all in main branch". "work with TUIOS and integrate the copilot worker also into TUIOS".
- 19:30 "drop the blender cost split". 22:22 "I think we will abandon blender entirely and focus solely on Three.js, so you can change and adapt, stage and commit, it's fine". 22:24 "I'm not sure we even need a blender baseline". 22:58, the user made it exact: "drop running blender, but you can learn, invesgiate and take all informaion requied, even run ot for screenhots, thats fine too, but what you build has to be much higher quality anyways". So: Blender is not the renderer, a pane may read all Blender data and may run Blender for a readout or screenshots (one instance, GPU lock), and the items `blender-cost-split`, `blender-baseline`, `material-trial` and `blender-reads-package` are dropped (`TODO.md`, "Dropped items"; `BRIEF.md` is adapted).
- 22:20, on the roof height photographs: "just look at images from Corruscant at Night or Blade Runner dark city theme". Film pictures now count for a band (item `references` in `TODO.md`).
- Mood folder: `/Users/abossard/Downloads/mood`.
- "you can cleanup, it's fine. Edit the files required": the lead may edit kit files (`three/kit/build.mjs` skip list, `osc/contract.json` rows) when `kit-scene` needs it.
- 23:00 "fully rewrite the plan to make sure Three.js will be 100% complete with the full verified feature set. Yes to Rain, Steam. And now work on the approach". 22:57 "Hyperrealism is the goal". 23:02 "I added my rating to the mood board": the marks are in `moodboard/direction-1.md` (19 target pictures, 1 to avoid, no axis set). Read the store again when the user says that the marks changed.
- 23:15, on the frame budget: "dont stress about frmae budget too much, repot on it, but dont block about it" and "we can always opimize later, of the foundation is solid". So: no item waits for `frame-budget`, and its numbers are a report. The lead's reading (decision by assumption, check it later): a price or a budget is a reported number and rejects no item, the foundation comes first, optimization is one later item, and 60 fps at 1920 x 1080 stays the target of that item. `borg-plan` got this as mail at 23:16 (`.work/lead/plan-mail-budget.txt`).
- 23:20, the exact rule: "missing frame budget is a warning, not a blocker at the moment". So: a number that misses the budget, or a budget that is missing, is a warning. A proof names it, the reviewer does not reject for it, the lead lists it under "Warnings" below and reports it to the user. The user can make a warning a blocker later. `borg-plan` got this as mail 109 (text for `TODO.md` line 43, and no wait for `fps_trustworthy` outside `optimization`).
- 23:30, art direction 2: the user pasted the direction text of mood board version 2 into the lead pane. It is `moodboard/direction-2.md` (commit `aba6d867`): 39 target pictures (the 19 of direction 1 and all 20 new film pictures), 1 to avoid, and four axes: hyperreal 69, thick haze 62, deep black 60, busy traffic 80 of 100. `PLAN.md`, `BRIEF.md`, `FEATURES.md` and the entry `look-review` point to it. Each brief of a look item (`far-lights`, `atmosphere`, `lighting`, `materials`, `moving-parts`, `rain`, `steam`, stage 2 of `approach`) must name this file. `borg-approach` knows (mail 117).
- The lead may stage and commit on `main`, by path, own files only. No push without the user's word.
- 22:30 "all stuff has to go to main brnach quickly after every check and verification" and "make sure worktress are very short lives and it's better to coordinate everything in the main checkout". So: commit an item by path right after its `ACCEPTED` (step 6 of `TODO.md`). First commit: `3d001bbd` (project frame and the five accepted items). Not committed yet, because not accepted: the scene files and the tools and tests of `kit-scene`, `frame-budget`, `references`, `judge-calibration`, `simulation-core`, and the kit changes in `osc/` and `three/kit/build.mjs`. Not committed, dropped: `tools/borg_baseline.py`, `borg_cost.py`, `borg_live.py`.
- Worktrees: none is left (about 22:35). The lead removed all five on the user's word ("yes remove the wotktress"). The branches `integration/borg-cabin`, `-flock`, `-high` and `-station` stay with their commits; the changed files that were not committed in three of them are gone.
- Cost: one judge run of `judge-calibration` is about 2,000 Copilot credits and 48 premium requests (mail 82). The user allowed run 2 on the full set ("run the the judge on the full set, go"); `GO RUN 2` went out as mail 86.

## Commands

- Builder pane: `tuios start-agent claude -s session-1 --name borg-<x> --cwd "$PWD" --model opus --effort high --prompt "Read three/scenes/synth_borg/briefs/borg-<x>.md and do what it says."`
- Reviewer pane: the command of step 3 in `TODO.md`. After the start, read the pane (`tuios capture-pane -s session-1 -w <item>-review --lines 12`): if the prompt still sits in the input box under "Managed account policy is still loading", send `tuios send-keys -s session-1 -w <item>-review Enter`.
- Next round in the same pane: `tuios ask-agent -s session-1 -w <item>-review --timeout 2400000 'Round N of item <item>. The builder changed the proof after your round N-1. Review again by REVIEW.md.'`
- Wait for the next event (new review file with a resting pane, or a pane that needs input): `.work/lead/watch.sh` in the background. It keeps seen files in `.work/lead/seen-reviews.txt`.
- Close a pane that you started: `tuios close-window -s session-1 <id>`.

## What was learned about the reviewer pane

- It runs `gemini-4-neon`, xhigh, long context. It opens frames itself and found both planted faults of the test piece exactly (`specimen/proof/review-1.md`).
- A Copilot pane stops and asks the person on every shell command outside its allowed list and on every path outside the repo. Only the user can answer. Two panes stopped that way (`make status`; the link target of `.venv/bin/python`). Causes removed: the list of free commands in `REVIEW.md` "Limits", and `--add-dir` for the Python install in `pane()` of `tools/copilot_run.py`.
- `python3 tools/vj_status.py` lists a Copilot pane as a Blender pid, because its command line holds the Blender path in a deny rule.
- Hazard, not fixed: `make blender-kill` (`Makefile:279`, `pkill -f`), the Makefile guards, `tools/blender_lock.py:63` and `tools/vj_status.py:23` match the Blender path in the whole command line. A Copilot pane holds that path in a deny rule (`tools/copilot_run.py:33`). So a `make blender-kill` of any session kills the reviewer panes, and `frame_budget.py` never sees "no Blender" while a reviewer pane is open. Asked the user at 19:20 for the fix (match the start of the command line in the six places).
- The deepening run of `REVIEW.md` cost 96.2 credits. Its full output is `.work/lead/REVIEW-deep.md`.

## State of the items (2026-12-15, 23:38). Read the clock with `date`: the lead's time guesses ran 10 to 15 minutes ahead

| Item | State |
|---|---|
| `specimen` | accepted in round 2, moved by the reviewer |
| `harness` | accepted in round 1, moved by the reviewer |
| `scene-readout` | accepted in round 1. Its review file lists wishes for `material-trial` and `blender-reads-package`: exit code and light orientation in `tools/borg_readout.py`, and two scene notes (unused `Borg.dust`, no `Lens` UV on `Borg.swarm`) |
| `references` | accepted in round 3 (no findings), committed (`268bd4ee`), its three panes are closed. Note of the reviewer for `approach`: the film rows of high flight and street hold three target pictures that are not night (`mood-04`, `mood-11`, `mood-01`), so compare night sky numbers with the photograph rows or with single film pictures |
| `generator-map` | accepted in round 1. Its review file lists wishes for `tools/generator_map.py` |
| `city-package` | accepted in round 1. Package: `city-package/artifacts/package/` (2.77 GB, ignored by Git), definition `city-package/proof/PACKAGE.md`. Its review lists wishes for the next reader: the moon fixture has no `shadow` key, the renderer form of the format test does not split by material, the reader test does not check each array hash. Pane `borg-package` is closed |
| `blender-baseline`, `blender-cost-split`, `material-trial`, `blender-reads-package` | dropped by the user (22:22). The chain of `borg-blender` never left its wait, no Blender started, the pane is closed |
| `simulation-core` | accepted in round 1, committed (`45e5f5df`). The causes of the three review findings are removed and committed at 23:08; the lead ran `node three/scenes/synth_borg/tools/sim_check.mjs` once: 5 of 5 lines pass with the measured limits. `borg-sim` rests: use it for `director` or `moving-parts` if its context allows (235k tokens at 23:01) |
| `judge-calibration` | pane `borg-judge` (294k tokens at 23:25, near its hand-over limit). Run 1: 15 of 48 cases at 23:25 (mail 114). Three cases hit the 631 s server cut in 2 tries each; a case gets 3 tries and one later call. Passing calls took 127 to 1,247 s, so run 1 needs about 2 more hours. Run 2 follows by itself. The proof will name each case that fails |
| `frame-budget` | accepted in round 1 (23:36), committed (`ebf45aac`), panes closed. Result at machine load 10 to 60: no 60 fps budget, 30 fps budget 7.75 ms of scene GPU time. The review has 5 findings on the tool, none changes the result; findings 1 to 3 are now a "Done when" line of `optimization` (quiet machine run) |
| `kit-scene` | `borg-scene` handed over at 22:19 at its context limit (`kit-scene/proof/HANDOVER.md`): scene, modules, unit tests and the dev numbers of four poses are done. Open: host Syphon grab with the package file server, `kit_conformance.py`, pixel check, two final runs, `PROOF.md`. The fresh pane `borg-scene-2` finishes it (started 22:22). Close `borg-scene` when `PROOF.md` exists. The two allowed kit changes: `three/kit/build.mjs` skip list, `three.scenes` in `osc/contract.json` |
| `materials` | new item of 22:58 (relief, rooms behind windows, wet paving as TSL graphs), after `kit-scene` and `judge-calibration`. Not started |
| mood board | ready at 23:00: https://claude.ai/artifact/Aejo5hFejLZwgLZ8xehihs , slug `4e2723f6-4a52-4851-958e-bd539c4defb6`, private to the user, 36 pictures. The lead reads the user's direction with the artifact database tools: `db_get` path `direction/text` (the whole direction as text), `db_list` collection `marks` (one document for each marked picture: mark, aspects, note), `db_get` path `direction/axes` (8 axes, 0 to 100). Picture ids: `moodboard/artifacts/board/pictures.json`. Source `moodboard/page/index.html`, build `tools/moodboard_build.py`, smoke test `tools/moodboard_smoke.mjs`. Version 2 is live since 23:22 (mail 113): 56 pictures, 20 new (`film-06` to `film-25`: 12 Blade Runner, 8 Coruscant), groups "Blade Runner films" and "Coruscant films". The store is not changed: the 20 marks of version 1 are there (19 target, 1 avoid); `direction/axes` and `direction/text` do not exist yet, the page writes the text after the next change of the user. Tools committed (`d04ceaab`), pane closed. The user knows since the report of 23:27. Pass the user's direction to the builders of `materials`, `effect-prices` and `approach` |
| first look | `first-look-round1.md`: `shot-reviewer` on `rubric-first-look.md` gave the four dev frames 3, 2, 2 and 1 of 5. The user agrees with the judge. The user's goal: hyperrealism |
| plan rewrite | done and committed (`e8c2c328`), pane closed. `FEATURES.md` (140 features from 221 source entries: 74 not there, 65 in part, 1 done), `tools/feature_check.py` (the lead ran it: exit 0, `RESULT OK`, equal to run 2 of the pane), `TODO.md` (29 open items, 16 new, order paragraph with the warning rule), root `PLAN.md` (21 lines, "Open decisions for the user"), `BRIEF.md`, and the warning line in `REVIEW.md` step 6. Hand-over of the pane: `plan/HANDOVER.md` (findings and changes to each item). New rule, step 6 of `TODO.md`: in the commit of an accepted item the lead sets its rows in `FEATURES.md` to `done`, or the check fails. Not done yet for `references`: the check passes today, look at its rows at the next acceptance |
| `approach` | stages 1 and 1b are done and committed (`a42ac973`; the lead ran the flux measure again: same bytes). `approach/proof/STAGE1.md`, `STAGE1B.md`, `HANDOVER.md`. Flux coarse / fine over 5 %: 2 of 600 districts (before 435); far share: 552 of 600 still over (cause 4). The package with the fix is `approach/artifacts/package-flux/`; the accepted folder is not changed. The pane `borg-approach` is closed. Stage 1c runs in the fresh pane `borg-approach-2` (id 04182e69, brief `briefs/borg-approach-2.md`, started 23:35): far image flux (design A against design B, the lead expects B: linear sum, look steps in the scene), `patch.zenith.7.1`, a new `generator-map` run, then `STAGE1C READY approach`. Stage 2 (the look in the scene) starts when `kit-scene` is accepted: write that brief then, with `STAGE1.md`, `STAGE1B.md` (cause 5 rule), `direction-2.md` and the first look |
| `director` | pane `borg-director` (id 1f6ea1b7, brief `briefs/borg-director.md`, started 23:25): the camera port in `sim/`, proved against the Python `Director`. It needs no GPU and no scene file |
| all others | not started. All of them wait for `kit-scene` (see the "After" lines), so `kit-scene` is the item that holds the plan |

## Warnings (reported to the user, block nothing at the moment)

| Warning | Source | State |
|---|---|---|
| No 60 fps budget at machine load 10 to 60. With no scene load at all (0.93 ms) 75 of 3,602 frame intervals in 60 s were 25 ms or longer. All frames arrived (60.02 fps as a mean, 0 dropped by the count rule up to 12.31 ms): the miss is arrival jitter under machine load, not lost frames. 30 fps budget: 7.75 ms of scene GPU time (second run: 10.28 ms) | `frame-budget/proof/review-1.md` (level 1: accepted proof, the reviewer computed the numbers again and ran a live test) | reported to the user at 23:14 and 23:38. The number for the show machine needs a run on a quiet machine: a line of `optimization`, or the user starts it earlier |

## Open points for the lead (23:08)

Start here:

1. Keep the pane name `borg-lead`. The start hint asks you to name your pane: do not. The builders mail to that name, and they take direction only from this pane (it started them).
2. No watch script runs. Start `.work/lead/watch.sh` in the background first (only one may run). Read the mail: `tuios read-agent-messages -s session-1 -w borg-lead --unread`.
3. Read narrow parts of files (the user's word: "be a bit careful which files to read to not put too much into the context"). Read the clock with `date`.
4. At about 280k tokens of context, clear this pane yourself: bring this file up to date, commit it, stop the watch script, then `tuios queue -s session-1 -w borg-lead '/clear'` and `tuios queue -s session-1 -w borg-lead 'continue from three/scenes/synth_borg/project/HANDOVER.md'`, and end the turn. The user's word: "you clear and create a new session to take over. it's your job".

Events that will come, and what to do:

- `STAGE1C READY approach` from `borg-approach-2`: read `approach/proof/STAGE1C.md` (narrow), run the flux measure once yourself, commit by hunk (`beacons.py` holds hunks of another session: build the blob from `HEAD` plus the pane's hunks, as for `a42ac973`). The package swap to the accepted folder waits until `kit-scene` is accepted; then `city-package` and `generator-map` each need one more review round on the new package and sources.
- `PROOF READY kit-scene` from the pane `kit-scene` (id 13d9f026): start the reviewer pane (step 3 of `TODO.md`), close `borg-scene`. When it is accepted: commit the scene files, the kit changes (`three/kit/build.mjs`, `osc/contract.json`, `osc/CONTROLS.md`: look at the diff first, other sessions may have hunks there) and write the stage 2 brief for `borg-approach`.
- `PROOF READY judge-calibration` from `borg-judge` (run 1, then run 2 on the full set; about 2,000 credits each; the user allowed both): start the reviewer pane.
- `PROOF READY director` from `borg-director`: start the reviewer pane.
- Open after direction 2: the index and the statistics of the accepted item `references` hold the marks of direction 1 (`references/local_pictures.json`, `proof/INDEX.md`). Before `look-review` uses the band ranges of the targets, a pane makes them again from direction 2 and the item gets one more review round. `tools/approach_targets.py` holds the list of direction 1: stage 2 of `approach` changes it.
- The user changes marks on the mood board: read `direction/text` again (see the row "mood board"), write the next `moodboard/direction-N.md`, mail the look builders.

Next items to start when `kit-scene` is accepted, each with a fresh pane: `geometry-coverage`, `far-lights`, `atmosphere`, `planet-scale`, `effect-prices`, `package-serving`, `anti-aliasing`, `lighting`, `moving-parts`; `materials` also waits for `judge-calibration`. `borg-sim` (246k tokens) and `borg-budget` (235k) rest.

Open with the user (root `PLAN.md`, "Open decisions for the user", reported at 23:27): `focus` build or not; keep or drop `camera-weight`, `swarm-flight`, `subject-choice` and `scene-page`; the map `night_blocks` use or drop; how `show-package` carries the 2.77 GB package. Nothing is pushed: no push without the user's word.

Asked the user at 23:38, no answer yet: may the lead commit the bounce light changes of another session? The accepted city package was built with them, and `main` does not hold them: `blender/scenes/synth_borg/irradiance.py` (not tracked) and hunks in `beacons.py`, `build.py`, `materials.py`, `runtime.py`, `server.py`. Told the user at 23:38: `make test` has 1 error, `robot/package/v1/` is deleted in the working tree (92 files, not by this project).

Kept rules: `AGENTS.md` still names `integration/presentable` as the work branch; the user knows, the work is on `main`. The mood folder files and `studio/local/synth-borg/city-references` go to no outside service, except the private mood board artifact that the user asked for.

## Facts for the design phase (from accepted or pending proofs, check the review verdicts)

- Scene as built (`scene-readout/proof/PROOF.md`): 1,705 objects, 701 visible, 3,554,475 visible faces, 6,888,915 faces in all, 208 lights (187 area), 39 materials with 8,089 nodes.
- Generators (`generator-map/proof/PROOF.md`): 35 of 39 modules import in plain Python. All builders together run in about 150 s. The 600 streamed patches hold 15.8 million vertices and 13.7 million quads; Blender shows 16 at a time. 3,600 simulation steps run in 2.0 s in plain Python, so the simulation itself is cheap. Stable IDs exist in plain Python, but the Blender build drops them. Far lights (`beacons.collect`) and the bounce map read the built Blender scene; the same data is in the batches. Material recipes and their metre scales are inline in `materials.py:466-621`.
- Kit Syphon path (`docs/port/kit-gpu-notes.md`, under load): 60 fps held near 4 ms of scene GPU time.
