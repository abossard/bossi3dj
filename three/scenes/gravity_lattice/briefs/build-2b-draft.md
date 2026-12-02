# Worker brief (draft): Gravity Lattice build 2, continuation

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md`, `GLOSSARY.md`, then the full task in `three/scenes/gravity_lattice/briefs/build-2.md`: its goals, acceptance test and rules hold unchanged. Do not commit, push or touch git state.

## State when the previous worker stopped (machine restart after a GPU lockup)

- Done and uncommitted: `control.js` rewritten for the new state grammar (bands, cantilevers, suspended drift, staggered ballistic calving, shatter, dust, re-assembly), `tests/control.test.mjs` extended; `node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes 32 of 32. Keep both; change them only if the scene needs it, and keep the tests green.
- Half done: `geometry.js` (new scale hierarchy: `createMonolithMegaslab`, `createMachinedSteelSpine`, `createCantileverFloorDeck`, `createRigidClusterAssembly`, `createFineCladdingModule`, `createFracturedShardGeometry`, `buildArchitectureLayout`, instanced builders) and `textures.js`. Read them, finish them, and check them against `control.js`.
- Not started: `shaders.js` and `scene.js` (they still use the part 1 geometry API, so the scene is broken now), the cam 3 abyss shot, the living datum seam, `tools/capture.mjs` (strip over the 4 s after the drop), the new `tools/check.py` gates, `README.md`.
- Part 1 code for comparison: `git show 361060a0:three/scenes/gravity_lattice/<file>`.
- The diff of the stopped run is in `three/scenes/gravity_lattice/runs/build-2/` (`out.md`, `log/`).

## Task

Finish build 2 as `briefs/build-2.md` defines it, from this state, and pass its whole acceptance test.

## New rule

- One GPU-heavy job at a time on the machine (the user's rule after the GPU lockup). Run every capture, benchmark or GPU check as `python3 tools/gpu_lock.py run --owner scene-colossus -- <command>`; it waits while another job holds the lock. Never run two at once, never run GPU work outside it. Tests (`node --test`), `build.mjs` and `check.py` on saved PNGs need no lock.
