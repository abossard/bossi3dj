   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:azure-devops-copilot-plugin:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agenticdeck-gh-app-extensions:agenticdeck-canvas)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-flow)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:cxe-pr-reviews)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-wiki)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:work-map)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:slopometer)

I will inspect the current `robot/vork/` pipeline, `robot.magic` compositing shaders, `android.glb` notes, the rubric, and `vork` capabilities so I can ground the four answers and the rewritten brief in the real files.

 ● Todo added 3 items
   │ Inspecting vork pipeline and Magic shaders
   │ Inspecting raw glb and vork capabilities
   └ Drafting four answers and rewritten brief

 MD Read robot/CONTRACTS.md 91 lines read

 PY Read robot/vork/encode.py 396 lines read

 PY Read robot/vork/scene_builder.py too large, not read

 MD Read docs/port/look/question.md 34 lines read

 PY Read robot/vork/magic_composite.py 267 lines read

 MD Read robot/build/review/rubric-vork-r1.md 34 lines read

 MD Read robot/vork/NOTES.md 67 lines read

Reading `scene_builder.py`, `robot_magic.py`, Magic's actual `.fs` shaders, and `vork_sheets.py` to check what the current pipeline actually does versus the raw engine/asset behavior.

 PY Read robot/vork/scene_builder.py L1:260 (260 lines read)

 PY Read robot/vork/scene_builder.py L261:600 (340 lines read)

 PY Read robot/build/review/vork_sheets.py 100 lines read

 PY Read robot/magic/robot_magic.py L1:260 (260 lines read)

 ✗ Read /Applications/Magic.app/Contents/MacOS/Modules/Effects2D/Transparency.fs Permission denied …
   Approval check
     └ ✗ Denied, no one to approve read path
       (/Applications/Magic.app/Contents/MacOS/Modules/Effects2D/Transparency.fs)
   Permission denied because no interactive user response was available. Retry in an interactive 
   session so the user can approve it, or try an alternative that does not require this permission.

 MD Read robot/build/gltf/NOTES.md 42 lines read

 ✗ Read /Applications/Magic.app/Contents/MacOS/Modules/Layers/Mask.fs Permission denied because no …
   Approval check
     └ ✗ Denied, no one to approve read path
       (/Applications/Magic.app/Contents/MacOS/Modules/Layers/Mask.fs)
   Permission denied because no interactive user response was available. Retry in an interactive 
   session so the user can approve it, or try an alternative that does not require this permission.

 ✗ Read /Applications/Magic.app/Contents/MacOS/Modules/Layers/Blend.fs Permission denied because no…
   Approval check
     └ ✗ Denied, no one to approve read path
       (/Applications/Magic.app/Contents/MacOS/Modules/Layers/Blend.fs)
   Permission denied because no interactive user response was available. Retry in an interactive 
   session so the user can approve it, or try an alternative that does not require this permission.

Reading the rest of `robot/vork/`, `robot/magic/robot_magic.py`, and inspecting `vork` capabilities plus `android.glb` structure.

 PY Read robot/magic/robot_magic.py L260:500 (134 lines read)

 PY Read robot/vork/cal_probe.py L1:260 (260 lines read)

 PY Read robot/vork/textures.py 110 lines read

 PY Read robot/vork/scene_builder.py L550:700 (107 lines read)

 MD Read docs/port/briefs/robot-vork-render-deep.md too large, not read

 PY Read robot/vork/wedges.py L1:260 (260 lines read)

 ✗ Shell Check vork CLI … Permission to run this tool was denied due to the following rules: `shell`
   vork help && echo "=== MATERIALS ===" && vork help materials && echo "=== COMPOSITOR ===" && vork
   help compositor && echo "=== FOG ===" && vork help fog && echo "=== LIGHTS ===" && vork help
   lights && echo "=== PROFILES ===" && vork help profiles && echo "=== RENDER ===" && vork help
   render

 MD Read docs/port/briefs/robot-vork-render-deep.md L1:260 (260 lines read)

 MD Read docs/port/briefs/robot-vork-render-deep.md L261:550 (101 lines read)

 PY Read robot/vork/render_clips.py L1:260 (260 lines read)

 / Search "robot/vork/**/*" 16 files found

 / Search "robot/build/review/*" 67 files found

 / Search "docs/port/**/*" 98 files found

 PY Read robot/vork/tests/test_encode.py 63 lines read

 MD Read robot/build/review/rubric-backdrops.md 11 lines read

 PY Read robot/build/review/vork_projection.py 56 lines read

 MD Read docs/port/briefs/robot-vork-look-r2.md 38 lines read

 PY Read robot/build/review/foot_contact.py 42 lines read

 {} Read robot/build/gltf/cameras.json 217 lines read

 / Search "robot/build/probe/vork/**/*.json" No matches found

 / Search "robot/build/probe/vork/sheets/*" No matches found

 ✔ Todo completed inspect-vork-and-magic

 PY Read robot/vork/exr_io.py 149 lines read

 MD Read robot/build/GIANT.md 79 lines read

 ● List directory robot/build/probe/vork 7 files found

 MD Read robot/build/DESIGN.md 108 lines read

 {} Read robot/build/probe/asset/HUMANOID M2000/report.json L1:260 (260 lines read)

 {} Read robot/build/probe/vork/timings.json 88 lines read

 PY Read robot/build/review/beauty_alpha_check.py 63 lines read

 PY Read robot/build/review/pass_check.py 51 lines read

 ● List directory robot/build/probe/vork/cal 46 files found

 ● List directory robot/build/probe/vork/sheets 4 files found

 ● List directory robot/package/v1/backdrop 4 files found

 ● List directory robot/build/probe/vork/wedges 231 files found

 {} Read robot/build/probe/vork/cal/cal_report.json 266 lines read

 {} Read robot/build/probe/vork/wedges/lookdev_v3_report.json 181 lines read

 {} Read robot/build/probe/vork/wedges/quality_wedge.json 91 lines read

 {} Read robot/build/probe/vork/wedges/shutter_wedge.json 54 lines read

 {} Read robot/package/v1/clip_data/mocap_uppercut_jab__front.json L2500:2900 (401 lines read)

 ● List directory robot/build/probe/vork/wedges/clean_rig_check 15 files found

 {} Read robot/build/probe/asset/HUMANOID M2000/report.json L680:820 (141 lines read)

 {} Read robot/package/v1/clip_data/mocap_uppercut_jab__front.json L3000:3650 (651 lines read)

 {} Read robot/build/probe/vork/wedges/dof_wedge.json 44 lines read

 {} Read robot/build/probe/vork/cal/base.exr.meta.json 87 lines read

 PY Read robot/magic/idle_check.py L1:120 (120 lines read)

 ● Read robot/assets/humanoid_m2000/extracted/HUMANOID M2000/DROID.mtl 82 lines read

 {} Read robot/build/probe/asset/HUMANOID M2000/report.json L821:1050 (230 lines read)

 PY Read robot/vork/wedges.py L261:550 (290 lines read)

 PY Read robot/build/review/mocap_audit.py L1:190 (185 lines read)

 PY Read robot/build/mocap.py L1:220 (220 lines read)

 PY Read robot/build/build_robot.py L280:450 (171 lines read)

 PY Read robot/build/review/biome_preview.py L1:130 (127 lines read)

 PY Read robot/build/export_gltf.py L1:120 (120 lines read)

 ● List directory robot/build/probe/gltf 5 files found

 ● List directory robot/build/probe/motion2 7 files found

 ● List directory robot/build/gltf 5 files found

 ✔ Todo completed 2 items
   │ inspect-raw-assets
   └ draft-analysis-and-rewrite

### (1) What a top professional would do here that you are not asking for

- **Model Magic's real intermediate 8-bit FBO math, not only ideal floating-point squaring.** In `robot/magic/robot_magic.py`, `beauty` runs through `VideoFile -> InputSelector -> Transparency(0) -> Null -> Mask(Use Alpha=1)`. Because `Transparency.fs` has no `// magic_no_unpremult`, Magic writes 8-bit premultiplied RGBA into an FBO before `Mask.fs` unpremultiplies and squares it. Low-alpha edges quantize twice.
- **Solve the 8-bit `sqrt` error bound instead of assuming `1/255` everywhere.** Because $d(x^2)/dx = 2x$, one uint8 step near `1.0` equals `2/255` after squaring. Naive TPDF dithering (`±0.5` LSB in encoded space) pushes bright pixels to `±2/255` error. Optimal squared-space midpoint quantization hits `<= 1/255` on solid pixels, and joint `(rgb, a)` quantization prevents `2/255` edge overshoot over white. Thresholding `a < 0.5/255` before `sqrt` also stops `sqrt(1/512) = 11/255` from leaking near-zero noise into `qtrle` alpha.
- **Fix the root shader and light-geometry bugs behind the "pale beige plastic" look.** `scene_builder.py` sets `mat_body` to uniform `base_metalness = 0.30` with bright `0.68..0.79` sRGB albedo and `coat_weight = 0.65`. That physically shades as glossy beige plastic. Meanwhile, `rim_cyan` sits at `[-3.8, 2.8, 2.8]`, on the same side as `ShotCamera.front` (`[-2.32, 0.55, 3.51]`). From `front`, it acts as front fill instead of a grazing back-3/4 rim.
- **Separate lighting ratios from materials with a grey-clay pass and light isolation.** Round 1 exposed the 18% grey sphere at `0.63` (`front`) and `0.73` (`side`) because five wide area lights washed out the shadow side. A lighting TD locks key-to-fill stops and rim placement on a matte 18% clay pass first, then tunes PBR metals.
- **Drive real edge wear from `android.glb` geometry, not blind 2D noise.** `textures.py` applies 512x512 FFT blobs without auditing `android.glb` UVs. Edge wear cannot sit on bevels without checking `TEXCOORD_0` distortion and using geometry-derived curvature, ambient occlusion, or 3D/triplanar shaders in `vork`.
- **Make the visor emit real local spill light and wrap toward the temples.** In `lookdev_v3_report.json`, the visor covered only 4 pixels on `side` and peaked dimmer than the body's p95. A real emitter needs temple wrap, radiance tuned directly on AgX's chroma knee, and a head-tracked practical fill light that splashes amber onto the recessed bezel and cheek plates.
- **Diagnose why the Shadow Pass stays grainy at 128 samples instead of asking for a depth-guided filter.** Depth-guided filtering cannot work on the shadow catcher because `cal_report.json` shows `floor_beauty_alpha_max = 0.0` and `depth = 1e10` on the floor. In `quality_wedge.json`, doubling samples from 64 to 128 barely moved `shadow_unsh_std` (`0.0768 -> 0.0724`) because `shadow_catcher` is un-denoised and `arena_env` plus indirect bounce pollute it (values up to `2.13`). A TD isolates direct-shadow variance, runs a cheap direct-only high-sample shadow pass, or filters on analytically reconstructed world-floor `(X, Z)` coordinates while verifying temporal stability.
- **Compare Hit 87 against the raw Mixamo capture to separate mocap from `retarget.py` auto-steps.** `clip_data` shows `foot_l` lifting on frames 84 to 90 (`6` frames, peaking at Hit 87), matching `mocap.py`'s `STEP_FRAMES = 6` and `STEP_LIFT_M = 0.05`. Reading `android.glb` alone cannot tell whether the capture lifted the foot or `retarget.py` injected an anti-drift step.
- **Solve 3D frustum geometry and `Blend Multiply` floor exposure for the Backdrop plate proposal.** In `cameras.json`, `front` looks along `(+0.57, +0.12, -0.81)` and `side` looks along `(-1.0, -0.046, 0)` (about 125° apart). One distant giant cannot sit behind the Android in both frustums unless framed from the true 3D arena layout. The plate's floor at `y = 0` also needs a key-lit brightness pool so `plate * shadow` reveals the contact shadow instead of crushing it into black.

### (2) The rawest material they would start from

- **Raw glTF binary buffers and transforms:** `robot/build/gltf/android.glb` (actual `TEXCOORD_0`, `NORMAL`, `POSITION` buffers of `m2000.*`, foot sole vertex coordinates, head faceplate geometry, material bindings), `robot/build/gltf/giant.glb`, and `robot/build/gltf/cameras.json` (exact view rays and frustums).
- **Magic's actual GLSL shaders and live project graph:** `/Applications/Magic.app/Contents/MacOS/Modules/Layers/{Mask,Blend}.fs`, `Modules/Effects2D/Transparency.fs`, `Modules2/Color Adjustment/{Color Controls,Bright}.fs`, `Modules2/Stylize/{Bloom,Chroma Zoom}.fs`, and the decoded node chain of `robot/package/v1/robot.magic`.
- **Raw EXRs and round-1 calibration numbers:** `robot/build/probe/vork/cal/cal_report.json`, `robot/build/probe/vork/wedges/{lookdev_v3_report,quality_wedge}.json`, and the existing float EXR frames in `robot/build/probe/vork/exr/mocap_uppercut_jab__{front,side}/`.
- **Raw capture kinematics vs baked output:** `robot/build/probe/motion2/bvh/uppercut_jab.bvh` (raw Mixamo source frames via `mocap.timeline`), `robot/build/probe/motion2/dump.json`, `robot/build/mocap.py`, and `robot/build/retarget.py`.
- **Existing media streams and color metadata:** `ffprobe` tags (`pix_fmt`, `color_range`, `color_trc`, `color_space`) and decoded pixels from `robot/package/v1/backdrop/greeble_01/{front,side}.mov` and `robot/package/v1/beauty/mocap_uppercut_jab__front.mov` (specifically checking `-color_trc bt709` vs `iec61966-2-1`).
- **Live `vork` 0.6.3 SDK and shader capabilities:** `~/.local/lib/vork/python`, `~/.local/lib/vork/examples`, and empirical single-frame EXR tests of available AOVs (`normal`, `albedo`, `diffuse`, `specular`, `emission`, `object_id`), volumetric `fog` over transparent backgrounds, and Slang procedural/triplanar shaders.

### (3) Specific methods and tools they would use

- **Exact 8-bit FBO composite simulation and optimal squared-space quantizer:** extend `magic_composite.py` with an optional 8-bit UNORM FBO stage matching `Transparency -> Null -> Mask`. Derive the exact quantization thresholds $t_k = (k^2 + (k+1)^2) / (2 \cdot 255^2)$, conditional `(rgb, a)` edge optimization, and target-space dithering. Verify against `ffprobe` and `unittest` over black, white, and `greeble_01`.
- **Raw mesh UV, curvature, and AO baking (NumPy + glTF parser or `vork` Slang shaders):** parse `android.glb` buffers to measure UV distortion and texel density per mesh. Generate geometry-anchored edge-wear (convexity) and crevice-grime (AO) masks or 3D/triplanar Slang material inputs so wear sits on real bevels and panel seams.
- **Clay-pass and light-group isolation lookdev (`vork` SDK):** render 18% matte clay + chrome ball wedges on anchor frame 0 (`front` and `side`) with one light active at a time. Lock physical key-to-fill irradiance in stops, place narrow back-3/4 cyan/teal grazing rims per camera geometry (verified with view-vector angles), and map AgX chroma-vs-luminance curves analytically before choosing visor radiance and practical head-light spill.
- **Shadow-variance root-cause ablation:** isolate `arena_env`, indirect bounce, and `key_arena` on `floor_catcher` at frame 87. Benchmark a cheap direct-only high-sample shadow render vs a world-floor `(X, Z)` bilateral filter (reconstructed analytically from `cameras.json` rays intersecting `y = 0`). Measure inside-shadow local std, unshadowed drift, sole-contact sharpness, and 6-frame temporal residual MAD.
- **Anisotropic foreground haze test:** test whether `vork` volumetric `fog` leaks `alpha > 0` on transparent backgrounds. If it leaks, compute linear-space height-and-depth-graded, key-aligned Henyey-Greenstein in-scatter strictly on covered Android pixels using world `(X, Y, Z)` reconstructed from `Z` and `cameras.json`.
- **Dual-source Hit 87 foot audit:** transform all `m2000.FOOT` / `m2000.FOOT.001` vertices from `android.glb` by `vork ask` transforms on frames 80 to 95 to get exact minimum sole `y` (not ankle origin). Cross-check those frames against the mapped `uppercut_jab.bvh` frames and measure projected foot-to-shadow pixel gap on both Angles.
- **Frustum-verified 3D arena plate loop:** plot `front` and `side` camera cones from `cameras.json`, build one coherent `y = 0` dark arena in `vork` (key light pool on the floor for `Blend Multiply`, volumetric light shafts, haze, and `giant.glb` placed consistently in far haze), and render a periodic seamless loop (`N-1` to `0` pixel MAD checked) to full-range opaque H.264.
- **Clip-Data-anchored 1:1 review sheets and local silhouette contrast metrics:** write a new review script in `robot/build/review/` that measures silhouette rim contrast against the adjacent 6 px backdrop ring (not global plate p90), segments metrics by material slot (`body`, `plastic`, `metal`, `visor`), tests decoded `a_enc^2 > 0.5` projection, and anchors 1:1 crops to Clip Data (`head`, `eye_l`, `foot_l`, `foot_r`, and frame 87 feet + shadow) over both `greeble_01` and the proposed plate.

### (4) What, other than you or me, would show the result is right

- **Exact composite round-trip tests (parametrized `unittest` + decoded `.mov` check):** running decoded `qtrle` frames through `magic_composite.py` (including 8-bit intermediate FBO quantization) matches straight-alpha Over of the intended float image within `<= 1/255` on solid pixels and bounded edge error on black, white, and `greeble_01`, with `0` RGB leakage where `a_intended < 0.5/255`.
- **Decoded-alpha projection and seam checks:** `vork_projection.py` passes, AND an explicit decoded-matte check (`(alpha_u8 / 255)^2 > 0.5`) confirms `0` of 580 Clip Data points off the Android on both Angles. Seam MAD on the Magic composite (not raw beauty) against `idle_guard` frame 0 stays under `2/255`.
- **Clay-pass and segmented-material photometric invariants (on the Magic composite, clean and drop grade, both Angles, all 5 anchor frames):**
  - clay-pass torso key-to-fill irradiance ratio in stops (`2.5 to 4.0` stops);
  - local silhouette figure-ground contrast (outer 6 px Android rim band vs adjacent 6 px plate ring) positive on both `greeble_01` and the proposed plate, with cyan-teal rim hue share meeting the pre-declared bar;
  - per-material value separation (`body` vs `plastic` vs `metal`), panel roughness variance visible at 1080p, and drop-grade clipping `> 252/255` under `3%` outside visor and speculars;
  - visor visible on both `front` and `side`, peak above body p99, high chroma (not white), plus measurable warm spill on adjacent helmet bezel pixels;
  - cross-Angle median luma and chromaticity delta bounded on paired frames.
- **Shadow Pass noise, sharpness, and temporal tests:** unshadowed floor drift `0/255`, inside-shadow local spatial std below the pre-declared grain bar, contact-edge sharpness preserved under planted soles, and 6-frame shadow temporal MAD showing no flicker.
- **Plate loop and contract checks:** `ffprobe` confirms opaque full-range H.264, `1920x1080`, `30 fps`, loop seam `frame[N-1]` to `frame[0]` continuity, and `plate * shadow` produces measurable floor shadow contrast (`>= 20/255` darkening under planted soles).
- **Evidence-backed Hit 87 verdict:** table comparing `android.glb` minimum sole vertex height against raw `uppercut_jab.bvh` foot height across frames 80 to 95, proving capture lift vs `retarget.py` step.
- **Performance and independent visual review:** measured wall seconds per frame under `20 s` (including any shadow pass or filter) on the shared GPU, `manifest.py` / `magicproj.py check` / `clip_complete.py` / `git diff robot.magic` all green, and `shot-reviewer` verdicts on the new 480 px sheets and Clip-Data-anchored 1:1 crops against the frozen `rubric-vork-r1.md`.

---

## Rewritten prompt

# Brief: Robot A look, round 2, in vork (#33, Robot stream step 2c)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions.

## Primary sources to inspect first

Start from raw files and measured data before changing code:

1. **Magic shaders and exact project graph (read only):** inspect `/Applications/Magic.app/Contents/MacOS/Modules/Layers/{Mask,Blend}.fs`, `Modules/Effects2D/Transparency.fs`, `Modules2/Color Adjustment/{Color Controls,Bright}.fs`, `Modules2/Stylize/{Bloom,Chroma Zoom}.fs`, and `robot/magic/robot_magic.py` (`clip_files` and `effect_chain`). Trace the exact FBO path (`VideoFile -> InputSelector -> Transparency(0) -> Null -> Mask(Use Alpha=1) -> Transparency(0)`).
2. **Raw glTF geometry, UVs, and camera frustums:** inspect `robot/build/gltf/android.glb` (raw `POSITION`, `NORMAL`, `TEXCOORD_0` buffers, UV distortion/texel density per mesh, head faceplate geometry, foot sole vertices, material slots), `robot/build/gltf/giant.glb`, and `robot/build/gltf/cameras.json` (world camera positions and view frustums for `front` and `side`).
3. **Round 1 code, probes, and media metadata:** read `robot/vork/{scene_builder,encode,magic_composite,textures,render_clips,wedges,NOTES}.py`, `robot/build/probe/vork/cal/cal_report.json`, `robot/build/probe/vork/wedges/{lookdev_v3_report,quality_wedge}.json`, and run `ffprobe` plus pixel checks on `robot/package/v1/backdrop/greeble_01/{front,side}.mov` and existing `beauty/*.mov` (check `-color_trc bt709` vs `iec61966-2-1`).
4. **Raw motion source for Hit 87:** inspect `robot/build/mocap.py`, `robot/build/retarget.py`, `robot/build/probe/motion2/dump.json`, `robot/build/probe/motion2/bvh/uppercut_jab.bvh`, and `robot/package/v1/clip_data/mocap_uppercut_jab__{front,side}.json`.
5. **Contracts, look, and frozen rubric:** read `AGENTS.md`, `robot/CONTRACTS.md`, `docs/port/look/question.md`, `robot/build/gltf/NOTES.md`, `robot/build/review/{rubric-vork-r1.md,vork_sheets.py,vork_projection.py,clip_complete.py}`.
6. **vork 0.6.3 capabilities:** check `vork help` (`materials`, `lights`, `fog`, `compositor`, `images`, `profiles`, `render`, `outputs`) and `~/.local/lib/vork/examples` for AOVs (`normal`, `albedo`, `object_id`), Slang procedural/triplanar shaders, and transparent-background fog behaviour.

## Where things stand

Round 1 rendered `mocap_uppercut_jab` (`front`, `side`) into `robot/package/v1` and passed technical gates. Shot review against frozen `rubric-vork-r1.md` failed every shot on look: pale beige plastic Android, no coloured rim on the plate, no haze, tiny orange slit visor (only 4 px on `side`), grainy contact shadow (`shadow_unsh_std = 0.077` at 64 spp, `0.072` at 128 spp), and at Hit 87 a lifted foot hovering over a detached shadow.

Four structural causes sit in the round-1 pipeline:
- `robot.magic` masks beauty with itself (`Mask.fs`, `Use Alpha=1`), squaring straight RGB and alpha (plus an intermediate 8-bit premultiplied FBO through `Transparency(0) -> Null`). Round 1 lifted albedos to pale values instead of compensating in the encoder.
- `mat_body` used uniform `base_metalness = 0.30` with `0.68..0.79` sRGB albedo and `coat_weight = 0.65` (physically beige plastic), paired with five broad lights (`grey18` sphere exposed at `0.63..0.73`) and `rim_cyan` placed on the same side as `ShotCamera.front`.
- `DEFAULT_ATMOSPHERE` (`sigma = 0.01`) adds `~0.003` linear haze over the Android's `0.6 m` depth span.
- `shadow_catcher` is un-denoised, receives dome and indirect bounce variance (`max = 2.13`), and sits on empty background (`alpha = 0`, `depth = 1e10`).

## Goal

Make the Android on screen in unchanged `robot.magic` read as Robot A ("Real Steel" arena fights, orange haze of "Blade Runner 2049" Las Vegas) across both solo Angles (`front`, `side`), while keeping every contract and timing bar intact.

1. **Exact `Mask.fs` encoder compensation and FBO verification (`encode.py`, `magic_composite.py`, `robot/vork/tests/`):**
   - Update `magic_composite.py` to model both ideal float `Mask.fs` and the 8-bit UNORM FBO premultiply/unpremultiply round-trip of `Transparency(0) -> Null -> Mask(Use Alpha=1)` in `robot.magic`.
   - Derive and implement squared-space optimal quantization (midpoint $t_k = (k^2 + (k+1)^2)/(2 \cdot 255^2)$), target-space thresholding before `sqrt` (preventing `sqrt(1/512) -> 11/255` alpha noise), and joint `(rgb, a)` edge quantization so `composite_robot_magic` equals straight-alpha Over of the intended image within `<= 1/255` on solid pixels and bounded edge error over black, white, and `greeble_01`. Document the exact 8-bit precision budget (highlight step `2/255`, shadow gain `16x`, FBO edge impact, and `colr` TRC tag choice) in `robot/vork/NOTES.md`.
   - Add parametrized `unittest` cases in `robot/vork/tests/` covering solid highlights, dark shadows, semi-transparent edges over black/white/`greeble_01`, zero-alpha leakage, and intermediate 8-bit FBO rounding.
2. **Physics-first lookdev on the Magic composite (`scene_builder.py`, `textures.py`, `encode.py`):**
   - **Stage A (clay lighting lock):** render an 18% matte clay + chrome ball pass on frame 0 (`front` and `side`) with single-light isolation. Lock one hard warm overhead key, deep non-crushed shadow side (`2.5 to 4.0` stops key-to-fill irradiance ratio on torso), and narrow, saturated back-3/4 cyan/teal grazing rims verified against both `front` and `side` view vectors so the silhouette separates cleanly on both Angles.
   - **Stage B (real metal, coatings, and geometry-anchored wear):** audit `android.glb` UVs first. Replace uniform `0.30` metalness plastic with physically valid dark machined metal (`metalness 0.85..0.95`) and dark coated armor panels separated by material slot (`body`, `plastic`, `metal`, `neck`, `wire`, `logo`). Drive edge wear and crevice grime from `android.glb` curvature/AO (baked mesh maps or 3D/triplanar Slang shaders in `vork`), with roughness floors that hold variation at 1080p without fireflies or bevel shimmer.
   - **Stage C (emissive visor as a real light source):** extend the recessed visor bezel and emitter to wrap cleanly toward the temples (visible on both `front` and `side`). Compute visor linear colour and luminance directly on AgX's chroma curve so it peaks above body p99 in rich fiery amber/orange without clipping white, and add a head-tracked practical light linked to `android` so the visor casts visible warm spill onto the bezel and cheek armor.
   - **Stage D (haze and aerial perspective):** test whether `vork` volumetric `fog` keeps `alpha == 0` exact off the Android; if not, apply depth-graded, height-graded, key-aligned Henyey-Greenstein atmospheric in-scatter strictly on covered Android pixels using world coordinates reconstructed from planar `Z` and `cameras.json`.
   - Measure every look metric strictly after `magic_composite.composite_robot_magic`, both clean and under `drop_grade`.
3. **Contact shadow de-graining (without invalid depth-guided filtering):**
   - Isolate the variance sources on `floor_catcher` (`arena_env` light-linking, indirect bounce, sample count). Note that `floor_catcher` has `depth = 1e10`, so depth cannot guide a filter.
   - Benchmark a cheap direct-only high-sample shadow pass versus an edge-preserving bilateral filter guided by analytically reconstructed world-floor `(X, Z)` coordinates (camera ray intersection with `y = 0`). Measure unshadowed local std, inside-shadow local std, sole-contact edge sharpness, 6-frame temporal residual MAD (no shadow flicker), and added wall seconds per frame. Pick the cleanest option inside the `< 20 s/frame` total budget.
4. **Hit 87 foot root-cause audit (capture vs retarget):**
   - Query `vork ask` transforms for `m2000.FOOT` and `m2000.FOOT.001` on frames 80 to 95, transform all actual mesh vertices from `android.glb` to compute true minimum sole height above `y = 0`, and cross-check the mapped source frames in `robot/build/probe/motion2/bvh/uppercut_jab.bvh` and `dump.json` (checking whether frames 84 to 90 are a capture lift or `retarget.py`'s 6-frame `STEP_LIFT_M` anti-drift step). Also report the projected foot-to-shadow vertical gap in pixels on both Angles. Do not alter the motion.
5. **Coherent 3D Robot A Backdrop plate proposal (`robot/build/probe/vork/r2/plates/`):**
   - Check the exact 3D frustum cones of `front` and `side` from `cameras.json` (~125° apart) and design one physically coherent `y = 0` dark arena in `vork`: dark reflective floor with a key-lit brightness pool aligned to `key_arena` (bright enough that `plate * shadow` shows crisp contact shadows), warm orange-amber haze, volumetric light shafts, and `robot/build/gltf/giant.glb` placed far back in haze for scale (explicitly document frustum placement for both Angles).
   - Render a short seamless loop (periodic animation, `frame[N-1]` to `frame[0]` MAD verified) from both solo Shot Cameras as opaque full-range H.264, `1920x1080`, `30 fps` into `robot/build/probe/vork/r2/plates/` only (not into `robot/package/v1`).
6. **Iterate, re-render, and build Clip-Data-anchored review sheets:**
   - Pre-declare numeric bars derived from the Robot A look and clay/plate measurements in `robot/vork/NOTES.md` before tuning. Iterate on anchor frames `0, 34, 53, 87, 115` on both Angles until all bars pass.
   - Re-render both Clips into `robot/package/v1` with `render_clips.py --force` (plus `idle_guard` frame 0 for composite seam checks).
   - Write a new review script in `robot/build/review/` (do not modify existing review scripts) that generates: (a) 480 px contact sheets over both `greeble_01` and the proposed Robot A plate (clean, `drop_grade`, black, white), and (b) 1:1 unscaled crops anchored to Clip Data (`head`/`eye_l`, `foot_l`/`foot_r` at frame 87, shadow boundary, and silhouette rim on white/black/plate).

## Acceptance

- **Package and Magic integrity:** `python3 robot/magic/manifest.py robot/package/v1/manifest.json` passes; `python3 magic/magicproj.py check robot/package/v1/robot.magic` reports 0 errors and 0 warnings; `git diff --exit-code robot/package/v1/robot.magic` exits 0; `clip_complete.py` passes on both Clips.
- **Encoder, projection, and seams:** `.venv/bin/python -m unittest discover robot/vork/tests` passes (including FBO and edge cases); decoded `.mov` through `magic_composite` matches straight-alpha Over within `<= 1/255` on solid pixels with zero `a_intended < 0.5/255` RGB leakage; `vork_projection.py` passes AND decoded-matte projection (`(alpha_u8 / 255)^2 > 0.5`) has `0` points off the Android; seam MAD on the Magic composite against `idle_guard` frame 0 stays under `2/255`.
- **Look and shadow metrics (after Magic composite on both `greeble_01` and proposed plate, both Angles, all 5 anchor frames, clean and `drop_grade`):**
  - clay-pass torso key-to-fill irradiance ratio (`2.5 to 4.0` stops);
  - local silhouette figure-ground contrast (outer 6 px Android rim band vs adjacent 6 px plate ring) and cyan-teal rim share meeting pre-declared bars on both Angles;
  - per-material value range (`p5, p50, p95` by slot `body`, `plastic`, `metal`) and 1080p panel roughness variance;
  - visor visible on both Angles, peak above body p99, chroma saturated (not clipped white), and measurable warm spill on surrounding helmet pixels;
  - clipped pixels `> 252/255` under `drop_grade` under `3%` outside visor and peak speculars;
  - Shadow Pass unshadowed drift `0/255`, inside-shadow local spatial std and 6-frame temporal MAD meeting pre-declared bars, and `plate * shadow` darkening under soles verified on the proposed plate;
  - cross-Angle luma and chromaticity delta reported.
- **Plate loop and Hit 87 report:** `ffprobe` confirms proposed plates are opaque full-range H.264 `1920x1080` `30 fps` with verified loop continuity; Hit 87 sole-height table (`android.glb` min vertex `y` vs raw `uppercut_jab.bvh` across frames 80 to 95) gives a clear capture-vs-retarget verdict.
- **Timings:** total render + shadow + encode wall seconds per frame under `20 s` on this machine.
- **Notes:** update `robot/vork/NOTES.md` with a Round 2 section (Mask/FBO math and 8-bit precision budget, UV/material audit, pre-declared bars and measured results, shadow variance fix and cost, Hit 87 capture-vs-retarget finding, Backdrop plate frustum design, timings, remaining gaps). No em dashes.

## Rules

- Write only: `robot/vork/`, `robot/build/probe/vork/`, new review scripts in `robot/build/review/`, and in `robot/package/v1` only `mocap_uppercut_jab__front` and `__side` Pass files and `quality/` markers. Do not change `robot.magic`, `robot/magic/`, `robot/CONTRACTS.md`, the Manifest, `robot/build/gltf/`, existing scripts in `robot/build/review/`, the rubric, or anything outside `robot/`.
- Do not run Blender at all, headless included. Work only from `robot/build/gltf/`, `robot/build/probe/motion2/`, Clip Data, and the package using `vork` and Python.
- Open no windows and steal no focus: no `open`, no browser, no image viewers, no Syphon viewers, no GUI apps. `vork` renders stay offscreen; previews are files on disk. Do not judge images by eye beyond numbers; `shot-reviewer` judges the sheets.
- Shared GPU: `nice -n 5`, one `vork` render at a time. Never bind udp 9201, 9202, 9203 or 6454; never publish a Syphon server.
- Run long commands in the foreground or wait with an `until [ -f DONE ]` loop; leave no background jobs running when finished.
- Do not commit, push, stash, reset, or switch branches; leave changes for review.
- When done, print: pass or fail per acceptance line, look and shadow numbers against pre-declared bars, Hit 87 verdict, seconds per frame, and files changed.



Changes    +0 -0
AI Credits 181.12 (5m 56s)
Tokens     ↑ 1.9m (1.5m cached) • ↓ 28.8k (17.7k reasoning)
Resume     copilot --resume=d0573038-c464-497b-83cd-6b1d721f1110
