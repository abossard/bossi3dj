// Builds a scene folder into <scene>/dist/ for three-host --scene or a browser: kit runtime, three.js, the scene, its rows.
// Usage: node three/kit/build.mjs three/scenes/<name>
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { basename, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const three = resolve(here, "..");
const repo = resolve(three, "..");

// Scene folder entries that are work material, not runtime: never copied into dist/.
export const NOT_RUNTIME = new Set(["dist", "node_modules", "out", "runs", "concepts", "briefs", "review", "tests", "tools", "project"]);

// The rows a three.js scene reads: three.scenes lists "core" or the scene's name; Magic sends them.
export function sceneRows(controls, name) {
  return controls
    .filter((r) => (r.direction ?? "to_scene") === "to_scene")
    .filter((r) => r.three && (r.three.scenes.includes("core") || r.three.scenes.includes(name)))
    .map((r) => ({
      name: r.address.slice("/vj/".length),
      address: r.address,
      kind: r.kind,
      min: r.min,
      max: r.max,
      default: r.default,
    }));
}

function build(sceneDir) {
  const name = basename(sceneDir);
  if (!existsSync(resolve(sceneDir, "scene.js"))) throw new Error(`${sceneDir}/scene.js missing`);
  const contract = JSON.parse(readFileSync(resolve(repo, "osc/contract.json"), "utf8"));
  const rows = sceneRows(contract.controls, name);
  if (rows.length === 0) throw new Error(`osc/contract.json has no three.js rows for scene "${name}"`);

  const dist = resolve(sceneDir, "dist");
  rmSync(dist, { recursive: true, force: true });
  mkdirSync(resolve(dist, "vendor"), { recursive: true });
  cpSync(resolve(here, "runtime/index.html"), resolve(dist, "index.html"));
  cpSync(resolve(here, "runtime"), resolve(dist, "kit"), { recursive: true, filter: (p) => !p.endsWith(".html") });
  writeFileSync(resolve(dist, "kit/rows.js"), `export const ROWS = ${JSON.stringify(rows, null, 2)};\n`);
  for (const f of ["three.webgpu.js", "three.tsl.js", "three.core.js"]) {
    cpSync(resolve(three, "node_modules/three/build", f), resolve(dist, "vendor", f));
  }
  cpSync(resolve(three, "node_modules/three/examples/jsm"), resolve(dist, "vendor/addons"), { recursive: true });
  for (const entry of readdirSync(sceneDir)) {
    if (entry.startsWith(".") || NOT_RUNTIME.has(entry)) continue;
    cpSync(resolve(sceneDir, entry), resolve(dist, "scene", entry), { recursive: true });
  }
  console.log(`built ${name}: ${rows.length} rows into ${dist}`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  if (process.argv.length !== 3) {
    console.error("usage: node three/kit/build.mjs three/scenes/<name>");
    process.exit(2);
  }
  build(resolve(process.argv[2]));
}
