# frame-budget: proof

Each number below is a copy of the command output in `traces/<run>/run.log` or of the named field in `traces/<run>/result.json` (evidence level 2: log output of a repeatable command). Trace folder: `three/scenes/synth_borg/project/frame-budget/traces/`.

## Result

The budget holds for a machine at load 10 to 60 (`load_1m`), not for an idle machine.

| Rate | run-2 (load 22.6 to 59.5) | run-3 (load 9.9 to 45.1) | Budget at that load |
|---|---|---|---|
| 60 fps | none: the 2 ms tier missed 107 frames | none: the 2 ms tier missed 344 frames | none |
| 30 fps | 10.28 ms (tier 11); tier 12 (12.31 ms) missed 1 | 7.75 ms (tier 8); tier 9 (8.59 ms) missed 22 | 7.75 ms (the smaller of the two runs) |

Scene GPU time = median of `post.passes.scene` in the tier (`scene_gpu_ms.p50`), internal resolution 1.0 in every tier (`post_scale_samples` all 1).

## Done when

| Line | Evidence |
|---|---|
| `frame_budget.py` runs twice at internal resolution 1.0. Each tier records the machine load before and after it. | `traces/run-2/` and `traces/run-3/`: exit code 0 each, 7 tiers each, `post_scale_samples` = 1 in every tier, `machine_before.load_1m` and `machine_after.load_1m` in every tier JSON and in the `load` column of the tables below. |
| The result names, for each rate, the largest scene GPU time with no missed frame in 60 s. | `budget.locked.60fps` and `budget.locked.30fps` in both `result.json`: 60 fps none, 30 fps 10.28 ms (run-2) and 7.75 ms (run-3). The last lines of each table below. |

## The one command

```sh
python3 three/scenes/synth_borg/tools/frame_budget.py --label run-2
python3 three/scenes/synth_borg/tools/frame_budget.py --label run-3
```

- It takes the GPU lock itself (`tools/gpu_lock.py`, owner `borg-budget`) and waits for it.
- It starts or attaches to the one shared `three-host` through `tools/three_host.py`: test slot `budget`, udp 19201, page 19210, Syphon `THREE_TEST_BUDGET`, window `invisible` (no focus). It stops the host only if it started it.
- It stops with exit code 3 when the screen is locked (WebKit renders 0 frames then). It keeps the display awake for the time of the run (`caffeinate -d -i`).
- Load: the calibrated load scene `three/tests/webgpu_probe` (`iters` = loop count of the full-screen load pass, 4x MSAA post chain). Scene GPU time = `post.passes.scene` by timestamp query (`docs/port/kit-gpu-notes.md`, Goal 1).
- Calibration: `iters` 0, 1, 2, ... at `scale=1`, 1.5 s each after the page warm-up, until the median scene GPU time passes 30.5 ms (run-2: 43 points to 31.22 ms; run-3: 44 points to 31.06 ms; `calibration.json`). Each tier takes the `iters` with the nearest median.
- Search: bisection over the tiers 2, 3, ..., 30 ms, first for 60 Hz, then for 30 Hz from the 60 Hz result up. Each tried tier: a new page load, warm-up, then 60 s of Syphon arrivals by `three/scenes/synth_borg/tools/syphon_arrivals.m` (every arrival time kept in the tier JSON).
- `--wait-quiet-minutes` and `--require-quiet` wait for `fps_trustworthy` first. Runs 2 and 3 do not use them (the user's word of 2026-12-15 in `TODO.md`).
- Files used, SHA-256: `frame_budget.py` `ff12e77d2e091571816a14c76ba877ae65454fa261ea7f54e8f6ccfba71c2d32`, `syphon_arrivals.m` `0ab10a2093433905c03bff398e2814686078624f322602d67c63c16194403fc2`.

## Definitions

- Missed frames against a rate with period P: each interval dt between two Syphon arrivals counts round(dt / P) - 1. The window edges count as arrivals, so a stall at the start or the end counts too.
- So at 60 Hz an interval of 25 ms or more counts one missed frame, also when the next frame comes early and the fps stays at 60. A receiver at 60 Hz (Magic) shows that as a repeated frame.
- A tier with no missed frame at 60 Hz has none at 30 Hz (each interval is under 25 ms). The 30 Hz search starts at the 60 Hz result.

## Run output

### run-2 (22:42 to 22:57, host pid 8027)

From `traces/run-2/run.log`:

```
mode   tier  iters  gpu_p50  fps    miss60  miss30  int_p50  int_p95  int_p99  scale      load     trust
locked    2      3   1.6969  60.02     107       0   16.712   22.629   29.719  1          59.5>40.8 no
locked    9     13   8.5892  60.05     263       0   16.729   26.106   30.834  1          26.0>22.6 no
locked   10     14   9.4014  60.19     358       0   17.081   26.749   30.953  1          22.9>25.9 no
locked   11     15  10.2751  60.12     461       0   16.112   26.473   31.129  1          25.9>29.1 no
locked   12     17  12.3075  60.28     288       1   16.093   27.035   33.314  1          22.6>22.9 no
locked   16     23  16.4385  15.59    2696    1019   56.746  160.011   178.26  1          40.8>28.1 no
locked   30     41  30.0847   9.36    3067    1268   97.708  240.093  285.465  1          44.9>56.9 no

locked 60fps: largest passing none; smallest failing above 1.6969 ms (tier 2, iters 3, p95 2.7936, missed 107)
locked 30fps: largest passing 10.2751 ms (tier 11, iters 15, p95 11.1376, missed 0); smallest failing above 12.3075 ms (tier 12, iters 17, p95 13.2652, missed 1)
verdict: ranking (a tier ran on a machine that was not quiet, or with the window not rendering)
```

### run-3 (22:57 to 23:11, host pid 34166)

From `traces/run-3/run.log`:

```
mode   tier  iters  gpu_p50  fps    miss60  miss30  int_p50  int_p95  int_p99  scale      load     trust
locked    2      2   1.5983  60.01     344       0    16.78   26.861    30.03  1          11.2>10.7 no
locked    5      8   4.9052  59.98      82       0   16.329   23.044    28.08  1          27.4>45.1 no
locked    7     11   6.9238  60.03     176       0   16.367   24.939   30.109  1          45.1>32.5 no
locked    8     12   7.7523  59.96     190       0   16.496    25.15   30.044  1          32.5>27.7 no
locked    9     13   8.5925  58.98     349      22   16.744    27.05   34.494  1           9.9>27.4 no
locked   16     22  15.6857  15.74    2712    1071   49.386  162.639  176.038  1          10.7>9.9  no
locked   30     41  29.9817   9.36    3076    1294  102.814  245.506  271.877  1          19.5>11.2 no

locked 60fps: largest passing none; smallest failing above 1.5983 ms (tier 2, iters 2, p95 2.4349, missed 344)
locked 30fps: largest passing 7.7523 ms (tier 8, iters 12, p95 8.4526, missed 0); smallest failing above 8.5925 ms (tier 9, iters 13, p95 9.4122, missed 22)
verdict: ranking (a tier ran on a machine that was not quiet, or with the window not rendering)
```

`trust no` and `verdict: ranking` mean only that `fps_trustworthy` was false (load 10 or more). The user removed that condition for this item.

### Checks of both runs (`result.json`)

| Check | run-2 | run-3 |
|---|---|---|
| One host for all tiers (`single_host_pid`) | true | true |
| Window rendering in every tier (`window_not_rendering`) | false in all | false in all |
| Screen locked before a tier | never | never |
| Blender executable before a tier (`blender_pids`) | none | none |
| WebGPU errors and device losses (`page_errors`) | 0 | 0 |
| Syphon frame size (`syphon_size`) | 1920 x 1080 | 1920 x 1080 |
| A passing tier above a failing one (`pass_above_fail`, 60 and 30 fps) | false, false | false, false |

## Comparison of the two runs

| Finding | run-2 | run-3 | Agree |
|---|---|---|---|
| 60 fps budget | none | none | yes |
| 30 fps budget | 10.28 ms | 7.75 ms | no: 2.5 ms apart |
| The 8.59 ms tier (iters 13) at 30 Hz | 0 missed, load 26.0 > 22.6 | 22 missed, load 9.9 > 27.4 | no |
| Frame rate up to the 30 fps budget | 60.02 to 60.28 | 59.96 to 60.03 | yes |
| 16 ms tier | 15.59 fps, 2113 readback drops | 15.74 fps, 2205 readback drops | yes |
| 30 ms tier | 9.36 fps, 1282 readback drops | 9.36 fps, 1289 readback drops | yes |

Readback drops: `dropped_readback` of `traces/run-*/locked_16ms.json` and `locked_30ms.json`.

- The two runs agree on the 60 fps result and on the collapse between 12.3 ms and 15.7 ms: above it the Syphon path drops to about 15 fps, not to 30, because the page drops most readbacks.
- The 30 fps budget is not stable at this load. The same load point (iters 13, 8.59 ms) passed in run-2 and missed 22 frames in run-3, while the load rose from 9.9 to 27.4 in that tier. The budget for a machine at load 10 to 60 is therefore the smaller value, 7.75 ms. A third run would show where the limit lies between 7.75 and 12.3 ms at this load.
- At 60 Hz every tier misses frames, also at 1.6 ms, while the frame rate stays at 60. The misses come from arrival intervals of 25 ms or more (95th percentile 22.6 to 27.1 ms in all tiers up to 12.3 ms). They do not grow with the scene GPU time (82 to 461, not in order), which points to the load of the machine, not to the GPU time. Evidence level 3: reasoning on the numbers above.

## Earlier runs (rankings, not part of the result)

- `traces/test-short/` (16:42): test of the command with 5 s tiers 2..8 ms, load 64 to 74.
- `traces/run-1/` (18:53): 60 s tiers, load 12 to 56. The 2 ms tier missed 184 frames at 60 Hz and 11 at 30 Hz; the 30 ms tier gave 9.65 fps.

## Decisions and assumptions

| Item | Decision type | Source | Test that can remove it |
|---|---|---|---|
| A missed frame is an arrival interval with round(dt / P) >= 2 at the receiver. | D3: decided by this item before the runs | This item | The first review round; or a recount of the stored arrival times by another rule, with no new run. |
| No missed frame is monotonic in the scene GPU time, so a bisection finds the limit. | D3: asked by the lead to cut the attended time | The lead, 2026-12-15 | `pass_above_fail` is false in both runs among the tried tiers. A full sweep of 2..30 ms would test the tiers in between. |
| The runs do not wait for `fps_trustworthy`; the budget holds for a machine at the load of the run. | User's word | `TODO.md`, 2026-12-15: "ignore the load, jus tdo the runs" | A run on an idle machine (`--require-quiet`). |
| A process is a Blender only when its executable ends with `/MacOS/Blender` (`ps -o comm=`). `tools/vj_status.py` matches the whole command line and lists Copilot reviewer panes too. Each tier JSON keeps both lists: `blender_pids` and `blender_pattern_pids`. | D1: the lead read the process of pid 72679 | The lead, 2026-12-15 | A Blender under another executable name would pass; `blender_pattern_pids` shows every candidate. |
| The scaler-free mode (`--modes free`) is not part of this result. | D3 | The lead, 2026-12-15 | A run with `--modes free`. |

## Changes outside this area

None needed. `three/kit/`, `three/host/` and `three/tests/` are unchanged. The raw arrival times come from `three/scenes/synth_borg/tools/syphon_arrivals.m`.
