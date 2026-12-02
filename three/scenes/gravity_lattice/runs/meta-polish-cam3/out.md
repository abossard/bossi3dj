   Approval check
     └ ✗ Denied, no one to approve extension launch (user:cxe-pr-reviews)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:slopometer)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:work-map)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:azure-devops-copilot-plugin:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agenticdeck-gh-app-extensions:agenticdeck-canvas)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-flow)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-wiki)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:azure-devops)

## 1. What a top professional would do that the draft omits

- **Prove root causes by isolation before editing shaders.** Do not edit from guesses. Isolate whether the orb glyph comes from crossed-plane intersections, a polar UV pinch (`atan2` at `r -> 0`), high-frequency aliasing, or bloom clipping. Isolate whether orb dimness comes from grazing view-angle fade (`dot(N, V)`), abyss fog extinction, or low idle/breakdown emission. Isolate which exact pass lifts `drop_cam1` pixels above near-black (fog floor, bloom spill, ambient fill, or tone-map toe).
- **Fix scale collapse on slab tops, not only pattern repetition.** Randomizing seeds on a per-slab box UV still reads as varied crates from 200 m. Separate continuous world-space macro-geology (strata and faults crossing neighboring slabs) from instance-seeded asymmetric plate subdivisions. Compute the exact meters-per-pixel footprint at cam 3 (1080p from 200 m) and band-limit details to survive it.
- **Lock cams 0 to 2 by orientation and filter roughness analytically.** Gate top-face material changes on top-facing normals (`N.y`) so vertical faces stay unchanged. Apply derivative-based specular anti-aliasing (normal-variance roughness filtering via `dFdx`/`dFdy`) so roughness breakup holds contrast at 200 m without sub-pixel sparkle.
- **Check temporal stability across a live cycle, not only stills.** Render a short multi-phase sequence on cam 3 to confirm smooth strand and scan-pulse motion without strobing, popping, or slab-edge crawl.
- **Make the new `check.py` gates impossible to game.** Whole-frame autocorrelation on cam 3 is dominated by the regular slab grid spacing, not surface motifs. Measure mean-subtracted normalized cross-correlation (NCC) inside masked neighboring slab tops, paired with a minimum top-face local-contrast floor so flat grey cannot pass. Pair the `drop_cam1` black-floor gate (>35% near-black) with a peak-luminance preservation check (`p99` and highlight-to-median contrast) so dimming the drop fails.
- **Run numerical non-regression diffs across all 24 frames before looking at pixels.** Compare SSIM, luminance CDFs, and peak values against `runs/polish-cam3/baseline/` so subtle shifts on the other 15 frames surface immediately.

## 2. Rawest material they would start from

- **Native 1080p baseline PNGs in `runs/polish-cam3/baseline/`:** raw pixel arrays, 1:1 crops of 4 to 6 neighboring slab tops (`drop_cam3`, `drop4_cam3`, `build_cam3`), 1:1 crops of the beam orb core (`idle_cam3`, `breakdown_cam3`, `drop_cam3`), and full luminance histograms for `drop_cam1`.
- **Un-digested scene source in `three/scenes/gravity_lattice/`:** slab mesh and UV generation, instancing attributes, material/shader code (WGSL/TSL/GLSL), beam geometry and shader, lighting, fog, bloom, tone mapping, camera transforms/FOVs, and OSC preset definitions.
- **Verbatim contract and verification files:** `three/scenes/gravity_lattice/tools/check.py` (exact near-black threshold and cam 3 glow-edge math), `three/scenes/gravity_lattice/tools/capture.mjs` (exact camera presets, frame timing, and render pipeline), `three/scenes/gravity_lattice/review/production-rubric.md`, and `three/scenes/gravity_lattice/review/production-r4-verdict.json` (read via `jq`).
- **Measured baseline GPU pass timing:** raw scene-pass `p50` and `p95` ms before any shader change, establishing real headroom under the 4 ms budget.

## 3. Specific methods and tools they would use

- **Pixel forensics in `.venv/bin/python` (NumPy / Pillow) on `runs/polish-cam3/baseline/`:**
  - Measure slab-top pixel extents on cam 3 frames, extract aligned interior ROIs across adjacent slabs, and compute pairwise mean-subtracted NCC plus 2D FFT radial power spectra.
  - Extract 1:1 crops around the beam orb in `idle_cam3` and `breakdown_cam3`. Compute radial intensity `I(r)` and angular variance `Var_theta(I)` per radius to pinpoint the glyph radius and glow-edge margin.
  - Compute the 0% to 15% luminance CDF on `drop_cam1` and mask pixels sitting just above the near-black cutoff to locate the lifted region (void, fog, bloom halo, or shadow faces).
- **Causal isolation via temporary diagnostic toggles (removed before completion):**
  - Toggle beam geometry and shader terms individually (geometry/alpha, strands, interference/scan, view-angle falloff, bloom) to identify the exact line causing the glyph and dimness.
  - Measure `drop_cam1` near-black pixel fraction with fog, bloom, and ambient/IBL disabled individually to isolate the parasitic floor lift.
- **Targeted WebGPU / Three.js look-dev methods:**
  - *Slab tops:* `smoothstep` blend on top normal (`N.y`); continuous world-space domain-warped geological strata across slabs; instance-seeded asymmetric plate splits (varied proportions, no centered cross) mixing cleaved basalt and blackened steel; perimeter/seam edge wear clamped with `fwidth`; normal-variance specular anti-aliasing.
  - *Beam orb:* remove axial intersections or pole singularities using continuous 3D coordinates or smooth radial pole damping (`smoothstep` zeroing angular harmonics near `r = 0`), clamp strand frequencies below cam 3 Nyquist, and separate overhead core emission from oblique sheet attenuation while keeping monotonic radial glow falloff.
  - *`drop_cam1`:* reclaim black floor strictly at the low end (tighten bloom threshold/knee, reduce void fog floor, or lower shadow-side ambient fill) while holding emissive and specular highlights steady.
- **Multi-phase temporal check and full-set numerical diff:**
  - Capture 4 to 6 time offsets across one scan/pulse cycle on cam 3 to confirm live seam motion and zero edge shimmer.
  - Run automated baseline-vs-new metrics across all 24 frames, verify GPU `p95` ms under `tools/gpu_lock.py`, and inspect full-size cam 3 frames/crops plus the other 15 frames.

## 4. What proves the result is right (other than you or me)

- **Blind reviewer verdict on the frozen rubric:** a blind reviewer with no knowledge of the edits passes all 24 frames against `three/scenes/gravity_lattice/review/production-rubric.md`, confirming monumental varied strata, zero orb glyph, living seam readability from above, full drop intensity on `drop_cam1`, and zero regressions on cams 0 to 2.
- **Cheat-proof numerical gates in `three/scenes/gravity_lattice/tools/check.py` (compared to `runs/polish-cam3/baseline/`):**
  - Masked neighbor-slab top-face NCC drops clearly below round 4 on `drop_cam3`, `drop4_cam3`, and `build_cam3`, while top-face local contrast stays above a minimum floor.
  - On `idle_cam3` and `breakdown_cam3`, orb core visibility rises above baseline, inner-core angular/high-frequency glyph energy drops, temporal phase delta confirms active pulse motion, and the cam 3 glow-edge gate still passes.
  - On `drop_cam1`, near-black fraction exceeds 35% while `p99` luminance and highlight-to-median contrast remain within a tight band of round 4.
  - On the other 15 frames (cams 0 to 2 excluding `drop_cam1`), SSIM and luminance stats confirm no unintended drift from baseline.
- **Automated build, test, conformance, and performance gates (under `tools/gpu_lock.py`):**
  - `node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes.
  - `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
  - `node three/scenes/gravity_lattice/tools/capture.mjs` exits 0 on WebGPU with zero console or validation errors.
  - `python3 three/tests/kit_conformance.py --scene three/scenes/gravity_lattice` exits 0 with all 20 scene rows marked `effect`.
  - Scene pass GPU frame time stays at or below 4.0 ms `p95`.

---

# Worker brief: Gravity Lattice, cam 3 polish

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md`, `GLOSSARY.md`, `three/kit/API.md`, and `three/scenes/gravity_lattice/README.md` first. Do not commit, push, or touch git state.

## Where it stands

Gravity Lattice passes the frozen rubric `three/scenes/gravity_lattice/review/production-rubric.md` on all 24 images (round 4, `three/scenes/gravity_lattice/review/production-r4-verdict.json`) and passes all 20 scene rows in kit conformance. Round 4 baseline PNGs are saved in `runs/polish-cam3/baseline/`. This polish round targets only the three weakest points:

1. `drop_cam3`, `drop4_cam3`, and `build_cam3`: slab tops seen from above read as repeated crates with the same panel-and-cross motif.
2. `idle_cam3` and `breakdown_cam3`: the beam orb in the abyss is dim and shows a small internal glyph artifact at full size.
3. `drop_cam1`: the black floor sits near the 25% minimum.

Keep scope strictly on these three targets. Do not redesign the scene or alter the passing look of cams 0 to 2 beyond what `drop_cam1`'s black floor needs.

## Phase 1: Raw material and causal diagnosis (before editing shaders)

Read the raw artifacts directly rather than relying on summaries:

- Inspect verbatim `three/scenes/gravity_lattice/review/production-rubric.md`, `three/scenes/gravity_lattice/review/production-r4-verdict.json` (with `jq`), `three/scenes/gravity_lattice/tools/check.py`, `three/scenes/gravity_lattice/tools/capture.mjs`, and the scene shader, geometry, lighting, fog, bloom, and camera source files.
- Measure current baseline scene-pass GPU `p50`/`p95` ms so your shader changes respect the 4.0 ms `p95` budget.
- Run pixel forensics in `.venv/bin/python` on `runs/polish-cam3/baseline/`:
  - **Slab tops:** measure slab top pixel size at cam 3 (1080p from 200 m), extract aligned interior top-face ROIs from neighboring slabs in `drop_cam3`, `drop4_cam3`, and `build_cam3`, and compute pairwise mean-subtracted normalized cross-correlation (NCC) plus 2D FFT spatial-frequency energy.
  - **Orb glyph and dimness:** extract 1:1 crops around the beam orb in `idle_cam3` and `breakdown_cam3`. Compute radial intensity `I(r)` and angular variance `Var_theta(I)` per radius to locate the glyph radius and check margin on the existing glow-edge gate. Use temporary shader/geometry toggles to prove the exact causal line for the glyph (crossed-plane intersection, polar `atan2` singularity, frequency aliasing, or bloom clipping) and for overhead dimness (view-angle falloff, fog extinction, or low idle/breakdown emission).
  - **`drop_cam1` black floor:** compute the 0% to 15% luminance CDF using `check.py`'s exact near-black threshold and mask which image regions sit just above the cutoff. Toggle fog, bloom, and ambient/IBL individually to prove which pass lifts the floor.

Remove all temporary diagnostic toggles before finishing.

## Phase 2: Surgical fixes

- **Cam 3 slab tops (scale + de-repetition):**
  - Gate top-face shading cleanly on top normals (`N.y`) so vertical faces seen in cams 0 to 2 stay locked.
  - Layer continuous world-space geological strata and fault lines across slabs so they read as parts of one tower hundreds of meters tall, not separate crates.
  - Combine strata with instance-seeded asymmetric plate subdivisions (varied proportions per slab, never a centered cross) mixing cleaved basalt and blackened steel.
  - Concentrate wear on slab perimeters and plate seams. Band-limit detail to the cam 3 meters-per-pixel footprint using `fwidth`, and apply normal-variance specular anti-aliasing (`dFdx`/`dFdy`) so roughness breakup survives cleanly at 1080p from 200 m without shimmer.
- **Cam 3 beam orb (singularity-free living seam):**
  - Remove the proven root cause of the internal glyph (eliminate crossed-plane edge seams or polar singularities via continuous 3D coordinates or smooth radial pole damping near `r = 0`, and clamp strand frequencies below cam 3 Nyquist).
  - Decouple overhead core visibility from oblique sheet fade so `idle_cam3` and `breakdown_cam3` read from above as a living seam with visible strands and an active scan pulse, not a dim dot.
  - Preserve a smooth monotonic radial falloff so the cam 3 glow-edge gate passes with margin.
- **`drop_cam1` black floor (contrast-preserving):**
  - Raise `drop_cam1` near-black pixels strictly above 35% by cutting the proven parasitic floor lift (bloom threshold/knee, void fog floor, or shadow-side ambient fill).
  - Preserve `drop_cam1`'s peak drop intensity (`p99` luminance and highlight-to-median contrast).

## Phase 3: Verification and acceptance gates

Update `three/scenes/gravity_lattice/tools/check.py` with cheat-proof gates checked against `runs/polish-cam3/baseline/`:

- **Masked neighbor-slab NCC gate:** pairwise mean-subtracted NCC across aligned interior top-face ROIs of neighboring slabs in `drop_cam3`, `drop4_cam3`, and `build_cam3` drops clearly below round 4, while top-face local contrast stays above a minimum floor (preventing flat-grey gaming).
- **Orb gate:** `idle_cam3` and `breakdown_cam3` increase core visibility above baseline, reduce inner-core angular/high-frequency glyph energy, and pass the existing cam 3 glow-edge gate.
- **`drop_cam1` gate:** near-black fraction exceeds 35% while `p99` luminance stays within a tight band of round 4.
- **Non-regression stats:** compute SSIM and luminance diffs against `runs/polish-cam3/baseline/` for the other 15 frames (cams 0 to 2 excluding `drop_cam1`).
- **Temporal check:** render 4 to 6 time offsets across one scan/pulse cycle on cam 3 to verify smooth orb pulse motion and zero slab-edge shimmer.

Run and pass every command below, one GPU command at a time:

1. `node --test three/scenes/gravity_lattice/tests/*.test.mjs` exits 0.
2. `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
3. `python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture.mjs` exits 0, WebGPU backend, zero console or validation errors.
4. `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` exits 0 with all existing and new gates passing.
5. `python3 tools/gpu_lock.py run --owner scene-colossus -- python3 three/tests/kit_conformance.py --scene three/scenes/gravity_lattice` exits 0 with all 20 scene rows `effect`.
6. Scene pass GPU time stays at or below 4.0 ms `p95` under `tools/gpu_lock.py`.

After numerical checks pass, inspect every cam 3 frame at full size (including tight slab and orb crops) and inspect the other 15 frames for regressions.

## Required report

Keep your final report concise and evidence-backed:

- Proven root causes from Phase 1 (orb glyph, orb dimness, `drop_cam1` floor lift, slab repeat/scale).
- Baseline-vs-new table: masked neighbor-slab NCC, slab local contrast, orb core luminance and angular glyph metric, temporal pulse delta, `drop_cam1` near-black % and `p99` luminance, non-regression SSIM range on the other 15 frames, and scene-pass GPU `p95` ms.
- Per-frame note across all 24 frames stating what changed.

## Rules

- **One writer per area:** write only inside `three/scenes/gravity_lattice/`. Never modify `concepts/`, `review/`, `out-r2/`, or any path outside `three/scenes/gravity_lattice/`.
- **No git changes:** do not commit, stage, push, or run git write commands.
- **Shared machine GPU lock:** run every GPU-heavy command (vork render, WebGPU capture in the shared Chrome, three-host benchmark, Magic test, kit conformance) as `python3 tools/gpu_lock.py run --owner scene-colossus -- <command>`, strictly one at a time.
- **Shared display and browser:** use only the shared three-host and shared headless Chrome. Never launch your own Chrome, open a window, take focus, or run `open`.
- **No other show apps or show bindings:** never launch or touch Blender, Godot, or Magic. Never bind show ports (`udp 9200`, `9201`, `9202`, `6454`; pages `8765`, `9210`, `9211`) or publish show Syphon names (`CAM_OUT - Blender`, `COLOSSUS_OUT`).
- **Environment limits:** no package installs, no network access. Allowed shell commands: `node`, `.venv/bin/python`, `python3`, `jq`, and read-only utilities. Parse JSON only with `jq`, never `grep` or `sed`.
- **Independent review:** a blind reviewer judges all 24 frames against the frozen rubric after you finish.

