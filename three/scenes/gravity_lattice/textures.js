// Procedural seamless 512x512 PBR DataTexture generator for Gravity Lattice.
// Generates mipmapped, 8x anisotropic-filtered textures at init (~20 ms CPU, zero network/assets):
//   1. Basalt Albedo/Height + Roughness + Normal (Worley cleaved rock plates, volcanic bedding strata, micro-pitting)
//   2. Blackened Steel Albedo/Seam + Brushed Roughness + Normal (directional brushed grain, oil-quenched mill-scale, machined seams)
import * as THREE from "three/webgpu";

const TEX_SIZE = 512;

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

// Seamless tiled Worley (Voronoi) F2 - F1 fracture edge distance for realistic cleaved volcanic basalt!
function tileWorleyFracture(u, v, cellsX, cellsY, seed) {
  const x = u * cellsX;
  const y = v * cellsY;
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  let f1 = 1e9;
  let f2 = 1e9;
  let cellId = 0;

  for (let dy = -1; dy <= 1; dy++) {
    for (let dx = -1; dx <= 1; dx++) {
      const cx = (((ix + dx) % cellsX) + cellsX) % cellsX;
      const cy = (((iy + dy) % cellsY) + cellsY) % cellsY;
      const rx = ix + dx + 0.15 + 0.70 * hash2i(cx, cy, seed);
      const ry = iy + dy + 0.15 + 0.70 * hash2i(cx, cy, seed + 17);
      const ddx = x - rx;
      const ddy = y - ry;
      const d = Math.hypot(ddx, ddy);
      if (d < f1) {
        f2 = f1;
        f1 = d;
        cellId = hash2i(cx, cy, seed + 53);
      } else if (d < f2) {
        f2 = d;
      }
    }
  }
  return { edge: Math.min(1, (f2 - f1) * 2.2), cellId };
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

// Bake seamless cleaved volcanic basalt texture:
// R = albedo tone (fractured stone veins, quarry strata, dark mortar crevices)
// G = calibrated roughness (0.48 honed cleavage facets .. 0.96 rough porous basalt pits)
// B = normal X (0..255 -> -1..+1)
// A = normal Y (0..255 -> -1..+1)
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

      // Subtle warp for organic geological basalt bedding layers
      const wx = u + (tileValueNoise(u, v, 4, 4, seed + 1) - 0.5) * 0.09;
      const wy = v + (tileValueNoise(u, v, 4, 4, seed + 2) - 0.5) * 0.07;

      // 1. Layered carved quarry basalt bedding strata & crisp chiselled horizontal masonry courses (zero Worley cells!)
      const strataCoarse = tileValueNoise(wx, wy, 3, 14, seed + 41);
      const strataMid = tileValueNoise(u, wy, 7, 30, seed + 42);
      const strataFine = tileValueNoise(u, v, 20, 52, seed + 43);
      const strata = 0.42 * strataCoarse + 0.34 * strataMid + 0.24 * strataFine;

      // Subtle dark carved architectural course lines (3 horizontal masonry grooves per tile -> instant monumental scale!)
      const cv = (v * 3.0) % 1.0;
      const groove = Math.min(cv, 1.0 - cv);
      const courseSeam = groove < 0.025 ? (0.30 + 0.70 * (groove / 0.025)) : 1.0;

      // Crisp volcanic mineral pitting & weathered rock flaking
      const flake = tileValueNoise(u, v, 14, 14, seed + 61);
      const pit = tileValueNoise(u, v, 44, 44, seed + 71) * 0.62 + tileValueNoise(u, v, 96, 96, seed + 73) * 0.38;
      const pitDark = pit < 0.30 ? (0.55 + 0.45 * (pit / 0.30)) : 1.0;

      const h = (0.54 * strata + 0.22 * flake + 0.24 * pit) * courseSeam * pitDark;
      height[idx] = h;

      // Rich high-contrast stratified volcanic stone albedo (clearly textured up close AND at distance!)
      const alb = (0.30 + 0.70 * (0.56 * strata + 0.22 * flake + 0.22 * pit)) * (0.45 + 0.55 * courseSeam) * pitDark;
      albedo[idx] = Math.max(0.16, Math.min(1.0, alb));

      const r = 0.54 + 0.38 * (1.0 - strata * 0.60 - flake * 0.25) + (1.0 - courseSeam) * 0.22;
      rough[idx] = Math.max(0.48, Math.min(0.96, r));
    }
  }

  const rgba = new Uint8Array(N * N * 4);
  const bumpGain = 6.2;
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

// Bake seamless directional brushed blackened-steel texture:
// R = dark forged mill-scale F0 reflectance modulation + machined architectural plate seams/fasteners
// G = directional brushed roughness (0.18..0.46 streaked vertically -> breaks up flat mirror panels!)
// B = normal X (brushed vertical micro-grooves + recessed panel seams)
// A = normal Y (horizontal machined plate joints)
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

      // Continuous forged blackened architectural steel (fine vertical brushed grain + oil-quenched mill-scale mottling;
      // removes artificial 2x2 4-pane window seams that read as slick tiles in close-up Shot 2!).
      const streakCoarse = tileValueNoise(u, v, 20, 3, seed + 1);
      const streakMid = tileValueNoise(u, v, 64, 6, seed + 2);
      const streakFine = tileValueNoise(u, v, 160, 14, seed + 3);
      const brush = 0.40 * streakCoarse + 0.36 * streakMid + 0.24 * streakFine;

      // Oil-quenched dark mill-scale oxidation & heat-treat mottling (breaks up glossy mirror uniformity!)
      const scaleMottle = 0.55 * tileValueNoise(u, v, 5, 5, seed + 11) + 0.45 * tileValueNoise(u, v, 13, 13, seed + 12);
      const fineGrain = tileValueNoise(u, v, 48, 48, seed + 21);

      // Subtle single horizontal rolled steel seam line (never a 4-pane window grid)
      const edgeV = Math.min(v, 1 - v);
      const seamV = edgeV < 0.015 ? (0.45 + 0.55 * (edgeV / 0.015)) : 1.0;

      const h = (0.44 * brush + 0.30 * scaleMottle + 0.26 * fineGrain) * seamV;
      height[idx] = h;

      // Dark forged blackened oxide reflectance variation (0.28..0.95)
      const t = (0.34 + 0.66 * (0.48 * brush + 0.34 * scaleMottle + 0.18 * fineGrain)) * (0.65 + 0.35 * seamV);
      tone[idx] = Math.max(0.20, Math.min(1.0, t));

      // Forged brushed steel roughness (0.30..0.58 -> textured metallic sheen, NEVER slick glossy mirror!)
      const r = 0.30 + 0.28 * (1.0 - brush * 0.60 - scaleMottle * 0.40) + (1.0 - seamV) * 0.15;
      rough[idx] = Math.max(0.28, Math.min(0.68, r));
    }
  }

  const rgba = new Uint8Array(N * N * 4);
  const bumpGain = 3.8;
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
