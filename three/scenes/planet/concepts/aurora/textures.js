// Deterministic procedural mipmapped & anisotropic-filtered DataTextures generated once at init:
// 1. silkTex (1024x128 RGBA): irregular organic C^2 vertical geomagnetic aurora silk filaments.
// 2. rockTex (1024x1024 RGBA): fractured Icelandic volcanic basalt strata & crag normals (RG),
//    deep angular crevice AO (B), and sharp glacial couloir/ledge snow-accumulation mask (A).
// 3. iceTex  (1024x1024 RGBA): wind-scoured BBC Frozen Planet Arctic black lake ice & sculpted
//    snow sastrugi flutes + frosted crystalline ice-pan clouds (ZERO 1px lines, ZERO Voronoi polygons!).

import * as THREE from "three/webgpu";

function hash2Periodic(ix, iy, px, py, seed) {
  const x = ((ix % px) + px) % px;
  const y = ((iy % py) + py) % py;
  const s = Math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453123;
  return s - Math.floor(s);
}

function tileNoise2D(u, v, freqX, freqY, seed) {
  const x = u * freqX;
  const y = v * freqY;
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10);
  const uy = fy * fy * fy * (fy * (fy * 6 - 15) + 10);
  const a = hash2Periodic(ix, iy, freqX, freqY, seed);
  const b = hash2Periodic(ix + 1, iy, freqX, freqY, seed);
  const c = hash2Periodic(ix, iy + 1, freqX, freqY, seed);
  const d = hash2Periodic(ix + 1, iy + 1, freqX, freqY, seed);
  return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy;
}

function tileFbm(u, v, baseX, baseY, octaves, seed, ridged = false) {
  let sum = 0;
  let amp = 0.5;
  let norm = 0;
  let fx = baseX;
  let fy = baseY;
  for (let o = 0; o < octaves; o++) {
    let n = tileNoise2D(u, v, fx, fy, seed + o * 13.7);
    if (ridged) {
      const d = n * 2.0 - 1.0;
      n = 1.0 - Math.sqrt(d * d + 0.032);
    }
    sum += n * amp;
    norm += amp;
    fx *= 2;
    fy *= 2;
    amp *= 0.5;
  }
  return sum / norm;
}

function makeMipmappedTexture(data, w, h, anisotropy = 8, wrap = THREE.RepeatWrapping) {
  const tex = new THREE.DataTexture(data, w, h, THREE.RGBAFormat, THREE.UnsignedByteType);
  tex.wrapS = wrap;
  tex.wrapT = wrap;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = anisotropy;
  tex.colorSpace = THREE.NoColorSpace;
  tex.needsUpdate = true;
  return tex;
}

// 1. High-resolution C^2 velvety aurora silk filament texture (1024x128).
//    Irregular organic multi-scale vertical ray bundles (ZERO barcode comb regularity!).
export function buildSilkTexture() {
  const W = 1024;
  const H = 128;
  const data = new Uint8Array(W * H * 4);

  for (let y = 0; y < H; y++) {
    const v = y / H;
    for (let x = 0; x < W; x++) {
      const u = x / W;
      const warp = (tileFbm(u, v, 4, 2, 3, 3.1, false) - 0.5) * 0.11
        + (tileFbm(u, v, 10, 2, 2, 19.7, false) - 0.5) * 0.024;
      const uw = ((u + warp) % 1 + 1) % 1;

      const cluster = 0.24 + 0.76 * Math.pow(tileFbm(u, v, 6, 2, 3, 61.3, false), 1.40);
      const broad = Math.pow(tileFbm(uw, v, 9, 2, 3, 11.4, true), 2.15) * cluster;
      const med = Math.pow(tileFbm(uw, v, 22, 2, 3, 27.9, true), 2.85) * (0.35 + 0.65 * cluster);
      const fine = Math.pow(tileFbm(uw, v, 50, 3, 2, 53.2, true), 3.15) * (0.30 + 0.70 * cluster);
      const reach = tileFbm(uw, v, 7, 2, 3, 79.5, false);

      const idx = (y * W + x) * 4;
      data[idx] = Math.min(255, Math.max(0, Math.round(broad * 255)));
      data[idx + 1] = Math.min(255, Math.max(0, Math.round(med * 255)));
      data[idx + 2] = Math.min(255, Math.max(0, Math.round(fine * 255)));
      data[idx + 3] = Math.min(255, Math.max(0, Math.round(reach * 255)));
    }
  }
  return makeMipmappedTexture(data, W, H, 8, THREE.RepeatWrapping);
}

// 2. High-definition Icelandic volcanic basalt rock texture (1024x1024, 16x anisotropic).
//    Sharp fractured angular volcanic basalt cleavage facets, fine dipping geological strata,
//    deep dark crevices (B), and delicate high-frequency dusted-snow micro-ledge catch mask (A) —
//    ZERO smooth clay flanks, ZERO painted snow blobs!
export function buildBasaltRockTexture() {
  const S = 1024;
  const height = new Float32Array(S * S);
  const ledgeDust = new Float32Array(S * S);

  for (let y = 0; y < S; y++) {
    const v = y / S;
    for (let x = 0; x < S; x++) {
      const u = x / S;
      const wx = (tileFbm(u, v, 4, 4, 2, 5.2, false) - 0.5) * 0.042;
      const wy = (tileFbm(u, v, 4, 4, 2, 19.7, false) - 0.5) * 0.042;
      const uu = ((u + wx) % 1 + 1) % 1;
      const vv = ((v + wy) % 1 + 1) % 1;
      // Dipping volcanic Icelandic basalt cliff strata (~18 deg dip!)
      const dipV = ((vv + uu * 0.333333) % 1 + 1) % 1;

      // Sharp angular fractured basalt crags + fine horizontal/dipping cliff strata + talus micro-facets!
      const crag = tileFbm(uu, vv, 12, 12, 5, 31.3, true);
      const strata = tileFbm(uu, dipV, 6, 26, 4, 67.1, true);
      const microFacet = tileFbm(uu, vv, 32, 28, 3, 91.8, true);
      const rawH = crag * 0.42 + strata * 0.36 + microFacet * 0.22;
      // Crisp stepped volcanic basalt benching!
      const h = rawH + Math.sin(rawH * 28.0) * 0.036;

      // Fine delicate snow-dust catching ONLY on narrow strata shelves & micro-crevices (NO big blotches!).
      const fineChute = Math.pow(tileFbm(uu, vv, 20, 8, 3, 113.4, true), 2.8);
      const fineShelf = Math.pow(strata, 2.6);

      height[y * S + x] = h;
      ledgeDust[y * S + x] = Math.min(1.0, fineChute * 0.52 + fineShelf * 0.48);
    }
  }

  const data = new Uint8Array(S * S * 4);
  for (let y = 0; y < S; y++) {
    const ym = (y - 1 + S) % S;
    const yp = (y + 1) % S;
    for (let x = 0; x < S; x++) {
      const xm = (x - 1 + S) % S;
      const xp = (x + 1) % S;
      const gx = (height[y * S + xp] - height[y * S + xm]) * 18.0;
      const gy = (height[yp * S + x] - height[ym * S + x]) * 18.0;
      const h = height[y * S + x];
      const ao = Math.min(1, Math.max(0, 0.12 + h * 1.14));
      const sn = Math.min(1, Math.max(0, ledgeDust[y * S + x]));

      const idx = (y * S + x) * 4;
      data[idx] = Math.min(255, Math.max(0, Math.round((Math.tanh(gx * 0.52) * 0.5 + 0.5) * 255)));
      data[idx + 1] = Math.min(255, Math.max(0, Math.round((Math.tanh(gy * 0.52) * 0.5 + 0.5) * 255)));
      data[idx + 2] = Math.round(ao * 255);
      data[idx + 3] = Math.round(sn * 255);
    }
  }
  return makeMipmappedTexture(data, S, S, 16, THREE.RepeatWrapping);
}

// 3. Subtle Dark Obsidian Black Lake Ice & Fine Matte Frost-Dust Patches (1024x1024, 16x anisotropic):
//    Designed specifically for grazing polar night viewing:
//    - R/G: fine crystalline ice micro-grain & subtle wind-polished ice-pan normals (NO horizontal wave ripples!)
//    - B:   delicate organic matte hoarfrost / snow-dust veil patches (counter-stretched in world Z so
//           they project isotropically instead of horizontally squashed wavy bands!)
//    - A:   broad satin-vs-glossy black-ice roughness breakup modulating anisotropic aurora reflections!
export function buildLakeIceTexture() {
  const S = 1024;
  const iceH = new Float32Array(S * S);
  const frostDust = new Float32Array(S * S);
  const roughnessMap = new Float32Array(S * S);

  for (let y = 0; y < S; y++) {
    const v = y / S;
    for (let x = 0; x < S; x++) {
      const u = x / S;
      const idx = y * S + x;

      // Subtle organic matte snow-dust patches (higher U frequency than V -> perspective-compensated!).
      const wU = ((u + (tileFbm(u, v, 4, 3, 3, 33.4, false) - 0.5) * 0.14) % 1 + 1) % 1;
      const wV = ((v + (tileFbm(u, v, 3, 4, 3, 51.9, false) - 0.5) * 0.14) % 1 + 1) % 1;
      const patchMacro = tileFbm(wU, wV, 4, 3, 4, 41.2, false);
      const patchGrain = tileFbm(wU, wV, 14, 10, 3, 63.8, false);
      const dust = Math.min(1.0, Math.max(0.0, (patchMacro * 0.72 + patchGrain * 0.28 - 0.48) * 2.4));

      // Broad frozen black-ice gloss-vs-satin crystalline pan variation + fine micro-crystalline sparkle grain!
      const panRough = tileFbm(wU, wV, 3, 3, 4, 151.3, false);
      const microGrain = tileFbm(u, v, 24, 18, 3, 88.5, false);

      iceH[idx] = dust * 0.28 + microGrain * 0.22 + panRough * 0.14;
      frostDust[idx] = dust;
      roughnessMap[idx] = Math.min(1.0, panRough * 0.65 + dust * 0.45 + microGrain * 0.15);
    }
  }

  const data = new Uint8Array(S * S * 4);
  for (let y = 0; y < S; y++) {
    const ym = (y - 1 + S) % S;
    const yp = (y + 1) % S;
    for (let x = 0; x < S; x++) {
      const xm = (x - 1 + S) % S;
      const xp = (x + 1) % S;
      const gx = (iceH[y * S + xp] - iceH[y * S + xm]) * 11.0;
      const gy = (iceH[yp * S + x] - iceH[ym * S + x]) * 11.0;

      const idx = (y * S + x) * 4;
      data[idx] = Math.min(255, Math.max(0, Math.round((Math.tanh(gx * 0.45) * 0.5 + 0.5) * 255)));
      data[idx + 1] = Math.min(255, Math.max(0, Math.round((Math.tanh(gy * 0.45) * 0.5 + 0.5) * 255)));
      data[idx + 2] = Math.min(255, Math.max(0, Math.round(frostDust[y * S + x] * 255)));
      data[idx + 3] = Math.min(255, Math.max(0, Math.round(roughnessMap[y * S + x] * 255)));
    }
  }
  return makeMipmappedTexture(data, S, S, 16, THREE.RepeatWrapping);
}
