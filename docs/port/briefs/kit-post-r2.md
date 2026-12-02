# Brief: kit post chain round 2, thin lines (AA and upscale)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions. Read `AGENTS.md`, `three/kit/API.md`, `docs/port/kit-post-notes.md`, `docs/port/review/kit-post-round1.json`, `three/tests/post_scene/rubric.md`, then the code: `three/kit/runtime/post.js`, `three/kit/runtime/post/{passes,bloom,scaler,timing}.js`, `three/tests/kit_post_check.mjs`, `three/tests/post_scene/{index.html,probe.js,make_sheet.py}`, and the installed three.js `0.187.0` (`three/node_modules/three/build/three.webgpu.js`: `RenderTarget` `samples`, MSAA resolve in `WebGPUBackend`, `compatibilityMode`; `examples/jsm/tsl/display/`).

## Where things stand

Round 1 (commit 8991a1a0) passed 19 numeric checks, but the `shot-reviewer` failed two rows of the frozen rubric:
- AA: the chosen FXAA leaves a thin bright HDR line as a dim dotted chain with gaps, and silhouettes still stair-step. Only `MSAA4+FXAA` kept the line continuous.
- Upscale: at 0.75 and 0.5 the line breaks into blocky dashes, stair-steps at 0.5, orange fringe on a diagonal edge. The scale 1.0 reference line is itself dotted.
- The numeric shimmer check (`aa_reduces_thin_line_shimmer`, mean absolute frame-to-frame change) rewarded the defect: a broken, dimmer line changes less. Bloom, dither, cut and motion rows passed.

## Goal

- Thin bright lines and edges stay continuous and stable at 1080p, in motion, at every internal scale the scaler uses, inside the frame budget.
- Scene pass with MSAA (4x) into the HDR target and a correct resolve (with a resolve that keeps HDR highlights from aliasing, such as a tone-mapped weighted resolve, if a plain average shows bright-edge stair-steps), then the existing chain. Keep FXAA after AgX only where it still helps. Check what `WKWebView` gives: three.js sets `samples = 0` in WebGPU compatibility mode; if MSAA is unavailable there, the fallback must still pass the rubric.
- Upscale below 1.0 that keeps thin lines connected: compare at least MSAA at reduced scale plus bilinear, a Catmull-Rom/bicubic or Lanczos upscale, and FSR1 EASU on tone-mapped input, on cost and on the line metrics below. If no upscale keeps lines at 0.5, raise the scaler's floor and report the cost.
- Replace the shimmer check with metrics that cannot reward a broken line: per-frame line coverage (integrated luma along the line against the analytic coverage, target within 10 %), longest gap along the line in pixels (target 0 at 1.0 and 0.75), and frame-to-frame coverage variance in motion. Keep all other 18 checks and their thresholds.
- Make the scale 1.0 reference line continuous (render the reference with 8x or a supersampled ground truth) so the sheet shows a true reference.

## Acceptance

- `node three/tests/kit_post_check.mjs` passes every check, including the new thin-line metrics, and rewrites `docs/port/kit-post.json` and `three/tests/post_scene/sheet.png` with the same tile layout and labels (rows 1 and 2 may change their candidate tiles; the rubric file stays unchanged).
- Per-pass GPU ms at scale 1.0, 0.75, 0.5 with MSAA on, with `load_1m` and `fps_trustworthy`.
- `node --test three/kit/tests/*.test.mjs` and `node three/kit/build.mjs three/kit/smoke` pass.
- `docs/port/kit-post-notes.md` updated: what changed, numbers, the `WKWebView` MSAA finding or how to check it, open problems. No em dashes.

## Rules

- Write only: `three/kit/runtime/post.js`, `three/kit/runtime/post/*.js`, `three/kit/tests/*` (new or yours from round 1), `three/tests/kit_post_check.mjs`, `three/tests/post_scene/*` except `rubric.md`, `docs/port/kit-post-notes.md`, `docs/port/kit-post.json`. Another worker owns `three/host/`, `capture.js` and the `three-host` app; do not run `three-host` or `kit_smoke.py`. Leave `kit.js`, `controls.js`, `build.mjs`, `API.md`, scenes and `osc/` untouched; put a needed `kit.js` diff in your notes.
- Do not judge images yourself; the kit session runs the `shot-reviewer` on the new sheet against the unchanged rubric.
- Serve pages on 127.0.0.1:18081 only; never bind udp 9201, 9202, 9203, 6454; never start Blender, Godot or Magic.
- Do not commit, push, stash, reset or switch branches. No new dependencies.
- When done, print: pass or fail per check, the headline numbers, files changed.
