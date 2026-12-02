# Robot glTF for vork (#33, step 2a)

The Android, the giant (Security Bot) and the Shot Cameras from `robot/build/robot.blend`, for the vork render path (`robot/vork/`).

```
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b robot/build/robot.blend -P robot/build/export_gltf.py -- --out robot/build/gltf      # 3 min
.venv/bin/python robot/build/review/gltf_parity.py --gltf robot/build/gltf --out robot/build/probe/gltf [--skip-blender]   # 9 min with --skip-blender
```

`--skip-blender` reuses the Blender reference dumps in `robot/build/probe/gltf/ref/`, the Clip Data in `probe/gltf/pkg/` and the Blender renders in `probe/gltf/renders/`. Without it the script runs Blender for those first. Regenerate them after each `robot.blend` rebuild.

## Files

| File | Holds | Size |
|---|---|---|
| `android.glb` | 18 rigid `m2000.*` meshes, a 20-bone FK skeleton (IK baked, IK targets and poles pruned), 7 `point.*` empties, 50 animations (every Move and Exchange, prefix dropped), one key per frame at 30 fps; materials `body`, `logo`, `metal`, `neck`, `plastic`, `wire` | 12.5 MB, 289k triangles |
| `giant.glb` | 116 renderable Security Bot meshes (no `WGT-*`, `battery`, `cable_tube`), a 98-bone pruned FK skeleton, 8 `point.g_*` empties (`g_core` at the Chest midpoint as `giant_points` puts it), 10 Exchange animations; Subsurf at render level 1 | 22.2 MB, git-ignored |
| `cameras.json` | the 4 Shot Cameras in glTF axes with Blender optics, for `std/camera` | |

## Parity (2026-12-02, robot.blend of 14:44)

| Check | Result | Bar |
|---|---|---|
| Raw GLB audit (names, graph, timestamps, quaternions, materials) | pass | |
| Point and piece world transforms, every animation and frame | 0.12 mm, 0.0015° | 1 mm, 0.1° |
| Seams in vork (Idle loops, Move ends on their Idle) | 0.83 mm, 0.033° | 1 mm, 0.1° |
| Clip Data projection, 100 Clips on 4 Angles | 0.10 px, 0.51 mm depth | 0.5 px, 1 mm |
| Android mesh bounds and vertices | 0.016 mm, 0.049 mm | 1 mm |
| GPU render silhouette against Blender (front Hit, duel_low impact) | IoU 0.99994 and 0.99991, depth p95 0.02 and 0.03 mm | IoU 0.995 |
| `vork check`, `--shaders` | 0.8 s, 10.5 s | |
| Giant vertices | **60.7 mm** (`GEO-arm_base.R`, `quake_stomp` frame 102) | 1 mm |
| Subframes at shutter ±0.125 frame | **36 mm** on `mocap_uppercut_jab`, 272 mm on `core_strike` | none set |

- Giant vertices: one piece deforms in Blender in a way that the rigid export does not reproduce. Exchanges only; fix before the duel Angles render.
- Subframes: Blender solves IK on targets that blend linearly between keys, while vork interpolates the baked rotations between keys (slerp). The motion is defined on whole frames only, so neither result is the reference. The large values are the hand-keyed Exchanges (`core_strike` forearm turns 113° in one frame), not the Mocap Moves.
- `vork ask` screen boxes differ from Blender's tight vertex boxes by up to 56 px: vork reports a looser box. The GPU silhouette check above is the measure for projection.

## For the render step

- Materials come through as plain glTF PBR; the shell ColorRamp and procedural roughness do not. Replace them by name (`node.asset.materials`).
- Clip Data for the rebuilt motion: `robot/build/probe/gltf/pkg/clip_data/`.
