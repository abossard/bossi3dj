# scene-readout: proof

The built Blender scene as data.

## State

- `git rev-parse HEAD`: `112f85dfc7a9461c7d749b4427cf2b31a660775a`
- `git diff --stat blender/scenes/synth_borg` (uncommitted changes of another session, measured as they are, not changed by this item):

```
 blender/scenes/synth_borg/beacons.py   |  8 +++++++-
 blender/scenes/synth_borg/build.py     | 16 +++++++++++-----
 blender/scenes/synth_borg/materials.py | 32 +++++++++++++++++++++++++++++++-
 blender/scenes/synth_borg/runtime.py   |  5 ++++-
 blender/scenes/synth_borg/server.py    |  4 ++--
 5 files changed, 55 insertions(+), 10 deletions(-)
```

- SHA-256 of `git diff blender/scenes/synth_borg`: `768eca4b80e3911074138ffe55b30d50073b86fed5a4cee22e5eaedb3ae498e9`. The five files were last changed at 06:32 to 06:34; both runs started after 15:10.
- Blender 5.3.1 (build date 2026-12-08), headless, `--factory-startup --disable-autoexec`.
- Machine: `make status` before the runs: `load_1m` 8.6, `fps_trustworthy` false. This item has no time or frame-rate number.

## The command

```
python3 tools/gpu_lock.py run --owner borg-blender -- \
    .venv/bin/python three/scenes/synth_borg/tools/borg_readout.py --runs 2
```

The GPU lock keeps one Blender on the machine; other panes now run Blender as well. The two recorded runs ran without the lock, before the lead's rule of 15:39; no other Blender ran then (`pgrep -x Blender` was empty before the trial).

For each run N, the script:
1. Starts Blender without a window and runs `build()` of `blender/scenes/synth_borg/build.py`, the build that Studio uses. The `.blend` goes to `artifacts/run-N/synth_borg.blend`.
2. In the same Blender process, prints Blender's own scene statistics (`scene.statistics(view_layer)`).
3. Writes `artifacts/run-N/readout.json` with sorted keys and floats rounded to 6 places. The JSON holds:
   - each material that a scene object uses, with its node tree: each node with type, properties and unlinked input values, and each link as from node, from socket, to node, to socket;
   - each light: type, power in W, colour, shadow, size, location;
   - each mesh: vertex, face and loop counts, materials and UV layers;
   - each object: type, mesh, visibility and collection;
   - the world tree, the compositor tree, node groups, images with a pixel hash, and the EEVEE settings.
4. Sends the Blender output to `traces/run-N.log`, then compares the JSON totals with that log.

Full output of the command: `traces/command-output.txt`.

## Done when

### 1. One command builds the scene without a window and writes one JSON: each material with its nodes and links, each light with type and power, each mesh with its vertex and face counts.

Met. The command is above. The build runs with `-b` (no window). One JSON per run: `artifacts/run-1/readout.json` and `artifacts/run-2/readout.json`, 3,886,621 bytes each.

| What | Count | Source |
|---|---|---|
| Materials, each with nodes and links | 39 (8,089 nodes, 9,826 links in all). These are all the materials of the file: a check of `bpy.data.materials` on the saved file found 39 and none unused. | `jq '.materials'` on `artifacts/run-1/readout.json` |
| Lights, each with type and power | 208: 187 AREA, 12 POINT, 8 SPOT, 1 SUN | `jq '.lights'` |
| Meshes, each with vertex and face counts | 1,496 mesh objects, each with its mesh in `.meshes` | `jq '.meshes'` |

Example record: the light `Borg.Amber trim -106` is `"type": "AREA"`, `"power_w": 8696.173828`.

### 2. The object and face totals equal the totals in the build log of the same run.

Met in both runs. The build log has two independent sources:
- the line `SYNTH-BORG 1705 objects ...` that `build.py` prints;
- the line `BLENDER STATISTICS ... Faces:3,554,475 | ... | Objects:0/701`, which is Blender's own count of the visible scene.

Blender's statistics count a mesh that several objects share only once. Examples: 65 visible cars use `Borg.car.0`, and the two lift cages share one mesh. So the JSON gives `visible_unique_mesh_faces` for this comparison. It also gives `visible_faces` (3,625,729, which counts each object) and `faces` (6,888,915, all objects, hidden ones included).

| Run | Log objects (build.py) | JSON objects | Log visible objects | JSON visible objects | Log faces (statistics) | JSON visible faces, one count for each shared mesh | Equal |
|---|---|---|---|---|---|---|---|
| 1 | 1705 | 1705 | 701 | 701 | 3,554,475 | 3,554,475 | yes |
| 2 | 1705 | 1705 | 701 | 701 | 3,554,475 | 3,554,475 | yes |

Sources: `traces/run-1.log` and `traces/run-2.log` (lines `SYNTH-BORG ...` and `BLENDER STATISTICS ...`), `.totals` of `artifacts/run-N/readout.json`, and the rows in `traces/command-output.txt`.

### 3. Two runs give the same JSON hash.

Met. Two separate Blender processes, each with a full build:

```
4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e  artifacts/run-1/readout.json
4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e  artifacts/run-2/readout.json
```

Last line of the command: `{"same_hash": true, "totals_equal": true}`.

## Output of the two runs

```
{"run": 1, "json": "three/scenes/synth_borg/project/scene-readout/artifacts/run-1/readout.json", "json_sha256": "4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e", "log": "three/scenes/synth_borg/project/scene-readout/traces/run-1.log", "log_objects": 1705, "json_objects": 1705, "log_visible_objects": 701, "json_visible_objects": 701, "log_visible_faces": 3554475, "json_visible_unique_mesh_faces": 3554475, "json_visible_faces": 3625729, "json_faces": 6888915, "meshes": 1496, "lights": 208, "materials": 39, "node_groups": 1, "images": 16, "objects_equal": true, "faces_equal": true}
{"run": 2, "json": "three/scenes/synth_borg/project/scene-readout/artifacts/run-2/readout.json", "json_sha256": "4d593d49bb089e38b047494a3dc8ae6587e32ec493517c33fe9abb3ccf5f323e", "log": "three/scenes/synth_borg/project/scene-readout/traces/run-2.log", "log_objects": 1705, "json_objects": 1705, "log_visible_objects": 701, "json_visible_objects": 701, "log_visible_faces": 3554475, "json_visible_unique_mesh_faces": 3554475, "json_visible_faces": 3625729, "json_faces": 6888915, "meshes": 1496, "lights": 208, "materials": 39, "node_groups": 1, "images": 16, "objects_equal": true, "faces_equal": true}
{"same_hash": true, "totals_equal": true}
```

## Notes

- `artifacts/run-1/synth_borg.blend` is the scene for `blender-baseline` and `blender-cost-split`: `three/scenes/synth_borg/tools/borg_live.py` opens it.
- The readout keeps only the materials that scene objects use. On this build, that set is every material in the file.
- Script: `three/scenes/synth_borg/tools/borg_readout.py`. It writes only under `scene-readout/`.
