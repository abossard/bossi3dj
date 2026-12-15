# Show preparation

[Goal](GOAL.md) · [Soundcheck and dependencies](docs/studio.md) · [Project terms](GLOSSARY.md) · [Current decisions](https://github.com/abossard/bossi3dj/issues/33)

## Current production

- [1] [SYNTH-BORG / The inhabited night](docs/synth-borg.md) is live in Blender and Magic. [Show Studio](http://127.0.0.1:8770/#borg) prepared edition `7d295e5d7b95`. The downloaded ZIP passed the file, signature and relocation checks. The BlackHole soundcheck passed.
- [2] The live test used the existing Blender window to preserve its unsaved scene. Test a cold start with **Start Show.app** and the venue audio path on the show Mac before a performance.

## Vertical city, light and motion

[4] The city section governs the whole production. The street is a dark service level below several kilometres of inhabited structures. Every fixed part has a load path. Use the same coordinates for architecture, traffic, cameras, shelter, lighting, interaction surfaces and performance checks.

- [x] 1. Compare Street, Ride and Platform with the mood study. [2] The old scene uses emission for solid surfaces. The 11 stills and 18 crops show flat panels, red streaks and missing contact shadows.
- [x] 2. Generate metal, deck, paving and water maps from a fixed seed. [2] Both runs produced four identical pairs of 1,536 × 1,536 maps.
- [x] 3. Build physically based surfaces with relief, worn paint, wet coats and real reflections. [2] Blender reopened 15 Principled materials. The platform reflects the door and people.
- [x] 4. Light the city with shadowed fixtures, the opening door and moving vehicle lamps. [1] The paired lamps moved 7.01 m with the vehicle. The local signal more than doubled the canopy light.
- [x] 5. Align windows, seams and lamp housings with their light. Put procedural rooms behind the glass with interior mapping. [2] A single window passed three angles lit and unlit. All lit texels lie on glass.
- [x] 6. Make one city section the source of foundations, occupied volumes, flight clearances, sky openings and shelter. [2] The shared survey places roofs over 80.03% of 24,480 street samples. All 66 stops stay clear.
- [ ] 7. Generate distant lights from the actual illuminated paths. Check the entire Approach without a change of street pattern.
- [ ] 8. Connect every fixed structure to the ground. Check the bearings of bridges, platforms, signs and elevated service rings.
- [ ] 9. Build inhabited towers several kilometres high. Join them to load-bearing shafts and preserve the traffic corridors.
- [ ] 10. Cover most streets. Give the dark tunnels visible entrances, ceiling ribs, pillars, concealed lamps and occasional shafts of sky.
- [ ] 11. Shape hulls, glass, rails and architectural edges with curved profiles, selective bevels and shared detail levels.
- [ ] 12. Refine Street, Platform and the vehicles in the new light. Compare interior and exterior exposures.
- [ ] 13. Give the camera and traffic a slower, heavier response. Check each route against the occupied volumes.
- [ ] 14. Steer the Swarm with local Boids. Avoid the new towers and roofs and follow the actual centre.
- [ ] 15. Select subjects by interest and music. Reject blocked views and camera paths through structures. Reframe after settling.
- [ ] 16. Make rain fall in world space. Block it with the shared roof volumes. Wet the exposed surfaces and let protected areas dry.
- [ ] 17. Track focus and add OSC controls for depth of field and tilt-shift centre, width, angle and strength. Preserve the subject across floors.
- [ ] 18. Target zero visible pixel crawl. Measure stationary and moving edges at full resolution through the complete depth range.
- [ ] 19. Reuse the same maps, materials, geometry scale and lens controls in a working Three.js surface study.
- [ ] 20. Compare street, tunnel, platform, high city and orbit in live and higher quality renders. Check the Magic return.
- [ ] 21. Build, move and verify the entire vertical city in the new show. Leave the current edition working in Studio.

[3] Record the evidence for each item in [the production log](docs/synth-borg.md#wet-surfaces-and-camera-weight). Commit and push each completed item separately.

## Work in order

- [x] Design the soundcheck view. Show the picture, selected files, changes since rehearsal, next action and the reason a show can or cannot start.
- [x] Trace a Robot Scene Clip and the two slots in `three_show.magic` from source to Magic. Map the other project families and their limits.
- [x] Compare a local service with a Tauri control app. Decide what the show Mac must run after the preparation window closes.
- [x] Connect the view to the checkout. Use actual files, previews and build commands. Keep work separate from the show in use.
- [x] Prepare a portable show. Check dependencies in a new folder. Keep the previous show if a check fails.
- [x] Run the local workflow. Change one input, compare previews, rebuild, prepare, move and verify. Remove a required file from a test copy and repeat.
- [x] Record the evidence. Leave the application open for review. Specify the independent rehearsal and record which checks still need the show Mac.

## Acceptance

- [1 target] A VJ can prepare a show, move it to another Mac, run it offline with the listed prerequisites, see the expected response to music and recover the previous show.
- [2 target] Keep the build log, file hashes, failure results and screen checks. Distinguish a moving reference from a capture of the selected show.
- [3] Use repository code to explain the workflow. A successful process exit alone cannot prove that Magic can play the show.
- [4] The user approved a local build and live review. Keep the existing Magic controller and show connections.

## Results on 2026-12-14

- [2] The browser built Three Show at a 40% mix, prepared a new folder and checked the saved `SceneMix` value. Removing the Swarm entry file blocked the next attempt. The previous launcher still verified 1,121 files.
- [2] The Magic test used separate OSC ports and Syphon names. After the warm-up check, all 360 frames passed the brightness check. All 71 sample pairs changed. The visual review found both scenes in all 12 samples.
- [2] The Robot Scene test rendered one Clip at 1920×1080. The original movie and the new movie have different hashes. The prepared movie matches the new one. All 84 preview posters passed visual review.
- [2] The release checkout built the island and checked its two textures. The Planet identified a missing external star map there. In the working checkout, all seven Planet maps resolved after a move.
- [1 target] The [independent rehearsal](docs/studio.md#independent-rehearsal) remains open. Only that rehearsal can confirm the second Mac, a live song, the controller, frame timing and recovery by another VJ.
