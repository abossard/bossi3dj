# Look targets for the tool move (Gate 0 d)

Baseline sheets (current look, built by `sh tools/port_look_sheets.sh`): `planet-baseline.jpg` (12 frames, Blender), `colossus-baseline.jpg` (8 frames, Godot, parked as "too ugly"), `robot-baseline.jpg` (4 Magic grabs of the live test, "very underwhelming"). External references are named, not copied (their images are not ours to commit).

The user's bar (2026-12-02): "its ok that this work can be much better than the previous work, don't keep quality and visuali fidelity and production values low". So the old frames are the floor of the blind A/B ("what we leave behind"), and the target comes from high-end film, game and motion-design references. The look picked here becomes the frozen rubric of the blind A/B. No scene is rebuilt before its look is agreed.

## Synthwave Planet

- **A. High-end synthwave, same world** (recommended): keep the agreed decisions (land-only hue, haze by height, path camera, NASA moon) and lift production values: HDR with real bloom and tone mapping, volumetric haze, detailed terrain and water. References: Beeple's synthwave loops, the "Far Cry 3: Blood Dragon" palette, "Tron: Legacy" light design. Must beat the baseline sheet in the blind A/B.
- B. Same as A but closer to the old frames: lower risk, smaller step up.

## Robot Scene (Android fight)

- **A. Cinematic haze and rim light** (recommended): one hard key, coloured rim lights, volumetric dust, dark floor with reflections, the opponent's scale read through haze. References: "Real Steel" arena fights, the orange haze of "Blade Runner 2049" (Las Vegas).
- B. Chrome studio realism: PBR chrome and carbon, studio HDRI, mirror floor. References: Boston Dynamics Atlas videos, Daft Punk helmet shoots.
- C. Graphic neon: outline shading, flat neon fills, X-Ray as a full stylistic layer. References: "Tron: Legacy".

## Colossus Scene

- **A. Scale through atmosphere** (recommended): monochrome haze, deep aerial perspective, low sun, the Wanderer tiny against the Colossus, true blacks. References: the desert scale shots of "Dune" (2021), the opening of "Prometheus" (Iceland).
- B. Neon dusk matched to the Planet, so the show reads as one world. References: the Planet baseline sheet.
- C. Keep parked; port only Planet and Robot.
