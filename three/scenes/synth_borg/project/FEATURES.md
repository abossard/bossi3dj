# SYNTH-BORG in Three.js: the feature set

One row for each feature. A feature is one thing that a viewer or the performer can see, or can control: a control row, a view, a part of the city form, a detail level, a surface kind, a light kind, a part of the air or the weather, a moving part, an event kind, a lens part.

Check: `.venv/bin/python three/scenes/synth_borg/tools/feature_check.py`. It fails when a source entry has no row here, or when a row names no item of [TODO.md](TODO.md) or [TODO.DONE.md](TODO.DONE.md). It prints how many features are `done`. The city is complete when `feature_check.py --complete` passes.

## How to read a row

- **Source**: the keys in the form `kind:name` are the source entries that the check counts (`control`, `event`, `material`, `map`, `light`, `module`, `shot`, `plan`). After the keys: file and line. A file with no folder is in `blender/scenes/synth_borg/`. `plan:<n>` is item n of the old root plan (`git show 3a80cbe4:PLAN.md`).
- **State in Three.js**: `none`, `partial` or `done`, then the evidence and its level. `done` is only for a row whose item is in `TODO.DONE.md`.
- **Item**: the one item that proves the feature.

Evidence levels: 1 is a proof by one command that a reviewer accepted. 2 is a repeatable test, a frame or a log. 3 is code with its line. 4 is the user's word.

Evidence that many rows use:

- **start set**: `scene.js:135` loads the ground, planet and local batches, and `scene.js:149-171` streams the coarse and fine patches. The scene loads no instance batch and no body. Level 3.
- **shell graph**: `look.js:54-62`: one graph for every shell key: albedo, metallic, roughness and one finish map. No relief, no wet coat, no window, no room. Level 3.
- **flat lamp**: `look.js:67-70`: every lamp key is one flat colour times the emission. Level 3.
- **moon only**: `look.js:76-83`: the moon is the only light, with no shadow. Level 3.
- **stored poses**: `frame.js:11-17`: four fixed poses (orbit, high, roof, street). No Director. Level 3.
- **plain shaping**: `shaping.js:25-38`: the core rows and `/vj/city_glow` change exposure, lamp emission, hue, sway and pose. Level 3.
- **unit tests**: `node --test three/scenes/synth_borg/tests/kit_scene.test.mjs`: 46 of 46 pass (run of 2026-12-15, 23:13). Level 2.
- **first look**: `first-look-round1.md`: the judge gave the four development frames 3, 2, 2 and 1 of 5. Level 2.
- **in the package**: the accepted item `city-package` holds the data. Level 1 for the data, not for a picture.
- **in the simulation**: the accepted item `simulation-core`: the JavaScript simulation equals Python `Fabric` for 180 s at seed 1 with the contract defaults. Level 1 for the state, not for a picture.

## Controls

The 25 rows of the Blender scene `borg` and the 6 other core rows of the kit (`osc/contract.json`). Only `/vj/city_glow` names `synth_borg` under `three.scenes` today; 9 more rows come through `core`.

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Light level: fixture strength and charge of the power grid | `control:/vj/level` `runtime.py:193`, `lighting.py:187`, `fabric.py:279` | partial: plain shaping (lamp emission only) | `live-controls` |
| Bass: charge of the power grid | `control:/vj/bass` `fabric.py:279`, `runtime.py:193` | partial: plain shaping (lamp emission only) | `live-controls` |
| Beat: a value for the surfaces | `control:/vj/beat` `runtime.py:195`, `materials.py:474` | partial: plain shaping (lamp emission only) | `live-controls` |
| Hue: turn of the whole palette, by district | `control:/vj/hue` `runtime.py:198`, `materials.py:576-586` | partial: flat lamp (lamp hue only, no district band) | `live-controls` |
| Intensity: brightness of surfaces and lights | `control:/vj/intensity` `runtime.py:193`, `lighting.py:165` | partial: plain shaping (exposure) | `live-controls` |
| Camera speed: pace of every view | `control:/vj/cam_speed` `camera.py:124` | none: no row for `synth_borg`, stored poses | `live-controls` |
| Height: the height of the Approach | `control:/vj/height` `camera.py:38`, `camera.py:150-151` | none: no row for `synth_borg`, stored poses | `live-controls` |
| Stars: brightness of the stars | `control:/vj/stars` `runtime.py:199`, `materials.py:644` | none: no row for `synth_borg`, no sky | `live-controls` |
| Shock trigger: a signal, a shock and particles | `control:/vj/shock` `fabric.py:145-150` | partial: plain shaping (an emission pulse, no signal in the city) | `live-controls` |
| Fog: density of the mist | `control:/vj/fog` `runtime.py:194`, `materials.py:224`, `materials.py:533` | none: no row for `synth_borg`, no air | `live-controls` |
| Haze: mist toward the horizon | `control:/vj/haze` `runtime.py:194` | none: no row for `synth_borg`, no air | `live-controls` |
| Takeover: how long a touch on the page holds a row | `control:/vj/takeover` `server.py:256` | partial: the kit holds the rows of the slot (`three/kit/API.md:85`, level 3) | `live-controls` |
| Energy: speed of the flocks, charge, camera pace | `control:/vj/energy` `fabric.py:234`, `fabric.py:279`, `fabric.py:287`, `camera.py:145` | partial: plain shaping (camera sway only) | `live-controls` |
| Hit trigger: one pulse with no shock | `control:/vj/hit` `fabric.py:145-147` | partial: plain shaping (an emission pulse, no signal in the city) | `live-controls` |
| City view: the Director or one held view | `control:/vj/city_view` `camera.py:123-131` | none: no row for `synth_borg`, stored poses | `live-controls` |
| Rider: the vehicle that Ride follows | `control:/vj/rider` `camera.py:145` | none: no row for `synth_borg` | `live-controls` |
| Traffic: transport speed and demand | `control:/vj/traffic` `fabric.py:239` | partial: `sim/fabric.js:308` reads it (level 3). No row for `synth_borg`, no simulation in the scene | `live-controls` |
| Swarm: density of the gliders | `control:/vj/swarm` `runtime.py:250`, `runtime.py:258` | none: no row for `synth_borg`, no glider | `live-controls` |
| Disrupt trigger: close a busy link | `control:/vj/disrupt` `fabric.py:141-144` | partial: `sim/fabric.js:150` has the cue (level 3). The proved trace holds no closure | `live-controls` |
| Signal trigger: one pulse from the observed station | `control:/vj/signal` `fabric.py:145-150` | partial: `sim/fabric.js:150` has the cue (level 3). No row for `synth_borg` | `live-controls` |
| Resonance: how strongly a pulse passes to the next junction | `control:/vj/resonance` `fabric.py:180-181` | partial: `sim/fabric.js:291` reads it (level 3). No row for `synth_borg` | `live-controls` |
| Memory: how long the windows keep light | `control:/vj/memory` `fabric.py:255` | partial: `sim/fabric.js:331` reads it (level 3). No row for `synth_borg` | `live-controls` |
| Homes: warm light in rooms, bays and cabins | `control:/vj/homes` `runtime.py:196`, `materials.py:552`, `materials.py:568` | none: no row for `synth_borg`, no window light | `live-controls` |
| Rain: intensity of rain and wet reflections | `control:/vj/rain` `runtime.py:196`, `runtime.py:241`, `materials.py:327-392` | none: no row for `synth_borg`, no rain, no wet coat | `live-controls` |
| City glow: light of signs, lamps and transit lines | `control:/vj/city_glow` `runtime.py:196`, `lighting.py:165`, `materials.py:561` | partial: plain shaping (lamp emission). The row names `synth_borg` | `live-controls` |
| Strobe, at most 3 flashes each second | `control:/vj/strobe` `three/kit/API.md:86` | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |
| Cam: select a stored pose | `control:/vj/cam` `three/kit/API.md:86` | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |
| Build of a song | `control:/vj/build` `three/kit/API.md:86` | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |
| Breakdown of a song | `control:/vj/breakdown` `three/kit/API.md:86` | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |
| Drop trigger | `control:/vj/drop` `three/kit/API.md:86` | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |
| Drop envelope | `control:/vj/drop_env` `three/kit/API.md:86` | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |

## Views and camera

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Director: the automatic choice of the next view | `shot:Director` `module:camera` `camera.py:133-142` | done: in the port (`director/proof/review-1.md`, level 1) | `director` |
| View Orbit | `shot:Orbit` `camera.py:33-36` | none: stored poses (one fixed orbit pose) | `views` |
| View Approach: one descent from orbit to Night Exchange and back | `shot:Approach` `plan:14a.3` `camera.py:20-28`, `camera.py:147-151` | none: stored poses. The pose `high` is not on the path (`approach/proof/STAGE1.md` section 5, row 9) | `approach` |
| View Night Exchange | `shot:Night Exchange` `camera.py:39-48` | none: stored poses | `views` |
| View Ride: a spring rig that follows one vehicle | `shot:Ride` `camera.py:84-119` | none: stored poses, no vehicle | `views` |
| View Street | `shot:Street` `camera.py:49-50` | none: stored poses (one fixed street pose) | `views` |
| View Platform | `shot:Platform` `camera.py:51-52` | none: stored poses | `views` |
| View Swarm: follows the centre of one flock | `shot:Swarm` `camera.py:53-61` | none: stored poses, no glider | `views` |
| View Skyline: around the highest tower | `shot:Skyline` `camera.py:62-69` | none: stored poses | `views` |
| View Power grid: high above the city | `shot:Power grid` `camera.py:70` | none: stored poses | `views` |
| Steady lens: a pulse changes no focal length | `plan:7` `camera.py:28-70` (each view gives a fixed lens) | done: in the port (`director/proof/review-1.md`, level 1) | `director` |
| Ride camera stays out of the blocks | `camera.py:112-119` | done: in the port (`director/proof/review-1.md`, level 1) | `director` |
| Heavier flight and tracking, thrust after the light | `plan:15` `docs/synth-borg.md:134-143`, `camera.py:105-111` | none: no camera rig | `camera-weight` |
| Subject choice by interest, with free sight lines | `plan:17` `docs/synth-borg.md:191-197` | none: no Director | `subject-choice` |
| Free flight: a pose from outside the Director | `plan:10a` `runtime.py:151-164`, `runtime.py:290` | none: stored poses | `free-flight` |
| Two starts give different pictures on the same geography | `docs/synth-borg.md:36`, `fabric.py:46` | none: no simulation in the scene | `views` |

## City form

The batches of the package (`city-package/proof/PACKAGE.md`, section 3). The scene draws them (start set), but the first look found black areas, and no number says if a part is missing or unlit.

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Ground shell of the whole Planet, poles included | `module:substrate` `substrate.py:9`, `build.py:100-107` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Planet blocks on the six faces, from one settlement history | `module:globe` `module:strata` `plan:10b` `plan:14a.2a` `globe.py:273`, `strata.py:7` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Terraces and the upper city on older walls | `module:terraces` `plan:14a.2b1` `plan:14a.2b2` `terraces.py:215`, `terraces.py:442` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Arterial motorway beds with their lamps | `module:motorway` `motorway.py:219` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Landing avenues between the local wards and the outer terraces | `module:lower_links` `plan:14a.2d` `lower_links.py:639` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Rim: the seam between the local city and the sphere | `module:seam` `seam.py:198` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Fine patches near the camera: parcels, arcades and canyon banks | `module:precinct` `module:streetside` `module:headland` `plan:10c` `neighbourhood.py:18-32` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Coarse patches: five-quad proxies of the parcels | `module:midrise` `midrise.py:34` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Local districts around Night Exchange on the bent street plan | `module:architecture` `module:layout` `architecture.py:99`, `architecture.py:140`, `architecture.py:496`, `layout.py:24` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Covered streets: avenues, platforms, tunnels with ribs and pillars, the old quarter | `plan:12` `architecture.py:241`, `architecture.py:311`, `architecture.py:372`, `architecture.py:409` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Upper city surface: wards, crossings, forums, banks and civic halls on older roofs | `module:wards` `module:roofscape` `module:surface_city` `module:relief` `plan:14a.1` `plan:14a.2` `plan:14a.2b` `wards.py:32`, `roofscape.py:281`, `surface_city.py:124`, `relief.py:29` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Roof compounds and occupied street edges on the roofs | `module:roofline` `module:frontage` `roofline.py:7`, `frontage.py:7` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| High city: inhabited towers several kilometres high, with crossings | `module:high_city` `plan:11` `high_city.py:215` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Night Exchange: drum, decks, canopy, platform and liftways | `module:exchange` `exchange.py:541`, `build.py:234` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Promenade: the walk from the platform to the lifts and the market | `module:transfer` `plan:14a.2c` `transfer.py:105` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |
| Supports: braces, piers and mounts, so that every fixed part reaches the ground | `module:supports` `plan:10` `supports.py:345`, `build.py:228-229` | done: in the scene (`geometry-coverage/proof/review-1.md`, level 1) | `geometry-coverage` |

## Detail levels

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Ground, planet, coarse, fine and local levels in one picture | `city-package/proof/PACKAGE.md` section 3 | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |
| Streaming: the patches near the camera load into fixed slots | `module:neighbourhood` `neighbourhood.py:82-170` | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |
| Planet batches hide behind the horizon | `build.py:117-124`, `neighbourhood.py:147-150` | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |
| Equal light flux of a district at each detail level | `light:emission` `city-package/proof/PACKAGE.md` section 6.5 | none: no measure in the scene | `approach` |
| No visible step at a detail switch | `project/BRIEF.md` section 5 | none: no measure in the scene | `approach` |
| Stable picture from 0.18 m to 180 km | `runtime.py:190`, `build.py:300` | done: in the scene (`planet-scale/proof/review-1.md`, level 1) | `planet-scale` |

## Surfaces

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Finish maps in metres from one seed: alloy, plates, paving | `map:alloy` `map:plates` `map:paving` `module:surface` `plan:2` `plan:22` `surface.py:111`, `materials.py:311-313` | partial: shell graph (`look.js:11`, `look.js:56-58`) | `materials` |
| Surface relief: plate edges, rivets, road grain | `plan:3` `materials.py:349-370` | none: shell graph | `materials` |
| Dirt, stains and streaks | `map:cloud` `surface.py:92`, `materials.py:314`, `materials.py:333-340` | none: shell graph | `materials` |
| Facades with window sheets, panes and trim | `material:tower` `material:industrial` `map:windows` `module:materials` `materials.py:564-575`, `materials.py:378-387` | partial: shell graph (flat wall, no window, no window light: `approach/proof/STAGE1.md` section 5, row 3) | `materials` |
| Rooms behind the windows, with a cheap recess for dark and far panes | `map:rooms` `plan:5` `plan:14b` `materials.py:262-288`, `surface.py:195` | none: shell graph | `materials` |
| Road surfaces with ruts, joints and kerb pools | `material:street` `material:pavement` `material:express` `plan:14` `materials.py:319-338`, `materials.py:359-367` | partial: shell graph. First look: "flat mottled noise texture" | `materials` |
| Deck, roof and panel plates with inset service panels | `material:deck` `material:roof` `material:panel` `map:service` `materials.py:352-358`, `materials.py:394-406` | partial: shell graph | `materials` |
| Metal and paint with worn edges | `material:hull` `material:iron` `material:edge` `material:brass` `material:black` `material:metal` `material:ivory` `materials.py:339-344`, `surface.py:5-24` | partial: shell graph | `materials` |
| Glass | `material:glass` `materials.py:407-409` | partial: shell graph | `materials` |
| Cloth with sheen | `material:cloth` `material:umber` `materials.py:410-412`, `materials.py:420` | partial: shell graph | `materials` |
| Wet coat: damp, pools in low places, ripple rings, beads | `map:water` `materials.py:318-332`, `materials.py:371-392` | none: shell graph | `materials` |
| Sealed lamp glass with lens relief | `material:amber` `material:bay` `material:blue` `material:cabin` `material:cyan` `material:headlamp` `material:magenta` `material:route` `material:service` `material:tail` `material:white` `map:lens` `materials.py:291-303` | partial: flat lamp | `materials` |
| Coarse blocks with window light and roof lights | `material:mass` `materials.py:477-489` | partial: shell graph (no window light on the coarse level) | `materials` |
| Planet ground: service deck with copper and cyan lights | `material:planet` `materials.py:428-446`, `materials.py:508-511` | partial: shell graph (plates map only) | `materials` |

## Lights

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Moonlight | `light:fixtures/Moonlight` `build.py:213-217` | partial: moon only | `lighting` |
| Platform lights of Night Exchange | `light:fixtures/Door light` `light:fixtures/Canopy` `light:fixtures/Apron` `light:fixtures/Lift` `light:fixtures/Cabin light` `light:fixtures/Terminal` `module:lighting` `plan:4` `lighting.py:46-52` | none: moon only | `lighting` |
| Street level strips: arcade, market, kerb, cutting | `light:fixtures/Arcade` `light:fixtures/Market` `light:fixtures/Kerb` `light:fixtures/Cutting` `lighting.py:53-59`, `lighting.py:75-82` | none: moon only | `lighting` |
| Elevated strips: viaduct, gantry, roofline, amber trim | `light:fixtures/Viaduct` `light:fixtures/Gantry` `light:fixtures/Roofline` `light:fixtures/Amber trim` `lighting.py:60-67` | none: moon only | `lighting` |
| Tunnel lights: inspection strips and ceiling lights | `light:fixtures/Inspection` `light:fixtures/Tunnel` `lighting.py:68-80` | none: moon only | `lighting` |
| Forum rings, arrival arches and forum lobbies | `light:fixtures/Forum` `light:fixtures/Arrival arch` `light:fixtures/Forum lobby` `lighting.py:83-94` | none: moon only | `lighting` |
| Market foyer, market rails and lift doors | `light:fixtures/Foyer canopy` `light:fixtures/Foyer door` `light:fixtures/Foyer interior` `light:fixtures/Market rail` `light:fixtures/Lift door` `lighting.py:95-108` | none: moon only | `lighting` |
| Lamp pools: the 18 lamps nearest to the camera light the ground | `light:fixtures/Terrace` `lighting.py:109-114`, `lighting.py:163-182` | none: moon only | `lighting` |
| Lamp posts of the roof streets (7,780) | `light:posts` `roofscape.py:240-278`, `lighting.py:126-137` | none: in the package, moon only | `lighting` |
| Lamp sockets of the fine patches and the landings | `light:sockets` `neighbourhood.py:60-78`, `lighting.py:154-156` | none: in the package, moon only | `lighting` |
| Lamp runs of the streets (344) | `light:runs` `section.py:72-86` | partial: the lamp polygons show as flat lamp. The runs light nothing | `lighting` |
| Indirect street light from the bounce atlas | `light:bounce` `module:irradiance` `irradiance.py:58-78`, `materials.py:192-211`, `materials.py:413-417` | none: in the package, shell graph | `lighting` |
| Light wave from junction to junction through windows and street lamps, in 5 circuits | `event:signal` `event:pulse` `map:survey` `module:fabric` `plan:8` `fabric.py:109-136`, `fabric.py:159-183`, `runtime.py:191-202`, `materials.py:173-178` | partial: in the simulation (12,558 pulse and 90 signal events). No light field in the scene | `lighting` |
| Shadows of fixtures, with contact shadows under vehicles and people | `build.py:190-192`, `lighting.py:46-50` (the `shadow` flag of a fixture) | none: moon only. First look: "missing contact shadows" was a fault of the old scene too | `lighting` |
| Reflections of lamps, door and people in wet surfaces | `plan:3` `build.py:193-198` | none: no reflection pass in the scene | `lighting` |
| Bloom of bright lamps | `module:build` `build.py:156-170` | none: `kit-scene/proof/HANDOVER.md` ("bloom is off on purpose") | `lighting` |
| Far lights from orbit, from the real lamp and window polygons | `light:orbital` `module:beacons` `module:atlas` `plan:9` `beacons.py:50-102`, `materials.py:455-463` | done: in the scene (`far-lights/proof/review-2.md`, level 1) | `far-lights` |
| District light: far light on roofs and walls of each district | `map:relief` `materials.py:236-259`, `materials.py:31-37` | done: in the scene (`far-lights/proof/review-2.md`, level 1) | `far-lights` |
| Street glow from a distance, broken into lamps, pools and dark gaps | `map:guide` `atlas.py:301`, `materials.py:591-608` | done: in the scene (`far-lights/proof/review-2.md`, level 1) | `far-lights` |
| Night blocks: courtyards, roof lights and service roads for a far viewer | `map:night_blocks` `substrate.py:70` (no material of the old city reads it: `PACKAGE.md` section 8) | done: in the scene (`far-lights/proof/review-2.md`, level 1) | `far-lights` |

## Air and weather

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Limb: haze at the edge of the Planet and a broken cloud deck | `material:limb` `materials.py:513-539`, `build.py:223` | none: start set (no body). First look: "ragged, spiky limb" | `atmosphere` |
| Distance mist, light-absorbing smog and a low fog layer at the street | `plan:19` `materials.py:219-234`, `docs/synth-borg.md:257-262` | none: shell graph | `atmosphere` |
| Night sky: stars and mist at the horizon | `materials.py:624-647` | none: no sky in the scene | `atmosphere` |
| Companion planets Relay and Ember, dimmed by the air | `material:relay` `material:ember` `map:network` `build.py:224-225`, `runtime.py:172-175`, `materials.py:490-507` | none: start set (no body) | `atmosphere` |
| Rain that falls in the world, with wind, parallax and light response | `material:rain` `plan:18` `runtime.py:240-248`, `docs/synth-borg.md:171` | none: no rain in the scene | `rain` |
| Splash rings where drops land | `docs/synth-borg.md:171` ("Impacts disturb the wet surface"), `materials.py:373-376` | none: no rain in the scene | `rain` |
| Shelter: roofs of the city section keep rain out and paving drier | `module:section` `plan:6` `section.py:154-174` | none: in the package (`section.json`), no reader | `rain` |
| Steam from the street vents after a local surge | `section.py:118-126`, `catalog.py:409`, `docs/synth-borg.md:266` | none: no steam in the scene. The old city had none | `steam` |
| Dark smoke from the working stacks, with the wind | `high_city.py:204-213`, `catalog.py:315`, `docs/synth-borg.md:266` | none: no smoke in the scene. The old city had none | `steam` |

## Moving parts and events

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Fixed step of 1/30 s, interpolated for the picture | `fabric.py:20`, `fabric.py:235-238` | done: in the simulation (`simulation-core/proof/review-1.md`, level 1) | `simulation-core` |
| Traffic: 144 vehicles on lanes with stops, loads and routes | `module:traffic` `traffic.py:272`, `fabric.py:244` | partial: in the simulation. Start set (no instance) | `moving-parts` |
| Vehicle bodies with curved profiles: car, ground, transit, freight | `module:vehicles` `plan:13` `vehicles.py:488`, `build.py:285-293` | none: in the package, start set (no instance) | `moving-parts` |
| Vehicle detail levels 0 to 2 by size on screen | `runtime.py:207-213` | none: start set (no instance) | `moving-parts` |
| Vehicle afterglow: drive and heat brighten the lamps of one vehicle | `runtime.py:203-205`, `materials.py:557-560`, `fabric.py:247-249` | partial: in the simulation. Start set (no instance) | `moving-parts` |
| Vehicle lights on the street: two beams, two brake lamps, one drive glow | `light:fixtures/Left` `light:fixtures/Right` `light:fixtures/Brake Left` `light:fixtures/Brake Right` `light:fixtures/Drive` `lighting.py:115-123`, `lighting.py:192-213` | none: moon only | `moving-parts` |
| Lift cages between street and market, with their car lamps | `light:fixtures/Car lamp` `runtime.py:141-149`, `exchange.py:514` | none: start set (no instance) | `moving-parts` |
| Boarding bridge and shutters: the door opens on an arrival | `event:arrival` `runtime.py:88-98`, `build.py:261-284` | partial: in the simulation (215 arrival events). Start set (no instance) | `moving-parts` |
| Commuters walk to the door with moving limbs | `runtime.py:99-126`, `exchange.py:563-568` | none: start set (no instance) | `moving-parts` |
| Departure: the vehicle leaves with its load | `event:departure` `traffic.py:427` | partial: in the simulation (211 departure events). Start set (no instance) | `moving-parts` |
| Passenger transfer in 8 phases: street, lift, market and back | `event:transfer` `runtime.py:129-140`, `transfer.py:81`, `fabric.py:273-278` | partial: in the simulation (3 transfer events). Start set (no instance) | `moving-parts` |
| Closure and new route: traffic goes around a closed link | `event:closure` `event:reroute` `traffic.py:351`, `traffic.py:373` | partial: in the simulation (9 reroute events, no closure in the proved trace) | `moving-parts` |
| Swarm gliders: 12 flocks of 128 with lamps | `material:swarm` `material:gold` `module:runtime` `runtime.py:249-278`, `build.py:143-153` | partial: in the simulation (flock and swarm positions). Not in the package, not in the scene | `moving-parts` |
| Transfer light: ribbons of light along the streets | `material:transfer` `runtime.py:222-239`, `fabric.py:182` | none: not in the package, not in the scene | `moving-parts` |
| Sparks of an effect: particles, impact, shot, explosion | `event:particles` `event:impact` `event:shot` `event:explosion` `material:spark` `runtime.py:279-288`, `fabric.py:152-157` | none: `sim/fabric.js:166` has the effect (level 3), the proved trace holds none | `moving-parts` |
| Swarm as local Boids with mass | `plan:16` `docs/synth-borg.md:144-150`, `docs/synth-borg.md:280-284`, `fabric.py:189-216` (today a path follower) | none: the old city had none | `swarm-flight` |

## Lens and picture

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Tone mapping (AgX) and exposure | `build.py:186-187` | done: in the scene (`kit-scene/proof/review-2.md`, level 1) | `kit-scene` |
| Anti-aliasing with no pixel crawl | `plan:21` `build.py:188-189`, `docs/synth-borg.md:172` | partial: the kit has FXAA (`three/kit/API.md:108`, level 3). No flicker number | `anti-aliasing` |
| Focus tracking and tilt-shift controls | `plan:20` `docs/synth-borg.md:171` | none: the old city had none | `focus` |
| The look of each height band reaches the target pictures | `plan:1` `plan:23` `project/moodboard/direction-2.md` | none: first look | `look-review` |

## Page and delivery

| Feature | Source | State in Three.js | Item |
|---|---|---|---|
| Control page of the slot: faders, holds and trigger pads for every row | `module:server` `server.py:140-167` | partial: the kit page shows the rows of the slot (`three/kit/API.md:24`, level 3): 16 of 31 rows today | `live-controls` |
| Street map and entity catalog on the page | `module:catalog` `catalog.py:169`, `server.py:146-152`, `server.py:194-197` | none: `sim/` holds no catalog | `scene-page` |
| Boarding event of the catalog | `event:boarding` `catalog.py:213` | none: `sim/` holds no catalog | `scene-page` |
| Effect pads on the page: start an effect at an entity | `server.py:156` | none | `scene-page` |
| The host serves the city package to the scene | `kit-scene/proof/HANDOVER.md` | partial: `tools/package_server.py` is a second process | `package-serving` |
| Magic receives the scene through Syphon at 1920 x 1080 | `project/BRIEF.md` section 5 | none: no measure | `delivery` |
| The complete city holds 60 fps at 1920 x 1080 | `plan:25` `docs/synth-borg.md:375-382` | none: the development numbers of four poses are 4.3 to 8.0 ms of scene GPU time at a load of 309 to 360 (`kit-scene/proof/HANDOVER.md`, level 2), with no light and no effect | `optimization` |
| The prepared show holds the city and runs from a moved folder | `plan:24` `PLAN.md` (Acceptance) | none | `show-package` |
