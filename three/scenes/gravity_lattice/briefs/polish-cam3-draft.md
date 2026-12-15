# Worker brief (draft): Gravity Lattice, cam 3 polish

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md`, `GLOSSARY.md`, `three/kit/API.md`, `three/scenes/gravity_lattice/README.md`. Do not commit, push or touch git state.

## Where it stands

Gravity Lattice passes the frozen rubric `three/scenes/gravity_lattice/review/production-rubric.md` on all 24 images (round 4, `review/production-r4-verdict.json`), and all 20 scene rows pass the kit conformance run. The user asked for high production values, so the reviewer's weakest points get one polish round:

- `drop_cam3` (and `drop4_cam3`, `build_cam3`): slab faces seen from above read as crates: the same panel-with-cross face repeats on every slab.
- `idle_cam3` and `breakdown_cam3`: the beam orb in the abyss is dim and has a small internal glyph artefact at full size.
- `drop_cam1`: the lightest tower values; its black floor is near the 25 % minimum.
- Biggest lift named by the reviewer: varied large-scale strata instead of the repeated face; remove the glyph.

## Task

- Slab tops seen from cam 3: no repeated face motif. Varied large-scale strata, cleaved basalt and blackened steel plates with different proportions per slab (instance-seeded), wear concentrated on edges, roughness breakup that survives at 1080p from 200 m; the slabs must read as parts of a tower hundreds of metres tall, not boxes. Do not change the look of cams 0 to 2 beyond what this needs (they pass).
- Cam 3 beam orb: find and remove the glyph (likely strand or interference terms aliasing where the sheet is seen edge-on or from above); the orb reads as a living seam from above (strands, scan pulse), not a dim dot, and keeps the smooth glow edge (the cam 3 glow-edge gate must still pass).
- `drop_cam1`: bring the black floor clearly above the minimum (more than 35 % near black) without losing the drop intensity.

## Acceptance test

- `node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes; `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
- `python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture.mjs` exits 0, webgpu, zero errors; `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` exits 0, with a new gate for the repeat: the autocorrelation of slab-top texture between neighbouring slabs in cam 3 frames falls clearly below its round 4 value (the round 4 frames are saved in `runs/polish-cam3/baseline/`).
- `python3 tools/gpu_lock.py run --owner scene-colossus -- python3 three/tests/kit_conformance.py --scene three/scenes/gravity_lattice` exits 0 with all 20 scene rows `effect`.
- Scene pass GPU ms stays at or below about 4 ms p95.
- You looked at every cam 3 frame at full size and the other 15 for regressions; say per frame what changed.

## Rules

Write only `three/scenes/gravity_lattice/` (not `concepts/`, `review/`, `out-r2/`). Every capture and conformance run under `tools/gpu_lock.py run --owner scene-colossus`, one at a time. Shared headless Chrome and shared three-host only, no own Chrome, no window, no `open`. No Blender, Godot, Magic, show ports or show Syphon names. No installs, network or git. Shell: `node`, `.venv/bin/python`, `python3`, `jq`, read-only commands. A blind reviewer judges after you.
