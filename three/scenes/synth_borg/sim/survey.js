// Survey metres and world metres of the SYNTH-BORG city, ported from blender/scenes/synth_borg/layout.py
// (plane, survey: the scalar paths) and fabric.py (project, unproject). World metres: planet centre (0, 0, -RADIUS).
import { hypot } from "./python.js";

export const RADIUS = 16000; // fabric.py:15

const copysign = (x, y) => (y < 0 || Object.is(y, -0) ? -Math.abs(x) : Math.abs(x));

function bend(v, a, b, scale) { // layout.py:6-9
  const d = copysign(Math.max(0, Math.abs(v) - 158), v);
  return a * (1 - Math.cos(d / scale)) * copysign(1, d) + b * (Math.sin(d / 81) - 0.29 * Math.sin(d / 23.49));
}

function turn(x, y, sign) { // layout.py:14-17, math.hypot as CPython
  const a = sign * 0.79 * (1 - Math.exp(-(Math.max(0, hypot(x, y) - 201) ** 2) / 503 ** 2));
  const c = Math.cos(a), s = Math.sin(a);
  return [c * x - s * y, s * x + c * y];
}

export function plane(x, y) { // layout.py:24-30
  let u = x - 120, v = y + 26;
  u = u + bend(v, 118, -18, 292);
  v = v + bend(u, -157, 22, 244);
  u = u + bend(v, -93, 9, 186);
  const [a, b] = turn(u, v, 1);
  return [a + 120, b - 26];
}

export function survey(x, y) { // layout.py:33-38
  let [u, v] = turn(x - 120, y + 26, -1);
  u = u - bend(v, -93, 9, 186);
  v = v - bend(u, -157, 22, 244);
  u = u - bend(v, 118, -18, 292);
  return [u + 120, v - 26];
}

// Survey metres (east, north, height over the street) to world metres. fabric.py:24-27.
export function project(x, y, h) {
  [x, y] = plane(x, y);
  const k = (RADIUS + h) / Math.sqrt(x * x + y * y + RADIUS ** 2);
  return [x * k, y * k, RADIUS * (k - 1)];
}

// World metres to survey metres. fabric.py:30-33.
export function unproject([x, y, z]) {
  const k = RADIUS / (RADIUS + z);
  return [...survey(x * k, y * k), Math.sqrt(x * x + y * y + (RADIUS + z) ** 2) - RADIUS];
}
