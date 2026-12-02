   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:azure-devops-copilot-plugin:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agenticdeck-gh-app-extensions:agenticdeck-canvas)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-flow)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-wiki)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:work-map)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:cxe-pr-reviews)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:slopometer)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:azure-devops)

 ! MCP servers: 1 still pending (godot-mcp). Open /mcp for details.

Checking the robot build pipeline, source assets, and `vork` capabilities to ground the critique and rewrite in the actual project.

 ● skill(bossycode:stop-slop)

 ● Todo added 4 items, 3 dependencies
   │ Inspecting robot pipeline and raw assets
   │ Inspecting vork and Blender glTF tooling
   │ Formulating 4-part expert critique
   │ Rewriting brief for deeper task
   │ Dependency: formulate-critique → inspect-repo
   │ Dependency: formulate-critique → inspect-vork-blender
   └ Dependency: rewrite-prompt → formulate-critique

 MD Read robot/build/DESIGN.md L1:250 (108 lines read)

 MD Read robot/README.md 41 lines read

 PY Read robot/build/exchanges.py L1:250 (250 lines read)

 PY Read robot/build/library.py L1:250 (27 lines read)

 MD Read robot/CONTRACTS.md 91 lines read

 ✗ Shell Inspect vork ve… Permission to run this tool was denied due to the following rules: `shell`
   vork --version; echo "=== HELP ==="; vork help; echo "=== NODES ==="; vork help nodes; echo "===
   ANIMATION ==="; vork help animation; echo "=== CAMERAS ==="; vork help cameras; echo "=== CHECK
   ==="; vork help check; echo "=== ASK ==="; vork help ask

 / Search "robot/**/*" 54814 files found                                                         13s

I am reading `build_robot.py`, the giant rig notes, and the port docs in the repo so the critique and rewrite match the real rig, motion pipeline, and `vork` setup.

 PY Read robot/build/build_robot.py L1:260 (260 lines read)

 PY Read robot/build/build_robot.py L261:520 (260 lines read)

 PY Read robot/build/build_robot.py L521:850 (330 lines read)

 PY Read robot/build/build_robot.py L851:1200 (223 lines read)

 / Search "*.py" in robot/build 51 files found

 / Search "*.md" in robot/build 15 files found

 / Search "**/*" in robot/build/review 69 files found

 / Search "**/*" in docs 417 files found

I read `build_robot.py`, `DESIGN.md`, `CONTRACTS.md`, `library.py`, and `exchanges.py`. Next, I will read `retarget.py`, `GIANT.md`, `robot-motion-rebuild.md`, and search the repo for `vork` usage and conventions.

 MD Read docs/handover/robot-motion-rebuild.md L1:260 (54 lines read)

 MD Read docs/handover/robot-orchestrator.md L1:260 (79 lines read)

 PY Read robot/build/retarget.py L1:260 (260 lines read)

 MD Read docs/port/briefs/metaprompt.md 7 lines read

 MD Read robot/build/GIANT.md L1:260 (79 lines read)

 PY Read robot/build/review/giant_strays.py 59 lines read

 PY Read robot/build/review/giant_points_check.py 69 lines read

 ○ Search "vork" Timed out                                                                       20s
   timeout

 ✗ Read robot/build/probe/step2/meta-gltf.out view_range out of bounds

 MD Read vork/synthwave-probe/README.md 13 lines read

 PY Read robot/build/moves.py L1:200 (200 lines read)

 MD Read docs/port/briefs/kit-post-deep.md L1:160 (84 lines read)

 PY Read robot/build/retarget.py L261:550 (290 lines read)

 {} Read robot/package/v1/manifest.json L1:120 (120 lines read)

 PY Read vork/synthwave-probe/build.py L1:260 (82 lines read)

 / Search "**/*" in vork 22 files found

Inspecting the remaining rig, giant, retarget, and clip-data files to find every technical edge case in the Blender-to-glTF-to-vork pipeline.

 PY Read robot/build/retarget.py L500:650 (140 lines read)

 PY Read robot/build/mocap.py L1:260 (260 lines read)

 PY Read robot/build/review/giant_probe.py 159 lines read

 PY Read robot/build/review/inspect_asset.py 68 lines read

 PY Read robot/build/review/mocap_rebake.py 37 lines read

 {} Read robot/package/v1/clip_data/idle_guard__front.json L1:60 (60 lines read)

 {} Read robot/package/v1/camera/front.json L1:50 (50 lines read)

 PY Read robot/build/review/motion_dump.py L1:160 (92 lines read)

 MD Read docs/lessons-learned-blender.md L1:200 (104 lines read)

 MD Read docs/port/look/question.md 34 lines read

 MD Read docs/port/briefs/robot-gltf.md 32 lines read

 PY Read robot/build/review/material_library.py L1:160 (55 lines read)

 {} Read vork/synthwave-probe/scene.json L1:120 (120 lines read)

 / Search "**/*.{json,txt,md}" in robot/assets 1 file found

 / Search "*/*.{json,md}" in robot/build/probe No matches found                                   5s

 / Search "*/*/*.json" in robot/build/probe No matches found                                     17s

 PY Read robot/build/exchanges.py L240:420 (76 lines read)

 PY Read robot/build/variants.py L1:200 (121 lines read)

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 PY Read robot/build/tests/test_exchanges.py L1:120 (120 lines read)

 PY Read robot/build/tests/test_library.py L1:120 (72 lines read)

 PY Read robot/build/review/mocap_audit.py L1:160 (160 lines read)

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 ● Get file or directory contents  [{"type":"dir","name":".cargo","path":".cargo"},{"type":"file","n

 ● Fetching web content https://raw.githubusercontent.com/voyager-so/vork/… Here is the raw content:

 ● Search code (MCP:… {"incomplete_results":false,"items":[{"name":"fuzz.rs","path":"crates/vork-...

 ● Search code (MCP:… {"incomplete_results":false,"items":[{"name":"mod.rs","path":"crates/vork-r...

 ● Get file or directory contents  [{"type":"file","name":"HELP.txt","path":"libraries/std/HELP.txt"

 ● Get file or directory contents  [{"type":"dir","name":"moda-assets","path":"crates/moda-assets"},

 ● Get file or directory contents  successfully downloaded text file (SHA: f29977c78bde3631401d0e0ed

 ● Get file or directory contents  successfully downloaded text file (SHA: e529545335401c4269e57f64b

 ● Get file or directory contents  successfully downloaded text file (SHA: f04fe34b761c29aaca9f185e1

 ● Get file or directory contents  successfully downloaded text file (SHA: 6515a411bb0cf088622ef670d

 ● Get file or directory contents  Output too large to read at once (21.6 KB). Saved to: /var/folder

 ● Get file or directory contents  successfully downloaded text file (SHA: c0fddddda09198d6e10af1c03

 ● Get file or directory contents  successfully downloaded text file (SHA: 6ee9b32914d7e48ab6977b76e

 ● Get file or directory contents  successfully downloaded text file (SHA: 94333a7e8845d56efc59b8aad

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796218980032-copilot-too L1:260 (260 lin…
        l-output-d0919d047ca041bf8aff63acc0f59249.txt

 ● Get file or directory contents  successfully downloaded text file (SHA: 5e652adacfdbd9581e3f5d799

 ● Get file or directory contents  successfully downloaded text file (SHA: 326bb1e4eaaa5a4ea538f0066

 ● Get file or directory contents  successfully downloaded text file (SHA: 5ff1ad7b222879b2704003308

 ● Get file or directory contents  successfully downloaded text file (SHA: fa3301e0589becdb8d7a862df

 ● Get file or directory contents  Output too large to read at once (24.2 KB). Saved to: /var/folder

 ● Get file or directory contents  successfully downloaded text file (SHA: eedb1dd93bbef99467a453f50

 ● Get file or directory contents  [{"type":"file","name":"animation.rs","path":"crates/vork-render/

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796218993435-copilot-too L1:260 (260 lin…
        l-output-93eab3a10e1d4163a3a7a4bb772b94a3.txt

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796218993435-copilot-t  L261:550 (290 lin…
        ool-output-93eab3a10e1d4163a3a7a4bb772b94a3.txt

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796218980032-copilot-t  L261:600 (314 lin…
        ool-output-d0919d047ca041bf8aff63acc0f59249.txt

 ● Get file or directory contents  successfully downloaded text file (SHA: b0b45ef0e04f67253d685197a

 ● Get file or directory contents  [{"type":"file","name":"style.rs","path":"crates/vork-render/src/

 ● Get file or directory contents  Output too large to read at once (45.1 KB). Saved to: /var/folder

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219015701-copilot-too L1:260 (260 lin…
        l-output-f05b2a9a4526444ea8a7024665e63c18.txt

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219015701-copilot-t  L551:900 (350 lin…
        ool-output-f05b2a9a4526444ea8a7024665e63c18.txt

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219015701-copilot-t  L261:550 (290 lin…
        ool-output-f05b2a9a4526444ea8a7024665e63c18.txt

 ● Get file or directory contents  Output too large to read at once (35.9 KB). Saved to: /var/folder

 ● Get file or directory contents  Output too large to read at once (69.6 KB). Saved to: /var/folder

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219029499-copilot-t  L551:900 (260 lin…
        ool-output-2d75d7060c0a4ccf920839b16590e532.txt

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219029499-copilot-t  L261:550 (290 lin…
        ool-output-2d75d7060c0a4ccf920839b16590e532.txt

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219029499-copilot-too L1:260 (260 lin…
        l-output-2d75d7060c0a4ccf920839b16590e532.txt

 ● Get file or directory contents  successfully downloaded text file (SHA: 88157ef1d4016aceb891121d2

 ● Get file or directory contents  Output too large to read at once (123.1 KB). Saved to: /var/folde

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219029668-copilot-t  L261:550 (290 lin…
        ool-output-4837fe46f26844988a01e19ba6968d84.txt

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219029668-copilot-too L1:260 (260 lin…
        l-output-4837fe46f26844988a01e19ba6968d84.txt

 ● Search code (MCP:… {"incomplete_results":false,"items":[{"name":"canvas_color_filter.rs","path...

 ● Search code (MCP:… {"incomplete_results":false,"items":[{"name":"values.rs","path":"crates/vor...

 ● Get file or directory contents  successfully downloaded text file (SHA: 072d86afc04250cfc5910917c

 ● Get file or directory contents  successfully downloaded text file (SHA: a3de5226559bb0a1d661665a9

 ● Get file or directory contents  successfully downloaded text file (SHA: 2ff3c96663e88104256f00d9b

 ● Get file or directory contents  successfully downloaded text file (SHA: 7e88d78013144ae732231b689

 / Search "fn (camera_projection|node_view|node_world)" (/var/folders/l9/k78n64d137x2… 3 lines found

 ● Get file or directory contents  successfully downloaded text file (SHA: c4e3ae74a741d2c89baac533f

 / Search "(slerp|Rotation|Interpolation::Linear|sample_curve|fn sample)" (/var/fold… 41 lines found

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219042007-copilot-too L1:160 (160 lin…
        l-output-1c02fb18eaa94c1ba03a754d9d2388c5.txt

 / Search "fn (camera_projection|node_view|node_world)" (/var/folders/l9/k78n64d137x2… 3 lines found

 ● Search code (MCP:… {"incomplete_results":false,"items":[{"name":"splats.rs","path":"crates/vor...

 ● Get file or directory contents  Output too large to read at once (141.0 KB). Saved to: /var/folde

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219015701-copilot-t  L730:850 (121 lin…
        ool-output-f05b2a9a4526444ea8a7024665e63c18.txt

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219029668-copilot-t L1180:1245 (66 li…
        ool-output-4837fe46f26844988a01e19ba6968d84.txt

 / Search "\.matrices\(" (/var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/179621902… 21 lines found

 ● Get file or directory contents  Output too large to read at once (26.1 KB). Saved to: /var/folder

 ● Read /var/folders/l9/k78n64d137x240x8680jjsd00000gn/T/1796219015701-copilot-t  L820:920 (101 lin…
        ool-output-f05b2a9a4526444ea8a7024665e63c18.txt

 ✔ Todo completed 4 items
   │ inspect-repo
   │ inspect-vork-blender
   │ formulate-critique
   └ rewrite-prompt

## 1. What a top pipeline TD would do here that you are not asking for

- **Audit the live scene graphs in `robot.blend` before choosing export flags.** Six traps sit directly in `robot.blend` and `vork` 0.6.3:
  - **Viewport depsgraph vs render depsgraph:** Blender's glTF exporter evaluates viewport state (`hide_viewport`, modifier `show_viewport`, `Subsurf.levels`), not render state (`hide_render`, `show_render`, `render_levels`). In `robot.blend`, the giant collection has `hide_render = True`, while `WGT-*`, `battery`, and `cable_tube` objects are hidden only in render, and Security Bot has `Subsurf` modifiers up to render level 3 (capped to 1 in low quality). Exporting without aligning viewport state to render state emits widgets, stray 4 m cable tubes, or the wrong subdivision geometry.
  - **Non-deform parent chains and missing giant points:** On `Android`, `foot.L` and `foot.R` are deform bones whose parents are `foot_ik.L` and `foot_ik.R`, which have `use_deform = False`. On `RIG-security_bot` (CloudRig, 206 bones, scaled ~3.08x), deform bones sit under mechanism bones, rigid parts attach to non-deform bones, and `robot.blend` has no `point.g_*` empties at all. Worse, `build_robot.py:giant_points()` puts `g_core` at the midpoint of `Chest`, whereas a glTF joint sits at a bone's head. Dropping non-deform bones blindly breaks `foot.*`, breaks Security Bot parts, and drops `GIANT_POINTS`.
  - **Bone-parenting tail offset and skinning vs modifiers:** `build_robot.py:_bone_parent()` parents every `m2000.*` mesh and `point.*` empty with `parent_type = 'BONE'` (attached to the bone tail, not its head). Security Bot mixes skinned meshes (`Armature` modifier) with rigid meshes and non-armature modifiers (`Subsurf`, `Mirror`, `Bevel`). Setting `export_apply = True` on skinned meshes can break or discard skinning, while `export_all_influences = False` (Blender's default) silently truncates vertices with more than 4 influences.
  - **`vork` 0.6.3 hard import rejections:** `vork` rejects any glTF file with duplicate node names (breaking `vork ask` and `node.asset.nodes.<name>`), any cycle in even unselected nodes, non-triangle primitives (loose edges or points), non-strictly-monotonic or negative timestamps, or any skinned vertex whose weight sum is `<= 0` (which Blender leaves at rest while `vork` aborts). Any node with a zero scale component hides its entire subtree.
  - **Blender 5.x Slotted Actions and cross-action state bleed:** Each Action in `robot.blend` has its own frame length (58, 116, or 232 frames) and keys a different bone subset (`bake_moves` keys `CHANNEL_BONES` plus `EXTRA_BONES` at rest; `retarget.bake` keys torso, IK targets, poles, and hands; `bake_exchanges` keys 6 giant controls). Exporting actions without resetting pose state between actions or baking per-action evaluated transforms leaks poses across clips or exports the wrong frame range.
  - **Material, UV, and surface loss for step 2b:** `m2000`'s `body` shader uses a `ColorRamp`, and Security Bot's shaders mix `.tif` textures (`wiped_paint`, `dents`, `scratches`, `carbon_fiber`). Plain glTF drops procedural nodes, drops object-linked material slots whose mesh slot is empty, loses UV layer names, and can bloat `.glb` size past 20 MB when Blender converts `.tif` maps to PNG.
- **Check full 6-DOF orientation, not only point translation.** A piece or point can land at the exact right position while twisted or mirrored (handedness flip, bone-tail offset bug, or quaternion conjugate error). Translation-only parity misses that completely.
- **Verify subframe motion-blur fidelity and cross-clip seams.** `robot/build/DESIGN.md` renders Clips with `motion_blur_shutter = 0.25` (centered). Blender's glTF exporter defaults to `export_optimize_animation_size = True`, which drops intermediate keys and breaks `LINEAR` / `SLERP` motion at `t = (f ± 0.125)/30` and `t = (f + 0.5)/30`. Even with every integer frame keyed, baked joint SLERP can diverge from Blender's nonlinear IK between frames, and frame 0 / last-frame clamping changes endpoint shutter velocity. You also need cross-animation seam checks inside `vork` (Idle frame 0 vs last frame; Move ends vs Key Pose Idle) to prove zero state bleed across Actions.
- **Do not trust `vork ask` `screen` or Python re-projections alone.** In `vork` 0.6.3, `ask` with `read: "screen"` returns `null` for empty nodes (no mesh bounds) and integer-floored/ceiled pixel boxes for meshes. Also, `vork check` and `vork ask` run strictly on the CPU: they never open a GPU, never run `vork`'s GPU skinning shader, never build a BLAS, and never test backface winding, outward normals, or `std/camera` ray projection.
- **Verify geometry winding, normals, and depth convention end to end on real rendered pixels.** A bounding box matches even when a mesh is inside out, has zeroed normals, or has corrupted interior vertices. Comparing a fast 2-frame matte and depth render from `vork` against Blender exercises the entire real stack with zero shared test code.

## 2. Rawest material to start from

- **The live binary `robot/build/robot.blend` itself** (inspected headless with `--disable-autoexec`), not `DESIGN.md` or `GIANT.md`. Example of doc drift already in the repo: `DESIGN.md` states 28 mm for `ShotCamera.front`, while `build_robot.py` builds it at 32.0 mm. Inspect directly: every armature's bone hierarchy, `use_deform`, constraints, and drivers; every mesh's `parent_type`, modifier stack order, `show_viewport` vs `show_render`, `levels` vs `render_levels`, triangle count, vertex-group weight sums, max influences per vertex, UV layer names, and material slot links (`DATA` vs `OBJECT`); every Action's Blender 5.x slots and exact frame ranges.
- **The exact source code of `build_robot.py`, `retarget.py`, `exchanges.py`, `library.py`, and `moves.py`** (specifically `_rig_bones`, `_bone_parent`, `import_m2000`, `build_points`, `import_giant`, `giant_points`, `build_cameras`, `_use_move`, `export_clip_data`, and `_project`) to match exact frame ranges, point definitions (including `g_core` at the `Chest` midpoint), and planar depth projection.
- **The installed Blender 5.x `io_scene_gltf2` Python addon source** inside `/Applications/Blender.app/Contents/Resources/` (its real operator parameters, Blender 5.x Slotted Action handling, `export_def_bones` re-parenting behavior, bone-parent offset logic, and modifier-apply rules).
- **The installed `vork` 0.6.3 binary, schema, and help topics** (`vork help nodes`, `animation`, `cameras`, `ask`, `check`, `sdk`, `export`, plus its JSON schema): exact Y-up axis mapping `(x, z, -y)`, quaternion order `[x, y, z, w]`, `std/camera` inputs (`lens`, `sensor_width`, `sensor_height`, `fit`, `shift`, `clip_start`, `clip_end`), rational `at` times (`"f/30"`), `ask` return shapes, and `node.asset.materials` binding rules.
- **The raw exported `.glb` binary chunks** (parsed directly in Python via `struct` + `json` from the GLB JSON chunk and BIN accessors), not just summary logs from Blender.

## 3. Specific methods and tools

- **Pre-export Blender audit (headless; open it as `build_robot.py` does, with auto-run scripts as the build left them, so drivers evaluate as in the render):** Dump a structured inventory of `robot.blend` (bones, constraints, modifiers, mesh bindings, max bone influences, zero-weight vertex count, UV sets, material slots, Action names and frame ranges) so every export setting is backed by measured facts from the file.
- **Deterministic render-matched export harness (`export_gltf.py`):**
  - Temporarily mirror render visibility and modifier settings onto viewport state (`show_viewport = show_render`, `Subsurf.levels = render_levels` or the documented `GIANT_SUBSURF_LOW` policy, hidden `WGT-*`/`battery`/`cable_tube` excluded) without saving `robot.blend`.
  - Synthesize explicit uniquely-named empty nodes for `GIANT_POINTS` (with `g_core` parented at the `Chest` midpoint) so both `android.glb` and `giant.glb` carry first-class named Clip Data nodes.
  - Bake constraint-driven and IK motion cleanly per Action over each Action's exact `[0, N-1]` range at 30 fps (`t = f/30`) with `export_optimize_animation_size = False`, `export_force_sampling = True`, and explicit state reset between Actions; prune unused CloudRig control/widget bones only where no deform bone, rigid piece, or `GIANT_POINTS` node depends on them; preserve all skin influence sets (`export_all_influences = True`) and fix or report any zero-weight vertex before export.
- **Raw GLB binary and spec audit (Python `struct`/`json` + Khronos `gltf_validator` if available):** Validate glTF 2.0 conformance and enforce every `vork` invariant directly on the emitted bytes: zero duplicate node names, zero node cycles, triangle-only primitives, zero `texCoord: -1`, zero NaN/Inf, strictly increasing `f32` timestamps `[0, 1/30, ..., (N-1)/30]`, unit quaternions, finite positive skin weight sums, non-zero scales, valid outward normals, and exact material/animation name tables.
- **Full-kinematics parity harness (`gltf_parity.py`):**
  - **6-DOF point and rigid-piece transform parity:** Query `vork ask` (`read: "transform"` at exact rational times `"f/30"`) for every Clip Data point and every rigid `m2000.*` piece across every Move and Exchange and every frame; compare world position (mm) and world orientation (degrees, via shortest-arc quaternion angle) against Blender's evaluated `matrix_world` converted by `B = diag_perm((x, z, -y))`.
  - **Subframe and motion-blur parity:** Sample `t = (f + 0.5)/30` and shutter endpoints `(f ± 0.125)/30` on fast Moves (such as `mocap_flip_uppercut`, `mocap_uppercut_jab`, `hammer_hit`, `core_strike`) in both Blender and `vork` to measure peak IK-vs-SLERP divergence during the 0.25-frame shutter window.
  - **Cross-animation seam and loop parity inside `vork`:** Measure `vork`'s own frame 0 vs last frame on every Idle Clip and every Move's endpoints against its Key Pose Idle Clip.
  - **Vertex-level and extreme-pose mesh parity:** Beyond frames 0, middle, and last, include Hit and peak-velocity frames. For rigid pieces, verify rest-mesh vertex parity plus 6-DOF node transform; for skinned giant meshes, compare `vork ask` world `bounds` AND evaluate skinned vertex positions from the GLB against Blender's `evaluated_get(dg).to_mesh()` to catch interior vertex errors, inverted normals, or weight truncation that an AABB hides.
  - **True camera projection parity:** Build `std/camera` nodes directly from `cameras.json` for all 4 Angles (`front`, `side`, `duel_wide`, and wide 16 mm `duel_low`). Check (a) point projection against regenerated Clip Data (`< 0.5 px`, planar depth `< 1 mm`), (b) `vork ask` `read: "screen"` on mesh pieces against Blender's projected mesh bounds (and on tiny proxy cubes at points to exercise `vork`'s own `std/camera` projection code directly), and (c) real rendered pixel parity below.
- **2-frame headless GPU render proof (`vork render` vs Blender):** Render 2 high-leverage frames (one Android strike on `front`, one Exchange impact on `duel_low` with the 16 mm lens) in both Blender and `vork` (fast draft/matte + planar depth pass, no look-dev). Measure matte silhouette IoU, pixel boundary mismatch, and planar depth-map difference in mm across foreground pixels.

## 4. What, other than you or me, shows the result is right

- **The glTF 2.0 specification and binary invariants:** Khronos `gltf_validator` reports 0 errors (if installed), and raw GLB inspection passes every structural invariant (`vork`'s own admission rules: unique node names, acyclic graph, triangle-only primitives, finite monotonic timestamps, unit quaternions, positive finite skin weight sums, zero stray widgets or cable tubes, intact material names).
- **`vork check` (CPU + `--shaders` where supported) and `vork ask`:** Exit 0 with zero warnings about dropped geometry, missing slots, or invalid animations on a scene that loads both `android.glb` and `giant.glb` and binds material overrides by name.
- **Mathematical kinematics and contract gates (`parity.json`):**
  - Every Clip Data point (Android and giant) on every frame of every Move and Exchange: position error `< 1 mm`, orientation error `< 0.1 deg`.
  - Every rigid Android mesh and every giant mesh on frames 0, middle, last, and peak Hit frames: world bounds error `< 1 mm`, vertex-level max error `< 1 mm` (skinned and rigid), zero inverted normals or degenerate faces.
  - Subframe shutter parity (`f ± 0.125`, `f + 0.5`) measured and reported on fast clips (flagging if any bone step exceeds 180° or if shutter error exceeds 2 mm).
  - Cross-clip seams inside `vork`: Idle loop gap `< 1 mm` / `< 0.1 deg`, Move-to-Idle Key Pose seam `< 1 mm` / `< 0.1 deg`.
  - Camera projection across all 4 Angles against regenerated Clip Data from `build_robot.py export`: `x, y < 0.5 px` at 1920x1080, planar depth `< 1 mm`, plus `vork ask` `screen` agreement on mesh pieces.
- **Independent GPU pixel ground truth:** The 2-frame headless `vork` vs Blender render comparison produces foreground silhouette IoU `> 0.995` (edge disagreement `< 0.5 px`) and median/p95 planar depth error `< 1 mm` on both `front` and 16 mm `duel_low`, proving `vork`'s GPU skinning, BLAS, triangle winding, `std/camera` rays, and planar depth convention match Blender with zero shared evaluation code.

---

## Rewritten prompt

# Brief: Robot rig and Moves as glTF for vork (#33, Robot stream step 2a)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions. Blender 5.x is `/Applications/Blender.app/Contents/MacOS/Blender`. vork 0.6.3 is installed (`vork help`, `vork help nodes`, `vork help animation`, `vork help cameras`, `vork help ask`, `vork help check`, `vork help sdk`).

## Step 1: Inspect the raw sources before writing code

Read these primary sources and base every export decision on what is actually in them:

1. **Repo contracts and builder code:** Read `AGENTS.md`, `robot/README.md`, `robot/CONTRACTS.md`, `robot/build/DESIGN.md`, `robot/build/GIANT.md`, `robot/build/build_robot.py` (`_rig_bones`, `_bone_parent`, `build_rig`, `import_m2000`, `build_points`, `build_cameras`, `bake_moves`, `import_giant`, `bake_exchanges`, `giant_points`, `_use_move`, `export_clip_data`, `export_camera_track`, `_project`), `robot/build/retarget.py`, `robot/build/library.py`, `robot/build/exchanges.py`, and `robot/build/moves.py`. Note that `build_robot.py` is the source of truth where docs drift (for example, `ShotCamera.front` is 32 mm in `build_robot.py`, not 28 mm).
2. **The live `robot/build/robot.blend` scene graph (headless; open it as `build_robot.py` does, with auto-run scripts as the build left them, so drivers evaluate as in the render):** Inspect both rigs (`Android` and `RIG-security_bot`) and all renderable objects directly before choosing exporter flags:
   - Bone hierarchies, `use_deform`, constraints, and drivers. Notice that `Android`'s deform bones `foot.L/.R` are parented to non-deform `foot_ik.L/.R`, while `RIG-security_bot` has 206 CloudRig bones at ~3.08x scale with non-deform mechanism ancestors and `GIANT_POINTS` referencing non-deform bones (`g_core` is the midpoint of `Chest`, not its head, and no `point.g_*` empties exist in `robot.blend`).
   - Every renderable mesh's `parent_type` (`BONE` tail offset vs `ARMATURE` skinning), modifier stack (`Subsurf` `levels` vs `render_levels` / `GIANT_SUBSURF_LOW`, `Mirror`, `Bevel`, `Armature`), vertex count, max bone influences per vertex (`> 4` needs `JOINTS_1`/`WEIGHTS_1`), any vertex with total skin weight `<= 0`, UV layer names, material slot link type (`DATA` vs `OBJECT`), and procedural or `.tif` shader inputs that plain glTF drops or inflates.
   - Render-excluded objects (`WGT-*`, `battery`, `cable_tube`) and collection visibility (`hide_render` on the giant collection) versus viewport state.
   - Exact Blender 5.x Action names, Slotted Action bindings, keyed channels (`EXTRA_BONES` vs `CHANNEL_BONES` vs giant controls), and frame counts (`58`, `116`, `232`) for every Move in `library.LIBRARY` and every Exchange in `exchanges.EXCHANGES`.
3. **Installed Blender `io_scene_gltf2` and `vork` 0.6.3 rules:** Check the Blender 5.x `io_scene_gltf2` operator options on disk and `vork help nodes`, `animation`, `cameras`, `ask`, `check`, `sdk`. Account for `vork` 0.6.3 invariants:
   - Y-up metres: Blender `(x, y, z)` maps to glTF/vork `(x, z, -y)`; quaternions are `[x, y, z, w]`; cameras aim local `-Z` with `+Y` up.
   - Globally unique node names across each imported glTF (duplicate names fail `vork ask` and node overrides), acyclic node graph (even unselected nodes), triangle-only primitives, no `texCoord: -1`, strictly monotonic finite non-negative timestamps, finite positive skin weight sums on every skinned vertex, and no zero scale component on visible subtrees.
   - `vork ask` `read: "screen"` returns `null` for empty nodes (no geometry bounds) and integer pixel boxes for meshes; `read: "transform"` returns the evaluated world 4x4 column-major matrix for any uniquely named node; `at` accepts exact rational strings (`"f/30"`).
   - `std/camera` takes Blender optics directly (`lens`, `sensor_width`, `sensor_height`, `fit`, `shift`, `clip_start`, `clip_end`).

## Step 2: Build the exporter (`robot/build/export_gltf.py`)

Run headless as:
`$B -b robot/build/robot.blend -P robot/build/export_gltf.py -- --out robot/build/gltf`

Produce three outputs without modifying `robot.blend`:

- **`android.glb`:** All 18 rigid `m2000.*` meshes and their materials, the baked skeleton, and the 7 `robot_point` empties (`point.head`, `point.eye_l`, `point.eye_r`, `point.hand_l`, `point.hand_r`, `point.foot_l`, `point.foot_r`) as uniquely named nodes. Keep rigid pieces parented under their joints with no added skinning. Include one animation per Move in `library.LIBRARY` (from `move.<name>`) and per Exchange in `exchanges.EXCHANGES` (from `exchange.<name>`), named without prefix, sampled once per frame at 30 fps (`t = f/30`, exact frame count `N`, span `[0, (N-1)/30]`).
- **`giant.glb`:** The renderable Security Bot meshes and materials (excluding `WGT-*`, `battery`, and `cable_tube`), its baked skeleton (pruning dead CloudRig control/widget bones where safe while keeping all deform joints, all ancestors of attached meshes, and all `GIANT_POINTS` targets), and explicit uniquely named empty nodes `point.g_head`, `point.g_core` (at the `Chest` midpoint matching `build_robot.py:giant_points`), `point.g_hammer`, `point.g_claw`, `point.g_knee_l`, `point.g_knee_r`, `point.g_foot_l`, and `point.g_foot_r`. Include one animation per Exchange (from `giant.<name>`), named without prefix, sampled once per frame at 30 fps (`t = f/30`). Document and enforce a consistent `Subsurf` level and texture handling policy so geometry matches Blender's render evaluation and file size stays controlled.
- **`cameras.json`:** Per Shot Camera (`front`, `side`, `duel_wide`, `duel_low`): Angle id, camera name, world matrix and TRS (`translation`, `rotation` `[x, y, z, w]`) in glTF axes, `lens`, `sensor_width`, `sensor_height`, `fit` (`horizontal`|`vertical`|`auto`), `shift`, `clip_start`, `clip_end`, and resolution `[1920, 1080]`, ready to instantiate `std/camera` in `vork` directly.

Export invariants that `export_gltf.py` must enforce:
- Align viewport visibility and modifier evaluation to render state during export (as `vork`'s own Blender bridge does), then leave the `.blend` untouched.
- Bake all constraint-driven motion (IK, poles, CloudRig mechanisms) into plain node or joint TRS channels. Reset pose state cleanly between Actions so no un-keyed channel bleeds from one Action into another.
- Disable lossy animation key decimation (`export_optimize_animation_size = False`, `export_force_sampling = True`) so every integer frame `0..N-1` has an exact key and subframe motion blur stays faithful.
- Preserve all skin influence sets (`export_all_influences = True`) and guard against zero-weight vertices on skinned meshes.
- Preserve recognisable, unique material names (and mesh-linked material slots) so step 2b can override materials via `node.asset.materials` by name.

## Step 3: Verify with independent, non-self-referential checks (`robot/build/review/gltf_parity.py`)

Write all probe outputs under `robot/build/probe/gltf/` (never touch `robot/package/v1`). Regenerate reference Clip Data into `robot/build/probe/gltf/pkg` using `build_robot.py export`, and write `robot/build/probe/gltf/parity.json`. Every bar below must pass:

1. **Raw GLB binary and glTF 2.0 spec audit:** Parse the GLB JSON chunks and BIN accessors directly (and run Khronos `gltf_validator` if installed on the machine). Assert: zero duplicate node names, acyclic node graph, triangle-only primitives, zero `texCoord: -1`, zero stray `WGT-*`/`battery`/`cable_tube` nodes, finite monotonic timestamps `[0, (N-1)/30]` matching `library.LIBRARY` and `exchanges.EXCHANGES` frame counts, unit quaternions, finite positive skin weight sums on every skinned vertex, non-zero scales, valid finite normals, and exact material and animation inventories.
2. **6-DOF point and piece kinematics parity (every Move, every Exchange, every frame):** Compare `vork ask` (`read: "transform"` at exact rational times `"f/30"`) against Blender's evaluated `matrix_world` (axis-converted) for all 7 Android `robot_point` nodes, all 8 giant `GIANT_POINTS` nodes, and all 18 rigid `m2000.*` pieces. Record per-animation max position error (mm), max angular error (deg), worst frame, and worst node.
   - Bar: position error `< 1.0 mm` and orientation error `< 0.1 deg` everywhere.
3. **Cross-animation contract seams inside `vork`:** Using `vork`'s own evaluated poses, check that every Idle Clip's frame 0 matches its last frame (`< 1.0 mm`, `< 0.1 deg`), and that every Move's frame 0 and last frame match the Key Pose Idle Clip of its `key_in` and `key_out` (proving zero state leakage across exported Actions).
4. **Subframe / motion-blur parity:** On the fastest clips (`mocap_flip_uppercut`, `mocap_uppercut_jab`, `hammer_hit`, `core_strike`), compare Blender vs `vork` at shutter subframes `f ± 0.125` (matching `motion_blur_shutter = 0.25`) and `f + 0.5` across peak-motion windows. Verify zero >180° single-frame bone flips and report worst subframe divergence in mm and deg (noting whether 30 Hz sampling is sufficient for `shutter = 0.25` or if 60 Hz is warranted).
5. **Mesh and skinned-vertex parity on extreme poses:** On frames 0, middle, last, and every Hit frame of every animation:
   - Compare each mesh piece's world bounding box from `vork ask` (`read: "bounds"`) against Blender's evaluated world bounds. Bar: `< 1.0 mm`.
   - Verify vertex-level parity (rest-mesh vertex match for rigid `m2000.*` pieces; evaluated skinned vertex max error for Security Bot meshes against Blender's `evaluated_get(dg).to_mesh()`), plus check winding handedness and finite unit normals. Bar: vertex max error `< 1.0 mm`, zero inverted winding.
6. **Camera projection parity across all 4 Angles (`front`, `side`, `duel_wide`, `duel_low`):** Build `vork` `std/camera` nodes from `cameras.json`.
   - Compare projected Clip Data points (from `vork` evaluated world transforms through the `std/camera` view and projection) against the regenerated Clip Data in `robot/build/probe/gltf/pkg/clip_data/`. Bar: `x` and `y` within `0.5 px` at 1920x1080, planar depth (`-p_cam.z`) within `1.0 mm`.
   - Cross-check `vork`'s own `std/camera` implementation via `vork ask` `read: "screen"` on mesh pieces (and on tiny proxy cubes placed at selected points) against Blender's projected pixel boxes and planar depth ranges.
7. **2-frame headless GPU render ground truth (`vork render` vs Blender):** Render 2 frames at 1920x1080 with fast draft/flat settings (no look-dev): one Android Hit frame on `front`, and one Exchange impact frame (such as `hammer_hit`) on `duel_low` (16 mm wide lens), capturing foreground Matte (alpha) and planar Depth from both Blender and `vork`. This exercises `vork`'s GPU skinning (`passes/deform`), BLAS, triangle winding, `std/camera` ray generator, and depth-pass convention with zero shared evaluation code.
   - Bar: foreground silhouette IoU `> 0.995` (boundary agreement within `0.5 px`) and p95 foreground planar depth error `< 1.0 mm` (and report whether `vork`'s depth channel is planar Z or ray distance).
8. **`vork check`, material-override smoke, and cost:** Run `vork check` (and `--shaders` if fast enough, noting timing) on a scene loading both `android.glb` and `giant.glb` with name-based material overrides in `node.asset.materials`. Record `vork` load/check time, `ask` time, file sizes, triangle counts, and joint counts.

## Step 4: Write notes (`robot/build/gltf/NOTES.md`)

Document clearly (no em dashes):
- Exact commands to run export and parity checks.
- Exporter settings chosen and why (from the Step 1 scene-graph audit, including Blender 5.x action handling, bone pruning, `Subsurf` policy, `GIANT_POINTS` synthesis, and texture handling).
- Headline parity tables (6-DOF point/piece max error, seam gaps, subframe shutter error, mesh/vertex max error, camera projection error, 2-frame GPU render IoU and depth error, load times, and file sizes).
- Exact list of what did not survive glTF export (for example, `m2000` `ColorRamp`, Security Bot `.tif` shader mixes, procedural roughness noise, UV layer names, depth-channel semantics) and what step 2b must do about each item, plus the exact `build_robot.py` diff if any change there would help.

## Rules

- Write only: `robot/build/export_gltf.py`, `robot/build/review/gltf_parity.py`, `robot/build/gltf/` (git-ignore `.glb` files if over 20 MB and say so in the notes), and `robot/build/probe/gltf/`. Do not change `build_robot.py`, `robot.blend`, `robot/package/v1`, `robot/magic/`, or anything outside `robot/build/`.
- One Blender at a time on this machine: before each Blender run check `pgrep -i blender`; if one runs, wait for it with an `until` loop, never start a second. Use background Blender (`-b`) only; never open Blender, Godot, or Magic GUIs, and never stop the user's apps.
- No windows on screen until 15:00 CET on 2026-12-02 (the user presents): no `open`, no browser or preview pages, no image viewers, no Syphon viewers, no GUI apps. Headless Blender (`-b`) and offscreen vork renders are fine.
- Never bind udp `9201`, `9202`, `9203`, or `6454`.
- Do not commit, push, stash, reset, or switch branches; leave changes in the working tree for review.
- Python in the review script may use `.venv/bin/python` (numpy, pillow) or the vork SDK; add no other dependencies.
- When done, print: pass or fail per acceptance line, the headline numbers, and the files changed.



Changes    +0 -0
AI Credits 210.85 (9m 2s)
Tokens     ↑ 4.8m (4.6m cached) • ↓ 35.9k (20.3k reasoning)
Resume     copilot --resume=543f1de5-adde-4327-b5d5-92c3b013b6a8
