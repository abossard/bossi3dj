// Page side of tools/geometry_coverage.py: reads the scene through `__borg.probe` (scene.js) and sets one view state
// at a time (colours, hidden batches, culling). Imported by geometry_coverage_page.mjs through the page's own import
// map, so it shares the page's three.js. It changes nothing in the scene for good: `reset()` restores everything.
import * as THREE from "three/webgpu";

const LEVELS = ["ground", "planet", "local", "coarse", "fine"];
const WHITE = {}, BLACK = {};
const saved = new Map();          // mesh -> { material, visible, frustumCulled }
let exposure0 = null, sceneSaved = null;

const probe = () => window.__borg.probe;
const isBatch = (m) => m.name.startsWith("slot.") || LEVELS.some((l) => m.name.startsWith(l + "/"));
export const keyOf = (m) => m.userData.key ?? (m.name.startsWith("slot.") ? null : m.name);
const levelOf = (key) => key.slice(0, key.indexOf("/"));

const frames = (n) => new Promise((resolve) => {
  const kit = window.__kit, target = kit.frames + n;
  const tick = () => (kit.frames >= target ? resolve() : requestAnimationFrame(tick));
  tick();
});

function paint(side, colour) {
  const table = colour ? WHITE : BLACK;
  table[side] ??= new THREE.MeshBasicNodeMaterial({ color: colour ? 0xffffff : 0x000000, side: side === "double" ? THREE.DoubleSide : THREE.FrontSide });
  return table[side];
}

// Every mesh of the scene root: batch meshes (a streamed slot that holds a batch has a key) and the others.
export function meshes() {
  return probe().scene.children.filter((o) => o.isMesh);
}

// The camera of the page, the exposure and the meshes: what a check needs to project and to count.
export function snapshot() {
  const { scene, camera } = probe();
  const list = meshes();
  return {
    eye: Array.from(window.__borg.eye), quaternion: camera.quaternion.toArray(), fov: camera.fov, aspect: camera.aspect,
    near: camera.near, far: camera.far, reversedDepth: window.__kit.reversedDepth === true,
    exposure: window.__kit.post.exposure, frames: window.__kit.frames, children: scene.children.length,
    memory: { gpuBytes: window.__borg.stats.gpuBytes, heapBytes: performance.memory?.usedJSHeapSize ?? null,
      coarseSlots: list.filter((m) => m.name.startsWith("slot.coarse.")).length, fineSlots: list.filter((m) => m.name.startsWith("slot.fine.")).length },
    other: list.filter((m) => !isBatch(m)).map((m) => m.name || m.type),
    meshes: list.filter(isBatch).map((m) => {
      const g = m.geometry.groups;
      const key = keyOf(m);
      return { name: m.name, key, level: key && levelOf(key), visible: m.visible, culled: m.frustumCulled,
        shell: g[0].count / 3, lamp: g[1].count / 3, offset: m.position.toArray(),
        sphere: [...m.geometry.boundingSphere.center.toArray(), m.geometry.boundingSphere.radius] };
    }),
  };
}

// Put the scene into one view state. spec:
//   exposure  number or null (the scene's own);  side "front" | "double"
//   paint     null | { white: [keys] | "all", rest: "black" | "keep" }   flat colours instead of the look, no fog, no sky
//   hide      [keys] hidden;  levels [levels] the only levels drawn;  cull false: no frustum culling
// Returns the draw counts of the frames after the change.
export async function shoot(spec = {}) {
  reset();
  const side = spec.side ?? "front";
  const hide = new Set(spec.hide ?? []), only = spec.levels ? new Set(spec.levels) : null;
  const white = spec.paint ? (spec.paint.white === "all" ? null : new Set(spec.paint.white)) : null;
  if (spec.exposure != null) { exposure0 = window.__kit.post.exposure; window.__kit.post.exposure = spec.exposure; }
  if (spec.paint) {   // flat colours only: no air (fog, sky) from the scene
    const { scene } = probe();
    sceneSaved = { fogNode: scene.fogNode, fog: scene.fog, backgroundNode: scene.backgroundNode, background: scene.background };
    scene.fogNode = null; scene.fog = null; scene.backgroundNode = null; scene.background = null;
  }
  for (const m of meshes()) {
    saved.set(m, { material: m.material, visible: m.visible, frustumCulled: m.frustumCulled });
    if (!isBatch(m)) { if (spec.paint || only) m.visible = false; continue; }
    const key = keyOf(m);
    if (key && (hide.has(key) || (only && !only.has(levelOf(key))))) m.visible = false;
    if (spec.cull === false) m.frustumCulled = false;
    if (spec.paint) {
      const on = white === null || (key && white.has(key));
      if (!on && spec.paint.rest === "keep") continue;
      const material = paint(side, on);
      m.material = [material, material];
    }
  }
  await frames(3);
  const draws = window.__borg.draws;
  let visibleTriangles = 0;
  for (const m of meshes()) if (isBatch(m) && m.visible) visibleTriangles += (m.geometry.groups[0].count + m.geometry.groups[1].count) / 3;
  return { triangles: draws.triangles, calls: draws.drawCalls ?? draws.calls, visibleTriangles, frame: window.__kit.frames };
}

export function reset() {
  for (const [m, s] of saved) { m.material = s.material; m.visible = s.visible; m.frustumCulled = s.frustumCulled; }
  saved.clear();
  if (sceneSaved) { Object.assign(probe().scene, sceneSaved); sceneSaved = null; }
  if (exposure0 !== null) { window.__kit.post.exposure = exposure0; exposure0 = null; }
}

// A pose that is none of the stored ones: the fields of frame.js POSES[0] (the pose of /vj/cam 0) are replaced, the scene
// updates once and the page waits until the streaming is complete. { lon, lat, height, yaw, pitch, lens }
export async function setPose(p) {
  const base = new URL("./scene/", location.href);
  const { POSES } = await import(new URL("frame.js", base).href);
  const scene = (await import(new URL("scene.js", base).href)).default;
  Object.assign(POSES[0], { name: "free" }, p);
  const c = window.__kit.controls;
  scene.update({ t: 2, dt: 1 / 60, c: c.c, hits: c.hits, peak: c.peak, osc: [] });
  scene._stream.tick(window.__borg.eye, true);
  const end = performance.now() + 120000;
  while (!window.__borg.complete && performance.now() < end) await new Promise((r) => setTimeout(r, 100));
  await frames(3);
  return { complete: window.__borg.complete, shown: window.__borg.shown };
}
