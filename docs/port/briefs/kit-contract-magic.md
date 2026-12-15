# Brief: OSC contract for the three.js scenes and their Magic generator (kit goal 4)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions. Read `AGENTS.md`, `GLOSSARY.md`, `three/kit/API.md` (Controls and Ports sections), `osc/CONTROLS.md`, then the code: `osc/contract.json`, `osc/contract.py`, `osc/tests/test_contract.py`, `osc/qlc_fixture.py`, `osc/sweep.py`, `magic/synthwave_magic.py`, `magic/show_magic.py`, `magic/magic_manual.py`, `magic/magicproj.py`, `magic/tests/test_synthwave.py`, `three/kit/build.mjs` (`sceneRows`), and skill notes for Magic projects in `.claude/skills/magic-projects/` if present.

## Where things stand

- Two new three.js scenes run in two slots at once and Magic mixes them: Planet slot (udp 9201, Syphon `PLANET_OUT`) and Colossus slot (udp 9203, Syphon `COLOSSUS_OUT`). The old Blender and Godot scenes stay in the repo untouched, with their generator `show.magic` (`synthwave_magic.py`, `show_magic.py`).
- The contract marks a row a three.js scene reads with `"three": {"scenes": [...]}`: `"core"` (every three.js scene) or a scene folder name under `three/scenes/`. 15 rows are `core` today, among them the song rows `/vj/build`, `/vj/breakdown`, `/vj/drop` (trigger), `/vj/drop_env` that only three.js scenes read (`blender` and `godot` null, group `Song`). Per-scene rows come in the next days, as the scene sessions ask; each request brings address, kind, wire range, default, group, plain sentence, label.
- `synthwave_magic.py` already computes the song structure (`Build`, `Breakdown`, `DropEvt`, `DropEnv`) and the bands, but sends only mixes of them, and only to one port.
- Magic is the user's app and is not running now. Never start, drive or load anything into Magic in this brief.

## Goal

1. Contract: `contract.py` and its tests know the three.js side. `three.scenes` names are checked against `core` plus the folders in `three/scenes/` that hold a `scene.js` (none yet; an unknown name is an error once its folder exists, a warning before). `osc/CONTROLS.md` (`make osc-sync`) shows which three.js scenes read each row. An optional `three.effects` map (scene name to one sentence on what that scene shows) renders there too. Every existing consumer (Blender bridge `SCALES`, QLC+ fixture, sweep, lab, pages, Godot `vj_map.gd`, `show.magic`, `robot.magic`) keeps working unchanged; Robot rows and `direction: "to_magic"` stay intact.
2. Generator: a new `magic/three_show_magic.py` builds `magic/projects/three_show.magic`: the audio analysis of `synthwave_magic.py` reused (import, do not copy), one control Global per three.js row named like its address (`/vj/drop_env` is `DropEnv`... resolve name clashes with existing analysis Globals explicitly), what the music does to each row in one data table (address to Magic expression, in wire units 0..1, triggers as short pulses so a scene sees a rising edge), and one OSC sender per (row, slot that reads it) to that slot's port. Two Syphon inputs `PLANET_OUT` and `COLOSSUS_OUT` mixed by a `SceneMix` Global, Syphon output `MAGIC_OUT`, 1920x1080. A `--synthetic` build drives everything from the 24-bar synthetic song of `synthwave_magic.py`, needing no audio.
3. Adding a scene row later is data only: a contract row plus one line in the music table; a test fails when either is missing.

## Acceptance

- `make osc-sync` leaves no diff after it runs twice; `make osc-test`, `make magic-test` and `make godot-test` pass (one timing test in `test_syphon_record.py` is known to flake under load; report it, do not change it).
- `python3 magic/three_show_magic.py` and `python3 magic/three_show_magic.py --synthetic --out magic/projects/three_show_synthetic.magic` write both projects; `python3 magic/magicproj.py check` on each reports 0 errors and 0 warnings.
- New parametrized tests in `magic/tests/test_three_show.py`: one sender per (three.js row, reading slot) and none else; ports and Syphon names from one table; every sender clamps to the wire range; every control Global starts at the contract default; the song rows read `Build`, `Breakdown`, `DropEvt`, `DropEnv`; a trigger row sends a pulse with a rising edge; the old `show.magic` build is byte-identical before and after your change.
- Notes in `docs/port/kit-contract-magic-notes.md`: the schema, how to add a row, the music table, open questions. No em dashes.

## Rules

- Write only: `osc/contract.py`, `osc/tests/test_contract.py`, `osc/CONTROLS.md` and `README.md` through `make osc-sync`, `magic/three_show_magic.py`, `magic/tests/test_three_show.py`, `magic/projects/three_show*.magic`, `docs/port/kit-contract-magic-notes.md`. Do not edit `osc/contract.json` rows (ask in your notes instead), `magic/magicproj.py` (another session has uncommitted edits there; if it needs a change, put the exact diff in your notes), `magic/synthwave_magic.py` beyond adding a public helper that the old builds do not use, `three/`, `blender/`, `godot/`, `robot/`.
- Python in `osc/` and `magic/` is standard library only. Never use `sed` or `grep` on JSON; use `jq` or Python.
- Never bind udp 9201, 9202, 9203, 6454; never start Magic, Blender or Godot; never use computer use.
- Do not commit, push, stash, reset or switch branches; leave changes for review.
- When done, print: pass or fail per acceptance line, files changed.
