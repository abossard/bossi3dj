// Adversarial WebGPU test suite for three/kit/runtime/post.js and comparative AA / upscaler / bloom probes.
// Driven by three/tests/kit_post_check.mjs via CDP on 127.0.0.1:18081.
import * as THREE from "three/webgpu";
import {
  Fn,
  Loop,
  agxToneMapping,
  color,
  cos,
  float,
  floor,
  int,
  luminance,
  mix,
  mrt,
  output,
  pass,
  positionLocal,
  renderOutput,
  sRGBTransferOETF,
  screenCoordinate,
  screenUV,
  select,
  sin,
  smoothstep,
  texture,
  uniform,
  uv,
  vec2,
  vec3,
  vec4,
  velocity,
} from "three/tsl";
import { bloom as stockBloom } from "three/addons/tsl/display/BloomNode.js";
import { fxaa } from "three/addons/tsl/display/FXAANode.js";
import { smaa } from "three/addons/tsl/display/SMAANode.js";
import { traa } from "three/addons/tsl/display/TRAANode.js";
import { taau } from "three/addons/tsl/display/TAAUNode.js";
import { fsr1 } from "three/addons/tsl/display/FSR1Node.js";
import { createPost } from "/kit/runtime/post.js";

const W = 1920;
const H = 1080;

const stageCanvas = document.getElementById("stage");
const readbackCanvas = document.createElement("canvas");
readbackCanvas.width = W;
readbackCanvas.height = H;
const readbackCtx = readbackCanvas.getContext("2d", { willReadFrequently: true });

function waitRaf() {
  return new Promise((r) => requestAnimationFrame(r));
}

function readRegion(x, y, w, h) {
  readbackCtx.drawImage(stageCanvas, 0, 0);
  return readbackCtx.getImageData(x, y, w, h).data;
}

function readFull() {
  readbackCtx.drawImage(stageCanvas, 0, 0);
  return readbackCtx.getImageData(0, 0, W, H).data;
}

function lumaAt(data, idx) {
  return (0.2126 * data[idx] + 0.7152 * data[idx + 1] + 0.0722 * data[idx + 2]) / 255;
}

function meanLuma(data) {
  let s = 0;
  const n = data.length / 4;
  for (let i = 0; i < data.length; i += 4) s += lumaAt(data, i);
  return s / n;
}

function meanAbsLumaDiff(a, b) {
  let s = 0;
  const n = a.length / 4;
  for (let i = 0; i < a.length; i += 4) s += Math.abs(lumaAt(a, i) - lumaAt(b, i));
  return s / n;
}

function psnrRGB(a, b) {
  let mse = 0;
  const n = (a.length / 4) * 3;
  for (let i = 0; i < a.length; i += 4) {
    const dr = a[i] - b[i];
    const dg = a[i + 1] - b[i + 1];
    const db = a[i + 2] - b[i + 2];
    mse += dr * dr + dg * dg + db * db;
  }
  mse /= n;
  if (mse < 1e-12) return 99.0;
  return 10 * Math.log10((255 * 255) / mse);
}

function diffStatsRGB(a, b) {
  let sum = 0;
  let maxD = 0;
  const n = a.length / 4;
  const deltas = new Float32Array(n);
  for (let i = 0, p = 0; i < a.length; i += 4, p++) {
    const d = Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2]));
    deltas[p] = d;
    sum += d;
    if (d > maxD) maxD = d;
  }
  deltas.sort();
  return {
    mean: sum / n,
    p99: deltas[Math.min(n - 1, Math.floor(n * 0.99))],
    max: maxD,
  };
}

function makeFullscreenScene(fragmentNode) {
  const sc = new THREE.Scene();
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const mat = new THREE.MeshBasicNodeMaterial();
  mat.depthTest = false;
  mat.depthWrite = false;
  mat.colorNode = fragmentNode;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat);
  sc.add(mesh);
  return { scene: sc, camera: cam, mesh, material: mat };
}

// Match kit.js renderer setup exactly (antialias: true, no trackTimestamp passed).
const renderer = new THREE.WebGPURenderer({
  canvas: stageCanvas,
  antialias: true,
  powerPreference: "high-performance",
});
await renderer.init();
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);

const backendName = renderer.backend.isWebGPUBackend ? "webgpu" : "webgl2";
let activePost = null;

// --- Scene 1: Calibration (256-step linear ramp, primaries, exact black floor) ---
function createCalibrationScene() {
  const frag = Fn(() => {
    const p = uv();
    const y = float(1.0).sub(p.y); // top=0, bottom=1
    const x = p.x;

    // Top band: 256-step linear ramp 0..1
    const stepVal = floor(x.mul(256.0)).div(255.0).clamp(0.0, 1.0);
    const rampCol = vec3(stepVal);

    // Middle band: 8 primary / reference swatches
    const idx = floor(x.mul(8.0));
    const sw0 = vec3(1.0, 0.0, 0.0);
    const sw1 = vec3(0.0, 1.0, 0.0);
    const sw2 = vec3(0.0, 0.0, 1.0);
    const sw3 = vec3(0.0, 1.0, 1.0);
    const sw4 = vec3(1.0, 0.0, 1.0);
    const sw5 = vec3(1.0, 1.0, 0.0);
    const sw6 = vec3(0.18, 0.18, 0.18);
    const sw7 = vec3(1.0, 1.0, 1.0);
    let patchCol = sw0;
    patchCol = idx.greaterThanEqual(1.0).select(sw1, patchCol);
    patchCol = idx.greaterThanEqual(2.0).select(sw2, patchCol);
    patchCol = idx.greaterThanEqual(3.0).select(sw3, patchCol);
    patchCol = idx.greaterThanEqual(4.0).select(sw4, patchCol);
    patchCol = idx.greaterThanEqual(5.0).select(sw5, patchCol);
    patchCol = idx.greaterThanEqual(6.0).select(sw6, patchCol);
    patchCol = idx.greaterThanEqual(7.0).select(sw7, patchCol);

    // Bottom band: exact black (0, 0, 0)
    const isMid = y.greaterThanEqual(0.5).and(y.lessThan(0.75));
    const isBlack = y.greaterThanEqual(0.75);
    const col = isBlack.select(vec3(0.0), isMid.select(patchCol, rampCol));
    return vec4(col, 1.0);
  });
  return makeFullscreenScene(frag());
}

// --- Scene 2: HDR impulse + NaN/Inf/-1 resilience ---
function createImpulseScene() {
  const uZero = uniform(0.0);
  const uBlockMode = uniform(0.0);
  const frag = Fn(() => {
    const px = floor(screenCoordinate.xy);
    const yOk = px.y.equal(540.0);
    const is1000 = yOk.and(px.x.equal(320.0));
    const is65504 = yOk.and(px.x.equal(640.0));
    const isInf = yOk.and(px.x.equal(960.0));
    const isNaN = yOk.and(px.x.equal(1280.0));
    const isNeg = yOk.and(px.x.equal(1600.0));

    // Runtime-computed +Inf and NaN so WGSL compiler cannot fold them out.
    const posInf = float(1.0).div(uZero);
    const nanVal = uZero.div(uZero);

    let c = vec3(0.0);
    c = is1000.select(vec3(1000.0), c);
    c = is65504.select(vec3(65504.0), c);
    c = isInf.select(vec3(posInf), c);
    c = isNaN.select(vec3(nanVal), c);
    c = isNeg.select(vec3(-1.0), c);

    // Optional 16x16 bright block at center for bloom energy-conservation test.
    const inBlock = px.x.greaterThanEqual(952.0).and(px.x.lessThan(968.0))
      .and(px.y.greaterThanEqual(532.0)).and(px.y.lessThan(548.0));
    const blockCol = inBlock.select(vec3(4.0, 2.8, 1.6), vec3(0.0));
    const out = uBlockMode.greaterThan(0.5).select(blockCol, c);
    return vec4(out, 1.0);
  });
  return { ...makeFullscreenScene(frag()), uZero, uBlockMode };
}

// --- Scene 3: Dark 0..0.08 linear ramp with exact pure-black left strip ---
function createDarkRampScene() {
  const frag = Fn(() => {
    const x = screenCoordinate.x;
    const isBlackStrip = x.lessThan(240.0);
    const t = x.sub(240.0).div(float(W - 240)).clamp(0.0, 1.0);
    // Smooth linear HDR ramp from 0.0001 to 0.08.
    const val = t.mul(0.08);
    const col = isBlackStrip.select(vec3(0.0), vec3(val));
    return vec4(col, 1.0);
  });
  return makeFullscreenScene(frag());
}

// --- Scene 4: Adversarial VJ 3D scene (thin 0.5 px HDR line, sub-pixel stars, non-velocity motion, dialable frag load) ---
function createAdversarialScene() {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);
  const camera = new THREE.PerspectiveCamera(45, W / H, 0.1, 200);
  camera.position.set(0, 0, 10);
  camera.lookAt(0, 0, 0);

  // Sub-group 1: Slowly moving 0.5 px bright HDR thin line + diagonal high-contrast slab edge.
  const lineGroup = new THREE.Group();
  const lineMat = new THREE.MeshBasicNodeMaterial();
  lineMat.colorNode = vec3(12.0, 10.5, 9.0);
  // At z=0, camera z=10, fov=45 deg: visible height = 2*10*tan(22.5 deg) = 8.284 units -> 1 px = 0.00767 units.
  const pxUnit = (2 * 10 * Math.tan((45 * Math.PI) / 360)) / H;
  const thinLine = new THREE.Mesh(new THREE.PlaneGeometry(5.5, pxUnit * 0.55), lineMat);
  thinLine.rotation.z = (11.5 * Math.PI) / 180;
  thinLine.position.set(0, 0.25, 0);
  lineGroup.add(thinLine);

  // Second high-contrast diagonal blade for upscaler / AA edge comparison.
  const edgeMat = new THREE.MeshBasicNodeMaterial();
  edgeMat.colorNode = vec3(3.2, 1.8, 0.7);
  const edgeBlade = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 0.65), edgeMat);
  edgeBlade.rotation.z = (23 * Math.PI) / 180;
  edgeBlade.position.set(0, -0.35, -0.1);
  lineGroup.add(edgeBlade);
  scene.add(lineGroup);

  // Sub-group 2: Sparse moving sub-pixel HDR stars + thin grid (bloom firefly hazard).
  const starGroup = new THREE.Group();
  const starGeo = new THREE.PlaneGeometry(pxUnit * 0.55, pxUnit * 0.55);
  const starMat = new THREE.MeshBasicNodeMaterial();
  starMat.colorNode = vec3(45.0, 36.0, 28.0);
  const starMesh = new THREE.InstancedMesh(starGeo, starMat, 48);
  const dummy = new THREE.Object3D();
  let s = 1337;
  const rnd = () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
  for (let i = 0; i < 48; i++) {
    dummy.position.set((rnd() - 0.5) * 7.2, (rnd() - 0.5) * 4.0, 0);
    dummy.scale.setScalar(0.45 + rnd() * 0.55);
    dummy.updateMatrix();
    starMesh.setMatrixAt(i, dummy.matrix);
  }
  starMesh.instanceMatrix.needsUpdate = true;
  starGroup.add(starMesh);
  // Sparse thin bright HDR grid lines
  const gridMat = new THREE.MeshBasicNodeMaterial();
  gridMat.colorNode = vec3(16.0, 13.0, 22.0);
  for (let g = -2; g <= 2; g++) {
    const hbar = new THREE.Mesh(new THREE.PlaneGeometry(6.4, pxUnit * 0.45), gridMat);
    hbar.position.set(0, g * 0.85, -0.05);
    hbar.rotation.z = 0.09;
    starGroup.add(hbar);
  }
  starGroup.visible = false;
  scene.add(starGroup);

  // Sub-group 3: Hard camera cut / strobe geometry (left bright column A, right orange monolith B).
  const cutGroup = new THREE.Group();
  const colAMat = new THREE.MeshBasicNodeMaterial();
  colAMat.colorNode = vec3(6.0, 8.0, 12.0);
  const colA = new THREE.Mesh(new THREE.BoxGeometry(1.4, 4.2, 1.4), colAMat);
  colA.position.set(-2.6, 0, 0);
  cutGroup.add(colA);

  const colBMat = new THREE.MeshBasicNodeMaterial();
  colBMat.colorNode = vec3(5.0, 2.2, 0.5);
  const colB = new THREE.Mesh(new THREE.BoxGeometry(1.6, 3.6, 1.6), colBMat);
  colB.position.set(3.8, 0.2, 0);
  colB.rotation.y = 0.5;
  cutGroup.add(colB);

  const strobeMat = new THREE.MeshBasicNodeMaterial();
  strobeMat.colorNode = vec3(4.0, 4.0, 4.0);
  const strobePlane = new THREE.Mesh(new THREE.PlaneGeometry(30, 20), strobeMat);
  strobePlane.position.set(0, 0, 2.5);
  strobePlane.visible = false;
  cutGroup.add(strobePlane);
  cutGroup.visible = false;
  scene.add(cutGroup);

  // Sub-group 4: Moving raymarched ring + vertex-displaced monolith WITHOUT velocity vectors.
  const noVelGroup = new THREE.Group();
  const uMotionT = uniform(0.0);
  const rayMat = new THREE.MeshBasicNodeMaterial();
  rayMat.depthTest = false;
  rayMat.depthWrite = false;
  rayMat.colorNode = Fn(() => {
    const p = uv().sub(0.5).mul(vec2(W / H, 1.0));
    const cx = sin(uMotionT.mul(3.4)).mul(0.32);
    const cy = cos(uMotionT.mul(2.1)).mul(0.14);
    const d = p.sub(vec2(cx, cy)).length();
    const ring = smoothstep(0.018, 0.002, d.sub(0.18).abs());
    const core = smoothstep(0.06, 0.0, d);
    return vec3(ring.mul(8.0).add(core.mul(2.5)), ring.mul(5.5).add(core.mul(1.8)), ring.mul(12.0).add(core.mul(3.5)));
  })();
  const rayQuad = new THREE.Mesh(new THREE.PlaneGeometry(14.7, 8.28), rayMat);
  rayQuad.position.set(0, 0, -0.5);
  noVelGroup.add(rayQuad);

  // Vertex-displaced ribbon (static transform, animated purely in vertex shader -> zero object velocity).
  const dispMat = new THREE.MeshBasicNodeMaterial();
  dispMat.positionNode = Fn(() => {
    const p = positionLocal.toVar();
    p.x.addAssign(sin(uMotionT.mul(5.0).add(p.y.mul(2.2))).mul(0.85));
    return p;
  })();
  dispMat.colorNode = vec3(4.5, 1.4, 0.4);
  const dispMesh = new THREE.Mesh(new THREE.PlaneGeometry(0.42, 3.2, 2, 32), dispMat);
  dispMesh.position.set(0, 0, 0.2);
  noVelGroup.add(dispMesh);
  noVelGroup.visible = false;
  scene.add(noVelGroup);

  // Sub-group 5: Dialable fragment load plane for closed-loop scaler testing.
  const uFragIter = uniform(0);
  const loadMat = new THREE.MeshBasicNodeMaterial();
  loadMat.depthTest = false;
  loadMat.depthWrite = false;
  loadMat.colorNode = Fn(() => {
    const p = uv();
    const acc = vec3(0.02, 0.03, 0.05).toVar();
    Loop({ start: int(0), end: uFragIter, type: "int", condition: "<" }, ({ i }) => {
      const fi = float(i).mul(0.017).add(p.x.mul(6.283));
      const a = sin(fi.add(acc.x)).mul(0.5).add(0.5);
      const b = cos(fi.mul(1.37).add(p.y.mul(6.283)).add(acc.y)).mul(0.5).add(0.5);
      acc.x.assign(mix(acc.x, a, 0.15));
      acc.y.assign(mix(acc.y, b, 0.15));
      acc.z.assign(mix(acc.z, a.mul(b), 0.15));
    });
    return acc.mul(0.8);
  })();
  const loadMesh = new THREE.Mesh(new THREE.PlaneGeometry(16, 9), loadMat);
  loadMesh.position.set(0, 0, -1.0);
  loadMesh.visible = false;
  scene.add(loadMesh);

  function setMode(mode) {
    lineGroup.visible = mode === "line" || mode === "upscale";
    starGroup.visible = mode === "stars";
    cutGroup.visible = mode === "cut";
    noVelGroup.visible = mode === "novel";
    loadMesh.visible = mode === "load";
    strobePlane.visible = false;
    camera.position.set(0, 0, 10);
    camera.lookAt(0, 0, 0);
    camera.updateMatrixWorld();
  }

  return {
    scene,
    camera,
    pxUnit,
    thinLine,
    edgeBlade,
    starGroup,
    strobePlane,
    uMotionT,
    uFragIter,
    setMode,
  };
}

// Helper: measure warmed GPU timestamps for an arbitrary render function over N frames.
async function measureGpuMs(renderFn, frames = 60, warmup = 12) {
  const pool = renderer.backend.timestampQueryPool?.render;
  for (let i = 0; i < warmup; i++) {
    renderFn(i);
    await waitRaf();
  }
  if (pool && pool.currentQueryIndex > 0) await renderer.resolveTimestampsAsync("render");

  const samples = [];
  const wallTimes = [];
  for (let i = 0; i < frames; i++) {
    const t0 = performance.now();
    renderFn(warmup + i);
    const gpuMs = await renderer.resolveTimestampsAsync("render");
    const t1 = performance.now();
    wallTimes.push(t1 - t0);
    if (typeof gpuMs === "number" && Number.isFinite(gpuMs) && gpuMs >= 0) {
      samples.push(gpuMs);
    }
    await waitRaf();
  }

  samples.sort((a, b) => a - b);
  const mean = samples.length ? samples.reduce((a, b) => a + b, 0) / samples.length : 0;
  const p50 = samples.length ? samples[Math.floor(samples.length * 0.5)] : 0;
  const p95 = samples.length ? samples[Math.min(samples.length - 1, Math.floor(samples.length * 0.95))] : 0;
  // Detect quantization step (minimum non-zero difference between sorted unique values).
  let minStep = Infinity;
  for (let i = 1; i < samples.length; i++) {
    const d = samples[i] - samples[i - 1];
    if (d > 1e-6 && d < minStep) minStep = d;
  }
  return {
    frames: samples.length,
    meanMs: Number(mean.toFixed(4)),
    p50Ms: Number(p50.toFixed(4)),
    p95Ms: Number(p95.toFixed(4)),
    quantizationStepMs: Number.isFinite(minStep) ? Number(minStep.toFixed(4)) : null,
    meanWallMs: Number((wallTimes.reduce((a, b) => a + b, 0) / wallTimes.length).toFixed(3)),
  };
}

// Helper: build a RenderPipeline variant for AA/upscaler/BloomNode comparisons.
async function buildComparisonPipeline(kind, scene, camera, scale = 1.0, bloomCfg = null) {
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1.0;

  const rp = new THREE.RenderPipeline(renderer);
  const useTemporal = kind === "traa" || kind === "taau" || kind === "traa_cutflush";
  const samples = kind === "msaa4" || kind === "msaa4_fxaa" ? 4 : 0;

  const scenePass = pass(scene, camera, {
    samples,
    storeMultisampledColorBuffer: false,
    storeMultisampledDepthBuffer: false,
  });
  scenePass.setResolutionScale(scale);

  if (useTemporal) {
    scenePass.setMRT(mrt({ output, velocity }));
  }

  let colorNode = scenePass.getTextureNode("output");
  let temporalNode = null;

  if (kind === "traa" || kind === "traa_cutflush") {
    temporalNode = traa(colorNode, scenePass.getTextureNode("depth"), scenePass.getTextureNode("velocity"), camera);
    colorNode = temporalNode;
  } else if (kind === "taau") {
    temporalNode = taau(colorNode, scenePass.getTextureNode("depth"), scenePass.getTextureNode("velocity"), camera);
    colorNode = temporalNode;
  }

  let bloomNode = null;
  if (bloomCfg && bloomCfg.strength > 0) {
    bloomNode = stockBloom(colorNode, bloomCfg.strength, bloomCfg.radius, bloomCfg.threshold);
    colorNode = colorNode.add(bloomNode);
  }

  if (kind === "fxaa" || kind === "msaa4_fxaa") {
    rp.outputColorTransform = false;
    const tonemappedSrgb = renderOutput(colorNode, THREE.AgXToneMapping, THREE.SRGBColorSpace);
    rp.outputNode = fxaa(tonemappedSrgb);
  } else if (kind === "smaa") {
    rp.outputColorTransform = false;
    const tonemappedLin = renderOutput(colorNode, THREE.AgXToneMapping, THREE.LinearSRGBColorSpace);
    const smaaOut = smaa(tonemappedLin);
    rp.outputNode = vec4(sRGBTransferOETF(smaaOut.rgb), float(1.0));
  } else if (kind === "fsr1") {
    rp.outputColorTransform = false;
    // FSR1 RCAS requires post-tonemapped perceptual [0, 1] input.
    const tonemappedSrgb = renderOutput(colorNode, THREE.AgXToneMapping, THREE.SRGBColorSpace);
    rp.outputNode = fsr1(tonemappedSrgb, 0.2, false);
  } else {
    rp.outputColorTransform = true;
    rp.outputNode = colorNode;
  }

  rp.needsUpdate = true;

  // Wait for SMAA async data-URL Image LUTs if needed.
  if (kind === "smaa") {
    await new Promise((r) => setTimeout(r, 150));
  }

  // Warm up render so all pipelines compile before measurement.
  rp.render();
  await waitRaf();

  const prevCamMat = new THREE.Matrix4().copy(camera.matrixWorld);
  function render() {
    if (kind === "traa_cutflush" && temporalNode) {
      // Detect hard camera cut and flush temporal history by resetting target dimensions/seeding.
      let maxDelta = 0;
      for (let i = 0; i < 16; i++) {
        maxDelta = Math.max(maxDelta, Math.abs(camera.matrixWorld.elements[i] - prevCamMat.elements[i]));
      }
      if (maxDelta > 0.25) {
        // Force TRAA history re-seed on next updateBefore.
        temporalNode._historyRenderTarget.width = 0;
      }
      prevCamMat.copy(camera.matrixWorld);
    }
    rp.render();
  }

  function dispose() {
    rp.dispose();
    scenePass.dispose();
    if (temporalNode) temporalNode.dispose();
    if (bloomNode) bloomNode.dispose();
  }

  return { render, dispose, bloomNode, temporalNode, scenePass, rp };
}

// Store live scene refs for multi-step CDP calls (screenshots & heap checks happen from kit_post_check.mjs).
const adv = createAdversarialScene();
const impulse = createImpulseScene();
const darkRamp = createDarkRampScene();
const gradeGain = uniform(1.0);
let sweepSettings = null;
let sweepPost = null;

window.__postProbe = {
  backend: backendName,

  // 1. Colour parity & pure black floor check.
  async runParityAndBlackFloor() {
    const cal = createCalibrationScene();
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.AgXToneMapping;
    renderer.toneMappingExposure = 1.0;
    await renderer.compileAsync(cal.scene, cal.camera);
    renderer.setRenderTarget(null);
    renderer.render(cal.scene, cal.camera);
    const refData = readFull();

    const settings = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
    const post = await createPost(renderer, cal.scene, cal.camera, settings);
    post.setScale(1.0, true);

    // Undithered parity
    post.setDitherEnabled(false);
    post.render();
    const undithData = readFull();

    // Dithered parity
    post.setDitherEnabled(true);
    post.render();
    const dithData = readFull();

    let maxRampDiffUndith = 0;
    let maxRampDiffDith = 0;
    for (let x = 2; x < W - 2; x += 2) {
      const idx = (200 * W + x) * 4;
      for (let c = 0; c < 3; c++) {
        maxRampDiffUndith = Math.max(maxRampDiffUndith, Math.abs(undithData[idx + c] - refData[idx + c]));
        maxRampDiffDith = Math.max(maxRampDiffDith, Math.abs(dithData[idx + c] - refData[idx + c]));
      }
    }

    let maxPrimaryDiffUndith = 0;
    let maxPrimaryDiffDith = 0;
    for (let k = 0; k < 8; k++) {
      const cx = Math.floor(((k + 0.5) * W) / 8);
      const idx = (675 * W + cx) * 4;
      for (let c = 0; c < 3; c++) {
        maxPrimaryDiffUndith = Math.max(maxPrimaryDiffUndith, Math.abs(undithData[idx + c] - refData[idx + c]));
        maxPrimaryDiffDith = Math.max(maxPrimaryDiffDith, Math.abs(dithData[idx + c] - refData[idx + c]));
      }
    }

    // Check every single pixel in the pure black bottom band (y = 820..1079).
    let blackLeakUndith = 0;
    let blackLeakDith = 0;
    let alphaNot255 = 0;
    for (let y = 820; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const idx = (y * W + x) * 4;
        if (undithData[idx] !== 0 || undithData[idx + 1] !== 0 || undithData[idx + 2] !== 0) blackLeakUndith++;
        if (dithData[idx] !== 0 || dithData[idx + 1] !== 0 || dithData[idx + 2] !== 0) blackLeakDith++;
        if (dithData[idx + 3] !== 255 || undithData[idx + 3] !== 255) alphaNot255++;
      }
    }

    // Check live settings.grade uniform updates with 0 shader recompiles.
    const gainU = uniform(1.0);
    const gradeSettings = {
      exposure: 1.0,
      bloom: { strength: 0, radius: 0.5, threshold: 1.0 },
      grade: (c) => c.mul(gainU),
    };
    post.dispose();
    const gradePost = await createPost(renderer, cal.scene, cal.camera, gradeSettings);
    await waitRaf();
    window.__gpuSpy.reset();
    gainU.value = 1.0;
    gradePost.render();
    const g1 = readRegion(Math.floor(W * 0.9), 675, 16, 16);
    gainU.value = 0.25;
    gradePost.render();
    const g2 = readRegion(Math.floor(W * 0.9), 675, 16, 16);
    const gradeAlloc = window.__gpuSpy.snapshot();
    gradePost.dispose();

    return {
      maxRampDiffUndith,
      maxRampDiffDith,
      maxPrimaryDiffUndith,
      maxPrimaryDiffDith,
      blackLeakUndith,
      blackLeakDith,
      alphaNot255,
      gradeMeanAt1: Number(meanLuma(g1).toFixed(4)),
      gradeMeanAt025: Number(meanLuma(g2).toFixed(4)),
      gradeLiveRecompiles: gradeAlloc.createShaderModule + gradeAlloc.createRenderPipeline + gradeAlloc.createRenderPipelineAsync,
    };
  },

  // 2. Setup production post on adversarial scene for zero-alloc & heap checks.
  async prepareZeroAllocSweep() {
    adv.setMode("line");
    sweepSettings = {
      exposure: 1.0,
      bloom: { strength: 0.4, radius: 0.5, threshold: 1.0 },
      grade: (c) => c.mul(gradeGain),
    };
    if (sweepPost) sweepPost.dispose();
    sweepPost = await createPost(renderer, adv.scene, adv.camera, sweepSettings);
    // Warm up 4 frames so internal buffers/caches settle completely.
    for (let i = 0; i < 4; i++) {
      sweepPost.render();
      await waitRaf();
    }
    await sweepPost.resolveTimestampsNow();
    window.__gpuSpy.reset();
    return {
      scale: sweepSettings.scale,
      timestampSupported: sweepSettings.gpu.timestampSupported,
      readOnlyScaleEnforced: (() => {
        try { sweepSettings.scale = 0.5; return false; } catch { return true; }
      })(),
    };
  },

  async runScaleAndParamSweep() {
    const scaleSeq = [0.875, 0.75, 0.625, 0.5, 0.625, 0.75, 0.875, 1.0, 0.5, 1.0];
    const renderTimes = [];

    for (let i = 0; i < scaleSeq.length; i++) {
      sweepPost.setScale(scaleSeq[i], true);
      for (let k = 0; k < 2; k++) {
        const t0 = performance.now();
        sweepPost.render();
        const t1 = performance.now();
        renderTimes.push(t1 - t0);
        await waitRaf();
      }
    }

    for (let i = 0; i < 60; i++) {
      const f = i / 59;
      sweepSettings.exposure = 0.5 + f * 1.5;
      sweepSettings.bloom.strength = i % 10 === 0 ? 0.0 : 0.2 + f * 1.1;
      sweepSettings.bloom.radius = f;
      sweepSettings.bloom.threshold = 0.3 + (1 - f) * 1.5;
      gradeGain.value = 0.85 + 0.3 * Math.sin(f * Math.PI * 2);
      const t0 = performance.now();
      sweepPost.render();
      const t1 = performance.now();
      renderTimes.push(t1 - t0);
      await waitRaf();
    }

    const gpuAlloc = window.__gpuSpy.snapshot();
    const maxRenderCpuMs = Math.max(...renderTimes);
    const p95RenderCpuMs = [...renderTimes].sort((a, b) => a - b)[Math.floor(renderTimes.length * 0.95)];
    await sweepPost.resolveTimestampsNow();
    return {
      scaleChanges: scaleSeq.length,
      sweepFrames: 60,
      gpuAlloc,
      maxRenderCpuMs: Number(maxRenderCpuMs.toFixed(3)),
      p95RenderCpuMs: Number(p95RenderCpuMs.toFixed(3)),
      lastTotalGpuMs: Number(sweepSettings.gpu.totalGpuMs.toFixed(3)),
    };
  },

  async runHotPathFrames(count = 120) {
    sweepSettings.exposure = 1.0;
    sweepSettings.bloom.strength = 0.5;
    sweepSettings.bloom.radius = 0.5;
    sweepSettings.bloom.threshold = 1.0;
    gradeGain.value = 1.0;
    window.__gpuSpy.reset();
    for (let i = 0; i < count; i++) {
      sweepPost.render();
      await waitRaf();
    }
    return { frames: count, gpuAlloc: window.__gpuSpy.snapshot() };
  },

  disposeSweep() {
    if (sweepPost) { sweepPost.dispose(); sweepPost = null; }
  },

  // 3. HDR impulse PSF, NaN/Inf/-1 resilience, and Jimenez vs BloomNode comparison.
  async runImpulseAndBloomCheck() {
    impulse.uBlockMode.value = 0.0;
    const settings = { exposure: 1.0, bloom: { strength: 0.8, radius: 0.5, threshold: 1.0 }, grade: null };
    const post = await createPost(renderer, impulse.scene, impulse.camera, settings);
    post.setScale(1.0, true);
    post.setDitherEnabled(false);
    post.render();
    await waitRaf();
    post.render();
    const full = readFull();

    // Check Inf (960), NaN (1280), -1 (1600) regions are completely clean black (0, 0, 0).
    const checkBoxMax = (cx, cy, half) => {
      let mx = 0;
      for (let y = cy - half; y <= cy + half; y++) {
        for (let x = cx - half; x <= cx + half; x++) {
          const idx = (y * W + x) * 4;
          mx = Math.max(mx, full[idx], full[idx + 1], full[idx + 2]);
        }
      }
      return mx;
    };
    const infMax = checkBoxMax(960, 540, 32);
    const nanMax = checkBoxMax(1280, 540, 32);
    const negMax = checkBoxMax(1600, 540, 32);

    // Compute radial azimuthal average luma at rings around x=320 (1000) and x=640 (65504).
    const radii = [0, 1, 2, 4, 8, 16, 32, 64, 128];
    const radialProfile = (cx, cy) => {
      return radii.map((r) => {
        if (r === 0) return Number(lumaAt(full, (cy * W + cx) * 4).toFixed(4));
        let sum = 0;
        let cnt = 0;
        const steps = Math.max(16, r * 4);
        for (let k = 0; k < steps; k++) {
          const a = (k / steps) * Math.PI * 2;
          const x = Math.round(cx + Math.cos(a) * r);
          const y = Math.round(cy + Math.sin(a) * r);
          if (x >= 0 && x < W && y >= 0 && y < H) {
            sum += lumaAt(full, (y * W + x) * 4);
            cnt++;
          }
        }
        return Number((sum / Math.max(1, cnt)).toFixed(4));
      });
    };

    const profile1000 = radialProfile(320, 540);
    const profile65504 = radialProfile(640, 540);
    const isMonotonic = (arr) => {
      for (let i = 1; i < arr.length; i++) {
        if (arr[i] > arr[i - 1] + 0.005) return false;
      }
      return arr[0] > arr[arr.length - 1];
    };
    const frameMeanLuma = Number(meanLuma(full).toFixed(5));

    // Energy conservation across radius = 0.0, 0.5, 1.0 on a 16x16 bright block.
    impulse.uBlockMode.value = 1.0;
    const measureEnergy = (renderFn, setRadius) => {
      const out = {};
      for (const r of [0.0, 0.5, 1.0]) {
        setRadius(r);
        renderFn();
        const box = readRegion(960 - 200, 540 - 200, 400, 400);
        // Integrate approximate linear luminance over ROI (sRGB^2.2).
        let sumLin = 0;
        for (let i = 0; i < box.length; i += 4) {
          sumLin += Math.pow(lumaAt(box, i), 2.2);
        }
        out[`r_${r}`] = Number(sumLin.toFixed(2));
      }
      return out;
    };

    const jimenezEnergy = measureEnergy(
      () => post.render(),
      (r) => { settings.bloom.radius = r; }
    );
    const jimenezTiming = await measureGpuMs(() => {
      settings.bloom.radius = 0.5;
      post.render();
    }, 60, 12);
    // Keep impulse scene visible for screenshot capture of Jimenez impulses right after returning.
    impulse.uBlockMode.value = 0.0;
    settings.bloom.radius = 0.5;
    post.render();

    // Save handle for screenshot step, then compare against BloomNode.
    activePost = post;

    return {
      infMax,
      nanMax,
      negMax,
      radii,
      profile1000,
      profile65504,
      monotonic1000: isMonotonic(profile1000),
      monotonic65504: isMonotonic(profile65504),
      frameMeanLuma,
      jimenezEnergy,
      jimenezEnergyRatio1Over0: Number((jimenezEnergy.r_1 / Math.max(1e-5, jimenezEnergy.r_0)).toFixed(3)),
      jimenezTiming,
    };
  },

  async runStockBloomComparison() {
    if (activePost) { activePost.dispose(); activePost = null; }
    impulse.uBlockMode.value = 1.0;
    const stock = await buildComparisonPipeline("none", impulse.scene, impulse.camera, 1.0, {
      strength: 0.8,
      radius: 0.5,
      threshold: 1.0,
    });
    const stockEnergy = {};
    for (const r of [0.0, 0.5, 1.0]) {
      stock.bloomNode.radius.value = r;
      stock.render();
      const box = readRegion(960 - 200, 540 - 200, 400, 400);
      let sumLin = 0;
      for (let i = 0; i < box.length; i += 4) sumLin += Math.pow(lumaAt(box, i), 2.2);
      stockEnergy[`r_${r}`] = Number(sumLin.toFixed(2));
    }
    stock.bloomNode.radius.value = 0.5;
    const stockTiming = await measureGpuMs(() => stock.render(), 60, 12);

    // Leave impulse scene rendered with BloomNode so CDP can grab the 65504 crop.
    impulse.uBlockMode.value = 0.0;
    stock.render();
    await waitRaf();
    stock.render();
    activePost = stock;
    return {
      stockEnergy,
      stockEnergyRatio1Over0: Number((stockEnergy.r_1 / Math.max(1e-5, stockEnergy.r_0)).toFixed(3)),
      stockTiming,
    };
  },

  // 4a. Moving 0.5 px bright HDR line probe for one AA mode.
  async runThinLineAA(mode) {
    if (activePost) { activePost.dispose(); activePost = null; }
    adv.setMode("line");
    adv.thinLine.position.set(0, 0.25, 0);

    let pipe;
    if (mode === "prod") {
      const s = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
      pipe = await createPost(renderer, adv.scene, adv.camera, s);
      pipe.setScale(1.0, true);
      pipe.setDitherEnabled(false);
    } else {
      const scale = mode === "taau" ? 0.75 : 1.0;
      pipe = await buildComparisonPipeline(mode, adv.scene, adv.camera, scale, null);
    }

    // Warm up 8 frames for temporal stability, then drift 0.08 px/frame vertically for 24 frames.
    const roiX = 960 - 60;
    const roiY = 540 - 60;
    for (let i = 0; i < 8; i++) {
      adv.thinLine.position.y = 0.25;
      pipe.render();
      await waitRaf();
    }

    let prev = null;
    let madSum = 0;
    let madMax = 0;
    const frameLumas = [];
    for (let f = 0; f < 24; f++) {
      adv.thinLine.position.y = 0.25 + f * adv.pxUnit * 0.08;
      pipe.render();
      const cur = readRegion(roiX, roiY, 120, 120);
      frameLumas.push(meanLuma(cur));
      if (prev) {
        const d = meanAbsLumaDiff(cur, prev);
        madSum += d;
        if (d > madMax) madMax = d;
      }
      prev = cur;
      await waitRaf();
    }

    const meanL = frameLumas.reduce((a, b) => a + b, 0) / frameLumas.length;
    const lumaStd = Math.sqrt(frameLumas.reduce((a, b) => a + (b - meanL) ** 2, 0) / frameLumas.length);
    const gpuTiming = await measureGpuMs(() => pipe.render(), 45, 8);

    // Park at mid-drift frame for crop screenshot.
    adv.thinLine.position.y = 0.25 + 12 * adv.pxUnit * 0.08;
    pipe.render();
    activePost = pipe;

    return {
      mode,
      frameToFrameMAD: Number((madSum / 23).toFixed(6)),
      frameToFrameMaxMAD: Number(madMax.toFixed(6)),
      roiLumaStd: Number(lumaStd.toFixed(6)),
      roiLumaCV: Number((lumaStd / Math.max(1e-6, meanL)).toFixed(4)),
      gpuMs: gpuTiming.meanMs,
      gpuP50Ms: gpuTiming.p50Ms,
    };
  },

  // 4b. Moving sub-pixel HDR stars & grid: Jimenez Karis vs BloomNode shimmer variance.
  async runStarShimmer(kind) {
    if (activePost) { activePost.dispose(); activePost = null; }
    adv.setMode("stars");
    adv.starGroup.position.set(0, 0, 0);

    let pipe;
    if (kind === "jimenez") {
      const s = { exposure: 1.0, bloom: { strength: 0.5, radius: 0.5, threshold: 1.0 }, grade: null };
      pipe = await createPost(renderer, adv.scene, adv.camera, s);
      pipe.setScale(1.0, true);
    } else {
      pipe = await buildComparisonPipeline("none", adv.scene, adv.camera, 1.0, {
        strength: 0.5,
        radius: 0.5,
        threshold: 1.0,
      });
    }

    const lumas = [];
    let prev = null;
    let madSum = 0;
    for (let f = 0; f < 30; f++) {
      adv.starGroup.position.x = f * adv.pxUnit * 0.13;
      adv.starGroup.position.y = f * adv.pxUnit * 0.09;
      pipe.render();
      const cur = readRegion(960 - 160, 540 - 100, 320, 200);
      lumas.push(meanLuma(cur));
      if (prev) madSum += meanAbsLumaDiff(cur, prev);
      prev = cur;
      await waitRaf();
    }
    const mean = lumas.reduce((a, b) => a + b, 0) / lumas.length;
    const variance = lumas.reduce((a, b) => a + (b - mean) ** 2, 0) / lumas.length;
    const std = Math.sqrt(variance);

    adv.starGroup.position.set(15 * adv.pxUnit * 0.13, 15 * adv.pxUnit * 0.09, 0);
    pipe.render();
    activePost = pipe;

    return {
      kind,
      meanLuma: Number(mean.toFixed(5)),
      lumaVariance: Number(variance.toFixed(8)),
      lumaStd: Number(std.toFixed(6)),
      lumaCV: Number((std / Math.max(1e-6, mean)).toFixed(4)),
      frameToFrameMAD: Number((madSum / 29).toFixed(6)),
    };
  },

  // 4c. Hard camera cut + single-frame strobe ghosting probe.
  async runCutAndStrobe(mode) {
    if (activePost) { activePost.dispose(); activePost = null; }
    adv.setMode("cut");

    const setCamA = () => { adv.camera.position.set(-1.5, 0, 9); adv.camera.lookAt(-2.6, 0, 0); adv.camera.updateMatrixWorld(); };
    const setCamB = () => { adv.camera.position.set(2.5, 0.2, 9); adv.camera.lookAt(3.8, 0.2, 0); adv.camera.updateMatrixWorld(); };

    // Fresh static reference for Camera B rendered with production post (no history).
    const refSettings = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
    const refPost = await createPost(renderer, adv.scene, adv.camera, refSettings);
    refPost.setScale(1.0, true);
    refPost.setDitherEnabled(false);
    setCamB();
    refPost.render();
    const refCutB = readRegion(960 - 240, 540 - 135, 480, 270);
    refPost.dispose();

    let pipe;
    if (mode === "prod") {
      const s = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
      pipe = await createPost(renderer, adv.scene, adv.camera, s);
      pipe.setScale(1.0, true);
      pipe.setDitherEnabled(false);
    } else {
      pipe = await buildComparisonPipeline(mode, adv.scene, adv.camera, 1.0, null);
    }

    // 10 frames on Camera A, then hard cut to Camera B on t+1.
    setCamA();
    for (let i = 0; i < 10; i++) {
      pipe.render();
      await waitRaf();
    }
    setCamB();
    pipe.render();
    const cutT1 = readRegion(960 - 240, 540 - 135, 480, 270);
    const cutDiff = diffStatsRGB(cutT1, refCutB);

    // Single-frame strobe probe on Camera B.
    for (let i = 0; i < 6; i++) { pipe.render(); await waitRaf(); }
    const preStrobe = readRegion(960 - 240, 540 - 135, 480, 270);
    adv.strobePlane.visible = true;
    pipe.render();
    await waitRaf();
    adv.strobePlane.visible = false;
    pipe.render();
    const postStrobeT1 = readRegion(960 - 240, 540 - 135, 480, 270);
    const strobeDiff = diffStatsRGB(postStrobeT1, preStrobe);

    // Re-trigger clean cut t+1 right before returning so CDP screenshot grabs exact t+1 frame.
    setCamA();
    for (let i = 0; i < 8; i++) { pipe.render(); await waitRaf(); }
    setCamB();
    pipe.render();
    activePost = pipe;

    return {
      mode,
      cutMeanDiff255: Number(cutDiff.mean.toFixed(4)),
      cutP99Diff255: Number(cutDiff.p99.toFixed(4)),
      cutMaxDiff255: Number(cutDiff.max.toFixed(4)),
      strobeMeanDiff255: Number(strobeDiff.mean.toFixed(4)),
      strobeMaxDiff255: Number(strobeDiff.max.toFixed(4)),
    };
  },

  // 4d. Moving raymarched / vertex-displaced geometry without velocity vectors.
  async runNoVelocityMotion(mode) {
    if (activePost) { activePost.dispose(); activePost = null; }
    adv.setMode("novel");

    const targetT = 15 * (1 / 60);
    // Static ground truth at exact targetT rendered with production post.
    const refSettings = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
    const refPost = await createPost(renderer, adv.scene, adv.camera, refSettings);
    refPost.setScale(1.0, true);
    refPost.setDitherEnabled(false);
    adv.uMotionT.value = targetT;
    refPost.render();
    const refImg = readRegion(960 - 240, 540 - 135, 480, 270);
    refPost.dispose();

    let pipe;
    if (mode === "prod") {
      const s = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
      pipe = await createPost(renderer, adv.scene, adv.camera, s);
      pipe.setScale(1.0, true);
      pipe.setDitherEnabled(false);
    } else {
      const scale = mode === "taau" ? 0.75 : 1.0;
      pipe = await buildComparisonPipeline(mode, adv.scene, adv.camera, scale, null);
    }

    for (let f = 0; f <= 15; f++) {
      adv.uMotionT.value = f * (1 / 60);
      pipe.render();
      if (f < 15) await waitRaf();
    }
    const motionImg = readRegion(960 - 240, 540 - 135, 480, 270);
    const diff = diffStatsRGB(motionImg, refImg);
    activePost = pipe;

    return {
      mode,
      smearMeanDiff255: Number(diff.mean.toFixed(4)),
      smearP99Diff255: Number(diff.p99.toFixed(4)),
      smearMaxDiff255: Number(diff.max.toFixed(4)),
    };
  },

  // 4e. Dark 0..0.08 ramp banding & black-floor leak (with vs without dither).
  async runDarkRampDither(ditherOn) {
    if (activePost) { activePost.dispose(); activePost = null; }
    const s = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
    const post = await createPost(renderer, darkRamp.scene, darkRamp.camera, s);
    post.setScale(1.0, true);
    post.setDitherEnabled(ditherOn);
    post.render();
    const img = readRegion(0, 440, W, 200);

    // Check left 240 px exact black strip for any leaked pixel.
    let blackLeaks = 0;
    for (let y = 0; y < 200; y++) {
      for (let x = 0; x < 238; x++) {
        const idx = (y * W + x) * 4;
        if (img[idx] !== 0 || img[idx + 1] !== 0 || img[idx + 2] !== 0) blackLeaks++;
      }
    }

    // Measure banding via vertical-averaged row profile vs monotonic smooth fit on ramp x = 244..1910.
    // On an undithered ramp, each column is identical vertically -> sharp 1/255 staircases.
    // With spatial IGN dither, averaging over 16 rows recovers the true continuous sub-LSB ramp cleanly.
    const colMean = new Float32Array(W);
    for (let x = 240; x < W; x++) {
      let sum = 0;
      for (let y = 20; y < 180; y++) sum += img[(y * W + x) * 4];
      colMean[x] = sum / 160;
    }
    // Compare colMean[x] against a smooth local linear regression (window +-40 px) to measure staircase banding error.
    let errSq = 0;
    let maxStepErr = 0;
    let count = 0;
    for (let x = 280; x < W - 40; x++) {
      let smooth = 0;
      for (let dx = -40; dx <= 40; dx++) smooth += colMean[x + dx];
      smooth /= 81;
      const e = Math.abs(colMean[x] - smooth);
      errSq += e * e;
      if (e > maxStepErr) maxStepErr = e;
      count++;
    }
    const bandingRms255 = Math.sqrt(errSq / count);
    activePost = post;

    return {
      ditherOn,
      blackLeaks,
      bandingRms255: Number(bandingRms255.toFixed(4)),
      maxStepErr255: Number(maxStepErr.toFixed(4)),
    };
  },

    // 5a. Per-pass GPU timings at scale 1.0, 0.75, 0.5 (averaged over 60 warmed frames, scale locked).
  async runPerPassTimings() {
    if (activePost) { activePost.dispose(); activePost = null; }
    adv.setMode("line");
    const settings = { exposure: 1.0, bloom: { strength: 0.5, radius: 0.5, threshold: 1.0 }, grade: null };
    const post = await createPost(renderer, adv.scene, adv.camera, settings);

    const results = {};
    const configs = [
      ["scale_1_0_bloom_off", 1.0, 0.0],
      ["scale_1_0", 1.0, 0.5],
      ["scale_0_75", 0.75, 0.5],
      ["scale_0_5", 0.5, 0.5],
    ];

    for (const [label, sc, bStr] of configs) {
      post.setScale(sc, true);
      settings.bloom.strength = bStr;
      for (let i = 0; i < 12; i++) { post.render(); await waitRaf(); }
      await post.resolveTimestampsNow();

      let sumScene = 0, sumBloom = 0, sumComposite = 0, sumOutput = 0, sumTotal = 0;
      const totals = [];
      for (let i = 0; i < 60; i++) {
        post.render();
        const t = await post.resolveTimestampsNow();
        sumScene += t.passes.scene;
        sumBloom += t.passes.bloom;
        sumComposite += t.passes.composite;
        sumOutput += t.passes.output;
        sumTotal += t.totalGpuMs;
        totals.push(t.totalGpuMs);
        await waitRaf();
      }
      totals.sort((a, b) => a - b);
      let minStep = Infinity;
      for (let i = 1; i < totals.length; i++) {
        const d = totals[i] - totals[i - 1];
        if (d > 1e-6 && d < minStep) minStep = d;
      }
      results[label] = {
        scale: settings.scale,
        bloomStrength: bStr,
        frames: 60,
        timestampSupported: settings.gpu.timestampSupported,
        sceneMs: Number((sumScene / 60).toFixed(4)),
        bloomMs: Number((sumBloom / 60).toFixed(4)),
        compositeMs: Number((sumComposite / 60).toFixed(4)),
        outputMs: Number((sumOutput / 60).toFixed(4)),
        totalMs: Number((sumTotal / 60).toFixed(4)),
        p50TotalMs: Number(totals[30].toFixed(4)),
        p95TotalMs: Number(totals[57].toFixed(4)),
        quantizationStepMs: Number.isFinite(minStep) ? Number(minStep.toFixed(4)) : null,
      };
    }

    post.dispose();
    return results;
  },

  // 5b. Upscaler comparison: Bilinear+FXAA (prod) vs FSR1Node vs TAAUNode at 0.75 and 0.5 vs 1.0 reference.
  async runUpscalerCase(upscaler, scale) {
    if (activePost) { activePost.dispose(); activePost = null; }
    adv.setMode("upscale");
    adv.thinLine.position.set(0, 0.25, 0);

    // Reference at 1.0 with production post (dither off for clean PSNR, scale locked).
    if (!window.__upscaleRef) {
      const s = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
      const refPost = await createPost(renderer, adv.scene, adv.camera, s);
      refPost.setScale(1.0, true);
      refPost.setDitherEnabled(false);
      refPost.render();
      window.__upscaleRef = readRegion(960 - 160, 540 - 100, 320, 200);
      refPost.dispose();
    }

    let pipe;
    if (upscaler === "bilinear") {
      const s = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
      pipe = await createPost(renderer, adv.scene, adv.camera, s);
      pipe.setScale(scale, true);
      pipe.setDitherEnabled(false);
    } else if (upscaler === "fsr1") {
      pipe = await buildComparisonPipeline("fsr1", adv.scene, adv.camera, scale, null);
    } else if (upscaler === "taau") {
      pipe = await buildComparisonPipeline("taau", adv.scene, adv.camera, scale, null);
      // Accumulate 16 jittered frames so TAAU reaches steady-state convergence.
      for (let i = 0; i < 16; i++) { pipe.render(); await waitRaf(); }
    }

    const timing = await measureGpuMs(() => pipe.render(), 60, 10);
    pipe.render();
    const roi = readRegion(960 - 160, 540 - 100, 320, 200);
    const qualityPsnr = psnrRGB(roi, window.__upscaleRef);
    const diff = diffStatsRGB(roi, window.__upscaleRef);
    activePost = pipe;

    return {
      upscaler,
      scale,
      gpuMs: timing.meanMs,
      gpuP50Ms: timing.p50Ms,
      psnrDb: Number(qualityPsnr.toFixed(2)),
      meanDiff255: Number(diff.mean.toFixed(3)),
      p99Diff255: Number(diff.p99.toFixed(3)),
    };
  },

  // 5c. Closed-loop scaler test under dialable fragment load in TSL.
  async runClosedLoopScaler() {
    if (activePost) { activePost.dispose(); activePost = null; }
    adv.setMode("load");
    adv.uFragIter.value = 0;

    const settings = { exposure: 1.0, bloom: { strength: 0, radius: 0.5, threshold: 1.0 }, grade: null };
    const post = await createPost(renderer, adv.scene, adv.camera, settings);

    // Measure GPU ms at scale 1.0 for a given iteration count (locked during calibration).
    const probeIterMs = async (iters) => {
      adv.uFragIter.value = iters;
      post.setScale(1.0, true);
      for (let i = 0; i < 4; i++) { post.render(); await waitRaf(); }
      let sum = 0;
      for (let i = 0; i < 10; i++) {
        post.render();
        const t = await post.resolveTimestampsNow();
        sum += t.totalGpuMs;
        await waitRaf();
      }
      return sum / 10;
    };

    const baseMs = await probeIterMs(0);
    // Calibrate high-load iterations clearly above contended machine baseline so both drop and recovery have clean margin.
    const targetHighMs = Math.max(12.0, baseMs * 2.4 + 4.0);
    let iterProbe = 160;
    let probeMs = await probeIterMs(iterProbe);
    let attempts = 0;
    while (probeMs < targetHighMs * 0.9 && iterProbe < 6000 && attempts < 6) {
      const added = Math.max(0.5, probeMs - baseMs);
      const wantedAdded = targetHighMs - baseMs;
      iterProbe = Math.min(6000, Math.max(iterProbe + 80, Math.round(iterProbe * (wantedAdded / added))));
      probeMs = await probeIterMs(iterProbe);
      attempts++;
    }

    // Place budget so recoverThresholdMs (~0.65 * budgetMs) stays safely above baseMs even on a loaded machine.
    const budgetMs = Number(Math.max(baseMs * 1.85, (baseMs + probeMs) * 0.5).toFixed(2));
    const iterHigh = iterProbe;
    const iterLow = 0;
    const msPerIter = Math.max(1e-4, (probeMs - baseMs) / Math.max(1, iterHigh));
    const iterThreshHi = Math.max(0, Math.round(((budgetMs + 2.0) - baseMs) / msPerIter));
    const iterThreshLo = Math.max(0, Math.round(Math.max(0, (budgetMs - 2.0) - baseMs) / msPerIter));

    post.setBudgetMs(budgetMs);
    post.setLocked(false);
    post.setScale(1.0, false);
    // Wait for scaler cooldown after setScale to expire.
    adv.uFragIter.value = iterLow;
    for (let i = 0; i < 40; i++) {
      post.render();
      await waitRaf();
    }

    // Phase 1: Step up load (iterHigh) -> expect scale drop below 1.0.
    adv.uFragIter.value = iterHigh;
    const stepUpScales = [];
    for (let i = 0; i < 120; i++) {
      post.render();
      await waitRaf();
      stepUpScales.push(settings.scale);
    }
    const droppedScale = settings.scale;

    // Phase 2: Step down load (iterLow) -> expect full recovery back to 1.0.
    adv.uFragIter.value = iterLow;
    const stepDownScales = [];
    let atFullStreak = 0;
    for (let i = 0; i < 540; i++) {
      post.render();
      await waitRaf();
      stepDownScales.push(settings.scale);
      if (settings.scale === 1.0) {
        atFullStreak++;
        if (atFullStreak >= 20) break;
      } else {
        atFullStreak = 0;
      }
    }
    const recoveredScale = settings.scale;

    // Phase 3: +-2 ms threshold noise (alternating every frame for 120 frames) -> expect zero hunting.
    const noiseScales = [];
    for (let i = 0; i < 120; i++) {
      adv.uFragIter.value = i % 2 === 0 ? iterThreshHi : iterThreshLo;
      post.render();
      await waitRaf();
      noiseScales.push(settings.scale);
    }
    let noiseReversals = 0;
    let prevDir = 0;
    for (let i = 1; i < noiseScales.length; i++) {
      const d = Math.sign(noiseScales[i] - noiseScales[i - 1]);
      if (d !== 0) {
        if (prevDir !== 0 && d !== prevDir) noiseReversals++;
        prevDir = d;
      }
    }

    post.dispose();
    return {
      calibratedBaseMs: Number(baseMs.toFixed(3)),
      calibratedHighMs: Number(probeMs.toFixed(3)),
      budgetMs,
      iterHigh,
      iterThreshLo,
      iterThreshHi,
      droppedScale,
      recoveredScale,
      noiseUniqueScales: [...new Set(noiseScales)],
      noiseReversals,
    };
  },

  disposeActive() {
    if (activePost) { activePost.dispose(); activePost = null; }
  },
};

window.__postProbeReady = true;
