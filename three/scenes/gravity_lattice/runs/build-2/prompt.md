# Worker brief: Gravity Lattice production build, part 2 (review fixes)

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md`, `GLOSSARY.md`, and `three/scenes/gravity_lattice/briefs/build-1.md` (all part 1 rules still hold). Do not commit, push, or touch git state.

## 1. Diagnose from raw material before editing

Do not rely on summaries alone. Inspect these primary sources first (read-only outside `three/scenes/gravity_lattice/`):

1. **Verdict and rubric:** read `review/production-rubric.md` in full and query `review/production-r1-verdict.json` with `jq` to list every failing shot, score, and note (C4, C5, C7, P2, P4, P5), plus the passing strengths of `drop_cam2`, `build_cam2`, and `idle_cam1`.
2. **Round 1 pixels and Planet targets:** inspect the Round 1 stills, motion strip, and mix sheet, plus the three raw Planet concept PNGs (`aurora`, `swarm`, `horizon`) and the exact compositing equations in `tools/check.py` / `tools/capture.mjs`. Measure luminance histograms, edge density, chasm black floor, and post-tonemap OKLCH hue (sRGB -> linear -> OKLab -> OKLCH) of Round 1 frames and Planet backgrounds.
3. **Control signals and kit pipeline:** inspect `osc/contract.json`, `osc/CONTROLS.md`, the exact synthetic replay curves in `tools/capture.mjs`, `three/scenes/gravity_lattice/{control,scene,geometry,shaders,textures}.js`, and `three/kit/` (tone mapping, bloom, camera rig, `window.__kit.post.gpu`).

Fix every Round 1 failure without regressing what passed (`drop_cam2`, `build_cam2`, `idle_cam1`, true-black chasm, post-tonemap cobalt near OKLCH hue 264, scene pass GPU time about 1 to 3 ms).

## 2. Pure control and kinematic core (`control.js`)

Follow Grokking Simplicity: keep all state evolution in deterministic functions of (state, controls, dt) in `control.js`, with zero Three.js or clock side effects and zero state-name branching; the state object is pre-allocated and updated in place (zero per-frame allocations, as in part 1).

- **Orthogonal control axes:** map the OSC control rows (`shear`, `collapse`, `datum`, `glow`, `key`) to distinct geometric and optical behaviors so states differ in silhouette and structure, not only exposure or beam height.
- **Stateful structural kinematics:** model hysteresis, fracture yield thresholds, staggered ballistic calving, impact shatter timers, dust excitation, and slow re-assembly inside `control.js`:
  - `idle`: intact towers with subtle architectural breathing.
  - `build`: whole structural bands slide out into long cantilevers and open deep voids.
  - `breakdown`: slabs hang suspended mid-air in slow drift while the datum seam dims, flickers, or splits.
  - `drop`: outer cantilevers and large rigid multi-slab clusters shear loose in staggered waves.
  - `drop + 4 s`: visible rubble field and half-empty tower bands with slabs climbing slowly back, never collapsing back to `idle` or `breakdown`.
- **Parametrized tests:** test `control.js` with `node --test` over the exact `capture.mjs` control trajectories. Assert distinct geometric arrangement metrics across all five states, continuous downward ballistic motion and slow rotation over 0 to 4 s, impact-triggered shard and dust activation, and non-idle recovery state at +4 s.

## 3. Architecture, materials, physics, camera, and optics

Implement inside `three/scenes/gravity_lattice/{geometry,textures,shaders,scene}.js` using pre-allocated, fixed-capacity `InstancedMesh` pools and pre-frame-0 WebGPU pipeline warmup so `first drop` and `first cut` incur no draw-call or shader-compile hitch.

- **Scale hierarchy (70/20/10 massing):** break identical grey-box repetition with colossal tower-scale megaslabs and vertical structural spines, cantilevered mid-scale floor bands, dense instanced fine-grain slabs mounted on them, and distant silhouette pylons that fade into pure black. Every camera must show at least two distinct size scales.
- **Value-first PBR contrast and mix survival (C7):** separate dark matte stone/basalt faces (high roughness, broad tonal shading) from dark machined steel spines and chamfered bevels (low roughness, metallic specular catchlights) with strong directional key-to-shadow contrast (>= 4:1 on megaslabs). Keep the chasm strictly true black (`luminance ~ 0`) for clean additive mixing, while bright specular bevels survive additive over `aurora` and large tonal architectural blocks cut through `swarm` particle clutter in 50/50 crossfade. Verify post-tonemap cobalt bounce and seam highlights stay anchored near OKLCH hue 264 (never drifting periwinkle).
- **Weighty ballistic fall and shared lighting (P2, P5):** on a drop, tear large rigid slab clusters loose with architectural mass (slow angular tumble, roughly 0.3 to 1.2 rad/s, falling over 2 to 4 s). On impact, break clusters into angular stone and steel shards that pile up or re-ascend, and raise dust lit strictly where the cobalt datum plane intersects it. Falling clusters and shards must rotate real world normals through the exact same PBR key-light and datum-plane lighting shader as intact slabs, never flat saturated chips.
- **Living datum seam:** replace any plain line with a modulated interference/scan sheet that breathes and scans in `idle` and dims, flickers, or splits in `breakdown`. Share one analytical datum-intersection lighting chunk across megaslabs, spines, cantilevers, falling clusters, shards, and dust so the plane optically carves every surface it crosses.
- **Cam 3 abyss shot (C4, P4):** compose Cam 3 high above the chasm looking straight down into the abyss with a distinct lens/perspective from Cam 0. Towers must grip the left and right frame edges and converge downward to a vanishing point, with far lower slabs fading into true black and the datum seam or falling mass anchoring the focal center.

## 4. Non-gameable verification (`tools/capture.mjs`, `tools/check.py`)

- Update `tools/capture.mjs` so the motion strip captures 12 evenly spaced frames spanning the full 4 s after the drop.
- Extend `tools/check.py` to keep all part 1 gates and enforce these pixel-space gates:
  - **Luminance-normalized structural delta:** pairwise structural difference (normalized luminance + Sobel edge/SSIM distance) across all 10 state pairs per camera so brightness shifts alone cannot pass.
  - **12-frame 4 s strip motion:** frame-to-frame motion flux, active vertical centroid trajectory, and rolling motion energy across frames 0 to 11, failing any static plateau on frames 4 to 11.
  - **Debris shading and hue coherence:** post-tonemap OKLCH hue and chroma check on moving drop pixels confirming lit stone/steel + OKLCH 264 bounce with no periwinkle outlier cluster.
  - **Cam 3 geometry and shot range:** left/right frame-edge tower occupancy, true-black central chasm floor, depth luminance falloff, and structural dissimilarity (1 - SSIM) against Cam 0.
  - **Composite mix survival:** pixel-exact additive and 50/50 crossfade composites over all three Planet frames (`aurora`, `swarm`, `horizon`), checking tower-region local Weber contrast, Sobel edge correlation against the isolated Gravity Lattice tower mask, and additive chasm black-floor lift.
- Visually inspect every captured still, the greyscale value pass, the 12-frame 4 s strip, and the mix sheet against every criterion in `review/production-rubric.md`.

## 5. Acceptance test

- `node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes with new kinematic and control invariants covered.
- `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
- `node three/scenes/gravity_lattice/tools/capture.mjs` exits 0 on WebGPU with zero console or WebGPU validation errors.
- `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` exits 0 with all part 1 gates and all new gates passing.
- `window.__kit.post.gpu` reports scene pass GPU ms (median, p95, first drop, first cut) at the chosen render scale, at most about 4 ms (indicative on a loaded machine).
- Every rubric criterion in `review/production-rubric.md` is verified visually with a per-criterion justification.
- `three/scenes/gravity_lattice/README.md` is updated.

## 6. Rules

- **One writer per area:** edit only inside `three/scenes/gravity_lattice/` (never `concepts/`, `review/`, `three/kit/`, or `osc/`). Put any kit, contract, or host needs in the final message.
- **Browser and apps:** use only shared headless Chrome (`python3 tools/chrome_shared.py start`). Never start your own Chrome, open a visible window, or run `open`. Never touch Blender, Godot, Magic, Syphon, or show ports (udp 9201, 9202, 9200, 6454; pages 9210, 9211, 8765).
- **Environment:** no package installs, no network access, no git mutations. Use `node`, `.venv/bin/python`, `python3`, `jq` (never `grep` or `sed` on JSON), and read-only commands.
- **Final message:** report per failed criterion what changed, test output tail, `check.py` table, GPU ms (`median`, `p95`, `first drop`, `first cut`), visual rubric assessment per criterion, any kit/contract/host requests, and anything not met.

