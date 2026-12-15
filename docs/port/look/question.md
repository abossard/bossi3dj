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

Motion is part of the look. The user (2026-12-02): "I'm not a fan of how the robot is animated at all, veryunnatural". Re-rendering the current motion is not the goal; the motion source and method are a separate choice (#33 open question 7), proposed after the motion audit (`docs/port/robot-motion-audit.md`).

- Motion references: real fight choreography (boxing and MMA footage, the stunt-team fights of "Real Steel"), mocap-driven game fighters ("Tekken 8", "Street Fighter 6"), heavy film robots ("Pacific Rim" for the giant's weight, "Ex Machina" Ava for the Android's precision).
- Motion rubric (frozen with the look):
  - Weight transfer: the hips lead, the centre of mass moves over the support foot before a strike.
  - Foot contact: planted feet don't slide (target under 1 cm per planted frame in world space).
  - Anticipation and follow-through: a wind-up before each strike, overshoot and settle after.
  - Arcs: hands and head move on arcs, not straight lines or linear interpolation.
  - Idle: breathing and small weight shifts, never a frozen pose or a visible loop seam.
  - Contact timing: the hit frame equals the closest approach of fist to target; the target reacts on that frame or the next.
  - Seams: no pose or velocity jump where clips blend or cut.

## Colossus Scene

- **A. Scale through atmosphere** (recommended): monochrome haze, deep aerial perspective, low sun, the Wanderer tiny against the Colossus, true blacks. References: the desert scale shots of "Dune" (2021), the opening of "Prometheus" (Iceland).
- B. Neon dusk matched to the Planet, so the show reads as one world. References: the Planet baseline sheet.
- C. Keep parked; port only Planet and Robot.
