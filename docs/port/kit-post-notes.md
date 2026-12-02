# Kit Post Chain and Internal Resolution Scaling (Round 2: Thin Lines, MSAA Resolve, and Upscale)

Production post-processing chain for `three/kit` (`three@0.187.0` WebGPU/TSL), targeting 1920x1080 at 60 fps on Apple Silicon TBDR while keeping sub-pixel HDR lines continuous and reserving GPU headroom for Syphon readback and Magic compositing.

## Chosen Pass Graph

```mermaid
flowchart LR
  S["1. Scene Pass<br/>Pre-allocated Pool (0.75, 0.875, 1.0)<br/>4x MSAA Memoryless TBDR (storeOp: discard)<br/>Resolve -> 1x rgba16float"] --> B["2. Jimenez Mip Bloom (if strength > 0)<br/>5x 13-tap Down (Karis mip 0)<br/>4x 9-tap Tent Up (energy-conserving)"]
  S --> C["3. Render-Res Composite + Tonemap<br/>Pool Slot (0.75..1.0) rgba16float<br/>Sanitize + Grade + Bloom + Single AgX + sRGB + Luma.a"]
  B --> C
  C -->|scale = 1.0| O1["4a. Native 1080p Output<br/>12-Step FXAA 3.11 (subpix=0) +<br/>Black-Safe IGN Dither -> Canvas"]
  C -->|scale < 1.0| A["4b. Render-Res AA<br/>12-Step FXAA 3.11 (subpix=0)<br/>Pool Slot rgba16float"]
  A --> O2["5. 1080p Upscale + Output<br/>Post-AgX Anti-Ringing 5-Tap Catmull-Rom<br/>+ 4-Texel Clamp + IGN Dither -> Canvas"]
```

- **Memoryless 4x MSAA scene pool (`three/kit/runtime/post.js`):** pre-allocates `rgba16float` HDR scene, tonemap, and scaled-AA targets for `DEFAULT_SCALES = [0.75, 0.875, 1.0]` (`1440x810`, `1680x946`, `1920x1080`). Scene targets set `samples: 4`, `resolveColorBuffer: true`, `storeMultisampledColorBuffer: false`, `storeMultisampledDepthBuffer: false`, and `storeMultisampledStencilBuffer: false` so `WebGPUBackend` allocates `TRANSIENT_ATTACHMENT` 4x color and depth with `storeOp: 'discard'` and `depthStoreOp: 'discard'`.
- **Render-res AgX before upscale:** composite, grade, bloom add, AgX, and sRGB run at the active render-slot resolution (`1.0`, `0.875`, or `0.75`) instead of upscaling linear HDR before AgX. This removes the `edgeBlade` orange fringe (`10.6x` lower chroma excess vs linear-HDR bilinear) and prevents `1.74x` thin-line energy bloat.
- **12-step post-AgX FXAA 3.11 before upscale:** when `scale = 1.0`, FXAA fuses with black-floor-safe IGN dither directly to the canvas (3 passes total with bloom off, zero upscaler pass). When `scale < 1.0`, FXAA runs at render resolution before upscaling, feeding smooth diagonal edges into the upscaler while saving `14.5 MB/frame` and `0.09..0.33 ms` vs 1080p post-upscale FXAA. Setting `SUBPIXEL_BLENDING = 0.0` with 4x MSAA stops FXAA from eating 1 px bright lines into black neighbors while the 12-step search smooths silhouettes (`edgeBlade` roughness `0.171 -> 0.096`) and fullscreen raymarched lines (`shader_11_5` roughness `0.213 -> 0.158`).
- **Anti-ringing 5-tap Catmull-Rom + IGN dither (`scale < 1.0`):** fuses 5 hardware bilinear Catmull-Rom taps with a 4-texel `textureLoad` local `[min4, max4]` anti-ringing clamp and black-floor-safe IGN dither into one canvas pass. Zero overshoot (`0.000`), exact pure-black preservation (`clamp(raw, 0, 0) === 0`), and `textureSize`/`textureLoad` track `TextureNode` slot swaps with zero GPU allocations.
- **Driver and WGSL verification:** `kit_post_check.mjs` wraps `GPUDevice.createTexture`, `GPUTexture.createView`, `GPUCommandEncoder.beginRenderPass`, and `GPUDevice.createShaderModule`. It confirms mechanically: `sampleCount: 4`, `TRANSIENT_ATTACHMENT`, `storeOp: 'discard'`, `depthStoreOp: 'discard'`, `resolveTarget` present on every scale slot; zero `createTexture`, `createBuffer`, `createRenderPipeline`, `createRenderPipelineAsync`, or `createShaderModule` calls across 10 scale transitions, 60 parameter sweep frames, and 120 hot-path frames; zero hidden `frameBufferTarget` passes; single AgX + sRGB only in `fragment_KitPost_CompositeAgX`; 5 `textureSample` + 4 `textureLoad` + IGN in `fragment_KitPost_CatmullRomDitherOutput`; and 12-step loops in both FXAA fragment shaders.

## Analytical 4x MSAA RGSS Empty-Strip Table

WebGPU clamps `sampleCount` to `1` or `4` (`WebGPUUtils.getSampleCount`). Standard 4x RGSS places samples at `(-2,-6), (6,-2), (-6,2), (2,6) / 16` in framebuffer Y-down coordinates (`Three.js +rotZ` equals framebuffer `-angle`). Projecting samples onto line normal `n = (-sin theta, cos theta)` yields two exact empty-strip widths in input pixels:

- **Per-slice gap (`sliceMaxGap`):** largest normal gap inside one pixel column/row. A line narrower than this drops individual columns into dashes.
- **2D lattice gap (`2DMaxGap`):** largest normal gap across the entire 2D pixel lattice at rational slopes. A line narrower than this vanishes completely (`0%` hits across the whole screen) at bad sub-pixel phase.

| FB Angle (Three `rotZ`) | `sliceMaxGap` (in px) | `2DMaxGap` (in px) | Min Continuous Out Width (2D / Slice) at `1.0` | at `0.875` | at `0.75` | at `0.625` | at `0.5` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `0.0 deg` (`0.0`) | `0.2500` | `0.2500` | `0.250 / 0.250` | `0.286 / 0.286` | `0.333 / 0.333` | `0.400 / 0.400` | `0.500 / 0.500` |
| `-11.5 deg` (`+11.5`) | `0.3447` | `0.0981` | `0.098 / 0.345` | `0.112 / 0.394` | `0.131 / 0.460` | `0.157 / 0.551` | `0.196 / 0.689` |
| `+11.5 deg` (`-11.5`) | `0.3945` | `0.0981` | `0.098 / 0.395` | `0.112 / 0.451` | `0.131 / 0.526` | `0.157 / 0.631` | `0.196 / 0.789` |
| `+26.57 deg` (`-26.57`) | `0.5590` | `0.3354` | `0.335 / 0.559` | `0.383 / 0.639` | `0.447 / 0.745` | `0.537 / 0.894` | `0.671 / 1.118` |
| `45.0 deg` (`-45.0`) | `0.3536` | `0.3536` | `0.354 / 0.354` | `0.404 / 0.404` | `0.471 / 0.471` | `0.566 / 0.566` | `0.707 / 0.707` |
| `90.0 deg` (`-90.0`) | `0.2500` | `0.2500` | `0.250 / 0.250` | `0.286 / 0.286` | `0.333 / 0.333` | `0.400 / 0.400` | `0.500 / 0.500` |

- For a `0.55 out_px` line, input width is `0.550` at `1.0`, `0.481` at `0.875`, `0.413` at `0.75`, `0.344` at `0.625`, and `0.275` at `0.5`.
- **`scale = 0.75` clears the `2DMaxGap` at every angle** (`0.413 > 0.354` at `45 deg` and `> 0.335` at `26.57 deg`) and clears `sliceMaxGap` at `0 deg`, `+-11.5 deg`, `45 deg`, and `90 deg`.
- **`scale = 0.625` (`0.344`) drops below `45 deg` (`0.354`) and `11.5 deg` (`0.345`)**, producing `27 px` gaps at `45 deg` and `2 px` gaps at `11.5 deg` in GPU testing.
- **`scale = 0.5` (`0.275`) drops below both `45 deg` (`0.354`) and `26.57 deg` (`0.335`)**, causing both worst-case lines to vanish across all `161 px` at bad phase.

## Linear vs Perceptual Resolve and Upscale Findings

Evaluating exact `three.tsl.js` `agxToneMapping` + `sRGBTransferOETF` on `t * (12.0, 10.5, 9.0)` (`thinLine`) and `t * (3.2, 1.8, 0.7)` (`edgeBlade`) for `t in {0, 0.25, 0.5, 0.75, 1.0}` (`C = max(RGB) - min(RGB)`):

| Coverage `t` | `thinLine` Linear MSAA -> AgX+sRGB (`Y`) | `thinLine` Rev-TM Resolve (`Y` / HDR % kept) | `edgeBlade` Linear HDR -> AgX+sRGB (`Y` / `C`) | `edgeBlade` Post-AgX Lerp (`Y` / `C`) |
|---:|---:|---:|---:|---:|
| `0.00` | `0.000` | `0.000` (n/a) | `0.000 / 0.000` | `0.000 / 0.000` |
| `0.25` | `0.904` | `0.572` (**10.0%** HDR) | `0.675` / **`0.234`** (orange fringe) | `0.218` / **`0.038`** |
| `0.50` | `0.953` | `0.751` (**14.3%** HDR) | `0.784` / **`0.201`** (orange fringe) | `0.436` / **`0.077`** |
| `0.75` | `0.971` | `0.877` (**25.0%** HDR) | `0.839` / `0.174` | `0.654` / `0.115` |
| `1.00` | `0.982` | `0.982` (100.0% HDR) | `0.872` / `0.153` (ivory gold) | `0.872` / `0.153` |

1. **Why hardware linear MSAA4 resolve + tuned post-AgX FXAA beats custom tone-weighted resolve:**
   - Reversible tone-mapped resolve (`c / (1 + max(c))`) before bloom destroys **`75% to 90%`** of linear HDR energy on `0.25..0.75` coverage pixels (`2.68 -> 0.27`, `5.36 -> 0.77`), extinguishing sub-pixel thin-line bloom below `bloom.threshold = 1.0`.
   - `three.webgpu.js` hardcodes `primarySamples = 1` for color `RenderTarget`s (`WebGPUUtils.getTextureSampleData`) and never binds `msaaTexture` as `texture_multisampled_2d<f32>`. A custom resolve would require bypassing `WebGPUBackend`, setting `storeMultisampledColorBuffer: true` (losing `TRANSIENT_ATTACHMENT`), spilling `+66.35 MB` write + `66.35 MB` read = `+132.7 MB/frame` DRAM traffic at 1080p, plus an extra fullscreen pass.
   - Memoryless hardware linear MSAA4 resolve costs `+0 MB` DRAM spill, retains full thin-line bloom energy (`meanBloomHaloLin = 331.4`, cutting bloom phase flicker CV `2.9x` from `0.0035` to `0.0012` vs `0x` MSAA), and adds `< 0.01 ms` (`cleanDeltaP50 = -0.019 ms` paired vs `0x` MSAA).
   - **4x RGSS vs 64x SSAA sRGB ceiling at `scale = 1.0`:** because 4x RGSS samples sit inside `[-6/16, +6/16]` instead of `[-8/16, +8/16]`, 64x box-SSAA hits flanking `1/64` corner grazes (`12/64 = 0.188 -> 0.45 sRGB`), inflating 64x SSAA's sRGB integral by `+19.6%` even though both carry `99.9%` identical linear HDR energy (`5.878` vs `5.885`). Thus pure hardware 4x MSAA has a hard analytical sRGB ceiling of `0.836` (`0.832` measured on GPU), and our tuned 12-step FXAA (`subpix=0.0`) achieves `0.842` (`101.2%` of raw MSAA4, zero energy loss).
2. **Why post-AgX upscaling fixes the `edgeBlade` orange fringe and thin-line bloat:**
   - Solid `edgeBlade` (`(3.2, 1.8, 0.7)`) desaturates under AgX to ivory gold (`C = 0.153`). Interpolating linear HDR before AgX pushes edge pixels to `t = 0.25..0.50`, where AgX outputs saturated orange (`C = 0.234`, `1.53x` more saturated than the interior) across a 2 to 3 px band (`chromaExcessIntegral = 0.0835` vs `0.0300` SSAA) and bloats `thinLine` energy to `1.742x` SSAA (`FWHM = 1.79x`).
   - Running AgX at render resolution and upscaling in post-AgX sRGB cuts `edgeBlade` chroma excess `10.6x` (`0.0835 -> 0.0079`) and brings `thinLine` energy right onto SSAA (`0.948` at `0.875`, `1.058` at `0.75`).

## Attachment Formats and Apple Silicon TBDR Bandwidth

| Target | Resolution | Format (B/px) | DRAM Write MB | DRAM Read MB | Notes |
|---|---|---|---:|---:|---|
| Scene MSAA 4x Color (`1.0`) | 1920x1080 x4 | `rgba16float` (32) | **0.00** (memoryless) | **0.00** | `TRANSIENT_ATTACHMENT` + `storeOp: 'discard'` saves `66.35 MB` |
| Scene MSAA 4x Depth (`1.0`) | 1920x1080 x4 | `depth24plus` (16) | **0.00** (memoryless) | **0.00** | `TRANSIENT_ATTACHMENT` + `depthStoreOp: 'discard'` saves `33.18 MB` |
| Scene Resolve (`1.0`) | 1920x1080 | `rgba16float` (8) | 16.59 | 16.59 (+16.59 bloom) | On-tile TBDR hardware resolve straight to 1x HDR |
| Scene Resolve (`0.875`) | 1680x946 | `rgba16float` (8) | 12.71 | 12.71 (+12.71 bloom) | 23.4% less scene pixel traffic |
| Scene Resolve (`0.75`) | 1440x810 | `rgba16float` (8) | 9.33 | 9.33 (+9.33 bloom) | 43.8% less scene pixel traffic |
| Bloom Down `M0..M4` + Up `U3..U0` | 960x540..60x33 | `rgba16float` (8) | 11.03 | 12.41 | 9 fixed targets; skipped (`0 MB`) when `bloom.strength <= 0` |
| Tonemap (`tonemapRT`, `1.0`) | 1920x1080 | `rgba16float` (8) | 16.59 | 16.59 | Packs luma in `.a` for zero-cost FXAA |
| Tonemap + AA (`0.75`) | 1440x810 x2 | `rgba16float` (8) | 18.66 | 18.66 | Render-res FXAA before upscale saves `14.5 MB/frame` vs 1080p FXAA |
| Swapchain Canvas | 1920x1080 | `bgra8unorm` (4) | 8.29 | 0.00 | Opaque (`alpha = 1.0`), sRGB encoded once |

- **TBDR savings:** `storeMultisampledColorBuffer: false` and `storeMultisampledDepthBuffer: false` avoid **`99.5 MB/frame`** of 4x color+depth DRAM writes at 1080p (`56.0 MB/frame` at `0.75`).
- **Total color traffic (bloom OFF / bloom ON):** `1.0`: `74.6 / 114.7 MB/frame`; `0.75`: `64.3 / 97.1 MB/frame`.

## Measured Thin-Line, AA, Upscaler, Red-Control, and Scale-Floor Results

Measured in `docs/port/kit-post.json` against a converged equal-weight 64x Kensler-8x8 HDR SSAA ground truth over 16 normal-phase frames (`1/16 px` step). Visual crops are in `three/tests/post_scene/sheet.png` (24 tiles, 6x4, `rubric.md` unchanged; Row 2 `Scale 1.0 Ref` renders the 64x SSAA reference).

### Red-Control Metric Self-Tests (All Defects Fail Red, SSAA Passes Green)

| Control | `11.5 deg` Energy Ratio | Longest Gap px | FWHM Ratio | `edgeBlade` Chroma Excess (`delta` vs SSAA) | Bright Overshoot | Verdict |
|---|---:|---:|---:|---:|---:|---|
| 16x SSAA Self-Test vs 64x SSAA | `0.992` | `0` | `0.990` | `0.0301` (`-0.0001`) | `0.000` | PASS (green control) |
| Round 1 `0x MSAA + FXAA` (`1.0`) | **`0.146`** | **`18`** | `0.712` | `0.0000` | `0.000` | FAIL RED (dots/gaps) |
| Round 1 `0x + Lin Bilinear` (`0.75`) | **`0.856`** | **`3`** | `1.420` | `0.0525` (**`+0.0225`**) | `0.000` | FAIL RED (gaps + fringe) |
| Round 1 `0x + Lin Bilinear` (`0.5`) | `1.022` | **`6`** | **`1.982`** | `0.0866` (**`+0.0566`**) | `0.000` | FAIL RED (gaps + blur + fringe) |
| `MSAA4 + Lin Bilinear` (`0.75`) | **`1.742`** | `0` | **`1.792`** | `0.0835` (**`+0.0535`**) | `0.000` | FAIL RED (bloat + orange fringe) |
| Synthetic Wide Blur (`r = 3`) | `0.994` | **`28`** | **`2.894`** | n/a | n/a | FAIL RED (spread) |
| Synthetic Ringing (`0.7`) | n/a | n/a | n/a | `0.0431` (`+0.0131`) | **`0.071`** | FAIL RED (ringing) |
| Stock `FSR1Node` RCAS (`0.75`) | `1.755` | `0` | `1.769` | `0.0872` (`+0.0572`) | **`0.017`** | Ringing + linear fringe |

### Production AA and Thin-Line Suite (`createPost` at `1.0`, `0.875`, `0.75`)

| Mode / Case | Energy Ratio | Longest Gap px | FWHM Ratio | Phase CV | Centroid RMS px | `edgeBlade` cEx / Over / Rough |
|---|---:|---:|---:|---:|---:|---|
| **Prod `1.0` (`geom_11_5`)** | **`0.842`** | **`0`** | **`0.918`** | **`0.0033`** | **`0.049`** | **`0.0073 / 0.000 / 0.096`** |
| **Prod `0.875` (`geom_11_5`)** | **`0.948`** | **`0`** | **`1.106`** | **`0.0065`** | **`0.055`** | **`0.0059 / 0.000 / 0.106`** |
| **Prod `0.75` (`geom_11_5`)** | **`1.058`** | **`0`** | **`1.220`** | **`0.0028`** | **`0.088`** | **`0.0079 / 0.000 / 0.118`** |
| Prod `1.0 / 0.875 / 0.75` (`geom_45`) | `0.631 / 0.676 / 0.728` | **`0 / 0 / 0`** | `0.666..0.872` | `0.29..0.39` | `0.031..0.065` | n/a |
| Prod `1.0` (`geom_26_6`) | `0.625` | **`0`** | `0.768` | `0.315` | `0.106` | n/a |
| Prod `1.0` (`shader_11_5`, no MSAA effect) | `0.497` | **`0`** | `0.611` | `0.020` | **`0.158`** (vs `0.213` raw MSAA4: **-26%**) | n/a |
| AA None (`0x`) | `0.361` | `3` | `0.645` | `0.0118` | `0.184` | `0.0000 / 0.000 / 0.207` |
| AA MSAA4 (no FXAA) | `0.832` | `0` | `0.839` | `0.0045` | `0.136` | `0.0154 / 0.000 / 0.171` |
| AA SMAA | `0.321` | `3` | `0.647` | `0.0121` | `0.183` | `0.0000 / 0.000 / 0.099` |
| AA TRAA (cut-flushed) | `1.054` | `2` | `1.182` | `0.1404` | `0.145` | `0.0131 / 0.000 / 0.129` (`242/255` cut ghost, `135/255` smear) |

### Upscaler Comparison at `0.75` (All Fed Anti-Aliased `MSAA4` Input, vs 64x SSAA)

| Upscaler (`scale = 0.75`) | `11.5 deg` Energy Ratio | Gap px (`11.5` / `45` / `0.875 45`) | FWHM Ratio | PSNR dB | `edgeBlade` cEx / Over / Halo / Rough | Paired Clean Delta vs Bilinear |
|---|---:|---|---:|---:|---|---:|
| **Prod: AR-Catmull-Rom (FXAA before)** | **`1.058`** | **`0 / 0 / 0`** | **`1.220`** | **`28.80`** | **`0.0079 / 0.000 / 0.006 / 0.118`** | **`+0.048 ms`** |
| Post-AgX EASU-only (FXAA before) | `1.041` | `0 / 0 / 1` | `1.179` | `29.98` | `0.0098 / 0.000 / 0.009 / 0.112` | `+0.675 ms` |
| Post-AgX AR-Lanczos2 (FXAA before) | `1.061` | `0 / 0 / 0` | `1.220` | `28.85` | `0.0080 / 0.000 / 0.007 / 0.117` | `+0.307 ms` |
| Post-AgX Bilinear (FXAA before) | `1.013` | `0 / 0 / 0` | `1.291` | `27.83` | `0.0041 / 0.000 / 0.014 / 0.111` | `0.000 ms` |
| Linear-HDR Bilinear (FXAA after) | `1.742` | `0 / 0 / 0` | `1.792` | `23.37` | `0.0835 / 0.000 / 0.034 / 0.168` | n/a (orange fringe) |
| Stock `FSR1Node` (EASU+RCAS) | `1.755` | `0 / 0 / n/a` | `1.769` | `22.67` | `0.0872 / 0.017 / 0.031 / 0.206` | RCAS ringing + realloc |
| `TAAUNode` | `0.644` | `4 / n/a / n/a` | `1.363` | `24.42` | `0.0651 / 0.000 / 0.000 / 0.141` | `251/255` non-vel smear |

- **Why AR-Catmull-Rom (FXAA before) won over EASU-only:** AR-Catmull-Rom keeps `0 px` gaps on `45 deg` across all three kept scales (`1.0`, `0.875`, `0.75`), whereas EASU-only dipped `1 px` below the visibility floor on `45 deg` at `0.875`. It also runs `~5 to 14x` cheaper over bilinear (`+0.048..+0.255 ms` vs `+0.675..+0.776 ms`), lowers `edgeBlade` chroma excess and outer halo, and matches Lanczos2 PSNR (`28.80` vs `28.85 dB`) with 5 bilinear taps + 4 loads instead of 12 loads.

### Scaler Floor Decision (`MIN_SCALE = 0.75`)

Empirical sweep of the winning pipeline (`MSAA4 + 12-step render FXAA + post-AgX AR-Catmull-Rom`) across `[1.0, 0.875, 0.75, 0.625, 0.5]`:

| Scale | Render Size | Pixel Ratio | `11.5 deg` Energy / Gap / FWHM / CV | `45 deg` Gap | `26.6 deg` Gap | `edgeBlade` Roughness | Keep? |
|---:|---|---:|---|---:|---:|---:|---|
| `1.0` | `1920x1080` | `100.0%` | `0.842 / 0 px / 0.92 / 0.003` | `0 px` | `0 px` | `0.096` | Yes |
| `0.875` | `1680x946` | `76.6%` | `0.948 / 0 px / 1.11 / 0.007` | `0 px` | `1 px` | `0.106` | Yes |
| `0.75` | `1440x810` | `56.3%` | `1.058 / 0 px / 1.22 / 0.003` | `0 px` | `2 px` | `0.118` | **Yes (floor)** |
| `0.625` | `1200x676` | `39.1%` | `1.130 / 2 px / 1.36 / 0.017` | **`27 px`** | `2 px` | `0.147` | Dropped |
| `0.5` | `960x540` | `25.0%` | `1.123 / 3 px / 1.55 / 0.059` | **`161 px`** | **`161 px`** | `0.201` | Dropped |

- **Headroom trade-off:** raising `MIN_SCALE` from `0.5` to `0.75` (`DEFAULT_SCALES = [0.75, 0.875, 1.0]`) gives `1.78x` scene fragment headroom (`-43.75%` pixels) instead of `4.0x` (`-75%`), while cutting pre-allocated pool VRAM by `40%` (3 slots vs 5). Heavy volumetric passes (`monolith_weather`) already run their own internal half-res raymarch buffer with depth-aware upsample, keeping scene geometry and thin lines at `>= 0.75`.

## Per-Pass GPU Timings and Paired A/B Deltas (Provisional)

Machine state during final capture (`docs/port/kit-post.json`): `load_1m = 44.1 -> 46.0`, `fps_trustworthy = false` (concurrent Blender instances on the shared GPU). **All absolute ms below are provisional until an idle re-run.** Paired interleaved 40-frame A/B deltas (filtering uncontended pairs `< 5 ms`) and an earlier less-contended burst window (`load_1m = 70.1`, no active Blender render wave during `per_pass_timings`) are reported alongside the raw final run:

| Config (60 warmed frames) | `scene` ms | `bloom` ms | `composite` ms | `aa` ms | `upscale` / `output` ms | Raw Final `p50` ms (contended) | Uncontended Window `p50` ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| `scale 1.0`, bloom OFF | 3.37 / 0.14 | 0.00 | 4.03 / 0.36 | 0.00 | 0.00 / 5.11 (0.37) | 11.76 (provisional) | **0.86** (provisional) |
| `scale 1.0`, bloom `0.5` | 1.17 / 0.11 | 13.77 / 2.73 | 1.87 / 0.45 | 0.00 | 0.00 / 2.22 (0.48) | 3.71 (provisional) | **3.33** (provisional) |
| `scale 0.875`, bloom `0.5` | 1.77 / 0.08 | 36.24 / 1.69 | 5.56 / 0.31 | 6.30 / 0.32 | 6.65 / 0.58 | 47.95 (provisional) | **2.76** (provisional) |
| `scale 0.75`, bloom OFF | 3.73 / 0.09 | 0.00 | 3.69 / 0.22 | 4.87 / 0.18 | 6.19 / 0.49 | 18.12 (provisional) | **0.97** (provisional) |
| `scale 0.75`, bloom `0.5` | 2.71 / 0.08 | 37.59 / 1.67 | 5.83 / 0.22 | 6.29 / 0.20 | 6.90 / 0.42 | 53.91 (provisional) | **2.18** (provisional) |

- **Paired interleaved A/B deltas (`cleanDeltaP50Ms`, `< 5 ms` uncontended pairs, `docs/port/kit-post.json`):**
  - `MSAA4` vs `0x` at `1.0`: **`-0.0186 ms`** (`11/40` clean pairs; `+0.0035 ms` in 40/40 clean run)
  - `12-step` vs `6-step` FXAA at `1.0`: **`+0.0022 ms`** (`13/40` clean pairs; `-0.0194 ms` in 40/40 clean run)
  - `AR-Catmull-Rom` vs `Bilinear` at `0.75`: **`+0.0480 ms`** (`15/40` clean pairs; `+0.2554 ms` in 40/40 clean run)
  - `AR-Lanczos2` vs `Bilinear` at `0.75`: **`+0.3071 ms`** (`23/40` clean pairs; `+0.7157 ms` in 40/40 clean run)
  - `EASU-only` vs `Bilinear` at `0.75`: **`+0.6746 ms`** (`36/40` clean pairs; `+0.7757 ms` in 40/40 clean run)
  - `FXAA after` vs `FXAA before` (Catmull-Rom at `0.75`): **`+0.0856 ms`** (`17/40` clean pairs; `+0.3303 ms` in 40/40 clean run)

## WebGPU MSAA Capability Probe and `WKWebView` Verification Procedure

- **Why not `backend.compatibilityMode`:** `WebGPUBackend.init` only zeroes `renderer._samples` in compatibility mode and leaves `renderTarget.samples` untouched.
- **Runtime probe (`probeMsaaSupport` in `post.js`):** runs a `4x4` `rgba16float` (`sampleCount: 4`, `resolveTarget`, `storeOp: 'discard'`) + `depth24plus` (`sampleCount: 4`, `depthStoreOp: 'discard'`) pass inside `device.pushErrorScope('validation')` / `popErrorScope()`, first with `GPUTextureUsage.TRANSIENT_ATTACHMENT` (when defined) and falling back to non-transient MSAA4 or clean `samples: 0` (`subpixelBlending = 0.35`).
- **Observed on headless Chrome WebGPU (`apple / metal-3`, `compatibilityMode: false`):**
  - `GPUTextureUsage.TRANSIENT_ATTACHMENT = 32` (supported; both transient and non-transient MSAA4 probes pass with `error: null`).
  - `adapter.features` (26): `bgra8unorm-storage`, `chromium-experimental-sampling-resource-table`, `chromium-experimental-subgroup-matrix`, `clip-distances`, `core-features-and-limits`, `depth-clip-control`, `depth32float-stencil8`, `dual-source-blending`, `float32-blendable`, `float32-filterable`, `indirect-first-instance`, `primitive-index`, `rg11b10ufloat-renderable`, `shader-f16`, `subgroup-size-control`, `subgroups`, `texture-component-swizzle`, `texture-compression-astc`, `texture-compression-astc-sliced-3d`, `texture-compression-bc`, `texture-compression-bc-sliced-3d`, `texture-compression-etc2`, `texture-compression-unaligned`, `texture-formats-tier1`, `texture-formats-tier2`, `timestamp-query`.
  - `device.features` (20): all 20 standard features above (`timestamp-query` and `core-features-and-limits` included).
  - **Forced fallback test (`msaa_capability_probe_fallback_works`):** forcing two validation errors in `popErrorScope()` cleanly drops `createPost` to `samples: 0`, `supported: false`, `newGpuErrors: 0`, `sceneSampleCount: 1`, and renders valid frames at `1.0` and `0.75`.
- **`WKWebView` (`three-host`) check procedure (not yet run here; companion worker owns `three-host`):**
  1. Launch `three-host` against a built scene (`node three/kit/build.mjs three/kit/smoke`) with Web Inspector enabled or log `ctx.post.gpu.msaa` and `ctx.post.gpu.timestampSupported`.
  2. Confirm whether `GPUTextureUsage.TRANSIENT_ATTACHMENT` is defined in macOS WebKit WebGPU and whether `msaa.samples === 4` and `msaa.transientAttachment === true` (if WebKit omits `TRANSIENT_ATTACHMENT`, `probeMsaaSupport` still enables `samples: 4` with `discardMultisampled: true` -> `storeOp: 'discard'`; if WebKit rejects `rgba16float` 4x MSAA, confirm clean `samples: 0` fallback with zero `GPUValidationError`s).
  3. Confirm whether WebKit exposes `timestamp-query`; if absent, verify `scaler.js` falls back to `frameMs` (`17.5 ms` budget) with zero oscillation.

## Bloom, Dither, Cut, Motion, and Parity (Unchanged Passing Guarantees)

- **Jimenez 13-tap Karis bloom:** moving sub-pixel star variance drops to `1e-8` (`154x` lower than stock `BloomNode`'s `1.54e-6`), energy ratio across `radius 0..1` is `0.981` (`222.1 -> 231.2 -> 217.9`), and `NaN`, `+Inf`, `-1` impulses produce exact `0`.
- **Dither and black floor:** black-floor-safe IGN cuts dark `0..0.08` banding RMS `4.6x` (`0.2916 -> 0.0632`) with `0` leaked black pixels. Colour parity vs v0 stays `<= 1/255` undithered and `<= 1/255` dithered, with exact `(0, 0, 0, 255)` across all 518,400 black pixels.
- **Temporal safety:** `0/255` hard-cut ghosting, `0/255` strobe ghosting, and `0/255` non-velocity raymarched/vertex-displaced smear (vs TRAA `242/255` cut ghost, `135/255` smear; TAAU `251/255` smear).

## What Scenes Set in `ctx.post`

- `ctx.post.exposure` (number, default `1`): live AgX exposure uniform, zero recompiles.
- `ctx.post.bloom.strength` (number `>= 0`, default `0`): live bloom multiplier; `0` bypasses all 9 bloom passes.
- `ctx.post.bloom.radius` (number `0..1`, default `0.5`): live energy-conserving scatter + tent radius.
- `ctx.post.bloom.threshold` (number `>= 0`, default `1`): live soft-knee luminance threshold in linear HDR.
- `ctx.post.grade` (optional `(colorVec3) => colorNode`, default `null`): applied in linear HDR before bloom and composite. Set once in `scene.init(ctx)` and drive live changes through TSL `uniform(...)`s.
- Read-only telemetry on `ctx.post`:
  - `ctx.post.scale`: active internal resolution scale (`0.75` to `1.0`).
  - `ctx.post.gpu`: `{ timestampSupported, totalGpuMs, frameMs, scale, scaleLocked, msaa, passes: { scene, bloom, composite, aa, upscale, output }, resolvedCount }`.
- Query overrides: `?still=1`, `?fixed=1`, `?scale=0.75` lock scale (`[0.75, 1.0]`); `?budget=6.5` overrides GPU ms budget.

## Recommended `kit.js` Diff (Not Applied Here)

`post.js` works with unmodified `three/kit/runtime/kit.js`. Applying this 2-line diff avoids allocating an unused default MSAA canvas buffer and makes timestamp tracking explicit at renderer init:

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

1. **`WKWebView` (`three-host`) verification:** WebKit WebGPU support for `TRANSIENT_ATTACHMENT`, `rgba16float` 4x MSAA resolve, and `timestamp-query` still needs host-side verification via the procedure above once `three-host` lands WebGPU Syphon readback.
2. **Contended absolute GPU timings (`fps_trustworthy: false`):** `docs/port/kit-post.json` ran under `load_1m = 44.1 -> 46.0` with concurrent Blender instances. Re-run `node three/tests/kit_post_check.mjs` on an idle machine for authoritative absolute show-floor ms.
3. **Worst-case `26.57 deg` single-column RGSS coincidence below `1.0`:** at FB `+26.57 deg`, two 4x RGSS sample pairs coincide along slope `1/2` (`sliceMaxGap = 0.559 in_px`). At `scale = 1.0` the `0.55 px` line has `0 px` gap, while at `0.875` (`1 px`) and `0.75` (`2 px`) alternating single-column dips occur (never vanishing globally because `2DMaxGap = 0.335 < 0.413`). WebGPU caps MSAA at 4x, so this is a hardware sampling limit for `< 0.75 px` lines aligned to exact slope `+1/2` when scaled below `1.0`.
4. **Fullscreen raymarched hairlines below `1.0`:** hardware MSAA does not supersample interior fragment-shader lines. Shaders that draw sharp sub-pixel `step()` hairlines without `fwidth` analytical AA (like the synthetic `shader_11_5` stress case) rely on `fwidth` filtering (`horizon/shader.js` already uses `max(0.0085, fwidth * 1.12)`) when scaling below `1.0`.
5. **Visual review round 2:** `three/tests/post_scene/sheet.png` (24 tiles, SSAA 64x Row 2 ref) is ready for the kit session's `shot-reviewer` against unchanged `three/tests/post_scene/rubric.md`.
