# Brief: one long-lived three-host first, then finish the WebGPU proof and Syphon readback through it

Two workers on the readback brief were stopped (14:32, presentation; 15:40, too many windows). The user, 2026-12-02, asked twice: "it's opening too many windows, cant it reuse the same one? that would be less disruptive". The last run's bench launched a fresh 1920x1080 `three-host` window, a new Dock app, for every measurement. That stops now.

Order of work:
1. Part A below: the long-lived host with slots, its control API, `tools/three_host.py` start-or-attach, accessory app that never takes focus, and the window-state measurements. Nothing else launches `three-host` from then on.
2. Move every script that starts `three-host` (`three/tests/kit_smoke.py`, `three/tests/kit_capture_measure.py`, the probe and bench scripts the last runs wrote, `three/tests/benchmark_paths.py`) to `tools/three_host.py`: attach, switch scene and capture mode through the API, never relaunch. A runtime capture mode switch (`ipc`/`sck`) and a page query (for probe parameters) are part of the slot API.
3. Part B below: finish the readback brief through the one host.

State in the working tree (uncommitted, from the stopped runs; transcripts `docs/port/runs/kit-gpu-syphon-deep-copilot.log` and `docs/port/runs/kit-gpu-syphon-cont-copilot.log`, read the last third of the second): `three/host/native/syphon_bridge.{h,m}`, `three/host/src/{cli,main,metrics,syphon}.rs`, `three/kit/runtime/capture.js`, `three/tests/capture.test.mjs`, `three/tests/kit_capture_measure.py`, `three/tests/webgpu_probe/`. Reported done: cargo tests from a clean `CARGO_HOME` (the user's `~/.cargo/config.toml` is unreadable; work around it, do not edit it), WebGPU readback in `capture.js` with ring and stage timings, SCK diagnostics, legacy WebGL2 proof in `ipc` still upright, a 1280x720 scaled transfer with Metal upscale, WebKit `timestamp-query` and DVFS calibration, `proc_pid_rusage` footprint sampling. Start by reading the diff and running `cargo test` and `node --test three/tests/capture.test.mjs three/kit/tests/*.test.mjs`. Keep what works.

## Part A: the long-lived host

### Why

The user, 2026-12-02: "it's opening too many windows, cant it reuse the same one? that would be less disruptive". Today every test and every scene session launches its own `three-host`, which opens a window and can take focus. Magic also sends all OSC of a project to one IP and port, so both show slots (Planet, Colossus) must take OSC from the one scene port.

### Goal

1. One `three-host` per machine and port set, long-lived, holding one or two slots. A slot is a scene directory (built by `three/kit/build.mjs`), a Syphon name and a page port. One OSC receiver on the scene port hands every message, in order, to each slot's page (each page keeps its scene's rows). CLI: repeatable `--slot NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT` (keep `--scene`/`--syphon-name` working as a one-slot shorthand).
2. Control API per slot on its page port, `127.0.0.1` only: `GET /api/state` (scene, frames, fps, capture stats, OSC counts, backend, errors), `POST /api/scene {"dir": ...}` (load another built scene into the slot without restarting the host or reopening a window), `POST /api/reload`, `POST /api/quit` (host level). Guards as `tools/godot_page_test.py` checks: `403` on a foreign `Host`, `415` on non-JSON POST, `400` on unknown fields. HTTP runs off the render and Syphon path (it must not add missed vsyncs).
3. `tools/three_host.py`: `start --slot ...` starts or attaches (attaching to a running host on the same ports switches the slot's scene if it differs, and never opens a second instance or window), `scene SLOT DIR`, `reload SLOT`, `status`, `stop`, `grab SLOT --out PNG` (via `syphon_probe`). Tests and scene sessions use only this helper. Test ports and names: udp 19201, pages 19210/19211, `THREE_TEST_*`.
4. Windows: never take focus or show in the Dock (`NSApplicationActivationPolicyAccessory` or equivalent), no activation on launch or scene switch, smallest window that keeps frames coming. Measure, with `syphon_probe monitor` on the readback path, frame interval and missed vsyncs for: normal small window in the background, window behind other windows (occluded), minimised, hidden (`orderOut`), and off-screen. Default to the least visible state that holds 60 fps; record the numbers for each state in the notes.

### Acceptance (Part A)

- `python3 three/tests/kit_host_daemon_test.py`: starts the host through the helper with two slots (the kit smoke scene twice, `THREE_TEST_A` and `THREE_TEST_B`), checks both Syphon servers follow `/vj/level` sent once to udp 19201, switches slot B's scene through the API and sees the new scene's pixels, reloads, checks every HTTP guard, checks that a second `start` attaches (one `three-host` process, one window per slot), then stops it. Writes `docs/port/kit-host-daemon.json` with the window-state measurements.
- `python3 three/tests/kit_smoke.py --capture-mode ipc` and `cargo test --manifest-path three/host/Cargo.toml` pass.
- Notes in `docs/port/kit-host-daemon-notes.md`: the API, the helper, window-state numbers, open problems. No em dashes.

## Part B: WebGPU proof and Syphon readback (kit goals 1 and 2)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions.

### Start from raw sources

Read `AGENTS.md`, `three/kit/API.md`, `docs/port/gate0b-notes.md`, and `docs/port/briefs/kit-post.md` (to see the concurrent `post.js` work that shares the canvas). Then read the raw code and traces before changing anything:
- Host, native bridge, and Syphon headers: `three/host/src/{main.rs,syphon.rs,metrics.rs,cli.rs,scene.rs}`, `three/host/native/syphon_bridge.{h,m}`, `three/host/build.rs`, `three/host/Cargo.toml`, `three/host/frameworks/Syphon.framework/Headers/SyphonMetalServer.h`.
- Kit runtime and legacy WebGL2 path: `three/kit/runtime/{kit,capture,post,controls,index.html}`, `three/kit/build.mjs`, `three/scenes/proof/main.js`.
- Probe and prior traces: `three/tests/{syphon_probe.m,gate0b_measure.py,benchmark_paths.py,kit_smoke.py}` and `docs/port/gate0b-paths*.json`.
- Installed `three@0.187.0` WebGPU backend: `three/node_modules/three/build/three.webgpu.js` (`WebGPUBackend.init`, `context.configure`, `finishRender`, `WebGPUTextureUtils.copyTextureToBuffer`).
- Machine state before any run: `make status`, `sw_vers`, and `codesign -dv three/host/target/release/three-host`.

### Where things stand

- Kit v0 runs scenes on `WebGPURenderer`. In Chrome `renderer.backend.isWebGPUBackend` is true; inside `three-host`'s `WKWebView` the page runs around 60 rAF/s, but nobody has verified the backend, compatibility mode, MSAA state, or HDR target support.
- In Gate 0b, `--capture-mode ipc` sent bottom-up `rgba8` bytes from `gl.readPixels` to a synchronous Tauri `publish_frame` command on the main thread. `readPixels` took 6.0 ms p50 (14.0 ms max) and Metal took 0.98 ms p50 (3.62 ms max), while total publish time reached 11.0 ms p50 and 267 ms max: roughly 4 ms p50 and the 267 ms tail stall came from Tauri IPC and main-thread contention. With a WebGPU page, `ipc` has no readback yet.
- `--capture-mode sck` published 0 frames on 2026-12-02 even for the embedded WebGL proof scene (`frames_published 0`, `raf_frames_rendered 404` in 12 s). `syphon_bridge.m` currently counts non-complete SCK frames without logging their `SCFrameStatus` and returns silently on nil buffers, while `kit_smoke.py` discards `stderr`.
- The machine is shared and busy (`fps_trustworthy` may be false). Record `load_1m` and `fps_trustworthy` beside every measurement; never tune silently.

### Goal 1: prove WebGPU in WKWebView

- Add a host flag `--page-report PATH` and a Tauri command so the page can write structured JSON atomically to `PATH` (without touching `kit.js`; the probe calls `window.__TAURI__?.core?.invoke`).
- Build a probe scene `three/tests/webgpu_probe/scene.js` on the frozen kit API (`node three/kit/build.mjs three/tests/webgpu_probe`, which gives it the 11 `core` OSC rows). Drive load tiers and the center luma step through existing core OSC controls (`/vj/intensity` or `/vj/cam` for load tier, `/vj/level` for center luma) or `get_config`, so `kit.js` and `osc/contract.json` stay untouched.
- Probe real capabilities inside `WKWebView`, not just feature names:
  - Report `isWebGPUBackend`, `backend.compatibilityMode`, effective `renderer._samples` (checking whether WebKit's lack of `'core-features-and-limits'` zeroed MSAA), canvas `format` and `alphaMode`, `device.adapterInfo` (and a fallback `navigator.gpu.requestAdapter()` info check since `WebGPUBackend` does not retain `adapter`), `device.limits`, and `device.features`.
  - Test `rgba16float` HDR support empirically: create an `rgba16float` texture with `RENDER_ATTACHMENT | TEXTURE_BINDING`, render values above `1.0` into it, sample it with a `linear` filter, and confirm zero errors inside `device.pushErrorScope('validation')` plus non-clamped readback.
  - Wrap `renderer.onError` and `renderer.onDeviceLost` (do not clobber three.js's own `device.onuncapturederror` hook) and record all `uncapturederror` and `device.lost` events.
  - Record cold first-draw compile time, warm pipeline compile time, and any frame above 33 ms after warm-up.
- Calibrated GPU load and calibration chart:
  - Build a dialable TSL stress pass combining data-dependent ALU work and texture-fetch bandwidth that the WGSL/Metal compiler cannot fold and tile-based early-Z cannot cull. Calibrate four tiers targeting roughly 0, 4, 8, and 12 ms of GPU time at 1080p after GPU clock warm-up (DVFS), measuring actual GPU time via a dedicated `GPUQuerySet` (`timestamp-query`) if supported or isolated `queue.onSubmittedWorkDone()`, and report both the target tier and measured GPU ms.
  - Render a pixel-exact calibration chart whose patches the stress pass does not alter: pure sRGB Red `(255,0,0)`, Green `(0,255,0)`, and Blue `(0,0,255)` patches; a stepped 0..255 grey ramp; asymmetric corner marks; and a pure center patch driven by `/vj/level` (for `syphon_probe latency`) with opaque alpha `1.0`.
- Run a 10-minute soak at 1080p under the 8 ms load tier: sample start, periodic, and end PIDs, RSS, and physical memory footprint (`footprint` or `vmmap -summary`) of `three-host`, `com.apple.WebKit.GPU`, and `com.apple.WebKit.WebContent`, record any `device.lost`, `uncapturederror`, or GPU-process PID change, and verify with `syphon_probe` at minute 10 that frames are still advancing.
- If WebGPU fails or cannot sustain 60 fps in `WKWebView`, record why with concrete error/timing JSON and head-to-head WebGL2 numbers from the same harness.

### Goal 2: Syphon out from a WebGPU page without the 11 ms readback

- `three/kit/runtime/capture.js` (keeping the unchanged `createCapture(renderer, post, { invoke, mode, width, height })` and `afterRender(now, frames)` interface):
  - In `ipc` mode on WebGPU, encode `copyTextureToBuffer` from `renderer.backend.context.getCurrentTexture()` synchronously inside `afterRender` right after `post.render()` (before WebKit presents the swapchain texture).
  - Pre-allocate a fixed ring of 2 or 3 `GPUBuffer`s (`COPY_DST | MAP_READ`, 256-byte row alignment) with an explicit slot state machine (`FREE -> ENCODING -> MAPPING -> SENDING -> FREE`). If no slot is free, drop the capture and increment a counter instead of blocking `rAF`. Never call `unmap()` until the IPC call finishes reading the mapped range (or compare against copying into one pre-allocated staging `Uint8Array`), with zero per-frame heap allocations.
  - Pass pixel format (`bgra8` or `rgba8`), orientation (`top-down` for WebGPU, `bottom-up` for WebGL2), source width/height, and `bytes_per_row` in headers. Note that at 1920 px, `7680` is already 256-aligned so no row depadding is needed; for scaled widths, send padded rows straight to Metal instead of copying row by row in JS.
  - Keep a working `ipc` fallback if `renderer.backend` is WebGL2.
- Host side (`three/host/**`):
  - Make `publish_frame` asynchronous (off the AppKit main thread) so 8.3 MB uploads and Metal commits do not block `WKWebView` IPC or `osc_take`.
  - Accept pixel format (`MTLPixelFormatBGRA8Unorm` natively, no CPU channel swizzle, alongside `MTLPixelFormatRGBA8Unorm`), orientation (`flipped: YES` for top-down WebGPU, `NO` for bottom-up WebGL2), `bytes_per_row`, and source dimensions, while keeping the legacy embedded WebGL2 proof scene working without header changes.
  - Measure per-stage cost in consistent clock domains: on the page (`performance.now()`), copy encode/submit, `mapAsync` wait, and IPC round-trip; on the host (`CACurrentMediaTime()` + Metal `GPUEndTime - GPUStartTime`), queue/dispatch wait, `replaceRegion` + command commit, and Metal GPU blit. Derive IPC transit plus reply overhead (`ipc_roundtrip_ms - host_handler_ms`), and compare ring depth 2 vs 3 (and in-flight cap 1 vs 2) to measure the pacing-vs-latency trade-off.
  - If 8.3 MB IPC remains the bottleneck (or stalls persist; inspect with `sample` or `xctrace` if stalls exceed 33 ms), test an internal-resolution transfer (for example 1280x720 or 960x540) with native Metal GPU upscaling (`MPSImageBilinearScale` or a Metal render pass) into a fixed `1920x1080` texture before `SyphonMetalServer publishFrameTexture`, and report the numbers head to head.
- Diagnose why `sck` publishes 0 frames now:
  - Instrument `syphon_bridge.m` to log `SCFrameStatus` counts (`Idle`, `Blank`, `Suspended`, `Started`, `Stopped`), nil `pixelBuffer`/`IOSurface`/`MTLTexture` returns, `CGDisplayIsAsleep`, window `occlusionState`, and `isOnActiveSpace`.
  - Run `three-host` with unredirected `stderr` (and inspect `codesign -dv` plus `log show` for `tccd`/`ScreenCaptureKit`) to separate TCC/CDHash invalidation, display sleep, window occlusion, or WebKit WebGPU layer damage. Fix any host bug found in `syphon_bridge.m` and verify with `syphon_probe`, or record the exact macOS blocker with logs.
- Single measurement command: `python3 three/tests/kit_capture_measure.py` writes `docs/port/kit-capture.json` containing:
  - Backend report from `--page-report` (including `compatibilityMode`, `_samples`, `rgba16float` pass result, and compile times).
  - Rows for calibrated 0, 4, 8, and 12 ms loads (each with measured GPU ms, 60 s `syphon_probe monitor` frame interval p50/p99 and missed 60 Hz vsyncs, 50-step `syphon_probe latency` OSC-to-Syphon p50/p99, dropped readback/IPC counts, and per-stage cost breakdown).
  - Pixel verification read from a lossless PNG written by `syphon_probe grab --out` (without editing `syphon_probe.m`): exact output `1920x1080`, RGB primary channel errors proving no BGRA/RGBA swap, grey-ramp max error across all steps, asymmetric corner marks, and 16x9 upright correlation (`> 0.9` and strictly above flipped).
  - 10-minute soak summary (start/end PIDs, RSS, physical footprint slope, `device.lost`, minute-10 live frame check), `sck` diagnosis summary, optional scaled-transfer comparison, plus `load_1m` and `fps_trustworthy` before and after each run.

### Acceptance

- `python3 three/tests/kit_capture_measure.py` runs to completion and `docs/port/kit-capture.json` contains every field above; the calibrated 4 ms load row is the headline.
- `python3 three/tests/kit_smoke.py --capture-mode ipc` passes on the WebGPU page (centre luma follows `/vj/level`), and a quick `ipc` grab on the embedded WebGL2 proof scene confirms the legacy bottom-up `rgba8` path still publishes upright with correct colours.
- `cargo test --manifest-path three/host/Cargo.toml` (including tests for `publish_frame` format/orientation/stride validation and `--page-report`) and `node --test three/kit/tests/*.test.mjs` pass.
- Notes in `docs/port/kit-gpu-notes.md`: what you built, raw numbers with `load_1m` and `fps_trustworthy`, why you chose the final readback and ring parameters, `sck` root cause with logs, open problems, and exact commands. No em dashes.

## Rules

- Write only: `three/host/**`, `three/kit/runtime/capture.js`, new files under `three/tests/` and `three/tests/webgpu_probe/`, `docs/port/kit-gpu-notes.md`, `docs/port/kit-capture.json`. Another worker writes `three/kit/runtime/post.js` at the same time; do not touch `post.js`, `kit.js`, `controls.js`, `build.mjs`, `API.md`, existing files in `three/tests/` (including `syphon_probe.m` and `kit_smoke.py`), scenes, or `osc/`.
- Tests and probes use udp 19201 and Syphon names starting `THREE_TEST`; never bind 9201, 9202, 9203, or 6454, and never publish `PLANET_OUT`, `COLOSSUS_OUT`, `CAM_OUT - Blender`, or `ROBOT_LIVE`.
- One live GPU app at a time: before each measurement check that `make status` shows no Blender or Godot; do not start Blender, Godot, or Magic, and do not stop the user's apps. Never drive Magic.
- Do not commit, push, stash, reset, or switch branches; leave changes in the working tree for review.
- Dependencies: none new beyond Rust crates that you check on crates.io first; nothing from npm.
- Run long jobs (such as the 10-minute soak) in the background and wait with an `until [ -f FILE ]` loop, never sleep chains.
- Another worker runs headless Chrome on 127.0.0.1:18081 for the post chain at the same time; you own `three-host`, udp 19201 and `THREE_TEST*` names for this run. Its GPU work shares the machine, so mark any number taken while it runs.
- Proposed `kit.js` changes (for example `alpha: false`, `trackTimestamp: true`): write the exact diff in your notes; the kit session applies it.
- When done, print: pass or fail per acceptance line, the headline numbers, and files changed.

## Rules

- The user's screen: no window may take focus or come to the front, ever; run every test with the least visible window state you have measured. Use `tools/chrome_shared.py` if you need a browser; never launch your own.
- Write only: `three/host/**`, `three/kit/runtime/capture.js`, `tools/three_host.py`, `three/tests/kit_smoke.py`, `three/tests/benchmark_paths.py`, new or earlier-worker files under `three/tests/`, `docs/port/kit-host-daemon-notes.md`, `docs/port/kit-host-daemon.json`, `docs/port/kit-gpu-notes.md`, `docs/port/kit-capture.json`. Put a needed change to `kit.js`, `build.mjs` or `API.md` as an exact diff in your notes.
- Stop only processes you started, by exact pid; never `pkill -f` a pattern (another session's worker was killed that way).
- Never bind udp 9201, 9202, 9203, 6454 or pages 9210, 9211; never publish `PLANET_OUT`, `COLOSSUS_OUT`, `CAM_OUT - Blender`, `ROBOT_LIVE`. Never start Blender, Godot or Magic.
- One live GPU app at a time: before a measurement check `make status` shows no Blender or Godot, and record `load_1m` and `fps_trustworthy` with every number.
- Long runs (the 10-minute soak) in the background, waited for with an `until [ -f FILE ]` loop.
- Do not commit, push, stash, reset or switch branches. Rust crates only after checking crates.io; nothing from npm.
- When done, print: pass or fail per acceptance line, the window-state numbers, files changed.
