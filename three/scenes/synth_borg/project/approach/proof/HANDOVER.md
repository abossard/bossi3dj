# Handover of item approach (2026-12-15, pane borg-approach)

Read first: `briefs/borg-approach.md`, `TODO.md` entry `approach` (new plan `e8c2c328`), `proof/STAGE1.md`, `proof/STAGE1B.md`.

## State

- Stage 1 done (`STAGE1.md`): frozen path `tools/approach_path.py`; measures `tools/approach_measure.py` (flux, track, switches); lacks list with the shot-reviewer verdict `traces/targets-round-1.json`.
- Stage 1b done except cause 4 (`STAGE1B.md`): `midrise.py` keys and UVs, `beacons.WINDOW`, the roof-only rule removed in `beacons.py` and in the copy in `tools/city_package.py`. coarse / fine over the bar: 435 -> 2 of 600. Package with the fix: `artifacts/package-flux/` (not in Git).
- Uncommitted: my hunks are listed in `STAGE1B.md`. `beacons.py` also holds changes of another session.

## Open

1. Cause 4: far image flux by district (552 of 600 over the bar). Plan: keep the network look of `beacons.collect` as a multiplier, then scale each district of the image back to its geometry flux (`STAGE1B.md`, cause 4).
2. `patch.zenith.7.1`: proxies too small for the fine flux.
3. Reader test: a new `generator-map` run for the new source hashes.
4. Stage 2: targets of `direction-2.md` in `tools/approach_targets.py`; cause 5 rule (far lights replace, flux kept) in the scene; frames on the path.

## Commands

```sh
.venv/bin/python three/scenes/synth_borg/tools/approach_path.py --out three/scenes/synth_borg/project/approach/traces/path-run-1.json
.venv/bin/python three/scenes/synth_borg/tools/city_package.py --out three/scenes/synth_borg/project/approach/artifacts/package-flux/ --label flux-run-1
.venv/bin/python three/scenes/synth_borg/tools/approach_measure.py --package three/scenes/synth_borg/project/approach/artifacts/package-flux --path three/scenes/synth_borg/project/approach/traces/path-run-1.json --label flux-run-1
.venv/bin/python three/scenes/synth_borg/tools/approach_ids.py three/scenes/synth_borg/project/city-package/artifacts/package three/scenes/synth_borg/project/approach/artifacts/package-flux
```
