// Structural geometry kit and 70/20/10 monumental architectural layout for Gravity Lattice.
// Fixed-capacity InstancedBufferGeometry pools (<= 8 vertex buffers each):
//   0: Colossal tower-scale basalt megaslabs + distant silhouette pylons (70% primary massing)
//   1: Continuous machined blackened-steel structural spines & belt girders (primary steel skeleton)
//   2: Cantilevered mid-scale floor bands (20% secondary massing, shear-driven slide & void opening)
//   3: Rigid multi-slab breakaway architectural clusters (20% secondary massing, staggered ballistic calving)
//   4: Dense fine-grain instanced cladding slabs mounted on megaslabs & cantilevers (10% tertiary scale)
//   + Angular multi-faceted stone & steel impact shards, datum-lit chasm dust, and 3D living datum sheet.
import * as THREE from "three/webgpu";
import { BAND_COUNT, DATUM_Y_MAX, DATUM_Y_MIN, WAVE_COUNT, WAVE_MAX_DROP } from "./control.js";

export const DATUM_SEAM_BOUNDS = Object.freeze({
  xMin: -27.0,
  xMax: 27.0,
  primaryZ: -30.0,
  echoZ: -62.0,
  abyssZMin: -86.0,
  abyssZMax: -18.0,
  primaryHeight: 10.0,
  echoHeight: 8.0,
  yMin: DATUM_Y_MIN - 6.0,
  yMax: DATUM_Y_MAX + 12.0,
});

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

function clamp(x, lo, hi) {
  return x < lo ? lo : x > hi ? hi : x;
}

function fractNum(x) {
  return x - Math.floor(x);
}

function smoothstepNum(edge0, edge1, x) {
  const t = clamp((x - edge0) / Math.max(1e-6, edge1 - edge0), 0.0, 1.0);
  return t * t * (3.0 - 2.0 * t);
}

// Smooth static per-instance headroom scale so falling monoliths accelerate continuously down through
// the visible chasm into a deep lower rubble shelf (-112..-72 m) with ZERO mid-chasm hovering clutter!
export function computeHeadroomFallScale(restY, seed, waveIdx) {
  const w = clamp(Math.round(waveIdx), 0, WAVE_COUNT - 1);
  const maxDrop = WAVE_MAX_DROP[w];
  const shelfY = -112.0 + fractNum(seed * 37.13) * 40.0;
  const avail = Math.max(96.0, restY - shelfY);
  return clamp(avail / Math.max(1.0, maxDrop), 0.56, 1.0);
}

// Helper: builds a mesh from chamfered boxes/prisms with split normals, bevel mask, crevice AO, and edge wear.
function createProfileBuilder() {
  const positions = [];
  const normals = [];
  const uvs = [];
  const surfaceMask = []; // packed vec3(bevelMask, creviceAO, edgeWear) -> keeps total vertex buffers <= 8!
  const indices = [];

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
      addQuad(vy(-1, s, -1), vy(1, s, -1), vy(1, s, 1), vy(-1, s, 1), 0, s, 0, 0.0, faceAO * (s < 0 ? 0.68 : 0.96), 0.0);
    }
    for (const s of [-1, 1]) {
      addQuad(vz(-1, -1, s), vz(1, -1, s), vz(1, 1, s), vz(-1, 1, s), 0, 0, s, 0.0, faceAO, 0.0);
    }

    // 12 explicit 45-degree chamfer strips catching directional specular highlights.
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

// Profile 0: Colossal Stepped Basalt Monolith Megaslab (70% primary massing).
// Razor-sharp monumental cliff buttress with deep multi-tier architectural shadow reveals & fluted vertical ribs
// (tight 10 cm-equivalent chamfers, never soft rounded toy boxes!).
export function createMonolithMegaslab() {
  const b = createProfileBuilder();
  // Core colossal cliff shaft
  b.addChamferedBox(0.0, 0.0, 0.0, 0.90, 0.94, 0.92, 0.011, 0.007, 0.011, 0.90, 1.0, 0.65, true);
  // Three deep-stepped horizontal brutalist cornice ledges with shadowed soffits (proves 15-story scale!)
  b.addChamferedBox(0.0, 0.34, 0.0, 0.98, 0.14, 0.98, 0.010, 0.006, 0.010, 0.96, 1.0, 0.80, true);
  b.addChamferedBox(0.0, -0.02, 0.0, 0.96, 0.16, 0.96, 0.010, 0.006, 0.010, 0.92, 1.0, 0.72, true);
  b.addChamferedBox(0.0, -0.38, 0.0, 0.80, 0.14, 0.82, 0.009, 0.006, 0.009, 0.32, 0.48, 0.35, true);
  return b.finish();
}

// Profile 1: Machined Blackened-Steel Structural Spine / H-Beam Column.
// Deep recessed structural web flanked by razor-sharp chamfered twin steel flanges.
export function createMachinedSteelSpine() {
  const b = createProfileBuilder();
  b.addChamferedBox(0.0, 0.0, 0.0, 0.50, 0.98, 0.66, 0.010, 0.006, 0.010, 0.30, 0.50, 0.55, true);
  b.addChamferedBox(0.0, 0.0, 0.36, 0.96, 0.98, 0.22, 0.016, 0.008, 0.012, 0.95, 1.0, 1.0, true);
  b.addChamferedBox(0.0, 0.0, -0.36, 0.96, 0.98, 0.22, 0.016, 0.008, 0.012, 0.92, 1.0, 1.0, true);
  return b.finish();
}

// Profile 2: Cantilevered Mid-Scale Architectural Floor Band (20% secondary massing).
// Razor-crisp stepped multi-plate architectural bridge deck with deeply coffered structural soffit ribs
// (eliminates smooth flat undersides completely!).
export function createCantileverFloorDeck() {
  const b = createProfileBuilder();
  // Crisp thin overhanging upper deck slab
  b.addChamferedBox(0.02, 0.34, 0.0, 0.98, 0.24, 0.96, 0.012, 0.008, 0.012, 0.98, 1.0, 0.90, true);
  // Deep recessed shadow gallery slot
  b.addChamferedBox(-0.04, 0.06, 0.0, 0.78, 0.24, 0.86, 0.010, 0.008, 0.010, 0.24, 0.40, 0.35, true);
  // Stepped mid structural plate
  b.addChamferedBox(0.00, -0.18, 0.0, 0.90, 0.20, 0.92, 0.012, 0.008, 0.012, 0.82, 0.96, 0.85, true);
  // Coffered deep-shadow underside structural girders (two clean recessed ribs, zero smooth underside!)
  b.addChamferedBox(-0.04, -0.38, -0.26, 0.82, 0.20, 0.22, 0.010, 0.008, 0.010, 0.56, 0.78, 0.72, true);
  b.addChamferedBox(-0.04, -0.38,  0.26, 0.82, 0.20, 0.22, 0.010, 0.008, 0.010, 0.56, 0.78, 0.72, true);
  return b.finish();
}

// Profile 3: Rigid Multi-Slab Breakaway Architectural Cluster (20% secondary massing).
// Sculpted angular brutalist 5-slab fractured assembly with razor-crisp architectural chamfers (never soft pillows!).
export function createRigidClusterAssembly() {
  const b = createProfileBuilder();
  b.addChamferedBox(0.0, 0.04, 0.0, 0.78, 0.62, 0.76, 0.012, 0.009, 0.012, 0.94, 1.0, 0.82, true);
  b.addChamferedBox(0.14, 0.36, -0.10, 0.68, 0.26, 0.62, 0.011, 0.008, 0.011, 0.98, 1.0, 0.92, true);
  b.addChamferedBox(-0.14, -0.34, 0.14, 0.60, 0.28, 0.56, 0.011, 0.008, 0.011, 0.68, 0.88, 0.75, true);
  b.addChamferedBox(0.28, -0.06, 0.26, 0.36, 0.74, 0.34, 0.010, 0.008, 0.010, 0.90, 1.0, 0.96, true);
  b.addChamferedBox(-0.26, 0.16, -0.26, 0.40, 0.52, 0.38, 0.010, 0.008, 0.010, 0.50, 0.74, 0.68, true);
  return b.finish();
}

// Profile 4: Fine-Grain Instanced Architectural Scale Mullion / Louver Fin (10% tertiary scale detail).
export function createFineCladdingModule() {
  const b = createProfileBuilder();
  b.addChamferedBox(0.0, 0.0, 0.0, 0.94, 0.88, 0.94, 0.016, 0.010, 0.016, 0.90, 1.0, 0.80, true);
  return b.finish();
}

// Angular Multi-Faceted Cleaved Basalt & Steel Impact Shard (24 irregular angular facets).
export function createFracturedShardGeometry() {
  const b = createProfileBuilder();
  const ringLo = [
    [-0.46, -0.32, -0.20],
    [ 0.14, -0.44, -0.38],
    [ 0.50, -0.24, -0.06],
    [ 0.34, -0.38,  0.36],
    [-0.20, -0.46,  0.40],
    [-0.50, -0.22,  0.16],
  ];
  const ringHi = [
    [-0.38,  0.24, -0.26],
    [ 0.20,  0.32, -0.30],
    [ 0.44,  0.20,  0.04],
    [ 0.22,  0.28,  0.38],
    [-0.26,  0.16,  0.34],
    [-0.40,  0.30,  0.06],
  ];
  const botApex = [-0.04, -0.60, 0.04];
  const topApex = [0.08, 0.56, -0.06];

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
    const ao = 0.62 + (idx % 4) * 0.11;
    b.addTri(pA, pB, pC, nx, ny, nz, bevel, ao, ao, ao, bevel * 0.55);
  }

  for (let i = 0; i < 6; i++) {
    const j = (i + 1) % 6;
    addRockTri(botApex, ringLo[j], ringLo[i], i * 4);
    addRockTri(ringLo[i], ringLo[j], ringHi[j], i * 4 + 1);
    addRockTri(ringLo[i], ringHi[j], ringHi[i], i * 4 + 2);
    addRockTri(topApex, ringHi[i], ringHi[j], i * 4 + 3);
  }
  return b.finish();
}

// Build 70/20/10 monumental architectural pools + cleaved impact shards + datum-lit dust.
export function buildArchitectureLayout(seed = 201007) {
  const rand = mulberry32(seed);

  // 5 fixed-capacity architectural slab pools matching Profiles 0..4:
  //   0: Colossal Megaslabs + Distant Silhouette Pylons
  //   1: Machined Blackened-Steel Structural Spines & Belt Girders
  //   2: Cantilevered Mid-Scale Floor Bands
  //   3: Rigid Multi-Slab Breakaway Clusters
  //   4: Fine-Grain Instanced Cladding Slabs
  const buckets = [
    { pos: [], scale: [], meta: [], trait: [] },
    { pos: [], scale: [], meta: [], trait: [] },
    { pos: [], scale: [], meta: [], trait: [] },
    { pos: [], scale: [], meta: [], trait: [] },
    { pos: [], scale: [], meta: [], trait: [] },
  ];

  // Shards: aBasePos (rest/calve anchor), aShardMeta (canyonFace, seed, pierSign, waveIdx),
  //         aShardKin (sizeScale, spinRate, ejectAngle, roleAndMat: frac<0.5 = stone/steel, floor = 0 spall / 1 impact rubble)
  const shardData = { pos: [], meta: [], kin: [] };
  const dustData = { pos: [], meta: [] };

  function pushSlab(bucketIdx, x, y, z, sx, sy, sz, cavity, canyonFace, slabSeed, pierSign, matType, kinRole, bayLayer, waveIdx) {
    const bk = buckets[bucketIdx];
    bk.pos.push(x, y, z);
    bk.scale.push(sx, sy, sz);
    bk.meta.push(cavity, canyonFace, slabSeed, pierSign);
    bk.trait.push(matType, kinRole, bayLayer, waveIdx);
  }

  // Primary monumental corridor flanks: left (-1) and right (+1) towers spanning z in [-148, +1], y in [-108, +266].
  // Central true-black chasm sits cleanly at x in [-20, +20] m; outer wings reach |x| = 88 m so Cam 3 looking
  // straight down from y = 204, z = -46 grips the left and right frame edges solidly from top to bottom!
  const depthRanks = [
    { z: -14.0, zSpan: 30.0, innerX: 22.0, yMin: -98,  yMax: 228, primary: true  },
    { z: -50.0, zSpan: 32.0, innerX: 21.5, yMin: -108, yMax: 244, primary: true  },
    { z: -88.0, zSpan: 34.0, innerX: 22.5, yMin: -102, yMax: 256, primary: true  },
    { z: -130.0, zSpan: 36.0, innerX: 25.0, yMin: -88, yMax: 268, primary: false },
  ];

  let waveCursor = 0;

  for (const sign of [-1, 1]) {
    for (let rIdx = 0; rIdx < depthRanks.length; rIdx++) {
      const rank = depthRanks[rIdx];

      // =========================================================================
      // 1. 70% PRIMARY MASSING: COLOSSAL TOWER-SCALE BASALT MEGASLABS
      // =========================================================================
      // Three depth-staggered monolith columns recessed behind the 10.5 m gallery zone so calving
      // excavates unmistakable dark rectangular bays into the colossal basalt cliff face!
      const megaCols = [
        { xOff: 19.5, sx: 16.5, zJitter: 0.0,  canyonFace: 0.92, cavity: 0.86, tiers: 6 },
        { xOff: 38.0, sx: 21.0, zJitter: 4.5,  canyonFace: 0.66, cavity: 0.72, tiers: 5 },
        { xOff: 59.0, sx: 23.0, zJitter: -5.0, canyonFace: 0.46, cavity: 0.58, tiers: 4 },
      ];

      for (let cIdx = 0; cIdx < megaCols.length; cIdx++) {
        const col = megaCols[cIdx];
        const yStep = (rank.yMax - rank.yMin) / col.tiers;
        for (let t = 0; t < col.tiers; t++) {
          const sy = yStep * (0.91 + rand() * 0.13);
          const y = rank.yMin + (t + 0.5) * yStep + (rand() - 0.5) * 2.5;
          const sx = col.sx * (0.92 + rand() * 0.16);
          const sz = rank.zSpan * (0.80 + rand() * 0.18);
          // Stepped brutalist ziggurat setback at upper tiers (y > 165 m) so Cam 3 looks down a grand tiered canyon
          // rather than a cramped straight shaft!
          const upperSetback = y > 165.0 ? ((y - 165.0) * 0.14) : 0.0;
          const x = sign * (rank.innerX + col.xOff + upperSetback + (rand() - 0.5) * 2.4);
          const z = rank.z + col.zJitter + (rand() - 0.5) * 3.5;
          const bayLayer = Math.max(0, Math.floor((y + 110) / 22));

          pushSlab(
            0, x, y, z, sx, sy, sz,
            col.cavity * (0.80 + rand() * 0.20),
            col.canyonFace,
            rand(),
            sign,
            0.0, // matte carved basalt
            0.0, // anchored megaslab
            bayLayer,
            0
          );

          // Dense rhythmic architectural scale louvers & vertical mullion arrays flush on inner megaslab cliff wall
          // (proves 200 m+ architectural scale in Cam 0, 1, 2, AND 3 with ZERO lone placeholder boxes!)
          if (cIdx === 0 && rank.primary) {
            const innerFaceX = x - sign * (sx * 0.5 + 0.45);
            const fineCols = 5;
            const fineRows = 6;
            for (let fr = 0; fr < fineRows; fr++) {
              for (let fc = 0; fc < fineCols; fc++) {
                const fy = y + ((fr + 0.5) / fineRows - 0.5) * sy * 0.90;
                const fz = z + ((fc + 0.5) / fineCols - 0.5) * sz * 0.86;
                // Crisp rhythmic vertical structural steel louver bars + recessed basalt spandrel strips
                const isVertFin = fc % 2 === 0;
                const fsx = 0.85 + rand() * 0.45;
                const fsy = isVertFin ? (sy / fineRows) * 0.82 : (1.1 + rand() * 0.6);
                const fsz = isVertFin ? (0.95 + rand() * 0.45) : (sz / fineCols) * 0.84;
                pushSlab(
                  4,
                  innerFaceX, fy, fz,
                  fsx, fsy, fsz,
                  0.74,
                  0.94,
                  rand(), sign,
                  isVertFin ? 1.0 : 0.0,
                  3.0, // flush rhythmic scale mullions anchored on megaslab
                  bayLayer,
                  0
                );
              }
            }
          }
        }
      }

      // =========================================================================
      // 2. PRIMARY STEEL SKELETON: VERTICAL MACHINED-STEEL SPINES & BELT GIRDERS
      // =========================================================================
      // Tall gleaming H-beam columns at bay edges + dark recessed cavity core spines revealed when
      // breakaway clusters calve + outer flank steel rulers for Cam 0, Cam 1, and Cam 3!
      const spineConfigs = [
        { xOff: 5.5,  zOff:  rank.zSpan * 0.45, sx: 5.2, sz: 5.8, cavity: 0.96, cf: 1.00 },
        { xOff: 5.5,  zOff: -rank.zSpan * 0.45, sx: 5.2, sz: 5.8, cavity: 0.96, cf: 1.00 },
        { xOff: 10.8, zOff:  0.0,               sx: 6.0, sz: 7.2, cavity: 0.44, cf: 0.88 }, // recessed cavity spine!
        { xOff: 28.5, zOff:  rank.zSpan * 0.24, sx: 5.6, sz: 6.4, cavity: 0.88, cf: 0.74 },
        { xOff: 48.0, zOff: -rank.zSpan * 0.20, sx: 6.0, sz: 6.8, cavity: 0.78, cf: 0.58 },
      ];
      for (const sp of spineConfigs) {
        const segCount = 6;
        const segH = (rank.yMax - rank.yMin) / segCount;
        for (let s = 0; s < segCount; s++) {
          const sy = segH * 0.98;
          const y = rank.yMin + (s + 0.5) * segH;
          const x = sign * (rank.innerX + sp.xOff);
          const z = rank.z + sp.zOff;
          pushSlab(
            1, x, y, z, sp.sx, sy, sp.sz,
            sp.cavity, sp.cf, rand(), sign,
            1.0, // machined blackened steel
            0.0, // anchored vertical spine
            Math.max(0, Math.floor((y + 110) / 22)),
            0
          );
        }
      }

      // Recessed horizontal machined-steel structural belt girders every 22 m (scale rulers behind bays!)
      for (let gy = rank.yMin + 11; gy < rank.yMax - 10; gy += 22.0) {
        const bayLayer = Math.max(0, Math.floor((gy + 110) / 22));
        pushSlab(
          1,
          sign * (rank.innerX + 12.2), gy, rank.z,
          14.0, 3.6, rank.zSpan * 0.96,
          0.90, 0.96, rand(), sign,
          1.0, // machined steel belt
          0.0,
          bayLayer,
          0
        );
      }

      // =========================================================================
      // 3 & 4. 20% SECONDARY MASSING: NON-OVERLAPPING ALTERNATING STORY BANDS
      //   Even bands -> Cantilevered Mid-Scale Floor Decks (shear slide & voids on build)
      //   Odd bands  -> Rigid Multi-Slab Breakaway Clusters (staggered calving on drop)
      // =========================================================================
      if (rank.primary) {
        const bandHeight = 22.0;
        const firstBandY = -77.0;
        const numBands = 14; // -77 .. +209 m

        for (let bIdx = 0; bIdx < numBands; bIdx++) {
          const bandY = firstBandY + bIdx * bandHeight;
          if (bandY < rank.yMin + 8 || bandY > rank.yMax - 12) continue;

          if (bIdx % 2 === 0) {
            // EVEN STORY BAND: Cantilevered Mid-Scale Floor Decks (2 bays per rank)
            for (let d = 0; d < 2; d++) {
              const dz = (d === 0 ? -0.23 : 0.23) * rank.zSpan;
              const z = rank.z + dz;
              const sx = 13.6 + rand() * 2.2;
              const sy = 6.8 + rand() * 1.4;
              const sz = rank.zSpan * 0.45;
              const x = sign * (rank.innerX + sx * 0.5 + 0.5 + (d % 2) * 0.6);
              const matType = (bIdx / 2 + d) % 3 === 0 ? 1.0 : 0.0;
              // Outer front cantilever bay on alternating ranks also calves on late waves during drop!
              const canCalve = d === 0 && bandY >= -16.0 && bandY <= 198.0;
              const waveIdx = canCalve ? (((bIdx * 3 + rIdx * 5 + (sign > 0 ? 2 : 0)) % WAVE_COUNT + WAVE_COUNT) % WAVE_COUNT) : ((waveCursor++) % WAVE_COUNT);
              const kinRole = canCalve ? 1.5 : 1.0;

              pushSlab(
                2, x, bandY, z, sx, sy, sz,
                0.95, 1.0, rand(), sign,
                matType,
                kinRole,
                bIdx,
                waveIdx
              );

              // Spawn angular shards & fine datum-lit dust for breakaway outer cantilever bays too
              if (canCalve) {
                for (let sc = 0; sc < 3 && shardData.pos.length / 3 < 1500; sc++) {
                  const isImpactRubble = sc > 0 ? 1.0 : 0.0;
                  const jx = x - sign * (sx * 0.28 + rand() * 2.4);
                  const jy = bandY + (rand() - 0.5) * sy * 0.9;
                  const jz = z + (rand() - 0.5) * sz * 0.8;
                  const shardSize = isImpactRubble > 0.5 ? (1.55 + rand() * 0.65) : (1.15 + rand() * 0.50);
                  const shardMat = rand() > 0.72 ? 0.45 : 0.05; // cleaved stone & weathered dark iron (no mirror glare)
                  shardData.pos.push(jx, jy, jz);
                  shardData.meta.push(1.0, rand(), sign, waveIdx);
                  shardData.kin.push(
                    shardSize,
                    0.45 + rand() * 0.70,
                    (rand() - 0.5) * 6.283185,
                    isImpactRubble * 2.0 + shardMat
                  );
                }
                for (let dc = 0; dc < 3 && dustData.pos.length / 3 < 1500; dc++) {
                  const dx = x - sign * (sx * 0.30 + rand() * 14.0);
                  const dy = bandY + (rand() - 0.5) * sy * 1.6;
                  const dz = z + (rand() - 0.5) * sz * 1.4;
                  dustData.pos.push(dx, dy, dz);
                  dustData.meta.push(rand(), sign, waveIdx, 0.45 + rand() * 0.65);
                }
              }
            }
          } else {
            // ODD STORY BAND: Massive Rigid 5-Slab Breakaway Clusters (2 per rank, zero overlap with decks!)
            for (let czIdx = 0; czIdx < 2; czIdx++) {
              const z = rank.z + (czIdx === 0 ? -rank.zSpan * 0.23 : rank.zSpan * 0.23) + (rand() - 0.5) * 1.8;
              const sx = 9.4 + rand() * 2.0;
              const sy = 9.6 + rand() * 2.0;
              const sz = 9.4 + rand() * 2.0;
              const x = sign * (rank.innerX + sx * 0.5 + 0.5 + rand() * 0.9);
              const matType = rand() > 0.62 ? 1.0 : 0.0;
              // Distribute waves 0..11 across all elevation tiers so every camera sees immediate + staggered calving!
              const hBucket = Math.floor((bandY + 77.0) / 44.0);
              const waveIdx = ((hBucket * 5 + rIdx * 3 + czIdx * 2 + (sign > 0 ? 1 : 0)) % WAVE_COUNT + WAVE_COUNT) % WAVE_COUNT;
              const clusterSeed = rand();

              pushSlab(
                3, x, bandY, z, sx, sy, sz,
                0.96, 1.0, clusterSeed, sign,
                matType,
                2.0, // kinRole 2.0 = rigid multi-slab breakaway cluster
                bIdx,
                waveIdx
              );

              // Spawn 6 cleaved angular stone & steel shards strictly linked to this cluster's waveIdx:
              // 2 shear-spall fragments (isImpactRubble=0) + 4 heavier impact rubble chunks (isImpactRubble=1)
              const shardCopies = 6;
              for (let sc = 0; sc < shardCopies && shardData.pos.length / 3 < 1500; sc++) {
                const isImpactRubble = sc >= 2 ? 1.0 : 0.0;
                const jx = x - sign * (sx * 0.20 + rand() * 2.6);
                const jy = bandY + (rand() - 0.5) * sy * 0.85;
                const jz = z + (rand() - 0.5) * sz * 0.85;
                const shardSize = isImpactRubble > 0.5 ? (1.55 + rand() * 0.65) : (1.15 + rand() * 0.50);
                const shardMat = rand() > 0.72 ? 0.45 : 0.05;
                shardData.pos.push(jx, jy, jz);
                shardData.meta.push(1.0, rand(), sign, waveIdx);
                shardData.kin.push(
                  shardSize,
                  0.45 + rand() * 0.70,
                  (rand() - 0.5) * 6.283185,
                  isImpactRubble * 2.0 + shardMat
                );
              }

              // Spawn 5 fine datum-lit mineral dust motes strictly along this cluster's drop corridor
              const dustCopies = 5;
              for (let dc = 0; dc < dustCopies && dustData.pos.length / 3 < 1500; dc++) {
                const dx = x - sign * (sx * 0.30 + rand() * 14.0);
                const dy = bandY + (rand() - 0.5) * sy * 1.8;
                const dz = z + (rand() - 0.5) * sz * 1.6;
                dustData.pos.push(dx, dy, dz);
                dustData.meta.push(
                  rand(),
                  sign,
                  waveIdx,
                  0.45 + rand() * 0.65
                );
              }
            }
          }
        }
      }
    }

    // =========================================================================
    // 5. DISTANT SILHOUETTE PYLONS (FADING SMOOTHLY INTO PURE BLACK)
    // =========================================================================
    const pylonZ = [-182, -218, -258, -300];
    for (let pzIdx = 0; pzIdx < pylonZ.length; pzIdx++) {
      const z = pylonZ[pzIdx];
      for (let lane = 0; lane < 3; lane++) {
        const sx = 15.0 + rand() * 12.0;
        const sz = 16.0 + rand() * 14.0;
        const x = sign * (24.0 + sx * 0.5 + lane * 26.0 + rand() * 6.0);
        const sy = 140.0 + rand() * 110.0;
        const y = -30.0 + sy * 0.5 + (rand() - 0.5) * 35.0;
        pushSlab(
          0, x, y, z + (rand() - 0.5) * 14.0,
          sx, sy, sz,
          0.75, 0.85, rand(), sign,
          lane === 1 ? 1.0 : 0.0,
          0.0, // anchored distant pylon
          0,
          0
        );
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

// 3D living tectonic datum interference/scan sheet geometry:
//   - Role 0.0: Primary transverse modulated optical interference sheet bridging the towers (z = -30 m)
//   - Role 0.5: Secondary deeper receding scan harmonic ribbon (z = -62 m) giving volumetric depth in Cam 0/1/2
//   - Role 1.0: Horizontal abyss optical scan sheet (z in [-86, -18] m) anchoring Cam 3 looking straight down!
export function createDatumGeometry() {
  const positions = [];
  const normals = [];
  const uvs = [];
  const roles = [];
  const indices = [];

  function appendPlane(w, h, segX, segY, role, normalVec, mapPoint) {
    const base = positions.length / 3;
    for (let iy = 0; iy <= segY; iy++) {
      const v = iy / segY;
      for (let ix = 0; ix <= segX; ix++) {
        const u = ix / segX;
        const [px, py, pz] = mapPoint(u, v, w, h);
        positions.push(px, py, pz);
        normals.push(normalVec[0], normalVec[1], normalVec[2]);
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
        // Enforce outward CCW winding matching normalVec
        const pa = [positions[a * 3], positions[a * 3 + 1], positions[a * 3 + 2]];
        const pb = [positions[b * 3], positions[b * 3 + 1], positions[b * 3 + 2]];
        const pc = [positions[c * 3], positions[c * 3 + 1], positions[c * 3 + 2]];
        const abx = pb[0] - pa[0], aby = pb[1] - pa[1], abz = pb[2] - pa[2];
        const acx = pc[0] - pa[0], acy = pc[1] - pa[1], acz = pc[2] - pa[2];
        const cx = aby * acz - abz * acy;
        const cy = abz * acx - abx * acz;
        const cz = abx * acy - aby * acx;
        if (cx * normalVec[0] + cy * normalVec[1] + cz * normalVec[2] >= 0) {
          indices.push(a, b, c, b, d, c);
        } else {
          indices.push(a, c, b, b, c, d);
        }
      }
    }
  }

  const spanW = DATUM_SEAM_BOUNDS.xMax - DATUM_SEAM_BOUNDS.xMin;

  // Role 0.0: Primary transverse optical interference sheet (z = -30 m, height 10 m accommodates wide breakdown split)
  appendPlane(spanW, DATUM_SEAM_BOUNDS.primaryHeight, 64, 12, 0.0, [0, 0, 1], (u, v, w, h) => [
    (u - 0.5) * w,
    (v - 0.5) * h,
    DATUM_SEAM_BOUNDS.primaryZ,
  ]);

  // Role 0.5: Secondary deeper harmonic echo sheet (z = -62 m) for layered architectural depth
  appendPlane(spanW, DATUM_SEAM_BOUNDS.echoHeight, 48, 8, 0.5, [0, 0, 1], (u, v, w, h) => [
    (u - 0.5) * w,
    (v - 0.5) * h,
    DATUM_SEAM_BOUNDS.echoZ,
  ]);

  // Role 1.0: Horizontal abyss scan sheet spanning z in [-86, -18] (centers at z = -52 m right under Cam 3!)
  const abyssSpanZ = DATUM_SEAM_BOUNDS.abyssZMax - DATUM_SEAM_BOUNDS.abyssZMin;
  const abyssMidZ = 0.5 * (DATUM_SEAM_BOUNDS.abyssZMin + DATUM_SEAM_BOUNDS.abyssZMax);
  appendPlane(spanW, abyssSpanZ, 48, 24, 1.0, [0, 1, 0], (u, v, w, h) => [
    (u - 0.5) * w,
    0.0,
    abyssMidZ + (v - 0.5) * h,
  ]);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setAttribute("aDatumRole", new THREE.Float32BufferAttribute(roles, 1));
  geo.setIndex(indices);
  return geo;
}

// Pure CPU kinematic evaluation matching shaders.js vertex equations 1:1.
// Used by CPU tests to prove finite non-singular transforms, pivot registration, and zero teleports
// across rest, build, breakdown drift, 0..4 s post-drop calving, shatter, dust, and re-assembly.
export function evaluateSlabTransform(st, restX, restY, restZ, sx, sy, sz, canyonFace, seed, pierSign, kinRole, bayLayer, waveIdx) {
  const isCantilever = kinRole >= 0.75 && kinRole <= 1.75;
  const isCantileverRib = kinRole >= 3.75 && kinRole <= 4.75;
  const isCluster = kinRole >= 1.75 && kinRole <= 2.25;
  const canCalve = kinRole === 1.5 || kinRole === 2.0 || kinRole === 4.5;

  const wIdx = clamp(Math.round(waveIdx), 0, WAVE_COUNT - 1);
  const fallScale = computeHeadroomFallScale(restY, seed, wIdx);
  const wFall = canCalve ? st.waveFallY[wIdx] * fallScale : 0.0;
  const wAngle = canCalve ? st.waveAngle[wIdx] : 0.0;
  const wLat = canCalve ? st.waveLateral[wIdx] : 0.0;

  // 1. Sub-bass vertical slab shudder (largest near the datum seam, damped away & damped once calved airborne) + subtle lateral tremor.
  const dyToDatum = Math.abs(restY - st.datumY);
  const nearSeam = Math.exp(-dyToDatum * 0.018);
  const attachedMask = 1.0 - smoothstepNum(0.2, 4.0, wFall);
  const shudderTier = (isCantilever || isCantileverRib || isCluster) ? 1.0 : (kinRole === 3.0 ? 0.85 : 0.62);
  const shudderAmp = (st.bassShudderAmp || 0.0) * nearSeam * attachedMask * shudderTier * (0.45 + 0.55 * canyonFace);
  const bPhase = st.bassPhase || 0.0;
  const bassShudderY = shudderAmp * (Math.sin(bPhase + seed * 19.3 + restY * 0.17) - 0.45);
  const tremor = Math.sin(restY * 0.22 + bPhase + seed * 19.0) * st.bassTremor * attachedMask * (0.14 + 0.16 * nearSeam) * canyonFace;

  // 2. Build shear: dramatic stepped horizontal cantilever extension (+11..14 m) & deep vertical void opening
  //    (tapered smoothly on uppermost crown y > 170 m so Cam 3 upper abyss opening stays wide & dramatic!).
  const bandSign = (Math.round(bayLayer) % 2 === 0) ? 1.0 : -1.0;
  const crownTaper = smoothstepNum(220.0, 160.0, restY);
  let shearInward = 0.0;
  let shearY = 0.0;
  if (isCantilever || isCantileverRib) {
    shearInward = st.cantileverMeters * (0.64 + 0.14 * fractNum(seed * 5.7)) * crownTaper;
    shearY = bandSign * st.bandVoidGapMeters * 1.15;
  } else if (isCluster) {
    shearInward = -st.cantileverMeters * (0.14 + 0.06 * fractNum(seed * 3.1));
    shearY = -bandSign * st.bandVoidGapMeters * 0.45;
  }

  // 3. Breakdown sub-yield suspension: poised mid-air hover & slow incommensurate drift (zero ballistic fall).
  let suspInward = 0.0;
  let suspY = 0.0;
  let suspZ = 0.0;
  let suspTilt = 0.0;
  if (isCantilever || isCantileverRib || isCluster) {
    const s = st.suspendAmount;
    const hAmp = isCluster ? 1.0 : 0.72;
    suspInward = s * hAmp * (3.6 + 2.8 * fractNum(seed * 7.31)) * (0.35 + 0.65 * crownTaper);
    suspY = s * hAmp * (Math.sin(st.suspendDriftPhase * 1.15 + seed * 13.7) * 3.0 + (fractNum(seed * 11.3) - 0.5) * 3.6);
    suspZ = s * hAmp * Math.cos(st.suspendDriftPhase * 0.85 + seed * 17.9) * 1.8;
    suspTilt = s * hAmp * 0.060 * Math.sin(st.suspendDriftPhase * 0.95 + seed * 9.1);
  }

  // 4. Staggered ballistic calving & slow weighty architectural tumble (0.35..1.13 rad/s).
  // Mid/lower tiers cross asymmetrically into the chasm; uppermost crown tiers (y > 130 m) stay clear of
  // Cam 3's central abyss sightline so falling slabs never plug the chasm or hide the datum focal seam!
  const crownSightGuard = smoothstepNum(125.0, 185.0, restY);
  const calveInward = wLat * (7.0 + 13.5 * fractNum(seed * 17.31)) * (1.0 - 0.55 * crownSightGuard);
  const nearCam = smoothstepNum(-32.0, -10.0, restZ);
  const safeMinX = Math.max(2.0 + (12.0 - 2.0) * nearCam, 12.5 * crownSightGuard);
  const maxInward = Math.max(0.0, Math.abs(restX) - safeMinX - sx * 0.35);
  const totalInward = Math.max(-4.5, Math.min(shearInward + suspInward + calveInward, maxInward));

  const dx = -pierSign * totalInward + tremor;
  const dy = -wFall + shearY + suspY + bassShudderY;
  const dz = Math.sin(seed * 29.7) * wLat * 3.5 + suspZ;

  const tumble = wAngle * pierSign;
  const rotX = tumble * (0.48 + 0.42 * fractNum(seed * 7.13)) + suspTilt * 0.6;
  const rotY = tumble * (-0.55 + 1.10 * fractNum(seed * 13.71));
  const rotZ = tumble * 0.62 + suspTilt * pierSign;

  // Off-center internal tumble pivot registered strictly inside each cluster's bounding box.
  const pivotX = (fractNum(seed * 5.3) - 0.5) * 0.24 * sx;
  const pivotY = (fractNum(seed * 11.1) - 0.5) * 0.24 * sy;
  const pivotZ = (fractNum(seed * 17.9) - 0.5) * 0.24 * sz;

  return {
    pos: [restX + dx, restY + dy, restZ + dz],
    rot: [rotX, rotY, rotZ],
    scale: [sx, sy, sz],
    pivot: [pivotX, pivotY, pivotZ],
    det: sx * sy * sz, // rotation is orthogonal (det = 1), so transform determinant = sx * sy * sz
    fallY: wFall,
    bandIdx: clamp(Math.floor((restY + dy - (-40.0)) / 30.0), 0, BAND_COUNT - 1),
  };
}

export function evaluateShardTransform(st, restX, restY, restZ, seed, pierSign, waveIdx, sizeScale, spinRate, ejectAngle, roleAndMat) {
  const wIdx = clamp(Math.round(waveIdx), 0, WAVE_COUNT - 1);
  const isImpactRubble = roleAndMat >= 1.5;
  const fallScale = computeHeadroomFallScale(restY, seed, wIdx);
  const wFall = st.waveFallY[wIdx] * fallScale;
  const wAngle = st.waveAngle[wIdx];
  const wLat = st.waveLateral[wIdx];
  const wShatter = st.waveShatter[wIdx];

  const visFactor = isImpactRubble
    ? smoothstepNum(0.26, 0.88, wShatter)
    : smoothstepNum(0.04, 0.24, wShatter);
  const effScale = sizeScale * visFactor;

  const scatterR = isImpactRubble
    ? (2.8 + 6.4 * fractNum(seed * 23.1)) * visFactor
    : (2.2 + 4.5 * fractNum(seed * 19.7)) * wLat;
  const rawInward = wLat * (7.0 + 6.5 * fractNum(seed * 13.9)) + Math.abs(Math.cos(ejectAngle)) * scatterR * 0.55;
  const nearCam = smoothstepNum(-30.0, -8.0, restZ);
  const safeMinX = 6.5 + (13.0 - 6.5) * nearCam;
  const clampedInward = Math.min(rawInward, Math.max(0.0, Math.abs(restX) - safeMinX));

  const bounceY = isImpactRubble ? Math.sin(clamp(wShatter, 0.0, 1.0) * Math.PI) * 3.8 * fractNum(seed * 7.7) : 0.0;
  const dx = -pierSign * clampedInward + Math.cos(ejectAngle) * scatterR * 0.35;
  const dy = -wFall + bounceY - (isImpactRubble ? 0.0 : wLat * 3.5);
  const dz = Math.sin(ejectAngle) * scatterR;

  const tumble = wAngle * spinRate * 1.45 * pierSign;
  const sx = effScale * 0.78;
  const sy = effScale * 1.18;
  const sz = effScale * 0.72;

  return {
    pos: [restX + dx, restY + dy, restZ + dz],
    rot: [tumble * 1.05, tumble * 0.85 + ejectAngle, tumble * 1.25],
    scale: [sx, sy, sz],
    visible: effScale > 1e-4,
    det: sx * sy * sz,
  };
}

export function evaluateDustTransform(st, restX, restY, restZ, seed, pierSign, waveIdx, radius) {
  const wIdx = clamp(Math.round(waveIdx), 0, WAVE_COUNT - 1);
  const fallScale = computeHeadroomFallScale(restY, seed, wIdx);
  const wFall = st.waveFallY[wIdx] * fallScale;
  const wLat = st.waveLateral[wIdx];
  const wShatter = st.waveShatter[wIdx];

  const bassLift = st.bassDustLift || 0.0;
  const release = clamp(wShatter * 0.95 + (wFall / 120.0) * 0.70 + st.dustExcitation * 0.45 + bassLift * 0.95, 0.0, 1.35);
  const driftX = -pierSign * (wLat * (7.5 + 8.5 * fractNum(seed * 13.7)) + release * 3.5);
  const bassLiftY = bassLift * (2.2 + 4.8 * fractNum(seed * 9.7)) * Math.exp(-Math.abs(restY - st.datumY) * 0.032);
  const driftY = -wFall * 0.82 + Math.sin(st.driftPhase * 0.9 + seed * 21.0) * 2.2 + bassLiftY;
  const driftZ = Math.cos(st.driftPhase * 0.7 + seed * 17.0) * 3.0;

  const effRadius = radius * (0.75 + bassLift * 1.15) * smoothstepNum(0.08, 0.32, release);
  return {
    pos: [restX + driftX, restY + driftY, restZ + driftZ],
    radius: effRadius,
    visible: effRadius > 1e-4,
  };
}

// Compute exact static GPU geometry budget across all fixed-capacity pools.
export function computeGeometryBudget(seed = 201007) {
  const layout = buildArchitectureLayout(seed);
  const profiles = [
    ["MonolithMegaslab", createMonolithMegaslab()],
    ["MachinedSteelSpine", createMachinedSteelSpine()],
    ["CantileverFloorDeck", createCantileverFloorDeck()],
    ["RigidClusterAssembly", createRigidClusterAssembly()],
    ["FineCladdingModule", createFineCladdingModule()],
  ];
  const shardGeo = createFracturedShardGeometry();
  const datumGeo = createDatumGeometry();

  const pools = [];
  let totalInstances = 0;
  let totalUniqueVertices = 0;
  let totalUniqueTriangles = 0;
  let totalRenderedVertices = 0;
  let totalRenderedTriangles = 0;

  for (let i = 0; i < profiles.length; i++) {
    const [name, g] = profiles[i];
    const count = layout.slabBuckets[i].count;
    const verts = g.attributes.position.count;
    const tris = g.index.count / 3;
    pools.push({ name, instances: count, vertsPerInst: verts, trisPerInst: tris, renderedTris: tris * count });
    totalInstances += count;
    totalUniqueVertices += verts;
    totalUniqueTriangles += tris;
    totalRenderedVertices += verts * count;
    totalRenderedTriangles += tris * count;
    g.dispose();
  }

  const shardVerts = shardGeo.attributes.position.count;
  const shardTris = shardGeo.index.count / 3;
  pools.push({ name: "FracturedShards", instances: layout.shards.count, vertsPerInst: shardVerts, trisPerInst: shardTris, renderedTris: shardTris * layout.shards.count });
  totalInstances += layout.shards.count;
  totalUniqueVertices += shardVerts;
  totalUniqueTriangles += shardTris;
  totalRenderedVertices += shardVerts * layout.shards.count;
  totalRenderedTriangles += shardTris * layout.shards.count;
  shardGeo.dispose();

  pools.push({ name: "ChasmDust", instances: layout.dust.count, vertsPerInst: 4, trisPerInst: 2, renderedTris: 2 * layout.dust.count });
  totalInstances += layout.dust.count;
  totalUniqueVertices += 4;
  totalUniqueTriangles += 2;
  totalRenderedVertices += 4 * layout.dust.count;
  totalRenderedTriangles += 2 * layout.dust.count;

  const datumVerts = datumGeo.attributes.position.count;
  const datumTris = datumGeo.index.count / 3;
  pools.push({ name: "DatumSheet", instances: 1, vertsPerInst: datumVerts, trisPerInst: datumTris, renderedTris: datumTris });
  totalInstances += 1;
  totalUniqueVertices += datumVerts;
  totalUniqueTriangles += datumTris;
  totalRenderedVertices += datumVerts;
  totalRenderedTriangles += datumTris;
  datumGeo.dispose();

  return {
    drawCalls: profiles.length + 3,
    totalInstances,
    totalUniqueVertices,
    totalUniqueTriangles,
    totalRenderedVertices,
    totalRenderedTriangles,
    pools,
  };
}
