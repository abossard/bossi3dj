# Approach, stage 1c: the far image keeps the flux of each district (2026-12-16, pane borg-approach-2)

Brief: `briefs/borg-approach-2.md`. Item: `approach`, the line "the light flux of each district is equal at every detail level within 5 %". No Blender, no GPU job, no scene file. Evidence levels as in `STAGE1.md`: **L1** a number that a command in this file prints or writes, **L3** a statement from the code with its file and line. Decisions: **D1** decided by numbers, **D2** options for the lead.

## Commands

```sh
.venv/bin/python three/scenes/synth_borg/tools/city_package.py --out three/scenes/synth_borg/project/approach/artifacts/package-flux/ --label flux-run-3
PYTHONHASHSEED=1 .venv/bin/python three/scenes/synth_borg/tools/approach_measure.py --package three/scenes/synth_borg/project/approach/artifacts/package-flux --path three/scenes/synth_borg/project/approach/traces/path-run-1.json --label flux-run-3-1
PYTHONHASHSEED=2 .venv/bin/python three/scenes/synth_borg/tools/approach_measure.py --package three/scenes/synth_borg/project/approach/artifacts/package-flux --path three/scenes/synth_borg/project/approach/traces/path-run-1.json --label flux-run-3-2
.venv/bin/python three/scenes/synth_borg/tools/approach_far.py --package three/scenes/synth_borg/project/approach/artifacts/package-flux --label far-run-3
.venv/bin/python three/scenes/synth_borg/tools/approach_proxy.py --out three/scenes/synth_borg/project/approach/traces/proxy-order.json
.venv/bin/python three/scenes/synth_borg/tools/approach_collect_check.py --package three/scenes/synth_borg/project/approach/artifacts/package-flux
.venv/bin/python three/scenes/synth_borg/tools/approach_ids.py three/scenes/synth_borg/project/city-package/artifacts/package three/scenes/synth_borg/project/approach/artifacts/package-flux
CITY_PACKAGE=three/scenes/synth_borg/project/approach/artifacts/package-flux node --test three/scenes/synth_borg/tests/city_package.test.mjs
.venv/bin/python three/scenes/synth_borg/tools/generator_map.py --label approach-run-3
make test
```

Logs in `approach/traces/`: `package-flux-run-3.log`, `flux-run-3-{1,2}.log` and `flux-run-3-{1,2}-{flux,track,switch}.json`, `far-run-1.log` and `far-run-1-far.json` (the stage 1b package), `far-run-3.log` and `far-run-3-far.json`, `proxy-before.{log,json}`, `proxy-order.{log,json}`, `collect-check.log`, `ids-run-3.log`, `package-flux-run-3-reader.log`, `generator-map-approach-run-3.log`, `generator-map-digest.log`, `make-test-run-3.log`, `orbital-range.log`. The package build also writes `flux-run-3-{checks,files,summary}.json` to `city-package/traces/` (the build tool writes there, as in stage 1b). `city-package/artifacts/package/` is not changed.

## Result: the table before and after (L1)

Before: `STAGE1B.md` (stage 1b package, each emission row in the cell of its centre). After: `flux-run-3-1.log` (each polygon in the cell of its own centre, see "The measure" below; the row sums are in the same log).

| Pair (bar 5 %) | Before, over the bar | After, over the bar | After, p05 .. median .. p95 | After, by rows |
|---|---|---|---|---|
| coarse / fine | 2 | **1** | 0.990 .. 0.999 .. 1.009 | 1 |
| what the scene shows: (planet + coarse + local) / (planet + fine + local) | 1 | **1** | 0.994 .. 1.000 .. 1.005 | 1 |
| far / (planet + coarse + local), flux | 552 (as shares) | **0** | 0.995 .. 1.000 .. 1.006 | 583 (as shares, see below) |

Totals (L1): fine 4.513e9, coarse 4.509e9, planet 2.962e9, local 1.190e9, far 8.661e9 = planet + coarse + local. Coarse / fine over the Planet 0.9992 (0.9985 before). The one district that switches on the path, `patch.zenith.3.3`: coarse / fine 1.007, what the scene shows 1.001, far 1.014. Track of `landmark:exchange`: the same (0 steps over 2 px, largest 1.131 px). Switch places: the same.

The two measure runs give the same bytes for the log and the three trace files (`cmp`): `flux-run-3-1-flux.json` sha256 `3cd418b0ea94…`, `-track.json` `6e1ad5bfa305…` (equal to stage 1), `-switch.json` `9f4ca80df27d…`.

## District over the bar

| District | coarse / fine | Scene sum | Far | Cause |
|---|---|---|---|---|
| `patch.zenith.7.1` | 0.880 | 0.926 | 1.003 | The brightest window key, not the proxy size. See below. |

`patch.zenith.6.4` is in: coarse / fine 1.010 (1.050 before).

## Cause 4: the far image, design A against design B (D1)

Both designs are made by `tools/approach_far.py` from the batches of the same package (run 3) and measured against the geometry flux of each district (planet + coarse + local, luminance, each polygon in its own district). Flux of a pixel = value x its area on the sphere (`beacons.pixel_area`). Pixel: 49 m at the equator; block of 8 x 8 pixels: 393 m.

| Measure (L1, `far-run-3-far.json`) | Design A: look, scaled by district | Design B: linear sum |
|---|---|---|
| Districts over the bar | 0 (0.9997 .. 1.0004) | 0 (0.989 .. 1.014) |
| Scale factor step across a district border (1690 borders) | over 5 %: 1445; over 25 %: 771; over 2 x: 116; median 1.22, p95 2.16, largest 8.55 | no factor |
| Blocks of 8 x 8 pixels against the geometry at the pixel size (B), 32 580 lit blocks | 28 846 over 5 %; p05 0.40, median 0.997, p95 1.90 | the reference |
| Districts that A cannot scale (look 0, geometry not 0, or the opposite) | 0 | |

On the stage 1b package (`far-run-1-far.json`) the numbers agree: A 1516 borders over 5 %; B 0 districts over the bar (0.989 .. 1.014).

Decision: **design B**. Both keep the flux of each district, but A puts a step into 1445 of 1690 district borders, and inside each district it puts the light where the network look puts it, not where the buildings are: 89 % of the 393 m blocks differ from the geometry by more than 5 %. At a level switch the light then moves inside the district. B is the geometry at the pixel size, with no factor. The lead's expectation holds: one linear quantity through all levels.

The far image of the package is now B (`beacons.radiance`): `far/orbital.bin` built is B within 3.4e-5 of the largest value (the centres of `approach_far.py` are vertex means), and its blocks of 8 x 8 pixels equal B within 0.07 % (L1). The new definition is in `PACKAGE.md` section 7 (and `footprint_sum` in 6.5), with the line "Changed by `approach`, stage 1c":
- RGB: mean radiance of the ground, m² x radiance / m², linear, f32. The emission rule of `lights/emission.bin`: area x radiance of the key, bilinear to the 4 pixels round the direction of the polygon centre, divided by the pixel area on the sphere of `RADIUS` (16 000 m). Range (L1, `orbital-range.log`): 0 to 3382; lit pixels 87 %, median of lit pixels 1.68, smallest 3.5e-9. f32 holds this range; an 8-bit or 16-bit float form would not (f16 loses values under 6e-8 and keeps 3 digits).
- No look step in the data: no gain limit (1.14), no lamp colour scaled to a peak of 1, no division by the local peak, no exposure, no compression (`expose`), no colour by `temper`, no weight by age (`density`) or by depth under the street (`visibility`).
- A: the network exposure (`beacons.network`), .015 to 1.009, no unit. It holds information that the geometry does not hold: its log correlation with the flux of B is 0.33 by district and 0.05 by pixel (L1). It is the share of the old far look that came from the supply network (trunks and hubs). It is not light: a renderer that multiplies the RGB by it does not keep the flux.

Blender keeps its own look: `beacons.collect` gives the same bytes as at `HEAD` on the 1304 package objects (L1, `collect-check.log`). The package does not hold that image any more (`blender_image` is null in the manifest).

## The measure: each polygon in its own district

`approach_measure.py` now sums each emitting polygon of the fine, coarse, planet and local batches in the district of its own nearest cell. Before, it used the cell sums of `lights/emission.bin`, which puts the whole of a row (one ID and key) in the cell of the row centre (`PACKAGE.md` 6.5). On the stage 1b package the two sums of planet + coarse + local differ by more than 5 % in 582 of 600 districts (L1, `far-run-1-far.json`, "geometry by polygon"). The coarse and fine rows are parcels (by rows and by polygon both give 1 district over the bar), so the large rows are planet rows (L3: `city_package.Package.emit` groups by `polygon_id` and key, `city_package.py:599-614`). A far image by direction can only agree with the sum by polygon: by rows the far pair is over the bar in 583 districts with B as in 0 by polygon. The rule of the emission table is open for the item `city-package` (rows by ID, key and cell).

The far pair is now the flux ratio far / (planet + coarse + local) when the manifest entry of the far image names its unit as mean radiance; for an older package it stays the ratio of shares.

## `patch.zenith.6.4`: removed

The proxy keys of a patch are chosen in turn, and the rest goes on to the next proxy; the error of the patch is the step of the last proxy. `midrise._keys` now takes the proxies from the largest side area to the smallest, so the smallest proxy takes the last step. On all 596 patches with both levels, coarse / fine of the window flux (L1, `proxy-before.json` against `proxy-order.json`): before 0.881 .. 1.052, 9 patches over 1 %; after 0.883 .. 1.0013, 2 patches over 1 %: `patch.zenith.7.1` (0.883) and `patch.south.8.9` (0.980, 0.966 before).

## `patch.zenith.7.1`: the proxies are not too small (D2)

Numbers (L1, `proxy-order.json`):
- Fine window flux 8.41e6: precinct 2.75e6, soffit 3.60e6, streetside 1.82e6, headland 0.15e6, headland-plot 0.09e6. 67 % of it is in families with no coarse form.
- Proxy walls 1.073e7 m², fine walls of the same parcels 1.013e7 m² (1.06; over the Planet 1.07). So `midrise._corners` does not make the proxies small; the cause named in the brief is refuted.
- Proxy sides and roofs 1.238e7 m². All of them at the brightest key (`tower`, 0.60) carry 7.43e6 = 0.883 of the fine flux; the proxies carry exactly that. A mean weight of 0.68 is necessary.

The cause: the brightest window weight (`tower` 0.60) limits what a proxy face can emit, and this patch has more soffit and streetside light than its proxies can carry. No change in `midrise.py`, `neighbourhood.py` or `beacons.py` alone removes it. Options for the lead:
1. A window key with a weight of 0.68 or more for the coarse level: a new material in `materials.py`, `materials.json` and the key table of the scene (not my files).
2. A coarse form for soffit and streetside: new geometry.
3. Accept one district of 600: coarse / fine 0.880, what the scene shows 0.926. It is not on the path (`STAGE1.md` section 4).

`patch.zenith.3.8` is next: its proxies can carry 0.9993 of its flux, so it is in the bar now, but with no margin.

## Checks (L1)

- Package command: exit 0, 142 checks, 0 failed (`package-flux-run-3.log`). The copy check is now "plain loop equals `beacons.radiance` (orbital image) and `beacons.collect` (bounce sources) on the same batches".
- Stable IDs: 1924 batches in both packages, 0 with a changed `id_text` or `polygon_id`, light ID tables equal (`ids-run-3.log`).
- Reader test on the new folder: 9 of 10 pass. The failing test compares the source digest with `generator-map/traces/run-1.json` (`8ddda810…`), a fixed path in the test. The new run `generator-map/traces/approach-run-3.json` has the source digest `57d579e6…`, which is the digest that the test computes from the new package (`generator-map-digest.log`); run 1 was not written over. The test passes when it reads the new run; that change is not mine.
- `generator_map.py --label approach-run-3`: exit 0, 140 rows, 120 ran, 0 errors.
- `make test`: magic 113 OK, osc 77 OK, blender 77 OK, robot 132 with 1 error (`robot/package/v1/manifest.json` not found, known, not mine).
- Not changed: `tools/approach_targets.py`, the scene files, `city-package/artifacts/package/`.

## Warnings

- Package build: 256.7 s (235.4 s in stage 1b); the patch step 131.7 s, the far-light step 7.9 s (8.9 s).
- The measure takes 62 s (18 s before): it now reads every batch file for the sum by polygon.
- The tool `city_package_compare.py` compares `far/orbital.bin` with the Blender image `Borg.Beacons`; this comparison now shows a difference by design.

## The rule for stage 2 and the item `far-lights` (cause 5)

1. The far lights replace the geometry light; they do not add to it. In each place and height band the scene draws the emission of the geometry with weight `1 - w` and the far image with weight `w`, the same `w` for both. The flux of a district is then constant through the fade, because the far image holds the geometry flux of each district (0 of 600 over the bar).
2. The far image is radiance of the ground: drawn on the ground sphere, a pixel of value L emits L x its area. It needs no scale factor; a factor in the reader is not allowed.
3. Exposure and tone mapping go once on the summed linear light of all levels, not inside the far-light graph. The Blender graphs `district_light` and `orbit_light` (`materials.py:236-259`, `455-463`) add the far image and expect the old look image (0 to 1): they are not a recipe to copy as they are.
4. The A channel (network exposure) changes no flux. If the look uses it, it must scale the geometry light in the same place by the same factor, or it changes the light at the switch.
5. The geometry emission in the scene must have the radiance of the emission rule: windows w = 0.60, 0.24, 0.41 (`beacons.WINDOW`) in luminance, lamps the colour of `materials.LAMP`. A window shader with another mean radiance breaks the flux at the switch, whatever the far image holds.
6. For `far-lights`: the old far image took part of its shape, the trunk lines too, from the network exposure. That part is now in A, not in RGB. The tests "correlation 0.8 with the orbital image" and "the amber trunk keeps its place" must name which channel they use.

## My hunks, for a commit by hunk

`beacons.py` also holds the uncommitted change of another session: the line `from . import irradiance`, the argument `bounce=None` of `collect`, and the bounce block in the loop of `collect` (5 lines from `if bounce is not None`). Mine in `beacons.py`:
- `_direction` and `_add`: split out of `_splat`; `_splat` calls them (same bytes, `collect-check.log`).
- `_reads`, `network`, `radiance`, `pixel_area`: new functions before `collect`. Git shows them in one hunk with the changed `def collect` line; that line's `bounce=None` is not mine.
- In `collect`: the object filter is `if not _reads(obj):continue`, and the network block is `exposure=network(raw,grid.shape[:2])`.

Other files, all hunks mine:
- `blender/scenes/synth_borg/midrise.py`: `_keys`, the order from the largest proxy (docstring, loop, `keys[n]`, return).
- `three/scenes/synth_borg/tools/city_package.py`: `far_lights` (the loop copy writes B and A; the check), `emission_file` (`footprint_sum` in flux), `main` (the manifest entry of `far/orbital.bin`: `unit`, `made_by`, no `blender_image`).
- `three/scenes/synth_borg/tools/approach_measure.py`: `flux_table` and `flux_report` (sum by polygon, the far pair in flux, the row sums).
- New: `tools/approach_far.py`, `tools/approach_proxy.py`, `tools/approach_collect_check.py`.
- `project/city-package/proof/PACKAGE.md`: 6.5 (`footprint_sum`) and section 7.
- This file.
