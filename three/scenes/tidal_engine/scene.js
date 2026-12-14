import * as THREE from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

const TAU = Math.PI * 2;
const SEA_RADIUS = 108;
const LOCK_Z = 15;
const WATER_COLUMNS = 116;
const WATER_ROWS = 26;
const SEA_Y = -0.48;
const UP = new THREE.Vector3(0, 1, 0);
const temp = new THREE.Vector3();
const view = new THREE.Vector3();
const pose = new THREE.Object3D();
const waterLow = new THREE.Color(0x062932);
const waterMid = new THREE.Color(0x278c91);
const surf = new THREE.Color(0xe2fcf1);
let state;

const lerp = THREE.MathUtils.lerp;
const clamp = THREE.MathUtils.clamp;
const damp = THREE.MathUtils.damp;
const smooth = (lo, hi, value) => THREE.MathUtils.smoothstep(value, lo, hi);
const fract = (x) => x - Math.floor(x);

function hash(x, y) {
  return fract(Math.sin(x * 137.7 + y * 241.3) * 42758.5453);
}

function noise(x, y) {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  let u = x - ix;
  let v = y - iy;
  u = u * u * (3 - 2 * u);
  v = v * v * (3 - 2 * v);
  return lerp(lerp(hash(ix, iy), hash(ix + 1, iy), u),
    lerp(hash(ix, iy + 1), hash(ix + 1, iy + 1), u), v);
}

function texture(width, height, paint, colorSpace = THREE.SRGBColorSpace) {
  const pixels = new Uint8Array(width * height * 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      paint(pixels, 4 * (y * width + x), (x + 0.5) / width, (y + 0.5) / height, x, y);
    }
  }
  const map = new THREE.DataTexture(pixels, width, height);
  map.colorSpace = colorSpace;
  map.magFilter = THREE.LinearFilter;
  map.minFilter = THREE.LinearMipmapLinearFilter;
  map.generateMipmaps = true;
  map.needsUpdate = true;
  return map;
}

function makePalette() {
  const enamel = texture(256, 256, (p, i, u, v, x, y) => {
    const grain = hash(x, y) * 22;
    const streak = noise(x * 0.35, y * 0.022) * noise(x * 0.1, y * 0.08);
    const chip = noise(x * 0.71, y * 0.65);
    const edge = Math.min(u, v, 1 - u, 1 - v);
    const exposed = 1 - smooth(0, 0.035, edge + (chip - 0.5) * 0.043);
    const salt = noise(x * 0.101 + 77, y * 0.053);
    p[i] = 215 + grain + 15 * salt - 106 * exposed - 80 * streak;
    p[i + 1] = 212 + grain + 17 * salt - 116 * exposed - 100 * streak;
    p[i + 2] = 204 + grain + 17 * salt - 110 * exposed - 111 * streak;
    p[i + 3] = 255;
  });
  const standard = (color, roughness, metalness, map = null) =>
    new THREE.MeshStandardMaterial({ color, roughness, metalness, map, envMapIntensity: 0.65 });
  const light = (color, emissiveIntensity) =>
    new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity, roughness: 0.3 });
  return {
    enamel,
    ivory: standard(0xf3e9d9, 0.44, 0.32, enamel),
    edge: standard(0x8c9695, 0.45, 0.45, enamel),
    ochre: standard(0xf88c46, 0.43, 0.24, enamel),
    iron: standard(0x31404a, 0.51, 0.67, enamel),
    black: standard(0x172831, 0.72, 0.3),
    gasket: standard(0x101c23, 0.95, 0.04),
    steel: standard(0x9dabaf, 0.28, 0.65, enamel),
    bronze: standard(0x89533a, 0.38, 0.54, enamel),
    glass: standard(0x133a46, 0.12, 0.34),
    eyes: light(0xffbe63, 3.6),
    pilots: light(0x8de6da, 1.5),
    heat: light(0xff963c, 1.5),
  };
}

function model(scene, palette) {
  const box = new RoundedBoxGeometry(1, 1, 1, 2, 0.115);
  const cylinder = new THREE.CylinderGeometry(1, 1, 1, 24);
  const smallCylinder = new THREE.CylinderGeometry(1, 1, 1, 10);
  const octagon = new THREE.CylinderGeometry(1, 1, 1, 8);
  const sphere = new THREE.IcosahedronGeometry(1, 2);
  const rotation = new THREE.Euler();
  const matrix = new THREE.Matrix4();
  const coordinate = new THREE.Vector3();
  const orientation = new THREE.Quaternion();
  const size = new THREE.Vector3();
  const shapes = { box, cylinder, smallCylinder, octagon, sphere };
  const batches = new Map();

  function begin(parent = scene) {
    const group = new THREE.Group();
    parent.add(group);
    batches.set(group, new Map());
    return group;
  }

  function part(group, material, shape, x, y, z, w, h, d, rx = 0, ry = 0, rz = 0) {
    const geometry = (shapes[shape] ?? shape).clone();
    coordinate.set(x, y, z);
    size.set(w, h, d);
    orientation.setFromEuler(rotation.set(rx, ry, rz));
    geometry.applyMatrix4(matrix.compose(coordinate, orientation, size));
    const mat = palette[material];
    const groupBatches = batches.get(group);
    if (!groupBatches.has(mat)) groupBatches.set(mat, []);
    groupBatches.get(mat).push(geometry.index ? geometry.toNonIndexed() : geometry);
    if (geometry.index) geometry.dispose();
  }

  function plate(group, material, x, y, z, w, h, d, rx = 0, ry = 0, rz = 0) {
    part(group, material, "box", x, y, z, w, h, d, rx, ry, rz);
  }

  function drum(group, material, x, y, z, r, d, ry = 0) {
    part(group, material, "cylinder", x, y, z, r, d, r, Math.PI / 2, ry);
  }

  function pin(group, x, y, z, radius = 0.17) {
    part(group, "steel", "smallCylinder", x, y, z, radius, radius * 0.9, radius, Math.PI / 2);
  }

  function finish() {
    for (const [group, groupBatches] of batches) {
      for (const [mat, geometries] of groupBatches) {
        const merged = mergeGeometries(geometries);
        group.add(new THREE.Mesh(merged, mat));
        for (const geometry of geometries) geometry.dispose();
      }
    }
    for (const geometry of Object.values(shapes)) geometry.dispose();
  }

  return { begin, part, plate, drum, pin, finish };
}

function arcGeometry(from, to, radius, width, height, steps) {
  const geometry = new THREE.BufferGeometry();
  const pos = [];
  const uv = [];
  const indices = [];
  const cross = [
    [-0.50, -0.32], [-0.36, -0.50], [0.36, -0.50], [0.50, -0.32],
    [0.50, 0.32], [0.36, 0.50], [-0.36, 0.50], [-0.50, 0.32],
  ];
  for (let i = 0; i <= steps; i++) {
    const a = lerp(from, to, i / steps);
    for (let j = 0; j < cross.length; j++) {
      const [r, y] = cross[j];
      pos.push((radius + r * width) * Math.cos(a), y * height, (radius + r * width) * Math.sin(a));
      uv.push(i / steps, j / cross.length);
      if (i === steps) continue;
      const k = i * cross.length + j;
      const next = i * cross.length + (j + 1) % cross.length;
      indices.push(k, next, k + cross.length, next, next + cross.length, k + cross.length);
    }
  }
  for (let j = 1; j < cross.length - 1; j++) {
    const last = steps * cross.length;
    indices.push(0, j + 1, j, last, last + j, last + j + 1);
  }
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

function makeLock(build, side) {
  const lock = build.begin();
  const start = side > 0 ? -Math.PI * 0.5 : Math.PI * 0.5;
  const arc = (mat, from, to, radius, width, height, y, steps) => {
    const geometry = arcGeometry(from, to, radius, width, height, steps);
    build.part(lock, mat, geometry, 0, y, 0, 1, 1, 1);
    geometry.dispose();
  };
  arc("iron", start + 0.05, start + Math.PI - 0.05, 8.7, 2.3, 1.2, 0, 32);
  arc("steel", start + 0.06, start + Math.PI - 0.06, 7.6, 0.59, 0.7, -0.45, 32);
  arc("heat", start + 0.06, start + Math.PI - 0.06, 7.75, 0.06, 0.1, 0.1, 32);
  for (let panel = 0; panel < 8; panel++) {
    const angle = start + panel * Math.PI / 8;
    arc(panel % 4 === 2 ? "ivory" : "ochre", angle + 0.04, angle + Math.PI / 8 - 0.04,
      8.85, 1.75, 0.45, 0.69, 5);
    const a = angle + Math.PI / 16;
    build.plate(lock, "gasket", Math.cos(a) * 9.67, 0.68, Math.sin(a) * 9.67,
      0.51, 0.34, 1.0, 0, -a);
  }
  return lock;
}

function makeRobot(scene, b) {
  const body = b.begin();
  b.plate(body, "black", 0, -1.1, 0, 16.4, 9.2, 7.5);
  b.plate(body, "iron", 0, -2.4, -2.6, 10.2, 12.4, 6.6);
  b.plate(body, "ochre", 0, 3.7, 0.4, 11.2, 2.1, 9);
  b.plate(body, "gasket", 0, -0.3, 4.13, 8.1, 7.55, 1.9);
  b.plate(body, "glass", 0, 0.25, 4.89, 5.6, 4.3, 0.5);
  b.plate(body, "pilots", 0, 1.44, 5.16, 4.3, 0.17, 0.15);
  for (let grille = 0; grille < 7; grille++) {
    b.plate(body, "iron", 0, -2.54 + grille * 0.54, 5.28, 5.95 - grille * 0.17, 0.21, 0.46);
  }
  for (const side of [-1, 1]) {
    b.plate(body, "ivory", side * 6.52, -0.05, 3.81, 5.8, 7.85, 2.31, -0.1, side * 0.15, side * 0.27);
    b.plate(body, "edge", side * 5.68, -4.6, 3.25, 4.0, 2.45, 1.64, -0.3, 0, -side * 0.34);
    b.plate(body, "ochre", side * 8.17, 2.6, 2.42, 4.63, 2.8, 3.22, 0, side * 0.05, -side * 0.28);
    b.plate(body, "black", side * 8.54, -0.65, 4.95, 2.36, 0.38, 0.17, 0, 0, side * 0.24);
    b.plate(body, "heat", side * 8.98, -1.44, 4.86, 0.7, 0.27, 0.24, 0, 0, side * 0.22);
    b.drum(body, "bronze", side * 8.3, -4.18, -0.85, 1.36, 5.1);
    b.drum(body, "steel", side * 8.3, -4.18, 2.25, 0.92, 1.4);
    for (let i = 0; i < 3; i++) b.pin(body, side * (6.6 + i * 0.82), -2.35 + i * 0.18, 4.78);
  }

  const pelvis = b.begin();
  b.plate(pelvis, "black", 0, 0, 0, 13.0, 5.3, 7);
  b.plate(pelvis, "iron", 0, 1, -2.9, 16.1, 4.8, 3.7);
  b.plate(pelvis, "ivory", 0, -0.3, 3.23, 7.8, 3.5, 2.08, -0.2);
  b.plate(pelvis, "ochre", 0, 0.53, 4.3, 5.95, 0.62, 0.33);
  b.drum(pelvis, "steel", 0, -0.1, 4.49, 0.7, 0.34);

  const neck = b.begin(body);
  b.part(neck, "black", "octagon", 0, 4.8, -0.6, 3.33, 3.8, 2.99);
  b.part(neck, "steel", "cylinder", 0, 6.0, -0.6, 2.63, 0.5, 2.48);
  b.part(neck, "bronze", "cylinder", 0, 5.2, -0.6, 2.54, 0.31, 2.45);
  const head = b.begin(neck);
  b.plate(head, "gasket", 0, 0, 0, 10.35, 6.65, 6.88);
  b.plate(head, "iron", 0, 0.55, 0.9, 10.82, 5.56, 5.87);
  b.plate(head, "ivory", 0, 3.18, -0.67, 10.9, 2.15, 6.12, -0.22);
  b.plate(head, "ochre", 0, 3.77, 0.59, 5.71, 1.3, 5.55, 0.19);
  b.plate(head, "gasket", 0, 0.41, 3.85, 9.07, 2.87, 1.07);
  b.plate(head, "iron", 0, -2.23, 3.32, 5.28, 2.1, 2.13, -0.21);
  b.plate(head, "edge", 0, -3.03, 3.53, 4.16, 0.7, 1.5, -0.17);
  b.plate(head, "ivory", 0, 0.23, 4.12, 0.73, 1.98, 0.85, 0.2);
  for (let i = 0; i < 7; i++) {
    b.plate(head, "gasket", -1.56 + i * 0.52, -2.12, 4.42, 0.24, 0.91, 0.2, -0.15);
  }
  for (const side of [-1, 1]) {
    b.plate(head, "glass", side * 2.28, 0.59, 4.36, 3.4, 1.37, 0.46, 0, side * 0.19, side * 0.19);
    b.plate(head, "eyes", side * 2.18, 0.77, 4.64, 2.88, 0.42, 0.23, 0, side * 0.16, side * 0.19);
    b.plate(head, "ivory", side * 2.6, 1.95, 3.95, 4.2, 0.77, 1.48, 0.2, side * 0.25, side * 0.19);
    b.plate(head, "ivory", side * 4.54, -1.08, 3.38, 2.05, 3.9, 1.93, -0.18, side * 0.21, -side * 0.49);
    b.plate(head, "edge", side * 5.18, 0.34, 0.35, 1.55, 5.18, 6.33, 0.13, 0, side * 0.14);
    b.part(head, "iron", "cylinder", side * 5.52, 0.18, -0.4, 1.48, 0.95, 1.48, 0, 0, Math.PI / 2);
    b.part(head, "bronze", "cylinder", side * 6.01, 0.18, -0.4, 0.94, 0.28, 0.94, 0, 0, Math.PI / 2);
    b.plate(head, "iron", side * 4.32, 4.7, -2.24, 0.58, side < 0 ? 4.5 : 3.2, 1.3, -0.21, 0, -side * 0.13);
    b.plate(head, "pilots", side * 4.55, side < 0 ? 6.6 : 5.93, -2.54, 0.47, 0.37, 0.54);
    b.pin(head, side * 4.62, -1.2, 4.28, 0.25);
    b.pin(head, side * 3.97, 2.06, 4.7, 0.16);
  }
  head.position.set(0, 9.4, 0.3);

  function linkage(width, armor, overplate) {
    const part = b.begin();
    b.plate(part, "black", 0, 0.5, 0, width, 0.95, width * 0.8);
    b.plate(part, armor, 0, 0.57, width * 0.34, width * 1.19, 0.59, width * 0.47, 0, 0, 0.045);
    b.plate(part, "edge", 0, 0.43, -width * 0.41, width * 1.12, 0.56, width * 0.41);
    b.plate(part, overplate, 0, 0.73, width * 0.55, width * 0.99, 0.165, width * 0.18);
    b.plate(part, "black", 0, 0.49, width * 0.58, width * 0.58, 0.085, width * 0.09);
    for (const side of [-1, 1]) {
      b.part(part, "bronze", "smallCylinder", side * width * 0.59, 0.39, -width * 0.07,
        width * 0.15, 0.61, width * 0.15);
      b.part(part, "steel", "smallCylinder", side * width * 0.59, 0.75, -width * 0.07,
        width * 0.103, 0.4, width * 0.103);
      for (let i = 0; i < 3; i++) {
        b.pin(part, side * width * 0.39, 0.31 + 0.073 * i, width * 0.57, width * 0.045);
      }
    }
    return part;
  }

  function bearing(radius) {
    const group = b.begin();
    b.drum(group, "black", 0, 0, 0, radius * 1.04, radius * 2.26);
    b.drum(group, "ochre", 0, 0, radius * 0.48, radius, radius * 1.42);
    b.drum(group, "iron", 0, 0, radius * 1.22, radius * 0.74, radius * 0.27);
    b.drum(group, "steel", 0, 0, radius * 1.4, radius * 0.47, radius * 0.21);
    b.drum(group, "gasket", 0, 0, radius * 1.54, radius * 0.27, radius * 0.12);
    b.drum(group, "heat", 0, 0, radius * 1.615, radius * 0.11, 0.12);
    for (let i = 0; i < 8; i++) b.pin(group,
      Math.cos(i * TAU / 8) * radius * 0.58, Math.sin(i * TAU / 8) * radius * 0.58, radius * 1.4, 0.16);
    return group;
  }

  const sides = [-1, 1].map((side) => {
    const shoulder = bearing(3.15);
    b.plate(shoulder, "ivory", side * 0.94, 2.08, -0.83, 7.22, 2.49, 7.4, 0.1, 0, -side * 0.12);
    b.plate(shoulder, "ochre", side * 0.86, 3.04, -1.41, 5.7, 0.64, 6.84, 0.08, 0, -side * 0.12);
    const elbow = bearing(2.24);
    const knee = bearing(2.8);
    const heel = b.begin();
    b.plate(heel, "black", 0, -0.48, 0.6, 7.7, 2.95, 10.3);
    b.plate(heel, "edge", 0, 0.11, 2.65, 7.04, 2.35, 6.34, 0.14);
    b.plate(heel, "ivory", 0, 1.1, 0.57, 6.29, 2.78, 8.34, 0.17);
    b.plate(heel, "ochre", 0, 0.38, 5.72, 6.91, 1.25, 2.77, 0.2);
    for (let i = -2; i <= 2; i++) b.plate(heel, "black", i * 1.3, 0.07, 6.45, 0.44, 0.83, 0.57, 0.1);
    const hand = b.begin();
    b.plate(hand, "iron", side * 1.85, 0.37, 0, 4.58, 3.44, 6.67, 0, 0, side * 0.18);
    b.plate(hand, "ivory", side * 1.68, 1.9, 0.13, 4.21, 1.04, 5.96, 0, 0, side * 0.14);
    b.plate(hand, "ochre", side * 1.38, 1.96, 0.17, 1.02, 1.03, 6.19);
    const fingers = [];
    for (let i = 0; i < 4; i++) {
      const finger = b.begin(hand);
      finger.position.set(side * 0.37, 0.8, -2.25 + 1.55 * i);
      b.drum(finger, "bronze", 0, 0.2, 0, 0.69, 1.4);
      b.plate(finger, "edge", -side * 1.04, -0.01, 0, 2.49, 1.02, 1.11, 0, 0, side * 0.2);
      b.drum(finger, "iron", -side * 2.04, -0.29, 0, 0.47, 1.19);
      b.plate(finger, "ivory", -side * 2.38, -0.85, 0, 1.17, 1.79, 0.98, 0, 0, -side * 0.24);
      b.plate(finger, "gasket", -side * 2.36, -1.66, 0, 1.21, 0.72, 1.06, 0, 0, side * 0.12);
      fingers.push(finger);
    }
    b.plate(hand, "steel", side * 0.31, -0.93, 3.62, 2.17, 1.2, 1.74, -0.3, -side * 0.2, -side * 0.33);
    return {
      side, shoulder, upper: linkage(4.35, "ivory", "ochre"), elbow,
      fore: linkage(4.03, "ochre", "ivory"), hand, fingers,
      hip: bearing(2.53), thigh: linkage(6.63, "edge", "ivory"),
      knee, shin: linkage(5.29, "ivory", "ochre"), heel,
      ring: makeLock(b, side), wrist: new THREE.Vector3(),
    };
  });
  return { body, pelvis, head, sides };
}

function seaHeight(x, z) {
  return Math.sqrt(Math.max(0, SEA_RADIUS ** 2 - x * x - z * z)) - SEA_RADIUS;
}

function makeWorld(scene, random) {
  const oceanMap = texture(768, 384, (p, i, u, v) => {
    const latitude = Math.PI * (v - 0.5);
    const x = Math.cos(u * TAU) * Math.cos(latitude) * 12;
    const z = Math.sin(u * TAU) * Math.cos(latitude) * 12;
    const y = Math.sin(latitude) * 18;
    const shear = 3.3 * noise(x * 0.42 + y * 0.3, z * 0.52 - y * 0.08);
    const bank = noise(x * 0.43 + 9 + shear, y * 0.42 + z * 0.42);
    const threads = noise(z * 1.25 + 3 * bank, y * 1.28 - x * 0.6);
    const cloud = smooth(0.49, 0.81, bank * 0.68 + threads * 0.32);
    const shoal = smooth(0.41, 0.75, noise(x * 0.83 - y * 0.1, z * 0.94 + y * 0.42));
    const pole = smooth(0.76, 0.995, v);
    p[i] = 10 + 14 * shoal + 83 * cloud * (1 - pole * 0.65);
    p[i + 1] = 25 + 38 * shoal + 92 * cloud * (1 - pole * 0.65);
    p[i + 2] = 41 + 42 * shoal + 102 * cloud * (1 - pole * 0.65);
    p[i + 3] = 255;
  });
  const planetCenter = new THREE.Vector3(0, -SEA_RADIUS, 0);
  const ocean = new THREE.Mesh(new THREE.SphereGeometry(SEA_RADIUS, 112, 72),
    new THREE.MeshStandardMaterial({ map: oceanMap, color: 0x95cddd, roughness: 0.46, metalness: 0.18 }));
  ocean.position.copy(planetCenter);
  scene.add(ocean);

  const nearMap = texture(768, 768, (p, i, u, v, x, y) => {
    const wave = noise(u * 45 + 4 * v, v * 76);
    const curl = noise(u * 13, v * 13);
    const threads = noise(8 * u + 1.3 * curl, 93 * v + 12 * u + 5 * wave);
    const wind = noise(u * 84 + 4 * curl, v * 136 - 4 * curl);
    const glint = smooth(0.65, 0.88, threads + wind * 0.11) * (0.29 + 0.71 * wave);
    const chop = 0.55 * wave + 0.45 * wind;
    const rad = Math.hypot(u - 0.5, v - 0.5);
    p[i] = 8 + 15 * chop + 58 * glint;
    p[i + 1] = 37 + 39 * chop + 79 * glint;
    p[i + 2] = 51 + 37 * chop + 79 * glint;
    p[i + 3] = 255 * (1 - smooth(0.36, 0.495, rad)) + hash(x, y);
  });
  const nearGeometry = new THREE.PlaneGeometry(172, 172, 126, 126);
  nearGeometry.rotateX(-Math.PI / 2);
  const nearPositions = nearGeometry.getAttribute("position");
  for (let i = 0; i < nearPositions.count; i++) {
    const x = nearPositions.getX(i);
    const z = nearPositions.getZ(i);
    nearPositions.setY(i, seaHeight(x, z) + 0.12 + noise(x * 0.28, z * 0.35) * 0.37);
  }
  nearGeometry.computeVertexNormals();
  scene.add(new THREE.Mesh(nearGeometry, new THREE.MeshStandardMaterial({
    map: nearMap, alphaTest: 0.08, transparent: true, roughness: 0.43, metalness: 0.07,
  })));

  const hazeMap = texture(384, 384, (p, i, u, v) => {
    const r = Math.hypot(u - 0.5, v - 0.5) / 0.5;
    const glow = smooth(0.835, 0.857, r) * Math.exp(-Math.max(0, r - 0.857) * 45);
    const strand = Math.exp(-Math.pow((r - 0.862) * 290, 2));
    const warmth = smooth(0.43, 0.95, v);
    p[i] = 73 + 121 * warmth;
    p[i + 1] = 145 + 54 * warmth;
    p[i + 2] = 234 - 28 * warmth;
    p[i + 3] = 255 * Math.min(1, 0.67 * glow + 0.61 * strand) * (1 - smooth(0.92, 0.997, r));
  });
  const atmosphere = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({
    map: hazeMap, color: 0xb8dfed, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
  }));
  scene.add(atmosphere);

  const skyMap = texture(480, 240, (p, i, u, v) => {
    const x = Math.cos(u * TAU);
    const z = Math.sin(u * TAU);
    const band = Math.exp(-Math.pow((v - 0.49 - x * 0.058) * 15.0, 2));
    const dust = noise(u * 31.1 + 2.7, v * 54.4) * noise(u * 9, v * 17);
    const dawn = band * (0.71 + 0.29 * x);
    p[i] = 6 + dawn * 49 + dust * 10;
    p[i + 1] = 11 + dawn * 63 + dust * 13;
    p[i + 2] = 22 + dawn * (z > 0 ? 74 : 65) + dust * 17;
    p[i + 3] = 255;
  });
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(490, 44, 28),
    new THREE.MeshBasicMaterial({ map: skyMap, side: THREE.BackSide, depthWrite: false })));

  const starGeometry = new THREE.BufferGeometry();
  const starPositions = new Float32Array(2700 * 3);
  const starColors = new Float32Array(2700 * 3);
  for (let i = 0; i < starPositions.length; i += 3) {
    const a = random() * TAU;
    const y = 2 * random() - 1;
    const r = 450 * Math.sqrt(1 - y * y);
    starPositions.set([r * Math.cos(a), 450 * y, r * Math.sin(a)], i);
    const b = 0.04 + 0.82 * random() ** 10;
    starColors.set([b * (0.85 + random() * 0.15), b * 0.9, b], i);
  }
  starGeometry.setAttribute("position", new THREE.BufferAttribute(starPositions, 3));
  starGeometry.setAttribute("color", new THREE.BufferAttribute(starColors, 3));
  scene.add(new THREE.Points(starGeometry,
    new THREE.PointsMaterial({ size: 0.46, transparent: true, opacity: 0.76, vertexColors: true, depthWrite: false })));
  return { planetCenter, atmosphere };
}

function makeCoasts(scene, random) {
  const geometry = new THREE.IcosahedronGeometry(1, 2);
  const positions = geometry.getAttribute("position");
  const colors = new Float32Array(positions.count * 3);
  const color = new THREE.Color();
  for (let i = 0; i < positions.count; i++) {
    const x = positions.getX(i);
    const y = positions.getY(i);
    const z = positions.getZ(i);
    const rugged = noise(x * 5.3 + z * 2.4, y * 6.9 - z * 4.1);
    const base = y < -0.15 ? 0x536b65 : rugged > 0.55 ? 0x435957 : 0x263943;
    color.setHex(base).multiplyScalar(0.7 + rugged * 0.67);
    colors.set([color.r, color.g, color.b], i * 3);
    const push = 0.86 + rugged * 0.33;
    positions.setXYZ(i, x * push, y * push, z * push);
  }
  geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  geometry.computeVertexNormals();
  const rocks = new THREE.InstancedMesh(geometry,
    new THREE.MeshStandardMaterial({ roughness: 0.91, vertexColors: true, flatShading: true }), 252);
  const beds = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 12, 6),
    new THREE.MeshStandardMaterial({ color: 0x537f75, roughness: 0.86 }), 126);
  for (let i = 0; i < rocks.count; i++) {
    const side = i % 2 ? 1 : -1;
    const progress = Math.floor(i / 2) / 126;
    const z = 6 + progress * (side > 0 ? 51 : 65) + (random() - 0.5) * 14;
    const x = side * (18.8 + progress * 40 + 6 * Math.sin(progress * 9) + (random() - 0.5) * 16);
    const height = 0.67 + random() ** 1.9 * (4.7 - 2 * progress);
    const spread = 1.3 + 3.7 * random() ** 1.7;
    const y = seaHeight(x, z);
    pose.position.set(x, y - 0.75, z);
    pose.rotation.set(0.1 + random() * 0.5, random() * TAU, (random() - 0.5) * 0.58);
    pose.scale.set(spread, height, spread * (0.6 + random() * 0.62));
    pose.updateMatrix();
    rocks.setMatrixAt(i, pose.matrix);
    if (i < beds.count) {
      pose.position.set(x, y - 0.43, z);
      pose.scale.set(spread * 1.73, 0.77, spread * 1.47);
      pose.updateMatrix();
      beds.setMatrixAt(i, pose.matrix);
    }
  }
  scene.add(beds, rocks);
}

function makeStations(builder) {
  for (const side of [-1, 1]) {
    const station = builder.begin();
    const x = side * (side < 0 ? 24.1 : 29.9);
    const z = side < 0 ? 32.6 : 37.6;
    station.position.set(x, seaHeight(x, z) + 0.8, z);
    station.rotation.y = side * 0.59;
    builder.plate(station, "gasket", 0, -0.2, 0, 3.1, 0.81, 1.86);
    builder.plate(station, "ivory", 0, 0.3, 0.06, 1.25, 0.76, 0.85);
    builder.plate(station, "ochre", 0, 0.68, 0.06, 1.42, 0.2, 1.03);
    builder.part(station, "ivory", "octagon", 0.83, 0.76, -0.42, 0.24, 1.53, 0.24);
    builder.part(station, "heat", "octagon", 0.83, 1.62, -0.42, 0.29, 0.23, 0.29);
    builder.part(station, "gasket", "octagon", 0.83, 1.81, -0.42, 0.34, 0.17, 0.34);
    builder.plate(station, "black", -1.48, -0.29, 1.02, 0.52, 0.36, 3.91);
    for (let i = 0; i < 5; i++) {
      builder.plate(station, "heat", -1.44, -0.09, -0.42 + 0.7 * i, 0.14, 0.16, 0.19);
    }
  }
}

function makeSurface(scene, rows, cols, material) {
  const geometry = new THREE.BufferGeometry();
  const vertices = (rows + 1) * (cols + 1);
  const points = new THREE.BufferAttribute(new Float32Array(vertices * 3), 3);
  const colors = new THREE.BufferAttribute(new Float32Array(vertices * 3), 3);
  const indices = [];
  points.setUsage(THREE.DynamicDrawUsage);
  colors.setUsage(THREE.DynamicDrawUsage);
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      const a = y * (cols + 1) + x;
      const b = a + cols + 1;
      indices.push(a, b, a + 1, a + 1, b, b + 1);
    }
  }
  geometry.setAttribute("position", points);
  geometry.setAttribute("color", colors);
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  const mesh = new THREE.Mesh(geometry, material);
  mesh.frustumCulled = false;
  scene.add(mesh);
  return { geometry, points, colors, mesh };
}

function makeTide(scene, random) {
  const water = makeSurface(scene, WATER_ROWS, WATER_COLUMNS, new THREE.MeshPhysicalMaterial({
    side: THREE.DoubleSide, vertexColors: true, roughness: 0.33, metalness: 0.04,
    clearcoat: 0.78, clearcoatRoughness: 0.17, emissive: 0x031a22, emissiveIntensity: 0.46,
  }));
  const wakeMaterial = new THREE.MeshBasicMaterial({
    side: THREE.DoubleSide, vertexColors: true, transparent: true, opacity: 0.85,
    depthWrite: false, blending: THREE.AdditiveBlending,
  });
  const wakes = Array.from({ length: 7 }, () => makeSurface(scene, 2, 152, wakeMaterial.clone()));
  const front = makeSurface(scene, 2, 152, wakeMaterial);
  const spray = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 0),
    new THREE.MeshBasicMaterial({ color: 0xd7f6ef, transparent: true, opacity: 0.7, depthWrite: false }), 1040);
  spray.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  spray.frustumCulled = false;
  const mist = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({
    map: texture(96, 96, (p, i, u, v) => {
      const r = Math.hypot(u - 0.5, v - 0.5);
      const edge = Math.max(0, 1 - r * 2);
      p[i] = 177;
      p[i + 1] = 221;
      p[i + 2] = 224;
      p[i + 3] = 62 * edge ** 1.6 * (0.32 + 0.68 * noise(u * 10.4, v * 10.9));
    }),
    transparent: true, depthWrite: false, opacity: 0.51,
  }), 84);
  mist.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  mist.frustumCulled = false;
  const drops = Array.from({ length: spray.count }, () => {
    return { a: random() * TAU, life: random(), size: random(), force: random(), offset: random() };
  });
  scene.add(spray, mist);
  return { water, wakes, front, spray, mist, drops, tint: new THREE.Color() };
}

function moveWater(t, height, pressure, surfPower, charge, pull, eventAge, eventPower, camera, tide, robot) {
  const { points, colors, geometry } = tide.water;
  const crest = 5.65 + pressure * 2.8 - charge * 1.95;
  const rotation = t * 0.49 + pull * 1.62;
  for (let col = 0; col <= WATER_COLUMNS; col++) {
    const angle = col / WATER_COLUMNS * TAU;
    const back = 0.5 - 0.5 * Math.sin(angle);
    const rip = Math.sin(angle * 7 - rotation * 1.1) * 0.57 + Math.sin(angle * 19 - t * 2.07) * 0.4;
    const fold = Math.sin(angle * 3 + rotation) * 0.52 + Math.sin(angle * 12 - t * 0.8) * 0.36;
    const tall = height * (0.66 + 0.34 * back) + rip * (0.38 + 2.1 * pressure);
    for (let row = 0; row <= WATER_ROWS; row++) {
      const v = row / WATER_ROWS;
      const swirl = angle + (1 - v) * (0.7 + 0.75 * charge)
        + 0.135 * Math.sin(v * 15 - rotation * 1.9 + angle * 3);
      const apron = (1 - smooth(0, 0.6, v)) ** 2 * (10.5 + charge * 2.7 + pressure * 1.8);
      const flare = smooth(0.63, 1, v) * (1.1 + 0.6 * pressure) - smooth(0.87, 1, v) * 0.69;
      const throat = 1.54 * Math.sin(Math.PI * v) * pressure;
      const r = (crest + apron + flare - throat + rip * 0.29 + fold * 0.58)
        * (1 + 0.145 * Math.sin(angle * 4 - v * 13 + rotation * 1.6));
      const cx = Math.cos(swirl) * r + v * 0.44;
      const cz = Math.sin(swirl) * r + LOCK_Z + v * (0.45 + 1.34 * pressure);
      const base = seaHeight(cx, cz) + 0.09;
      const y = lerp(base, tall, v ** (1.14 + 0.68 * charge)) + (1 - v) * rip * (0.19 + 0.5 * pressure);
      const index = row * (WATER_COLUMNS + 1) + col;
      points.setXYZ(index, cx, y, cz);
      const stream = Math.sin(angle * 42 + 48 * v - t * 2.38 + rip * 2.4) * 0.48
        + Math.sin(angle * 23 - 29 * v + fold * 3.4 + t * 1.75) * 0.52;
      const foldShade = 0.42 + 0.21 * rip + 0.24 * fold + 0.13 * stream;
      const edge = smooth(0.9 + rip * 0.075, 1.028 + fold * 0.03, v);
      const lace = smooth(0.52, 0.94, stream + 0.18 * fold);
      const white = Math.max(edge * (0.48 + 0.51 * pressure),
        (1 - smooth(0, 0.11, v)) * lace * 0.68, lace * (0.21 + 0.31 * v) * (0.5 + 0.48 * pressure));
      tide.tint.copy(waterLow).lerp(waterMid, clamp(foldShade, 0, 1)).lerp(surf, white * 0.89);
      colors.setXYZ(index, tide.tint.r, tide.tint.g, tide.tint.b);
    }
  }
  points.needsUpdate = true;
  colors.needsUpdate = true;
  geometry.computeVertexNormals();

  for (let i = 0; i <= tide.wakes.length; i++) {
    const surge = i === tide.wakes.length;
    const ribbon = surge ? tide.front : tide.wakes[i];
    const progress = surge ? clamp((eventAge - 0.72) / 7.6, 0, 1)
      : fract(t * (0.08 + surfPower * 0.021) + i / tide.wakes.length);
    const radius = surge ? 13 + 60 * progress ** 0.73 : 8.7 + progress * (35 + 13 * surfPower);
    const width = surge ? 0.85 + 2.37 * progress : 0.45 + 1.07 * surfPower * (1 - progress);
    ribbon.mesh.material.opacity = surge ? smooth(0, 0.08, progress) * (1 - smooth(0.87, 1, progress)) * eventPower
      : Math.sin(progress * Math.PI) ** 0.76 * (0.45 + 0.18 * charge + 0.3 * surfPower);
    for (let row = 0; row <= 2; row++) {
      for (let col = 0; col <= 152; col++) {
        const a = col * TAU / 152;
        const turn = surge ? a : a - (1 - progress) * (0.39 + 0.9 * charge);
        const roll = Math.sin(a * 3 - progress * 5.7 + i) * (1.9 + progress * 5.9)
          + Math.sin(a * 10 + 3 * progress + i * 2.46) * 1.2 + Math.sin(a * 19 + i * 3.5) * 0.67;
        const r = radius + roll + (row - 1) * width;
        const x = Math.cos(turn) * r - progress * 4;
        const z = LOCK_Z + Math.sin(turn) * r * (surge ? 0.7 : 0.57) - progress * 4;
        const index = row * 153 + col;
        ribbon.points.setXYZ(index, x, seaHeight(x, z) + 0.58 + 0.21 * surfPower, z);
        const patch = Math.max(0, 0.48 + 0.28 * Math.sin(a * 7 + i + t * 0.12)
          + 0.21 * Math.sin(a * 22 - i * 4.9) + 0.17 * Math.sin(a * 61 + i * 5));
        const fade = row === 1 ? (surge ? 0.43 + patch * 0.39 : patch * 0.48) : 0;
        ribbon.colors.setXYZ(index, fade * 0.64, fade * 0.91, fade);
      }
    }
    ribbon.points.needsUpdate = true;
    ribbon.colors.needsUpdate = true;
  }

  for (let i = 0; i < tide.spray.count; i++) {
    const drop = tide.drops[i];
    const age = fract(drop.life + t * (0.45 + drop.offset * 0.48));
    const a = drop.a + rotation * 0.55 + age * 0.47;
    const atCrest = drop.offset > 0.24;
    const v = Math.sin(Math.PI * age);
    const base = atCrest ? height * (0.83 - 0.17 * Math.sin(a)) : SEA_Y;
    const radius = (atCrest ? crest + 1.27 : 17.3) + age * (1.8 + drop.force * (5 + 5 * surfPower));
    const y = base + age * (1.9 + 3.1 * pressure) * drop.force - age * age * (4.0 + 12.3 * pressure);
    if (i % 7 === 0) {
      const hand = robot.sides[i % 2].hand.position;
      pose.position.set(hand.x + drop.force * Math.cos(a) * (2 + age * 2),
        hand.y - 1.35 - age * age * 13.8, hand.z + (drop.offset - 0.5) * (6.4 + age * 2));
    } else {
      pose.position.set(radius * Math.cos(a) + 0.82, y, LOCK_Z + 1.27 + radius * Math.sin(a));
    }
    pose.rotation.set(0.1, -a, -0.42);
    const scale = v * (0.018 + drop.size ** 1.3 * (0.085 + pressure * 0.072))
      * (atCrest ? 1 : 0.48 + 0.5 * surfPower) * (i % 7 === 0 ? pull : 1);
    pose.scale.set(scale, scale * (0.87 + drop.force * 1.58), scale * 0.61);
    pose.updateMatrix();
    tide.spray.setMatrixAt(i, pose.matrix);
  }
  tide.spray.instanceMatrix.needsUpdate = true;

  for (let i = 0; i < tide.mist.count; i++) {
    const drop = tide.drops[i];
    const age = fract(drop.life + t * (0.23 + 0.13 * drop.offset));
    const a = drop.a + age * 0.52 + rotation * 0.4;
    const center = i < 52 ? (crest + 3 + age * 5) : (25 + age * 25 + 7 * drop.offset);
    const y = i < 32 ? height * 0.66 + age * (1.8 + 3.1 * pressure) : SEA_Y + age * (0.9 + 2.6 * surfPower);
    const scale = (1.4 + 3.2 * drop.size + 3.6 * pressure) * Math.sin(age * Math.PI);
    pose.position.set(center * Math.cos(a), y, LOCK_Z + center * Math.sin(a) * 0.81);
    pose.quaternion.copy(camera.quaternion);
    pose.scale.set(scale * 1.82, scale * 0.68, 1);
    pose.updateMatrix();
    tide.mist.setMatrixAt(i, pose.matrix);
  }
  tide.mist.instanceMatrix.needsUpdate = true;
}

function link(mesh, start, end) {
  temp.subVectors(end, start);
  mesh.position.copy(start);
  mesh.scale.y = temp.length();
  mesh.quaternion.setFromUnitVectors(UP, temp.normalize());
}

function moveRobot(t, load, pull, charge, recoil, robot) {
  const drift = Math.sin(t * 0.65);
  robot.body.position.set(-0.76 * recoil, 31.9 - load * 5.6 + 2.7 * recoil + drift * 0.22,
    -2.9 + load * 3.6 - 3.6 * recoil);
  robot.body.rotation.set(-0.09 + load * 0.31 - recoil * 0.235, drift * 0.025 + 0.08 * recoil,
    Math.sin(t * 0.43) * 0.023 + 0.067 * recoil);
  robot.head.rotation.set(0.18 + load * 0.19 - recoil * 0.31, Math.sin(t * 0.83) * 0.09 - 0.09 * recoil,
    -drift * 0.02 - 0.039 * recoil);
  robot.pelvis.position.set(0, 20.8 - load * 2.2 + 0.32 * recoil + drift * 0.17, -5.15 - 1.2 * recoil);
  for (const limb of robot.sides) {
    const { side, shoulder, upper, elbow, fore, hand, fingers, hip, thigh, knee, shin, heel, ring, wrist } = limb;
    const lockY = 12.8 - load * 3.43 + pull * 1.85 + drift * 0.21;
    const spacing = 0.09 + pull * 7.8 + recoil * 0.26;
    ring.position.set(side * spacing, lockY, LOCK_Z);
    ring.rotation.set(side * pull * 0.07, side * pull * 0.17, -side * pull * 0.245);
    shoulder.position.set(side * (10.96 + load * 0.95 + 1.9 * pull), 32.4 - load * 5.04 + 2.32 * recoil,
      -2.45 + load * 3.8 - 3.4 * recoil);
    shoulder.rotation.set(0.022 - 0.27 * recoil, side * 0.17, -side * (0.19 + 0.35 * load - 0.23 * recoil));
    elbow.position.set(side * (20.45 + load * 1.76 + pull * 3.03),
      22.92 - load * 4.43 + 0.35 * drift - 1.16 * recoil, 6.4 + 2.1 * pull - 3.5 * recoil);
    elbow.rotation.set(0.3, side * 0.19, side * (0.75 + 0.29 * load - 0.32 * pull));
    hand.position.set(side * (9.19 + spacing), lockY + 0.69 - pull * 2.1, LOCK_Z - 0.22 - 1.62 * pull);
    hand.rotation.set(-0.15 + side * pull * 0.07, side * (0.05 + pull * 0.137), -side * (0.18 + pull * 0.24));
    wrist.set(hand.position.x + side * 2.6, hand.position.y + 0.78, hand.position.z - 0.44);
    for (let i = 0; i < fingers.length; i++) {
      fingers[i].rotation.z = side * (0.21 * charge + 0.11 * load - 0.17 * pull
        + Math.sin(t * 1.32 + 0.35 * i) * 0.025);
    }
    link(upper, shoulder.position, elbow.position);
    link(fore, elbow.position, wrist);

    hip.position.set(side * 6.53, robot.pelvis.position.y, -4.8);
    hip.rotation.set(0.1, side * 0.14, side * 0.3);
    knee.position.set(side * (14.1 + charge * 0.54 + load * 1.72), 12.3 - load * 2.36, 2.6 + load * 2.61);
    knee.rotation.set(0.26, side * 0.2, 0);
    const z = 10 + (side > 0 ? 1.0 : -0.6);
    const x = side * 17.9;
    heel.position.set(x, seaHeight(x, z) + 1.69, z);
    heel.rotation.set(0.09, side * 0.27, -side * 0.091);
    link(thigh, hip.position, knee.position);
    link(shin, knee.position, heel.position);
  }
}

function moveCamera(t, shot, event, recoil, camera, world) {
  const orbit = Math.sin(t * 0.147);
  if (shot === 0) {
    camera.fov = 32;
    camera.position.set(34 - 5.0 * orbit, 42.9 + 2.1 * orbit + recoil * 0.84, 105.0 - event * 1.3 - 5.6 * orbit);
    camera.lookAt(0, 22.3, 3.9);
  } else {
    camera.fov = 44;
    camera.position.set(22.4 - 3.8 * orbit, 31.2 + 1.3 * orbit + 0.83 * recoil, 69.4 - 1.35 * event);
    camera.lookAt(0.65, 23.0, 8.6);
  }
  camera.updateProjectionMatrix();

  view.subVectors(camera.position, world.planetCenter);
  const distance = view.length();
  const tangent = SEA_RADIUS ** 2 / distance;
  const rim = Math.sqrt(SEA_RADIUS ** 2 - tangent ** 2);
  world.atmosphere.position.copy(world.planetCenter).addScaledVector(view.normalize(), tangent);
  world.atmosphere.quaternion.copy(camera.quaternion);
  world.atmosphere.lookAt(camera.position);
  world.atmosphere.scale.setScalar(rim / 0.86);
}

export default {
  name: "tidal_engine",

  async init(ctx) {
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x080e1a);
    const camera = new THREE.PerspectiveCamera(31, ctx.width / ctx.height, 0.2, 600);
    const key = new THREE.DirectionalLight(0xffd8af, 2.85);
    key.position.set(-59, 38, 18);
    const fill = new THREE.DirectionalLight(0xa4d9f7, 0.84);
    fill.position.set(29, 19, 37);
    const rim = new THREE.DirectionalLight(0x9df4ff, 3.3);
    rim.position.set(31, 42, -56);
    const bounce = new THREE.DirectionalLight(0x359cae, 0.37);
    bounce.position.set(-8, -54, 27);
    scene.add(key, fill, rim, bounce, new THREE.HemisphereLight(0x98c8e6, 0x263c4b, 0.86));
    const palette = makePalette();
    const world = makeWorld(scene, ctx.random);
    makeCoasts(scene, ctx.random);
    const builder = model(scene, palette);
    const robot = makeRobot(scene, builder);
    ctx.post.lock = robot.sides[0].ring.position;
    makeStations(builder);
    builder.finish();
    const tide = makeTide(scene, ctx.random);
    const lamp = new THREE.PointLight(0x62e6ef, 410, 35, 2);
    lamp.position.set(0, 13.0, LOCK_Z);
    scene.add(lamp);
    ctx.post.exposure = 0.92;
    ctx.post.bloom.strength = 0.24;
    ctx.post.bloom.threshold = 1.13;
    ctx.post.bloom.radius = 0.6;
    state = {
      scene, camera, robot, world, tide, palette, lamp, key, ctx,
      pull: 0, charge: 0, load: 0, surfPower: 0, height: 4.85, pressure: 0, eventAge: 30, eventPower: 0,
      storedLoad: 0, recoil: 0, flash: 0, tremor: 0, energy: 0.3, hue: 0,
    };
    this.update({ t: 0, dt: 0, c: { level: 0.5, intensity: 0.5, energy: 0.3, cam: 0 }, hits: {}, peak: {} });
    return { scene, camera };
  },

  update(f) {
    const s = state;
    const c = f.c;
    const t = f.t;
    const dt = f.dt;
    if (f.hits.drop) {
      s.eventAge = 0;
      s.eventPower = clamp(f.peak.drop || 1, 0.58, 1);
      s.storedLoad = s.charge;
    } else {
      s.eventAge += dt;
    }
    if (f.hits.hit) s.flash = Math.max(s.flash, f.peak.hit ?? 0.75);
    if (f.hits.shock) s.tremor = Math.max(s.tremor, f.peak.shock ?? 0.8);
    s.flash = damp(s.flash, 0, 6, dt);
    s.tremor = damp(s.tremor, 0, 1.75, dt);
    s.energy = damp(s.energy, c.energy ?? 0.3, 0.65, dt);
    s.charge = damp(s.charge, (c.build ?? 0) * (1 - 0.64 * (c.breakdown ?? 0)), 2.1, dt);
    const gate = smooth(0.08, 0.73, s.eventAge) * (1 - smooth(2.32, 5.3, s.eventAge)) * s.eventPower;
    const waterPulse = smooth(0.34, 1.57, s.eventAge) * (1 - smooth(1.93, 4.43, s.eventAge)) * s.eventPower;
    const displaced = smooth(0.62, 1.92, s.eventAge) * (1 - smooth(3.45, 7.38, s.eventAge)) * s.eventPower;
    const recoil = (smooth(0.72, 1.24, s.eventAge) * (1 - smooth(1.45, 2.32, s.eventAge))
      - 0.26 * smooth(2.05, 2.5, s.eventAge) * (1 - smooth(2.69, 3.59, s.eventAge))) * s.eventPower;
    const retained = (1 - smooth(0.22, 0.88, s.eventAge)) * (0.35 + 0.65 * s.storedLoad) * s.eventPower;
    s.pull = damp(s.pull, gate, 6.2, dt);
    s.recoil = damp(s.recoil, recoil, 6.6, dt);
    s.load = damp(s.load, Math.max(s.charge * 0.99, retained) + 0.16 * s.tremor, 3.85, dt);
    s.pressure = damp(s.pressure, waterPulse, 3.7, dt);
    s.surfPower = damp(s.surfPower, displaced + 0.11 * (c.drop_env ?? 0), 1.9, dt);
    const swell = (1.12 + s.energy * 0.68) * (0.4 + 0.6 * Math.sin(t * 0.88));
    const waterTarget = 4.76 + swell - 2.6 * s.charge + 20.8 * waterPulse
      + 0.52 * (c.bass ?? 0) + s.tremor * 1.8;
    s.height = damp(s.height, waterTarget, waterTarget >= s.height ? 3.0 : 1.88, dt);
    s.hue = damp(s.hue, c.hue ?? 0, 2.1, dt);
    s.palette.eyes.emissiveIntensity = 3.3 + 0.85 * s.charge + 1.32 * s.flash + 0.71 * (c.beat ?? 0);
    s.palette.heat.emissiveIntensity = 1.18 + 1.4 * s.charge + 0.9 * s.pull;
    s.palette.pilots.emissiveIntensity = 1.03 + 0.85 * (c.strobe ?? 0) + s.flash * 0.4;
    s.lamp.color.setHSL(0.51 + 0.17 * s.hue, 0.67, 0.72);
    s.lamp.intensity = 330 + 930 * s.pressure + 230 * (c.level ?? 0.5);
    s.key.intensity = 2.31 + 1.06 * (c.intensity ?? 0.5) + 0.11 * gate;
    s.ctx.post.bloom.strength = 0.21 + 0.075 * waterPulse + 0.034 * s.flash;
    moveRobot(t, s.load, s.pull, s.charge, s.recoil, s.robot);
    moveCamera(t, c.cam ?? 0, gate, s.recoil, s.camera, s.world);
    moveWater(t, s.height, s.pressure, s.surfPower, s.charge, s.pull, s.eventAge, s.eventPower,
      s.camera, s.tide, s.robot);
  },

  dispose() {
    if (!state) return;
    const textures = new Set();
    const materials = new Set();
    const geometries = new Set();
    state.scene.traverse((object) => {
      if (object.geometry) geometries.add(object.geometry);
      if (object.material) materials.add(object.material);
      if (object.isInstancedMesh) object.dispose();
    });
    for (const material of materials) {
      if (material.map) textures.add(material.map);
      material.dispose();
    }
    for (const geometry of geometries) geometry.dispose();
    for (const map of textures) map.dispose();
    state = undefined;
  },
};
