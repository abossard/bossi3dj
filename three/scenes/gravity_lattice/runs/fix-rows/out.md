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
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:cxe-pr-reviews)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:slopometer)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:work-map)

Reading the project rules, conformance data, OSC contract, and Gravity Lattice source files first.

 ● Todo added 7 items, 6 dependencies
   │ Reading docs, contract, and scene code
   │ Recording baseline and root-cause table
   │ Designing control curves and shader changes
   │ Implementing scene, tests, check, and docs
   │ Running unit tests and kit build
   │ Running conformance, capture, gates, telemetry
   │ Checking contact sheets visually
   │ Dependency: baseline-rca → read-context
   │ Dependency: design-fix → baseline-rca
   │ Dependency: implement → design-fix
   │ Dependency: verify-unit-build → implement
   │ Dependency: verify-live → verify-unit-build
   └ Dependency: visual-check → verify-live

 PY Read three/tests/kit_conformance.py too large, not read

 MD Read three/kit/API.md 121 lines read

 MD Read osc/CONTROLS.md 86 lines read

 MD Read AGENTS.md 60 lines read

 MD Read three/scenes/gravity_lattice/README.md 101 lines read

 MD Read GLOSSARY.md 196 lines read

 / Search "**/*" in three/scenes/gravity_lattice 939 files found

 $ Shell Inspect conformance JSON and OSC contract with jq output too large to show (68.1 KB)…
   jq '.' docs/port/kit-conformance-gravity_lattice.json && echo "=== CONTRACT ===" && jq '.'
   osc/contract.json

Reading `kit_conformance.py`, conformance/contract JSON summaries, `gravity_lattice` source files, and checking `magic/` waveforms.

 PY Read three/tests/kit_conformance.py L1:350 (350 lines read)

 PY Read three/tests/kit_conformance.py L351:800 (355 lines read)

 JS Read three/scenes/gravity_lattice/control.js L1:400 (400 lines read)

 JS Read three/scenes/gravity_lattice/shaders.js L1:400 (400 lines read)

 JS Read three/scenes/gravity_lattice/scene.js L1:400 (371 lines read)

 $ Shell Summarize conformance JSON, contract rows, and baseline capture_meta 333 lines…
   jq '{pass, syphon_sweep: {idle_replicates: .syphon_sweep.idle_replicates, syphon_idle_floor:
   .syphon_sweep.syphon_idle_floor, host_idle_floor: .syphon_sweep.host_idle_floor, rows:
   [.syphon_sweep.rows[] | {name, kind, verdict, ratio, host_ratio, syphon_mad, host_mad,
   sweep_values, hold_s}]}}' docs/port/kit-conformance-gravity_lattice.json && echo "=== CONTRACT
   (gravity_lattice + core) ===" && jq '[.rows[] | select((.three.scenes // []) | (index("core") !=
   null or index("gravity_lattice") != null)) | {address, kind, min, max, default, group, plain,
   three}]' osc/contract.json && echo "=== BASELINE CAPTURE META ===" && jq '{gpu, timing,
   scene_pass_ms, draw_calls, summary}' three/scenes/gravity_lattice/out/capture_meta.json
   2>/dev/null || jq '.' three/scenes/gravity_lattice/out/capture_meta.json | head -n 80

 ● Explore (model: mai-code-2-flash) Inspect Magic waveforms and kit post chain               2m 26s
   │ ## 1. Magic OSC outputs
   │ Search  rg: regex parse error: (?:READOUT =|("/vj/(bass|beat|hue|strobe|glow)") ^ error: unclos
   └ Search "READOUT" (magic/synthwave_magic.py) 33 lines found

## 1. Magic OSC outputs

### Source/generator files
- Three.js project generator: `/Users/abossard/Desktop/projects/bossi3dj/magic/three_show_magic.py:48-51`
  - Slots: Planet=`swarm`, Colossus=`gravity_lattice`.
- Synthwave/show generator: `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:279-285`
- Show wrapper reuses that generator for Blender + Colossus: `/Users/abossard/Desktop/projects/bossi3dj/magic/show_magic.py:16-24`
- Rehearsal generator also emits `/vj/bass` and `/vj/beat`: `/Users/abossard/Desktop/projects/bossi3dj/magic/rehearsal_magic.py:108-115`
- Contract ranges/defaults: `/Users/abossard/Desktop/projects/bossi3dj/osc/contract.json:10-39`, `/Users/abossard/Desktop/projects/bossi3dj/osc/contract.json:286-290`

### `/vj/bass`
- Range `0..1`, default `0`: `/Users/abossard/Desktop/projects/bossi3dj/osc/contract.json:10-15`
- Manual control: `Bass=0`; kick/sub-bass control: `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:79`
- Core expression:
  `Bass + BassFollow*(min(1, 0.35*Sub/max(SubLong, 0.03) + 0.5*Kick) - Bass)`
  - `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:225`
  - Three.js equivalent: `/Users/abossard/Desktop/projects/bossi3dj/magic/three_show_magic.py:63-67`
- `Sub`/bands are gain-scaled `x*Gain*4`; sub recent average and Kick envelope are defined at `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:125-146`, `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:160-168`
- No Smooth modifier on `OutBass`; it is a direct calc output.
- Rehearsal mapping: `Smooth(0.83)`, then `x*Reactivity*amount`; live amount is `1`, or `0.20` for Planet-live unless Robot: `/Users/abossard/Desktop/projects/bossi3dj/magic/rehearsal_magic.py:108-115`

### `/vj/beat`
- Range `0..1`, default `0`: `/Users/abossard/Desktop/projects/bossi3dj/osc/contract.json:16-21`
- Manual control: `Beat=0`: `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:80`
- Expression:
  `Beat + BeatFollow*(BeatNow - Beat)`
  - `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:226`
  - Three.js: `/Users/abossard/Desktop/projects/bossi3dj/magic/three_show_magic.py:69-73`
- `BeatNow = max(Kick, ExtBeat, Lock*Pulse)`:
  `Pulse=exp(-Phase*Period*8)` and external beat envelope decays at `exp(-Dt*9)`:
  `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:183-185`
- No Smooth modifier on `OutBeat`.
- Rehearsal mapping: `Smooth(0.78)`, then `x*Reactivity*amount`; live amount is `1`, or `0.14` for Planet-live unless Robot: `/Users/abossard/Desktop/projects/bossi3dj/magic/rehearsal_magic.py:108-115`

### `/vj/hue`
- Range `0..1`, default `0`: `/Users/abossard/Desktop/projects/bossi3dj/osc/contract.json:22-27`
- Manual base and drift: `Hue=0`, `HueDrift=0.05`: `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:90-91`
- Expression:
  `frac(Hue + HueFollow*HueDrift*(Bars/8 + Drops*0.25))`
  - `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:227`
  - Three.js: `/Users/abossard/Desktop/projects/bossi3dj/magic/three_show_magic.py:75-79`
- Synthetic override: `0.5 - 0.5*cos(Clock*0.05)`, drift `0.3`: `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:336-338`

### `/vj/strobe`
- Range `0..1`, default `0`: `/Users/abossard/Desktop/projects/bossi3dj/osc/contract.json:34-39`
- Manual control: `Strobe=0`, Master default `1`: `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:76-84`
- Expression:
  `Master*(1-Blackout)*min(1, max(Strobe, StrobeFollow*Auto*DropEnv*0.5)*BeatNow^4 + StrobeFollow*Auto*Build*Build*Snare^4*0.6)`
  - `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:229`
  - Three.js: `/Users/abossard/Desktop/projects/bossi3dj/magic/three_show_magic.py:87-89`
- Synthetic override: `if(frac(Clock/50)>0.85,0.8,0)`: `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:336`
- No output smoothing; continuous float, not a trigger row.

### `/vj/glow`
- Range `0..1`, default `0.4`: `/Users/abossard/Desktop/projects/bossi3dj/osc/contract.json:286-290`
- Three.js expression:
  `min(1,max(0,CtlGlow+TkGlowFollow*(0.4*BeatNow+0.25*min(1,EnergyNow/max(EnergyAvg,0.02))-0.25)))`
  - `/Users/abossard/Desktop/projects/bossi3dj/magic/three_show_magic.py:174-178`
- No Smooth modifier on the output calc.

### Common Magic behavior
- Every steered three.js row gets Prev/Touch/Free/Follow takeover Globals; manual touch suspends steering for `Takeover*60` seconds:
  `/Users/abossard/Desktop/projects/bossi3dj/magic/three_show_magic.py:298-303`
- Three.js senders clamp all floats to contract `min..max` and add 2-second startup ±`0.001` jitter toward the midpoint:
  `/Users/abossard/Desktop/projects/bossi3dj/magic/three_show_magic.py:305-313`
- The synthwave/send project also clamps `[0, top]` and applies the same 2-second midpoint jitter:
  `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:538-548`
- `Follow = Live*React`; live fades from `1` after 3 seconds of silence:
  `/Users/abossard/Desktop/projects/bossi3dj/magic/synthwave_magic.py:192-195`

---

## 2. three.js kit post chain

### Setup, HDR and exposure
- Renderer uses `THREE.SRGBColorSpace` and `THREE.AgXToneMapping`; scene pass uses 4× MSAA `rgba16float` HDR targets:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post.js:189-191`
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post.js:38-64`, `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post.js:163-175`
- Defaults: `exposure=1`, bloom strength=`0`, radius=`0.5`, threshold=`1`:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/kit.js:78`
- Per-frame uniforms clamp exposure and threshold/strength/radius:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post.js:299-305`
  - `exposure=max(0,finiteOr(exposure,1))`
  - `strength=max(0,...)`
  - `radius=clamp(radius,0,1)`
  - `threshold=max(0,...)`

### AgX
- Composite: sanitize/grade HDR, optionally add bloom, then `AgX(exposure)`, sRGB OETF, and perceptual luma:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/passes.js:96-121`
- exact luma: `dot(srgb, vec3(0.299,0.587,0.114))`.
- AgX implementation (Three TSL):
  - multiply by exposure
  - linear-sRGB→linear-Rec2020
  - apply inset/outset matrices
  - normalize log2 EV range `[-12.47393, 4.026069]`, clamp `[0,1]`
  - polynomial contrast curve
  - raise result to `2.2`, return Rec2020→sRGB, clamp `[0,1]`
  - `/Users/abossard/Desktop/projects/bossi3dj/three/kit/smoke/dist/vendor/three.tsl.js:32577-32621`
- exact contrast polynomial:
  `15.5*x^6 -40.14*x^5 +31.96*x^4 -6.868*x^3 +0.4298*x^2 +0.1191*x -0.00232`
  - `/Users/abossard/Desktop/projects/bossi3dj/three/kit/smoke/dist/vendor/three.tsl.js:32580-32586`

### sRGB conversion
- Piecewise OETF:
  - `c <= 0.0031308: 12.92*c`
  - otherwise `1.055*c^0.41666 - 0.055`
  - `/Users/abossard/Desktop/projects/bossi3dj/three/kit/smoke/dist/vendor/three.tsl.js:9380-9388`

### Bloom
- Jimenez 2014, 5 mip levels, 13-tap downsample, Karis-weighted mip 0, 9-tap tent upsample:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/bloom.js:1-4`
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/bloom.js:32-70`
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/bloom.js:150-215`
- Firefly clamp maximum luminance `32.0`; Karis weight `c/(1+luma)`:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/bloom.js:32-50`
- Soft-knee threshold:
  - `knee=max(threshold*0.5,0.05)`
  - `soft=clamp(luma-threshold+knee,0,2*knee)`
  - `softCurve=soft^2/(4*knee+1e-5)`
  - `contrib=max(softCurve,luma-threshold)/max(luma,1e-5)`
  - `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/passes.js:63-70`
- Radius mappings:
  - `scatter=0.18+r*0.67`
  - `tentScale=0.65+r*0.70`
  - `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/bloom.js:209-215`
- Bloom is skipped entirely when strength `<=0`; otherwise bloom texture is added and multiplied by strength:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post.js:325-329`
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/passes.js:110-115`

### Dither
- ±`0.5/255` interleaved-gradient-noise dither, strength uniform default `1.0`:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/passes.js:74-84`
- Exact formula: `IGN(screenCoordinate.xy)-0.5)/255*strength`
- Pure positive channels receive dither; exact zero channels remain exact `0`.
- Dither can be disabled by setting strength to `0`: `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post.js:429-430`

### `post.gpu` timing
- Timestamp mode enables `timestamp-query`; otherwise frame-interval fallback:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/timing.js:38-50`
- `frameMs` is an EMA: first valid `dt`, then `frameMs += 0.2*(dt-frameMs)`; valid `dt` is `0<dt<500` ms:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/timing.js:62-69`
- GPU timestamp values are divided by `1e6` to milliseconds:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/timing.js:143-180`
- Each stage duration is a span, `max(end)-min(start)`, not a sum:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/timing.js:143-147`
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/timing.js:198-212`
- `totalGpuMs = latest end - earliest start` across render and compute timestamps:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post/timing.js:198-212`
- The read-only `post.gpu` object is exposed from the telemetry, including `totalGpuMs`, `frameMs`, per-stage `passes`, and `timestampSupported`:
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/runtime/post.js:398-410`
  `/Users/abossard/Desktop/projects/bossi3dj/three/kit/API.md:63`

Reading the rest of `control.js`, `shaders.js`, `geometry.js`, `tools/capture.mjs`, `tools/check.py`, tests, and exact conformance metrics.

 JS Read three/scenes/gravity_lattice/control.js L401:900 (465 lines read)

 JS Read three/scenes/gravity_lattice/shaders.js L401:1000 (363 lines read)

 JS Read three/scenes/gravity_lattice/geometry.js L1:400 (400 lines read)

 JS Read three/scenes/gravity_lattice/geometry.js L401:900 (447 lines read)

 JS Read three/scenes/gravity_lattice/tools/capture.mjs L1:450 (450 lines read)

 PY Read three/scenes/gravity_lattice/tools/check.py L1:500 (500 lines read)

 $ Shell Inspect exact conformance row ratios and OSC contract … output too large to show (42.7 KB)…
   jq '{syphon_idle_floor: .syphon_sweep.syphon_idle_floor, host_idle_steady:
   .syphon_sweep.host_check_idle_floor_steady, host_idle_burst:
   .syphon_sweep.host_check_idle_floor_burst, rows: [.syphon_sweep.rows[] | {name, kind, verdict,
   syphon_verdict, syphon_ratio, syphon_metric, syphon_point, syphon_peak, host_check_verdict,
   host_check_ratio, host_check_metric}]}' docs/port/kit-conformance-gravity_lattice.json && echo
   "=== CONTRACT STRUCTURE ===" && jq 'keys' osc/contract.json && jq '[.[] | select((.three.scenes
   // []) | (index("core") != null or index("gravity_lattice") != null)) | {address, kind, min, max,
   default, group, plain, three}]' osc/contract.json 2>/dev/null || jq '.rows // . | if
   type=="array" then [.[] | select(.address == "/vj/glow" or .address == "/vj/beat" or .address ==
   "/vj/bass" or .address == "/vj/hue" or .address == "/vj/strobe")] else . end' osc/contract.json

Reading the remaining shader, controller, test, and conformance files to finish the baseline trace.

 JS Read three/scenes/gravity_lattice/control.js L865:1100 (184 lines read)

 JS Read three/scenes/gravity_lattice/shaders.js L760:1300 (424 lines read)

 JS Read three/scenes/gravity_lattice/geometry.js L845:1000 (128 lines read)

 PY Read three/scenes/gravity_lattice/tools/check.py L490:950 (461 lines read)

 JS Read three/scenes/gravity_lattice/tests/control.test.mjs L1:500 (468 lines read)

 JS Read three/scenes/gravity_lattice/tests/geometry.test.mjs L1:400 (400 lines read)

 ✗ Shell Print conformance ratio table and target contract rows Failed with exit code 5  name  verd…
   jq -r '["name","verdict","syph_v","syph_r","syph_m","syph_pt","host_v","host_r","host_m"],
   (.syphon_sweep.rows[] | [.name, .verdict, (.syphon_verdict // "-"), (.syphon_ratio // "-"),
   (.syphon_metric // "-"), (.syphon_point // "-"), (.host_check_verdict // "-"), (.host_check_ratio
   // "-"), (.host_check_metric // "-")]) | @tsv' docs/port/kit-conformance-gravity_lattice.json &&
   echo "=== TARGET ROWS PEAK ===" && jq '[.syphon_sweep.rows[] | select(.name == "bass" or .name ==
   "beat" or .name == "hue" or .name == "glow" or .name == "strobe") | {name, syphon_ratio,
   syphon_metric, syphon_point, syphon_peak, host_check_ratio, host_check_metric}]'
   docs/port/kit-conformance-gravity_lattice.json && echo "=== CONTRACT TARGETS ===" && jq '[.[] |
   select(.address == "/vj/glow" or .address == "/vj/beat" or .address == "/vj/bass" or .address ==
   "/vj/hue" or .address == "/vj/strobe")]' osc/contract.json
   name    verdict syph_v  syph_r  syph_m  syph_pt host_v  host_r  host_m
   level   effect  effect  10.99   max_signed_bias 1.0     effect  9.68    max_signed_bias
   bass    no_effect       no_effect       1.43    max_tile_delta  1.0     no_effect       1.14    
   max_tile_delta
   beat    no_effect       no_effect       1.4     changed_frac    0.5     no_effect       1.68    
   max_signed_bias
   hue     no_effect       no_effect       1.12    changed_frac    0.0     no_effect       2.05    
   max_tile_delta
   intensity       effect  effect  20.81   max_signed_bias 1.0     effect  15.84   max_signed_bias
   strobe  effect  effect  3.41    max_signed_bias 0.5     no_effect       2.32    max_signed_bias
   build   effect  effect  2.23    changed_frac    1.0     no_effect       1.63    max_tile_delta
   breakdown       effect  effect  5.55    max_signed_bias 1.0     effect  4.55    max_signed_bias
   drop    effect  effect  7.55    mad     -       effect  6.03    max_tile_delta
   drop_env        effect  effect  8.57    max_signed_bias 1.0     effect  6.1     max_signed_bias
   cam     effect  effect  49.66   max_signed_bias 1.0     effect  38.15   max_signed_bias
   cam_speed       effect  effect  2.44    max_signed_bias 0.5     no_effect       1.57    
   max_tile_delta
   takeover        kit_control     -       -       -       -       kit_control     -       -
   energy  effect  effect  5.46    changed_frac    1.0     effect  3.34    max_tile_delta
   shock   effect  effect  8.02    max_signed_bias -       effect  5.35    max_tile_delta
   hit     effect  effect  9.41    mad     -       effect  5.18    max_signed_bias
   shear   effect  effect  7.32    mad     1.0     effect  6.39    max_signed_bias
   collapse        effect  effect  6.95    max_signed_bias 0.5     effect  6.37    max_signed_bias
   datum   effect  effect  7.45    mad     0.0     effect  6.95    max_signed_bias
   glow    no_effect       no_effect       1.77    max_signed_bias 0.0     no_effect       1.18    
   max_tile_delta
   key     effect  effect  23.49   max_signed_bias 1.0     effect  21.31   max_signed_bias
   === TARGET ROWS PEAK ===
   [
     {
       "name": "bass",
       "syphon_ratio": 1.43,
       "syphon_metric": "max_tile_delta",
       "syphon_point": 1.0,
       "syphon_peak": {
         "mad": 1.7957,
         "max_tile_delta": 42.58,
         "changed_frac": 0.065729,
         "max_signed_bias": 0.332
       },
       "host_check_ratio": 1.14,
       "host_check_metric": "max_tile_delta"
     },
     {
       "name": "beat",
       "syphon_ratio": 1.4,
       "syphon_metric": "changed_frac",
       "syphon_point": 0.5,
       "syphon_peak": {
         "mad": 1.861,
         "max_tile_delta": 37.7725,
         "changed_frac": 0.065625,
         "max_signed_bias": 0.2797
       },
       "host_check_ratio": 1.68,
       "host_check_metric": "max_signed_bias"
     },
     {
       "name": "hue",
       "syphon_ratio": 1.12,
       "syphon_metric": "changed_frac",
       "syphon_point": 0.0,
       "syphon_peak": {
         "mad": 1.4962,
         "max_tile_delta": 28.6,
         "changed_frac": 0.052257,
         "max_signed_bias": 0.1054
       },
       "host_check_ratio": 2.05,
       "host_check_metric": "max_tile_delta"
     },
     {
       "name": "strobe",
       "syphon_ratio": 3.41,
       "syphon_metric": "max_signed_bias",
       "syphon_point": 0.5,
       "syphon_peak": {
         "mad": 2.9769,
         "max_tile_delta": 24.065,
         "changed_frac": 0.125278,
         "max_signed_bias": 1.0232
       },
       "host_check_ratio": 2.32,
       "host_check_metric": "max_signed_bias"
     },
     {
       "name": "glow",
       "syphon_ratio": 1.77,
       "syphon_metric": "max_signed_bias",
       "syphon_point": 0.0,
       "syphon_peak": {
         "mad": 1.5791,
         "max_tile_delta": 29.23,
         "changed_frac": 0.061128,
         "max_signed_bias": 0.5312
       },
       "host_check_ratio": 1.18,
       "host_check_metric": "max_tile_delta"
     }
   ]
   === CONTRACT TARGETS ===
   jq: error (at osc/contract.json:327): Cannot index number with string ("address")
   Failed with exit code 5

 JS Read three/scenes/gravity_lattice/shaders.js L1180:1300 (95 lines read)

 PY Read three/scenes/gravity_lattice/tools/check.py L940:1200 (160 lines read)

 JS Read three/scenes/gravity_lattice/tests/control.test.mjs L470:600 (67 lines read)

 JS Read three/scenes/gravity_lattice/tools/capture.mjs L440:560 (91 lines read)

 PY Read three/tests/kit_cdp.py L1:260 (260 lines read)

 $ Shell Inspect OSC contract target rows and baseline check_report.json 311 lines…
   jq '[.controls[] | select(.address == "/vj/glow" or .address == "/vj/beat" or .address ==
   "/vj/bass" or .address == "/vj/hue" or .address == "/vj/strobe")]' osc/contract.json && echo "===
   BASELINE CHECK REPORT ===" && jq '{pass, gpu, cam3GlowEdges: .cam3GlowEdges.pass, cam3Abyss:
   .cam3Abyss.pass, debrisCoherence, datumActivity, planetMix: .planetMix.pass, strip: {pass:
   .strip.pass, lateMin: .strip.minLateFlux_f4_f11, maxShimmer: .strip.maxIsolatedShimmerFrac},
   frameHueRange: [.frames | to_entries[] | {k: .key, p99: .value.p99, hue: .value.oklch.meanHueDeg,
   neuC50: .value.oklch.neutralP50C, pass: .value.pass}]}'
   three/scenes/gravity_lattice/out/check_report.json

 JS Read three/scenes/gravity_lattice/textures.js 236 lines read

 ✔ Todo completed read-context

 JS Read three/scenes/gravity_lattice/tests/geometry.test.mjs L350:450 (61 lines read)

 / Search "idle_floor_steady|check_all|/api/check" (three) 9 files found

 RS Read three/host/src/check.rs L1:260 (260 lines read)

 {} Read three/scenes/gravity_lattice/review/production-r3-verdict.json L1:200 (1 line read)

 $ Shell Read baseline GPU timing and draw call counts 28 lines…
   jq '{backend, counts, gpu}' three/scenes/gravity_lattice/out/capture_meta.json

 ✗ Shell  Permission denied because no interactive user response was available. Retry in an interact
   .venv/bin/python -c '
   import gzip, json
   recs = ["docs/port/osc/three_show__synthetic_sim.jsonl.gz",
   "docs/port/osc/show__drowning.jsonl.gz"]
   targets = {"/vj/glow", "/vj/beat", "/vj/bass", "/vj/hue", "/vj/strobe", "/vj/level",
   "/vj/intensity", "/vj/key", "/vj/datum"}
   snap_times = [15.80, 29.85, 31.3667, 34.1667, 21.50]
   for path in recs:
       print("===", path, "===")
       cur = {}
       mins, maxs = {}, {}
       snaps = {t: None for t in snap_times}
       with gzip.open(path, "rt") as f:
           for line in f:
               o = json.loads(line)
               if "t" not in o or "a" not in o: continue
               t, a, v = float(o["t"]), o["a"], o["v"][0]
               for st in snap_times:
                   if snaps[st] is None and t > st:
                       snaps[st] = dict(cur)
               if a in targets:
                   cur[a] = round(float(v), 4)
                   mins[a] = min(mins.get(a, 999), float(v))
                   maxs[a] = max(maxs.get(a, -999), float(v))
       for st in snap_times:
           if snaps[st] is None: snaps[st] = dict(cur)
           print(f"  t={st:7.3f}: " + ", ".join(f"{k[4:]}={snaps[st].get(k)}" for k in
   sorted(targets) if k in snaps[st]))
       print("  ranges:", {k[4:]: (round(mins[k],3), round(maxs[k],3)) for k in sorted(mins)})
   '
   Approval check
     └ ✗ Denied, no one to approve shell path (.venv/bin/python)
   Permission denied because no interactive user response was available. Retry in an interactive 
   session so the user can approve it, or try an alternative that does not require this permission.

 PY Read three/scenes/gravity_lattice/tools/profile_recordings.py L1:150 (150 lines read)

 {} Read three/scenes/gravity_lattice/tools/osc_profile.drowning.json L1:120 (120 lines read)

 ✗ Shell  Permission denied because no interactive user response was available. Retry in an interact
   .venv/bin/python three/scenes/gravity_lattice/tools/profile_recordings.py | tail -n 80 && echo
   "=== UNIT TESTS ===" && node --test three/scenes/gravity_lattice/tests/*.test.mjs
   Approval check
     └ ✗ Denied, no one to approve shell path (.venv/bin/python)
   Permission denied because no interactive user response was available. Retry in an interactive 
   session so the user can approve it, or try an alternative that does not require this permission.

 ✗ Shell  Permission denied because no interactive user response was available. Retry in an interact
   .venv/bin/python three/scenes/gravity_lattice/tools/profile_recordings.py
   Approval check
     └ ✗ Denied, no one to approve shell path (.venv/bin/python)
   Permission denied because no interactive user response was available. Retry in an interactive 
   session so the user can approve it, or try an alternative that does not require this permission.

 $ Shell Run baseline unit tests 52 lines…
   node --test three/scenes/gravity_lattice/tests/*.test.mjs

 $ Shell Run recording profiler via python3 75 lines…
   python3 three/scenes/gravity_lattice/tools/profile_recordings.py | tail -n 75

 $ Shell Check hue, glow, beat, bass, strobe at capture times 18 lines…
   node -e '
   const fs = require("fs"), zlib = require("zlib");
   const lines = zlib.gunzipSync(fs.readFileSync("docs/port/osc/three_show__synthetic_sim.jsonl.gz")
   ).toString("utf8").split("\n").filter(Boolean);
   const cur = {};
   const snaps = [15.80, 21.50, 29.85, 31.3667, 34.1667];
   let si = 0;
   for (const l of lines) {
     const o = JSON.parse(l);
     if (o.t == null || !o.a) continue;
     while (si < snaps.length && o.t > snaps[si]) {
       console.log("t=" + snaps[si], { hue: cur["/vj/hue"], glow: cur["/vj/glow"], beat:
   cur["/vj/beat"], bass: cur["/vj/bass"], strobe: cur["/vj/strobe"] });
       si++;
     }
     cur[o.a] = Number(o.v[0].toFixed(4));
   }
   '

 ✔ Todo completed baseline-rca

 JS Read three/scenes/gravity_lattice/dist/vendor/three.tsl.js L32570:32635 (65 lines read)

 $ Shell Simulate AgX and OKLCH hue/chroma curves in Node 121 lines…
   node -e '
   // Column-major mat3 * vec3
   function m3v(c0, c1, c2, v) {
     return [
       c0[0]*v[0] + c1[0]*v[1] + c2[0]*v[2],
       c0[1]*v[0] + c1[1]*v[1] + c2[1]*v[2],
       c0[2]*v[0] + c1[2]*v[1] + c2[2]*v[2],
     ];
   }
   const SRGB2REC = [[0.6274,0.0691,0.0164],[0.3293,0.9195,0.0880],[0.0433,0.0113,0.8956]];
   const REC2SRGB = [[1.6605,-0.1246,-0.0182],[-0.5876,1.1329,-0.1006],[-0.0728,-0.0083,1.1187]];
   const INSET = [[0.856627153315983,0.137318972929847,0.11189821299995],[0.0951212405381588,0.76124
   1990602591,0.0767994186031903],[0.0482516061458583,0.101439036467562,0.811302368396859]];
   const OUTSET =
   [[1.1271005818144368,-0.1413297634984383,-0.14132976349843826],[-0.11060664309660323,1.1578237022
   16272,-0.11060664309660294],[-0.016493938717834573,-0.016493938717834257,1.2519364065950405]];

   function agxSrgb(lin, exp=1.02) {
     let c = lin.map(x => x * exp);
     c = m3v(SRGB2REC[0], SRGB2REC[1], SRGB2REC[2], c);
     c = m3v(INSET[0], INSET[1], INSET[2], c);
     c = c.map(x => {
       const v = Math.max(0, Math.min(1, (Math.log2(Math.max(x, 1e-10)) - (-12.47393)) / (4.026069 -
   (-12.47393))));
       const v2 = v*v, v4 = v2*v2;
       return 15.5*v4*v2 - 40.14*v4*v + 31.96*v4 - 6.868*v2*v + 0.4298*v2 + 0.1191*v - 0.00232;
     });
     c = m3v(OUTSET[0], OUTSET[1], OUTSET[2], c);
     c = c.map(x => Math.pow(Math.max(0, x), 2.2));
     c = m3v(REC2SRGB[0], REC2SRGB[1], REC2SRGB[2], c);
     c = c.map(x => Math.max(0, Math.min(1, x)));
     // sRGB OETF
     return c.map(x => x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1/2.4) - 0.055);
   }

   function srgbToOklch(srgb) {
     const lin = srgb.map(c => c <= 0.04045 ? c/12.92 : Math.pow((c+0.055)/1.055, 2.4));
     const [r,g,b] = lin;
     const l_ = Math.cbrt(Math.max(0, 0.4122214708*r + 0.5363325363*g + 0.0514459929*b));
     const m_ = Math.cbrt(Math.max(0, 0.2119034982*r + 0.6806995451*g + 0.1073969566*b));
     const s_ = Math.cbrt(Math.max(0, 0.0883024619*r + 0.2817188376*g + 0.6299787005*b));
     const L = 0.2104542553*l_ + 0.7936177850*m_ - 0.0040720468*s_;
     const a = 1.9779984951*l_ - 2.4285922050*m_ + 0.4505937099*s_;
     const b_ = 0.0259040371*l_ + 0.7827717662*m_ - 0.8086757660*s_;
     const C = Math.hypot(a, b_);
     const h = ((Math.atan2(b_, a) * 180 / Math.PI) + 360) % 360;
     return { L, C, h };
   }

   console.log("=== CURRENT BASELINE COBALT (0.088, 0.194, 1.44) ===");
   for (const e of [0.15, 0.4, 1.0, 2.5, 5.0, 10.0]) {
     const s = agxSrgb([0.088*e, 0.194*e, 1.44*e]);
     const ok = srgbToOklch(s);
     console.log(`  e=${e.toFixed(2)}: sRGB=(${s.map(x=>(x*255).toFixed(0)).join(",")})
   L=${ok.L.toFixed(3)} C=${ok.C.toFixed(3)} h=${ok.h.toFixed(1)}`);
   }

   // Convert target OKLCH (L, C, h_deg) -> linear sRGB (gamut-clamped)
   function oklchToLinearSrgb(L, C, hDeg) {
     const hr = hDeg * Math.PI / 180;
     const a = C * Math.cos(hr);
     const b = C * Math.sin(hr);
     const l_ = L + 0.3963377774*a + 0.2158037573*b;
     const m_ = L - 0.1055613458*a - 0.0638541728*b;
     const s_ = L - 0.0894841775*a - 1.2914855480*b;
     const l = l_*l_*l_, m = m_*m_*m_, s = s_*s_*s_;
     return [
       +4.0767416621*l - 3.3077115913*m + 0.2309699292*s,
       -1.2684380046*l + 2.6097574011*m - 0.3413193965*s,
       -0.0041960863*l - 0.7034186147*m + 1.7076147010*s,
     ];
   }

   console.log("=== EXPLORE LINEAR RGB CANDIDATES FOR 245..285 POST-AGX ===");
   const cands = [
     ["hue=0.00 (ice cobalt)",  [0.035, 0.400, 1.48]],
     ["hue=0.25 (azure cobalt)",[0.055, 0.285, 1.48]],
     ["hue=0.50 (pure cobalt)", [0.092, 0.185, 1.46]],
     ["hue=0.75 (royal indigo)",[0.210, 0.125, 1.44]],
     ["hue=1.00 (deep violet)", [0.380, 0.095, 1.42]],
   ];
   for (const [lbl, rgb] of cands) {
     const hs = [0.2, 0.5, 1.0, 2.5, 5.0].map(e => {
       const ok = srgbToOklch(agxSrgb(rgb.map(x=>x*e)));
       return `${e}:${ok.h.toFixed(1)}°(C=${ok.C.toFixed(2)})`;
     });
     console.log(lbl.padEnd(25), hs.join("  "));
   }

   console.log("=== KEY LIGHT COLD STEEL -> WARM SODIUM-GREY ON BASALT ===");
   const keyCands = [
     ["hue=0.0 cold steel", [0.88, 0.96, 1.12]],
     ["hue=0.5 neutral",    [0.98, 0.98, 0.98]],
     ["hue=1.0 sodium-grey",[1.12, 0.98, 0.82]],
     ["hue=1.0 warmer",     [1.18, 0.98, 0.76]],
   ];
   for (const [lbl, krgb] of keyCands) {
     const res = [0.05, 0.15, 0.35].map(rad => {
       const lin = [0.95*krgb[0]*rad, 0.965*krgb[1]*rad, 0.99*krgb[2]*rad];
       const s = agxSrgb(lin);
       const ok = srgbToOklch(s);
       return `r=${rad}:RGB(${s.map(x=>(x*255).toFixed(0)).join(",")}) C=${ok.C.toFixed(4)}
   h=${ok.h.toFixed(0)}`;
     });
     console.log(lbl.padEnd(22), res.join(" | "));
   }
   '

 $ Shell Verify gamut-safe OKLCH 245-285 AgX calibration in Node 140 lines…
   node -e '
   function m3v(c0, c1, c2, v) {
     return [
       c0[0]*v[0] + c1[0]*v[1] + c2[0]*v[2],
       c0[1]*v[0] + c1[1]*v[1] + c2[1]*v[2],
       c0[2]*v[0] + c1[2]*v[1] + c2[2]*v[2],
     ];
   }
   const SRGB2REC = [[0.6274,0.0691,0.0164],[0.3293,0.9195,0.0880],[0.0433,0.0113,0.8956]];
   const REC2SRGB = [[1.6605,-0.1246,-0.0182],[-0.5876,1.1329,-0.1006],[-0.0728,-0.0083,1.1187]];
   const INSET = [[0.856627153315983,0.137318972929847,0.11189821299995],[0.0951212405381588,0.76124
   1990602591,0.0767994186031903],[0.0482516061458583,0.101439036467562,0.811302368396859]];
   const OUTSET =
   [[1.1271005818144368,-0.1413297634984383,-0.14132976349843826],[-0.11060664309660323,1.1578237022
   16272,-0.11060664309660294],[-0.016493938717834573,-0.016493938717834257,1.2519364065950405]];

   function agxSrgb(lin, exp=1.02) {
     let c = lin.map(x => x * exp);
     c = m3v(SRGB2REC[0], SRGB2REC[1], SRGB2REC[2], c);
     c = m3v(INSET[0], INSET[1], INSET[2], c);
     c = c.map(x => {
       const v = Math.max(0, Math.min(1, (Math.log2(Math.max(x, 1e-10)) - (-12.47393)) / (4.026069 -
   (-12.47393))));
       const v2 = v*v, v4 = v2*v2;
       return 15.5*v4*v2 - 40.14*v4*v + 31.96*v4 - 6.868*v2*v + 0.4298*v2 + 0.1191*v - 0.00232;
     });
     c = m3v(OUTSET[0], OUTSET[1], OUTSET[2], c);
     c = c.map(x => Math.pow(Math.max(0, x), 2.2));
     c = m3v(REC2SRGB[0], REC2SRGB[1], REC2SRGB[2], c);
     c = c.map(x => Math.max(0, Math.min(1, x)));
     return c.map(x => x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1/2.4) - 0.055);
   }

   function srgbToOklch(srgb) {
     const lin = srgb.map(c => c <= 0.04045 ? c/12.92 : Math.pow((c+0.055)/1.055, 2.4));
     const [r,g,b] = lin;
     const l_ = Math.cbrt(Math.max(0, 0.4122214708*r + 0.5363325363*g + 0.0514459929*b));
     const m_ = Math.cbrt(Math.max(0, 0.2119034982*r + 0.6806995451*g + 0.1073969566*b));
     const s_ = Math.cbrt(Math.max(0, 0.0883024619*r + 0.2817188376*g + 0.6299787005*b));
     const L = 0.2104542553*l_ + 0.7936177850*m_ - 0.0040720468*s_;
     const a = 1.9779984951*l_ - 2.4285922050*m_ + 0.4505937099*s_;
     const b_ = 0.0259040371*l_ + 0.7827717662*m_ - 0.8086757660*s_;
     return { L, C: Math.hypot(a, b_), h: ((Math.atan2(b_, a) * 180 / Math.PI) + 360) % 360 };
   }

   function rawOklchToLin(L, C, hDeg) {
     const hr = hDeg * Math.PI / 180;
     const a = C * Math.cos(hr);
     const b = C * Math.sin(hr);
     const l_ = L + 0.3963377774*a + 0.2158037573*b;
     const m_ = L - 0.1055613458*a - 0.0638541728*b;
     const s_ = L - 0.0894841775*a - 1.2914855480*b;
     const l = l_*l_*l_, m = m_*m_*m_, s = s_*s_*s_;
     return [
       +4.0767416621*l - 3.3077115913*m + 0.2309699292*s,
       -1.2684380046*l + 2.6097574011*m - 0.3413193965*s,
       -0.0041960863*l - 0.7034186147*m + 1.7076147010*s,
     ];
   }

   function oklchToLinearSrgbGamutSafe(L, C, hDeg) {
     let lo = 0, hi = C;
     let best = rawOklchToLin(L, 0, hDeg);
     const full = rawOklchToLin(L, C, hDeg);
     if (full[0] >= 0 && full[1] >= 0 && full[2] >= 0 && full[0] <= 1 && full[1] <= 1 && full[2] <=
   1) {
       return full;
     }
     for (let i = 0; i < 16; i++) {
       const mid = 0.5 * (lo + hi);
       const rgb = rawOklchToLin(L, mid, hDeg);
       if (rgb[0] >= 0 && rgb[1] >= 0 && rgb[2] >= 0 && rgb[0] <= 1 && rgb[1] <= 1 && rgb[2] <= 1) {
         best = rgb;
         lo = mid;
       } else {
         hi = mid;
       }
     }
     return best.map(x => Math.max(0, Math.min(1, x)));
   }

   // Calibrated cobalt chromaticity from OKLCH 245..285 with AgX radiance compensation:
   // Anchor around L=0.58, C=0.22 (rich in-gamut cobalt), scale to HDR norm b~1.44,
   // and pre-bias input OKLCH hue toward 264 slightly as glowDrive increases (counters AgX
   cyan/violet splay!).
   function writeCobalt(hue01, glowDrive=0.4) {
     // Base hue range: 249.5 .. 279.0 before AgX (AgX fans violet outward and pulls cyan slightly
   down at high radiance)
     const hRaw = 249.5 + hue01 * 29.5;
     // Pre-compensate AgX radiance skew:
     // Below 264, high radiance shifts hue DOWN -> nudge UP slightly with glowDrive.
     // Above 264, high radiance shifts hue UP   -> nudge DOWN slightly with glowDrive.
     const dev = hRaw - 264.0;
     const hComp = hRaw - dev * (0.14 * glowDrive);
     const lin = oklchToLinearSrgbGamutSafe(0.58, 0.22, hComp);
     // Normalize max channel to 1.44 (matches existing datum linear HDR scale)
     const peak = Math.max(lin[0], lin[1], lin[2], 1e-4);
     const scale = 1.44 / peak;
     // Lift slight floor on minor channels so AgX stays rich cobalt without negative inset clipping
     return [
       Math.max(0.032, lin[0] * scale),
       Math.max(0.065, lin[1] * scale),
       Math.max(0.10, lin[2] * scale),
     ];
   }

   for (const g of [0.0, 0.4, 1.0]) {
     console.log(`=== glowDrive=${g} ===`);
     const energies = g === 0 ? [0.15, 0.35, 0.7] : g === 0.4 ? [0.25, 0.8, 2.0] : [0.4, 1.5, 4.5];
     for (const h of [0.0, 0.25, 0.5, 0.75, 1.0]) {
       const c = writeCobalt(h, g);
       const out = energies.map(e => {
         // Simulate shader shoulder: raw / (1 + raw * 0.16)
         const raw = c.map(x => x * e);
         const comp = raw.map(x => x / (1 + x * 0.16));
         const ok = srgbToOklch(agxSrgb(comp));
         return `e=${e}:${ok.h.toFixed(1)}°(C=${ok.C.toFixed(2)})`;
       });
       console.log(`  hue=${h.toFixed(2)} lin=(${c.map(x=>x.toFixed(3)).join(",")}) -> ${out.join("
    ")}`);
     }
   }
   '

 $ Shell Test scalar-compressed OKLCH cobalt through AgX in Node 127 lines…
   node -e '
   function m3v(c0, c1, c2, v) {
     return [
       c0[0]*v[0] + c1[0]*v[1] + c2[0]*v[2],
       c0[1]*v[0] + c1[1]*v[1] + c2[1]*v[2],
       c0[2]*v[0] + c1[2]*v[1] + c2[2]*v[2],
     ];
   }
   const SRGB2REC = [[0.6274,0.0691,0.0164],[0.3293,0.9195,0.0880],[0.0433,0.0113,0.8956]];
   const REC2SRGB = [[1.6605,-0.1246,-0.0182],[-0.5876,1.1329,-0.1006],[-0.0728,-0.0083,1.1187]];
   const INSET = [[0.856627153315983,0.137318972929847,0.11189821299995],[0.0951212405381588,0.76124
   1990602591,0.0767994186031903],[0.0482516061458583,0.101439036467562,0.811302368396859]];
   const OUTSET =
   [[1.1271005818144368,-0.1413297634984383,-0.14132976349843826],[-0.11060664309660323,1.1578237022
   16272,-0.11060664309660294],[-0.016493938717834573,-0.016493938717834257,1.2519364065950405]];

   function agxSrgb(lin, exp=1.02) {
     let c = lin.map(x => x * exp);
     c = m3v(SRGB2REC[0], SRGB2REC[1], SRGB2REC[2], c);
     c = m3v(INSET[0], INSET[1], INSET[2], c);
     c = c.map(x => {
       const v = Math.max(0, Math.min(1, (Math.log2(Math.max(x, 1e-10)) - (-12.47393)) / (4.026069 -
   (-12.47393))));
       const v2 = v*v, v4 = v2*v2;
       return 15.5*v4*v2 - 40.14*v4*v + 31.96*v4 - 6.868*v2*v + 0.4298*v2 + 0.1191*v - 0.00232;
     });
     c = m3v(OUTSET[0], OUTSET[1], OUTSET[2], c);
     c = c.map(x => Math.pow(Math.max(0, x), 2.2));
     c = m3v(REC2SRGB[0], REC2SRGB[1], REC2SRGB[2], c);
     c = c.map(x => Math.max(0, Math.min(1, x)));
     return c.map(x => x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1/2.4) - 0.055);
   }

   function srgbToOklch(srgb) {
     const lin = srgb.map(c => c <= 0.04045 ? c/12.92 : Math.pow((c+0.055)/1.055, 2.4));
     const [r,g,b] = lin;
     const l_ = Math.cbrt(Math.max(0, 0.4122214708*r + 0.5363325363*g + 0.0514459929*b));
     const m_ = Math.cbrt(Math.max(0, 0.2119034982*r + 0.6806995451*g + 0.1073969566*b));
     const s_ = Math.cbrt(Math.max(0, 0.0883024619*r + 0.2817188376*g + 0.6299787005*b));
     const L = 0.2104542553*l_ + 0.7936177850*m_ - 0.0040720468*s_;
     const a = 1.9779984951*l_ - 2.4285922050*m_ + 0.4505937099*s_;
     const b_ = 0.0259040371*l_ + 0.7827717662*m_ - 0.8086757660*s_;
     return { L, C: Math.hypot(a, b_), h: ((Math.atan2(b_, a) * 180 / Math.PI) + 360) % 360 };
   }

   function rawOklchToLin(L, C, hDeg) {
     const hr = hDeg * Math.PI / 180;
     const a = C * Math.cos(hr);
     const b = C * Math.sin(hr);
     const l_ = L + 0.3963377774*a + 0.2158037573*b;
     const m_ = L - 0.1055613458*a - 0.0638541728*b;
     const s_ = L - 0.0894841775*a - 1.2914855480*b;
     const l = l_*l_*l_, m = m_*m_*m_, s = s_*s_*s_;
     return [
       +4.0767416621*l - 3.3077115913*m + 0.2309699292*s,
       -1.2684380046*l + 2.6097574011*m - 0.3413193965*s,
       -0.0041960863*l - 0.7034186147*m + 1.7076147010*s,
     ];
   }

   function oklchToLinearSrgbGamutSafe(L, C, hDeg) {
     let lo = 0, hi = C;
     let best = rawOklchToLin(L, 0, hDeg);
     const full = rawOklchToLin(L, C, hDeg);
     if (full[0] >= 0 && full[1] >= 0 && full[2] >= 0 && full[0] <= 1 && full[1] <= 1 && full[2] <=
   1) return full;
     for (let i = 0; i < 16; i++) {
       const mid = 0.5 * (lo + hi);
       const rgb = rawOklchToLin(L, mid, hDeg);
       if (rgb[0] >= 0 && rgb[1] >= 0 && rgb[2] >= 0 && rgb[0] <= 1 && rgb[1] <= 1 && rgb[2] <= 1) {
         best = rgb; lo = mid;
       } else hi = mid;
     }
     return best.map(x => Math.max(0, Math.min(1, x)));
   }

   // Target post-AgX OKLCH hue 249..280 across hue01=0..1, invariant to glowDrive=0..1!
   function writeCobalt(hue01, glowDrive=0.4) {
     // Input OKLCH hue calibrated against AgX inset/outset matrix (which pulls 252->249 and expands
   276->281)
     const hIn = 252.0 + hue01 * 27.0; // 252 -> 279 in OKLCH linear
     // Slight radiance pre-compensation around 266 deg pivot
     const hComp = hIn - (hIn - 266.0) * (0.05 * glowDrive);
     const lin = oklchToLinearSrgbGamutSafe(0.56, 0.24, hComp);
     const peak = Math.max(lin[0], lin[1], lin[2], 1e-4);
     const scale = 1.44 / peak;
     return [
       Math.max(0.030, lin[0] * scale),
       Math.max(0.045, lin[1] * scale),
       Math.max(0.10,  lin[2] * scale),
     ];
   }

   for (const g of [0.0, 0.4, 1.0]) {
     console.log(`=== SCALAR-COMPRESSED glowDrive=${g} ===`);
     const energies = g === 0 ? [0.15, 0.35, 0.7] : g === 0.4 ? [0.25, 0.8, 2.0] : [0.4, 1.5, 4.5,
   8.0];
     for (const h of [0.0, 0.25, 0.5, 0.75, 1.0]) {
       const c = writeCobalt(h, g);
       const out = energies.map(e => {
         const raw = c.map(x => x * e);
         const peak = Math.max(raw[0], raw[1], raw[2]);
         const denom = 1.0 + peak * 0.14;
         const comp = raw.map(x => x / denom);
         const ok = srgbToOklch(agxSrgb(comp));
         return `e=${e}:${ok.h.toFixed(1)}°(C=${ok.C.toFixed(2)})`;
       });
       console.log(`  hue=${h.toFixed(2)} lin=(${c.map(x=>x.toFixed(3)).join(",")}) -> ${out.join("
    ")}`);
     }
   }
   '

 $ Shell Refine AgX-compensated OKLCH 245-285 cobalt calibration 118 lines…
   node -e '
   function m3v(c0, c1, c2, v) { return [c0[0]*v[0]+c1[0]*v[1]+c2[0]*v[2],
   c0[1]*v[0]+c1[1]*v[1]+c2[1]*v[2], c0[2]*v[0]+c1[2]*v[1]+c2[2]*v[2]]; }
   const SRGB2REC = [[0.6274,0.0691,0.0164],[0.3293,0.9195,0.0880],[0.0433,0.0113,0.8956]];
   const REC2SRGB = [[1.6605,-0.1246,-0.0182],[-0.5876,1.1329,-0.1006],[-0.0728,-0.0083,1.1187]];
   const INSET = [[0.856627153315983,0.137318972929847,0.11189821299995],[0.0951212405381588,0.76124
   1990602591,0.0767994186031903],[0.0482516061458583,0.101439036467562,0.811302368396859]];
   const OUTSET =
   [[1.1271005818144368,-0.1413297634984383,-0.14132976349843826],[-0.11060664309660323,1.1578237022
   16272,-0.11060664309660294],[-0.016493938717834573,-0.016493938717834257,1.2519364065950405]];
   function agxSrgb(lin, exp=1.02) {
     let c = lin.map(x => x * exp);
     c = m3v(SRGB2REC[0], SRGB2REC[1], SRGB2REC[2], c);
     c = m3v(INSET[0], INSET[1], INSET[2], c);
     c = c.map(x => {
       const v = Math.max(0, Math.min(1, (Math.log2(Math.max(x, 1e-10)) - (-12.47393)) / (4.026069 -
   (-12.47393))));
       const v2 = v*v, v4 = v2*v2;
       return 15.5*v4*v2 - 40.14*v4*v + 31.96*v4 - 6.868*v2*v + 0.4298*v2 + 0.1191*v - 0.00232;
     });
     c = m3v(OUTSET[0], OUTSET[1], OUTSET[2], c);
     c = c.map(x => Math.pow(Math.max(0, x), 2.2));
     c = m3v(REC2SRGB[0], REC2SRGB[1], REC2SRGB[2], c);
     c = c.map(x => Math.max(0, Math.min(1, x)));
     return c.map(x => x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1/2.4) - 0.055);
   }
   function srgbToOklch(srgb) {
     const lin = srgb.map(c => c <= 0.04045 ? c/12.92 : Math.pow((c+0.055)/1.055, 2.4));
     const [r,g,b] = lin;
     const l_ = Math.cbrt(Math.max(0, 0.4122214708*r + 0.5363325363*g + 0.0514459929*b));
     const m_ = Math.cbrt(Math.max(0, 0.2119034982*r + 0.6806995451*g + 0.1073969566*b));
     const s_ = Math.cbrt(Math.max(0, 0.0883024619*r + 0.2817188376*g + 0.6299787005*b));
     const L = 0.2104542553*l_ + 0.7936177850*m_ - 0.0040720468*s_;
     const a = 1.9779984951*l_ - 2.4285922050*m_ + 0.4505937099*s_;
     const b_ = 0.0259040371*l_ + 0.7827717662*m_ - 0.8086757660*s_;
     return { L, C: Math.hypot(a, b_), h: ((Math.atan2(b_, a) * 180 / Math.PI) + 360) % 360 };
   }
   function rawOklchToLin(L, C, hDeg) {
     const hr = hDeg * Math.PI / 180;
     const a = C * Math.cos(hr), b = C * Math.sin(hr);
     const l_ = L + 0.3963377774*a + 0.2158037573*b;
     const m_ = L - 0.1055613458*a - 0.0638541728*b;
     const s_ = L - 0.0894841775*a - 1.2914855480*b;
     const l = l_*l_*l_, m = m_*m_*m_, s = s_*s_*s_;
     return [
       +4.0767416621*l - 3.3077115913*m + 0.2309699292*s,
       -1.2684380046*l + 2.6097574011*m - 0.3413193965*s,
       -0.0041960863*l - 0.7034186147*m + 1.7076147010*s,
     ];
   }
   function oklchToLinearSrgbGamutSafe(L, C, hDeg) {
     const full = rawOklchToLin(L, C, hDeg);
     if (full[0] >= 0 && full[1] >= 0 && full[2] >= 0 && full[0] <= 1 && full[1] <= 1 && full[2] <=
   1) return full;
     let lo = 0, hi = C, best = rawOklchToLin(L, 0, hDeg);
     for (let i = 0; i < 18; i++) {
       const mid = 0.5 * (lo + hi);
       const rgb = rawOklchToLin(L, mid, hDeg);
       if (rgb[0] >= 0 && rgb[1] >= 0 && rgb[2] >= 0 && rgb[0] <= 1 && rgb[1] <= 1 && rgb[2] <= 1) {
   best = rgb; lo = mid; }
       else hi = mid;
     }
     return best.map(x => Math.max(0, Math.min(1, x)));
   }

   function writeCobalt(hue01, glowDrive=0.4) {
     // Smooth monotonic progression from deep ice-cobalt (~250 deg) -> pure cobalt (~264 deg) ->
   royal indigo-violet (~281 deg)
     // Notice nonlinear curve: OKLCH blue cusp sits around 264 deg, so spacing linear input hue
   cleanly spreads post-AgX hue evenly!
     const hIn = 255.0 + hue01 * 28.5; // 255.0 .. 283.5
     // AgX pulls hue < 267 downward at high radiance and pushes hue > 267 slightly upward;
   compensate proportionally to glowDrive.
     const dev = hIn - 267.0;
     const hComp = hIn - dev * (0.14 * glowDrive) + (1.0 - hue01) * (2.5 * glowDrive);
     const lin = oklchToLinearSrgbGamutSafe(0.54, 0.24, hComp);
     const peak = Math.max(lin[0], lin[1], lin[2], 1e-4);
     const scale = 1.44 / peak;
     return [
       Math.max(0.025, lin[0] * scale),
       Math.max(0.035, lin[1] * scale),
       Math.max(0.10,  lin[2] * scale),
     ];
   }

   for (const g of [0.0, 0.4, 1.0]) {
     console.log(`=== CALIBRATED glowDrive=${g} ===`);
     const energies = g === 0 ? [0.15, 0.35, 0.7] : g === 0.4 ? [0.25, 0.8, 2.0] : [0.4, 1.5, 4.5,
   8.0];
     for (const h of [0.0, 0.25, 0.5, 0.75, 1.0]) {
       const c = writeCobalt(h, g);
       const out = energies.map(e => {
         const raw = c.map(x => x * e);
         const peak = Math.max(raw[0], raw[1], raw[2]);
         const denom = 1.0 + peak * 0.12;
         const comp = raw.map(x => x / denom);
         const ok = srgbToOklch(agxSrgb(comp));
         return `e=${e}:${ok.h.toFixed(1)}°(C=${ok.C.toFixed(2)})`;
       });
       console.log(`  hue=${h.toFixed(2)} lin=(${c.map(x=>x.toFixed(3)).join(",")}) -> ${out.join("
    ")}`);
     }
   }
   '

 ✔ Todo completed design-fix

 JS Edit three/scenes/gravity_lattice/control.js +6

 JS Edit three/scenes/gravity_lattice/control.js +113 -11

 JS Edit three/scenes/gravity_lattice/control.js +4 -3

 JS Edit three/scenes/gravity_lattice/control.js +3

 JS Edit three/scenes/gravity_lattice/control.js +8 -1

 JS Edit three/scenes/gravity_lattice/control.js +11 -13

 JS Edit three/scenes/gravity_lattice/control.js +7 -1

 JS Edit three/scenes/gravity_lattice/control.js +30 -23

 JS Edit three/scenes/gravity_lattice/geometry.js +9 -3

 JS Edit three/scenes/gravity_lattice/geometry.js +5 -3

 JS Edit three/scenes/gravity_lattice/shaders.js +11 -1

 JS Edit three/scenes/gravity_lattice/scene.js +10

 JS Edit three/scenes/gravity_lattice/shaders.js +19 -14

 JS Edit three/scenes/gravity_lattice/shaders.js +32 -7

 JS Edit three/scenes/gravity_lattice/shaders.js +9 -3

 JS Edit three/scenes/gravity_lattice/shaders.js +1 -1

 JS Edit three/scenes/gravity_lattice/shaders.js +12 -10

 JS Edit three/scenes/gravity_lattice/shaders.js +17 -6

 JS Edit three/scenes/gravity_lattice/shaders.js +14 -7

 JS Edit three/scenes/gravity_lattice/tests/control.test.mjs +8

 PY Edit three/scenes/gravity_lattice/tools/check.py +1 -1

 JS Edit three/scenes/gravity_lattice/tests/control.test.mjs +4

 PY Edit three/scenes/gravity_lattice/tools/check.py +2 -3

 MD Edit three/scenes/gravity_lattice/README.md +3 -3

 JS Edit three/scenes/gravity_lattice/tests/control.test.mjs +268

 PY Edit three/scenes/gravity_lattice/tools/check.py +4 -5

 MD Edit three/scenes/gravity_lattice/README.md +1 -1

 JS Create three/scenes/gravity_lattice/tools/capture_controls.mjs +224

 PY Create three/scenes/gravity_lattice/tools/check_controls.py +260

 ✔ Todo completed implement

 ✗ Shell Run unit tests and build gravity_lattice dist Failed with exit code 1  ✔ corners: all zero…
   node --test three/scenes/gravity_lattice/tests/*.test.mjs && node three/kit/build.mjs
   three/scenes/gravity_lattice
   ✔ corners: all zeros (11.726458ms)
   ✔ corners: all ones + max cam (6.401791ms)
   ✔ corners: NaN and Infinity pollution (2.467417ms)
   ✔ corners: out of range negatives and huge (4.179291ms)
   ✔ corners: missing scene rows (undefined) (2.136792ms)
   ✔ cam mapping: wire 0 -> shot 0 (0.213375ms)
   ✔ cam mapping: wire 1 -> shot 1 (0.082917ms)
   ✔ cam mapping: wire 2 -> shot 2 (0.077792ms)
   ✔ cam mapping: wire 3 -> shot 3 (0.083167ms)
   ✔ cam mapping: wire 4 -> shot 3 (0.118041ms)
   ✔ cam mapping: wire 7 -> shot 3 (0.070792ms)
   ✔ cam mapping: wire 11 -> shot 3 (0.04125ms)
   ✔ fps invariance: 30 fps matches 60 fps over 5 s (9.037041ms)
   ✔ fps invariance: 120 fps matches 60 fps over 5 s (6.446333ms)
   ✔ multi-edge accumulation: shock hits 1 < 2 < 4 inside one frame (0.224667ms)
   ✔ multi-edge accumulation: drop hits 1 < 2 < 4 inside one frame (0.089916ms)
   ✔ multi-edge accumulation: hit hits 1 < 2 < 4 inside one frame (0.084458ms)
   ✔ seizure guard: alternating 30 Hz strobe pulses (1.7175ms)
   ✔ seizure guard: continuous strobe = 1.0 at 60 fps (1.731875ms)
   ✔ seizure guard: alternating 60 Hz strobe pulses at 120 fps (2.187959ms)
   ✔ autonomous idle: smooth and non-repeating across 20 s (13.166959ms)
   ✔ zero-allocation sanity: stable object/buffer identities across 1000 frames (16.856459ms)
   ✔ no music re-derivation: build alone does not move shear (2.786292ms)
   ✔ full replay: show__drowning.jsonl.gz (core-only) (542.633292ms)
   ✔ full replay: three_show__synthetic_sim.jsonl.gz (full rows) (216.675209ms)
   ✔ capture trajectory state: idle (2.911709ms)
   ✔ capture trajectory state: build (3.087625ms)
   ✔ capture trajectory state: breakdown (2.203666ms)
   ✔ capture trajectory state: drop (3.144167ms)
   ✔ capture trajectory state: drop4 (4.492833ms)
   ✔ capture trajectory pairwise: all 10 state pairs have distinct geometric arrangement 
   (0.160542ms)
   ✔ 4s drop strip kinematics: continuous ballistic motion, architectural tumble, impact shatter, 
   dust (6.123458ms)
   ✔ monotonic 0.0..1.0 progression (no dead zone or early clip): glow (1.880125ms)
   ✔ monotonic 0.0..1.0 progression (no dead zone or early clip): beat (1.441084ms)
   ✔ monotonic 0.0..1.0 progression (no dead zone or early clip): bass (1.534042ms)
   ✔ monotonic 0.0..1.0 progression (no dead zone or early clip): hue (1.861375ms)
   ✔ beat envelope timing & fps invariance at 30 Hz (0.437958ms)
   ✖ beat envelope timing & fps invariance at 60 Hz (0.632208ms)
   ✔ beat envelope timing & fps invariance at 120 Hz (0.440333ms)
   ✔ beat & bass handle dt spike cleanly (clamped dt, finite, bounded) (0.14925ms)
   ✔ bass shudder: largest near seam, damped away, fps invariant (2.6845ms)
   ✔ OKLCH 245..285 cobalt conversion & low stone chroma at glow=0 (0.323ms)
   ✔ OKLCH 245..285 cobalt conversion & low stone chroma at glow=0.4 (0.138667ms)
   ✔ OKLCH 245..285 cobalt conversion & low stone chroma at glow=1 (0.12175ms)
   ✔ bounded stacked high drive: stacked hue=0 no strobe (3.067292ms)
   ✔ bounded stacked high drive: stacked hue=1 no strobe (0.723958ms)
   ✔ bounded stacked high drive: stacked hue=0 with strobe (1.022917ms)
   ✔ bounded stacked high drive: stacked hue=1 with strobe (0.765916ms)
   ✔ geometry integrity & winding: MonolithMegaslab (2.310625ms)
   ✔ geometry integrity & winding: MachinedSteelSpine (0.569583ms)
   ✔ geometry integrity & winding: CantileverFloorDeck (1.026084ms)
   ✔ geometry integrity & winding: RigidClusterAssembly (0.961125ms)
   ✔ geometry integrity & winding: FineCladdingModule (0.3805ms)
   ✔ geometry integrity & winding: FracturedShard (0.469ms)
   ✔ geometry integrity & winding: DatumSheet (5.353584ms)
   ✔ instanced buffer geometries respect WebGPU <= 8 vertex buffer limit (3.428375ms)
   ✔ strict 6-tier scale-tier bounding-box ordering (max-axis and volume) (1.73825ms)
   ✖ pivot registration, wave IDs, datum seam bounds, and continuous transforms across all phases 
   (85.195333ms)
   ✔ procedural PBR textures: seamless wrap, matte basalt vs low-roughness steel separation 
   (198.882458ms)
   ✔ GPU-safe static budget totals (vertices, triangles, instances, draw calls, texture MB) 
   (2.633958ms)
   ℹ tests 60
   ℹ suites 0
   ℹ pass 58
   ℹ fail 2
   ℹ cancelled 0
   ℹ skipped 0
   ℹ todo 0
   ℹ duration_ms 1159.685458
   
   ✖ failing tests:
   
   test at three/scenes/gravity_lattice/tests/control.test.mjs:689:3
   ✖ beat envelope timing & fps invariance at 60 Hz (0.632208ms)
     AssertionError [ERR_ASSERTION]: attack to 85% too slow at 60 Hz: 0.03333333333333333
         at TestContext.<anonymous> (file:///Users/abossard/Desktop/projects/bossi3dj/three/scenes/g
   ravity_lattice/tests/control.test.mjs:695:12)
         at Test.runInAsyncScope (node:internal/test_runner/test:897:14)
         at Test.run (node:internal/test_runner/test:1447:25)
         at Test.processPendingSubtests (node:internal/test_runner/test:1019:18)
         at Test.postRun (node:internal/test_runner/test:1587:19)
         at Test.run (node:internal/test_runner/test:1512:12)
         at async Test.processPendingSubtests (node:internal/test_runner/test:1019:7) {
       generatedMessage: false,
       code: 'ERR_ASSERTION',
       actual: false,
       expected: true,
       operator: '==',
       diff: 'simple'
     }
   
   test at three/scenes/gravity_lattice/tests/geometry.test.mjs:207:1
   ✖ pivot registration, wave IDs, datum seam bounds, and continuous transforms across all phases 
   (85.195333ms)
     AssertionError [ERR_ASSERTION]: dust teleport discontinuity d=2.893 m at song_t=30.07s
         at TestContext.<anonymous> (file:///Users/abossard/Desktop/projects/bossi3dj/three/scenes/g
   ravity_lattice/tests/geometry.test.mjs:346:18)
         at Test.runInAsyncScope (node:internal/test_runner/test:897:14)
         at Test.run (node:internal/test_runner/test:1447:25)
         at Test.processPendingSubtests (node:internal/test_runner/test:1019:18)
         at Test.postRun (node:internal/test_runner/test:1587:19)
         at Test.run (node:internal/test_runner/test:1512:12)
         at async Test.processPendingSubtests (node:internal/test_runner/test:1019:7) {
       generatedMessage: false,
       code: 'ERR_ASSERTION',
       actual: false,
       expected: true,
       operator: '==',
       diff: 'simple'
     }
   Failed with exit code 1

 JS Edit three/scenes/gravity_lattice/control.js +2 -2

 JS Edit three/scenes/gravity_lattice/geometry.js +1 -1

 JS Edit three/scenes/gravity_lattice/shaders.js +1

 JS Edit three/scenes/gravity_lattice/scene.js +1

 JS Edit three/scenes/gravity_lattice/control.js +1

 JS Edit three/scenes/gravity_lattice/shaders.js +4 -4

 JS Edit three/scenes/gravity_lattice/control.js +1 -1

 JS Edit three/scenes/gravity_lattice/control.js +2

 $ Shell Run all unit tests and build gravity_lattice dist 69 lines…
   node --test three/scenes/gravity_lattice/tests/*.test.mjs && node three/kit/build.mjs
   three/scenes/gravity_lattice

 ✔ Todo completed verify-unit-build

 MD Read three/scenes/gravity_lattice/runs/fix-rows/out.md L1:60 (59 lines read)

 MD Read three/scenes/gravity_lattice/briefs/fix-rows.md L1:60 (60 lines read)

 $ Shell Run WebGPU single-frame smoke check under GPU lock 3 lines…                           2m 0s
   python3 tools/gpu_lock.py run --owner scene-colossus -- node
   three/scenes/gravity_lattice/tools/capture.mjs --smoke

Waiting for the GPU lock (`scene-planet` is running conformance) so the WebGPU smoke check (`shellId: 18`) completes.

 ● Read shell output Reading command output 30 lines…

 $ Shell Capture control sweeps and stress frames under GPU lock 34 lines…                       31s
   python3 tools/gpu_lock.py run --owner scene-colossus -- node
   three/scenes/gravity_lattice/tools/capture_controls.mjs

 ✗ Shell Compute pixel telemetry on control sweeps and stress frames Failed with exit code 1  === M…
   python3 three/scenes/gravity_lattice/tools/check_controls.py
   === MID-FADER PIXEL DELTAS (0.0 / 0.25 / 0.5 / 0.75 / 1.0) ===
     glow  0->0.5(mad= 1.27,bias= 1.25,tile= 51.5) 0.5->1(mad= 1.03,bias= 1.01,tile= 36.4) 0->1(mad=
    2.30,bias= 2.26,tile= 82.1) -> PASS
     beat  0->0.5(mad=17.21,bias=17.20,tile= 58.1) 0.5->1(mad= 9.36,bias= 9.36,tile= 28.3) 
   0->1(mad=26.57,bias=26.56,tile= 85.7) -> PASS
     bass  0->0.5(mad= 1.78,bias= 0.67,tile= 17.2) 0.5->1(mad= 3.85,bias= 0.75,tile= 25.9) 0->1(mad=
    3.98,bias= 1.42,tile= 34.4) -> PASS
     hue   0->0.5(mad= 1.52,bias= 1.49,tile=  7.0) 0.5->1(mad= 2.71,bias= 2.71,tile= 12.5) 0->1(mad=
    4.22,bias= 4.20,tile= 19.0) -> PASS
   
   === POST-TONEMAP COBALT OKLCH HUE & STONE CHROMA (glow=0 and glow=1) ===
     oklch_g0_h000  hue=255.4deg spread= 3.4 chrom= 1.04% neuC(p50/p90)=0.0138/0.0257 
   cy/gr/mg=0.0/0.0/0.0% -> PASS
     oklch_g0_h050  hue=263.2deg spread= 3.2 chrom= 0.83% neuC(p50/p90)=0.0060/0.0149 
   cy/gr/mg=0.0/0.0/0.0% -> PASS
     oklch_g0_h100  hue=274.4deg spread= 4.8 chrom= 0.76% neuC(p50/p90)=0.0082/0.0152 
   cy/gr/mg=0.0/0.0/0.0% -> PASS
     oklch_g1_h000  hue=254.0deg spread= 4.1 chrom= 5.66% neuC(p50/p90)=0.0139/0.0258 
   cy/gr/mg=0.0/0.0/0.0% -> PASS
     oklch_g1_h050  hue=265.3deg spread= 2.4 chrom= 5.48% neuC(p50/p90)=0.0060/0.0150 
   cy/gr/mg=0.0/0.0/0.0% -> PASS
     oklch_g1_h100  hue=278.7deg spread= 3.7 chrom= 5.38% neuC(p50/p90)=0.0081/0.0152 
   cy/gr/mg=0.0/0.0/0.0% -> PASS
   
   === PEAK & P99 LUMINANCE HEADROOM (beat, strobe, stacked high drive) ===
     stress_beat_peak         mean=0.1506 p99=0.6205 peak=0.8530 clip=0.00% dark=59.5% hue=252.9deg 
   neuC50=0.0230 -> PASS
     stress_strobe_peak       mean=0.0622 p99=0.5197 peak=0.8144 clip=0.00% dark=70.3% hue=252.8deg 
   neuC50=0.0140 -> PASS
     stress_stacked_h0        mean=0.1540 p99=0.6653 peak=0.8865 clip=0.00% dark=59.3% hue=253.6deg 
   neuC50=0.0232 -> PASS
     stress_stacked_h1        mean=0.1519 p99=0.6574 peak=0.8645 clip=0.00% dark=59.5% hue=281.1deg 
   neuC50=0.0093 -> PASS
     stress_stacked_strobe    mean=0.1548 p99=0.6676 peak=0.8902 clip=0.00% dark=59.3% hue=253.5deg 
   neuC50=0.0232 -> PASS
   
   === CAM 3 GLOW-EDGE GATE UNDER STACKED HIGH DRIVE ===
     stress_cam3_stacked_h0     d1CE= 4.0 d3CE=13.0 hardPx= 0 jump= 5 kinks= 0 p99=0.672 
   hue=254.4deg -> PASS
     stress_cam3_stacked_h1     d1CE= 5.0 d3CE=13.0 hardPx= 0 jump= 2 kinks= 0 p99=0.665 
   hue=274.3deg -> PASS
     stress_cam3_stacked_strobe d1CE=13.0 d3CE=15.0 hardPx= 2 jump= 5 kinks= 0 p99=0.672 
   hue=254.7deg -> FAIL(d1CE=13.0@752,721>12,d1Y=78.7>14)
   
   CONTROLS TELEMETRY: FAIL
   Failed with exit code 1

 JS Edit three/scenes/gravity_lattice/control.js +5 -5

 JS Edit three/scenes/gravity_lattice/geometry.js +4 -4

 JS Edit three/scenes/gravity_lattice/shaders.js +5 -5

 JS Edit three/scenes/gravity_lattice/control.js +2 -2

 JS Edit three/scenes/gravity_lattice/geometry.js +1 -1

 JS Edit three/scenes/gravity_lattice/shaders.js +14 -15

 JS Edit three/scenes/gravity_lattice/control.js +8 -8

 JS Edit three/scenes/gravity_lattice/shaders.js +4 -4

 JS Edit three/scenes/gravity_lattice/control.js +2 -2

 JS Edit three/scenes/gravity_lattice/shaders.js +7 -6

 ✗ Shell Run unit tests and rebuild gravity_lattice dist Failed with exit code 1  ✔ corners: all ze…
   node --test three/scenes/gravity_lattice/tests/*.test.mjs && node three/kit/build.mjs
   three/scenes/gravity_lattice
   ✔ corners: all zeros (9.05075ms)
   ✔ corners: all ones + max cam (4.842833ms)
   ✔ corners: NaN and Infinity pollution (3.084917ms)
   ✔ corners: out of range negatives and huge (3.022375ms)
   ✔ corners: missing scene rows (undefined) (1.901917ms)
   ✔ cam mapping: wire 0 -> shot 0 (0.16475ms)
   ✔ cam mapping: wire 1 -> shot 1 (0.069375ms)
   ✔ cam mapping: wire 2 -> shot 2 (0.069458ms)
   ✔ cam mapping: wire 3 -> shot 3 (0.088667ms)
   ✔ cam mapping: wire 4 -> shot 3 (0.11025ms)
   ✔ cam mapping: wire 7 -> shot 3 (0.068917ms)
   ✔ cam mapping: wire 11 -> shot 3 (0.0395ms)
   ✔ fps invariance: 30 fps matches 60 fps over 5 s (7.986708ms)
   ✔ fps invariance: 120 fps matches 60 fps over 5 s (4.877917ms)
   ✔ multi-edge accumulation: shock hits 1 < 2 < 4 inside one frame (0.194625ms)
   ✔ multi-edge accumulation: drop hits 1 < 2 < 4 inside one frame (0.074708ms)
   ✔ multi-edge accumulation: hit hits 1 < 2 < 4 inside one frame (0.062916ms)
   ✔ seizure guard: alternating 30 Hz strobe pulses (1.510791ms)
   ✔ seizure guard: continuous strobe = 1.0 at 60 fps (1.375458ms)
   ✔ seizure guard: alternating 60 Hz strobe pulses at 120 fps (1.899875ms)
   ✔ autonomous idle: smooth and non-repeating across 20 s (11.983416ms)
   ✔ zero-allocation sanity: stable object/buffer identities across 1000 frames (12.850667ms)
   ✔ no music re-derivation: build alone does not move shear (2.036292ms)
   ✔ full replay: show__drowning.jsonl.gz (core-only) (419.664709ms)
   ✔ full replay: three_show__synthetic_sim.jsonl.gz (full rows) (153.8905ms)
   ✔ capture trajectory state: idle (2.453292ms)
   ✔ capture trajectory state: build (2.607625ms)
   ✔ capture trajectory state: breakdown (1.752375ms)
   ✔ capture trajectory state: drop (2.6305ms)
   ✔ capture trajectory state: drop4 (3.418ms)
   ✔ capture trajectory pairwise: all 10 state pairs have distinct geometric arrangement 
   (0.151875ms)
   ✔ 4s drop strip kinematics: continuous ballistic motion, architectural tumble, impact shatter, 
   dust (3.458125ms)
   ✔ monotonic 0.0..1.0 progression (no dead zone or early clip): glow (0.955083ms)
   ✔ monotonic 0.0..1.0 progression (no dead zone or early clip): beat (0.833292ms)
   ✔ monotonic 0.0..1.0 progression (no dead zone or early clip): bass (0.824583ms)
   ✔ monotonic 0.0..1.0 progression (no dead zone or early clip): hue (1.011542ms)
   ✔ beat envelope timing & fps invariance at 30 Hz (0.348333ms)
   ✔ beat envelope timing & fps invariance at 60 Hz (0.204667ms)
   ✔ beat envelope timing & fps invariance at 120 Hz (0.236042ms)
   ✔ beat & bass handle dt spike cleanly (clamped dt, finite, bounded) (0.092167ms)
   ✔ bass shudder: largest near seam, damped away, fps invariant (1.424083ms)
   ✔ OKLCH 245..285 cobalt conversion & low stone chroma at glow=0 (0.243708ms)
   ✖ OKLCH 245..285 cobalt conversion & low stone chroma at glow=0.4 (0.408209ms)
   ✖ OKLCH 245..285 cobalt conversion & low stone chroma at glow=1 (0.066667ms)
   ✔ bounded stacked high drive: stacked hue=0 no strobe (0.679666ms)
   ✔ bounded stacked high drive: stacked hue=1 no strobe (0.603583ms)
   ✔ bounded stacked high drive: stacked hue=0 with strobe (0.608083ms)
   ✔ bounded stacked high drive: stacked hue=1 with strobe (0.600666ms)
   ✔ geometry integrity & winding: MonolithMegaslab (2.347ms)
   ✔ geometry integrity & winding: MachinedSteelSpine (0.540625ms)
   ✔ geometry integrity & winding: CantileverFloorDeck (1.0285ms)
   ✔ geometry integrity & winding: RigidClusterAssembly (0.907542ms)
   ✔ geometry integrity & winding: FineCladdingModule (0.255833ms)
   ✔ geometry integrity & winding: FracturedShard (0.220917ms)
   ✔ geometry integrity & winding: DatumSheet (5.302916ms)
   ✔ instanced buffer geometries respect WebGPU <= 8 vertex buffer limit (3.395917ms)
   ✔ strict 6-tier scale-tier bounding-box ordering (max-axis and volume) (1.64575ms)
   ✖ pivot registration, wave IDs, datum seam bounds, and continuous transforms across all phases 
   (99.626916ms)
   ✔ procedural PBR textures: seamless wrap, matte basalt vs low-roughness steel separation 
   (175.619958ms)
   ✔ GPU-safe static budget totals (vertices, triangles, instances, draw calls, texture MB) 
   (2.839333ms)
   ℹ tests 60
   ℹ suites 0
   ℹ pass 57
   ℹ fail 3
   ℹ cancelled 0
   ℹ skipped 0
   ℹ todo 0
   ℹ duration_ms 911.839333
   
   ✖ failing tests:
   
   test at three/scenes/gravity_lattice/tests/control.test.mjs:751:3
   ✖ OKLCH 245..285 cobalt conversion & low stone chroma at glow=0.4 (0.408209ms)
     AssertionError [ERR_ASSERTION]: post-AgX hue 243.5 outside [245, 285] at glow=0.4, hue=0, e=2.5
         at TestContext.<anonymous> (file:///Users/abossard/Desktop/projects/bossi3dj/three/scenes/g
   ravity_lattice/tests/control.test.mjs:770:16)
         at Test.runInAsyncScope (node:internal/test_runner/test:897:14)
         at Test.run (node:internal/test_runner/test:1447:25)
         at Test.processPendingSubtests (node:internal/test_runner/test:1019:18)
         at Test.postRun (node:internal/test_runner/test:1587:19)
         at Test.run (node:internal/test_runner/test:1512:12)
         at async Test.processPendingSubtests (node:internal/test_runner/test:1019:7) {
       generatedMessage: false,
       code: 'ERR_ASSERTION',
       actual: false,
       expected: true,
       operator: '==',
       diff: 'simple'
     }
   
   test at three/scenes/gravity_lattice/tests/control.test.mjs:751:3
   ✖ OKLCH 245..285 cobalt conversion & low stone chroma at glow=1 (0.066667ms)
     AssertionError [ERR_ASSERTION]: post-AgX hue 244.0 outside [245, 285] at glow=1, hue=0, e=6
         at TestContext.<anonymous> (file:///Users/abossard/Desktop/projects/bossi3dj/three/scenes/g
   ravity_lattice/tests/control.test.mjs:770:16)
         at Test.runInAsyncScope (node:internal/test_runner/test:897:14)
         at Test.run (node:internal/test_runner/test:1447:25)
         at Test.processPendingSubtests (node:internal/test_runner/test:1019:18)
         at Test.postRun (node:internal/test_runner/test:1587:19)
         at Test.run (node:internal/test_runner/test:1512:12)
         at async Test.processPendingSubtests (node:internal/test_runner/test:1019:7) {
       generatedMessage: false,
       code: 'ERR_ASSERTION',
       actual: false,
       expected: true,
       operator: '==',
       diff: 'simple'
     }
   
   test at three/scenes/gravity_lattice/tests/geometry.test.mjs:207:1
   ✖ pivot registration, wave IDs, datum seam bounds, and continuous transforms across all phases 
   (99.626916ms)
     AssertionError [ERR_ASSERTION]: slab teleport discontinuity d=2.725 m at song_t=33.80s
         at TestContext.<anonymous> (file:///Users/abossard/Desktop/projects/bossi3dj/three/scenes/g
   ravity_lattice/tests/geometry.test.mjs:317:16)
         at Test.runInAsyncScope (node:internal/test_runner/test:897:14)
         at Test.run (node:internal/test_runner/test:1447:25)
         at Test.processPendingSubtests (node:internal/test_runner/test:1019:18)
         at Test.postRun (node:internal/test_runner/test:1587:19)
         at Test.run (node:internal/test_runner/test:1512:12)
         at async Test.processPendingSubtests (node:internal/test_runner/test:1019:7) {
       generatedMessage: false,
       code: 'ERR_ASSERTION',
       actual: false,
       expected: true,
       operator: '==',
       diff: 'simple'
     }
   Failed with exit code 1

 JS Edit three/scenes/gravity_lattice/control.js +5 -5

 JS Edit three/scenes/gravity_lattice/geometry.js +4 -3

 JS Edit three/scenes/gravity_lattice/shaders.js +13 -10

 $ Shell Re-run unit tests and rebuild dist 69 lines…
   node --test three/scenes/gravity_lattice/tests/*.test.mjs && node three/kit/build.mjs
   three/scenes/gravity_lattice

 $ Shell Re-capture control sweeps and run pixel telemetry gates 61 lines…                       35s
   python3 tools/gpu_lock.py run --owner scene-colossus -- node
   three/scenes/gravity_lattice/tools/capture_controls.mjs && python3
   three/scenes/gravity_lattice/tools/check_controls.py

 $ Shell Run live Syphon conformance under GPU lock 37 lines…                                 4m 40s
   python3 tools/gpu_lock.py run --owner scene-colossus -- python3 three/tests/kit_conformance.py
   --scene three/scenes/gravity_lattice --out three/scenes/gravity_lattice/out/kit-conformance.json

 $ Shell Compare before/after conformance ratios for all 20 scene rows 289 lines…
   jq -n --slurpfile base docs/port/kit-conformance-gravity_lattice.json --slurpfile cur
   three/scenes/gravity_lattice/out/kit-conformance.json '
   {
     base_floor: $base[0].syphon_sweep.syphon_idle_floor,
     cur_floor: $cur[0].syphon_sweep.syphon_idle_floor,
     base_host_steady: $base[0].syphon_sweep.host_check_idle_floor_steady,
     cur_host_steady: $cur[0].syphon_sweep.host_check_idle_floor_steady,
     rows: [
       $cur[0].syphon_sweep.rows[] as $r |
       ($base[0].syphon_sweep.rows[] | select(.name == $r.name)) as $b |
       select($r.category == "scene_control") |
       {
         name: $r.name,
         verdict: $r.verdict,
         syph_v: $r.syphon_verdict,
         base_syph: $b.syphon_ratio,
         cur_syph: $r.syphon_ratio,
         pct_change: (if ($b.syphon_ratio // 0) > 0 then (((($r.syphon_ratio - $b.syphon_ratio) /
   $b.syphon_ratio) * 1000) | round / 10) else null end),
         metric: $r.syphon_metric,
         base_host: $b.host_check_ratio,
         cur_host: $r.host_check_ratio,
         host_v: $r.host_check_verdict
       }
     ]
   }'

 ● Read three/scenes/gravity_lattice/out/sheet_controls.png 1 line read

   [Image: Image file at path
   /Users/abossard/Desktop/projects/bossi3dj/three/scenes/gravity_lattice/out/sheet_controls.png
   [image/png] 2000x900]

