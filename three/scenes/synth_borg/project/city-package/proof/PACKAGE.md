# The city package: definition

One package of the SYNTH-BORG city that a renderer reads with no generator code and no Blender. Three.js reads it now. Blender reads it in the item `blender-reads-package`.

- Command: `.venv/bin/python three/scenes/synth_borg/tools/city_package.py --out <folder>` (default folder: `project/city-package/artifacts/package/`).
- Source: the generator modules of `blender/scenes/synth_borg/`, called in plain Python. All lines in this file are lines of that folder unless a path says otherwise.
- Evidence levels: **L1** is a number that the command or the reader test prints. **L3** is a statement from the code with its file and line.

## 1. Frames and units

| Frame | Definition | Used by |
|---|---|---|
| World | Metres. z is up at the Exchange. The Planet centre is `(0, 0, -16000)` and its radius is 16000 (`fabric.py:15-16`). This is the frame of the Blender scene. | every batch that a renderer places in the city |
| Survey | Metres on the flat plan of the old city. x and y are plan coordinates, z is the height above the Planet surface. | static batches as the generators make them (`architecture.static_batches`), lamp runs, lamp posts, fixtures, the city section |
| Object | Metres in the frame of one movable object. The simulation places the object. | instance meshes (lift cage, commuters, vehicles) |

**Where the flat survey becomes the curved Planet.** Only the static batches, the lamp runs, the lamp posts and the fixtures are flat. A survey point `(x, y, h)` becomes a world point in two steps:

1. `(x, y) -> layout.plane(x, y)` (`layout.py:24-30`): the bend of the old streets.
2. `p = (x', y', 16000)` is scaled to the length `16000 + h`, then `16000` is taken from z (`build.py:27-33`; the same rule is in `fabric.project`, `fabric.py:24-27`, and in `runtime.lift`, `runtime.py:35-42`).

The package keeps both forms of each static batch: `survey` positions (the flat form) and `position` (the curved form). All other batches have only a world form: their generators make them on the Planet (`globe.GlobeBatch` holds world vertices, `globe.py:32-38`; `seam.build` makes world vertices, `seam.py:254-257`).

**Positions relative to an origin.** Each batch has an origin of three 64-bit floats in the manifest. The file holds `position - origin` as 32-bit floats. The origin is the centre of the bounding box of the batch in world metres, rounded to whole metres. A renderer subtracts the camera position from the origin in 64-bit floats and adds the 32-bit offsets on the GPU. The same rule holds for `survey` with `survey_origin`.

## 2. Files

```
package/
  manifest.json                 index of everything below, the generator source digest, the counts
  batches/<level>/<key>.bin     one file for each geometry batch: all its arrays
  lights/runs.bin               lamp runs of the streets
  lights/posts.bin              lamp posts of the roof streets
  lights/fixtures.json          fixed and runtime lights of Night Exchange
  lights/emission.bin           emitting area and flux of each ID at each level
  far/orbital.bin               far lights: orbital image
  far/bounce.bin                far lights: bounce atlas
  maps/<name>.bin               the maps of the material recipes
  materials.json                material recipes, map list, metre scales
  section.json                  the city section
  controls.json                 control ranges of the scene borg
  events/                       reserved for the simulation (section 9)
```

The command prints the bytes of each top folder and the total, and writes them to `traces/<label>-summary.json`.

### 2.1 Binary files

A `.bin` file is a sequence of arrays. Each array starts at a byte offset that is a multiple of 16. The manifest gives for each array: `name`, `dtype` (`f32`, `f64`, `i16`, `u8`, `u32`), `shape`, `offset`, `bytes`, `unit` and `sha256`. All numbers are little-endian. Padding bytes are zero. A reader makes a typed array on the file buffer at the offset with no copy.

### 2.2 The manifest

`manifest.json` holds:
- `format`: `"synth-borg-city/1"`.
- `sources`: the SHA-256 of each `.py` file of `blender/scenes/synth_borg/` and of `osc/contract.json`, and one digest over all.
- `frames`: the values of section 1 (radius, centre, the curve lines).
- `levels`: for each level of section 3, its batch keys in build order.
- `batches`: for each batch key, the entry of section 2.3.
- `lights`, `far`, `maps`, `materials`, `section`, `controls`, `events`: the files and their arrays.
- `report`: the counts that the generators report while the command runs (section 8).

### 2.3 Geometry batch file

| Array | dtype | Shape | Unit | Content |
|---|---|---|---|---|
| `position` | f32 | V x 3 | m | World position minus `origin`. |
| `survey` | f32 | V x 3 | m | Static batches only: survey position minus `survey_origin`. |
| `sides` | u8 | P | count | Corners of each polygon. Polygon k uses the corners from `sum(sides[:k])`. |
| `corners` | u32 | C | index | Vertex index of each corner, in Blender loop order. |
| `face_normal` | i16 | P x 3 | unit vector x 32767 | Face normal, for batches with `shading` `flat` (section 5). |
| `normal` | i16 | C x 3 | unit vector x 32767 | Shading normal of each corner, for all other batches (section 5). |
| `uv` | f32 | C x 2 | m | UV set `Metres`. |
| `lens` | f32 | C x 2 | 0..1 | UV set `Lens`, static batches only (section 5). |
| `material` | u8 | P | index | Index into the `materials` list of the batch entry. |
| `polygon_id` | u32 | P | index | Index into the ID table of the batch (section 4). |
| `id_text` | u8 | bytes | UTF-8 | The ID table: IDs joined by `\n`. |
| `socket_position` | f32 | S x 3 | m | Lamp sockets (section 6.3), minus `origin`. |
| `socket_axis` | f32 | S x 3 | m | Aim vector of each socket. |
| `socket_kind` | u8 | S | code | Socket kind 1 to 9 (`neighbourhood.py:61`, `neighbourhood.py:77`). |
| `socket_polygon` | u32 | S | index | The lamp polygon that makes the socket. |

V vertices, P polygons, C corners, S sockets. An array that a batch does not have is not in its file.

The batch entry in the manifest holds: `file`, `level`, `name` (the Blender object name without `Borg.`), `origin`, `survey_origin` (static batches), `materials` (keys in Blender slot order, `build.py:36`, `neighbourhood.py:52`), `shading` (section 5), `lens` (`"array"`, `"quad"` or `null`), `address` (section 3), `normal` and `horizon` for Planet batches (section 3), `counts` (V, P, C, S, IDs) and `arrays`.

## 3. Detail levels and addresses

The Planet is a cube sphere. Each of the 6 faces (`globe.FACES`, `globe.py:16-23`) has 100 x 100 cells (`globe.CELLS`). A cell address is `(face, i, j)`. Each batch with an address holds a cell window `[face, i0, j0, i1, j1]` (i1 and j1 not included). A renderer streams by address: it loads the batches whose window holds the cells near the camera.

| Level | Key | Made by | Window | Blender use today |
|---|---|---|---|---|
| `fine` | `patch.<face>.<x>.<y>` | `neighbourhood.district(raw, address)` (`neighbourhood.py:18-32`): precinct, streetside and headland joined | one patch: 10 x 10 cells, `precinct.patches()` (`precinct.py:70-72`), 600 patches | streamed into 16 slots (`neighbourhood.py:159-170`) |
| `coarse` | `patch.<face>.<x>.<y>` | `midrise.build(raw, address)` (`midrise.py:34-66`) | the same patch | `Borg.Midrise.*`, hidden until in reach (`build.py:125-133`) |
| `planet` | the batch name | `globe.build`, `motorway.build`, `terraces.build` (with `upper_build`), `lower_links.build` (`build.py:111-112`) | Globe and Motorway: 20 x 20 cells; Terraces and Upper: 20 x 20 cells; Landings: one cell of face 0 | always loaded, hidden behind the horizon (`neighbourhood.py:147-150`) |
| `local` | the batch name | `architecture.static_batches()` and `supports.brace` (`build.py:227-233`), `seam.build` (`build.py:108-109`) | none: the area around Night Exchange | always loaded |
| `ground` | `Night` | `substrate.skin()` (`build.py:100-107`) | none: the whole Planet | always loaded |
| `instance` | the mesh name | `exchange.lift_cabin()`, `exchange.commuter(i)`, `vehicles.vehicle(kind, level)` (`build.py:247-290`); the boarding bridge and the shutters (`build.py:261-284`, a copied rule) | none: the simulation places them | library objects |

The fine and the coarse batch of a patch have the same key and the same window. The manifest also holds for each patch its centre and radius from `precinct.patches()`.

Each `planet` batch holds `normal` and `horizon`, as `build.urban_shell` computes them for the horizon test (`build.py:117-124`).

The entry of each vehicle mesh holds its lamp mounts: `vehicles.lamp_mounts(v, f, m)` (`vehicles.py:477-485`), as `build.py:62-65` keeps them on the mesh.

**Bodies.** The manifest key `bodies` holds the spheres Limb, Relay and Ember as numbers, not as meshes: radius, grid resolution and material key (`build.py:223-225`, made by `build.sphere`, `build.py:80-96`), and for Relay and Ember the orbit point and the rate (`runtime.py:172-175`): at time t the centre is `star_system.rot(AXIS, t * rate, orbit) - (0, 0, 16000)` and the spin about z is `t * rate * 4`. Limb stays at the Planet centre (`build.py:95`).

**Not in the package.** The swarm gliders and the ribbons of rain, sparks and transfer light (`build.py:136-153`). Blender writes their vertices each frame from the simulation state (`runtime.py:45-49`, `runtime.py:248`, `runtime.py:288`). A renderer makes them at run time from the simulation state.

## 4. Stable IDs

- Each batch has an ID table. Entry 0 is the ID of the batch itself: `batch:<name>`, or the entity ID where the build gives one (`landmark:exchange`, `build.py:234`).
- Each polygon has an entry in `polygon_id`. A polygon in an ID range of the generator gets that ID. All other polygons get entry 0.
- ID ranges come from the generators:
  - `GlobeBatch.districts`: ID to a polygon range (`globe.py:261`, `terraces.py:170`, `terraces.py:479`, `terraces.py:486`, `motorway.py:266`, `lower_links.py:644`, `precinct.py:279`, `midrise.py:64`, `streetside.py:207`, `streetside.py:216`, `headland.py:29-30`).
  - `seam.build`: ID to a vertex range (`seam.py:256`). The package gives a polygon the ID of the range that holds its first corner.
  - Static `District.<x>.<y>` batches: the command records the polygon range of each lot while `architecture.static_batches()` calls `build_block` (`architecture.py:502-504`). The lot ID is `lot["id"]` (`architecture.py:135`). The record wraps the call; it does not change the rule.
- The fine and the coarse form of a parcel keep one ID: `precinct:<face>:<i>,<j>:<slot>` (`precinct.py:279`, `midrise.py:64`).
- Lamp runs, lamp posts, fixtures and sockets have IDs too (section 6).
- An ID is unique in its batch. Across batches the generators repeat some IDs: the IDs of `headland.build` (`headland:<i>,<j>:...`, `headland-plot:...`) have no face name, so the same ID occurs on more than one face. The pair (batch key, ID) is unique. The manifest gives the count of distinct IDs of each family (`report.ids_distinct`). The generator owner can add the face name; the package then follows with no change.

## 5. Normals, UV sets and the lamp lens UV

These rules exist today only in Blender functions. The command holds their plain form (section 10).

**UV set `Metres`.**
- Static batches and the Rim: for each polygon, take the axis of the largest component of `(b - a) x (c - a)` from its first three corners. Axis x gives `(y, z)`, axis y gives `(x, z)`, axis z gives `(x, y)`. The points are the generator points as 32-bit floats, before the curve (`build.py:41-52`).
- Planet, fine and coarse batches: `GlobeBatch.uv`, in loop order (`neighbourhood.py:55`). The coarse batches have none (`midrise.py:65`).
- Ground: `substrate.skin()` UV (`build.py:103`).

**UV set `Lens`.**
- Static batches that have a lamp key of `materials.LAMP` (`materials.py:13-17`): for each lamp polygon, `(uv - min) / max(0.0001, max - min)` over its corners; 0 for all other polygons (`build.py:53-60`). The array is `lens`, entry `"lens": "array"`.
- Planet and fine batches with one of the keys `cabin`, `service`, `amber`, `cyan`, `route`: the four corners of each quad get `(0,0)`, `(1,0)`, `(1,1)`, `(0,1)` (`neighbourhood.py:56-58`). No array; entry `"lens": "quad"`.

**Shading and sharp edges.** The entry `shading` of a batch names one of these rules. `normal` or `face_normal` holds the result.

| `shading` | Batches | Blender source |
|---|---|---|
| `flat` | static batches and instances not in the next row | `mesh.from_pydata` gives every face the attribute `sharp_face` (`build.py:35`) |
| `angle:38` | `Exchange`, `Arcade`, `Vaults`, `High city`, `Roof streets`, `Upper city`, `Rim`, `Promenade`, `Platforms`, `Freight loop`, `District.*`, `Traveller.*` | `mesh.set_sharp_from_angle` (`build.py:66-69`) |
| `angle:48` | vehicles (`car`, `ground`, `transit`, `freight`) | the same, `build.py:62-69` |
| `smooth` | planet, fine and coarse batches, the ground | `neighbourhood.fill` writes no `sharp_face` and no `sharp_edge` (`neighbourhood.py:42-79`); the ground sets all faces smooth (`build.py:105`) |

The rule of the corner normal:
1. The face normal is the Newell normal of its corners in world metres.
2. For `angle:*` and `smooth`, every face is smooth. `set_sharp_from_angle` sets all faces smooth: the built meshes `Borg.District.*` and `Borg.Exchange` have no `sharp_face` attribute, so the flags of `build.py:67-68` have no effect (L1, `tools/city_package_compare.py`).
3. An edge is sharp if: it has not exactly 2 faces; or its 2 faces use it in the same direction (flipped winding); or for `angle:A`, the angle between the 2 face normals is more than A degrees.
4. The corners of one vertex that are joined across edges that are not sharp form a fan. The normal of each corner of a fan is the sum of the face normals of the fan, each times the corner angle, made unit length.
5. For `flat`, each corner has the face normal; the file holds `face_normal` for each polygon.

Test against the built scene: for each batch that has a mesh in `scene-readout/artifacts/run-1/synth_borg.blend`, `tools/city_package_compare.py` compares the vertex, face, corner and edge counts, the faces with `sharp_face`, and the count of edges with `sharp_edge` with the package rule. Blender computes face normals from float32 world positions, the package from float64. So an edge whose angle is very near the limit can fall on the other side. The batch entry gives the count of such edges (`winding.near_angle`: the cosine within 1e-4 of the limit), and the compare accepts a difference up to that count.

**Winding.** For each level the command reports the count of edges that two faces use in the same direction (flipped winding), of edges with more than 2 faces, and of polygons with zero area (Newell area 0, and under 1 mm²). A renderer with back-face culling needs these counts.

**Triangles.** The package holds polygons as the generators make them. A renderer that needs triangles makes a fan from corner 0. The proof gives the count of polygons with more than 4 corners that are not convex, where a fan is not correct.

## 6. Lights

Colour is linear RGB. Power is in watts as the generators give it, before the runtime scale of `lighting.illuminate` (`lighting.py:165`, `lighting.py:189`).

### 6.1 Lamp runs (`lights/runs.bin`)

From `section.guides()` (`section.py:72-86`). One row for each run:
- `centre` f64 R x 3: survey metres, `section.street_point(edge, across=offset)` (`section.py:49-52`) and the mounting height z.
- `world` f64 R x 3: the centre on the Planet (section 1).
- `direction` f32 R x 2: survey direction along the run.
- `size` f32 R x 2: length and width in metres.
- `power` f32 R: relative radiance (`section.py:81`, `section.py:85`).
- `colour` f32 R x 3: `materials.LAMP[key]`.
- `material` u8 R: index into `["amber", "route"]`.
- ID: `run:<i>,<j>:<u>,<v>:<side>`, side -1, 0 or 1 from the sign of the offset across the street. In `id_text`.

### 6.2 Lamp posts (`lights/posts.bin`)

From `roofscape.lamps()` (`roofscape.py:240-278`) with the rule of `lighting.anchors` (`lighting.py:126-137`):
- `position` f64 N x 3: world, `fabric.project(x + 2.1 dx, y + 2.1 dy, h + rise - 0.29)`.
- `direction` f32 N x 3: unit vector from `position` to `fabric.project(x + 14 dx, y + 14 dy, h + 2)`. Blender keeps this as the -Z axis of a rotation (`lighting.py:135`).
- `colour` f32 N x 3: `(SODIUM, ICE, PEARL)[use]` (`lighting.py:136`).
- `watts` f32 N.
- `junction` i8 N x 2: `fabric.node(x, y)`.
- ID: `post:<n>`, n in the order of `roofscape.lamps()`.

### 6.3 Lamp sockets (in the batch files)

The sockets of the lamp polygons of fine and Landings batches, by the rule of `neighbourhood.fill` (`neighbourhood.py:60-78`): position, aim vector and kind. Colour and power follow from the kind by `lighting.active_lamps` (`lighting.py:154-156`): colour `(PEARL, ICE, SODIUM)[(kind - 1) % 3]`, power 1970 W if kind > 6, 320 W if kind > 3, else 8300 W. The manifest holds this table. ID: the ID of the polygon `socket_polygon`, and `socket:<batch key>:<n>` for the socket itself.

### 6.4 Fixtures (`lights/fixtures.json`)

The lights of `lighting.install` (`lighting.py:23-123`) and the moon (`build.py:213-217`). The command runs `install` against a recorder that stands in for `bpy` and `mathutils`; the recorder keeps what the function sets. This is not a copy: the light list stays in `lighting.py`. The lamp posts of 6.2 come from `lighting.anchors` in the same way. Each fixture: `id` (the Blender object name), `type`, `colour`, `watts`, `reach`, `shadow`, `size`, `size_y`, `spot_size`, `spot_blend`, `shadow_soft_size`, `position` (world) and `direction` (unit vector), or `"placed": "runtime"` for the lights that `illuminate` moves (the 18 terrace pools, the 2 car lamps and the 20 vehicle lights).

### 6.5 Emission table (`lights/emission.bin`)

The source numbers for the flux check of the item `approach`. It is a sum over package data, not a generation rule. An emitting polygon has a key of `materials.LAMP` (a lamp) or the key `tower`, `industrial` or `mass` (windows). Radiance of a key: the linear RGB of `materials.LAMP` for a lamp; `(w, w, w)` for windows, with the far-light weight w of `beacons.py:65-66` (`tower` 0.60, `industrial` 0.24, `mass` 0.41).

One row for each triple of a level (fine, coarse, planet), an ID and an emitting key:
- `row_level` u8, `row_key` u8 (index into the key list of the manifest), the ID in `id_text`.
- `row_centre` f64 x 3: the area-weighted centre of the emitting polygons of the row, world metres.
- `row_area` f64: emitting area in m².
- `row_flux` f64 x 3: area times the radiance of the key.
- `row_cell` i16 x 3: the cell `(face, i, j)` whose centre direction is nearest to the row centre.

For each cell with a row: `cell_area` (3 levels) and `cell_flux` (3 levels x RGB), zero where a level has no emitting polygon in the cell. For each planet batch: `footprint_sum`, the flux of `far/orbital.bin` (RGB x the area of the pixel, m² x radiance, section 7) over the pixels whose nearest cell centre is in the batch window, and `footprint_pixels`, the count of those pixels.

Changed by `approach`, stage 1c: `footprint_sum` was the plain sum of the RGB values of the old far image.

Levels with no emission of their own today: the coarse level has no lamp polygon; its only key is `mass` (`fill`, `neighbourhood.py:48-51`), which emits windows. The ground emits only from maps (`materials.city_ground`, `materials.py:428-446`), not from polygons, so it has no rows.

## 7. Far lights

Changed by `approach`, stage 1c.

The command derives them from the lamp and window polygons of the package batches. It reads no Blender scene. The set of batches is the set that the Blender build holds when `build.py:238` runs: ground, Rim, planet batches, coarse batches (all emitting polygons), and the static batches. The far image follows `beacons.radiance` and `beacons.network`; the bounce follows `beacons.collect` (its bounce sources) and `irradiance.solve` (`irradiance.py:58-78`, `build.py:236-242`). Only the loop over the scene objects is a plain copy; a check compares it with `beacons` on the same batches.

| File | dtype | Shape | Content |
|---|---|---|---|
| `far/orbital.bin` | f32 | 1024 x 2048 x 4 | rows from the south pole, longitude `atan2(x, z)` (`beacons._add`). RGB: mean radiance of the ground. A: network exposure. |
| `far/bounce.bin` | f32 | 1536 x 2304 x 4 | the image `Borg.Bounce`, 8 x 12 slices of 192 x 192 cells of 32 m (`irradiance.py:8-12`) |

The far image (`far/orbital.bin`):
- RGB, unit: mean radiance of the ground, m² x radiance / m², linear RGB, in the radiance unit of the emission table (6.5). Each emitting polygon gives its area x the radiance of its key (a lamp: the linear RGB of `materials.LAMP`; windows: the window weight w in R, G and B, `beacons.WINDOW`). This sum goes bilinear to the 4 pixels round the direction of the polygon centre from the Planet centre, and the sum of each pixel is divided by the area of the pixel on the sphere of `RADIUS` (16 000 m): `2π R² / 2048 x (sin φ₁ - sin φ₀)`, φ the latitude edges of its row (`beacons.pixel_area`). So the flux of a pixel is its value x its area, and the flux of a district is the sum over its pixels (the footprint rule of 6.5). This is the rule of the emission table; the image keeps the flux of the geometry in each district (`approach/proof/STAGE1C.md`).
- No look step is in the data: no gain limit, no lamp colour scaled to a peak of 1, no division by the local peak, no exposure, no compression, no colour by `temper`, no weight by age or depth. Exposure and tone mapping belong to the renderer, the same for all levels.
- Encoding: f32, linear. Values span from 0 to the largest mean radiance of a pixel; a pixel with no emitting polygon is 0.
- A: the exposure of the supply network (`beacons.network`, from the atlas channels 0 and 1, the source of `maps/network`): how strongly the trunks and hubs feed the place, .015 to 1.009, no unit. It is not light and holds no flux. Blender's old far image (`beacons.collect`) multiplies by it; a renderer that multiplies the RGB by it does not keep the flux.
- Blender still makes its own image `Borg.Beacons` with `beacons.collect`; the package does not hold that image.

## 8. The other files

- **Maps** (`maps/<name>.bin`, f32, rows x columns x 4): each map of `materials.data_textures` (`materials.py:41-66`) as the generator makes it: `windows`, `lens`, `cloud`, `rooms`, `alloy`, `paving`, `plates`, `water`, `service`, `relief`, `network` (with the square roots of `materials.py:42-44`), `survey` (the chart of `materials.py:46-51`), `guide`; and `night_blocks` (`substrate.night_blocks`, `substrate.py:70`), which no Blender material uses today. For each map the manifest gives the Blender image name, the interpolation, the extension and the bit depth that Blender uses today: 8 for each image that `materials.image` makes with `float_buffer=False` (`materials.py:22`), and for `Borg.Beacons` and `Borg.Bounce` (`materials.py:52-56`, no float buffer). `Borg.Field` (18 x 18, 32-bit float) is runtime state of `runtime.Display.frame`, not package data.
- **Material recipes** (`materials.json`): `shell`: albedo, metallic and roughness of the 18 keys of `surface.SHELL` (`surface.py:5-24`); `lamp`: the 15 emission colours of `materials.LAMP` (`materials.py:13-17`); `scales`: each metre scale that is inline in `materials.py`, with its value, unit, map, keys and line. A scale is a number that turns metres into map coordinates, or a bump distance in metres.
- **The city section** (`section.json`): `section.sections()` (`section.py:153-166`): each cell with its volume IDs, and each volume with id, x, y, bottom, width, depth and top in survey metres.
- **Control ranges** (`controls.json`): each row of `osc/contract.json` that names the scene `borg` (`runtime.py:30-32`): address, kind, min, max, default, stops, group, the Blender range and effect.
- **Report**: in `manifest.json`, the counts that the generators give while the command runs: for each family the batches, vertices, polygons and IDs; the IDs of the fine and coarse levels that are equal; the lights. The reader test compares the files with this report and with `generator-map/traces/run-1.json`.

## 9. Reserved for the simulation

The folder `events/` and these manifest keys are reserved for the item `simulation-core`. This item writes each key as `null`.
- `events`: the fixed-step event trace of `fabric.Fabric.emit` (`fabric.py:100-107`) with the schema of `catalog.EVENTS` (`catalog.py:21-31`).
- `traffic`: the traffic network and stops: `traffic.NODES`, `traffic.OPEN_LINKS`, `traffic.make_stops()`.
- `catalog`: the catalog records of `catalog.Catalog` (`catalog.py:241-391`).

## 10. Rules that the command copies from Blender functions

The item `blender-reads-package` removes the Blender copy of each rule.

| Rule | Plain form in `city_package.py` | Blender line it copies |
|---|---|---|
| Planet curve of static batches | `curve()` | `build.py:27-33` |
| UV set `Metres` of static batches | `metres_uv()` | `build.py:41-52` |
| UV set `Lens` of static batches | `lens_uv()` | `build.py:53-60` |
| Smooth faces and sharp edges | `shade()` | `build.py:66-69`, `Mesh.set_sharp_from_angle` |
| Lamp sockets of streamed batches | `sockets()` | `neighbourhood.py:60-78` |
| Socket colour and power | `SOCKET_LIGHT` | `lighting.py:154-156` |
| Horizon of planet batches | `horizon()` | `build.py:117-124` |
| Far lights: loop over the batches | `far_lights()` | `beacons.py:51-85`, `build.py:236-242` |
| Far lights: limit by the network | `far_lights()` | `beacons.py:86-102` |
| Survey chart map | `survey_chart()` | `materials.py:46-51` |
| Boarding bridge and shutters | `boarding()`, `shutter()` | `build.py:261-284` |
| Moon light | `moon()` | `build.py:213-217` |
| Watts of the lamp posts for the bounce | `far_lights()` | `build.py:241` |
| Network map | `network_map()` | `materials.py:41-44` |
| Lens UV of streamed batches | rule only (`"lens": "quad"`) | `neighbourhood.py:57-58` |

## 11. Same bytes in every run

- The command calls the generators with the show seed `WORLD = 1979` and the atlas width 4096 (`build.py:173`).
- It computes in 64-bit floats and casts to the file dtype as the last step. The float32 rules of Blender (`build.py:41`) stay float32.
- It writes keys in a fixed order: batches in build order, maps and lights in the order of this file. JSON has sorted keys, no spaces and Python float text. No file holds a time, a path of this machine or a process ID.
- It iterates no `set` without a sort. Two runs in two processes have different string hash seeds; equal hashes show that no order depends on them.
- It reads no cache.

## 12. File format choice

Two candidates, measured on one fine patch in Node (load time and memory):
- A: raw arrays in one `.bin` for each batch, with the JSON manifest (the default).
- B: the same `.bin`, compressed with deflate (zlib, level 6), inflated in Node.

The proof gives the numbers and the choice.

**Renderer form.** A GPU renderer needs triangles and one vertex for each distinct corner. The proof gives the time and memory in Node to turn one fine patch into that form. If it takes more than 4 ms, the command adds a second, GPU-ready form of each streamed batch (same file, same IDs) and keeps the polygon form for Blender.
