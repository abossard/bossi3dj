Every brief (session brief or Copilot worker brief) goes through this before it is sent. Prepend it to the draft brief and send both to the Copilot worker (`gemini-4-neon`, xhigh, long_context, tools denied); the rewritten prompt it returns is the brief.

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

The reviewer keeps the repo rules (AGENTS.md, ports, one writer per area, no commits by the worker) in the rewritten brief, and the shared machine rules: every GPU-heavy command (vork render, WebGPU capture in the shared Chrome, three-host benchmark, Magic test) runs as `python3 tools/gpu_lock.py run --owner <name> -- <command>`, one at a time on the machine; no window takes focus; one shared three-host and one shared Chrome; no Blender.

Return only the four answers and the rewritten prompt as Markdown.

---

# Worker brief (draft): Gravity Lattice, four weak control rows

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md`, `three/kit/API.md`, `three/scenes/gravity_lattice/README.md`. Do not commit, push or touch git state.

## Defect

The kit's conformance run on the shared three-host (`docs/port/kit-conformance-gravity_lattice.json`, `syphon_sweep.rows`) sweeps each control and measures the Syphon pixel change against the idle noise floor. 16 of 20 scene rows read `effect` (ratio 2.2 to 50). Four read `no_effect`: `bass` 1.43, `beat` 1.40, `hue` 1.12, `glow` 1.77 (host check ratios 1.14, 1.68, 2.05, 1.18). Done for this scene means every row moves pixels measurably and visibly, as an instrument a VJ can play.

What each row must do on screen (also put this in the README and the contract sentence request):
- `glow` (Datum Glow, Magic sends beat plus loudness above average): the datum plane and every surface it lights get clearly brighter and the strands thicker; 0 leaves a faint seam, 1 a blazing seam with strong cobalt bounce on the walls.
- `beat`: a fast pulse travels along the datum plane and flashes the lit slab edges on each beat (attack under 30 ms, decay about 150 to 250 ms); no full-frame flash.
- `bass`: low-frequency weight: the towers' slabs shudder (small, fast offsets in the vertical axis, larger near the seam), dust lifts in the beam, the seam thickens.
- `hue`: turns the cobalt only inside OKLCH hue 245 to 285 (the Planet slot keeps 230 to 290 clear for us) and shifts the key light from cold steel to warm sodium-grey; the stone stays low-chroma.
Keep the music meaning in Magic: the scene shapes the response (attack, decay, curve), it does not detect beats.

## Acceptance test

- Tests updated and passing (`node --test three/scenes/gravity_lattice/tests/*.test.mjs`): each of the four rows changes the control core's outputs monotonically over 0..1, with the stated attack and decay.
- `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
- `python3 tools/gpu_lock.py run --owner scene-colossus -- python3 three/tests/kit_conformance.py --scene three/scenes/gravity_lattice` exits 0 and all 20 scene rows read `effect`, with bass, beat, hue and glow at a Syphon ratio of 3 or more; the other rows do not drop below their current ratio by more than 20 %.
- `python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture.mjs` exits 0 and `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` exits 0 (all gates, including the cam 3 glow-edge gate and the hue gate, which must allow 245 to 285).
- You looked at the 20 stills and sheets and say what changed; strobe and beat never flash full-frame white.
- Scene pass GPU ms from the capture.

## Rules

Write only `three/scenes/gravity_lattice/` (not `concepts/`, `review/`, `out-r2/`). Contract sentence changes go in the final message as a request to the kit. Every capture or conformance run under `tools/gpu_lock.py run --owner scene-colossus`, one at a time. Shared headless Chrome and the shared three-host only (`python3 tools/three_host.py`, never launch your own), no window, no `open`. No Blender, Godot, Magic, show ports or show Syphon names. No installs, network or git. Shell: `node`, `.venv/bin/python`, `python3`, `jq`, read-only commands.
