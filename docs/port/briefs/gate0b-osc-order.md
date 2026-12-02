# Brief: Gate 0 (b), keep every OSC message in order, no timer latency

Same rules as `docs/port/briefs/gate0b-host.md` (no Magic loads, no show ports, no commits). Read `docs/port/gate0b-notes.md` for the current host.

## Problem (from review)

- The host batcher (`three/host/src/osc.rs` around 73-80) and the page queue (`three/scenes/proof/main.js` around 9-19) keep only the newest value per address. A trigger row of `osc/contract.json` (for example `/vj/shock`, `/vj/meteor`, `/vj/hit`) sent as 1 then 0 inside one batch or one frame loses its rising edge.
- The flusher (`three/host/src/main.rs` around 275-280) sleeps until 16.67 ms after the last eval on a timer not tied to the page's frames, adding 0 to 16.7 ms latency.

## Change

1. Pull model: the page asks for OSC once per frame at the top of its `requestAnimationFrame` callback through one Tauri command (for example `osc_take`) and gets every message received since its last call, in arrival order, with receive times. Remove the eval-based push and the flush timer.
2. The host keeps a bounded queue (4096 messages). When full it drops the oldest message and counts drops; the count appears in the host metrics.
3. The page applies messages in order. Expose them to scene code as an ordered list per frame, so a scene can see a 1 then 0 pulse. The proof scene keeps using the last `/vj/level`.
4. Keep the startup rule: messages that arrive before the page is ready are kept (bounded, oldest dropped) and returned by the first call.
5. Tests: `cargo test` cases for order, the bound, and a 1-then-0 pulse inside one batch.
6. Measure host only (probe on `THREE_TEST`, `ipc`): OSC-to-Syphon latency p50/p99 (50 steps) and frame interval p50/p99 over 60 s. Write the run JSON to `docs/port/gate0b-paths.json` (replace the old 15 s file; also copy the latest sck and ipc 60 s run JSONs from `three/tests/dist/` there as `docs/port/gate0b-paths-60s-{ipc,sck}.json`).
7. Notes: in `docs/port/gate0b-notes.md`, update the numbers, and state these limits plainly: WebKit throttles rAF when the host window is occluded or minimised (both paths), the rpath in `three/host/build.rs` is absolute to this checkout, a missing file under `--scene` falls back to `index.html`.

Print the numbers and the files changed at the end.
