# Proof of item city-package

The item is in [TODO.md](../../TODO.md), entry `city-package`. The package definition is [PACKAGE.md](PACKAGE.md), with the lead's five points of [LEAD-ANSWER.md](LEAD-ANSWER.md). Evidence levels: **L1** is a number that a command of this proof prints or writes; **L3** is a statement from the code with its file and line. Trace files are in `../traces/`. The package is in `../artifacts/` (ignored by Git).

## State

- `git rev-parse HEAD`: `112f85dfc7a9461c7d749b4427cf2b31a660775a`. The generator folder has the uncommitted changes of another session: `beacons.py`, `build.py`, `materials.py`, `runtime.py`, `server.py` modified, `irradiance.py` not tracked. SHA-256 of `git diff blender/scenes/synth_borg`: `768eca4b80e3911074138ffe55b30d50073b86fed5a4cee22e5eaedb3ae498e9`, the same as in `scene-readout/proof/PROOF.md`. So the package and the built scene of `scene-readout` come from the same generator source.
- Generator source digest in the manifest (`sources.digest`): `77f009ba3bd497b0e6089b4ecbcc2478af8d0e30889f89d78cd02860d3892ec3`. Per file, the hashes equal the source digest `8ddda810…` of `generator-map/traces/run-1.json` (L1, reader test "the generator sources are the sources of the generator-map run").
- `load_1m` 25.0, `fps_trustworthy` false (`traces/run-1-status.json`, after the runs). Other panes rendered at the same time. Only the format numbers of section 7 are times; they are not part of a "Done when" line.
- No Blender, no GPU job, no port. Every heavy command ran as `python3 tools/gpu_lock.py run --owner borg-package -- <command>`.

## The commands

```sh
# the package (one command); run 2 into a second folder
.venv/bin/python three/scenes/synth_borg/tools/city_package.py --label run-1
.venv/bin/python three/scenes/synth_borg/tools/city_package.py --label run-2 \
    --out three/scenes/synth_borg/project/city-package/artifacts/package-run-2
# the reader test in Node, on each folder
node --test three/scenes/synth_borg/tests/city_package.test.mjs
CITY_PACKAGE=three/scenes/synth_borg/project/city-package/artifacts/package-run-2 \
    node --test three/scenes/synth_borg/tests/city_package.test.mjs
# the hash comparison, independent of the command
(cd .../artifacts/package && find . -type f | LC_ALL=C sort | xargs shasum -a 256) > traces/run-1-shasum.txt
(cd .../artifacts/package-run-2 && find . -type f | LC_ALL=C sort | xargs shasum -a 256) > traces/run-2-shasum.txt
cmp traces/run-1-shasum.txt traces/run-2-shasum.txt
# comparisons with the built Blender scene, and the format measurement
.venv/bin/python three/scenes/synth_borg/tools/city_package_compare.py --label run-1
.venv/bin/python three/scenes/synth_borg/tools/city_package_sharp_precision.py
node three/scenes/synth_borg/tests/city_package_format.mjs --runs 15 --out traces/run-1-format.json
```

`city_package.py` imports the generator modules of `blender/scenes/synth_borg/` in plain Python. For the 4 modules that import `bpy` (`build`, `lighting`, `materials`, `runtime`: see `generator-map`), it puts a recorder in the place of `bpy` and `mathutils`. The recorder keeps what a function sets and starts no Blender. The command exits 1 when a copy check fails (section 3).

## Done when

| Done when | Met | Evidence |
|---|---|---|
| One command writes the package from the generators with no Blender: geometry batches, stable IDs, lamp runs, far lights from those lamp runs, the city section, material recipes in metres, control ranges. | Yes | L1, `traces/run-1.log`, `traces/run-1-summary.json`: exit 0, 178.99 s, 1,948 files, 2,771,385,384 bytes. 1,924 geometry batches; an ID table and a `polygon_id` for each polygon; 344 lamp runs, 7,780 lamp posts, 208 fixtures, the sockets; far lights `far/orbital.bin` and `far/bounce.bin` from the lamp and window polygons of the batches (the lamp runs of `section.guides` place the lamp polygons, `architecture.py:276`, `architecture.py:414`); `section.json`; `materials.json` with 33 metre scales; `controls.json` with 25 rows. 142 copy checks, 0 failed (`traces/run-1-checks.json`). |
| Two runs give the same file hashes. | Yes | L1. `cmp traces/run-1-files.json traces/run-2-files.json`: identical; `files_digest` `387e731fc67129f685e6d57316756c2ab0d194f65587072280861c11133eddbb` in both summaries. Independent `shasum`: `traces/run-1-shasum.txt` and `traces/run-2-shasum.txt`, 1,948 lines each, `cmp` identical, both files `919973f77dadb4e7439d3e4c112ff5d07fad35583197f19a1dd8098be4ce8e70`. Two processes, `PYTHONHASHSEED` not set. |
| A reader test in Node loads every file and finds the counts and IDs that the generators report. | Yes | L1, `traces/run-1-reader.log` and `traces/run-2-reader.log`: 10 tests, 10 pass, 0 fail on each folder. The test reads all 1,948 files and checks the SHA-256 of each. It compares with two sources: the report that the generators give while the command runs (`manifest.report`), and the independent run `generator-map/traces/run-1.json`. |

## Output of the two runs

`traces/run-1-summary.json` and `traces/run-2-summary.json` (labels and seconds aside, the same):

```json
{"seconds":177.8,"checks":142,"checks_failed":0,"files":1948,"files_digest":"387e731fc67129f685e6d57316756c2ab0d194f65587072280861c11133eddbb","sources_digest":"77f009ba3bd497b0e6089b4ecbcc2478af8d0e30889f89d78cd02860d3892ec3"}
{"seconds":170.2,"checks":142,"checks_failed":0,"files":1948,"files_digest":"387e731fc67129f685e6d57316756c2ab0d194f65587072280861c11133eddbb","sources_digest":"77f009ba3bd497b0e6089b4ecbcc2478af8d0e30889f89d78cd02860d3892ec3"}
```

Steps of run 1 (`traces/run-1.log`): network 1.8 s, maps 2.6 s, ground 0.2 s, Rim 3.2 s, planet 17.9 s, patches 70.5 s, static 52.8 s, instances 0.3 s, lights 0.1 s, far lights 7.0 s, emission 20.8 s. Peak memory 5.2 GB.

Reader test, run 1 (`traces/run-1-reader.log`):

```
✔ every batch file has its hash, its arrays and consistent counts
✔ all 600 patches are in the package, each with an address
✔ batch, vertex, polygon and ID counts equal the generator report of each family
✔ the IDs of each family equal the generator IDs (digest of the sorted list, count of distinct IDs)
✔ the fine and the coarse form of a parcel keep one ID
✔ the generator sources are the sources of the generator-map run
✔ counts equal the generator-map run
✔ lamp runs, posts, fixtures and sockets
✔ emission table: rows for the fine, coarse and planet levels, a footprint for each planet batch
✔ far lights, maps, section, materials and controls
ℹ tests 10  ℹ pass 10  ℹ fail 0
```

## 1. Counts and IDs (L1, `manifest.report`, checked by the reader test)

| Family | Batches | Vertices | Polygons | IDs | Distinct IDs | generator-map row |
|---|---:|---:|---:|---:|---:|---|
| fine (`neighbourhood.district`) | 596 | 15,836,390 | 13,717,724 | 438,667 | 424,211 | same |
| coarse (`midrise.build`) | 596 | 2,276,616 | 1,422,885 | 284,577 | 284,577 | same |
| globe | 149 | 506,280 | 444,398 | 30,941 | 30,941 | same |
| terraces + upper | 149 + 149 | 1,077,688 + 1,474,916 | 808,266 + 805,519 | 68,381 + 58,679 | same | 298 / 2,552,604 / 1,613,785 / 127,060 |
| motorway | 117 | 408,832 | 363,428 | 9,800 | 9,800 | same |
| landings | 43 | 51,696 | 38,772 | 43 | 43 | same |
| Rim (`seam.build`) | 1 | 415,656 | 290,514 | 815 | 815 | same |
| static (after `brace`) | 99 | 3,508,698 | 2,370,441 | 1,776 lots | 1,776 | same; 1,776 lots of `architecture.districts()` |
| ground | 1 | 98,306 | 98,304 | - | - | same |
| instances | 24 | 50,144 | 41,380 | - | - | lift cage, 7 commuters, 12 vehicles: same |

- All 600 patches are in `manifest.patches`; 596 have a fine and a coarse batch, both with the window of their patch.
- Fine and coarse keep one ID: all 284,577 coarse parcel IDs are IDs of the fine batch of the same patch (`report.fine_coarse`).
- The digest of the sorted IDs of each family equals the digest of the generator IDs.

## 2. The package parts that the brief names

- **Geometry batches, frames.** Positions are 32-bit floats relative to a 64-bit origin of each batch. Static batches hold both forms: `survey` (flat) and `position` (curved, `build.py:27-33`). PACKAGE.md section 1 says where the curve happens.
- **Detail levels by address.** Levels `fine`, `coarse`, `planet`, `local`, `ground`, `instance`. Fine and coarse batches have the patch window `[face, i0, j0, i1, j1]`; planet batches their 20 x 20 or 1-cell window and the horizon data of `build.py:117-124`.
- **Stable IDs to the polygon.** Each polygon has a `polygon_id`. The Blender build drops them today (`generator-map` PROOF, "Stable IDs"). Static lots: the command records the polygon range of each lot while `static_batches` runs; `supports.brace` only appends polygons, so the ranges stay valid (copy check).
- **Normals, UV sets, lens UV.** Plain copies of `build.py:41-69` and `neighbourhood.py:55-58`. Copy checks: section 3. Shading rule tested against the built scene: section 4.
- **Lamp runs, fixtures, sockets.** Each with position, direction, colour, power and ID (PACKAGE.md section 6). The 208 fixtures have the same names and types as the 208 lights of `scene-readout`; the fixed ones have the same colour, positions within 6.02e-05 m (copy check). 40 fixtures are placed at run time.
- **Far lights** from the lamp and window polygons of the batches: section 5.
- **City section** (14,506 volumes, 1,099 cells), **material recipes** (18 shell keys, 15 lamp keys, 14 maps, 33 metre scales each with its line), **control ranges** (25 rows of `osc/contract.json`, the same addresses as the contract in the reader test).
- **Simulation events**: keys `events`, `traffic`, `catalog` are reserved and `null` (PACKAGE.md section 9).

## 3. Copy checks (L1, `traces/run-1-checks.json`, 142 checks, all equal)

Each rule that the command copies from a Blender function runs a second time in its Blender form against the recorder. The two outputs must be equal, bit for bit.

| Check | Count | What is equal |
|---|---:|---|
| `build.data` on each static batch, the Rim and each instance | 124 | curved vertices, UV `Metres`, UV `Lens`, smooth flags, sharp angle, lamp mounts of the vehicles |
| `neighbourhood.fill` on each planet, fine and coarse batch | 1 (1,799 batches) | material slots, UV `Metres`, UV `Lens`, sockets |
| `beacons.collect` on the package batches, same order | 1 | orbital image and bounce sources |
| maps: 8-bit pixels as Blender reads them back | 13 | the pixel hash of each `Borg.*` image in `scene-readout/artifacts/run-1/readout.json` |
| fixtures against the lights of `scene-readout` | 1 | names, types; colour and position of the fixed ones |
| `lighting.anchors` lamp posts | 1 | the aim axes |
| `supports.brace` appends only | 1 | the first faces of each batch |

## 4. Shading and sharp edges against the built scene (L1, `traces/run-1-blend.json`)

`tools/city_package_compare.py` reads `scene-readout/artifacts/run-1/synth_borg.blend` as data. 732 package batches have a mesh in that file.

| Shading | Meshes | Vertex, face, corner, edge counts equal | Faces with `sharp_face` equal | Sharp edges: Blender / package |
|---|---:|---:|---:|---|
| `smooth` | 608 | 608 | 608 | 0 / 0 |
| `flat` | 6 | 6 | 6 | 0 / 0 |
| `angle:38` | 106 | 106 | 106 | 4,654,560 / 4,654,558; 22 edges differ, in 6 meshes |
| `angle:48` | 12 | 12 | 12 | 15,308 / 15,308 |

- The first build of this item took the batches of `fill` as flat. The file shows that Blender shades them smooth: `Borg.Globe.*` and `Borg.Midrise.*` have no `sharp_face` attribute. It also shows that `set_sharp_from_angle` sets every face smooth: `Borg.District.*` has no `sharp_face`. PACKAGE.md section 5 now states both rules.
- The 22 different edges have an angle at the limit of 38°. `tools/city_package_sharp_precision.py` (`traces/sharp-precision.json`) counts the sharp edges of the 98 static and Rim meshes twice. With float64 positions, 92 counts equal Blender; with positions rounded to float32, 93 equal. The 6 meshes that change between the two move by 1 to 9 edges. Blender decides these edges with its own float32 arithmetic, which the package does not copy.

## 5. Far lights against the built scene (L1, `traces/run-1-blend.json`)

The packed PNG images `Borg.Beacons` and `Borg.Bounce` of the built file give the pixel hash of `readout.json` when decoded (`extraction_equals_readout_hash: true`). So they are the images that Blender renders with.

| Image | Pixels | Different 8-bit pixels | Largest step | RGB sum package / Blender |
|---|---:|---:|---:|---|
| orbital (`far/orbital.bin`) | 2,097,152 | 95 | 1/255 | 1,875,961 / 1,875,955; 1,575,569 / 1,575,566; 1,743,346 / 1,743,350 |
| bounce (`far/bounce.bin`) | 3,538,944 | 1,677 | 71/255 | 59,013,906 / 59,014,000; 56,267,084 / 56,267,142; 58,383,617 / 58,383,659 |

The plain loop gives the same images as `beacons.collect` on the same package data (copy check). So the difference comes from the inputs: Blender takes polygon centres, areas and normals from its float32 mesh; the package computes them in float64 from the generator points. Assumption, not measured: in the bounce atlas a polygon centre near a 32 m cell boundary moves to the next cell (`irradiance.py:42`), and the 8 diffusion steps spread that step (`irradiance.py:64-73`).

## 6. The lead's five points (LEAD-ANSWER.md)

1. **Emission table** `lights/emission.bin` (L1, `manifest.report`): 1,084,206 rows (fine 726,796; coarse 284,577; planet 72,833), sums for 58,887 cells at the three levels, and the orbital sum over the footprint of each of the 607 planet batches. The coarse level has no lamp polygon (only `mass` windows); the ground has no emitting polygon.
2. **Renderer form**: section 7.
3. **Boarding bridge and shutters** are instance batches (`instance/Boarding`, `instance/Door.-1`, `instance/Door.1`; copied rule `build.py:261-284`, copy-checked). **Bodies** Limb, Relay and Ember are in `manifest.bodies`. **Lamp mounts** are in the entry of each vehicle batch (copy-checked against `build.data`). Gliders and ribbons are not in the package (PACKAGE.md section 3).
4. **Winding** (L1, `manifest.report.winding`): flipped edges 0 and polygons with zero area 0 at every level; polygons under 1 mm² 0. Edges with more than 2 faces: 0. Open edges: coarse 1,138,308 (the 5-quad bodies have no floor), planet 953,896, local 123,904; fine and ground 0.
5. **Size** (L1, `traces/run-1-summary.json`): batches 2,028,169,508 bytes; maps 546,308,096; lights 100,683,106; far 90,177,536; manifest.json 4,583,820; section.json 1,445,993; controls.json 10,913; materials.json 6,412; total 2,771,385,384 bytes. The bit depth of each map in Blender is in `manifest.maps[*].blender_bits` (8 for each map Blender uses; `night_blocks` has none).

## 7. File format and renderer form (L1, `traces/run-1-format.json`)

`tests/city_package_format.mjs`: 15 new Node processes (v26.15.0) for each value. Load = read the file (and inflate for B), make the typed arrays, read each array once. Measured while other panes worked (`load_1m` 25.0).

| Fine patch | Bytes A / B | Load A median (p90) | Load B median (p90) | Memory after load A / B |
|---|---|---|---|---|
| largest, `Precinct.zenith.8.7` (34,888 vertices, 29,674 quads) | 2,765,468 / 1,344,139 | 1.11 ms (1.23) | 6.24 ms (6.83) | 2.6 MB / 6.6 MB array buffers |
| median, `Precinct.zenith.8.8` | 2,175,692 / 1,038,008 | 0.98 ms (1.03) | 5.01 ms (5.49) | 2.1 MB / 5.1 MB |

Choice: **A, raw arrays with the JSON manifest.** B halves the bytes on disk but loads 5 to 6 times slower and needs 2.5 times the memory during the load.

Renderer form (triangles from a fan, one vertex for each corner with position, normal, UV and ID): on the largest patch 59,348 triangles and 118,696 vertices, 2.6 MB of new arrays. Time: 0.74 ms median when Node has compiled the function; 2.89 ms median and 4.61 ms p90 for the first call in a new process. Median patch: 0.57 ms, and 3.79 ms (p90 3.91 ms) for the first call. Decision: **no second, GPU-ready form**, because only the first conversion of a session is over 4 ms at p90 and the others take under 1 ms. This is a decision on the lead's limit; the lead can ask for the GPU form, and the command can add it to the same files.

## Findings for the lead

1. The generator repeats IDs across batches: 9,329 fine IDs occur on more than one face, all from `headland.build` (`headland:<i>,<j>:...` 2,723, `headland-plot:...` 6,606), because these IDs have no face name. The pair (batch key, ID) is unique. Fix in the generator (`blender/` is read only for this item).
2. The city section has 537 IDs of the form `bank:<x>,<y>:upper` that name more than one volume (14,506 volumes, 12,842 distinct IDs).
3. 7,126 polygons of the static batches have more than 4 corners and are not convex (of 178,160 with more than 4 corners). A fan from corner 0 is wrong for them. The renderer form of section 7 is measured on fine patches, which have only quads.
4. The `use_smooth` flags of `build.py:67-68` have no effect in the built scene (section 4). The item `blender-reads-package` can remove those lines.

## Assumptions

| Assumption | Test that can remove it |
|---|---|
| The bounce difference of section 5 comes from polygon centres at 32 m cell boundaries. | Compute the far-light inputs from float32 positions with Blender's float32 formulas and count the changed cells. |
| A renderer converts many patches in one session, so the warm time of section 7 is the one that counts. | `kit-scene` measures the streaming of patches in the running scene. |
| The order of the Blender scene objects in `beacons.collect` is Planet, City, Stations, in build order. | The orbital image differs in 95 pixels by 1/255 only (section 5); a different order would change more. |

## Limits

- The package holds the city as the generators make it with seed 1979 and atlas width 4096. Another seed needs a new run.
- Not in the package: gliders and ribbons (made at run time), the runtime image `Borg.Field`, simulation events (reserved).
- The compare tools read `scene-readout/artifacts/run-1/` as it is now (`blend_sha256` `3ceacfdcb83a8d43b137b7920c8b2c5aeaadd5578259493361d90c49744149a2` in `traces/run-1-blend.json`).
