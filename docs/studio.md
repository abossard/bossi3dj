# Show preparation

Run `make studio` at the project root. Open [Show Studio](http://127.0.0.1:8770/). Leave the terminal open during preparation. Use **Island** for a first check when the checkout has no Three Show sources or external star maps.

## Prepare one show

1. Select a project and an edition. Use **Project map** to locate its sources. A missing project remains visible.
2. Check the picture label. A reference can come from a previous rehearsal. **Render previews** takes new pictures from the selected scene build. **Watch Magic recording** plays the last isolated test mix.
3. Select **Build project**. After a change, select **Rebuild project**. The working copy is in `studio/local/build/`. **Changes** lists changed inputs and differences between the generated Magic graph and the saved project.
4. Select **PREPARE SHOW**, check the listed requirements, then select **Create folder**. The studio checks the copy before it appears in **Show folders**.
5. Select **Reveal** and copy the complete folder to the show Mac. Keep the last rehearsed folder. Open **Start Show.app** in the new folder. It checks the files and asks before it opens the project in Magic. Close an existing Magic project yourself after saving any edits.
6. Rehearse on the show Mac. Select **Log rehearsal** for that exact folder only after the checks below pass. This records your confirmation. It does not measure the venue equipment.

If preparation fails, open **Activity** for the first error. Restore missing inputs at the indicated paths and check the files again. Rebuild a damaged working copy. If a copied show fails verification, recopy it or use the previous verified folder.

### SYNTH-BORG

- [1] Select [SYNTH-BORG](http://127.0.0.1:8770/#borg). **Build project** creates a working copy with a Blender scene, the Magic project and the controller. **Record preview** records a silent rehearsal on private ports. Use **Rerender preview** after a rebuild. Leave the GPU free for these steps.
- [1] Select **PREPARE SHOW**, then **Create folder**. Keep the complete folder or download its ZIP. Verify the copy with `python3 -m studio.build verify "/path/to/extracted/folder"`.
- [3] On the show Mac, install Blender 5.3, Magic Music Visuals, the Python Syphon dependencies and BlackHole 2ch. Start with Blender and Godot closed. **Start Show.app** checks the files. Save any current Magic project before you open `synth_borg.magic`.
- [3] **Start Show.app** starts the BlackHole meter after Magic opens. If macOS requests audio access, the meter uses only the virtual device named BlackHole 2ch. It stores no audio. The meter closes when Magic exits. Route the player to BlackHole 2ch. Keep the sound system on your usual monitor path.
- [2] The meter sends five values to Magic on UDP 11111. The addresses start with `/borg/input/` and end with `Sub`, `Low`, `Mid`, `HiMid` or `Air`. Magic uses the stronger of its own reading and the meter for each frequency band. The meter sends no scene commands.
- [2] With Blender on air, select **Open live controller** or go to [the scene page](http://127.0.0.1:9210/). Select a vehicle, then **Follow**. Use **S** for Signal, **D** for Disrupt, **F** for full screen and **0** to let the Director choose the next view.
- [2] For free flight, switch the Blender viewport to Perspective. The live camera follows the viewport. A locked camera also takes the operator's pose. Return to Camera view and release the camera lock to give the Director control again. The controller identifies a manual view as **Free flight**.
- [3] The camera numbers are 1 Orbit, 2 Approach, 3 Night Exchange, 4 Ride, 5 Street, 6 Platform, 7 Swarm, 8 Skyline and 9 Power grid. Use Height for Approach. Ride follows the selected passenger service, car or freight vehicle.
- [3] Magic sends the [OSC controls](../osc/CONTROLS.md) to local UDP 9201. Blender sends the picture to `CAM_OUT - Blender`. The recorded preview is separate. A new live run starts with a new seed.
- [3] Read [the production plan and verification log](synth-borg.md) for the test procedure, interaction data and results.

### Live visuals

- [1] Open [The Crossing](http://127.0.0.1:8770/films/?scene=crossing&live=1). Change scenes without stopping the music. Full screen shows the picture alone.
- [1] **Audio input** requests browser permission. Choose a microphone, mixer or virtual audio device. Check the Level, Bass and Beat meters. Studio does not send the input back to the speakers. **Stop** releases the input.
- [1] **Open track** plays a local audio file. Use the audio controls to pause or seek. Studio analyses the sound on the device. Leaving Live stops playback.
- [1] **Magic OSC** receives controls on UDP `127.0.0.1:19377`. If Magic is already running the Studio soundcheck, the meters follow its synthetic signal. For live music, save your work in Magic and open [Studio input.magic](http://127.0.0.1:8770/films/Studio-input.magic). Route your player to BlackHole 2ch. The Magic window shows an input meter. Use the browser for the picture. Stop the receiver before you run **Record test mix**. Both use the same test port.
- [2] Moving **Build** takes manual control. Select **Follow build** to return control to the input. Press **Drop** for an immediate release. Kicks produce short accents. A full Drop opens the wings or releases the particles.
- [3] The browser feeds five frequency bands into the analysis equations from `magic/synthwave_magic.py`. Sampling and smoothing can differ from Magic. The scenes receive controls only. To use Magic's own analysis, select **Magic OSC**.

#### The Crossing

- [1] **Auto flight** starts a round trip. Turn it off to wait at the next landing. Press **Launch** or send a Drop to start the flight. During flight, **Pulse** disturbs the orbital dust. It does not restart the flight.
- [1] Select **Escort** for a wide view of the bird. Select **Chase** to follow it toward the next world. **Worlds** shows both planets. **Detail** follows the solar wheel. The last six cameras look at the Swarm while the flight continues. In full screen, keys 1 to 9 select the first nine views. Space fires the current cue.
- [1] For Swarm alone, open [Rings](http://127.0.0.1:8770/films/?scene=kepler&live=1). Drag across the rings to pull debris toward the pointer. Release to send a wave through the dust. Try **Eclipse** for the crescent, **Skim** for a low pass or **Polar** for the gaps in the rings.
- [1] [All four live](http://127.0.0.1:8770/films/?scene=all&live=1) sends the same music controls to Armillary, Magnetar, Roche and Superbloom on each frame. The **Original** button is available when the original Swarm build is installed. Use its **Orbit** and **Sun** sliders to set distance and light.
- [3] Each crossing lasts 24 seconds. The bird accelerates for four seconds, coasts for sixteen under the gravity of two fixed planets, then brakes for four. The model uses scene units. It does not predict a real spacecraft trajectory.
- [3] The belt has 163,840 grains on elliptical orbits. Another 24,576 fragments respond to gravity, impulses and contact with the moving wing spans. The live simulation damps radial and vertical motion. A separate pool holds up to 8,192 exhaust and landing particles.

#### Three Live for Mac

- [1] Open [Three Live for Mac](http://127.0.0.1:8770/#native) in Studio. Select **PREPARE SHOW**. Select **Open app** on this Mac or **Download ZIP** to take the show to another Mac. Extract the ZIP before you open **Three Live.app**. Wait for **LIVE**.
- [3] The build uses the Three Show checkout with `three/host`, `three/kit`, all seven scene folders, the installed Node packages and the Cargo cache. Studio hides the Mac action if these inputs are missing. The public checkout alone does not include all these inputs. The command `make three-live` saves the same package in `studio/local/native/Three Live.zip`.
- [2] The app has an AppKit controller, a Metal preview and a bundled Three.js WebGPU renderer. It runs without Studio, a separate browser or Magic. The locally signed build targets Apple silicon and macOS 26. The test Mac ran 27.2.1. The app has no Apple notarization.
- [1] The scene buttons show the OSC numbers. Use the camera menu, **Build**, **Pulse** and **Launch** or **Drop**. Open **OSC controls** for the wire values and trigger counts. The picture and Syphon output have no controls in full screen.
- [3] Use the up and down arrows for scenes. Keys 1 to 9 select cameras 0 to 8. Space sends the current cue. P sends a pulse. F opens full screen. Esc returns. Quit the app to stop its renderer.
- [1] Send OSC to `127.0.0.1` on UDP 9201. Send an integer from 0 to 12 to `/vj/scene`. Send 1 then 0 for each trigger. To hold the bird at the next landing, set `/vj/flight_auto` to 0. When the display shows **Ready**, send the trigger to `/vj/launch`. Use `/vj/pulse` for a particle impulse during flight.
- [1] In scene 3, drag on the rings and release. For OSC, set `/vj/gravity_x` and `/vj/gravity_y` between 0 and 1, measured from the top left. Set `/vj/gravity` to 1 to pull and 0 to release. Scene 4 renders the four Swarm formations together. See the [OSC map](http://127.0.0.1:8770/native/OSC.txt) or `OSC.txt` in the ZIP for all 83 controls.
- [2] For music, send the audio to BlackHole 2ch and open **Three Live.magic** in Magic. It receives `THREE_LIVE - three-host` and outputs `MAGIC_OUT`. Use only one player on UDP 9201 and control page 9210. Quit Blender, Godot or the two-channel show before you start Three Live.
- [1] Check the package with `python3 tools/gpu_lock.py run --owner native -- .venv/bin/python tools/three_native_check.py --fullscreen --restart`. The check extracts the ZIP and uses UDP 19492, page 19493 and `THREE_TEST_NATIVE`. It checks all views, restarts with 10,875 OSC messages and makes 52 cuts. Pictures and measurements go into `studio/local/native/check`.
- [2] For a separate Magic return check, use `--soundcheck` with **Crossing soundcheck.magic** already open. It uses synthetic audio, UDP 19377 and test Syphon names. This leaves Magic on the existing test project. It does not check live sound from BlackHole.

##### Lens and light

- [1] Open **OSC controls**. The mixer replaces the scene list. Change the scene in the top menu. **Reset** restores the current group. **Effects on** switches the lens, light effects and grade to **Bypassed**. Press it again to restore the look. The camera, movement and Pulse still work in bypass.
- [1] In The Crossing, select camera 11, **Body**. In Dawn Carrier, use camera 4. Set `/vj/time_scale` to 0 to hold the pose, 0.5 for normal speed or 1 for double speed. Set `/vj/aperture` to 0.9. Select **Manual** or send 0 to `/vj/autofocus`. Move `/vj/focus` from 0.445 to 0.58. The front pivot softens as the wheel comes into focus. Moving the Focus slider selects Manual.
- [3] Focus is in scene units. The manual range is one quarter to four times the tracked distance. Focal length follows the camera and zoom. The virtual f-stop controls the blur radius independently of exposure. Choose a round, hexagonal, octagonal, pentagonal or diamond iris. **Anamorphic** stretches the highlights.
- [3] **Light** controls glow, its radius and threshold, flare, streaks, distance mist, diffusion and halation. **Grade** selects Neutral, Solar print, Deep cyan, Copper oxide, Infrared, Silver, Ultraviolet or Viridian. The numbers for `/vj/grade` are 0 to 7 in that order. Set `/vj/grade_mix` to 1 for the full response. Exposure 0.5 is neutral. The range is minus two to plus two stops.

##### Inside Dawn Carrier

- [1] Select **Drive** then **Open model**. The [cutaway](http://127.0.0.1:8770/native/drive) also runs from `Inside Dawn Carrier.html` in the ZIP. The cutaway has its own state. You can test it during a show without sending OSC.
- [3] The two Dawn Carrier views share a drive. The collector stores light as rotation. The pump transfers 81% of its draw to the fluid store. The rest becomes heat. The muscles convert 76% of their draw to movement. The return flow carries the remaining heat to the wings. Above 46% heat, the governor reduces pump speed and wing effort.
- [3] The simulation uses relative energy units and time steps of at most 1/120 second. The wheel, fluid and heat start at 0.78, 0.72 and 0.14. Input includes recovered braking energy. At each step, starting energy plus input equals the current stores plus movement, venting and heat loss. The flight route and landing sites stay fixed. Pressure controls the pose and effort. On the ground, pressure also controls walking speed.
- [1] Send 1 then 0 to `/vj/pulse`. The vent takes up to 0.31 units from the fluid store. Pulse releases sparks, a laser fan, flame and vapour. The tail fades at the rate you select with **Afterglow**. Frequent pulses reduce the available pressure. To see the channels, use **Skin** to raise tissue, wetness and luminous veins. The wet layer follows the body, neck and wing blades.
- [2] Run `node three/scenes/dawn_carrier/review/physics.mjs` to check energy and control response. Run `node three/scenes/dawn_carrier/review/measure.mjs --native` to check stance and `node three/scenes/dawn_carrier/review/motion.mjs --native` for the round trip. The two camera checks use the simulation without a GPU.
- [1] Use `--optics`, `--sweep` or `--record` separately with the native check command above. The first compares focus and grade. The second changes 40 controls on held frames. The third records a silent 48-second 1080p [rehearsal](http://127.0.0.1:8770/native/rehearsal.mp4). Studio shows this clip only while the source version and recording checksum match.

#### Native show

- [1] In the checkout with the Three Show host and Magic generator, select [The Crossing + Swarm](http://127.0.0.1:8770/#carrier-swarm). Set the opening mix. Select **Build project**, then **PREPARE SHOW**. Take the whole folder to the show Mac. The show needs Magic 3, BlackHole 2ch, WebGPU and Apple silicon.
- [3] Save your work and close Magic before opening **Start Show.app**. The launcher checks the files before it opens `carrier-swarm.magic`. Keep the launcher open during playback. Check the audio route and projector at soundcheck.
- [2] Magic sends OSC to the native host on UDP 9201. Scene A is The Crossing on `PLANET_OUT`. The bird and rings share one 3D scene. Scene B starts with Armillary on `COLOSSUS_OUT`. Each Drop advances B to Magnetar, Roche, Superbloom and back to Armillary. Use **SceneMix** in Magic to crossfade from A at 0 to B at 1. The browser and its OSC receiver are unnecessary on the show Mac.
- [2] The [scene A](http://127.0.0.1:9210/) and [scene B](http://127.0.0.1:9211/) control pages are available while the native show runs. Use the Drop control on scene B to change the formation manually. A Studio soundcheck recording uses its own mix. The player labels a recording that differs from the saved opening.
- [1] To record The Crossing in Magic, close other Magic projects first. Stop the browser's Magic OSC input. Select **Test mix in Magic**, then **Record test mix**. The test uses a copy of the saved mix with synthetic audio bands. It sends controls to UDP 19377 and uses test Syphon names. The recording lasts one minute. The test host stops afterwards. Close **Crossing soundcheck.magic** and quit Magic before starting the show.

### Three Show films

- [1] Select **Films & live visuals** in Show Studio. The [player](http://127.0.0.1:8770/films/) starts with The Crossing. Select **Worlds** to see the route or **Impact** to jump to the first ring pass. The original walk is under **Dawn Carrier**. Use the left and right arrow keys to step through the film one frame at a time.
- [1] Select a Swarm film, then **Compare**. Choose another film or [All four](http://127.0.0.1:8770/films/?scene=armillary&compare=all). The views come from one video. Each panel is 960 × 540. Select **Film** to inspect one version at full size. Select **All four** to download the complete grid at 1080p.
- [1] Select **Live** to load the 3D scene. Use **Director**, **Wide**, **Close** or **Orbit**. Preview controls leave the current Magic project and prepared shows unchanged.
- [2] The silent films run at 60 frames per second. At 128 BPM in 4/4, each full scene lasts 32 bars. Each Swarm variation lasts 8 bars. Studio plays the 1080p MP4. **Download 4K** appears when the checked master is on this Mac. Other checkouts offer **Download 1080p**.

| Film | What to watch | Render ID |
|---|---|---|
| [The Crossing](http://127.0.0.1:8770/films/?scene=crossing) | The wings open. The bird crosses the orbital stream and lands on the dark planet. Follow the wake on the return flight. | `crossing` |
| [Dawn Carrier](http://127.0.0.1:8770/films/?scene=dawn_carrier) | The sun closes behind the shutter. A footfall sends a wave across the planet. The second release opens both wings. | `dawn_carrier` |
| [Armillary](http://127.0.0.1:8770/films/?scene=armillary) | Five rings fold into a belt and open on different axes. | `armillary` |
| [Magnetar](http://127.0.0.1:8770/films/?scene=magnetar) | Blue loops carry particles between the poles. Two jets extend past the crescent. | `magnetar` |
| [Roche](http://127.0.0.1:8770/films/?scene=roche) | A narrow stream joins the moon to a larger orbit. | `roche` |
| [Superbloom](http://127.0.0.1:8770/films/?scene=superbloom) | Seven spiral arms open at different times and fold back into the ring. | `superbloom` |

#### Render a film

[2] Run the commands at the project root. Use Node with Playwright, Chrome with WebGPU, FFmpeg, ImageMagick and a Python environment with NumPy. The Three Show checkout uses the kit and the shared GPU lock. In a checkout without the kit, use `node tools/three_film.mjs armillary master` for the first command. The portable renderer uses the Studio lighting pipeline. Its bloom and edges can differ from the kit.

```sh
python3 tools/gpu_lock.py run --owner armillary -- node tools/three_film.mjs armillary master
.venv/bin/python tools/three_film_check.py --publish studio/local/films/armillary/master/*" 4K.mp4"
```

[2] Replace `armillary` in both commands with the render ID. The first command saves a 3840 × 2160 master and a contact sheet in `studio/local/films/<id>/master/`. The second checks the local file and writes the 1080p film and poster to `studio/films/media/`. It does not upload files. Use `node tools/studio_check.mjs films --films` with Studio running to check playback. For the native output check, run `python3 tools/gpu_lock.py run --owner films -- .venv/bin/python tools/three_film_check.py --host` in the Three Show checkout. It uses UDP 19483, page 19484 and the Syphon name `THREE_TEST_FILMS`.

[2] After you change a Swarm film, run `.venv/bin/python tools/three_film_check.py --grid`. It combines the four previews and compares each panel with the corresponding source frames and their neighbours.

### Artist workflow

- **Planet-scale robots**. Open the [studies](http://127.0.0.1:8770/machines/). Compare the rounds or select two different rematches. **Live test** lets you set Build, trigger Drop and switch cameras without opening Magic. With the Three Show host and generator installed, **Open pair in Studio** keeps your A and B selections. The default Swarm and Gravity Lattice project stays separate.
- **Three Show**. Scene A is Swarm. Scene B is Gravity Lattice. The opening mix sets Magic's `SceneMix` when you rebuild. The preview fader blends two independent Syphon recordings. Select **Synthetic audio**, set the mix between 2% and 98%, rebuild and use **Record test mix** to inspect Magic's own output. This opens an isolated project if Magic is closed. The test host stops after the check. Magic stays open on the test project.
- **Robot Scene**. Use **Clips** to select a Move and Angle or render all missing previews. Select a Backdrop, then **Render preview** to inspect the composite. **Rerender Clip** uses vork for one solo Clip. It writes the Passes and Clip Data to a separate folder. **Compare** plays the previous and current composites with a movable split. Rebuild to use the new Clip in the next show. The source Render Package stays in place.
- **Night Orchard**. Select an edition and controller. Edition VII has motion previews by scene. Select **Render preview** to render a fresh view. The other editions use reference recordings. Audio Bridge editions need a separate audio process and are local builds.
- **Swift Shader Library**. Browse the shader and mask references. The MIDImix project can travel with its shaders. The library must be present in the checkout.
- **Synthwave**. Select **Island** or **Planet**. A Planet build starts from a private copy of the island. The builder needs the external star maps. The control page and bridge travel with the scene. The preview is a reference.

## Soundcheck

The VJ selects a project. The largest area shows its picture. The artist can change the view without sending a command to Magic. The VJ checks what is in the show before taking it to the stage.

| Part of the view | Ready to prepare | Blocked |
|---|---|---|
| Project list | Three Show selected. Other projects keep their own checks. | A missing Robot Scene file affects the Robot Scene only. |
| Picture | Swarm or Gravity Lattice. Identify the source, build and playback position. | Mark a past render as a reference. Never call it the current output. |
| Soundcheck | Show what passed, which build was last rehearsed and what still needs the venue Mac. | Name the first failed check and give the next action. Keep the last good version available. |
| Components | Show the selected Magic project, scene sources, host and assets. | A changed input names the output to rebuild. A missing file names the path to restore. |
| PREPARE SHOW | Verify the new folder before making it available. | Keep the existing folder. Do not let an absolute path in the checkout satisfy the check. |

**Ready to prepare** means the files can be assembled. **Verified** means the contents of one folder passed the file checks. Only an operator who saw that version on the show Mac can confirm a rehearsal.

## What belongs together

| Project | Inputs and dependencies | Boundary |
|---|---|---|
| Three Show | Swarm and Gravity Lattice in `three/scenes`, `three/kit/build.mjs`, [OSC rows](../osc/contract.json), `magic/three_show_magic.py`, compiled Tauri host and Syphon.framework | [3] Magic sends OSC on 9201. The host feeds PLANET_OUT and COLOSSUS_OUT back to Magic. These slot names do not identify the original Blender and Godot scenes. |
| Robot Scene | [Render Package](../robot/package/v1/manifest.json), `robot/vork`, [Clip Graph and Magic generator](../robot/magic/robot_magic.py) | [3] Magic reads beauty, Shadow Pass and Backdrop files. The Depth Pass is a render input for other work. A Live World requires a separate process. |
| Night Orchard | `magic/night_orchard.py`, ISF shaders and imported textures | [2] The VII MIDImix file references shaders in II, VI and VII. Copying only the VII folder loses inputs. |
| Swift Shader Library | [Local library](../magic/README.md), shader catalog, effects and MIDImix mappings | [3] Direct ISF paths must resolve at the destination. The library may be absent in another checkout. |
| Planet and island | [Blender scenes](../blender/GUIDELINES.md), external data, bridge, [Magic generator](../magic/synthwave_magic.py), optional [Art-Net](artnet-qlc.md) | [3] These require Blender with its add-ons and data. Only one scene owns the port. |
| Colossus | [Godot project](../godot/colossus/docs/GUIDELINES.md), models, [combined Magic project](../magic/show_magic.py) | [3] The original scene is parked. The model fallback can conceal absent assets. |
| Rehearsals and diagnostics | [Live reel](live-vj-rehearsal.md), [Chrome Foundry](robot-cinema.md), [OSC lab](../osc/CONTROLS.md), [EDM analysis](../magic/edm_analysis_magic.py) | [3] Reference recordings, tests and control tools stay outside the selected show unless the project uses them. |

## Architecture decision

| Operator task | Local service | New Tauri control app |
|---|---|---|
| Build with the current checkout | [3] Call the existing Python generators, Node build, Cargo and render tools directly. | [3] Expose the same tools through native commands. They must still be installed on the preparation Mac. |
| Inspect motion | [3] Play local previews. Use the existing host for a Syphon check. | [3] A native window could share the host, but closing it must leave the performance intact. |
| Take the show offline | [3] Leave the service on the preparation Mac. Take the compiled runtime and checked media. | [3] Shipping a second control app adds a dependency when the VJ only needs Magic and the scene runtime. |

Use a loopback service for preparation and keep the existing Tauri renderer for performance. Revisit the choice if an independent VJ needs to build at the venue without an installed development environment. Keep music analysis and the final mix in Magic.

## The folder on the show Mac

- [3] Each folder has one `.magic` project, `Start Show.app`, `show.json` and the files for that project. The manifest records source groups, the project, the opening mix, runtime arguments, device requirements and file hashes. The signed launcher stores the expected manifest hash. It stops if a file is missing or has changed.
- [3] The Three Show folder contains the compiled host, Syphon framework, licences, OSC contract and two built scenes. The host uses the framework in the folder. Keep the host running until the performance ends.
- [3] The Robot Scene folder contains the beauty and Shadow Passes and Backdrop plates that the Magic graph reads. The optional Blender Live World, source rigs, working EXRs and Depth Passes stay outside this playback folder.
- [3] The shader projects include imported textures. On each start, the launcher resolves the ISF paths for the new location in a temporary project. Keep the original project in the folder.
- [3] A Synthwave folder contains the selected Blender scene, its external textures, Python files and controls. The launcher waits for advancing Syphon frames before opening Magic. Close Blender yourself after the show.
- [3] Use a Mac with the same processor architecture. Install Magic 3 separately. The live editions use BlackHole 2ch. MIDImix editions use MIDI Mix. Synthwave requires Blender 5.3, syphon-python and PyObjC. The launcher has an ad hoc signature. Test the actual transfer and first launch before the performance.

## Independent rehearsal

Use a second Mac with the listed prerequisites and no checkout. Disconnect the network. Give another VJ the two folders, the controller and a known song with a quiet section, a build and a drop. Keep the projector off air during the failure checks.

| Test | Evidence to keep | Pass condition |
|---|---|---|
| Move | New folder path, build ID and launcher result | A folder with spaces in its name starts offline. No files are taken from the preparation Mac. |
| Soundcheck | Final output capture, song times, input level and controller changes | The project opens on the selected picture. Both scene selections and the mix match. The VJ identifies the intended change on the music. |
| Motion | Capture across a transition and the quiet section | The picture remains upright and changes. There are no blank intervals, frozen cuts or controls in the audience picture. Check a Robot Scene Cut Point and an Idle Clip seam in motion. |
| Performance | Frame intervals and dropped frames for the entire song | Measure against the agreed show target on an idle machine. A loaded development Mac cannot establish the venue budget. |
| Failure | Remove one asset in a duplicate. Repeat with a damaged asset. | The launcher names the file before opening Magic. The original folder still launches. |
| Recovery | Stop a scene during the rehearsal and record the return to the previous version | The VJ can return to the last rehearsed folder without rebuilding, downloading or using a terminal. |

Keep the performance off air if a test fails. A successful synthetic mix does not confirm the real input, MIDI routing, display mapping or a particular venue's frame budget.

## Repeat the local checks

- [1] Run `node three/scenes/dawn_carrier/review/physics.mjs --soak` to check the two transfers, ring energy, collisions and ten minutes of simulated music cues. Run `node three/scenes/dawn_carrier/review/motion.mjs` to measure surface contact, joint gaps, eye visibility and camera framing.
- [1] With Studio running, use `python3 tools/gpu_lock.py run --owner flight -- node tools/studio_check.mjs flight --films --live-machines --flight --gravity` for the live grid, ring interaction, camera cuts, launch, landing and return. Use `--films --sound --flight` for the virtual input and a local test track.

- [1] With Studio running, use `python3 tools/gpu_lock.py run --owner input -- node tools/studio_check.mjs input --films --sound` to check a virtual audio device, a local WAV file, manual takeover and silence. This check uses a muted test browser. It does not request access to a physical microphone.
- [1] With the Studio soundcheck open in Magic and no other receiver on UDP 19377, use `python3 tools/gpu_lock.py run --owner input -- node tools/studio_check.mjs osc-input --films --magic-input` to check the OSC signal in all five scenes.
- [2] To check the compiled show and the four changes on Drop, run `python3 tools/gpu_lock.py run --owner input -- .venv/bin/python tools/three_film_check.py --set SHOW_FOLDER`. This reads the Syphon output on a test channel.

- [3] The preparation Mac needs Python 3.11 or later and the Xcode command line tools. Video work needs FFmpeg and ffprobe. Three Show needs the kit sources, the locked Node dependencies, the Rust toolchain with its cached crates, and Syphon for Python 3.13. The Robot Scene needs the local Render Package. Its preview uses NumPy in `.venv`. Its 3D render also needs the vork SDK, glTF export and Clip Data.
- [3] On a fresh checkout, generate the ignored test movies with `python3 robot/magic/fixture.py --media`. Run `make godot-import` before the first `make test`. Do this in a separate checkout if the Godot editor has local changes.
- [2] Run `python3 tools/studio_check.py SHOW_FOLDER` on a prepared island or shader project. For Three Show, use `python3 tools/gpu_lock.py run --owner studio -- python3 tools/studio_check.py SHOW_FOLDER`. This tests a moved copy with source access restricted. It removes and damages one file in that copy. The original stays in place.
- [2] With Chrome, Playwright for Node and ImageMagick available, run `node tools/studio_check.mjs review` against the local studio after building Three Show and rendering both previews. Use `--capture` to repeat the synthetic Magic check and `--clips` to check the Robot Scene gallery. The browser checks write to `studio/local/check/`.
- [2] To repeat the preparation failure, start a separate test service with `BOSSI3DJ_STUDIO_TEST=1 python3 -m studio.server --port 18770`. Build Three Show there and render both previews. Run `STUDIO_URL=http://127.0.0.1:18770/ node tools/studio_check.mjs soundcheck --build`. Open `studio/local/check/soundcheck/index.html` for the annotated screens. The script changes only the isolated build.
- [2] In the checkout without Three Show sources and star maps, run `python3 -m studio.server --port 18771`. Use `STUDIO_URL=http://127.0.0.1:18771/ node tools/studio_check.mjs release --island` to build the island, prepare it and switch to the blocked Planet.

## Review criteria

Use the same criteria for the ready and blocked views.

- **Picture**. The first view has a large, legible picture. The operator can identify its source without opening a log.
- **Decision**. The project name, result, next action and preparation control are visible together. A blocked state cannot be mistaken for a ready state.
- **Hierarchy**. The picture leads. Controls group by task. Differences in status have text as well as colour.
- **Fit**. The screen has no clipped labels, collisions, empty image boxes or inaccessible controls at laptop and phone widths.
- **Continuity**. Changing projects keeps the same order of information and clears the previous project's preview and results.
