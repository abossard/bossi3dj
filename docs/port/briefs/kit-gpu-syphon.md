# Brief: kit WebGPU proof and Syphon readback (kit goals 1 and 2)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions. Read `AGENTS.md`, `three/kit/API.md`, `docs/port/gate0b-notes.md`, then the code: `three/host/src/*.rs`, `three/host/native/syphon_bridge.{h,m}`, `three/kit/runtime/{kit,capture,post,controls}.js`, `three/kit/build.mjs`, `three/tests/{syphon_probe.m,gate0b_measure.py,benchmark_paths.py,kit_smoke.py}`, `three/node_modules/three/build/three.webgpu.js` (WebGPU backend: canvas `context.configure` uses `RENDER_ATTACHMENT | COPY_SRC`; `copyTextureToBuffer`).

## Where things stand

- Kit v0 runs scenes on `WebGPURenderer`. In Chrome `renderer.backend.isWebGPUBackend` is true; inside `three-host`'s `WKWebView` the page loop runs at about 60 rAF/s, but nobody has checked which backend it got.
- Syphon: the host has `--capture-mode ipc` (page calls `gl.readPixels` and sends bottom-up RGBA over Tauri binary IPC to `publish_frame`; 11 ms p50 of the 16.7 ms frame, one 267 ms stall) and `sck` (ScreenCaptureKit of the window). With a WebGPU page, `ipc` has no readback yet, and `sck` published 0 frames on 2026-12-02 even for the embedded WebGL proof scene (`frames_published 0`, `raf_frames_rendered 404` in 12 s, no error logged).
- The machine is shared and busy (`make status` showed `load_1m` 283, `fps_trustworthy false`). Record numbers anyway with `load_1m` and `fps_trustworthy` beside them; never tune silently.

## Goal 1: prove WebGPU in WKWebView

- A probe scene `three/tests/webgpu_probe/scene.js` on the kit API (built with `node three/kit/build.mjs`), with a dialable GPU load (TSL fragment work giving about 0, 4, 8 and 12 ms per frame at 1080p) and a calibration chart (sRGB primaries, a 0..255 grey ramp, asymmetric corner marks, a pure centre patch).
- A way for the page to hand JSON to the host (a new Tauri command writing to a path given by a new `--page-report PATH` flag). The probe reports `isWebGPUBackend`, `adapter.info`, `device.limits`, `device.features` (`timestamp-query`, `rgba16float` render and filter), canvas format, `uncapturederror` and `device.lost` events, pipeline compile times and any frame above 33 ms after warm-up.
- A 10-minute soak at 1080p under 8 ms load: RSS of `three-host` and `com.apple.WebKit.GPU`, `device.lost`, crashes.
- If WebGPU fails in WKWebView, record why with numbers and the WebGL2 fallback's numbers head to head.

## Goal 2: Syphon out from a WebGPU page without the 11 ms readback

- `three/kit/runtime/capture.js`: in `ipc` mode, right after `post.render()`, copy the canvas's current texture (`renderer.backend` gives the device and context) into a ring of 2 or 3 pre-allocated `GPUBuffer`s (`copyTextureToBuffer`, rows padded to 256 bytes), `mapAsync` without blocking the next frame, and send the bytes to the host. Mark the frame's orientation (WebGPU is top-down) and pixel format (the canvas is `bgra8unorm` on macOS) so the host publishes it upright with the right colours. No allocation per frame.
- Host side: accept that format and orientation in `publish_frame`, keep the old WebGL2 path working.
- Find out why `sck` publishes nothing now (Screen Recording permission, display asleep, window state) and record it.
- Measure per-stage cost (copy submit, map wait, IPC, Metal upload, Syphon publish) with timestamps on both sides. If IPC of 8.3 MB per frame stays the bottleneck, try a smaller transfer (internal-resolution frame plus native Metal upscale) and report it.
- One command: `python3 three/tests/kit_capture_measure.py` writes `docs/port/kit-capture.json`: backend, load 0/4/8/12 ms rows each with Syphon frame interval p50/p99 and missed 60 Hz vsyncs over 60 s from `syphon_probe monitor`, OSC-to-Syphon latency p50/p99 over 50 steps, per-stage costs, upright correlation (> 0.9 and above flipped) and grey-ramp error on the chart, `load_1m` and `fps_trustworthy`.

## Acceptance

- `python3 three/tests/kit_capture_measure.py` runs to the end and the JSON holds every number above; the 4 ms load row is the headline.
- `python3 three/tests/kit_smoke.py --capture-mode ipc` passes (WebGPU page, Syphon centre luma follows `/vj/level`).
- `cargo test --manifest-path three/host/Cargo.toml` and `node --test three/kit/tests/*.test.mjs` pass.
- Notes in `docs/port/kit-gpu-notes.md`: what you built, the numbers, why the chosen path, open problems, exact commands. No em dashes.

## Rules

- Write only: `three/host/**`, `three/kit/runtime/capture.js`, new files under `three/tests/` and `three/tests/webgpu_probe/`, `docs/port/kit-gpu-notes.md`, `docs/port/kit-capture.json`. Another worker writes `three/kit/runtime/post.js` at the same time; do not touch it, `kit.js`, `controls.js`, `build.mjs`, `API.md`, scenes or `osc/`.
- Tests and probes use udp 19201 and Syphon names starting `THREE_TEST`; never bind 9201, 9202, 9203, 6454, never publish `PLANET_OUT`, `COLOSSUS_OUT`, `CAM_OUT - Blender`, `ROBOT_LIVE`.
- One live GPU app at a time: before a measurement check `make status` shows no Blender or Godot; do not start Blender, Godot or Magic and do not stop the user's apps. Never drive Magic.
- Do not commit, push, stash, reset or switch branches; leave changes in the working tree for review.
- Dependencies: none new beyond Rust crates you check on crates.io first; nothing from npm.
- Long runs in the background, wait with an `until [ -f FILE ]` loop, not sleep chains.
- When done, print: pass or fail per acceptance line, the headline numbers, files changed.
