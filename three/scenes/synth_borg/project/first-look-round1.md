# First look, round 1 (2026-12-15, 22:50)

Judge: `shot-reviewer`. Rubric: `rubric-first-look.md`. Frames: `kit-scene/artifacts/dev/{orbit,high,roof,street}.png` of 22:17 and 22:18 (development page, not the Syphon output). Numbers: `tools/pixel_check.py`.

| Frame | Overall (1 to 5) | Mood (1 to 5) | Failed lines | Mean luminance | Near-black share |
|---|---|---|---|---|---|
| `street` | 3 | 2 | whole, lights, detail | 15.0 | 55 % |
| `high` | 2 | 2 | whole, city, lights, repetition, depth | 18.5 | 30 % |
| `orbit` | 2 | 1 | whole, city, lights, repetition, depth | 7.8 | 84 % |
| `roof` | 1 | 1 | whole, city, lights, depth, detail | 29.1 | 40 % |

Worst faults, in the judge's words:

- All frames: crushed to near-black with one navy hue; no frame has the coloured light mix of the target look.
- `orbit`: no point lights at all. Ragged, spiky limb (x 1500-1520, y 560-600; x 400-450, y 290-600) and black cut-outs on the lit lower area (x 600-1250, y 700-1050). The same small box scatter covers the upper half.
- `high`: reads as an alien hull, not as buildings and streets. About 15 tiny light dots in the frame. A gap at the centre (x 880-1010, y 380-600) shows differently lit geometry; a form at the right (x 1480-1920, y 480-620) ends in the air. Mirrored forms at x 540-720, y 400-650.
- `roof`: one flat, untextured blue face fills about 60 % of the frame; pure black polygons at the left (x 0-880, y 220-900) and the right (x 1250-1920). No lights.
- `street`: reads as a street (road, kerbs, overpass, tower). Lights are few and one cold white-cyan colour. Pure black areas upper left, upper right and under the decks. Road is a flat mottled noise texture; kerbs have stair-step edges (x 0-220, y 800-880).

Not decided by this look: whether a black area is unlit geometry or missing geometry. A count of drawn triangles for each patch, or a frame with a flat ambient light, can decide it.
