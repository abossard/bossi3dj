# Robot Scene motion audit (2026-12-02)

The user's verdict: "I'm not a fan of how the robot is animated at all, very unnatural". This note gives the reasons in numbers, so that we can pick a new motion source and method. It does not propose re-rendering the current motion.

## How it was measured

- `robot/build/review/motion_dump.py` (headless `blender -b robot/build/robot.blend`; no live Blender ran) writes the Android's joints in world space for every frame of all 50 Moves and Exchanges, plus heel and toe sole points and the giant's points.
- `robot/build/review/motion_retarget.py` (headless Blender) re-imports each Mixamo FBX and repeats `retarget.py`'s steps: proportions, travel removal, foot-lock and time map.
- `robot/build/review/motion_audit.py` (stdlib) reads both dumps, the Clip Data Hits and the move tables, and writes `robot/build/probe/motion_audit/audit.json`.
- Check that the dump matches the renders: the Clip Data head point unprojected from `front` and from `side` agrees within 1.1 mm. The distance from a Clip Data point to the dump point on the same rigid part stays constant (head 64.3 to 65.3 mm, hand 19.4 to 20.5 mm), so the dump moves exactly like the rendered Clips.

```
B=/Applications/Blender.app/Contents/MacOS/Blender; O=robot/build/probe/motion_audit
$B -b robot/build/robot.blend -P robot/build/review/motion_dump.py -- $O/dump.json
$B -b robot/build/robot.blend -P robot/build/review/motion_retarget.py -- $O/retarget.json
python3 robot/build/review/motion_audit.py $O
```

Library: 50 Moves (4234 frames at 30 fps). Thresholds: a sole point touches the floor below 3 cm (heel and toe sit at 1.8 cm when the foot is flat). A skate is a touching foot that slides more than 5 mm in one frame (0.15 m/s). When the foot pivots on its heel or toe, only the point that stays put counts.

## Q3 Where the motion comes from

| Source | Moves | Frames | Share | What drives it |
|---|---|---|---|---|
| Hand-keyed key table (`moves.py`) | 15 | 1450 | 34 % | 7 to 17 full-body keys per Clip (0.7 to 4 per beat). 271 of 297 keys use smoothstep. Procedural layers on top: hit-stop, recoil, landing dip, ballistic flight, fall limit, a spring capped at 6 cm / 10° |
| Hand-keyed Exchanges (`exchanges.py`) | 10 | 754 | 18 % | the same key tables plus the giant's |
| Mocap (`mocap.py` + `retarget.py`, Mixamo) | 10 | 1160 | 27 % | 860 frames (74 % of each Clip) are pure capture. The first and last beat (30 frames) blend into the Key Pose. Retimed by Anchors, with hit-stop, hand recoil and stomp dip on top |
| Capture micro-motion on a Key Pose (`variants.py`) | 12 | 696 | 16 % | a static Key Pose plus a detrended window of a Mixamo idle, scaled 0.5 to 1.5 |
| Sine idles | 3 | 174 | 4 % | a static Key Pose plus 2 cosine waves |

Only about a fifth of the frames shown (860 of 4234) are captured full-body motion. The rest is hand-keyed or a static pose with small waves.

## Q1 Foot slide (world space, from the posed rig)

| Group | Contact frames | Skate frames | Slide per Clip |
|---|---|---|---|
| Hand-keyed solo (15) | most | 22 in all | 0 to 7.5 cm |
| Exchanges (10) | most | 11 in all | 0 to 9.7 cm |
| Mocap (10) | 1717 | 498 (29 %) | 30 cm to 5.6 m |

| Worst Clips | Slide | Skate frames | Worst frame |
|---|---|---|---|
| mocap_flip_uppercut_v2 | 5.60 m | 77 | 61 cm at f56 |
| mocap_flip_uppercut_v3 | 3.43 m | 64 | 35 cm at f76 |
| mocap_flip_uppercut | 3.22 m | 64 | 39 cm at f69 |
| mocap_fist_fight_v2 / mocap_fist_fight | 2.06 / 2.02 m | 78 / 80 | 20 / 17 cm |
| mocap_uppercut_jab_v2 | 0.83 m | 45 | 4.9 cm |

- Most skates (434 of 498) fall inside the capture, not in the end blends. Few are a sole turning about a held ankle (22).
- Why the lock lets go (`motion_retarget.py`, the share of low-ankle frames that lock):
  - **Travel removal:** Fist Fight A walks 1.02 m. Taking that out moves the body by up to 5.2 cm per frame, which is 4 times the lock threshold (`PLANT_SPEED_M` 1.2 cm per frame). The locked share falls from 0.91 to 0.70 (left foot) and from 0.81 to 0.66 (right).
  - **Retiming:** played at the capture's own rate, mocap_uppercut_jab_v2's right foot locks 0.94 of its low frames; retimed, only 0.81.
  - **The lock itself:** it holds the foot on a mean spot and blends in over 3 frames. Inside a plant the captured ankle sits 1.1 to 2.7 cm (mean) from that spot, and at the blend frames up to 17.5 cm (flip v2). So the foot snaps.
- Hand-keyed feet barely slide, because the keys pin them. Small glides of 10 to 26 cm while the sole stays under 5 cm come from shuffle steps (low_charge, power_stomp, guard_shuffle).

## Q2 Retarget mismatch

All 9 Mixamo FBX files share one skeleton, at 30 fps.

| | Android | Mixamo (×1.074) | Ratio |
|---|---|---|---|
| Hips height | 1.094 m | 1.043 m (1.120) | |
| Hip to ankle | 0.954 m | 0.888 m | travel scale 1.074 |
| Thigh / shin | 1.000 | 0.996 | same |
| Arm / leg | 0.625 | 0.632 | same |
| Torso (hips to neck) / leg | 0.525 | 0.521 | same |
| Shoulder span / leg | 0.289 | 0.341 | Android 15 % narrower |

- The method copies each bone's world rotation (corrected for rest pose) and rebuilds the joints by FK on the Android's bone lengths. Hips translation is scaled by the leg ratio. Arms and legs are IK chains, with the targets on the FK wrist and ankle and the poles beside the captured elbow and knee. Net travel is removed in proportion to the hips' path. Feet use the binary lock above. The end beats blend IK targets linearly into the Key Pose and slerp the hand rotations to rest. Nothing keeps hand contacts or root motion.
- Result: the wrists land 3 to 6 cm (mean) and up to 18 cm (Fist Fight) from the scaled capture, mostly because of the narrower shoulders. The ankle offset is a constant 4.2 cm (a different hip-joint offset), not motion.
- **Proportions are not a main cause.** Limb ratios match within 1 to 2 %.

## Q4 Joint limits and impossible poses

| Finding | Worst Clips (value) |
|---|---|
| Elbow plane flips in one frame (IK pole pop) | ground_pound 141° at f40, core_strike 113°, low_charge 104.5°, leap_slam 104.4°; mocap at most 61° |
| IK target past reach: straight-locked arm | knee_combo 19.6 cm, leap_slam 16.9, hammer_hit 12.4, rush_cross 11.5, burst_rise 10.5 |
| Elbow straight (< 3°) frames | key Moves 116 in all (leap_slam 38, front_kick 36), Exchanges 29, mocap 9 |
| Knee points more than 107° away from the toes while bent | knee_combo 31 frames, core_strike 9, flips 5 to 8 |
| Wrist inside the torso capsule (13 cm radius around hips to neck) | stand_up 42 frames, core_strike 21, low_charge 17 |
| Knees touch (< 14 cm) / feet cross | core_strike 14 / flips 8 to 10 |
| Knee hyperextension | not possible: 2-bone IK never passes straight (0 frames under 3° at the knee) |
| Floor penetration | none (`check.json` lowest point 0 on every Move) |

Can't measure: the arm meshes intersecting each other or the head. The capsule test is only a proxy, and the rendered frames would have to confirm it.

## Q5 Seams, spikes, jitter

| Measure | Hand-keyed | Exchanges | Mocap |
|---|---|---|---|
| Hips frames above 3 g | 25 (power_stomp 17) | 44 (quake_stomp 16, knee_combo 11) | 81 (flip_v2 23) |
| Peak hips acceleration | leap_slam 144 m/s² | core_strike 225 m/s² | flip_v2 149 m/s² |
| Head acceleration reversals frame to frame (> 5 m/s²), median per Clip | 2 | 5 | 14 |
| Hips residual against a 5-frame mean, median | 2.9 mm | 21 mm | 13.5 mm |

- **Ballistic and impact layers.** They change velocity instantly:
  - core_strike's hips go from 0.6 to 24 cm per frame at take-off in one frame (f17); sweep_jump does the same (f14).
  - knee_combo's hips move at a constant 13 cm per frame, then reverse in one frame (f11).
  - power_stomp eases its hips into the stomp at 2 m/s, then the hit-stop freezes them for 3 frames.
- **Mocap retiming.** Each Anchor segment plays at 0.55 to 1.93 times the capture's speed. Catch-ups after a hit-stop reach 2.41 times, and a Clip averages up to 1.49 times (uppercut_jab_v2). The speed changes by up to 2 times at an Anchor. Acceleration grows with the square of the playback speed, so a capture at 1.5 times shows 2.25 times its accelerations.
- **Hit-stop.** At every Hit the whole body freezes for a median of 3 frames, then plays faster to catch up. That makes 61 freezes across the library.
- **Clip boundaries.** Every Clip starts and ends in one of 3 Key Poses, with a gap of 0. Key-table Clips sit nearly still (mean speed of 6 points under 0.12 m/s) for a median of 8 frames at the start and 13 at the end. Some end while still moving and the next Clip starts from rest: quake_stomp 0.68 m/s, power_stomp 0.66, knee_combo 0.55, hammer_dodge 0.44 m/s on the last frame.
- **Idle loops.** The last frame equals the first, so the pose shows twice at every loop (every 1.94 s). Speed eases to 0 there. The velocity jump is at most 0.04 m/s.
- Not supported: "the body stops on every key". At the key frames the body moves at 1.02 times its mean speed (median), because the spring layer hides the keys.

## Q6 Hit timing

| Measure | Value |
|---|---|
| Hand strikes whose fist moves at < 50 % of its peak speed at the Hit | 21 of 53 (mocap 16 of 36) |
| Peak fist speed 5 or more frames before the Hit | 12 of 53 |
| Mocap Hit off the fist's furthest-forward frame (the build's own rule) by 3 or more frames | 9 of 36 (up to 12: uppercut_jab_v3 f65) |
| Hit off the striking limb's furthest-extension frame by 3 or more frames | mocap 14 of 36, hand-keyed hands and feet 7 of 15 (front_kick -7, leap_slam +11, low_charge -9) |
| hammer_hit | the hammer comes closest to the Android's head 8 frames after the Hit. At the Hit the gap is 22 cm, but the Android already reacts on that frame |
| Wind-up (pull-back before the strike), median | hand-keyed 38 cm, mocap 31 cm; 15 of 53 strikes have none (< 5 cm) |
| Follow-through after the hold (fist above 25 % of peak), median | hand-keyed 0 frames, mocap 2; 27 of 53 strikes stop dead |
| Hold (hit-stop), median | 3 frames, whole body |

## Q7 Idle breathing and secondary motion

| Idle | Cycle | Neck up and down | Hips up and down | Spectrum |
|---|---|---|---|---|
| idle_guard / low / crouch (and the duel idles) | 1.94 s loop, the wave runs twice per loop (62 per minute) | 20 to 30 mm | 15 to 25 mm (idle_guard: 20 mm, the neck 20.3 mm) | one pure sine (2nd harmonic 10 to 15 mm, the rest under 0.1 mm) |
| idle_guard_v2 to v5 (capture) | 1.94 s | 30 to 88 mm | 30 to 87 mm | broad, captured |
| idle_low_v2 to v4 (capture) | 1.94 s | 2.4 to 4.4 mm | 0.5 to 1.2 mm | nearly static |
| idle_crouch_v2 to v5 (capture) | 1.94 s | 15 to 24 mm | 3 to 5 mm | captured |

- The sine idles bob the body at the knees: in idle_guard the hips and the neck move by the same 20 mm, and the hands follow the hips (speed correlation 0.99; idle_low 0.93, idle_crouch 0.81). That is not breathing: the chest barely moves against the hips.
- Secondary motion: none. The parts are rigid, the wires were dropped at import, the fingers are a fixed fist, and nothing is simulated. The Mocap Clips slerp the hands to rest in their end beats.

## The 5 worst Clips

1. **mocap_flip_uppercut_v2:** feet slide 5.6 m (77 skate frames, 61 cm in one frame at f56); 23 hips frames above 3 g; plays at 1.35 times on average, up to 1.67.
2. **mocap_fist_fight_v2** (and v1): 2.1 m of slide in 78 frames; 1.02 m of walking taken out at up to 5.2 cm per frame; wrists up to 18 cm off the capture; Hits 10 frames after the fist's peak extension.
3. **core_strike** (Exchange): hips launch from 0.6 to 24 cm per frame in one frame (225 m/s²); the elbow plane flips 113°; the wrist is inside the torso for 21 frames; the knees touch for 14.
4. **knee_combo** (Exchange): ballistic hips stop from 3.9 m/s in one frame (141 m/s²); 11 hips frames above 3 g; the right arm's target is 19.6 cm past its reach (straight-locked); the knee points away from the toes for 31 frames.
5. **power_stomp** (hand-keyed): 17 hips frames above 3 g; hips residual 22.8 mm; 20 hips and 25 head acceleration reversals (eased into each stomp, then frozen by the hit-stop); ends moving at 0.66 m/s into a Clip that starts from rest.

Close behind: hammer_hit (the hammer lands 8 frames after the reaction), ground_pound (elbow flip 141°), leap_slam (overreach 16.9 cm, 38 straight-elbow frames, elbow flip 104°).

## Root causes, ranked

1. **The mocap pipeline breaks foot contact.** Removing the travel afterwards and retiming push planted feet past a binary 1.2 cm per frame lock, and the 3-frame lock blend snaps the ankle by up to 17.5 cm. 29 % of mocap contact frames skate, up to 5.6 m per Clip.
2. **The capture is retimed to the beat.** Anchors at 0.55 to 1.93 times, catch-ups up to 2.41 times, and whole-body hit-stop freezes (3 frames, 61 times) put velocity kinks into real motion and scale accelerations by the square of the playback speed. Mocap Clips show 81 hips frames above 3 g and 14 head acceleration reversals per Clip.
3. **The procedural physics changes velocity instantly.** Ballistic take-offs and landings and the ease-in into impacts move the hips at up to 225 m/s², with 69 frames above 3 g in the key and Exchange Clips. There is no push-off, no absorption and no follow-through: 27 of 53 strikes stop dead after the hold.
4. **Everything goes back to the same pose.** All 50 Moves start and end in one of 3 identical Key Poses at near-zero speed, every 1 or 2 bars. Mocap Clips spend 26 % of their frames blending into a pose that is not theirs. The idles are one rigid sine bob at 62 per minute. Only 20 % of the frames shown are captured full-body motion.
5. **The IK setup.** Fixed poles and targets past reach give elbow flips of up to 141° in one frame, arms straight-locked by up to 19.6 cm (116 straight-elbow frames in the key Moves), a knee turned away from its foot for 31 frames, and wrists inside the torso.
6. Hits are not on contact: 21 of 53 fists are already slow at the Hit, and the hammer_hit reaction comes 8 frames early.
7. No secondary motion: rigid parts, no wires, a fixed fist.
8. Minor: retarget proportions match within 2 %. Only the narrower shoulders (15 %) move the wrists by 3 to 6 cm.

What this means for the next motion source, from these numbers: keep the captured root motion and foot contacts instead of removing travel and locking afterwards; cut on whole captured phrases instead of stretching them to Anchors; take physics from the capture or a solver instead of adding layers on top; put Hits on measured contact frames; let a Clip end in motion and blend into the next with matching velocity, instead of returning to a Key Pose.
