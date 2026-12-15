# Round 3 verdict: swarm production build on the kit (shot-reviewer, rubric `../concepts-rubric.md`, unchanged)

Pass. Item scores 1..8: 4 4 4 4 4 3 4 5.

- Viewer sees: a dark planet lit as a thin gold crescent, circled by rock-chip rings that loosen into a drifting debris cloud at the drop, on a black field with faint stars.
- Round 2 fixes: all three fixed (ring path kept in drop and stress debris, no slab edges, stress gold-tan not copper; varied sprites with chips, streaks, points and soft far particles; no streaks on the disc at calm, faint stars for depth).
- Control extremes: none empty or broken. Weaker: orbit 0 at drop crops the planet at the top left; sun angle 1 at drop shows a hard flat vertical split on the disc.
- Remaining fixes:
  1. Hard vertical cut on the back ring at calm (x 1280, y 430 to 490), where the disc edge clips it.
  2. Soften the vertical terminator on the disc at sun angle 1.
  3. Pull the outer spread in a little at drop and stress for more dark headroom; check sprite shimmer in motion.

Numbers (own rerun on kit v0.6, `tests/check.py` 13 of 13, `tests/controls.test.mjs` 22 of 22):
- Zero console and WebGPU errors, zero allocations after init, drop bit-exact.
- Luma mean calm 0.021, build 0.028, drop 0.053, stress 0.063; clip 0 everywhere; black floor 75 to 95 %.
- OKLCH 230 to 290 band 0 %; mix with Gravity Lattice production frames: hue overlap 0, additive clip 0.04 to 0.1 %.
- 16 of 16 non-kit-only rows move pixels in one direction across 0..1.
- GPU at 1080p (shared Chrome, load high, not fps_trustworthy): scene 3.0 to 3.3 ms, full frame by onSubmittedWorkDone 6.3 to 6.5 ms p50; kit v0.6 timing sum 4.4 to 4.6 ms, unlocked scale held 1.0 for 600 of 600 frames. Kit v0.7 (spans, compute resolved) measured on swarm: total 4.78 ms, scene 3.51, bloom 4.05, compute 0.19, scale 1.0.
