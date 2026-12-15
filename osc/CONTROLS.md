# The `/vj/*` control contract

One row per address. Magic sends them (generator `magic/synthwave_magic.py`, one float32 per datagram, only on change), both scenes listen on udp 9201 (Blender bridge, Godot Colossus Scene; only one runs at a time). The optional debug relay `osc/lab.py` (udp 9200) forwards to it. A row with `"direction": "to_magic"` goes the other way: a scene sends it to Magic's OSC input on udp 9202, and no scene reads it.

The source of the rows is [contract.json](contract.json). The table below, the bridge's `SCALES` block and the lab page are made from it (`python3 osc/contract.py sync`); `osc/tests/test_contract.py` fails when a copy drifts. Change the row first, then the Magic generator, then each scene. A scene that ignores an address says "not used".

## Rules

- A continuous control is 0..1 on the wire. Each scene scales it to its own range (the Blender and Godot columns), so one address means one thing and the wire default gives each scene its tuned look.
- An index (`/vj/cam`, `/vj/cam_auto`) is an integer on the wire, sent as a float32 holding a whole number. Scenes round it.
- A trigger fires on the rising edge above 0.5. The value is the strength and is not scaled (`/vj/shock` 0.5..1.5, 1.4 and above marks a drop in Godot).
- Wire values are clamped to the row's range before scaling. Out-of-range input never overdrives a scene.
- `/vj/cam N` picks the scene's Nth shot, 0-based. N above the last shot takes the last. Blender cuts to `CAM_N`, Godot pins the director's Nth shot.
- `/vj/cam_auto` is 0 or 1, default 1. 1 hands the cuts to the scene's own director (Godot follows it and ignores `/vj/cam`). 0 holds the shot `/vj/cam` picks. Blender ignores it and follows `/vj/cam` always, so Magic's own auto-cutter drives Blender.
- A scene ignores an address that is not a row, and keeps the last value of a row until the next packet. No address expires.
- Where the wire default does not map to a round scene value the row says so: `/vj/fog_height` carries 0.42 on the wire (25.2 m in Blender, 25 m is 0.4167).
- Without OSC each scene keeps moving: Blender fades in a 124 BPM idle pulse after 2 s, Godot runs an internal 90 BPM beat while `/vj/beat` is quiet.
- Neither scene sends OSC. Blender answers `/lab/ping` with `/lab/pong` for the relay page.

## Addresses

<!-- contract-table:begin -->
| Address | Wire | Blender (`blender/scenes`) | Godot (`godot/colossus`) | three.js (`three/scenes`) |
|---|---|---|---|---|
| `/vj/level` | 0..1, default 0.5 | sun, horizon glow, moon rim | 1..2.6 light energy, default 1.8. sun glow through the cloud gap | core: Changes the light level and the energy of the scene. |
| `/vj/bass` | 0..1, default 0 | ground wireframe brightness, waterline rim | 0.5..1 weight, default 0.5. footfall weight: camera shake, dust size | core: Adds weight to movement and increases the light from particles. |
| `/vj/beat` | 0..1, default 0 | pyramid edges and capstones, stars, grid, water glints | footfalls, dust puffs, cut points; an internal 90 BPM beat runs while it is quiet | core: Pulses the lights and moving parts on each beat. |
| `/vj/hue` | 0..1, default 0 | rotates the whole palette | not used | core: Changes the colour of the lights. |
| `/vj/intensity` | 0..1, default 0.5 | 0..2, default 1. overall brightness | 0.2..1.8 exposure, default 1. overall exposure | core: Changes the brightness of the picture. |
| `/vj/strobe` | 0..1, default 0 | flash to white | not used | core: Flashes the lights in scenes that use a strobe. |
| `/vj/grid_speed` | 0..1, default 0.15 | 0..4 cells/s, default 0.6. island scene only: grid scroll; the planet has no scrolling lines and does not read it | not used | not used |
| `/vj/cam` | integer 0..11, default 0 | island scene only: cuts to the camera CAM_N (7 cameras, CAM_0 to CAM_6); N above the last camera takes the last; the planet has the Path Camera and does not read it | pin the director's Nth shot (0-based); N above the last shot takes the last; held only while `/vj/cam_auto` is 0 | core: Selects a camera. The first camera is 0. |
| `/vj/cam_auto` | integer 0..1, default 1 | not used | 1: the director cuts by itself; 0: it holds the shot `/vj/cam` picks | not used |
| `/vj/cam_speed` | 0..1, default 0.25 | 0..4, default 1. planet scene: speed along the path (orbit, follow, rise and descend, push) | not used | gravity_lattice: Makes the camera drift and climb faster or slower.; native_set |
| `/vj/path` | integer 0..3, default 0 | planet scene, Path Camera: the path type, any path works with any target; a change flies with `/vj/blend` | not used | not used |
| `/vj/target` | integer 0..6, default 0 | planet scene, Path Camera: one fixed place per name (the lake, river and coast nearest the pyramids' valley); moon and sun move; a change flies with `/vj/blend` | not used | not used |
| `/vj/height` | 0..1, default 0.3 | planet scene, Path Camera: height over the ground on a log scale, 10 m at 0, about 140 m at 0.3, 800 m at 0.5, 64 km at 1; the path adapts; it glides | not used | not used |
| `/vj/sun` | 0..1, default 1 | sun elevation, and size (largest at peak day): 0 sets it below the horizon (night lighting) | not used | not used |
| `/vj/moon` | 0..1, default 1 | moon size. The Moon is not faded: it rises from below the sea as the sun goes down (`/vj/sun`, `/vj/night`) and sets again by day | not used | not used |
| `/vj/moon_phase` | 0..1, default 1 | lunar phase: 1 full, 0.5 half, 0 new (crater shadows along the terminator). Planet scene (star system): where the moon sits on its orbit, 0 next to the sun, 1 opposite it, lit by the real sun | not used | not used |
| `/vj/pyramids` | 0..1, default 1 | pyramids rise from the ground | not used | not used |
| `/vj/grid` | 0..1, default 1 | island scene only: ground wireframe by day (the real low-poly mesh edges; the projected grid only remains on the night ground); the planet has a GPU terrain without edges and does not read it | not used | not used |
| `/vj/stars` | 0..1, default 1 | stars | not used | synth_borg: Fades the stars of the night sky in or out. |
| `/vj/water` | 0..1, default 1 | water reflection | not used | not used |
| `/vj/night` | 0..1, default 0 | time of day: 0 day; 0.25 sunset; 0.5 twilight (blue hour, afterglow, land in silhouette, first stars); 1 night: black land (planet: with the real mesh edges at /vj/grid; island: its glowing low-poly wireframe), deep space sky with Milky Way, bright stars and a volumetric 3D nebula 2-5 km up. Fog darkens toward night. Flamingos take off above 0.18 and return below 0.08. Planet scene (star system): the sun's height for the camera on air, 0 +20°, 0.5 half set on the horizon, 1 -18°; the sky turns to fit, and moving it back runs time backwards | not used | not used |
| `/vj/nebula` | 0..1, default 1 | night nebula strength | not used | not used |
| `/vj/shock` | trigger 0..1.5, default 0 | rising edge above 0.5: shockwave from the next pyramid, a rolling ground wave (300 m/s, 170 m wavelength, up to 16 m heave) about 3.6 km out in 12 s; the sea heaves harder with chop and foam, pyramids lift and tilt, the grid warps, land and cameras shake. Up to four waves run at once. The trigger value sets the strength (0.5 to 1.5). Fires by itself every 16 s while idle | shake while the Wanderer is on the Colossus; 1.4 and above marks a drop for the next bar | core: Sends one shock through the scene. Send 0 before the next shock. |
| `/vj/meteor` | trigger 0..1, default 0 | rising edge above 0.5: a shooting star (up to three at once), brightest at night. Without the trigger only rarely, every 1-3 min at night while idle | not used | not used |
| `/vj/flamingos` | 0..1, default 1 | flamingo flock size; 0 hides them | not used | not used |
| `/vj/fog` | 0..1, default 0.35 | fog bank density, about linear up to 0.6, then it climbs steeply to dense autumn fog at 1, where the ground barely shows. A bank of drifting 3D clouds that fills the valleys and hides what lies behind it, ray-marched per pixel on land, water and pyramids; sky, sun and moon never get it, their reflections in the water do | 0..0.0086 density, default 0.00301. volumetric fog density | synth_borg: Sets the low fog layer near the ground. |
| `/vj/fog_height` | 0..1, default 0.41 | 1..60 m, default 25.19. top of the fog bank (soft over its upper half), 60 m at most so it always stays near the ground | 0..95 m, default 38.95. top of the volumetric fog | not used |
| `/vj/fog_glow` | 0..1, default 0.3 | 0..2, default 0.6. self-glow | not used | not used |
| `/vj/fog_hue` | 0..1, default 0 | colour: pink, violet, cyan, back to pink | not used | not used |
| `/vj/fog_noise` | 0..1, default 0.6 | patchiness | not used | not used |
| `/vj/fog_scale` | 0..1, default 0.25 | 10..1000 m, default 257.5. cloud size | not used | not used |
| `/vj/fog_speed` | 0..1, default 0.25 | 0..40 m/s, default 10. wind drift | not used | not used |
| `/vj/fog_beat` | 0..1, default 0.5 | beat pumping | not used | not used |
| `/vj/haze` | 0..1, default 1 | distance haze toward the horizon; 0 with `/vj/fog` 0 gives a fog-free view | 0..0.00025 density, default 0.00025. distance haze | synth_borg: Sets the distance mist and the smog toward the horizon. |
| `/vj/eclipse` | 0..1, default 0 | planet scene (star system): turns the moon's tilted orbit into line with the sun, a lunar eclipse in the planet's shadow at full moon, a solar eclipse at new moon | not used | not used |
| `/vj/star_speed` | 0..1, default 0 | 0..10 °/s, default 0. planet scene (star system): drift of the stars against the sun | not used | not used |
| `/vj/blend` | 0..1, default 0.5 | 0..60 s, default 30. planet scene, Path Camera: the longest flight (ground to space across the Planet) takes this long, shorter ones less; 0 cuts | not used | not used |
| `/vj/takeover` | 0..1, default 0.33 | 0..60 s, default 19.8. a control touched on the scene page or over Art-Net ignores Magic's value for this long after the last touch | not used | core: Sets the time a web control takes priority over OSC. The range is 0 to 60 seconds. |
| `/vj/energy` | 0..1, default 0.3 | planet scene: how hard every camera moves. Eased (up over 1.5 s, down over 4 s). Low: a slow, wide floating glide; high: faster, pushed in, tighter lens, bigger pulse accents. Every shot keeps moving even at 0 | not used | core: Changes the speed and range of movement. |
| `/vj/hit` | trigger 0..1, default 0 | planet scene: rising edge above 0.5: a surge of speed with a wide-angle kick (lens to 0.7x, back over 2 s), a swoop along the path on moving shots | not used | core: Accents a beat with a short movement or light pulse. |
| `/vj/build` | 0..1, default 0 | not used | not used | core: Increases the tension before a drop. |
| `/vj/breakdown` | 0..1, default 0 | not used | not used | core: Eases the movement during a quiet section. |
| `/vj/drop` | trigger 0..1, default 0 | not used | not used | core: Triggers a release. In The Crossing, this starts the flight if the bird is ready. |
| `/vj/drop_env` | 0..1, default 0 | not used | not used | core: Controls the light and motion that fade after a drop. |
| `/vj/shear` | 0..1, default 0.15 | not used | not used | gravity_lattice, native_set |
| `/vj/collapse` | 0..1, default 0 | not used | not used | gravity_lattice, native_set |
| `/vj/datum` | 0..1, default 0.5 | not used | not used | gravity_lattice, native_set |
| `/vj/glow` | 0..1, default 0.4 | not used | not used | gravity_lattice, native_set |
| `/vj/key` | 0..1, default 0.35 | not used | not used | gravity_lattice, native_set |
| `/vj/orbit` | 0..1, default 0.35 | not used | not used | swarm, native_set |
| `/vj/sun_angle` | 0..1, default 0.4 | not used | not used | swarm, native_set |
| `/vj/scene` | integer 0..12, default 0 | not used | not used | native_set |
| `/vj/flight_auto` | integer 0..1, default 1 | not used | not used | native_set |
| `/vj/launch` | trigger 0..1, default 0 | not used | not used | native_set |
| `/vj/pulse` | trigger 0..1, default 0 | not used | not used | native_set |
| `/vj/gravity_x` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/gravity_y` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/gravity` | integer 0..1, default 0 | not used | not used | native_set |
| `/vj/post` | integer 0..1, default 1 | not used | not used | native_set |
| `/vj/zoom` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/autofocus` | integer 0..1, default 1 | not used | not used | native_set |
| `/vj/focus` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/aperture` | 0..1, default 0.29 | not used | not used | native_set |
| `/vj/iris` | integer 0..4, default 1 | not used | not used | native_set |
| `/vj/anamorphic` | 0..1, default 0.21 | not used | not used | native_set |
| `/vj/distortion` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/fringe` | 0..1, default 0.13 | not used | not used | native_set |
| `/vj/bloom` | 0..1, default 0.42 | not used | not used | native_set |
| `/vj/bloom_radius` | 0..1, default 0.44 | not used | not used | native_set |
| `/vj/threshold` | 0..1, default 0.43 | not used | not used | native_set |
| `/vj/flare` | 0..1, default 0.23 | not used | not used | native_set |
| `/vj/streak` | 0..1, default 0.24 | not used | not used | native_set |
| `/vj/mist` | 0..1, default 0.085 | not used | not used | native_set |
| `/vj/diffusion` | 0..1, default 0.13 | not used | not used | native_set |
| `/vj/halation` | 0..1, default 0.18 | not used | not used | native_set |
| `/vj/grade` | integer 0..7, default 1 | not used | not used | native_set |
| `/vj/grade_mix` | 0..1, default 0.6 | not used | not used | native_set |
| `/vj/exposure` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/contrast` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/saturation` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/temperature` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/tint` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/lift` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/shoulder` | 0..1, default 0.28 | not used | not used | native_set |
| `/vj/vignette` | 0..1, default 0.24 | not used | not used | native_set |
| `/vj/grain` | 0..1, default 0.09 | not used | not used | native_set |
| `/vj/pulse_power` | 0..1, default 0.8 | not used | not used | native_set |
| `/vj/sparks` | 0..1, default 0.83 | not used | not used | native_set |
| `/vj/lasers` | 0..1, default 0.66 | not used | not used | native_set |
| `/vj/beam_spread` | 0..1, default 0.58 | not used | not used | native_set |
| `/vj/fire` | 0..1, default 0.77 | not used | not used | native_set |
| `/vj/breath` | 0..1, default 0.76 | not used | not used | native_set |
| `/vj/afterglow` | 0..1, default 0.65 | not used | not used | native_set |
| `/vj/pulse_hue` | 0..1, default 0.48 | not used | not used | native_set |
| `/vj/time_scale` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/collector` | 0..1, default 0.72 | not used | not used | native_set |
| `/vj/throttle` | 0..1, default 0.58 | not used | not used | native_set |
| `/vj/cooling` | 0..1, default 0.67 | not used | not used | native_set |
| `/vj/cadence` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/stroke` | 0..1, default 0.58 | not used | not used | native_set |
| `/vj/bank` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/wing_spread` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/stride` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/head_tilt` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/respiration` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/tissue` | 0..1, default 0.65 | not used | not used | native_set |
| `/vj/wetness` | 0..1, default 0.78 | not used | not used | native_set |
| `/vj/skin_scale` | 0..1, default 0.6 | not used | not used | native_set |
| `/vj/flow` | 0..1, default 0.52 | not used | not used | native_set |
| `/vj/veins` | 0..1, default 0.68 | not used | not used | native_set |
| `/vj/iridescence` | 0..1, default 0.5 | not used | not used | native_set |
| `/vj/clip` | integer 0..255, default 0 | robot scene only: the Clip on air, the index into the Manifest's `clips` list; its Clip Data places the Live Layers; the planet and the island do not read it | not used | not used |
| `/vj/clip_frame` | integer 0..4095, default 0 | robot scene only: the frame of the Clip on air, counted by Magic from the Clip's start; the Live Layers and the Camera Track follow it; the planet and the island do not read it | not used | not used |
| `/vj/angle` | integer 0..7, default 0 | robot scene only: the Angle on air, the index into the Manifest's `angles` list; the scene replays that Angle's Camera Track; the planet and the island do not read it | not used | not used |
| `/vj/live_layer` | integer 0..1, default 0 | sent by the robot scene to Magic (udp 127.0.0.1:9202): 2 Hz while `ROBOT_LIVE` draws, the value toggling 0/1 on each beat so every beat is a change; silence means the Live Layer stopped. No scene reads it | not used | not used |
| `/vj/city_view` | integer 0..9, default 0 | Choose the Director or hold an individual view of the city. | not used | not used |
| `/vj/rider` | integer 0..143, default 0 | Follow a specific vehicle by its fleet number. | not used | not used |
| `/vj/traffic` | 0..1, default 0.47 | Set transport speed and demand on the city network. | not used | not used |
| `/vj/swarm` | 0..1, default 0.58 | Set the density of light carriers that travel around the transit lanes. | not used | not used |
| `/vj/disrupt` | trigger 0..1, default 0 | Close a busy link temporarily and let traffic find another route. | not used | not used |
| `/vj/signal` | trigger 0..1, default 0 | Send one pulse from the station under observation. | not used | not used |
| `/vj/resonance` | 0..1, default 0.61 | Set how strongly neighbouring blocks respond to incoming light. | not used | not used |
| `/vj/memory` | 0..1, default 0.64 | Set how long the windows keep light after a wave. | not used | not used |
| `/vj/homes` | 0..1, default 0.54 | Set the strength of warm light in occupied rooms and stations. | not used | not used |
| `/vj/rain` | 0..1, default 0.36 | Set the intensity of rain and wet reflections in the streets. | not used | not used |
| `/vj/city_glow` | 0..1, default 0.46 | Adjust the light from signs, passing vehicles and transit lines. | not used | synth_borg: Changes the light of the lamps and transit lines. |
<!-- contract-table:end -->

## Driving a scene without Magic

- `make lab`, then http://127.0.0.1:8765: one slider per row in wire units at the wire default, generators (sine, beat pulse, ramp) on any row, all reach the running scene (through the relay, optional).
- `make osc-sweep` walks every row through its minimum, default and maximum (triggers fire once), to the scene's port (default) or the relay.
- Blender only: http://127.0.0.1:9210, one control per `vj_*` property in scene units, with holds and a beat simulator.
