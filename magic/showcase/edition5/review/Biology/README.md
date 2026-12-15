# Reef Engine and Spore Fleet

The old-and-new sheets compare Edition IV with Edition V. Both editions receive the same audio values, clock and camera centers. Each row shows A and B at neutral Zoom 0.50, followed by A and B at Zoom 0.18. Every tile is a 480 × 270 Apple OpenGL render.

| Scene | A | B | Physical cue to watch |
|---|---|---|---|
| Reef Engine | Sun Shelf | Withdrawal | A diver rotates its torch past a school of wrasse. On the same rocky ledge, a succession of feather crowns closes into one attached mat. |
| Spore Fleet | High Wind | Dehiscence | Winged seeds bank and turn edge-on in a valley wind. One wet samara unfolds in its case, separates from the lip and rides the air. |

The movement sheets hold the sound controls and advance the transport. In Spore B, follow the brown nut at travel 3, 8, 11 and 15. The last frame has a dark gap between the nut and the pointed shell. In Reef B, compare the central and right fans at travel 12, 14.5 and 17. The rock beneath the fans keeps the same contact line.

The lens sheets show neutral framing, a wide view, and a full-wide view panned to the limits and rolled 61 degrees. The camera scales and shifts the whole source field uniformly. When a pan or rotation exhausts the available photograph, its position or footprint is limited. The visible border consequently contains real image detail.

## Art and construction

The four original image assets were generated for this project with OpenAI ImageGen on 21 November 2026. The files live beside their authored ISFs in `magic/showcase/edition5/shaders/`.

| Source | Image brief and use |
|---|---|
| ReefShelf.png | Wide natural-history view of a tropical reef with clear blue water, a hooked basalt outcrop and a bare shelf in the right half. Shared daylight and midnight environment. |
| ReefColony.png | Side-on, transparent portrait of a single encrusting colony of distinct ivory feather-duster worms and a dark rubble mat. Live shader deformation compresses the exposed crowns toward their basal necks with staggered delays. The lower mat stays attached. |
| SporeValley.png | Glacial valley with a river winding between shallow golden slopes and distant broken ridges. The upper field leaves room for procedural seeds to cross layers of mountain haze. |
| SporeCapsule.png | Macro view of an opened, wet brown seed case in shaded moss. The resting seed position follows the original split lip at bottom-up UV (0.408, 0.475). The detached seed, membrane ribs, droplet and path are drawn by the shader. |

The reef swimmer, fins, torch, volumetric-looking cone, bubbles, fish and caustics are procedural. The spore migration includes ninety-four indexed flight lanes with changing wind, depth order, trip identity, shape and wing pitch. The near valley seed has an authored route into clear sky. Both families retain the same thirteen Magic inputs as their Edition IV counterparts. Their clocks advance the movement and a held clock yields identical pixels.

These scenes use 2.5D plate photography and angular camera framing. Major rocks, ridges, the capsule and the underlying moss have baked relief and lighting. The valley and shelf have a finite field of view. The diver is a shaded silhouette and the torch integrates an analytic cone. The reef fan image contains overlapping crowns. During deep, staggered contractions a narrow straight slice can appear at the central or far-right crown. The two endpoint compositions and their wide views passed independent visual review at 480 pixels.

## Reproduce

Run from the repository root with the existing Python environment, Apple OpenGL and glslangValidator.

```shell
.venv/bin/python magic/showcase/edition5/review/Biology/compare.py
```

The command runs strict GLSL validation on both editions, compiles temporary optics using the production lens compiler and renders the three sheets per family. It also writes `measurements.json`. The measurements include fixed-clock repeat equality, movement at half a travel unit, low/high audio response, six actual GPU coordinate readbacks per scene, and a numerical camera envelope across three aspect ratios. The sound stimuli are the same deterministic control values throughout each comparison.
