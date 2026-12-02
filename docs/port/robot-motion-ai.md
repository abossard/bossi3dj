# AI tools to modify Robot mocap (survey 2026-12-02)

Question: which AI motion models or tools can modify captured fight mocap (not replace it) on an Apple Silicon Mac, offline, with output we may show commercially? Needs: **V** variations so loops don't show, **I** in-betweening and transitions between Clips, **S** retime or stylise a move, **C** fix foot and hand contacts and foot skate.

Sources: arXiv, the official repos and their LICENSE files, Hugging Face model cards, vendor plan and terms pages. Nothing was installed. "unconf." marks a claim no primary source confirmed. Baseline problems are in [robot-motion-audit.md](robot-motion-audit.md).

## Survey

Skeleton cost to a Mixamo rig: **none** (any-skeleton BVH), **low** (LaFAN1 BVH, names close to Mixamo), **medium** (SMPL 22 joints or SOMA 77, a retarget; positions-only output also needs an IK solve).

| Tool | Needs | Skeleton, I/O | Apple Silicon | Offline | Licence: code / weights / data | Price | URL |
|---|---|---|---|---|---|---|---|
| GenMM (Li 2023) | V, I (paper: completion, keyframes; not in the released script), C (`--post_precess` IK foot fix), `--loop` | none: BVH in and out, no training, uses only our clip | CPU, author ran it on an M1; `-d` default `cuda:0` | yes | Apache-2.0 / none / our own clip | free | github.com/wyysf-98/GenMM |
| SinMDM (Raab 2023) | V, I (in-betweening, expansion), S (harmonization) | none: trains on 1 BVH, Mixamo supported, `fbx2bvh` | README needs CUDA; CPU fallback likely, MPS patch unconf.; training time unconf. | yes | MIT / train our own / our own clip (the shipped Mixamo models: data unconf.) | free | github.com/SinMDM/SinMDM |
| GANimator (Li 2022) | V, I (keyframe edit), S | none: trains on our BVH | `--device` flag, Ubuntu tested, Mac unconf. | yes | BSD-2 (code only) / ours / ours | free | github.com/PeizhuoLi/ganimator |
| NVIDIA Kimodo (2026-03, v1.2 2026-10) | V, I (full-body keyframes, end effectors, root path), C (default foot-skate post-process) | medium: SOMA 77; `--bvh` export SOMA only | Linux, NVIDIA GPU, ~17 GB VRAM (<3 GB with text encoder on CPU); no Mac, none of its docs mention macOS or MPS | yes after download | Apache-2.0 / NVIDIA Open Model License "ready for commercial use" (SOMA, G1); SMPLX-RP is R&D only / Bones Rigplay 700 h, proprietary, includes combat | free; text encoder is gated Llama-3-8B (HF sign-up) | github.com/nv-tlabs/kimodo |
| Two-Stage Transformer (Qin 2022) | I | low: LaFAN1 BVH | pure PyTorch, MPS likely, unconf. | yes | MIT / LaFAN1-trained / LaFAN1 CC BY-NC-ND | free | github.com/victorqin/motion_inbetweening |
| Δ-Interpolator (Oreshkin 2022) | I | low: LaFAN1 | PyTorch, Docker uses nvidia-docker; CPU unconf. | yes | Apache-2.0 / LaFAN1 + Anidance (unconf.) / NC | free | github.com/boreshkinai/delta-interpolator |
| Robust Motion In-betweening (Harvey 2020) | I | low: LaFAN1 | only unofficial ports | yes | official repo ships data and baselines only; ports' licences unconf. / – / CC BY-NC-ND | free | github.com/ubisoft/ubisoft-laforge-animation-dataset |
| CondMDI (Cohan 2024) | I (sparse keys, partial joints), V | medium: SMPL 22 positions | CUDA 11.7 dev, MPS unconf. | yes | MIT / HumanML3D / AMASS, SMPL: NC | free | github.com/setarehc/diffusion-motion-inbetweening |
| Phase Manifold in-betweening, DeepPhase, NSM (Starke) | I, S | low: LaFAN1 / Unity | Unity + ONNX | yes | no LICENSE, README says research/education only / NC | – | github.com/sebastianstarke/AI4Animation, github.com/pauzii/PhaseBetweener |
| SILK (EA 2025), Generative Motion Infilling (EG 2025), NINB (2026), MotionDreamer (2025) | I / V | – | – | – | no code or no licence released | – | arXiv 2506.09075 and project pages |
| MDM, MoMask, OmniControl, MotionGPT, StableMoFusion, SMooDi | I (in-between, inpaint), joint control, S (SMooDi), C (StableMoFusion via UnderPressure) | medium: HumanML3D 263-d on SMPL 22 | mostly CUDA; MoMask demo runs on CPU | yes | MIT / HumanML3D, KIT / AMASS, SMPL: NC | free | e.g. github.com/GuyTevet/motion-diffusion-model, github.com/EricGuo5513/momask-codes |
| MotionLCM v2, MotionCLR, MotionFix | joint control, S (MotionCLR edit), text edit (MotionFix) | medium: SMPL | CUDA | yes | code "not for commercial usage" (MotionLCM, MotionCLR); MotionFix README NC vs MIT tag / NC | free | github.com/Dai-Wenxun/MotionLCM, github.com/IDEA-Research/MotionCLR |
| CAMDM (Chen 2024) | S (style switch, locomotion only) | none: 100STYLE retargeted to Mixamo | Unity ONNX, README says runs on Apple Silicon | yes | Apache-2.0 (Unity part GPL-3) / 100STYLE CC BY 4.0 (Zenodo field unconf.) | free | github.com/AIGAnimation/CAMDM |
| MotionPuzzle (Jang 2022) | S per body part | low: BVH (Holden CMU skeleton) | PyTorch, Mac unconf. | yes | MIT / CMU, Xia, Edinburgh sets (Xia licence unconf.) | free | github.com/DK-Jang/motion_puzzle |
| Style-ERD, MoMo | S | BVH / HumanML3D | – | yes | no licence: all rights reserved | – | github.com/tianxintao/Online-Motion-Style-Transfer |
| Tencent HY-Motion 1.0 (2025-12) | text-to-motion only, no in-between, no loop | medium: SMPL-H 22 | README claims macOS, 24 to 26 GB | yes | Hunyuan community licence, territory limits (EU, UK, KR unconf.) | free | github.com/Tencent-Hunyuan/HY-Motion-1.0 |
| UnderPressure (InterDigital 2022) | C (contact detection + IK cleanup) | medium: Xsens 23 | pure PyTorch, unconf. | yes | "Limited Software Evaluation License", research only | – | github.com/InterDigitalInc/UnderPressure |
| PhysDiff, PHC/PULSE, ProtoMotions/MaskedMimic, GENMO | C (physics tracking) | SMPL | Isaac Gym/Lab CUDA; ProtoMotions MuJoCo CPU path on Mac unconf.; PhysDiff no code | yes | PHC BSD-3 + SMPL/AMASS NC; ProtoMotions Apache-2.0 + NVIDIA Open Model License; GENMO NVIDIA noncommercial | free | github.com/NVlabs/ProtoMotions |
| Holden Motion-Matching (reference code) | C (contact lock, two-bone IK), I (inertialization) | LaFAN1 | C++, portable | yes | MIT / bundled LaFAN1 NC | free | github.com/orangeduck/Motion-Matching |
| Cascadeur 2026.3 (Nekki) | I (AI Inbetweening, up to 120 frames, styles), S (Animation Unbaking, layers, easing), C (AutoPhysics, penetration and mocap cleanup); no V | none: imports FBX, DAE, USD, GLB, BVH (2026.2); Quick Rigging for humanoids | native ARM, macOS 13.3+ | runs locally; activation offline unconf. | proprietary. Free: non-commercial, exports CASC only. Indie: commercial under US$100k revenue/yr. Pro: no limit | Indie CHF 16/mo or 7/mo yearly; Pro CHF 41/mo or 28/mo yearly, 14-day trial; yearly turns perpetual | cascadeur.com/plans |
| Maya MotionMaker (2027.2 "Bring Your Own Data") | I (continues keyed motion), S (train on own mocap) | Maya HumanIK | Maya on macOS yes, MotionMaker on Mac unconf. | local CPU | "free for anyone to use within Maya for any purpose" | Maya subscription, price unconf. | blogs.autodesk.com (MotionMaker FAQ) |
| Uthana | V (loop), I (stitching 0.1 to 3 s) | FBX, GLB, BVH out; upload of own mocap unconf. | browser/API | cloud | paid output commercial (§4.2); trains on inputs unless opt-out (§6.2) | US$0.01/s stitching and looping | uthana.com/pricing |
| DeepMotion SayMotion | V, I (inpaint, extend, blend) | FBX, BVH, GLB; editing uploaded FBX unconf. | browser | cloud | Freemium non-commercial; premium licensed | unconf. | deepmotion.com/faq |
| Rokoko Studio | C (locomotion foot-lock filter, knee pop, smoothing), loop segments | FBX; importing own clips unconf. | native Apple Silicon | desktop | output terms for own mocap unconf. | US$10 to 50/mo yearly | rokoko.com/pricing |
| Foot Flow (Blender extension 1.0.2) | C (smooth, floor plane, step lock per axis) | any rig, works on selected bones | Blender 3.0+, Mac unconf. but pure add-on | yes | GPL-3.0-or-later | unconf. | foot-flow.pages.dev |
| Gone or out of scope | Unity Muse Animate (retired 2025-10-01), Ziva (ended 2024-04), Meshcapade/MoCapade (Epic, shut 2026-04-18), Kinetix (team joined Runway), Motorica (one-line site, terms unconf.), Flow Studio, Move.ai, Plask (video-to-mocap only), MotionBuilder (no macOS), Audio2Face (face only) | | | | | | |

## Licence traps

- **Code licence is not output licence.** MDM, MoMask, OmniControl, MotionGPT, CondMDI, SMooDi and StableMoFusion are MIT, but their weights come from HumanML3D/KIT/AMASS and need the SMPL body model. All four are non-commercial. Retraining on own data removes the trap but needs hours of data.
- **LaFAN1 is CC BY-NC-ND 4.0.** Every pretrained in-betweener on it (Qin, Δ-Interpolator, Harvey ports, Phase Manifold) is evaluation-only. ND may also block derivatives.
- **Research-only code:** AI4Animation and PhaseBetweener (no LICENSE, research/education text), UnderPressure (evaluation licence), MotionLCM and MotionCLR ("not for commercial usage"), GENMO (NVIDIA noncommercial), Style-SALAD checkpoint (NC-ND).
- **Contradicting licence tags:** MotionFix and SmoothNet show MIT/Apache on GitHub but NC in the README. Treat as NC.
- **No LICENSE file means all rights reserved:** Style-ERD, MoMo, MotionLLaMA.
- **Kimodo:** only the SOMA and G1 weights are commercial; Kimodo-SMPLX-RP is R&D only. The text encoder is gated Meta Llama 3 (its own community licence, sign-up).
- **HY-Motion:** the Tencent Hunyuan community licence; sibling Hunyuan licences exclude the EU, UK and South Korea. Check the territory clause before use (unconf. for this model).
- **Commercial tool tiers:** Cascadeur Free and DeepMotion Freemium are non-commercial; Cascadeur Indie stops at US$100k revenue a year.
- **Our own mocap licence governs derivatives.** GenMM, SinMDM and GANimator only remix our clip, so the licensed fight-mocap EULA decides whether AI variations and uploads are allowed. Cloud tools (Uthana §6.2 trains on inputs) may break a "no redistribution to third parties" clause. Read the EULA before uploading.
- SMPL-X commercial use needs a separate paid licence (Max Planck Innovation; Meshcapade's resale ended).

## Shortlist to test

Test input: `robot/assets/mixamo/fight/Fist Fight A.fbx` (the audit's worst skate: 2.02 m slide, 80 skate frames, 1.02 m travel) for C and V; `Fight Idle.fbx` for the loop seam; Fist Fight A end into `Uppercut Jab.fbx` start for I.

Measure each output against the same numbers for the unmodified source (thresholds from the audit):

- foot skate frames: sole below 3 cm sliding more than 5 mm in a frame (`foot_slide`)
- hips frames over 3 g (`kinematics` → `frames_over_3g`)
- elbow jumps: frames where the elbow plane turns over 20° (`limbs` reports only the max `elbow_flip_deg` today; count frames over 20°)
- loop seam: `seam_mm` and `vel_jump_ms` against the median step (`loop_seam`)
- for I: the same four over the transition frames only; for V: per-joint distance between variations (are they really different?)

Missing piece: FBX to BVH and BVH to the audit's point names. Headless Blender (`bpy.ops.export_anim.bvh`) and a stdlib BVH reader in `robot/build/review/` that calls `motion_audit.py`'s functions, so the numbers stay comparable. Check the look afterwards with `shot-reviewer` on contact sheets. Install everything outside the repo (for example `~/src/<tool>`), not in `make venv`.

1. **GenMM**: V, loop, C. Apache-2.0, no weights, no third-party data, BVH native, M1 CPU confirmed, seconds per clip.
   - `git clone https://github.com/wyysf-98/GenMM ~/src/GenMM && cd ~/src/GenMM && python3 -m venv .venv && . .venv/bin/activate`
   - `pip install torch` (arm64 wheel; README pins 1.12.1, a newer torch is unconf.), `pip install -r docker/requirements.txt`, `pip install torch-scatter` (no macOS arm64 wheel for new torch, builds from source with Xcode CLT, unconf.)
   - `python run_random_generation.py -i fist_fight_a.bvh -d cpu -o out/ --num_frames 2x --loop 1 --post_precess --seed 1` (flag spelled `post_precess` in the script); repeat with seeds 2 to 5 for variations
   - Pass: fewer skate frames than the source, no new 3 g or elbow frames, loop seam at or below the median step, variations visibly differ.
2. **Cascadeur Pro trial** (14 days, account needed; the user's call): I, S, C. Native ARM. Free tier exports only CASC, so measuring needs the trial.
   - Download the macOS ARM build from cascadeur.com, import the FBX, Quick Rigging Tool on the Mixamo skeleton, Animation Unbaking, AutoPhysics on the stance, AI Inbetweening across a 10 to 20 frame gap from Fist Fight A into Uppercut Jab, export FBX.
   - Pass: transition frames have no skate, no 3 g spike, no elbow jump; AutoPhysics cuts skate frames without moving hits by more than one frame. Decide Indie (under US$100k) or Pro.
3. **SinMDM** trained on our own clip: I (gap fill, expansion), S (harmonization), V. MIT, Mixamo BVH native, trains only on our clip. Risk: README requires CUDA; CPU or MPS speed is unknown.
   - `git clone https://github.com/SinMDM/SinMDM ~/src/SinMDM`, new venv, install torch and the `environment.yml` packages by hand (the yml is Linux/CUDA); MPS needs a device patch (unconf.)
   - `python -m train.train_sinmdm --arch unet --dataset mixamo --save_dir save/fist_a --sin_path fist_fight_a.bvh --lr_method ExponentialLR --lr_gamma 0.99998 --use_scale_shift_norm --use_checkpoint`, then `python -m sample.edit --model_path <ckpt> --edit_mode in_betweening --num_samples 3` and `--edit_mode harmonization --ref_motion <bvh>`
   - First measure: training wall time on this Mac (stop if over one night). Then the same four numbers on the in-betweened frames.

Not shortlisted: Kimodo is the only learned model with commercial weights and combat data, but it needs an NVIDIA GPU and a gated Llama sign-up; test it only on a rented Linux GPU. Foot Flow (GPL Blender add-on) is a non-AI fallback for C if GenMM's IK post-process is not enough.
