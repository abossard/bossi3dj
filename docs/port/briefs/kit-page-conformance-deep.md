### 1. What a top professional would do here that your prompt does not ask for

- **Fix ordering and edge bugs in `controls.js` before adding IPC.** Currently `apply()` clears `hits` and `peak` at its start, so calling `touch()` before `apply()` erases triggers. Also `touch()` leaves `prev[name]` high on a trigger, which blocks a second fire, and `hold(name, false, now)` leaves `touched[name]` set, so raising `/vj/takeover` can re-lock a released row. Unify OSC and page actions (`set`, `hold`, `release`, `fire` as an atomic `[strength, 0]` pair) into one ordered FIFO stream per slot.
- **Gate control IPC by `generation` and report monotonic trigger counts.** Tag both outbound commands and inbound 10 Hz reports with `generation`, and drain stale commands on scene switch or reload. Report cumulative per-trigger edge counts (`hits_total`), because 10 Hz polling misses five of every six single-frame `f.hits` pulses.
- **Remove head-of-line blocking and hot-path work in `three-host`.** `http_api.rs` uses one blocking accept loop per slot with 2 s timeouts and hardcodes JSON headers; one slow preview fetch stalls fader writes. Use bounded concurrency and per-response `Content-Type`. In `publish_frame`, gate preview capture with an atomic 2 s demand lease, take a strided downscale under `try_lock` (skip if busy), encode outside `publish_frame`, and return an explicit status in `sck` mode instead of blank pixels.
- **Run the beat simulator in the host, not in the browser.** Chrome throttles `setInterval` to 1 Hz in background tabs, so a browser simulator breaks when you switch to Magic. Run it on a host timer, expose its state in `/api/state`, and release simulated rows cleanly on stop.
- **Enrich control metadata on the host and scope presets per scene.** Built `dist/kit/rows.js` files hold only 6 bare fields and omit `group`, `label`, `plain`, `stops`, and `three.effects`. Read `osc/contract.json` in `three-host` to enrich active rows. Scope presets per scene, exclude triggers, protect built-in `"defaults"`, and write them atomically.
- **Eliminate fader snap-back and dark-booth input errors.** A `dragging` flag still snaps back after `pointerup` when an in-flight `/api/state` poll arrives 100 ms later. Use `setPointerCapture` plus a per-row monotonic sequence or settle window, coalesce continuous moves without dropping triggers or the final resting value, add two-tap arming on destructive resets, and ignore accidental scroll-wheel edits on range inputs.
- **Design `Check all` for live animated scenes that have no clock freeze.** `smoke` rotates its ring every frame, and `gravity_lattice` runs 5 continuous drift periods with 88% black pixels, `sin(hue * 2*pi)` zeros at `0 / 0.5 / 1`, a 16 ms strobe peak cap with a 280 ms lockout, and a 2 to 5 s calving hysteresis above `collapse = 0.58`. Measure matched-interval interleaved A/B/A pairs, use RGB channel MAD plus localized 16x9 max-tile delta, changed-pixel share, and signed channel bias, sweep quadrature points (`0, 0.25, 0.5, 0.75, 1`) and discrete integers, capture a peak burst for triggers and impulses, quiesce between rows, and classify kit-only rows (`/vj/takeover`) separately from scene rows.
- **Bridge `?replay=` inside `three-host` and check all three pulse paths.** `MultiSlotAssets` sandboxes reads to `<scene>/dist/`, so `replay.js` fails with 404 when it fetches `/docs/port/osc/...` from `tauri://localhost`. Expose a validated read-only route in `scene.rs` so unmodified `replay.js` loads `.jsonl.gz` files, report replay progress from `kit.js`, and test same-frame `1 -> 0` pulses on UDP (single packets and `#bundle` bursts), page `POST /api/fire`, and `?replay=`.

### 2. The rawest material they would start from

- **`osc/contract.json` and `osc/contract.py`** instead of `osc/CONTROLS.md`: exact fields (`group`, `label`, `plain`, `stops`, `three.scenes`, `three.effects`, `GROUPS` order, `direction`).
- **Built `three/kit/smoke/dist/kit/rows.js` and `three/scenes/gravity_lattice/dist/kit/rows.js`**: proves existing `dist/` folders carry only 6 fields per row.
- **`three/scenes/gravity_lattice/control.js`, `three/scenes/gravity_lattice/scene.js`, `three/scenes/gravity_lattice/out/check_report.json`, and `three/kit/smoke/scene.js`**: exposes live autonomous motion, 88% dark pixels, quadrature-sensitive hue, 16 ms strobe cap, 5 s calving hysteresis, and unused kit rows.
- **Raw recordings `docs/port/osc/show__drowning.jsonl.gz` and `docs/port/osc/three_show__synthetic_sim.jsonl.gz` plus `tools/three_show_sim_record.py` and `three/scenes/gravity_lattice/tools/osc_profile.drowning.json`**: shows 261,523 messages at 100+ Hz with `pre_roll_s: 3.0`, 120 `/vj/shock` edges, and 138 s at 60 fps.
- **`three/host/src/{main,http_api,osc,scene,syphon}.rs` and `three/host/native/syphon_bridge.m` (`publishFrame:`)** instead of daemon notes: shows the single-threaded HTTP loop, `MultiSlotAssets` sandbox, and the exact raw byte buffer in `publish_frame`.
- **`three/kit/runtime/{controls,kit,replay}.js` and `tools/chrome_page.mjs`**: exposes the `apply()`/`touch()` bugs, `?replay=` skipping `osc_take`, and `chrome_page.mjs` waiting for `window.__kit?.ready` (which does not exist on the control page).
- **`blender/scenes/{synthwave_check.py,synthwave_control.html,syphon_out.py}`, `godot/colossus/io/{control_server.gd,control_page.html}`, and `.impeccable/config.json`**: confirms `.impeccable/` holds only a linter ignore list, not a design guide, and shows how earlier booth pages gated preview readback and multi-metric diffs.

### 3. Specific methods and tools they would use

- **Parameterized state-machine tests (`node --test`, `cargo test --offline`)**: test interleaved `(osc, set, hold, release, fire)` ordering, double-fire triggers, `/vj/takeover` changes after release, generation rejection, bounded HTTP concurrency, `409` conflicts, and atomic preset storage.
- **Paired hot-path measurement (`syphon_probe monitor` + `GET /api/state` + macOS `sample`)**: run off -> on -> off 60 s windows inside `tools/gpu_lock.py`, checking both external `missed_vsyncs` / `frame_interval_ms` and internal `ipc_handler_ms` (0.35 ms p50 baseline), `ipc_metal_ms`, and drop counts.
- **Statistical A/B/A pixel attribution**: matched-$\Delta t$ idle replicates (at least 3 pairs), multi-frame averaging for steady rows, peak-over-window bursts for triggers and impulses, and 4 RGB metrics (channel MAD, 16x9 max-tile delta, changed-pixel share above dither floor, signed channel bias).
- **Direct CDP automation on `tools/chrome_shared.py` (`127.0.0.1:19222`)**: inject real `Input.dispatchMouseEvent` drags while flooding the same row at 60 Hz over UDP 19201, verify zero snap-back during and after release, check live changing preview pixels, check computed layout invariants at 1440x900 and 1024x768 (zero horizontal overflow, >= 44 px targets, WCAG contrast, zero console errors), and capture populated screenshots for `shot-reviewer`.
- **Independent recording oracle in `kit_conformance.py`**: parse `.jsonl.gz` directly to count expected rising edges and value ranges per row, then compare them against cumulative `hits_total` counters and `syphon_probe` frame deltas, plus synthetic UDP single-packet and `#bundle` `[1, 0]` / `[1, 0, 1, 0]` bursts.
- **OS invariants (`three/tests/window_observer.m`, `ps`, `lsof`)**: verify unchanged `frontmostApplication` PID, zero orphan `WebKit.GPU` / `WebKit.WebContent` children, and zero stray sockets.

### 4. What, other than you or me, would show the result is right

- **External Metal client (`three/tests/syphon_probe`)**: proves from real IOSurface pixels that page sets, holds under UDP 19201 floods, triggers, sweeps, and replays change rendered frames, and that 60 s `monitor` with an open page and live preview adds zero missed vsyncs and zero `ipc_handler_ms` regression against baseline (with `load_1m` and `fps_trustworthy` recorded).
- **Recording-file oracle vs cumulative `hits_total` counters**: proves zero dropped edges across UDP datagrams, UDP `#bundle` pulses, `POST /api/fire`, and `?replay=` streams.
- **Headless Chrome CDP checks**: proves zero fader snap-back under 60 Hz OSC, live changing preview frames (non-black, changing frame hash), >= 44 px hit targets, zero horizontal overflow, and zero console or HTTP errors at 1440 px and 1024 px.
- **Independent `shot-reviewer` verdict**: grades populated 1440 px and 1024 px dark-booth contact sheets against a pre-written frozen rubric.
- **Read-only runs on `three/kit/smoke` and unmodified `three/scenes/gravity_lattice`**: proves `Check all` and `kit_conformance.py` separate kit-only rows (`/vj/takeover`) and dead rows from live animated controls, detect narrow-chroma and impulsive controls without false positives, and restore all values and holds on exit.
- **Existing test suites and OS checks**: `cargo test --offline`, `node --test`, `kit_smoke.py`, `kit_host_daemon_test.py`, `window_observer`, and `lsof` all pass with zero focus steal and zero leaks.

---

## Rewritten prompt

# Brief: Shared Control Page, Check All, and Replay Conformance (Kit Goals 5 and 3)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions.

## Start from raw sources

Read these raw files first so your design matches the real constraints:

1. **Contract and rows**: `osc/contract.json`, `osc/contract.py` (`GROUPS`, `three.scenes`, `three.effects`, `stops`), `three/kit/build.mjs`, `three/kit/smoke/dist/kit/rows.js`, `three/scenes/gravity_lattice/dist/kit/rows.js`. Notice that built `dist/kit/rows.js` files hold only 6 bare fields; the host must enrich active rows from `osc/contract.json`.
2. **Host and hot path**: `three/host/src/{main,http_api,osc,metrics,syphon,scene,cli}.rs`, `three/host/native/syphon_bridge.m` (`publishFrame:`). Note the single-threaded accept loop in `http_api.rs`, the `MultiSlotAssets` path sandbox in `scene.rs`, and the 0.35 ms p50 `host_handler_ms` baseline in `docs/port/kit-gpu-notes.md`.
3. **Kit runtime and existing bugs**: `three/kit/runtime/{kit,controls,capture,replay}.js`, `three/kit/API.md`. Note that `controls.apply()` resets `hits`/`peak` at its start, `controls.touch()` leaves trigger `prev` high, `controls.hold(name, false, now)` keeps `touched[name]` populated, and `kit.js` skips `osc_take` when `?replay=` is active.
4. **Live scene physics (read-only)**: `three/kit/smoke/scene.js`, `three/scenes/gravity_lattice/{scene.js,control.js,out/check_report.json}`. Note the continuous autonomous drift in both scenes, 88% dark pixels, `sin(hue * 2*pi)` zeros at `0 / 0.5 / 1`, 16 ms strobe peak cap with 280 ms lockout, 0.58 collapse yield hysteresis with 2 to 5 s calving tail, and kit-only `/vj/takeover`.
5. **Recordings and tools**: `docs/port/osc/{show__drowning,three_show__synthetic_sim}.jsonl.gz`, `tools/three_show_sim_record.py`, `three/scenes/gravity_lattice/tools/osc_profile.drowning.json`, `tools/{three_host.py,chrome_shared.py,chrome_page.mjs,gpu_lock.py}`, `three/tests/{kit_smoke.py,kit_host_daemon_test.py,syphon_probe.m,window_observer.m}`. Note that `chrome_page.mjs` waits for `window.__kit?.ready`, so drive CDP directly against `tools/chrome_shared.py` for control-page tests and screenshots.
6. **Precedents and terms**: `AGENTS.md`, `GLOSSARY.md` (Takeover), `docs/port/kit-host-daemon-notes.md`, `blender/scenes/{synthwave_web.py,page_model.py,synthwave_check.py,synthwave_control.html,syphon_out.py}`, `godot/colossus/io/{control_server.gd,control_page.html}`, `tools/{godot_page_test.py,blender_page_test.py}`. Note that `.impeccable/config.json` holds ignore rules only, not a design guide.

## Goals

### 1. Ordered, generation-gated control plane (host <-> kit)

- Unify UDP OSC messages and page actions (`set`, `hold`, `release`, `fire`) into one arrival-ordered, bounded FIFO stream per slot that `osc_take` drains each frame.
- Fix `controls.js` so interleaved OSC and page actions apply in exact arrival order:
  - A page `fire` injects an atomic `[strength, 0]` edge so rapid repeats and back-to-back fires never stick `prev` high.
  - `hold(name, false, now)` clears `touched[name]` cleanly so later `/vj/takeover` changes never resurrect a released row.
  - Keep `controls.js` pure (time passed in, runnable under `node --test`).
- Report from `kit.js` to the host at about 10 Hz (and immediately on init/scene switch): active scene name and row metadata, per-row `{value, source ("osc"|"page"|"default"), held, remaining_s}`, **monotonic cumulative `hits_total`** plus last `peak` per trigger row (so 10 Hz polling is lossless for single-frame edges), and replay status (`active`, `song_t`, `done`) when `?replay=` runs.
- Gate both outbound commands and inbound reports by `generation`; clear stale commands, state, and Check all runs on `POST /api/scene` and `POST /api/reload`. Handle non-kit scenes (such as `"embedded"`) cleanly without errors.
- Upgrade `http_api.rs` from a single blocking accept loop to bounded concurrency (fixed small worker pool or non-blocking dispatch, never unbounded threads) with per-response `Content-Type` and all existing guards (`403` foreign `Host`, `415` non-JSON `POST`, `400` unknown address/field or bad value, `409` concurrent Check all, `404`/`405`).
- Keep `publish_frame` non-blocking and lock-free with respect to HTTP:
  - Check an atomic 2 s demand lease (active only while preview or `Check all` asks for frames). Zero work when idle.
  - When active and rate-limited, copy a strided downscale into a pre-allocated small buffer under `try_lock` (skip that frame if locked, never stall Syphon). Encode the preview image outside `publish_frame`.
  - In `sck` mode where `publish_frame` does not run, return an explicit unavailable status instead of blank pixels.
- Run the beat simulator (BPM, driving `/vj/beat`, `/vj/bass`, `/vj/level` as page touches) in the host so background browser tabs never throttle it; expose its state in `GET /api/state` and release its Takeover cleanly on stop.

### 2. Shared dark-booth control page (plain HTML/CSS/JS, no build step, no npm)

- Served by `three-host` on each slot's page port (`GET /`), enriched by the host from `osc/contract.json` (`group` in `GROUPS` order, `label`, `plain`, `stops`, `three.effects`).
- Controls for every row the slot's scene reads (core plus scene rows): faders grouped by `group`, discrete stops or integer selectors where `kind === "int"` or `stops` exist, trigger pads, per-row hold/release toggle, visible source badge (`osc`, `page`, `default`, `held`), and live Takeover countdown (`tabular-nums`).
- Zero-fighting fader ergonomics:
  - Use `setPointerCapture` plus a per-row sequence or settle window so incoming OSC and stale in-flight `/api/state` polls never move or snap back a fader during or right after a drag.
  - Coalesce continuous pointer moves without dropping triggers, holds, releases, or the final resting value on `pointerup`.
  - Protect `Reset` / built-in `"defaults"` with two-tap arming and ignore accidental scroll-wheel changes on range inputs.
- Presets: save, recall, delete, and protected built-in `"defaults"`. Scope stored presets per scene name, exclude triggers, write atomically (`tmp` + rename), and allow tests to isolate or clean up without touching user presets.
- Live preview of the slot's output (downscaled, rate-limited, fetched serially so slow responses never pile up), pinned so faders remain usable alongside it, plus Beat simulator controls and the `Check all` panel.
- Dark-booth readability at arm's length on 1440 px and 1024 px widths: low-glare dark palette (no harsh pure-white halation), >= 44 px click/touch targets, clear non-color-only source states, zero horizontal overflow, no decoration competing with the preview.

### 3. Statistically valid `Check all` on live animated scenes

- Triggered via `POST /api/check` (`409` while one runs), polled via `GET /api/check`, abortable via `POST /api/check/abort`.
- Measure from the host's own frames without editing scene code or needing a scene clock freeze:
  - Measure matched-interval idle noise across at least 3 paired baseline gaps of the same duration `dt` used for control steps, accounting for live autonomous motion (`smoke` ring spin, `gravity_lattice` drift).
  - Compute 4 complementary RGB metrics on each downscaled frame: per-channel MAD, 16x9 max-tile localized delta, changed-pixel fraction above IGN dither threshold, and max signed channel bias.
  - For each row, take a fresh local pre-row baseline (A), drive the row with a page hold across quadrature points (`0, 0.25, 0.5, 0.75, 1.0`) for floats, discrete integers for ints, or fire for triggers (B), then release and quiesce back to baseline (A) so hysteresis tails (such as 2 to 5 s calving) do not pollute the next row.
  - Sample multi-frame averages for steady rows and a **peak-over-window burst** immediately after firing/setting for triggers and impulsive controls (catching 16 ms strobe flashes and short impulses).
  - Classify kit-only meta-controls (`/vj/takeover`) explicitly as kit controls (verified behaviorally, not expected to move pixels) rather than reporting false scene failures.
  - Always restore prior holds, values, and simulator state on completion, abort, or error.

### 4. Replay bridge and conformance tool (`three/tests/kit_conformance.py`)

- Add a validated read-only host route in `three/host/src/scene.rs` (restricted to `docs/port/osc/`, blocking `..`) so unmodified `replay.js` loads `.jsonl.gz` recordings inside `three-host` via `POST /api/scene` with `page_query: "replay=..."`. Keep `osc_take` or state reporting active during replay so the host sees live values, `hits_total`, and replay completion.
- `three/tests/kit_conformance.py` attaches to `three-host` via `tools/three_host.py`, loads a slot's built scene, and writes `docs/port/kit-conformance-<scene>.json` containing:
  - **(a) Syphon sweep**: per-row sweep through the page API verified on real `syphon_probe` frames (matched-interval idle floor + multi-metric RGB change), separating kit-only rows from scene rows and reporting every row's verdict.
  - **(b) Recording replay**: loads a `.jsonl.gz` recording through `POST /api/scene` with `?replay=`, parses the same `.jsonl.gz` independently as an oracle, and reports per-row recording coverage (message count, value range, expected vs observed `hits_total`) plus Syphon frame activity over time.
  - **(c) Same-frame `1 -> 0` trigger pulse conformance**: verifies lossless edge registration across all three ingress paths: UDP single packets (`1` then `0` within 1 frame), UDP `#bundle` pulses including double pulse `[1, 0, 1, 0]` (`hits == 2`), page `POST /api/fire` rapid bursts, and `?replay=` pulses, checked via `hits_total`.
- Run read-only on `three/kit/smoke` (must pass) and on `three/scenes/gravity_lattice` (must run to completion and report every row's result; never edit scene files).

## Acceptance

Every item must be backed by observed outputs:

1. `python3 three/tests/kit_page_test.py` (via `tools/three_host.py`, `tools/chrome_shared.py`, and `tools/gpu_lock.py`):
   - Covers every endpoint and guard (`403` foreign Host, `415` non-JSON, `400` unknown address/field/value, `404`/`405`, `409` concurrent `Check all`).
   - Proves set, hold, release, rapid double-fire triggers, presets (save, recall, delete, protected `"defaults"`, scene scoping, cleanup), host-side beat simulator, live changing preview frames (non-black, changing hash), provenance, cumulative `hits_total`, and Takeover countdown in `/api/state`.
   - Proves a held row ignores 60 Hz OSC sent to UDP 19201 on real Syphon pixels, and a CDP `Input.dispatchMouseEvent` drag under 60 Hz OSC shows zero fader snap-back during and after release.
   - Proves DOM invariants at 1440x900 and 1024x768: zero horizontal overflow, >= 44 px targets, zero console/HTTP errors.
   - Paired 60 s `syphon_probe monitor` (baseline -> open page with live preview -> baseline) inside `tools/gpu_lock.py`: records `load_1m`, `fps_trustworthy`, `missed_vsyncs`, `frame_interval_ms` p50/p95/p99, preview delivered fps, and `ipc_handler_ms`, showing zero added missed vsyncs and no hot-path regression.
2. `python3 three/tests/kit_conformance.py --scene three/kit/smoke` passes (including all three same-frame `1 -> 0` pulse paths); `--scene three/scenes/gravity_lattice` finishes cleanly and writes `docs/port/kit-conformance-gravity_lattice.json` listing all 21 rows.
3. Existing suites pass:
   - `CARGO_HOME=/tmp/bossi3dj-cargo-home cargo test --offline --manifest-path three/host/Cargo.toml`
   - `node --test three/kit/tests/*.test.mjs three/tests/capture.test.mjs`
   - `python3 three/tests/kit_smoke.py`
   - `python3 three/tests/kit_host_daemon_test.py` (you may add a flag to skip the slow window-state matrix when re-verifying)
4. Visual review: write a frozen rubric `three/tests/page_shots/rubric.md` BEFORE capturing screenshots. Capture populated dark-booth screenshots (live preview visible, mixed `osc`/`page`/`held` + countdown, `Check all` table) at 1440 px and 1024 px via `tools/chrome_shared.py` into `three/tests/page_shots/`. Do not judge them yourself; the kit session runs the `shot-reviewer` on them.
5. Write `docs/port/kit-page-notes.md` (no em dashes): page-to-kit protocol, HTTP API, hot-path isolation numbers, dark-booth UX decisions, `Check all` and conformance results, open problems, and exact diffs for `three/kit/API.md`.

## Rules

- **Screen and focus**: never steal focus or open visible windows (verify with `window_observer`). Use only `tools/three_host.py` and `tools/chrome_shared.py`; if the host binary changes, stop and restart through `tools/three_host.py`.
- **Write boundary**: write only `three/host/**`, `three/kit/runtime/{kit,controls,capture}.js`, new files in `three/kit/runtime/` and `three/kit/page/`, `three/kit/tests/*`, `tools/three_host.py`, new files under `three/tests/`, `docs/port/kit-page-notes.md`, `docs/port/kit-conformance-*.json`. Keep `three/scenes/**`, `osc/`, `magic/`, `three/kit/API.md`, `three/kit/build.mjs`, `three/kit/runtime/replay.js`, and `three/kit/runtime/post*` untouched.
- **GPU lock**: wrap every `three-host` run, Chrome capture, `Check all`, conformance run, and `syphon_probe monitor` call in `python3 tools/gpu_lock.py run --owner three-kit -- <command>`; hold it per measurement, not across idle gaps.
- **Ports and processes**: use UDP `19201`, HTTP `19210`/`19211`, Syphon `THREE_TEST_*`. Never touch show ports (`9201`, `9202`, `9203`, `6454`, `9210`, `9211`), show Syphon names, Blender, Godot, or Magic. Stop only PIDs you started; never use `pkill -f`.
- **Metrics and hygiene**: record `load_1m` and `fps_trustworthy` from `make status` with every timing number. Never commit, push, stash, reset, or switch branches. Check crates.io before adding Rust crates; add zero npm packages.
- **Final report**: print pass or fail per acceptance line, the `Check all` and conformance tables, and exact files changed.
