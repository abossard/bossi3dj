import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import {
  DATUM_SEAM_BOUNDS,
  buildArchitectureLayout,
  buildInstancedDustGeometry,
  buildInstancedShardGeometry,
  buildInstancedSlabGeometry,
  computeGeometryBudget,
  createCantileverFloorDeck,
  createDatumGeometry,
  createFineCladdingModule,
  createFracturedShardGeometry,
  createMachinedSteelSpine,
  createMonolithMegaslab,
  createRigidClusterAssembly,
  evaluateDustTransform,
  evaluateShardTransform,
  evaluateSlabTransform,
} from "../geometry.js";
import {
  TEXTURE_SIZE,
  computeTextureBudgetBytes,
  createBasaltTexture,
  createSteelTexture,
} from "../textures.js";
import { BAND_COUNT, WAVE_COUNT, createController } from "../control.js";
import { createControls } from "../../../kit/runtime/controls.js";
import { parseRecording, createReplay } from "../../../kit/runtime/replay.js";
import { sceneRows } from "../../../kit/build.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(here, "../../../..");
const contract = JSON.parse(readFileSync(resolve(repoRoot, "osc/contract.json"), "utf8"));
const ROWS = sceneRows(contract.controls, "gravity_lattice");
const syntheticRaw = gunzipSync(
  readFileSync(resolve(repoRoot, "docs/port/osc/three_show__synthetic_sim.jsonl.gz"))
).toString("utf8");
const syntheticParsed = parseRecording(syntheticRaw);

const BASE_GEOMETRIES = [
  ["MonolithMegaslab", createMonolithMegaslab],
  ["MachinedSteelSpine", createMachinedSteelSpine],
  ["CantileverFloorDeck", createCantileverFloorDeck],
  ["RigidClusterAssembly", createRigidClusterAssembly],
  ["FineCladdingModule", createFineCladdingModule],
  ["FracturedShard", createFracturedShardGeometry],
  ["DatumSheet", createDatumGeometry],
];

// 1. Parametrized geometry integrity: finite positions/normals/UVs, valid index bounds,
//    unit non-zero normals, consistent CCW winding, and WebGPU vertex-buffer cap (<= 8).
for (const [name, factory] of BASE_GEOMETRIES) {
  test(`geometry integrity & winding: ${name}`, () => {
    const geo = factory();
    const pos = geo.getAttribute("position");
    const nrm = geo.getAttribute("normal");
    const uvAttr = geo.getAttribute("uv");
    const idx = geo.getIndex();

    assert.ok(pos && pos.count > 0, `${name}: missing position attribute`);
    assert.ok(nrm && nrm.count === pos.count, `${name}: normal count mismatch`);
    assert.ok(uvAttr && uvAttr.count === pos.count, `${name}: uv count mismatch`);
    assert.ok(idx && idx.count > 0 && idx.count % 3 === 0, `${name}: invalid index buffer`);
    assert.ok(Object.keys(geo.attributes).length <= 8, `${name}: exceeds 8 vertex buffers`);

    for (let i = 0; i < pos.count; i++) {
      const px = pos.getX(i), py = pos.getY(i), pz = pos.getZ(i);
      assert.ok(Number.isFinite(px) && Number.isFinite(py) && Number.isFinite(pz), `${name}: non-finite pos at ${i}`);
      const nx = nrm.getX(i), ny = nrm.getY(i), nz = nrm.getZ(i);
      assert.ok(Number.isFinite(nx) && Number.isFinite(ny) && Number.isFinite(nz), `${name}: non-finite normal at ${i}`);
      const nLen = Math.hypot(nx, ny, nz);
      assert.ok(Math.abs(nLen - 1.0) < 1e-3, `${name}: non-unit normal len=${nLen} at ${i}`);
      const u = uvAttr.getX(i), v = uvAttr.getY(i);
      assert.ok(Number.isFinite(u) && Number.isFinite(v), `${name}: non-finite uv at ${i}`);
    }

    let degenerateTris = 0;
    for (let t = 0; t < idx.count; t += 3) {
      const i0 = idx.getX(t), i1 = idx.getX(t + 1), i2 = idx.getX(t + 2);
      assert.ok(i0 >= 0 && i0 < pos.count && i1 >= 0 && i1 < pos.count && i2 >= 0 && i2 < pos.count,
        `${name}: index out of bounds at tri ${t / 3}`);
      const ax = pos.getX(i0), ay = pos.getY(i0), az = pos.getZ(i0);
      const bx = pos.getX(i1), by = pos.getY(i1), bz = pos.getZ(i1);
      const cx = pos.getX(i2), cy = pos.getY(i2), cz = pos.getZ(i2);
      const abx = bx - ax, aby = by - ay, abz = bz - az;
      const acx = cx - ax, acy = cy - ay, acz = cz - az;
      const crx = aby * acz - abz * acy;
      const cry = abz * acx - abx * acz;
      const crz = abx * acy - aby * acx;
      const area2 = Math.hypot(crx, cry, crz);
      if (area2 < 1e-8) {
        degenerateTris++;
        continue;
      }
      const avgNx = (nrm.getX(i0) + nrm.getX(i1) + nrm.getX(i2)) / 3;
      const avgNy = (nrm.getY(i0) + nrm.getY(i1) + nrm.getY(i2)) / 3;
      const avgNz = (nrm.getZ(i0) + nrm.getZ(i1) + nrm.getZ(i2)) / 3;
      const windDot = (crx * avgNx + cry * avgNy + crz * avgNz) / area2;
      assert.ok(windDot > 0.5, `${name}: inverted winding dot=${windDot.toFixed(3)} at tri ${t / 3}`);
    }
    assert.equal(degenerateTris, 0, `${name}: found ${degenerateTris} degenerate triangles`);

    // Verify centered local pivot registration for architectural profiles & shards.
    if (name !== "DatumSheet") {
      geo.computeBoundingBox();
      const bb = geo.boundingBox;
      const cx = 0.5 * (bb.min.x + bb.max.x);
      const cy = 0.5 * (bb.min.y + bb.max.y);
      const cz = 0.5 * (bb.min.z + bb.max.z);
      assert.ok(Math.hypot(cx, cy, cz) < 0.12, `${name}: local pivot off-center (${cx}, ${cy}, ${cz})`);
    }
    geo.dispose();
  });
}

// 2. Instanced wrappers stay within WebGPU 8-vertex-buffer limit.
test("instanced buffer geometries respect WebGPU <= 8 vertex buffer limit", () => {
  const layout = buildArchitectureLayout(201007);
  const factories = [
    createMonolithMegaslab,
    createMachinedSteelSpine,
    createCantileverFloorDeck,
    createRigidClusterAssembly,
    createFineCladdingModule,
  ];
  for (let i = 0; i < factories.length; i++) {
    const base = factories[i]();
    const wrapped = buildInstancedSlabGeometry(base, layout.slabBuckets[i]);
    assert.ok(Object.keys(wrapped.inst.attributes).length <= 8, `slab bucket ${i} exceeds 8 buffers`);
    assert.equal(wrapped.inst.instanceCount, layout.slabBuckets[i].count);
    base.dispose();
    wrapped.inst.dispose();
  }
  const shardBase = createFracturedShardGeometry();
  const shardWrap = buildInstancedShardGeometry(shardBase, layout.shards);
  assert.ok(Object.keys(shardWrap.inst.attributes).length <= 8, "shard instanced geometry exceeds 8 buffers");
  const dustWrap = buildInstancedDustGeometry(layout.dust);
  assert.ok(Object.keys(dustWrap.inst.attributes).length <= 8, "dust instanced geometry exceeds 8 buffers");
  shardBase.dispose();
  shardWrap.inst.dispose();
  dustWrap.inst.dispose();
});

// 3. Strict 6-tier scale bounding-box ordering across megaslab > spine > cantilever > rigid cluster > cladding > shard.
test("strict 6-tier scale-tier bounding-box ordering (max-axis and volume)", () => {
  const layout = buildArchitectureLayout(201007);
  const shardBase = createFracturedShardGeometry();
  shardBase.computeBoundingBox();
  const sb = shardBase.boundingBox;
  const sSpanX = sb.max.x - sb.min.x;
  const sSpanY = sb.max.y - sb.min.y;
  const sSpanZ = sb.max.z - sb.min.z;
  shardBase.dispose();

  function bucketStats(bk) {
    let sumMax = 0, sumVol = 0;
    for (let i = 0; i < bk.count; i++) {
      const sx = bk.slabScale[i * 3];
      const sy = bk.slabScale[i * 3 + 1];
      const sz = bk.slabScale[i * 3 + 2];
      sumMax += Math.max(sx, sy, sz);
      sumVol += sx * sy * sz;
    }
    return { meanMax: sumMax / bk.count, meanVol: sumVol / bk.count };
  }

  let shardSumMax = 0, shardSumVol = 0;
  for (let i = 0; i < layout.shards.count; i++) {
    const sz = layout.shards.kin[i * 4];
    const ex = sz * 0.78 * sSpanX;
    const ey = sz * 1.18 * sSpanY;
    const ez = sz * 0.72 * sSpanZ;
    shardSumMax += Math.max(ex, ey, ez);
    shardSumVol += ex * ey * ez;
  }

  const tiers = [
    ["MonolithMegaslab", bucketStats(layout.slabBuckets[0])],
    ["MachinedSteelSpine", bucketStats(layout.slabBuckets[1])],
    ["CantileverFloorDeck", bucketStats(layout.slabBuckets[2])],
    ["RigidClusterAssembly", bucketStats(layout.slabBuckets[3])],
    ["FineCladdingModule", bucketStats(layout.slabBuckets[4])],
    ["FracturedShard", { meanMax: shardSumMax / layout.shards.count, meanVol: shardSumVol / layout.shards.count }],
  ];

  for (let i = 0; i < tiers.length - 1; i++) {
    const [nameA, stA] = tiers[i];
    const [nameB, stB] = tiers[i + 1];
    assert.ok(
      stA.meanMax > stB.meanMax * 1.10,
      `scale max-axis order violated: ${nameA} (${stA.meanMax.toFixed(2)} m) <= ${nameB} (${stB.meanMax.toFixed(2)} m)`
    );
    assert.ok(
      stA.meanVol > stB.meanVol * 1.05,
      `scale volume order violated: ${nameA} (${stA.meanVol.toFixed(1)} m^3) <= ${nameB} (${stB.meanVol.toFixed(1)} m^3)`
    );
  }
});

// 4. Pivot registration, wave/band ID bounds, datum seam bounds, and zero-teleport transforms
//    across rest, build, breakdown drift, 0..4 s post-drop calving, shatter, dust, and re-assembly.
test("pivot registration, wave IDs, datum seam bounds, and continuous transforms across all phases", () => {
  const layout = buildArchitectureLayout(201007);

  // Verify wave IDs, pier signs, positive scales, and tower span covering datum seam bounds.
  let towerMinY = Infinity, towerMaxY = -Infinity;
  let chasmInnerMinX = Infinity;
  const waveSeen = new Set();

  for (let b = 0; b < layout.slabBuckets.length; b++) {
    const bk = layout.slabBuckets[b];
    for (let i = 0; i < bk.count; i++) {
      const x = bk.basePos[i * 3], y = bk.basePos[i * 3 + 1], z = bk.basePos[i * 3 + 2];
      const sx = bk.slabScale[i * 3], sy = bk.slabScale[i * 3 + 1], sz = bk.slabScale[i * 3 + 2];
      const pierSign = bk.slabMeta[i * 4 + 3];
      const kinRole = bk.slabTrait[i * 4 + 1];
      const waveIdx = bk.slabTrait[i * 4 + 3];
      assert.ok(Number.isFinite(x) && Number.isFinite(y) && Number.isFinite(z));
      assert.ok(sx > 0 && sy > 0 && sz > 0, `bucket ${b}[${i}] non-positive scale`);
      assert.ok(pierSign === -1 || pierSign === 1, `invalid pierSign ${pierSign}`);
      assert.ok(Math.sign(x) === pierSign, `x=${x} disagrees with pierSign=${pierSign}`);
      assert.ok(Number.isInteger(waveIdx) && waveIdx >= 0 && waveIdx < WAVE_COUNT, `invalid waveIdx=${waveIdx}`);
      if (kinRole === 2.0) waveSeen.add(waveIdx);
      if (b === 0) {
        towerMinY = Math.min(towerMinY, y - sy * 0.5);
        towerMaxY = Math.max(towerMaxY, y + sy * 0.5);
      }
      if (b <= 3) {
        chasmInnerMinX = Math.min(chasmInnerMinX, Math.abs(x) - sx * 0.5);
      }
    }
  }
  assert.equal(waveSeen.size, WAVE_COUNT, `all ${WAVE_COUNT} calving waves must have breakaway clusters`);
  assert.ok(towerMinY < DATUM_SEAM_BOUNDS.yMin && towerMaxY > DATUM_SEAM_BOUNDS.yMax,
    `towers [${towerMinY}, ${towerMaxY}] must enclose datum travel [${DATUM_SEAM_BOUNDS.yMin}, ${DATUM_SEAM_BOUNDS.yMax}]`);
  assert.ok(chasmInnerMinX > 18.0 && Math.abs(DATUM_SEAM_BOUNDS.xMax) > chasmInnerMinX,
    `datum X span (${DATUM_SEAM_BOUNDS.xMax}) must embed into opposing cliffs (innerX=${chasmInnerMinX.toFixed(1)})`);

  // Step 60 Hz continuously across idle -> breakdown -> build -> drop (0..4 s) -> re-assembly (+8 s)
  // and verify finite, non-singular, zero-teleport instance transforms on every tier.
  const replay = createReplay(syntheticParsed);
  const controls = createControls(ROWS);
  const ctrl = createController({ seed: 1 });
  const from = 15.0;
  controls.apply(replay.upTo(from), 0);

  // Sample representative instances from all 5 slab buckets + shards + dust (all 12 waves covered).
  const slabSamples = [];
  for (let b = 0; b < layout.slabBuckets.length; b++) {
    const bk = layout.slabBuckets[b];
    const step = Math.max(1, Math.floor(bk.count / 16));
    for (let i = 0; i < bk.count; i += step) {
      slabSamples.push({
        b,
        x: bk.basePos[i * 3], y: bk.basePos[i * 3 + 1], z: bk.basePos[i * 3 + 2],
        sx: bk.slabScale[i * 3], sy: bk.slabScale[i * 3 + 1], sz: bk.slabScale[i * 3 + 2],
        cf: bk.slabMeta[i * 4 + 1], seed: bk.slabMeta[i * 4 + 2], sign: bk.slabMeta[i * 4 + 3],
        role: bk.slabTrait[i * 4 + 1], bay: bk.slabTrait[i * 4 + 2], wave: bk.slabTrait[i * 4 + 3],
        prevPos: null,
      });
    }
  }
  const shardSamples = [];
  for (let i = 0; i < layout.shards.count; i += Math.max(1, Math.floor(layout.shards.count / 24))) {
    shardSamples.push({
      x: layout.shards.basePos[i * 3], y: layout.shards.basePos[i * 3 + 1], z: layout.shards.basePos[i * 3 + 2],
      seed: layout.shards.meta[i * 4 + 1], sign: layout.shards.meta[i * 4 + 2], wave: layout.shards.meta[i * 4 + 3],
      size: layout.shards.kin[i * 4], spin: layout.shards.kin[i * 4 + 1], ang: layout.shards.kin[i * 4 + 2], rm: layout.shards.kin[i * 4 + 3],
      prevPos: null, prevVis: false,
    });
  }
  const dustSamples = [];
  for (let i = 0; i < layout.dust.count; i += Math.max(1, Math.floor(layout.dust.count / 24))) {
    dustSamples.push({
      x: layout.dust.basePos[i * 3], y: layout.dust.basePos[i * 3 + 1], z: layout.dust.basePos[i * 3 + 2],
      seed: layout.dust.meta[i * 4], sign: layout.dust.meta[i * 4 + 1], wave: layout.dust.meta[i * 4 + 2], r: layout.dust.meta[i * 4 + 3],
      prevPos: null, prevVis: false,
    });
  }

  const dt = 1 / 60;
  const f = { t: 0, dt, c: controls.c, hits: controls.hits, peak: controls.peak };
  let maxSlabStep = 0;
  let maxShardStep = 0;
  let maxDustStep = 0;
  let sawVisibleShards = false;
  let sawVisibleDust = false;
  let sawClusterReascend = false;

  // 24 s at 60 Hz (song_t 15..39 s): covers idle (15.8), breakdown (21.5), build (29.85), drop (30.17),
  // 0..4 s post-drop calving/impact/rubble (30.17..34.17), and full re-assembly (34.17..39.0)!
  for (let stepIdx = 0; stepIdx < 24 * 60; stepIdx++) {
    f.t = (stepIdx + 1) * dt;
    controls.apply(replay.upTo(from + f.t), f.t);
    const st = ctrl.update(f);
    if (st.reascendingCount > 0) sawClusterReascend = true;

    for (const s of slabSamples) {
      const tr = evaluateSlabTransform(st, s.x, s.y, s.z, s.sx, s.sy, s.sz, s.cf, s.seed, s.sign, s.role, s.bay, s.wave);
      assert.ok(tr.pos.every(Number.isFinite) && tr.rot.every(Number.isFinite), "non-finite slab transform");
      assert.ok(tr.det > 0 && Number.isFinite(tr.det), `singular slab transform det=${tr.det}`);
      assert.ok(tr.bandIdx >= 0 && tr.bandIdx < BAND_COUNT, `invalid bandIdx ${tr.bandIdx}`);
      // Verify internal pivot lies strictly inside the slab's own bounding box.
      assert.ok(
        Math.abs(tr.pivot[0]) <= s.sx * 0.5 && Math.abs(tr.pivot[1]) <= s.sy * 0.5 && Math.abs(tr.pivot[2]) <= s.sz * 0.5,
        "slab tumble pivot outside local bounding box"
      );
      if (s.prevPos) {
        const d = Math.hypot(tr.pos[0] - s.prevPos[0], tr.pos[1] - s.prevPos[1], tr.pos[2] - s.prevPos[2]);
        if (d > maxSlabStep) maxSlabStep = d;
        // Max terminal velocity ~115 m/s * (1/60 s) = ~1.92 m/frame -> cap at 2.6 m/frame catches any teleport!
        assert.ok(d < 2.6, `slab teleport discontinuity d=${d.toFixed(3)} m at song_t=${(from + f.t).toFixed(2)}s`);
      }
      s.prevPos = tr.pos;
    }

    for (const sh of shardSamples) {
      const tr = evaluateShardTransform(st, sh.x, sh.y, sh.z, sh.seed, sh.sign, sh.wave, sh.size, sh.spin, sh.ang, sh.rm);
      assert.ok(tr.pos.every(Number.isFinite) && tr.rot.every(Number.isFinite) && tr.scale.every(Number.isFinite));
      if (tr.visible) {
        sawVisibleShards = true;
        assert.ok(tr.det > 0, `visible shard singular det=${tr.det}`);
        if (sh.prevVis && sh.prevPos) {
          const d = Math.hypot(tr.pos[0] - sh.prevPos[0], tr.pos[1] - sh.prevPos[1], tr.pos[2] - sh.prevPos[2]);
          if (d > maxShardStep) maxShardStep = d;
          assert.ok(d < 3.2, `shard teleport discontinuity d=${d.toFixed(3)} m at song_t=${(from + f.t).toFixed(2)}s`);
        }
      }
      sh.prevPos = tr.pos;
      sh.prevVis = tr.visible;
    }

    for (const du of dustSamples) {
      const tr = evaluateDustTransform(st, du.x, du.y, du.z, du.seed, du.sign, du.wave, du.r);
      assert.ok(tr.pos.every(Number.isFinite) && Number.isFinite(tr.radius) && tr.radius >= 0);
      if (tr.visible) {
        sawVisibleDust = true;
        if (du.prevVis && du.prevPos) {
          const d = Math.hypot(tr.pos[0] - du.prevPos[0], tr.pos[1] - du.prevPos[1], tr.pos[2] - du.prevPos[2]);
          if (d > maxDustStep) maxDustStep = d;
          assert.ok(d < 2.6, `dust teleport discontinuity d=${d.toFixed(3)} m at song_t=${(from + f.t).toFixed(2)}s`);
        }
      }
      du.prevPos = tr.pos;
      du.prevVis = tr.visible;
    }
  }

  assert.ok(sawVisibleShards, "shards never became visible across drop/rubble cycle");
  assert.ok(sawVisibleDust, "dust never became visible across drop/rubble cycle");
  assert.ok(sawClusterReascend, "clusters never entered re-assembly phase");
  assert.ok(maxSlabStep > 0.4, `expected active slab motion across drop, got maxSlabStep=${maxSlabStep}`);
});

// 5. Procedural textures: finite bytes, seamless border continuity, and basalt matte vs steel glossy separation.
test("procedural PBR textures: seamless wrap, matte basalt vs low-roughness steel separation", () => {
  const basalt = createBasaltTexture(101);
  const steel = createSteelTexture(202);
  assert.equal(basalt.image.width, TEXTURE_SIZE);
  assert.equal(steel.image.width, TEXTURE_SIZE);

  const bData = basalt.image.data;
  const sData = steel.image.data;
  let bRoughSum = 0, sRoughSum = 0;
  const pxCount = TEXTURE_SIZE * TEXTURE_SIZE;
  for (let i = 0; i < pxCount; i++) {
    bRoughSum += bData[i * 4 + 1] / 255;
    sRoughSum += sData[i * 4 + 1] / 255;
  }
  const bRoughMean = bRoughSum / pxCount;
  const sRoughMean = sRoughSum / pxCount;
  assert.ok(bRoughMean > 0.72, `basalt roughness mean ${bRoughMean.toFixed(3)} must stay matte (>0.72)`);
  assert.ok(sRoughMean < 0.30, `steel roughness mean ${sRoughMean.toFixed(3)} must stay tight metallic (<0.30)`);
  assert.ok(bRoughMean - sRoughMean > 0.48, "insufficient roughness contrast between basalt and steel");

  // Seamless wrap check: mean pixel difference across opposite borders stays small.
  for (const [name, data] of [["basalt", bData], ["steel", sData]]) {
    let diffLR = 0, diffTB = 0;
    for (let k = 0; k < TEXTURE_SIZE; k++) {
      const l = (k * TEXTURE_SIZE) * 4;
      const r = (k * TEXTURE_SIZE + TEXTURE_SIZE - 1) * 4;
      diffLR += Math.abs(data[l] - data[r]) + Math.abs(data[l + 1] - data[r + 1]);
      const t = k * 4;
      const bt = ((TEXTURE_SIZE - 1) * TEXTURE_SIZE + k) * 4;
      diffTB += Math.abs(data[t] - data[bt]) + Math.abs(data[t + 1] - data[bt + 1]);
    }
    assert.ok(diffLR / (TEXTURE_SIZE * 2) < 18, `${name} horizontal wrap seam too large`);
    assert.ok(diffTB / (TEXTURE_SIZE * 2) < 18, `${name} vertical wrap seam too large`);
  }
  basalt.dispose();
  steel.dispose();
});

// 6. Explicit GPU-safe budget guardrails preventing over-allocation or GPU lockup.
test("GPU-safe static budget totals (vertices, triangles, instances, draw calls, texture MB)", () => {
  const budget = computeGeometryBudget(201007);
  const texBytes = computeTextureBudgetBytes();
  const texMB = texBytes / (1024 * 1024);

  assert.ok(budget.drawCalls <= 12, `draw calls ${budget.drawCalls} exceeded cap (12)`);
  assert.ok(budget.totalInstances <= 6000, `instances ${budget.totalInstances} exceeded cap (6000)`);
  assert.ok(budget.totalRenderedVertices <= 900000, `rendered vertices ${budget.totalRenderedVertices} exceeded cap (900k)`);
  assert.ok(budget.totalRenderedTriangles <= 300000, `rendered triangles ${budget.totalRenderedTriangles} exceeded cap (300k)`);
  assert.ok(texMB <= 8.0, `procedural texture budget ${texMB.toFixed(2)} MB exceeded cap (8 MB)`);
});
