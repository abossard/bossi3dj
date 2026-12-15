// Jimenez 2014 dual-filter mip bloom: 13-tap downsample with Karis average on mip 0 +
// soft-knee threshold + firefly clamp + 9-tap tent energy-conserving upsample.
// Pre-allocates all 5 mip targets and 4 upsample targets once at init (zero per-frame allocations).
import * as THREE from "three/webgpu";
import { Fn, float, luminance, mix, texture, uniform, uv, vec2, vec3, vec4 } from "three/tsl";
import { applyGradeNode, clampFireflyHDR, sanitizeHDR, softThresholdHDR } from "./passes.js";

export const BLOOM_MIPS = 5;
export const MAX_BLOOM_LUMA = 32.0;

const _quadMesh = new THREE.QuadMesh();

function makeMipTarget(width, height, name) {
  const rt = new THREE.RenderTarget(width, height, {
    type: THREE.HalfFloatType,
    format: THREE.RGBAFormat,
    depthBuffer: false,
    stencilBuffer: false,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    wrapS: THREE.ClampToEdgeWrapping,
    wrapT: THREE.ClampToEdgeWrapping,
    generateMipmaps: false,
  });
  rt.texture.name = name;
  return rt;
}

// 13-tap Jimenez downsample. When karis=true (mip 0), applies true Jimenez 2014 Karis
// partial luminance weighting to the five 2x2 sub-boxes to suppress sub-pixel HDR firefly shimmer.
function createDownsampleMaterial(srcTexNode, invSizeUniform, options) {
  const { karis = false, thresholdUniform = null, gradeFn = null, name } = options;
  const maxLuma = float(MAX_BLOOM_LUMA);

  // Mip 0 reads raw scene HDR and must sanitize every tap against NaN/Inf/negatives;
  // mips 1..4 read already-sanitized mip targets so direct linear fetches are safe and faster.
  const sampleRaw = karis
    ? (coord) => sanitizeHDR(srcTexNode.sample(coord).rgb)
    : (coord) => srcTexNode.sample(coord).rgb;

  const prepGroup = (grp) => {
    let c = applyGradeNode(grp, gradeFn);
    c = clampFireflyHDR(c, maxLuma);
    c = softThresholdHDR(c, thresholdUniform);
    return c;
  };

  const karisWeight = (c) => c.div(float(1.0).add(luminance(c)));

  const passFn = Fn(() => {
    const c = uv();
    const dx = invSizeUniform.x;
    const dy = invSizeUniform.y;
    const dx2 = dx.mul(2.0);
    const dy2 = dy.mul(2.0);

    const a = sampleRaw(c.add(vec2(dx2.negate(), dy2)));
    const b = sampleRaw(c.add(vec2(0.0, dy2)));
    const cc = sampleRaw(c.add(vec2(dx2, dy2)));

    const d = sampleRaw(c.add(vec2(dx.negate(), dy)));
    const e = sampleRaw(c.add(vec2(dx, dy)));

    const f = sampleRaw(c.add(vec2(dx2.negate(), 0.0)));
    const g = sampleRaw(c);
    const h = sampleRaw(c.add(vec2(dx2, 0.0)));

    const i = sampleRaw(c.add(vec2(dx.negate(), dy.negate())));
    const j = sampleRaw(c.add(vec2(dx, dy.negate())));

    const k = sampleRaw(c.add(vec2(dx2.negate(), dy2.negate())));
    const l = sampleRaw(c.add(vec2(0.0, dy2.negate())));
    const m = sampleRaw(c.add(vec2(dx2, dy2.negate())));

    const g0 = d.add(e).add(i).add(j).mul(0.25);
    const g1 = a.add(b).add(f).add(g).mul(0.25);
    const g2 = b.add(cc).add(g).add(h).mul(0.25);
    const g3 = f.add(g).add(k).add(l).mul(0.25);
    const g4 = g.add(h).add(l).add(m).mul(0.25);

    if (karis) {
      const k0 = karisWeight(prepGroup(g0));
      const k1 = karisWeight(prepGroup(g1));
      const k2 = karisWeight(prepGroup(g2));
      const k3 = karisWeight(prepGroup(g3));
      const k4 = karisWeight(prepGroup(g4));
      const out = k0.mul(0.5).add(k1.add(k2).add(k3).add(k4).mul(0.125));
      return vec4(out, float(1.0));
    }

    const out = g0.mul(0.5).add(g1.add(g2).add(g3).add(g4).mul(0.125));
    return vec4(out, float(1.0));
  });

  const mat = new THREE.NodeMaterial();
  mat.name = name;
  mat.depthTest = false;
  mat.depthWrite = false;
  mat.fragmentNode = passFn();
  mat.needsUpdate = true;
  return mat;
}

// 9-tap tent upsample with energy-conserving interpolation between current downsample mip and
// coarser upsampled mip: mix(down, tent9(up), scatter) keeps total energy constant across radius.
function createUpsampleMaterial(downTexNode, upTexNode, upInvSizeUniform, scatterUniform, tentScaleUniform, name) {
  const passFn = Fn(() => {
    const c = uv();
    const ox = upInvSizeUniform.x.mul(tentScaleUniform);
    const oy = upInvSizeUniform.y.mul(tentScaleUniform);

    const tl = upTexNode.sample(c.add(vec2(ox.negate(), oy))).rgb;
    const tc = upTexNode.sample(c.add(vec2(0.0, oy))).rgb;
    const tr = upTexNode.sample(c.add(vec2(ox, oy))).rgb;
    const ml = upTexNode.sample(c.add(vec2(ox.negate(), 0.0))).rgb;
    const mc = upTexNode.sample(c).rgb;
    const mr = upTexNode.sample(c.add(vec2(ox, 0.0))).rgb;
    const bl = upTexNode.sample(c.add(vec2(ox.negate(), oy.negate()))).rgb;
    const bc = upTexNode.sample(c.add(vec2(0.0, oy.negate()))).rgb;
    const br = upTexNode.sample(c.add(vec2(ox, oy.negate()))).rgb;

    const tent = mc.mul(4.0)
      .add(tc.add(bc).add(ml).add(mr).mul(2.0))
      .add(tl.add(tr).add(bl).add(br))
      .mul(1.0 / 16.0);

    const base = downTexNode.sample(c).rgb;
    const out = mix(base, tent, scatterUniform);
    return vec4(out, float(1.0));
  });

  const mat = new THREE.NodeMaterial();
  mat.name = name;
  mat.depthTest = false;
  mat.depthWrite = false;
  mat.fragmentNode = passFn();
  mat.needsUpdate = true;
  return mat;
}

export function createJimenezBloom(outputWidth, outputHeight, sceneTexNode, uniforms, gradeFn = null) {
  const downTargets = [];
  const upTargets = [];
  let w = Math.max(2, Math.floor(outputWidth / 2));
  let h = Math.max(2, Math.floor(outputHeight / 2));
  for (let i = 0; i < BLOOM_MIPS; i++) {
    downTargets.push(makeMipTarget(w, h, `KitBloom.down.${i}`));
    if (i < BLOOM_MIPS - 1) {
      upTargets.push(makeMipTarget(w, h, `KitBloom.up.${i}`));
    }
    w = Math.max(2, Math.floor(w / 2));
    h = Math.max(2, Math.floor(h / 2));
  }

  const srcInvSize = uniform(new THREE.Vector2(1 / outputWidth, 1 / outputHeight));
  const scatterUniform = uniform(0.5);
  const tentScaleUniform = uniform(1.0);

  const downMaterials = [];
  // Mip 0: scene HDR -> downTargets[0] with Karis average, firefly clamp, soft knee and grade.
  downMaterials.push(
    createDownsampleMaterial(sceneTexNode, srcInvSize, {
      karis: true,
      thresholdUniform: uniforms.bloomThreshold,
      gradeFn,
      name: "KitBloom_Down0_Karis",
    })
  );
  // Mips 1..4: fixed mip-to-mip downsamples.
  for (let i = 1; i < BLOOM_MIPS; i++) {
    const prevRT = downTargets[i - 1];
    const prevInv = uniform(new THREE.Vector2(1 / prevRT.width, 1 / prevRT.height));
    downMaterials.push(
      createDownsampleMaterial(texture(prevRT.texture), prevInv, {
        karis: false,
        name: `KitBloom_Down${i}`,
      })
    );
  }

  // Upsamples: 3 -> 2 -> 1 -> 0 into upTargets[i].
  const upMaterials = new Array(BLOOM_MIPS - 1);
  for (let i = BLOOM_MIPS - 2; i >= 0; i--) {
    const coarserRT = i === BLOOM_MIPS - 2 ? downTargets[BLOOM_MIPS - 1] : upTargets[i + 1];
    const coarserInv = uniform(new THREE.Vector2(1 / coarserRT.width, 1 / coarserRT.height));
    upMaterials[i] = createUpsampleMaterial(
      texture(downTargets[i].texture),
      texture(coarserRT.texture),
      coarserInv,
      scatterUniform,
      tentScaleUniform,
      `KitBloom_Up${i}`
    );
  }

  const outputTextureNode = texture(upTargets[0].texture);

  function rebuildGrade(nextGradeFn) {
    downMaterials[0].dispose();
    downMaterials[0] = createDownsampleMaterial(sceneTexNode, srcInvSize, {
      karis: true,
      thresholdUniform: uniforms.bloomThreshold,
      gradeFn: nextGradeFn,
      name: "KitBloom_Down0_Karis",
    });
  }

  function render(renderer, srcWidth, srcHeight, radius, forceRun = false) {
    if (!forceRun && uniforms.bloomStrength.value <= 0) return false;

    const r = Math.min(1, Math.max(0, Number.isFinite(radius) ? radius : 0.5));
    // Scatter maps radius [0, 1] -> [0.18, 0.85] for smooth monotonic energy-conserving spread.
    scatterUniform.value = 0.18 + r * 0.67;
    tentScaleUniform.value = 0.65 + r * 0.70;
    srcInvSize.value.set(1 / srcWidth, 1 / srcHeight);

    const prevAutoClear = renderer.autoClear;
    renderer.autoClear = false;

    for (let i = 0; i < BLOOM_MIPS; i++) {
      renderer.setRenderTarget(downTargets[i]);
      _quadMesh.material = downMaterials[i];
      _quadMesh.render(renderer);
    }

    for (let i = BLOOM_MIPS - 2; i >= 0; i--) {
      renderer.setRenderTarget(upTargets[i]);
      _quadMesh.material = upMaterials[i];
      _quadMesh.render(renderer);
    }

    renderer.autoClear = prevAutoClear;
    return true;
  }

  function dispose() {
    for (let i = 0; i < downTargets.length; i++) downTargets[i].dispose();
    for (let i = 0; i < upTargets.length; i++) upTargets[i].dispose();
    for (let i = 0; i < downMaterials.length; i++) downMaterials[i].dispose();
    for (let i = 0; i < upMaterials.length; i++) upMaterials[i].dispose();
  }

  return {
    outputTexture: upTargets[0].texture,
    outputTextureNode,
    downTargets,
    upTargets,
    render,
    rebuildGrade,
    dispose,
  };
}
