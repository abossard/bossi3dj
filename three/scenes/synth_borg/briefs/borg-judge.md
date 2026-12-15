# Pane borg-judge: item judge-calibration

You build the item `judge-calibration` of `three/scenes/synth_borg/project/TODO.md`. The judge is the Copilot model that reviews frames in this project. This item measures how often it finds a fault that we planted, and how often it reports a fault in a clean frame.

1. Read `three/scenes/synth_borg/project/BRIEF.md` (section 5, "Judge"), then in `TODO.md` the sections "How an item closes", "Limits for builders" and the entry `judge-calibration`. Read `three/scenes/synth_borg/project/specimen/proof/review-1.md` to see what the judge can do with one frame.
2. Build the frame set under `three/scenes/synth_borg/project/judge-calibration/artifacts/set/`: 40 or more cases, half clean and half with one planted fault. Four fault classes, five or more cases each:
   - tiled texture: a block of the frame repeated as a grid
   - floating part: a structure with no contact to the city under it
   - missing shadow: the same view with the shadows of one light group off
   - forced detail pop: a pair of frames of one pose where the detail level of a district changes between the two
   A case is one frame, or a pair of frames for the detail pop. Clean cases have the same kinds and sizes as faulty ones, clean pairs included.
3. Sources for the frames: the 1,158 stored captures in `studio/local/synth-borg/flight`, and new renders of the scene `three/scenes/synth_borg/project/scene-readout/artifacts/run-1/synth_borg.blend` at stored poses. Read `three/scenes/synth_borg/tools/borg_live.py` and `borg_readout.py` of pane `borg-blender` and reuse them. Plant the shadow and detail faults in the scene and render them; a painted fault in a finished frame is allowed only for the tiled texture. The screen is locked at this time: test first if a render without a window works on a locked screen, and use that path.
4. Vary the difficulty inside each class (size, contrast, place in the frame), and record it for each case, so that the result can say where the judge stops to see a fault.
5. Give the cases neutral file names in a shuffled order. Keep the answers in `three/scenes/synth_borg/project/judge-calibration/traces/answers.json` (case, class, place as a box, difficulty). The judge runs with its tools denied and gets only the frames and one fixed rubric, so it cannot read the answers.
6. Write the one command as `three/scenes/synth_borg/tools/judge_calibration.py`. It sends the cases to the judge (`copilot -p` with `--model gemini-4-neon --reasoning-effort xhigh --context long_context --no-ask-user`, tools denied, frames as `--attachment`; see `tools/copilot_run.py` for the flags), in batches of a fixed size, with one fixed rubric that asks for one JSON verdict for each case: clean or faulty, the class, and the place as a box. It scores the verdicts against the answers and prints hits, misses and false alarms for each class, and the hit rate against difficulty. A hit needs the right class and a box that overlaps the planted box.
7. Run it twice. Record the credits and premium requests of each run from the usage files. Raw judge output goes to `traces/`. Write `proof/PROOF.md`, with the agreement of the two runs for each case.
8. Send the mail of "Limits for builders". Then wait for mail from the lead.

This item is done when every "Done when" line of the entry has its evidence in `PROOF.md`.

Rules of this item:
- Blender: one instance on the machine. Every Blender run of yours goes through `python3 tools/gpu_lock.py run --owner borg-judge -- <command>`, so that it never runs beside a Blender of pane `borg-blender`. Check `pgrep -fl "MacOS/Blender"` first; a `copilot` process in that list is not a Blender.
- Send to the judge only frames of our own scene. No mood file and no city reference.
- `blender/` is read only for you.
