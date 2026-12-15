# Pane borg-scale: item planet-scale

You build the item `planet-scale` of `three/scenes/synth_borg/project/TODO.md`: stable pictures from 0.18 m to 180 km.

1. Read `three/scenes/synth_borg/briefs/wave-1-rules.md`. Then `project/BRIEF.md` (section 4), and in `TODO.md` the sections "How an item closes", "Limits for builders", the order paragraph and the entry `planet-scale` with its "Needs" line.
2. Read the accepted scene: `project/kit-scene/proof/PROOF.md`, its review file and `project/kit-scene/proof/HANDOVER.md` (the depth range rule and the fallbacks). Read `frame.js` (yours), `three/kit/API.md`, `three/kit/runtime/kit.js` near line 67 and `three/kit/runtime/post.js`.
3. Make the kit change of the "Needs" line: the kit passes `reversedDepthBuffer` to the renderer when a scene asks for it, with float depth targets in `post.js`. It is off for every other scene. Then run the kit tests and the conformance of `swarm` and `gravity_lattice` (`python3 three/tests/kit_conformance.py --scene three/scenes/<name>`, through the GPU lock): they must still pass. Put the change and its test output in the proof.
4. Write the one command under `three/scenes/synth_borg/tools/planet_scale*`. It shows every "Done when" line of the entry:
   - a locked camera 1 m from a wall on the far side of the Planet, and the same camera in orbit: consecutive frames differ by less than the measured noise floor;
   - an orbit-to-street descent stopped at 20 heights: no depth-fight pixel in consecutive frames.
5. Positions relative to the camera, 64-bit on the CPU (`frame.js`). Fix the cause in the frame rule, never for one pose.
6. Run the command twice. Write `project/planet-scale/proof/PROOF.md`. Mail `PROOF READY planet-scale`. Then wait for mail from the lead.
