# Brief: Gate 0 (b), three.js in a Tauri host, OSC in, Syphon out

Read `AGENTS.md` first and follow it. You work in `/Users/abossard/Desktop/projects/bossi3dj` on branch `integration/presentable`, which other sessions share.

## Goal

Prove the show path for the coming three.js scenes, before any scene is ported: a minimal three.js scene in a native Tauri app receives OSC over UDP, renders at 1920x1080, and publishes a Syphon frame that Magic Music Visuals shows. Then measure it.

## Build

- New folder `three/`: `three/host/` is the Tauri 2 app (Rust), `three/scenes/proof/` the three.js page, `three/tests/` the measurement scripts. Nothing outside `three/` and `docs/port/` changes, except one line in the `AGENTS.md` folder table and a `.gitignore` entry for build output (`target/`, `node_modules/`, `dist/`).
- The app takes `--osc-port` (default 9201), `--syphon-name` (no default, required) and `--size 1920x1080`. Every test and probe passes `--osc-port 19201 --syphon-name THREE_TEST`.
- OSC: Rust binds udp 127.0.0.1:PORT, parses OSC 1.0 messages and bundles (`f`, `i`, `T`, `F`), hands each message to the page with the receive time, and the page applies it on its next frame. `/vj/level` (0..1) sets a full-frame background from black to white; a cube spins in front so motion is visible.
- Syphon: link the Syphon.framework that ships in `godot/colossus/addons/godot-syphon/bin/` (BSD, keep its LICENSE beside the copy) and publish every rendered frame with `SyphonMetalServer` under `--syphon-name`, 1920x1080, upright.
- Getting the frame out of the WebView is the hard part. Measure before you choose: at least (1) WebGL2/WebGPU readback sent as raw bytes over Tauri's binary IPC into a Metal texture, and (2) ScreenCaptureKit capture of the app's own window into an IOSurface-backed Metal texture. Record each one's per-frame cost (p50/p99) in your notes, pick the one with the lower p99 at 1080p, and say why.
- Dependencies: Tauri 2 and its CLI, `three` from npm, and at most small Rust crates you need (for example `rosc`, `objc2`). Check each on its official registry page before adding it. Nothing else.

## Measure (acceptance test)

One command, `python3 three/tests/gate0b_measure.py`, runs the whole check and writes `docs/port/gate0-host.json`:

1. Preconditions: `make status` shows no Blender and no Godot (one live GPU app plus Magic). Record `load_1m` and `fps_trustworthy` from it in the JSON. Wait while `docs/port/osc/record.log` exists and does not end with `DONE` (another run is using Magic).
2. Magic: generate a test project `three/tests/magic/three_test.magic` with `magic/magicproj.py` (a scene with one Syphon input of server `THREE_TEST` drawn full frame, Syphon output on, 1920x1080, 30 or 60 fps as Magic allows). Look at how `robot/magic/robot_magic.py` builds Syphon inputs. Run `python3 magic/magicproj.py check` on it. Load it with `python3 magic/magicproj.py load`. Never touch Magic's UI, never use computer use, AppleScript or key presses on Magic. When done, load `magic/projects/show.magic` again.
3. Latency: start the host on 19201 / `THREE_TEST`. Send 50 steps of `/vj/level` alternating 0 and 1 to udp 127.0.0.1:19201, at random 300 to 700 ms gaps. For each step, time from send to the first frame whose centre luma crosses 50 %, read (a) from the host's own Syphon server `THREE_TEST` and (b) from Magic's Syphon output. Use a Syphon client (syphon-python in `.venv` via `make venv`, or a small Swift/Objective-C client in `three/tests/`). Report p50, p99 and max in ms for (a) and (b).
4. Frame time: 60 s at 1920x1080 with Magic running the test project. Report host frame interval p50/p99, publish cost p50/p99, frames published and frames dropped, plus Magic's output frame interval p50/p99 from the Syphon client.
5. Pixels: one PNG of Magic's output with level 1 and one with level 0 to `docs/port/gate0-magic-{white,black}.png`, plus their mean luma in the JSON. Pass needs white mean luma above 0.6 and black below 0.2 in the background area, and the cube visible.

Pass: the five steps run, the JSON holds every number above, and Magic's grab shows the host's frame. Report numbers even when they are bad; do not tune them silently.

## Rules

- Never bind udp 9201, 9202 or 6454 and never publish `CAM_OUT - Blender`, `COLOSSUS_OUT` or `ROBOT_LIVE` in any test or probe.
- Do not commit, push, stash, reset, rebase or switch branches. Leave your changes in the working tree; the orchestrator reviews the diff and commits.
- Do not start Blender or Godot, and do not stop the user's apps.
- Python in `three/tests/` is standard library plus what `make venv` gives. Long runs in the background, wait with an `until [ -f FILE ]` loop, not sleep chains.
- Keep notes in `docs/port/gate0b-notes.md`: what you built, what you measured for the two frame paths, open problems, exact commands. No em dashes.
- When done, print a short summary: pass or fail, the numbers, the files you changed.
