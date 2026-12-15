# Pane borg-references: item references

You build the item `references` of `three/scenes/synth_borg/project/TODO.md`.

1. Read `three/scenes/synth_borg/project/BRIEF.md`, then in `TODO.md` the sections "How an item closes", "Limits for builders" and the entry `references`.
2. Take stock of the two local sources: the mood folder `/Users/abossard/Downloads/mood` (11 files, read only) and `studio/local/synth-borg/city-references` (the `.pic` files are pictures; the `.html` and `.list` files carry their sources).
3. Collect real night photographs for the four height bands: orbit, high flight, roof height, street. Five or more for each band, from sources with a clear licence (for orbit: NASA's astronaut photography of cities at night). Record for each the source URL, the licence and the camera data that the source gives. Save them under `three/scenes/synth_borg/project/references/artifacts/`, one new folder for each download source.
4. Write the index as `three/scenes/synth_borg/project/references/proof/INDEX.md`: one row for each file of all three sources, with source, licence, height band and camera data where known.
5. Write the one command as `three/scenes/synth_borg/tools/reference_stats.py`. For each band it prints:
   - the share of near-black pixels (luminance under 12 of 255, as `tools/pixel_check.py` does)
   - the luminance spread (percentiles 50, 90, 99, 99.9)
   - the spacing of lights (distance between bright blobs, in pixels and as a share of the frame width)
   - the colour of lights (hue histogram of the bright pixels)
   It reads every picture format in the sources (`.jpeg`, `.jpg`, `.webp`, `.avif`, `.pic`).
6. Run it twice. Raw output goes to `three/scenes/synth_borg/project/references/traces/`. Write `three/scenes/synth_borg/project/references/proof/PROOF.md`.
7. Send the mail of "Limits for builders". Then wait for mail from the lead.

This item is done when every "Done when" line of the entry has its evidence in `PROOF.md` and every file of the three sources has a row in the index.

No Blender and no GPU job in this item.
