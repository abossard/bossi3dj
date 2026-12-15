// Gravity Lattice production scene for three/kit (v0.4, WebGPU + TSL).
// Two monumental towers of instanced basalt and blackened steel slabs sliced by an active
// cobalt-indigo tectonic datum plane. Zero per-frame heap allocations, zero CPU slab loops.
import * as THREE from "three/webgpu";
import { createController } from "./control.js";
import {
  buildArchitectureLayout,
  buildInstancedDustGeometry,
  buildInstancedShardGeometry,
  buildInstancedSlabGeometry,
  createCantileverNotchBlock,
  createDatumGeometry,
  createFlangedSteelRib,
  createFracturedShardGeometry,
  createSplitPillarBlock,
  createSteppedBasaltSlab,
} from "./geometry.js";
import {
  createDatumMaterial,
  createDustMaterial,
  createSceneUniforms,
  createShardMaterial,
  createSlabMaterial,
} from "./shaders.js";
import { createBasaltTexture, createSteelTexture } from "./textures.js";

// Module-level scratch vectors for zero-allocation camera basis updates.
const _camForward = new THREE.Vector3();
const _camRight = new THREE.Vector3();
const _camUp = new THREE.Vector3();
const _worldUp = new THREE.Vector3(0, 1, 0);

// Circular ring of resolved GPU telemetry samples (zero allocations on hot path).
const TELEM_RING = 256;

function parseValueMode() {
  if (typeof location === "undefined") return false;
  const q = new URLSearchParams(location.search);
  const v = q.get("value");
  return v === "1" || v === "true" || q.get("pass") === "value";
}

export default {
  name: "gravity_lattice",

  async init(ctx) {
    const valueMode = parseValueMode();
    const controller = createController({ seed: ctx.seed });
    const u = createSceneUniforms(valueMode);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x000000);

    const camera = new THREE.PerspectiveCamera(54, ctx.width / ctx.height, 1.0, 580);
    camera.position.set(0, -64, 48);
    camera.lookAt(0, 64, -54);
    camera.updateMatrixWorld(true);

    // Bake seamless 512x512 hardware-mipmapped PBR textures for cleaved basalt and directional brushed blackened steel.
    const textures = {
      basalt: createBasaltTexture(101 + (ctx.seed | 0) * 17),
      steel: createSteelTexture(202 + (ctx.seed | 0) * 31),
    };

    // Build modular architectural geometry kit (4 bevelled slab profiles + cleaved shards + beam-lit dust + datum ribbon).
    const layout = buildArchitectureLayout(201007 + (ctx.seed | 0) * 131);
    const profiles = [
      createSteppedBasaltSlab(),
      createFlangedSteelRib(),
      createCantileverNotchBlock(),
      createSplitPillarBlock(),
    ];

    const disposables = [textures.basalt, textures.steel, ...profiles];
    let totalSlabInstances = 0;

    for (let i = 0; i < profiles.length; i++) {
      const bucket = layout.slabBuckets[i];
      totalSlabInstances += bucket.count;
      const attrs = buildInstancedSlabGeometry(profiles[i], bucket);
      const mat = createSlabMaterial(u, attrs, textures);
      const mesh = new THREE.Mesh(attrs.inst, mat);
      mesh.name = `TowerSlabs_Profile${i}`;
      mesh.frustumCulled = false;
      scene.add(mesh);
      disposables.push(attrs.inst, mat);
    }

    // Cleaved irregular basalt shards (visible in scene graph from frame 0 for zero-stall compileAsync).
    const shardBase = createFracturedShardGeometry();
    const shardAttrs = buildInstancedShardGeometry(shardBase, layout.shards);
    const shardMat = createShardMaterial(u, shardAttrs, textures);
    const shardMesh = new THREE.Mesh(shardAttrs.inst, shardMat);
    shardMesh.name = "FracturedShards";
    shardMesh.frustumCulled = false;
    scene.add(shardMesh);
    disposables.push(shardBase, shardAttrs.inst, shardMat);

    // Beam-lit chasm dust (illuminated strictly inside the cobalt datum plane).
    const dustAttrs = buildInstancedDustGeometry(layout.dust);
    const dustMat = createDustMaterial(u, dustAttrs);
    const dustMesh = new THREE.Mesh(dustAttrs.inst, dustMat);
    dustMesh.name = "ChasmBeamDust";
    dustMesh.frustumCulled = false;
    scene.add(dustMesh);
    disposables.push(dustAttrs.inst, dustMat);

    // Active 3D tectonic datum ribbon plane (focal character).
    const datumGeo = createDatumGeometry();
    const datumMat = createDatumMaterial(u);
    const datumMesh = new THREE.Mesh(datumGeo, datumMat);
    datumMesh.name = "TectonicDatumPlane";
    datumMesh.frustumCulled = false;
    datumMesh.renderOrder = 2;
    scene.add(datumMesh);
    disposables.push(datumGeo, datumMat);

    // Configure kit post chain (value mode disables bloom and grade cleanly).
    ctx.post.grade = null;
    if (valueMode) {
      ctx.post.exposure = 1.0;
      ctx.post.bloom.strength = 0.0;
      ctx.post.bloom.threshold = 1.25;
      ctx.post.bloom.radius = 0.25;
    } else {
      ctx.post.exposure = 1.02;
      ctx.post.bloom.strength = 0.22;
      ctx.post.bloom.threshold = 1.22;
      ctx.post.bloom.radius = 0.26;
    }

    // Pre-compile every material pipeline across the scene up front via renderer.compileAsync.
    // Note: createPost() also pre-warms all MSAA4 scale slots immediately after init returns.
    await ctx.renderer.compileAsync(scene, camera);

    // Pre-allocated GPU telemetry ring for capture & budget verification (zero hot-path allocations).
    const gpuRingScene = new Float32Array(TELEM_RING);
    const gpuRingTotal = new Float32Array(TELEM_RING);
    const gpuRingTime = new Float32Array(TELEM_RING);
    const gpuRingShot = new Int8Array(TELEM_RING);
    const gpuRingDropFlag = new Uint8Array(TELEM_RING);
    const gpuRingCutFlag = new Uint8Array(TELEM_RING);
    let gpuRingHead = 0;
    let gpuRingCount = 0;
    let lastResolvedCount = -1;
    let pendingDropMark = 0;
    let pendingCutMark = 0;

    this._ctx = ctx;
    this._controller = controller;
    this._u = u;
    this._camera = camera;
    this._valueMode = valueMode;
    this._disposables = disposables;
    this._gpuRing = {
      scene: gpuRingScene,
      total: gpuRingTotal,
      time: gpuRingTime,
      shot: gpuRingShot,
      dropFlag: gpuRingDropFlag,
      cutFlag: gpuRingCutFlag,
      record(simTime, shot, hadDrop, hadCut) {
        if (hadDrop) pendingDropMark = 3;
        if (hadCut) pendingCutMark = 3;
        const g = ctx.post.gpu;
        if (!g || g.resolvedCount === lastResolvedCount) return;
        lastResolvedCount = g.resolvedCount;
        const idx = gpuRingHead;
        gpuRingScene[idx] = g.passes ? g.passes.scene : 0;
        gpuRingTotal[idx] = g.totalGpuMs || 0;
        gpuRingTime[idx] = simTime;
        gpuRingShot[idx] = shot;
        gpuRingDropFlag[idx] = pendingDropMark > 0 ? 1 : 0;
        gpuRingCutFlag[idx] = pendingCutMark > 0 ? 1 : 0;
        if (pendingDropMark > 0) pendingDropMark--;
        if (pendingCutMark > 0) pendingCutMark--;
        gpuRingHead = (gpuRingHead + 1) % TELEM_RING;
        if (gpuRingCount < TELEM_RING) gpuRingCount++;
      },
      snapshot() {
        const out = [];
        const start = (gpuRingHead - gpuRingCount + TELEM_RING) % TELEM_RING;
        for (let i = 0; i < gpuRingCount; i++) {
          const idx = (start + i) % TELEM_RING;
          out.push({
            t: gpuRingTime[idx],
            sceneMs: gpuRingScene[idx],
            totalMs: gpuRingTotal[idx],
            shot: gpuRingShot[idx],
            drop: gpuRingDropFlag[idx] === 1,
            cut: gpuRingCutFlag[idx] === 1,
          });
        }
        return out;
      },
    };

    // Expose read-only diagnostics on globalThis for automated headless capture & GPU profiling.
    if (typeof globalThis !== "undefined") {
      globalThis.__gravityLattice = {
        valueMode,
        counts: {
          slabs: totalSlabInstances,
          shards: layout.shards.count,
          dust: layout.dust.count,
        },
        getGpu: () => ctx.post.gpu,
        getScale: () => ctx.post.scale,
        getState: () => controller.state,
        getGpuSamples: () => this._gpuRing.snapshot(),
        async quiesce() {
          if (typeof globalThis.requestAnimationFrame === "function") {
            globalThis.requestAnimationFrame = () => 0;
          }
          // Let any already-queued rAF callback finish before draining GPU work and timestamp queries.
          await new Promise((r) => setTimeout(r, 35));
          const backend = ctx.renderer?.backend;
          for (let attempt = 0; attempt < 3; attempt++) {
            try { await backend?.device?.queue?.onSubmittedWorkDone?.(); } catch {}
            const pool = backend?.timestampQueryPool?.render;
            if (pool?.pendingResolve) {
              try { await pool.pendingResolve; } catch {}
            } else {
              break;
            }
          }
          return true;
        },
      };
    }

    return { scene, camera };
  },

  update(f) {
    const st = this._controller.update(f);
    const u = this._u;
    const cam = this._camera;
    const post = this._ctx.post;

    // 1. Update camera transform & FOV in place (zero allocations).
    cam.position.set(st.camPos[0], st.camPos[1], st.camPos[2]);
    if (Math.abs(cam.fov - st.camFov) > 1e-4) {
      cam.fov = st.camFov;
      cam.updateProjectionMatrix();
    }
    cam.lookAt(st.camTarget[0], st.camTarget[1], st.camTarget[2]);
    if (Math.abs(st.camRoll) > 1e-5) cam.rotateZ(st.camRoll);
    cam.updateMatrixWorld(true);

    // Derive camera right & up basis vectors for GPU dust billboarding.
    _camForward.set(
      st.camTarget[0] - st.camPos[0],
      st.camTarget[1] - st.camPos[1],
      st.camTarget[2] - st.camPos[2]
    ).normalize();
    _camRight.crossVectors(_camForward, _worldUp).normalize();
    _camUp.crossVectors(_camRight, _camForward).normalize();

    u.uCamPos.value.set(st.camPos[0], st.camPos[1], st.camPos[2]);
    u.uCamRight.value.copy(_camRight);
    u.uCamUp.value.copy(_camUp);

    // 2. Sync scene shader uniforms in place (zero allocations).
    u.uDatumY.value = st.datumY;
    u.uDatumTilt.value = st.datumTilt;
    u.uDatumRippleAmp.value = st.datumRippleAmp;
    u.uDatumRippleFreq.value = st.datumRippleFreq;
    u.uDatumSplitWidth.value = st.datumSplitWidth;
    u.uDatumGlow.value = st.datumGlow;
    u.uDatumCoreGain.value = st.datumCoreGain;
    u.uDatumWakeY.value = st.datumWakeY;
    u.uDatumWakeStrength.value = st.datumWakeStrength;
    u.uCobaltRgb.value.set(st.cobaltRgb[0], st.cobaltRgb[1], st.cobaltRgb[2]);

    u.uKeyDir.value.set(st.keyDir[0], st.keyDir[1], st.keyDir[2]);
    u.uKeyInt.value = st.keyIntensity;
    u.uCounterInt.value = st.counterIntensity;
    u.uFillInt.value = st.fillIntensity;

    u.uShearMeters.value = st.shearMeters;
    u.uShearLift.value = st.shearLiftMeters;
    u.uBassTremor.value = st.bassTremor;
    u.uCollapse.value = st.collapseDepth;
    u.uDropPulse.value = st.dropPulse;
    u.uDropEnv.value = st.dropEnv;
    u.uShockEnv.value = st.shockEnv;
    u.uStrobeFlash.value = st.strobeFlash;
    u.uBuildTension.value = st.buildTension;
    u.uBreakdownPoise.value = st.breakdownPoise;
    u.uBeatPulse.value = st.beatPulse;
    u.uDriftPhase.value = st.driftPhase;
    u.uSimTime.value = st.simTime;

    u.uWave0.value.set(st.wave0Age, st.wave0Amp, st.wave0OriginY, st.wave0Radius);
    u.uWave1.value.set(st.wave1Age, st.wave1Amp, st.wave1OriginY, st.wave1Radius);

    const bf = st.bandFallPhase;
    u.uBandFall0.value.set(bf[0], bf[1], bf[2], bf[3]);
    u.uBandFall1.value.set(bf[4], bf[5], bf[6], bf[7]);

    const bw = st.bandGlowWake;
    u.uBandWake0.value.set(bw[0], bw[1], bw[2], bw[3]);
    u.uBandWake1.value.set(bw[4], bw[5], bw[6], bw[7]);

    // 3. Drive kit post chain live (exposure, bloom); value mode keeps bloom off & exposure 1.0.
    if (this._valueMode) {
      post.exposure = 1.0;
      post.bloom.strength = 0.0;
    } else {
      post.exposure = st.exposure;
      post.bloom.strength = st.bloomStrength;
      post.bloom.threshold = st.bloomThreshold;
      post.bloom.radius = st.bloomRadius;
    }

    // 4. Record any newly resolved GPU timestamp sample into pre-allocated ring.
    const hadDrop = (f.hits && f.hits.drop > 0) || st.dropAge < 0.05;
    this._gpuRing.record(st.simTime, st.shot, hadDrop, st.shotChanged);
  },

  dispose() {
    if (!this._disposables) return;
    for (let i = 0; i < this._disposables.length; i++) {
      this._disposables[i].dispose();
    }
    this._disposables.length = 0;
  },
};
