// Module Worker: fetch a package file, make its GPU form, transfer the arrays to the page.
//   { type: "init", base }                       read manifest.json and materials.json under `base`
//   { type: "batch", key, level, patch, id }     a geometry batch in the form of form.js
//   { type: "map", name, id }                    a map of maps/<name>.bin as 8-bit RGBA
import { arraysOf, keyTable } from "./package.js";
import { gpuForm, reachOf } from "./form.js";

let base, manifest, table;

async function bytes(file) {
  const response = await fetch(new URL(file, base));
  if (!response.ok) throw new Error(`${file}: HTTP ${response.status}`);
  return response.arrayBuffer();
}

// The reach past the horizon of a coarse patch (form.js reachOf), from its own vertices.
function reachOfPatch(patch, position, origin) {
  const { planet_centre: centre, radius } = manifest.frames.world;
  const c = manifest.patches[patch].centre;
  const d = [0, 1, 2].map((a) => c[a] - centre[a]), l = Math.hypot(...d);
  return reachOf(position, origin, centre, radius, d.map((x) => x / l));
}

async function batch(m) {
  const start = performance.now();
  const entry = manifest.batches[m.key];
  const buffer = await bytes(entry.file);
  const fetched = performance.now();
  const keyOf = Uint8Array.from(entry.materials, (k) => table.index[k]);
  const form = gpuForm(arraysOf(entry, buffer), keyOf, table.lampFrom);
  const done = performance.now();
  const out = { type: "batch", id: m.id, key: m.key, level: m.level, patch: m.patch, origin: entry.origin, ids: entry.counts.ids,
    bounds: form.bounds, shellCount: form.shellCount, lampCount: form.lampCount, corners: form.tag.length,
    position: form.position, normal: form.normal, uv: form.uv, tag: form.tag, index: form.index,
    fetchMs: fetched - start, formMs: done - fetched };
  if (m.level === 0) out.reach = reachOfPatch(m.patch, arraysOf(entry, buffer).position, entry.origin);
  postMessage(out, [form.position.buffer, form.normal.buffer, form.uv.buffer, form.tag.buffer, form.index.buffer]);
}

async function map(m) {
  const entry = manifest.maps[m.name];
  const [rows, cols] = entry.arrays[0].shape;
  const pixels = new Float32Array(await bytes(entry.file));
  const data = new Uint8Array(pixels.length);
  for (let i = 0; i < pixels.length; i++) data[i] = Math.max(0, Math.min(255, Math.round(pixels[i] * 255)));
  postMessage({ type: "map", id: m.id, name: m.name, width: cols, height: rows, data }, [data.buffer]);
}

onmessage = async ({ data: m }) => {
  try {
    if (m.type === "init") {
      base = m.base;
      [manifest, table] = await Promise.all([
        bytes("manifest.json").then((b) => JSON.parse(new TextDecoder().decode(b))),
        bytes("materials.json").then((b) => keyTable(JSON.parse(new TextDecoder().decode(b)))),
      ]);
      postMessage({ type: "init", id: m.id });
    } else if (m.type === "batch") await batch(m);
    else if (m.type === "map") await map(m);
  } catch (err) {
    postMessage({ type: "error", id: m.id, level: m.level, patch: m.patch, error: String(err?.stack ?? err) });
  }
};
