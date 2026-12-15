# Brief: Gate 0 (b) fixes after review

Same rules as `docs/port/briefs/gate0b-host.md`. Do not load anything in Magic and do not run `gate0b_measure.py` against Magic: Magic is blocked by a dialog only the user can close. Host-only runs (host plus probe on `THREE_TEST`) are fine. Update `docs/port/gate0b-notes.md` and say which numbers changed.

## Measurement

1. Like-for-like path choice: for both `ipc` and `sck`, report OSC-to-Syphon latency p50/p99 (50 steps) and host Syphon frame interval p50/p99 over 60 s, read by the probe on `THREE_TEST`. The path choice rests on those, not on the in-process publish cost. Keep publish cost as a secondary column and say what it leaves out (WindowServer composition and capture).
2. Dropped frames: count missed vsyncs from the probe side (elapsed / refresh interval minus frames received), not rAF minus SCK frames.
3. `gpu_ms`: attribute the completion-handler time to the frame it belongs to.
4. Magic shows the host: replace `cube_visible` by a check that Magic's output matches the host's frame (luma grid correlation of the host grab and the Magic grab taken at the same level, as in `tools/magic_show_proof.py picture`), and report the correlation.
5. Magic probes pick Magic's server by name from the test project (`three_test.magic`'s Syphon output name), not the first Magic server.
6. `gate0b_measure.py` rebuilds the host and page when any source under `three/host/src`, `three/host/native` or `three/scenes/proof` is newer than the binary, and `wait_for_record_log` gives up after 20 minutes with a clear message.

## Host

7. OSC to page: batch all messages received since the last delivery into one `window.eval` per frame, keep only the newest value per address in the batch, bound `pendingOsc` in the page, and when the page becomes ready deliver the buffered newest-per-address values before any live ones.
8. OSC parse: an unknown type tag drops the whole message (logged once per address), never shifts arguments.
9. Exit: no use-after-free or nil race on shutdown. Stop the capture, drain the sample-handler queue, then release the server and the Rust context.
10. SCK failures are loud: missing Screen Recording permission or capture start failure exits the host non-zero with a message saying so; `didStopWithError` restarts capture (bounded retries, logged).
11. Window and scale: the backing store is exactly `--size` pixels on any display scale (no silent upscale from a 1x display); log the display, scale and capture size at start.
12. `--scene PATH` selects the page directory served by the host (default the proof page), so real scenes can load without rebuilding the host.
13. Gitignore `three/host/gen/schemas/` if Tauri regenerates it on build, otherwise leave it.

Run `cargo test` and the host-only latency and frame-interval runs for both paths. Print the numbers table at the end.
