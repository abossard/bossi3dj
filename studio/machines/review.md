# Planet-scale machines

The competition has two rounds. Each artist submits a moving study, sees the other mechanisms and gets one chance to improve the work. The lead is the first scene to audition. The VJ chooses what to keep.

## Review together

Run `make studio`. Open the [gallery](http://127.0.0.1:8770/machines/). Each round has a **Wide** and a **Close** view. The three machines receive the same 12 seconds of controls.

- **Compare rounds** puts two versions of one machine on the same clock. **Compare** starts with two different machines. Change either selection above the pictures.
- Select **Build**, **Drop** or **Release** below the playhead to jump to that event. **Copy view** saves the two selections, camera and time in a link.
- Star a cut and sort by **My picks** to bring it to the front. Picks stay in this browser.
- In **Live test**, move **Build** up and press **Drop**. The machine reacts to your timing. **End live test** returns to the recording.
- For the combined picture, watch the [featured Magic mix](http://127.0.0.1:8770/machines/?entry=tide&with=inertia%2F2&mix=1). The recording uses a synthetic input. It has its own timing.

## Results

[2] These are visual judgments of the rendered frames. Each category has a maximum of four points.

| Machine | First sketch | Rematch | What to watch |
|---|---:|---:|---|
| [Dawn Carrier](http://127.0.0.1:8770/machines/?entry=dawn&round=2&view=close&with=dawn%2F1&t=6.55) | 15 | 19 | The foot plants before the chassis folds. The sun reopens and the cloud front runs past both legs. |
| [Inertia Keeper](http://127.0.0.1:8770/machines/?entry=inertia&round=2&view=close&with=inertia%2F1&t=6.55) | 11 | 16 | The feet stay on the rail as the ring pulls free. The raised hand clears the visor. |
| [The Sea Lock](http://127.0.0.1:8770/machines/?entry=tide&round=2&view=wide&with=tide%2F1&t=8.5) | 14 | 16 | The water rises between the grips after the elbows settle. The high point follows the drop by about two seconds. |

[2] At 60% The Sea Lock and 40% Inertia Keeper, the green sphere sits between the copper arms and the water rises beneath it. The visors overlap at rest. Dawn Carrier has the clearest solo release. Its sun can cover a second machine's face.

## Live use and checks

- [3] The browser can run the three scenes from this checkout. If a matching Three Show build is present, the browser uses its scene kit. Otherwise it loads the same scene source with the bundled Three.js preview renderer. Native show preparation still needs the Tauri host, kit, OSC contract and Magic generator.
- [3] The rematches use the existing control rows. Camera 0 is the wide view. Camera 1 is the close view. The gallery test has no connection to the show ports. With the full host, two selected scenes use the existing `PLANET_OUT` and `COLOSSUS_OUT` slots. Their order matches A and B in the gallery.
- [2] With Playwright for Node, Chrome and ImageMagick installed, `node tools/studio_check.mjs review --machines` plays all 12 recordings, checks the shared clock and exercises the handoff when available. The GPU check runs with `python3 tools/gpu_lock.py run --owner review -- node tools/studio_check.mjs live --live-machines`.
- [3] With the kit installed, run `python3 tools/gpu_lock.py run --owner review -- node tools/machine_studies.mjs worldwalker review film` to capture the current two cameras. The other scene names are `orbital_machine` and `tidal_engine`. Captures and frame checks go under `studio/local/machines/`.
- [3] The browser dependency is built from Three.js 0.187.0 with esbuild 0.25.12. Run `node tools/machine_vendor.mjs` with those packages installed to rebuild it. See the [Three.js licence](three.LICENSE).

## Fixed review criteria

Use the same 12 seconds for every entry. Start at rest. Increase build at 2 seconds, release the load at 6 seconds and let the system recover. Check the full view and the closer view. Keep the frames free of captions and controls. Score each criterion from 0 to 4. Zero means absent, 1 means weak, 2 means readable with effort, 3 means clear and 4 means unmistakable at a glance. Rank by the sum. Break ties with Weight, then Scale.

| Criterion | Observable evidence |
|---|---|
| Robot | The head, joints and working limbs form one readable machine. Its silhouette is distinct at 480 px. |
| Scale | A curved horizon, weather, shadows or smaller familiar objects establish a planet-sized subject. The size remains credible on the closer camera. |
| Weight | Support, acceleration, contact and delayed response explain where force goes. A consequence outlasts the action. |
| Drop | The build stores visible energy. The drop changes the pose or the surrounding world. The machine recovers without a hard reset. |
| Mix | The focal point survives a small frame. Light and dark leave room for a second layer. No accidental blanking, clipping or camera obstruction hides the action. |

Report the five scores, the strongest visible moment with time, the largest weakness and one change that could beat the current leader. Describe what the pictures show. A still cannot prove smooth motion. Use timed samples for movement and check the frame statistics for black or repeated frames.

## Review surface

- **Choice**. The selected machine, round and camera are clear. Earlier studies stay available. Provisional rank and VJ preference are distinct.
- **Comparison**. The two pictures use the same instant. Each has a name. The performer can identify the cause and result of the drop.
- **Fit**. No clipped labels, occluded pictures or hidden primary controls at laptop or phone width.
