# Kit Post Chain and Internal Resolution Scaling (Goal 3, Render Part)

Production post-processing chain for `three/kit` (`three@0.187.0` WebGPU/TSL), targeting 1920x1080 at 60 fps on Apple Silicon TBDR with explicit GPU headroom reserved for Syphon readback and Magic compositing.

## Pass Graph

```mermaid
flowchart LR
  S["1. Scene Pass<br/>Pre-allocated Pool (0.5..1.0)<br/>rgba16float + depth, 0x MSAA"] --> B["2. Jimenez Mip Bloom (if strength > 0)<br/>5x 13-tap Down (Karis mip 0)<br/>4x 9-tap Tent Up (energy-conserving)"]
  S --> C["3. Composite + Tonemap<br/>1920x1080 rgba16float<br/>Bilinear + Sanitize + Grade + Bloom + AgX + sRGB + Luma.a"]
  B --> C
  C --> O["4. FXAA 3.11 + Dither Output<br/>1920x1080 Swapchain Canvas<br/>Luma-alpha FXAA + Black-Safe IGN Dither + Alpha=1"]
```

- **Zero-allocation internal resolution scaling (`three/kit/runtime/post/scaler.js`):** pre-allocates a 5-slot `rgba16float` scene `RenderTarget` pool for `[0.5, 0.625, 0.75, 0.875, 1.0]` (`960x540`, `1200x676`, `1440x810`, `1680x946`, `1920x1080`, all even dimensions). All slots share identical `(count, format, type, samples, depthBuffer)` attachment keys in `WebGPUBackend`, so switching slots reuses the exact same `RenderContext`, `GPURenderPipeline`, and `GPUShaderModule` with zero `createTexture`, `createBuffer`, `createRenderPipeline`, `createRenderPipelineAsync`, or `createShaderModule` calls. Unlike dynamic viewport/scissor DRS inside one full-size target, exact-sized pool targets keep `screenUV`, `screenSize`, `scene.background`, and raymarch shaders accurate at every scale and skip clearing unused TBDR tiles.
- **Scale lock:** `?still=1`, `?fixed=1`, or explicit `?scale=<f>` locks scale at init (default `1.0`, clamped `[0.5, 1.0]`, allocating only that single slot).
- **Delayed-feedback scale controller:** symmetric EMA (`alpha = 0.22`, zero noise-rectification bias), asymmetric confirmation streaks (4 frames to drop, 24 frames to recover), hysteresis deadband (`>= 2.6 ms` or `35%` of budget), lag blackout (`3` frames after each transition to discard in-flight 2-frame timestamp readings and prevent double-drop overshoot), and cooldowns (`6` drop / `30` recover). Default GPU budget is `8.0 ms` (leaving `>= 8.67 ms` of the `16.67 ms` frame for readback and Magic); falls back to frame interval (`17.5 ms` nominal, drop `> 19.0 ms`, recover `< 17.2 ms`) when `timestamp-query` is unavailable.
- **Short-circuit bloom:** when `settings.bloom.strength <= 0`, all 9 bloom passes are skipped (`0.00 ms` GPU) and the composite pass skips sampling the bloom texture.
- **Single AgX + sRGB + black-floor-safe dither:** the final `QuadMesh` disables `renderer.toneMapping` and sets `renderer.outputColorSpace = THREE.ColorManagement.workingColorSpace` around its draw, preventing Three.js from inserting a hidden `frameBufferTarget` pass (`needsFrameBufferTarget === false`). `interleavedGradientNoise` (`+-0.5/255`) runs after FXAA right before 8-bit quantization and leaves exact `0.0` channels untouched so `(0, 0, 0)` stays exact `(0, 0, 0, 255)` for Magic luma-key (`0.04`) and additive blends.

## Attachment Formats and Apple Silicon TBDR Bandwidth

| Target | Resolution | Format (B/px) | Write MB | Read MB | Notes |
|---|---|---|---:|---:|---|
| Scene HDR (`scale=1.0`) | 1920x1080 | `rgba16float` (8) + `depth24plus` (4) | 16.59 (+depth) | 16.59 (composite) + 16.59 (bloom m0) | 0x MSAA avoids 66.35 MB 4x color tile/store overhead |
| Scene HDR (`scale=0.75`) | 1440x810 | `rgba16float` (8) + `depth24plus` (4) | 9.33 | 9.33 (+9.33 if bloom) | 43.8% less scene pixel traffic |
| Scene HDR (`scale=0.5`) | 960x540 | `rgba16float` (8) + `depth24plus` (4) | 4.15 | 4.15 (+4.15 if bloom) | 75.0% less scene pixel traffic |
| Bloom Down `M0..M4` | 960x540..60x33 | `rgba16float` (8) | 5.52 | 6.89 | 5 pre-allocated fixed targets |
| Bloom Up `U3..U0` | 120x67..960x540 | `rgba16float` (8) | 5.51 | 5.52 | 4 pre-allocated fixed targets; `U0` read in composite |
| Tonemap (`tonemapRT`) | 1920x1080 | `rgba16float` (8) | 16.59 | 16.59 | Preserves >8-bit sub-LSB precision into IGN dither; packs luma in `.a` |
| Swapchain Canvas | 1920x1080 | `bgra8unorm` (4) | 8.29 | 0 | Opaque (`alpha = 1.0`), sRGB encoded once |

- **Total post-chain color traffic (1080p, bloom ON):** ~`86.7 MB/frame` at `scale=1.0` (`~49.8 MB/frame` with bloom OFF); drops to `~72.2 MB/frame` at `0.75` and `~61.8 MB/frame` at `0.5` (excluding scene geometry overdraw and depth).
- **`rgba16float` vs `rg11b10ufloat`:** `rg11b10ufloat` halves color attachment bandwidth (`8.29 MB` vs `16.59 MB` at 1080p), but requires the optional WebGPU feature `rg11b10ufloat-renderable` (not guaranteed across all WebKit/`WKWebView` builds), drops the alpha channel (preventing our zero-cost luma-in-alpha FXAA packing), and has only 5-bit blue / 6-bit red-green mantissas that introduce visible chroma stepping in dark `Y < 0.05` skies. `rgba16float` is core WebGPU, preserves smooth dark gradients, and matches `three/kit/API.md`.

## Per-Pass GPU Timings

Measured by `node three/tests/kit_post_check.mjs` in headless Chrome WebGPU (Apple Silicon Metal) over 60 warmed frames per configuration (`docs/port/kit-post.json`). Machine state during capture: `load_1m = 55.4 -> 49.2`, `fps_trustworthy = false` (shared GPU bursts from concurrent work distort `bloomMs`/`mean`/`p95`, while `sceneMs` still scales cleanly `0.49 -> 0.31 -> 0.16 ms`; authoritative show fps requires an idle re-run). Timestamp minimum non-zero delta observed: `0.0003` to `0.0271 ms` (Dawn WebGPU timestamps enabled via `renderer.backend.trackTimestamp = true` because `WebGPUBackend.init` already requests `'timestamp-query'`).

| Config (60 warmed frames) | `scene` ms | `bloom` ms | `composite` ms | `output` ms | Total Mean ms | Total p50 ms | Total p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| `scale 1.0`, bloom OFF | 0.3211 | 0.0000 | 0.6821 | 1.0491 | 2.0523 | **0.8800** | 6.2086 |
| `scale 1.0`, bloom `0.5` | 0.4888 | 7.1273 | 0.9520 | 1.0469 | 9.6150 | **3.8504** | 33.1469 |
| `scale 0.75`, bloom `0.5` | 0.3135 | 11.7149 | 1.8550 | 2.0008 | 15.8842 | 11.4258 | 39.7453 |
| `scale 0.5`, bloom `0.5` | 0.1554 | 14.5096 | 2.5834 | 2.8308 | 20.0792 | 20.8229 | 43.1797 |

## Measured Algorithm Selections

Visual verification crops are assembled in `three/tests/post_scene/sheet.png` (24 tiles, 480x270, 4x nearest-neighbor crops) under the frozen rubric `three/tests/post_scene/rubric.md` for `shot-reviewer`.

### Anti-Aliasing: Post-AgX Perceptual FXAA 3.11 (Chosen)

Measured on a slowly moving 0.55 px bright HDR (`12.0`) line, hard camera cut (`t+1`), single-frame strobe (`t+1`), and moving raymarched + vertex-displaced geometry without velocity vectors:

| AA Mode | Line Shimmer MAD | ROI Luma Std | GPU p50 ms | Cut Ghost max/255 | Strobe Ghost max/255 | No-Vel Smear max/255 |
|---|---:|---:|---:|---:|---:|---:|
| None (0x) | 0.001313 | 0.000058 | 0.41 | 0 | 0 | 0 |
| 4x MSAA (linear HDR) | 0.001323 | 0.000061 | 0.90 | 0 | 0 | 0 |
| **Prod: Post-AgX FXAA 3.11** | **0.000859** | **0.000032** | **1.41** | **0** | **0** | **0** |
| 4x MSAA + FXAA | 0.001625 | 0.000064 | 1.92 | 0 | 0 | 0 |
| SMAA (`SMAANode`) | 0.001264 | 0.000053 | 12.93 | 0 | 0 | 0 |
| TRAA (`TRAANode`) | 0.002734 | 0.001853 | 6.73 | 232 | 222 | 135 |
| TAAU (`TAAUNode`, 0.75) | 0.004243 | 0.000293 | 4.87 | n/a | n/a | 251 |

- **Why Post-AgX FXAA won:** linear HDR 4x MSAA suffers from classic HDR resolve expansion (`AgX(12.0 / 4) = 0.91`, turning 25% coverage into 91% white) and cannot anti-alias fullscreen raymarched shaders (`horizon`, `monolith_weather`). Post-AgX FXAA operates in perceptual `[0, 1]` space after tone compression, cutting thin-line shimmer by 35% vs no-AA and 4x MSAA while keeping `0/255` cut ghosting, `0/255` strobe ghosting, and `0/255` non-velocity smear.
- **Why SMAA, TRAA, and TAAU lost:** `SMAANode` runs 3 full-res `rgba16float` passes (9x slower p50 under contention, higher shimmer) and asynchronously loads data-URL Image LUTs. `TRAANode` and `TAAUNode` require velocity MRT + depth copies, smear raymarched/vertex-displaced geometry (`135/255` and `251/255`), ghost on cuts/strobes, and reallocate textures on scale change (`RenderTarget.setSize`).

### Bloom: Jimenez 13-Tap Karis + 9-Tap Tent (Chosen)

| Metric | Jimenez 13-Tap Karis + 9-Tap Tent | Stock `BloomNode` |
|---|---|---|
| Warmed GPU cost (60 frames, mean / p50 / p95) | **3.61 ms / 3.40 ms / 6.38 ms** (0 ms when off) | 4.66 ms / 2.47 ms / 22.12 ms |
| Moving sub-pixel HDR stars variance / std | **7e-8 / 0.00026** | 1.54e-6 / 0.00124 (22x variance) |
| Star ROI mean luma (headroom) | **0.0218** (crisp dark void) | 0.3169 (washed out) |
| Integrated bloom energy across `radius` `0..1` | **221.0 -> 230.2 -> 216.9** (ratio `0.981`) | 1060.0 (4.8x excess gain) |
| `1000` / `65504` 1 px PSF & `NaN`/`Inf`/`-1` | Monotonic decay, bounded (`0.00004`), `0` leaks | Unclamped fireflies, hard 0.01 step |

- IEEE-754 `floatBitsToUint` exponent/sign sanitization on mip 0 and composite eliminates `NaN`, `+Inf`, `-Inf`, and negative HDR values regardless of GPU fast-math, while chromaticity-preserving firefly clamping (`MAX_BLOOM_LUMA = 32.0`) plus Jimenez 2014 Karis averaging keeps `65504` impulses identical and bounded.

### Upscaler: Fused Bilinear + Output-Res FXAA (Chosen)

| Upscaler | Scale 0.75 GPU p50 | Scale 0.75 PSNR | Scale 0.5 GPU p50 | Scale 0.5 PSNR | Disqualifiers |
|---|---:|---:|---:|---:|---|
| **Prod: Bilinear + FXAA** | **0.76 ms** | **22.40 dB** | **0.76 ms** | **20.54 dB** | None; 0 extra upscale passes |
| `FSR1Node` (post-AgX) | 3.56 ms | 21.47 dB | 4.31 ms | 19.77 dB | 2 extra full-res passes, 4.7x to 5.6x slower, RCAS ringing lowers PSNR on thin HDR lines |
| `TAAUNode` (linear HDR) | 4.23 ms | 23.85 dB | 3.05 ms | 22.83 dB | `251/255` non-velocity motion smear, depth realloc on scale change |

### Dither and Black Floor

- On the `0..0.08` dark linear ramp with a `240 px` pure-black strip, black-floor-safe IGN dither cuts staircase banding RMS by **4.6x** (`0.2916 -> 0.0632`, max step error `0.7407 -> 0.2674`) with **0 leaked black pixels** (`blackLeaks = 0`).
- Colour parity against v0 (`bloom.strength = 0`, `grade = null`): `<= 1/255` undithered and `<= 1/255` dithered across the 256-step linear ramp and 8 primary swatches, with exact `(0, 0, 0, 255)` across all 518,400 pure-black pixels.

## What Scenes Set in `ctx.post`

- `ctx.post.exposure` (number, default `1`): live AgX exposure uniform, zero recompiles.
- `ctx.post.bloom.strength` (number `>= 0`, default `0`): live bloom multiplier; `0` bypasses all 9 bloom passes.
- `ctx.post.bloom.radius` (number `0..1`, default `0.5`): live energy-conserving scatter + tent radius.
- `ctx.post.bloom.threshold` (number `>= 0`, default `1`): live soft-knee luminance threshold in linear HDR.
- `ctx.post.grade` (optional `(colorVec3) => colorNode`, default `null`): applied in linear HDR before bloom and composite. Set once in `scene.init(ctx)` and drive live changes through TSL `uniform(...)`s for zero shader recompiles.
- Read-only telemetry exposed on `ctx.post` for the control page:
  - `ctx.post.scale`: active internal resolution scale (`0.5` to `1.0`).
  - `ctx.post.gpu`: pre-allocated object updated in place (`{ timestampSupported, totalGpuMs, frameMs, scale, scaleLocked, passes: { scene, bloom, composite, output }, resolvedCount }`).
- Query overrides: `?still=1`, `?fixed=1`, `?scale=0.75` lock resolution scale; `?budget=6.5` overrides GPU ms budget.

## Recommended `kit.js` Diff (Not Applied Here)

`post.js` works cleanly with today's unmodified `three/kit/runtime/kit.js` because `WebGPUBackend.init` already requests `'timestamp-query'` on the `GPUDevice` when supported, and `QuadMesh` forces `currentSamples = 0` on the canvas pass. Applying this 2-line diff in `three/kit/runtime/kit.js` avoids allocating an unused default MSAA canvas buffer if anything ever draws non-fullscreen to the canvas and makes timestamp tracking explicit at renderer init:

```diff
--- a/three/kit/runtime/kit.js
+++ b/three/kit/runtime/kit.js
@@ -43,7 +43,8 @@ async function main() {
   const renderer = new THREE.WebGPURenderer({
     canvas: document.getElementById("stage"),
-    antialias: true,
+    antialias: false,
+    trackTimestamp: true,
     powerPreference: "high-performance",
   });
```

## Open Problems

1. **`WKWebView` (`three-host`) differences:** macOS `WKWebView` WebGPU builds may omit the `'timestamp-query'` feature or quantize timestamps differently from Chrome Dawn. `timing.js` falls back automatically to `frameMs` (`17.5 ms` pacing budget) when `timestamp-query` is absent, but `WKWebView` closed-loop scale response and readback interaction still need host-side verification once the companion worker lands WebGPU Syphon readback.
2. **Contended GPU timings (`fps_trustworthy: false`):** all timings in `docs/port/kit-post.json` ran under `load_1m = 55.4 -> 49.2`. Re-run `node three/tests/kit_post_check.mjs` on an idle machine to record authoritative show-floor GPU ms for `bloom` and `output`.
3. **Readback budget interaction in `ipc` mode:** per `docs/port/gate0b-notes.md`, synchronous readback + IPC takes `~11 ms` p50, leaving `~5.6 ms` for scene + post. Scenes running under `ipc` mode should set `?budget=5.0` (or switch host to `--capture-mode sck` / async WebGPU readback) when bloom is active.
4. **Visual review pending:** `three/tests/post_scene/sheet.png` and `three/tests/post_scene/rubric.md` are ready for the kit session's `shot-reviewer` pass.
