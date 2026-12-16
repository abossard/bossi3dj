// The GPU form of one package batch: triangles, one vertex for each corner, and the stable IDs.
// Pure: the Worker (worker.js), the page and the Node tests call it.
//
// Vertex arrays (C corners):
//   position f32 C x 3   metres, relative to the batch origin (PACKAGE.md 1)
//   normal   i16 C x 4   unit vector x 32767, w = 0 (WebGPU has no snorm16x3)
//   uv       f32 C x 2   UV set `Metres` (zero where the batch has none)
//   tag      u32 C       key index << 24 | polygon_id: the key of the shell or lamp pipeline (package.js keyTable)
//                         and the index into the batch ID table (PACKAGE.md 4), kept for picking and flux checks
// Index: u32, the shell triangles first, then the lamp triangles.

export const ID_BITS = 24;

// Triangles of one polygon into `out` from `at`: a fan from corner 0, or ear clipping for a polygon with more
// than 4 corners that is not convex (city-package PROOF.md finding 3). Corner k of the polygon is vertex first + k
// of `pos` (x, y, z per vertex). Returns the new write position. `ring` is an Int32Array of at least n entries.
export function triangulate(pos, first, n, out, at, ring) {
  if (n <= 4 || convex(pos, first, n)) {
    for (let k = 1; k + 1 < n; k++) {
      out[at++] = first; out[at++] = first + k; out[at++] = first + k + 1;
    }
    return at;
  }
  return earClip(pos, first, n, out, at, ring);
}

// Newell normal of the polygon, into scratch[0..2].
function newell(pos, first, n, s) {
  let x = 0, y = 0, z = 0;
  for (let k = 0; k < n; k++) {
    const a = (first + k) * 3, b = (first + ((k + 1) % n)) * 3;
    x += (pos[a + 1] - pos[b + 1]) * (pos[a + 2] + pos[b + 2]);
    y += (pos[a + 2] - pos[b + 2]) * (pos[a] + pos[b]);
    z += (pos[a] - pos[b]) * (pos[a + 1] + pos[b + 1]);
  }
  s[0] = x; s[1] = y; s[2] = z;
}

// Sign of the turn at corner b (a -> b -> c) along the normal (nx, ny, nz).
function turn(pos, a, b, c, nx, ny, nz) {
  const ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2];
  const vx = pos[c] - pos[b], vy = pos[c + 1] - pos[b + 1], vz = pos[c + 2] - pos[b + 2];
  return (uy * vz - uz * vy) * nx + (uz * vx - ux * vz) * ny + (ux * vy - uy * vx) * nz;
}

const NORMAL = new Float64Array(3);

function convex(pos, first, n) {
  newell(pos, first, n, NORMAL);
  for (let k = 0; k < n; k++) {
    const a = (first + k) * 3, b = (first + ((k + 1) % n)) * 3, c = (first + ((k + 2) % n)) * 3;
    if (turn(pos, a, b, c, NORMAL[0], NORMAL[1], NORMAL[2]) < 0) return false;
  }
  return true;
}

function inside(pos, p, a, b, c, nx, ny, nz) {
  return turn(pos, a, b, p, nx, ny, nz) >= 0 && turn(pos, b, c, p, nx, ny, nz) >= 0 && turn(pos, c, a, p, nx, ny, nz) >= 0;
}

// Ear clipping on the polygon plane.
function earClip(pos, first, n, out, at, ring) {
  newell(pos, first, n, NORMAL);
  const [nx, ny, nz] = NORMAL;
  for (let k = 0; k < n; k++) ring[k] = k;
  let left = n, k = 0, misses = 0;
  while (left > 3 && misses < left) {
    const i0 = ring[(k + left - 1) % left], i1 = ring[k % left], i2 = ring[(k + 1) % left];
    const a = (first + i0) * 3, b = (first + i1) * 3, c = (first + i2) * 3;
    let ear = turn(pos, a, b, c, nx, ny, nz) > 0;
    for (let m = 0; ear && m < left; m++) {
      const im = ring[m];
      if (im === i0 || im === i1 || im === i2) continue;
      if (inside(pos, (first + im) * 3, a, b, c, nx, ny, nz)) ear = false;
    }
    if (ear) {
      out[at++] = first + i0; out[at++] = first + i1; out[at++] = first + i2;
      for (let m = k % left; m + 1 < left; m++) ring[m] = ring[m + 1];
      left--; misses = 0;
      k = k % left;
    } else {
      k = (k + 1) % left; misses++;
    }
  }
  // What is left is a triangle, or a degenerate rest that a fan closes.
  for (let m = 1; m + 1 < left; m++) {
    out[at++] = first + ring[0]; out[at++] = first + ring[m]; out[at++] = first + ring[m + 1];
  }
  return at;
}

// keyOf: Uint8Array, batch material index -> key index of keyTable (package.js). lampFrom: first lamp key index.
export function gpuForm(arrays, keyOf, lampFrom) {
  const { position, sides, corners, material, polygon_id } = arrays;
  const P = sides.length, C = corners.length;
  const pos = new Float32Array(C * 3);
  const normal = new Int16Array(C * 4);
  const uv = new Float32Array(C * 2);
  const tag = new Uint32Array(C);
  let triangles = 0, widest = 0;
  for (let p = 0; p < P; p++) { triangles += sides[p] - 2; if (sides[p] > widest) widest = sides[p]; }
  const shell = new Uint32Array(triangles * 3), lamp = new Uint32Array(triangles * 3);
  const ring = new Int32Array(widest);

  for (let c = 0; c < C; c++) {
    const v = corners[c] * 3;
    pos[c * 3] = position[v]; pos[c * 3 + 1] = position[v + 1]; pos[c * 3 + 2] = position[v + 2];
  }
  if (arrays.normal) {
    for (let c = 0; c < C; c++) {
      normal[c * 4] = arrays.normal[c * 3]; normal[c * 4 + 1] = arrays.normal[c * 3 + 1]; normal[c * 4 + 2] = arrays.normal[c * 3 + 2];
    }
  }
  if (arrays.uv) uv.set(arrays.uv);

  let shellAt = 0, lampAt = 0, first = 0;
  const face = arrays.face_normal;
  for (let p = 0; p < P; p++) {
    const n = sides[p];
    const key = keyOf[material[p]];
    const t = (key << ID_BITS) | polygon_id[p];
    for (let k = 0; k < n; k++) {
      tag[first + k] = t;
      if (face) {
        const o = (first + k) * 4;
        normal[o] = face[p * 3]; normal[o + 1] = face[p * 3 + 1]; normal[o + 2] = face[p * 3 + 2];
      }
    }
    if (key >= lampFrom) lampAt = triangulate(pos, first, n, lamp, lampAt, ring);
    else shellAt = triangulate(pos, first, n, shell, shellAt, ring);
    first += n;
  }
  const index = new Uint32Array(shellAt + lampAt);
  index.set(shell.subarray(0, shellAt));
  index.set(lamp.subarray(0, lampAt), shellAt);
  return { position: pos, normal, uv, tag, index, shellCount: shellAt, lampCount: lampAt, bounds: bounds(pos) };
}

// How far past the horizon a coarse patch can be seen, in radians of the Planet: the rule of neighbourhood.py:104-109.
// The angle of its farthest point from `direction` (the unit vector from the Planet centre to the patch centre), plus
// the larger of 0.13 and the angle at which its highest point rises over the horizon plus 0.02. `position` is
// relative to `origin`; `centre` and `radius` are the Planet's.
export function reachOf(position, origin, centre, radius, direction) {
  let cosine = 1, top = 0;
  for (let i = 0; i < position.length; i += 3) {
    const x = origin[0] + position[i] - centre[0], y = origin[1] + position[i + 1] - centre[1], z = origin[2] + position[i + 2] - centre[2];
    const r = Math.hypot(x, y, z);
    if (r > top) top = r;
    const c = (x * direction[0] + y * direction[1] + z * direction[2]) / r;
    if (c < cosine) cosine = c;
  }
  const roof = Math.acos(Math.min(1, radius / top));
  return Math.acos(Math.max(-1, cosine)) + Math.max(0.13, roof + 0.02);
}

// Bounding box and sphere of the corner positions, relative to the batch origin.
export function bounds(pos) {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < pos.length; i += 3) {
    for (let a = 0; a < 3; a++) { const x = pos[i + a]; if (x < lo[a]) lo[a] = x; if (x > hi[a]) hi[a] = x; }
  }
  if (pos.length === 0) return { lo: [0, 0, 0], hi: [0, 0, 0], centre: [0, 0, 0], radius: 0 };
  const centre = [0, 1, 2].map((a) => (lo[a] + hi[a]) / 2);
  let r2 = 0;
  for (let i = 0; i < pos.length; i += 3) {
    const dx = pos[i] - centre[0], dy = pos[i + 1] - centre[1], dz = pos[i + 2] - centre[2];
    const d = dx * dx + dy * dy + dz * dz;
    if (d > r2) r2 = d;
  }
  return { lo, hi, centre, radius: Math.sqrt(r2) };
}
