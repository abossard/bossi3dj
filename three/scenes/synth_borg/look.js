// The two pipelines of the city: one material for every shell key, one for every lamp key.
// The key of a corner is the high byte of its `tag` attribute (form.js); recipe values come from two small uniform
// arrays: albedo and metallic (shell) or the emission colour (lamp), then roughness, finish map and map scale.
import * as THREE from "three/webgpu";
import { attribute, clamp, float, hue, int, mix, normalWorld, step, texture, uint, uniform, uniformArray, uv, varying, vec3 } from "three/tsl";
import { FAR_ON, WINDOW, districtLight, farLight, gain, streetGlow, tintNode, weightNode } from "./far.js";

// The finish map and its metre scale for each shell key: materials.json `scales` ("finish tile, road | plates | other").
const ROAD = ["street", "pavement", "express"];
const PLATES = ["deck", "panel", "industrial", "roof", "tower", "planet"];
const SCALE = { road: "finish tile, road", plates: "finish tile, plates", other: "finish tile, other" };
export const FINISH_MAPS = ["alloy", "paving", "plates"];

export const look = {
  emission: uniform(1),
  hueTurn: uniform(0),
};

function finishOf(key) {
  return ROAD.includes(key) ? 1 : PLATES.includes(key) ? 2 : 0;
}

// table: package.js keyTable; materials: materials.json; maps: { alloy, paving, plates } as { width, height, data }.
// flat (a coverage check, not a look): 1 = every shell pixel a flat grey, 2 = the same with both faces drawn.
export function createLook(table, materials, maps, flat = 0) {
  const scale = Object.fromEntries(materials.scales.map((s) => [s.name, s.value]));
  const metres = [scale[SCALE.other], scale[SCALE.road], scale[SCALE.plates]];
  const a = [], b = [];
  table.keys.forEach((key, i) => {
    if (i < table.lampFrom) {
      const r = table.shell[i];
      const f = finishOf(key);
      a.push(new THREE.Vector4(...r.albedo, r.metallic));
      b.push(new THREE.Vector4(r.roughness, f, 1 / metres[f], WINDOW[key] ?? 0));
    } else {
      a.push(new THREE.Vector4(...table.lamp[i - table.lampFrom], 0));
      b.push(new THREE.Vector4(0, 0, 0, 0));
    }
  });
  const recipeA = uniformArray(a, "vec4"), recipeB = uniformArray(b, "vec4");
  const key = int(attribute("tag", "uint").shiftRight(uint(24)));

  const textures = FINISH_MAPS.map((name) => {
    const m = maps[name];
    const t = new THREE.DataTexture(m.data, m.width, m.height, THREE.RGBAFormat, THREE.UnsignedByteType);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.minFilter = THREE.LinearMipmapLinearFilter;
    t.magFilter = THREE.LinearFilter;
    t.generateMipmaps = true;
    t.anisotropy = 8;
    t.needsUpdate = true;
    return t;
  });

  const shell = new THREE.MeshStandardNodeMaterial();
  const ka = varying(recipeA.element(key)), kb = varying(recipeB.element(key));
  const st = uv().mul(kb.z);
  const [alloy, paving, plates] = textures.map((t) => texture(t, st));
  const finish = mix(alloy, mix(paving, plates, step(1.5, kb.y)), step(0.5, kb.y));
  // The finish rule of surface.js (createFinish): pigment and roughness from the red and green channels.
  shell.colorNode = ka.rgb.mul(finish.r.mul(1.09).add(0.48));
  // Far lights (far.js): the far image with weight w; the geometry light (windows at the mean radiance of their key,
  // the street glow) with 1 - w; the district light on every face. look.emission scales all city light alike.
  const w = weightNode;
  if (FAR_ON) {
    const street = varying(key.equal(int(table.index.street)).select(float(1), float(0)));
    // The street glow takes its control factors in streetGlow (materials.py:608), not look.emission (review-1 finding 1).
    const windows = gain(tintNode.mul(kb.w));
    const glow = streetGlow(uv()).mul(street).mul(float(1).sub(w));
    shell.emissiveNode = mix(windows, farLight, w).mul(look.emission).add(glow).add(districtLight(shell.colorNode, normalWorld, look.emission));
  }
  shell.roughnessNode = clamp(kb.x.add(finish.g.sub(0.5).mul(0.54)), 0.065, 0.98);
  shell.metalnessNode = ka.w;
  shell.name = "borg.shell";
  if (flat) shell.emissiveNode = vec3(0.5);
  if (flat === 2) shell.side = THREE.DoubleSide;

  const lamp = new THREE.MeshBasicNodeMaterial();
  const colour = varying(recipeA.element(key).rgb);
  lamp.colorNode = hue(colour, look.hueTurn.mul(float(Math.PI * 2))).mul(look.emission);
  if (FAR_ON) lamp.colorNode = gain(lamp.colorNode.mul(float(1).sub(w)));
  lamp.name = "borg.lamp";

  return { shell, lamp, textures, materials: [shell, lamp] };
}

// The moon of lights/fixtures.json (`Borg.Moonlight`, a SUN). The only light of this item.
export function moonOf(fixtures) {
  const m = fixtures.find((x) => x.id === "Borg.Moonlight");
  const light = new THREE.DirectionalLight(new THREE.Color(...m.colour), m.watts);
  // The fixture direction is the direction the light travels; three lights from position to target.
  light.position.set(-m.direction[0], -m.direction[1], -m.direction[2]);
  light.target.position.set(0, 0, 0);
  return light;
}
