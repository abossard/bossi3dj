# Round 1 verdict (shot-reviewer, rubric `../concepts-rubric.md`, frozen)

Ranking: horizon, aurora, swarm.

| Concept | Verdict | Failed items | Item scores 1..8 | Top fixes |
|---|---|---|---|---|
| horizon | pass | none | 5 4 4 4 4 4 4 5 | a faint far depth plane (dust or lensed stars); calm to build should change structure (tilt, jet), not only scale; sharp 2-3 px stars may twinkle in motion |
| aurora | fail | 1, 2, 7 | 3 3 3 4 4 3 3 4 | rim-light ridges and separate ridge, lake and sky in value; crush the landscape to near black so the curtain is the one peak; a structural drop (camera push, corona) |
| swarm | fail | 3, 5 | 3 4 2 4 3 4 3 3 | states are the same ringed planet scaled and brightened; no visible particles at full size; rings fill the lower half at drop |

Viewer sees:
- horizon: a tilted glowing disc of gas swirling around a black hole, warm orange, electric blue at the extreme, in a star field.
- aurora: a green aurora curtain over dark mountains and a still lake mirroring it, pink and blue at the extreme.
- swarm: a dark planet with city lights and broad glowing rings, growing larger and brighter, amber at the extreme.

Mix with Colossus' Gravity Lattice (`../../tools/mix.py`, `*-mix-{calm,drop}.png`): every concept reads as a different picture. Saturated pixels within 20° of Lattice's dominant hue: horizon 0 to 0.2 %, aurora 24 to 43 %, swarm 71 to 99.7 %. Additive clip: horizon 0.8 to 3.3 %, aurora under 0.7 %, swarm 0.2 to 1.2 %.

Numbers (`../../tools/sheet.py`, own recapture, bit-identical to the workers' frames): zero console errors, WebGPU, clip 0 in every state, black floor horizon 65 to 84 %, aurora 52 to 63 %, swarm 70 to 84 %. Indicative GPU ms per frame on a loaded machine: horizon 4.6 to 5.5, aurora 5.8 to 6.5, swarm 3.5.
