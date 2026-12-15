# Proof of item generator-map

The item is in [TODO.md](../../TODO.md), entry `generator-map`. Evidence levels: **L1** is a number that the one command prints or writes. **L3** is a statement from the code with its file and line. All files are in `blender/scenes/synth_borg/` unless a path says otherwise. Trace files are in `../traces/`.

## The one command

```sh
.venv/bin/python three/scenes/synth_borg/tools/generator_map.py --label run-1
```

The command does three steps.

1. It imports each `.py` file of `blender/scenes/synth_borg/` in plain Python. The search path is the path that the scene sets itself: `blender/scenes` (`build.py:12`) and `blender` (`runtime.py:25`).
2. It runs each builder that needs no Blender data, with the show seed `WORLD = 1979` and the atlas width of the show build, 4096 (`build.py:173`). It times each call and hashes each array (SHA-256 of name, dtype, shape and bytes). A call that needs Blender data gets an inert object. The first use of that object stops the call. The command reports the deepest frame in `blender/scenes/synth_borg/` as the line that ties the call to Blender.
3. It imports the 4 modules that failed on `import bpy` again, with inert `bpy` and `mathutils` modules, and runs their builders in the same way. Rows of this step have `phase: inert bpy` in the JSON.

It writes `traces/<label>.json` (all rows, the SHA-256 of each source file) and `traces/<label>.md` (the table). It binds no port, starts no Blender, uses no GPU and writes no bytecode into `blender/`. Exit code 0 means: no row has an error, and each module has a row.

## Done when

| Done when | Met | Evidence |
|---|---|---|
| One command imports each module of `blender/scenes/synth_borg/` in plain Python and runs each builder that needs no Blender data. | Yes | L1, `run-1.json` `.summary`: 39 modules, 39 with rows, 140 rows. 35 of 39 plain imports succeed. 4 stop at `import bpy`: `build.py:8`, `lighting.py:5`, `materials.py:2`, `runtime.py:10`. 120 calls ran, 17 calls stopped at a Blender line, 0 errors, 3 not run (see "Calls not run"). |
| Its table gives module, function, array shapes, hash, seconds, and for each Blender need the line that causes it. | Yes | L1, `run-1.md`, copied in the appendix. Each stop shows `file:line` and the code of that line. |
| Two runs give the same hashes. | Yes | L1, `run-1.json` and `run-2.json`: the same `output_digest` 9ab59c03af048f94…, and the row comparison below has no difference. |

## Output of the two runs

Each run was a new process. `PYTHONHASHSEED` was not set, so Python used a new random string hash seed for each run.

```sh
.venv/bin/python three/scenes/synth_borg/tools/generator_map.py --label run-1   # exit 0
.venv/bin/python three/scenes/synth_borg/tools/generator_map.py --label run-2   # exit 0
```

Summary of each run (L1, `run-1.json` and `run-2.json`, `.summary`; the full stdout is in `run-1.log` and `run-2.log`):

```json
{"rows":140,"ran":120,"stopped":17,"errors":0,"not_run":3,"modules":39,"modules_with_rows":39,"seconds":163.0,"source_digest":"8ddda8100e251146487df6722a6fdba87558fcca5695884e00b366bb48df13e6","output_digest":"9ab59c03af048f94cb21237341002df1af029f0bebd32c3c13476fd2c78491ba"}
{"rows":140,"ran":120,"stopped":17,"errors":0,"not_run":3,"modules":39,"modules_with_rows":39,"seconds":148.1,"source_digest":"8ddda8100e251146487df6722a6fdba87558fcca5695884e00b366bb48df13e6","output_digest":"9ab59c03af048f94cb21237341002df1af029f0bebd32c3c13476fd2c78491ba"}
```

Row comparison. It compares status, hash, array shapes and stop line of all 140 rows:

```sh
cd three/scenes/synth_borg/project/generator-map/traces
row='.rows[]|[.module,.function,.status,(.hash//"-"),((.arrays//[])|join("; ")),(.stop.file//"-"),(.stop.line//"-")]|@tsv'
diff <(jq -r "$row" run-1.json) <(jq -r "$row" run-2.json) && echo IDENTICAL
```

Output: `IDENTICAL`.

81 rows have a hash. 79 hashes are different. Two pairs are equal by design (L1, `run-1.json`; L3 for the cause):

- `atlas.atlas(WORLD, 4096)` and `neighbourhood.network(4096)`: `network` returns `atlas(WORLD, width)` (`neighbourhood.py:14-15`).
- `relief.crowns()` and `section.towers()`: `towers` returns `crowns()` (`section.py:128-130`).

## Limits of this proof

- The hashes belong to source digest `8ddda810…`. At the time of the runs, the working tree had changes in 5 files of `blender/scenes/synth_borg/` (`beacons.py`, `build.py`, `materials.py`, `runtime.py`, `server.py`), and `irradiance.py` was not tracked by Git. Another session owns these files. If a file changes, its hashes change. The JSON keeps the SHA-256 of each source file.
- The seconds are wall time on this machine. They change between runs (163.0 s and 148.1 s in total), so they are not part of the determinism claim. Many generator functions use `lru_cache`. The first caller pays for the cached work. The order of the calls is fixed.
- The fabric row and the camera row run in one loop. The command moves the time of the `Director.frame` calls from the fabric row to the camera row.
- The inert step is not plain Python. It only finds the Blender line inside functions of the 4 modules that import `bpy` at the top.
- The 600 streamed patches are all built. The show streams at most 16 at a time (`neighbourhood.py:10`).

## Calls that stop at Blender

L1, `run-1.json`, rows with `status` `stopped` or `not run`.

| Call | Stops at | Cause |
|---|---|---|
| `import build` | `build.py:8` | `import bpy` |
| `import lighting` | `lighting.py:5` | `import bpy` |
| `import materials` | `materials.py:2` | `import bpy` |
| `import runtime` | `runtime.py:10` | `import bpy` |
| `beacons.collect(scene, …)` far lights | `beacons.py:52` | reads `scene.objects` |
| `neighbourhood.fill(mesh, batch)` | `neighbourhood.py:36` | `import bpy` in the function |
| `neighbourhood.Neighbourhood(scene)` | `neighbourhood.py:84` | reads `scene.objects` |
| `materials.data_textures(raw)` | `materials.py:52` | `bpy.data.images.new` |
| `materials.material(key, images)` | `materials.py:467` | `bpy.data.materials.new` |
| `materials.sky(scene, images)` | `materials.py:625` | `bpy.data.worlds.new` |
| `lighting.install(collection)` | `lighting.py:25` | `bpy.data.lights.new` |
| `lighting.anchors()` | `lighting.py:135` | `mathutils.Vector(...).to_track_quat` |
| `lighting.active_lamps(display)` | `lighting.py:141` | reads the streamed slot objects |
| `runtime.Display(scene)` | `runtime.py:59` | reads `scene.camera` |
| `build.make()` | `build.py:174` | `bpy.data.scenes.new` |
| `build.data(name, batch, mats)` | `build.py:26` | `bpy.data.meshes.new` |
| `build.urban_shell(collection, mats, raw)` | `build.py:101` | `bpy.data.meshes.new`, after `substrate.skin()` ran |

### Calls not run

| Call | Reason |
|---|---|
| `irradiance.solve(grid, points, watts)` | Its inputs come from `beacons.collect` (a built scene) and `lighting.anchors` (mathutils): `build.py:237-242`. |
| `server.Server(fabric, catalog)` | It binds udp 9201 and page 9210, the show ports (`server.py:91`, `server.py:94`). |
| `runtime.start(scene)` | It makes a `Server` on the show ports (`runtime.py:325`). |

## The seam: what a renderer needs and where it comes from today

Array shapes are L1 from `run-1.json`. Lines are L3.

### Geometry batches

- Made by: `architecture.static_batches()` (`architecture.py:496-520`) and `supports.brace()` (`supports.py:345-355`); `globe.build`, `terraces.build`, `motorway.build`, `lower_links.build` (raw atlas in, `GlobeBatch` out); `seam.build`; per patch `precinct.build`, `midrise.build`, `streetside.build`, `headland.build`, joined by `neighbourhood.district` (`neighbourhood.py:18-32`); `exchange.exchange()`, `exchange.lift_cabin()`, `exchange.commuter()`, `vehicles.vehicle()`; `substrate.skin()`.
- Shapes:
  - `static_batches`: 99 batches, vertices 3,495,498 x 3 f64, 2,361,749 polygons with 10,317,938 corners. After `brace`: 3,508,698 vertices, 2,370,441 polygons. Vertices are flat survey metres. Polygons have 4 or more corners.
  - `globe.build`: 149 batches, vertices 506,280 x 3 f32, 444,398 quads, uv 1,777,592 x 2 f32.
  - `terraces.build`: 298 batches, 2,552,604 vertices, 1,613,785 quads. `motorway.build`: 117 batches, 408,832 vertices, 363,428 quads. `lower_links.build`: 43 batches, 51,696 vertices, 38,772 quads. `seam.build`: 415,656 vertices f64, 290,514 polygons.
  - 600 patches: `neighbourhood.district` gives 596 batches, 15,836,390 vertices, 13,717,724 quads. `midrise.build` gives 596 batches, 2,276,616 vertices, 1,422,885 quads and no material keys.
  - `exchange.exchange()`: 69,072 vertices, 44,036 polygons. `vehicles.vehicle()` x12: 40,324 vertices, 35,548 polygons. `substrate.skin()`: 98,306 vertices, 98,304 quads.
- What stops it with no Blender:
  - Static batches become curved Planet meshes only inside `build.data` (`build.py:27-33`). That function starts with `bpy.data.meshes.new` (`build.py:26`). The same transform exists as plain numpy in `runtime.lift` (`runtime.py:35-42`), which ran in the inert step (points 1536 x 3).
  - The `Metres` and `Lens` UV layers of static batches come from Blender loops (`build.py:40-61`, `mesh.loops.foreach_get` at `build.py:45`). The same data is in `batch.f`.
  - Smooth shading and sharp edges come from `mesh.set_sharp_from_angle` (`build.py:66-69`). That is a Blender operation with no plain-Python copy.
  - `GlobeBatch` data goes into meshes through `neighbourhood.fill` (stops at `neighbourhood.py:36`) and `build.urban_shell` (stops at `build.py:101`).

### Stable IDs

- Made by: the `districts` map of each `GlobeBatch`, ID to a range: `globe.py:261`, `terraces.py:170`, `terraces.py:479`, `terraces.py:486`, `motorway.py:266`, `lower_links.py:644`, `precinct.py:279`, `midrise.py:64`, `streetside.py:207`, `streetside.py:216`, `headland.py:29-30`, `seam.py:256`. Plot IDs in `architecture.districts()` (`architecture.py:135`) and `wards.plots()` (`wards.py:183`). Entity IDs in `catalog.Catalog` (`catalog.py:241-391`).
- Shapes: IDs per batch family: Planet blocks 30,941; terraces 127,060; motorway 9,800; landings 43; seam 815; precinct 284,577; midrise 284,577; streetside 122,837; headland 31,253; joined patches 438,667 (= 284,577 + 122,837 + 31,253). Plots: 1,776 from `architecture.districts()`. Catalog counts: `catalog` row, 5 entries in `summary`.
- What stops it with no Blender: nothing. All IDs are plain Python. But the Blender build drops them, and part of the city has none:
  - `build.urban_shell` keeps only the count, `district["cells"]` (`build.py:116`, `build.py:132`). `neighbourhood.fill` keeps no IDs. No ID-to-polygon map reaches Blender.
  - Static batches have no ID per polygon. `build_block` appends each plot to a shared `District.<x>.<y>` batch with no range (`architecture.py:502-504`).
  - `seam.build` stores vertex ranges (`len(band.v)`, `seam.py:256`). All other builders store polygon ranges.
  - `precinct` and `midrise` use the same 284,577 parcel IDs. The coarse proxy keeps the IDs of the fine parcel. The brief asks for this in section 4.

### Lamp runs

- Made by: `section.guides()` (`section.py:71-86`), street emitter runs; `roofscape.lamps()` (`roofscape.py:240-278`), lamp posts; `vehicles.lamp_mounts()` (`vehicles.py:477-485`); lamp sockets of streamed batches inside `neighbourhood.fill` (`neighbourhood.py:56-78`); fixed fixtures in `lighting.install` (`lighting.py:23-123`); lamp devices in `lighting.anchors` (`lighting.py:126-137`).
- Shapes: `guides`: 344 runs, edges 344 x 2 x 2, materials 344, values 344 x 5 (across, z, length, width, power). `lamps`: 7,780 posts, points 7,780 x 3, facing 7,780 x 2, use, rise, watts. `lamp_mounts`: 12 meshes.
- What stops it with no Blender: `lighting.anchors` needs `mathutils` only for the rotation (`lighting.py:135`). Its positions come from `roofscape.lamps` and `fabric.project`, which are plain. The sockets are plain numpy inside `fill`, after `import bpy` (`neighbourhood.py:36`). The fixed fixtures exist only as Blender lights (`lighting.py:25`). `lighting.active_lamps` reads sockets back from built meshes (`lighting.py:146-149`).

### Far lights

- Made by: `atlas.atlas(WORLD, 4096)` gives the raw network. `beacons.collect` (`beacons.py:50-102`) splats lamp and window polygons of the built scene and gives the orbital image. `irradiance.emit` and `irradiance.solve` (`irradiance.py:48-78`) give the bounce atlas.
- Shapes: atlas 2048 x 4096 x 4 f32 (L1). From the code (L3): `collect` output is 1024 x 2048 x 4 f32 (`beacons.py:51`, `beacons.py:100`, width 2048 from `materials.py:52`); `solve` output is 1536 x 2304 x 4 f32 (`irradiance.py:74`). Its mask `irradiance.occupied()` is 96 x 192 x 192 bool (L1).
- What stops it with no Blender: `collect` reads `scene.objects` (`beacons.py:52`), material slots (`beacons.py:59-66`) and polygon index, centre and area (`beacons.py:69`, `beacons.py:75-76`). All three exist in the batches: `batch.m`, and centre and area from `batch.v` and `batch.f`. Static batches need the Planet curve first (see Geometry batches). The lamp colours come from `materials.LAMP` (`materials.py:13-17`), which is behind `import bpy` (`materials.py:2`). `solve` takes its lamp points from `lighting.anchors` (`build.py:240-242`).

### The city section

- Made by: `section.sections()` (`section.py:153-166`) from `towers`, `spans`, `vaults`, `wards.volumes`, `relief.volumes` and two Exchange volumes. Queries: `section.overhead`, `section.clear`.
- Shapes: 1,099 cells, 14,506 different volumes (id, x, y, bottom, width, depth, top in survey metres).
- What stops it with no Blender: nothing.

### Material recipes

- Made by: `surface.SHELL` (`surface.py:5-24`): albedo, metallic and roughness for 18 keys. `materials.LAMP` (`materials.py:13-17`): emission colour for 15 keys. Maps: `surface.windows`, `lens`, `cloud`, `rooms`, `finishes`; `substrate.service_map`, `night_blocks`; `atlas.guide_distance`; `materials.roof_field`. The node graphs: `materials.material` (`materials.py:466-621`), `materials.sky` (`materials.py:624-647`).
- Shapes: windows 2048 x 2048 x 4, lens 512 x 512 x 4, cloud 1024 x 1024 x 4, rooms 1024 x 2048 x 4, finishes 4 maps of 1536 x 1536 x 4, service map 1536 x 1536 x 4, night blocks 1024 x 1024 x 4, guide distance 2048 x 2048 x 4 (all f32); roof field 512 x 1024 x 4 f64.
- What stops it with no Blender: `LAMP` and `roof_field` are plain, but their module imports `bpy` (`materials.py:2`). The survey chart is plain numpy inside `data_textures` (`materials.py:46-51`), before `bpy.data.images.new` (`materials.py:52`). The metre scales of the recipes are inline in the graph code: window sheet `surface.WINDOW_SIZE` (`surface.py:27`); finish scales 1/6.7, 1/4.8, 1/2.4 (`materials.py:311`); service map 1/192 (`materials.py:354`); water 0.31 and 1.81 (`materials.py:371`); box maps of 192, 4.8, 65, 204 and 277 m (`materials.py:429-431`, `materials.py:480-481`). No data file holds them. The graphs stop at `materials.py:467` and `materials.py:625`.

### Control ranges

- Made by: `osc/contract.json`, 25 rows for the scene `borg` (L1, `runtime.controls()` row, 25 entries). `runtime.controls` reads the defaults (`runtime.py:30-32`). `server.Server` reads address, kind, min, max, default and stops (`server.py:63-72`), and `server._wire` clamps a value (`server.py:27-31`). `Fabric.advance` and `Director.frame` read values with `c.get` (`fabric.py:233-234`, `camera.py:123-124`).
- Shapes: 25 controls.
- What stops it with no Blender: `runtime` imports `bpy` (`runtime.py:10`). `controls()` itself ran in the inert step. `Server` binds the show ports (`server.py:91`, `server.py:94`). The map from controls to shader inputs is in `Display.frame`, which writes the 18 x 18 image `Borg.Field` (`runtime.py:191-202`). `Display` stops at `runtime.py:59`.

### Simulation events

- Made by: `fabric.Fabric.emit` (`fabric.py:100-107`): version, kind, time, source, location and payload. Traffic events (`traffic.py:332-334`, `traffic.py:372-374`). The schema of each kind is `catalog.EVENTS` (`catalog.py:21-31`). The camera: `camera.Director.frame` (`camera.py:121-152`).
- Shapes, for 3,600 frames of 1/60 s with the contract defaults (60 s): 5,233 events (kinds, times, sources, locations 5,233 x 3, payloads); vehicles 144 x 9; field 17 x 17 x 4 f32; current 17 x 17 x 3 f32; swarm 12 x 128 x 3 f32; wake 12 x 100 x 3 f32; camera poses 3,600 x 8.
- What stops it with no Blender: nothing. The consumer `runtime.Display` stops at `runtime.py:59`.

## Assumptions

| Assumption | Test that can remove it |
|---|---|
| The atlas width of the show is 4096, the default of `build.make` (`build.py:173`). | Read `scene["atlas_width"]` in the built `.blend` (item `scene-readout`). |
| The diagnostic simulation uses a fixed step of 1/60 s. The show uses the real frame time, limited to 0.12 s (`runtime.py:298`). The event trace is a diagnostic, not a record of the show. | Item `simulation-core` compares state traces of `Fabric` at a diagnostic seed. |
| A "builder that needs no Blender data" is a call that takes only generator data. All 600 patches count as builders, although the show streams them. | The reviewer's verdict on this round. |

## Appendix: table of run-1

Copied from `../traces/run-1.md`. Hashes show the first 16 hex digits; the JSON has all 64.

| Module | Function | Array shapes | Hash | Seconds | Blender need |
|---|---|---|---|---:|---|
| architecture | (import) | - | - | 0.01 | none |
| atlas | (import) | - | - | 0.00 | none |
| beacons | (import) | - | - | 0.00 | none |
| build | (import) | - | - | 0.00 | `build.py:8` `import bpy` |
| camera | (import) | - | - | 0.00 | none |
| catalog | (import) | - | - | 0.00 | none |
| exchange | (import) | - | - | 0.00 | none |
| fabric | (import) | - | - | 0.00 | none |
| frontage | (import) | - | - | 0.00 | none |
| globe | (import) | - | - | 0.00 | none |
| headland | (import) | - | - | 0.00 | none |
| high_city | (import) | - | - | 0.00 | none |
| irradiance | (import) | - | - | 0.00 | none |
| layout | (import) | - | - | 0.00 | none |
| lighting | (import) | - | - | 0.00 | `lighting.py:5` `import bpy` |
| lower_links | (import) | - | - | 0.00 | none |
| materials | (import) | - | - | 0.00 | `materials.py:2` `import bpy` |
| midrise | (import) | - | - | 0.00 | none |
| motorway | (import) | - | - | 0.00 | none |
| neighbourhood | (import) | - | - | 0.00 | none |
| precinct | (import) | - | - | 0.00 | none |
| relief | (import) | - | - | 0.00 | none |
| roofline | (import) | - | - | 0.00 | none |
| roofscape | (import) | - | - | 0.00 | none |
| runtime | (import) | - | - | 0.00 | `runtime.py:10` `import bpy` |
| seam | (import) | - | - | 0.00 | none |
| section | (import) | - | - | 0.00 | none |
| server | (import) | - | - | 0.03 | none |
| strata | (import) | - | - | 0.00 | none |
| streetside | (import) | - | - | 0.00 | none |
| substrate | (import) | - | - | 0.00 | none |
| supports | (import) | - | - | 0.00 | none |
| surface | (import) | - | - | 0.00 | none |
| surface_city | (import) | - | - | 0.00 | none |
| terraces | (import) | - | - | 0.00 | none |
| traffic | (import) | - | - | 0.00 | none |
| transfer | (import) | - | - | 0.00 | none |
| vehicles | (import) | - | - | 0.00 | none |
| wards | (import) | - | - | 0.00 | none |
| strata | history(directions 512x1024) | age 512x1024 f64<br>count 512x1024 i64<br>use 512x1024 i64 | 047f6d9275a48bcf | 0.04 | none |
| strata | surface(directions 512x1024) | prominence 512x1024 f64<br>relief 512x1024 f64<br>trench 512x1024 f64 | 311331e16ee3ca7a | 0.04 | none |
| layout | plane, survey (769x769 grid) | plane 769x769x2 f64<br>round_trip_error scalar f64 | fa11cc5df670d302 | 0.08 | none |
| traffic | make_stops() | stops 66 entries | 7b2da96466e28edc | 0.00 | none |
| traffic | NODES, OPEN_LINKS | links 816x2x2 i64<br>nodes 289 entries | d2dffef34595cf51 | 0.00 | none |
| section | trunk() | path 19x2 i64 | fd274df9096faec1 | 0.00 | none |
| section | guides() lamp runs | edges 344x2x2 i64<br>materials 344 str<br>values 344x5 f64 | b0b1b24aac459b4d | 0.00 | none |
| section | vaults() | boxes 408x6 f64<br>ids 408 str | e38c0ac4fd2f190d | 0.00 | none |
| section | vents() | vents 59 entries | 213b30d2d597c5b4 | 0.00 | none |
| transfer | journey(t), t in 0..DURATION step 1/30 | lifts 11401x2 f64<br>phase 11401 str<br>position 11401x3 f64<br>yaw 11401 f64 | bb20a80b676f9705 | 0.04 | none |
| transfer | build() | corners 21168 i32<br>materials 5076 str<br>sides 5076 i32<br>vertices 7056x3 f64 | b527429838da2c6e | 0.01 | none |
| wards | wards() | base 1746x6 f64<br>hall 1746 bool<br>keys 1746x3 i64<br>lid 1746x6 f64<br>use 1746 i64 | 6ec0e31c5a7e81ef | 0.02 | none |
| wards | crossings() | boxes 1715x6 f64<br>ids 1715 str | 24fc81a281311a39 | 0.04 | none |
| wards | neighbours() | graph 1746 entries | e3331db261a2cd14 | 0.01 | none |
| wards | forums() | forums 7 entries | 9b2b86ed691c7ddf | 0.00 | none |
| wards | plots() | plots 945 entries | 25c04bcf9f3c7702 | 0.02 | none |
| wards | volumes() | boxes 6677x6 f64<br>ids 6677 str | 7c75a862c5527b2c | 0.00 | none |
| relief | sites() | cells 811x2 i64<br>pads 811x6 f64<br>prominence 811 f64<br>use 811 i64 | 3b760fe7e7fb0111 | 0.01 | none |
| relief | crowns() | boxes 232x6 f64<br>ids 232 str | a411ff4dab311b7c | 0.01 | none |
| relief | corners() | grade 1009 f64<br>points 1009x2 i64 | 21147f23af06205f | 0.03 | none |
| relief | arcade() | boxes 2433x6 f64<br>ids 2433 str | 1f285c60c910883d | 0.00 | none |
| relief | galleries() | galleries 537 entries | 0ea1b4e657c61141 | 0.03 | none |
| relief | volumes() | boxes 7151x6 f64<br>ids 7151 str | b9e896ef287c61bb | 0.01 | none |
| section | towers() | boxes 232x6 f64<br>ids 232 str | a411ff4dab311b7c | 0.00 | none |
| section | spans() | boxes 36x6 f64<br>ids 36 str | 39c09286a3832f63 | 0.00 | none |
| section | sections() city section | boxes 14506x6 f64<br>cells 1099x2 i64<br>ids 14506 str<br>per_cell 1099 i64 | e076f70061cfddb5 | 0.03 | none |
| exchange | exchange() | corners 217020 i32<br>materials 44036 str<br>sides 44036 i32<br>vertices 69072x3 f64 | be7790c0c97595aa | 0.09 | none |
| exchange | lift_cabin() | corners 1044 i32<br>materials 240 str<br>sides 240 i32<br>vertices 348x3 f64 | f57f654acdeb8597 | 0.00 | none |
| exchange | commuter(0..6) | batch_faces 7 i64<br>batches 7 str<br>corners 24360 i32<br>materials 4758 str<br>sides 4758 i32<br>vertices 8120x3 f64 | 537d181bc2033b1e | 0.09 | none |
| frontage | build() on every roof lot of wards.plots (as architecture.py:143-147) | corners 764754 i32<br>lots scalar i64<br>materials 157049 str<br>sides 157049 i32<br>vertices 254918x3 f64 | 3d9b7cfe1f92a109 | 0.25 | none |
| roofline | build() on every stock lot (as surface_city.py:59-60) | corners 573562 i32<br>lots scalar i64<br>materials 131349 str<br>sides 131349 i32<br>vertices 168038x3 f64 | 37996628b974355a | 0.20 | none |
| architecture | districts() | lots 1776 entries | ad071d97d0f49267 | 0.02 | none |
| architecture | avenues() | corners 660264 i32<br>materials 159966 str<br>sides 159966 i32<br>vertices 220088x3 f64 | 2270136df454aeda | 0.17 | none |
| architecture | platforms() | corners 31512 i32<br>materials 6942 str<br>sides 6942 i32<br>vertices 10504x3 f64 | 72e85239a8018f32 | 0.01 | none |
| architecture | corner() | corners 25200 i32<br>materials 6192 str<br>sides 6192 i32<br>vertices 8400x3 f64 | 7f3805ba55c7a8cb | 0.01 | none |
| architecture | old_quarter() | corners 17904 i32<br>materials 4232 str<br>sides 4232 i32<br>vertices 5968x3 f64 | c336004606186aba | 0.01 | none |
| architecture | tunnels() | corners 1067688 i32<br>materials 250498 str<br>sides 250498 i32<br>vertices 355896x3 f64 | 4415682f3b2d967a | 0.30 | none |
| high_city | build() | corners 294144 i32<br>materials 59844 str<br>sides 59844 i32<br>vertices 98048x3 f64 | f7fbc430fcfa0a12 | 0.08 | none |
| high_city | stacks() | stacks 21 entries | d52bc2756d641b41 | 0.00 | none |
| roofscape | build() | corners 2848968 i32<br>materials 668320 str<br>sides 668320 i32<br>vertices 949656x3 f64 | fa017d7518ebdc9d | 0.80 | none |
| roofscape | lamps() | facing 7780x2 f64<br>points 7780x3 f64<br>rise 7780 f64<br>use 7780 i64<br>watts 7780 i64 | d62aad4a8418268e | 0.01 | none |
| surface_city | build() | corners 4132588 i32<br>materials 944444 str<br>sides 944444 i32<br>vertices 1354380x3 f64 | 02d7a0e729884ea6 | 1.39 | none |
| architecture | static_batches() | batch_faces 99 i64<br>batches 99 str<br>corners 10317938 i32<br>materials 2361749 str<br>sides 2361749 i32<br>vertices 3495498x3 f64 | c3b7da55cc8661b8 | 2.95 | none |
| supports | brace(static_batches()) as build.py:228 | batch_faces 99 i64<br>batches 99 str<br>corners 10357538 i32<br>materials 2370441 str<br>report 4 entries<br>sides 2370441 i32<br>vertices 3508698x3 f64 | 906fd6bf1f53afc8 | 45.36 | none |
| vehicles | vehicle(kind, detail) x12 | batch_faces 12 i64<br>batches 12 str<br>corners 150032 i32<br>materials 35548 str<br>sides 35548 i32<br>vertices 40324x3 f64 | 8507c1a404793d01 | 0.08 | none |
| vehicles | lamp_mounts() x12 | mounts 12 entries | 32c58eebeadf1485 | 0.04 | none |
| surface | SHELL, WINDOW_SIZE | shell 18 entries<br>window 3 f64 | e02915cd1fd05c32 | 0.00 | none |
| surface | windows() | image 2048x2048x4 f32 | 9a58769ab936b0c1 | 0.42 | none |
| surface | lens() | image 512x512x4 f32 | fd7813dc36892a63 | 0.01 | none |
| surface | cloud() | image 1024x1024x4 f32 | b8828707d4ba6c76 | 0.08 | none |
| surface | rooms() | image 1024x2048x4 f32 | 3e3093fe13b391dd | 0.06 | none |
| surface | finishes() | Alloy 1536x1536x4 f32<br>Paving 1536x1536x4 f32<br>Plates 1536x1536x4 f32<br>Water 1536x1536x4 f32 | 8cdd0e37d8d20b60 | 0.55 | none |
| substrate | skin() | quads 98304x4 i32<br>uv 98304x4x2 f32<br>vertices 98306x3 f32 | 11e1fd93603131d6 | 0.07 | none |
| substrate | service_map() | image 1536x1536x4 f32 | 2188b9a5f2d87567 | 0.25 | none |
| substrate | night_blocks() | image 1024x1024x4 f32 | f966e44aeea97e05 | 0.09 | none |
| atlas | atlas(WORLD, 4096) | image 2048x4096x4 f32 | 60e5e71572b61cee | 1.79 | none |
| atlas | guide_distance() | image 2048x2048x4 f32 | 33bcf900fc75fcd4 | 0.02 | none |
| neighbourhood | network(4096) as build.py:209 | image 2048x4096x4 f32 | 60e5e71572b61cee | 1.92 | none |
| globe | build(raw) | batch_faces 149 i64<br>batches 149 str<br>corners 1777592 i32<br>ids 30941 str<br>materials 444398 str<br>ranges 30941x2 i64<br>sides 444398 i32<br>uv 1777592x2 f32<br>vertices 506280x3 f32 | 1f7f429f86bb444b | 1.71 | none |
| terraces | build(raw) with upper_build | batch_faces 298 i64<br>batches 298 str<br>corners 6455140 i32<br>ids 127060 str<br>materials 1613785 str<br>ranges 127060x2 i64<br>sides 1613785 i32<br>uv 6455140x2 f32<br>vertices 2552604x3 f32 | fda3a5b969e184d9 | 5.57 | none |
| terraces | boundary(raw) landing ports | ports 42 entries | 7f18b8220dbe6912 | 0.06 | none |
| motorway | build(raw) | batch_faces 117 i64<br>batches 117 str<br>corners 1453712 i32<br>ids 9800 str<br>materials 363428 str<br>ranges 9800x2 i64<br>sides 363428 i32<br>uv 1453712x2 f32<br>vertices 408832x3 f32 | 2bebf6637af47f44 | 3.83 | none |
| lower_links | build(raw) | batch_faces 43 i64<br>batches 43 str<br>corners 155088 i32<br>ids 43 str<br>materials 38772 str<br>ranges 43x2 i64<br>sides 38772 i32<br>uv 155088x2 f32<br>vertices 51696x3 f32 | 1db4b312ad6d148b | 3.91 | none |
| seam | shores() | inner scalar i64<br>triangles 833x3 i32<br>world 833x3 f64 | 03c6adcf316263c5 | 0.04 | none |
| seam | build(WORLD) | corners 1352252 i32<br>ids 815 str<br>materials 290514 str<br>ranges 815x2 i64<br>sides 290514 i32<br>vertices 415656x3 f64 | 718d25346e99a52f | 1.57 | none |
| precinct | patches() | addresses 600x3 i64<br>centres 600x3 f64<br>radius 600 f64 | 070a5951ed41e829 | 0.05 | none |
| precinct | build(raw, address) x600 | batch_faces 596 i64<br>batches 596 str<br>corners 29426472 i32<br>ids 284577 str<br>materials 7356618 str<br>ranges 284577x2 i64<br>sides 7356618 i32<br>uv 29426472x2 f32<br>vertices 7992794x3 f32 | 7c53510e00259df1 | 5.49 | none |
| midrise | build(raw, address) x600 | batch_faces 596 i64<br>batches 596 str<br>corners 5691540 i32<br>ids 284577 str<br>ranges 284577x2 i64<br>sides 1422885 i32<br>vertices 2276616x3 f32 | de6493c5950e25e2 | 3.86 | none |
| streetside | build(raw, address) x600 | batch_faces 588 i64<br>batches 588 str<br>corners 18825824 i32<br>ids 122837 str<br>materials 4706456 str<br>ranges 122837x2 i64<br>sides 4706456 i32<br>uv 18825824x2 f32<br>vertices 5637396x3 f32 | 0737f8c2123c1a11 | 2.61 | none |
| headland | build(raw, address) x600 | batch_faces 593 i64<br>batches 593 str<br>corners 6618600 i32<br>ids 31253 str<br>materials 1654650 str<br>ranges 31253x2 i64<br>sides 1654650 i32<br>uv 6618600x2 f32<br>vertices 2206200x3 f32 | ec93ee38933ce1ed | 30.21 | none |
| neighbourhood | district(raw, address) x600 | batch_faces 596 i64<br>batches 596 str<br>corners 54870896 i32<br>ids 438667 str<br>materials 13717724 str<br>ranges 438667x2 i64<br>sides 13717724 i32<br>uv 54870896x2 f32<br>vertices 15836390x3 f32 | 141284b62769a592 | 38.12 | none |
| irradiance | occupied() | mask 96x192x192 bool | aa0c17e4b2b1bded | 1.53 | none |
| irradiance | sources() | grid 96x192x192x3 f32 | 09f76ab68b83ec1c | 0.00 | none |
| irradiance | solve(grid, points, watts) | - | - | 0.00 | not run: inputs come from beacons.collect (a built scene) and lighting.anchors (mathutils): build.py:237-242 |
| beacons | collect(scene, LAMP, 2048, raw) far lights | - | - | 0.00 | `beacons.py:52` `for obj in scene.objects:` |
| neighbourhood | fill(mesh, batch) | - | - | 0.00 | `neighbourhood.py:36` `import bpy` |
| neighbourhood | Neighbourhood(scene) | - | - | 0.00 | `neighbourhood.py:84` `self.slots=[scene.objects[f"Borg.Local.{i}"] for i in range(SLOTS)]` |
| fabric | Fabric(WORLD).advance(1/60) x3600 with contract defaults | current 17x17x3 f32<br>event_kinds 5233 str<br>event_locations 5233x3 f64<br>event_payloads 5233 entries<br>event_sources 5233 str<br>event_times 5233 f64<br>field 17x17x4 f32<br>states 144 str<br>swarm 12x128x3 f32<br>vehicles 144x9 f64<br>wake 12x100x3 f32 | f6824ac9c985cd84 | 2.01 | none |
| camera | Director(WORLD).frame(1/60) x3600 | poses 3600x8 f64<br>shots 3600 str | 3923e2cc55b779c7 | 0.08 | none |
| catalog | Catalog(fabric).summary(), get(), near() | near 12 entries<br>records 6 entries<br>summary 5 entries | b87ddc014a6565d9 | 0.00 | none |
| server | _street_map(stops) control page map | map 2 entries | 7dd29459ac58dabd | 0.02 | none |
| server | Server(fabric, catalog) | - | - | 0.00 | not run: binds udp 9201 and page 9210 (server.py:91, server.py:94), show ports |
| build | (import) | - | - | 0.00 | none in the call; the import needs bpy (row above) |
| lighting | (import) | - | - | 0.00 | none in the call; the import needs bpy (row above) |
| materials | (import) | - | - | 0.00 | none in the call; the import needs bpy (row above) |
| runtime | (import) | - | - | 0.00 | none in the call; the import needs bpy (row above) |
| materials | LAMP | lamp 15 entries | e6114667d6c5cf13 | 0.00 | none in the call; the import needs bpy (row above) |
| materials | roof_field() | image 512x1024x4 f64 | a849fb23f773cd7e | 0.04 | none in the call; the import needs bpy (row above) |
| materials | data_textures(raw) | - | - | 0.05 | `materials.py:52` `orbital=bpy.data.images.new("Borg.Beacons",width=2048,height=1024,alpha=True)` |
| materials | material(key, images) | - | - | 0.00 | `materials.py:467` `m=bpy.data.materials.new("Borg."+key)` |
| materials | sky(scene, images) | - | - | 0.00 | `materials.py:625` `world=bpy.data.worlds.new("Borg.Night")` |
| lighting | install(collection) | - | - | 0.00 | `lighting.py:25` `lamp=bpy.data.lights.new("Borg."+label,kind)` |
| lighting | anchors() lamp devices | - | - | 0.00 | `lighting.py:135` `rotation=(Vector(aim)-Vector(point)).to_track_quat("-Z","Y")` |
| lighting | active_lamps(display) | - | - | 0.00 | `lighting.py:141` `keys=tuple(o.get("parcel") if not o.hide_render else None for o in display.neighbourhood.slots)` |
| runtime | controls() | controls 25 entries<br>same_as_tool scalar bool | b9c990e8cec534bd | 0.00 | none in the call; the import needs bpy (row above) |
| runtime | lift(swarm) | points 1536x3 f64 | 57bea1a1baba1241 | 0.00 | none in the call; the import needs bpy (row above) |
| runtime | Display(scene) | - | - | 0.04 | `runtime.py:59` `self.camera=scene.camera` |
| runtime | start(scene) | - | - | 0.00 | not run: binds udp 9201 and page 9210 through Server (runtime.py:325) |
| build | make() | - | - | 0.00 | `build.py:174` `scene=bpy.data.scenes.new("SYNTH-BORG")` |
| build | data(name, batch, mats) | - | - | 0.00 | `build.py:26` `mesh=bpy.data.meshes.new("Borg."+name)` |
| build | urban_shell(collection, mats, raw) | - | - | 0.06 | `build.py:101` `ground=bpy.data.meshes.new("Borg.Night")` |
