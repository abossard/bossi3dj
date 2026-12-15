# Rules of wave 1 (the items that waited for kit-scene)

Five panes work at the same time in this checkout. These rules hold for each of them, with the brief of the pane.

## Owners of the scene files

| Pane | Item | Writes (owner) |
|---|---|---|
| `borg-coverage` | `geometry-coverage` | `form.js`, `stream.js`, `package.js`, `worker.js` |
| `borg-scale` | `planet-scale` | `frame.js`; the kit change of its "Needs" line in `three/kit/runtime/` |
| `borg-far` | `far-lights` | `look.js`, new `far.js` |
| `borg-air` | `atmosphere` | `scene.js`, new `air.js` |
| `borg-prices` | `effect-prices` | new `prices.js` |

- Each pane also writes its own `tools/<item>_*`, `tests/<item>*.test.mjs` and `project/<item>/`.
- A pane that needs a hook in a file of another owner adds only an import and one call, with an exact replace. It reads the file again just before the edit, never writes the whole file, and names the lines in its proof. Any other change in a file of another owner: mail the lead first.
- `shaping.js`, `index.html`, `build.py`, `study.js`, `surface.js`, `review.mjs`: no owner in this wave. Mail the lead before a change.
- `sim/` and the accepted tools are read only. `blender/` is read only.

## Package, GPU, numbers

- Package folder: `project/city-package/artifacts/package/`. It holds the stage 1c package (far image B, `project/approach/proof/STAGE1C.md`). The older package is `project/city-package/artifacts/package-v1/`.
- A frame or a timing comes from `tools/borg_page.mjs` (it takes the GPU lock) or from `python3 tools/gpu_lock.py run --owner <pane> -- <command>`. Test ports and test Syphon names only. No Blender.
- Each number has its trace file. A frame time over the budget, or a missing budget, is a warning in the proof section `Warnings`, not a blocker. Report `load_1m` with each timing.
- A limit that "the first review round freezes": measure the noise floor, propose the limit with it in the proof.

## Look items

- The look target is `project/moodboard/direction-2.md` (39 target pictures, axes: hyperreal 69, thick haze 62, deep black 60, busy traffic 80 of 100). The first look and its faults: `project/first-look-round1.md`, rubric `project/rubric-first-look.md`.
- The mood folder and the city references stay on this machine; the judge and the reviewer see only frames of this project and statistics.
- The rule of cause 5 (`approach/proof/STAGE1C.md`, last section) holds for every light: exposure and tone mapping once, on the summed linear light; the far lights replace the geometry light by a weight, they do not add to it.

## Mail

- `tuios send-agent-message -s session-1 -w borg-lead 'PROOF READY <item>'` when `PROOF.md` is ready. A question to the lead: `tuios send-agent-message -s session-1 -w borg-lead '<item>: <question>'`.
- At 30 % context, or about 300k tokens: `project/<item>/proof/HANDOVER.md`, then mail `HANDOVER <item>`.
