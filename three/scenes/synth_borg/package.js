// Read the city package (project/city-package/proof/PACKAGE.md) in a page, a Worker or Node.
// Pure functions on the manifest and on file buffers; no fetch, no DOM.

export const TYPES = { f32: Float32Array, f64: Float64Array, i16: Int16Array, i8: Int8Array, u8: Uint8Array, u32: Uint32Array, i32: Int32Array };

// Typed arrays of one .bin file by name, on the buffer, with no copy (PACKAGE.md 2.1).
export function arraysOf(entry, buffer) {
  const arrays = {};
  for (const a of entry.arrays) {
    const Type = TYPES[a.dtype];
    arrays[a.name] = new Type(buffer, a.offset, a.bytes / Type.BYTES_PER_ELEMENT);
  }
  return arrays;
}

// The key list of the two pipelines: shell keys first, then lamp keys. A batch's `material` indexes its own
// `materials` list; the GPU form carries the index into this list (form.js).
// `mass` and `planet` are shell keys of materials.py that materials.json does not hold (PACKAGE.md 8).
export const EXTRA_SHELL = {
  mass: { albedo: [0.081, 0.117, 0.174], metallic: 0, roughness: 0.5, source: "materials.py:483, roughness assumed" },
  planet: { albedo: [0.069, 0.087, 0.109], metallic: 0.63, roughness: 0.5, source: "materials.py:435-443" },
};

export function keyTable(materials) {
  const shell = [...Object.keys(materials.shell), ...Object.keys(EXTRA_SHELL)];
  const lamp = Object.keys(materials.lamp);
  const keys = [...shell, ...lamp];
  const recipe = (k) => materials.shell[k] ?? EXTRA_SHELL[k];
  return {
    keys,
    lampFrom: shell.length,
    index: Object.fromEntries(keys.map((k, i) => [k, i])),
    shell: shell.map(recipe),
    lamp: lamp.map((k) => materials.lamp[k]),
  };
}

// Batches by level, with the patch index of the fine and coarse ones (manifest.patches order).
export function batchesOf(manifest) {
  const patchIndex = new Map(manifest.patches.map((p, i) => [p.key, i]));
  const byLevel = {};
  for (const [key, entry] of Object.entries(manifest.batches)) {
    (byLevel[entry.level] ??= []).push({ key, entry, patch: patchIndex.get(key.slice(key.indexOf("/") + 1)) ?? -1 });
  }
  return byLevel;
}
