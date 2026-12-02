# Round 2 verdict: swarm after the fix round (shot-reviewer, rubric `../concepts-rubric.md`, unchanged)

Pass. Item scores 1..8: 4 4 4 3 4 4 4 5. Round 1 failures fixed: states now change in structure (item 3) and the bright parts leave dark gaps in a mix (item 5).

- Viewer sees: a dark planet lit as a bright gold crescent, ringed by a swarm of amber rock particles that start as neat bands, loosen into tilted loops, burst into a debris cloud at the drop and turn copper at the extreme.
- Discrete particles: visible at full size in every state.
- Rings as hero: hold at calm and build; at drop the crescent leads, at stress the rings are lost in a slab.
- Remaining fixes for the production build:
  1. Keep a ring path inside the drop and stress debris cloud; round the hard straight edges of the stress slab (item 4 is 3: copper stress frame is muddy).
  2. Less uniform pebble-shaped sprites: irregular shapes, some points and streaks, size and depth variation, softer far particles as a far plane.
  3. Remove the vertical orange streaks on the dark disc at calm (x about 1260, y 400 to 650); faint far stars or dust for depth.

Numbers (own recapture, drop bit-identical to the worker's frame, zero console errors, WebGPU, 131 072 particles, internal scale 0.875):
- Luma mean calm 0.023, build 0.030, drop 0.051, stress 0.050; clip 0 in every state; black floor 74 to 88 %.
- Mix with Gravity Lattice (`../../tools/mix.py`): hue overlap 0 % (round 1: 71 to 99.7 %), additive clip 0.15 to 0.86 %, crossfade clip 0.
- GPU: wall time p50 2.2 to 2.4 ms per frame, but the WebGPU timestamp query reports 7.1 to 8.8 ms render. The two disagree; settle this on the kit's `ctx.post.gpu` in the production build before trusting the budget.
