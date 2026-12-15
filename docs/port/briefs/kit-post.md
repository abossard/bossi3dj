# Brief: kit post chain and internal resolution scaling (kit goal 3, render part)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions. Read `AGENTS.md`, `three/kit/API.md` (the scene-to-kit API; `ctx.post` is the scene's handle), then `three/kit/runtime/{kit,post,capture,controls}.js`, `three/kit/build.mjs`, `three/kit/smoke/scene.js`, and the installed three.js `0.187.0`: `three/node_modules/three/build/three.webgpu.js` (`RenderPipeline`, `PostProcessing`, `pass`, `renderOutput`, tone mapping) and `three/node_modules/three/examples/jsm/tsl/display/` (`BloomNode`, `SMAANode`, `FXAANode`, `TRAANode`, `TAAUNode`, `FSR1Node`).

## Where things stand

Kit v0's `post.js` renders the scene straight to the canvas with AgX tone mapping, `toneMappingExposure` from `ctx.post.exposure`, sRGB output. `ctx.post.bloom.{strength,radius,threshold}` and `ctx.post.grade` exist in the API but do nothing yet. `capture.js` (another worker, at the same time) reads the canvas after `post.render()`, so the canvas must hold the final frame.

## Goal

A production post chain behind the unchanged `createPost(renderer, scene, camera, settings)` and `render()` seam, for two live VJ scenes at 1920x1080 and 60 fps on Apple Silicon (shared GPU; the Syphon readback also takes part of the frame):

- Scene pass into a linear half-float (`rgba16float`) target, MSAA or a temporal AA chosen by measurement (no shimmer or strobe on thin bright edges in motion).
- `settings.grade` (optional TSL function `color => color`) applied in linear HDR before bloom.
- Mip-chain bloom with a firefly clamp before it; strength, radius and threshold change live without recompiles or hitches.
- AgX tone mapping with `settings.exposure`, one sRGB output transform, nothing applied twice.
- Internal resolution scaling between 0.5 and 1.0 of 1920x1080 with hysteresis, driven by measured GPU frame time (`timestamp-query` when the adapter has it, else frame interval), targets pre-allocated at every step so a change never reallocates, clean upscale to 1920x1080 (compare plain bilinear, `FSR1Node` and `TAAUNode` on cost and look). In still and fixed-step modes (`?still=1`, `?fixed=1`) the scale stays fixed (default 1.0, `?scale=0.75` overrides) so frames are reproducible.
- Expose read-only `settings.scale` and per-pass GPU ms for the control page; the hot path allocates nothing per frame.

## Acceptance

- Pure parts (scaler with hysteresis, budget maths) in their own module with parametrized `node --test` tests under `three/kit/tests/`.
- `node three/tests/kit_post_check.mjs` drives Chrome (`/Applications/Google Chrome.app`, headless with WebGPU on, over the DevTools protocol with Node 24's built-in WebSocket; no npm packages) on a test scene in `three/tests/post_scene/` and writes `docs/port/kit-post.json` with: backend `webgpu`; with bloom 0 and grade null the output matches v0 within 2/255 on a grey ramp; a single HDR pixel of value 1000 spreads bloom no wider than a set radius and leaves no NaN or Inf anywhere; GPU ms per pass at scale 1.0, 0.75 and 0.5; no frame above 33 ms across ten scale changes; temporal flicker on a slowly moving thin bright line (mean absolute frame-to-frame luma change in a static region) with the chosen AA against no AA.
- `python3 three/tests/kit_smoke.py` and the existing kit tests still pass; `three/kit/smoke` still builds.
- Notes in `docs/port/kit-post-notes.md`: passes, costs, choices with numbers, what a scene sets in `ctx.post`, open problems. No em dashes.

## Rules

- Write only: `three/kit/runtime/post.js`, new files in `three/kit/runtime/post/`, new tests in `three/kit/tests/`, `three/tests/kit_post_check.mjs`, `three/tests/post_scene/`, `docs/port/kit-post-notes.md`, `docs/port/kit-post.json`. Another worker writes `capture.js` and `three/host/` at the same time; do not touch them, `kit.js`, `controls.js`, `build.mjs`, `API.md`, scenes or `osc/`. If `kit.js` must change, write the exact diff in your notes instead.
- Never bind udp 9201, 9202, 9203 or 6454; never start Blender, Godot or Magic, never stop the user's apps.
- Do not commit, push, stash, reset or switch branches; leave changes for review.
- No new dependencies.
- When done, print: pass or fail per acceptance line, the headline numbers, files changed.
