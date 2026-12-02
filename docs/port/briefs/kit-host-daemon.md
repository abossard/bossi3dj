# Brief: one long-lived three-host with slots, start-or-attach, and its control API

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions. Read `AGENTS.md`, `three/kit/API.md` (Ports section), `docs/port/gate0b-notes.md`, `docs/port/kit-gpu-notes.md` (the readback worker's findings: capture path, SCK diagnosis, WKWebView WebGPU report), then the code: `three/host/src/*.rs`, `three/host/native/syphon_bridge.{h,m}`, `three/host/tauri.conf.json`, `three/kit/runtime/{kit,capture}.js`, `three/kit/build.mjs`, `three/tests/{kit_smoke.py,kit_capture_measure.py,syphon_probe.m}`, `tools/chrome_shared.py` (the pattern for start-or-attach), `tools/godot_page_test.py` (HTTP guards a page must keep).

## Why

The user, 2026-12-02: "it's opening too many windows, cant it reuse the same one? that would be less disruptive". Today every test and every scene session launches its own `three-host`, which opens a window and can take focus. Magic also sends all OSC of a project to one IP and port, so both show slots (Planet, Colossus) must take OSC from the one scene port.

## Goal

1. One `three-host` per machine and port set, long-lived, holding one or two slots. A slot is a scene directory (built by `three/kit/build.mjs`), a Syphon name and a page port. One OSC receiver on the scene port hands every message, in order, to each slot's page (each page keeps its scene's rows). CLI: repeatable `--slot NAME=SCENE_DIR,SYPHON_NAME,PAGE_PORT` (keep `--scene`/`--syphon-name` working as a one-slot shorthand).
2. Control API per slot on its page port, `127.0.0.1` only: `GET /api/state` (scene, frames, fps, capture stats, OSC counts, backend, errors), `POST /api/scene {"dir": ...}` (load another built scene into the slot without restarting the host or reopening a window), `POST /api/reload`, `POST /api/quit` (host level). Guards as `tools/godot_page_test.py` checks: `403` on a foreign `Host`, `415` on non-JSON POST, `400` on unknown fields. HTTP runs off the render and Syphon path (it must not add missed vsyncs).
3. `tools/three_host.py`: `start --slot ...` starts or attaches (attaching to a running host on the same ports switches the slot's scene if it differs, and never opens a second instance or window), `scene SLOT DIR`, `reload SLOT`, `status`, `stop`, `grab SLOT --out PNG` (via `syphon_probe`). Tests and scene sessions use only this helper. Test ports and names: udp 19201, pages 19210/19211, `THREE_TEST_*`.
4. Windows: never take focus or show in the Dock (`NSApplicationActivationPolicyAccessory` or equivalent), no activation on launch or scene switch, smallest window that keeps frames coming. Measure, with `syphon_probe monitor` on the readback path, frame interval and missed vsyncs for: normal small window in the background, window behind other windows (occluded), minimised, hidden (`orderOut`), and off-screen. Default to the least visible state that holds 60 fps; record the numbers for each state in the notes.

## Acceptance

- `python3 three/tests/kit_host_daemon_test.py`: starts the host through the helper with two slots (the kit smoke scene twice, `THREE_TEST_A` and `THREE_TEST_B`), checks both Syphon servers follow `/vj/level` sent once to udp 19201, switches slot B's scene through the API and sees the new scene's pixels, reloads, checks every HTTP guard, checks that a second `start` attaches (one `three-host` process, one window per slot), then stops it. Writes `docs/port/kit-host-daemon.json` with the window-state measurements.
- `python3 three/tests/kit_smoke.py --capture-mode ipc` and `cargo test --manifest-path three/host/Cargo.toml` pass.
- Notes in `docs/port/kit-host-daemon-notes.md`: the API, the helper, window-state numbers, open problems. No em dashes.

## Rules

- The user's screen: no window may take focus or come to the front, ever; run every test with the least visible window state you have measured. Use `tools/chrome_shared.py` if you need a browser; never launch your own.
- Write only: `three/host/**`, `three/kit/runtime/capture.js` (only if the slot model needs it), `tools/three_host.py`, new files under `three/tests/`, `docs/port/kit-host-daemon-notes.md`, `docs/port/kit-host-daemon.json`. Put a needed change to `kit.js`, `build.mjs` or `API.md` as an exact diff in your notes.
- Never bind udp 9201, 9202, 9203, 6454 or pages 9210, 9211; never publish `PLANET_OUT`, `COLOSSUS_OUT`, `CAM_OUT - Blender`, `ROBOT_LIVE`. Never start Blender, Godot or Magic.
- Do not commit, push, stash, reset or switch branches. Rust crates only after checking crates.io; nothing from npm.
- When done, print: pass or fail per acceptance line, the window-state numbers, files changed.
