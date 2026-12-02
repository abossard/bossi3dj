import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "../..");
const dist = resolve(here, "dist");

mkdirSync(dist, { recursive: true });
copyFileSync(resolve(here, "index.html"), resolve(dist, "index.html"));
copyFileSync(resolve(here, "main.js"), resolve(dist, "main.js"));
copyFileSync(
  resolve(root, "node_modules/three/build/three.module.js"),
  resolve(dist, "three.module.js"),
);
copyFileSync(
  resolve(root, "node_modules/three/build/three.core.js"),
  resolve(dist, "three.core.js"),
);
console.log("built proof scene into", dist);
