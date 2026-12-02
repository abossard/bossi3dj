   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:azure-devops-copilot-plugin:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agenticdeck-gh-app-extensions:agenticdeck-canvas)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-flow)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:slopometer)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:cxe-pr-reviews)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:work-map)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-wiki)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:azure-devops)

## 1. What a top professional would do that the draft does not ask for

- **Separate mechanical, thermal, and seismic timescales in `control.js`.** Use critically damped second-order motion for colossal mass (`rise`, plate separation) so stone never snaps like weightless plastic. Give `heat` fast ignition and slow radiative cooling so `drop + 4 s` shows glowing slag and settling ash. Use exact exponential integration (`1 - Math.exp(-dt / tau)`) so envelopes match across 30, 60, and 120 fps.
- **Enforce photo-epilepsy safety by invariant, not tuning.** Build a hard refractory lock (`>= 334 ms` between strobe peaks), a 2-frame pulse cap (`<= 33.4 ms`), and a luminance-slew ceiling directly into `control.js`.
- **Use the bloom-free greyscale value pass as an early lookdev gate, not a final export.** Bloom hides weak sculpture and flat lighting. Verify carved head anatomy, silhouette readability, scale cue, and framing safe-margins across `rise` 0 to 1 in greyscale before enabling bloom.
- **Measure structural state range numerically.** Compute silhouette-mask or edge deltas on the value pass across `idle`, `build`, `drop`, `drop + 4 s`, and `breakdown` to prove posture and plates move, not just crack glow.
- **Engineer the additive-mix channel budget mathematically.** Remove flat ambient fill so stone shadows stay near true zero. Pair warm-neutral grazing key/rim light with a physical blackbody rift ramp (crimson to amber to tight white-gold core) so lit stone never leaks blue or green into `Planet`. Measure stone cool-channel bias and dark-floor lift in `check.py`, not only clipped pixels.
- **Eliminate first-drop and first-cut stalls by measurement.** Pick an articulated fractured-mesh rig over a 15 ms fullscreen raymarch unless a benchmark proves the raymarch runs under 4 ms. Pre-compile every shader and material variant at `init()` with `renderer.compileAsync`, then measure first-drop and first-cut GPU frame time.

## 2. Rawest material to start from

- `osc/contract.json`: raw control rows, groups, ranges, and exact names; check first that `rise`, `rift`, `heat`, `ash`, `key`, and `cam_speed` exist.
- `docs/port/osc/show__drowning.jsonl.gz`: raw live-show OSC stream; measure empirical `dt` jitter, per-row percentiles, burst multiplicity, and quiet intervals before choosing time constants.
- `three/scenes/tectonic_wake/concepts/osc_slices.json`: exact control vectors that drove the approved concept stills.
- `three/kit/` runtime source files alongside `three/kit/API.md`, `three/kit/build.mjs`, `three/kit/smoke/scene.js`, and `docs/port/kit-post-notes.md`: the real HDR target, `ctx.post` bloom/AgX/grade/scale/GPU-timer code, `?still=1` clock, and `window.__kit` contract.
- `three/scenes/tectonic_wake/concepts/tectonic_wake/scene.js`, `concept.md`, `concepts/shared/signal.js`, and `concepts/out/tectonic_wake_*.png`: exact proportions, camera math, shader cost, and baseline pixel distributions.
- `three/scenes/tectonic_wake/review/r2-verdict.json` and `review/concepts-rubric.md`: raw reviewer scores, exact failure reasons, and the grading rubric.
- `three/scenes/planet/concepts/*/shots/*.png`: real additive-compositing partner frames; measure their RGB channel histograms and bright/dark luma percentiles before setting stone exposure and hue.
- `three/scenes/tectonic_wake/concepts/render.mjs`: working headless Chrome WebGPU CDP flags on this machine.
- `AGENTS.md` and `GLOSSARY.md`: repo rules, port bans, and approved terminology.

## 3. Specific methods and tools

- **Empirical data audit (`.venv/bin/python`, `jq`)**: Inspect `osc/contract.json`, `r2-verdict.json`, and `osc_slices.json` with `jq`. Parse `show__drowning.jsonl.gz` in Python to measure real packet `dt`, peak density, and pre-roll duration. Measure RGB histograms of `Planet` frames in Python.
- **Zero-allocation pure control engine (`control.js` + `node --test`)**: Mutate one pre-allocated state struct per step with zero per-frame allocations. Combine clamped `dt`, exact exponential smoothing, critically damped springs, an irrational-ratio idle oscillator (never repeating within 20 s), and a hard strobe refractory governor. Verify with parametrized `node --test` cases: corners, 10-minute stability, 30/60/120 fps invariance, multi-edge bursts, adversarial strobe spam, and full `show__drowning.jsonl.gz` replay.
- **Articulated basalt plate rig + WebGPU TSL materials (`scene.js` + submodules)**: Build articulated interlocking basalt plates, a carved planar head (brow overhang, orbital sockets, cheek planes, fractured crown), an interior molten core mesh for true rift parallax, a grounded shrine and person-sized figure, and a fixed-capacity `InstancedMesh` ash/shard pool. Author `three/tsl` materials with triplanar volcanic strata, roughness breakup, cavity darkening, zero ambient fill, and blackbody rift emission. Pre-warm all variants at `init()` with `renderer.compileAsync`.
- **Headless WebGPU CDP capture (`tools/capture.mjs`)**: Drive Chrome (`--headless=new`) over CDP on an ephemeral loopback port (`127.0.0.1:0`). Assert `window.__kit.backend === 'webgpu'`, `ready === true`, and zero console, page, or WebGPU errors. Capture 20 state-by-cam 1920x1080 stills, the 12-frame 0.25 s drop strip, the greyscale value pass, and `ctx.post.gpu` timing (steady-state median, p95, first drop, and first cut).
- **Photometric, compositing, and structural checker (`tools/check.py` via `.venv/bin/python`)**: Measure luma `p1`, `p5`, `p50`, `p99`, `< 0.05` void share, and `>= 0.99` clipped share. Compute value-pass silhouette deltas across states. Composite frames additively (`min(1, planet + frame)`) over multiple `Planet` shots to measure added clipping, cool/cyan bias on non-rift stone pixels, and dark-floor lift. Verify strip flicker and strobe spacing.
- **Value-first visual review**: Inspect greyscale value-pass contact sheets first for anatomy, scale, and framing, then inspect full graded renders and additive-over-`Planet` composites across iterations.

## 4. What proves the result is right (besides you or me)

- **`node --test three/scenes/tectonic_wake/tests/`**: Mathematical proof of NaN-free outputs, 30/60/120 fps envelope invariance, `<= 3 Hz` and `<= 2`-frame strobe limits under adversarial bursts, 20 s idle non-repetition, multi-edge accumulation, and clean replay of `show__drowning.jsonl.gz`.
- **`node three/kit/build.mjs three/scenes/tectonic_wake` and `tools/capture.mjs`**: Runtime proof that the bundle builds cleanly, renders on WebGPU with zero console, page, or WebGPU errors, and holds `<= 4 ms` scene GPU time (`ctx.post.gpu` median and p95 at chosen `ctx.post.scale`) without a first-drop or first-cut stall.
- **`.venv/bin/python three/scenes/tectonic_wake/tools/check.py`**: Objective pixel proof across all frames: `p1 == 0`, `p5 <= 0.02`, standalone clipped `<= 1%`, measurable value-pass structural change across states, additive-over-`Planet` added clipped `< 5%` with no cyan stone wash or shadow lift, and strip flicker `<= 0.25` mean-luma jump except at the drop edge.
- **Blind visual review (`shot-reviewer`)**: After this build finishes, an independent blind reviewer grades the rendered frames and contact sheets against the frozen rubric with no access to code or notes.

---

# Worker brief: Tectonic Wake production build, part 1

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md` and `GLOSSARY.md` first. Use glossary terms and never use the _Avoid_ words. Do not commit, push, or touch git state.

## 0. Start from raw material

Inspect these primary sources before writing code. Do not rely on summaries.

1. **Check the OSC contract first.** Read `osc/contract.json` with `jq`. Confirm the shared core rows (`level`, `bass`, `beat`, `hue`, `intensity`, `strobe`, `energy`, `hit`, `shock`, `cam`, `takeover`, `build`, `breakdown`, `drop`, `drop_env`) and the scene rows (`rise`, `rift`, `heat`, `ash`, `key`, `cam_speed`). If any of `rise`, `rift`, `heat`, `ash`, `key`, or `cam_speed` are missing from `osc/contract.json`, stop immediately and report the missing rows.
2. **Audit the real OSC stream.** Parse `docs/port/osc/show__drowning.jsonl.gz` in Python. Measure packet `dt` distribution, per-row percentiles, burst counts, and the 3 s pre-roll quiet region. Read `three/scenes/tectonic_wake/concepts/osc_slices.json` with `jq`.
3. **Read the kit runtime source.** Read `three/kit/API.md`, `docs/port/kit-post-notes.md`, `three/kit/smoke/scene.js`, `three/kit/build.mjs`, and the kit runtime files under `three/kit/` that implement HDR targets, `ctx.post` (exposure, bloom, AgX, dither, FXAA, `ctx.post.scale`, `ctx.post.gpu`), `?still=1`, and `window.__kit`.
4. **Read the concept and blind verdict.** Inspect `three/scenes/tectonic_wake/concepts/tectonic_wake/scene.js`, `concept.md`, `concepts/shared/signal.js`, `concepts/render.mjs`, `review/r2-verdict.json` (with `jq`), `review/concepts-rubric.md`, and `concepts/out/tectonic_wake_*.png`.
5. **Measure the real compositing partner.** Sample `three/scenes/planet/concepts/*/shots/*.png` (read-only) in Python. Record their RGB channel histograms and dark/bright luma percentiles so you budget stone hue and luminance against real frames.

## 1. Pure control core (`control.js` + tests)

Create `three/scenes/tectonic_wake/control.js` with zero `three` imports and zero per-frame heap allocations.

- **Inputs and outputs.** Take `f` (`f.c.<row>` in 0..1, `f.hits.<trigger>` rising edges, `f.peak`, `dt`) and update a pre-allocated state object covering posture (`rise`), rift opening and plate separation, thermal state (`heat`), ash emission, key light angle, camera shot and move, and transient impulses.
- **Physical timescale hierarchy.** Use critically damped second-order dynamics for heavy stone mass (`rise`, plate separation) so colossal geometry carries weight and never snaps. Use fast ignition and multi-second radiative decay for `heat` and drop slag so `drop + 4 s` shows cooling embers and settling ash. Keep `hit`, `shock`, and `drop` transients sharp while accumulating multiple edges in one frame without losing energy.
- **Frame-rate invariance.** Clamp `dt` safely and use exact exponential integration (`1 - Math.exp(-dt / tau)`) or sub-stepped spring integration so envelopes match across 30, 60, and 120 fps.
- **Autonomous idle.** Drive subtle breathing, tectonic creak, ember pulse, and camera drift with incommensurate frequencies when no OSC arrives. Idle motion must never repeat within 20 s.
- **Safety invariants.** Clamp every output against NaN, Infinity, and whiteout. Enforce a hard strobe governor: at most 3 flashes per second (`>= 334 ms` refractory window), never full-frame peak for more than 2 frames (`<= 33.4 ms`), and bounded luminance slew.
- **Parametrized tests.** Write `three/scenes/tectonic_wake/tests/control.test.mjs` using `node --test`:
  - Corner matrices (all 0, all 1, alternating extremes, 10-minute stability, zero NaN/Infinity).
  - Frame-rate invariance across 30, 60, and 120 fps on identical input curves.
  - Multi-edge bursts in a single frame retain cumulative impulse.
  - Adversarial strobe spam (every frame = 1) obeys the `<= 3 Hz` and `<= 2`-frame limits.
  - Idle continuity over 20+ s with non-repetition check.
  - Full replay of `docs/port/osc/show__drowning.jsonl.gz`: zero NaN, bounded outputs, smooth idle continuity across the 3 s pre-roll.

## 2. Scene on the kit (`scene.js` + submodules)

Build `three/scenes/tectonic_wake/scene.js` (plus focused modules in `three/scenes/tectonic_wake/`) on the kit API using WebGPU and TSL (`three/tsl`). Use `ctx.post` for exposure, bloom, AgX, and grade; do not add a separate post stack. Preserve what passed in `r2-verdict.json`: monumental silhouette, true black void, low-angle grandeur, tiny shrine and person-sized figure for scale, charcoal-and-ember palette, and large macro rifts.

Fix every weakness from `r2-verdict.json`:

- **Structural state range, not just glow.**
  - `rise` drives articulated posture from kneeling with head bowed to half-risen looking up.
  - Drops physically push rigid basalt plates apart along fracture normals, exposing an interior molten core mesh for real parallax depth, and launch instanced ash and basalt shards that settle over 4+ seconds.
  - `key` swings the grazing directional/spot key light cleanly around the monolith.
  - `/vj/cam` selects 4 composed shots with distinct focal lengths and posture-tracked targets so the head, rifts, and shrine stay framed across all `rise` values: `0` low wide with shrine and figure, `1` face close-up, `2` rifts close-up, `3` high over-the-shoulder. `cam_speed` scales drift and push.
- **Carved ancient head and anatomy.** Build explicit sculpted/procedural planar geometry (heavy brow overhang, recessed orbital sockets with closed or ember-lit eyes, cheek planes, weathered nasal ridge, fractured crown), not a boxy visor. Verify anatomy in the bloom-free greyscale value pass before tuning glow.
- **Additive-mix color discipline.** Use zero flat ambient fill so shadowed basalt sits near true zero. Light stone planes with tight warm-neutral grazing key/rim light and rough/faceted specular breakup. Drive rift and core emission from a physical blackbody curve (deep crimson to amber to a narrow white-gold core only at high `heat`) so non-rift stone stays low-value and never washes to cyan over `Planet`.
- **GPU budget and zero-stall init.** Keep the scene pass at `<= 4 ms` GPU (median and p95 from `ctx.post.gpu`) at your chosen `ctx.post.scale` (0.5..1.0) so the kit holds its 8 ms whole-frame budget with bloom. Prefer articulated procedural meshes with TSL strata/normal detail and a fixed-capacity `InstancedMesh` debris/ash pool; keep a fullscreen SDF raymarch only if a benchmark proves it meets the 4 ms budget with clean close-up detail. Pre-compile every shader and material variant at `init()` with `renderer.compileAsync` so the first drop and first camera cut produce no stall. Keep the render loop free of per-frame JS allocations and GPU resource creation.

## 3. Capture and objective checks (`tools/capture.mjs` + `tools/check.py`)

- **Capture (`three/scenes/tectonic_wake/tools/capture.mjs`).** Follow the working CDP pattern in `concepts/render.mjs`. Launch headless Chrome (`--headless=new`, WebGPU enabled) on an ephemeral loopback port (`127.0.0.1:0`). Verify `window.__kit.backend === 'webgpu'`, `ready === true`, and zero console, page, or WebGPU errors. Write to `three/scenes/tectonic_wake/out/`:
  - 20 stills at 1920x1080: `idle`, `build`, `drop` (0.2 s after drop edge), `drop + 4 s`, and `breakdown`, each for `cam` 0 to 3.
  - 12-frame drop motion strip at 0.25 s steps across a drop edge.
  - Greyscale value pass (no bloom, no grade, luminance only) covering the 5 states and 4 shots (at minimum `cam 0` across all 5 states plus `cam 1..3` at `build` or `drop`).
  - Record `ctx.post.gpu` timing at your chosen `ctx.post.scale`: steady-state median, p95, first-drop frame, and first-camera-cut frame.
- **Photometric and structural audit (`.venv/bin/python three/scenes/tectonic_wake/tools/check.py`).** Print per frame and enforce exit code 0 only when all gates pass:
  - Luma `p1`, `p5`, `p50`, `p99`, share below `0.05`, and clipped share (`>= 0.99`).
  - Structural separation: value-pass silhouette/edge delta confirming `idle`, `build`, `drop`, `drop + 4 s`, and `breakdown` differ structurally, not only in glow.
  - Additive composite (`min(1, planet + frame)`) over bright and typical `Planet` frames (`three/scenes/planet/concepts/*/shots/*.png`, read-only): added clipped share, dark-floor lift, and cool/cyan channel excess in non-rift stone pixels.
  - Drop-strip temporal check: frame-to-frame mean-luma delta across the 12 frames.
- **Value-first visual iteration.** Inspect your greyscale value pass first to verify anatomy, scale cue, silhouette, and 4-shot framing. Then inspect your graded stills and additive-over-`Planet` composites. Iterate until every frame holds up as a still from a high-end film VFX shot or title sequence; a blind reviewer judges them after you.
- **Documentation (`three/scenes/tectonic_wake/README.md`).** Document what the scene is, every control row and its on-screen effect, the 4-shot list, GPU budget numbers and scale, and exact build, capture, and test commands.

## Acceptance test

- `node --test three/scenes/tectonic_wake/tests/` passes.
- `node three/kit/build.mjs three/scenes/tectonic_wake` exits 0 and builds into `dist/`.
- `node three/scenes/tectonic_wake/tools/capture.mjs` exits 0 with backend `webgpu`, zero console, page, or WebGPU errors, and all required frames written to `out/`.
- `.venv/bin/python three/scenes/tectonic_wake/tools/check.py` exits 0 with:
  - `p1 == 0` and `p5 <= 0.02` on every frame.
  - Standalone clipped share `<= 1%` on every frame.
  - Measurable value-pass structural delta between `idle`, `build`, `drop`, and `drop + 4 s`.
  - Additive over `Planet` adds `< 5%` clipped pixels, adds no visible cyan/cool stone wash (`B` and `G` do not dominate `R` in lit stone), and keeps `Planet` dark areas un-lifted.
  - Drop strip shows no frame-to-frame mean-luma jump `> 0.25` except at the drop edge.
- `ctx.post.gpu` at the chosen `ctx.post.scale` reports `<= 4 ms` scene pass (median and p95, indicative if machine is loaded) with no shader-compile spike on the first drop or first cut.
- `three/scenes/tectonic_wake/README.md` is complete and accurate.

## Rules

- Write only inside `three/scenes/tectonic_wake/`. Never modify `three/scenes/tectonic_wake/concepts/`.
- If you need a kit, contract, or host change, do not make it. List it in your final message.
- Ports: never bind udp 9200, 9201, 9202, 6454 or http 8765, 9210, 9211. The test slot is udp 19201 and page 19211, though this task needs no OSC port. Use an ephemeral loopback port (`127.0.0.1:0`) for CDP.
- No Syphon. No Blender, Godot, or Magic. No `three-host` window; run headless Chrome only.
- No package installs, no network access, no git commands that mutate state.
- Allowed shell commands: `node`, `.venv/bin/python`, `python3`, `jq`, and read-only commands. Always read JSON with `jq`, never `grep` or `sed`.
- Final message must contain: what you built, test output tail, `check.py` table, GPU ms (steady-state median, p95, first drop, first cut, and `ctx.post.scale`), the list of kit/contract/host requests, and anything you could not meet.

