### 1. What a top professional would do here that your prompt does not ask for

- **Separate the three physical causes before changing shaders.**
  - *Dotted lines* are a pre-resolve Nyquist failure: a `0.55 px` quad at `11.5°` spans `0.561 px` vertically, so 1x rasterization misses 44% of columns. No post filter or upscaler can rebuild zero pixels.
  - *Stair-steps on MSAA4 and the orange diagonal fringe* come from filtering linear HDR *before* AgX. For a `12.0` line on black, 1/4 coverage averages to `3.0` (`AgX(3.0) ≈ 0.8` sRGB), leaving a hard `0.0 -> 0.8` cliff. For `edgeBlade` (`vec3(3.2, 1.8, 0.7)`), linear blending pulls pale-cream highlights into AgX's saturated orange midtone shoulder.
  - *Line thinning by FXAA* comes from `SUBPIXEL_BLENDING = 0.85` (above FXAA 3.11's `0.75`) dragging 1-px bright lines into black neighbors, plus a 6-step search (`12.5 px` span) that stalls below `5°`.
- **Compute 4x MSAA's directional blind spots across angles before choosing a scaler floor.** On WebGPU/Metal's standard 4x RGSS grid (`(-2,-6), (6,-2), (-6,2), (2,6)/16`), samples collapse onto empty strips of `0.3536` RT-px at `45°`, `0.3354` RT-px at `26.6°` (`atan(1/2)`) and `63.4°`, and `0.25` RT-px at `0°/90°`. At scale `0.5`, a `0.55 px` line is `0.275` RT-px wide, so 4x MSAA drops segments before any upscaler runs. Testing only `11.5°` hides this.
- **Work with Apple Silicon TBDR and `three@0.187.0` internals before proposing a custom resolve.**
  - `RenderTarget({ samples: 4 })` defaults `storeMultisampledColorBuffer` and `storeMultisampledDepthBuffer` to `true` (`three.core.js:9184`). Leaving those defaults spills ~`100 MB/frame` out of tile memory to DRAM. Setting both to `false` activates `TRANSIENT_ATTACHMENT` + `storeOp: 'discard'`, keeping 4x MSAA memoryless on tile RAM.
  - `three.webgpu.js` hardcodes `primarySamples = 1` for color render targets (`getTextureSampleData:38990`) and never binds `msaaTexture` as `texture_multisampled_2d<f32>`. A custom per-sample tone-mapped resolve cannot use normal TSL `RenderTarget` binding, forces `storeMultisampledColorBuffer: true` (~`133 MB/frame` write+read DRAM), and drops 1/4-covered `12.0` linear energy to `~0.30` (below the `1.0` bloom threshold), killing bloom on thin lines.
  - `WebGPUBackend.init` sets `renderer._samples = 0` in `compatibilityMode` (`three.webgpu.js:48849`), **not** `renderTarget.samples`. Real `WKWebView` risk is whether `rgba16float` `sampleCount: 4` + `resolveTarget` + `TRANSIENT_ATTACHMENT` passes WebGPU validation, which must be probed via `device.pushErrorScope('validation')`.
- **Fix upscaler preconditions, pass order, and fullscreen-shader coverage.**
  - Round 1 fed `FSR1Node` a 0x MSAA image with RCAS on (violating AMD's anti-aliased-input requirement), allocated two internal RTs, and scored PSNR against a dotted 0x MSAA reference.
  - Compare **linear-HDR vs post-AgX upscaling** (for orange fringe and HDR ringing), test **AA before upscale** (AMD FSR1 order: `MSAA4 -> Bloom -> AgX -> FXAA at render res -> EASU-only / anti-ringing bicubic -> Dither`) vs FXAA after upscale, and include a **fullscreen shader thin line** (because MSAA does nothing inside raymarched shaders like `horizon` and `monolith_weather`).
- **Close two traps in the ground truth and metrics.**
  - WebGPU only supports `sampleCount` `1` or `4` (`getSampleCount:39100`), so an "8x MSAA" reference is impossible in WebGPU. The ground truth must be equal-weight multi-pass `16x` or `64x` jittered SSAA (or exact analytical coverage through exact AgX + sRGB).
  - Display sRGB luma is nonlinear under AgX, so comparing it to naive geometric `width * peak` fails even the true optical reference. Also, coverage + 0 gaps + low variance can still be passed by a blurry smudge unless guarded by **cross-line width (FWHM)** and **edge chroma / ringing overshoot** checks.

### 2. The rawest material they would start from

- `three/node_modules/three/build/three.core.js` (`RenderTarget` defaults around lines 9150–9190) and `three/node_modules/three/build/three.webgpu.js` (`getTextureSampleData`, `getSampleCount`, `createTexture` transient MSAA, `_getRenderPassDescriptor`, `beginRender`, `WebGPUBindingUtils`, and `WebGPUBackend.init` lines 48800–48855).
- `three/node_modules/three/build/three.tsl.js` (`agxToneMapping` matrix and curve) and `three/node_modules/three/examples/jsm/tsl/display/{FSR1Node,FXAANode,SSAAPassNode}.js` (exact tap kernels, allocations, and sample jitter tables).
- Generated WGSL from `WGSLNodeBuilder` / `createShaderModule` and intercepted `createTexture` / `beginRenderPass` descriptors (actual `sampleCount`, `usage`, `storeOp`, pass count).
- Raw `1920x1080` pixel buffers from `probe.js` (before 4x sheet cropping) and the WebGPU 4x MSAA sample coordinates (`(-2,-6), (6,-2), (-6,2), (2,6)/16`), plus thin-line primitives in `three/scenes/colossus/concepts/{gravity_lattice,monolith_weather}` and `three/scenes/planet/concepts/horizon`.
- Live `adapter.features`, `device.features`, `GPUTextureUsage.TRANSIENT_ATTACHMENT`, and `device.pushErrorScope('validation')` results, plus raw `timestampQueryPool.render.timestamps` alongside `tools/vj_status.py`.

### 3. Specific methods and tools they would use

- **Analytical pre-check (Node.js script before editing shaders):** project WebGPU's 4x RGSS lattice across `0°..90°` to derive exact minimum continuous widths per scale; evaluate exact `agxToneMapping` + `sRGBTransferOETF` on `t * (12, 10.5, 9)` and `t * (3.2, 1.8, 0.7)` to quantify step cliffs, bloom-energy loss under tone-weighted resolve, and linear-vs-perceptual chroma fringe.
- **Converged optical ground truth in `probe.js`:** equal-weight `16x` or `64x` jittered SSAA (`camera.setViewOffset` accumulated in `rgba16float` HDR, then exact AgX + sRGB) used for both numeric metrics and the Row 2 `Scale 1.0 Ref` tile.
- **Line-aligned `(s, d)` profiling across a full 1-px phase sweep:** transform ROI pixels into along-line coordinate `s` and normal distance `d` over 16 frames stepping `1/16 px` normal to the line, across `11.5°`, worst-case `26.6°` or `45°`, and a fullscreen shader thin line. Measure per-slice integrated energy vs SSAA truth, longest contiguous gap below a luminance floor, cross-line FWHM (anti-blur guard), phase-sweep coverage CV, and diagonal-blade chroma excess / ringing overshoot (anti-fringe and anti-ringing guard).
- **Metric falsification (red controls):** run the new metrics on Round 1's broken pipeline (`0x MSAA + FXAA`, `0x MSAA + Bilinear 0.75/0.5`) and on a synthetic thick blur and ringing kernel, asserting that every defect trips red while the SSAA reference passes.
- **WebGPU descriptor spy and WGSL audit in `kit_post_check.mjs`:** wrap `GPUDevice.prototype.createTexture` and `GPUCommandEncoder.prototype.beginRenderPass` to verify `sampleCount === 4`, `storeOp === 'discard'` (and `TRANSIENT_ATTACHMENT` when present), zero hot-path GPU allocations, and zero `GPUValidationError`s; inspect compiled WGSL for single AgX + sRGB and zero hidden `frameBufferTarget` passes.
- **Controlled zero-alloc TSL matrix on anti-aliased `MSAA4` input:** compare memoryless `MSAA4` + tuned FXAA 3.11 (12-step search, lower `SUBPIXEL_BLENDING`) vs `MSAA4` alone vs a standalone probe of reversible tone-mapped resolve (quantifying TBDR cost + bloom energy delta); compare linear-HDR bilinear, post-AgX bilinear, anti-ringing Catmull-Rom, anti-ringing Lanczos2, and custom zero-alloc **EASU-only** (no RCAS), testing **FXAA before vs after upscale**.
- **Runtime MSAA capability probe + forced-fallback test:** probe `rgba16float` `sampleCount: 4` + `resolveTarget` inside `device.pushErrorScope('validation')` at `createPost` init, and exercise the fallback path in `kit_post_check.mjs` by forcing MSAA unavailable so the fallback is measured, not assumed.

### 4. What, other than you or me, would show the result is right

- **Red-on-defect metric self-tests:** the new metrics fail on Round 1's `0x MSAA + FXAA` and `0x MSAA + Bilinear 0.75/0.5`, fail on synthetic blur and ringing controls, and pass on the `16x`/`64x` SSAA ground truth itself.
- **WebGPU driver and descriptor invariants:** intercepted descriptors prove `sampleCount: 4` with `storeOp: 'discard'` (memoryless TBDR), `0` hot-path GPU allocations across scale switches and sweeps, `0` validation/uncaptured errors on both main and forced-fallback paths, and all 18 existing checks stay green.
- **Converged optical bounds across orientations and scales:** integrated energy, `0`-px max gap, FWHM width ratio, phase-sweep CV, and blade chroma/ringing error hold against `16x`/`64x` SSAA across `11.5°`, worst-case `26.6°`/`45°`, and the fullscreen shader thin line at every kept scale step.
- **Blind `shot-reviewer` verdict on the unchanged `rubric.md`:** Rows 1 and 2 of `sheet.png` (with a converged SSAA `Scale 1.0 Ref`) move from `score: 2, pass: false` to `pass: true`, while Rows 3 and 4 hold `score: 5, pass: true`.
- **Hardware GPU timestamps and repo checks:** `timestamp-query` per-pass ms under `fps_trustworthy: true` (or paired A/B deltas clearly flagged as provisional if shared load stays high) fit inside the `8.0 ms` show GPU budget, `node --test three/kit/tests/*.test.mjs` and `node three/kit/build.mjs three/kit/smoke` pass, and the MSAA validation probe behavior on WebKit/Metal is verified or cleanly exercised via the fallback path.

---

## Rewritten prompt

# Brief: kit post chain round 2, thin lines (AA, MSAA resolve, and upscale)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions.

## Start from raw sources

Inspect these before designing any change:
- Three.js `0.187.0` internals:
  - `three/node_modules/three/build/three.core.js` (`RenderTarget` defaults: `storeMultisampledColorBuffer`, `storeMultisampledDepthBuffer`, `resolveColorBuffer`, `samples`)
  - `three/node_modules/three/build/three.webgpu.js` (`WebGPUUtils.getTextureSampleData`, `getSampleCount`, `WebGPUTextureUtils.createTexture` transient MSAA, `WebGPUBackend._getRenderPassDescriptor`, `beginRender`, `WebGPUBindingUtils.createBindGroupLayoutEntries`, and `WebGPUBackend.init` `compatibilityMode`)
  - `three/node_modules/three/build/three.tsl.js` (`agxToneMapping`) and `three/node_modules/three/examples/jsm/tsl/display/{FSR1Node,FXAANode,SSAAPassNode}.js`
- Current implementation and harness: `three/kit/runtime/post.js`, `three/kit/runtime/post/{passes,bloom,scaler,timing}.js`, `three/tests/kit_post_check.mjs`, `three/tests/post_scene/{index.html,probe.js,make_sheet.py,rubric.md}`.
- Prior state and contract: `AGENTS.md`, `three/kit/API.md`, `docs/port/kit-post-notes.md`, `docs/port/review/kit-post-round1.json`.
- Real thin-line workloads to respect: geometric instanced edges and razor datum planes (`three/scenes/colossus/concepts/gravity_lattice/concept.md`) and fullscreen raymarched edges where hardware MSAA does nothing (`three/scenes/colossus/concepts/monolith_weather/concept.md`, `three/scenes/planet/concepts/horizon`).

## Where things stand

Round 1 (commit `8991a1a0`) passed 19 numeric checks, but `shot-reviewer` failed Rows 1 and 2 of the frozen rubric (`score: 2`):
- Row 1 (AA): `0x MSAA + FXAA` turns the `0.55 px` HDR line into a dim dotted chain with gaps, and silhouettes still stair-step. Only `MSAA4+FXAA` kept the line continuous.
- Row 2 (Upscale): at `0.75` and `0.5`, the line breaks into blocky dashes, stair-steps at `0.5`, and `edgeBlade` (`vec3(3.2, 1.8, 0.7)`) shows an orange fringe on its diagonal edge. The `Scale 1.0 Ref` tile is itself dotted because it ran at `samples: 0`.
- `aa_reduces_thin_line_shimmer` (frame-to-frame MAD) rewarded the defect because a dimmer, broken line changes less. Rows 3 and 4 (bloom, dither, cut, motion) passed.

## Method and steps

### 1. Analytical pre-check (before writing shader code)
- Project WebGPU's standard 4x MSAA rotated-grid sample positions (`(-2,-6), (6,-2), (-6,2), (2,6)/16`) across `0°..90°` to compute the exact empty-strip width per angle (`0°`, `11.5°`, `26.6°`, `45°`) and the resulting minimum continuous output-pixel line width at scales `1.0, 0.875, 0.75, 0.625, 0.5`. Use this to bound the scaler floor analytically rather than by guesswork.
- Evaluate exact `agxToneMapping` + `sRGBTransferOETF` on `t * (12.0, 10.5, 9.0)` and `t * (3.2, 1.8, 0.7)` for `t ∈ {0, 0.25, 0.5, 0.75, 1.0}` to quantify:
  1. Linear MSAA step cliffs vs reversible tone-mapped resolve (`c / (1 + max(c))`) and how much sub-pixel bloom energy a pre-bloom tone-weighted resolve destroys.
  2. Linear-HDR vs post-AgX upscaling chroma shift on `edgeBlade` (origin of the orange fringe).

### 2. True optical ground truth and falsifiable thin-line metrics
- WebGPU supports only `sampleCount` `1` or `4` (`getSampleCount` clamps `>= 4` to `4`). Build the optical ground truth in `probe.js` using equal-weight multi-pass `16x` or `64x` jittered SSAA (`camera.setViewOffset` accumulated in `rgba16float` HDR, then exact AgX + sRGB). Render the Row 2 `Scale 1.0 Ref` tile from this ground truth so the sheet and metrics compare against converged optics, never `samples: 0`.
- Test thin lines across three cases in `probe.js`: the existing `0.55 px` `11.5°` geometric line, a worst-case 4x-RGSS angle (`26.6°` or `45°`), and a fullscreen shader-drawn thin line (where MSAA does not fire), swept across a full `1 px` normal phase (`16` frames at `1/16 px` step).
- Replace `aa_reduces_thin_line_shimmer` with line-aligned `(s, d)` profile metrics measured against the SSAA ground truth:
  - **Integrated line energy ratio**: cross-line integrated luminance per slice vs the exact SSAA reference (target within `±10 %` at `1.0` and `0.75`).
  - **Longest contiguous gap**: consecutive along-line slices whose peak falls below a concrete visibility floor relative to the SSAA peak (target `0 px` at `1.0` and every kept scale >= `0.75`).
  - **Cross-line width / spread (FWHM)**: ratio of effective line width to the SSAA reference (guards against wide blur gaming gap and coverage checks).
  - **Phase-sweep stability**: frame-to-frame coverage CV and max per-frame dropout over the full `1 px` normal sweep.
  - **Edge chroma excess and ringing overshoot**: measured along `edgeBlade`'s normal profile vs the SSAA reference (catches both the linear-HDR orange fringe and negative-lobe/RCAS ringing halos).
- **Metric self-test (red controls)**: run the new metrics inside `kit_post_check.mjs` against Round 1's `0x MSAA + FXAA` and `0x MSAA + Bilinear 0.75/0.5`, against a synthetic blur or ringing control, and against the SSAA reference itself. Assert that every defect fails red and the SSAA reference passes. Keep all other 18 existing checks and thresholds green.

### 3. Scene MSAA, resolve, TBDR memoryless attachments, and WebKit capability probe
- Enable 4x MSAA on the pre-allocated scene pool targets with `storeMultisampledColorBuffer: false` and `storeMultisampledDepthBuffer: false` so Apple Silicon TBDR keeps 4x color and depth memoryless (`TRANSIENT_ATTACHMENT` + `storeOp: 'discard'`) instead of spilling ~`100 MB/frame` to DRAM.
- Evaluate the resolve choice with numbers, not assumptions:
  - Because `three.webgpu.js` hardcodes `primarySamples = 1` for color `RenderTarget`s and does not bind `msaaTexture` as `texture_multisampled_2d<f32>`, weigh memoryless hardware linear `MSAA4` resolve + tuned post-AgX FXAA against any custom tone-weighted resolve (explicitly measuring TBDR bandwidth, extra pass cost, and bloom-energy retention on sub-pixel HDR lines).
  - Tune post-AgX FXAA for thin bright lines on black (test lowering `SUBPIXEL_BLENDING` from `0.85` so 1-px lines are not eaten into black neighbors, and test 12-step quality edge search for shallow angles) and verify it still smooths both silhouettes and fullscreen-shader thin lines while keeping `0` cut/strobe ghosting and `0` non-velocity smear.
- Do not rely on `backend.compatibilityMode` to infer MSAA support (`WebGPUBackend.init` only zeroes `renderer._samples`, not `renderTarget.samples`). At `createPost` init, probe `rgba16float` `sampleCount: 4` + `resolveTarget` (and `TRANSIENT_ATTACHMENT`) inside `device.pushErrorScope('validation')` / `popErrorScope()`. If MSAA validation fails (or on fallback), activate a clean non-MSAA fallback, and test that fallback path explicitly in `kit_post_check.mjs` by forcing the probe to fail. Record actual `adapter.features`, `device.features`, and `TRANSIENT_ATTACHMENT` status, plus what remains to verify in `WKWebView`.

### 4. Upscaler architecture, color space, pass order, and scaler floor
- Feed every upscaler candidate an **anti-aliased `MSAA4`** input (never `0x MSAA`), zero per-frame GPU allocations, and zero `FSR1Node` internal `setSize` reallocations.
- Compare on the new line metrics, `edgeBlade` chroma/ringing error, and per-pass GPU ms:
  1. Linear-HDR bilinear (before AgX) vs post-AgX bilinear (isolating color-space ordering and orange-fringe elimination).
  2. Post-AgX anti-ringing Catmull-Rom (5-tap or 9-tap clamped to local min/max) and anti-ringing Lanczos2.
  3. Zero-alloc custom TSL **FSR1 EASU-only** (no RCAS sharpening) on post-AgX input.
  4. **FXAA before upscale (render-res, AMD FSR1 order) vs FXAA after upscale (1080p)**, keeping black-safe IGN dither as the final step before 8-bit quantization.
- Sweep the kept candidates across `[1.0, 0.875, 0.75, 0.625, 0.5]`. If `0.5` cannot meet the continuity and sharpness bars even with 4x MSAA and the winning upscaler, raise `MIN_SCALE` / `DEFAULT_SCALES` in `scaler.js` to the lowest scale that passes, update `scaler.test.mjs`, and report the exact GPU-headroom trade-off.

### 5. Driver-level and WGSL verification
- Extend the `GPUDevice` spy in `kit_post_check.mjs` to wrap `createTexture` and `GPUCommandEncoder.prototype.beginRenderPass` so the test asserts mechanically:
  - Scene pass uses `sampleCount: 4` and `storeOp: 'discard'` (and `TRANSIENT_ATTACHMENT` when supported).
  - Zero `createTexture`, `createBuffer`, `createRenderPipeline`, `createRenderPipelineAsync`, or `createShaderModule` calls across all scale transitions and parameter sweeps.
  - Zero `GPUValidationError`s and zero hidden `frameBufferTarget` passes (verify compiled WGSL for single AgX + sRGB and expected tap count).
- Record per-pass GPU ms (`scene`, `bloom`, `resolve`/`upscale`, `aa`, `output`) at every tested scale (`1.0`, `0.75`, and floor) alongside `tools/vj_status.py` (`load_1m`, `fps_trustworthy`). When `fps_trustworthy` is `false`, also report paired A/B deltas and mark absolute timings provisional until an idle re-run.

## Acceptance

- `node three/tests/kit_post_check.mjs` exits `0`, passes all 18 existing checks, all new thin-line metrics (including worst-case angle and shader-line checks), the red-control metric self-tests, the forced MSAA-fallback check, and the TBDR `storeOp: 'discard'` / zero-alloc descriptor checks.
- Rewrites `docs/port/kit-post.json` and `three/tests/post_scene/sheet.png` with the same 6x4 tile layout and labels (Row 1 and Row 2 may update their candidate tiles; Row 2 `Scale 1.0 Ref` uses the converged SSAA reference; `rubric.md` stays unchanged).
- `node --test three/kit/tests/*.test.mjs` and `node three/kit/build.mjs three/kit/smoke` pass.
- `docs/port/kit-post-notes.md` updated with: analytical MSAA gap table, linear-vs-perceptual resolve and upscale findings, chosen pass graph and TBDR bandwidth table, per-pass GPU ms with `load_1m` and `fps_trustworthy`, MSAA capability probe and `WKWebView` check procedure, scaler floor decision, and open problems. No em dashes.

## Rules

- Write only: `three/kit/runtime/post.js`, `three/kit/runtime/post/*.js`, `three/kit/tests/*` (new or yours from round 1), `three/tests/kit_post_check.mjs`, `three/tests/post_scene/*` except `rubric.md`, `docs/port/kit-post-notes.md`, `docs/port/kit-post.json`. Another worker owns `three/host/`, `capture.js`, and `three-host`; leave `kit.js`, `controls.js`, `build.mjs`, `API.md`, scenes, and `osc/` untouched (put any needed `kit.js` diff in `docs/port/kit-post-notes.md`), and never run `three-host` or `kit_smoke.py`.
- Leave visual judgment to the kit session's `shot-reviewer` on the new `sheet.png` against the unchanged `rubric.md`.
- Chrome runs headless only, never a visible window (the user presents until 15:00 and the screen is theirs). Serve pages on `127.0.0.1:18081` only; never bind UDP `9201`, `9202`, `9203`, or `6454`; never start Blender, Godot, or Magic.
- Leave git state clean of commits, pushes, stashes, resets, or branch switches. Add zero new dependencies.
- When done, print: pass or fail per check, headline numbers (thin-line metrics, red controls, per-pass GPU ms, `load_1m`, `fps_trustworthy`, scaler floor), and files changed.
