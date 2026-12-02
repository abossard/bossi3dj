# Long-Lived Multi-Slot three-host Daemon Notes

## Architecture

One `three-host` process holds one or more isolated slots. Each slot has its own `WebviewWindow`, `OscQueue`, `SyphonMetalServer`, publish mutex, rolling `MetricsCollector` (3600-frame ring buffers), `generation` counter, and HTTP control listener on `127.0.0.1:<PAGE_PORT>`.

- CLI: repeatable `--slot NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT` plus `--osc-port`, `--size`, `--capture-mode ipc|sck`, and `--window-state invisible|background|occluded|minimized|hidden|offscreen`. Single-slot `--syphon-name` and `--scene` remain supported as a shorthand.
- Capabilities (`three/host/capabilities/default.json`): updated `windows` to `["*"]` so every slot label gets `core:default` IPC permissions.
- Dynamic asset routing (`three/host/src/scene.rs`): `MultiSlotAssets` serves `tauri://localhost/__slot/<slot>/<gen>/...` over a WebGPU Secure Context. Changing `<gen>` on every scene switch or reload forces `WKWebView` to load fresh ES modules without cache reuse. Relative paths in `index.html` and `kit.js` work unchanged. Setting `dir` to `"embedded"` routes to the wrapped embedded proof scene assets.
- Generation gating (`three/host/src/main.rs`, `three/kit/runtime/capture.js`): `capture.js` reads `<gen>` from `location.pathname` and sends `x-generation` on `publish_frame`, `report_raf`, and `report_slot_info`. The host drops stale-generation IPC frames and reports immediately. On `pagehide` and `beforeunload`, `capture.js` disposes capture buffers, post targets, and the outgoing `GPUDevice`.
- Syphon server stability: each slot keeps its `SyphonMetalServer` alive across `POST /api/scene`, `POST /api/reload`, and runtime `ipc <-> sck` changes. External Syphon clients observe an unchanged server UUID (`syphon_uuid`).
- Single UDP fan-out: one UDP thread binds `127.0.0.1:<osc_port>`, decodes each OSC 1.0 packet or bundle once, and pushes arrival-ordered clones into every slot's bounded 4096-message `OscQueue` independently.

## Per-Slot HTTP Control API

Each slot binds `127.0.0.1:<PAGE_PORT>` on a dedicated listener thread with 2 s socket timeouts and a 64 KiB body limit. Percentile distributions are sorted lock-free outside `slot.metrics.lock()` and cached for 250 ms while scalar frame and OSC counters update on every call.

| Endpoint | Behavior |
|---|---|
| `GET /api/state` | Returns host identity (`pid`, `binary_path`, `binary_mtime`, `osc_port`, `slots`), slot `scene_dir`, `generation`, `capture_mode`, `page_query`, `page_report`, `syphon_name`, `syphon_uuid`, `frames`, `total_frames_published`, rolling `fps`, `backend`, `window_state`, rolling capture stats, OSC counts, and recent errors. |
| `POST /api/scene` | Accepts JSON with `dir` (validated directory containing `index.html`, canonicalized, no `..`, or `"embedded"`) plus optional `capture_mode`, `page_query`, `page_report`, and `window_state`. Increments `generation`, toggles `SCStream` if `capture_mode` changed, navigates the slot webview on the main thread without opening a window or taking focus, and returns the new `generation`. |
| `POST /api/reload` | Increments `generation` and navigates to the fresh generation URL without taking focus. |
| `POST /api/quit` | Returns `200`, wakes HTTP listeners, stops SCK and Metal queues, frees callback contexts, and exits cleanly. |

Guards on every slot port:

- `403`: missing or non-loopback `Host` header (for example `evil.example`).
- `415`: `POST` without `application/json` media type (`application/json; charset=utf-8` is accepted).
- `400`: unknown JSON fields (`#[serde(deny_unknown_fields)]`), malformed JSON, empty `dir`, traversal `..`, or missing `index.html`.
- `404`: unknown path.

## Helper Contract (`tools/three_host.py`)

- Subcommands: `start --slot ...`, `scene SLOT DIR`, `reload SLOT`, `status`, `stop`, `grab SLOT --out PNG`.
- `start` acquires an exclusive `fcntl.flock` lockfile per port set so concurrent callers serialize and attach to one host PID.
- On attach, `three_host.py` probes `GET /api/state` on every requested slot, verifies `pid`, `osc_port`, slot names, Syphon names, and `binary_mtime` freshness, fails loudly on port collision or incompatible topology, and switches mismatched slot settings via `POST /api/scene`.
- Launches `three-host` via double-fork with stdout and stderr redirected to `/tmp/bossi3dj-three-host/host-<osc_port>.log` (never an unread pipe, and never leaving zombie children in the caller process).
- Migrated callers: `three/tests/kit_smoke.py`, `three/tests/benchmark_paths.py`, `three/tests/kit_host_daemon_test.py`, and `three/tests/kit_capture_measure.py`.

## Window-State Matrix and Focus Findings

Measured by `python3 three/tests/kit_host_daemon_test.py` (data in `docs/port/kit-host-daemon.json`, macOS 27.2.1 on Apple M1 Max, two active 1080p WebGPU `ipc` slots, `load_1m` 33.5 to 69.0, `fps_trustworthy = false`).

| Window state | `NSWindowOcclusionStateVisible` | Offscreen / Mini | Logical pt | Probe fps (10 s) | Missed 60 Hz vsyncs | Interval p50 / p99 (ms) | Stole focus |
|---|---|---|---|---|---|---|---|
| `invisible` (2x2 pt, `alpha=0.0`, `NSFloatingWindowLevel`, click-through) | `true` | `false` / `false` | `2x2` | **58.76** | 12 | 16.07 / 39.95 | `false` |
| `background` (64x36 pt, `orderBack`, un-occluded) | `true` | `false` / `false` | `64x36` | **60.13** | 0 | 16.39 / 32.05 | `false` |
| `occluded` (64x36 pt covered by separate non-activating window) | `false` | `false` / `false` | `64x36` | **0.0** | 603 | n/a | `false` |
| `hidden` (`orderOut:`) | `false` | `false` / `false` | `64x36` | **0.0** | 602 | n/a | `false` |
| `offscreen` (outside every `NSScreen.frame`) | `false` | `true` / `false` | `64x36` | **0.0** | 602 | n/a | `false` |
| `minimized` (`miniaturize:`) | `false` | `false` / `true` | `64x36` | **0.0** | 603 | n/a | `false` |

Key findings:

- Focus and Dock behavior: `NSApplicationActivationPolicyAccessory`, `activate_ignoring_other_apps(false)`, `.visible(false)`, `.focused(false)`, `.focusable(false)` (`TaoWindow` returns `NO` from `canBecomeKeyWindow` and `canBecomeMainWindow`), `ignoresMouseEvents = YES`, and removal of `orderFrontRegardless` kept `NSWorkspace.sharedWorkspace.frontmostApplication` unchanged (`Ghostty`, pid `62558`) across cold start, sequential and 3-way concurrent attach, scene switch, reload, and all 6 window states. `CGWindowListCopyWindowInfo` reported one `three-host` PID and exactly one on-screen window per slot (2 total for two slots, plus one `is_onscreen: false` 500x500 WebKit backing helper).
- WebKit occlusion throttling: even with `BackgroundThrottlingPolicy::Disabled` (`WKInactiveSchedulingPolicy::None`), `WKWebView` ties `requestAnimationFrame` strictly to `NSWindowOcclusionStateVisible`. Whenever `occlusionState` loses `NSWindowOcclusionStateVisible` (`occluded`, `hidden`, `offscreen`, `minimized`), `rAF` pauses completely (0 fps). A synthetic 60 Hz `setTimeout` shim in a hidden window still ran throttled at 11.9 to 13.7 fps because WebKit demotes occluded `WebKit.WebContent` and `WebKit.GPU` processes.
- Real desktop occlusion hazard for `background`: during a two-slot test with `background` windows at `(24, 24)` and `(104, 24)`, slot B fell underneath the user's active window, turned `occluded = true`, and stalled to 0 fps.
- Default choice (`invisible` for `ipc`, `background` with `exact_backing` for `sck`): a 2x2 pt window with `alphaValue = 0.0`, `ignoresMouseEvents = YES`, `canBecomeKeyWindow = NO`, and `NSFloatingWindowLevel` at screen origin `(sf.origin.x, sf.origin.y)` draws zero visible pixels, never steals focus or mouse events, keeps `NSWindowOcclusionStateVisible = true` when normal user windows cover the desktop, and holds 59.85 fps baseline (p50 16.62 ms, p99 26.95 ms) at 1080p WebGPU. In `sck` mode, the host automatically requires `alphaValue = 1.0`, `NSNormalWindowLevel`, and exact 1920x1080 backing pixels (`960x540` pt on 2x Retina) so ScreenCaptureKit has an unscaled visible backing store to capture.

## Polling, Dual-Slot Switching, and Teardown

- Dual-slot OSC fan-out: sending `/vj/level` 0.0 then 1.0 once to UDP `19201` drove both `THREE_TEST_A` and `THREE_TEST_B` from center luma `0.0` to `0.7915`.
- Slot isolation on scene switch: `POST /api/scene` switched slot B from `smoke/dist` to `webgpu_probe/dist` (`generation` 1 -> 2, full mean luma `0.0192` -> `0.1257`, identical `syphon_uuid`), while slot A stayed at 58.82 fps (p50 16.27 ms, 9 missed vsyncs over 8 s at `load_1m = 69`).
- 20 Hz concurrent `GET /api/state` polling (60 s at `load_1m` 66.2 -> 40.0, two active 1080p WebGPU slots): baseline achieved 59.85 fps (9 missed vsyncs, p50 16.62 ms, p99 26.95 ms); 20 Hz polling (1208 requests, 0 errors, 0 occlusion drops, poll latency p50 1.05 ms / p99 9.06 ms) achieved 58.41 fps (96 missed vsyncs, p50 16.65 ms, p99 37.253 ms). Before moving percentile sorting out of the lock and caching distributions for 250 ms, 20 Hz polling spawned a thread per request and sorted 39,600 floats under `slot.metrics.lock()`, causing multi-second stalls.
- Clean teardown: `POST /api/quit` stopped `three-host` gracefully (`forced = false`) with zero orphan `WebKit.GPU` or `WebKit.WebContent` processes and zero bound ports on UDP `19201`, TCP `19210`, and TCP `19211`.

## Open Problems

1. Machine load (`load_1m` 33 to 75, `fps_trustworthy = false`): concurrent background Chromium/Copilot work added scheduling jitter; re-run the 60 s 20 Hz polling comparison on an idle machine (`load_1m < 10`) to confirm exact zero added missed vsyncs under idle load.
2. Full-screen macOS Spaces: an `NSFloatingWindowLevel` window stays visible over maximized normal windows, but macOS native full-screen Spaces isolate floating windows unless the show stays on the desktop Space.
3. ScreenCaptureKit (`sck`) cannot use the 2x2 pt `invisible` state because `SCStream` captures window backing pixels; `sck` requires an exact 1920x1080 opaque window.
