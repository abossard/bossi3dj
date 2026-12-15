# SYNTH-BORG in Three.js: first look rubric

Frozen on 2026-12-15 before the first look at the frames of the development page. It is not the bar of an item. Frames are full size (1920 x 1080), one for each camera height: `orbit`, `high`, `roof`, `street`. The target look is a dense night city in the manner of Coruscant at night and of the Blade Runner city: layered, dark, with many coloured lights.

Judge each frame by each line. Answer `pass`, `fail` or `not in view`, and for each `fail` name the place in the frame (for example "lower left quarter") and what is there.

| Line | Question |
|---|---|
| whole | Is the scene whole: no hole, no missing block, no black or sky-coloured gap, no floating or dropped part, no surface that ends in the air? |
| city | Does the frame read as a city at night from this height (buildings, streets, lights), and not as noise, flat colour or an abstract pattern? |
| lights | Do the lights vary in size, colour and spacing as in a real city? A `fail` is a uniform grid of equal dots, one colour only, or large clipped white areas. |
| repetition | Is the frame free of a visibly repeated module or a tiled texture? |
| depth | Do near and far parts separate (haze, light falloff, scale)? At `orbit`: does the Planet read as a sphere with a clean limb? |
| detail | Do the surfaces near the camera hold detail at full size? A `fail` is a blurred blob, a flat untextured face that fills a large part of the frame, stair-step edges or a moire pattern. |
| mood | How near is the frame to the target look? Give 1 (far) to 5 (near) and one sentence. |

Then give each frame one overall score from 1 to 5:

- 1: broken (black, holes, not a city).
- 2: a city, but a clear technical fault or a look of a test scene.
- 3: usable as a background, with faults that a viewer sees.
- 4: good, with small faults.
- 5: ready for a show.

List the three worst faults of each frame, the worst first.
