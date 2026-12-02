### 1. What a top professional would do here that you are not asking for

- **Make the long-lived host bounded in memory and isolated across slots.** `three/host/src/metrics.rs` currently appends every published frame to unbounded `Vec` buffers and a `HashMap`, then clones and sorts the full history during every `snapshot()`. In a long-lived daemon, that leaks memory and stalls `publish_frame` under the metrics lock during `GET /api/state`. A top engineer replaces those arrays with fixed-size ring buffers, isolates per-slot `OscQueue`s and publish locks so one slow or reloading slot never delays the other, keeps each `SyphonMetalServer` alive across scene switches and mode switches so Magic keeps the same server UUID, and gates IPC commands by a monotonic per-slot load generation so stale in-flight frames or errors from the old scene are dropped cleanly.
- **Solve Tauri 2 multi-slot routing, ACL, cache, and teardown traps before coding.** `three/host/capabilities/default.json` currently allows only `"windows": ["main"]`, which blocks `invoke` on a second slot window. `tauri::Context::set_assets` serves one static root at `tauri://localhost/`. Serving two different scene directories plus live `POST /api/scene` and `POST /api/reload` without losing WebGPU's Secure Context (`navigator.gpu`) or serving stale ES modules from `WKWebView`'s cache requires per-slot, generation-prefixed routing (or `Cache-Control: no-store` on a secure origin) and explicit `capture.dispose()` / `post.dispose()` teardown on page unload.
- **Harden `tools/three_host.py` against races, stale binaries, and pipe deadlocks.** Concurrent `start` calls need an atomic `flock` lockfile per port set. Attach needs a host identity handshake (`pid`, binary mtime or hash, `osc_port`, slot map) so it refuses mismatched slot layouts or unrelated processes on the same port and detects a rebuilt binary. Host `stderr` must go to a log file rather than an unread pipe, because an unread pipe already deadlocked startup in the prior run.
- **Decouple window size from `ipc` canvas size and test real occlusion and focus.** `main.rs` refuses to boot unless the window backing store equals `1920x1080` (`exact_backing`), and `syphon_bridge.m` calls `[win orderFrontRegardless]`. `exact_backing` is required only for `sck`; in `ipc` mode `kit.js` calls `renderer.setSize(width, height, false)`, so the canvas drawing buffer stays `1920x1080` at any window size. A top macOS engineer disables activation (`NSApplicationActivationPolicyAccessory`, non-activating window, `ignoresMouseEvents = YES`, ordered behind), tests real occlusion by placing another window over the host window and switching Spaces, and checks `frontmostApplication` programmatically before and after every operation.
- **Fix broken or aliased measurements before trusting the numbers.**
  - `syphon_probe.m` line 258 overwrites every pixel's alpha with `255` before writing PNGs, so `kit_capture_measure.py`'s `opaque_ok` check passes even if WebGPU publishes `alpha = 0` (which turns invisible in Magic). True published alpha must be read from the Syphon Metal texture or raw readback bytes without that overwrite.
  - `WKWebView` quantizes `performance.now()` to 1.0 ms integers, so subtracting sub-millisecond `CACurrentMediaTime()` host times from page `ipc_roundtrip_ms` aliases single-sample overhead by up to 1 ms. Check whether cross-origin isolation restores high-resolution page timers; otherwise report the 1 ms floor explicitly and anchor end-to-end timing in the single `CACurrentMediaTime` domain.
  - In the prior run, `kit-post` round 2 added 4x MSAA and shifted `iters=18` from 4 ms to 12.3 ms, `syphon_probe latency` hit `SIGTRAP` (`-5`), and `ipc_overhead` stayed at 4.15 ms for 8.3 MB (~2 GB/s, likely hitting a main-thread `NSData` copy inside `wry`'s `WKURLSchemeHandler` despite `#[tauri::command(async)]`). A top engineer inspects the crash report, profiles the actual hot thread and GPU timeline before tuning ring depth, calibrates against the exact live MSAA post pipeline, and measures gamma-space distortion and color space metadata (`sRGB` vs Display P3) on scaled transfers.

### 2. Rawest material to start from instead of digested summaries

- **Uncommitted working tree and test output:** `git status --short`, full `git diff` of every modified file under `three/host/`, `three/kit/`, and `three/tests/`, and raw output of `cargo test` and `node --test`.
- **Host, ACL, and native headers:** `three/host/capabilities/default.json`, `three/host/tauri.conf.json`, `three/host/build.rs`, `three/host/Cargo.toml`, `three/host/src/*.rs`, `three/host/native/syphon_bridge.{h,m}`, `three/host/frameworks/Syphon.framework/Headers/{SyphonMetalServer,SyphonServerBase}.h`, and the installed `wry`/`tauri` macOS `WKURLSchemeHandler` and `NSWindow` sources in Cargo's registry cache.
- **Apple SDK headers:** `NSWindow` occlusion/activation/collection headers in `AppKit.framework`, `SCStreamConfiguration`/`SCFrameStatus` in `ScreenCaptureKit.framework`, and `MTLTexture`/`MTLCommandBuffer` in `Metal.framework` under `$(xcrun --show-sdk-path)`.
- **Kit runtime, probe source, and `three@0.187.0`:** `three/kit/runtime/{kit,capture,post,post/timing,post/passes,controls,index.html}`, `three/kit/build.mjs`, `three/tests/syphon_probe.m` (line by line, including line 258), `three/tests/webgpu_probe/scene.js`, `three/tests/kit_capture_measure.py`, and `three/node_modules/three/build/three.webgpu.js` (`WebGPUBackend.init`, `context.configure`, `finishRender`, `TimestampQueryPool`).
- **Raw OS traces and prior run evidence:** unredirected `three-host` stderr, crash logs in `~/Library/Logs/DiagnosticReports/{syphon_probe,three-host}*`, `log show` for `tccd`/`ScreenCaptureKit`/`replayd`/`WindowServer`, `pmset -g log`, `codesign -dvvv --entitlements -`, `sw_vers`, `system_profiler SPDisplaysDataType`, and the raw failure blocks in `docs/port/runs/kit-gpu-syphon-cont-copilot.log` (the `stderr` pipe stall, the `SIGTRAP`, the `vmmap` timeout, and the 4x MSAA shift).

### 3. Specific methods and tools to use

- **Focus, Dock, and WindowServer verification:** query `NSWorkspace.sharedWorkspace.frontmostApplication.processIdentifier` and `CGWindowListCopyWindowInfo` before, during, and after launch, attach, scene switch, and reload; verify real occlusion by placing a covering window over the host window while `syphon_probe monitor` runs.
- **CPU, IPC, and GPU profiling:** `sample <pid> 5` and `xcrun xctrace record --template "Time Profiler"` on `three-host`, `com.apple.WebKit.GPU`, and `com.apple.WebKit.WebContent` to attribute the ~4 ms IPC overhead and any >33 ms stall to exact stack frames; `xcrun xctrace record --template "Metal System Trace"` (or isolated `MTLCommandBuffer` GPU timestamps) to cross-check WebKit's `timestamp-query` values on Apple Silicon TBDR.
- **Non-intrusive soak accounting:** `proc_pid_rusage(pid, RUSAGE_INFO_V4, ...)` via `libSystem.B.dylib` (not `vmmap`, which suspends the process and timed out) for RSS and `ri_phys_footprint` across `three-host`, `WebKit.GPU`, and `WebKit.WebContent`, paired with `lsof -p <pid>` fd counts at start and minute 10 and child-process checks after `stop`.
- **Daemon concurrency and HTTP boundary tests:** `fcntl.flock` lock tests with parallel `start` calls, `lsof -nP` port ownership checks, 20 Hz concurrent `GET /api/state` polling during a 60 s `syphon_probe monitor` run, and raw `http.client` boundary tests (foreign `Host`, missing/wrong `Content-Type`, `application/json; charset=utf-8`, unknown fields, oversized bodies, path traversal in `dir`, invalid JSON).
- **Direct alpha and color verification:** inspect raw published alpha directly on the Syphon Metal texture (or pre-upload readback buffer plus `IOSurface` color space check) in addition to lossless PNG decoding on `syphon_probe grab --out`.
- **Clean build and unit tests:** isolated `CARGO_HOME` without touching `~/.cargo/config.toml`; parametrized `cargo test` and `node --test` suites for pure state machines (ring buffer, load generation gating, HTTP parser/guards, multi-slot OSC fan-out, rolling metrics window).

### 4. What, other than you or me, would show the result is right

- **macOS WindowServer and process table (`NSWorkspace`, `CGWindowListCopyWindowInfo`, `ps`, `lsof`):** `frontmostApplication` PID never changes across cold start, second `start` attach, scene switch, reload, or mode switch; `CGWindowListCopyWindowInfo` shows one `three-host` PID, zero Dock/regular app presence, and one window per slot; after `stop`, zero `three-host`, `WebKit.GPU`, or `WebKit.WebContent` child processes remain and all test ports are free.
- **External Syphon Metal client (`syphon_probe`):** observes both `THREE_TEST_A` and `THREE_TEST_B` follow one `/vj/level` packet on UDP `19201`, sees slot B switch pixels on `POST /api/scene` while slot A holds 60 Hz pacing, keeps the same Syphon server UUID across scene switches and reloads, records 60 s frame intervals and missed 60 Hz vsyncs under every window state and under concurrent 20 Hz HTTP polling, verifies `1920x1080` RGB accuracy, grey ramp `<= 2/255`, asymmetric corners, upright correlation `> 0.9`, true published alpha `1.0` (bypassing `syphon_probe.m`'s alpha overwrite), and live advancing frames at minute 10 of the 8 ms soak.
- **macOS kernel and diagnostic logs (`proc_pid_rusage`, `lsof`, `xctrace`/`sample`, `DiagnosticReports`, `tccd`):** flat `ri_phys_footprint` slope and bounded fd counts across the 10-minute soak, unchanged GPU and WebContent PIDs, zero `device.lost`, zero `uncapturederror`, zero new crash reports, symbolicated profiler evidence for IPC overhead and stalls, and OS-logged `tccd`/`SCFrameStatus` proof for `sck`.
- **Automated runners:** `cargo test`, `node --test`, `kit_host_daemon_test.py`, `kit_smoke.py --capture-mode ipc`, and `kit_capture_measure.py` exit 0 using only `tools/three_host.py`, producing complete `docs/port/kit-host-daemon.json` and `docs/port/kit-capture.json` tagged with `load_1m` and `fps_trustworthy` before and after each run.

## Rewritten prompt

# Brief: one long-lived three-host first, then finish the WebGPU proof and Syphon readback through it

Two workers on the readback brief were stopped (14:32, presentation; 15:40, too many windows). The user, 2026-12-02, asked twice: "it's opening too many windows, cant it reuse the same one? that would be less disruptive". The last run's bench launched a fresh 1920x1080 `three-host` window and Dock app for every measurement. That stops now.

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions.

## Order of work

1. **Start from raw sources before changing code.** Read `git status --short`, the full `git diff` of uncommitted files (`three/host/native/syphon_bridge.{h,m}`, `three/host/src/{cli,main,metrics,syphon}.rs`, `three/kit/runtime/capture.js`, `three/tests/capture.test.mjs`, `three/tests/kit_capture_measure.py`, `three/tests/webgpu_probe/`), and run `cargo test --manifest-path three/host/Cargo.toml` (using an isolated `CARGO_HOME` because `~/.cargo/config.toml` is unreadable; do not edit it) and `node --test three/tests/capture.test.mjs three/kit/tests/*.test.mjs`. Keep only what passes and fits the long-lived architecture.
2. **Part A:** build the long-lived multi-slot host, its per-slot HTTP control API, `tools/three_host.py` start-or-attach, non-activating accessory windows, and the window-state measurements. Nothing else launches `three-host` from that point on.
3. **Migrate every caller:** move `three/tests/kit_smoke.py`, `three/tests/kit_capture_measure.py`, `three/tests/benchmark_paths.py`, and any probe or bench scripts written by prior runs onto `tools/three_host.py` (attach, switch scene, query, and capture mode through the API; never relaunch a second `three-host`).
4. **Part B:** finish the WebGPU proof, Syphon readback profiling/comparison, SCK diagnosis, and 10-minute soak through the one long-lived host.

## Start from raw sources

Read `AGENTS.md`, `three/kit/API.md`, `docs/port/gate0b-notes.md`, and `docs/port/briefs/kit-post.md` for repo contracts. Then inspect the raw code, headers, and OS state before making design decisions:

- **Host, ACL, and native bridge:** `three/host/capabilities/default.json`, `three/host/tauri.conf.json`, `three/host/build.rs`, `three/host/Cargo.toml`, `three/host/src/{main,syphon,metrics,cli,scene,osc}.rs`, `three/host/native/syphon_bridge.{h,m}`, `three/host/frameworks/Syphon.framework/Headers/{SyphonMetalServer,SyphonServerBase}.h`, and the installed `wry`/`tauri` macOS `WKURLSchemeHandler` and `NSWindow` code in Cargo's registry cache.
- **Kit runtime, probe, and `three@0.187.0`:** `three/kit/runtime/{kit,capture,post,post/timing,post/passes,controls,index.html}`, `three/kit/build.mjs`, `three/scenes/proof/main.js`, `three/tests/{syphon_probe.m,gate0b_measure.py,benchmark_paths.py,kit_smoke.py,kit_capture_measure.py,webgpu_probe/scene.js}`, `tools/chrome_shared.py`, `tools/godot_page_test.py`, and `three/node_modules/three/build/three.webgpu.js` (`WebGPUBackend.init`, `context.configure`, `finishRender`, `TimestampQueryPool`, `WebGPUTextureUtils.copyTextureToBuffer`).
- **OS state and prior failure evidence:** `make status`, `sw_vers`, `system_profiler SPDisplaysDataType`, `codesign -dvvv --entitlements - three/host/target/release/three-host`, `~/Library/Logs/DiagnosticReports/{syphon_probe,three-host}*`, and the raw failure blocks in `docs/port/runs/kit-gpu-syphon-cont-copilot.log` (the `stderr` pipe deadlock, the `syphon_probe latency` `SIGTRAP`, the `vmmap` timeout, and the 4x MSAA load jump).

## Part A: the long-lived host

### Architecture and invariants

1. **Multi-slot host without cross-slot coupling or unbounded growth:**
   - One `three-host` per machine and port set, holding one or two slots. CLI: repeatable `--slot NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT` (keep `--scene`/`--syphon-name` working as a one-slot shorthand).
   - Update `three/host/capabilities/default.json` so every slot webview label has `core:default` IPC permissions (currently hardcoded to `["main"]`).
   - Route every Tauri command (`get_config`, `osc_take`, `report_raf`, `publish_frame`, `write_page_report`) by the calling `WebviewWindow` label to that slot's isolated `SlotState` (its own `OscQueue`, `SyphonPublisher`, publish lock, rolling `MetricsCollector`, `capture_mode`, `page_query`, `page_report`, and monotonic load `generation`).
   - Serve per-slot scene directories dynamically on a WebGPU Secure Context (`tauri://localhost/__slot/<slot>/<gen>/...` or equivalent dynamic asset routing) so two slots serve different directories, relative imports in `index.html` and `kit.js` keep working without editing `kit.js`, the embedded proof scene still works when `dir` is omitted, and `WKWebView` never serves cached ES modules after `POST /api/scene` or `POST /api/reload`.
   - Keep each slot's `SyphonMetalServer` instance alive across scene switches, reloads, and runtime `ipc <-> sck` switches so external Syphon clients keep the same server UUID. Gate in-flight `publish_frame`, `report_raf`, and `write_page_report` calls by slot `generation` so old-scene traffic cannot pollute a newly loaded scene. Release old GPU resources (`capture.dispose()`) on page unload.
   - Replace the unbounded `Vec`s and `HashMap` in `three/host/src/metrics.rs` with fixed-size rolling ring buffers (for example 3600 frames) plus scalar counters so memory and `GET /api/state` latency stay constant over multi-hour runs.
   - One UDP receiver on `osc_port` decodes each packet once and pushes arrival-ordered clones into each slot's bounded `OscQueue` independently, so one slow or reloading slot never blocks or drops OSC for the other.

2. **Per-slot HTTP control API (`127.0.0.1` only, off the render and Syphon path):**
   - Run HTTP listeners on dedicated threads with read/write timeouts and a bounded request body limit (for example 64 KiB). Verify zero added missed vsyncs during 20 Hz concurrent `GET /api/state` polling over a 60 s `syphon_probe monitor` run.
   - Endpoints on each slot's `PAGE_PORT`:
     - `GET /api/state`: host identity (`pid`, `binary_mtime`, `osc_port`, slot map), slot `scene_dir`, `generation`, `capture_mode`, `page_query`, `syphon_name`, `syphon_uuid` (if available), `frames`, rolling `fps`, capture stats, OSC counts, `backend`, `window_state`, and errors.
     - `POST /api/scene`: accepts `{"dir": ...}` plus optional `capture_mode` (`"ipc"|"sck"`), `page_query`, and `page_report`; validates `dir` (exists, directory, contains `index.html`, canonicalized, no traversal), updates the slot's asset root and `generation`, toggles `SCStream` if `capture_mode` changed, navigates the slot webview without opening a new window or taking focus, and returns the new `generation`.
     - `POST /api/reload`: increments `generation` and reloads the slot webview cleanly without opening a window or taking focus.
     - `POST /api/quit`: clean host shutdown (drains SCK, Metal completion handlers, and HTTP listeners; exits cleanly leaving zero orphan `WebKit.GPU`/`WebKit.WebContent` children).
   - Guards matching `tools/godot_page_test.py`: `403` on any foreign `Host` header, `415` on non-JSON POST (accepting `application/json` with optional `; charset=utf-8`), `400` on unknown JSON fields (`#[serde(deny_unknown_fields)]`), invalid `dir`, or malformed JSON, and `404` on unknown paths.

3. **`tools/three_host.py` start-or-attach helper:**
   - Commands: `start --slot ...` (plus optional `--osc-port`, `--capture-mode`, `--window-state`), `scene SLOT DIR [--capture-mode ...] [--query ...] [--page-report ...]`, `reload SLOT`, `status`, `stop`, `grab SLOT --out PNG` (via `syphon_probe`).
   - Guard `start` with an atomic `fcntl.flock` lockfile per port set so concurrent callers cannot launch two hosts.
   - On attach, inspect `GET /api/state` to verify host identity (`pid`, `osc_port`, slot names/Syphon names, and whether the binary on disk is newer than the running process). Fail loudly on port collision with an unrelated process or incompatible slot topology. Switch the slot's scene, query, or capture mode via the API when they differ, and wait for the new `generation` to become live before returning.
   - Always redirect `three-host` stdout/stderr to a log file (never an unread pipe, which deadlocked startup in the prior run).
   - Test ports and names: udp `19201`, pages `19210`/`19211`, `THREE_TEST_*`.

4. **Windows: zero focus steal, zero Dock icon, empirical visibility matrix:**
   - Apply `NSApplicationActivationPolicyAccessory` before any window is built. Build windows `.visible(false)` and `.focused(false)`, remove `[win orderFrontRegardless]`, make windows non-activating (`canBecomeKeyWindow = NO`, `ignoresMouseEvents = YES`), and never activate the app on launch, attach, scene switch, or reload.
   - Enforce `exact_backing` (`1920x1080` backing store) only when a slot runs in `sck` mode; in `ipc` mode allow small windows while `kit.js` keeps the `1920x1080` canvas buffer via `setSize(width, height, false)`.
   - Measure with `syphon_probe monitor` (on the `ipc` readback path, plus note `sck` impact) frame interval p50/p99, fps, missed 60 Hz vsyncs, and `NSWindowOcclusionStateVisible` across:
     1. Small window in the background (`orderBack`, un-occluded).
     2. Real occluded window (programmatically covered by a separate overlapping window).
     3. Minimized (`miniaturize:`).
     4. Hidden (`orderOut:`).
     5. Off-screen (outside every `NSScreen.frame`).
   - Verify programmatically with `NSWorkspace.sharedWorkspace.frontmostApplication` and `CGWindowListCopyWindowInfo` that focus never moves and window count stays at one per slot across launch, attach, scene switch, and reload.
   - Default to the least visible state that holds 60 fps and survives real desktop work without stalling `rAF`; record all numbers in `docs/port/kit-host-daemon.json` and `docs/port/kit-host-daemon-notes.md`.

### Acceptance (Part A)

- `python3 three/tests/kit_host_daemon_test.py`: starts the host through `tools/three_host.py` with two slots (`THREE_TEST_A` on 19210 and `THREE_TEST_B` on 19211, both loading `three/kit/smoke/dist`), verifies:
  - `frontmostApplication` PID never changes and `CGWindowListCopyWindowInfo` reports one `three-host` PID and one window per slot across cold start, a second concurrent/sequential `start` attach, scene switch, and reload;
  - both Syphon servers follow `/vj/level` sent once to udp `19201`;
  - `POST /api/scene` switches slot B to another built scene (`webgpu_probe/dist`), updates slot B's Syphon pixels while keeping the same Syphon server UUID and without dropping vsyncs on slot A;
  - `POST /api/reload` advances `generation` and keeps publishing;
  - every HTTP guard (`403` foreign `Host`, `415` non-JSON POST, `400` unknown fields and invalid/traversal `dir`, `404` unknown path) and 20 Hz `GET /api/state` polling during `syphon_probe monitor` adds zero missed vsyncs;
  - `stop` terminates `three-host` and leaves zero orphan `WebKit.GPU`/`WebKit.WebContent` children and zero bound test ports (`lsof`);
  - writes `docs/port/kit-host-daemon.json` with all window-state measurements.
- `python3 three/tests/kit_smoke.py --capture-mode ipc` (running via `tools/three_host.py`) and `cargo test --manifest-path three/host/Cargo.toml` (including unit tests for rolling metrics, multi-slot OSC fan-out, HTTP guards, generation gating, and `publish_frame` validation) pass.
- Notes in `docs/port/kit-host-daemon-notes.md`: slot API, helper contract, window-state numbers, focus/occlusion findings, and open problems. No em dashes.

## Part B: WebGPU proof and Syphon readback through the one host

### Goal 1: prove WebGPU in WKWebView

- Keep `--page-report` / slot `page_report` atomic JSON writes and `three/tests/webgpu_probe/scene.js` on the frozen kit API (`node three/kit/build.mjs three/tests/webgpu_probe`). Drive load tiers and the center luma step through existing core OSC controls (`/vj/cam`, `/vj/intensity`, `/vj/level`) or slot `page_query` so `kit.js` and `osc/contract.json` stay untouched.
- Verify real capabilities inside `WKWebView`:
  - `isWebGPUBackend`, `backend.compatibilityMode`, effective `renderer._samples` and `post.js` 4x MSAA probe result, canvas `format` and `alphaMode`, `device.adapterInfo` plus `navigator.gpu.requestAdapter()` fallback, `device.limits`, `device.features`, and whether `performance.now()` is quantized to 1.0 ms (and whether cross-origin isolation headers change that).
  - Empirical `rgba16float` HDR render + linear-filter sample + non-clamped readback with zero validation errors.
  - Wrapped `renderer.onError` and `renderer.onDeviceLost` (preserving three.js's own `device.onuncapturederror` hook) recording all errors and lost events.
  - Cold first-draw compile time, warm pipeline compile time, and frames above 33 ms after warm-up.
- Calibrated GPU load and calibration chart:
  - Calibrate the dialable TSL ALU + texture-bandwidth stress pass against the **exact live post/MSAA pipeline** (remember `kit-post` round 2 added 4x MSAA, which shifted earlier iteration counts) after DVFS warm-up for 0, 4, 8, and 12 ms at 1080p.
  - Cross-check WebKit's `GPUQuerySet` (`timestamp-query`) single-pass and multi-pass readings against `xcrun xctrace record --template "Metal System Trace"` (or isolated `MTLCommandBuffer` GPU timestamps) so Apple Silicon TBDR timestamp quirks cannot corrupt the calibration.
  - Render the pixel-exact calibration chart untouched by the stress pass: sRGB Red/Green/Blue primaries (accounting for `post.js` AgX), 16-step 0..255 grey ramp, asymmetric corner marks, and `/vj/level`-driven center patch with opaque alpha `1.0`.
- 10-minute soak at 1080p under the calibrated 8 ms load tier through the long-lived host:
  - Sample start, every 60 s, and end PIDs, RSS, and `ri_phys_footprint` via non-suspending `proc_pid_rusage(RUSAGE_INFO_V4)` (not `vmmap`, which stalls the process) for `three-host`, `com.apple.WebKit.GPU`, and `com.apple.WebKit.WebContent`, plus `lsof -p` fd counts at start and minute 10.
  - Record any GPU/WebContent PID change, `device.lost`, `uncapturederror`, or new macOS crash log in `~/Library/Logs/DiagnosticReports/`, and confirm with `syphon_probe` at minute 10 that frames advance and respond to `/vj/level`.
  - If WebGPU fails or cannot hold 60 fps in `WKWebView`, record why with concrete JSON and head-to-head WebGL2 numbers from the same harness.

### Goal 2: Syphon out from a WebGPU page without the 11 ms readback

- `three/kit/runtime/capture.js` (preserving `createCapture(renderer, post, { invoke, mode, width, height })` and `afterRender(now, frames)`):
  - Synchronous `copyTextureToBuffer` from `renderer.backend.context.getCurrentTexture()` inside `afterRender` right after `post.render()`.
  - Fixed ring of pre-allocated 256-byte-aligned `GPUBuffer`s (`FREE -> ENCODING -> MAPPING -> SENDING -> FREE`), zero per-frame JS/GPU allocations, non-blocking drop on exhaustion, and safe `unmap()` only after IPC settles (compared head to head against pre-allocated staging copy). Keep the WebGL2 `ipc` fallback working.
  - Pass pixel format (`bgra8`/`rgba8`), orientation (`top-down`/`bottom-up`), source width/height, `bytes_per_row`, and slot `generation` in headers. Send padded rows straight to Metal.
- Host side (`three/host/**`):
  - Keep `publish_frame` off the AppKit main thread with native `MTLPixelFormatBGRA8Unorm`/`RGBA8Unorm`, `flipped` orientation, arbitrary 4-byte-aligned `bytes_per_row`, and legacy embedded WebGL2 compatibility.
  - **Profile the real bottleneck before guessing:** run `sample` or `xcrun xctrace record --template "Time Profiler"` on `three-host`, `WebKit.GPU`, and `WebKit.WebContent` during sustained 1080p `ipc` capture to pinpoint where the ~4 ms IPC overhead (`ipc_roundtrip - host_handler`), the ~14 ms `mapAsync` wait, and any >33 ms tail stall spend CPU/GPU time (specifically checking whether `wry`'s `WKURLSchemeHandler` copies 8.3 MB on the AppKit main thread). Record the symbolicated findings and test any targeted improvement that stays within the allowed files (such as staging mode, ring depth 2 vs 3, in-flight cap 1 vs 2, or internal-resolution transfer with Metal upscale).
  - If testing scaled transfer (for example 1280x720 or 960x540 -> Metal upscale to 1920x1080), report both the speed gain and the exact color-ramp/edge error (including gamma-space vs linear-space filtering effects after `post.js` AgX + IGN dither, and diagnosing why 960x540 regressed in the prior run).
  - **Do not retry away probe crashes:** inspect `~/Library/Logs/DiagnosticReports/syphon_probe*` for the prior `SIGTRAP` (`-5`) in `syphon_probe latency` and record the cause before treating latency runs as clean.
- **Fix the alpha verification blind spot without editing `syphon_probe.m`:** `syphon_probe.m` line 258 hardcodes `alpha = 255` before writing PNGs, so PNG alpha cannot prove the published frame is opaque. Verify true published alpha `1.0` directly from the Syphon `MTLTexture` (for example via a small helper in `three/tests/` or Metal-side alpha check on the published texture) and verify `IOSurface` color space consistency (`sRGB` vs Display P3), while still verifying 1920x1080 dimensions, RGB primaries (no BGRA/RGBA swap), 16-step grey ramp `<= 2/255`, asymmetric corners, and 16x9 upright correlation `> 0.9` from the lossless `syphon_probe grab --out` PNG.
- **Diagnose `sck` to root cause:** keep `SCFrameStatus` counters (`Idle`, `Blank`, `Suspended`, `Started`, `Stopped`), nil buffer/surface/texture counters, `CGDisplayIsAsleep`, `CGSSessionScreenIsLocked`, window `occlusionState`, and `isOnActiveSpace` in `syphon_bridge.m`. Run with file-captured `stderr`, `codesign -dvvv`, and `log show` for `tccd`/`ScreenCaptureKit`/`replayd` across visible vs small/occluded window states so TCC attribution, ad-hoc CDHash churn, display sleep, occlusion, and WebKit layer damage are cleanly separated. Fix any host bug found and verify via `syphon_probe`, or document the exact macOS blocker with raw logs.
- **Single measurement command:** `python3 three/tests/kit_capture_measure.py` drives the one long-lived host through `tools/three_host.py` (never launching extra `three-host` windows) and writes `docs/port/kit-capture.json` containing:
  - Backend report (including `compatibilityMode`, `_samples`, `post.js` 4x MSAA probe, `rgba16float` pass result, `timestamp-query` cross-check, `performance.now()` granularity, and compile times).
  - Rows for calibrated 0, 4, 8, and 12 ms loads (measured GPU ms, 60 s `syphon_probe monitor` frame interval p50/p99 and missed 60 Hz vsyncs, 50-step `syphon_probe latency` p50/p99, dropped readback/IPC counts, and clock-domain-labeled stage breakdown).
  - Ring/in-flight/staging/scaled-transfer comparison at the calibrated 4 ms headline load, plus profiler summary.
  - Pixel verification (1080p WebGPU `ipc`, scaled transfer, legacy embedded WebGL2 proof `ipc`) including true published alpha check (not `syphon_probe.m`'s hardcoded 255).
  - 10-minute soak summary (start/end PIDs, RSS, `ri_phys_footprint` slope, fd counts, `device.lost`, `uncapturederror`, crash-log check, minute-10 live `syphon_probe` check), `sck` diagnosis summary, plus `load_1m` and `fps_trustworthy` before and after every phase.

### Acceptance (Part B)

- `python3 three/tests/kit_capture_measure.py` completes using `tools/three_host.py` (one `three-host` PID throughout) and `docs/port/kit-capture.json` contains every field above; the calibrated 4 ms load row is the headline.
- `python3 three/tests/kit_smoke.py --capture-mode ipc` passes on the WebGPU page, and an `ipc` grab on the embedded WebGL2 proof scene confirms the legacy bottom-up `rgba8` path still publishes upright with correct colors.
- `cargo test --manifest-path three/host/Cargo.toml` and `node --test three/tests/capture.test.mjs three/kit/tests/*.test.mjs` pass.
- Notes in `docs/port/kit-gpu-notes.md`: what you built, raw numbers with `load_1m` and `fps_trustworthy`, profiler findings for IPC overhead and stalls, why you chose the final readback/ring/scaling parameters, `sck` root cause with logs, `syphon_probe.m` alpha caveat and any `SIGTRAP` cause, open problems, and exact commands. No em dashes.

## Rules

- The user's screen: no window may take focus or come to the front, ever; run every test with the least visible window state you have measured. Until you have measured them, start every window off-screen and ordered behind all others; keep minimise and other visible states to the short measurement runs. Use `tools/chrome_shared.py` if you need a browser; never launch your own.
- Write only: `three/host/**`, `three/kit/runtime/capture.js`, `tools/three_host.py`, `three/tests/kit_smoke.py`, `three/tests/benchmark_paths.py`, new or earlier-worker files under `three/tests/` (do not edit `three/tests/syphon_probe.m`), `docs/port/kit-host-daemon-notes.md`, `docs/port/kit-host-daemon.json`, `docs/port/kit-gpu-notes.md`, `docs/port/kit-capture.json`. Put any needed change to `kit.js`, `build.mjs`, `API.md`, or `syphon_probe.m` as an exact diff in your notes.
- Stop only processes you started, by exact PID; never run `pkill -f` on a pattern.
- Never bind udp `9201`, `9202`, `9203`, `6454` or pages `9210`, `9211`; never publish `PLANET_OUT`, `COLOSSUS_OUT`, `CAM_OUT - Blender`, `ROBOT_LIVE`. Never start or stop Blender, Godot, or Magic.
- One live GPU app at a time: before any measurement check `make status` shows no Blender or Godot, and record `load_1m` and `fps_trustworthy` with every number.
- Run the 10-minute soak in the background and wait on a completion file with an `until [ -f FILE ]` loop, never `sleep` chains.
- Do not commit, push, stash, reset, or switch branches. Work around the unreadable `~/.cargo/config.toml` with a clean `CARGO_HOME`; do not edit it. Add Rust crates only after checking crates.io; add nothing from npm.
- When done, print: pass or fail per acceptance line, the window-state numbers, the headline 4 ms numbers, and the files changed.
