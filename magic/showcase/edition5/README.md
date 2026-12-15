# Night Orchard V · Outer Rim

Play a capital ship, six-legged ice walker, freight crawler and orbital station from the first bank. A fifth subject, **Bathyal Engine**, swims into the opening cue when you turn Structure up. The other six banks carry the previous show's 24 routes and 20 Synesthesia partners.

[Open the MIDImix / BlackHole project](Night%20Orchard%20V%20MIDImix%20Audio%20Bridge.magic) · [Controller map](../README.md#midimix-strip-card) · [Listen to the rehearsal on this Mac](../review/local/edition5/Cinema%20performance%20with%20music.mp4)

## The instrument

Start with the [performance plan and acceptance criteria](INSTRUMENT.md). The [seven-bank atlas](review/instrument/index.html) gives each of the 28 routes a controller map, matched screenshots and its alternate subjects. Use the numbered bank selector in the atlas to mirror the MIDImix. [Independent visual review](review/instrument/REVIEW.md)

**SOLO** is the standalone momentary key on channel 1, note 27. In Destroyer Passage it holds totality. Elsewhere it loads the selected material: hold for a weighted response, then release for a short discharge. A tap stores less energy than a long press. On the ring shepherd the ring ripples and its wake lights up, on the sail the membrane loads and the spars flex, and in Porcelain Storm the separated pieces spread and the lightning flashes. **MaterialDepth** controls the strength. Switch scenes and press again to acquire the new subject. Mute 7 still plays Supernova across the frame. The connected controller returned its stored preset: all 24 knobs, nine faders and 16 programmable buttons matched the production project. The standalone SOLO gesture was checked separately through Magic over IAC. [Hardware assignments](review/instrument/MIDImix%20preset.json) · [Live load and release trace](review/instrument/Material%20gesture.json)

In the Night Orchard bank, **StudyFader** at −1 follows the authored Structure/Opposite combination. Learn it to a spare knob and set it to 1 to keep the macro on screen while you sweep Opposite through its entire local range. At 0 the wide scene owns the frame. Dune Freight's center zoom now includes the cab and running gear. The original 18% wide bend and the closest end stop retain their framing.

## Destroyer Passage · solar eclipse

The opening capital ship coasts bow-first above the planet. The camera flies alongside and lets the ship overtake it. Watch the prow against the blue limb. The two patrols cross on separate headings, while the inspection tender keeps station beside the armour. The shader calculates how much sunlight reaches the camera, the hull and each visible point on the planet. The direct sunlight on the hull falls away and the windows, running lights and engines remain visible.

Select **Outer Rim**, set **fader 1** to the bottom, keep **Structure** below 0.70 and pull **Zoom** wide. **Fader 4** controls travel. **EclipsePhase** defaults to **−1** for automatic passage. With a spare knob mapped, **0** puts the moon before contact, **0.5** holds totality and **1** restores the full sun. Set it back to **−1** for automatic travel. The camera, field of view and ship’s heading stay independent of this control.

**Hold SOLO through the breakdown and lift your finger on the drop.** The moon stays over the solar disc as the ship and planet continue to travel. Release opens the disc over half a second. An early release holds the bright side until the natural orbit catches up. On a manual eclipse knob, move the knob after the return to take control again.

The new 38-second take starts at 3:28 of Gregor Tresher’s *Goliath*. Press at **0:07.3**, hold for 24 beats, and release at **0:18.7**. Magic received both factory note messages through the local IAC MIDI bus. The source’s first new bass attack and the onset in the muxed stereo recording agree within 3 ms. The first Syphon frame with measurable returning sunlight followed the drop by 60 ms. In a separate fixed-camera study, the shadow core moved 137 pixels across a 480-pixel-wide frame while a patch near one shore brightened and another darkened. [Hear and watch the drop](../review/local/edition5/Destroyer%20eclipse%20drop%20with%20music.mp4) · [Nine live frames](review/Destroyer%20eclipse%20drop.jpg) · [Follow the shadow on the same terrain](review/Eclipse%20shadow%20crossing.jpg) · [Exact MIDI, audio and image measurements](review/Destroyer%20eclipse%20drop.json)

The 43-second rehearsal uses Gregor Tresher’s *Goliath*. The lens stays wide through ingress and egress. The moon crosses the solar face and the corona emerges behind its silhouette. [Watch with music on this Mac](../review/local/edition5/Destroyer%20solar%20eclipse%20with%20music.mp4) · [Watch the silent film](review/Destroyer%20solar%20eclipse.mp4) · [Six moments from Magic](review/Destroyer%20solar%20eclipse.jpg) · [Measured visibility of the solar disk](review/Destroyer%20solar%20eclipse%20geometry.json)

Hold the shot from **0:16 to 0:28**. A crescent on the right closes, the corona clears the upper limb at **0:22.4**, and a crescent returns on the left. At contact the very last bead is subtle at 480 px. The solar disc in the actual recording measures 239, 5 and 237 on an 8-bit luminance scale at approach, totality and departure. The Syphon take delivered 1,022 fresh frames in 1,032 samples. [Music, camera and pixel measurements](review/Destroyer%20solar%20eclipse.json)

The thin crescent, last point of light and pale streamers were staged from eclipse photographs. This fictional moon and orbit use enlarged angular sizes and accelerated time. [NASA’s 2017 diamond-ring photograph](https://science.nasa.gov/resource/putting-a-ring-on-it-2017-total-solar-eclipse/) · [NASA’s guide to the phases](https://science.nasa.gov/feature/solar-eclipse-guide/)

## Dune Freight · the bend

Watch the **old road on the left and the new road on the right**. Both panels share one stereo playback of Alex Stein’s *The Pull* from 1:52, one travel clock and one wide lens setting. Start the approach at **0:53**. Follow the sandstone shoulder across the skyline, then look down at the tread marks to see where the crawler has turned. [Open the paired player](review/comparisons.html#bend) · [Watch with music on this Mac](../review/local/edition5/Dune%20Freight%20bend%20comparison%20with%20music.mp4) · [Silent film](review/Dune%20Freight%20bend%20comparison.mp4) · [Matched frames](review/Dune%20Freight%20bend%20comparison.jpg)

The graded road, near shoulder and distant mesa occupy fixed positions for a given WorldSeed. The crawler follows the tangent of the road. The chase camera turns through a smaller angle so the audience can see the change in heading. The location blend controls the look of the air and rock. In the visibility study, cyan marks the part of the mesa hidden by the shoulder and yellow marks its exposed face. [See the sightline](review/Dune%20bend%20sightline.jpg) · [Inspect the geometry measurements](review/Dune%20bend%20sightline.json) · [Read the camera and audio trace](review/Dune%20Freight%20bend%20comparison.json)

In the paired take the old ridge starts changing at **1:01.6**. At **1:02** the new mesa already covers 39,296 pixels in the 480×270 diagnostic, all hidden in the wide shot. At **1:10** the turn has exposed 10,174 pixels of its face. By **1:17** the curved track and front tread banks show the change in heading. The graded verge still has an unusually even lip. The 2,160 samples include 95 repeats, with a longest hold of 0.167 seconds. Holding the camera still and sweeping the landscape blend leaves the new depth image identical at all five sampled positions. [Play just the bend with music](../review/local/edition5/Dune%20Freight%20bend%200m53s-1m18s%20with%20music.mp4)

To play it, select **Outer Rim**, move **fader 1** two thirds up and set **Zoom** around 0.18. **Fader 4** sets travel speed. To reproduce the comparison, build with `python3 magic/night_orchard.py --edition 5 --probe --bridge --compare dune -o /tmp/Dune-Freight-Bend-Comparison.magic`, load that project in Magic, then run `.venv/bin/python tools/orchard_dune_long_take.py --compare-bend --project /tmp/Dune-Freight-Bend-Comparison.magic`. The sightline study runs separately with `.venv/bin/python tools/orchard_dune_bend_review.py`.

## The earlier valley run

One crawler drives past jointed sandstone into an open valley. Watch the near bank cover the distant ridgeline, pass the service balcony and slide clear of the cab. Smaller rocks, rotating bogies, the shadow under the treads and the survey lamp give independent cues to the movement and scale.

The earlier route used one camera and one vehicle. Every 64 travel units it picked the next landscape. Over the last 14 units, the shader changed the mesa profile, valley width and wash before intersecting the view rays. The vehicle, crane, wheels and their shadows kept the same clock throughout. [Watch the uncut take with music on this Mac](../review/local/edition5/Dune%20Freight%20long%20take%20with%20music.mp4) · [Watch the silent copy](review/Dune%20Freight%20long%20take.mp4) · [See the earlier terrain and crawler at fixed poses](review/Dune%20landscape%20geometry.jpg)

The 90-second film uses Alex Stein’s *The Pull*, starting at 1:52 in the track. Play **0:19–0:41** for the clearest reveal. The close bluff fills the left edge, a roadside rock passes the tread, then open sky appears beside the cab. At **1:00–1:07** a new ridge forms behind the crawler. Its growth is more visible than the gradual retreat of the first bluff. The 1080p Syphon recording contains 2,160 frames at 24 fps, including 51 repeated samples. The longest hold was 0.125 seconds. [Timed frames](review/Dune%20Freight%20long%20take.jpg) · [Camera, terrain and music readback](review/Dune%20Freight%20long%20take.json)

## The crossing and the patrol

[Watch both revisions beside the originals, with matched music](review/comparisons.html). The Echo film uses *Renaissance* by Maxim Lany. The Destroyer film uses *Goliath* by Gregor Tresher. Each pair shares the same musical clock, audio features, camera framing and performer gestures on a single Magic output frame. The label below each half identifies the version.

Echo's six-footed walker plants its feet on the two shoulders of the fissure. A scanning searchlight intersects moving ice grains. Bass widens and illuminates a network of fractures, and the smaller instrument lasers terminate at points on the actual terrain. On the destroyer, two independent patrol ships move above the planet, the third escort inspects the hull and the firing lines pass through orbital dust. The desert crawler projects its survey fan onto the sand.

**Close the Zone Mix fader on strip 6.** Its top knob racks focus from infinity toward the foreground, the middle knob opens the aperture, and the bottom knob sets laser level. Raise the fader to use the knobs for zoning again. The learnable Globals are **FocusPlane**, **Aperture** and **LaserLevel**. Mute 6 and Supernova accent the lasers. **ChromaticAberration** sets edge colour separation. Put it and Aperture at zero for clean comparison. Every bank passes through the shared lens. The five Outer Rim looks also have registered depth passes. Bathyal measures depth from its overlapping body and scenery layers. [Rack focus in each scene](review/optics/Focus%20rack.jpg) · [Compare the colour separation at the edges](review/optics/Chromatic%20aberration.jpg) · [Isolate the cracks and lasers](review/optics/Echo%20fault%20and%20lasers.jpg)

## Play a changing location

**WorldSeed** chooses the geography. Its starting value is 0.37. Learn it to a spare control, then try 0.81 with the lens wide. Fader 4 sets how fast the world travels. Hold **Rec Arm 8** to stop that travel and release to carry on from the same place. The audio and lighting controls remain playable while travel is held.

On the ice, look past the walker at the near wall of the fissure and the survey stakes. In Dune Freight the same crawler passes a fluted mesa in one basin and a low open valley in another. In orbit, watch the patrol trajectories and the station tender's overlap with the gas giant. In Bathyal the vents move into view at different depths behind the swimmer. The authoring check renders each of these at two seeds and at travel values 1,803 and 999,990. Each of the five repeated fixed inputs produced an identical frame. [Compare the twenty GPU frames](review/Generative%20worlds.jpg) · [Long-travel and continuity measurements](review/Generative%20worlds.json)

Echo, Destroyer, Occultation and Bathyal keep two local clocks. Every 2,048 travel units Magic prepares a fresh location offscreen, runs it for four travel units behind the current picture, then dissolves into it over twelve. Both locations travel forward through the dissolve. Each local clock stays below 4,096. An integer counter visits 4,194,304 location indices before cycling. Each scene interprets the seed in its own way, so a recognisable hero or terrain motif can recur much sooner. Holding Rec Arm 8 also holds a transition in progress. The six earlier banks retain their original transport.

The previous Dune rehearsal recorded nine full-picture dissolves in 24 seconds. Two crawler silhouettes overlap at the midpoint. It is preserved as the comparison for the single-vehicle valley run. [See the earlier overlap](review/World%20handoffs.jpg)

## Play it

| Fader 1 | Subject | Gesture |
|---|---|---|
| Bottom | Destroyer Passage | Pull zoom wide for the orbital eclipse. Turn EclipsePhase to cue totality by hand. Ride Opposite toward the engines and use strip 8’s bottom knob for their heat. |
| One third | Echo Sounding | Hold a wide view while the walker plants its feet across the fissure. Ride Opposite to expose the vent, then lift the laser level while the searchlight crosses the plume. |
| Two thirds | Dune Freight | Hold the wide view as the near sandstone wall passes the cab. Follow the undercarriage against a roadside boulder. Turn up the science view to see friction and engine heat. |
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

To record the current road solo, build with `python3 magic/night_orchard.py --edition 5 --probe --bridge --dune-take -o /tmp/Dune-Freight-Long-Take.magic`, load that project and run `.venv/bin/python tools/orchard_dune_long_take.py --project /tmp/Dune-Freight-Long-Take.magic --out /tmp/dune-solo --local-audio /tmp/dune-solo`. The recorder holds the performance camera at Zoom 0.18. The earlier geometry study uses the archived lens and runs with `.venv/bin/python tools/orchard_dune_geometry.py`.

## The earlier five-track rehearsal

**Bathyal Engine** is the strongest release shot. The mantle holds its shape as the lower fin hangs, curls and extends. Fine filaments bend on another rhythm. The warm gill signal stays inside the body and the seabed vents give the eye a fixed reference. The maquette is a deformed image with separately rendered surroundings, so a full orbit around the animal would require a different asset.

**Destroyer Passage** is the strongest peak cut. In the early take, the escorts supplied most of the travel. In the final wide shot, the hull approaches over the planet, the bow drops and the stern shifts against the blue limb. The rear view resolves three separate hot engines. **Dune Freight** also needed a second take. Watch the front tread draw level with the foreground rock as the work light and shadow travel with the chassis. Use its close thermal view as a short insert so the wide figure and landscape can re-establish its size. [Compare both musical takes](review/Travel%20revision.jpg)

**Echo Sounding** reads as a hovering survey. The head turns and the sampling tool reaches down with its own shaft of light beside the same notch in the ice. A large zoom crops the head, so establish it wide before the close insert. **Occultation Station** has the clearest mechanical counterpoint. The docking wheel rotates, a tender crosses the foreground and an annulus forms behind both. The wide shot intentionally has the lowest light level of the five.

The final take runs 50 seconds. Magic returned the full wide zoom position on every cue and the kick meter reached its peak on all five excerpts. All 1,200 captured frames decoded at 960 × 540. There were zero black frames, 46 repeated recorder samples and a longest visually static stretch of 0.125 seconds. The production project publishes at 1920 × 1080. The capture is a rehearsal at 24 samples per second. Venue projection and sustained show-frame performance are separate judgments.

The Ion Choir error at line 107 came from an earlier shader that used the GLSL keyword `flat` for a local variable. The production source uses `radialOrigin`. All 56 ISF modules in this edition were compiled with a desktop GLSL profile that reserves the keyword. We also selected Ion Choir in Magic and captured both electrode banks on route 18. [Production shader proof](review/Ion%20Choir.png) · [Route and pixel readings](review/Ion%20Choir.json)
