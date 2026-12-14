# Show preparation

[Goal](GOAL.md) · [Soundcheck and dependencies](docs/studio.md) · [Project terms](GLOSSARY.md) · [Current decisions](https://github.com/abossard/bossi3dj/issues/33)

## Current production

- [4] [SYNTH-BORG / The inhabited night](docs/synth-borg.md) covers the first city Planet, autonomous vehicles, interaction hooks, music, visual review and the complete route to a prepared show.

## Work in order

- [x] Design the soundcheck view. Show the picture, selected files, changes since rehearsal, next action and the reason a show can or cannot start.
- [x] Trace a Robot Scene Clip and the two slots in `three_show.magic` from source to Magic. Map the other project families and their limits.
- [x] Compare a local service with a Tauri control app. Decide what the show Mac must run after the preparation window closes.
- [x] Connect the view to the checkout. Use actual files, previews and build commands. Keep work separate from the show in use.
- [x] Prepare a portable show. Check dependencies in a new folder. Keep the previous show if a check fails.
- [x] Run the local workflow. Change one input, compare previews, rebuild, prepare, move and verify. Remove a required file from a test copy and repeat.
- [x] Record the evidence. Leave the application open for review. Specify the independent rehearsal and record which checks still need the show Mac.

## Acceptance

- [1 target] A VJ can prepare a show, move it to another Mac, run it offline with the listed prerequisites, see the expected response to music and recover the previous show.
- [2 target] Keep the build log, file hashes, failure results and screen checks. Distinguish a moving reference from a capture of the selected show.
- [3] Use repository code to explain the workflow. A successful process exit alone cannot prove that Magic can play the show.
- [4] The user approved a local build and live review. Keep the existing Magic controller and show connections.

## Results on 2026-12-14

- [2] The browser built Three Show at a 40% mix, prepared a new folder and checked the saved `SceneMix` value. Removing the Swarm entry file blocked the next attempt. The previous launcher still verified 1,121 files.
- [2] The Magic test used separate OSC ports and Syphon names. After the warm-up check, all 360 frames passed the brightness check. All 71 sample pairs changed. The visual review found both scenes in all 12 samples.
- [2] The Robot Scene test rendered one Clip at 1920×1080. The original movie and the new movie have different hashes. The prepared movie matches the new one. All 84 preview posters passed visual review.
- [2] The release checkout built the island and checked its two textures. The Planet identified a missing external star map there. In the working checkout, all seven Planet maps resolved after a move.
- [1 target] The [independent rehearsal](docs/studio.md#independent-rehearsal) remains open. Only that rehearsal can confirm the second Mac, a live song, the controller, frame timing and recovery by another VJ.
