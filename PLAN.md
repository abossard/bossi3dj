# Show preparation

[Goal](GOAL.md) · [Soundcheck and dependencies](docs/studio.md) · [Project terms](GLOSSARY.md) · [Current decisions](https://github.com/abossard/bossi3dj/issues/33)

## Current production

- [1] [SYNTH-BORG / The inhabited night](docs/synth-borg.md) is live in Blender and Magic. [Show Studio](http://127.0.0.1:8770/#borg) prepared edition `7d295e5d7b95`. The downloaded ZIP passed the file, signature and relocation checks. The BlackHole soundcheck passed.
- [2] The live test used the existing Blender window to preserve its unsaved scene. Test a cold start with **Start Show.app** and the venue audio path on the show Mac before a performance.

## Vertical city, light and motion

[4] The entire Planet must hold together under free flight, at any scale. Its visible surface is the upper city. Most of its depth comes from earlier cities beneath that surface. The city section governs the whole production. The street is a dark service level below several kilometres of inhabited structures. Every fixed part has a load path. Use the same coordinates for architecture, traffic, cameras, shelter, lighting, interaction surfaces and performance checks.

- [x] 1. Compare Street, Ride and Platform with the mood study. [2] The old scene uses emission for solid surfaces. The 11 stills and 18 crops show flat panels, red streaks and missing contact shadows.
- [x] 2. Generate metal, deck, paving and water maps from a fixed seed. [2] Both runs produced four identical pairs of 1,536 × 1,536 maps.
- [x] 3. Build physically based surfaces with relief, worn paint, wet coats and real reflections. [2] Blender reopened 15 Principled materials. The platform reflects the door and people.
- [x] 4. Light the city with shadowed fixtures, the opening door and moving vehicle lamps. [1] The paired lamps moved 7.01 m with the vehicle. The local signal more than doubled the canopy light.
- [x] 5. Align windows, seams and lamp housings with their light. Put procedural rooms behind the glass with interior mapping. [2] A single window passed three angles lit and unlit. All lit texels lie on glass.
- [x] 6. Make one city section the source of foundations, occupied volumes, flight clearances, sky openings and shelter. [2] The shared survey places roofs over 80.03% of 24,480 street samples. All 66 stops stay clear.
- [x] 7. Remove the unintended pulse zoom. Test the exact same pose at quiet and peak signal. Check the path for changes in distance, speed, aim and roll. [1] A full pulse changed the focal length by 4.2% before the fix and 0% in all nine rebuilt views.
- [x] 8. Send each energy pulse to selected rooms, a street circuit, the Swarm or one vehicle. Keep other lights and all lenses steady. Give the receiving vehicle a delayed afterglow as its drive cools. [1] Five isolated circuits and three seeds passed. The single car retained its red afterglow without brightening its neighbours.
- [x] 9. Generate distant lights from the actual illuminated paths. Check the entire Approach without a change of street pattern. [1] All 344 runs registered at 10,664 points. The 30-view descent retained the same amber bend.
- [x] 10. Connect every fixed structure to the ground. Check the bearings of bridges, platforms, signs and elevated service rings. [2] 79,189 static pieces have survey contact. All 48 bridge ends and 75 shaft paths passed projected checks.
- [x] 10a. Ask an independent Codex session to fly off the planned paths. Keep its camera coordinates, screenshots and diagnoses. Use the evidence to decide whether to replace the underlying generation model. [2] The independent 24-view survey exposed missing detail on the rear, at both poles and beyond the local pavement. Replace the outer-city generator.
- [x] 10b. Build one continuous inhabited Planet at every bearing and distance. Derive far light, mid-distance massing, close blocks, windows and a physical floor from stable world coordinates outside Night Exchange. Attenuate companion planets through the local air. Break up distant street glow into individual lamps, pools and dark gaps. [2] All 196,608 ground edges pair. Both poles, the former deck boundary and the seam are now physically covered.
- [x] 10c. Make detail follow the actual viewer during free flight. Test unplanned routes across district edges, tile seams, the far side, both poles, altitude changes and return visits. Reject exposed low-resolution map pixels and floating structures. Repeat the independent survey on a route withheld from development. [1] The perspective viewport revisited the same patches. Both climbs and the four failed poses passed the repeat checks.
- [x] 11. Build inhabited towers several kilometres high. Join them to load-bearing shafts and preserve the traffic corridors. Reserve actual service stacks for exhaust. [1] All 475 cores and 117 upper crossings passed. The live catalog resolves 32 exhaust outlets.
- [x] 12. Cover most streets. Give the dark tunnels visible entrances, ceiling ribs, pillars, concealed lamps and occasional shafts of sky. Connect steam outlets to the service ducts and drains. [1] Roof geometry blocked 7,857 of 9,792 test rays from each side. All 118 grates have attachments.
- [x] 13. Shape hulls, glass, rails and architectural edges with curved profiles, selective bevels and shared detail levels. [1] All 12 shapes fit the simulation. The moving lamp-mount error was under 0.02 mm.
- [x] 14. Refine Street, Platform and the vehicles after construction. Break the continuous road sheen, show drainage and cabin depth, vary passenger silhouettes, and check contact shadows and reflections. [1] Seven passengers entered the cabin at up to 1.68 m/s. The dry, damp and wet views show separate pools, joints, lamp recesses and a lit step.
- [x] 14a.1. Measure the existing city in section. Compare independent free flights with the research on occupied levels, district identity and views through the city. [2] All 2,162 local plots have a base height of zero. The highest stop is at 143 m. Only 0.85% of street samples have cover above freight traffic.
- [x] 14a.2. Build occupied levels across the whole Planet. Generate every district from the same history of construction. Let later streets rest on older roofs. Derive distinct workplaces, homes, landings, open shafts, shelter and lighting from the same coordinates. Check the far side, poles, seams and local city. [1] The local and outer cities share the upper street field. The reloaded scene includes the whole surface and 43 routes between them. See 14a.2a–d.
  - [x] 14a.2a. Sample the same history on all six faces. Use the supplied mood study to define the roof, street and silhouette checks. [2] All 1,196 shared boundary points agree on history, use and layer count.
  - [x] 14a.2b. Replace isolated local plots with continuous inhabited banks. Join roofs by streets, build unequal civic halls, preserve open cuts and test the bearings after projection. [2] All 1,744 lower sites connect. All 3,422 ends and 17,952 roof tiles have support. The first two trials failed at the street edge.
  - [x] 14a.2b1. Use the built city as the surface of the Planet. Set street height and the course of deep transport cuts in shared world coordinates. Measure tower height above the occupied roof next to it. Distinguish the depth of the city from the height of a building. [2] The shared field gives the upper city a height of 1.75 to 2.74 km. Cuts occupy 11.64% to 13.87% of the samples per face.
  - [x] 14a.2b2. Build continuous upper districts on older walls, with actual support, inhabited openings and routes into the lower city. Grow short clusters, stepped roofs and rare landmark spires from that local surface. Verify mass, height above adjoining roofs and uninterrupted passages in the built mesh. [1] All 811 sites connect across 1,374 shared street edges. Median exposed rise is 179 m. No tower has a kilometre of shaft above the adjoining street.
  - [x] 14a.2c. Connect actual arrivals to the elevated streets and the market. Check the transfer in both directions and keep another cut open to the sky. Verify a continuous path through the market entrance, a visible lower street and a clear approach to the larger forum. Check tower visibility against actual supports along the approach. [1] The tracked passenger entered the hall and returned to the kiosk. All 3,464 route samples and 193 forum sight lines passed.
  - [x] 14a.2d. Build the same occupied levels outside Night Exchange. Join the local and global streets at surveyed landings. Check the detail transitions, far side, poles and seams. [1] All 833 boundary edges match. The 43 approaches have 86 bearings and 19 m clear width. Both poles, the rear hemisphere and the repeat canyon passed the mesh and image checks.
- [ ] 14a.3. Verify the descent and return. Follow arrivals to the new levels. Compare matched frames and unseen positions. Check grounding, route clearances, shelter and the view into the older city. Check near clipping at upper street height, clearances around the lifts and the view at a deep junction. Check the early rust and cyan pattern on descent. Keep a recognisable junction in view when the camera enters the cut. Verify the first exhaust outlet from an angle with a clear sight line.
- [ ] 14b. Give every window interior depth. Use a cheap view-dependent recess for dark and distant panes, full mapped rooms only where useful. Check grazing angles, transitions and per-frame cost.
- [ ] 15. Make flight and tracking slower and heavier. Interpolate continuous motion between simulation updates. Check lens and subject scale, velocity, acceleration, aim and roll across turns, arrivals, stops and camera settling. Separate the immediate light response from delayed thrust. Compare loaded and empty braking distance, reaction delay and turn rate.
- [ ] 16. Use local Boids with separation, alignment, cohesion, persistent velocity and bounded acceleration. Verify avoidance, a two-colour split, recovery, replay and tracking the actual centre. Slow the swarm substantially. Give each craft mass, thrust lag, drag, bank inertia and a long settling response. Measure speed, stopping distance and time to split and rejoin.
- [ ] 17. Use interest, recent coverage, music, traffic and light to choose subjects and stopping points. Keep manual views. Reject obstructed angles. Improve composition gradually after settling. Include the active passenger transfer, occupied galleries, deep cuts and unusual silhouettes. Test the framing against actual foreground structures.
- [ ] 18. Make rain fall in world space with wind, parallax, splash rings and light response. Block it with the same roofs that cast shadows. Keep sheltered areas drier.
- [ ] 19. Add slight light-absorbing city smog and a thinner low fog layer at street level. Check atmosphere off, default and heavy in identical views. Release steam from street grates after local surges. Let working stacks trail dark smoke with the wind. Keep the subject clear.
- [ ] 20. Track focus and add OSC controls for autofocus, focus, aperture and tilt-shift centre, width, angle and strength. Use a subtle default and allow a neutral lens. Check the scene page and Magic.
- [ ] 21. Improve anti-aliasing. Target zero visible pixel crawl. Compare locked shots and slow pans at full resolution. Check moving highlights, glass, windows, rails, distant lights, blur steps and trails. Inspect the fixed dark platform mark seen at the lower left of the wide boarding view.
- [ ] 22. Prove Three.js reuse with the same maps, values, scale and lens controls. Review body reflections, wetness, shadow contact, canopy, lens quality and live controls in a working study.
- [ ] 23. Compare Street, tunnel, Platform, Ride, Swarm, high city and orbit with the original mood shots. Capture Blender and Magic. Measure timing separately. Produce an additional high-quality rendered sequence if live fidelity or speed falls short.
- [ ] 24. Build, relocate and verify the show ZIP, app signatures, Magic project, assets and BlackHole meter. Repeat audio, controller, OSC, Boids, traffic, geometry and visual checks. Keep Studio, Blender and Magic live in TUIOS. Verify main and leave the previous package intact.
- [ ] 25. Profile the complete prepared show. Rank the largest CPU, GPU, memory and frame-time costs. Remove measured bottlenecks without reducing fidelity. Repeat the image, motion, audio and package checks on every accepted change. See [the performance acceptance criteria](docs/synth-borg.md#performance-acceptance).
  - [ ] Record the unchanged release, hardware, load, seed, cue stream, frame sizes, compositor and per-view timing.
  - [ ] Separate simulation, scene updates, geometry changes, draw, effects, Syphon and Magic. Profile cold start, transitions and sustained playback.
  - [ ] Rank the costs by measured time and memory. Compare the strongest candidates individually on fixed workloads.
  - [ ] Check native-resolution crops, moving footage, pixel differences, frame intervals and control response against the reference. Revert losses in visual quality.
  - [ ] Document the measured gains, costs and remaining limits. Rebuild, relocate and check the optimized deliverable, then verify the push.

[4] Each item is a minimum. Reconsider the overall approach when the evidence warrants it. Fix causes in the generator. Compare the new result with its predecessor on the same routes and on new routes chosen independently. Work in numerical order. Ask what would make this moment feel inhabited. Add a detail with a physical or human cause. Keep it only if the comparison improves. Check the result under the same controls before starting the next item.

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
