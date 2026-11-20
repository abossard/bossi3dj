# Night Orchard V · Outer Rim

Play a capital ship, six-legged ice walker, freight crawler and orbital station from the first bank. A fifth subject, **Bathyal Engine**, swims into the opening cue when you turn Structure up. The other six banks carry the previous show's 24 routes and 20 Synesthesia partners.

[Open the MIDImix / BlackHole project](Night%20Orchard%20V%20MIDImix%20Audio%20Bridge.magic) · [Controller map](../README.md#midimix-strip-card) · [Listen to the rehearsal on this Mac](../review/local/edition5/Cinema%20performance%20with%20music.mp4)

## The crossing and the patrol

[Watch both revisions beside the originals, with matched music](review/comparisons.html). The Echo film uses *Renaissance* by Maxim Lany. The Destroyer film uses *Goliath* by Gregor Tresher. Each pair shares the same musical clock, audio features, camera framing and performer gestures on a single Magic output frame. The label below each half identifies the version.

Echo's six-footed walker plants its feet on the two shoulders of the fissure. A scanning searchlight intersects moving ice grains. Bass widens and illuminates a network of fractures, and the smaller instrument lasers terminate at points on the actual terrain. On the destroyer, two independent patrol ships move above the planet, the third escort inspects the hull and the firing lines pass through orbital dust. The desert crawler projects its survey fan onto the sand.

**Close the Zone Mix fader on strip 6.** Its top knob racks focus from infinity toward the foreground, the middle knob opens the aperture, and the bottom knob sets laser level. Raise the fader to use the knobs for zoning again. The learnable Globals are **FocusPlane**, **Aperture** and **LaserLevel**. Mute 6 and Supernova accent the lasers. **ChromaticAberration** sets edge colour separation. Put it and Aperture at zero for clean comparison. Every bank passes through the shared lens. The five Outer Rim looks also have registered depth passes. Bathyal measures depth from its overlapping body and scenery layers. [Rack focus in each scene](review/optics/Focus%20rack.jpg) · [Compare the colour separation at the edges](review/optics/Chromatic%20aberration.jpg) · [Isolate the cracks and lasers](review/optics/Echo%20fault%20and%20lasers.jpg)

## Play a changing location

**WorldSeed** chooses the geography. Its starting value is 0.37. Learn it to a spare control, then try 0.81 with the lens wide. Fader 4 sets how fast the world travels. Hold **Rec Arm 8** to stop that travel and release to carry on from the same place. The audio and lighting controls remain playable while travel is held.

On the ice, look past the walker at the near wall of the fissure and the survey stakes. In Dune Freight the same crawler passes a fluted mesa in one basin and a low open valley in another. In orbit, watch the patrol trajectories and the station tender's overlap with the gas giant. In Bathyal the vents move into view at different depths behind the swimmer. The authoring check renders each of these at two seeds and at travel values 1,803 and 999,990. Each of the five repeated fixed inputs produced an identical frame. [Compare the twenty GPU frames](review/Generative%20worlds.jpg) · [Long-travel and continuity measurements](review/Generative%20worlds.json)

For a long set, the show keeps two local clocks. Every 2,048 travel units Magic prepares a fresh location offscreen, runs it for four travel units behind the current picture, then dissolves into it over twelve. Both locations travel forward through the dissolve. Each local clock stays below 4,096. An integer counter visits 4,194,304 location indices before cycling. Each scene interprets the seed in its own way, so a recognisable hero or terrain motif can recur much sooner. Holding Rec Arm 8 also holds a dissolve in progress. The six earlier banks retain their original transport.

The accelerated Dune Freight rehearsal made nine transfers in 24 seconds on Magic’s Syphon output. It captured 432 frames, with one repeated sample and zero black frames. Both clocks and the mix held their values during the freeze and resumed on release. You can see two silhouettes briefly overlap as the crawler in one landscape gives way to the next. [See the live transfers and freeze](review/World%20handoffs.jpg) · [Inspect the telemetry and frame measurements](review/World%20handoffs.json)

## Play it

| Fader 1 | Subject | Gesture |
|---|---|---|
| Bottom | Destroyer Passage | Pull zoom to its wide stop to put the hull in orbit. Ride Opposite toward the engines. Turn strip 8’s bottom knob to see their heat. |
| One third | Echo Sounding | Hold a wide view while the walker plants its feet across the fissure. Ride Opposite to expose the vent, then lift the laser level while the searchlight crosses the plume. |
| Two thirds | Dune Freight | Follow the tread units through the sand. The headlamp, tracks and suspended dust give the beat three different timescales. Try thermal vision on the undercarriage. |
| Top | Occultation Station | Look through a moving orbital structure. Ride Opposite across stellar contact into the annulus. Turn the survey knob to see the two stellar limbs in Doppler colours. |
| Bottom, then Structure above 70% | Bathyal Engine | The capital ship dissolves into a swimming mechanical cuttlefish. At 96% Structure the animal has the frame. Follow the traveling light down its gills on a sustained note. |

**Fader 5** sets the lens before either deck renders. Center is the original framing. At the bottom, the field visible on the image plane is 2.30 times as wide. The twenty archive shaders receive the same rays or procedural coordinates during a blend. Panning and rotation also happen inside the generators. The Peak macro uses the full procedural Fold sculpture in this edition so it can be viewed outside its earlier photographic aperture.

**Fader 2** plays Opposite. **Fader 3** sets the audio response and **fader 4** sets travel speed. **Strip 8’s bottom knob** controls the science view in Outer Rim and the archive mix in the next five banks. These science colours are computed from the fictional scenes. **Mute 7** triggers Supernova. The named Global **PracticalGlow** changes optical bloom. **EncounterFader** accepts a separate MIDI Learn mapping for the cuttlefish. Its default of −1 follows Structure. The master fader still owns the final output level.

## Lighting and motion references

Anyma’s Sphere production gave us a staging test. Can a single moving body carry the entire frame, and can you see what moved when you step back? The probe leads with its instrument and lets its limbs trail. The cuttlefish’s mantle breathes on one cycle while its fin stroke travels down the body on another. Our creature uses an original photographic-style maquette and shader deformation. [Woodblock’s production](https://woodblock.tv/anyma-sphere/) · [Philipp Ries’s account of the animation](https://philippries.com/project/anyma/)

Universal Everything’s walking architecture suggested a second test: follow the underlying gait while the surface changes. The crawler’s bogies and the cuttlefish’s fin each have a cycle of their own. [Walking City](https://www.universaleverything.com/art/walking-city)

The ice look draws on how Cassini saw Enceladus’ fine jets when sunlight passed through them from behind. The practical searchlight gives the plume an equivalent light source that the audience can follow. The space shots use occultation, cast shadows, planet limbs and moving foreground hardware as depth cues. [NASA’s Cassini imagery](https://science.nasa.gov/missions/cassini/the-moon-with-the-plume/)

## Review it

[Open the side-by-side stage reference and cue player](review/index.html) · [Read the live motion left to right](review/Live%20motion.jpg)

[Matched wide, neutral and close views](review/Lens%20comparison.jpg) · [Quiet movement and science views](review/Motion%20and%20light.jpg) · [Actual Magic output during the musical rehearsal](review/Cinema%20music.jpg) · [Live measurements](review/Performance.json)

The lens sheet freezes time and all sound inputs within each row. The motion sheet holds audio at zero for the first two columns and advances only the performance clock. The third column engages the opposite and survey look. The music recording then tests the same paths through Magic, BlackHole and Syphon. The generated assets supply selected material surfaces and the cuttlefish body.

Run `make orchard-studio` to explore the five subjects beside an earlier scene. Run `.venv/bin/python tools/orchard_cinema_review.py` to reproduce the fixed-camera sheets. Build the rehearsal project with `python3 magic/night_orchard.py --edition 5 --probe --bridge -o /tmp/outer-rim-rehearsal.magic`. With that copy loaded, `.venv/bin/python tools/orchard_space_rehearsal.py --cinema` records a fresh five-track take.

For a paired music take, build the probe with `--compare echo` or `--compare destroyer`, load it and run `.venv/bin/python tools/orchard_echo_comparison.py --scene echo --project /tmp/outer-rim-rehearsal.magic` with the matching scene and project. For a fast location test, build the probe with `--short-worlds`, load it and run `.venv/bin/python tools/orchard_world_rehearsal.py`. The offscreen checks are `tools/orchard_world_review.py` for seeds and long travel, and `tools/orchard_optics_review.py` for focus and light.

## The earlier five-track rehearsal

**Bathyal Engine** is the strongest release shot. The mantle holds its shape as the lower fin hangs, curls and extends. Fine filaments bend on another rhythm. The warm gill signal stays inside the body and the seabed vents give the eye a fixed reference. The maquette is a deformed image with separately rendered surroundings, so a full orbit around the animal would require a different asset.

**Destroyer Passage** is the strongest peak cut. In the early take, the escorts supplied most of the travel. In the final wide shot, the hull approaches over the planet, the bow drops and the stern shifts against the blue limb. The rear view resolves three separate hot engines. **Dune Freight** also needed a second take. Watch the front tread draw level with the foreground rock as the work light and shadow travel with the chassis. Use its close thermal view as a short insert so the wide figure and landscape can re-establish its size. [Compare both musical takes](review/Travel%20revision.jpg)

**Echo Sounding** reads as a hovering survey. The head turns and the sampling tool reaches down with its own shaft of light beside the same notch in the ice. A large zoom crops the head, so establish it wide before the close insert. **Occultation Station** has the clearest mechanical counterpoint. The docking wheel rotates, a tender crosses the foreground and an annulus forms behind both. The wide shot intentionally has the lowest light level of the five.

The final take runs 50 seconds. Magic returned the full wide zoom position on every cue and the kick meter reached its peak on all five excerpts. All 1,200 captured frames decoded at 960 × 540. There were zero black frames, 46 repeated recorder samples and a longest visually static stretch of 0.125 seconds. The production project publishes at 1920 × 1080. The capture is a rehearsal at 24 samples per second. Venue projection and sustained show-frame performance are separate judgments.

The Ion Choir error at line 107 came from an earlier shader that used the GLSL keyword `flat` for a local variable. The production source uses `radialOrigin`. All 56 ISF modules in this edition were compiled with a desktop GLSL profile that reserves the keyword. We also selected Ion Choir in Magic and captured both electrode banks on route 18. [Production shader proof](review/Ion%20Choir.png) · [Route and pixel readings](review/Ion%20Choir.json)
