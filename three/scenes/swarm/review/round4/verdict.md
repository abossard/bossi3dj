# Round 4 verdict: swarm small fix round (shot-reviewer, rubric `../concepts-rubric.md`, unchanged)

Pass. Item scores 1..8: 4 4 4 4 3 3 4 5 (round 3: 4 4 4 4 4 3 4 5; item 5 fell from 4 to 3).

- Round 3 fix 1, back-ring cut at calm: fixed at calm. Not general: idle (30 s, no OSC) shows a larger cut at x 1190 to 1310, y 205 to 400, where the back ring runs up the dark limb as a vertical band with a straight edge and turns at a right angle into the horizontal ring.
- Round 3 fix 2, flat terminator at sun angle 1: fixed (smooth curved gradient).
- Round 3 fix 3, debris spread at drop and stress: partly. Numbers moved little (drop fill 0.179 to 0.174, stress 0.212 to 0.205); the reviewer sees no clear pull-in, about 55 % of the stress frame is covered.
- Minor: at stress, debris crossing the disc dims its dark side to orange-brown speckle.
- Kit v0.7 timing workarounds removed.

Remaining fixes:
1. Back ring clipped by the disc limb in every pose, not only calm: fade the chips along the limb (idle shows it best).
2. Pull the outer spread in at drop and stress for clearly more dark headroom.

Numbers (own rerun): `tests/check.py` 18 of 18, `tests/controls.test.mjs` pass, `three/tests/kit_conformance.py` pass. GPU on kit v0.7, live unlocked, 600 frames per state (worker run, load 36 to 46, not fps_trustworthy): totalGpuMs p50 5.0 to 5.2 ms, p95 6.6 to 7.1 ms; scene 3.5 ms; compute 0.15 ms; scale 1.0 for 600 of 600 frames.
