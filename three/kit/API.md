# Scene-to-kit API

How a three.js scene in `three/scenes/<name>/` runs on the kit and the host. The kit session owns `three/kit/`, `three/host/`, the control page, `osc/contract.json` and the Magic generator. A scene session writes only its own folder and sends change requests to the kit session.

Version: **v0** (2026-12-02). v0 freezes the shape below. The kit fills in the post chain, Syphon readback, deterministic mode and the control page behind it; a scene written against v0 keeps working. A breaking change gets a new version here and a message to both scene sessions first.

## Run a scene

```bash
node three/kit/build.mjs three/scenes/<name>
python3 tools/three_host.py start --slot <slot>=three/scenes/<name>/dist,THREE_TEST_<NAME>,<page port>
```

- `build.mjs` copies the kit runtime, three.js (`three/webgpu`, `three/tsl`, `three/addons/*`) and the scene folder's runtime files into `<name>/dist/` (it skips `out`, `runs`, `concepts`, `briefs`, `review`, `tests`, `tools`, `node_modules`, `dist` and dot entries), and writes the scene's control list from `osc/contract.json`. `dist/` is build output; never edit it.
- In a browser without the host (Chrome runs WebGPU), the page runs with defaults and no OSC: `python3 -m http.server -b 127.0.0.1 -d three/scenes/<name>/dist 18080`, then open `http://127.0.0.1:18080/`.
  - `?still=1&t=12.5` steps the scene at a fixed 1/60 s to t = 12.5 s and keeps showing that frame (for screenshots).
  - `?scale=0.75` locks the internal resolution (still and fixed modes lock it at 1.0); `?budget=6.5` sets the GPU ms budget the scaler keeps to.
  - `?reversed=0` or `?reversed=1` overrides the scene's `reversedDepth` (below) for an A/B check.
  - `?seed=7` sets `ctx.seed`. `?c=level:0.8,drop:1` sets controls as a page hold. `?fixed=1` runs live at a fixed 1/60 s.
  - `window.__kit` reports `backend` (`webgpu` or `webgl2`), `ready`, `frames`, `error`, `controls` and `post` (with `post.scale` and `post.gpu` timings).
  - `?replay=/docs/port/osc/show__drowning.jsonl.gz&from=60` feeds a recorded OSC stream (`.jsonl` or `.jsonl.gz`, the `tools/magic_osc_record.py` format) through the normal intake at its times, from song second `from` (default 0): what was recorded before `from` sets the controls first, without trigger edges. With `still=1&t=2` it steps 2 s at 1/60 s from there and holds the frame, so triggers give real `f.hits`. Serve the repo root to reach `docs/`: `python3 -m http.server -b 127.0.0.1 18080`, then `http://127.0.0.1:18080/three/scenes/<name>/dist/?...`.
  - Inside `three-host`, the host serves `docs/port/osc/` read-only, so `POST /api/scene` with `page_query: "replay=/docs/port/osc/<file>.jsonl.gz&from=0"` replays a recording with live Syphon output and host telemetry. Optional `&to=<s>` and `&rate=<x>` bound the window and the speed.
- Page checks and captures without a window: `python3 tools/chrome_shared.py start` starts or attaches to one shared headless Chrome with WebGPU (CDP on 127.0.0.1:19222; Playwright `connectOverCDP`, open and close your own tab). `node tools/chrome_page.mjs URL [--eval EXPR] [--png OUT.png]` does a one-shot check in it.
- One `three-host` for everyone: never launch it yourself. `python3 tools/three_host.py start --slot NAME=SCENE_DIST,SYPHON_NAME,PAGE_PORT` starts it or attaches to the running one; `scene NAME DIR`, `reload NAME`, `status`, `grab NAME --out PNG`, `stop`. Its window is a 2x2 pt invisible accessory window that never takes focus.
- One shared dark-booth control page per slot on `http://127.0.0.1:<PAGE_PORT>/`: faders from `osc/contract.json` for the slot's rows, hold and release with source and Takeover countdown, trigger pads, scene-scoped presets, a beat simulator in the host, a live preview, and `Check all`. Its API: `GET /api/state`, `POST /api/scene`, `POST /api/reload`, `POST /api/set`, `/api/hold`, `/api/fire`, `/api/defaults`, `GET/POST /api/presets`, `/api/presets/recall`, `/api/presets/delete`, `POST /api/sim`, `GET /api/frame.bmp`, `POST /api/check`, `GET /api/check`, `POST /api/check/abort` (docs/port/kit-page-notes.md, docs/port/kit-host-daemon-notes.md).
- Syphon out from the WebGPU page: pipelined readback of the canvas (`--capture-mode ipc`, the default). `sck` publishes only while the window is visible.
- Kit checks: `python3 three/tests/kit_smoke.py`, `python3 three/tests/kit_page_test.py`, `python3 three/tests/kit_conformance.py --scene <scene dir>`; run each as `python3 tools/gpu_lock.py run --owner <you> -- ...`. The smallest scene on this API is `three/kit/smoke/scene.js`.

## The scene module

`three/scenes/<name>/scene.js` is the entry. It default-exports one object:

```js
import * as THREE from "three/webgpu";
import { color, uniform, mix } from "three/tsl";

export default {
  name: "planet",                    // the folder name; selects the contract rows

  async init(ctx) {                  // once, before the first frame
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, ctx.width / ctx.height, 0.1, 5000);
    // build meshes, TSL materials, load assets with ctx.url("assets/x.glb")
    return { scene, camera };        // the kit renders these through its post chain
  },

  update(f) {                        // every frame, before render
    // f.t, f.dt     seconds; deterministic in test mode
    // f.c.level     controls, wire units after arbitration (see Controls)
    // f.hits.shock  rising edges of a trigger this frame (0, 1, 2, ...)
    // f.peak.shock  the highest value among those edges
  },

  dispose() {},                      // optional

  reversedDepth: true,               // optional, default off: the renderer runs a reversed float depth buffer (below)
};
```

`reversedDepth: true` (v0.8): the kit creates the renderer with `reversedDepthBuffer`, so depth is 1 at the near plane and 0 at the far plane, in float32. Use it for a scene with a range like 0.18 m to 180 km: `near` and `far` can stay fixed, with no depth fight from the height of the camera. The scene sets the camera range as before; three.js builds the reversed projection and the kit builds the scene pass with a float depth texture. `window.__kit.reversedDepth` tells the state. Other scenes are not changed.

### `ctx` (given to `init`, kept for the scene's life)

| Field | What |
|---|---|
| `renderer` | the kit's `WebGPURenderer`. Do not resize it, set its tone mapping or output colour space, or call `render` yourself. |
| `width`, `height` | output size in pixels (1920x1080 in the show). |
| `post` | post settings the scene may change at any time, live and without recompiles: `exposure` (default 1), `bloom.strength` (0 skips bloom), `bloom.radius` (0..1), `bloom.threshold` (linear HDR, soft knee), `grade` (optional TSL function `color => color`, applied in linear HDR before bloom; set it once in `init` and drive it through TSL `uniform`s). Read-only: `scale` (internal resolution 0.75..1.0) and `gpu` (`totalGpuMs` = the frame's GPU span from the first pass start to the last pass end, render and compute; `frameMs`; `passes` with each stage's span, `compute` included; `timestampSupported`). |
| `random()` | seeded random in [0, 1). Use it for all autonomous variation so test mode is reproducible. |
| `seed` | the seed (number). |
| `url(path)` | absolute URL of a file in the scene folder. |
| `rows` | the scene's control rows from the contract (`{name, address, kind, min, max, default}`), read-only. |

### `f` (given to `update`, the same object every frame)

| Field | What |
|---|---|
| `t`, `dt` | time since start and frame delta in seconds. `dt` is clamped to 0..0.1. In test mode `dt` is exactly 1/60. |
| `c` | one number per control row, keyed by short name (`/vj/fog_height` is `c.fog_height`). Floats are 0..1, ints are whole numbers in the row's range, a trigger holds its last value. |
| `hits` | per trigger row: rising edges since the last frame (the value rises to 0.5 or more, as in `osc/CONTROLS.md`). A `1, 0` pulse that arrives inside one frame counts 1. |
| `peak` | per trigger row: the largest value among this frame's rising edges (0 when no edge). |
| `osc` | the raw ordered messages of this frame `{addr, args, rx_ms}`. Read-only; rarely needed. |

Rules for `update`: no heap allocations (no new objects, arrays, closures, `Vector3` per frame); keep scratch objects at module level. All music meaning comes from controls: the scene smooths and shapes, it never analyses audio.

## Controls

- The contract is the truth. A row is a scene's control when its `three.scenes` lists `core` or the scene's name. `build.mjs` fails when the scene folder name has no rows.
- The kit cleans every value before the scene sees it: non-numbers and NaN/Inf are dropped, values clamp to the row's range, ints round.
- Arbitration, per row: the control page's touch claims a row (source `page`); Magic's values for it are kept, not applied, until `/vj/takeover` (0..1 = 0..60 s) passes with no touch; then Magic's latest value applies. A page hold keeps the row until released. Before any value arrives the row holds its contract default (source `default`). Triggers are events and always pass.
- Shared core, every three.js scene gets these:
  `/vj/level`, `/vj/bass`, `/vj/beat`, `/vj/hue`, `/vj/intensity`, `/vj/strobe`, `/vj/energy`, `/vj/hit`, `/vj/shock`, `/vj/cam`, `/vj/takeover`,
  and the song rows `/vj/build` (0..1), `/vj/breakdown` (0..1), `/vj/drop` (trigger at the drop: `f.hits.drop`), `/vj/drop_env` (1 at a drop, fades over about 6 s).
  Magic does not send the song rows yet: until the three.js Magic generator does, they hold their default 0.
- Planned on request: band envelopes `/vj/low`, `/vj/mid`, `/vj/high`, and a bar row.
- A scene row: send the kit session the address, kind, wire range, default, group, one plain sentence (what the viewer sees), and a short label. Continuous rows are 0..1 on the wire; the scene scales.

## Ports and Syphon names

Magic sends every OSCSender of a project to one IP and port, so both slots take OSC on the one scene port. One `three-host` can run both slots at once: it receives the port once and hands every message to each slot's page, and each page keeps its scene's rows.

| Slot | OSC in (udp) | Page (http) | Syphon (Magic sees `<name> - three-host`) |
|---|---|---|---|
| Planet slot, show | 9201 | 9210 | `PLANET_OUT` |
| Colossus slot, show | 9201 | 9211 | `COLOSSUS_OUT` |
| Planet slot, tests | 19201 | 19210 | `THREE_TEST_PLANET` |
| Colossus slot, tests | 19201 | 19211 | `THREE_TEST_COLOSSUS` |

Tests never bind the show ports or publish the show names.

## What the kit owns (do not build it in a scene)

Renderer setup, HDR target (`rgba16float`), bloom, tone mapping (AgX), dither, sRGB output, AA (FXAA after tone mapping), internal resolution scaling to 1920x1080, OSC intake, Takeover, Syphon out, frame timing, the control page, replay and conformance tools. Ask for what is missing: a post node, a control, a budget number.

## Versions

| Version | Date | Change |
|---|---|---|
| v0.8 | 2026-12-16 | `reversedDepth: true` on the scene module turns on the reversed float depth buffer (off by default); `__kit.reversedDepth`. |
| v0.7 | 2026-12-02 | GPU timing measures spans, not sums (TBDR passes overlap), so the scaler no longer locks at 0.75; `passes.compute`; timestamps on before `init`, off while stepping to a still. |
| v0.6 | 2026-12-02 | Shared control page per slot, one ordered stream for OSC and page actions, host beat simulator, live preview, `Check all`, replay inside the host, `kit_conformance.py`. Rebuild your scene (`build.mjs`) to get the new kit runtime. |
| v0.5 | 2026-12-02 | One long-lived `three-host` with slots, start-or-attach helper, Syphon out by WebGPU readback; `__kit.post`; build skips work folders. |
| v0.4 | 2026-12-02 | Post round 2 (4x MSAA scene pass, FXAA after AgX, Catmull-Rom upscale, scale floor 0.75); `?replay=` of recorded OSC; shared headless Chrome. |
| v0.3 | 2026-12-02 | Post chain: HDR, Jimenez bloom, AgX, dither, FXAA, internal resolution scaling with `ctx.post.scale` and `ctx.post.gpu` (docs/port/kit-post-notes.md). |
| v0.2 | 2026-12-02 | Both slots on the one scene port (Magic sends to one port per project); Colossus tests on 19201. |
| v0.1 | 2026-12-02 | Song rows `/vj/build`, `/vj/breakdown`, `/vj/drop`, `/vj/drop_env` in the core. |
| v0 | 2026-12-02 | First shape: scene module, `ctx`, `f`, controls, ports. Renders straight to the canvas with AgX and sRGB; `post.exposure` works, bloom and `grade` not yet; no Syphon out. |
