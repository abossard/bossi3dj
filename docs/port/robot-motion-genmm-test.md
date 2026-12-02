# GenMM test on our mocap (2026-12-02)

GenMM ([github.com/wyysf-98/GenMM](https://github.com/wyysf-98/GenMM), Apache-2.0) used as a tool that modifies existing Mixamo Clips, measured with the motion audit's own numbers ([robot-motion-audit.md](robot-motion-audit.md)). Rank 1 in [robot-motion-ai.md](robot-motion-ai.md). Measurements only.

## Setup

- Clone: `robot/build/probe/genmm/` (git-ignored). HEAD `aee9bec5e1b5d602dab8b6b0627ede91e8ba55f9` (2025-08-05) **crashes** in every run: `AttributeError: type object 'GenMM' has no attribute 'KEYFRAME_INDICES'`. Commit `b2b1539` ("Key Frame-guided Generation") reads `GenMM.KEYFRAME_INDICES` but never defines it. All runs use its parent **`fae65cdf199da8a25c4b28ceef20636b534269aa`** (2024-06-04). The CLI code (`run_random_generation.py`, `fix_contact.py`, `dataset/`, `utils/`, `nearest_neighbor/`) is identical to HEAD except that change.
- Venv inside the clone: Homebrew Python 3.11, torch 2.15.0 (CPU arm64 wheel), unfoldNd 0.2.0, numpy 2.4.6, pyyaml, tqdm, matplotlib, imageio, setuptools 80.10.2 (unfoldNd 0.2.0 imports `pkg_resources`; setuptools 81 and newer fail). torch-scatter and torchvision are not needed: no CLI module imports them. README's torch 1.12.1 / Python 3.8 pins were not used.
- The machine's configured pip index returns 404 for unfoldNd 0.2.0. Installed with `--index-url https://pypi.org/simple`.
- Every run used `-d cpu`, with load average 31 to 42 on this Mac (other sessions), so runtimes are upper bounds.
- Only GenMM's own entry points ran: `run_random_generation.py` and `fix_contact.py`. `robot/build/review/genmm_source.py` (ours) passes a source through GenMM's reader and writer with no synthesis, for the control.

```
B=/Applications/Blender.app/Contents/MacOS/Blender; F=robot/assets/mixamo/fight; T=robot/build/probe/genmm_test
git clone https://github.com/wyysf-98/GenMM robot/build/probe/genmm && git -C robot/build/probe/genmm checkout fae65cd
cd robot/build/probe/genmm && /opt/homebrew/bin/python3.11 -m venv .venv && .venv/bin/pip install --index-url https://pypi.org/simple torch unfoldNd==0.2.0 pyyaml tqdm matplotlib numpy imageio "setuptools>=77.0.3,<81" && cd -
$B -b --factory-startup -P robot/build/review/fbx_to_bvh.py -- "$F/Fist Fight A.fbx" $T/bvh/fist_fight_a.bvh        # cm
$B -b --factory-startup -P robot/build/review/fbx_to_bvh.py -- "$F/Fist Fight A.fbx" $T/bvh_m/fist_fight_a.bvh m    # m
#   (same for Fight Idle.fbx -> fight_idle.bvh, Uppercut Jab.fbx -> bvh/uppercut_jab.bvh)
bash robot/build/review/genmm_test.sh cm bvh
bash robot/build/review/genmm_test.sh m bvh_m
python3 robot/build/review/bvh_audit.py $T                          # -> $T/results.json
```

`genmm_test.sh` runs, per set, from inside the clone:

```
python run_random_generation.py -i <src>.bvh -d cpu -o <dir> --skeleton_name mixamo --requires_contact 1 -s <seed> --num_frames 1x_nframes            # Fist Fight A, seeds 1 2 3
python run_random_generation.py -i <src>.bvh -d cpu -o <dir> --skeleton_name mixamo --requires_contact 1 -s <seed> --num_frames 2x_nframes --loop 1   # Fight Idle, seeds 1 2
python fix_contact.py --prefix <run dir> --name syn --skeleton_name=mixamo      # on every run and on the controls
```

The last line is the exact command that `--post_precess` runs through `os.system` after generating. Check: `run_random_generation.py ... -s 1 --post_precess` gives byte-identical `syn.bvh` and `syn_fixed.bvh` (`$T/pp_check`). Other settings are GenMM's `configs/default.yaml` (patch 11, alpha 0.01, noise 10, 3 steps per level, pyramid 0.75, repr6d, velocity root).

## Two GenMM bugs that decide the contact fix

1. **Contact labels use the wrong bone lengths.** `BVH_file` builds its forward kinematics before `rescale()`. The root position gets scaled, the bone offsets do not. The auto scale is `1 / ceil(max offset)`. On Mixamo centimetres (root OFFSET 104 cm) it is 1/105: GenMM's own FK puts Fist Fight A's toe at y = -10177 cm. Toe "contact" (speed under 0.018 scaled units per frame) is then 1 % of frames instead of 80 to 85 %, so the fix pins nothing useful. It works only when the scale is 1. That is why there are two sets:
   - `cm`: the BVH as Mixamo ships it. Labels invalid.
   - `m`: metres with root OFFSET 0 (`fbx_to_bvh.py ... m`; root channels are absolute, so the motion is the same, checked: source numbers are identical in both sets). Scale 1, labels valid. The normalised motion GenMM synthesises from differs by 5 % (1/105 cm vs 1 m).
2. **Every joint gets a contact label.** `Skeleton.__init__` sets `contact_names = corps_names`, so all 24 joints are labelled and `fix_contact.py` pins any joint slower than 1.8 cm per frame to its mean position over that window: hips, spine, head, hands too, not only the toes. On Fight Idle that is 99 % of frames for every joint.

Also: GenMM writes `Frame Time: 1.00000000` into every output BVH (the writer passes `frametime=1`). Outputs are 30 fps; any importer must override the rate.

## How it was measured

- `robot/build/review/bvh_audit.py` (stdlib) reads the BVH files, does FK in world space (Z up, metres) and calls `motion_audit.py`'s own `foot_slide`, `kinematics` and `loop_seam` (loaded from its source, so its `main()` does not run). Reader check: the source after GenMM's reader and writer matches the source within 0.007 mm on all 24 joints.
- Sole points on the Mixamo skeleton: toe = `Toe_End`; heel = a point fixed to `Foot`, 3 cm behind the ankle on the rest floor. Both raised 1.8 cm, so a flat foot sits where the Android's does and the audit's thresholds (contact below 3 cm, skate over 5 mm per frame, only the stiller of heel and toe counts) mean the same. Floor = the source's lowest sole point: Fist Fight A 0, Fight Idle 1.7 cm (the capture floats). Outputs use their source's floor.
- Elbow jumps: frames where the elbow plane turns over 20° from the frame before (the `limbs` rule, counted).
- Loop seam: `loop_seam` (world, last frame to first) and a pose seam (mean joint distance relative to the hips) against the median frame step; velocity jump against the median frame-to-frame velocity change of the hips.
- Diversity: frame-aligned mean joint distance (world, and pose relative to the hips) to the source and between variations; per output frame the nearest source pose; "verbatim run" = consecutive output frames that match consecutive source frames within 1 cm mean joint distance.
- These are raw captures on the Mixamo skeleton, not the retargeted Android Clips. For comparison, the audit's retargeted mocap_fist_fight: 2.02 m slide, 80 skate frames.

## Results: Fist Fight A, 3 variations (141 frames, same length)

| Clip | Skate frames / contact | Skate % | Slide cm | Worst cm/frame | Hips > 3 g | Hips a max m/s² | Elbow > 20°/frame | Frames sole > 1 cm under floor (max cm) |
|---|---|---|---|---|---|---|---|---|
| source | 36 / 241 | 14.9 | 93.7 | 7.95 | 1 | 37.9 | 6 | 0 |
| source + fix (cm) | 33 / 239 | 13.8 | 91.4 | 7.95 | 1 | 37.3 | 6 | 0 (0.2) |
| source + fix (m) | 28 / 249 | 11.2 | 77.6 | 9.71 | 1 | 33.3 | 9 | 7 (1.4) |
| cm s1 | 88 / 239 | 36.8 | 190.6 | 7.95 | 1 | 37.9 | 6 | 0 (0.9) |
| cm s1 + fix | 88 / 239 | 36.8 | 191.1 | 7.95 | 1 | 37.1 | 6 | 0 (1.0) |
| cm s2 | 97 / 224 | 43.3 | 247.7 | 9.22 | 1 | 37.9 | 6 | 23 (4.9) |
| cm s2 + fix | 97 / 224 | 43.3 | 248.5 | 9.23 | 1 | 37.5 | 6 | 23 (4.8) |
| cm s3 | 69 / 243 | 28.4 | 149.0 | 7.95 | 1 | 36.0 | 6 | 0 (0.8) |
| cm s3 + fix | 67 / 241 | 27.8 | 146.2 | 7.95 | 1 | 35.6 | 6 | 0 (0.8) |
| m s1 | 91 / 232 | 39.2 | 265.3 | 19.11 | 1 | 37.9 | 10 | 17 (5.1) |
| m s1 + fix | 45 / 242 | 18.6 | 232.1 | 26.42 | 1 | 36.4 | 12 | 42 (3.8) |
| m s2 | 100 / 236 | 42.4 | 215.1 | 10.97 | 1 | 37.9 | 9 | 26 (4.0) |
| m s2 + fix | 33 / 233 | 14.2 | 101.6 | 9.36 | 1 | 34.1 | 14 | 52 (3.1) |
| m s3 | 85 / 228 | 37.3 | 192.1 | 7.95 | 2 | 37.9 | 9 | 8 (6.8) |
| m s3 + fix | 32 / 236 | 13.6 | 96.3 | 9.62 | 2 | 36.0 | 12 | 46 (5.1) |

| Clip | Aligned dist. to source, world / pose cm | Nearest source pose, mean cm | Frames within 1 cm of a source pose | Longest verbatim run | Source frames used |
|---|---|---|---|---|---|
| cm s1 | 21.3 / 16.5 | 0.77 | 113 of 141 | 75 | 119 |
| cm s2 | 68.9 / 22.5 | 1.97 | 96 | 46 | 113 |
| cm s3 | 33.3 / 19.2 | 0.82 | 99 | 32 | 114 |
| m s1 | 34.8 / 18.3 | 1.79 | 97 | 27 | 111 |
| m s2 | 14.8 / 9.8 | 1.79 | 90 | 39 | 108 |
| m s3 | 42.0 / 21.7 | 1.11 | 111 | 40 | 115 |

Between variations (aligned, world / pose cm): cm s1-s2 64.4 / 21.4, s1-s3 35.0 / 20.6, s2-s3 50.4 / 12.7; m s1-s2 33.3 / 18.0, s1-s3 32.0 / 20.8, s2-s3 39.2 / 22.0. Hips path 2.1 to 2.7 m per variation (source 2.15 m), net travel 0.79 to 1.39 m (source 0.95 m).

- The variations skate on 28 to 43 % of contact frames, 1.9 to 2.9 times the source's rate, with 1.6 to 2.8 times its slide.
- Hips over 3 g: 1 to 2 frames (source 1). The peak, 37.9 m/s², is the source's own frame, copied.
- The fix (valid labels, `m`) cuts skate frames to 14 to 19 %, still above the source's 14.9 % in 1 of 3, and leaves 96 to 232 cm of slide, worst frame up to 26 cm. It adds 2 to 5 elbow jumps per Clip and 25 to 38 frames with a sole more than 1 cm under the floor. With the `cm` labels it changes nothing (0 to 2 skate frames).

## Results: Fight Idle loop, 2 variations (144 frames from 72, `--loop 1`)

| Clip | Skate % (frames) | Slide cm | Hips path m | Hips seam / median step mm | Head seam / step mm | Wrist R seam / step mm | Hips vel jump / median change m/s | Pose seam / median step mm |
|---|---|---|---|---|---|---|---|---|
| source | 0.0 (0) | 2.1 | 0.43 | 0.0 / 7.03 | 0.05 / 8.23 | 0.04 / 9.07 | 0.16 / 0.048 | 0.02 / 3.81 |
| source + fix (m) | 0.0 (0) | 5.9 | 0.03 | 23.4 / 0.61 | 19.4 / 0.55 | 2.9 / 0.42 | 0.24 / 0.008 | 11.9 / 0.91 |
| cm s1 | 49.7 (142) | 117.0 | 0.94 | 236.7 / 7.52 | 237.0 / 8.64 | 237.5 / 8.59 | 0.08 / 0.027 | 3.5 / 2.0 |
| cm s1 + fix | 49.0 (140) | 116.0 | 0.78 | 236.9 / 6.2 | 233.5 / 8.56 | 237.5 / 8.58 | 0.13 / 0.022 | 11.0 / 2.3 |
| cm s2 | 18.9 (54) | 82.4 | 0.54 | 220.3 / 3.48 | 220.9 / 5.13 | 222.7 / 5.36 | 0.05 / 0.033 | 3.2 / 2.6 |
| cm s2 + fix | 19.2 (55) | 81.9 | 0.46 | 200.4 / 3.1 | 222.9 / 5.06 | 222.8 / 5.37 | 0.09 / 0.031 | 23.4 / 2.8 |
| m s1 | 4.9 (14) | 58.0 | 0.66 | 117.0 / 4.27 | 114.2 / 5.5 | 114.6 / 5.59 | 0.08 / 0.032 | 1.6 / 2.6 |
| m s1 + fix | 0.0 (0) | 10.0 | 0.09 | 27.6 / 0.57 | 8.3 / 0.43 | 1.2 / 0.25 | 0.78 / 0.008 | 20.0 / 0.74 |
| m s2 | 3.1 (9) | 44.6 | 0.72 | 44.8 / 4.98 | 43.9 / 6.22 | 43.7 / 6.05 | 0.09 / 0.037 | 2.4 / 3.5 |
| m s2 + fix | 0.0 (0) | 10.9 | 0.09 | 30.3 / 0.65 | 13.7 / 0.53 | 2.0 / 0.32 | 0.41 / 0.009 | 22.2 / 0.93 |

Contact frames 142 (source) and 286 (loops). No hips over 3 g and no elbow jumps in any idle Clip. Diversity: the 2 loops differ by 2.5 cm (pose, aligned) in both sets; 137 to 144 of 144 frames lie within 1 cm of a source pose, longest verbatim run 12 to 14 frames, 37 to 64 of 72 source frames used.

- The source already loops: its last frame equals its first (seam 0).
- GenMM's loop closes the pose (pose seam 1.6 to 3.5 mm against a median step of 2.0 to 3.5 mm) but not the world position: the hips path is integrated from looped velocities and drifts 4.5 to 24 cm by the last frame, so the hips jump back 9 to 63 median steps at the seam. The velocity jump stays small (0.05 to 0.09 m/s, 1.5 to 3 times the median change).
- The fix is not loop-aware and pins every slow joint (bug 2): with valid labels it removes the skates but the body nearly stops (hips path 0.09 m instead of 0.66 to 0.72 m, median step 0.6 mm), and it opens the pose seam to 20 to 22 mm with a 0.4 to 0.8 m/s velocity jump. On the raw source it does the same (hips path 0.43 to 0.03 m).

## Runtime (CPU, load average 31 to 42)

| Step | Wall time per run | Of which GenMM's own loop |
|---|---|---|
| Generate, Fist Fight A (141 frames, 5 levels) | 2.8 to 4.7 s | 0.5 to 0.8 s (15 steps, 18 to 28 it/s) |
| Generate, Fight Idle loop (144 frames, 2 levels) | 1.7 to 2.4 s | 0.25 s (6 steps) |
| `fix_contact.py` (500 IK iterations) | 5.8 to 8.8 s | 2 to 3 s |
| Generate with `--post_precess` in one call | 10.6 s | |
| Control (reader and writer only) | 1.4 to 2.1 s | |

Wall time includes Python start and the torch import. Per run times: `$T/<set>/times.tsv` and `results.json`.

## Transition or completion

The released script does not support it. `run_random_generation.py` has no transition, in-betweening or completion option. `GenMM.run(ext=...)` passes `ext` to `PatchCoherentLoss.forward`, which ignores it. The keyframe feature (`b2b1539`) copies frames at fixed indices from the first exemplar into the output, has no CLI flag, and crashes because `KEYFRAME_INDICES` is undefined. A `.txt` list of exemplars (`load_multiple_dataset`) mixes Clips into one output but gives no control over where one Clip ends and the next starts. Not run.

## Files

- Scripts: `robot/build/review/fbx_to_bvh.py`, `genmm_test.sh`, `genmm_source.py`, `bvh_audit.py`, `bvh_sheet.py`.
- Outputs (git-ignored): `robot/build/probe/genmm_test/{bvh,bvh_m}/` sources, `{cm,m}/runs/<run>/{syn,syn_fixed}.bvh`, logs and `losses.png`, `results.json` (all numbers plus commit, versions and load).
- Contact sheets for a later `shot-reviewer` round (not looked at): 26 PNGs of 4 x 3 tiles at 480 px in `robot/build/probe/genmm_test/sheets/`, stick figures in a fixed 3/4 view with the floor line, heel and toe red on skate frames. Names: `src_fist_fight_a`, `src_fight_idle`, `<set>_<run>_<syn|syn_fixed>`. Remake with `robot/build/probe/genmm/.venv/bin/python -I robot/build/review/bvh_sheet.py <out> <name>=<clip.bvh>=<source.bvh> ...`.
