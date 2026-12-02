# Rubric, Gravity Lattice production (frozen 2026-12-02)

The picked concept for the Colossus slot of a live VJ show: two monumental towers of instanced basalt and steel slabs seen from far below, a true black chasm, one thin cobalt light plane; slabs shear at a build, break loose and fall at a drop, then re-stack. Another scene (space, colourful) is mixed with it live. Judge as a film or game art director signing off a production shot, not as a QA tester.

Frames: 20 stills, 1920x1080, named `<state>_cam<n>.png` (states idle, build, drop, drop4 = 4 s after the drop, breakdown; cams 0 worm's-eye up the chasm, 1 low three-quarter along a tower, 2 close on the light plane and slab edges, 3 high looking down into the abyss). Sheets of 480 px tiles: `sheet_beauty` (the 20 stills), `sheet_value` (same in greyscale before bloom and grade), `sheet_planet_mix` (composites over the other scene), `sheet_strip` (12 frames 0.25 s apart across a drop).

| id | Criterion | Pass when | Judge on |
|---|---|---|---|
| C1 | Silhouette | The main form reads as one clear shape at tile size. | sheets |
| C2 | Black floor | Empty space is true black, no grey or milky haze; at least ~25 % near black. | stills |
| C3 | Value hierarchy | Three distinct values and one focal point the eye lands on first. | stills |
| C4 | Scale | The towers read as hundreds of metres tall: perspective, small elements or falloff prove it. | stills |
| C5 | State range | Idle, build, drop, drop4 and breakdown differ in structure (slab positions, voids, debris, light plane), not only brightness; drop the most intense. | `sheet_beauty`, `sheet_value` |
| C6 | Finish | Deliberate art-directed frame: no default grey materials, no placeholder boxes, no aliasing stairs or sparkle on edges, no banding, no NaN or black blocks. | stills |
| C7 | Mix contrast | Narrow palette (neutrals plus one cobalt-indigo), macro rectilinear forms, vertical; stays readable composited with a bright colourful scene. | stills, `sheet_planet_mix` |
| P1 | Material identity | Slabs read as a real material (stone or steel: wear, strata, bevels, specular breakup that catches the light), not uniform grey. | stills |
| P2 | Debris | Falling and fallen slabs and shards are the same material and light as the towers and read as heavy masses in motion, not flat cubes. | drop and drop4 stills, `sheet_strip` |
| P3 | Focal character | Something the eye follows beyond the architecture (the light plane behaves like a living seam, a pulse, a wave); visible in most frames. | stills, `sheet_strip` |
| P4 | Shot range | The 4 cameras give 4 distinct, well-composed shots that each hold the scale and the focal point. | `sheet_beauty` |
| P5 | Motion | The strip shows continuous, weighty motion across the drop: no pops, no frozen frames, no flicker. | `sheet_strip` |

In `notes`: the 3 strongest and 3 weakest frames with one line each, and the single change that would lift the whole scene most.
