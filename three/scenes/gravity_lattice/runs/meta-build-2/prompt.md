Every brief (session brief or Copilot worker brief) goes through this before it is sent. Prepend it to the draft brief and send both to the Copilot worker (`gemini-4-neon`, xhigh, long_context, tools denied); the rewritten prompt it returns is the brief.

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

The reviewer keeps the repo rules (AGENTS.md, ports, one writer per area, no commits by the worker, no Blender, only the shared headless Chrome) in the rewritten brief. Return only the four answers and the rewritten prompt as Markdown.

---

# Worker brief (draft): Gravity Lattice production build, part 2 (review fixes)

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md` and `GLOSSARY.md`. Do not commit, push or touch git state.

## Where things are

- `three/scenes/gravity_lattice/` holds the production scene of the Colossus slot on the three.js kit (commit 361060a0): `control.js` (pure control core), `scene.js`, `geometry.js`, `shaders.js`, `textures.js`, tests in `tests/`, `tools/capture.mjs` (shared headless Chrome, synthetic replay), `tools/check.py`, `README.md`. Brief of part 1: `briefs/build-1.md`; its rules all still hold.
- A blind reviewer judged part 1 against the frozen rubric `review/production-rubric.md`. Verdict: `review/production-r1-verdict.json`. 12 of 20 stills pass; it fails:
  - C5 state range: idle, build and breakdown differ mainly by beam height and slab brightness; drop4 matches breakdown; only drop gains debris.
  - P5 motion and P2 debris: strip frames 4 to 11 are nearly identical (a static debris cloud, no heavy mass falling); debris is small flat saturated periwinkle chips lit unlike the slabs (confetti); 4 s after the drop it has shrunk to specks and the towers look like idle.
  - C4 scale and P4 shot range: cam 3 shrinks the towers to two small dim clusters with ~40 % empty black, and cam 0 and cam 3 are near-duplicate symmetric shots.
  - C7 mix: composited over Planet's aurora the towers ghost; over swarm they dissolve; only over horizon they stay readable.
  - Its single biggest lift: break the repetition of identical grey bevelled boxes with a few very large tower-scale forms and many small far slabs, giving scale and material identity in every camera and letting cam 3 read as a deep abyss. And the beam is a plain line in idle and breakdown.

## Task

Fix every failure without losing what passed (strongest frames: drop_cam2, build_cam2, idle_cam1; true black chasm; cobalt hue near OKLCH 264; scene pass about 1 to 3 ms).

- **Scale hierarchy.** A few colossal megaslabs and structural spines per tower, the instanced slabs as the fine grain on them, and far slabs that fade into the black; every camera shows at least two size scales.
- **State grammar in structure.** Each state is a different arrangement, visible in the greyscale value pass: idle intact and breathing; build pulls whole bands out into long cantilevers and opens voids; breakdown leaves slabs suspended mid-air in a slow drift with the seam dimmed; drop tears bands loose; drop + 4 s shows a rubble field and half-empty bands with slabs climbing back. Driven by the control rows through `control.js` (shear, collapse, datum, glow, key) plus physics, never by state names.
- **Weighty fall.** On a drop, large rigid groups of slabs (not chips) fall ballistically with rotation over 2 to 4 s, hit and break into shards of the same stone and steel, raise dust lit only where the cobalt plane crosses it, and pile up or are pulled back. Debris colour is the material's colour lit by the key and the plane, never a flat saturated tint. The strip must show this motion frame by frame.
- **Cam 3.** A distinct composition: high, looking straight down the chasm into the abyss, the towers filling the frame edges and converging downward to a vanishing point, far slabs fading out; the beam or the fall as focal point.
- **Living seam.** The datum plane is never a plain line: in idle it breathes and scans, in breakdown it flickers dimly or splits.
- **Mix.** Keep the chasm black, but give the towers a silhouette that survives an additive or crossfade mix over a bright, colourful frame: lit edges and key-lit faces bright enough to read; measure tower-region local contrast in the composite over all three Planet concepts.
- Extend `check.py` with the measures you need to prove these (structural delta between every pair of states in the value pass, strip motion energy across all 12 frames, cam 3 tower area and depth, composite contrast over each Planet frame); make the strip span the 4 s after the drop.

## Acceptance test

- Tests pass (`node --test three/scenes/gravity_lattice/tests/*.test.mjs`), new behaviour covered; `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0 (dist is about 15 MB now).
- `node three/scenes/gravity_lattice/tools/capture.mjs` exits 0, webgpu, zero errors; `check.py` exits 0 with all part 1 gates plus the new ones.
- Scene pass GPU ms reported from `window.__kit.post.gpu` (median, p95, first drop, first cut) at the chosen scale.
- You looked at every frame, the strip and the mix sheet and judge each rubric criterion passes; say per criterion why.
- README updated.

## Rules

As part 1: write only inside `three/scenes/gravity_lattice/` (not `concepts/`, not `review/`); kit, contract or host needs go in the final message. Shared headless Chrome only (`python3 tools/chrome_shared.py start`), no own Chrome, no visible window, no `open`. No Blender in any form, no Godot, no Magic, no Syphon, no show ports. No installs, network or git. Shell: `node`, `.venv/bin/python`, `python3`, `jq`, read-only commands. Final message: per failed criterion what you changed, test tail, check table, GPU ms, kit requests, anything not met.
