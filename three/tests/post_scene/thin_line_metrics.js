// Pure line-aligned (s, d) profile metrics for thin lines and high-contrast edges.
// Zero DOM or GPU dependencies so both probe.js (browser) and node --test can run it directly.

export function srgbToLinearChannel(v) {
  return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
}

export function sampleBilinearRGB(rgba, width, height, x, y, out) {
  // Framebuffer coordinate (x, y) has pixel (ix, iy) centered at (ix + 0.5, iy + 0.5).
  const cx = Math.max(0, Math.min(width - 1.0001, x - 0.5));
  const cy = Math.max(0, Math.min(height - 1.0001, y - 0.5));
  const x0 = Math.floor(cx);
  const y0 = Math.floor(cy);
  const x1 = Math.min(width - 1, x0 + 1);
  const y1 = Math.min(height - 1, y0 + 1);
  const fx = cx - x0;
  const fy = cy - y0;

  const i00 = (y0 * width + x0) * 4;
  const i10 = (y0 * width + x1) * 4;
  const i01 = (y1 * width + x0) * 4;
  const i11 = (y1 * width + x1) * 4;

  const w00 = (1 - fx) * (1 - fy);
  const w10 = fx * (1 - fy);
  const w01 = (1 - fx) * fy;
  const w11 = fx * fy;

  out[0] = (rgba[i00] * w00 + rgba[i10] * w10 + rgba[i01] * w01 + rgba[i11] * w11) / 255;
  out[1] = (rgba[i00 + 1] * w00 + rgba[i10 + 1] * w10 + rgba[i01 + 1] * w01 + rgba[i11 + 1] * w11) / 255;
  out[2] = (rgba[i00 + 2] * w00 + rgba[i10 + 2] * w10 + rgba[i01 + 2] * w01 + rgba[i11 + 2] * w11) / 255;
}

export function lumaSrgb(r, g, b) {
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function lumaLinear(r, g, b) {
  return (
    0.2126 * srgbToLinearChannel(r) +
    0.7152 * srgbToLinearChannel(g) +
    0.0722 * srgbToLinearChannel(b)
  );
}

// Compute Full Width at Half Maximum (in px) from a 1D cross-line profile sampled at step normalStep.
function computeProfileFWHM(profile, peak, normalStep) {
  if (peak < 0.05) return null;
  const half = peak * 0.5;
  let peakIdx = 0;
  for (let i = 1; i < profile.length; i++) {
    if (profile[i] > profile[peakIdx]) peakIdx = i;
  }

  let leftPos = 0;
  let foundLeft = false;
  for (let i = peakIdx; i > 0; i--) {
    if (profile[i] >= half && profile[i - 1] < half) {
      const denom = Math.max(1e-6, profile[i] - profile[i - 1]);
      leftPos = (i - 1) + (half - profile[i - 1]) / denom;
      foundLeft = true;
      break;
    }
  }
  if (!foundLeft) leftPos = 0;

  let rightPos = profile.length - 1;
  let foundRight = false;
  for (let i = peakIdx; i < profile.length - 1; i++) {
    if (profile[i] >= half && profile[i + 1] < half) {
      const denom = Math.max(1e-6, profile[i] - profile[i + 1]);
      rightPos = i + (profile[i] - half) / denom;
      foundRight = true;
      break;
    }
  }
  if (!foundRight) rightPos = profile.length - 1;

  return Math.max(0, (rightPos - leftPos) * normalStep);
}

// Measure one rendered frame along a thin line in line-aligned (s, d) coordinates.
// lineSpec:
//   cx, cy: line center in framebuffer pixel coordinates (origin top-left, +y down)
//   tx, ty: unit tangent vector along the line in framebuffer pixel coordinates
//   nx, ny: unit normal vector perpendicular to the line in framebuffer pixel coordinates
//   halfLengthPx: half-length of sampled segment along s (default 80 -> 161 slices)
//   halfNormalPx: cross-line sampling radius along d (default 4.0 px)
//   normalStepPx: cross-line step (default 0.25 px)
//   sliceStepPx: along-line step (default 1.0 px)
//   gapFloor: peak visibility threshold below which a slice counts as a gap (default 0.35 * ssaaRef.meanPeak)
export function measureThinLineFrame(rgba, width, height, lineSpec, gapFloor = 0.30) {
  const {
    cx,
    cy,
    tx,
    ty,
    nx,
    ny,
    halfLengthPx = 80,
    halfNormalPx = 4.0,
    normalStepPx = 0.25,
    sliceStepPx = 1.0,
  } = lineSpec;

  const numSlices = Math.floor((2 * halfLengthPx) / sliceStepPx) + 1;
  const numNormal = Math.floor((2 * halfNormalPx) / normalStepPx) + 1;
  const profile = new Float64Array(numNormal);
  const rgb = [0, 0, 0];

  let sumIntSrgb = 0;
  let sumIntLin = 0;
  let sumPeak = 0;
  let minPeak = Infinity;
  let maxPeak = 0;
  let sumFwhm = 0;
  let fwhmCount = 0;
  let gapSlices = 0;
  let curGapRun = 0;
  let maxGapRun = 0;
  let sumCentroidD = 0;
  let sumCentroidD2 = 0;
  let centroidWeight = 0;
  let maxOuterHalo = 0;

  for (let si = 0; si < numSlices; si++) {
    const s = -halfLengthPx + si * sliceStepPx;
    const sx = cx + s * tx;
    const sy = cy + s * ty;

    let intSrgb = 0;
    let intLin = 0;
    let peak = 0;
    let dWeighted = 0;

    for (let di = 0; di < numNormal; di++) {
      const d = -halfNormalPx + di * normalStepPx;
      sampleBilinearRGB(rgba, width, height, sx + d * nx, sy + d * ny, rgb);
      const ys = lumaSrgb(rgb[0], rgb[1], rgb[2]);
      const yl = lumaLinear(rgb[0], rgb[1], rgb[2]);
      profile[di] = ys;
      intSrgb += ys * normalStepPx;
      intLin += yl * normalStepPx;
      dWeighted += d * ys * normalStepPx;
      if (ys > peak) peak = ys;
      if (Math.abs(d) >= 2.75 && ys > maxOuterHalo) maxOuterHalo = ys;
    }

    sumIntSrgb += intSrgb;
    sumIntLin += intLin;
    sumPeak += peak;
    if (peak < minPeak) minPeak = peak;
    if (peak > maxPeak) maxPeak = peak;
    if (intSrgb > 1e-4) {
      const cd = dWeighted / intSrgb;
      sumCentroidD += cd;
      sumCentroidD2 += cd * cd;
      centroidWeight += 1;
    }

    const fwhm = computeProfileFWHM(profile, peak, normalStepPx);
    if (fwhm !== null) {
      sumFwhm += fwhm;
      fwhmCount += 1;
    }

    if (peak < gapFloor) {
      gapSlices += 1;
      curGapRun += 1;
      if (curGapRun > maxGapRun) maxGapRun = curGapRun;
    } else {
      curGapRun = 0;
    }
  }

  const meanCentroidD = centroidWeight > 0 ? sumCentroidD / centroidWeight : 0;
  const centroidVar = centroidWeight > 0 ? Math.max(0, sumCentroidD2 / centroidWeight - meanCentroidD * meanCentroidD) : 0;

  return {
    slices: numSlices,
    meanIntSrgb: sumIntSrgb / numSlices,
    meanIntLin: sumIntLin / numSlices,
    meanPeak: sumPeak / numSlices,
    minPeak: Number.isFinite(minPeak) ? minPeak : 0,
    maxPeak,
    meanFwhm: fwhmCount > 0 ? sumFwhm / fwhmCount : 0,
    gapSlices,
    gapSliceFraction: gapSlices / numSlices,
    longestGapPx: maxGapRun * sliceStepPx,
    meanCentroidD,
    centroidRmsPx: Math.sqrt(centroidVar),
    maxOuterHalo,
  };
}

// Aggregate a full 1 px normal phase sweep (e.g. 16 frames at 1/16 px step) against an SSAA ground truth.
export function summarizePhaseSweep(frameMetrics, ssaaRef) {
  const n = frameMetrics.length;
  const energies = frameMetrics.map((m) => m.meanIntSrgb);
  const meanEnergy = energies.reduce((a, b) => a + b, 0) / n;
  const varEnergy = energies.reduce((a, b) => a + (b - meanEnergy) ** 2, 0) / n;
  const stdEnergy = Math.sqrt(varEnergy);
  const coverageCV = stdEnergy / Math.max(1e-6, meanEnergy);

  const meanIntLin = frameMetrics.reduce((a, m) => a + m.meanIntLin, 0) / n;
  const meanPeak = frameMetrics.reduce((a, m) => a + m.meanPeak, 0) / n;
  const minSlicePeak = Math.min(...frameMetrics.map((m) => m.minPeak));
  const meanFwhm = frameMetrics.reduce((a, m) => a + m.meanFwhm, 0) / n;
  const worstLongestGapPx = Math.max(...frameMetrics.map((m) => m.longestGapPx));
  const maxPerFrameDropout = Math.max(...frameMetrics.map((m) => m.gapSliceFraction));
  const maxOuterHalo = Math.max(...frameMetrics.map((m) => m.maxOuterHalo));

  const energyRatio = ssaaRef ? meanEnergy / Math.max(1e-6, ssaaRef.meanIntSrgb) : 1.0;
  const linEnergyRatio = ssaaRef ? meanIntLin / Math.max(1e-6, ssaaRef.meanIntLin) : 1.0;
  const minFrameEnergyRatio = ssaaRef ? Math.min(...energies) / Math.max(1e-6, ssaaRef.meanIntSrgb) : 1.0;
  const maxFrameEnergyRatio = ssaaRef ? Math.max(...energies) / Math.max(1e-6, ssaaRef.meanIntSrgb) : 1.0;
  const fwhmRatio = ssaaRef ? meanFwhm / Math.max(1e-6, ssaaRef.meanFwhm) : 1.0;

  return {
    frames: n,
    meanIntSrgb: Number(meanEnergy.toFixed(4)),
    meanIntLin: Number(meanIntLin.toFixed(4)),
    energyRatio: Number(energyRatio.toFixed(4)),
    linEnergyRatio: Number(linEnergyRatio.toFixed(4)),
    minFrameEnergyRatio: Number(minFrameEnergyRatio.toFixed(4)),
    maxFrameEnergyRatio: Number(maxFrameEnergyRatio.toFixed(4)),
    meanPeak: Number(meanPeak.toFixed(4)),
    minSlicePeak: Number(minSlicePeak.toFixed(4)),
    meanFwhm: Number(meanFwhm.toFixed(4)),
    fwhmRatio: Number(fwhmRatio.toFixed(4)),
    longestGapPx: Number(worstLongestGapPx.toFixed(2)),
    maxPerFrameDropout: Number(maxPerFrameDropout.toFixed(4)),
    coverageCV: Number(coverageCV.toFixed(4)),
    centroidRmsPx: Number((frameMetrics.reduce((a, m) => a + m.centroidRmsPx, 0) / n).toFixed(4)),
    maxOuterHalo: Number(maxOuterHalo.toFixed(4)),
    meanCentroidD: Number((frameMetrics.reduce((a, m) => a + m.meanCentroidD, 0) / n).toFixed(3)),
  };
}

// Measure edgeBlade's normal profile for chroma excess (orange fringe) and ringing overshoot/undershoot.
// edgeSpec:
//   cx, cy: point on the diagonal edge in framebuffer pixels
//   tx, ty: unit tangent along the edge
//   nx, ny: unit normal pointing FROM black void (d < 0) INTO solid edgeBlade interior (d > 0)
export function measureEdgeChromaAndRinging(rgba, width, height, edgeSpec, ssaaEdgeRef = null) {
  const {
    cx,
    cy,
    tx,
    ty,
    nx,
    ny,
    halfLengthPx = 45,
    halfNormalPx = 6.0,
    normalStepPx = 0.25,
    sliceStepPx = 1.0,
  } = edgeSpec;

  const numSlices = Math.floor((2 * halfLengthPx) / sliceStepPx) + 1;
  const numNormal = Math.floor((2 * halfNormalPx) / normalStepPx) + 1;
  const rgb = [0, 0, 0];

  // Estimate solid interior RGB from d in [4.0, 5.5] across slices (or use ssaaEdgeRef interior).
  let intR = 0, intG = 0, intB = 0, intCnt = 0;
  for (let si = 0; si < numSlices; si++) {
    const s = -halfLengthPx + si * sliceStepPx;
    const sx = cx + s * tx;
    const sy = cy + s * ty;
    for (let d = 4.0; d <= 5.5; d += 0.5) {
      sampleBilinearRGB(rgba, width, height, sx + d * nx, sy + d * ny, rgb);
      intR += rgb[0];
      intG += rgb[1];
      intB += rgb[2];
      intCnt += 1;
    }
  }
  const interiorR = ssaaEdgeRef ? ssaaEdgeRef.interiorRGB[0] : intR / intCnt;
  const interiorG = ssaaEdgeRef ? ssaaEdgeRef.interiorRGB[1] : intG / intCnt;
  const interiorB = ssaaEdgeRef ? ssaaEdgeRef.interiorRGB[2] : intB / intCnt;
  const interiorChroma = Math.max(interiorR, interiorG, interiorB) - Math.min(interiorR, interiorG, interiorB);
  const interiorY = lumaSrgb(interiorR, interiorG, interiorB);
  const interiorMaxCh = Math.max(interiorR, interiorG, interiorB);

  let sumChromaExcessInt = 0;
  let peakChromaExcess = 0;
  let peakBrightOvershoot = 0;
  let peakInteriorDip = 0;
  let peakOuterHalo = 0;
  let sumTransitionWidth = 0;
  let sumD50 = 0;
  let sumD50Sq = 0;
  let d50Count = 0;

  for (let si = 0; si < numSlices; si++) {
    const s = -halfLengthPx + si * sliceStepPx;
    const sx = cx + s * tx;
    const sy = cy + s * ty;

    let sliceChromaExcessInt = 0;
    let d10 = null;
    let d50 = null;
    let d90 = null;
    let prevY = 0;
    let prevD = -halfNormalPx;
    const y10 = interiorY * 0.1;
    const y50 = interiorY * 0.5;
    const y90 = interiorY * 0.9;

    for (let di = 0; di < numNormal; di++) {
      const d = -halfNormalPx + di * normalStepPx;
      sampleBilinearRGB(rgba, width, height, sx + d * nx, sy + d * ny, rgb);
      const r = rgb[0], g = rgb[1], b = rgb[2];
      const y = lumaSrgb(r, g, b);
      const chroma = Math.max(r, g, b) - Math.min(r, g, b);

      // Chroma excess above the solid interior's own chroma (catches linear-HDR AgX orange fringe).
      const excess = Math.max(0, chroma - interiorChroma);
      sliceChromaExcessInt += excess * normalStepPx;
      if (excess > peakChromaExcess) peakChromaExcess = excess;

      // Bright ringing overshoot above solid interior max channel.
      const maxCh = Math.max(r, g, b);
      const over = Math.max(0, maxCh - interiorMaxCh);
      if (over > peakBrightOvershoot) peakBrightOvershoot = over;

      // Dark ringing moat inside the solid interior (d in [2.0, 5.0]) or dark undershoot.
      if (d >= 2.0 && d <= 5.0) {
        const dip = Math.max(0, interiorY - y);
        if (dip > peakInteriorDip) peakInteriorDip = dip;
      }

      // Outer halo / ringing lobe leaking far into black void (d in [-5.5, -2.5]).
      if (d >= -5.5 && d <= -2.5 && y > peakOuterHalo) {
        peakOuterHalo = y;
      }

      if (d10 === null && y >= y10) d10 = d;
      if (d50 === null && di > 0 && prevY < y50 && y >= y50) {
        const t = (y50 - prevY) / Math.max(1e-6, y - prevY);
        d50 = prevD + t * (d - prevD);
      }
      if (d90 === null && y >= y90) d90 = d;
      prevY = y;
      prevD = d;
    }

    sumChromaExcessInt += sliceChromaExcessInt;
    if (d10 !== null && d90 !== null) {
      sumTransitionWidth += Math.max(0, d90 - d10);
    }
    if (d50 !== null) {
      sumD50 += d50;
      sumD50Sq += d50 * d50;
      d50Count += 1;
    }
  }

  const chromaExcessIntegral = sumChromaExcessInt / numSlices;
  const edgeWidth10_90 = sumTransitionWidth / numSlices;
  const meanD50 = d50Count > 0 ? sumD50 / d50Count : 0;
  const edgeRoughnessPx = d50Count > 0 ? Math.sqrt(Math.max(0, sumD50Sq / d50Count - meanD50 * meanD50)) : 0;
  const chromaExcessDeltaVsSsaa = ssaaEdgeRef
    ? chromaExcessIntegral - ssaaEdgeRef.chromaExcessIntegral
    : 0;
  const chromaExcessRatioVsSsaa = ssaaEdgeRef
    ? chromaExcessIntegral / Math.max(1e-4, ssaaEdgeRef.chromaExcessIntegral)
    : 1.0;

  return {
    interiorRGB: [
      Number(interiorR.toFixed(4)),
      Number(interiorG.toFixed(4)),
      Number(interiorB.toFixed(4)),
    ],
    interiorChroma: Number(interiorChroma.toFixed(4)),
    interiorY: Number(interiorY.toFixed(4)),
    chromaExcessIntegral: Number(chromaExcessIntegral.toFixed(4)),
    chromaExcessDeltaVsSsaa: Number(chromaExcessDeltaVsSsaa.toFixed(4)),
    chromaExcessRatioVsSsaa: Number(chromaExcessRatioVsSsaa.toFixed(3)),
    peakChromaExcess: Number(peakChromaExcess.toFixed(4)),
    brightOvershoot: Number(peakBrightOvershoot.toFixed(4)),
    interiorRingingDip: Number(peakInteriorDip.toFixed(4)),
    outerHalo: Number(peakOuterHalo.toFixed(4)),
    edgeWidth10_90: Number(edgeWidth10_90.toFixed(3)),
    edgeRoughnessPx: Number(edgeRoughnessPx.toFixed(4)),
    meanD50: Number(meanD50.toFixed(3)),
  };
}

// Synthetic red-control helpers: apply controlled wide Gaussian blur or ringing halo to an RGBA buffer
// so kit_post_check.mjs can mechanically prove that our metrics fail blurred and ringed outputs red.
export function applySyntheticBlurRGBA(src, width, height, radiusPx = 3) {
  const dst = new Uint8ClampedArray(src.length);
  const sigma = Math.max(0.5, radiusPx * 0.65);
  const weights = [];
  let wSum = 0;
  for (let k = -radiusPx; k <= radiusPx; k++) {
    const w = Math.exp(-(k * k) / (2 * sigma * sigma));
    weights.push(w);
    wSum += w;
  }
  for (let i = 0; i < weights.length; i++) weights[i] /= wSum;

  const tmp = new Float32Array(src.length);
  // Horizontal pass
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      let r = 0, g = 0, b = 0;
      for (let k = -radiusPx; k <= radiusPx; k++) {
        const sx = Math.max(0, Math.min(width - 1, x + k));
        const idx = (y * width + sx) * 4;
        const w = weights[k + radiusPx];
        r += src[idx] * w;
        g += src[idx + 1] * w;
        b += src[idx + 2] * w;
      }
      const oi = (y * width + x) * 4;
      tmp[oi] = r;
      tmp[oi + 1] = g;
      tmp[oi + 2] = b;
      tmp[oi + 3] = 255;
    }
  }
  // Vertical pass
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      let r = 0, g = 0, b = 0;
      for (let k = -radiusPx; k <= radiusPx; k++) {
        const sy = Math.max(0, Math.min(height - 1, y + k));
        const idx = (sy * width + x) * 4;
        const w = weights[k + radiusPx];
        r += tmp[idx] * w;
        g += tmp[idx + 1] * w;
        b += tmp[idx + 2] * w;
      }
      const oi = (y * width + x) * 4;
      dst[oi] = Math.round(Math.max(0, Math.min(255, r)));
      dst[oi + 1] = Math.round(Math.max(0, Math.min(255, g)));
      dst[oi + 2] = Math.round(Math.max(0, Math.min(255, b)));
      dst[oi + 3] = 255;
    }
  }
  return dst;
}

export function applySyntheticRingingRGBA(src, width, height, amount = 0.65) {
  // Unsharp-mask sharpening with negative lobes (simulating unclamped RCAS / Lanczos overshoot & moat).
  const blurred = applySyntheticBlurRGBA(src, width, height, 2);
  const dst = new Uint8ClampedArray(src.length);
  for (let i = 0; i < src.length; i += 4) {
    for (let c = 0; c < 3; c++) {
      const v = src[i + c] + amount * (src[i + c] - blurred[i + c]);
      dst[i + c] = Math.round(Math.max(0, Math.min(255, v)));
    }
    dst[i + 3] = 255;
  }
  return dst;
}
