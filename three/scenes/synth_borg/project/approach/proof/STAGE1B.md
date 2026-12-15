# Approach, stage 1b: equal flux at every detail level, at the source (2026-12-15, pane borg-approach)

Task: mail 105 of the lead. Remove causes 1 to 4 of `STAGE1.md` section 2 in `blender/scenes/synth_borg/`. The fine level is the reference. Evidence levels as in `STAGE1.md` (L1 printed or written by a command here, L3 from the code).

## Commands

```sh
.venv/bin/python three/scenes/synth_borg/tools/city_package.py --out three/scenes/synth_borg/project/approach/artifacts/package-flux/ --label flux-run-1
CITY_PACKAGE=three/scenes/synth_borg/project/approach/artifacts/package-flux node --test three/scenes/synth_borg/tests/city_package.test.mjs
.venv/bin/python three/scenes/synth_borg/tools/approach_ids.py three/scenes/synth_borg/project/city-package/artifacts/package three/scenes/synth_borg/project/approach/artifacts/package-flux
.venv/bin/python three/scenes/synth_borg/tools/approach_measure.py --package three/scenes/synth_borg/project/approach/artifacts/package-flux --path three/scenes/synth_borg/project/approach/traces/path-run-1.json --label flux-run-1
make test
```

Logs in `traces/`: `package-flux-run-1.log`, `package-flux-reader.log`, `ids.log`, `flux-run-{1,2}.log`, `flux-run-{1,2}-{flux,track,switch}.json`, `make-test.log`, `make-godot.log`. `city-package/artifacts/package/` is not changed.

## Result: the table before and after (L1)

| Pair (bar 5 %) | Over the bar before | After | Median after | p05 .. p95 after |
|---|---|---|---|---|
| coarse / fine | 435 of 600 | **2** | 0.999 | 0.993 .. 1.003 |
| what the scene shows: (planet + coarse + local) / (planet + fine + local) | 321 | **1** | 1.000 | 0.996 .. 1.002 |
| far share / (planet + coarse + local) share | 565 | 552 | 0.953 | 0.507 .. 2.316 |

Totals: coarse / fine 0.975 before, 0.9985 after. The one district that switches on the path, `patch.zenith.3.3`: coarse / fine 1.617 before, 1.000 after; what the scene shows 1.061 before, 1.000 after. Track of `landmark:exchange`: the same (0 steps over 2 px, largest 1.131 px). Switch places: the same.

Two measure runs (`PYTHONHASHSEED` 1 and 2) give the same bytes for the three trace files and the log (`cmp`).

## Districts that stay over the bar

| District | coarse / fine | Scene sum | Cause |
|---|---|---|---|
| `patch.zenith.7.1` | 0.875 | 0.936 | The fine patch has more window flux than its proxies can carry with the brightest key (`tower`, 0.60) on all sides and roofs. The proxy area is too small for this patch (`midrise._corners`, `midrise.py:12-33`). A fix needs more proxy area or a brighter key; I did not do it. |
| `patch.zenith.6.4` | 1.050 | 1.000 | A small district (fine flux 0.16e6, 2 % of the median): the last proxy step overshoots. The scene sum is equal because local batches dominate. |

## What changed in the generators

1. **Cause 1 and 2, `midrise.py`.** A proxy takes a key for its 4 sides from `panel` (0), `industrial` (0.24), `mass` (0.41), `tower` (0.60) and `roof` for its top. The keys make the window flux (area x weight) of the coarse patch equal to the fine patch of `neighbourhood.district`, streetside, soffit and headland included. Each proxy takes the flux of its fine parcel, scaled up so that the parcels carry the whole patch. The rest of each choice goes on to the next proxy. The roof emits only when the sides at `tower` cannot carry the flux. The proxies now have metre UVs (5 quads, width x height), because a batch with keys needs them (`neighbourhood.fill`, `neighbourhood.py:55`). Vertices, polygons and IDs do not change.
   - Cost: `midrise.build` now builds the fine patch, so the patch step of the package build takes 123 s, against 70.5 s before (L1, `package-flux-run-1.log`, `city-package/proof/PROOF.md`).
   - Flux moves between parcels inside the patch (up to 2.5 km). This is the filtered sum for the patch, not for each parcel: by precinct parcel, coarse / fine has median 1.886 (L1, `flux-run-1.log`), and 15 089 parcels now have no emitting proxy.
2. **Cause 3 (lamps), not changed.** The coarse level has no lamps. Lamps are 0.05 % of the flux of the emission rule, so the bar holds. It is a lack only while the scene draws no window light (`STAGE1.md` lack 3).
3. **Cause 4, part done.** `beacons.collect` took only the roof of each coarse proxy (`beacons.py:72` before). The roofs do not emit now, so this line is removed: all emitting polygons of a proxy go to the far image. The weights of the window keys are now one table, `beacons.WINDOW`, which `midrise.py` and the loop in `beacons.collect` use. **Open:** the far share still differs from the geometry share in 552 districts. The rest of cause 4 is still in `beacons.collect`: lamp colours scaled to a peak of 1 (`beacons.py:67`), the gain capped at 1.14 (`beacons.py:79-80`), the division by the local peak, the network exposure and `expose` (`beacons.py:87-102`). These steps make the look of the orbit image. To remove them, a design decision is necessary: keep the network look as a multiplier, then scale each district back to its geometry flux. I did not start this.

## Cause 5: the rule for stage 2 (not built)

The far lights replace the geometry light; they do not add to it. For each district, in a height band, the scene draws the geometry emission with weight `1 - w` and the far image with weight `w`. The far image of the district is scaled so that its flux equals the geometry flux of the same district (the sum of section 2 of `STAGE1.md`). Then the flux is constant through the fade. In Blender, `district_light` adds the far image to the shells (`materials.py:241-243`, `257`), and `orbit_light` blends only the ground and the street (`materials.py:455-463`). The bands of Blender are 3280 to 11 092 m and 8310 to 22 510 m; on the path the Approach passes them at 6.0 to 9.3 s and 3.4 to 6.9 s (`STAGE1.md` section 4).

## Checks

- Package command: exit 0, `checks_failed` 0 (L1, `package-flux-run-1.log`). The check "far lights: plain loop equals `beacons.collect`" holds after the same change in both places.
- Reader test on the new folder: 9 of 10 pass. The failing test, "the generator sources are the sources of the generator-map run", compares the source hashes with `generator-map/traces/run-1.json`. It fails because the sources changed. The counts test against the same run passes. Only a new `generator-map` run can make it pass; that is not my item.
- Stable IDs: 1924 batches in both packages; 0 batches with a changed `id_text` or `polygon_id`; lamp-run and lamp-post ID tables equal (L1, `ids.log`, `tools/approach_ids.py`).
- `make test`: magic 113 tests OK, osc 77 OK, blender 77 OK, robot 132 with 1 error. The error is `robot/package/v1/manifest.json` not found: `robot/package/v1/` is deleted in the working tree by another change (92 files, `git status`), not by this stage. `make godot-test godot-check`: exit 0 (`check: 22 effect, 0 error`).

## My hunks, for a commit by hunk

`beacons.py` holds uncommitted changes of another session (the `irradiance` import, the `bounce` argument and the bounce block). Mine:
- `beacons.py`, hunk `@@ -5,0 +6,4 @@`: only the lines after `from . import irradiance`: the blank line, the comment and `WINDOW={...}`. The import line is not mine.
- `beacons.py`, hunk `@@ -64,2 +68,2 @@`: `elif key in WINDOW: lookup[i,3]=WINDOW[key]`.
- `beacons.py`, hunk `@@ -70,2 +73,0 @@`: the removed lines `if obj.name.startswith("Borg.Midrise."): selected&=...%5==4`.
- `midrise.py`: all hunks (imports, `SIDES`, `ROOF`, the keys and UVs in `build`, `_area`, `_keys`).
- `three/scenes/synth_borg/tools/city_package.py`, both hunks at lines 1023 and 1029: the same two changes in the plain copy of the loop.
- New: `tools/approach_ids.py`; `tools/approach_measure.py` has a `--package` option.

## Open for stage 2

- `tools/approach_targets.py` holds the target list of `direction-1.md`. `direction-2.md` replaces it: orbit `film-18`, high flight `film-06`, `film-07`, `film-08`, `film-09`, `film-19`, `film-20` are new.
- Cause 4, the far-light flux (above).
- `patch.zenith.7.1` (above).
- A new `generator-map` run, so that the reader test passes on the new sources.
