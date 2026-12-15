# Pane borg-generators: item generator-map

You build the item `generator-map` of `three/scenes/synth_borg/project/TODO.md`.

1. Read `three/scenes/synth_borg/project/BRIEF.md`, then in `TODO.md` the sections "How an item closes", "Limits for builders" and the entry `generator-map`.
2. Read all 39 modules of `blender/scenes/synth_borg/` in full. The code is the source. `docs/synth-borg.md` is a log.
3. Write the one command as `three/scenes/synth_borg/tools/generator_map.py`. It imports each module in plain Python, runs each builder that needs no Blender data, and writes the table of the entry. Raw output goes to `three/scenes/synth_borg/project/generator-map/traces/`.
4. Run it twice. Write `three/scenes/synth_borg/project/generator-map/proof/PROOF.md`.
5. Add the seam to `PROOF.md`: for each kind of data that a renderer needs (geometry batches, stable IDs, lamp runs, far lights, the city section, material recipes, control ranges, simulation events), name the function that makes it today, its array shapes, and what stops it in a build with no Blender. Give file and line for each stop.
6. Send the mail of "Limits for builders". Then wait for mail from the lead.

This item is done when every "Done when" line of the entry has its evidence in `PROOF.md` and every one of the 39 modules has a row.

No Blender and no GPU job in this item.
