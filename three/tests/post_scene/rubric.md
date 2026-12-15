# Frozen Review Rubric: Kit Post Chain (`three/tests/post_scene/sheet.png`)

Frozen before running `node three/tests/kit_post_check.mjs`. Score each criterion 1 to 5 and flag concrete visual defects by tile label.

Contact sheet layout: 6 columns by 4 rows of 480x270 tiles (24 tiles total, 4x nearest-neighbor magnified crops from 1920x1080 renders).

1. **Row 1 (AA edges: `AA None`, `AA MSAA4`, `AA FXAA`, `AA MSAA4+FXAA`, `AA SMAA`, `AA TRAA`):**
   - Pass bar: chosen production AA smooths shallow-angle thin bright HDR lines and diagonal high-contrast silhouettes without broken gaps, stair-step aliasing, or heavy line thickening/blur.
   - Defect signals: stair-stepping jaggies, dashed or disappearing sub-pixel line segments, dark haloing, or excessive softening.

2. **Row 2 (Upscalers: `Scale 1.0 Ref`, `Bilinear 0.75`, `FSR1 0.75`, `TAAU 0.75`, `Bilinear 0.5`, `FSR1 0.5`):**
   - Pass bar: chosen upscaler preserves clean geometric edges and thin HDR structure at 0.75 and 0.5 without ringing halos, pixel-block stair-steps, or oversharpened contrast inversion around bright lines on black.
   - Defect signals: bright/dark ringing fringes (RCAS halos), checkerboard artifacts, heavy blur at 0.75, or temporal ghosting in TAAU.

3. **Row 3 (Bloom PSF and resilience: `Jimenez 1000`, `Jimenez 65504`, `Jimenez NaN/Inf/-1`, `BloomNode 65504`, `Stars Jimenez`, `Stars BloomNode`):**
   - Pass bar: `Jimenez 1000` and `Jimenez 65504` show smooth, circular, monotonically decaying halos with bounded energy (not blown white); `Jimenez NaN/Inf/-1` is completely clean black with zero NaN blocks or hot pixels; `Stars Jimenez` avoids blocky squares and extreme firefly flash relative to `Stars BloomNode`.
   - Defect signals: rectangular/cross-shaped bloom lobes, blown-out whitewash on 65504, black/magenta NaN tiles, or harsh cutoff halos.

4. **Row 4 (Dark ramp 8x boosted, hard cut `t+1`, non-velocity motion: `Dark No-Dither 8x`, `Dark Dither 8x`, `Cut t+1 Prod`, `Cut t+1 StockTRAA`, `NoVel Motion Prod`, `NoVel Motion TRAA`):**
   - Pass bar: `Dark Dither 8x` breaks up the visible vertical quantization bands seen in `Dark No-Dither 8x` while keeping the leftmost pure-black strip strictly solid black (zero speckled dots in black); `Cut t+1 Prod` has zero ghost of the previous camera frame (unlike `Cut t+1 StockTRAA`); `NoVel Motion Prod` has crisp moving edges with zero trailing smear (unlike `NoVel Motion TRAA`).
   - Defect signals: dither speckles inside the pure-black strip, visible banding in `Dark Dither 8x`, faint ghost silhouettes after a camera cut, or smeared trails behind raymarched or vertex-displaced motion.
