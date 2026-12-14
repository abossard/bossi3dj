# bossi3dj

Run `make studio` and open [Show Studio](http://127.0.0.1:8770/) to preview a project, rebuild it and prepare a show folder. See [soundcheck and handover](docs/studio.md).

[1] Open [SYNTH-BORG](http://127.0.0.1:8770/#borg) to review the live Blender Planet Scene and prepare its show ZIP. Use the [live controller](http://127.0.0.1:9210/) when the scene is on air. See [cameras and OSC](docs/studio.md#synth-borg).

[1] In the Three Show checkout, open [Three Live for Mac](http://127.0.0.1:8770/#native) to prepare 13 live views in one app. Send the view number to `/vj/scene` on local UDP 9201. Open the [drive cutaway](http://127.0.0.1:8770/native/drive), the [83-control OSC map](http://127.0.0.1:8770/native/OSC.txt) or the [Mac guide](docs/studio.md#three-live-for-mac).

Fly Dawn Carrier through the rings in [The Crossing](http://127.0.0.1:8770/films/?scene=crossing&live=1). Watch [Orbital Swarm](http://127.0.0.1:8770/films/?scene=kepler&live=1) or [all four live Swarm variations](http://127.0.0.1:8770/films/?scene=all&live=1). Select **Audio input**, **Open track** or **Magic OSC**. See [live inputs and the native show](docs/studio.md#live-visuals).

In Three Show, open [Planet-scale robots](http://127.0.0.1:8770/machines/) to compare three machines across two rounds. Try **Live test** to load and release each mechanism. The [review notes](studio/machines/review.md) include both camera views and the scores.

Live visuals for music. A 3D scene reacts to the sound, and you mix its picture on a projector or screen. To run a show, read the [handbook](docs/handbook.md).

How it works, in four steps:

1. Music goes into **Magic Music Visuals** (Magic), a VJ program.
2. Magic turns it into about 40 simple numbers, for example *louder*, *bass*, *beat*, *night*, *fog*, *which camera*. Every number is a row in [osc/contract.json](osc/contract.json) and goes out as an OSC message named `/vj/<name>` (OSC is a small network message format).
3. One 3D scene reads the numbers and moves, glows and changes. Two scenes exist: a **Blender** scene and a **Godot** scene. Only one runs at a time, so both listen on the same port, udp 9201.
4. The scene publishes its picture as a **Syphon** video stream (a way for Mac apps to share frames). Magic picks it up, adds effects and mixes the two scenes.

The scenes hold no music logic. Magic decides what the music means, the scenes only take the numbers.

```mermaid
flowchart LR
    A["Music<br/>(audio in)"] --> B["Magic Music Visuals<br/>analyses the music,<br/>makes 38 numbers"]
    B -->|"OSC /vj/*<br/>udp 9201"| C["The running scene"]
    C --- D["Blender<br/>Synthwave Planet"]
    C --- E["Godot<br/>Colossus"]
    D -->|"Syphon<br/>CAM_OUT - Blender"| B
    L["Lighting desk<br/>or QLC+"] -.->|"Art-Net<br/>udp 6454"| D
    E -->|"Syphon<br/>COLOSSUS_OUT"| B
    B --> F["Projector or screen"]
```

| Scene | Engine | Folder | What you see |
|---|---|---|---|
| Synthwave Planet | Blender 5.3 (EEVEE), built by script | [blender/](blender/) | a retro planet with pink and lilac hills, pyramids, water, flamingos, stars and a moon |
| Colossus | Godot 4.7 (Forward+, Metal) | [godot/colossus/](godot/colossus/) | an overcast dusk plain, a giant, and a small figure that climbs it |

## The Blender scene: Synthwave Planet

A whole small planet with a sun, a moon and a star sky. One camera, the Path Camera, flies over it: you pick a path (how it moves), a target (what it looks at) and a height from just over the ground to space. The names are under `/vj/path` and `/vj/target` in [All OSC channels](#all-osc-channels). The music changes the light, the weather and where the camera goes:

- `/vj/night` moves the time of day: 0 is day, 0.25 sunset, 0.5 twilight, 1 night.
- `/vj/fog` sets how dense the fog bank is. Fog has its own colour, glow, size and wind (`/vj/fog_*`).
- `/vj/path`, `/vj/target` and `/vj/height` steer the camera; a change flies over in the fade time `/vj/blend` (0 cuts). `/vj/energy` sets how hard the camera moves.
- A control you touch stays yours for `/vj/takeover` (20 s by default), then the music steers it again.
- The ground is a GPU terrain without edges: `/vj/grid` and `/vj/grid_speed` are for the island scene only.
- `/vj/level`, `/vj/bass` and `/vj/beat` pulse the sun, the pyramid edges and the water glints with the music. `/vj/hue` turns the whole palette.

The full list with ranges is in [osc/CONTROLS.md](osc/CONTROLS.md).

<table>
<tr>
<td width="50%"><img src="docs/images/readme/planet-valley-day.jpg" alt="Day, CAM_0: wide, up the plaza toward the pyramids and the sun (/vj/night 0)."><br><sub><b>Day, <code>CAM_0</code></b>: wide, up the plaza toward the pyramids and the sun (<code>/vj/night</code> 0).</sub></td>
<td width="50%"><img src="docs/images/readme/planet-sunset-valley.jpg" alt="Sunset, CAM_0: the same view at /vj/night 0.3."><br><sub><b>Sunset, <code>CAM_0</code></b>: the same view at <code>/vj/night</code> 0.3.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/images/readme/planet-pyramid-day.jpg" alt="Pyramid hero, CAM_2: close and low in front of the pyramids, by day."><br><sub><b>Pyramid hero, <code>CAM_2</code></b>: close and low in front of the pyramids, by day.</sub></td>
<td width="50%"><img src="docs/images/readme/planet-sunset-pyramid.jpg" alt="Sunset, CAM_2: the same shot at /vj/night 0.3."><br><sub><b>Sunset, <code>CAM_2</code></b>: the same shot at <code>/vj/night</code> 0.3.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/images/readme/planet-pyramid-orbit.jpg" alt="Pyramid orbit, CAM_5: circles the pyramids above the ground; this is one moment of its path."><br><sub><b>Pyramid orbit, <code>CAM_5</code></b>: circles the pyramids above the ground; this is one moment of its path.</sub></td>
<td width="50%"><img src="docs/images/readme/planet-flamingos.jpg" alt="Flamingos, CAM_7: a flock on the lake next to the pyramids, looking toward the sun (/vj/flamingos sets the flock size)."><br><sub><b>Flamingos, <code>CAM_7</code></b>: a flock on the lake next to the pyramids, looking toward the sun (<code>/vj/flamingos</code> sets the flock size).</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/images/readme/planet-river.jpg" alt="River, CAM_8: a river running into the sea, looking downstream."><br><sub><b>River, <code>CAM_8</code></b>: a river running into the sea, looking downstream.</sub></td>
<td width="50%"><img src="docs/images/readme/planet-coast.jpg" alt="Coast, CAM_10: a low pass along a coast with the sea on one side; one moment of its path."><br><sub><b>Coast, <code>CAM_10</code></b>: a low pass along a coast with the sea on one side; one moment of its path.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/images/readme/planet-fog.jpg" alt="Fog, CAM_0: /vj/fog 0.9 by day."><br><sub><b>Fog, <code>CAM_0</code></b>: <code>/vj/fog</code> 0.9 by day.</sub></td>
<td width="50%"><img src="docs/images/readme/planet-orbit.jpg" alt="Orbit, CAM_6: the whole planet in frame with the moon, mostly on its dark side."><br><sub><b>Orbit, <code>CAM_6</code></b>: the whole planet in frame with the moon, mostly on its dark side.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/images/readme/planet-flight-skim.jpg" alt="Flight, CAM_11: the Flight shot at the Skim stage, over the mountains."><br><sub><b>Flight, <code>CAM_11</code></b>: the Flight shot at the Skim stage skimming over the mountains, one moment of its path.</sub></td>
<td width="50%"><sub><b>The Path Camera</b> replaces these shots. The Flight became the path "Follow the land" at a low height. Pictures of the Path Camera follow once it is built.</sub></td>
</tr>
</table>

These are 960x540 grabs of the build before the Path Camera (fixed shots `CAM_0` to `CAM_11`, gone since 2026-11-13), with the clocks frozen, one frame per picture; the controls not named are at their defaults. They show the look; the camera views come back as path and target pairs.

## The Godot scene: Colossus

> Status: parked since 2026-11-11. The scene runs and passes its checks, but its look is not where it should be. State and open tasks: [docs/handover/godot-parked.md](docs/handover/godot-parked.md).

A giant (the Colossus) walks across an overcast plain at dusk. A small figure, the Wanderer, walks up to it and climbs it. The Colossus tries to shake it off, then falls, and a new Colossus appears. One round of this is called an Arc: Approach, Climb, Fall, Reset. The terms are in [GLOSSARY.md](GLOSSARY.md).

The music drives the weight of the scene: `/vj/bass` sets how heavy each footfall is (camera shake, size of the dust), `/vj/beat` times the footfalls, dust puffs and cut points, `/vj/level` is the sun glow through the clouds, `/vj/intensity` the exposure. `/vj/shock` makes the Colossus shake while the Wanderer is on it. Without any OSC the scene runs on its own 90 BPM beat.

<table>
<tr>
<td width="50%"><img src="docs/images/readme/colossus-low-hero-1000m.jpg" alt="Approach, Low Hero: on the long walk, at 1000 m."><br><sub><b>Approach, Low Hero</b>: on the long walk, at 1000 m.</sub></td>
<td width="50%"><img src="docs/images/readme/colossus-low-hero-450m.jpg" alt="Approach, Low Hero: the same walk at 450 m."><br><sub><b>Approach, Low Hero</b>: the same walk at 450 m.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/images/readme/colossus-approach-low-hero.jpg" alt="Approach, Low Hero: a low camera beside the Wanderer, looking up."><br><sub><b>Approach, Low Hero</b>: a low camera beside the Wanderer, looking up.</sub></td>
<td width="50%"><img src="docs/images/readme/colossus-approach-over-shoulder.jpg" alt="Approach, Over Shoulder."><br><sub><b>Approach, Over Shoulder</b>.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/images/readme/colossus-climb-over-shoulder.jpg" alt="Climb, Over Shoulder: past the Wanderer up the Grab Path."><br><sub><b>Climb, Over Shoulder</b>: past the Wanderer up the Grab Path.</sub></td>
<td width="50%"><img src="docs/images/readme/colossus-climb-close-grip.jpg" alt="Climb, Close Grip: close on the hands at a Grab Point."><br><sub><b>Climb, Close Grip</b>: close on the hands at a Grab Point.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/images/readme/colossus-climb-aerial.jpg" alt="Climb, Aerial: circling the Colossus from above."><br><sub><b>Climb, Aerial</b>: circling the Colossus from above.</sub></td>
<td width="50%"><img src="docs/images/readme/colossus-fall-toppling.jpg" alt="Fall: the Colossus toppling."><br><sub><b>Fall</b>: the Colossus toppling.</sub></td>
</tr>
</table>

Single frames from the Godot scene's picture rounds (1280 px; shot and Phase from the file names). The character models are not in the repository (they come from downloads with their own licences); without them the scene runs with stand-ins. See [godot/colossus/assets/MODELS.md](godot/colossus/assets/MODELS.md) for what is needed and how to rebuild them.

## All OSC channels

Any OSC sender can drive a scene: send one float per message to udp 127.0.0.1:9201, for example `/vj/fog 0.8`. A value is 0 to 1 unless the row says otherwise; each scene scales it to its own range. Without Magic you can try every channel by hand on the scene's control page: http://127.0.0.1:9210 for Blender, http://127.0.0.1:9211 for Godot. The table below is made from [osc/contract.json](osc/contract.json) (`make osc-sync`); the exact numbers per scene are in [osc/CONTROLS.md](osc/CONTROLS.md). A picture shows a channel at a low and a high value where one has been taken; an empty cell means none yet.

<!-- osc-manual:begin -->
<details open>
<summary><b>Light and colour</b> (6)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/level` | The sun and its glow get stronger the louder the music is. | 0..1, default 0.5 | Godot, Blender planet and island and borg | <img src="docs/images/readme/osc/level-blender.jpg" width="360" alt="/vj/level, Blender: low | high"><br><sub>Blender, low | high</sub><br><img src="docs/images/readme/osc/level-godot.jpg" width="360" alt="/vj/level, Godot: low | high"><br><sub>Godot, low | high</sub> |
| `/vj/bass` | Bass makes things hit harder: the glowing ground net and waterline in Blender, the shake and dust of each footfall in Godot. | 0..1, default 0 | Godot, Blender planet and island and borg | <img src="docs/images/readme/osc/bass-blender.jpg" width="360" alt="/vj/bass, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/beat` | Pulses on every beat: pyramid edges, stars and water glints in Blender, footfalls and dust puffs in Godot. | 0..1, default 0 | Godot, Blender planet and island and borg | <img src="docs/images/readme/osc/beat-blender.jpg" width="360" alt="/vj/beat, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/hue` | Turns all colours around the colour wheel. | 0..1, default 0 | Blender planet and island and borg | <img src="docs/images/readme/osc/hue-blender.jpg" width="360" alt="/vj/hue, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/intensity` | Makes the whole picture brighter or darker. | 0..1, default 0.5 | Godot, Blender planet and island and borg | <img src="docs/images/readme/osc/intensity-blender.jpg" width="360" alt="/vj/intensity, Blender: low | high"><br><sub>Blender, low | high</sub><br><img src="docs/images/readme/osc/intensity-godot.jpg" width="360" alt="/vj/intensity, Godot: low | high"><br><sub>Godot, low | high</sub> |
| `/vj/strobe` | Flashes the picture to white; higher means a stronger flash. | 0..1, default 0 | Blender | <img src="docs/images/readme/osc/strobe-blender.jpg" width="360" alt="/vj/strobe, Blender: low | high"><br><sub>Blender, low | high</sub> |

</details>

<details>
<summary><b>Song</b> (4)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/build` | Rises while the music builds toward a drop. | 0..1, default 0 | three.js |  |
| `/vj/breakdown` | High in a quiet breakdown, low while the beat drives. | 0..1, default 0 | three.js |  |
| `/vj/drop` | Fires once when the drop hits. | trigger 0..1, default 0 | three.js |  |
| `/vj/drop_env` | Jumps to full when the drop hits and fades out over about six seconds. | 0..1, default 0 | three.js |  |

</details>

<details>
<summary><b>Sky, sun and moon</b> (9)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/sun` | Lifts the sun up the sky and makes it bigger; 0 sinks it below the horizon. | 0..1, default 1 | Blender | <img src="docs/images/readme/osc/sun-blender.jpg" width="360" alt="/vj/sun, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/moon` | Makes the moon bigger or smaller. | 0..1, default 1 | Blender | <img src="docs/images/readme/osc/moon-blender.jpg" width="360" alt="/vj/moon, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/moon_phase` | Changes the shape of the moon from new through half to full. | 0..1, default 1 | Blender | <img src="docs/images/readme/osc/moon_phase-blender.jpg" width="360" alt="/vj/moon_phase, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/stars` | Fades the stars in or out. | 0..1, default 1 | Blender planet and island and borg | <img src="docs/images/readme/osc/stars-blender.jpg" width="360" alt="/vj/stars, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/night` | Turns day into night: 0 is day, a quarter is sunset, half is twilight, 1 is night. | 0..1, default 0 | Blender | <img src="docs/images/readme/osc/night-blender.jpg" width="360" alt="/vj/night, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/nebula` | Fades in the coloured cloud in the night sky. | 0..1, default 1 | Blender | <img src="docs/images/readme/osc/nebula-blender.jpg" width="360" alt="/vj/nebula, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/eclipse` | Lines the moon up with the sun and the planet for an eclipse. | 0..1, default 0 | Blender planet | <img src="docs/images/readme/osc/eclipse-blender.jpg" width="360" alt="/vj/eclipse, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/star_speed` | Makes the stars drift across the sky. | 0..1, default 0 | Blender planet | <img src="docs/images/readme/osc/star_speed-blender.jpg" width="360" alt="/vj/star_speed, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/sun_angle` | Turns the sun behind the planet, from a thin bright crescent (0) to a wide lit side (1). | 0..1, default 0.4 | three.js swarm and native_set |  |

</details>

<details>
<summary><b>Ground, water and things on it</b> (5)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/grid_speed` | Makes the glowing grid on the ground scroll faster. | 0..1, default 0.15 | Blender island |  |
| `/vj/pyramids` | Makes the pyramids rise out of the ground. | 0..1, default 1 | Blender | <img src="docs/images/readme/osc/pyramids-blender.jpg" width="360" alt="/vj/pyramids, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/grid` | Island scene only: shows the real edges of the low-poly ground as a glowing wireframe; the planet has none. | 0..1, default 1 | Blender island |  |
| `/vj/water` | Turns the reflections on the water up or down. | 0..1, default 1 | Blender | <img src="docs/images/readme/osc/water-blender.jpg" width="360" alt="/vj/water, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/flamingos` | Makes the flock of flamingos bigger; 0 hides it. | 0..1, default 1 | Blender | <img src="docs/images/readme/osc/flamingos-blender.jpg" width="360" alt="/vj/flamingos, Blender: low | high"><br><sub>Blender, low | high</sub> |

</details>

<details>
<summary><b>Fog</b> (9)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/fog` | More fog near the ground; at 1 it is dense autumn fog. | 0..1, default 0.35 | Godot, Blender planet and island and borg | <img src="docs/images/readme/osc/fog-blender.jpg" width="360" alt="/vj/fog, Blender: low | high"><br><sub>Blender, low | high</sub><br><img src="docs/images/readme/osc/fog-godot.jpg" width="360" alt="/vj/fog, Godot: low | high"><br><sub>Godot, low | high</sub> |
| `/vj/fog_height` | Makes the fog bank taller or lower. | 0..1, default 0.41 | both | <img src="docs/images/readme/osc/fog_height-blender.jpg" width="360" alt="/vj/fog_height, Blender: low | high"><br><sub>Blender, low | high</sub><br><img src="docs/images/readme/osc/fog_height-godot.jpg" width="360" alt="/vj/fog_height, Godot: low | high"><br><sub>Godot, low | high</sub> |
| `/vj/fog_glow` | Makes the fog glow by itself. | 0..1, default 0.3 | Blender | <img src="docs/images/readme/osc/fog_glow-blender.jpg" width="360" alt="/vj/fog_glow, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/fog_hue` | Tints the fog pink, violet or cyan. | 0..1, default 0 | Blender | <img src="docs/images/readme/osc/fog_hue-blender.jpg" width="360" alt="/vj/fog_hue, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/fog_noise` | Makes the fog patchier. | 0..1, default 0.6 | Blender | <img src="docs/images/readme/osc/fog_noise-blender.jpg" width="360" alt="/vj/fog_noise, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/fog_scale` | Makes the fog clouds bigger or smaller. | 0..1, default 0.25 | Blender | <img src="docs/images/readme/osc/fog_scale-blender.jpg" width="360" alt="/vj/fog_scale, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/fog_speed` | Makes the wind push the fog along faster. | 0..1, default 0.25 | Blender | <img src="docs/images/readme/osc/fog_speed-blender.jpg" width="360" alt="/vj/fog_speed, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/fog_beat` | Makes the fog pump with the beat. | 0..1, default 0.5 | Blender | <img src="docs/images/readme/osc/fog_beat-blender.jpg" width="360" alt="/vj/fog_beat, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/haze` | Adds or removes the soft haze toward the horizon. | 0..1, default 1 | Godot, Blender planet and island and borg | <img src="docs/images/readme/osc/haze-blender.jpg" width="360" alt="/vj/haze, Blender: low | high"><br><sub>Blender, low | high</sub><br><img src="docs/images/readme/osc/haze-godot.jpg" width="360" alt="/vj/haze, Godot: low | high"><br><sub>Godot, low | high</sub> |

</details>

<details>
<summary><b>Camera</b> (14)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/cam` | Cuts to camera number N; 0 is the first shot. | integer 0..11, default 0 | Godot, Blender island | <img src="docs/images/readme/osc/cam-blender.jpg" width="360" alt="/vj/cam, Blender: the shots"><br><sub>Blender, the shots</sub><br><img src="docs/images/readme/osc/cam-godot.jpg" width="360" alt="/vj/cam, Godot: the shots"><br><sub>Godot, the shots</sub> |
| `/vj/cam_speed` | Makes the camera drift and fly faster or slower. | 0..1, default 0.25 | Blender planet and island and borg | <img src="docs/images/readme/osc/cam_speed-blender.jpg" width="360" alt="/vj/cam_speed, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/path` | Picks how the camera moves: 0 orbit the target, 1 follow the land, 2 rise and descend, 3 vantage with a slow push. | integer 0..3, default 0 | Blender planet |  |
| `/vj/target` | Picks what the camera looks at: 0 pyramids, 1 lake, 2 river, 3 coast, 4 moon, 5 sun, 6 planet. | integer 0..6, default 0 | Blender planet |  |
| `/vj/height` | Lifts the camera from just over the ground (0) to space with the whole Planet in frame (1). | 0..1, default 0.3 | Blender planet and borg |  |
| `/vj/blend` | How long a change of path or target flies; 0 cuts at once. | 0..1, default 0.5 | Blender planet | <img src="docs/images/readme/osc/blend-blender.jpg" width="360" alt="/vj/blend, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/takeover` | How long a control you touched stays yours before the music steers it again. | 0..1, default 0.33 | Blender planet and island and borg |  |
| `/vj/energy` | Makes the camera move harder, from a slow wide glide to faster, tighter moves. | 0..1, default 0.3 | Blender planet and borg | <img src="docs/images/readme/osc/energy-blender.jpg" width="360" alt="/vj/energy, Blender: low | high"><br><sub>Blender, low | high</sub> |
| `/vj/orbit` | Moves the camera from a close skim over the rings (0) to the whole planet and its rings in frame (1). | 0..1, default 0.35 | three.js swarm and native_set |  |
| `/vj/scene` | Cuts to a live view in Three Live. The Crossing is 0. Gravity Lattice is 12. | integer 0..12, default 0 | three.js native_set |  |
| `/vj/flight_auto` | 1 starts each crossing automatically. 0 waits at the landing site for Launch or Drop. | integer 0..1, default 1 | three.js native_set |  |
| `/vj/gravity_x` | Moves the pull point across Orbital Swarm from the left edge to the right edge. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/gravity_y` | Moves the pull point across Orbital Swarm from the top edge to the bottom edge. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/gravity` | 1 attracts the nearby fragments in Orbital Swarm. 0 releases them in a wave. | integer 0..1, default 0 | three.js native_set |  |

**Cameras for `/vj/cam`**: the number picks the shot.

*Godot, Colossus*

| Number | Name | What it shows | Picture |
|---|---|---|---|
| 0 | Scale Wide | A telephoto view from behind the Wanderer that shows the Colossus towering over him; used on the Approach and at the start of the Fall. | <img src="docs/images/readme/osc/cam-godot-0.jpg" width="200" alt="godot, shot 0"> |
| 1 | Low Hero | A low camera beside the Wanderer on the plain, looking up at the Colossus; used on the Approach and now and then on the Climb. | <img src="docs/images/readme/osc/cam-godot-1.jpg" width="200" alt="godot, shot 1"> |
| 2 | Over Shoulder | Looks from the Colossus's surface past the Wanderer up the Grab Path; used on the Climb. | <img src="docs/images/readme/osc/cam-godot-2.jpg" width="200" alt="godot, shot 2"> |
| 3 | Close Grip | Close on the Wanderer's hands at a Grab Point; used on the Climb, cut to at every Shake, and on the Fall. | <img src="docs/images/readme/osc/cam-godot-3.jpg" width="200" alt="godot, shot 3"> |
| 4 | Aerial | Circles the Colossus from above; cut to at a drop. | <img src="docs/images/readme/osc/cam-godot-4.jpg" width="200" alt="godot, shot 4"> |


</details>

<details>
<summary><b>Triggers</b> (5)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/shock` | A shock wave runs over the land once; in Godot the giant shakes while the Wanderer is on it. | trigger 0..1.5, default 0 | Godot, Blender planet and island and borg | <img src="docs/images/readme/osc/shock-blender.jpg" width="360" alt="/vj/shock, Blender: before | during"><br><sub>Blender, before | during</sub><br><img src="docs/images/readme/osc/shock-godot.jpg" width="360" alt="/vj/shock, Godot: before | during"><br><sub>Godot, before | during</sub> |
| `/vj/meteor` | A shooting star crosses the sky. | trigger 0..1, default 0 | Blender | <img src="docs/images/readme/osc/meteor-blender.jpg" width="360" alt="/vj/meteor, Blender: before | during"><br><sub>Blender, before | during</sub> |
| `/vj/hit` | A quick surge of speed with a wide-angle kick on the camera. | trigger 0..1, default 0 | Blender planet and borg | <img src="docs/images/readme/osc/hit-blender.jpg" width="360" alt="/vj/hit, Blender: before | during"><br><sub>Blender, before | during</sub> |
| `/vj/launch` | Starts a crossing from the ground. The bird continues its route if it is already flying. | trigger 0..1, default 0 | three.js native_set |  |
| `/vj/pulse` | Sends a short impulse through the current scene without changing the flight schedule. | trigger 0..1, default 0 | three.js native_set |  |

</details>

<details>
<summary><b>Gravity Lattice</b> (5)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/shear` | Pulls the slab towers apart into floating, cantilevered blocks; 0 keeps them solid. | 0..1, default 0.15 | three.js gravity_lattice and native_set |  |
| `/vj/collapse` | Lets slabs break loose and fall in a wave down the towers, then stack back. | 0..1, default 0 | three.js gravity_lattice and native_set |  |
| `/vj/datum` | Moves the thin blue light plane up and down the chasm between the towers. | 0..1, default 0.5 | three.js gravity_lattice and native_set |  |
| `/vj/glow` | Makes the blue light plane and the edges it lights brighter. | 0..1, default 0.4 | three.js gravity_lattice and native_set |  |
| `/vj/key` | Swings the main light across the towers, from grazing left (0) to grazing right (1). | 0..1, default 0.35 | three.js gravity_lattice and native_set |  |

</details>

<details>
<summary><b>Lens</b> (9)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/post` | Switches the lens, light effects and colour grade off or on. | integer 0..1, default 1 | three.js native_set |  |
| `/vj/zoom` | Changes focal length from 0.71 to 1.41 times the camera lens. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/autofocus` | Tracks the subject or uses the manual focus distance. | integer 0..1, default 1 | three.js native_set |  |
| `/vj/focus` | Sets manual focus from one quarter to four times the subject distance. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/aperture` | Opens the iris for shallow focus. At zero the whole depth stays sharp. | 0..1, default 0.29 | three.js native_set |  |
| `/vj/iris` | Sets the shape of out-of-focus highlights. | integer 0..4, default 1 | three.js native_set |  |
| `/vj/anamorphic` | Stretches out-of-focus highlights along the vertical axis. | 0..1, default 0.21 | three.js native_set |  |
| `/vj/distortion` | Bends the lens from barrel to pincushion. Centre is neutral. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/fringe` | Separates red and blue at the edge of the lens. | 0..1, default 0.13 | three.js native_set |  |

</details>

<details>
<summary><b>Light effects</b> (8)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/bloom` | Sets the intensity of the soft glow around bright detail. | 0..1, default 0.42 | three.js native_set |  |
| `/vj/bloom_radius` | Sets the spread of light across the image. | 0..1, default 0.44 | three.js native_set |  |
| `/vj/threshold` | Selects which highlights can glow. | 0..1, default 0.43 | three.js native_set |  |
| `/vj/flare` | Reflects bright light sources across the optical centre. | 0..1, default 0.23 | three.js native_set |  |
| `/vj/streak` | Draws horizontal streaks from hot light sources. | 0..1, default 0.24 | three.js native_set |  |
| `/vj/mist` | Scatters light with distance from the camera. | 0..1, default 0.085 | three.js native_set |  |
| `/vj/diffusion` | Softens highlights near their original position. | 0..1, default 0.13 | three.js native_set |  |
| `/vj/halation` | Adds a warm fringe to bright edges. | 0..1, default 0.18 | three.js native_set |  |

</details>

<details>
<summary><b>Colour grade</b> (11)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/grade` | Selects a colour response for shadows, midtones and highlights. | integer 0..7, default 1 | three.js native_set |  |
| `/vj/grade_mix` | Blends the selected colour response into the image. | 0..1, default 0.6 | three.js native_set |  |
| `/vj/exposure` | Adjusts the exposure from minus two to plus two stops. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/contrast` | Sets contrast around middle grey. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/saturation` | Changes colour from monochrome to twice the original saturation. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/temperature` | Moves the white balance from cool to warm. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/tint` | Moves the white balance from green to magenta. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/lift` | Raises or lowers the black level. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/shoulder` | Compresses bright peaks before the display transform. | 0..1, default 0.28 | three.js native_set |  |
| `/vj/vignette` | Darkens the corners of the lens. | 0..1, default 0.24 | three.js native_set |  |
| `/vj/grain` | Adds fine grain to the midtones. | 0..1, default 0.09 | three.js native_set |  |

</details>

<details>
<summary><b>Pulse effects</b> (8)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/pulse_power` | Sets the energy requested by one Pulse. | 0..1, default 0.8 | three.js native_set |  |
| `/vj/sparks` | Sets the strength of hot particles thrown from the emitters. | 0..1, default 0.83 | three.js native_set |  |
| `/vj/lasers` | Sets the brightness of the stage light beams. | 0..1, default 0.66 | three.js native_set |  |
| `/vj/beam_spread` | Spreads the beams across a wider angle. | 0..1, default 0.58 | three.js native_set |  |
| `/vj/fire` | Controls the orange flame in the exhaust. | 0..1, default 0.77 | three.js native_set |  |
| `/vj/breath` | Sets the density of cool suspended vapour. | 0..1, default 0.76 | three.js native_set |  |
| `/vj/afterglow` | Extends the light and ember trails after the pulse. | 0..1, default 0.65 | three.js native_set |  |
| `/vj/pulse_hue` | Changes the colour of the light beams and charged particles. | 0..1, default 0.48 | three.js native_set |  |

</details>

<details>
<summary><b>Drive</b> (11)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/time_scale` | Sets scene speed. Zero holds motion, 0.5 gives normal speed and 1 gives double speed. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/collector` | Opens the collector that charges the flywheel. | 0..1, default 0.72 | three.js native_set |  |
| `/vj/throttle` | Draws power from the flywheel to raise fluid pressure. | 0..1, default 0.58 | three.js native_set |  |
| `/vj/cooling` | Increases heat loss through the wings. | 0..1, default 0.67 | three.js native_set |  |
| `/vj/cadence` | Sets the rate of the wing cycle in flight. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/stroke` | Sets the travel of each wing under pressure. | 0..1, default 0.58 | three.js native_set |  |
| `/vj/bank` | Tilts the bird to either side in flight. Centre is neutral. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/wing_spread` | Opens the outer blades during flight or a walking display. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/stride` | Changes the speed of walking and surface rotation together. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/head_tilt` | Raises or lowers the beak. | 0..1, default 0.5 | three.js native_set |  |
| `/vj/respiration` | Adjusts the rate of the return pump and the breathing motion. | 0..1, default 0.5 | three.js native_set |  |

</details>

<details>
<summary><b>Skin</b> (6)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/tissue` | Reveals moving fluid and broad cells under the plates. | 0..1, default 0.65 | three.js native_set |  |
| `/vj/wetness` | Sets the strength of reflections on the liquid film. | 0..1, default 0.78 | three.js native_set |  |
| `/vj/skin_scale` | Changes the size of cells on the surface. | 0..1, default 0.6 | three.js native_set |  |
| `/vj/flow` | Sets the speed of fluid moving under the skin. | 0..1, default 0.52 | three.js native_set |  |
| `/vj/veins` | Controls the light in the channels that carry each pressure pulse. | 0..1, default 0.68 | three.js native_set |  |
| `/vj/iridescence` | Changes the angle-dependent colour of the wet film. | 0..1, default 0.5 | three.js native_set |  |

</details>

<details>
<summary><b>SYNTH-BORG</b> (11)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/city_view` | Choose the Director or hold an individual view of the city. | integer 0..9, default 0 | Blender borg |  |
| `/vj/rider` | Follow a specific vehicle by its fleet number. | integer 0..143, default 0 | Blender borg |  |
| `/vj/traffic` | Set transport speed and demand on the city network. | 0..1, default 0.47 | Blender borg |  |
| `/vj/swarm` | Set the density of light carriers that travel around the transit lanes. | 0..1, default 0.58 | Blender borg |  |
| `/vj/disrupt` | Close a busy link temporarily and let traffic find another route. | trigger 0..1, default 0 | Blender borg |  |
| `/vj/signal` | Send one pulse from the station under observation. | trigger 0..1, default 0 | Blender borg |  |
| `/vj/resonance` | Set how strongly neighbouring blocks respond to incoming light. | 0..1, default 0.61 | Blender borg |  |
| `/vj/memory` | Set how long the windows keep light after a wave. | 0..1, default 0.64 | Blender borg |  |
| `/vj/homes` | Set the strength of warm light in occupied rooms and stations. | 0..1, default 0.54 | Blender borg |  |
| `/vj/rain` | Set the intensity of rain and wet reflections in the streets. | 0..1, default 0.36 | Blender borg |  |
| `/vj/city_glow` | Adjust the light from signs, passing vehicles and transit lines. | 0..1, default 0.46 | Blender borg |  |

</details>

<details>
<summary><b>Robot</b> (4)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/clip` | Which Clip is on air, as its index in the Robot Scene's Manifest. | integer 0..255, default 0 | Blender robot |  |
| `/vj/clip_frame` | The frame of the Clip on air, counted by Magic from the Clip's start. | integer 0..4095, default 0 | Blender robot |  |
| `/vj/angle` | Which Angle is on air, as its index in the Manifest. | integer 0..7, default 0 | Blender robot |  |
| `/vj/live_layer` | The Robot's live Blender layer says it is drawing, so Magic shows it over the Clips; when it stops, Magic shows the Clips alone. | integer 0..1, default 0 | sent by Blender robot to Magic |  |

</details>

<details>
<summary><b>Godot only</b> (1)</summary>

| Address | What you see | Wire | Scene | Picture |
|---|---|---|---|---|
| `/vj/cam_auto` | 1 lets the scene's director cut between shots by itself, 0 holds the shot that `/vj/cam` picks. | integer 0..1, default 1 | Godot |  |

</details>
<!-- osc-manual:end -->

## Try it

```bash
make help
```

Lists every command.

```bash
make blender-open
```

Opens the planet in Blender and waits until the start state is ready (runtime, bridge, Syphon, picture). Then open http://127.0.0.1:9210 to drive it by hand without Magic. Use `SCENE=island` for the older island scene. A lighting desk or QLC+ can drive the planet over Art-Net too: [docs/artnet-qlc.md](docs/artnet-qlc.md).

```bash
make godot-open
```

Runs the Colossus scene in a window. Control page: http://127.0.0.1:9211. It refuses to start while Blender runs, because both use the same GPU and port.

```bash
make test
```

Runs all tests without a window or a GPU: the OSC contract, the Magic project tools, the Blender bridge and the Godot logic with a headless self-check.

For music, open [magic/projects/show.magic](magic/projects/show.magic) in Magic Performer. It sends to 127.0.0.1:9201 and shows both Syphon sources with a fader between them (`SceneMix`). `make lab` starts an optional debug relay and test page on http://127.0.0.1:8765, not needed for a show.

## Needs

- macOS on Apple Silicon, Blender 5.3 with `syphon-python` and PyObjC in `~/.local/lib/python3.13/site-packages`, Godot 4.7 (mono build at `/Applications/Godot_mono.app`), Magic Music Visuals Performer, ImageMagick for contact sheets, gdtoolkit for `make godot-lint`, `make venv` for the verify scripts (numpy and Pillow).
- Star maps for the planet sky are not in git: NASA SVS Deep Star Maps 2020 into `blender/scenes/planet_proto/starmaps/`.

## Read next

- Running a show: [docs/handbook.md](docs/handbook.md).
- Agents and contributors: [AGENTS.md](AGENTS.md), then [STATE.md](STATE.md).
- The addresses: [osc/CONTROLS.md](osc/CONTROLS.md).
- Terms: [GLOSSARY.md](GLOSSARY.md).
- The scenes: [blender/README.md](blender/README.md), [godot/colossus/README.md](godot/colossus/README.md).
