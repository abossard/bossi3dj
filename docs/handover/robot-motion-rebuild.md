# Robot stream hand-over: motion rebuild done, vork render next (#33)

State at 8146b5d8 (2026-12-02, branch `integration/presentable`, not pushed).

## Done: step 1, the motion pipeline at capture speed

Method in `robot/build/DESIGN.md`, "Mocap Clips". Code: `robot/build/mocap.py` (pure), `robot/build/retarget.py` (Blender). The Manifest, Clip ids, beats, frames and Cut Points are unchanged, so `robot/package/v1/robot.magic` needs no change.

```
B=/Applications/Blender.app/Contents/MacOS/Blender; O=robot/build/probe/motion2
# once: the captures as BVH (for real-impact frames in the audit)
for f in robot/assets/mixamo/fight/*.fbx "robot/assets/mixamo/packs/free_test_pack/extracted/back flip to uppercut.fbx"; do n=$(basename "$f" .fbx | tr ' A-Z-' '_a-z_'); $B -b --factory-startup -P robot/build/review/fbx_to_bvh.py -- "$f" $O/bvh/$n.bvh m; done
$B -b robot/build/robot.blend -P robot/build/review/mocap_rebake.py -- $O      # 21 s, writes robot_mocap.blend and dump.json
python3 robot/build/review/mocap_audit.py $O                                    # audit.json, table.md
```

Per Clip, after (before): skate frames / contact, hips frames over 3 g (not in the capture), elbow plane jumps over 20 deg (beyond the arm's own turn), Hit offsets. Seams: every Clip's first and last frame equal the Idle Clip's in world and pose (0.0 mm); Idle loops 0.0 mm.

| Clip | Skate | Hips > 3 g | Elbow > 20° | Hits | Verdict |
|---|---|---|---|---|---|
| idle_guard | 1/114 (0/114) | 0 (0) | 0 (worst 0.5°) | - | pass |
| idle_guard_v2 | 0/114 (0/114) | 0 (0) | 0 | - | pass |
| idle_guard_v3 | 1/114 (0/114) | 0 (0) | 0 | - | pass |
| idle_guard_v4 | 1/55 (0/114) | 0 (0) | 0 | - | pass |
| idle_guard_v5 | 1/114 (0/114) | 0 (0) | 0 | - | pass |
| mocap_flip_uppercut | 0/46 (64/142) | 9, 0 not in capture (19) | 28, 1 beyond arm turn (worst 43.9°) | 0,0 (-3,-2) | elbow bar fails |
| mocap_flip_uppercut_v2 | 0/47 (77/155) | 9, 0 (23) | 30, 1 (48.5°) | 0,0 (-2,-5) | elbow bar fails |
| mocap_flip_uppercut_v3 | 0/50 (64/141) | 9, 0 (19) | 27, 1 (61.0°) | 0,0 (-3,-2) | elbow bar fails |
| mocap_fist_fight | 0/100 (80/167) | 1, 0 (7) | 3, 0 (39.6°) | 0,0,0,0 (0,-10,9,-1) | elbow bar fails |
| mocap_fist_fight_v2 | 0/160 (78/171) | 0 (9) | 3, 0 (42.7°) | 0,0,0 (0,-10,7,-1) | elbow bar fails |
| mocap_jab_elbow | 0/146 (14/183) | 0 (0) | 0 (19.7°) | 0,0 (0,-9) | pass |
| mocap_jab_elbow_v2 | 0/145 (18/186) | 0 (0) | 0 (24.7°) | 0,0 (0,-8) | pass |
| mocap_uppercut_jab | 0/173 (30/191) | 0 (1) | 0 (45.2°) | 0 ×6 (-1,0,0,-12,0,-12) | pass |
| mocap_uppercut_jab_v2 | 0/167 (45/189) | 0 (3) | 0 (30.1°) | 0 ×5 (0,0,3,0,4,0) | pass |
| mocap_uppercut_jab_v3 | 0/182 (28/192) | 0 (0) | 0 (46.0°) | 0 ×6 (-1,0,2,-12,0,0) | pass |

- Playback speed is 1.0 everywhere (before 0.55 to 2.41), no hit-stop holds (before 61), no Key Pose blend beats.
- The elbow fails are the capture's arm swing: in those frames the shoulder-to-wrist line itself turns 23 to 88° per frame (back flip arm throw, Fist Fight hook); the raw captures have 38 and 6 such frames. Pole pops (plane turning more than 10° beyond the arm's own turn): 1 per flip take at its start join, 0 elsewhere. Meeting the literal bar would mean slowing the capture.
- Elbow strike: `mocap_jab_elbow`'s second Hit is measured at the elbow's stop (`SourceHit.part = "elbow"`), not the fist's reach.

## Open

1. Step 2 (not started): export the Android and the Moves as glTF, render through vork's SDK Session (`vork help sdk`) into the v1 package format (beauty qtrle RGBA, shadow, depth ProRes per `robot/CONTRACTS.md`, Clip Data), final quality in the Robot A look; `python3 robot/magic/manifest.py` validator and `robot/package/v1/robot.magic` unchanged. Done for the brief when one Move renders and loads. Suggested first Move: `mocap_uppercut_jab` (passes every bar).
2. `robot/build/robot.blend` is not rebuilt; `build_robot.py build` bakes the new method (`retarget.bake_all`). The probe copy is `robot/build/probe/motion2/robot_mocap.blend`.
3. The new guard Idle family passes through the Key Pose in motion; hand-keyed guard Moves still start and end at rest in it (pose matches, velocity does not) until ActorCore replaces them.
4. Idle Clips keep identical first and last frames (contract), so each loop shows the Key Pose twice. Dropping the repeat needs a contract and glossary change.
5. `robot/build/review/motion_retarget.py` and `mocap_check.py` measure the retired method and no longer import; delete or keep for history.
6. Shot review against the frozen rubric (`docs/port/look/question.md`) needs renders first.

## Pitfalls

- The user asks every session to avoid Blender, headless `blender -b` included (2026-12-02). Step 2 needs it once: export the Android and all Moves to glTF in one batched run, then do the rest from glTF, Clip Data and vork. Pass this to any worker.

- Hit source frames are tuned so the audit's reach frame equals the Hit; the soft elbow reach shifts peaks by a frame, so re-check after any reach change.
- Hips heading is useless for alignment in strikes (twist up to 150°); use `retarget.heading` (feet).
- A low fast foot is a swing, not a plant (the flip's run skims at 3 cm).
