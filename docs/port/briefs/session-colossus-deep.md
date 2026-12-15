### (1) What a top professional does here that the brief misses

- **Designs a kinetic state system, not a hero still.** A live VJ piece must hold attention over a 3 to 5 minute song across silence/idle, breakdown, build, drop, and performer takeover. Pitching one static frame hides dead motion, temporal aliasing, and 20-second repetition.
- **Engineers live-mix compositing contrast against the other slot.** Contrasting "vibes" fails on a mixer. A show designer separates the two Syphon slots along measurable visual axes: black floor and negative space (so additive/screen blends do not turn milky), dominant spatial frequency (macro architecture vs fine particles), camera motion vector, palette gamut, and rhythmic inertia.
- **Treats OSC mapping as a playable instrument.** "Every row moves pixels" is only a wiring check. A pro designs orthogonal controls, perceptual transfer curves, fast attack/decay impulse envelopes for triggers vs slow inertia for macro mood, stair-step smoothing for ~30 Hz OSC streams, and corner-state safety (no whiteout, NaN, or seizure-grade flicker when sliders hit extremes).
- **Budgets the Apple Silicon frame pass-by-pass from frame zero.** `three/host` currently spends ~11 ms of 16.67 ms on `ipc` readback (until kit cuts it) and shares the GPU with Magic. A real-time graphics lead picks one signature technique done at film grade, pre-compiles every TSL/WGSL shader permutation at boot (zero mid-drop stalls), eliminates per-frame JS allocations, and suppresses sub-pixel shimmer analytically before tuning bloom.
- **Runs value-first look-dev before post-processing.** Blocking lighting, silhouette, scale cues, and true blacks in greyscale clay catches flat framing that bloom and colour grading only disguise.

### (2) Rawest material to start from (instead of digested summaries)

- **Raw Magic audio-to-OSC expressions and recorded packet streams:** `magic/synthwave_magic.py` (exact 5-band envelopes, onset decay rates, `Build`/`Breakdown`/`DropEnv`, 50 ms trigger pulses) and raw `.jsonl.gz` captures in `docs/port/osc/` (`docs/port/osc/show__drowning.jsonl.gz` is a real-audio capture (song `drowning.mp3`, 287 s, 40 of 44 rows, continuous rows at 100 to 106 Hz); `record-2026-12-02-no-audio.log` belongs to an earlier discarded run and says nothing about it; design against these traces, not the prose in `osc/CONTROLS.md`).
- **Actual rejected pixels and failure post-mortems:** `docs/port/look/colossus-baseline.jpg`, `docs/port/look/planet-baseline.jpg`, `docs/handover/godot-parked.md`, and `docs/retrospective-2026-11.md` (lifted grey blacks, 45 px silhouette without scale cues, still-frame rubrics that passed ugly motion, wireframe temporal strobe).
- **Live runtime and host code on this Mac:** `three/host/src/osc.rs`, `three/host/native/syphon_bridge.m`, `three/scenes/proof/main.js`, `docs/port/gate0b-paths.json`, and real WKWebView `navigator.gpu` adapter limits and remaining ms budget after host frame capture.
- **Measurable reference plates and the other slot's concrete axes:** Specific reference shots decomposed into key-to-fill ratio, OKLCH palette, silhouette-to-negative-space ratio, focal length, and motion cadence, paired with the Planet slot session's concrete tonal key, spatial frequency, camera axis, and proposed OSC rows.

### (3) Specific methods and tools

- **Signal profiling and pure-model simulation:** Python (`gzip`, `json`) histograms of real-song OSC streams (Hz, max per-frame delta, section lengths, trigger bursts), followed by a headless Node unit-tested control/envelope model covering multi-edge same-frame `osc_take` bursts, clamping, corner states, and autonomous idle continuity.
- **Value-first look-dev in `three@0.187.0` WebGPU/TSL:** Greyscale clay lighting blockout verified at 240 px thumbnail scale before colour/post; linear HDR half-float `PostProcessing` graph with selective thresholded bloom, AgX/ACES tone mapping, analytical `fwidth` / TAA / MSAA anti-shimmer, `renderer.compileAsync` shader warm-up across all active states, and zero per-frame JS heap churn.
- **Automated pixel-stream and mixer verification (Python + NumPy/Pillow on Syphon grabs):** Luminance histograms (p1/p5 black floor, highlight clip %), frame-to-frame temporal flicker index across calm/build/drop, per-row isolation + corner-stress matrix (`all-0`, `all-1`, `blackout`, `silence-to-drop`), section-to-section perceptual distance (anti-repetition over 3 minutes), and a test `.magic` project (`magic/magicproj.py`) blending the scene against a Planet-slot proxy (crossfade, additive, luma key).
- **Consumer-side pacing telemetry:** `three/tests/syphon_probe` (`monitor`, `latency`, `grab_pair`) on test Syphon names + `three-host --frame-log --stats-out` over a full song-length replay under `fps_trustworthy`.
- **Falsifiable rubric via `shot-reviewer`:** Contact sheets (480 px tiles, <=36 images) for state matrices and beat/drop temporal strips, plus full-res frames for AA/banding/blacks, scored against reference-derived photographic criteria (no comparison with the old scene: the user ruled out an A/B against it).

### (4) External signals (other than you or me) that prove it is right

- **Consumer-side 60 Hz pacing under `fps_trustworthy`:** `syphon_probe monitor` over a full 3 to 5 minute song replay at 1920x1080 shows ~16.67 ms p50, p99 within frame budget, <0.2% missed vsyncs, zero post-boot shader-compile stalls on the first drop, flat heap/VRAM, and OSC-to-Syphon trigger latency within target.
- **Clean pixel-stream invariants across replay and stress sweeps:** Every scene OSC row produces monotonic, distinct pixel change in isolation; extreme corners never produce NaN, lifted milky blacks, or unintended whiteout; temporal flicker stays below threshold in calm glides while breakdown/build/drop show clear luminance and kinetic separation.
- **Live Magic compositor proof on real audio:** `syphon_probe grab_pair` on Magic's test Syphon output confirms upright orientation and luma correlation (`corr_upright > 0.9`, `> corr_flipped`), clean blends with the other slot without muddy blacks or clipped highlights, and visible alignment to the song's real structure.
- **Frozen rubric + live performance test:** `shot-reviewer` passes the frozen rubric on both full frames and motion strips; then the performer plays a full 3+ minute track live with Magic mixing and control takeover and confirms it stays compelling and playable without babysitting.

## Rewritten prompt

# Session brief: new scene in the Colossus slot

Repo `bossi3dj`, branch `integration/presentable`, main checkout.

## Starting material (inspect raw sources first)

Read `AGENTS.md`, issue `#33` (body, decisions of 2026-12-02, last 3 comments), and `docs/port/gate0b-notes.md`. Before designing anything, inspect the raw inputs directly:
- **Real OSC dynamics:** read `magic/synthwave_magic.py` (band envelopes, onset decays, `Build`/`Breakdown`/`DropEnv`, 50 ms triggers) and profile `docs/port/osc/*.jsonl.gz` (`docs/port/osc/show__drowning.jsonl.gz` is a real-audio capture (song `drowning.mp3`, 287 s, 40 of 44 rows, continuous rows at 100 to 106 Hz); `record-2026-12-02-no-audio.log` belongs to an earlier discarded run and says nothing about it).
- **Host/pipeline constraints:** read `three/host/src/osc.rs`, `three/host/native/syphon_bridge.m`, `three/scenes/proof/main.js`, and `docs/port/gate0b-paths.json` to know the exact `osc_take` message shape, sRGB/orientation rules, and remaining ms render budget inside the 16.67 ms 1080p60 frame.
- **Failure modes to avoid (not a target or reference):** the old Godot Colossus scene is rejected ("not a fan"; user wants a new three.js scene that far outperforms it). Inspect `docs/handover/godot-parked.md` and `docs/port/look/colossus-baseline.jpg` (via `shot-reviewer` only, never in your own context) solely to avoid repeating its traps: lifted grey blacks, tiny unreadable silhouettes without scale cues, and still-frame rubrics that pass ugly motion.

## Ownership and boundaries

- Write **only** inside `three/scenes/colossus/` (rename the folder once the user picks a named concept). Every script that produces a reported metric or capture lives under your scene folder, never in `/tmp`.
- Shared code (`three/host/`, `three/kit/`, control page, `osc/contract.json`, `osc/CONTROLS.md`, `magic/`) belongs to the kit session: send it concrete change requests (including needed shared/scene OSC rows, WebGPU/TSL post primitives, live-audio OSC logs, or readback budget).
- The scene owns **zero music analysis logic**. Magic decides what the music means; the scene only takes OSC rows and shapes visual response (smoothing, inertia, attack/decay, autonomous idle when silent).

## Steps

### 1. Concept round (design a kinetic visual system, not a wallpaper)

- Ask the Planet-slot session for its concepts' concrete visual parameters: tonal key, black floor, colour gamut, dominant spatial frequency, camera motion axis, rhythmic inertia, and proposed OSC rows.
- Produce **3 distinct concepts** for a music-driven live VJ scene that **contrast with the other slot along measurable live-mix axes** (so Magic can crossfade, additive/screen blend, or hard-cut between both slots without muddy blacks or blown highlights).
- Anchor each concept in named high-end references (film, games, motion design), broken down into concrete visual mechanics (key-to-fill lighting, palette, negative space / black floor, silhouette and scale cues, camera grammar, signature GPU technique that fits Apple Silicon 1080p60).
- For each concept, specify:
  1. **State grammar across a song:** how the picture transforms across silence/idle, calm/breakdown, tension build, and drop without repeating itself after 20 seconds.
  2. **Playable control surface:** proposed OSC rows (shared core plus scene-specific), wire `0..1` transfer curves, orthogonal axes, trigger impulse behavior, and idle fallback.
  3. **Three.js concept renders (1920x1080) by the Copilot worker:** one hero frame plus a 3-state contact strip (calm/idle, build, drop) so the user judges kinetic range and black floor, not a single static frame.
- Stop and ask the user to pick one concept and confirm its look direction.

### 2. Production build (budgeted, value-first, instrument-grade)

Build the picked concept in `three/scenes/<name>/` using `three/kit/` (WebGPU/TSL, linear HDR half-float pipeline, selectively thresholded bloom, AgX/ACES tone mapping, anti-shimmer AA, dynamic internal-resolution scaling outputting 1920x1080 at 60 fps):
- **Pure state/envelope core first:** build and unit-test (headless Node) the OSC state machine, attack/decay envelopes, multi-edge rising-edge preservation within one `osc_take` batch, stair-step smoothing for ~30 Hz streams, clamping, corner-state invariants (no NaN/Inf, bounded exposure/camera), and seamless autonomous idle.
- **Value-first look-dev:** prove greyscale lighting, 3-value hierarchy, true black floor, silhouette readability at 240 px thumbnail scale, and scale cues before layering colour grading and bloom.
- **One signature technique at film fidelity, zero hitches:** pass-by-pass GPU budget inside the kit's remaining frame budget, `renderer.compileAsync` shader warm-up over all active effect states at boot (no mid-drop compile stalls), zero per-frame JS heap allocations, and analytical anti-aliasing (`fwidth`/TAA/MSAA) so motion never shimmers or strobes.
- **Live-mix check:** verify clean crossfade and additive/luma blending against a Planet-slot proxy in a test `.magic` project (`magic/magicproj.py`).

### 3. Verification and definition of done (numbers before images)

All scripts committed in your folder; run numeric gates before requesting image review:
1. **OSC replay conformance & corner stress:** replay a real-audio song OSC log plus isolated per-row sweeps and corner extremes (`all-0`, `all-1`, `blackout`, `rapid-drop+strobe`, `60s-idle`) on test ports/Syphon names. Report per-row measurable pixel delta (every scene row monotonic and alive, zero dead/fighting controls), luminance histograms (black floor p1/p5, highlight clip %), temporal flicker index across calm/build/drop, and section-to-section visual contrast over 3+ minutes.
2. **Consumer-side frame budget under `fps_trustworthy`:** run `three/tests/syphon_probe` (`monitor` and `latency`) plus `three-host --frame-log --stats-out` over a full 3 to 5 minute song replay at 1920x1080. Meet 60 fps output pacing (~16.67 ms p50, bounded p99, <0.2% missed vsyncs, zero post-boot compile hitches, stable memory, low OSC-to-Syphon latency).
3. **Magic end-to-end live-mix grabs:** capture Syphon grabs from Magic's test output on a real song; verify upright orientation and luma correlation (`corr_upright > 0.9`, `> corr_flipped`) and clean compositing with the other slot.
4. **Frozen rubric via `shot-reviewer`:** freeze a falsifiable rubric derived from the picked references (value hierarchy, black floor, material/light response, depth/scale, AA/banding, temporal cleanliness across calm/build/drop strips). Score contact sheets (480 px tiles, <=36 images) and full-res detail frames through `shot-reviewer`.
5. **User's live call:** hand over the tested build for the user's live performance test on a real song with Magic mixing.

## Worker, image, GPU, and git rules

- Use the Copilot worker (`gemini-4-neon`, `xhigh`, `long_context`) heavily for visual and UX work; each worker brief names its acceptance test, goes through `docs/port/briefs/metaprompt.md` first, uses scoped `--allow-tool`, and runs fresh. Review every diff and log credits per brief in an issue `#33` comment.
- Images go **only** through `shot-reviewer` (never read images into your own context; <=36 images per call, 480 px contact sheets for triage, full-res only where detail matters).
- One live GPU app at a time; use test ports and test Syphon names only (never show ports 9201, 9202, 6454 or show Syphon names).
- Commit only your files by path, no push.

