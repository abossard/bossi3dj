# Lantern Run world proof

The stage is drawn on a fixed 320 × 180 raster. At the neutral lens the courier stands at (104, 38). Its foot rises 32 source pixels on a full leap. Lanterns cross (104, 74) once per five units of travel. The imported atlas supplies the actors, small lights and White Usher. The world shader draws the architecture, geography, track, sky and working mechanisms.

| Tableau | Upright set | Opposite set |
|---|---|---|
| Lantern Fair | The paper carousel gives way to a tethered balloon and wooden shooting gallery. | An almost stationary wheel overlooks shuttered stalls. |
| Briar Causeway | Rose briars form a high arch, then open onto a fallen bole with a copper seed moon. | Pale ossuary posts and small hanging bells cut a different skyline. |
| Puppet Mill | Kiln windows, drive wheels and a moving hoist work above the courier. | A grated sluice and its wheel pass below a striated low sun. |
| Shadow Parade | Standard-bearers flank a large articulated ibis with a dipping bill and folding paper wing. | One seated ivory glove occupies the curtained booth. The next two stage wings carry empty ropes. |

**Four storybook stages.jpg** gives the same clock and audio settings to each row. Its four columns show the two endpoints at normal and wide framing. All sixteen tiles are nearest-neighbor presentations of the original raster at 480 pixels wide.

**Parallax planes.jpg** isolates original shader functions and measures horizontal displacement over a single travel unit. The skyline moves 10 pixels, the frozen wheel 19, the road 29 and the front rail 32. **Rail crossing.jpg** shows the foreground finial passing in front of 38 pixels of the courier’s lower leg at travel 6.375. The golden pixels in the lower row mark the measured intersection.

The widest lens covers 567 logical world pixels, compared with 320 at neutral. A 640 × 360 native render is an exact twofold replication of the 320 × 180 render. The authored route returns after 480 travel units. The native renders at 0 and 480 are identical. A 0.02-unit step into the wrap changed the mean RGB channel by 6.54 on a 0–255 scale. Matching steps into 5, 10 and 15 changed it by 5.93, 5.56 and 5.44. In each of these steps the grid-snapped scenery planes advance together by one pixel. The pickup fades out of its lane before it reappears at the entrance.

The independent visual review found the courier can lose local contrast against one fair sign and a dark curtain. In Puppet Mill’s second set, the grated gate and wheel read more strongly than the water beneath them.

Reproduce the sheets and numerical checks from the project root with the existing Apple OpenGL harness.

```shell
.venv/bin/python magic/showcase/edition6/review/world/review.py
```

`World checks.json` contains the native raster, camera, loop and overlap measurements. Frozen shader SHA-256 is `2e7ec98ae9a0b013d8d2d3af065393ff15bbf3fe4903e133c1af5a237425fd31`.
