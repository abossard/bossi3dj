# Pane borg-air: item atmosphere

You build the item `atmosphere` of `three/scenes/synth_borg/project/TODO.md`: one air from orbit to street, the limb with its cloud deck, distance mist, smog that takes light, a low fog layer, the night sky and the companion planets. The goal of the user is hyperrealism, with thick haze (62 of 100 on the axis of the mood board).

1. Read `three/scenes/synth_borg/briefs/wave-1-rules.md`. Then `project/BRIEF.md` (section 4: one atmosphere from orbit to street), and in `TODO.md` the sections "How an item closes", "Limits for builders", the order paragraph and the entry `atmosphere`. Read the rows of `project/FEATURES.md` that name `atmosphere`.
2. Read the look target `project/moodboard/direction-2.md`, `project/first-look-round1.md` (the ragged limb) and `project/approach/proof/STAGE1.md`, section 5, rows 5 and 6. Read `project/approach/proof/STAGE1C.md`, last section (exposure and tone mapping once).
3. Read the Blender graphs as a source: `blender/scenes/synth_borg/materials.py:513-539` (limb), `219-234` (mist, line 223 the height rule), `624-647` (night sky), and `runtime.py:172-175` (positions of Relay and Ember). Read `manifest.json` `bodies` of the package. Read the accepted scene: `project/kit-scene/proof/PROOF.md`, `scene.js` (yours) and `look.js` (owner `borg-far`).
4. Build the air as TSL graphs in `air.js`, wired in `scene.js`, with the rows `fog`, `haze` and `stars` as inputs. Prefer one node that every material takes (a fog node of the scene) to a change in each material; if `look.js` needs a hook, follow the hook rule.
5. Write the one command under `three/scenes/synth_borg/tools/atmosphere*`. It shows every "Done when" line of the entry, with the noise floors for the limits that the first review round freezes.
6. Run the command twice. Write `project/atmosphere/proof/PROOF.md`. Mail `PROOF READY atmosphere`. Then wait for mail from the lead.
