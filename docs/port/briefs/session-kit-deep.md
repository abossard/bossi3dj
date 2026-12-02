### 1. What a top professional would do here that you are not asking for

- **Assert real WebGPU execution, not just `navigator.gpu`**: three.js `WebGPURenderer` falls back to its WebGL backend when WebGPU setup fails. A graphics engineer asserts `renderer.backend.isWebGPUBackend === true`, checks adapter limits, `rgba16float` HDR support, `timestamp-query`, `device.lost`, and `uncapturederror`, warms shaders with `compileAsync` so the first live beat does not stall on pipeline compilation, and runs a 10-minute stability check against leaks or crashes in `com.apple.WebKit.GPU`.
- **Benchmark capture paths under calibrated GPU load, not a 0.1 ms spinning cube**: the proof cube masks the real trade-off. Because `ipc` spends 11 ms p50 on CPU readback and IPC, any real scene that takes 6 to 10 ms to render drops below 60 fps in `ipc` mode. A macOS systems engineer also checks what `WKWebView`'s out-of-process GPU architecture actually allows (public macOS APIs do not hand `three-host` the WebKit GPU process's `IOSurface` or `MTLTexture` directly), tests candidate paths under 0, 4, 8, and 12 ms of synthetic GPU load, tunes `ScreenCaptureKit` (`queueDepth`, `minimumFrameInterval` against a 120 Hz ProMotion panel, color space) against pipelined async readback (`GPUBuffer` `mapAsync` or WebGL2 PBO with non-stalling transport), and checks both vertical orientation (WebGPU readback is top-down while WebGL2 `readPixels` is bottom-up) and sRGB color fidelity on the Syphon output.
- **Freeze the scene-to-kit boundary and deterministic test mode before scenes build on it**: two parallel scene sessions depend on `three/kit/`. A senior engineer defines one stable scene contract first (lifecycle hooks, generated controls, latched rising-edge triggers including same-frame `1 -> 0` pulses, Takeover provenance between OSC, page holds, and defaults, value sanitization, zero per-frame allocations in the hot loop, and a deterministic clock and seed mode so autonomous motion does not pollute pixel-diff conformance checks).
- **Guard the HDR post chain and dynamic scaler against live-stage artifacts**: render in linear `rgba16float`, clamp fireflies in mip-chain bloom before tone mapping, apply one sRGB output transform, use hysteresis and pre-allocated targets for internal resolution scaling so the picture neither shimmers near 16.7 ms nor hitches on reallocation, and verify that AA does not strobe in motion.
- **Keep the control page off the render critical path and protect live interaction**: run the HTTP server and rate-limited downscaled preview asynchronously so opening the page adds zero jitter on Syphon, decouple 60 Hz OSC updates from a control while the user drags it, and keep the HTTP guards that `tools/godot_page_test.py` already enforces (127.0.0.1 bind, `403` on foreign `Host`, `415` on non-JSON POST, `400` on unknown address, `409` on concurrent `Check all`).
- **Audit all consumers of `osc/contract.json` before changing its schema**: `osc/tests/test_contract.py`, `osc/contract.py`, `osc/qlc_fixture.py`, and `magic/synthwave_magic.py` currently enforce `blender`/`godot` fields, Blender runtime tables, and hardcoded Magic globals. Extending the contract to shared core plus per-scene rows must keep `make test`, QLC+, and all Robot rows (`direction: "to_magic"` included) green.

### 2. The rawest material they would start from

- **Host and native bridge source**: `three/host/src/{main.rs,osc.rs,syphon.rs,metrics.rs,cli.rs,scene.rs}`, `three/host/native/syphon_bridge.{h,m}`, `three/host/tauri.conf.json`, and `three/host/build.rs`, rather than relying only on `docs/port/gate0b-notes.md`.
- **Probe source and raw benchmark traces**: `three/tests/{syphon_probe.m,benchmark_paths.py,gate0b_measure.py}` and `docs/port/gate0b-paths*.json` (including the 267 ms IPC stall and the SCK load-spike records).
- **Installed `three@0.187.0` package and live `WKWebView` output**: `three/node_modules/three/package.json` (`./webgpu` and `./tsl` entrypoints) and live adapter, feature, and limit dumps from `three-host` on this Mac.
- **Raw OSC recordings and capture log**: the actual `.jsonl.gz` streams in `docs/port/osc/` and `docs/port/osc/show__drowning.jsonl.gz` is a real-audio capture (song `drowning.mp3`, 287 s, 40 of 44 rows, continuous rows at 100 to 106 Hz); `record-2026-12-02-no-audio.log` belongs to an earlier discarded run and says nothing about it;  `robot__drowning.jsonl.gz` moves only three Robot rows.
- **Contract, generator, and test sources**: `osc/contract.json`, `osc/contract.py`, `osc/tests/test_contract.py`, `osc/qlc_fixture.py`, `magic/synthwave_magic.py`, `magic/show_magic.py`, `magic/magicproj.py`, `tools/godot_page_test.py`, `tools/vj_status.py`, and `blender/review/feature_check.py`.
- **Issue #33 and sibling scene briefs**: raw `gh issue view 33` plus `docs/port/briefs/session-{planet,colossus}.md` so the kit API fits what both scene sessions actually build.

### 3. Specific methods and tools they would use

- **External Syphon measurement**: `three/tests/syphon_probe.m` (`list`, `grab`, `grab_pair`, `latency`, `monitor`) for probe-side arrival intervals, missed 60 Hz vsyncs, step latency from OSC to Syphon, and upright vs flipped 16x9 luma correlation.
- **Calibrated stress and color-chart harness**: a test scene in `three/tests/` with dialable GPU fragment and post load (0, 4, 8, and 12 ms) and a known pattern (sRGB primaries, grayscale ramp, asymmetric corner marks, pure center luma patch) to compare WebGPU vs WebGL2 and capture paths apples-to-apples, plus a 10-minute stability run checking RSS, GPU memory, and `device.lost`.
- **Per-stage timing and macOS profiling**: `CACurrentMediaTime` stamps across every stage (UDP receive, `osc_take`, scene update, GPU pass via `timestamp-query` or Metal `GPUStartTime`/`GPUEndTime`, readback or SCK callback, Syphon publish, probe receive), Xcode Instruments or `xctrace` (Metal System Trace and Time Profiler) when diagnosing stalls, and `make status` (`tools/vj_status.py`) to record `load_1m` and `fps_trustworthy` with every run.
- **Noise-floor-calibrated replay and conformance**: measure paired idle frames first to set the pixel-delta noise floor, then run deterministic single-row sweeps and `.jsonl.gz` trace replay on test ports (`19201`, `19211`, `THREE_TEST`) and check real Syphon pixels for every active row and for same-frame `1 -> 0` trigger pulses.
- **Automated unit and integration suites**: `cargo test --manifest-path three/host/Cargo.toml`, Node unit tests for `three/kit/`, an HTTP and headless-browser integration test modeled on `tools/godot_page_test.py` paired with a `syphon_probe` jitter check while live preview runs, `make osc-sync`, `python3 magic/magicproj.py check`, and `make test`.

### 4. What, other than you or me, would show the result is right

- **External `syphon_probe` metrics on `THREE_TEST` (and `THREE_MAGIC_OUT`) under `fps_trustworthy = true`**: exact `1920x1080` pixels, upright correlation above `0.9`, sRGB color and ramp error within tolerance, frame interval p99 near `16.67 ms` with near-zero missed 60 Hz vsyncs over 60 s under an 8 ms+ post-processed GPU load, unchanged pacing while the control page and live preview are open, and zero frame drops or memory growth across a 10-minute stability run.
- **Non-mocked WebGPU capability and stress JSON** captured from inside `three-host`'s `WKWebView` proving `isWebGPUBackend === true` (or giving reproducible head-to-head WebGPU vs WebGL2 failure or timing numbers on this Mac), zero `uncapturederror` or `device.lost` events, and zero post-warmup compile stalls above 33 ms.
- **Automated replay conformance output**: every contract row that a scene declares moves Syphon pixels above the measured idle noise floor, and 100% of same-frame `1 -> 0` trigger pulses register.
- **Real adoption by both sibling sessions**: the Planet and Colossus scene sessions mount cleanly on `three/kit/` via `--scene PATH` without editing `three/host` or `three/kit/`.
- **All automated gates green**: `cargo test`, kit tests, control-page HTTP and UI integration tests (including `403`, `415`, `400`, `409`, holds, Takeover, beat simulator, and `Check all`), `make osc-sync`, `python3 magic/magicproj.py check`, `make test` (with all Robot rows intact), and `docs/port/gate0-host.json` reporting `pass: true` with `show.magic` restored once Magic is free.

## Rewritten prompt

# Session brief: three.js kit

Repo `bossi3dj`, branch `integration/presentable`, main checkout.

## Start from raw sources

Read `AGENTS.md`, `GLOSSARY.md`, issue #33 (body, decisions of 2026-12-02, last 3 comments), and `docs/port/gate0b-notes.md`. Before designing or changing anything, inspect the actual code and data:
- Host and native bridge: `three/host/src/{main.rs,osc.rs,syphon.rs,metrics.rs,cli.rs,scene.rs}`, `three/host/native/syphon_bridge.{h,m}`, `three/host/tauri.conf.json`, `three/host/build.rs`.
- Probe and prior traces: `three/tests/{syphon_probe.m,benchmark_paths.py,gate0b_measure.py}` and `docs/port/gate0b-paths*.json`.
- Installed three.js modules: `three/node_modules/three/package.json` (`./webgpu`, `./tsl`, post-processing nodes in `three@0.187.0`).
- Contract, Magic generator, and existing tests: `osc/contract.json`, `osc/contract.py`, `osc/tests/test_contract.py`, `osc/qlc_fixture.py`, `magic/synthwave_magic.py`, `magic/show_magic.py`, `magic/magicproj.py`, `tools/godot_page_test.py`, `tools/vj_status.py`, `blender/review/feature_check.py`.
- Raw OSC captures and sibling briefs: `docs/port/osc/` (`docs/port/osc/show__drowning.jsonl.gz` is a real-audio capture (song `drowning.mp3`, 287 s, 40 of 44 rows, continuous rows at 100 to 106 Hz); `record-2026-12-02-no-audio.log` belongs to an earlier discarded run and says nothing about it) and `docs/port/briefs/session-{planet,colossus}.md`.

## Ownership

You own `three/host`, `three/kit/` (new), the shared control page, `osc/contract.json`, `osc/CONTROLS.md` (`make osc-sync`), and the Magic generator (`magic/`, `magicproj.py`). Two scene sessions (Planet slot, Colossus slot) write only `three/scenes/<name>/` and send you change requests; you serve both. Define and document the scene-to-kit API early so both scene sessions can build against `--scene PATH` without editing `three/host` or `three/kit/`.

## Goals and acceptance criteria

### 1. Renderer: WebGPU (`WebGPURenderer` + TSL) inside `WKWebView`
- Build a probe and stress harness in `three/tests/` that runs inside `three-host`'s `WKWebView` on this Mac using `three/webgpu` and `three/tsl` (never mixing `three.module.js` with `three.webgpu.js`).
- Assert `renderer.backend.isWebGPUBackend === true` so three.js does not silently fall back to WebGL2. Dump `adapter.info`, `device.limits`, `device.features` (`rgba16float` HDR, `timestamp-query`), `uncapturederror`, and `device.lost` behavior.
- Warm pipelines with `compileAsync` and verify zero post-warmup compile stalls above 33 ms. Run a 10-minute stability test at 1080p under realistic TSL + HDR post load to check for `com.apple.WebKit.GPU` crashes, `device.lost`, or RSS/VRAM growth.
- Fall back to WebGL2 only with reproducible head-to-head JSON numbers from this Mac showing why WebGPU cannot meet the 60 fps / stability bar.

### 2. Syphon path: cut the 11 ms capture cost and prove 60 fps under load
- Today `gl.readPixels` plus Tauri binary IPC spends ~11 ms p50 of the 16.67 ms frame (with occasional 267 ms IPC stalls) and leaves only ~5.6 ms for rendering. Evaluate viable paths within `WKWebView`'s out-of-process GPU model (public macOS APIs do not expose WebKit's cross-process `MTLTexture`/`IOSurface` directly):
  1. Tuned `ScreenCaptureKit` zero-copy `IOSurface` (`queueDepth`, `minimumFrameInterval` against 120 Hz ProMotion, pixel format and sRGB color space, window visibility and focus behavior when switching to Magic or the control page).
  2. Pipelined async readback (`GPUBuffer` `copyTextureToBuffer` + `mapAsync` for WebGPU, or PBO + `fenceSync` for WebGL2) over a non-stalling local binary transport, optionally transferring internal-resolution frames for native Metal upscale if cheaper.
  3. Any proven native `IOSurface` or Metal path that works on this macOS build without private-API breakage.
- Benchmark every candidate against a calibrated GPU load harness (0, 4, 8, and 12 ms of render + post work per frame, not a trivial cube) and instrument per-stage timing (`CACurrentMediaTime` + Metal `GPUStartTime`/`GPUEndTime` + `timestamp-query`; use `xctrace` / Instruments if stalls remain).
- Verify exact `1920x1080` backing pixels, upright orientation (account for WebGPU top-down vs WebGL2 bottom-up coordinates), and sRGB color/ramp accuracy on a calibration chart captured through `syphon_probe`.
- Done: probe-side report on `THREE_TEST` (with `make status` `load_1m` and `fps_trustworthy` recorded) giving OSC-to-Syphon latency p50/p99, Syphon frame interval p50/p99, missed 60 Hz vsyncs over 60 s, and per-stage cost breakdown at 1080p under realistic GPU load.

### 3. Shared kit (`three/kit/`)
- **Frozen scene API**: one clean interface for `init`, `update(state, triggers, dt, time)`, `render`, `describe` (active rows and presets), and `dispose`, plus a deterministic clock and seed mode for reproducible testing. Keep the per-frame hot path free of heap allocations.
- **OSC intake and control mapping**: pull ordered per-frame messages from `osc_take`, sanitize invalid values (NaN/Inf/bounds), latch rising edges on triggers so same-frame `1 -> 0` pulses keep their peak strength, and implement source arbitration (`osc`, `page` hold, `default`, and `Takeover` expiry from `/vj/takeover`). Generate control definitions and wire-to-scene scaling directly from `osc/contract.json`.
- **Production post chain**: linear `rgba16float` HDR render target, mip-chain bloom with firefly clamp before tone mapping, AgX or ACES tone mapping, single sRGB output encoding, non-flickering AA, and internal resolution scaling (`0.5x` to `1.0x`) with hysteresis and pre-allocated targets that upscales cleanly to `1920x1080` at 60 fps without resize hitches.
- **Syphon out and frame-time capture**: wire the chosen Goal 2 path cleanly into the kit, and capture per-stage timings alongside external `syphon_probe` metrics and `make status`.
- **Replay and conformance tool** (in `three/tests/`): plays either `docs/port/osc/*.jsonl.gz` (report actual address coverage per trace) or a generated per-row sweep on test ports (`19201` / `THREE_TEST`). Measure an idle baseline noise floor first, then verify on real Syphon frames that every active scene row moves pixels above the noise floor and that same-frame trigger bursts register 100% of rising edges.
- Done: Node unit tests for contract codegen, trigger latching, Takeover precedence, and scaler hysteresis; stress scene passing replay conformance and 60 s frame pacing under `fps_trustworthy`.

### 4. OSC contract and Magic generator
- The scenes dictate the OSC rows now (everything open), structured as a shared core that every scene reads plus per-scene rows. Scenes own no music logic: Magic decides what the music means, and continuous controls stay `0..1` on the wire.
- Extend `osc/contract.json`, `osc/contract.py` (`make osc-sync`), `osc/tests/test_contract.py`, and the Magic generator (`magic/`, `magicproj.py`) so new three.js rows are data-driven rather than hardcoded, while keeping existing `blender`, `godot`, `qlc_fixture.py`, and all Robot rows (`direction: "to_magic"` on udp 9202, `/vj/clip`, `/vj/clip_frame`, `/vj/angle`, `/vj/live_layer`) intact.
- Update `osc/contract.json`, `osc/CONTROLS.md`, the Magic generator, and tests whenever a scene session sends a change request.
- Done: `make osc-sync`, `python3 magic/magicproj.py check` on generated `.magic` projects, and `make test` are green.

### 5. Shared control page
- Serve one shared control page from `three-host` on the scene page port (`9210` / `9211` in show use, `19211` in tests; bind `127.0.0.1` by default). Keep HTTP handling and live preview (rate-limited, downscaled async snapshots) off the render and Syphon critical path.
- Features: faders grouped from `osc/contract.json` (filtered to the active scene's rows plus shared core), presets, hold and release with visible `osc` / `page` / `default` provenance and Takeover countdown, beat simulator, live preview, and `Check all` (noise-floor-calibrated pixel check that restores defaults and holds on finish).
- UX and safety: design the new dark-booth performer UX with the Copilot worker; decouple 60 Hz OSC updates from a slider while the user drags it; enforce HTTP guards matching `tools/godot_page_test.py` (`403` on foreign `Host`, `415` on non-JSON POST, `400` on unknown address, `409` on concurrent `Check all`) and expose `/api/state` compatible with status checks.
- Done: automated HTTP and headless-browser integration test in `three/tests/` covering every endpoint, guard, simulator, and `Check all`, plus a `syphon_probe` 60 s pacing run proving that opening the page with live preview adds no missed vsyncs or p99 regression.

### 6. Gate 0 (b) against Magic
- Check `make status` and Syphon servers to confirm Magic is free (wait for the user to dismiss Magic's "Error!" window; never touch Magic UI or drive Magic with computer use).
- Run `python3 three/tests/gate0b_measure.py` and verify `docs/port/gate0-host.json` reports `pass: true` with upright luma correlation above `0.9`, valid `docs/port/gate0-magic-{white,black}.png`, OSC-to-Magic-Syphon latency and 60 s frame intervals recorded, and `show.magic` cleanly restored.

## Repo rules and worker workflow

- **Copilot worker**: use the Copilot worker (`gemini-4-neon`, `xhigh`, `long_context`) heavily for implementation and UX. Every worker brief must name its acceptance test, pass through `docs/port/briefs/metaprompt.md` first, use scoped `--allow-tool`, and run fresh. Review every diff before keeping it, and log credits per brief in a comment on issue #33.
- **Ports and Syphon isolation**: tests and probes use test ports (`19201`, `19211`) and `THREE_TEST`, and never bind show ports (`9201`, `9202`, `6454`) or publish show Syphon names (`CAM_OUT - Blender`, `COLOSSUS_OUT`, `ROBOT_LIVE`).
- **Shared GPU and measurement integrity**: run one live GPU app at a time. Record authoritative fps and latency verdicts only when `make status` reports `fps_trustworthy = true` and no other GPU app runs. Never drive Magic with computer use.
- **Durable evidence**: keep every script that produces a reported number in the repo (under `three/tests/`), never in a scratchpad. Send any visual checks only through `shot-reviewer` (numbers before images).
- **Git**: commit only your own files by path on `integration/presentable`; do not push.

