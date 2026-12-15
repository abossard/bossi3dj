# Night Orchard IV

Twenty scenes for the MIDImix. Each has an A face, a B face and a material or environment that changes as you ride the Opposite fader. The sixth bank contains the four Night Orchard III chapters, including their close-up studies.

[Jump to a recorded scene](review/index.html) · [Play the set with music on this Mac](../review/local/edition4/Space%20performance%20with%20music.mp4) · [Open the MIDImix show](Night%20Orchard%20IV%20MIDImix%20Audio%20Bridge.magic)

## At the desk

Bank Right advances one bank. Bank Left goes back. From Space Opera, one press left takes you to the original Night Orchard. Within a bank, aim fader 1 at 0%, 33%, 67% or 100%. Push fader 2 through the opposite. Turn **Structure** with strip 1’s bottom knob. The bottom knob on strip 8 (CC 60) mixes in the assigned archive shader. At halfway the archive appears on the light-bearing parts of the original scene. Fully up, it owns the picture. It returns to Ink Lift in the Night Orchard bank. The named Globals are **ArchiveMix** and **SpaceInkLift**. Fader 3 changes reactivity, fader 4 changes travel speed and fader 5 sets zoom. The zoning and colour controls, tempo buttons, Mute 7 Supernova, Mute 8 Clear and master fader work across banks. The full surface and the musical clock are in the [controller map](../README.md#midimix-strip-card).

Each scene has its own optional Magic Global ending in **Fader**. Remove the spaces from the scene title to find it. Learn a spare controller to **IonChoirFader**, for instance, to set that scene’s performance position while you play a different scene. Assign 0 for A or 1 for B. Leave an unassigned Global at −1 to follow strip 2. The **Bank Monitor** tab displays the current bank and selected scene.

## How to audition the artwork

The review uses three criteria. **Silhouette** asks whether the two ends read as distinct subjects or spatial arrangements at audience distance. **Midpoint** asks whether something legible connects the two ends at halfway. **Material** asks whether light, occlusion or texture conveys depth and whether the room has a visible focal point. The matched-control sheets hold the clock and audio steady across each row. The live sheets sample what Magic actually sent to Syphon while the tracks played.

For a repeatable look, run `make orchard-studio` from the repo. Pause the playhead, choose a scene and compare its original generator to its archive partner on the same clock. Move Opposite and Structure, then edit its ISF file. The browser uses a repeatable sound fixture. The rehearsal in the player uses Magic’s analysis of BlackHole stereo input.

## The five banks

### Space Opera

| Scene | Opposite down → up | Structure knob | Archive source |
|---|---|---|---|
| Twin Suns | Binary Dunes → Buried Droid Bazaar | Spread the suns and open the bazaar awning. | Fractal Mountain |
| Trench Run | Station Trench → Living Canyon | Widen the passage and grow the mineral pipes. | Pixel Tunnel |
| Hyperdrive | Cockpit Jump → Star Archive | Lengthen the star streaks and extend the crystals into the canopy. | Interstellar |
| Cloud City | Gas Refinery → Inverted Storm City | Open the landing deck and extend the hanging keel. | Brown Smoke |

[The four original sweeps](review/Space%20Opera.jpg) · [Original, blended and archive through Magic](review/Archive%20Space%20Opera.jpg)

### Orbital Astronomy

| Scene | Opposite down → up | Structure knob | Archive source |
|---|---|---|---|
| Ring Shepherd | Shepherd Orbit → Crater Flyby | Widen the gap in the rings around the approaching moon. | Circle |
| Solar Sail | Gold Membrane → Drydock Kite | Tension the folded sail between its spars. | Circuit Cells |
| Singularity | Accretion Disk → Einstein Cross | Change the lens radius and the shape of the background galaxy. | LOPYFrac 3D · Orthographic Evolution |
| Magnetar | Iron Corona → Field Reversal | Raise the magnetic field around the rotating crust. | Spiked Ball |

[The four original sweeps](review/Orbital%20Astronomy.jpg) · [Original, blended and archive through Magic](review/Archive%20Orbital%20Astronomy.jpg)

### Alien Biology

| Scene | Opposite down → up | Structure knob | Archive source |
|---|---|---|---|
| Mycelium Relay | Ghost Veins → Ember Truffles | Extend the illuminated forks through the mycelium. | Fork Truchet |
| Reef Engine | Antler Reef → Tube Choir | Extend the tips of the reef and its fluted tubes. | Taste of Noise 7 (Flowers) |
| Glass Hive | Amber Vault → Ice Nursery | Change cell size and the spacing of the ice nursery. | Glass Fractal Flight Twist |
| Spore Fleet | Sailing Seeds → Rootfall | Open the seed sails and lengthen the roots. | Ethereal Waves – Star |

[The four original sweeps](review/Alien%20Biology.jpg) · [Original, blended and archive through Magic](review/Archive%20Alien%20Biology.jpg)

### Orbital Machines

| Scene | Opposite down → up | Structure knob | Archive source |
|---|---|---|---|
| Asteroid Foundry | Slag Crucible → Orbital Saw | Open the ore faults and adjust the cutting assembly. | Rhodium Liquid Carbon |
| Gravity Loom | Taut Weft → Falling Warp | Adjust ribbon width and slack as the weave falls apart. | The Weave |
| Ion Choir | Brass Choir → Singing Electrodes | Spread the pipe ranks and open the arc gap. | Ring Lattice Godrays |
| Clockwork Eclipse | Cut Escapement → Diamond Ring | Part the gear train around the eclipsed sun. | Chains |

[The four original sweeps](review/Orbital%20Machines.jpg) · [Original, blended and archive through Magic](review/Archive%20Orbital%20Machines.jpg)

### Material Collisions

| Scene | Opposite down → up | Structure knob | Archive source |
|---|---|---|---|
| Lava Ballet | Basalt Delta → Organza Ballet | Open the pleats under the travelling bass ripple. | Procedural Fire |
| Paper Comet | Celestial Atlas → Cinder Tail | Fan the engraved pages and widen the comet tail. | Fireball |
| Velvet Radar | Jacquard Curtain → Phosphor Sweep | Open the velvet and lengthen the radar echoes. | Carbon Lattice |
| Porcelain Storm | Willow Bowl → Kintsugi Squall | Pull the twenty fitted shards of the bowl apart. | Polyhedral Lens |

[The four original sweeps](review/Material%20Collisions.jpg) · [Original, blended and archive through Magic](review/Archive%20Material%20Collisions.jpg)

## Visual soundcheck

The three columns on each archive sheet are real Magic program frames captured at one held clock. Each row uses the same route, camera, colour, Opposite position and silent input. Both endpoints were checked against a second native rendering of the corresponding shader. That check caught a black Ion Choir frame during development. The corrected live result shows both electrode banks. At half mix, the projected lattice still has less contrast than the silhouette on its own.

The 140-second musical score uses seven seconds per scene. The five bank excerpts are “Stayin Alive” (Afro Disco Mix), “Goliath”, “Renaissance”, “The Pull” and “Your Mind” (Massano & Doriann Remix). Every cue traverses its opposite and brings the archive fully forward. Supernova is played in Hyperdrive and Ion Choir. All 3,360 frames of the final take decoded. Zero frames met the black-picture threshold, including the Ion Choir sweep. The listening copy uses the samples sent to BlackHole, aligned to the Syphon recording using the Core Audio playback timestamp. [Held-clock measurements](review/Archive%20proof.json) · [Music and visibility measurements](review/Performance.json)

## Archive credits

For the strongest mixed images, try **Trench Run / Pixel Tunnel** and **Glass Hive / Glass Fractal Flight Twist** first. The tunnel follows the station walls into their square exit. The fractured glass catches the existing cell edges in cyan and violet. Under **Gravity Loom**, bright bands cross the weave while its over-under gaps remain open.

The 20 archive generators are ports of 20 distinct files in the local synesthesia-visuals collection. Each manifest gives the source path, exact SHA-256, author credit, adaptation and source notice. The Magic ports are bundled alongside these manifests. Seven bareimage ports carry CC BY-NC-SA 3.0 notices. Five other files carry a whole-work MIT or CC0 notice. For the remaining eight, the collection does not state a whole-work license. Retain the source notices and check permissions for public or paid use. All twenty original scenes are playable with Archive Mix down.

[Space and astronomy credits](archive/space-sources.json) · [Biology and machine credits](archive/life-sources.json) · [Machine and material credits](archive/material-sources.json)

The suspended gas refinery and binary desert draw on the visual setting of the films. The shepherd moon and its disturbed ring lanes draw on Cassini imagery. [Star Wars Databank — Cloud City](https://www.starwars.com/databank/cloud-city) · [NASA — Cassini ring science](https://science.nasa.gov/mission/cassini/science/rings/)
