# Kit Change Requests from `three/scenes/swarm`

Mechanical reproducers and exact measurements gathered against `three/kit` v0.5 on Apple M1 Max (macOS 27.2.1, Chrome WebGPU Metal 4). All data is saved in `three/scenes/swarm/tests/out/capture_report.json`.

## 1. `three/kit/runtime/post/timing.js`: TBDR Multi-Pass Sum Inflation Traps Dynamic Scaler at `0.75`

### Observed defect

On Apple Silicon TBDR, render passes in one frame overlap in flight, so each pass timestamp (`endOfFragment - startOfVertex`) spans overlapping earlier work (`docs/port/kit-gpu-notes.md`). `timing.js` sums every pass duration linearly:

- Inside `readFrameFromPool` (lines 118-137):
  - `bloomMs += d` sums all **9 separate bloom render passes** (`5` downsample + `4` upsample).
  - `telemetry.totalGpuMs = sceneMs + bloomMs + compositeMs + aaMs + outputMs` sums all **12 passes** at `scale = 1.0` (`13` passes at `scale < 1.0`, where `output` splits into `aa` + `upscale`).

Note that replacing only the final line with `Math.max(sceneMs, bloomMs, compositeMs, aaMs, outputMs)` (the draft diff in `docs/port/kit-gpu-notes.md`) is **not sufficient** when bloom is active, because `bloomMs` itself sums 9 overlapping passes (`21.4..23.6 ms`) and still exceeds the `8.0 ms` GPU budget by nearly 3x.

### Mechanical reproducer and evidence

Command:
```bash
python3 tools/gpu_lock.py run --owner scene-planet -- node three/scenes/swarm/tests/capture.mjs timing
```

600-frame live measurements (`load_1m = 38.8 -> 23.8`, `fps_trustworthy = false`):

| Mode / State | `passes.scene` p50 (ms) | `compute` ts p50 (ms) | Full-frame `onSubmittedWorkDone` wall p50 (ms) | `passes.bloom` p50 (ms, 9-pass sum) | `timing.js` `totalGpuMs` p50 (ms) | Unlocked `post.scale` histogram (600 frames) |
|---|---:|---:|---:|---:|---:|---|
| `calm` (`scale=1.0` vs unlocked) | `3.335` / `3.271` | `0.125` | `6.8` | `23.633` | `32.538` / **`36.548`** | `0.875: 4, 0.75: 596` |
| `build` (`scale=1.0` vs unlocked) | `3.195` / `3.307` | `0.124` | `6.6` | `22.685` | `30.889` / **`36.479`** | `0.875: 5, 0.75: 595` |
| `drop` (`scale=1.0` vs unlocked) | `3.224` / `3.176` | `0.126` | `6.6` | `21.950` | `30.188` / **`33.744`** | `0.875: 4, 0.75: 596` |
| `stress` (`scale=1.0` vs unlocked) | `3.161` / `3.173` | `0.126` | `6.5` | `21.417` | `29.409` / **`32.144`** | `0.75: 600` |

Because `scale < 1.0` adds a 13th render pass (`aa` + `upscale`), dropping to `0.75` actually **increases** `timing.js`'s `totalGpuMs` by `+3 to +4 ms` (`32.5 -> 36.5 ms`), permanently trapping the scaler at `0.75` even though true `scene + compute` GPU cost is `3.3..3.5 ms` and the entire frame completes in `6.5..6.8 ms` wall clock.

### Requested kit change

1. Do not sum overlapping render-pass durations on Apple Silicon TBDR (neither across stages nor across the 9 bloom passes).
2. Prefer computing true frame GPU envelope `max(endTime) - min(startTime)` across all timestamp pairs of `targetFrame` (or at minimum taking `Math.max` over individual pass UID durations rather than summing `bloomMs` and `totalGpuMs`).

---

## 2. `three/kit/runtime/post/timing.js`: Unresolved `timestampQueryPool.compute` and Missing `passes.compute`

### Observed defect

`timing.js` enables `backend.trackTimestamp = true` globally on `WebGPUBackend`, which causes every `renderer.compute(...)` call to allocate 2 timestamp slots in `backend.timestampQueryPool.compute` (`maxQueries = 2048` = `1024` dispatches). However, `timing.js` only ever resolves `backend.timestampQueryPool.render`:

- `backend.timestampQueryPool.compute` is never resolved by the kit.
- `window.__kit.post.gpu.passes` exposes only `["scene", "bloom", "composite", "aa", "upscale", "output"]` and omits `compute`.
- After 1024 compute dispatches (17.1 s at 60 Hz, or step 1025 of `?still=1&t=30`), `WebGPUTimestampQueryPool.allocateQueriesForContext` triggers an unawaited emergency `resolveQueriesAsync()` of all 1024 accumulated entries in one frame.

### Mechanical reproducer and evidence

Command:
```bash
python3 tools/gpu_lock.py run --owner scene-planet -- node three/scenes/swarm/tests/capture.mjs audit
```

Observed results (`capture_report.json -> computeAudit`):

- **Without scene workaround (`?no_compute_pool_fix=1&still=1&t=30`, 1800 synchronous dispatches):**
  - Crossed the 1024-dispatch cap mid-loop, triggering an unawaited `resolveQueriesAsync()` while the synchronous `while` loop continued.
  - At loop end: `updateCalls = 1800`, `computeQueryIndex = 1552`, `poolPending = true`, `poolMapState = "pending"` (result buffer left pending with 776 unresolved dispatches; zero WebGPU validation errors on Chrome Metal 4).
- **Without scene workaround (`?no_compute_pool_fix=1&fixed=1`, 1120 live frames):**
  - `maxQueryIdx = 2048`, `wrapCount = 1`, `finalQueryIdx = 214`, `maxFrameGapMs = 20.8 ms`, `passesKeys = ["scene","bloom","composite","aa","upscale","output"]` (no `compute`).
- **With `swarm`'s scene-side workaround (non-blocking resolve every 8 live frames; index guard in `still` loops):**
  - `still=1&t=30`: `computeOverflowPrevented = 1`, zero pending resolve stall, zero GPU errors.
  - `1120` live frames: `maxQueryIdx = 14`, `computeResolvedCount = 141`, `computeGpuMs = 0.089..0.126 ms`, zero GPU errors, zero post-init allocations.

### Requested kit change

1. Resolve `backend.timestampQueryPool.compute` alongside `render` inside `timing.js`'s `endFrame()` and `resolveNow()`.
2. Report `passes.compute` in `ctx.post.gpu.passes` and include compute work in total frame GPU accounting.
3. Pause or avoid overflowing `trackTimestamp` during synchronous `?still=1&t=T` step loops in `kit.js` (where hundreds or thousands of `scene.update(f)` calls run before the first `post.render()`).

---

## 3. `three/kit/runtime/kit.js`: Init Order Causes Lazy Frame-1 `timestampQueryPool.compute` Allocation

### Observed defect

`three/kit/runtime/kit.js` calls `await scene.init(ctx)` on line 78 **before** `await createPost(...)` on line 79 sets `backend.trackTimestamp = true`. Any scene that pre-compiles compute pipelines during `init(ctx)` runs them while `trackTimestamp === false`, so `WebGPUBackend` does not construct `timestampQueryPool.compute` until Frame 1's first `update(f)` call, creating 1 `GPUQuerySet` and 2 `GPUBuffer`s (`buffer_timestamp_resolve_compute`, `buffer_timestamp_result_compute`) after `init(ctx)`.

### Current scene-side workaround

`three/scenes/swarm/scene.js` temporarily enables `backend.trackTimestamp = true` during `init(ctx)` when `backend.hasFeature("timestamp-query")` is true, warms `initCompute` and `updateCompute`, resolves the pool, and restores `backend.trackTimestamp`. This reduces post-init `createBuffer` calls on Frame 1 and across 1,120 live frames to `0`.

### Requested kit change

Set `backend.trackTimestamp = true` (when `timestamp-query` is supported) before calling `scene.init(ctx)`, or expose a `ctx.precompileCompute(node)` helper so compute scenes get zero-allocation hot paths without touching `renderer.backend.trackTimestamp`.
