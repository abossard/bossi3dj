# Proof: specimen

State: `main` at 112f85df. The three frames are 1920 x 1080 frames of the Blender show from `studio/local/borg/` (`camera-0.jpg`, `camera-3.jpg`, `camera-6.jpg`), saved as PNG in `artifacts/` with no other change.

Round 2: `frame-c.png` is replaced by the unchanged `camera-6.jpg`, both runs are new, and every number below is written by a script from `traces/run-1.json`.

## Command

    .venv/bin/python three/scenes/synth_borg/tools/pixel_check.py three/scenes/synth_borg/project/specimen/artifacts/frame-a.png three/scenes/synth_borg/project/specimen/artifacts/frame-b.png three/scenes/synth_borg/project/specimen/artifacts/frame-c.png

## Done when

| Line | Evidence |
|---|---|
| One command prints mean luminance, near-black share and pair differences | the command above, output in `traces/run-1.json` |
| Every number in this file equals the output of the command | the two tables below |
| Each frame shows the city, with no black or stale picture and no repeated block pattern | `artifacts/frame-a.png`, `frame-b.png`, `frame-c.png`; mean luminance 15.875 to 45.946; pair differences 41.791 and 33.267 |
| Two runs print the same numbers | `traces/run-1.json` and `traces/run-2.json` are equal by `cmp` |

## Numbers

| Frame | Mean luminance | Near-black share |
|---|---|---|
| frame-a | 15.875 | 0.7468 |
| frame-b | 45.946 | 0.0285 |
| frame-c | 26.151 | 0.2245 |

| Pair | Mean difference |
|---|---|
| frame-a, frame-b | 41.791 |
| frame-b, frame-c | 33.267 |
