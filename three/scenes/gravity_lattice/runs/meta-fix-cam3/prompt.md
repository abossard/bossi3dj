Every brief (session brief or Copilot worker brief) goes through this before it is sent. Prepend it to the draft brief and send both to the Copilot worker (`gemini-4-neon`, xhigh, long_context, tools denied); the rewritten prompt it returns is the brief.

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

The reviewer keeps the repo rules (AGENTS.md, ports, one writer per area, no commits by the worker) in the rewritten brief, and the shared machine rules: every GPU-heavy command (vork render, WebGPU capture in the shared Chrome, three-host benchmark, Magic test) runs as `python3 tools/gpu_lock.py run --owner <name> -- <command>`, one at a time on the machine; no window takes focus; one shared three-host and one shared Chrome; no Blender.

Return only the four answers and the rewritten prompt as Markdown.

---

# Worker brief (draft): Gravity Lattice, cam 3 beam glow fix

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md`. Do not commit, push or touch git state.

## Defect

The blind reviewer (round 2, `three/scenes/gravity_lattice/review/production-r2-verdict.json`, rubric `review/production-rubric.md`) passes 17 of 20 stills and all sheets. It fails C6 on three cam 3 frames (`out/beauty/idle_cam3.png`, `build_cam3.png`, `breakdown_cam3.png`): the cobalt beam glow sits in a hard-edged rectangular block with a hard or jagged lower edge, like clipped bloom or a card. `drop_cam3` and `drop4_cam3` pass (there debris hides it). In build_cam3 the slab faces also read as flat grey squares.

The beam is the datum mesh: `geometry.js` `createDatumGeometry` (role 0 primary vertical sheet at z -30, role 0.5 echo sheet at z -62, role 1 horizontal abyss sheet for cam 3) and `shaders.js` `createDatumMaterial` (additive, `vertAngleMask` fades the vertical sheets when seen from above, `zEdgeFeather` and `abyssSpanMask` feather the abyss sheet). Find which sheet or term makes the rectangle (render cam 3 with one role at a time, or print the per-term energy at the block edge), fix the cause, and make every edge of the glow fall off smoothly in screen space from every camera. Then give the cam 3 slab faces material breakup at that distance (strata, wear, roughness variation that survives at 1080p), without changing the other cameras' look.

## Acceptance test

- `node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes; `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
- `python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture.mjs` exits 0, webgpu, zero errors; `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` exits 0.
- A new `check.py` gate that fails a hard glow edge: along lines crossing the beam glow in cam 3 frames, no luma step larger than a threshold you justify between adjacent pixels at the glow boundary.
- You looked at all 5 cam 3 frames and the other 15 for regressions; say per frame what you see.
- Scene pass GPU ms from the capture.

## Rules

Write only `three/scenes/gravity_lattice/` (not `concepts/`, `review/`). Every capture runs under `tools/gpu_lock.py run --owner scene-colossus`, one at a time. Shared headless Chrome only, no own Chrome, no window, no `open`. No Blender, Godot, Magic, Syphon or show ports. No installs, network or git. Shell: `node`, `.venv/bin/python`, `python3`, `jq`, read-only commands.
