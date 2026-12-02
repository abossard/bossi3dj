// Procedural seamless 512x512 PBR DataTexture generator for Gravity Lattice.
// Generates mipmapped, 8x anisotropic-filtered textures at init (~20 ms CPU, zero network/assets):
//   1. Basalt Albedo/Height + High-Roughness Matte Stone + Normal (carved quarry bedding strata, ashlar seams, micro-pitting)
//   2. Machined Blackened Steel Albedo + Low-Roughness Brushed Specular + Normal (directional brushed grain, machined plates)
import * as THREE from "three/webgpu";

export const TEXTURE_SIZE = 512;
const TEX_SIZE = TEXTURE_SIZE;

// Exact GPU memory footprint (bytes) of both 512x512 RGBA8 procedural textures including full mip chain.
export function computeTextureBudgetBytes() {
  const baseLevel = TEXTURE_SIZE * TEXTURE_SIZE * 4;
  // Geometric sum of mip chain: 1 + 1/4 + 1/16 + ... = 4/3 of base level per texture.
  const perTexWithMips = Math.ceil((baseLevel * 4) / 3);
  return perTexWithMips * 2;
}

function hash2i(x, y, seed) {
  let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 1442695041);
  n = (n ^ (n >>> 13)) >>> 0;
  n = Math.imul(n, 1274126177) >>> 0;
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

function tileValueNoise(u, v, periodX, periodY, seed) {
  const x = u * periodX;
  const y = v * periodY;
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx);
  const uy = fy * fy * (3 - 2 * fy);

  const x0 = ((ix % periodX) + periodX) % periodX;
  const x1 = (x0 + 1) % periodX;
  const y0 = ((iy % periodY) + periodY) % periodY;
  const y1 = (y0 + 1) % periodY;

  const n00 = hash2i(x0, y0, seed);
  const n10 = hash2i(x1, y0, seed);
  const n01 = hash2i(x0, y1, seed);
  const n11 = hash2i(x1, y1, seed);

  const nx0 = n00 + (n10 - n00) * ux;
  const nx1 = n01 + (n11 - n01) * ux;
  return nx0 + (nx1 - nx0) * uy;
}

function makeMipTexture(data, size) {
  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = 8;
  tex.colorSpace = THREE.NoColorSpace;
  tex.needsUpdate = true;
  return tex;
}

// Deterministic 2D tileable Worley (Voronoi) cellular distance for genuine cleaved volcanic basalt rock facets
// and angular mineral fractures — ZERO repeating brick grids, ZERO swirling wood/plywood rings!
function tileWorley2(u, v, cellsX, cellsY, seed) {
  const x = u * cellsX;
  const y = v * cellsY;
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  let d1 = 9.0;
  let d2 = 9.0;
  let cellId = 0.0;
  for (let oy = -1; oy <= 1; oy++) {
    const cy = ((iy + oy) % cellsY + cellsY) % cellsY;
    for (let ox = -1; ox <= 1; ox++) {
      const cx = ((ix + ox) % cellsX + cellsX) % cellsX;
      const jx = hash2i(cx, cy, seed);
      const jy = hash2i(cx, cy, seed + 97);
      const px = ix + ox + 0.15 + 0.70 * jx;
      const py = iy + oy + 0.15 + 0.70 * jy;
      const dx = px - x;
      const dy = py - y;
      const d = Math.hypot(dx, dy);
      if (d < d1) {
        d2 = d1;
        d1 = d;
        cellId = hash2i(cx, cy, seed + 193);
      } else if (d < d2) {
        d2 = d;
      }
    }
  }
  return { d1, edge: d2 - d1, cellId };
}

// Bake seamless fractured volcanic basalt rock texture (Worley cleaved facets + horizontal igneous strata + micro-grit):
// R = dark volcanic basalt albedo with sharp cleaved rock planes, horizontal geological joints & fracture crevices
// G = strictly matte stone roughness (0.72..0.98) with localized cleaved-mineral roughness breakup
// B/A = crisp carved rock normal XY (ZERO wood-grain swirls, ZERO brick tile grids, ZERO crunchy sparkle!)
export function createBasaltTexture(seed = 101) {
  const N = TEX_SIZE;
  const height = new Float32Array(N * N);
  const albedo = new Float32Array(N * N);
  const rough = new Float32Array(N * N);

  for (let y = 0; y < N; y++) {
    const v = y / N;
    for (let x = 0; x < N; x++) {
      const u = x / N;
      const idx = y * N + x;

      // Fine natural igneous basalt crystal cleavage + layered horizontal volcanic strata
      // (zero oversized Voronoi crackle webs up close in Cam 2 or top-down Cam 3!).
      const wMid = tileWorley2(u, v, 14, 16, seed + 29);
      const wFine = tileWorley2(u, v, 32, 32, seed + 47);

      // Subtle hairline mineral micro-fissures (never harsh giant black cartoon crack lines!)
      const crackMid = wMid.edge < 0.032 ? (0.62 + 0.38 * (wMid.edge / 0.032)) : 1.0;
      const crackFine = wFine.edge < 0.038 ? (0.74 + 0.26 * (wFine.edge / 0.038)) : 1.0;
      const crack = Math.min(crackMid, crackFine);

      // Fine crisp layered horizontal volcanic bedding strata + subtle quarry chisel grain
      const bedA = tileValueNoise(u, v, 4, 20, seed + 71);
      const bedB = tileValueNoise(u, v, 10, 48, seed + 73);
      const bedC = tileValueNoise(u, v, 24, 96, seed + 79);
      const strata = 0.44 * bedA + 0.36 * bedB + 0.20 * bedC;

      const grain = 0.50 * tileValueNoise(u, v, 40, 40, seed + 89) + 0.50 * tileValueNoise(u, v, 84, 84, seed + 97);
      const weather = 0.68 + 0.32 * tileValueNoise(u, v, 18, 4, seed + 109);

      const facetTone = 0.55 * wMid.cellId + 0.45 * wFine.cellId;
      const h = (0.28 * facetTone + 0.42 * strata + 0.30 * grain) * crack;
      height[idx] = h;

      // Deep volcanic charcoal basalt albedo with authentic mineral stratification & micro-wear
      const alb = (0.16 + 0.84 * (0.24 * facetTone + 0.46 * strata + 0.30 * grain)) * (0.58 + 0.42 * crack) * weather;
      albedo[idx] = Math.max(0.12, Math.min(1.0, alb));

      // Matte volcanic basalt roughness (0.72..0.98) with fine mineral facet breakup
      const r = 0.74 + 0.20 * (1.0 - 0.42 * facetTone - 0.38 * strata) + (1.0 - crack) * 0.10;
      rough[idx] = Math.max(0.72, Math.min(0.98, r));
    }
  }

  const rgba = new Uint8Array(N * N * 4);
  const bumpGain = 3.0;
  for (let y = 0; y < N; y++) {
    const ym = (y - 1 + N) % N;
    const yp = (y + 1) % N;
    for (let x = 0; x < N; x++) {
      const xm = (x - 1 + N) % N;
      const xp = (x + 1) % N;
      const idx = y * N + x;

      const dX = (height[y * N + xp] - height[y * N + xm]) * bumpGain;
      const dY = (height[yp * N + x] - height[ym * N + x]) * bumpGain;
      const nx = Math.max(-1, Math.min(1, -dX));
      const ny = Math.max(-1, Math.min(1, -dY));

      const o = idx * 4;
      rgba[o] = Math.round(albedo[idx] * 255);
      rgba[o + 1] = Math.round(rough[idx] * 255);
      rgba[o + 2] = Math.round((nx * 0.5 + 0.5) * 255);
      rgba[o + 3] = Math.round((ny * 0.5 + 0.5) * 255);
    }
  }
  return makeMipTexture(rgba, N);
}

// Bake seamless directional brushed machined blackened-steel texture:
// R = dark oil-quenched gunmetal + directional anisotropic mill brushing + recessed plate seams
// G = sleek metallic roughness (0.16..0.34 -> crisp specular highlights contrasting matte basalt!)
// B/A = smooth directional mill grooves & structural weld seams (zero noisy sparkle)
export function createSteelTexture(seed = 202) {
  const N = TEX_SIZE;
  const height = new Float32Array(N * N);
  const tone = new Float32Array(N * N);
  const rough = new Float32Array(N * N);

  for (let y = 0; y < N; y++) {
    const v = y / N;
    for (let x = 0; x < N; x++) {
      const u = x / N;
      const idx = y * N + x;

      // Crisp anisotropic directional mill brush lines (long along V, tight across U)
      const streakCoarse = tileValueNoise(u, v, 32, 2, seed + 1);
      const streakMid = tileValueNoise(u, v, 84, 4, seed + 2);
      const brush = 0.56 * streakCoarse + 0.44 * streakMid;

      const scaleMottle = 0.60 * tileValueNoise(u, v, 4, 4, seed + 11) + 0.40 * tileValueNoise(u, v, 10, 10, seed + 12);

      // Machined structural steel plate & rib flange seams
      const edgeV = Math.min(v, 1 - v);
      const seamV = edgeV < 0.020 ? (0.25 + 0.75 * (edgeV / 0.020)) : 1.0;
      const cu = (u * 2.0) % 1.0;
      const edgeU = Math.min(cu, 1 - cu);
      const seamU = edgeU < 0.016 ? (0.38 + 0.62 * (edgeU / 0.016)) : 1.0;
      const seam = Math.min(seamV, seamU);

      const h = (0.58 * brush + 0.42 * scaleMottle) * seam;
      height[idx] = h;

      const t = (0.30 + 0.70 * (0.60 * brush + 0.40 * scaleMottle)) * (0.50 + 0.50 * seam);
      tone[idx] = Math.max(0.20, Math.min(1.0, t));

      // Tight machined steel roughness (0.16..0.36) sharply separated from matte basalt (>= 0.76)!
      const r = 0.16 + 0.16 * (1.0 - brush * 0.65 - scaleMottle * 0.35) + (1.0 - seam) * 0.14;
      rough[idx] = Math.max(0.16, Math.min(0.40, r));
    }
  }

  const rgba = new Uint8Array(N * N * 4);
  const bumpGain = 2.2;
  for (let y = 0; y < N; y++) {
    const ym = (y - 1 + N) % N;
    const yp = (y + 1) % N;
    for (let x = 0; x < N; x++) {
      const xm = (x - 1 + N) % N;
      const xp = (x + 1) % N;
      const idx = y * N + x;

      const dX = (height[y * N + xp] - height[y * N + xm]) * bumpGain;
      const dY = (height[yp * N + x] - height[ym * N + x]) * bumpGain;
      const nx = Math.max(-1, Math.min(1, -dX));
      const ny = Math.max(-1, Math.min(1, -dY));

      const o = idx * 4;
      rgba[o] = Math.round(tone[idx] * 255);
      rgba[o + 1] = Math.round(rough[idx] * 255);
      rgba[o + 2] = Math.round((nx * 0.5 + 0.5) * 255);
      rgba[o + 3] = Math.round((ny * 0.5 + 0.5) * 255);
    }
  }
  return makeMipTexture(rgba, N);
}
