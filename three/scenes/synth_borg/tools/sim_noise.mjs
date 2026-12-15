// Measure where Node and Python give other numbers for the same input: the noise floor of sim_check.mjs.
//
//   node three/scenes/synth_borg/tools/sim_noise.mjs
//
// The same 100,000 inputs go to Python (math, NumPy float32) and to Node (Math, Math.fround).
// Prints, for each function, the count of results that differ and the largest difference in units in the last place.
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { hypot } from "../sim/python.js";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "../../../..");
const PYTHON = `
import json, math, random, sys
import numpy as np
g = random.Random(3)
x = [g.uniform(-20, 20) for _ in range(100000)]
y = [g.uniform(-20, 20) for _ in range(100000)]
p = [g.random() for _ in range(100000)]
x32, p32 = np.float32(x), np.float32(p)
json.dump(dict(x=x, y=y, p=p, sin=[math.sin(v) for v in x], cos=[math.cos(v) for v in x],
               atan2=[math.atan2(a, b) for a, b in zip(x, y)], hypot=[math.hypot(a, b) for a, b in zip(x, y)], exp=[math.exp(-abs(v)) for v in x],
               sin32=np.sin(x32).tolist(), cos32=np.cos(x32).tolist(),
               pow62=(p32 ** .62).tolist(), pow138=(p32 ** 1.38).tolist()), sys.stdout)
`;
const run = spawnSync(join(ROOT, ".venv/bin/python"), ["-c", PYTHON], { encoding: "utf8", maxBuffer: 1 << 28 });
if (run.status !== 0) throw new Error(run.stderr);
const r = JSON.parse(run.stdout);
const f = Math.fround;

function ulp(v, single) {
  const e = Math.floor(Math.log2(Math.abs(v) || Number.MIN_VALUE));
  return 2 ** (e - (single ? 23 : 52));
}

const rows = [
  ["sin", (i) => Math.sin(r.x[i]), false], ["cos", (i) => Math.cos(r.x[i]), false],
  ["atan2", (i) => Math.atan2(r.x[i], r.y[i]), false], ["exp", (i) => Math.exp(-Math.abs(r.x[i])), false],
  ["hypot", (i) => Math.hypot(r.x[i], r.y[i]), false], ["hypot", (i) => hypot(r.x[i], r.y[i]), false, "sim/python.js hypot"],
  ["sin32", (i) => f(Math.sin(f(r.x[i]))), true], ["cos32", (i) => f(Math.cos(f(r.x[i]))), true],
  ["pow62", (i) => f(Math.pow(f(r.p[i]), f(0.62))), true], ["pow138", (i) => f(Math.pow(f(r.p[i]), f(1.38))), true],
];
for (const [name, node, single, label = name] of rows) {
  let count = 0, worst = 0;
  r[name].forEach((want, i) => {
    const got = node(i);
    if (got !== want) count++;
    worst = Math.max(worst, Math.abs(got - want) / ulp(want, single));
  });
  console.log(`${label.padEnd(7)} ${single ? "float32" : "float64"}  differs ${count} of ${r[name].length}, largest ${worst} ulp`);
}
