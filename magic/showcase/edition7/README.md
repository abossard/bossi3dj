# Night Orchard VII · Lantern Run

Thirty-two routes and the Bathyal encounter. Open the preview gallery to choose a scene, change its camera and compare the opening with the landscape farther along its route. Each scene has a separate Magic generator with its own voxel geometry, setting and movement. The three world cameras share a scene’s geometry so a landmark or cue stays in place when you change viewpoints.

[Scene preview gallery](review/previews/index.html) · [Open the MIDImix project](Night%20Orchard%20VII%20MIDImix.magic) · [Open the MIDImix Audio Bridge project](Night%20Orchard%20VII%20MIDImix%20Audio%20Bridge.magic)

Lantern Fair, Briar Causeway, Puppet Mill and Shadow Parade start with the original Edition VI pixel artwork in Signature view, including the courier’s leap and lantern. Set **LanternOriginal** below 0.5 to play the new Signature versions of those four scenes. The three world cameras can be selected either way. [Original Edition VI project](../edition6/Night%20Orchard%20VI%20MIDImix%20Audio%20Bridge.magic)

## View and performance

Set **LanternView** in Magic’s Globals panel or MIDI Learn it to a spare control. A single setting follows the next scene when you change banks.

| LanternView | Camera | What moves |
| --- | --- | --- |
| Below 0.25 | Signature | The route’s side-scrolling, racing, first-person or isometric renderer |
| 0.25 to below 0.50 | Bird’s-eye | A near-vertical orthographic view over the landmark and terrain |
| 0.50 to below 0.75 | Isometric | An angled orthographic view showing sides, depth and overhangs |
| 0.75–1 | Low perspective | A near-ground lens with closer objects occupying more of the picture |

The last three cameras cast rays through each route’s authored landmark and procedural world. Dune Freight follows a road between mesas and salt basins. Gravity Loom hangs cables and weights over open space. Reef Engine grows branching coral from a shelf. Briar Causeway follows a river under stone arches. The camera continues into that scene’s own landscape as the journey advances.

| Control | Performance use |
| --- | --- |
| Bank Left / Right, fader 1 | Move among the eight banks and select one of their four routes |
| Fader 2 · Opposite | Move between each route’s paired readings. In voxel views, Opposite also reveals geometry behind glass and changes the viewing heading |
| Fader 3 · React | Scale the response to bass, kick, snare, hats, energy and stereo width |
| Fader 4 · MotionSpeed | Set travel speed. Rec Arm 1–3 select half, normal or double rate |
| Fader 5 · Zoom, strip 5 top and middle knobs | Reveal more of the map or move in. The two knobs steer the camera |
| Mute 1 · Blast | Launch a projectile. In the side-view Lantern Run scenes, it also jumps the courier |
| Mute 2 · Shards | Launch a stronger fracture cue. A breach in the side-view ground or voxel volume repairs after the debris clears |
| Mute 6 · Flare | Lift local light sources and flare |
| Mute 7 · Supernova | Fire a larger burst with follow-through from the instrument envelopes |
| Rec Arm 5 · Quantize | Queue hit cues to the beat. Hold Rec Arm 6 to repeat the last cue |
| Rec Arm 8 · Freeze | Hold the travel clock and the cue’s projectile age |
| SOLO · Destroyer Passage | Hold totality. Releasing brings the light back as travel continues |
| Strip 1 bottom knob · Structure | Bring in Bathyal Engine in Destroyer Passage. It also adds surface texture |
| LanternLensFlare, LanternCrackAmount, LanternTexelSize | MIDI-learnable Globals for optical strength, fracture radius and surface texels |
| LanternJourney | Scale forward travel through generated districts. Set it to 0 to hold the current district as the camera continues its orbit |
| LanternOriginal | Restore the original Signature artwork for the four Lantern Run slots at 1 or switch to the new versions at 0 |
| LanternMiniature, FocusPlane | Set the diorama effect and move the sharp band. With Zone Mix down, strip 6’s top knob is the focus shortcut |
| LanternWeather | Set cloud and haze density and the amount of precipitation the scene supports |
| LanternStorm | Raise the chance and intensity of a storm. Nearby lightning illuminates exposed surfaces. Echo Sounding gets snow and the hot scenes emit furnace or lava particles |
| LanternSmoke | Set the density of the dust skirt and lingering smoke from Blast, Shards and Supernova |
| BodyHue, AccentHue, Saturation, Contrast, Zone controls | Apply palette and stage grading through the original MIDImix layout |

The world cameras show a pressure front, hot sparks, heavier fragments, a low dust cloud and a rising smoke plume. One cue owns the active impact on each route. Smoke can remain visible for several seconds. Freeze holds both the travel clock and the impact ages. The Signature racing and first-person scenes use their own impact effects. [Weather and impact details](review/Weather%20and%20impact%20details.jpg) · [Effect checks](review/Weather%20and%20impact%20checks.json)

## Scene changes

A new scene needs a readable change in shape, layout, depth, or movement with the color removed. Use color to reinforce those cues. Review the cuts in grayscale at the intended camera angle and check landmark separation at audience scale. Singularity’s concentric rings give way to Magnetar’s two poles and bowed field lines from overhead. [See the cut in grayscale](review/Singularity%20to%20Magnetar.jpg).

The preview gallery provides a separate link for each scene and camera, with opening and later frames from the current project’s shaders. Its validation receipt checks for duplicated poster content and incorrect media paths. The grayscale review compares all 528 scene pairs at each camera and journey point. [Gallery validation](review/previews/validation.json) · [Closest travelled worlds in grayscale](review/Closest%20travelled%20worlds%20in%20grayscale.jpg)

## Earlier review boards

| Bank | Routes |
| --- | --- |
| [Outer Rim](review/Outer%20Rim.jpg) | Destroyer Passage, Echo Sounding, Dune Freight, Occultation Station |
| [Space Opera](review/Space%20Opera.jpg) | Twin Suns, Trench Run, Hyperdrive, Cloud City |
| [Orbital Astronomy](review/Orbital%20Astronomy.jpg) | Ring Shepherd, Solar Sail, Singularity, Magnetar |
| [Alien Biology](review/Alien%20Biology.jpg) | Mycelium Relay, Reef Engine, Glass Hive, Spore Fleet |
| [Orbital Machines](review/Orbital%20Machines.jpg) | Asteroid Foundry, Gravity Loom, Ion Choir, Clockwork Eclipse |
| [Material Collisions](review/Material%20Collisions.jpg) | Lava Ballet, Paper Comet, Velvet Radar, Porcelain Storm |
| [Night Orchard](review/Night%20Orchard.jpg) | Disco Jungle, Dark Buildup, Peak, Release |
| [Lantern Run](review/Lantern%20Run.jpg) | Lantern Fair, Briar Causeway, Puppet Mill, Shadow Parade |
| [Encounter](review/Encounter.jpg) | Bathyal Engine |

[Projectile, breach and falling debris samples](review/Projectile%20and%20burst.jpg) · [Miniature focus comparison](review/Miniature%20focus.jpg) · [Generated districts](review/Generated%20districts.jpg)

## Cinematic surfaces

The world cameras use a 960 × 540 lighting pass at 1920 × 1080 program resolution. Directional shadows step through the voxel volume, with contact shade along adjoining surfaces. Wall seams, wear, brushed metal and glass pick up light differently. Luminous plates light nearby blocks. Through the canal, the water follows the bend, sheds foam along shorelines and reflects nearby geometry. Grass blades and reeds bend from anchored roots and cast local shadows. The world projection keeps the camera, surfaces, reflections and lights in the same coordinate system as the journey advances.

[Matched previous and cinematic frames](review/Cinematic%20worlds.jpg) · [Surface close-ups and motion](review/Surface%20and%20motion%20details.jpg) · [Detail checks](review/Cinematic%20detail%20checks.json)

## Regeneration and review

Run these from the workspace root. The review uses the Mac’s offscreen OpenGL renderer and the FFmpeg/GLSL tooling used by the other Orchard checks.

```sh
make venv
python3 tools/orchard_lantern_worlds.py
.venv/bin/python tools/orchard_lantern_volumes.py
python3 magic/night_orchard.py --edition 7
python3 magic/night_orchard.py --edition 7 --midimix
python3 magic/night_orchard.py --edition 7 --midimix --bridge
python3 magic/magicproj.py check 'magic/showcase/edition7/Night Orchard VII MIDImix Audio Bridge.magic'
.venv/bin/python tools/orchard_lantern_previews.py
.venv/bin/python tools/orchard_lantern_previews.py --check
.venv/bin/python tools/orchard_lantern_review.py --preview-structure magic/showcase/edition7/review/previews
.venv/bin/python tools/orchard_lantern_effects_review.py
.venv/bin/python tools/orchard_lantern_review.py
.venv/bin/python tools/orchard_lantern_detail_review.py
.venv/bin/python tools/orchard_lantern_soundcheck.py
.venv/bin/python tools/orchard_lantern_compare.py
.venv/bin/python tools/orchard_lantern_cinematic_check.py
```

A route is ready when all four camera pictures are readable, its signature responds to Opposite and audio, zoom reveals more geometry, and its cue changes local pixels without flooding the frame. Review the opening and later images, especially with the color removed. The low view can reveal a blocked sightline that looks open in the overhead view. The separate live soundcheck runs *Goliath* through BlackHole with Magic publishing Syphon and saves music-bearing files in the local review directory.

The world sources are in `worlds/`. `orchard_lantern_worlds.py` bakes a standalone ISF for each scene with the corresponding geometry and the shared ray, material and effect code. Run it with `--check` to verify the shipping shaders against their sources.

The comparison command records Briar Causeway for 96 seconds with a common audio feed and transport. Edition VI stays on the left while Edition VII switches from Signature to Bird’s-eye, Isometric and Low perspective. Its receipt records the observed switch times and the journey distance at each cut. The optional [presentation tool](../../../tools/orchard_lantern_compare_present.py) uses those times to add the camera labels and chapters, and checks the exported audio against the capture.

The cinematic check records Briar Causeway with *Goliath* in all three world cameras. Its private calibration measures the actual first-pass dimensions in Magic. The take, test frames and receipt are saved in the local Edition VII review directory.

The world traversal follows the grid-stepping method described in [Amanatides and Woo, *A Fast Voxel Traversal Algorithm for Ray Tracing*](https://www.eecs.yorku.ca/~amana/research/grid.pdf).

The material response uses roughness and Fresnel reflectance as described in [*Physically Based Shading at Disney*](https://www.disneyanimation.com/publications/physically-based-shading-at-disney/). The water combines wave scales and reflects according to view angle. [*Effective Water Simulation from Physical Models*](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-1-effective-water-simulation-physical-models). The world shader renders geometry into a scaled target and presents it at program resolution. [ISF multi-pass reference](https://docs.isf.video/ref_multipass.html).
