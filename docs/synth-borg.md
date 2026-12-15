# SYNTH-BORG / The inhabited night

[4] Rebuild the Synthwave Planet Scene as the first world in a living Star System. One industrial city covers the entire Planet. Preserve the island, the earlier Planet and the last prepared show. Make the new edition selectable in Show Studio.

[4] Each performance is a first encounter. Keep the geography recognisable. Start the living systems from a fresh state and let traffic, stored light and local recovery change the next response. Do not require a second VJ, an audience panel or a repeated show. The central test is whether the pulse beneath the cold surface can be followed by eye.

## The picture to earn

[4] The audience sees the weight of centuries of construction. A line crosses an almost black Planet. The On-Air Camera follows that line down past a broken cloud deck and a freight interchange. Down here a late car is bringing people home. One warm platform answers the music. Light passes from block to block, crosses a district boundary and remains in a handful of windows after the beat has gone. Pull back. The line from orbit is the route we just travelled.

[4] Use the supplied mood folder for composition, mass, weather, traffic depth, colour and the ratio of light to dark. Study the raw images at their original aspect ratios. Keep them local. Create original architecture, vehicles and camera paths. Use the noir scale and precise luminous detail of the references. Keep the machinery dark enough to feel oppressive. Give the audience places to rest their eyes. Make human light scarce enough to matter.

## Sources and constraints

- [3] Start with `blender/scenes/planet_proto/build_planet.py`, `gpu_terrain.py`, `planet_runtime.py`, `blender/scenes/flight_rt.py`, `path_camera.py` and `star_system.py`. The existing GPU terrain sets the old site-light field to zero. Test that the new city survives every change in distance.
- [3] Inspect the actual Blender data, materials, camera matrices, control rows, Magic expressions and Syphon pixels. Use the local originals for the reference study. Use street, transit, industrial and biological patterns to define the construction rules.
- [2] The recorded Magic stream in `docs/port/osc/show__drowning.jsonl.gz` contains 261,523 packets. Read the timestamps and values. Preserve changes, trigger edges and quiet intervals. Use the original recording if available. Label synthetic inputs and silent replays.
- [3] Keep the Planet fixed. Give all views one Star System, a common clock and stable positions. Keep the sky legible at night. Define a world seed and parameters that a second world can reuse. Finish this Planet first.
- [3] Magic interprets music. Use the existing OSC contract, Takeover and On-Air Camera. Keep the live path through Blender and Syphon. Use isolated ports and names for checks. Preserve current artwork, local edits and the user's Magic session.

## Order of work

1. [1 target] Build an observation tool before the city. Follow a pulse and a vehicle across several independent runs. Measure propagation, delay, recovery, local variation and residual light. Retain a short reproducible sample for fault diagnosis only. A show never depends on a recorded timeline.
2. [2 target] Review all supplied references. Compare several original studies using the same camera. Select the strongest skyline, negative space and depth. Record specific reasons to retain or reject each. Give the winning design a history of settlement, power, transport, maintenance, decay and renewal.
3. [1 target] Generate one continuous city from a hierarchy of spherical cells, districts, streets, lots, towers, service layers and inhabited detail. Use shared boundaries and stable IDs. Reserve space for public transport, light wells, heavy industry, water and maintenance. Test the same district in orbit, at the horizon, above the roofs and inside a canyon before growing the full city.
4. [1 target] Make density follow access, generation, age and demand. Use scale-dependent geometry, shared modules, procedural materials, distance culling and filtered far lights. Carry the same landmark and light field across detail levels. Build weather and wet reflections into the space between structures. Protect silhouettes and dark areas.
5. [1 target] Give flying cars, transit and freight vehicles real origins, destinations, headings, capacity and timetables. Choose targets from demand. Route autonomously over connected, directed surface and air lanes. Reserve safe spacing at merges, brake before stops, dock, dwell and choose another job. Close a link during a trip and observe recovery. Track a selected vehicle across detail changes.
6. [1 target] Separate simulation from display. Give sites, buildings, surfaces, lanes, stops, vehicles and effects stable IDs, transforms, parent links, bounds, tags, state and queryable connections. Expose versioned events with simulation time, source, location and payload. Demonstrate an arrival changing a station, a power wave traversing links and an effect subscriber. Reserve attachment and traversal data for climbing and event hooks for future shot cues, impacts, cinematic explosions and particles. These are integration points for later work.
7. [1 target] Simulate stored power, demand, delayed transmission, recovery and decay. Keep essential transport and windows alive in silence. Let bass feed infrastructure, rhythm travel along the routes, and a release reconnect a district. Preserve local memory through the next quiet passage. Test what each wire changes and how much headroom remains at the peak.
8. [1 target] Choreograph a continuous orbit-to-street journey, a vehicle follow, a low architectural view and a return to orbit. Check clearance against actual roof, bridge and street geometry. Preserve direct camera control. The performer must be able to hold a view and return to the musical performance.
9. [1 target] Integrate the edition into the generator, runtime, Magic mapping, controller, build targets, Studio previews, change detection, PREPARE SHOW and launcher. Check a clean build and a relocated bundle. Test a missing input on a copy. Leave prior shows intact. Commit only the changes for this work and publish them to main.
10. [1 target] Rehearse the final package. Inspect the delivered frames at the show resolution. Capture motion, the weakest frames, the camera and traffic traces, frame timing and event logs. Use the same visual criteria for each internal review. Report limitations honestly.

## Acceptance

- [1 target] Geography and positions persist across starts. Routes and light histories diverge. An explicit diagnostic seed reproduces a short sample. The landmark at the end of the approach has the same ID and position as its orbital source.
- [1 target] Vehicles reach named stops and exchange load. A temporary closure produces a valid alternate route or a safe wait. Reject unexplained jumps, wall crossings, permanent deadlock and missing targets. Verify the simulation at different update rates.
- [1 target] Check the rebuilt scene, OSC delivery, camera transitions, collision clearance, temporal stability, control response and actual Syphon output. Compare frame times against the original on the same Mac. Publish performance numbers only when the machine permits a valid measurement.
- [2 target] Review full-resolution crops and moving samples. Reject flat carpets of windows, repeated skylines, visible patch borders, flashing detail, fog walls, clipping, unreadable traffic or a uniform global brightness pulse.
- [1 target] The landmark and the vehicle remain recognisable without labels. A muted sequence still shows a working city. On a quiet input the pulse remains visible in small details. A stronger input travels through connected places and leaves a measurable trace. Check that distant places peak later and that two runs do not produce the same picture. Do not infer an audience response from these measurements.
- [3] Keep review scripts in the repository. Keep raw captures, private references, diagnostics and temporary builds out of Git. A process exit, frame count or artist opinion alone does not establish a pass.

## Production log

- [2] 2026-12-14. Blender is the live renderer. The simulation is independent of Blender. Each start has a new history. The local Blender Lab MCP 1.0.3 server returned the open Blender 5.3.1 scene through the loopback bridge. Preserve the unsaved scene. Do not publish the source photographs.
- [2] Reviewed all 11 mood references. Chose a broken freight drum, a suspended passenger platform, blue rain and isolated warm rooms. The first orbital study looked disconnected. The second connects the copper trunk across the Planet. The atlas passed 2,048 trunk samples. The final material and live camera still need checking.
- [2] The 25-row map, QLC+ files and Magic generator passed validation. The default 144 vehicles reached 4.829 m minimum projected clearance in a 180-second run. The 384-vehicle stress run had two vehicles still on their first trip after 300 seconds. Keep 144 for the show.
- [2] The four vehicle classes and three levels of detail passed mesh checks. The Night Exchange boarding platform clears the transit vehicle. The catalog resolved all links and exposed 6,589 interaction surfaces. The web controls passed a simulated input check.
- [3] Next checkpoint. Assemble the Blender geometry and materials, connect the live runtime, check actual frames and prepare a relocated Studio bundle. The live output and prepared show are unverified at this point.

### Live scene checkpoint

- [2] The Blender Lab MCP server built an independent Blender 5.3.1 scene. The first study produced 255 objects and 419,236 faces. A shader input error hid the city lights. Supplying explicit texture coordinates restored them.
- [2] Live Syphon capture succeeded for all nine held cameras through the private `BORG_TEST` output. UDP 19472 and page 19473 were isolated from the show. Initial frames are in `studio/local/synth-borg/real1.jpg`. The orbit and rider read clearly. The skyline and overhead network need lower haze, more contrast and better focal points. This is an intermediate build.
- [2] `.venv/bin/python -B blender/review/borg_traffic.py --server --count 144` checks all 25 controls, bundle parsing, the visual hooks and the page. The live page must use the running session, not a fixed recording.
- [3] Next checkpoint. Review architectural layers, swarm direction, surface reflections and power propagation. Validate a packed file after reopening. Exercise the Studio workflow and deliver the actual live edition.

### Organic streets and physical traffic

- [4] Keep the live city dark and expose different colours in night windows, reflections and neighbourhoods. The streets must feel as if they grew at different times. Give the rider and the swarm their own weight and momentum.
- [2] The new plan removes 136 streets. All stops remain connected. A smooth, invertible transformation bends the road network, geometry and orbital route around Night Exchange. The controller draws the same projected coordinates. The atlas follows the main artery at all 513 sampled points.
- [2] Empty mass and payload change thrust response, acceleration, braking and lean. The Ride camera follows with separate position, aim, lens and bank dynamics. The default 144 vehicles passed 180 seconds at a minimum projected hull margin of 2.027 m. A 384-vehicle stress run found an overlap, so its clearance remains under investigation.
- [2] The fourth Blender study contains 503,776 faces. The terminal has a bright boarding door, wet platforms and ribbed decks. The district shader changes the palette under a common night sky. The swarm has small moving bodies and lamp pairs.
- [3] Next. Inspect visibility and camera movement on the curved lanes. Test a physical blockage and delayed recovery, then validate the Studio package.

### Reopened city

- [2] The terminal and city have 507,832 faces. Four generated texture files are packed, including the 4096 × 2048 orbital surface. The 18 × 18 field is generated in memory. After loading the saved scene in the current Blender, the camera, 256 objects and registered loader were present. All seven sampled cameras had non-black pictures.
- [2] On the same detour, an empty passenger service docked at 53.5 s and a full one at 64.0 s. Assumptions are 85 kg per person and 1,250 kg per freight unit. After moving freight stop lines, the 384-vehicle stress check passed with 1.206 m minimum projected hull clearance. The standard 144-vehicle run matched at 30, 60 and 120 updates per second.
- [2] Profiling the slow run located the main cost in Blender interface notifications. The live workspace now hides the status bar. Keep the 1920 × 1080 Syphon output and bloom.
- [2] Show Studio staged the reviewed file, generated Magic and signed the launcher. Version `dc46a894174d` verified 22 files. Next check the relocated package and live controls against this version. The final recording must refer to the exact build. No audience review is required.

### First prepared show

- [1] Studio built edition `b3fd75c85fb1`. The browser selected SYNTH-BORG, played the correct rehearsal, opened PREPARE SHOW, created a ZIP and downloaded it. The extracted copy verified from a different path, including its launcher seal. The verified archive remains available as a fallback.
- [2] The live Blender session recorded 1,272 frames. Five capture slots repeated. No frame was black. The private test route received 17,869 packets and emitted 52 arrivals, 57 light waves and 25 route changes. In another live sample, a passenger service reached Night Exchange, with its load changing from 53 to 86 during dwell.
- [3] The preview is separate from the live renderer. Runtime, city geometry, material data, vehicle assets and the Magic project are in the ZIP. Studio checks its recording against the build version and content hashes.
- [2] Review identified a brief direction reversal in the approach, silhouettes too coarse on the orbital limb, an empty platform in the timed preview and a swarm that can disappear against windows. Address these in the next edition.

### Ride and arrival

- [1] Studio downloaded edition `7a2807067de4` and verified its extracted copy in a different folder. The browser exercised 25 controls, selected a vehicle, followed it, sent Signal and Disrupt, and restored the defaults. The test used private ports.
- [2] A second silent 53 s rehearsal received the same 17,869 packets. It showed 72 arrivals, 60 waves and 15 route changes. The Syphon recording has 1,272 frames at 1920 × 1080. At Night Exchange the rider loaded 86 people and departed. The first rehearsal had 52 arrivals and 25 route changes.
- [2] The descent now keeps its direction. The latest motion review still shows square marks on the limb. The swarm can disappear in the sky and sparks can obscure the platform. Inspect the same views after changing the drawing distance, framing and sparks. Check the full range of light colours against the dark structures.

### Rehearsal and inspection

- [3] Run `make test` and `make verify`. Use `.venv/bin/python blender/review/borg_traffic.py --count 144 --seconds 180 --rates 30 60 120`. Repeat with `--catalog` and `--server` separately. The catalog check follows one pulse across the network. Use `--ride --seconds 102` to test 16 camera paths across the same fleet.
- [2] With diagnostic seed 1, the wave reached the first junction at 0.20 s, the fourth at 0.87 s and the eighth at 1.87 s. At 2 s the pulse was 0.0038 and the stored light remained 0.299 above its starting level. The selected car stayed within 0.254 of a half frame from centre through boarding. The maximum camera step was 1.254 m at 30 updates per second.
- [3] With the Blender Lab MCP environment active, run `python -I blender/review/borg_mcp.py build save reopen`. The command checks the scene, camera, registered loader and packed images. It saves a receipt only if the source did not change. Then run `python3 -m studio.build build borg --authoring-only`. With no open Blender, Studio can also build the scene from source.
- [3] Use `.venv/bin/python tools/borg_check.py --capture studio/local/build/borg` for the silent live check. It uses local UDP 19472, HTTP 19473 and `BORG_TEST`. It replays level, bass, beat and shock from the Magic trace with explicit camera and signal cues. The show uses UDP 9201, HTTP 9210 and `CAM_OUT - Blender`.
- [3] Use `node tools/studio_check.mjs borg-live --borg-live` with a private rehearsal active. Use `node tools/studio_check.mjs borg-package --borg` with Studio and a matching rehearsal. The second check creates a show and verifies a copy of the downloaded ZIP in a different folder.
- [3] The scene page provides `/api/state`, `/api/map`, `/api/entities`, `/api/entity?id=vehicle:0000` and `/api/near?x=120&y=-26&h=78&radius=5`. The surface records include orientation, links and parent IDs. `POST /api/effect` takes `kind`, `id` and `strength` for a visual effect. `Fabric.subscribe` supplies the event time, source, location and payload.
- [2] The first capture of edition `d4894110f54b` stalled. The previous recording remained available. Check a new run before preparing the show.

### Colour and visibility

- [2] Edition `d4894110f54b` passed the repeat recording. The 1,272 frames had two repeated capture slots, no black frames and movement in 254 of 254 sampled pairs. The city accepted 17,869 OSC packets without an error. Seed 840891794 produced 73 arrivals, 62 waves, six closure events and 23 route changes.
- [2] A count of pixels with saturation above 80 and value above 55 on a 0 to 255 scale found all 12 hue ranges in all ten camera samples. In the opening view 74.6 percent of pixels had luminance below 12. The copper route, blue edge and small coloured branches remained visible. The earlier square marks disappeared.
- [2] The swarm split against the towers and then narrowed. The samples do not identify individual members after the turn. Smaller sparks kept the doorway clear. The door is still very bright.
- [1] Both browser checks passed. Studio created a ZIP and verified all 22 files in the relocated folder. Check that copy in the existing Blender window before putting the working show on air.

### Live camera and handover

- [1] The downloaded edition `d4894110f54b` ran from its new location on the private ports. The Syphon counter reached 1,934 and the simulation recorded 84 arrivals. This used the existing Blender window to preserve its unsaved scene.
- [2] The browser could show the next camera name above the last Orbit image. Each preview now carries its camera name and frame number. After switching from Orbit, the desktop view showed Night Exchange and both Ride views showed the selected vehicle. An early start also exposed an absent signal count. The test now checks both event causes.
- [2] The two swarm groups have stable amber and green lamps. The latest platform sample had 0.10 percent of pixels above luminance 244. The earlier sample had 1.19 percent. The car and people remained visible during the light pulse.
- [2] Seed 1 exposed an abrupt change where the freight camera crossed a junction. A smooth correction on both axes keeps the camera inside the corridor. Its largest step fell from 7.100 m to 2.431 m over the same 102 s at 30 updates per second.
- [3] Blender can add Python caches to the working copy. Copy the listed files, manifest and app only. Check the entries and the app signature after extracting the new ZIP.
- [2] Seeds 1, 2, 3 and 1979 passed the extended Ride check with 144 vehicles. Across 64 camera paths, each selected vehicle centre stayed within the frame. The maximum step was 2.796 m. This checks the position and the direction of the camera. An intervening object can still hide the vehicle.

### Release d29d140efca5

- [1] The browser built the ZIP, checked the exact asset list and verified the extracted app signature. The relocated controller passed selection, Ride, Signal, Disrupt, frame and phone checks. The public checkout passed the OSC tests, the Magic project check and the camera, catalog and server checks.
- [2] All ten camera samples retained 12 hue ranges. In the 53 s rehearsal all 254 sampled pairs changed. Four capture slots repeated. There were no black frames. The 144 vehicles reached 72 destinations and changed route 23 times. The controller received 17,869 packets with no error. The selected service held 86 people and departed Night Exchange.
- [1] `make test` passed with the new scene in the page contract cases. The test that replaces an open Magic project stayed disabled. The Godot checks reported 430 passes, 22 effects and no errors. Godot logged one leaked object at exit.
- [2] `make verify` passed the Star System and Flight checks. The earlier Path Camera exceeded the top speed limit, 2.818 rad/s against 0.945. The unmodified files from `a649a22a` reproduced that result with `blender/review/verify_paths.py`. SYNTH-BORG runs its own camera. Leave the previous Planet unchanged.
- [2] The verified folder is live in the existing Blender window. The handover used the Blender Lab MCP to protect the unsaved scene. Three captures each from `CAM_OUT - Blender` and `MAGIC_OUT - Magic` showed changing, upright pictures. The Magic window title query did not complete. The project sent 15 control packets. The first BlackHole tone produced no bass response. Check the signal path separately.

### Live sound

- [2] The 56 Hz test reached BlackHole 2ch. The Magic project sent its initial controls and then stayed at zero bass. A temporary version on private ports confirmed that the Magic clock advanced while both input levels remained at zero. The previous track numbering gave the same result.
- [2] A five-band measurement sent through OSC activated the same Magic expressions. The compiled Mac meter repeated that test. The first measurement and the compiled version both drove the bass and beat controls up to 1.0.
- [3] The launcher starts the signed meter with Magic. It selects the BlackHole 2ch device ID, measures two channels in 2,048-sample windows and sends the stronger channel for each of five bands. It saves no audio and never selects a physical input. The Magic project keeps its native inputs. Verify the 23-file show with `.venv/bin/python tools/magic_audio_probe.py --borg` between performances, with no music playing.

### Metered release 7d295e5d7b95

- [1] The browser selected the project, played the matching rehearsal, created a ZIP, downloaded it and verified the 23 files and signatures in a new folder. The relocated Magic project and the compiled meter matched the live copies byte for byte.
- [1] The 56 Hz tone went through BlackHole 2ch, the meter and Magic to the live Blender scene. Bass rose from zero to 1.0 and returned below 0.001. The check counted 2,114 incoming OSC packets, zero errors and 165 new Syphon frames. No physical input or output setting changed.
- [2] The new silent rehearsal used seed 2708070858. It recorded 66 arrivals, 62 waves, 17 reroutes and six closure events. All ten camera samples retained 12 hue ranges. Four of the 1,272 capture slots repeated. All 254 sampled pairs changed. No frame was black.
- [2] Repeated the visual check on the camera, the Magic return, the controllers and the Studio views. The passenger silhouette, open door, car lights and stepped interchange were distinct. The amber and green groups remained visible. No control overlay was present in the output.
- [1] `make test` passed again. The earlier Path Camera limit remains a separate failure in `make verify`. The test did not replace the unsaved Blender file or measure a cold start on another Mac. Use the complete extracted folder at the venue.

### Wet surfaces and camera weight

- [4] Make the live city feel slower and heavier. Use procedural metal, fine relief and wet surfaces. Keep the colours, people and darkness.
- [3] Work first on the Street, Platform and Ride views. Match their scale to the widths of the traffic lanes, the vehicles and the passenger door. Use shared material maps in metres. Keep illumination, surface colour, relief, roughness and water separate. Pack generated maps with the scene.
- [3] Compare with edition `7d295e5d7b95` and with the original mood study. Change the reflection angle while holding the light fixed. Change Rain while holding the camera and the light fixed. Check the camera pace and vehicle response on the same trip. Preserve the OSC addresses and music timing.
- [2 target] In Street, light from the lamps breaks up on rough wet pavement. Pools gather in low places. Reject a painted stripe, a uniform mirror, obvious texture tiles or rain attached to the camera.
- [2 target] In Ride, the roof, paint, bare edges, lamp glass and dirty recesses have different responses to light. The marks stay on the car as it banks. The vehicle remains readable through turns. Reject flat colour, sparkles, plastic highlights and sudden jumps.
- [2 target] In Platform, the door, passengers and reflected lamps remain readable together. Metal, joints and the wet floor are distinct. Reject floating figures, black crush or a white doorway that hides the people.
- [2 target] Preserve the skyline, the dark orbital edge, coloured windows, amber and green groups and the travelling light signal. Check both live outputs and the downloaded package. Record unresolved differences.

### Swarm motion

- [4] Use Boids for the live Swarm. Each member uses neighbours for separation, alignment and cohesion.
- [3] Keep 12 groups of 128. Let streets, closures and light affect route choice. Let each member carry position and velocity between updates. Use velocity to turn and bank the body. Follow the measured centre of the group with the On-Air Camera.
- [1 target] Test the response to a nearby member, an isolated member, a disruption and recovery. Measure spacing, speed, turning, deterministic replay and frame cost. Check the selected group against the moving city.
- [2] In the previous edition, metal and pavement used emission. The baseline pictures show broad red streaks, a flat vehicle roof and very little contact shadow under waiting people. Keep a copy of the edition while changing these views.

### Physical lighting

- [4] Show real shadows, reflections and light cast by moving sources in Blender. Compare screenshots against the mood images for realism. If live output cannot carry the detail, provide a separate high-quality render.
- [2] The previous Blender scene used emission on every material. EEVEE shadows and ray tracing were disabled. The shader could change colour without any light reaching adjacent objects.
- [1 target] Inspect the same physical surface with a light on and off, a moving source at two locations, and shadows and reflections on and off. Compare contact under people, a vehicle reflection and the platform door. Review matched full-resolution crops, the moving Syphon images and the Magic return.

### 2. Generate metal, deck, paving and water maps from a fixed seed

- [2] The command `.venv/bin/python blender/review/borg_frames.py --maps` checked finite data, range, channel variation and two identical runs. The respective hash prefixes were `03a2e201919a`, `dfd7a9fd2571`, `374fdffedfc7` and `9d589b89c8dc`.
- [3] The material maps store surface brightness, roughness and height. The water map stores the bead profile, distance from the nearest impact centre and the time offset of each impact. No photograph enters the maps.

### 3. Build physically based surfaces with relief, worn paint, wet coats and real reflections

- [2] Reopened the generated scene through the Blender Lab MCP. It uses screen space rays, shadows and ambient occlusion. The file has eight packed maps, one generated field and no external images. UV coordinates use local metres so the marks stay on the mesh.
- [2] The `study=shell` comparison rendered three wetness levels at 1,920 × 1,080. The Street view lost the red wash. Individual lamps now reflect in the road. The platform joints break the reflected door. The car roof remains too dark. At maximum Rain the road still looks like a continuous mirror. Refine both in the next two items.

### Rain, lens and image stability

- [4] Judge the output on photorealism. Compare actual images with the supplied mood references. Record the largest remaining differences even when the technical checks pass.
- [1 target] Rain must have world motion and parallax. Near drops cross the frame faster. Roofs screen the rain. Impacts disturb the wet surface. Check no rain, the default and heavy rain from Street, Ride and Platform. Reject a fixed layer of streaks sliding over the image.
- [1 target] Use real camera focus and aperture. Track the passenger door, vehicle or flock as appropriate. Let the VJ adjust the tilt-shift band centre, width, angle and strength through the scene page and OSC. Start with a broad, soft band across the subject. Retain a neutral setting.
- [2 target] Seek zero visible pixel crawl. Compare full-resolution sequences with the camera locked and with a slow pan past window grids, rails, metal edges, beads and distant lights. Measure temporal change away from deliberate motion. Reject a blur that hides fine detail, trails behind moving objects or creates a hard line at the edge of focus. Record any residual artefacts.
- [2 target] Compare the live image with a high-sample render under the same lights. Preserve the live scene and render a separate quality pass if the live path cannot sustain the image.

### Reuse in Three.js

- [4] Make this work useful to Three.js while keeping Blender as the live production target.
- [1 target] Generate the texture data once from the same code and seed. Keep surface colour, material response, dimensions, control ranges and simulation state readable outside Blender. Verify a Three.js study with moving light, wet and dry metal, and the same camera controls. Do not require Blender to run it.
- [2 target] Compare the same material under grazing light. Document where screen reflections, shadows, lens blur and colour mapping differ between renderers. Keep the existing Three Show scenes intact.

### Light and surface alignment

- [4] A window, seam or indicator must have a physical surface that matches its light. Generate the pattern procedurally.
- [1 target] Derive the window glass, recess, sill, frame and emission from the same openings and the same local coordinates. Keep physical detail when a room goes dark. Give strip lights and indicators a housing and lens. Check a facade at a grazing angle with the light on and off. Look for a glow that floats on an unrelated flat surface.

### 4. Light the city with shadowed fixtures, the opening door and moving vehicle lamps

- [1] The `fixtures` check moved a transit car across six simulation steps. The left lamp moved 7.014 m and remained within 0.028 mm of its mount. A signal at the platform increased the canopy light from 1,759 W to 3,960 W in Blender. The reopened scene has 71 lights, including six shadow sources.
- [2] The `relight=lamps` study held composition and wetness fixed. Removing shadows changed 555,965 Street pixels, 171,422 Ride pixels and 278,219 Platform pixels by more than eight code values in at least one channel. Disabling ray tracing changed 798,847, 180,952 and 240,956 respectively. The latter comparison also affects ambient occlusion.

### Director intent

- [4] An arrival, crossing, recovering flock or district lighting up can become the subject. Choose a purpose for the next shot before choosing the camera position. Avoid a cycle of fixed stopping points.
- [3] Score real destinations, moving vehicles, windows, pulse fronts, landmarks and groups from scene state, visibility, elapsed screen time and the incoming Magic controls. Penalise repetition. Keep the VJ's choice of view and rider.
- [1 target] Generate candidate positions and aim points from subject dimensions, orientation and surrounding geometry. Reject blocked or unsafe angles. Approach on a damped trajectory. Once settled, evaluate the composition and gently improve subject position, look room and legibility. Preserve stillness when the framing already works.
- [1 target] Compare the same city with two performance histories. Show why the Director selected a subject, demonstrate a framing improvement and verify that the camera can leave it for a more interesting event without hunting or jumping.

### Window depth

- [4] Make the space behind the glass read as a room from a moving camera.
- [3] Use [Joost van Dongen's interior mapping technique](https://www.proun-game.com/Oogst3D/CODING/InteriorMapping/InteriorMapping.pdf). Trace the view ray into a box behind each opening. Vary room depth, layout, light, blinds and the contents between floors. Keep metal frames, the seal and the water film at the glass plane. Check two oblique directions and a front view.

### Structural continuity and scale

- [4] No unsupported architecture. Bridges, decks, signs and service runs must connect to columns, towers or foundations. The inhabited city rises several kilometres above a dark street level. The street often runs through tunnels. Direct sky is rare there.
- [1 target] Audit attachments, span ends, pier bases and load paths. Cross-check high transit clearance against the actual lanes. Keep vehicles, the Swarm and weather separate from fixed structures. Reject disconnected architectural fragments.
- [2 target] Show the load path in oblique views. Check the road under several roof spans, its transition into a darker tunnel, the layers of occupied structures and the skyline above them. Preserve access to Night Exchange, the climb through the city and the orbital route.

### City section as the source of truth

- [4] This change applies to the entire scene. Build the cross-section first. Check the same area from the service street, an interchange, open flight, a high district and orbit.
- [3] Keep the ground as the height datum and geometry in metres. Derive tunnel and roof openings from the existing access network. Use the same volumes for collision queries, sightlines and weather. Retain stable vehicle, station and landmark IDs.
- [3] Establish the structural order before adding more detail. A street has load-bearing walls and roof ribs. A deck bears on columns or abutments. A vertical service core carries occupied districts. A sky bridge ends on both buildings. A lamp has a bracket or recess. Do not fill reserved transport corridors with unplanned columns.
- [3] Use occlusion to affect both composition and light. A covered street receives local pools of light and some light from its portals. Exposed decks receive weather and directional light. Fog and the lens must separate the layers. Keep a path from the open sky to Night Exchange.
- [1 target] Verify contact and traffic clearance, sample overhead cover, measure the height range and inspect the lower and upper transitions. Repeat the light, weather, camera, Boids, stability and delivery checks against the changed section.

### 5. Align windows, seams and lamp housings with their light. Put procedural rooms behind the glass with interior mapping

- [2] The 2,048 × 2,048 facade map has 1,143,976 glass pixels. All 202,782 lit pixels fall inside that mask. Shelves, desk legs and a display move behind the jambs with the view. The front image measured 27.96 mean luminance with light and 9.66 without it. Dark seams stop at the opening. The lamp divider, rim and fluted lens survive blackout.
- [3] The local UVs locate an opening. The view ray intersects a wall, floor or ceiling, with eight room layouts and variable depth. These are virtual rooms. The lamps use a separate lens projection. Metal and glass share the same physical dimensions across the renderers.
- [2] The light remains similar across several rooms. The unlit glass has weak reflections in the close view. Use `facade=room3` in the MCP review tool and the `--maps` check for this comparison.

### Approach continuity

- [4] Infer the distant light pattern from the physical city. Do not align two independently drawn maps by hand.
- [3] Create one set of curved lamp runs in survey metres. The near meshes and the orbital raster must share each emitting path, colour family and gap. Suppress the separate far-city drawing in this footprint. Preserve position and direction as detail changes.
- [1 target] Sample projected points along the physical runs, including secondary streets. Test the high and low representations against each other. Follow a continuous descent through the transition with frozen inputs. Look for new bright paths, disappearing intersections, clipping and sudden brightness changes.

### 6. Make one city section the source of foundations, occupied volumes, flight clearances, sky openings and shelter

- [2] `.venv/bin/python blender/review/borg_section.py` found 475 cores, 288 higher than 1 km and a maximum height of 3,651.6 m. Both ends of all 159 upper bridge volumes meet their cores. The model reserves 408 street sections. It tests both travel directions and upper and lower lane limits. These are design volumes before construction.
- [1] The catalog and server checks passed on 144 vehicles. The root, district and road records now include vertical bounds. The test server uses temporary ports. The actual tunnel meshes, supporting geometry and upper city are separate construction steps.

### Designed curvature

- [4] Avoid a low-poly appearance. Give the manufactured parts deliberate curvature without increasing live cost everywhere.
- [3] Sweep smooth profiles through the vehicle sections. Round the canopy, pod shoulders, light recesses, rails and important skyline edges. Keep engineered creases, seals and wear visible. Use shared generated meshes and reduce tessellation with projected size. Keep all detail levels on the same dimensions and attachment points.
- [1 target] Measure silhouette continuity, face counts, lamp placement and detail transitions. Inspect grazing highlights across a moving roof, glass, pods and the covered street. Reject faceted curves, inflated flat panels, softened seams and abrupt silhouette changes.

### Small unwanted zoom

- [4] Investigate the camera calculation. A small change of image scale is visible between otherwise smooth moments.
- [3] In the previous live scene `Display.frame` multiplied focal length by `1 - 0.042 * flash`. Traffic arrivals as well as performance cues could cause a zoom. The Ride also altered its lens with energy and a periodic function.
- [2 target] Keep the intended field of view independent of light pulses. Compare focal length, image position and aim while applying pulses at a fixed time. Test continuous path distance and angular change separately. Measure delivery intervals as a separate performance issue.

### 7. Remove the unintended pulse zoom. Test the exact same pose at quiet and peak signal. Check the path for changes in distance, speed, aim and roll

- [1] The `lens` action held the camera pose and applied a signal. Before the change, Platform went from 29 to 27.782 mm. After the change all nine lens pairs were equal. Position and aim held still. The live build also passed the 16-camera Ride check for seed 1.
- [2] A separate live delivery trace saw a 308 ms frame interval on a loaded Mac. This does not explain the repeatable zoom at a frozen pose. Check the continuous camera path and image stability in their own passes.

### Selective power response

- [4] A pulse adds energy to a specific part of the scene. On one occasion amber rooms respond. On another it is a street or a particular vehicle. Keep the rest of the city independent.
- [3] Select a recipient by source, activity, position and recent history. Pass the selection through the existing delayed light network. Give each response a short attack and a physical decay. Expose the selection with its event metadata.
- [1 target] Compare a fixed scene at rest and after one pulse per category. Check the receiving lamps, the unaffected circuits, vehicle identity and the lens. Confirm deterministic diagnostic runs and different live histories.

### Absorbing city air

- [4] Use very slight smog and a low, faint layer of fog close to the ground. Both should make the scene darker. Preserve visibility of the subject and the individual reflections.
- [1 target] Check near and far contrast, luminance, floor height and sky separation in matched views. Drive density through the shared control table. Keep the effect out of orbit. Reject a bright grey veil or a hard layer boundary.
- [3] Complete the numbered list in sequence. A prototype, branch or unchecked image is an input to its item. Count the item only after integration, inspection, verification and a separate push.

### Life between cues

- [4] The numbered items set the minimum. For each one, look for a detail that helps the audience understand the place and its inhabitants. Verify it in context. Keep the order and the individual commits.
- [3] The charged vehicle stores heat after the first flash. Local service ducts vent steam after street demand rises. Dark exhaust belongs to a working stack. Airflow carries rain, steam and smoke together. An observer should be able to locate each source and see its effect fade.

### 8. Send each energy pulse to selected rooms, a street circuit, the Swarm or one vehicle. Keep other lights and all lenses steady. Give the receiving vehicle a delayed afterglow as its drive cools

- [1] `blender/review/borg_traffic.py --pulses --count 144` passed for seeds 1, 1979 and 5803. Amber rooms, cooler rooms, street lamps, one selected vehicle and the Swarm have independent responses. Fifty consecutive selections reached all five categories without immediate repeats. Signals carry the circuit and recipient.
- [2] The `charge` check held the camera at 34.6 mm. The drive response was 0.727 at 0.2 s and 0.068 at 1.65 s. Retained heat increased from 0.102 to 0.188. The red tail lamps and centre strip stayed visible while the towers, road and nearby traffic held their brightness.
- [1] The reopened scene passed the lens and attachment checks. The server, catalog and 77 Blender tests passed.

### 14b. Dark windows

- [4] Every window suggests an interior, including rooms with their lights off. Reserve expensive detail for views where it is visible.
- [3] Keep the opening, sill, reflection and low-cost parallax on dark glass. Use the same coordinates for the detailed room. Keep unlit rooms dark. Avoid per-window objects, lights, geometry or CPU loops for unlit rooms.
- [1 target] Inspect street walls, tall districts, the platform and vehicle glazing at normal and oblique incidence. Compare material operations, texture access, frame cost and the transition between dark and lit interiors. Check stability during a slow pan.

### Swarm inertia

- [4] The older swarm flies too fast for the apparent vehicle scale. Slow its travel and make the response to steering, braking, disturbance and reunion visibly heavy.
- [1 target] Compare the same flight at different masses with equal thrust. Limit the rate of thrust change. Measure delayed acceleration, braking distance, bank and coast after a cue. Keep separation and collision clearance active during the delay. Verify the individual motion and the group shot at normal playback speed.

### 9. Generate distant lights from the actual illuminated paths. Check the entire Approach without a change of street pattern

- [1] The built lamp positions determine the orbital raster and the intermediate glow. The copper crossing uses 18 connected road edges, including a northward diversion around the missing eastbound street. The independent exchange rings and separate street formula were removed. The intermediate distance map retains thin strips until they are wide enough to see as geometry.
- [2] `blender/review/borg_atlas.py` verified every one of the 10,664 samples and a maximum centre offset of 0.77 m in the intermediate map. The `descent=approach1` sequence kept the amber route through the handover near the drum. The tops of a few buildings still form dark edges. Keep checking the skyline after adding the higher districts.

### Planet coverage and free flight

- [4] The user screenshot is a failure case. A city block has a visible bottom edge against a magnified orbital image. The scene must work away from the Director's paths, from close street views to orbit.
- [3] The original local street mesh ends at ±2,016 m. The original building generator continues to a radius of 4,560 m. The bare orbital texture under the outer blocks has about 24.5 m per pixel at the equator. This mismatch needs a continuous substrate and a coherent surface model.
- [1 target] Keep the Planet fixed. Use stable surface coordinates and persistent building identities. Match the major routes and emissive sources across detail levels. Keep foundations below the physical ground after projection. Bound the active geometry and use smooth transitions as the viewer moves.
- [1 target] Test the actual Blender viewpoint as well as the On-Air Camera. Inspect oblique views, straight down, low crossings and distant silhouettes above several unplanned sites on every side of the Planet. Revisit the same area and check for reshuffling, holes, hanging blocks, paper-thin edges and exposed atlas pixels. Repeat after the tall city and street cover are in place.

### Independent discovery flights

- [4] Let a separate session choose the route, examine the city without the Director and report the images. Repeat its flight after each fundamental change. Use a fresh route to test the general case.
- [3] First observe. Separate the symptoms visible in the screenshot from hypotheses about the cause. Examine the city generator, its surface, placement, visibility, coordinate transforms and light budgets as one system. Replace the approach if a continuous city cannot be built from its current representation.
- [1 target] Retain the camera transforms and review evidence in a local folder. Compare the old and new geometry at identical poses. Confirm that improvement also holds at independently selected new poses. Refuse view-specific masks and fixes that only hide a fault from the Director.

### 10. Connect every fixed structure to the ground. Check the bearings of bridges, platforms, signs and elevated service rings

- [2] The shared static batches expose the same geometry to Blender and `blender/review/borg_supports.py`. The first local audit found 22,044 unsupported pieces in 1,535 groups. Every one of the 79,189 final pieces has a contact path to grade in the flat survey. The projection test checks all 48 bridge ends, 168 bridge seams, 75 load-bearing shafts, 144 ring seams, 23 ring posts, four cable mounts, 60 rail posts and 1,488 lamp posts. It found and corrected two tier gaps and one cable offset.
- [2] Twelve oblique images and ten closer images showed the exposed deck braces and cable housings seated. Two close views have obscured bearings. The geometric checks cover those contacts. The new amber indicators locate the bearing collars.
- [2] Blender 5.3.1 exited while evaluating an animation update. A copy of the autosave was preserved and the original three-object Scene was extracted and verified. The generated build ran from a new process. Scene changes now check for active timeline playback and cancel it before removing the generated scene. The crash cause is not established.
- [1] The current scene rebuilt and reopened successfully. All 77 Blender tests, the city section tests and catalog checks passed.

### 10a. Audit the Planet from an independent 24-view camera survey

- [2] A separate Codex session chose 24 unplanned views and flew them in the current Blender. It captured images at 1,440 × 810, then checked the wide views and native crops. The first review failed 18 views, passed four and requested two closer checks. No one relied on the Director's framing.
- [2] At local x = −1,985 m a hard pavement edge crosses the picture. At −2,030 m, 14 m beyond the old boundary, the frame shows only a blue gradient and rain. The outer towers reach 4,560 m. The north polar view had 99% near-black pixels. The south polar image showed radial streaks. The rear crossing exposed enlarged light bands. A repeated pose had zero mean absolute pixel difference. This evidence does not establish a changing random seed or a break in the longitude seam.
- [3] Replace the combination of a square street deck, scattered boxes and an enlarged atlas. Use connected spherical cells and a physical substrate in all directions. The orbital signal is a distant view of the same built environment. Avoid a design tied to one flight path. Re-run `flight=route-before` with a new output suffix and compare via `blender/review/borg_frames.py --flight`. The route, pose list, measurements and stills remain in `studio/local/synth-borg/flight`.

### Sky and distant light

- [4] The other worlds appear too clearly from street level. Distant street lights resemble painted bands.
- [1 target] Use the actual viewing altitude and ray elevation to control the transmission of light from the other worlds. Reduce surface detail and contrast through longer air paths. Preserve their clearer orbital appearance.
- [2 target] Derive the light field from the same guide runs as the actual streets. Separate the light sources from the spill. Break up the response with discrete fixtures, roughness and distance. Keep continuity of path and brightness while descending.

### 10b. Build a continuous inhabited surface with local streets across the Planet

- [1] `borg_coverage.py` tested 15,493 ray directions, both triangulations and 3,720 low flight positions. No rays missed. The 96 m graded apron reduced the worst change in height over two survey metres from 1.059 m to 0.167 m. The global surface is an indexed spherified cube. It keeps the fictional 16 km radius and the local survey.
- [1] `borg_globe.py` reproduced 30,941 district IDs, 2,806 raised terraces, 444,398 faces and 149 spatial batches from the same power distribution that drives the orbital lights. `borg_precinct.py --all` tested 600 addresses, 1,200 shared edges and 284,581 nearby plots. The largest detail patch has 13,860 faces. The live scene reserves 16 slots.
- [2] Repeated all 24 pilot views three times. The first pass filled the blue void but retained a hard material transition. The second pass populated the lower streets. The third pass kept the illuminated routes through the higher views. The repeat at the rear seam had a mean pixel difference of zero. A few tower silhouettes remain prominent in the 7,800 m horizon view. Keep the lower rim in the anti-aliasing check.
- [2] Twelve companion views at 125 m, 1,000 m and 12,500 m showed the other worlds obscured through the low atmosphere. The lamps and rims gradually became legible in space. The original orbit overlay no longer projects across nearby building faces.

### 10c. Follow the free-flight viewport and retain streets across regional detail levels

- [1] The `observer` check moved the Blender perspective viewport between the local district and a remote point. The largest location error was 0.25 mm. Returning restored the same eight patch addresses. Perspective view now publishes the central 16:9 region. The scene follows the actual viewer and stops overriding a locked camera.
- [2] The pilot supplied 21 previously unseen poses. Eighteen passed on the first run. The three failures at heights of 3,665, 5,194 and 6,843 m exposed a missing middle layer. One 7,800 m view from the earlier survey also showed lights with no street edges. The final reruns retained streets in all four views. The low revisit had zero mean pixel difference.
- [1] All 284,582 plots now retain a low-cost middle-distance body. The height error was under 1.35 mm. The route builder found 3,499 beds, 1,258 joins and 273 junctions. The horizon shader now excludes surface radiance if the ray misses the Planet. Native crops show no detached route lights. Long rows remain visible in some middle-distance views.
- [2] Evidence is in `studio/local/synth-borg/flight` under `holdout-first`, `rise-roads` and `rise-fixed`. The numeric checks are `borg_precinct.py --all`, `borg_midrise.py` and `borg_motorway.py` in `blender/review`.

### 11. Build inhabited towers several kilometres high. Join them to load-bearing shafts and preserve the traffic corridors. Reserve actual service stacks for exhaust

- [2] The first city had too many similar points on the skyline. The revised generator varies shoulders, occupied bands and crowns. It places 213 local cores higher than one kilometre. Thirty-two service stacks are seated in upper mechanical floors. The highest crown reaches 3,651.6 m. Taller regional centres follow the same power field outside the local patch.
- [1] `borg_high.py` checked all crossing ends, 256 approach positions and 800 sightlines along the Skyline and Power Grid moves. `borg_supports.py` found a path to grade for all 95,860 local static pieces. The controller lists all 475 towers and 117 upper crossings. Crown, walkway and vent surfaces have stable IDs.
- [2] The final `upper3` captures include the complete crown, clear space above it and overlapping structures at lower elevations. The two skyline samples still favour the same tower. The Director pass will vary the subject.

### 12. Cover most streets. Give the dark tunnels visible entrances, ceiling ribs, pillars, concealed lamps and occasional shafts of sky. Connect steam outlets to the service ducts and drains

- [2] The `covered2` flight includes eight street views, three views from above, two grates and three views looking straight up. The street passes through a ribbed covered section to an actual opening. Shielded light shows the underside seams and service conduits. The two under-roof views rose from 2.25 and 1.84 mean brightness to 10.73 and 14.75. Darkness remains outside the local pools.
- [1] The `cover` Blender action cast the same 9,792 rays in both directions against the evaluated vault mesh. Both sets hit 7,857 times. The flat survey, support check, server and catalog checks passed. The 118 outlets have stable IDs and drainage and heat tags for weather effects. Moving rain still needs the shelter pass.

### 13. Shape hulls, glass, rails and architectural edges with curved profiles, selective bevels and shared detail levels

- [1] `borg_vehicles.py` checked the exact outer dimensions, closed volumes, face orientation, lamp sightlines and component attachment of all four vehicle classes at each detail level. Across six viewpoints the minimum silhouette overlap with the close shape was 90.45% at distance and 96.32% at the middle level. The renderer selects shared meshes by projected size with different entry and exit thresholds.
- [2] The `fleet1` images and native crops show a continuous roof crown, rounded tanks, visible lamp borders, seals and separate wheel arches. The new mounts use lens-face centroids. The reopened Blender library had all 12 meshes. A moving front light stayed within 0.019 mm of its intended location. The taxi vents and dark ground canopy still need better illumination.
- [2] The generated sections use cubic profile interpolation, chamfers and selective smooth normals. The closest transit body has 17,908 triangles. The most distant version uses 948. Rounded station rails and corners passed the support checks.

### City structure and references

- Lucasfilm describes approximately 5,000 levels, with entertainment beneath Uscru. The account does not specify an identical structure at each point on the planet. [Inside Intel](https://www.starwars.com/news/star-wars-inside-intel-coruscant) and [Level 1313](https://www.starwars.com/databank/level-1313)
- Wilson Tang planned a visible change in scale, shape and occupation during the descent. Docks gave the lower city a human scale. [Interview with the ILM concept artist](https://starwarsconceptart.substack.com/p/entering-the-trenches-of-coruscant)
- Image Engine built the public square, station and docks with crowds, signs of work and distinct lighting. [Production study](https://image-engine.com/case-studies/mandalorian-s3/)
- [3] Apply these principles to an original city. Give old structures a second use. A roof can support a neighbourhood. A break in the street can show an older one below. Make arrivals, working machinery and light identify the place. At a distance, verify the same mass and openings before checking the fine detail.
- [3] Compare sections, street elevations and the proportion of occupied land with another inhabited surface above. Compare identical free-flight poses before and after. Keep an independent route in reserve. Count a level only when people or vehicles can arrive and an adjoining surface supports a use.

### Geometry review

- [2] In the supplied `Star-Wars-Coruscant.avif`, a broad stepped landmark spans about three times its visible rise. Slender spires share one base. In `GalaxiesOperaHouse.webp`, unequal halls meet two thick curved streets. A break between them shows a lower city. These are image proportions. They do not give building dimensions.
- [3] Preserve the dark lighting and wet surfaces. Check the skyline with emission off. Reject isolated poles, a uniform closed lid, repeated caps or a gap without an inhabited lower level. Keep the supplied images out of the show files.
- [3] The design review identified three false positives. An empty roof can pass a cover check. A stop can move in the catalog while the vehicle stays at its old lane height. A support can touch in survey metres and miss the warped floor. Check the route to the market, the visible passenger transfer and the actual projected bearings.
- [3] Let one lift serve several occupied streets. Use matching elevations for transfers. Let the rest of the silhouettes change with the earlier structures below. Reserve a freight cut and leave an adjacent route open.

### The upper city is the surface

- Lucasfilm describes a public square around the exposed tip of a mountain. Other mountains lie inside the built city. The same city also has skyscrapers. [Inside Intel](https://www.starwars.com/news/star-wars-inside-intel-coruscant) and [city gallery](https://www.starwars.com/coruscant-history-gallery)
- [2] The reference review used 36 additional tiles including repeated views. The broad skyline in `city-02` and `city-16` has few peaks. In `tang-01` and `tang-04` the same cut shows stepped crowns roughly two to three visible widths above adjoining roofs. In `city-15` several taller shafts share one monumental base. These are projected proportions. [Wilson Tang interview and designs](https://starwarsconceptart.substack.com/p/entering-the-trenches-of-coruscant) and [Lucasfilm images](https://www.starwars.com/news/star-wars-inside-intel-coruscant)
- [4] Preserve that distinction in the original night city. Use the street beside a building to measure the exposed crown. Use the earlier service floor to measure the full depth. A shaft visible in the wall of a cut serves a different purpose from a free-standing tower.
- [3] Check the upper skyline, the transport cut, street access beneath it and a return trip. Verify that the upper district has connected streets and actual work or homes. A surface that closes access to the earlier city fails.

### Performance acceptance

- [4] Last step, after the complete visual release. Preserve the approved visual intent, sharpness, depth, motion, atmosphere and effect response. Do not trade away resolution, sample quality, stereo response or scene density for a benchmark.
- [1 target] Save the unmodified release, exact seed, controls, scene timings, viewport, output size and effect settings. Use fixed shots plus the moving street, tower, swarm, pilot and wet lens studies. Repeat three interleaved runs of the reference and each candidate. Include a cold start, a warm run and a view change. Distinguish the isolated renderer from the full show.
- [2 target] Attribute costs to simulation and Boids, camera and visibility, geometry buffers, material uploads, rendering, shadows, reflections, volume, lens and post effects, Syphon publication and the Magic return. Separate CPU execution, GPU work and waiting. Include resident and transient memory. Report frame intervals at the median and the 95th and 99th percentiles, worst pauses, repeated frames, OSC loss and recovery. Label load and unavailable counters. Only report comparable frame rates when the host permits a trustworthy measurement.
- [1 target] Rank by measured time, frequency and memory pressure. Test a single change before combining improvements. Confirm the same geometry, reactions and cue timing. Compare pixels in matched shots, moving silhouettes and native crops, including near-black detail. Check temporal noise and stability. Reject regressions, explain uncertainty and retain a verified fallback.
- [1 target] Rebuild any changed binaries and assets. Recapture and verify the exact version. Recheck the downloaded folder, signatures, controller, audio path and live images from both apps. Publish the final performance record and verify the commit on main.

### 14. Refine Street, Platform and the vehicles after construction. Break the continuous road sheen, show drainage and cabin depth, vary passenger silhouettes, and check contact shadows and reflections

- [1] The `board` run tracked a complete arrival at 30 samples per second. The queue fell from seven to zero. The minimum centre spacing was 0.659 m. The 11 frames show the door opening and passengers passing behind the jamb. The pillar hides some foot contacts.
- [2] The first two dry Street passes showed a flat brown area. The `detail3` pass uses a fixed aggregate map, transverse cuts, wear, raised drains and low lamps. The same 1,920 × 1,080 views show uneven paving, individual pools and an edge on the lamp housings. Wet highlights at the sill still obscure some detail. The motion check remains open under item 21.
- [2] The vehicle review includes sealed recessed vents and freight clamps. All 48 bridge bearings and 22,913 footings passed after the kerb changes. All 77 Blender tests passed.

### 14a.1. Measure the lack of occupied streets above the freight lanes

- [2] `blender/review/borg_section.py` checked 24,480 positions on 408 routes. There are 213 cores over 1 km. The street has cover at 80.03% of the positions. Only 207 positions have structure above the 163 m freight clearance. All 66 stops are lower.
- [2] The independent `layers-before` flight has nine views from 128 to 2,185 m. The mid and upper views show isolated towers. Two gold crowns and thin spires change the profile. There is no visible street with an active district below it. Keep the next three positions unseen until the repeat.
- [3] The previous checks established structural contact. They missed the lack of elevated places to arrive. Use the same history of construction across the six spherical faces, including the two poles. See [the design references](#city-structure-and-references).

### 14a.2a. Map the settlement history across all six faces

- [2] `borg_section.py` sampled 60,000 regions plus the face boundaries. Open grade, one, two and three potential later streets occur on every face. Both sides of all 1,196 boundary points agree. The same direction produces the same height choices when the observer moves. The surface and motion tests remain separate.

### 14a.2b. Build and verify streets and occupied roofs inside the lower city

- [2] `borg_wards.py` casts radial tests into the actual projected panels. A chord below a curved roof left 62 tiles without direct contact. After deeper tile seats, four outer tiles still missed their bearing. Wider ties now reach the plate and the tile. The 30,798 contact samples found no missed walk end. The minimum insertion was 4.26 m. Adjacent deck surfaces still vary by up to 0.25 m at the survey scale. Check the walking route directly in 14a.2c.
- [2] The new local streets have 888 occupied plots. All 4,076 planted elements and 1,776 entrance arch ends passed. The 77 Blender tests and the full catalog passed. `banks3` and `clay3` show two unequal stepped roofs, an open entrance, a turbine hall, curved homes and a vaulted market. Crossing 9 frames an older street below. The forum approach is still obscured and the street-to-door trip remains to be proved under 14a.2c.
- [2] `borg_sight.py` compares visible street lengths against the Blender mesh. The oblique middle shot showed 307 m of the 270 m level after the second revision, up from 90 m. Two high views contain all four street elevations. Occlusion by moving people, cars and fog is outside this geometry check.
- [2] The first raised streets still leave 115 towers with more than one kilometre exposed. The median exposed rise is 654 m, or 5.92 times the smaller width. The 95th percentile is 18.07 widths. These are failures for the upper city. Continue with 14a.2b1 and 14a.2b2.

### 14a.2b1. Set a planet-wide urban surface and deep transport cuts

- [3] This is a design choice for the night city. The street elevation, the edges of the cuts and the prominence of the crowns use the same unit directions as the Planet. The old ground stays in place. Earlier street levels remain available inside the structure.
- [2] `borg_section.py` checked all six faces at 60,000 sample positions. All 1,196 shared edge and corner positions agree on all three values as well as the earlier development history. These figures describe the design field. Measure the actual mesh separately.

### 14a.2b2. Build the skyline from inhabited terrain above the old city

- [2] `borg_section.py` and `borg_high.py` measured 579 ordinary clusters and 232 taller crowns. The 95th percentile of exposed rise fell from 18.07 to 3.17 widths. The highest roof is 3,541 m above the old service floor. Its adjoining street is at 2,574 m. The largest exposed rise is 967 m.
- [2] Each shared edge uses four matching segments. The median gradient is 7.2%, with a maximum of 10.7%. The minimum seating of the 4,518 upper contacts is 0.73 m. The first curved galleries left 15 gaps at fittings. Dividing the deck in depth closed those gaps. All 5,327 gallery feet now overlap the surface by at least 9.9 cm. The support test found paths to the ground for 331,008 parts.
- [1] Blender reopened the model. The live entity page returned all 811 upper sites and 832 gallery landings. `grade:4,1` reports the summit, its four surrounding streets and the actual rise of the crown. The camera test sampled 256 positions on the descent and 1,200 on the three district views. The upper camera paths cleared 64 blocked samples. The live output then exposed a near wall at Night Exchange. The original path met this wall in 157 of 481 positions. The new path follows the market forecourt. All three paths passed the repeat checks.
- [2] The `skycity4` and `claysky2` images show the lower city through the cut, unequal street fronts, shorter roof clusters and one dominant peak. The independent repeat found six clear improvements and three dark, inconclusive junctions. The summit is cropped in the first test pose. The upper street at the edge of the last gallery still has a long blank wall. Repeat the blind flight after the outer surface is joined.
- [2] `roofprobe2` isolated the broad white strip on the deck at the trench. Removing moonlight or specular reflection eliminated it. Switching signs and local lamps off had little effect. The final surface keeps reflections close to the eye and raises roughness on high, distant, horizontal roofs. In matched 1,440 × 810 views the counts of bright 10 × 10 areas dropped from 69 to 5, 109 to 32 and 169 to zero. The remaining ridge reflections are mainly on iron and brass.
- [2] The corrected Syphon frames show the amber route and blue platforms again. A service support still hides part of the tower in six of the nine samples. Check the view again with the real lift and its landing in place.
- [1] The shared checkout was missing the unrelated Robot v1 manifest. The isolated run used the tracked project, staged city files, local fixture movies and local Godot models. `make test` passed. One Python test was skipped. All 430 Godot tests and 22 feature checks passed. Godot reported one object on exit.

### 14a.2c. Connect Night Exchange to working lifts and a recessed market

- [1] The Exchange waits for an actual transit arrival with passengers getting off. Under seed 19, vehicle `vehicle:0137` discharged 42 passengers. The first tracked traveller left this train. The two paths separate around an open well. The traveller entered the recessed hall, returned in the other lift and stopped at the concourse kiosk. All eight events arrived in order. The catalog exposes the passenger, each lift, the landings and the current trip. The controller includes transfer events.
- [2] The initial path met both handrails near the market and a bench near the kiosk. Moving the inner rails and routing around the bench removed the contacts. A 76 m slab gave a 49 mm gap under the shoes. Shorter panels reduced the worst gap to 5.31 mm. The `passage2` replay tested 3,464 positions along the path. All static walk samples had ground and no body obstruction. Cabin and passenger positions agreed in every sampled lift view.
- [2] At 60 samples per second the peak walk speed was 1.56 m/s. Each lift travelled 194.25 m with peak speed 11.56 m/s and peak acceleration 1.13 m/s². The three traffic settings changed arrival time while preserving the passenger's speed. The complete trip took 346 seconds. The passenger remains small in two of the 26 views.
- [2] The camera study compared 19 paths against the actual meshes. The first choice by overall score let foreground shafts divide the view. The upper west arc held more of the tower in frame. Its tenth-percentile visible share rose from 32.3% to 63.1%. The boarding platform rose from 7.8% to 31.7%. The lower street remained visible across nine repeat views. The corner arc offers a useful second angle when a lift arrives.
- [1] The candidate passed the controller, route, support, project and headless scene checks. All 336,333 static pieces have a load path. The upper clip limit now follows the height of the built skyline, so the camera can approach a service landing high above the original floor.
- [2] `forum1` passed the ray test and failed visually. The projecting roof hid a dark port. `forum2` added the ribbed crown, a cantilevered arrival floor and a recessed entrance. The wash overpowered the door. `forum3` moved the final approach past the post and reduced the wash. All 193 target rays reached the forum. The camera crossed no structure. At the final position, only 0.11% of the pixels exceeded 244. The landing still shows coarse mottling.
- [1] The revised boarding check included the alighting passenger. The smallest centre spacing was 0.661 m. Seven passengers boarded after the door cleared. The camera captures show an empty entrance at the end of the sequence.

### 14a.2d. Join the whole urban Planet and derive orbital light from built districts

- [2] The outer generator places the upper streets on the same elevation field as the local city. `borg_upper.py` measures the exposed surface outside Night Exchange at 87.525% of the whole sphere. The cube faces agree at 1,196 shared positions. There are 20,565 large upper buildings outside the local survey. The median exposed rise is 1.87 times the smaller width.
- [2] Checking only the endpoints missed three broken edges where a transport cut met the survey boundary. The corrected contour keeps those cuts distinct. A connected walk around the inner boundary supplies 576 edges. The actual outer mesh supplies 257. All 833 joining triangles face outwards. Their projected area is 9.982 km². The surface and underside form a closed solid. Neighbouring plots set the shape of the 815 foundations and their aprons.
- [2] `borg_lower_links.py` found a self-intersection and crossed rails between two otherwise grounded roads. The route planner checks whole road widths, rounds the turns and rejects conflicts. All 548,577 same-level span pairs passed. Minimum width is 19 m, maximum slope 3.64% and the kerb joints have no measured gap. All 86 shore bearings and 66 piers passed. A separate 797 m route reaches the 1,092 m terrace.
- [2] Tall districts once lost close detail because the viewer calculated distance to the old ground. The viewer now uses the occupied plot bounds. The 600-region check includes both poles, six face transitions, a close rooftop, a distant skyline and a return to a known location. A mid-distance mesh stays visible until the replacement is ready. The viewer uploads at most one patch per live update.
- [2] The independent camera route exposed bare banks at both ends of the scale. The upper survey now places 11,046 occupied banks and 20,207 additional buildings on usable partial plots. The older terraces include 54,949 arcades with separate uses and 67,888 rib assemblies. These counts cover the generated planet. Only nearby detailed meshes load at once.
- [2] The first orbital atmosphere intersected the old ground, with peak blue intensity 50 to 150 m below grade. The atmosphere now follows the upper surface. The first full light map overexposed the centre. The revised map uses projected fixture and facade areas. The available power and the size of each district limit its brightness.
- [1] After the rebuild, the blue peak sits 2.25–2.35 km above the original floor. The five-way exposure study used the same cameras. Limiting the local mean at 0.018 cut the largest brightness change across adjacent 500 m bands from 37.49 to 5.01 in the final orbit. A larger limit retained the disc. A lower one obscured the western districts.
- [2] The last six hemisphere pairs showed one atmosphere and distinct districts. The central disc, extra blue arc and repeating rainbow colours were gone. The exact canyon revisit had zero mean absolute error. The earlier crossed kerbs are absent at the original coordinates. Some broad grey roofs, repeated rows, dark upper pavements and deep shadow at the south cut remain. The upper descent still needs a moving check and an unobstructed stack view.
- [1] The full candidate passed `make test` and all 22 feature checks with tracked project files and the local media fixtures. The Orbital, Street and landing studies are Blender renders. Check the live feed separately.

### 14a.2. Record the integrated city surface and the remaining flight review

- [2] The change covers the six faces of the Planet. The upper street sits on earlier quarters, with cuts to old service streets. The inhabited shell reaches the two poles and the far side. The survey still shows the scale of the old world through the open cuts. The support, camera, light and clearance measurements are in 14a.2a–d.
- [1] The running Blender scene reported an active camera, live output and 144 vehicles after the complete rebuild. This checks the runtime. Approval for the physical venue and the final performance measurement are separate.
