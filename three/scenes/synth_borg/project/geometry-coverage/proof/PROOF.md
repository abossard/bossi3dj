# Proof of item geometry-coverage

Value levels (user rule): level 1 is a command output that a person can run again. Level 3 is a statement from code with its file and line. Decisions: D1 decided by information, D2 decided with options that were built, D3 assumed (cataloged below).

State: run 1 made its frames at `git HEAD` c09947194d39c418a10af1d1bf8e7bb9d0cb0a52, run 2 at dc39ffb0eda5f4edaa10746cf73bd5aecbefb722 (that commit changes only `project/HANDOVER.md`), both with the uncommitted files of `three/scenes/synth_borg/`. The numbers were made again from those frames (CPU only, `--redo-analysis`) at `git HEAD` 2aa9d17b70bf032a1b57abbaee43da02baa19581, after round 1 (section "After round 1"). The scene files that each run used are in `artifacts/run-N/scene_files.json` (sha256). The two runs differ in one scene file only: `prices.js`, a file of another pane, which no number here reads. Tool files now (sha256, first 12 characters); the frames were made by the same page, probe and select files, and by an earlier `geometry_coverage.py` (54775f825af3, kept in `artifacts/run-N/geometry_coverage.round-1.json`):
  - `geometry_coverage.py` 527d8a3ae0c3
  - `geometry_coverage_page.mjs` 1807db1e7b00
  - `geometry_coverage_probe.js` 25373342a561
  - `geometry_coverage_select.mjs` 9998f587c4fc
  - `geometry_coverage_slots.mjs` c0607b0bc82e

Runs of 2026-12-16, pane borg-coverage. Run 1: 422.1 s, `load_1m` 22.6 at the start, 79.9 at the end. Run 2: 365.7 s, `load_1m` 79.9 at the start, 16.2 at the end. No frame time is a result of this item, so `fps_trustworthy` does not matter here. The scene's own exposure is 0.02 in every frame of the look pass (`scene_exposure` in each pose of `geometry_coverage.json`); the frames of the first-look pass use exposure 1 and are named so.

## Words used

- Pose: a camera place. The four stored poses are street, roof, high and orbit (`frame.js` POSES). An aimed pose is one that the command makes to look at one batch (see line 2).
- Level: ground, planet, local, coarse or fine (PACKAGE.md section 3). Family: a group of batches of one generator module (`manifest.json` `report.families`).
- Drawn: the triangles that the renderer takes for one level alone, with frustum culling off, minus the triangles that it takes with every batch hidden (1,986: the post pass and the air).
- Seen batch: a batch with a vertex inside the frame and above the horizon (the line from the eye to the vertex does not enter the Planet sphere).

## The bar (TODO.md, entry `geometry-coverage`, copied)

- Done when: one command loads the scene at the four stored poses and prints, for each level (ground, planet, local, coarse, fine), the drawn triangles and the triangles of the package batches that the streaming rule selects for that pose. The two counts are equal.
- Done when: each batch family of the package (`manifest.json`, `report.families`: ground, globe, terraces, upper, motorway, landings, rim, static, coarse, fine) shows in one frame or more, by a pixel difference against the same frame with that family off.
- Done when: frames with flat light (`?flat=1`) at the four poses hold no pixel below the horizon with no geometry. For each black area that `first-look-round1.md` names, the proof says "unlit" or "missing", with the triangle count of that area.
- Done when: the proof shows each row of `FEATURES.md` that names this item, with a frame crop or a number.

## The one command

```sh
.venv/bin/python three/scenes/synth_borg/tools/geometry_coverage.py --out three/scenes/synth_borg/project/geometry-coverage/artifacts/run-N
```

- It is one GPU job (`tools/gpu_lock.py`, owner borg-coverage). Its steps:
  - Copies the scene to `.work/geometry-coverage/synth_borg/` and builds it there. Other panes change `dist/` and their files while a run goes on; the copy keeps one run consistent.
  - `geometry_coverage_select.mjs`: runs `stream.js` and the horizon rule of `scene.js` update in Node on the package files, for each stored pose. It gives the batches that the streaming rule selects (`selected.json`).
  - Three page passes in the shared headless Chrome (`geometry_coverage_page.mjs`, probe `geometry_coverage_probe.js`, 1920 x 1080, `?still=1&t=2&seed=7&sway=0`). Pass `look`: the scene as it is. Pass `flat`: `?flat=1&air=0`. Pass `first`: `?far=0&air=0` at exposure 1, the look of `first-look-round1.md` (moon light only).
  - Python analysis (`geometry_coverage.py`): triangle counts from the `sides` arrays of the package files; the horizon mask from the camera of the page; the pixel differences; the projected triangles of each black area.
- The pass `look` makes these frames and counts for each pose: the lit frame; the lit frame with frustum culling off; two coverage frames (every batch flat white, no fog, no sky; front faces, then both faces); the draw count of each level alone; for each set of batches (the 10 families and the 16 rows) one frame with the set hidden and one frame with the set white and every other batch black; and a second lit frame.
- A set that no stored pose shows gets two aimed poses: `side` (from the side of Night Exchange, a quarter of the batch size above the batch) and `down` (250 m straight above it). The aimed poses go through the same passes. Both runs made the same 10 aimed poses (`artifacts/run-N/aimed.json`).
- It exits 0 only when all lines below are met.

### Output of two runs

| | run 1 | run 2 |
|---|---|---|
| exit code | 0 | 0 |
| counts equal (line 1) | true | true |
| families show (line 2) | true | true |
| no hole below the horizon (line 3) | true | true |
| the rule leaves out no seen batch (added, line 3) | true | true |
| rows shown (line 4) | true | true |
| trace | `traces/run-1.txt` | `traces/run-2.txt` |
| numbers | `artifacts/run-1/geometry_coverage.json` | `artifacts/run-2/geometry_coverage.json` |

Both runs give the same numbers. The check (`traces/run-compare.txt`) removes timing, load, scene hashes, eye position and memory from the two JSON files and compares the rest byte by byte:

```sh
jq -S 'del(.seconds, .machine, .scene_files, .git_head, .tool_files) | .poses |= map_values(del(.memory, .eye))' artifacts/run-N/geometry_coverage.json
```

Evidence: level 1. The two files have the same sha256 `0e7900bea8d6`.

## Line 1: the counts are equal

For each pose and level: `package` is the sum of (sides - 2) over the polygons of the batches that `stream.js` and the horizon rule select (Node, from the `sides` arrays of the package files); `drawn` is the draw count of the page for that level alone; `page meshes` is the sum of the draw ranges of the meshes that the page shows. The page shows the same batches that Node selects (`same batches`), and the three counts are equal in all 20 rows.

| pose | level | batches | package triangles | drawn | page meshes | same batches |
|---|---|---|---|---|---|---|
| street | ground | 1 | 196,608 | 196,608 | 196,608 | yes |
| street | planet | 110 | 776,082 | 776,082 | 776,082 | yes |
| street | local | 100 | 6,387,880 | 6,387,880 | 6,387,880 | yes |
| street | coarse | 68 | 284,900 | 284,900 | 284,900 | yes |
| street | fine | 1 | 27,240 | 27,240 | 27,240 | yes |
| roof | ground | 1 | 196,608 | 196,608 | 196,608 | yes |
| roof | planet | 178 | 1,217,576 | 1,217,576 | 1,217,576 | yes |
| roof | local | 100 | 6,387,880 | 6,387,880 | 6,387,880 | yes |
| roof | coarse | 115 | 513,520 | 513,520 | 513,520 | yes |
| roof | fine | 1 | 27,240 | 27,240 | 27,240 | yes |
| high | ground | 1 | 196,608 | 196,608 | 196,608 | yes |
| high | planet | 263 | 1,960,664 | 1,960,664 | 1,960,664 | yes |
| high | local | 100 | 6,387,880 | 6,387,880 | 6,387,880 | yes |
| high | coarse | 215 | 999,840 | 999,840 | 999,840 | yes |
| high | fine | 0 | 0 | 0 | 0 | yes |
| orbit | ground | 1 | 196,608 | 196,608 | 196,608 | yes |
| orbit | planet | 390 | 3,081,700 | 3,081,700 | 3,081,700 | yes |
| orbit | local | 100 | 6,387,880 | 6,387,880 | 6,387,880 | yes |
| orbit | coarse | 356 | 1,680,130 | 1,680,130 | 1,680,130 | yes |
| orbit | fine | 0 | 0 | 0 | 0 | yes |

- The two frames of one pose with identical state differ in 0 pixels in all four poses (`repeat changes` in the table of line 3). The counts are the same in both runs.
- Frustum culling takes triangles that stand outside the frame. At the street pose the lit frame takes 6,553,504 triangles (the bodies Limb, Relay and Ember and the post pass included); the five levels with culling off take 7,672,710 together. The frames with culling off and on differ in 0 pixels in all four poses, so culling removes no visible pixel (`culling changes` in the table of line 3).

Evidence: level 1, `artifacts/run-N/geometry_coverage.json` `.poses.<pose>.counts`.

## Line 2: each family shows

The change is the number of pixels of the lit frame (the scene's own exposure) that differ by more than 8 of 255 when the family is hidden. A family shows when 100 or more pixels change (start values, assumption below). The table gives the pose with the most changed pixels; the column before it counts the frames in which the family shows. Frames: the 4 stored poses and the 10 aimed poses.

| family | batches | frames that show it | most changed pixels | in frame |
|---|---|---|---|---|
| ground | 1 | 7 | 39,054 | aim-e661aba2cb-side |
| globe | 149 | 5 | 145,279 | orbit |
| terraces | 149 | 6 | 84,942 | aim-94b6e1aa69-down |
| upper | 149 | 6 | 844,720 | aim-3b3f750921-side |
| motorway | 117 | 1 | 1,348 | aim-3b3f750921-down |
| landings | 43 | 1 | 11,034 | aim-e661aba2cb-down |
| rim | 1 | 1 | 568 | orbit |
| static | 99 | 11 | 2,000,892 | aim-94b6e1aa69-side |
| coarse | 596 | 2 | 283,411 | orbit |
| fine | 596 | 5 | 127,757 | aim-3b3f750921-side |

- `motorway` and `landings` do not change 100 pixels in any stored pose, and `fine` not in any stored pose either. The cause is occlusion, not absence (level 1): the batches are drawn (the counts of line 1 hold), but in the frames "set white, all others black" the landings cover 0 pixels at the stored poses and at the `side` pose that looks at `Landings.55,67.0.0` (`cover_px` in `.poses.<pose>.sets["family:landings"]`): other batches stand in front of them. The `down` pose, straight above that batch, shows 11,034 changed pixels. The two aimed poses over `Motorway.zenith.1.2` show no motorway pixel; the `down` pose over the fine patch `patch.zenith.2.6` shows 1,348 pixels of motorway. The fine form is drawn at the stored poses street and roof (one patch of 27,240 triangles) and changes no pixel there; the aimed poses over `patch.zenith.2.6` show 127,757 pixels of fine form.
- The family counts of the package (`report.families`) equal the counts of this command: ground 1, globe 149, terraces 149, upper 149, motorway 117, landings 43, rim 1, static 99, coarse 596, fine 596.

Evidence: level 1, `.families_shown_in` and `.poses.<pose>.sets["family:<name>"]`.

## Line 3: no hole below the horizon, and the black areas

For each pose the command builds the horizon mask from the camera of the page: a pixel is below the horizon when its ray hits the Planet sphere (centre (0, 0, -16000), radius 16000) before the far plane. The mask is eroded by 2 pixels at its edge. Two frames are tested: the `?flat=1&air=0` frame (a pixel with luminance under 12 is dark) and the coverage frame (every batch flat white; a pixel that is not white has no triangle).

| pose | pixels below the horizon | dark flat pixels | dark flat pixels with no front face | darkest flat pixel | no triangle | no front face | culling changes | repeat changes | back faces only (below the horizon) |
|---|---|---|---|---|---|---|---|---|---|
| street | 582,450 | 0 | 0 | 174.0 | 0 | 0 | 0 | 0 | 0 (0) |
| roof | 2,073,600 | 0 | 0 | 174.0 | 0 | 0 | 0 | 0 | 0 (0) |
| high | 2,073,600 | 0 | 0 | 174.0 | 0 | 0 | 0 | 0 | 0 (0) |
| orbit | 656,748 | 0 | 0 | 161.0 | 0 | 0 | 0 | 0 | 0 (0) |

- A dark pixel of the flat frame is a hole when no front face covers it. A few dark pixels are allowed (a lamp polygon is dark at a distance), at most 1 in 10,000 of the pixels below the horizon (start value, D3). In the 4 stored poses no pixel below the horizon is dark at all (the darkest is 161.0 of 255, far over the black bar of 12). The column "no front face" counts the pixels below the horizon that only a back face or no face covers.
- `?air=0` is in the flat pass because the night sky of the item `atmosphere` is a bright background: with it a hole would show the sky and not black. The coverage frames paint every batch white and set the fog and the sky off for the same reason (the `look` frames keep fog and sky: they show the scene as it is).
- The 10 aimed poses and the 12 poses of `far-lights` (below) have no hole below the horizon either (no triangle 0, no front face 0, in all 22 poses). They do hold back-face-only pixels, all above the horizon:
  - `aim-3b3f750921-side`: **5,852** pixels that only a back face covers, in the box (119, 0) to (1282, 379), all above the horizon (below the horizon: 0). Cause (level 3, from `review-1.md` finding 2 and `blender/scenes/synth_borg/terraces.py:471-480`, `381-385`): a full upper-city cell has a top deck (2,063 to 2,336 m) and a bottom hull at 1,225 m, with no side walls and with cell-boundary edges skipped. The aimed pose stands at 2,109 m inside that open band and sees back faces of the `Upper` batches. It is a generator fact for the items `approach` and `free-flight` if a camera flies through that band; it is no hole below the horizon and no change in `blender/` is made here.
  - `extra-lon15-h15000-p90` (pixel 1537, 426) and `extra-lon15-h15000-p55` (pixel 864, 572): **1** back-face-only pixel each, above the horizon.
  - The one dark flat pixel of the far-lights poses is another pixel, (983, 979) in `extra-lon15-h15000-p55`: a front face covers it (no front face below the horizon: 0), so it is not a hole.

### What the first look called black (`first-look-round1.md`)

The frames of the first look had the moon as the only light and exposure 1. The pass `first` renders that look again (`?far=0&air=0`, exposure 1) on the present scene. The black area boxes are the pixel boxes of the document. Where the document names only a position (street: upper left, upper right, under the decks), the command takes one ninth of the frame, and the table says so. The roof pose is not the pose of that first look (it is `rise.json tower-roof` since kit-scene round 2), and the 49 batches that were piled at the Planet centre in round 1 are placed now, so the boxes test the same places on a different frame.

Columns after the verdict: the share of the black pixels that a front face covers (unlit), that only a back face covers (culled), that no triangle covers below the horizon (missing), and that no triangle covers above the horizon (sky). Triangles are the triangles of the drawn batches whose projection meets the box, front-facing and back-facing, with no depth test (polygons are fanned here; the page clips concave polygons by ears, with the same count).

| pose | area | named as | black share | verdict | unlit | culled | missing | sky | triangles, front | triangles, back |
|---|---|---|---|---|---|---|---|---|---|---|
| street | upper left | named by position only: the upper left ninth | 0.900 | **unlit** | 1.00 | 0.00 | 0.00 | 0.00 | 47,616 | 50,150 |
| street | upper right | named by position only: the upper right ninth | 0.571 | **unlit** | 1.00 | 0.00 | 0.00 | 0.00 | 15,716 | 16,142 |
| street | under the decks | named by position only: the centre ninth | 0.882 | **unlit** | 1.00 | 0.00 | 0.00 | 0.00 | 32,085 | 35,010 |
| roof | black polygons, left | x 0-880, y 220-900 | 0.523 | **unlit** | 1.00 | 0.00 | 0.00 | 0.00 | 4,465 | 16,722 |
| roof | black polygons, right | x 1250-1920 (no y named: the full height) | 0.359 | **unlit** | 1.00 | 0.00 | 0.00 | 0.00 | 7,224 | 20,099 |
| high | gap at the centre | x 880-1010, y 380-600 | 0.064 | **unlit** | 1.00 | 0.00 | 0.00 | 0.00 | 10,301 | 10,355 |
| high | form that ends in the air | x 1480-1920, y 480-620 | 0.491 | **unlit** | 1.00 | 0.00 | 0.00 | 0.00 | 10,535 | 12,030 |
| high | mirrored forms | x 540-720, y 400-650 | 0.239 | **unlit** | 1.00 | 0.00 | 0.00 | 0.00 | 11,645 | 12,253 |
| orbit | limb, right spike | x 1500-1520, y 560-600 | 0.682 | **unlit** | 0.61 | 0.00 | 0.00 | 0.39 | 848 | 841 |
| orbit | limb, left spikes | x 400-450, y 290-600 | 0.740 | **unlit** | 0.59 | 0.00 | 0.00 | 0.41 | 29,383 | 34,734 |
| orbit | cut-outs on the lit lower area | x 600-1250, y 700-1050 | 0.539 | **unlit** | 0.99 | 0.00 | 0.00 | 0.01 | 1,062,662 | 1,117,140 |

- All 11 areas are **unlit**: the geometry is drawn and the moon does not light it. None is missing and none is culled. The share of "missing" is 0.00 in every area, so no triangle is absent below the horizon.
- At the orbit limb boxes, 0.39 and 0.41 of the black pixels are sky (space beyond the limb). They are not holes.
- The first look also named a "ragged limb" and "forms that end in the air". No area box shows a missing triangle. The streaming rule did leave out whole patches past the horizon (next section); that is a likely cause of both (level 3, from the counts; no frame of the old rule is kept).

Evidence: level 1, `.poses.<pose>.areas`, `.holes`, and the frames `artifacts/run-N/{first,flat,look}/<pose>/`.

## The rule leaves out no seen batch (added by this item)

The first three lines compare what is drawn with what the rule selects. They do not tell if the rule selects enough. The command therefore tests the rule on the package alone: each planet batch and each coarse batch with a seen vertex must be drawn (a coarse patch also counts as drawn when its fine form is). After the fix:

| pose | planet: seen / drawn / seen but not drawn | coarse: seen / drawn / seen but not drawn |
|---|---|---|
| street | 20 / 110 / 0 | 13 / 68 / 0 |
| roof | 0 / 178 / 0 | 0 / 115 / 0 |
| high | 5 / 263 / 0 | 2 / 215 / 0 |
| orbit | 348 / 390 / 0 | 333 / 356 / 0 |

Before the fix (`traces/before-fix/analysis.txt`, the output of the oracle code on the frames of a first run; `traces/before-fix/scene_files.json` has the old `stream.js`, sha256 d8da6ae6135e, equal to `git show HEAD:three/scenes/synth_borg/stream.js`; the other parts of the tool changed after that run):

| pose | coarse: seen / drawn / seen but not drawn |
|---|---|
| street | 13 / 32 / **4** |
| roof | 0 / 68 / 0 |
| high | 2 / 157 / 0 |
| orbit | 333 / 291 / **42** |

## Causes found and fixed

1. **The coarse reach was too short (`stream.js`).** The old rule gave each coarse patch a reach of `patch radius / 16000 + 0.16` rad past the horizon, 0.43 to 0.50 rad. The Blender rule (`neighbourhood.py:104-109`) is the angle of the farthest point of the patch from its centre direction, plus the larger of 0.13 and the angle at which its highest point rises over the horizon plus 0.02. All 596 coarse patches have points 2.2 to 3.4 km over the surface, so the Blender reach is 0.62 to 0.76 rad (level 1: `tests/geometry_coverage.test.mjs` prints the widest, 0.7555). Towers that stand past the horizon were left out: 4 patches at the street pose and 42 at the orbit pose (table above). The ring of missing patches is a likely cause of the ragged limb of the first look (level 3, by the numbers; no frame of the old rule is kept).
   - Fix (decision D1, the package data decides): `form.js` `reachOf` computes the reach of a patch from its own vertices; `worker.js` adds `reach` to each coarse result; `stream.js` uses `reach` of the loaded patch, and `WIDE` = 0.76 rad (the largest reach of the package, with a margin) for a patch that is not loaded yet. After the fix the streaming rule is the Blender rule. The wanted coarse patches grow: street 32 to 68, roof 68 to 115, high 157 to 215, orbit 291 to 356.
   - Tests: `tests/kit_scene.test.mjs`, the streaming test, checks for each stored pose and for each patch that the coarse form is wanted exactly when the patch is over the horizon by its reach, and that no reach is over `WIDE`; `tests/geometry_coverage.test.mjs` checks all 596 patches against `WIDE`.
2. **Too few coarse slots (`scene.js`).** With the exact reach the rule wants 356 coarse patches at 19 km, 423 at 50 km and 464 at 180 km (level 1: `tools/geometry_coverage_slots.mjs`, the orbit pose at each height, room for all patches; `traces/slots-wanted.txt`). `COARSE_SLOTS` was 420, so from about 50 km the farthest ring of patches would drop. It is 596 now, the number of coarse batches (decision D1, with the lead's answer, mail 157). Cost, measured by the same command (`--coarse-slots 420` changes the constant in the private copy only):

| pose | graphics memory, 420 slots | graphics memory, 596 slots | JavaScript heap, 420 | JavaScript heap, 596 |
|---|---|---|---|---|
| street | 1121 MB | 1193 MB | 1278 MB | 1359 MB |
| roof | 1121 MB | 1193 MB | 1300 MB | 1374 MB |
| high | 1121 MB | 1193 MB | 1341 MB | 1426 MB |
| orbit | 1121 MB | 1193 MB | 1410 MB | 1483 MB |

   The graphics memory of the page grows by 72 MB (an exact count of the buffers, equal in all poses). The JavaScript heap grows by 73 to 85 MB; each heap value is one sample after the load, so it carries the noise of one garbage collection (level 1 for the size, noise not measured).
3. **Holes that the generator makes: none found.** No pixel below the horizon lacks a triangle, no black area of the first look is a culled face (the culled share is 0.00 in all 11), and no batch that the camera sees is left out, at 4 stored poses, 10 aimed poses and 12 poses of `far-lights`. So no batch and no cause in the generator goes to the lead from this item. No change in `blender/`.

## Line 4: each row of FEATURES.md

All 16 rows of `FEATURES.md` that name `geometry-coverage` have a selector in the command (`ROWS`), and the command stops when a row has no selector or a selector has no row (the gates test plants both). A row that is a batch of its own is shown by that batch. Two rows are not batches of their own: "Roof compounds and occupied street edges on the roofs" (the code is in `seam.py`, `surface_city.py` and the district blocks, so the carriers are `local/Upper city`, `local/Rim`, `local/District.`) and "Supports: braces, piers and mounts" (`supports.brace` appends polygons to the static batches; the package gives only counts for them, `report.brace`: 20,564 footings, 24 bridges, 85 groups, and no tag for each polygon, so the carriers are all `local/` batches). For these two the numbers belong to the carrier batches (decision D2: the generator does not tag them; a tag in the package would let a later item count them alone).

For each row the table gives one frame: a stored pose first (the one with the most changed pixels, the pixels that change when the carriers are hidden); an aimed pose only when no stored pose shows the row, and then not one where the carriers cover 90 % of the frame (a wall at point-blank range). It gives the triangles of the carriers that are drawn in that frame, and the crop of the lit frame (the scene's own exposure 0.02, so it is dark) around the changed pixels with the changed pixels in red (`artifacts/run-1/crops/`, 640 x 360 at most). The choice is `row_crops` in `geometry_coverage.json` (function `pick_crop`). The numbers for every pose are in `.poses.<pose>.sets["row:<name>"]`.

| row of FEATURES.md | carried by | frame | triangles of the carriers drawn there | changed pixels | crop |
|---|---|---|---|---|---|
| Ground shell of the whole Planet, poles included | ground/ | orbit | 196,608 | 662 | `crops/orbit/row-ground-shell-of-the-whole-planet-poles-included.png` |
| Planet blocks on the six faces, from one settlement history | planet/Globe. | orbit | 596,548 | 145,279 | `crops/orbit/row-planet-blocks-on-the-six-faces-from-one-settlement-histo.png` |
| Terraces and the upper city on older walls | planet/Terraces., planet/Upper. | orbit | 1,962,296 | 186,121 | `crops/orbit/row-terraces-and-the-upper-city-on-older-walls.png` |
| Arterial motorway beds with their lamps | planet/Motorway. | aim-3b3f750921-down | 242,932 | 1,348 | `crops/aim-3b3f750921-down/row-arterial-motorway-beds-with-their-lamps.png` |
| Landing avenues between the local wards and the outer terraces | planet/Landings. | aim-e661aba2cb-down | 72,804 | 11,034 | `crops/aim-e661aba2cb-down/row-landing-avenues-between-the-local-wards-and-the-outer-te.png` |
| Rim: the seam between the local city and the sphere | local/Rim | orbit | 771,224 | 568 | `crops/orbit/row-rim-the-seam-between-the-local-city-and-the-sphere.png` |
| Fine patches near the camera: parcels, arcades and canyon banks | fine/ | aim-3b3f750921-side | 245,004 | 127,757 | `crops/aim-3b3f750921-side/row-fine-patches-near-the-camera-parcels-arcades-and-canyon-.png` |
| Coarse patches: five-quad proxies of the parcels | coarse/ | orbit | 1,680,130 | 283,411 | `crops/orbit/row-coarse-patches-five-quad-proxies-of-the-parcels.png` |
| Local districts around Night Exchange on the bent street plan | local/District., local/Street | street | 577,144 | 11,174 | `crops/street/row-local-districts-around-night-exchange-on-the-bent-street.png` |
| Covered streets: avenues, platforms, tunnels with ribs and pillars, the old quarter | local/Access, local/Platforms, local/Vaults, local/Freight loop, local/Arcade | street | 968,564 | 769,292 | `crops/street/row-covered-streets-avenues-platforms-tunnels-with-ribs-and-.png` |
| Upper city surface: wards, crossings, forums, banks and civic halls on older roofs | local/Upper city, local/Roof streets | roof | 3,756,028 | 1,264,939 | `crops/roof/row-upper-city-surface-wards-crossings-forums-banks-and-civi.png` |
| Roof compounds and occupied street edges on the roofs | local/Upper city, local/Rim, local/District. | high | 3,530,116 | 1,046,288 | `crops/high/row-roof-compounds-and-occupied-street-edges-on-the-roofs.png` |
| High city: inhabited towers several kilometres high, with crossings | local/High city | high | 174,456 | 167,926 | `crops/high/row-high-city-inhabited-towers-several-kilometres-high-with-.png` |
| Night Exchange: drum, decks, canopy, platform and liftways | local/Exchange | aim-402383606f-side | 129,448 | 140,035 | `crops/aim-402383606f-side/row-night-exchange-drum-decks-canopy-platform-and-liftways.png` |
| Promenade: the walk from the platform to the lifts and the market | local/Promenade | aim-8d5ecef2cc-side | 11,016 | 22,433 | `crops/aim-8d5ecef2cc-side/row-promenade-the-walk-from-the-platform-to-the-lifts-and-th.png` |
| Supports: braces, piers and mounts, so that every fixed part reaches the ground | local/ | street | 6,387,880 | 1,545,010 | `crops/street/row-supports-braces-piers-and-mounts-so-that-every-fixed-par.png` |

Evidence: level 1.

## For the item far-lights: are emitting faces missing?

The lead asked (mail 211) if the check can say that emitting faces are missing where `far-lights` measured 3 to 6 times less window light than the far image (12 poses on the trunk at lon -15 and -35). The command ran on those 12 poses (`proof/far-fit-poses.json`, copied from `far-lights/artifacts/view-fit-1/view_fit.json`; `artifacts/far-fit/`, `traces/far-fit.txt`; the frames of that run were made by the tool of this proof; the first analysis counted one dark flat pixel as a hole, then the criterion became "dark and no triangle", and the analysis was run again on the same frames with `--redo-analysis`).

- At all 12 poses the three counts are equal and the batch keys are the same. The rule leaves out 0 batches that the camera sees (summed over the 12 poses: 2820 planet batches and 2263 coarse batches seen). Frustum culling changes 0 pixels. 0 pixels below the horizon have no triangle. At most 1 pixel of a frame is covered by a back face only.
- One flat-frame pixel at one pose is dark (1 in all poses); a front face covers it (no front face below the horizon: 0 in all 12 poses). It is probably a lamp polygon: at that height the far image takes the light of lamp polygons (`look.js`, `lamp.colorNode` times `1 - w`), so a lamp polygon is black there (level 3). It is not a hole. Two poses hold 1 back-face-only pixel each, above the horizon (line 3).
- So no emitting face is missing or culled at those 12 places. The gap between the drawn geometry light and the far image is not a coverage fault of this item (level 1 for the counts; the statement about lamp polygons is level 3, from `look.js`).

## Lines in files of other owners (wave rule)

- At the time of the runs: `scene.js:211`: one property `probe: { scene, camera, placed, horizon }` in the `borg` object, a read-only hook for this check (the rule "an import and one call"; named here as the rule asks).
- `scene.js:26`: `COARSE_SLOTS` 420 to 596, with the lead's answer (mail 157).
- `tests/kit_scene.test.mjs`: the streaming test now also checks the reach rule (it adds `reachOf` and `WIDE` to its imports and `reach` to the fake coarse result).
- Files of this item: `stream.js`, `form.js` (`reachOf`), `worker.js`, `tools/geometry_coverage*` (4 files of the command, and `geometry_coverage_slots.mjs`, a small script that made `traces/slots-wanted.txt` after the runs), `tests/geometry_coverage.test.mjs`, `tests/geometry_coverage_gates_test.py`, `project/geometry-coverage/` (`proof/` is tracked; `artifacts/` and `traces/` are ignored by `project/.gitignore`).

## Gates

`traces/gates-round-1.txt` (`tests/geometry_coverage_gates_test.py`, no GPU, 4 tests). The passing run is met. Each of 11 planted numbers breaks its line: a level that draws one triangle less, a page that shows another batch, a family without changed pixels, a hole in the flat frame, a pixel below the horizon with no front face, an all-black flat frame (dark pixels equal to the pixels below the horizon), a hole in the coverage frame, culling that hides pixels, a black area without verdict, a batch that the camera sees and the rule leaves out, a row without a crop. A row without selector and a selector without row break line 4. Three planted frames go through `pose_numbers` (pose `roof`, frames of run 1, the planted copy of one PNG at a time) and the verdict; the output of the test prints the numbers:

| frames | dark flat pixels | no front face | no triangle | back faces only below the horizon | line 3 |
|---|---|---|---|---|---|
| clean | 0 of 2,073,600 | 0 | 0 | 0 | met |
| all-black `flat1.png` | 2,073,600 | 0 | 0 | 0 | **broken** (dark share 1.0 over 0.0001) |
| 25 x 25 block of `cover_front.png` and `flat1.png` black (a hole that only a back face covers) | 625 | 625 | 0 | 625 | **broken** |
| 25 x 25 block of `cover_both.png` black (no triangle) | 0 | 0 | 625 | 0 | **broken** |

Level 1.

## Decisions, assumptions

- D1: the reach of the coarse form comes from the package data (not a constant). D1: 596 slots, from the counts of wanted patches.
- D2: the two rows that are no batch (carriers); aimed poses `side` and `down` for each set that no stored pose shows. Both options were built and run; each set shows in at least one of them.
- D3 (to be reassessed): the numbers 100 changed pixels and 8 of 255 are start values (TODO.md "Assumptions"). The noise floor of two identical frames is 0 pixels, so the limit is not near the noise; a stricter reviewer can raise it and run `--redo-analysis`. D3: the black bar is luminance 12 (`docs/synth-borg.md`). D3: boxes by position only are one ninth of the frame. D3: 2 pixels of erosion at the horizon edge. D3: the roof pose differs from the first look's roof pose, so its areas are tested at other content.
- Assumption: the page's frustum culling off equals "the triangles that the streaming rule selects" (the page draws every batch it shows). The line 1 count checks the draw ranges and the renderer's own count, not rasterised pixels; the pixel claims are in lines 2 and 3.

## Warnings

- The unit tests of the scene (`traces/unit.txt` of round 0 and `traces/unit-round-1.txt`, 50 tests): 46 pass, 4 fail. The 4 are in `shaping` for the new control rows `/vj/stars`, `/vj/fog` and `/vj/haze` (item `atmosphere`, rows in `osc/contract.json`, no mapping in `shaping.js` yet). They are not caused by this item. The streaming test and the new reach test pass.
- Frames of the look pass have the scene's own exposure 0.02. A frame made at another exposure gives other changed-pixel numbers for families (line 2); the counts, the holes and the oracle do not depend on it.
- The JavaScript heap numbers are one sample each.
- The aimed poses are chosen by a rule (nearest batch to Night Exchange; a fine patch beyond 6.5 km). They are not stored poses of the show.
- The GPU lock has no queue. The runs waited for it for a long time (the lead ordered turns, mail 225); the page passes themselves take about 4 minutes of each run, the rest of the seconds above is the analysis on the CPU.

## After round 1

`review-1.md` accepted the item and named four findings in my files. Each cause is removed. No new GPU job ran (the lead's order, mail 255): the frames of the two runs are the same files, and the numbers were made again from them with `--redo-analysis` (`traces/run-1-redo.txt`, `traces/run-2-redo.txt`, `traces/far-fit-redo.txt`, `traces/slots-420-redo.txt`; exit 0, all lines met).

1. **The gate could not fail on a black flat frame or a one-sided back-face hole.** Cause: `flat1_holes` counted dark flat pixels that `cover_both.png` (both faces) did not cover, so it was never over `cover_holes`. Now `flat1_holes` counts dark flat pixels that `cover_front.png` does not cover; two fields are new (`front_holes`: pixels below the horizon with no front face; `back_only_below_horizon_px`); `verdicts()` calls `flat_frames_ok`, which fails on any hole of these kinds and on more dark flat pixels than 1 in 10,000 of the pixels below the horizon (`DARK_SHARE`; the stored poses have 0, the worst far-lights pose has 1 in 356,092). Evidence: the planted frames in "Gates" above (level 1, `traces/gates-round-1.txt`).
2. **Line 3 left out the back-face-only pixels.** Now named in line 3: 5,852 pixels at `aim-3b3f750921-side` and 1 pixel at each of two far-lights poses, all above the horizon.
3. **Three row crops showed a blank wall, the crop docstring was stale.** `pick_crop` takes a stored pose first and drops an aimed pose where the carriers cover 90 % of the frame. The rows "Upper city surface", "Roof compounds" and "Supports" now take the stored poses roof, high and street. The docstring of `crop()` names the scene's own exposure. The motorway crop stays dim (1,348 changed pixels at exposure 0.02): it is the only pose that shows that row.
4. **State and test hygiene.** The State line names both `git HEAD` values. `tests/kit_scene.test.mjs` passes `coarseSlots: 596` to the stream and asserts at most 596 coarse patches (the review named line 121; the line is 165 in the file now). Every `open()` of the tool is a `with` block now (`read_json`, `write_json`).

Evidence that nothing else moved:

- The numbers of round 1 are the same after the new analysis, except the hole fields that the change defines or adds: `cmp` of `.poses` (without `memory`, `eye` and the four hole fields) of `geometry_coverage.round-1.json` and `geometry_coverage.json`, equal for run 1 and run 2.
- Run 1 and run 2 give the same numbers again: sha256 `51cf970725bb` for both (`traces/run-compare-round-1.txt`, the command of "Output of two runs", with `.frames_made_with` removed too).
- The unit tests: 50 tests, 46 pass, 4 fail, the same 4 (`/vj/stars`, `/vj/fog`, `/vj/haze`, item `atmosphere`).
