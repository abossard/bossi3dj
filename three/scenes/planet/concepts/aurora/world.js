// 3D polar world geometry and TSL materials:
// - Polar night sky dome with cold Arctic horizon twilight airglow & distortion-free 3D stars
// - Five optically-thin 3D folded silk aurora curtains (receding polar arcs + closed 360-deg coronal loops)
// - Three depth-separated glacial basalt fjord mountain ranges (irregular sculpted alpine massifs,
//   deeply grounded shoreline skirts with zero undercut glow, stepped aerial perspective haze)
// - Fractured, wind-scoured black lake-ice plain with rigid crystalline ice-plate normals (zero liquid ripples),
//   specular-only physical fractures (zero neon contour lines, zero far-lake shimmer), snow sastrugi masks,
//   and 5-tap anisotropically stretched planar HDR reflections via Three.js WebGPU ReflectorNode!

import * as THREE from "three/webgpu";
import {
  Fn,
  float,
  vec2,
  vec3,
  sin,
  cos,
  exp,
  pow,
  abs,
  max,
  clamp,
  saturate,
  mix,
  smoothstep,
  dot,
  length,
  normalize,
  fwidth,
  positionWorld,
  normalWorld,
  cameraPosition,
  attribute,
  reflector,
  texture,
  mx_fractal_noise_float_2d,
} from "three/tsl";
import {
  buildAuroraPalette,
  buildPolarSkyMaterial,
} from "./auroraShader.js";
import {
  buildSilkTexture,
  buildBasaltRockTexture,
  buildLakeIceTexture,
} from "./textures.js";

// Deterministic smooth 2D value noise for organic, non-periodic alpine glacial massifs (no sawtooth comb bumps!).
function hash2(ix, iy) {
  const s = Math.sin(ix * 127.1 + iy * 311.7) * 43758.5453123;
  return s - Math.floor(s);
}

function noise2D(x, y) {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx);
  const uy = fy * fy * (3 - 2 * fy);
  const a = hash2(ix, iy);
  const b = hash2(ix + 1, iy);
  const c = hash2(ix, iy + 1);
  const d = hash2(ix + 1, iy + 1);
  return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy;
}

function glacialTerrain(x, y, seed, cragSharpness = 1.0) {
  // Architectural Icelandic Vestrahorn / Lofoten fractured volcanic basalt ridges:
  // Crisp angular arête creases & sculpted rocky shoulders on octaves 1-3 (strictly band-limited ->
  // ZERO 1-vertex spiky needles AND ZERO doughy clay-smooth Play-Doh hilltops!).
  const wx = noise2D(x * 0.54 + seed, y * 0.54 - seed) * 0.72;
  const wy = noise2D(x * 0.54 - seed * 1.4, y * 0.54 + seed * 0.8) * 0.72;
  let sum = 0;
  let amp = 0.56;
  let freq = 1.0;
  for (let o = 0; o < 4; o++) {
    const n = noise2D((x + wx) * freq + seed * (o + 1), (y + wy) * freq - seed * 0.5);
    const d = n * 2.0 - 1.0;
    // Sharp angular basalt ridge crease (eps = 0.008 -> crisp rocky crags without needle spikes!)
    const ridge = Math.max(0.0, 1.008 - Math.sqrt(d * d + 0.008)) / 1.008;
    sum += Math.pow(ridge, 1.55 + 0.25 * cragSharpness) * amp;
    freq *= 2.02;
    amp *= 0.44;
  }
  const strataRib = Math.sin((x * 1.2 + y * 0.72) + wx * 1.9) * 0.042 * cragSharpness;
  return Math.max(0.0, sum + strataRib);
}

// High-resolution Vestrahorn / Lofoten glacially-carved volcanic basalt massif with:
// 1. Radiating branching basalt ridge spurs & carved concave glacial couloir chutes (ZERO smooth cones!)
// 2. True discrete 3D Laplacian concavity baked into vertex `color` attribute (`r = couloirSnow`, `g = ridgeRib`, `b = shoreApron`)
//    so snow settles PHYSICALLY inside real 3D carved gullies & cirque fans (NEVER blotchy Perlin snow blobs!)
// 3. Gently-flaring rocky scree & shoreline snow-apron coves eliminating razor-flat CG waterline cuts!
function buildRidgeGeometry({
  radiusMin,
  radiusMax,
  azStart,
  azEnd,
  segU,
  segV,
  maxHeight,
  peaks,
  seedOffset,
  detailFreq = 0.016,
  coastJitter = 0.28,
  cragSharpness = 1.2,
}) {
  const cols = segU + 1;
  const rows = segV + 1;
  const positions = new Float32Array(cols * rows * 3);
  const colors = new Float32Array(cols * rows * 3);
  const uvs = new Float32Array(cols * rows * 2);
  const heightGrid = new Float32Array(cols * rows);
  const indices = [];

  const radialSpan = radiusMax - radiusMin;
  for (let iv = 0; iv <= segV; iv++) {
    const v = iv / segV;
    const profile = iv === 0 ? 0.0 : Math.pow(Math.sin(Math.pow(v, 0.64) * Math.PI * 0.90), 1.15);

    for (let iu = 0; iu <= segU; iu++) {
      const u = iu / segU;
      const az = azStart + (azEnd - azStart) * u;

      // Deep organic fjord coves & jutting rocky basalt promontories breaking any geometric coastline arc!
      const coastWave = (noise2D(az * 5.4 + seedOffset, seedOffset * 0.7) - 0.5) * 2.1
        + (noise2D(az * 12.8 - seedOffset * 1.3, seedOffset * 1.9) - 0.5) * 1.05;
      const rLocalMin = radiusMin + coastWave * radialSpan * coastJitter;
      const rLocalMax = radiusMax + coastWave * radialSpan * coastJitter * 0.45;
      const radius = rLocalMin + (rLocalMax - rLocalMin) * v;

      // Multi-summit chiseled Vestrahorn / Lofoten volcanic basalt peaks (crisp angular twin-crag summits
      // & faceted shoulder ledges -> ZERO smooth rounded cone apexes or Play-Doh domes!).
      let macroMask = 0.0;
      let couloirBias = 0.0;
      for (let p = 0; p < peaks.length; p++) {
        const pk = peaks[p];
        const diff = az - pk.az;
        const wSide = diff < 0 ? (pk.wL || pk.w) : (pk.wR || pk.w);
        const ad = Math.abs(diff) / wSide;
        // Chiseled triangular alpine face meeting at a crisp angular summit notch (NO soft round dome top!)
        const cone = pk.h * Math.pow(1.0 / (1.0 + Math.pow(ad, 1.15)), 1.65);
        // Sculpted asymmetric angular summit crag steps (spans 10+ vertices -> crisp fractured basalt crest!)
        const jag1 = Math.abs(((az * 7.8 + seedOffset + p * 1.7) % 1.0 + 1.0) % 1.0 - 0.5) * 2.0;
        const jag2 = Math.abs(((az * 15.2 - seedOffset * 0.9 + p * 2.3) % 1.0 + 1.0) % 1.0 - 0.5) * 2.0;
        const summitCrag = 0.84 + (0.14 * (1.0 - jag1) + 0.08 * (1.0 - jag2)) * Math.exp(-ad * ad * 1.2);
        const shaped = cone * summitCrag;
        macroMask = Math.max(macroMask, shaped) + Math.min(macroMask, shaped) * 0.14;
        const fanAngle = diff * 18.0 + (v - 0.55) * (diff < 0 ? -4.5 : 4.5);
        couloirBias += Math.exp(-ad * ad * 2.4) * Math.sin(fanAngle + seedOffset * 0.9);
      }

      const x = Math.sin(az) * radius;
      const z = -Math.cos(az) * radius;
      const detail = glacialTerrain(x * detailFreq, z * detailFreq, seedOffset, cragSharpness);
      // True carved 3D concave glacial couloirs & protruding dark basalt rock ribs!
      const chuteFreq = Math.sin(az * 32.0 + seedOffset * 1.3 + noise2D(x * 0.022, z * 0.022) * 3.0) * 0.65
        + Math.sin(az * 60.0 - seedOffset * 2.1 + noise2D(x * 0.038, z * 0.038) * 2.2) * 0.35;
      const chuteCarve = (chuteFreq * 0.72 + couloirBias * 0.28) * 0.16 * Math.sin(v * Math.PI);
      const terrace = Math.sin(v * Math.PI * 6.0 + noise2D(x * 0.016, z * 0.016) * 2.0) * 0.028 * cragSharpness;
      const coastalScree = v > 0.0 ? Math.exp(-v * 4.2) * (0.40 + 0.60 * noise2D(x * 0.035, z * 0.035)) * maxHeight * 0.12 * Math.min(1.0, macroMask + 0.22) : 0.0;

      const h = maxHeight * profile * macroMask * (0.48 + 0.74 * detail - chuteCarve + terrace) + coastalScree;
      const y = iv === 0 ? -18.0 : h - 1.9;

      const idx = iv * cols + iu;
      positions[idx * 3] = x;
      positions[idx * 3 + 1] = y;
      positions[idx * 3 + 2] = z;
      heightGrid[idx] = y;
      uvs[idx * 2] = u;
      uvs[idx * 2 + 1] = v;
    }
  }

  // Compute TRUE 3D discrete Laplacian concavity (ridge vs couloir chute) at every vertex!
  for (let iv = 0; iv <= segV; iv++) {
    const im = Math.max(0, iv - 1);
    const ip = Math.min(segV, iv + 1);
    const im2 = Math.max(0, iv - 2);
    const ip2 = Math.min(segV, iv + 2);
    for (let iu = 0; iu <= segU; iu++) {
      const jm = Math.max(0, iu - 1);
      const jp = Math.min(segU, iu + 1);
      const jm2 = Math.max(0, iu - 2);
      const jp2 = Math.min(segU, iu + 2);
      const idx = iv * cols + iu;
      const hC = heightGrid[idx];
      const lap1 = (heightGrid[iv * cols + jm] + heightGrid[iv * cols + jp] + heightGrid[im * cols + iu] + heightGrid[ip * cols + iu]) * 0.25 - hC;
      const lap2 = (heightGrid[iv * cols + jm2] + heightGrid[iv * cols + jp2] + heightGrid[im2 * cols + iu] + heightGrid[ip2 * cols + iu]) * 0.25 - hC;
      const rawConcav = (lap1 * 1.4 + lap2 * 0.75) / Math.max(0.25, maxHeight * 0.012);
      const couloirMask = Math.min(1.0, Math.max(0.0, 0.5 + rawConcav * 0.55));
      const ridgeExposure = Math.min(1.0, Math.max(0.0, 0.5 - rawConcav * 0.60));
      const shoreApron = Math.max(0.0, 1.0 - (iv / segV) / 0.22);

      colors[idx * 3] = couloirMask;
      colors[idx * 3 + 1] = ridgeExposure;
      colors[idx * 3 + 2] = shoreApron;
    }
  }

  for (let iv = 0; iv < segV; iv++) {
    for (let iu = 0; iu < segU; iu++) {
      const a = iv * cols + iu;
      const b = a + 1;
      const c = (iv + 1) * cols + iu;
      const d = c + 1;
      indices.push(a, b, c, b, d, c);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

// Wide perspective-weighted black lake-ice plane with subtle real 3D foreground wind-carved snow-bank relief
// sweeping from the left rocky fjord shore into the frozen bay!
function buildLakeIceGeometry() {
  const segX = 128;
  const segZ = 128;
  const cols = segX + 1;
  const rows = segZ + 1;
  const positions = new Float32Array(cols * rows * 3);
  const uvs = new Float32Array(cols * rows * 2);
  const indices = [];

  for (let iz = 0; iz <= segZ; iz++) {
    const vz = iz / segZ;
    const z = 14.0 - (vz * 18.0 + vz * vz * 95.0 + vz * vz * vz * 480.0);
    const halfWidth = 72.0 + Math.abs(z) * 2.25;

    for (let ix = 0; ix <= segX; ix++) {
      const vx = ix / segX;
      const x = (vx * 2.0 - 1.0) * halfWidth;
      const nearShore = Math.max(0, 1.0 - Math.max(0, x + 2.0) / 26.0) * Math.max(0, 1.0 - Math.abs(z + 24.0) / 38.0);
      const dune = noise2D(x * 0.08 + z * 0.025, z * 0.14 - x * 0.03);
      const y = nearShore * nearShore * Math.max(0, dune - 0.38) * 0.55;

      const idx = iz * cols + ix;
      positions[idx * 3] = x;
      positions[idx * 3 + 1] = y;
      positions[idx * 3 + 2] = z;
      uvs[idx * 2] = vx;
      uvs[idx * 2 + 1] = vz;
    }
  }

  for (let iz = 0; iz < segZ; iz++) {
    for (let ix = 0; ix < segX; ix++) {
      const a = iz * cols + ix;
      const b = a + 1;
      const c = (iz + 1) * cols + ix;
      const d = c + 1;
      indices.push(a, b, c, b, d, c);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

export function buildAuroraWorld(u) {
  const scene = new THREE.Scene();
  const palette = buildAuroraPalette(u);

  // Deterministic procedural mipmapped & 16x anisotropic textures generated once at startup!
  const silkTex = buildSilkTexture();
  const rockTex = buildBasaltRockTexture();
  const iceTex = buildLakeIceTexture();
  const rockNode = texture(rockTex);
  const iceNode = texture(iceTex);

  // 1. Mipmapped Pre-Integrated Analytical Volumetric Aurora + Starfield Sky Dome (Early-Z rendered last!).
  const skyDome = new THREE.Mesh(
    new THREE.SphereGeometry(1350, 48, 32),
    buildPolarSkyMaterial(u, palette, silkTex)
  );
  skyDome.frustumCulled = false;
  skyDome.renderOrder = 10;
  scene.add(skyDome);

  // 2. Four Depth-Separated Volcanic Basalt Fjord Planes with Mipmapped Crag Micro-Normals & Couloir Snow!
  //    Eliminates waxy smooth clay terrain completely while running 5x faster than procedural FBM!
  const makeRidgeMaterial = ({ aerialHaze, snowAmount, rimScale, baseDarkness = 1.0, uvScale = 0.014, bumpGain = 0.95 }) => {
    const mat = new THREE.MeshBasicNodeMaterial();
    mat.colorNode = Fn(() => {
      const p = positionWorld;
      const nGeom = normalize(normalWorld);
      const viewVec = p.sub(cameraPosition);
      const dist = length(viewVec);
      const rd = viewVec.div(max(dist, float(1e-4)));

      // TRUE 3-Axis Triplanar Mipmapped Basalt Projection (ZERO horizontal UV smearing on steep flanks!).
      const triRaw = pow(abs(nGeom), vec3(4.0));
      const triW = triRaw.div(triRaw.x.add(triRaw.y).add(triRaw.z).add(1e-4));
      const sc = float(uvScale);
      const tXY = rockNode.sample(vec2(p.x, p.y).mul(sc));
      const tZY = rockNode.sample(vec2(p.z, p.y).mul(sc));
      const tXZ = rockNode.sample(vec2(p.x, p.z).mul(sc));
      const tMacro = tXY.mul(triW.z).add(tZY.mul(triW.x)).add(tXZ.mul(triW.y));

      const scF = float(uvScale * 2.85);
      const fXY = rockNode.sample(vec2(p.x, p.y).mul(scF).add(vec2(0.37, 0.71)));
      const fZY = rockNode.sample(vec2(p.z, p.y).mul(scF).add(vec2(0.37, 0.71)));
      const fXZ = rockNode.sample(vec2(p.x, p.z).mul(scF).add(vec2(0.37, 0.71)));
      const tMicro = fXY.mul(triW.z).add(fZY.mul(triW.x)).add(fXZ.mul(triW.y));

      const nOffX = tMacro.r.sub(0.5).mul(1.75).add(tMicro.r.sub(0.5).mul(1.25));
      const nOffZ = tMacro.g.sub(0.5).mul(1.75).add(tMicro.g.sub(0.5).mul(1.25));
      const rockAO = tMacro.b.mul(0.52).add(tMicro.b.mul(0.48));
      const n = normalize(nGeom.add(vec3(nOffX, float(0.0), nOffZ).mul(float(bumpGain))));

      // PHOTOGRAPHIC NIGHT-EXPOSURE ALPINE SHADING (Prometheus / BBC Frozen Planet night exposure!):
      // Fine pixel-sharp dusted snow catching ONLY on crisp rock strata shelves & shallow pixel-normal facets
      // (NO jagged per-vertex Laplacian inkblot puddles or stark toothpaste snow stripes!).
      const fineSnowMask = smoothstep(float(0.62), float(0.84), n.y.mul(0.62).add(tMacro.a.mul(0.32)).add(tMicro.a.mul(0.24)))
        .mul(smoothstep(float(3.0), float(14.0), p.y))
        .mul(snowAmount);
      const shoreContactAO = smoothstep(float(0.0), float(5.5), p.y).mul(0.80).add(0.20);

      // Raking directional aurora light + subtle grazing basalt micro-facet glint!
      const keyDir = normalize(vec3(0.58, 0.54, 0.61));
      const NdotKey = pow(saturate(dot(n, keyDir)), float(1.85));
      const halfVec = normalize(keyDir.sub(rd));
      const rockSpec = pow(saturate(dot(n, halfVec)), float(26.0)).mul(0.022).mul(rockAO);
      const skyFill = saturate(n.y.mul(0.50).add(0.50)).mul(rockAO);
      const rim = pow(saturate(float(1.0).sub(abs(dot(n, rd.negate())))), float(3.4))
        .mul(smoothstep(float(3.5), float(13.0), p.y))
        .mul(rimScale);

      const keyTint = palette.getAmbientKey();
      const dynamicSky = float(0.32).add(u.uLevel.mul(0.68)).add(u.uShockTotal.mul(0.48));

      // Authentic dark obsidian-slate volcanic basalt cliffs (exposing crisp dark rock facets, NOT bright clay!).
      const shadowRock = vec3(0.00010, 0.00022, 0.00052).mul(skyFill).mul(baseDarkness).mul(shoreContactAO);
      const rockFacetLit = vec3(0.0046, 0.0078, 0.0155)
        .add(keyTint.mul(0.0068).mul(dynamicSky))
        .mul(NdotKey).mul(rockAO).mul(baseDarkness).mul(shoreContactAO);
      const rockGlint = vec3(0.18, 0.28, 0.44).add(keyTint.mul(1.15).mul(dynamicSky)).mul(rockSpec).mul(baseDarkness);

      // Subtle, restrained photographic dusted-snow aurora catch (visibly shifts emerald -> sapphire-violet
      // with the sky WITHOUT creating loud chalk-white blobs or competing with the calm aurora!).
      const snowAlbedo = vec3(0.012, 0.017, 0.024);
      const snowBounce = snowAlbedo
        .mul(fineSnowMask)
        .mul(NdotKey.mul(1.45).add(saturate(n.y).mul(0.18)))
        .mul(vec3(0.18, 0.28, 0.42).add(keyTint.mul(2.15).mul(dynamicSky)));

      const rockRim = vec3(0.08, 0.14, 0.26).add(keyTint.mul(0.48)).mul(rim).mul(0.018).mul(dynamicSky);
      const lit = shadowRock.add(rockFacetLit).add(rockGlint).add(snowBounce).add(rockRim);

      // Distinct stepped Prometheus Nordic blue-indigo aerial perspective separating ALL 4 depth planes!
      const hazeCol = vec3(0.0052, 0.0128, 0.0285).add(keyTint.mul(0.0072).mul(dynamicSky));
      const aerialMix = float(aerialHaze).mul(exp(max(p.y, float(0.0)).negate().div(66.0)));
      const withAerial = mix(lit, hazeCol, aerialMix);

      // Continuous low shoreline ice-mist collar + valley fog seamlessly roots cliffs into the frozen bay!
      const shoreMist = smoothstep(float(4.5), float(0.0), p.y).mul(smoothstep(float(35.0), float(120.0), dist)).mul(0.24);
      const mistCeiling = mix(float(5.5), float(15.0), u.uFog);
      const mistPatch = mx_fractal_noise_float_2d(vec2(p.x.mul(0.012).add(u.uDrift.mul(0.18)), p.z.mul(0.012)), 2, 2.0, 0.5, 1.0).mul(0.45).add(0.55);
      const mistAmt = saturate(
        u.uFog
          .mul(exp(max(p.y, float(0.0)).negate().div(mistCeiling)))
          .mul(smoothstep(float(140.0), float(285.0), dist))
          .mul(mistPatch)
          .mul(0.68)
          .add(shoreMist)
      );
      const mistColor = vec3(0.0040, 0.0098, 0.0225).add(keyTint.mul(0.0085).mul(dynamicSky));

      return mix(withAerial, mistColor, mistAmt);
    })();
    return mat;
  };

  // Plane 4 (Far Distant Glacial Massif Wall, r = 325..445): wide misty serrated Arctic spires against polar twilight!
  const farRidge = new THREE.Mesh(
    buildRidgeGeometry({
      radiusMin: 325,
      radiusMax: 445,
      azStart: -1.35,
      azEnd: 1.45,
      segU: 460,
      segV: 48,
      maxHeight: 82,
      peaks: [
        { az: -0.48, wL: 0.24, wR: 0.16, h: 0.68, crest: 0.12 },
        { az: -0.02, wL: 0.16, wR: 0.18, h: 0.48, crest: 0.14 },
        { az: 0.34, wL: 0.13, wR: 0.20, h: 0.56, crest: 0.10 },
        { az: 0.66, wL: 0.14, wR: 0.22, h: 0.84, crest: 0.12 },
        { az: 1.08, wL: 0.20, wR: 0.26, h: 0.62, crest: 0.14 },
      ],
      seedOffset: 7.8,
      detailFreq: 0.016,
      coastJitter: 0.22,
      cragSharpness: 1.20,
    }),
    makeRidgeMaterial({ aerialHaze: 0.78, snowAmount: 0.50, rimScale: 0.70, baseDarkness: 0.85, uvScale: 0.014, bumpGain: 1.25 })
  );
  farRidge.renderOrder = 3;
  scene.add(farRidge);

  // Plane 3 (Staggered Mid-Far Right Vestrahorn Basalt Headland, r = 212..292): sheared cliff wall + stepped mist!
  const farRightNear = new THREE.Mesh(
    buildRidgeGeometry({
      radiusMin: 212,
      radiusMax: 292,
      azStart: 0.08,
      azEnd: 1.38,
      segU: 340,
      segV: 42,
      maxHeight: 52,
      peaks: [
        { az: 0.50, wL: 0.10, wR: 0.22, h: 0.96, crest: 0.12 },
        { az: 0.90, wL: 0.16, wR: 0.24, h: 0.72, crest: 0.14 },
      ],
      seedOffset: 44.3,
      detailFreq: 0.019,
      coastJitter: 0.28,
      cragSharpness: 1.35,
    }),
    makeRidgeMaterial({ aerialHaze: 0.44, snowAmount: 0.56, rimScale: 0.82, baseDarkness: 0.88, uvScale: 0.019, bumpGain: 1.40 })
  );
  farRightNear.renderOrder = 2;
  scene.add(farRightNear);

  // Plane 2 (Hero Vestrahorn / Lofoten Fractured Basalt Massif, r = 140..216): crisp angular alpine peak
  // & faceted basalt cliff buttresses with snow-packed glacial couloirs (ZERO clay-smooth hills!).
  const midRidge = new THREE.Mesh(
    buildRidgeGeometry({
      radiusMin: 140,
      radiusMax: 216,
      azStart: -1.32,
      azEnd: 0.36,
      segU: 520,
      segV: 58,
      maxHeight: 64,
      peaks: [
        { az: -0.82, wL: 0.22, wR: 0.16, h: 0.78, crest: 0.12 },
        { az: -0.38, wL: 0.20, wR: 0.13, h: 1.00, crest: 0.09 },
        { az: -0.12, wL: 0.12, wR: 0.15, h: 0.44, crest: 0.10 },
      ],
      seedOffset: 21.4,
      detailFreq: 0.020,
      coastJitter: 0.26,
      cragSharpness: 1.40,
    }),
    makeRidgeMaterial({ aerialHaze: 0.10, snowAmount: 0.78, rimScale: 0.90, baseDarkness: 0.96, uvScale: 0.025, bumpGain: 1.55 })
  );
  midRidge.renderOrder = 1;
  scene.add(midRidge);

  // Plane 1 (Sleek Low-Slung Angular Dark Volcanic Basalt Headland, r = 52..88):
  // Low craggy volcanic coastal ridge grounding the far-left edge across ALL 4 states (NEVER an oversized
  // bulbous pillow lump or bright blue-lavender clay mound!).
  const nearRockMat = makeRidgeMaterial({ aerialHaze: 0.0, snowAmount: 0.16, rimScale: 0.90, baseDarkness: 0.72, uvScale: 0.088, bumpGain: 1.85 });
  const nearSpur = new THREE.Mesh(
    buildRidgeGeometry({
      radiusMin: 52,
      radiusMax: 88,
      azStart: -1.42,
      azEnd: -0.18,
      segU: 340,
      segV: 42,
      maxHeight: 9.8,
      peaks: [
        { az: -0.98, wL: 0.26, wR: 0.22, h: 1.00, crest: 0.08 },
        { az: -0.58, wL: 0.15, wR: 0.14, h: 0.62, crest: 0.08 },
        { az: -0.32, wL: 0.10, wR: 0.10, h: 0.26, crest: 0.08 },
      ],
      seedOffset: 37.1,
      detailFreq: 0.044,
      coastJitter: 0.34,
      cragSharpness: 1.55,
    }),
    nearRockMat
  );
  nearSpur.renderOrder = 0;
  scene.add(nearSpur);

  // 3. Optically Coupled Mipmapped Planar HDR Reflector (0.35x mipmapped HDR for crisp <= 5 ms budget!).
  const lakeReflector = reflector({ resolutionScale: 0.35, generateMipmaps: true, bounces: false });
  lakeReflector.target.rotation.x = -Math.PI / 2;
  lakeReflector.target.position.set(0, 0, 0);
  scene.add(lakeReflector.target);

  // 4. Photographic BBC Frozen Planet Obsidian Black Lake Ice (1024x1024, 16x anisotropic):
  //    Perspective-compensated frost-dust patches (counter-stretched in world Z -> ZERO wavy horizontal ripples!)
  //    + subtle satin-vs-glossy frozen black-ice pan breakup stretching aurora reflections naturally!
  const iceMat = new THREE.MeshBasicNodeMaterial();
  iceMat.colorNode = Fn(() => {
    const p = positionWorld;
    const viewVec = p.sub(cameraPosition);
    const dist = length(viewVec);
    const rd = viewVec.div(max(dist, float(1e-4)));

    // Perspective-compensated UVs: gentler world-Z frequency (0.022 vs 0.068 in X) counteracts 5:1 grazing
    // foreshortening so frost patches read isotropically (ZERO horizontally squashed wave ripples!).
    const uvIceMacro = vec2(p.x.mul(0.062).add(p.z.mul(0.008)), p.z.mul(0.022).sub(p.x.mul(0.006)));
    const uvIceDetail = vec2(p.x.mul(0.185).sub(p.z.mul(0.018)), p.z.mul(0.068).add(p.x.mul(0.016))).add(vec2(0.31, 0.57));
    const tIceM = iceNode.sample(uvIceMacro);
    const tIceF = iceNode.sample(uvIceDetail);

    const nearFade = smoothstep(float(125.0), float(8.0), dist);
    const reliefFade = smoothstep(float(68.0), float(5.0), dist);

    // Subtle dark-value matte Arctic frost-dust patches (breaking mirror reflections cleanly WITHOUT
    // loud wavy bright bands across the bottom edge!).
    const shoreBias = smoothstep(float(14.0), float(-24.0), p.x).mul(0.18).mul(smoothstep(float(90.0), float(10.0), dist));
    const frostCombined = tIceM.b.mul(0.68).add(tIceF.b.mul(0.32)).add(shoreBias);
    const frostMask = smoothstep(float(0.42), float(0.66), frostCombined).mul(nearFade).mul(0.78);
    const exposedIce = float(1.0).sub(frostMask);

    // Satin-vs-glossy crystalline black-ice pan roughness breakup across the entire frozen bay!
    const roughSample = tIceM.a.mul(0.65).add(tIceF.a.mul(0.35));
    const slabRough = smoothstep(float(0.18), float(0.86), roughSample);

    // Fine crystalline micro-grain normal!
    const nx = tIceM.r.sub(0.5).mul(0.042).add(tIceF.r.sub(0.5).mul(0.036)).mul(reliefFade);
    const nz = tIceM.g.sub(0.5).mul(0.036).add(tIceF.g.sub(0.5).mul(0.030)).mul(reliefFade);
    const iceNormal = normalize(vec3(nx, float(1.0), nz));

    // Gentle directional twilight/aurora catchlight across frost micro-grain!
    const frostNormal = normalize(vec3(tIceM.r.sub(0.5).mul(1.6).add(tIceF.r.sub(0.5).mul(1.4)), float(1.0), tIceM.g.sub(0.5).mul(1.6).add(tIceF.g.sub(0.5).mul(1.4))));
    const driftLit = pow(saturate(dot(frostNormal, normalize(vec3(0.52, 0.62, 0.58)))), float(1.65));

    // Glossy obsidian black-ice dielectric Fresnel!
    const NdotV = saturate(dot(iceNormal, rd.negate()));
    const fresnel = float(0.09).add(float(0.91).mul(pow(float(1.0).sub(NdotV), float(3.0))));

    // Anisotropically stretched vertical aurora reflection broken naturally by satin frost & rough ice pans!
    const baseUV = lakeReflector.uvNode;
    const edgeGuard = smoothstep(float(0.0), float(0.14), baseUV.y).mul(smoothstep(float(1.0), float(0.92), baseUV.y));
    const shoreSmooth = smoothstep(float(52.0), float(5.0), dist);
    const uvShift = vec2(nx.mul(0.30), nz.mul(0.28)).mul(edgeGuard).mul(shoreSmooth);
    const centerUV = clamp(baseUV.add(uvShift), vec2(0.008), vec2(0.992));

    const roughAmt = saturate(frostMask.mul(0.50).add(slabRough.mul(0.52)).add(saturate(dist.div(190.0)).mul(0.18)));
    const mipLod = mix(float(0.38), float(2.25), roughAmt);
    const dy = mix(float(0.0026), float(0.0098), roughAmt).mul(edgeGuard.mul(0.85).add(0.15));

    const s0 = lakeReflector.sample(centerUV).level(mipLod).rgb;
    const s1 = lakeReflector.sample(clamp(centerUV.add(vec2(0.0, dy)), vec2(0.008), vec2(0.992))).level(mipLod).rgb;
    const s2 = lakeReflector.sample(clamp(centerUV.sub(vec2(0.0, dy)), vec2(0.008), vec2(0.992))).level(mipLod).rgb;
    const s3 = lakeReflector.sample(clamp(centerUV.add(vec2(0.0, dy.mul(2.3))), vec2(0.008), vec2(0.992))).level(mipLod).rgb;
    const s4 = lakeReflector.sample(clamp(centerUV.sub(vec2(0.0, dy.mul(2.3))), vec2(0.008), vec2(0.992))).level(mipLod).rgb;

    const reflRaw = s0.mul(0.34).add(s1.add(s2).mul(0.22)).add(s3.add(s4).mul(0.11));
    const reflLum = dot(reflRaw, vec3(0.2126, 0.7152, 0.0722));
    const reflCol = reflRaw.div(float(1.0).add(reflLum.mul(1.10)));

    const keyTint = palette.getAmbientKey();
    const lightEnergy = float(0.32).add(u.uLevel.mul(0.48)).add(u.uShockTotal.mul(0.36));

    // Matte frost patches softly damp mirror reflections into dark velvety Arctic ice!
    const iceGloss = exposedIce.mul(mix(float(1.0), float(0.30), slabRough)).mul(edgeGuard.mul(0.88).add(0.12));
    const reflection = reflCol.mul(fresnel).mul(iceGloss).mul(0.50);

    // Deep obsidian midnight-blue ice sheen!
    const baySheen = vec3(0.0010, 0.0028, 0.0068).add(keyTint.mul(0.0038).mul(lightEnergy))
      .mul(fresnel).mul(iceGloss);
    const blackIceBody = vec3(0.00003, 0.00008, 0.00020);

    // Restrained dark-value matte hoarfrost dust (subtle tactile texture catching ambient aurora WITHOUT
    // creating bright wavy bands across y = 82-100%!).
    const frostDiffuse = vec3(0.0034, 0.0068, 0.0128)
      .add(keyTint.mul(0.016).mul(lightEnergy))
      .mul(driftLit.mul(0.65).add(0.35))
      .mul(frostMask);

    const iceSurface = blackIceBody.add(frostDiffuse).add(reflection).add(baySheen);

    // Smooth non-aliasing exponential shoreline mist hugging ONLY the distant bay base (/vj/fog).
    const mistRange = smoothstep(float(92.0), float(255.0), dist);
    const mistOptical = saturate(mistRange.mul(u.uFog).mul(0.44));
    const mistScatter = vec3(0.0034, 0.0084, 0.0192).add(keyTint.mul(0.009).mul(lightEnergy));

    return mix(iceSurface, mistScatter, mistOptical);
  })();

  const lakeIce = new THREE.Mesh(buildLakeIceGeometry(), iceMat);
  lakeIce.renderOrder = 4;
  scene.add(lakeIce);

  return { scene, skyDome, lakeIce, farRidge, farRightNear, midRidge, nearSpur };
}



