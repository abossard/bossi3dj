# Shared Control Page, Check All, and Replay Conformance Notes

Measured on macOS (Apple M1 Max) through `tools/three_host.py`, `tools/chrome_shared.py`, and `tools/gpu_lock.py` on test ports (UDP 19201, HTTP 19210/19211, Syphon `THREE_TEST_*`). Every timing section records `load_1m` and `fps_trustworthy` from `tools/vj_status.py`.

## Page-to-Kit Control Plane Protocol

- **Unified ordered FIFO per slot** (`three/host/src/osc.rs`): UDP OSC packets and page actions (`set`, `hold`, `fire`, `defaults`) push into one bounded 4096-entry `OscQueue` as `SlotEvent`. UDP events keep their original `{addr, args, rx_ms}` JSON shape for backward compatibility with `"embedded"` and legacy scenes. Page commands serialize with `"op"` tags (`set`, `hold`, `fire`, `defaults`) in exact arrival order.
- **Generation gating** (`three/host/src/main.rs`, `three/kit/runtime/kit.js`): `osc_take` and `report_kit_state` check `generation`. Stale-generation pages receive empty batches without draining the new generation's queue, and their reports are discarded. `POST /api/scene` and `POST /api/reload` bump `generation` atomically first, abort any active `Check all`, stop the beat simulator, clear queued commands and kit state, and reset preview sequence state.
- **`controls.js` fixes** (`three/kit/runtime/controls.js`, pure under `node --test`):
  - `apply(messages, now)` processes interleaved OSC messages and `"op"` commands in arrival order after resetting per-frame `hits` and `peak`.
  - `fire(nameOrAddr, strength, now)` and `touch()` on trigger rows inject an atomic `[strength, 0]` edge (resetting stuck-high `prev` first) so rapid repeats never stick `prev` high.
  - `hold(nameOrAddr, false, now)` deletes both `held[name]` and `touched[name]` and restores buffered `music[name]`, so raising `/vj/takeover` later never resurrects a released row.
  - `hitsTotal` and `lastPeak` persist monotonically across frames so 10 Hz host polling is lossless for single-frame trigger edges.
- **10 Hz kit reporting and replay bridge** (`three/kit/runtime/kit.js`, `three/host/src/scene.rs`):
  - `kit.js` calls `report_kit_state` immediately on init (sending `scene_name`, `rows` metadata, initial values, and `replay` status) and at about 10 Hz afterwards without awaiting in the render loop.
  - `kit.js` keeps `osc_take` active while `?replay=` runs, merging recorded OSC messages with page `"op"` commands while ignoring ambient UDP OSC. Optional `&to=` and `&rate=` query parameters bound replay windows and speed without modifying `replay.js`.
  - `MultiSlotAssets` serves read-only replay files under `docs/port/osc/` (`docs/port/osc/<file>` or `__replay/<file>`), rejecting `..`, percent-encoded traversal, symlinks outside `docs/port/osc/`, and non-`.jsonl`/`.jsonl.gz` files. `on_web_resource_request` strips `Content-Encoding` on `.jsonl.gz` so `replay.js` receives raw gzip bytes for `DecompressionStream("gzip")`.
- **Contract enrichment** (`three/host/src/contract.rs`): built `dist/kit/rows.js` files hold only 6 bare fields. The host loads `osc/contract.json` once and enriches active rows with `group` (in `osc/contract.py` `GROUPS` order), `label`, `plain`, `stops`, `effect` (`three.effects[scene]`, then `three.effects["core"]`, then `plain`), and `kit_only` (`/vj/takeover`).
- **Host-side beat simulator** (`three/host/src/main.rs`): one condition-variable-parked background thread drives `/vj/beat`, `/vj/bass`, `/vj/level` as page touches and fires `/vj/shock` every `shock_every` beats while enabled, consuming zero CPU when off. Stopping sends explicit `hold(false)` commands on non-held beat/bass/level rows so Takeover releases cleanly.

## Per-Slot HTTP Control API

`three/host/src/http_api.rs` runs a fixed 4-worker pool per slot fed by a 32-connection bounded channel (returning `503` on saturation, never spawning unbounded threads) with per-response `Content-Type`.

Guards enforced on every route: `403` on missing or foreign `Host`, `415` on `POST` without `application/json`, `400` on unknown fields (`deny_unknown_fields`), malformed JSON, unknown addresses, triggers sent to `/api/set`, non-triggers sent to `/api/fire`, invalid BPM, or attempts to overwrite/delete `"defaults"`, `404` on unknown paths, `405` on wrong methods, and `409` on concurrent `POST /api/check`.

| Method | Path | Content-Type | Behavior |
|---|---|---|---|
| `GET` | `/`, `/index.html`, `/page.css`, `/page.js` | `text/html`, `text/css`, `application/javascript` | Serves the shared dark-booth control page from `three/kit/page/` (compiled-in fallback). |
| `GET` | `/api/state` | `application/json` | Existing daemon/metrics fields plus `kit` (enriched rows, sections, values, provenance, `hits_total`, `replay`), `sim`, `preview`, and `check` summary. |
| `GET` | `/api/frame.bmp` | `image/bmp` (or `204` / `503`) | Renews the 2 s preview lease and returns a 480x270 24-bit BMP encoded outside `publish_frame`. Returns `503` JSON (`reason: "sck_mode"`) in SCK mode. |
| `POST` | `/api/set` | `application/json` | `{"values": {addr: number}, "hold"?: bool}` queued into the unified slot FIFO. |
| `POST` | `/api/hold` | `application/json` | `{"addresses"?: [...], "on": bool}` holds or releases specific rows or all non-trigger rows. |
| `POST` | `/api/fire` | `application/json` | `{"address": "/vj/...", "strength"?: number}` injects an atomic `[strength, 0]` trigger edge. |
| `POST` | `/api/defaults` | `application/json` | Resets all rows to contract defaults and clears holds and Takeover timers. |
| `POST` | `/api/sim` | `application/json` | `{"on": bool, "bpm"?: 20..300, "shock_every"?: 0..64}` toggles host beat simulator. |
| `GET` | `/api/presets` | `application/json` | Lists built-in `["defaults"]` and saved presets scoped to the active scene. |
| `POST` | `/api/presets` | `application/json` | Saves a named scene preset atomically (`tmp` + rename), excluding triggers and rejecting `"defaults"`. |
| `POST` | `/api/presets/recall` | `application/json` | Recalls `"defaults"` or a saved preset of the active scene. |
| `POST` | `/api/presets/delete` | `application/json` | Deletes a saved preset of the active scene; rejects `"defaults"` with `400`. |
| `POST` | `/api/check` | `application/json` | Starts `Check all` (`409` if already running, `400` in SCK mode or non-kit scenes). |
| `GET` | `/api/check` | `application/json` | Returns live progress, idle floors, counts, and per-row verdicts. |
| `POST` | `/api/check/abort` | `application/json` | Aborts a running `Check all` and restores prior holds, values, and simulator state. |
| `POST` | `/api/scene`, `/api/reload`, `/api/quit` | `application/json` | Existing slot lifecycle endpoints; clear stale commands, kit state, preview, and checks. |

## Hot-Path Isolation Numbers

In `publish_frame`, preview capture checks one relaxed atomic 2 s demand lease (zero work when idle), rate-limits copies (100 ms for web preview, 14 ms during `Check all` bursts), copies a 4x4 strided 480x270 RGB downscale into a pre-allocated 388,800-byte buffer under `try_lock` (skipping the frame if contended), and encodes BMP on an HTTP worker thread.

Paired 60 s `syphon_probe monitor` run (`python3 three/tests/kit_page_test.py --monitor-seconds 60`, `three/kit/smoke`, 1920x1080 WebGPU IPC, `three-host` pid 3797):

| Phase (60 s) | `load_1m` before -> after | `fps_trustworthy` | Syphon fps | Missed vsyncs | `frame_interval_ms` p50 / p95 / p99 | Preview fps | `ipc_handler_ms` p50 / p95 / p99 |
|---|---|---|---|---|---|---|---|
| `baseline_before` | 178.8 -> 158.4 | `false` | 60.00 | 0 | 16.671 / 19.269 / 25.912 | 0.0 | 0.3743 / 0.6571 / 1.0569 |
| `page_live_preview` | 156.7 -> 121.6 | `false` | 60.00 | 0 | 16.681 / 19.099 / 22.762 | 9.87 | 0.3662 / 0.6235 / 0.9436 |
| `baseline_after` | 118.6 -> 100.1 | `false` | 60.01 | 0 | 16.674 / 19.145 / 23.032 | 0.0 | 0.3729 / 0.5699 / 0.8928 |

- Added missed vsyncs vs paired baselines: **0** (0 across all three 60 s windows).
- Hot-path `ipc_handler_ms` p50 stayed at **0.366 ms** during 9.87 fps live preview plus 5 Hz `/api/state` polling (baseline max 0.374 ms, matching the 0.35 ms baseline in `docs/port/kit-gpu-notes.md`).
- Zero CDP console, page, or HTTP errors during the 60 s live page phase.

## Dark-Booth UX Decisions and Visual Review

- **Palette and glare**: obsidian canvas (`#0c0e12`), slate panels (`#141820`), elevated cards (`#1b212c`), muted off-white primary text (`#dce2ec`), and restrained functional tints (cyan `#4ec9e1` for OSC, warm amber `#e8a849`/`#f2be42` for page/held, coral `#e06c64` for triggers). No pure-white halation or competing glow effects.
- **Non-color-only state**: every row displays an explicit uppercase text pill (`OSC`, `PAGE`, `HELD`, `DEF`) alongside a `tabular-nums` Takeover countdown (`18.4s`) interpolated smoothly between polls and a `>= 44x44 px` `H` hold toggle with `aria-pressed`.
- **Zero-fighting fader ergonomics**: range inputs call `setPointerCapture`, track per-row sequence numbers, in-flight `POST /api/set` counts, and a 500 ms settle window, coalesce pointer moves at 25 ms, flush final values immediately on `pointerup`/`change`, and blur on `wheel` to ignore accidental scroll-wheel nudges. Under 60 Hz UDP OSC flooding (`/vj/level = 0.05`), CDP `Input.dispatchMouseEvent` drag from 0.285 to 0.885 recorded **0 snap-backs** during drag and stayed locked at `[0.885, 0.885]` after release.
- **Safety**: `Reset defaults` and built-in preset `defaults` require a two-tap confirmation within 3.5 s.
- **Pinned booth rail**: the right rail pins the 16:9 live preview (fetched serially via `GET /api/frame.bmp`), Beat simulator, scene-scoped Presets, and `Check all` controls beside the scrollable control deck. Compact 1024 px rail spacing keeps all four rail panels above the 768 px fold.
- **DOM audit (`kit_page_test.py`)**: at both `1440x900` and `1024x768`, `overflow_px = 0`, 51/51 visible interactive targets `>= 44 px`, preview `480x270` loaded in viewport, all four source badges present, active countdowns present, 15/15 `Check all` rows rendered, and 0 console/page/HTTP errors.
- **Visual review (`shot-reviewer` against frozen `three/tests/page_shots/rubric.md`)**:
  - Round 1: 4/4 shots passed (`page_1440x900_deck.png`, `page_1440x900_check.png`, `page_1024x768_deck.png`, `page_1024x768_check.png`); noted right rail bottom clipping at 1024x768.
  - Round 2 (after tightening compact 1024 px rail spacing): **4/4 shots passed**, confirming the entire right rail fits above the fold at 1024x768 with zero clipping or overflow.

## Check All and Conformance Results

Full outputs live in `docs/port/kit-conformance-smoke.json` and `docs/port/kit-conformance-gravity_lattice.json`.

### `three/kit/smoke` (15 rows, `load_1m` 33.3 -> 31.2, `fps_trustworthy = false`)

- Overall conformance: **PASS** (`sweep_pass = true`, `replay_pass = true`, `pulse_pass = true`).
- Host `Check all` (4-frame average + 60 Hz burst, `NOISE_FACTOR = 2.5`): **3 effect** (`/vj/level` 420.0x, `/vj/beat` 3.83x, `/vj/shock` 8.53x), **1 kit_control** (`/vj/takeover`, verified behaviorally), **11 no_effect**, **0 errors** (0 false positives on the spinning torus).
- Direct `syphon_probe` sweep (`320x180`, 4 idle replicates, `NOISE_FACTOR = 2.0`): `/vj/level` 333.3x, `/vj/beat` 5.05x, `/vj/shock` 7.01x, `/vj/takeover` `kit_control` (verified); `/vj/strobe` hit a marginal 2.15x single-frame signed-bias peak from torus rotation angle while the other 10 unused rows stayed `<= 1.48x`.
- Recording replay (`three_show__synthetic_sim.jsonl.gz`, 10x rate, 49,553 matched messages): `/vj/drop` **5/5**, `/vj/shock` **38/38**, `/vj/hit` **0/0**, Syphon active (`max_delta.mad = 20.96`).
- Same-frame `1 -> 0` pulse conformance: **PASS** across `/vj/drop`, `/vj/shock`, `/vj/hit` for UDP single packets (3/3), UDP `#bundle` single (1/1), UDP `#bundle` double `[1, 0, 1, 0]` (2/2), page `POST /api/fire` burst (5/5), and `?replay=` `22..31 s` at 10x (`/vj/drop` 2/2, `/vj/shock` 2/2).

### `three/scenes/gravity_lattice` (21 rows, read-only staged, `load_1m` 34.8 -> 117.4, `fps_trustworthy = false`)

- Overall conformance: **PASS** (`sweep_pass = true`, `replay_pass = true`, `pulse_pass = true`), zero edits to `three/scenes/gravity_lattice/`.
- Recording replay (`three_show__synthetic_sim.jsonl.gz`, 10x rate, 71,481 matched messages): `/vj/drop` **5/5**, `/vj/shock` **38/38**, `/vj/hit` **0/0**, Syphon active (`max_delta.mad = 18.93`, `max_tile_delta = 122.82`).
- Same-frame `1 -> 0` pulse conformance: **PASS** across all 3 triggers and all ingress paths (exact match on every single check).

| Address | Kind | Syphon sweep (`320x180`, 2.0x) | Host Check all (`480x270`, 2.5x) | Quiesce (ms) |
|---|---|---|---|---|
| `/vj/level` | float | effect (27.34x bias) | effect (13.34x bias) | 5564 |
| `/vj/bass` | float | effect (2.11x bias) | no_effect (1.41x bias) | 6966 |
| `/vj/beat` | float | effect (3.64x frac) | no_effect (2.04x bias) | 6287 |
| `/vj/hue` | float | effect (2.32x frac) | no_effect (1.92x bias) | 6519 |
| `/vj/intensity` | float | effect (57.67x bias) | effect (25.51x bias) | 1343 |
| `/vj/strobe` | float | effect (4.15x frac) | effect (4.51x bias) | 6778 |
| `/vj/build` | float | effect (25.85x bias) | no_effect (1.74x tile) | 1315 |
| `/vj/breakdown` | float | effect (12.42x bias) | effect (7.23x bias) | 3351 |
| `/vj/drop` | trigger | effect (21.54x bias) | effect (14.06x bias) | 6705 |
| `/vj/drop_env` | float | effect (8.12x bias) | effect (6.14x tile) | 1369 |
| `/vj/cam` | int | effect (91.24x bias) | effect (49.66x bias) | 6231 |
| `/vj/cam_speed` | float | effect (4.58x bias) | no_effect (1.17x tile) | 6083 |
| `/vj/takeover` | float | kit_control (verified) | kit_control (verified) | 0 |
| `/vj/energy` | float | effect (21.47x bias) | effect (3.58x mad) | 6114 |
| `/vj/shock` | trigger | effect (13.45x bias) | effect (6.48x bias) | 7179 |
| `/vj/hit` | trigger | effect (9.81x bias) | effect (8.46x bias) | 6671 |
| `/vj/shear` | float | effect (22.66x bias) | effect (9.87x bias) | 2819 |
| `/vj/collapse` | float | effect (12.04x bias) | effect (6.87x bias) | 6447 |
| `/vj/datum` | float | effect (16.77x bias) | effect (13.96x bias) | 4732 |
| `/vj/glow` | float | effect (2.82x bias) | no_effect (2.02x bias) | 6921 |
| `/vj/key` | float | effect (53.75x bias) | effect (22.84x bias) | 6566 |

## Open Problems

1. **Machine load (`load_1m` 31 to 179, `fps_trustworthy = false`)**: concurrent scene-session work kept machine load above 10 during all measurements. Re-run `python3 three/tests/kit_page_test.py` on an idle machine (`load_1m < 10`) for authoritative idle-machine vsync jitter certification, although 0 missed vsyncs across all three 60 s phases already held under load > 100.
2. **Host `Check all` strided point-sampling vs thin drifting edges**: the host's fast 4x4 strided point-sample (`480x270`) aliases slightly on 1-2 px drifting basalt edges in `gravity_lattice`, raising `idle_host_steady.mad` to `2.51` compared to `1.09` on area-downsampled `320x180` Syphon grabs. That left 6 subtle controls (`bass`, `beat`, `hue`, `build`, `cam_speed`, `glow`) between `1.17x` and `2.04x` on host `Check all` (while all 20/20 cleared `2.0x` on area-downsampled `syphon_probe`). A 2x2 box filter during `Check all` captures (outside `publish_frame`, or only during `Check all` mode) would cut that idle aliasing noise in half without affecting the normal hot path.
3. **Preview in `sck` capture mode**: `publish_frame` does not run in `sck` mode, so `GET /api/frame.bmp` returns `503` (`reason: "sck_mode"`) and `POST /api/check` rejects with `400`. Supporting preview in `sck` mode would require reading back the `SCStream` `IOSurface` inside `syphon_bridge.m` under the same atomic demand lease.
4. **Built scenes using older `dist/kit/` copies**: scenes built before this change (such as `three/scenes/gravity_lattice/dist`) still contain an older `kit.js`/`controls.js` until rebuilt with `node three/kit/build.mjs`. `three/tests/kit_conformance.py` stages a temporary read-only copy overlaying the current kit runtime so it never modifies `three/scenes/**`.

## Exact Diffs for `three/kit/API.md`

```diff
--- a/three/kit/API.md
+++ b/three/kit/API.md
@@ -22,9 +22,12 @@
   - `?seed=7` sets `ctx.seed`. `?c=level:0.8,drop:1` sets controls as a page hold. `?fixed=1` runs live at a fixed 1/60 s.
   - `window.__kit` reports `backend` (`webgpu` or `webgl2`), `ready`, `frames`, `error`, `controls` and `post` (with `post.scale` and `post.gpu` timings).
   - `?replay=/docs/port/osc/show__drowning.jsonl.gz&from=60` feeds a recorded OSC stream (`.jsonl` or `.jsonl.gz`, the `tools/magic_osc_record.py` format) through the normal intake at its times, from song second `from` (default 0): what was recorded before `from` sets the controls first, without trigger edges. With `still=1&t=2` it steps 2 s at 1/60 s from there and holds the frame, so triggers give real `f.hits`. Serve the repo root to reach `docs/`: `python3 -m http.server -b 127.0.0.1 18080`, then `http://127.0.0.1:18080/three/scenes/<name>/dist/?...`.
+  - Inside `three-host`, `MultiSlotAssets` serves read-only recordings from `docs/port/osc/` directly, so `POST /api/scene` with `page_query: "replay=/docs/port/osc/<file>.jsonl.gz&from=0"` replays recordings with live Syphon output and host telemetry. Optional `&to=<sec>` and `&rate=<mult>` bound the window and playback speed.
 - Page checks and captures without a window: `python3 tools/chrome_shared.py start` starts or attaches to one shared headless Chrome with WebGPU (CDP on 127.0.0.1:19222; Playwright `connectOverCDP`, open and close your own tab). `node tools/chrome_page.mjs URL [--eval EXPR] [--png OUT.png]` does a one-shot check in it.
-- One `three-host` for everyone: never launch it yourself. `python3 tools/three_host.py start --slot NAME=SCENE_DIST,SYPHON_NAME,PAGE_PORT` starts it or attaches to the running one; `scene NAME DIR`, `reload NAME`, `status`, `grab NAME --out PNG`, `stop`. Its window is a 2x2 pt invisible accessory window that never takes focus. Page API per slot on its page port: `GET /api/state`, `POST /api/scene`, `POST /api/reload` (docs/port/kit-host-daemon-notes.md).
+- One `three-host` for everyone: never launch it yourself. `python3 tools/three_host.py start --slot NAME=SCENE_DIST,SYPHON_NAME,PAGE_PORT` starts it or attaches to the running one; `scene NAME DIR`, `reload NAME`, `status`, `grab NAME --out PNG`, `stop`. Its window is a 2x2 pt invisible accessory window that never takes focus.
+- Shared dark-booth control page per slot on `http://127.0.0.1:<PAGE_PORT>/`: serves enriched controls from `osc/contract.json`, live 480x270 preview (`GET /api/frame.bmp`), scene-scoped presets (`GET/POST /api/presets`, `/api/presets/recall`, `/api/presets/delete`), host-side beat simulator (`POST /api/sim`), control writes (`POST /api/set`, `/api/hold`, `/api/fire`, `/api/defaults`), and `Check all` (`POST /api/check`, `GET /api/check`, `POST /api/check/abort`) (docs/port/kit-page-notes.md).
 - Syphon out from the WebGPU page: pipelined readback of the canvas (`--capture-mode ipc`, the default). `sck` publishes only while the window is visible.
-- Kit smoke check: `python3 three/tests/kit_smoke.py`. The smallest scene on this API is `three/kit/smoke/scene.js`.
+- Kit checks: `python3 three/tests/kit_smoke.py`, `python3 three/tests/kit_page_test.py`, and `python3 three/tests/kit_conformance.py --scene <scene-dir>`. The smallest scene on this API is `three/kit/smoke/scene.js`.
 
 ## The scene module
@@ -117,6 +120,7 @@
 
 | Version | Date | Change |
 |---|---|---|
+| v0.6 | 2026-12-02 | Shared dark-booth control page, unified ordered OSC/page control plane, host beat simulator, live preview, `Check all`, replay host route, and `kit_conformance.py` (docs/port/kit-page-notes.md). |
 | v0.5 | 2026-12-02 | One long-lived `three-host` with slots, start-or-attach helper, Syphon out by WebGPU readback; `__kit.post`; build skips work folders. |
 | v0.4 | 2026-12-02 | Post round 2 (4x MSAA scene pass, FXAA after AgX, Catmull-Rom upscale, scale floor 0.75); `?replay=` of recorded OSC; shared headless Chrome. |
```
