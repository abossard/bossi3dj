# Kit Change Requests from `three/scenes/swarm`

All three requests from `three/kit` v0.5 are **done on `three/kit` v0.7** (verified on Apple M1 Max, macOS 27.2.1, Chrome WebGPU Metal 4, with all scene-side workarounds removed from `three/scenes/swarm/scene.js`). All measurements live in `three/scenes/swarm/tests/out/capture_report.json` and `three/scenes/swarm/tests/out/check_report.json`.

## 1. `three/kit/runtime/post/timing.js`: TBDR Multi-Pass Sum Inflation Traps Dynamic Scaler at `0.75` — **Done (kit v0.7)**

### Prior defect (kit v0.5)

On Apple Silicon TBDR, render passes in one frame overlap in flight. Kit v0.5 summed all 12 render passes (9 bloom passes alone summed to `21.4..23.6 ms`, giving `totalGpuMs = 29.4..36.5 ms`), trapping the dynamic scaler at its `0.75` floor for `595..600 / 600` frames.

### Verification on kit v0.7

Command:
```bash
python3 tools/gpu_lock.py run --owner scene-planet -- node three/scenes/swarm/tests/capture.mjs timing
```

600-frame live measurements (`load_1m = 36.0 -> 45.6`, `fps_trustworthy = false`):

| State | `fixed1080` `totalGpuMs` p50 / p95 (ms) | `fixed1080` `passes.scene` p50 / p95 (ms) | `fixed1080` `passes.compute` p50 / p95 (ms) | `unlockedLive` `totalGpuMs` p50 / p95 (ms) | `unlockedLive` `passes.scene` p50 / p95 (ms) | `unlockedLive` `passes.compute` p50 / p95 (ms) | Unlocked `post.scale` histogram (600 frames) |
|---|---:|---:|---:|---:|---:|---:|---|
| `calm` | `5.067 / 6.501` | `3.553 / 4.083` | `0.128 / 0.156` | `4.997 / 6.570` | `3.540 / 4.128` | `0.146 / 0.187` | `1.0: 600` |
| `build` | `5.150 / 6.862` | `3.473 / 4.044` | `0.128 / 0.171` | `5.166 / 6.846` | `3.462 / 3.996` | `0.146 / 0.201` | `1.0: 600` |
| `drop` | `5.097 / 7.327` | `3.492 / 3.978` | `0.142 / 0.217` | `5.037 / 7.092` | `3.450 / 3.938` | `0.160 / 0.234` | `1.0: 600` |
| `stress` | `5.067 / 6.993` | `3.475 / 3.831` | `0.128 / 0.182` | `5.117 / 6.778` | `3.497 / 3.968` | `0.142 / 0.205` | `1.0: 600` |

Span-based `totalGpuMs` (`4.98..5.17 ms` p50) stays strictly below the sum of stage passes (`13.62 ms` p50 in `live1120`) and below the `8.0 ms` scaler budget, so unlocked live mode holds native `1.0` scale for `600 / 600` frames across all four states (`0` scale transitions).

---

## 2. `three/kit/runtime/post/timing.js`: Unresolved `timestampQueryPool.compute` and Missing `passes.compute` — **Done (kit v0.7)**

### Prior defect (kit v0.5)

Kit v0.5 never resolved `backend.timestampQueryPool.compute`, omitted `passes.compute`, and overflowed the 2048-query pool after 1024 compute dispatches (`?still=1&t=30` left `computeQueryIndex = 1552` and `poolMapState = "pending"`).

### Verification on kit v0.7 (scene workarounds removed)

Command:
```bash
python3 tools/gpu_lock.py run --owner scene-planet -- node three/scenes/swarm/tests/capture.mjs audit
```

Observed results (`capture_report.json -> computeAudit`):

- **`?still=1&t=30` (1800 synchronous update steps):** `updateCalls = 1800`, `computeQueryIndex = 0`, `poolPending = false`, `poolMapState = "unmapped"`, `0` GPU/console errors, `0` `device.lost`. Kit v0.7 disables `trackTimestamp` during the still step loop.
- **1120 live frames (`?fixed=1`):** `maxQueryIdx = 0`, `resolvedCount = 1131`, `passesKeys = ["scene","bloom","composite","aa","upscale","output","compute"]`, `passesComputeP50Ms = 0.1265 ms`, `passesComputeP95Ms = 0.1319 ms`, `totalGpuP50Ms = 4.9818 ms` (vs `stageSumP50Ms = 13.6204 ms`), `maxFrameGapMs = 19.8 ms`, `0` post-init GPU allocations, `0` GPU/console errors.

---

## 3. `three/kit/runtime/kit.js`: Init Order Causes Lazy Frame-1 `timestampQueryPool.compute` Allocation — **Done (kit v0.7)**

### Prior defect (kit v0.5)

Kit v0.5 enabled `backend.trackTimestamp = true` inside `createPost()` after `scene.init(ctx)`, causing Frame 1 to lazily allocate `timestampQueryPool.compute` (`GPUBuffer` + `GPUQuerySet`) outside `init`.

### Verification on kit v0.7 (scene workarounds removed)

Kit v0.7 now enables `backend.trackTimestamp = true` before `scene.init(ctx)` and resolves both pools inside `createPost()`. With all manual `trackTimestamp` toggling and `cPool.resolveQueriesAsync()` removed from `scene.js`:

- **`frame1Pool`:** `hasComputePool = true`, `computeQueryIndexAtF1 = 0`, `passesKeys` includes `"compute"`, `0` post-init `createTexture`, `createBuffer`, `createComputePipeline`, `createRenderPipeline`, or `createShaderModule` calls across Frame 1..10, fixed state transitions, dynamic scale switches, and 1120 live frames.

