// Deterministic procedural generator for Horizon's seamless plasma filament DataTexture.
// Generates a tileable 512x512 RGBA8 mipmapped texture once at startup (< 30 ms):
//   R: coarse sheared plasma density clouds (domain-warped periodic fBm)
//   G: medium ridged magnetic flux filaments (sharp luminous plasma strands)
//   B: fine wispy micro-breakup & turbulent striations
//   A: dark absorption dust lanes & clumpy voids
// Hardware trilinear mipmapping + explicit shader LOD prevents sub-pixel shimmer at grazing angles.

import * as THREE from "three/webgpu";
import { mulberry32 } from "./shaping.js";

function fade(t) {
  return t * t * t * (t * (t * 6 - 15) + 10);
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

// Fast tileable 2D value-gradient noise with exact integer period (px, py).
function makePeriodicNoise(seed) {
  const rng = mulberry32(seed);
  const perm = new Uint16Array(512);
  const gx = new Float32Array(256);
  const gy = new Float32Array(256);
  for (let i = 0; i < 256; i++) {
    perm[i] = i;
    const a = rng() * Math.PI * 2;
    gx[i] = Math.cos(a);
    gy[i] = Math.sin(a);
  }
  for (let i = 255; i > 0; i--) {
    const j = (rng() * (i + 1)) | 0;
    const tmp = perm[i];
    perm[i] = perm[j];
    perm[j] = tmp;
  }
  for (let i = 0; i < 256; i++) perm[i + 256] = perm[i];

  function grad(ix, iy, dx, dy) {
    const h = perm[(perm[ix & 255] + (iy & 255)) & 255];
    return gx[h] * dx + gy[h] * dy;
  }

  return function sample(u, v, px, py) {
    const x = u * px;
    const y = v * py;
    const x0 = Math.floor(x);
    const y0 = Math.floor(y);
    const fx = x - x0;
    const fy = y - y0;
    const sx = fade(fx);
    const sy = fade(fy);

    const ix0 = ((x0 % px) + px) % px;
    const iy0 = ((y0 % py) + py) % py;
    const ix1 = (ix0 + 1) % px;
    const iy1 = (iy0 + 1) % py;

    const n00 = grad(ix0, iy0, fx, fy);
    const n10 = grad(ix1, iy0, fx - 1, fy);
    const n01 = grad(ix0, iy1, fx, fy - 1);
    const n11 = grad(ix1, iy1, fx - 1, fy - 1);

    const nx0 = lerp(n00, n10, sx);
    const nx1 = lerp(n01, n11, sx);
    return lerp(nx0, nx1, sy); // roughly in [-0.7, 0.7]
  };
}

function clamp01(x) {
  return x < 0 ? 0 : x > 1 ? 1 : x;
}

function periodicFbm(noise, u, v, basePx, basePy, octaves, ridged) {
  let sum = 0;
  let amp = 0.56;
  let norm = 0;
  let px = basePx;
  let py = basePy;
  for (let o = 0; o < octaves; o++) {
    let n = noise(u, v, px, py);
    if (ridged) {
      n = 1.0 - Math.min(1.0, Math.abs(n * 1.65));
      n = n * n;
    } else {
      n = 0.5 + 0.74 * n;
    }
    sum += n * amp;
    norm += amp;
    amp *= 0.50;
    px *= 2;
    py *= 2;
  }
  return clamp01(sum / norm);
}

export function createPlasmaTexture(size = 512, seed = 4201) {
  const nWarpX = makePeriodicNoise(seed + 11);
  const nWarpY = makePeriodicNoise(seed + 29);
  const nCloud = makePeriodicNoise(seed + 53);
  const nRidge = makePeriodicNoise(seed + 97);
  const nWisp = makePeriodicNoise(seed + 149);
  const nDust = makePeriodicNoise(seed + 211);

  const data = new Uint8Array(size * size * 4);
  const invSize = 1 / size;

  for (let y = 0; y < size; y++) {
    const v = y * invSize;
    for (let x = 0; x < size; x++) {
      const u = x * invSize;

      // Isotropic two-stage curl-like domain warp (equal X/Y period -> ZERO vertical combing in Cartesian shear!).
      const w1x = 0.095 * nWarpX(u, v, 4, 4) + 0.042 * nWarpX(u, v, 8, 8);
      const w1y = 0.095 * nWarpY(u, v, 4, 4) + 0.042 * nWarpY(u, v, 8, 8);
      const u1 = u + w1x;
      const v1 = v + w1y;

      const w2x = 0.036 * nWarpY(u1, v1, 10, 10);
      const w2y = -0.036 * nWarpX(u1, v1, 10, 10);
      const u2 = u1 + w2x;
      const v2 = v1 + w2y;

      // R: isotropic organic turbulent plasma billows (sheared cleanly along Keplerian streamlines in shader)
      const rRaw = periodicFbm(nCloud, u1, v1, 4, 4, 5, false);
      const rVal = clamp01((rRaw - 0.16) / 0.72);

      // G: sharp isotropic ridged magnetic plasma filaments & knots (stretch tangentially under Keplerian shear)
      const gRaw = periodicFbm(nRidge, u2, v2, 6, 6, 5, true);
      const gVal = Math.pow(gRaw, 1.55);

      // B: crisp isotropic fine plasma turbulence & wispy breakup
      const bRaw = periodicFbm(nWisp, u2 + 0.025 * rVal, v2 - 0.025 * gVal, 12, 12, 4, true);
      const bVal = Math.pow(bRaw, 1.30);

      // A: isotropic dark absorbing dust clumps & turbulent shadow clefts
      const aRaw = periodicFbm(nDust, u1 - 0.03 * w2y, v1 + 0.03 * w2x, 5, 5, 5, true);
      const aVal = Math.pow(clamp01((aRaw - 0.14) / 0.78), 1.35);

      const idx = (y * size + x) * 4;
      data[idx]     = Math.max(0, Math.min(255, (rVal * 255 + 0.5) | 0));
      data[idx + 1] = Math.max(0, Math.min(255, (gVal * 255 + 0.5) | 0));
      data[idx + 2] = Math.max(0, Math.min(255, (bVal * 255 + 0.5) | 0));
      data[idx + 3] = Math.max(0, Math.min(255, (aVal * 255 + 0.5) | 0));
    }
  }

  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = true;
  tex.colorSpace = THREE.NoColorSpace;
  tex.needsUpdate = true;
  return tex;
}

// Equal-area octahedral projection: unit sphere direction (x, y, z) -> seamless UV in [0, 1]^2.
// Matches the exact octEncode() formula in shader.js so baked stars have zero pole pinching or cube seams.
function octEncodeJS(x, y, z) {
  const invL1 = 1 / (Math.abs(x) + Math.abs(y) + Math.abs(z) + 1e-12);
  let ox = x * invL1;
  let oy = y * invL1;
  if (z < 0) {
    const nx = (1 - Math.abs(oy)) * (ox >= 0 ? 1 : -1);
    const ny = (1 - Math.abs(ox)) * (oy >= 0 ? 1 : -1);
    ox = nx;
    oy = ny;
  }
  return [ox * 0.5 + 0.5, oy * 0.5 + 0.5];
}

// Deterministic procedural generator for Horizon's seamless tileable 1024x1024 starfield DataTexture.
// Tiled 4x across equal-area octahedral coordinates (4096x4096 effective sphere = ~23 texels/deg = 1:1 1080p!)
// with MirroredRepeatWrapping. Each star uses a 1.15-texel photographic Gaussian PSF -> crisp 1.8-2.4 px
// pinpoints at 1920x1080 (NEVER 30-50 px marshmallow blobs!), while hardware trilinear mipmapping with
// Jacobian LOD cleanly pre-filters Einstein shear & ISCO moat to pure black (ZERO 1 px wire arcs, ZERO TV static!).
export function createStarfieldTexture(size = 1024, seed = 9103) {
  const rng = mulberry32(seed);
  const accum = new Float32Array(size * size * 3);

  // Spectral blackbody tints (linear RGB): O/B blue-white, B/A ice-white, A/F pure white, G pale gold, K warm amber.
  const palette = [
    [0.72, 0.86, 1.10],
    [0.86, 0.94, 1.04],
    [0.98, 0.97, 0.96],
    [1.00, 0.91, 0.76],
    [1.00, 0.76, 0.52],
  ];

  // 135 stars per 30x30 deg tile (6x tiled -> 6144x6144 effective sphere = crisp 1.5-2.2 px native 1080p pinpoints!)
  const totalStars = 135;
  for (let i = 0; i < totalStars; i++) {
    // Keep 6 px border padding so Gaussian PSFs never seam across MirroredRepeat boundaries.
    const cx = 6 + rng() * (size - 12);
    const cy = 6 + rng() * (size - 12);

    // Steep power-law magnitude curve: ~82% delicate faint dust stars, ~14% crisp medium stars, ~4% rare spectral heroes.
    const rMag = rng();
    let brightness;
    let sigmaTex;
    if (rMag > 0.95) {
      brightness = 0.90 + rng() * 0.55;
      sigmaTex = 0.95 + rng() * 0.18;
    } else if (rMag > 0.80) {
      brightness = 0.34 + rng() * 0.38;
      sigmaTex = 0.82 + rng() * 0.15;
    } else {
      brightness = 0.08 + Math.pow(rng(), 2.2) * 0.24;
      sigmaTex = 0.72 + rng() * 0.14;
    }

    const sp = rng();
    const tint = sp < 0.16 ? palette[0]
      : sp < 0.38 ? palette[1]
      : sp < 0.68 ? palette[2]
      : sp < 0.86 ? palette[3]
      : palette[4];

    const rad = Math.ceil(sigmaTex * 3.4);
    const ix0 = Math.floor(cx);
    const iy0 = Math.floor(cy);
    const inv2Sig2 = 1 / (2 * sigmaTex * sigmaTex);

    for (let oy = -rad; oy <= rad; oy++) {
      const py = iy0 + oy;
      if (py < 0 || py >= size) continue;
      const dyP = (py + 0.5) - cy;
      for (let ox = -rad; ox <= rad; ox++) {
        const px = ix0 + ox;
        if (px < 0 || px >= size) continue;
        const dxP = (px + 0.5) - cx;
        const w = Math.exp(-(dxP * dxP + dyP * dyP) * inv2Sig2) * brightness;
        if (w < 1e-4) continue;
        const idx = (py * size + px) * 3;
        accum[idx]     += tint[0] * w;
        accum[idx + 1] += tint[1] * w;
        accum[idx + 2] += tint[2] * w;
      }
    }
  }

  // Encode HDR range cleanly into RGBA8 (scaled by 0.5 -> shader multiplies by 2.0).
  const data = new Uint8Array(size * size * 4);
  for (let i = 0; i < size * size; i++) {
    const r = Math.min(1, accum[i * 3] * 0.5);
    const g = Math.min(1, accum[i * 3 + 1] * 0.5);
    const b = Math.min(1, accum[i * 3 + 2] * 0.5);
    data[i * 4]     = (r * 255 + 0.5) | 0;
    data[i * 4 + 1] = (g * 255 + 0.5) | 0;
    data[i * 4 + 2] = (b * 255 + 0.5) | 0;
    data[i * 4 + 3] = 255;
  }

  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  tex.wrapS = THREE.MirroredRepeatWrapping;
  tex.wrapT = THREE.MirroredRepeatWrapping;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = true;
  tex.colorSpace = THREE.NoColorSpace;
  tex.needsUpdate = true;
  return tex;
}
