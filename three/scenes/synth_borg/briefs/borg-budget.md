# Pane borg-budget: item frame-budget

You build the item `frame-budget` of `three/scenes/synth_borg/project/TODO.md`.

1. Read `three/scenes/synth_borg/project/BRIEF.md`, then in `TODO.md` the sections "How an item closes", "Limits for builders" and the entry `frame-budget`.
2. Read what exists and reuse it: `docs/port/kit-gpu-notes.md`, `three/tests/kit_capture_measure.py` (it measures load tiers of 0, 4, 8 and 12 ms at 60 fps), `three/tests/gate0b_measure.py`, `three/tests/webgpu_probe/scene.js` (the calibrated load), `tools/three_host.py`, `tools/budget_runner.py`, `tools/vj_status.py`, `three/kit/API.md`.
3. Write the one command as `three/scenes/synth_borg/tools/frame_budget.py`. It drives the one shared `three-host` through `tools/three_host.py` on a test slot, calibrates the load, and steps the scene GPU time in fine tiers (1 ms steps from 2 ms to 30 ms). For each tier it records 60 s on the Syphon path: frames per second, missed frames against 60 Hz and against 30 Hz, the interval median, 95th and 99th percentile, and the measured scene GPU time. It records `load_1m` and `fps_trustworthy` before and after each tier.
4. The result names, for 60 fps and for 30 fps, the largest scene GPU time with no missed frame in 60 s, and the same with the internal resolution scaler free.
5. Prepare and test the command now with short tiers. Run the full measurement only when `python3 tools/vj_status.py` says `fps_trustworthy`, no Blender runs and the GPU lock is free. Pane `borg-blender` uses Blender and the GPU lock in this hour: wait for it with `python3 tools/gpu_lock.py run`, and recheck the load every 5 minutes. If the machine does not get quiet in 90 minutes, run once anyway, mark the result as a ranking, and say so in `PROOF.md`.
6. Run the full measurement twice. Raw output goes to `three/scenes/synth_borg/project/frame-budget/traces/`. Write `three/scenes/synth_borg/project/frame-budget/proof/PROOF.md`.
7. Send the mail of "Limits for builders". Then wait for mail from the lead.

This item is done when every "Done when" line of the entry has its evidence in `PROOF.md`.

Rules of this item:
- One shared `three-host`, started or attached through `tools/three_host.py`. Its window takes no focus. Test ports and test Syphon names only.
- `three/kit/`, `three/host/` and `three/tests/` are read only for you. If the measurement needs a change there, describe it in `PROOF.md` and send it to the lead.
- Start no Blender.
