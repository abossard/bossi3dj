// Procedural geometry builders for Gravity Lattice:
// 1. 44-triangle chamfered monolithic slab with exact outward CCW winding and bevel mask attribute.
// 2. 32,768 GPU-instanced slabs organized into soaring stepped brutalist cathedral piers.
import * as THREE from "three/webgpu";

export const INSTANCE_COUNT = 32768;

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function chunkHash(x, y, z) {
  const s = Math.sin(x * 12.9898 + y * 78.233 + z * 37.719) * 43758.5453;
  return s - Math.floor(s);
}

// Build a unit [-0.5, 0.5]^3 chamfered monolithic block (6 main faces + 12 edge chamfers + 8 corner bevels = 44 tris).
// Split normals per face/bevel keep main stone faces razor-flat while giving every chamfer crisp 45-deg specular catch.
export function createChamferedSlabGeometry(bx = 0.085, by = 0.042, bz = 0.085) {
  const hx = 0.5 - bx;
  const hy = 0.5 - by;
  const hz = 0.5 - bz;

  const positions = [];
  const normals = [];
  const bevelMask = [];
  const indices = [];

  const vx = (sx, sy, sz) => [sx * 0.5, sy * hy, sz * hz];
  const vy = (sx, sy, sz) => [sx * hx, sy * 0.5, sz * hz];
  const vz = (sx, sy, sz) => [sx * hx, sy * hy, sz * 0.5];

  function addTri(a, b, c, nx, ny, nz, bMask) {
    const abx = b[0] - a[0], aby = b[1] - a[1], abz = b[2] - a[2];
    const acx = c[0] - a[0], acy = c[1] - a[1], acz = c[2] - a[2];
    const cx = aby * acz - abz * acy;
    const cy = abz * acx - abx * acz;
    const cz = abx * acy - aby * acx;
    const flip = cx * nx + cy * ny + cz * nz < 0;
    const v1 = flip ? c : b;
    const v2 = flip ? b : c;
    const len = Math.hypot(nx, ny, nz) || 1;
    const unx = nx / len, uny = ny / len, unz = nz / len;

    const base = positions.length / 3;
    for (const v of [a, v1, v2]) {
      positions.push(v[0], v[1], v[2]);
      normals.push(unx, uny, unz);
      bevelMask.push(bMask);
    }
    indices.push(base, base + 1, base + 2);
  }

  function addQuad(a, b, c, d, nx, ny, nz, bMask) {
    addTri(a, b, c, nx, ny, nz, bMask);
    addTri(a, c, d, nx, ny, nz, bMask);
  }

  // 6 flat architectural faces (bevelMask = 0.0)
  for (const sx of [-1, 1]) {
    addQuad(vx(sx, -1, -1), vx(sx, -1, 1), vx(sx, 1, 1), vx(sx, 1, -1), sx, 0, 0, 0.0);
  }
  for (const sy of [-1, 1]) {
    addQuad(vy(-1, sy, -1), vy(1, sy, -1), vy(1, sy, 1), vy(-1, sy, 1), 0, sy, 0, 0.0);
  }
  for (const sz of [-1, 1]) {
    addQuad(vz(-1, -1, sz), vz(1, -1, sz), vz(1, 1, sz), vz(-1, 1, sz), 0, 0, sz, 0.0);
  }

  // 12 chamfered edge strips (bevelMask = 1.0)
  // 4 vertical edges (X-Z)
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      addQuad(
        vx(sx, -1, sz), vz(sx, -1, sz), vz(sx, 1, sz), vx(sx, 1, sz),
        sx, 0, sz, 1.0
      );
    }
  }
  // 4 horizontal X-Y edges
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) {
      addQuad(
        vx(sx, sy, -1), vy(sx, sy, -1), vy(sx, sy, 1), vx(sx, sy, 1),
        sx, sy, 0, 1.0
      );
    }
  }
  // 4 horizontal Z-Y edges
  for (const sz of [-1, 1]) {
    for (const sy of [-1, 1]) {
      addQuad(
        vz(-1, sy, sz), vy(-1, sy, sz), vy(1, sy, sz), vz(1, sy, sz),
        0, sy, sz, 1.0
      );
    }
  }

  // 8 corner bevel triangles (bevelMask = 1.0)
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) {
      for (const sz of [-1, 1]) {
        addTri(vx(sx, sy, sz), vy(sx, sy, sz), vz(sx, sy, sz), sx, sy, sz, 1.0);
      }
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute("aBevelMask", new THREE.Float32BufferAttribute(bevelMask, 1));
  geo.setIndex(indices);
  return geo;
}

// Organize 32,768 chamfered monolithic vertical slabs into 10 monumental stepped cathedral piers
// flanking a wide ink-black central sky canyon. Outer flanks stay deeply tucked behind the primary
// piers so no detached grey tile patch enters the lower-left or outer corners.
export function buildMacroArchitecturalInstances() {
  const rand = mulberry32(201007);
  const basePos = new Float32Array(INSTANCE_COUNT * 3);
  const slabScale = new Float32Array(INSTANCE_COUNT * 3);
  const slabMeta = new Float32Array(INSTANCE_COUNT * 4); // [cavityAO, canyonFace, fractureSeed, pierSign]
  const slabTrait = new Float32Array(INSTANCE_COUNT * 4); // [albedoTone, debrisTier, bayLayer, ledgeOcc]

  const piers = [
    // Primary foreground twin cathedral monolith piers framing central chasm x in [-23, +23]
    { cx: -38.5, cz: -16.0, wx: 25.0, wz: 28.0, yMin: -66, yMax: 242, tiers: 46, cols: 9, rows: 8, sign: -1, primary: 1.0, outerWing: false },
    { cx: 40.5, cz: -20.0, wx: 25.0, wz: 28.0, yMin: -66, yMax: 266, tiers: 50, cols: 9, rows: 8, sign: 1, primary: 1.0, outerWing: false },
    // Mid-corridor soaring canyon monoliths
    { cx: -45.0, cz: -64.0, wx: 26.0, wz: 26.0, yMin: -58, yMax: 274, tiers: 48, cols: 8, rows: 7, sign: -1, primary: 0.92, outerWing: false },
    { cx: 47.0, cz: -70.0, wx: 26.0, wz: 26.0, yMin: -58, yMax: 256, tiers: 46, cols: 8, rows: 7, sign: 1, primary: 0.92, outerWing: false },
    // Deep corridor sentinel piers narrowing the distant chasm
    { cx: -33.5, cz: -118.0, wx: 22.0, wz: 24.0, yMin: -48, yMax: 285, tiers: 46, cols: 7, rows: 7, sign: -1, primary: 0.82, outerWing: false },
    { cx: 34.5, cz: -124.0, wx: 22.0, wz: 24.0, yMin: -48, yMax: 298, tiers: 48, cols: 7, rows: 7, sign: 1, primary: 0.82, outerWing: false },
    // Recessed secondary cathedral buttresses tucked deeply behind primary piers (no stray foreground corner patch!)
    { cx: -66.0, cz: -84.0, wx: 22.0, wz: 24.0, yMin: -20, yMax: 235, tiers: 42, cols: 7, rows: 7, sign: -1, primary: 0.55, outerWing: true },
    { cx: 68.0, cz: -88.0, wx: 22.0, wz: 24.0, yMin: -20, yMax: 245, tiers: 42, cols: 7, rows: 7, sign: 1, primary: 0.55, outerWing: true },
    // Deep high background monolith spires framing upper cathedral depth
    { cx: -58.0, cz: -146.0, wx: 24.0, wz: 24.0, yMin: 10, yMax: 275, tiers: 40, cols: 7, rows: 6, sign: -1, primary: 0.48, outerWing: true },
    { cx: 60.0, cz: -152.0, wx: 24.0, wz: 24.0, yMin: 10, yMax: 285, tiers: 40, cols: 7, rows: 6, sign: 1, primary: 0.48, outerWing: true },
  ];

  let cursor = 0;

  for (let pIdx = 0; pIdx < piers.length && cursor < INSTANCE_COUNT; pIdx++) {
    const p = piers[pIdx];
    const tierH = (p.yMax - p.yMin) / p.tiers;
    const cellX = p.wx / p.cols;
    const cellZ = p.wz / p.rows;

    for (let ty = 0; ty < p.tiers && cursor < INSTANCE_COUNT; ty++) {
      const hNorm = ty / p.tiers;
      const y = p.yMin + ty * tierH;

      // Monumental stepped architectural setbacks as piers soar toward infinity
      const setback = hNorm > 0.76 ? 0.62 : hNorm > 0.48 ? 0.82 : 1.0;

      // Deep shadowed architectural gallery reveals every 12 tiers (strong mega-scale floor cue!)
      const galleryMod = ty % 12;
      const isGalleryRecess = galleryMod === 6;
      const isUnderLedge = galleryMod === 5;
      const galleryIndent = isGalleryRecess ? 0.86 : 1.0;

      // Discrete bay layer index for bold cantilevered tectonic shear strata in build
      const bayLayer = Math.floor((y + 80.0) / 30.0);

      for (let ix = 0; ix < p.cols && cursor < INSTANCE_COUNT; ix++) {
        for (let iz = 0; iz < p.rows && cursor < INSTANCE_COUNT; iz++) {
          const isOuter = ix === 0 || ix === p.cols - 1 || iz === 0 || iz === p.rows - 1;
          const isSubLayer = ix === 1 || ix === p.cols - 2 || iz === 1 || iz === p.rows - 2;
          if (!isOuter && !isSubLayer) continue;

          const nx = (ix + 0.5) / p.cols - 0.5;
          const nz = (iz + 0.5) / p.rows - 0.5;

          // Broad monumental vertical architectural ribs (grouped in pairs so 240px silhouette reads bold!)
          const facingCanyon = (p.sign < 0 && ix >= p.cols - 2) || (p.sign > 0 && ix <= 1);
          const isCanyonFront = (p.sign < 0 && ix === p.cols - 1) || (p.sign > 0 && ix === 0);
          const isFluteFin = (iz % 4 < 2);
          const ribProtrude = facingCanyon && isFluteFin ? 1.18 : 0.90;

          const x = p.cx + nx * p.wx * setback * ribProtrude * galleryIndent;
          const z = p.cz + nz * p.wz * setback * galleryIndent;

          // Interlocking monolithic vertical slabs (sy > sx -> soaring cathedral ribs)
          const sx = cellX * setback * (isFluteFin ? 1.04 : 0.84) * (0.94 + rand() * 0.10);
          const sz = cellZ * setback * (isFluteFin ? 1.04 : 0.82) * (0.94 + rand() * 0.10);
          const sy = tierH * (isGalleryRecess ? 0.82 : (1.03 + (isFluteFin ? 0.10 : -0.02))) * (0.96 + rand() * 0.08);

          // Analytic Cavity AO: canyon-facing ribs catch crisp key, outer non-canyon flanks stay deeply shadowed
          let cavity = isOuter ? (isFluteFin ? 0.98 : 0.46) : 0.18;
          if (!facingCanyon) cavity *= 0.28;
          if (isGalleryRecess) cavity *= 0.30;
          if (p.outerWing) cavity *= 0.40;
          cavity *= 0.52 + 0.48 * Math.min(1.0, (y + 52.0) / 130.0);

          const canyonDist = Math.abs(x);
          const canyonFace = facingCanyon
            ? Math.max(0.0, 1.0 - Math.max(0.0, canyonDist - 21.0) / 25.0)
            : 0.0;

          // Structured architectural bay fracture seeds:
          // Selective bays shear cleanly as heavy hero blocks or fast-trailing rib splinters
          // while leaving intact core ribs and wide black canyon gaps between detached blocks.
          const bayX = Math.floor(x / 9.0);
          const bayY = Math.floor(y / 16.0);
          const bayZ = Math.floor(z / 11.0);
          const clusterVal = chunkHash(bayX, bayY, bayZ);
          const slabRand = rand();

          // Gate debris mainly to inner canyon outer/sub ribs so detached blocks feel excavated from piers
          let fractureSeed = clusterVal * 0.62 + slabRand * 0.38;
          if (!facingCanyon) fractureSeed *= 0.32;
          else if (!isCanyonFront) fractureSeed *= 0.72;
          if (p.outerWing) fractureSeed *= 0.15;

          // Tiered debris role:
          // ~0.70..1.0 = fast-trailing smaller architectural fin shards (spreads motion hierarchy)
          // ~0.25..0.70 = heavy slow-tumbling hero monolith blocks
          // ~0.00..0.25 = anchored structural core (stays locked or subtly recoils)
          const debrisTier = isFluteFin
            ? (0.55 + slabRand * 0.45)
            : (0.18 + slabRand * 0.52);

          // Subtle architectural cast-stone albedo tone variation per slab
          const albedoTone = 0.72 + chunkHash(ix + pIdx * 13, ty, iz * 7) * 0.52;
          const ledgeOcc = isUnderLedge ? 0.48 : (isGalleryRecess ? 0.38 : 1.0);

          const i3 = cursor * 3;
          basePos[i3] = x;
          basePos[i3 + 1] = y;
          basePos[i3 + 2] = z;

          slabScale[i3] = sx;
          slabScale[i3 + 1] = sy;
          slabScale[i3 + 2] = sz;

          const i4 = cursor * 4;
          slabMeta[i4] = Math.max(0.08, Math.min(1.0, cavity));
          slabMeta[i4 + 1] = Math.max(0.0, Math.min(1.0, canyonFace));
          slabMeta[i4 + 2] = Math.max(0.0, Math.min(1.0, fractureSeed));
          slabMeta[i4 + 3] = p.sign;

          slabTrait[i4] = albedoTone;
          slabTrait[i4 + 1] = debrisTier;
          slabTrait[i4 + 2] = bayLayer;
          slabTrait[i4 + 3] = ledgeOcc;

          cursor++;
        }
      }
    }
  }

  // Fill remaining instances into deep recessed core shafts of the primary/mid piers
  while (cursor < INSTANCE_COUNT) {
    const p = piers[cursor % 6];
    const hNorm = rand();
    const y = -45 + hNorm * 285;
    const x = p.cx + (rand() - 0.5) * p.wx * 0.65;
    const z = p.cz + (rand() - 0.5) * p.wz * 0.65;
    const i3 = cursor * 3;
    basePos[i3] = x;
    basePos[i3 + 1] = y;
    basePos[i3 + 2] = z;
    slabScale[i3] = 1.6 + rand() * 1.6;
    slabScale[i3 + 1] = 4.6 + rand() * 4.8;
    slabScale[i3 + 2] = 1.6 + rand() * 1.6;
    const i4 = cursor * 4;
    slabMeta[i4] = 0.14 + rand() * 0.24;
    slabMeta[i4 + 1] = Math.max(0.0, 1.0 - Math.max(0.0, Math.abs(x) - 21.0) / 36.0) * 0.45;
    slabMeta[i4 + 2] = rand() * 0.35;
    slabMeta[i4 + 3] = p.sign;

    slabTrait[i4] = 0.72 + rand() * 0.45;
    slabTrait[i4 + 1] = 0.25 + rand() * 0.35;
    slabTrait[i4 + 2] = Math.floor((y + 80.0) / 26.0);
    slabTrait[i4 + 3] = 0.85;
    cursor++;
  }

  return { basePos, slabScale, slabMeta, slabTrait };
}
