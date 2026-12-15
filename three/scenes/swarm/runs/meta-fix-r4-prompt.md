I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

Keep these repo rules in the rewritten brief: AGENTS.md, the ports, one writer per area, no commits by the worker, one shared headless Chrome and no windows, every GPU job under tools/gpu_lock.py. Keep the task narrow: four fixes, nothing else in the look changes. Answer (1) to (4) briefly, then the full rewritten prompt under the heading '## Rewritten prompt'.

---
# Worker brief (draft): swarm small fix round 4

Repo `bossi3dj` (cwd), branch `integration/presentable`. Read `AGENTS.md`, `three/kit/API.md` (now kit v0.7), `three/scenes/swarm/README.md`, `three/scenes/swarm/KIT_REQUESTS.md` and `three/scenes/swarm/review/round3/verdict.md` first. `three/scenes/swarm/` is the production Planet-slot scene of a live VJ show on the shared kit. It passed an independent review in round 3; you make four narrow fixes and change nothing else in the look.

## Fixes

1. Calm: the back ring is cut by a hard vertical edge at about x 1280, y 430 to 490 (1080p, `tests/out/shots/calm.png`), where the dark planet disc meets the back ring. Find the cause (depth, sort order, an occluder mask or a sprite clip) and make the disc's edge occlude the ring along its real round silhouette.
2. `/vj/sun_angle` = 1 at drop (`tests/out/shots/corner_sun1_drop.png`): the lit side ends in a hard flat vertical split across the disc. Make the terminator a soft curved falloff that follows the sphere, at every sun angle.
3. Drop and stress: the debris cloud covers most of the frame. Pull the outer spread in so dark headroom grows, while the ring path inside the debris stays readable and drop still peaks above build.
4. Kit v0.7 resolves the compute timestamp pool, turns timestamps on before `init` and off while stepping to a still, and reports `passes.compute` with spans. Remove the scene-side timing workarounds listed in `KIT_REQUESTS.md` and mark those requests as done there.

## Acceptance test

- `node three/kit/build.mjs three/scenes/swarm` and `node --test three/scenes/swarm/tests/*.test.mjs` pass.
- `python3 tools/gpu_lock.py run --owner scene-planet -- node three/scenes/swarm/tests/capture.mjs all`, then `.venv/bin/python three/scenes/swarm/tests/check.py`: every existing gate still passes.
- Add to `check.py`, parametrized like its other gates:
  - calm: no vertical luma step along the ring at the cut (compare luma along the ring's ellipse across x 1260 to 1300; the change must be smooth, no single-column jump above a threshold you justify);
  - sun angle sweep 0, 0.25, 0.5, 0.75, 1 at drop: no straight vertical edge across the disc (the terminator's horizontal luma gradient stays below a justified limit and its position varies with y);
  - drop and stress: share of pixels with luma > 0.05 at most 0.25, and the ring path test from round 3 still passes.
- GPU on kit v0.7 under the lock, live unlocked, 600 frames per primary state: report `window.__kit.post.gpu` `totalGpuMs`, `passes.scene`, `passes.compute` p50 and p95 and `post.scale`.
- Look at your own full-size PNGs. Do not write or claim a shot-reviewer verdict.

## Rules

- Write only inside `three/scenes/swarm/` (not `concepts/`, `review/`, `tools/`, `runs/`). Never edit `three/kit/`, `three/host/`, `tools/`, `osc/`, `magic/`.
- No git, no commits, no installs, no network. No files outside the repo (no `/tmp` scratch: use `three/scenes/swarm/tests/out/`).
- Every capture or benchmark under `python3 tools/gpu_lock.py run --owner scene-planet -- <command>`; never two at once.
- One shared headless Chrome (`tools/chrome_shared.py`); never start a browser, `open`, a viewer, `three-host`, Blender, Godot or Magic. Nothing may open a window.
- Never bind udp 9200 to 9202, 9210, 9211, 6454, 19201, 19210, 19211, 19222.
