# Pane borg-judge: item judge-calibration, second pane

You finish the item `judge-calibration` of `three/scenes/synth_borg/project/TODO.md`. The first pane `borg-judge` is closed. The set and the tool are built.

1. Read `briefs/borg-judge.md` (the first brief, for the rules), the entry `judge-calibration` in `TODO.md` with the sections "How an item closes" and "Limits for builders", and `project/judge-calibration/proof/HANDOVER.md` (state of 2026-12-15, 22:30).
2. State found by the lead (2026-12-16, 06:40): run 1 ended at 02:36 (`traces/run-1.out`). 41 of 48 cases have a verdict; batches 8, 19, 28, 34, 41, 43 and 47 have no complete JSON verdict in 3 tries (most stop at the 1,500 s timeout). There is no `traces/run-1/score.json`, and run 2 did not start. The wait loop of the first pane (pid 9307) never ends: its `pgrep -f "judge_calibration.py --run 1"` finds its own command line. It is not yours; leave it, it starts nothing.
3. Find why the 7 batches fail (case size, frame pair, timeout, server cut) with the raw output in `traces/run-1/`. Fix the cause in `tools/judge_calibration.py`, not by dropping cases. Then complete run 1 (`--run 1` skips the cases that have a verdict), and run 2 on the full set. Credits: the user allows up to 10,000 for one run; record the credits and premium requests of each run.
4. Wait for a long run with a loop that cannot find itself (for example `until [ -f traces/run-N/score.json ]`), never with `pgrep -f` on a text that is in the loop's own command line.
5. Write `proof/PROOF.md` from the list "Open" and "Facts for PROOF.md" of the hand-over: each "Done when" line, the command, the output of the two runs, credits, agreement for each case, hit rate against difficulty. Name each case that fails.
6. No Blender is needed. No GPU job is needed (the judge runs on the Copilot service). Mail `PROOF READY judge-calibration` to `borg-lead`. At about 300k tokens write `proof/HANDOVER.md` and mail `HANDOVER judge-calibration`.
