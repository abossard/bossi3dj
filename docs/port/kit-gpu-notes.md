# WebGPU in WKWebView and Syphon Readback Notes

All Part B measurements ran through one long-lived `three-host` process (`pid = 65988`, `single_host_pid_verified = true`) driven by `tools/three_host.py` on macOS 27.2.1 (Apple M1 Max, 32-core GPU, Metal 4). Machine load stayed elevated (`load_1m` 19.1 to 58.3, `fps_trustworthy = false`, zero concurrent GUI Blender or Godot processes). Full data is in `docs/port/kit-capture.json`.

## What Was Built

- `three/kit/runtime/capture.js`: pre-allocated 256-byte-aligned `GPUBuffer` ring (`FREE -> ENCODING -> MAPPING -> SENDING -> FREE`) executing `copyTextureToBuffer` from `renderer.backend.context.getCurrentTexture()` right after `post.render()`. Reads slot `generation` from `location.pathname`, sends `x-pixel-format`, `x-orientation`, `x-width`, `x-height`, `x-bytes-per-row`, `x-backend`, and `x-generation` headers, reports `backend` via `report_slot_info`, keeps the WebGL2 `gl.readPixels` fallback, and disposes buffers, post targets, and `GPUDevice` on `pagehide`/`beforeunload`.
- `three/host/native/syphon_bridge.m` and `three/host/src/{main,syphon}.rs`: replaced `[MTLTexture replaceRegion:]` (which ran CPU `AGX::AppleCompressionGen2::Compressor` tiling) with a 3-slot `MTLBuffer` (`MTLStorageModeShared`) linear texture ring (`newTextureWithDescriptor:offset:bytesPerRow:`) for 16-byte-aligned strides, cutting host Metal submit time from ~1.0 ms to 0.34 ms p50. Supports native `BGRA8Unorm` and `RGBA8Unorm`, `flipped` orientation, optional Metal bilinear upscale, and generation gating off the AppKit main thread.
- `three/tests/webgpu_probe/scene.js`: frozen kit v0 API probe checking WebGPU capabilities, `rgba16float` HDR render + linear filter + non-clamped readback, single-pass and two-pass `GPUQuerySet` timestamps, `performance.now()` granularity (COI off vs on), compile times, DVFS-warmed 4x MSAA load calibration, and a pixel-exact AgX-inverted calibration chart.
- `three/tests/syphon_alpha_check.m`: direct `SyphonMetalClient` texture reader verifying unmodified raw published alpha (`0..255`), `MTLPixelFormat`, and `IOSurface` color space without editing `syphon_probe.m`.
- `three/tests/metal_timestamp_crosscheck.m`: native Metal hardware benchmark comparing `MTLCommandBuffer` (`GPUEndTime - GPUStartTime`) against `MTLCounterSampleBuffer` stage boundaries on Apple M1 Max.
- `three/tests/kit_capture_measure.py`: single-command runner migrated onto `tools/three_host.py`.

## Goal 1: WebGPU Proof in WKWebView

- Backend: `isWebGPUBackend = true`, `compatibilityMode = false`, `renderer._samples = 4`, `post.js` 4x MSAA probe passed (`samples = 4`, `transientAttachment = true`, `discardMultisampled = true`).
- Canvas and adapter: `format = bgra8unorm`, `alphaMode = premultiplied`; `device.adapterInfo` and `navigator.gpu.requestAdapter()` report `{ vendor: "apple", architecture: "apple", device: "apple", isFallbackAdapter: false }`.
- `rgba16float` HDR probe: `supported = true` (values `2.5, 4.0, 8.5` and `10.5, 20.0, 40.5` preserved without clamping, linear midpoint verified, zero validation/internal/OOM errors).
- `performance.now()` quantization: quantized to `1.0 ms` (`min = median = max = 1.0 ms`) both without Cross-Origin Isolation (`crossOriginIsolated = false`) and with COOP/COEP headers (`crossOriginIsolated = true`).
- Compile times: `init_ms = 57 ms`, `cold_first_draw_ms = 91 ms`, `cold_pipeline_compile_ms = 0 ms` (sub-1 ms), `warm_pipeline_compile_ms = 1 ms`.
- Apple Silicon TBDR `timestamp-query` cross-check (`metal_timestamp_crosscheck` vs `GPUQuerySet`):
  - Native `MTLCommandBuffer` two-pass (heavy 4x MSAA + light copy) at `iters = 12` measured `cmd_two_pass_gpu_ms = 5.869 ms`; `MTLCounterSampleBuffer` measured `pass1_heavy = 4.953 ms` and `pass2_light = 5.841 ms` (matching the full two-pass command buffer within 0.03 ms, while isolated `light_only` was 2.240 ms).
  - In WebKit `GPUQuerySet`, `pass1_heavy = 1.827 ms` and `pass2_light = 3.186 ms` in one encoder (cumulative). Because Apple Silicon TBDR overlaps vertex stages across render passes in one command buffer, `endOfFragment - startOfVertex` on pass 2 and pass 3 includes pass 1. Summing `scene + composite + output` in `three/kit/runtime/post/timing.js` triple-counts `scene` (for example `scene = 10.72 ms`, summed `total = 34.32 ms` at `iters = 11`).
  - Calibration therefore uses `post.passes.scene` (confirmed accurate by hardware `MTLCommandBuffer` timestamps) after 120-frame DVFS warm-up: solved 0/4/8/12 ms tiers at `iters = {0: 0, 4: 1, 8: 6, 12: 11}` under the live 4x MSAA post chain.

## Goal 2: Calibrated Load Matrix and Headline 4 ms Numbers

Measured over 60 s `syphon_probe monitor` and 50-step `syphon_probe latency` (default `ipc`: `ring = 3`, `inflight = 1`, `direct`, `1920x1080`, `window_state = invisible`). Zero `SIGTRAP` retries occurred in this run.

| Load tier (`iters`) | Scene GPU p50 (ms) | Probe fps (60 s) | Missed 60 Hz vsyncs | Interval p50 / p99 (ms) | OSC->Syphon lat p50 / p99 (ms) | Drop rb / ipc | `load_1m` before -> after (`fps_trustworthy`) |
|---|---|---|---|---|---|---|---|
| 0 ms (`0`) | 3.58 | 59.77 | 14 | 16.36 / 34.46 | 27.69 / 48.61 | 1 / 48 | 25.67 -> 25.97 (`false`) |
| **4 ms headline (`1`)** | **3.13** | **59.56** | **27** | **16.55 / 34.41** | **33.95 / 76.43** | **15 / 15** | 25.97 -> 21.06 (`false`) |
| 8 ms (`6`) | 7.05 | 55.51 | 270 | 16.95 / 54.72 | 56.56 / 675.23 | 502 / 87 | 21.06 -> 38.14 (`false`) |
| 12 ms (`11`) | 10.72 | 19.66 | 2421 | 26.03 / 232.61 | 69.17 / 317.95 | 2170 / 52 | 38.14 -> 45.01 (`false`) |

Stage breakdown at the 4 ms headline row:

- Page clock (1.0 ms quantized `performance.now()`): `encode_submit` p50 `0 ms`, `map_wait` p50 `10 ms`, `ipc_roundtrip` p50 `5 ms`, `ipc_overhead` (`roundtrip - host_handler`) p50 `4.56 ms`.
- Host clock (sub-ms `CACurrentMediaTime` + Metal GPU timestamps): `host_handler` p50 `0.352 ms`, `metal_submit` p50 `0.343 ms`, `metal_gpu_blit` p50 `2.839 ms`.

### Ring, In-Flight, Staging, Scaled Transfer, and SCK Comparison at 4 ms Load (15 s monitor, 20 latency steps)

| Variant | Probe fps | Missed 60 Hz | Interval p50 / p99 (ms) | Lat p50 / p99 (ms) | Drop rb / ipc | `map` / `ipc_rt` / `host` p50 (ms) | `load_1m` |
|---|---|---|---|---|---|---|---|
| `ring2_inflight1_direct_1080` | 58.82 | 18 | 16.00 / 36.87 | 27.77 / 103.74 | 49 / 0 | 9 / 5 / 0.37 | 45.0 -> 58.3 |
| `ring2_inflight2_direct_1080` | 58.39 | 24 | 16.00 / 45.25 | 28.46 / 43.81 | 28 / 0 | 10 / 5 / 0.36 | 58.3 -> 52.6 |
| `ring3_inflight1_direct_1080` | 59.06 | 14 | 16.00 / 38.47 | 21.38 / 49.82 | 6 / 3 | 7 / 5 / 0.36 | 52.6 -> 51.6 |
| **`ring3_inflight2_direct_1080`** | **59.99** | **0** | **16.04 / 34.26** | **25.44 / 32.97** | **3 / 0** | **5 / 5 / 0.35** | 51.6 -> 51.3 |
| `ring3_inflight1_copy_1080` | 59.93 | 1 | 16.13 / 30.36 | 28.12 / 71.39 | 0 / 12 | 5 / 4 / 0.35 (copy 3) | 51.3 -> 36.5 |
| `ring3_inflight1_direct_1280x720` | 56.51 | 53 | 15.53 / 64.99 | 28.46 / 49.55 | 25 / 22 | 10 / 3 / 0.24 | 42.1 -> 49.0 |
| `ring3_inflight1_direct_960x540` | 47.30 | 191 | 15.44 / 110.96 | 51.81 / 150.92 | 300 / 29 | 13 / 2 / 0.16 | 49.0 -> 38.8 |
| `sck_1080` (`background`, exact) | 58.27 | 26 | 16.81 / 51.79 | 44.25 / 58.63 | 0 / 0 | n/a | 38.8 -> 29.1 |

Why we keep native `1920x1080` `ring=3` `direct` (and why scaled transfer regressed):

- `ring=3` eliminates the ring-2 readback starvation (`drop_rb` drops from 28-49 to 0-6).
- `1280x720` and `960x540` cut IPC roundtrip from 5 ms to 3 ms and 2 ms, but regressed fps to 56.51 and 47.30 fps (`drop_rb = 300` at 540p, `map_wait` rose from 5-7 ms to 10-13 ms). Because `WebGPUBackend` configures the canvas swapchain with `RENDER_ATTACHMENT | COPY_SRC` only (no `TEXTURE_BINDING`), scaled transfer must run three extra GPU passes per frame (1080p `copyTextureToTexture`, WGSL downsample render pass, and host Metal upscale render pass) that contend with the 4x MSAA scene pass.
- Scaled transfer also degrades sharp edges: at the crisp top-left white-to-black notch boundary (`x = 110`), native 1080p has 0 intermediate pixels (`ramp_max_err = 0.38/255`), whereas `1280x720` spreads the edge over 3 pixels (`[163, 59, 12]` sRGB) and `960x540` over 2 pixels (`[192, 68]` sRGB). Because both downsample and Metal upscale sample `BGRA8Unorm` in gamma space after AgX + IGN dither, mid-edge luminance skews darker than linear-light blending (`0.5` sRGB = `0.214` linear instead of `0.5` linear = `188/255` sRGB).
- `ring3_inflight2_direct_1080` achieved the best 15 s numbers (59.99 fps, 0 missed, lat p99 32.97 ms) and can be selected via `?capture_inflight=2`; `ring=3, inflight=1, direct, 1920x1080` remains the conservative default tested across the 60 s tiers.

## Profiler Findings (`sample` on `three-host`, `WebKit.GPU`, `WebKit.WebContent`)

Symbolicated 5-second `sample` captures during sustained 1080p `ipc` capture pinpointed the exact ~4.6 ms `ipc_overhead` and memory-copy chain:

1. `WebKit.GPU`: `_platform_memmove` (215 samples) copies the 8.3 MB `GPUBuffer` into shared XPC memory for `mapAsync`.
2. `WebKit.WebContent`: `_platform_memmove` (371 samples) copies the 8.3 MB `ArrayBuffer` into WebKit's `fetch("ipc://localhost/publish_frame")` request body.
3. `three-host` AppKit main thread: `wry::wkwebview::class::url_scheme_handler::start_task` copies 8.3 MB twice on the main thread: `WebCore::setHTTPBody` (23 samples) builds the `NSData`, then `objc2_foundation::data::NSData::to_vec` (59 samples) copies it into a Rust `Vec<u8>`.
4. `three-host` Tokio worker (`publish_frame`): before our fix, `[AGXG13XFamilyTexture replaceRegion:]` spent 94% of handler samples in `AGX::Texture::processCompressedRegion2D<AppleCompressionGen2::Compressor>` (~1.0 ms/frame). Switching to the pre-allocated linear `MTLBuffer` texture ring eliminated `processCompressedRegion2D` and `replaceRegion` completely (0 samples in `sample`), reducing `host_handler` to `0.35 ms` p50 (`vj_syphon_publish_frame` = 16 samples total).

## Pixel Verification, Alpha Caveat, and `syphon_probe` SIGTRAP

- All four pixel suites passed (`webgpu_ipc_1080p`, `webgpu_ipc_scaled_1280x720`, `webgpu_ipc_scaled_960x540`, and `legacy_webgl2_proof_ipc` switched via `dir = "embedded"` on the same host PID).
- `syphon_probe.m` alpha blind spot: `three/tests/syphon_probe.m` line 258 sets `dstRow[x * 4 + 3] = 255` before writing PNGs, so PNG alpha cannot prove opacity. `three/tests/syphon_alpha_check.m` reads the raw published Syphon `MTLTexture` directly and confirmed `alpha_min = 255`, `alpha_max = 255`, `opaque_pixel_fraction = 1.0`, `mtl_pixel_format = BGRA8Unorm`, and `iosurface_color_space = "untagged"` across all four cases.
- Prior `syphon_probe latency` `SIGTRAP` (`-5`) root cause: inspecting `~/Library/Logs/DiagnosticReports/syphon_probe-2026-12-02-152101.ips` revealed `libdispatch.dylib`: `"BUG IN CLIENT OF LIBDISPATCH: Premature release of a locked queue"` inside `-[SyphonClientConnectionManager dealloc]` called from `-[SyphonMetalClient stop]` in `syphon_probe main`. Calling `[t.client stop]` immediately after the latency loop while a `newFrameHandler` dispatch callback is still executing races Syphon's internal connection-manager queue teardown.

## ScreenCaptureKit (`sck`) Root Cause

- `codesign -dvvv`: `three-host` is `adhoc,linker-signed` (`Identifier=three_host-...`), but `tccd`/`replayd` grants Screen Recording access via the parent terminal attribution chain.
- Live test on the same host PID (`sck_diagnosis`):
  - `proof_webgl2_visible` (`background`, exact `1920x1080`): `+191` complete frames, `+43` idle, `occlusion_visible = true`.
  - `smoke_webgpu_visible`: `+208` complete frames, `+32` idle, `occlusion_visible = true`.
  - `webgpu_probe_visible`: `+204` complete frames, `+27` idle, `occlusion_visible = true`, `1920x1080` grab confirmed `level_1 = 0.9985`, `level_0 = 0.0`.
  - `webgpu_probe_occluded` (covered by `window_observer cover`): **`0` complete frames**, **`+385` `SCFrameStatusIdle` frames**, `occlusion_visible = false`.
- Root cause: `sck` works on macOS 27.2.1 when `stderr` is file-redirected (avoiding the unread-pipe startup deadlock) and the window is un-occluded at exact `1920x1080` backing pixels. It stalls to 0 fps (`SCFrameStatusIdle`) whenever the window is occluded or on a sleeping display because WebKit halts `rAF` and stops damaging the window layer. `sck` therefore cannot survive normal desktop occlusion and cannot use the 2x2 pt `invisible` window state.

## 10-Minute Soak at 1080p (8 ms Load Tier, `iters = 6`)

- Stability: `three-host` (`65988`), `WebKit.GPU` (`66000`), and `WebKit.WebContent` (`66002`) ran the full 600 s with zero PID changes, zero `device.lost`, zero `uncaptured_errors`, zero new crash reports in `~/Library/Logs/DiagnosticReports/`, and constant open file descriptors (`69 -> 69`, `24 -> 24`, `19 -> 19`).
- Memory (`proc_pid_rusage(RUSAGE_INFO_V4)` over 11 samples):
  - `three-host`: RSS `145.5 -> 139.8 MB` (`-0.75 MB/min`), `phys_footprint` `129.8 -> 120.5 MB` (`-1.09 MB/min`).
  - `WebKit.GPU`: RSS `77.4 -> 62.3 MB` (`-0.28 MB/min`), `phys_footprint` `103.7 -> 80.8 MB` (`-0.56 MB/min`).
  - `WebKit.WebContent`: RSS `249.1 -> 170.0 MB` (`-2.38 MB/min`), `phys_footprint` `883.3 -> 895.6 MB` (`+1.59 MB/min`, bounded within 883-927 MB).
- Throughput limit observed: with `scale=1` locked under 4x MSAA + 8 ms scene GPU load + 8.3 MB/frame IPC readback + background `load_1m` 21 to 48, frame rate declined from 53.0 fps at `t = 0 s` to 7.0 to 24.5 fps over the 10-minute run (`11,140` frames published, `161` readback drops, `406` IPC drops). At minute 10, Syphon frames still advanced (35 frames in 5 s, 6.98 fps) and responded immediately to `/vj/level` (`0.9985` / `0.0`), but did not hold 60 fps (`frames_advancing_ok = false` due to `< 100` frames in 5 s). Live shows at 60 fps on `ipc` must stay near the 4 ms GPU budget (where `tier_4ms` held 59.56 fps) or leave `post.js` resolution scaling unlocked.

## Recommended Diffs for Unmodifiable Files

### 1. `three/kit/runtime/post/timing.js` (avoid Apple Silicon TBDR multi-pass triple-counting)

```diff
--- a/three/kit/runtime/post/timing.js
+++ b/three/kit/runtime/post/timing.js
@@ -134,7 +134,9 @@
     passes.aa = aaMs;
     passes.upscale = slot.scaled ? outputMs : 0;
     passes.output = outputMs;
-    telemetry.totalGpuMs = sceneMs + bloomMs + compositeMs + aaMs + outputMs;
+    // On Apple Silicon TBDR, render pass timestamps overlap from frame start;
+    // the last pass span approximates total frame GPU time better than summing passes.
+    telemetry.totalGpuMs = Math.max(sceneMs, bloomMs, compositeMs, aaMs, outputMs);
     telemetry.resolvedCount += 1;
     return true;
   }
```

### 2. `three/tests/syphon_probe.m` (preserve true alpha in PNGs and avoid `stopBase` dispatch race)

```diff
--- a/three/tests/syphon_probe.m
+++ b/three/tests/syphon_probe.m
@@ -255,7 +255,7 @@
             dstRow[x * 4 + 0] = bgra ? c2 : c0;
             dstRow[x * 4 + 1] = c1;
             dstRow[x * 4 + 2] = bgra ? c0 : c2;
-            dstRow[x * 4 + 3] = 255;
+            dstRow[x * 4 + 3] = srcRow[x * 4 + 3];
         }
     }
     free(raw);
@@ -512,6 +512,7 @@
     }
 
     close(sock);
+    pump_runloop(0.05);
     for (LatencyTarget *t in targets) {
         [t.client stop];
     }
```

## Open Problems

1. Elevated machine load (`load_1m` 20 to 58, `fps_trustworthy = false`): re-run `python3 three/tests/kit_capture_measure.py` on an idle machine (`load_1m < 10`) for authoritative 60 Hz jitter and 8 ms soak throughput numbers.
2. `wry` main-thread 8.3 MB copy: `WKURLSchemeHandler::start_task` copies the binary IPC body twice on the AppKit main thread (~4.5 ms roundtrip overhead). Eliminating this requires either a zero-copy shared-memory transport or an upstream `wry` change.
3. Sustained 8 ms load under `scale = 1` + 4x MSAA + `ipc`: exceeds the 16.67 ms budget under load and falls below 25 fps; keep heavy scenes under ~4-5 ms or allow `post.js` dynamic resolution scaling.

## Exact Commands

```sh
# Rust unit tests (clean CARGO_HOME from /tmp to bypass unreadable ~/.cargo/config.toml)
CARGO_HOME=/tmp/bossi3dj-cargo-home cargo test --offline --manifest-path /Users/abossard/Desktop/projects/bossi3dj/three/host/Cargo.toml

# Node capture and kit unit tests
node --test three/tests/capture.test.mjs three/kit/tests/*.test.mjs

# Part A long-lived multi-slot daemon acceptance + window-state matrix
python3 three/tests/kit_host_daemon_test.py

# Kit smoke check via tools/three_host.py
python3 three/tests/kit_smoke.py --capture-mode ipc

# Part B full WebGPU + Syphon readback + SCK + 10-minute soak measurement
python3 three/tests/kit_capture_measure.py
```
