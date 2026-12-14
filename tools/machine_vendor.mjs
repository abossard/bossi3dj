import {createRequire} from "node:module";
import {readFileSync, writeFileSync, copyFileSync, readdirSync} from "node:fs";
import {gzipSync} from "node:zlib";
import {resolve} from "node:path";

const {build}=createRequire(import.meta.url)("esbuild");
const dir="studio/machines";
const scenes=JSON.parse(readFileSync(dir+"/entries.json","utf8")).map(m=>m.id);
const sources=[...scenes,"dawn_carrier","swarm_variations"].flatMap(id=>{
  const base="three/scenes/"+id;
  return readdirSync(base).filter(f=>f.endsWith(".js")).map(f=>readFileSync(base+"/"+f,"utf8"));
}).join("\n");
const names=new Set(["AgXToneMapping","RenderPipeline","WebGPURenderer"]);
for (const match of sources.matchAll(/\b(?:THREE|T)\.(\w+)/g)) names.add(match[1]);
const nodes=new Set(["pass","screenUV","fract","mix","step"]);
for(const [_,list] of sources.matchAll(/import\s*{([^}]+)}\s*from "three\/tsl"/g)){
  for(const node of list.split(","))nodes.add(node.trim());
}
const input=`export {${[...names].sort().join(",")}} from "three/webgpu";
export {mergeGeometries} from "three/addons/utils/BufferGeometryUtils.js";
export {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";
export {${[...nodes].sort().join(",")}} from "three/tsl";
export {bloom} from "three/addons/tsl/display/BloomNode.js";`;
const result=await build({stdin:{contents:input,resolveDir:resolve("three")},bundle:true,
  minify:true,write:false,format:"esm",platform:"browser",target:"es2022"});
writeFileSync(dir+"/three.js.gz",gzipSync(result.outputFiles[0].contents,{level:9}));
copyFileSync("three/node_modules/three/LICENSE",dir+"/three.LICENSE");
