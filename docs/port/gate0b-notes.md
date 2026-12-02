# Gate 0 (b) Notes: three.js in a Tauri 2 Host (OSC in, Syphon out)

## What was built

- `three/host/`: Tauri 2 Rust host (`three-host`) linking `Syphon.framework` (copied from `godot/colossus/addons/godot-syphon/bin/` with `Syphon.framework.LICENSE` beside it in `three/host/frameworks/`).
  - CLI (`src/cli.rs`): `--osc-port` (default `9201`), `--syphon-name` (required, no default), `--size` (default `1920x1080`), `--capture-mode ipc|sck` (default `ipc`), `--scene PATH` (serves an external scene directory over `tauri://localhost` via `tauri::Context::set_assets`, default embedded proof scene), plus optional `--stats-out`, `--frame-log`, `--duration-s`.
  - Scene loader (`src/scene.rs`): `DirAssets` implements `tauri::Assets` for `--scene PATH`, validating that the directory contains `index.html` and rejecting path traversal (`..`). Real scenes load without rebuilding the host.
  - OSC (`src/osc.rs`): binds `127.0.0.1:<port>` on a dedicated UDP thread, parses OSC 1.0 messages and recursive bundles (`f`, `i`, `T`, `F`). Any unknown or unsupported type tag drops the whole message without shifting arguments (logged once per address), while keeping valid sibling messages in bundles. Valid messages are appended in arrival order to a bounded FIFO queue (`OscQueue`, 4096 messages); when full, the oldest message is dropped and counted in host metrics (`osc_queue_dropped`). Messages arriving before the page starts pulling stay buffered (bounded, oldest dropped) and are returned on the first `osc_take` call. There is no `window.eval` push and no flush timer.
  - Native Metal/Syphon + ScreenCaptureKit bridge (`native/syphon_bridge.h`, `native/syphon_bridge.m`, `src/syphon.rs`): compiled via `clang -ObjC -fobjc-arc` in `build.rs`. Selects a display that fits `--size` pixels, sizes the borderless shadowless `NSWindow` to `width / scale` x `height / scale`, verifies `convertRectToBacking` matches `--size` pixels exactly (exits non-zero instead of silently upscaling on a too-small 1x display), logs display/scale/backing/capture geometry at startup, disables App Nap, attributes each Metal command buffer's `gpu_ms` completion time to its exact `frame_id`, exits non-zero on missing Screen Recording permission (`CGPreflightScreenCaptureAccess`) or SCK start failure, restarts `didStopWithError` up to 5 times with logging, and on shutdown stops SCK, drains `captureQueue`, waits for all in-flight Metal completion handlers, clears ObjC callbacks, stops `SyphonMetalServer`, and only then frees the Rust callback context.
  - Syphon orientation verified against `Syphon.framework` and `libgodot-syphon`: Syphon's shared IOSurface follows OpenGL bottom-up convention. WebGL2 `gl.readPixels` bottom-up bytes publish upright with `flipped: NO`; ScreenCaptureKit top-down Metal IOSurfaces publish upright with `flipped: YES` (`scalesToFit = NO`, `SCCaptureResolutionBest`, `contentScale = 1.000`).
- `three/scenes/proof/`: minimal three.js (`0.187.0`) WebGL2 scene (`index.html`, `main.js`, `build.mjs`, zero bundler dependencies). At the top of each `requestAnimationFrame`, the page pulls all queued OSC messages via one Tauri command (`osc_take`), applies them in arrival order, and exposes the ordered per-frame list to scene code (`oscMessages` in `updateScene` and `window.__vjFrameOsc`) so multi-edge trigger pulses (for example 1 then 0 on `/vj/shock`, `/vj/meteor`, or `/vj/hit`) keep their rising edge. The proof scene keeps using the last `/vj/level` (`0..1`) to set the full-frame sRGB background from black to white; a six-color lit cube spins in the upper-right so motion, contrast on both white and black, and upright orientation are directly measurable while keeping the center 64x64/128x128 patch pure background.
- `three/tests/`:
  - `syphon_probe.m`: native Objective-C `SyphonMetalClient` probe (`list`, `grab`, `grab_pair`, `latency`, `monitor`), auto-compiled into `three/tests/dist/syphon_probe`. `monitor` counts probe-side missed vsyncs (`round(elapsed / refresh_interval) - frames_received` at 60 Hz refresh interval). `grab` and `grab_pair` emit 16x9 top-down luma grids for host-vs-Magic correlation.
  - `make_magic_project.py`: generates `three/tests/magic/three_test.magic` using `magic/magicproj.py` (`SyphonClient` `"THREE_TEST - three-host"` -> Magic output, 1920x1080@60, Syphon output `"THREE_MAGIC_OUT"`).
  - `benchmark_paths.py`: like-for-like 1080p host-only benchmark (50-step latency + 60 s frame interval via probe on `THREE_TEST`) for `ipc` and `sck`.
  - `gate0b_measure.py`: single acceptance runner writing `docs/port/gate0-host.json` and `docs/port/gate0-magic-{white,black}.png`. Rebuilds proof page and host binary whenever sources under `three/host/src`, `three/host/native`, or `three/scenes/proof` are newer than the build output; times out `wait_for_record_log` after 20 minutes; selects Magic's Syphon server by name from `three_test.magic` (`THREE_MAGIC_OUT`); verifies Magic shows the host via 16x9 luma grid correlation (`corr_upright > 0.9` and `corr_upright > corr_flipped`, matching `tools/magic_show_proof.py`).

## Dependencies checked on official registries

- npm (`registry.npmjs.org`): `three` `0.187.0` (MIT), `@tauri-apps/cli` `2.12.6` (Apache-2.0 OR MIT, latest stable 2.x; `latest` tag points to `3.0.0-alpha.6`).
- crates.io (`crates.io/api/v1/crates`): `tauri` `2.13.0`, `tauri-build` `2.8.0`, `rosc` `0.11.4`, `serde` `1.0.229`, `serde_json` `1.0.154`.

## Frame extraction comparison at 1920x1080 (like-for-like, probe on `THREE_TEST`)

Measured on 2026-12-02 UTC on arm64 macOS 27.2.1 (`Built-in Retina Display`, 3456x2234@120 Hz, scale 2.00, window 960x540 pt, backing store 1920x1080 px, `THREE_TEST - three-host`). Both paths ran 50-step `/vj/level` latency (300 to 700 ms random gaps) and 60 s continuous monitoring from `syphon_probe` on `THREE_TEST`, in both orders to rule out order bias. `load_1m` stayed elevated (`fps_trustworthy = false`).

### Matched-load run (reversed order: `sck` at `load_1m` 29.8->29.7, then `ipc` at 30.0->29.2; saved in `docs/port/gate0b-paths-60s-{sck,ipc}.json`)

| Metric (1920x1080, probe on `THREE_TEST`) | Path 1: WebGL2 `readPixels` + binary IPC (`ipc`) | Path 2: ScreenCaptureKit IOSurface (`sck`) |
|---|---|---|
| **OSC -> `THREE_TEST` latency p50 / p99 (50 steps)** | **24.63 ms / 46.71 ms** (max 50.90 ms, 0 missed) | 35.60 ms / 57.51 ms (max 58.00 ms, 0 missed) |
| **Host Syphon frame interval p50 / p99 (60 s, probe)** | **16.69 ms / 21.52 ms** (max 65.39 ms) | 17.05 ms / 28.01 ms (max 55.98 ms) |
| **Probe fps / missed vsyncs (60 s @ 60 Hz)** | **59.90 fps / 6 dropped** (3596 of 3602) | 59.71 fps / 17 dropped (3585 of 3602) |
| *Secondary: in-process publish cost p50 / p99* | 11.00 ms / 16.00 ms (`readPixels` 6.0 ms, Metal 0.95 ms) | 0.23 ms / 1.19 ms (omits WindowServer composition + SCK capture) |
| *Secondary: per-frame Metal GPU cost p50 / p99* | 0.12 ms / 0.91 ms | 0.11 ms / 0.80 ms |

### Forward-order run (`ipc` at `load_1m` 18.8->20.9, then `sck` at 20.9->34.8)

| Metric (1920x1080, probe on `THREE_TEST`) | Path 1: `ipc` | Path 2: `sck` |
|---|---|---|
| **OSC -> `THREE_TEST` latency p50 / p99 (50 steps)** | **25.34 ms / 47.40 ms** (max 50.79 ms, 0 missed) | 34.96 ms / 59.33 ms (max 65.55 ms, 0 missed) |
| **Host Syphon frame interval p50 / p99 (60 s, probe)** | **16.71 ms / 21.39 ms** (max 46.58 ms) | 17.04 ms / 46.60 ms (max 1098.11 ms) |
| **Probe fps / missed vsyncs (60 s @ 60 Hz)** | **59.95 fps / 3 dropped** (3599 of 3602) | 47.59 fps / 745 dropped (2857 of 3602) |
| *Secondary: in-process publish cost p50 / p99* | 11.00 ms / 14.78 ms | 0.21 ms / 1.05 ms (omits WindowServer composition + SCK capture) |
| *Secondary: per-frame Metal GPU cost p50 / p99* | 0.12 ms / 0.73 ms | 0.11 ms / 0.77 ms |

### Choice: WebGL2 `readPixels` + binary IPC (`ipc`) as default

- **Why the choice changed after review**: the initial 15 s comparison picked `sck` based on in-process `publish_cost_ms` (0.21 ms vs 11.00 ms). That was not like-for-like because `sck`'s `publish_cost_ms` only times wrapping an already-captured `IOSurface` into Metal and blitting to Syphon, omitting WindowServer composition and ScreenCaptureKit capture time.
- **On like-for-like probe-side metrics over 60 s and 50 steps, `ipc` wins on every number in both run orders**:
  - Lower 60 s Syphon frame interval p99: **21.39 to 21.52 ms** (`ipc`) vs **28.01 to 46.60 ms** (`sck`).
  - Lower 50-step OSC-to-Syphon latency: **p50 24.63 to 25.34 ms, p99 46.71 to 47.40 ms** (`ipc`) vs **p50 34.96 to 35.60 ms, p99 57.51 to 59.33 ms** (`sck`), roughly 10 ms lower end-to-end because it skips the WindowServer composition + SCK capture hop.
  - Fewer probe-side missed vsyncs at 60 Hz: **3 to 6 dropped** (`ipc`, 59.90 to 59.95 fps) vs **17 to 745 dropped** (`sck`, 47.59 to 59.71 fps, with a 1098 ms stall during the load-35 run).
  - Needs no Screen Recording TCC permission.
- **Caveat for heavy future scenes**: `ipc` spends 11.0 ms p50 (6.0 ms synchronous `gl.readPixels`, ~4 ms 8.3 MB IPC transfer, 0.95 ms Metal upload) inside the 16.67 ms 60 fps frame budget, leaving ~5.6 ms for three.js rendering before frame pacing slips. `--capture-mode sck` remains built in so heavier ported scenes can switch to zero-copy IOSurface capture if scene render time exceeds ~5 ms.

### Pull-model OSC run (`ipc`, 50 steps + 60 s, `docs/port/gate0b-paths.json`)

Measured on 2026-12-02 after switching OSC delivery from the 16.67 ms flush-timer `window.eval` batcher to per-frame `osc_take` pull over a 4096-message FIFO queue (`load_1m` 23.9->26.6, `fps_trustworthy = false`, `THREE_TEST - three-host`).

| Metric (1920x1080, probe on `THREE_TEST`) | Pull-model `ipc` (`docs/port/gate0b-paths.json`) | Prior batched-eval `ipc` (`docs/port/gate0b-paths-60s-ipc.json`) |
|---|---|---|
| **OSC -> `THREE_TEST` latency p50 / p95 / p99 (50 steps)** | **21.65 ms / 31.14 ms / 64.52 ms** (max 94.48 ms, mean 22.99 ms, 0 missed) | 24.63 ms / 41.03 ms / 46.71 ms (max 50.90 ms, mean 25.07 ms, 0 missed) |
| **Host Syphon frame interval p50 / p95 / p99 (60 s, probe)** | **16.57 ms / 20.09 ms / 24.64 ms** (max 273.82 ms) | 16.69 ms / 20.07 ms / 21.52 ms (max 65.39 ms) |
| **Probe fps / missed vsyncs (60 s @ 60 Hz)** | **59.32 fps / 41 dropped** (3560 of 3601) | 59.90 fps / 6 dropped (3596 of 3602) |
| *Secondary: in-process publish cost p50 / p99 (60 s window)* | 11.00 ms / 15.00 ms (max 267.00 ms; `readPixels` p50 6.0 ms, Metal p50 0.98 ms) | 11.00 ms / 16.00 ms (max 62.00 ms; `readPixels` p50 6.0 ms, Metal p50 0.95 ms) |
| *Secondary: per-frame Metal GPU cost p50 / p99 (60 s window)* | 0.12 ms / 0.59 ms | 0.12 ms / 0.91 ms |
| *Host OSC metrics (full run)* | 2717 packets, 2717 messages, 0 decode drops, 0 queue drops, 5292 `osc_take` calls | 2676 packets, 2676 messages, 0 decode drops, 2635 eval batches |

- Removing the 16.67 ms flush timer lowered median OSC-to-Syphon latency by ~3 ms (24.63->21.65 ms) and p95 by ~10 ms (41.03->31.14 ms), even while Magic's `robot_rec19201.magic` kept sending ~30 Hz background OSC traffic to UDP 19201.
- The single high latency tail step (max 94.48 ms, lifting p99 to 64.52 ms) and the 273.82 ms frame-interval spike (matching a 267 ms IPC `publish_frame` stall, while `ipc_read_ms` max stayed 14.0 ms and `ipc_metal_ms` max stayed 3.62 ms) occurred under heavy machine load (`load_1m` 23.9->26.6, `fps_trustworthy = false`).

### What numbers changed after the OSC pull-model fix

- **OSC-to-Syphon latency (`ipc`, 50 steps)**: p50 moved from 24.63-25.34 ms to **21.65 ms**, p95 from 40.87-41.03 ms to **31.14 ms**, p99 from 46.71-47.40 ms to **64.52 ms** (one load-25 outlier at 94.48 ms).
- **Host Syphon frame interval (`ipc`, 60 s, probe)**: p50 moved from 16.69-16.71 ms to **16.57 ms**, p99 from 21.39-21.52 ms to **24.64 ms** (max 273.82 ms; 41 missed vsyncs vs 3-6 prior, under load 24-27).
- **Host OSC metrics**: replaced `osc_eval_batches` with `osc_take_calls` (5292) and added `osc_queue_dropped` (0) for the 4096-message FIFO queue.
- **Saved run JSONs**: `docs/port/gate0b-paths.json` now holds the new 50-step / 60 s `ipc` run (replacing the old 15 s file); `docs/port/gate0b-paths-60s-ipc.json` and `docs/port/gate0b-paths-60s-sck.json` preserve the prior matched-load 60 s `ipc` and `sck` runs from `three/tests/dist/benchmark_paths_60s_rev.json`.

### Prior review-fix changes (for reference)

- **Frame-path benchmark length & scope**: upgraded from 10-step / 15 s runs judged on in-process publish cost to 50-step / 60 s probe-side runs on `THREE_TEST` in both orders.
- **Default path**: changed from `sck` to `ipc` based on probe-side p99 (`21.52 ms` vs `28.01 ms` frame interval; `46.71 ms` vs `57.51 ms` latency).
- **Dropped frames**: replaced host `rAF - SCK` count (which reported 42 in the prior 60 s SCK run) with probe-side missed vsyncs at 60 Hz (`3 to 6` for `ipc`, `17` for `sck` at load 30, `745` for `sck` when load spiked to 35).
- **`sck` 50-step latency**: moved from 28.66 ms p50 / 43.59 ms p99 (unbatched per-packet `window.eval`) to 34.96 to 35.60 ms p50 / 57.51 to 59.33 ms p99 (1-per-frame batched `window.eval`, while Magic's `robot_rec19201.magic` was also emitting ~35 Hz unrelated packets on UDP 19201 that kept the 16.67 ms OSC batch window active). `ipc` under the exact same batched eval + UDP 19201 traffic measured 24.63 to 25.34 ms p50 / 46.71 to 47.40 ms p99.
- **`gpu_cost_ms`**: now attributed to each frame's exact `frame_id` in both `ipc` (p50 0.12 ms, p99 0.73 to 0.91 ms) and `sck` (p50 0.11 ms, p99 0.77 to 0.80 ms) instead of reading the previous frame's `lastGpuMs`.

## Previous Magic acceptance run (`docs/port/gate0-host.json`, not re-run)

Magic remains blocked by the pre-existing modal `Warning...` dialog on `robot_rec19201.magic`, so `gate0b_measure.py` was not re-run against Magic in this pass. The previous `docs/port/gate0-host.json` remains on disk (`pass: false` because Magic could not load `three_test.magic` or restore `show.magic`). `three/tests/magic/three_test.magic` has been regenerated with named Syphon output `THREE_MAGIC_OUT` and passed `magicproj.py check` (`0 errors, 0 warnings`).

## Known limits

1. **WebKit throttles `requestAnimationFrame` when the host window is occluded or minimised (both paths)**: in `ipc` mode `rAF` drives OSC pulls, rendering, `readPixels`, and Syphon publishing; in `sck` mode `rAF` drives the WebGL updates that ScreenCaptureKit captures. Keep the host window visible and un-occluded during live output.
2. **Absolute checkout rpath in `three/host/build.rs`**: `three/host/build.rs` links with `-Wl,-rpath,<CARGO_MANIFEST_DIR>/frameworks` (absolute to this checkout) in addition to `@executable_path/../Frameworks`. Running the standalone binary from another machine or a moved checkout without placing `Syphon.framework` at `../Frameworks` fails at dyld load time until rebuilt or bundled.
3. **Missing file under `--scene` falls back to `index.html`**: `DirAssets::get` returns `None` when a file under `--scene` does not exist, and Tauri's asset protocol falls back to `index.html` instead of returning HTTP 404.

## Open problems

1. **Magic modal `Warning...` dialog**: must be dismissed manually in Magic (rules forbid touching Magic UI, AppleScript/key presses on Magic, or stopping Magic). Once dismissed, rerun `python3 three/tests/gate0b_measure.py` to complete the Magic latency, luma-correlation pixel check, and `show.magic` restore verification.
2. **Machine load (`fps_trustworthy: false`)**: `load_1m` was 18.8 to 38.9 during measurements (other background work and Magic running `robot_rec19201.magic`). Re-measure on an idle machine for authoritative fps/jitter numbers.
3. **Render budget under `ipc` mode**: `ipc` uses 11.0 ms p50 at 1080p; scenes that take more than ~5 ms to render will either drop below 60 fps in `ipc` mode or need `--capture-mode sck` (or async WebGL2 PBO readback in a future optimization).
4. **Unexpected OSC traffic on UDP 19201**: while `robot_rec19201.magic` stays open in Magic, it sends `/vj/clip`, `/vj/clip_frame`, and `/vj/angle` to `127.0.0.1:19201` (~30-35 Hz). The pull model removes the timer latency that this traffic previously triggered, though those packets still appear in `osc_packets` / `osc_messages` until Magic loads `three_test.magic`.

## Exact commands

```sh
# Install JS deps (three + @tauri-apps/cli) and build proof scene
npm --prefix three install
npm --prefix three run build:proof

# Run Rust unit tests (14 tests) and build release host binary
cargo test --manifest-path three/host/Cargo.toml
cargo build --release --manifest-path three/host/Cargo.toml

# Run host standalone (default ipc mode, test port/name; optional --scene PATH)
three/host/target/release/three-host --osc-port 19201 --syphon-name THREE_TEST --size 1920x1080
three/host/target/release/three-host --osc-port 19201 --syphon-name THREE_TEST --scene three/scenes/proof/dist

# Host-only ipc benchmark (50 steps + 60 s -> docs/port/gate0b-paths.json)
python3 three/tests/benchmark_paths.py --modes ipc --steps 50 --seconds 60 --out docs/port/gate0b-paths.json

# Host-only like-for-like benchmark (50 steps + 60 s for ipc and sck)
python3 three/tests/benchmark_paths.py --steps 50 --seconds 60

# Generate and check Magic test project
python3 three/tests/make_magic_project.py
python3 magic/magicproj.py check three/tests/magic/three_test.magic

# Run full Gate 0 (b) acceptance check (once Magic dialog is dismissed)
python3 three/tests/gate0b_measure.py
```
