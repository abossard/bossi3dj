### (1) What a top professional would do that the brief does not ask for

- **Design motion and musical states before lighting a still**: frozen stills passed on the old Blender planet while live playback strobed. A top VJ director designs four states (calm, build, drop, and idle with no OSC) plus three timescales (sub-second hits, multi-bar phrases, and slow drift) at concept stage, not after the scene is built.
- **Design as one deck in a live mixer**: Magic composites two slots live. A pro plans silhouette readability, a controlled black floor, negative space, and value headroom so crossfades and additive blends with the other slot stay legible instead of clipping to white mud.
- **Keep the OSC surface small, orthogonal, and damped**: rather than exposing dozens of raw shader knobs, a pro defines a tight set of independent controls with shaped curves (log, gamma, asymmetric attack and release) so jittery OSC streams from Magic produce physical motion and extreme combinations never fight or blow out.
- **Allocate a pass-by-pass GPU budget and pre-warm pipelines first**: `three-host` in `ipc` mode leaves ~5.6 ms of a 16.67 ms frame until the kit cuts extraction cost or uses `sck`. A pro budgets geometry, lighting, and post passes against real host overhead, filters roughness to stop sub-pixel shimmer, and compiles every pipeline variant before frame 1 so the first live drop never hitches.
- **Measure response curves, temporal stability, and soak health before visual review**: checking only that every row changes pixels passes a 1-pixel glitch. A pro checks monotonic progression across `0..1`, low flicker during smooth motion, highlight headroom under maximum inputs, and flat memory over a full song.

### (2) Rawest material they would start from

- **Raw OSC traces and Magic's generator equations**: inspect `docs/port/osc/show__drowning.jsonl.gz` (`docs/port/osc/show__drowning.jsonl.gz` is a real-audio capture (song `drowning.mp3`, 287 s, 40 of 44 rows, continuous rows at 100 to 106 Hz); `record-2026-12-02-no-audio.log` belongs to an earlier discarded run and says nothing about it) alongside the onset, envelope, and `--synthetic` 24-bar formulas in `magic/synthwave_magic.py`. This gives the real packet rates, jitter, 50 ms trigger pulses, and silence gaps that the scene must absorb.
- **The live host and Apple Silicon WebGPU limits**: inspect `three/host/src/main.rs`, `three/scenes/proof/main.js`, and `docs/port/gate0b-paths.json`, plus live `navigator.gpu` adapter limits and formats in the Tauri WKWebView. This exposes real `osc_take` batching, Syphon color space and vertical flip, and remaining GPU headroom.
- **Baseline failure artifacts**: inspect `docs/port/look/planet-baseline.jpg` (through `shot-reviewer`) and the failure logs in `STATE.md` and `docs/retrospective-2026-11.md` to list the concrete defects to avoid (flat midtones, high-frequency edge strobe, unmotivated drift, weak depth separation).
- **The other slot's raw concept material**: get the other slot's actual rendered frames, palette temperature, silhouette density, camera scale, and OSC rows, not just a short summary.

### (3) Specific methods and tools they would use

- **Multi-state vertical slices for concepts**: render a 4-tile contact sheet per concept at 1920x1080 (calm, build, drop, and a stress or hue-shifted frame) plus a desaturated luminance check, paired with a signal table that specifies each OSC row's transfer curve, attack and release times, and worst-case clamp.
- **WebGPU and TSL craft (`three@0.187.0`)**: use `WebGPURenderer` and `three/tsl` node materials, GPU instancing or compute buffers (no per-frame JS allocations in the render loop), `PostProcessing` with thresholded HDR bloom and AgX or ACES Filmic tone mapping, analytic or `fwidth` roughness filtering against specular shimmer, `renderer.compileAsync` pre-warming for all state variants, and a decoupled internal render scale that upscales cleanly to 1920x1080.
- **Deterministic replay and consumer-side telemetry**: support a seeded virtual clock for repeatable A/B runs on `docs/port/osc/` captures or `magic/synthwave_magic.py --synthetic`, measured at the Syphon consumer with `three/tests/syphon_probe` (`grab`, `monitor`, `latency`) and `three-host --stats-out --frame-log`.
- **Quantitative gates before images**: script automated checks for per-row pixel delta across `0, 0.25, 0.5, 0.75, 1.0`, rising-edge single-frame `1 -> 0` trigger pulses via `osc_take`, luminance histograms (% crushed black, % clipped > 0.98), steady-state flicker during smooth motion without triggers, and 3 to 5 minute soak pacing and heap growth.
- **Frozen visual triage**: pass a frozen, reference-anchored rubric to `shot-reviewer` using 480 px contact sheets for triage and full 1080p frames wherever fine detail decides the verdict.

### (4) What, other than you or me, would show the result is right

- **Consumer-side pacing and hitch logs (`syphon_probe monitor` and `three-host` stats under `fps_trustworthy`)**: sustained 60 Hz at 1920x1080 over a full-song soak (p50 ~16.67 ms, p99 within frame budget, near-zero missed vsyncs), zero compile hitches (> 33 ms) when firing every trigger and state change for the first time, and flat JS heap and GPU memory.
- **Monotonic, bounded OSC curves on Syphon pixels**: every continuous row changes pixels progressively across `0 -> 0.25 -> 0.5 -> 0.75 -> 1.0` without early saturation; every trigger responds to a single-frame `1 -> 0` pulse and decays cleanly to baseline; simultaneous maximum inputs, all-zero inputs, out-of-range or NaN packets, and 30 s of OSC silence never produce NaN pixels, whiteout clipping, or dropped frames.
- **Photometric and temporal telemetry on captured frames**: low frame-to-frame flicker during smooth motion with no triggers (ruling out specular or edge strobe), time-aligned energy spikes on musical hits within the OSC-to-Syphon latency budget, and luminance headroom that holds upright 16x9 luma correlation > 0.9 through Magic and stays legible under crossfade and additive mixes.
- **Macro correlation with musical structure**: on a full song trace (a real audio capture from Magic or Magic's 24-bar `--synthetic` loop), frame-level visual energy separates breakdown, groove, build, and drop purely from OSC input, with no music logic inside the scene.

---

## Rewritten prompt

# Session brief: new scene in the Planet slot

Repo `bossi3dj`, branch `integration/presentable`, main checkout.

## Scope and rules

- **Read first**: `AGENTS.md`, issue `#33` (body, decisions of 2026-12-02, last 3 comments), and `docs/port/gate0b-notes.md`.
- **No legacy anchor**: the old Synthwave Planet (Blender) is neither the target nor a reference. The user is "not a fan" and wants a new three.js scene that far outperforms it.
- **Write scope**: write only inside `three/scenes/planet/` (rename the folder once the user picks a named concept). Shared code (host, `three/kit/`, control page, `osc/contract.json`, Magic generator) belongs to the kit session: send it concrete requests for any kit, host, contract, or Magic change that you need.
- **Copilot worker**: use the Copilot worker (`gemini-4-neon`, xhigh, long_context) heavily for visual and UX work. Every worker brief must name its acceptance test, go through `docs/port/briefs/metaprompt.md` first, use scoped `--allow-tool`, and run fresh. Review every diff, and log credits per brief in a `#33` comment.
- **Images**: view and judge images only through the `shot-reviewer` subagent (never load images into your own context).
- **Shared GPU and ports**: run one live GPU app at a time. Bind test ports and publish test Syphon names only (never show ports or show Syphon names).
- **Git**: commit only your own files by path. Do not push.

## Before Step 1: ground in raw material

Inspect these primary artifacts before designing concepts:
1. **Real OSC behavior**: read `magic/synthwave_magic.py` (onset, envelope, auto-structure, and `--synthetic` 24-bar formulas) and inspect `docs/port/osc/show__drowning.jsonl.gz` . Note: `docs/port/osc/show__drowning.jsonl.gz` is a real-audio capture (song `drowning.mp3`, 287 s, 40 of 44 rows, continuous rows at 100 to 106 Hz); `record-2026-12-02-no-audio.log` belongs to an earlier discarded run and says nothing about it. Note actual update rates, signal jitter, 50 ms trigger pulses, and silence gaps.
2. **Real host pipeline**: inspect `three/host/src/main.rs`, `three/scenes/proof/main.js`, and `docs/port/gate0b-paths.json` (plus the WebGPU adapter limits that the kit session proves in WKWebView) to establish your real per-frame GPU headroom and exact `osc_take` and Syphon color behavior.
3. **Baseline failures**: send `docs/port/look/planet-baseline.jpg` through `shot-reviewer` and read the planet failure notes in `STATE.md` and `docs/retrospective-2026-11.md` to record a short list of visual and temporal defects that your concepts must eliminate (such as flat midtones, sub-pixel shimmer, unmotivated drift, and weak depth separation).
4. **Other slot's actual material**: ask the other slot's session for its rendered concept frames, palette temperature, spatial scale, silhouette density, and OSC rows so your concepts contrast optically when Magic mixes both slots live.

## Step 1: Concept round (stop for user pick)

Develop 3 distinct concepts for a music-driven live VJ scene, each anchored in named high-end references (film, games, motion design) and designed as a live mixer deck that contrasts with the other slot in spatial scale, palette temperature, silhouette density, and motion tempo.

For each concept, deliver:
1. **Multi-state three.js render (1920x1080)** built by the Copilot worker: one 4-tile contact sheet (calm/breakdown, build, drop/peak, and hue-shifted or high-intensity stress) plus a desaturated luminance check, proving the concept holds strong value hierarchy, depth separation, and black-floor headroom for live Magic blends (crossfade and additive). Triage sheets through `shot-reviewer` before presenting them to the user.
2. **Temporal grammar**: specify how the scene behaves across four states (calm, build, drop, and idle with no OSC) and three timescales (sub-second hits, multi-bar phrases, and slow drift).
3. **Tight, orthogonal OSC contract**: list the minimal rows that the scene needs (shared core plus its own), with a signal table naming each row's wire range, physical visual mechanism, transfer curve (linear, log, gamma), attack and release damping (ms), and worst-case clamp. Keep music interpretation in Magic; the scene reads controls only.
4. **GPU budget sketch**: name the main render passes and show how the concept fits the 16.67 ms 60 fps budget on Apple Silicon (including host Syphon overhead and internal resolution scaling).

**Completion gate for Step 1**: all 3 concepts have distinct visual and temporal identities, verified contrast against the other slot's real concept material, 1920x1080 multi-state renders triaged by `shot-reviewer`, and complete signal tables. Stop and ask the user to pick one concept before building.

## Step 2: Production build

Build the picked concept in `three/scenes/<name>/` (renaming `planet/` once named) at production quality on `three@0.187.0` using WebGPU and TSL (`WebGPURenderer` and `three/tsl`, falling back only if the kit session's numbers prove WebGL2 is required):

- **Look and craft**: HDR lighting, thresholded bloom, AgX or ACES Filmic tone mapping, anti-aliasing plus shader-level specular and roughness filtering (`fwidth` or analytic) to prevent sub-pixel shimmer, rich geometric and material detail, and clean silhouette and black-floor headroom for live mixing in Magic.
- **Performance and determinism**: 60 fps output at 1920x1080 (decoupled internal render scale may scale and upscale cleanly). Keep the render loop free of per-frame JS heap allocations; use GPU instancing or compute buffers where geometry scales. Pre-warm every shader and pipeline variant with `renderer.compileAsync` during startup so no live drop or state switch triggers a compile hitch. Support a seeded, deterministic virtual-clock replay mode for repeatable A/B testing without changing live free-run behavior.
- **Control discipline**: drive the scene only from OSC rows pulled in arrival order via `osc_take` (preserving single-frame `1 -> 0` rising edges). Shape and damp every control per Step 1's signal table so raw Magic streams move physically, simultaneous maximum inputs stay legible, out-of-range or NaN packets clamp safely, and OSC silence holds a deliberate idle state. Send any needed contract, kit, or Magic generator updates to the kit session.

**Completion gate for Step 2**: the scene runs inside `three-host` on test ports and test Syphon names with zero console or WebGPU validation errors, pre-warmed pipelines, and all requested kit and contract rows wired.

## Step 3: Quantitative and visual verification (numbers before images)

Pass all numeric gates on test ports and test Syphon names before running visual review rounds. Keep every script that produces reported numbers in the repo (`three/scenes/<name>/` or via `three/kit/`).

1. **OSC conformance and stress (consumer-side on Syphon pixels)**:
   - Sweep every continuous row across `0.0, 0.25, 0.5, 0.75, 1.0` and verify measurable, monotonic pixel progression without dead zones or early saturation.
   - Fire every trigger row with single-frame `1 -> 0` pulses and verify rising-edge response and clean decay back to baseline.
   - Stress-test simultaneous all-max inputs, all-zero inputs, out-of-range/NaN packets, and 30 s of OSC silence: confirm zero NaN pixels, zero whiteout blowouts, and bounded highlight clipping (% pixels > 0.98) and black floor.
2. **Photometric, temporal, and musical-structure telemetry**:
   - Measure steady-state temporal flicker during smooth camera motion with no triggers (confirming no specular or edge strobe) alongside transient delta spikes time-aligned to beat and hit triggers within the OSC-to-Syphon latency budget.
   - Replay a full-song OSC trace (real audio capture in `docs/port/osc/`, or Magic's 24-bar `--synthetic` breakdown/build/drop loop until a real capture exists) and confirm that frame-level visual energy separates macro sections (breakdown < groove < build < drop) purely from OSC input.
   - Verify Magic round-trip uptake and upright orientation (16x9 luma correlation > 0.9) plus clean headroom when mixed with a second source.
3. **Frame budget and soak under `fps_trustworthy`**:
   - Measure at the Syphon consumer (`three/tests/syphon_probe monitor` plus `three-host --stats-out --frame-log`) over a full-song soak (3 to 5 min) with `make status` reporting `fps_trustworthy`: sustained 60 Hz at 1920x1080 (p50 ~16.67 ms, p99 within frame budget, near-zero missed vsyncs), zero first-use compile hitches (> 33 ms) across all triggers and states, and flat JS heap and GPU memory.
4. **Frozen reference-anchored visual review**:
   - Freeze one written rubric derived from the picked references (value hierarchy, depth cues, anti-aliasing and shimmer absence, material response, bloom discipline, and calm-vs-drop contrast).
   - Capture Syphon grabs from Magic on a real song across representative musical states and submit them to `shot-reviewer` (480 px contact sheets for triage, full 1080p frames for `needs_full_size` checks; at most 36 images per call). Fix any failure, re-verify numeric gates, and keep the rubric frozen for the round.
5. **Final handoff**: once every numeric gate and `shot-reviewer` verdict passes, hand off to the user for the live call.

