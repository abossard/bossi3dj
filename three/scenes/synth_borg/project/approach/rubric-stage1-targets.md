# Approach, stage 1: what the targets show and the scene frames lack

Frozen on 2026-12-15 before the look. It is not the bar of an item. It feeds the list of lacks in `proof/STAGE1.md`.

Pictures (480 px tiles):
- Targets, marked by the user on the mood board (`moodboard/direction-1.md`): `target-mood-09` (orbit), `target-mood-03`, `target-mood-04`, `target-film-01`, `target-film-04`, `target-coruscant-01`, `target-blender-c` (high flight).
- Scene frames of the first look (development page, 2026-12-15 22:17): `scene-orbit` (19 km), `scene-high` (3750 m).

For each target, answer each line with what is in the picture, in one short sentence. Give numbers where you can count or estimate them (for example "lights fill about 40 % of the lit area").

| Line | Question |
|---|---|
| points | Are there point lights? How dense, how many colours (name them), what spacing (grid, clusters, lines along streets)? |
| lines | Do lights form lines (streets, traffic) or networks? |
| limb | Is there a planet limb or horizon? Is it clean, bright, soft? |
| air | Is there atmosphere: haze, fog, glow over the city, a blue or orange sky band? Where? |
| glow | Do lights bloom or glow? Is there light on the buildings from below or from the windows? |
| dark | Share of near-black area (estimate), and where the dark is. |
| forms | Which forms read from this height: towers, blocks, streets, canyons? |

For each scene frame, answer the same lines, then list for each target what the frame lacks against it, the largest lack first, each in one sentence that names a line of this table.

Answer as JSON: `{"targets": {"<name>": {"points": "...", ...}}, "frames": {"<name>": {"points": "...", ..., "lacks": {"<target>": ["...", "..."]}}}}`.
