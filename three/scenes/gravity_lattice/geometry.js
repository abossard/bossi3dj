// Structural geometry kit and instanced architectural layout for Gravity Lattice.
// 3 bevelled structural slab profiles with explicit split chamfer normals, crevice AO, and edge wear,
// plus cleaved fractured basalt shards, beam-lit chasm dust quads, and the 3D tectonic datum ribbon.
import * as THREE from "three/webgpu";
import { BAND_COUNT, BAND_Y_MIN, BAND_Y_MAX } from "./control.js";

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

// Helper: builds a mesh from chamfered boxes/prisms with split normals, bevel mask, crevice AO, and edge wear.
function createProfileBuilder() {
  const positions = [];
  const normals = [];
  const uvs = [];
  const surfaceMask = []; // packed vec3(bevelMask, creviceAO, edgeWear) -> keeps total vertex buffers <= 8!
  const indices = [];

  // Project box-mapped planar UVs from face normal so every slab & shard face gets crisp distortion-free PBR textures!
  function projectUv(p, nx, ny, nz) {
    const ax = Math.abs(nx), ay = Math.abs(ny), az = Math.abs(nz);
    if (ax >= ay && ax >= az) return [p[2] + 0.5, p[1] + 0.5];
    if (ay >= ax && ay >= az) return [p[0] + 0.5, p[2] + 0.5];
    return [p[0] + 0.5, p[1] + 0.5];
  }

  function addTri(a, b, c, nx, ny, nz, bMask, aoA, aoB, aoC, wear) {
    const abx = b[0] - a[0], aby = b[1] - a[1], abz = b[2] - a[2];
    const acx = c[0] - a[0], acy = c[1] - a[1], acz = c[2] - a[2];
    const cx = aby * acz - abz * acy;
    const cy = abz * acx - abx * acz;
    const cz = abx * acy - aby * acx;
    const flip = cx * nx + cy * ny + cz * nz < 0;
    const v1 = flip ? c : b;
    const v2 = flip ? b : c;
    const a1 = flip ? aoC : aoB;
    const a2 = flip ? aoB : aoC;
    const len = Math.hypot(nx, ny, nz) || 1;
    const unx = nx / len, uny = ny / len, unz = nz / len;

    const base = positions.length / 3;
    const verts = [a, v1, v2];
    const aos = [aoA, a1, a2];
    for (let i = 0; i < 3; i++) {
      positions.push(verts[i][0], verts[i][1], verts[i][2]);
      normals.push(unx, uny, unz);
      const [uCoord, vCoord] = projectUv(verts[i], unx, uny, unz);
      uvs.push(uCoord, vCoord);
      surfaceMask.push(bMask, aos[i], wear);
    }
    indices.push(base, base + 1, base + 2);
  }

  function addQuad(a, b, c, d, nx, ny, nz, bMask, ao, wear) {
    addTri(a, b, c, nx, ny, nz, bMask, ao, ao, ao, wear);
    addTri(a, c, d, nx, ny, nz, bMask, ao, ao, ao, wear);
  }

  // Add a chamfered sub-box centered at (cx, cy, cz) with full size (sx, sy, sz) and bevel (bx, by, bz).
  function addChamferedBox(cx, cy, cz, sx, sy, sz, bx, by, bz, faceAO, bevelAO, wearScale, includeCorners = false) {
    const hx = sx * 0.5, hy = sy * 0.5, hz = sz * 0.5;
    const ix = Math.max(0.005, hx - bx);
    const iy = Math.max(0.005, hy - by);
    const iz = Math.max(0.005, hz - bz);

    const vx = (sxS, syS, szS) => [cx + sxS * hx, cy + syS * iy, cz + szS * iz];
    const vy = (sxS, syS, szS) => [cx + sxS * ix, cy + syS * hy, cz + szS * iz];
    const vz = (sxS, syS, szS) => [cx + sxS * ix, cy + syS * iy, cz + szS * hz];

    for (const s of [-1, 1]) {
      addQuad(vx(s, -1, -1), vx(s, -1, 1), vx(s, 1, 1), vx(s, 1, -1), s, 0, 0, 0.0, faceAO, 0.0);
    }
    for (const s of [-1, 1]) {
      addQuad(vy(-1, s, -1), vy(1, s, -1), vy(1, s, 1), vy(-1, s, 1), 0, s, 0, 0.0, faceAO * (s < 0 ? 0.72 : 0.96), 0.0);
    }
    for (const s of [-1, 1]) {
      addQuad(vz(-1, -1, s), vz(1, -1, s), vz(1, 1, s), vz(-1, 1, s), 0, 0, s, 0.0, faceAO, 0.0);
    }

    // 12 explicit 45-degree chamfer strips.
    for (const sxS of [-1, 1]) {
      for (const szS of [-1, 1]) {
        addQuad(vx(sxS, -1, szS), vz(sxS, -1, szS), vz(sxS, 1, szS), vx(sxS, 1, szS), sxS, 0, szS, 1.0, bevelAO, wearScale);
      }
    }
    for (const sxS of [-1, 1]) {
      for (const syS of [-1, 1]) {
        addQuad(vx(sxS, syS, -1), vy(sxS, syS, -1), vy(sxS, syS, 1), vx(sxS, syS, 1), sxS, syS, 0, 1.0, bevelAO, wearScale * 0.9);
      }
    }
    for (const szS of [-1, 1]) {
      for (const syS of [-1, 1]) {
        addQuad(vz(-1, syS, szS), vy(-1, syS, szS), vy(1, syS, szS), vz(1, syS, szS), 0, syS, szS, 1.0, bevelAO, wearScale * 0.9);
      }
    }

    if (includeCorners) {
      for (const sxS of [-1, 1]) {
        for (const syS of [-1, 1]) {
          for (const szS of [-1, 1]) {
            addTri(vx(sxS, syS, szS), vy(sxS, syS, szS), vz(sxS, syS, szS), sxS, syS, szS, 1.0, bevelAO, bevelAO, bevelAO, wearScale);
          }
        }
      }
    }
  }

  function finish() {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
    geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
    geo.setAttribute("aSurfaceMask", new THREE.Float32BufferAttribute(surfaceMask, 3));
    geo.setIndex(indices);
    return geo;
  }

  return { addTri, addQuad, addChamferedBox, finish };
}

// Profile 0: Stepped Basalt Monolith Slab (recessed shadow collar + crisp architectural bevels).
// Precision 4.8% bevels read as 15 cm masonry chamfers on 6 m monoliths, never chunky toy bricks (72 tris).
export function createSteppedBasaltSlab() {
  const b = createProfileBuilder();
  b.addChamferedBox(0.0, 0.08, 0.0, 0.96, 0.80, 0.94, 0.046, 0.024, 0.046, 0.96, 1.0, 0.72, false);
  b.addChamferedBox(0.0, -0.40, 0.0, 0.82, 0.20, 0.80, 0.028, 0.016, 0.028, 0.32, 0.45, 0.30, false);
  return b.finish();
}

// Profile 1: Flanged Blackened-Steel Rib / Channel Fascia (recessed dark structural web + crisp steel flange).
export function createFlangedSteelRib() {
  const b = createProfileBuilder();
  b.addChamferedBox(0.0, 0.0, -0.06, 0.70, 0.98, 0.78, 0.028, 0.018, 0.028, 0.30, 0.48, 0.42, false);
  b.addChamferedBox(0.0, 0.0, 0.30, 0.98, 0.96, 0.34, 0.042, 0.022, 0.032, 0.92, 1.0, 1.0, false);
  return b.finish();
}

// Profile 2: Cantilever Stepped L-Block with Architectural Scale Reveal (overhanging lintel + recessed gallery slot).
export function createCantileverNotchBlock() {
  const b = createProfileBuilder();
  b.addChamferedBox(0.06, 0.24, 0.0, 0.96, 0.48, 0.96, 0.044, 0.024, 0.044, 0.98, 1.0, 0.88, false);
  b.addChamferedBox(-0.10, -0.24, 0.0, 0.72, 0.50, 0.84, 0.036, 0.020, 0.036, 0.44, 0.60, 0.55, false);
  return b.finish();
}

// Profile 3: Split-Pillar Twin-Fin Monolith (deep central vertical shadow cleft dividing twin chamfered piers).
export function createSplitPillarBlock() {
  const b = createProfileBuilder();
  b.addChamferedBox(0.0, 0.0, -0.27, 0.94, 0.96, 0.36, 0.038, 0.020, 0.032, 0.95, 1.0, 0.85, false);
  b.addChamferedBox(0.0, 0.0, 0.27, 0.94, 0.96, 0.36, 0.038, 0.020, 0.032, 0.92, 1.0, 0.85, false);
  return b.finish();
}

// Multi-faceted Cleaved Irregular Basalt Chunk (24 irregular angular rock facets, 14 vertices).
// Reads as fractured volcanic stone splinters even in close-up Shot 2, never a raw tetrahedron or plain box!
export function createFracturedShardGeometry() {
  const b = createProfileBuilder();
  // Two staggered irregular polygonal rings + offset fractured top/bottom cleavage peaks (sculpted basalt chunk).
  const ringLo = [
    [-0.44, -0.34, -0.18],
    [ 0.12, -0.42, -0.36],
    [ 0.48, -0.26, -0.06],
    [ 0.32, -0.38,  0.34],
    [-0.18, -0.46,  0.38],
    [-0.48, -0.24,  0.14],
  ];
  const ringHi = [
    [-0.36,  0.22, -0.24],
    [ 0.18,  0.30, -0.28],
    [ 0.42,  0.18,  0.04],
    [ 0.20,  0.26,  0.36],
    [-0.24,  0.14,  0.32],
    [-0.38,  0.28,  0.06],
  ];
  const botApex = [-0.04, -0.58, 0.04];
  const topApex = [0.06, 0.54, -0.06];

  function addRockTri(pA, pB, pC, idx) {
    const abx = pB[0] - pA[0], aby = pB[1] - pA[1], abz = pB[2] - pA[2];
    const acx = pC[0] - pA[0], acy = pC[1] - pA[1], acz = pC[2] - pA[2];
    let nx = aby * acz - abz * acy;
    let ny = abz * acx - abx * acz;
    let nz = abx * acy - aby * acx;
    const mx = (pA[0] + pB[0] + pC[0]) / 3;
    const my = (pA[1] + pB[1] + pC[1]) / 3;
    const mz = (pA[2] + pB[2] + pC[2]) / 3;
    if (nx * mx + ny * my + nz * mz < 0) {
      nx = -nx; ny = -ny; nz = -nz;
    }
    const bevel = idx % 4 === 0 ? 0.65 : 0.10;
    const ao = 0.55 + (idx % 5) * 0.10;
    b.addTri(pA, pB, pC, nx, ny, nz, bevel, ao, ao, ao, bevel * 0.45);
  }

  for (let i = 0; i < 6; i++) {
    const j = (i + 1) % 6;
    // Lower fracture cap
    addRockTri(botApex, ringLo[j], ringLo[i], i * 4);
    // Side cleaved facets (alternating diagonal split for crisp natural rock fracture)
    addRockTri(ringLo[i], ringLo[j], ringHi[j], i * 4 + 1);
    addRockTri(ringLo[i], ringHi[j], ringHi[i], i * 4 + 2);
    // Upper sheared ridge cap
    addRockTri(topApex, ringHi[i], ringHi[j], i * 4 + 3);
  }
  return b.finish();
}

// Compute elevation band index 0..7 for a world Y coordinate.
function yToBand(y) {
  const norm = (y - BAND_Y_MIN) / (BAND_Y_MAX - BAND_Y_MIN);
  return Math.max(0, Math.min(BAND_COUNT - 1, Math.floor(norm * BAND_COUNT)));
}

// Build instanced data buckets for all 3 structural slab profiles, plus fractured shards and dust.
export function buildArchitectureLayout(seed = 201007) {
  const rand = mulberry32(seed);

  const buckets = [
    { pos: [], scale: [], meta: [], trait: [] }, // 0: Stepped Basalt Monolith
    { pos: [], scale: [], meta: [], trait: [] }, // 1: Flanged Blackened Steel Rib
    { pos: [], scale: [], meta: [], trait: [] }, // 2: Cantilever Stepped L-Block
    { pos: [], scale: [], meta: [], trait: [] }, // 3: Split-Pillar Twin-Fin Monolith
  ];

  const shardData = { pos: [], meta: [], kin: [] };
  const dustData = { pos: [], meta: [] };

  // 10 monumental stepped cathedral piers flanking an open ink-black central chasm (|x| >= 22 m).
  // All primary piers sit at z <= +2 m so cameras in Shots 0, 1, 2, 3 never clip geometry.
  const piers = [
    // Primary foreground twin cathedral monoliths framing central chasm x in [-22, +22]
    { cx: -36.5, cz: -18.0, wx: 24.0, wz: 28.0, yMin: -66, yMax: 246, tiers: 44, cols: 8, rows: 8, sign: -1, outerWing: false },
    { cx: 38.0, cz: -21.0, wx: 24.0, wz: 28.0, yMin: -66, yMax: 264, tiers: 46, cols: 8, rows: 8, sign: 1, outerWing: false },
    // Mid-corridor soaring canyon monoliths
    { cx: -43.5, cz: -64.0, wx: 26.0, wz: 28.0, yMin: -58, yMax: 274, tiers: 46, cols: 8, rows: 7, sign: -1, outerWing: false },
    { cx: 45.0, cz: -68.0, wx: 26.0, wz: 28.0, yMin: -58, yMax: 258, tiers: 44, cols: 8, rows: 7, sign: 1, outerWing: false },
    // Deep corridor sentinel piers (kept wider than primary inner cliffs so no bottom-center vanishing hotspot competes with datum!)
    { cx: -38.5, cz: -116.0, wx: 22.0, wz: 26.0, yMin: -48, yMax: 284, tiers: 42, cols: 7, rows: 6, sign: -1, outerWing: false },
    { cx: 40.0, cz: -122.0, wx: 22.0, wz: 26.0, yMin: -48, yMax: 296, tiers: 44, cols: 7, rows: 6, sign: 1, outerWing: false },
    // Recessed secondary cathedral buttresses tucked deeply behind primary piers (tall monolithic courses, not small waffle grids)
    { cx: -66.0, cz: -84.0, wx: 22.0, wz: 24.0, yMin: -24, yMax: 226, tiers: 22, cols: 4, rows: 4, sign: -1, outerWing: true },
    { cx: 68.0, cz: -88.0, wx: 22.0, wz: 24.0, yMin: -24, yMax: 234, tiers: 22, cols: 4, rows: 4, sign: 1, outerWing: true },
    // Deep high background monolith spires framing upper cathedral depth
    { cx: -58.0, cz: -146.0, wx: 24.0, wz: 24.0, yMin: 4, yMax: 268, tiers: 20, cols: 4, rows: 4, sign: -1, outerWing: true },
    { cx: 60.0, cz: -150.0, wx: 24.0, wz: 24.0, yMin: 4, yMax: 276, tiers: 20, cols: 4, rows: 4, sign: 1, outerWing: true },
  ];

  function pushSlab(bucketIdx, x, y, z, sx, sy, sz, cavity, canyonFace, fractureSeed, pierSign, matType, massClass, bayLayer, bandIdx) {
    const bk = buckets[bucketIdx];
    bk.pos.push(x, y, z);
    bk.scale.push(sx, sy, sz);
    bk.meta.push(cavity, canyonFace, fractureSeed, pierSign);
    bk.trait.push(matType, massClass, bayLayer, bandIdx);
  }

  for (let pIdx = 0; pIdx < piers.length; pIdx++) {
    const p = piers[pIdx];
    const tierH = (p.yMax - p.yMin) / p.tiers;
    const cellX = p.wx / p.cols;
    const cellZ = p.wz / p.rows;

    // 1. Add a deeply recessed dark blackened-steel structural spine inside each primary pier.
    // Exposed inside excavated voids when outer cladding slabs detach during drops!
    if (!p.outerWing) {
      const spineTiers = Math.floor(p.tiers / 2);
      const spineH = (p.yMax - p.yMin) / spineTiers;
      for (let st = 0; st < spineTiers; st++) {
        const sy = p.yMin + (st + 0.5) * spineH;
        const hNorm = st / spineTiers;
        const setback = hNorm > 0.76 ? 0.62 : hNorm > 0.48 ? 0.82 : 1.0;
        const insetX = p.cx - p.sign * (p.wx * setback * 0.22);
        const bandIdx = yToBand(sy);
        for (let rz = -1; rz <= 1; rz += 2) {
          pushSlab(
            1, // Flanged Steel Rib
            insetX, sy, p.cz + rz * p.wz * 0.24 * setback,
            cellX * 1.45, spineH * 1.02, cellZ * 1.35,
            0.16, 0.35, 0.0, p.sign, // fractureSeed=0 -> anchored structural spine!
            1.0, 0.0, Math.floor((sy + 80) / 28), bandIdx
          );
        }
      }
    }

    // 2. Outer cladding courses: interlocking basalt monoliths, steel ribs, and stepped architectural markers.
    for (let ty = 0; ty < p.tiers; ty++) {
      const hNorm = ty / p.tiers;
      const y = p.yMin + ty * tierH;
      const bandIdx = yToBand(y);
      const setback = hNorm > 0.76 ? 0.64 : hNorm > 0.48 ? 0.82 : 1.0;

      // Deep shadowed architectural gallery reveals every 10 tiers (strong 100+ m scale marker!)
      const galleryMod = ty % 10;
      const isGalleryRecess = galleryMod === 5;
      const isCorniceBelt = galleryMod === 4 || galleryMod === 6;
      const galleryIndent = isGalleryRecess ? 0.84 : 1.0;

      const bayLayer = Math.floor((y + 80.0) / 26.0);

      for (let ix = 0; ix < p.cols; ix++) {
        for (let iz = 0; iz < p.rows; iz++) {
          const isOuter = ix === 0 || ix === p.cols - 1 || iz === 0 || iz === p.rows - 1;
          const isSubLayer = ix === 1 || ix === p.cols - 2 || iz === 1 || iz === p.rows - 2;
          if (!isOuter && !isSubLayer) continue;

          const facingCanyon = (p.sign < 0 && ix >= p.cols - 2) || (p.sign > 0 && ix <= 1);
          const isCanyonFront = (p.sign < 0 && ix === p.cols - 1) || (p.sign > 0 && ix === 0);

          // Leave empty structural sockets behind detachable front canyon bays so detached slabs expose REAL VOIDS!
          const bayX = Math.floor((p.cx + ((ix + 0.5) / p.cols - 0.5) * p.wx) / 8.5);
          const bayY = Math.floor(y / 14.0);
          const bayZ = Math.floor((p.cz + ((iz + 0.5) / p.rows - 0.5) * p.wz) / 10.0);
          const clusterVal = chunkHash(bayX, bayY, bayZ);
          const slabRand = rand();

          if (!isOuter && facingCanyon && clusterVal > 0.52) {
            // Keep cavity behind detachable front bays hollow down to the dark recessed steel spine!
            continue;
          }

          const nx = (ix + 0.5) / p.cols - 0.5;
          const nz = (iz + 0.5) / p.rows - 0.5;

          const isFluteFin = (iz % 4 < 2);
          const isSteelMullionCol = (iz % 4 === 2);
          const ribProtrude = facingCanyon && isFluteFin ? 1.12 : 0.90;

          let x = p.cx + nx * p.wx * setback * ribProtrude * galleryIndent;
          const z = p.cz + nz * p.wz * setback * galleryIndent;
          // Enforce hard chasm clearance so towers never crowd Shot 2 camera corridor (|x| >= 21.5 m).
          if (Math.abs(x) < 22.0) x = Math.sign(x || p.sign) * 22.0;

          // Select from 4 distinct structural profiles and calibrated basalt vs blackened-steel material identity:
          let bucketIdx = 0;
          let matType = 0.0;
          if (isSteelMullionCol || (isGalleryRecess && facingCanyon) || (ty % 10 === 0 && isCanyonFront)) {
            bucketIdx = 1;
            matType = 1.0;
          } else if (isCorniceBelt || (isFluteFin && (ty + iz) % 5 === 0)) {
            bucketIdx = 2;
            matType = (ty % 2 === 0) ? 0.0 : 1.0;
          } else if (isFluteFin && (ty + ix + iz) % 3 === 0) {
            bucketIdx = 3;
            matType = (slabRand > 0.68) ? 1.0 : 0.0;
          } else {
            bucketIdx = 0;
            matType = (slabRand > 0.86) ? 1.0 : 0.0;
          }

          const sx = cellX * setback * (isFluteFin ? 1.06 : 0.90) * (0.95 + rand() * 0.09);
          const sz = cellZ * setback * (isFluteFin ? 1.06 : 0.88) * (0.95 + rand() * 0.09);
          const sy = tierH * (isGalleryRecess ? 0.80 : (isCorniceBelt ? 1.08 : 1.04)) * (0.97 + rand() * 0.06);

          // Analytic structural cavity AO (outer canyon ribs crisp, primary piers hold monumental girth)
          let cavity = isOuter ? (isFluteFin ? 0.96 : 0.58) : 0.22;
          if (!facingCanyon) cavity *= 0.36;
          if (isGalleryRecess) cavity *= 0.28;
          if (p.outerWing) cavity *= 0.44;
          cavity *= 0.52 + 0.48 * Math.min(1.0, (y + 54.0) / 130.0);

          const canyonFace = facingCanyon
            ? Math.max(0.0, 1.0 - Math.max(0.0, Math.abs(x) - 21.0) / 26.0)
            : 0.0;

          // Structured architectural bay fracture seed:
          // Selective bays on canyon-facing fronts detach cleanly on drop, excavating dark sockets!
          let fractureSeed = clusterVal * 0.66 + slabRand * 0.34;
          if (!facingCanyon) fractureSeed *= 0.22;
          else if (!isCanyonFront) fractureSeed *= 0.65;
          if (p.outerWing) fractureSeed *= 0.12;

          // Off-center mass inertia class:
          // 0.15..0.55 = massive slow-tumbling basalt monoliths
          // 0.55..1.00 = slimmer agile cantilevered steel/basalt ribs
          const massClass = bucketIdx === 1
            ? (0.58 + slabRand * 0.40)
            : bucketIdx === 2
              ? (0.40 + slabRand * 0.45)
              : (0.18 + slabRand * 0.46);

          pushSlab(
            bucketIdx,
            x, y, z,
            sx, sy, sz,
            Math.max(0.06, Math.min(1.0, cavity)),
            Math.max(0.0, Math.min(1.0, canyonFace)),
            Math.max(0.0, Math.min(1.0, fractureSeed)),
            p.sign,
            matType,
            massClass,
            bayLayer,
            bandIdx
          );

          // Spawn localized fractured basalt shards and beam-lit dust anchored directly to detachable canyon slots!
          if (!p.outerWing && isCanyonFront && fractureSeed > 0.50 && y > -42 && y < 195) {
            const shardCopies = fractureSeed > 0.72 ? 3 : 2;
            for (let sc = 0; sc < shardCopies && shardData.pos.length / 3 < 2400; sc++) {
              const jx = x - p.sign * (sx * 0.30 + rand() * 1.4);
              const jy = y + (rand() - 0.5) * sy * 1.1;
              const jz = z + (rand() - 0.5) * sz * 1.1;
              shardData.pos.push(jx, jy, jz);
              shardData.meta.push(canyonFace, Math.min(0.99, fractureSeed * (0.85 + rand() * 0.25)), p.sign, bandIdx);
              shardData.kin.push(
                0.65 + rand() * 1.65, // shard physical size (m)
                0.9 + rand() * 2.4,   // spin rate multiplier
                (rand() - 0.5) * 2.0, // lateral ejection angle
                matType > 0.5 ? 0.65 : 0.10 // shard steel/basalt mix
              );
            }
            // Fine sparkling basalt rock-dust motes (0.30..0.62 m) catching bright cobalt glint strictly inside the beam!
            const dustCopies = 3;
            for (let dc = 0; dc < dustCopies && dustData.pos.length / 3 < 2400; dc++) {
              const dx = x - p.sign * (sx * 0.25 + rand() * 7.5);
              const dy = y + (rand() - 0.5) * sy * 1.5;
              const dz = z + (rand() - 0.5) * sz * 1.5;
              dustData.pos.push(dx, dy, dz);
              dustData.meta.push(
                fractureSeed,
                p.sign,
                bandIdx,
                0.30 + rand() * 0.38
              );
            }
          }
        }
      }
    }
  }

  function packBucket(bk) {
    return {
      count: bk.pos.length / 3,
      basePos: new Float32Array(bk.pos),
      slabScale: new Float32Array(bk.scale),
      slabMeta: new Float32Array(bk.meta),
      slabTrait: new Float32Array(bk.trait),
    };
  }

  return {
    slabBuckets: buckets.map(packBucket),
    shards: {
      count: shardData.pos.length / 3,
      basePos: new Float32Array(shardData.pos),
      meta: new Float32Array(shardData.meta),
      kin: new Float32Array(shardData.kin),
    },
    dust: {
      count: dustData.pos.length / 3,
      basePos: new Float32Array(dustData.pos),
      meta: new Float32Array(dustData.meta),
    },
  };
}

// Wrap a base BufferGeometry with instanced attribute buffers into an InstancedBufferGeometry.
// Total vertex buffers = 8 (position, normal, uv, aSurfaceMask, aBasePos, aSlabScale, aSlabMeta, aSlabTrait) <= WebGPU maxVertexBuffers (8)!
export function buildInstancedSlabGeometry(baseGeo, bucket) {
  const inst = new THREE.InstancedBufferGeometry();
  inst.index = baseGeo.index;
  inst.attributes.position = baseGeo.attributes.position;
  inst.attributes.normal = baseGeo.attributes.normal;
  inst.attributes.uv = baseGeo.attributes.uv;
  inst.attributes.aSurfaceMask = baseGeo.attributes.aSurfaceMask;
  inst.instanceCount = bucket.count;

  const attrBasePos = new THREE.InstancedBufferAttribute(bucket.basePos, 3);
  const attrSlabScale = new THREE.InstancedBufferAttribute(bucket.slabScale, 3);
  const attrSlabMeta = new THREE.InstancedBufferAttribute(bucket.slabMeta, 4);
  const attrSlabTrait = new THREE.InstancedBufferAttribute(bucket.slabTrait, 4);
  inst.setAttribute("aBasePos", attrBasePos);
  inst.setAttribute("aSlabScale", attrSlabScale);
  inst.setAttribute("aSlabMeta", attrSlabMeta);
  inst.setAttribute("aSlabTrait", attrSlabTrait);

  return { inst, attrBasePos, attrSlabScale, attrSlabMeta, attrSlabTrait };
}

export function buildInstancedShardGeometry(baseGeo, shards) {
  const inst = new THREE.InstancedBufferGeometry();
  inst.index = baseGeo.index;
  inst.attributes.position = baseGeo.attributes.position;
  inst.attributes.normal = baseGeo.attributes.normal;
  inst.attributes.uv = baseGeo.attributes.uv;
  inst.attributes.aSurfaceMask = baseGeo.attributes.aSurfaceMask;
  inst.instanceCount = shards.count;

  const attrBasePos = new THREE.InstancedBufferAttribute(shards.basePos, 3);
  const attrMeta = new THREE.InstancedBufferAttribute(shards.meta, 4);
  const attrKin = new THREE.InstancedBufferAttribute(shards.kin, 4);
  inst.setAttribute("aBasePos", attrBasePos);
  inst.setAttribute("aShardMeta", attrMeta);
  inst.setAttribute("aShardKin", attrKin);

  return { inst, attrBasePos, attrMeta, attrKin };
}

export function buildInstancedDustGeometry(dust) {
  const quad = new THREE.PlaneGeometry(1, 1);
  const inst = new THREE.InstancedBufferGeometry();
  inst.index = quad.index;
  inst.attributes.position = quad.attributes.position;
  inst.attributes.uv = quad.attributes.uv;
  inst.instanceCount = dust.count;

  const attrBasePos = new THREE.InstancedBufferAttribute(dust.basePos, 3);
  const attrMeta = new THREE.InstancedBufferAttribute(dust.meta, 4);
  inst.setAttribute("aBasePos", attrBasePos);
  inst.setAttribute("aDustMeta", attrMeta);

  return { inst, attrBasePos, attrMeta };
}

// 3D tectonic datum plane geometry:
// ONE razor-thin optical light plane slicing the pitch-black chasm (no wireframe rectangle!).
//   - Role 0.0: Primary razor-thin transverse optical beam bridging the opposing towers cleanly (z = -30 m, x in [-22.8, +22.8])
//   - Role 1.0: Ultra-faint horizontal grazing-angle optical air sheet strictly inside the razor plane thickness,
//               visible only at oblique/steep angles (Shot 2 close-up & Shot 3 abyss) as a crisp edge trace along the walls.
export function createDatumGeometry() {
  const positions = [];
  const uvs = [];
  const roles = [];
  const indices = [];

  function appendPlane(w, h, segX, segY, role, mapPoint) {
    const base = positions.length / 3;
    for (let iy = 0; iy <= segY; iy++) {
      const v = iy / segY;
      for (let ix = 0; ix <= segX; ix++) {
        const u = ix / segX;
        const [px, py, pz] = mapPoint(u, v, w, h);
        positions.push(px, py, pz);
        uvs.push(u, v);
        roles.push(role);
      }
    }
    const stride = segX + 1;
    for (let iy = 0; iy < segY; iy++) {
      for (let ix = 0; ix < segX; ix++) {
        const a = base + iy * stride + ix;
        const b = a + 1;
        const c = a + stride;
        const d = c + 1;
        indices.push(a, c, b, b, c, d);
      }
    }
  }

  // ONE clean razor-thin transverse optical blade bridging the chasm between the twin cathedral piers (z = -30 m).
  // Spans x in [-27.0, +27.0] so depthTest cleanly embeds both ends into the left and right cliffs with zero mid-air gap!
  appendPlane(54.0, 4.4, 48, 8, 0.0, (u, v, w, h) => [
    (u - 0.5) * w,
    (v - 0.5) * h,
    -30.0,
  ]);

  // Subtle horizontal focal veil strictly along the leading chasm plane (z in [-33, -27], x in [-26.5, +26.5])
  // so Shot 3 looking straight down sees one crisp horizontal cobalt laser line bridging the black abyss!
  appendPlane(53.0, 5.2, 36, 8, 1.0, (u, v, w, h) => [
    (u - 0.5) * w,
    0.0,
    -30.0 + (v - 0.5) * h,
  ]);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setAttribute("aDatumRole", new THREE.Float32BufferAttribute(roles, 1));
  geo.setIndex(indices);
  return geo;
}
