import * as THREE from 'three/webgpu';

const TAU = Math.PI * 2;
const Y = new THREE.Vector3(0, 1, 0);
const a = new THREE.Vector3();
const b = new THREE.Vector3();
const d = new THREE.Vector3();
const dummy = new THREE.Object3D();
let scene, camera, body, planet, clouds, inner, outer, head, ship, post, upperRig, worldClouds;
let metal, ivory, copper, black, light, warm, air;
let phase = 0, speed = 0.1, charge = 0, release = 0, reaction = 0, grip = 0, shockAge = 100, hipReaction = 0;
const arms = [];
const legs = [];
const waves = [];
const resources = new Set();

function keep(item) { resources.add(item); return item; }
function material(color, metalness = 0.5, roughness = 0.5) {
  return keep(new THREE.MeshStandardMaterial({ color, metalness, roughness }));
}
function mesh(parent, geometry, mat, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(keep(geometry), mat);
  m.position.set(x, y, z);
  parent.add(m);
  return m;
}
function box(parent, mat, x, y, z, w, h, depth) {
  return mesh(parent, new THREE.BoxGeometry(w, h, depth), mat, x, y, z);
}
function ball(parent, mat, x, y, z, r) {
  return mesh(parent, new THREE.SphereGeometry(r, 24, 16), mat, x, y, z);
}
function torus(parent, mat, radius, tube, z = 0) {
  return mesh(parent, new THREE.TorusGeometry(radius, tube, 10, 160), mat, 0, 0, z);
}
function rod(parent, mat, radius) {
  return mesh(parent, new THREE.CylinderGeometry(radius, radius, 1, 12), mat);
}
function link(m, x1, y1, z1, x2, y2, z2) {
  a.set(x1, y1, z1); b.set(x2, y2, z2);
  d.subVectors(b, a);
  m.position.copy(a).add(b).multiplyScalar(0.5);
  m.scale.y = d.length();
  m.quaternion.setFromUnitVectors(Y, d.normalize());
}
function plate(parent, mat, x, y, z, w, h, depth, cut = 0.3) {
  const shape = new THREE.Shape();
  shape.moveTo(-w / 2 + cut, -h / 2);
  shape.lineTo(w / 2 - cut, -h / 2);
  shape.lineTo(w / 2, -h / 2 + cut);
  shape.lineTo(w / 2, h / 2 - cut);
  shape.lineTo(w / 2 - cut, h / 2);
  shape.lineTo(-w / 2 + cut, h / 2);
  shape.lineTo(-w / 2, h / 2 - cut);
  shape.lineTo(-w / 2, -h / 2 + cut);
  shape.closePath();
  return mesh(parent, new THREE.ExtrudeGeometry(shape, {
    depth, bevelEnabled: true, bevelThickness: 0.1, bevelSize: 0.1,
    bevelSegments: 1, steps: 1,
  }), mat, x, y, z - depth / 2);
}
function circleParts(parent, mat, count, radius, width, height, depth, offset = 0) {
  const inst = new THREE.InstancedMesh(keep(new THREE.BoxGeometry(width, height, depth)), mat, count);
  for (let i = 0; i < count; i++) {
    const theta = i / count * TAU;
    dummy.position.set(Math.cos(theta) * radius, Math.sin(theta) * radius, offset);
    dummy.rotation.set(0, 0, theta);
    dummy.scale.set(1, 1, 1);
    dummy.updateMatrix();
    inst.setMatrixAt(i, dummy.matrix);
  }
  parent.add(inst);
  return inst;
}
function surfaceMap(cloud = false) {
  const width = 512, height = 256;
  const pixels = new Uint8Array(width * height * 4);
  for (let y = 0; y < height; y++) {
    const lat = y / height * Math.PI;
    for (let x = 0; x < width; x++) {
      const lon = x / width * TAU;
      const sx = Math.sin(lat) * Math.cos(lon), sy = Math.cos(lat), sz = Math.sin(lat) * Math.sin(lon);
      let n = Math.sin(sx * 9 + sz * 2) * Math.cos(sy * 8 - sz * 6);
      n += 0.5 * Math.sin(sx * 19 + sy * 12) * Math.cos(sz * 17 - sx * 8);
      n += 0.22 * Math.sin(sy * 39 + sz * 31) * Math.cos(sx * 37);
      n += 0.09 * Math.sin(sx * 91 + sz * 57) * Math.cos(sy * 79);
      const i = (y * width + x) * 4;
      if (cloud) {
        const swirl = Math.sin(lon * 11 + Math.sin(lat * 13) * 1.9) * Math.sin(lat * 17 + lon * 2);
        pixels[i] = 184; pixels[i + 1] = 233; pixels[i + 2] = 216;
        pixels[i + 3] = Math.max(0, Math.min(145, (n + swirl * 0.4 - 0.24) * 155));
      } else {
        const land = n > 0.19;
        const coast = n > 0.09 && n < 0.23;
        const polar = Math.abs(sy) > 0.93;
        const relief = Math.max(0, n) * 35;
        pixels[i] = polar ? 184 : land ? 105 + relief : coast ? 48 : 8;
        pixels[i + 1] = polar ? 220 : land ? 152 + relief : coast ? 164 : 81 + n * 8;
        pixels[i + 2] = polar ? 203 : land ? 125 + relief : coast ? 130 : 65 + n * 10;
        pixels[i + 3] = 255;
      }
    }
  }
  const tex = keep(new THREE.DataTexture(pixels, width, height, THREE.RGBAFormat));
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearFilter;
  tex.wrapS = THREE.RepeatWrapping;
  tex.needsUpdate = true;
  return tex;
}

export default {
  name: 'orbital_machine',
  async init(ctx) {
    phase = 0; speed = 0.1; charge = 0; release = 0; reaction = 0; grip = 0; shockAge = 100; hipReaction = 0;
    arms.length = 0; legs.length = 0; waves.length = 0;
    post = ctx.post;
    post.exposure = 1.1;
    post.bloom.strength = 0.34;
    post.bloom.radius = 0.45;
    post.bloom.threshold = 1.1;
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x090b16);
    scene.fog = new THREE.FogExp2(0x171428, 0.0018);
    camera = new THREE.PerspectiveCamera(43, ctx.width / ctx.height, 0.1, 1400);
    camera.position.set(36, 15, 76);
    camera.lookAt(0, 0, 0);
    scene.add(new THREE.HemisphereLight(0xb4e6d7, 0x23152f, 2.1));
    const sun = new THREE.DirectionalLight(0xe9fff5, 4.7);
    sun.position.set(-30, 40, 35); scene.add(sun);
    const rim = new THREE.DirectionalLight(0xeb5fc2, 5.0);
    rim.position.set(25, 8, -35); scene.add(rim);
    const fill = new THREE.DirectionalLight(0xadcfe0, 0.9);
    fill.position.set(0, -30, 45); scene.add(fill);
    metal = material(0x25333c, 0.82, 0.39);
    copper = material(0xad286b, 0.58, 0.4);
    ivory = material(0xbec9c8, 0.35, 0.43);
    black = material(0x081a24, 0.6, 0.45);
    light = material(0x92ffd5, 0.2, 0.32);
    light.emissive.set(0x4bffc4); light.emissiveIntensity = 2.6;
    warm = material(0xff83c9, 0.2, 0.4);
    warm.emissive.set(0xff308e); warm.emissiveIntensity = 2;
    air = keep(new THREE.MeshBasicMaterial({ color: 0x54dfb4, transparent: true, opacity: 0.12, side: THREE.BackSide, depthWrite: false }));
    body = new THREE.Group(); scene.add(body);
    body.rotation.z = 0;
    planet = new THREE.Group(); body.add(planet);
    const earthMat = material(0xffffff, 0.08, 0.82);
    earthMat.map = surfaceMap();
    earthMat.bumpMap = earthMat.map; earthMat.bumpScale = 0.14;
    mesh(planet, new THREE.SphereGeometry(8.7, 96, 64), earthMat);
    mesh(planet, new THREE.SphereGeometry(8.94, 64, 40), air);
    const cloudMat = keep(new THREE.MeshStandardMaterial({ map: surfaceMap(true), transparent: true, opacity: 0.8, roughness: 1, depthWrite: false }));
    clouds = mesh(planet, new THREE.SphereGeometry(8.83, 64, 40), cloudMat);
    planet.rotation.z = 0.28;

    const cage = new THREE.Group(); body.add(cage);
    cage.rotation.x = -0.22;
    inner = new THREE.Group(); cage.add(inner);
    outer = new THREE.Group(); cage.add(outer);
    torus(inner, copper, 11.9, 0.34, 0.7);
    torus(inner, metal, 11.9, 0.34, -0.7);
    torus(inner, light, 11.5, 0.055, 0.82);
    circleParts(inner, ivory, 72, 11.9, 0.85, 0.55, 1.2);
    circleParts(inner, black, 144, 12.55, 0.38, 0.15, 0.9);
    circleParts(inner, warm, 18, 12.05, 0.15, 0.25, 1.28);
    const sector = mesh(inner, new THREE.TorusGeometry(12.6, 0.85, 8, 64, Math.PI - 0.4), copper, 0, 0, 0.2);
    sector.rotation.z = 0.2;
    const sectorEdge = mesh(inner, new THREE.TorusGeometry(13.25, 0.14, 8, 64, Math.PI - 0.4), warm, 0, 0, 0.9);
    sectorEdge.rotation.z = 0.2;
    for (let i = 0; i < 13; i++) {
      const angle = 0.2 + i / 12 * (Math.PI - 0.4);
      const weight = plate(inner, i % 3 === 0 ? ivory : copper,
        Math.cos(angle) * 12.6, Math.sin(angle) * 12.6, 0.7, 1.6, 1.6, 2.1, 0.25);
      weight.rotation.z = angle;
    }
    torus(outer, metal, 14.1, 0.38, -1);
    torus(outer, copper, 14.1, 0.22, 0.5);
    circleParts(outer, copper, 96, 14.1, 0.46, 0.24, 1.55, -0.25);
    circleParts(outer, light, 24, 14.14, 0.12, 0.2, 1.58, -0.25);
    for (let i = 0; i < 6; i++) {
      const theta = i / 6 * TAU;
      const strut = rod(inner, copper, 0.18);
      link(strut, Math.cos(theta) * 9.5, Math.sin(theta) * 9.5, -2,
        Math.cos(theta) * 11.9, Math.sin(theta) * 11.9, -0.6);
      const saddle = plate(inner, metal, Math.cos(theta) * 9.45, Math.sin(theta) * 9.45, -2, 1.2, 2.4, 1, 0.2);
      saddle.rotation.z = theta;
    }

    const shoulder = rod(body, metal, 0.7);
    link(shoulder, -10.2, 13.3, -1, 10.2, 13.3, -1);
    const shoulder2 = rod(body, copper, 0.25);
    link(shoulder2, -9.6, 15, -0.2, 9.6, 15, -0.2);
    for (const side of [-1, 1]) {
      const support = rod(body, copper, 0.3);
      link(support, side * 1.8, 16.1, -1, side * 10, 13.2, -1);
      plate(body, ivory, side * 8.7, 14.1, 0, 5.5, 2.6, 3.4, 0.55);
      ball(body, black, side * 11.1, 12.8, 0, 1.6);
      const shoulderRing = torus(body, copper, 1.5, 0.22, 0.8);
      shoulderRing.position.set(side * 11.1, 12.8, 0.8);
      const arm = {
        side,
        upper: rod(body, copper, 0.7),
        upperRail: rod(body, ivory, 0.27),
        fore: rod(body, metal, 0.62),
        piston: rod(body, ivory, 0.25),
        elbow: ball(body, metal, 0, 0, 0, 1.3),
        hand: new THREE.Group(),
        gear: new THREE.Group(),
        fingers: [],
      };
      body.add(arm.hand, arm.gear);
      arm.gear.position.set(side * 12.8, 3.0, 1.5);
      torus(arm.gear, copper, 1.85, 0.28);
      circleParts(arm.gear, ivory, 24, 1.9, 0.4, 0.24, 0.8);
      const crank = rod(arm.gear, metal, 0.27);
      link(crank, 0, 0, 0.5, 1.5, 0, 0.5);
      ball(arm.gear, warm, 1.5, 0, 0.7, 0.28);
      plate(arm.hand, ivory, 0, 0, 0, 1.75, 1.7, 1.7, 0.25);
      for (let i = 0; i < 3; i++) {
        arm.fingers.push(box(arm.hand, copper, -0.7 + i * 0.7, -0.8, 0.6, 0.4, 1.4, 0.5));
        box(arm.hand, black, -0.7 + i * 0.7, -1.3, 0.3, 0.4, 0.5, 1.1);
      }
      arms.push(arm);
      const spine = rod(body, metal, 0.42);
      link(spine, side * 3, -10.3, -3, side * 4.5, -13.5, -1.8);
      const leg = new THREE.Group(); body.add(leg);
      leg.position.set(side * 4.5, -13.1, -1.8);
      ball(leg, copper, 0, 0, 0, 1.45);
      const thigh = rod(leg, metal, 0.76);
      link(thigh, 0, 0, 0, side * 1.6, -6, 1);
      plate(leg, ivory, side * 0.9, -3.1, 0.8, 2.7, 4.7, 1.4, 0.55).rotation.z = side * 0.2;
      ball(leg, copper, side * 1.6, -6, 1, 1.05);
      const shin = rod(leg, copper, 0.65);
      link(shin, side * 1.6, -6, 1, side * 3.3, -10.2, 2.3);
      const calf = rod(leg, ivory, 0.24);
      link(calf, side * 2.4, -6, 0.3, side * 4, -10, 1.9);
      plate(leg, metal, side * 3.4, -10.3, 3.3, 3.4, 1.4, 5.5, 0.5);
      box(leg, warm, side * 3.4, -10.2, 6.1, 1.8, 0.18, 0.05);
      legs.push(leg);
    }
    plate(body, ivory, 0, -12.2, -0.4, 7.8, 2.9, 3, 0.5);
    for (let i = 0; i < 7; i++) box(body, black, -2.4 + i * 0.8, -12.3, 1.18, 0.3, 1.7, 0.13);
    const neck = rod(body, copper, 0.8);
    link(neck, 0, 14.2, -1, 0, 17.5, -1);
    head = new THREE.Group(); head.position.set(0, 20, -0.2); body.add(head);
    plate(head, metal, 0, 0, -0.3, 5.8, 6, 4.4, 1.0);
    plate(head, ivory, 0, 0.6, 1.7, 5.5, 4.9, 1.1, 0.9);
    plate(head, black, 0, 0.5, 2.34, 4.5, 1.15, 0.2, 0.35);
    for (const side of [-1, 1]) {
      box(head, light, side * 1.1, 0.6, 2.48, 1.15, 0.3, 0.13);
      plate(head, copper, side * 2.7, 0, 0, 0.6, 3.2, 3.5, 0.2);
      const ear = torus(head, metal, 0.8, 0.25);
      ear.rotation.y = Math.PI / 2; ear.position.set(side * 3.05, 0.5, 0);
    }
    plate(head, copper, 0, -2, 1.4, 2.7, 1, 1.8, 0.3);
    for (let i = 0; i < 5; i++) box(head, black, -0.8 + i * 0.4, -1.8, 2.37, 0.16, 0.5, 0.12);
    const antenna = rod(head, metal, 0.1);
    link(antenna, -2.1, 2.8, -0.7, -2.1, 5, -0.7);
    ball(head, warm, -2.1, 5.0, -0.7, 0.18);

    const towers = new THREE.InstancedMesh(keep(new THREE.BoxGeometry(1, 1, 1)), ivory, 180);
    for (let i = 0; i < 180; i++) {
      const theta = (i / 180) * TAU;
      const y = 0.78 + ctx.random() * 0.14;
      const h = 0.08 + ctx.random() * 0.32;
      d.set(Math.cos(theta) * Math.sqrt(1 - y * y), y, Math.sin(theta) * Math.sqrt(1 - y * y));
      dummy.position.copy(d).multiplyScalar(8.7 + h * 0.5);
      dummy.quaternion.setFromUnitVectors(Y, d);
      dummy.scale.set(0.04 + ctx.random() * 0.04, h, 0.05 + ctx.random() * 0.05);
      dummy.updateMatrix(); towers.setMatrixAt(i, dummy.matrix);
    }
    planet.add(towers);
    const dock = new THREE.Group(); dock.position.set(-10.6, -11.8, 8); body.add(dock);
    box(dock, ivory, 0, 0, 0, 5, 0.16, 0.7);
    for (let i = 0; i < 11; i++) {
      box(dock, warm, -2.3 + i * 0.46, 0.13, 0.38, 0.06, 0.09, 0.06);
    }
    box(dock, copper, -1.5, 0.8, 0, 0.12, 1.6, 0.13);
    box(dock, copper, -0.8, 1.55, 0, 1.5, 0.1, 0.1);
    const cable = rod(dock, metal, 0.015);
    link(cable, -0.1, 1.5, 0, -0.1, 0.5, 0);
    ship = new THREE.Group(); scene.add(ship);
    plate(ship, ivory, 0, 0, 0, 0.55, 0.35, 2.4, 0.1);
    box(ship, black, 0, 0.2, 0.5, 0.35, 0.16, 0.5);
    box(ship, copper, 0, -0.02, -0.35, 2.1, 0.1, 0.45);
    for (const side of [-1, 1]) {
      box(ship, metal, side * 0.8, 0, -0.4, 0.25, 0.25, 0.85);
      ball(ship, light, side * 0.8, 0, -0.87, 0.12);
    }
    ship.position.set(-18, -12, 24); ship.rotation.set(0.05, 0.8, -0.2);
    const world = new THREE.Group(); world.position.set(0, -91, -51); scene.add(world);
    const worldMat = material(0xffffff, 0.08, 0.87);
    worldMat.map = earthMat.map;
    worldMat.bumpMap = earthMat.map; worldMat.bumpScale = 0.32;
    mesh(world, new THREE.SphereGeometry(70, 128, 80), worldMat).rotation.z = -0.5;
    const worldAir = keep(new THREE.MeshBasicMaterial({ color: 0x54dbbb, transparent: true, opacity: 0.22, side: THREE.BackSide, depthWrite: false }));
    mesh(world, new THREE.SphereGeometry(70.75, 96, 64), worldAir);
    const worldCloudMat = cloudMat.clone(); keep(worldCloudMat); worldCloudMat.opacity = 0.9;
    worldClouds = mesh(world, new THREE.SphereGeometry(70.4, 96, 64), worldCloudMat);
    worldClouds.rotation.z = -0.5;
    const rail = new THREE.Group(); rail.position.set(0, -25.4, -51); rail.rotation.x = Math.PI / 2; scene.add(rail);
    torus(rail, metal, 55.7, 0.65);
    torus(rail, copper, 54.2, 0.3);
    torus(rail, light, 55.8, 0.075, -0.67);
    circleParts(rail, ivory, 200, 55.1, 2.8, 0.25, 0.4);
    circleParts(rail, warm, 100, 55.8, 0.16, 0.12, 0.7);
    for (let i = 0; i < 15; i++) {
      const theta = (i - 7) * 0.075;
      const x = Math.sin(theta) * 55.7;
      const z = -51 + Math.cos(theta) * 55.7;
      const bridge = rod(scene, metal, 0.23);
      link(bridge, x, -25.5, z, x * 0.74, -47, z - 14);
      const brace = rod(scene, copper, 0.12);
      link(brace, x, -25.5, z, x * 0.74 + 4, -47, z - 14);
      const tower = new THREE.Group(); tower.position.set(x, -25, z - 0.8); scene.add(tower);
      box(tower, metal, 0, 1.0, 0, 0.14, 2, 0.14);
      box(tower, ivory, 0, 2, 0, 1.3, 0.12, 0.12);
      box(tower, warm, 0, 2.15, 0, 0.08, 0.15, 0.08);
    }
    for (const side of [-1, 1]) {
      const base = plate(scene, copper, side * 7.9, -24.9, 3.5, 4.4, 0.7, 6.3, 0.4);
      for (let j = 0; j < 5; j++) box(base, black, -1.6 + j * 0.8, 0.1, 3.2, 0.32, 0.6, 0.2);
    }
    for (let i = 0; i < 3; i++) {
      const waveMat = keep(new THREE.MeshBasicMaterial({ color: i === 0 ? 0xb4ffe4 : 0x4fae99, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }));
      const wave = mesh(scene, new THREE.TorusGeometry(1, 0.016 + i * 0.005, 8, 160), waveMat);
      wave.rotation.x = Math.PI / 2;
      waves.push(wave);
    }
    upperRig = new THREE.Group();
    for (const child of [...body.children]) {
      if (!legs.includes(child) && child.position.y > -10) upperRig.add(child);
    }
    body.add(upperRig);
    const starPositions = new Float32Array(900 * 3);
    for (let i = 0; i < 900; i++) {
      starPositions[i * 3] = (ctx.random() - 0.5) * 1000;
      starPositions[i * 3 + 1] = (ctx.random() - 0.5) * 700;
      starPositions[i * 3 + 2] = -100 - ctx.random() * 600;
    }
    const starGeometry = keep(new THREE.BufferGeometry());
    starGeometry.setAttribute('position', new THREE.BufferAttribute(starPositions, 3));
    scene.add(new THREE.Points(starGeometry, keep(new THREE.PointsMaterial({ color: 0x9ebac5, size: 0.22, transparent: true, opacity: 0.65, sizeAttenuation: true }))));
    this.update({ t: 0, dt: 0, c: {}, hits: {}, peak: {} });
    return { scene, camera };
  },
  update(f) {
    const dt = f.dt;
    const build = f.c.build || 0;
    const bass = f.c.bass || 0;
    const intensity = f.c.intensity ?? 0.5;
    const breakdown = f.c.breakdown || 0;
    charge += (build - charge) * Math.min(1, dt * 2.8);
    if (f.hits.drop) {
      release = Math.max(release, 0.65 + charge * 0.7 + (f.peak.drop || 0) * 0.25);
      speed += 2.4 + charge * 2.9;
      reaction += 0.22 + charge * 0.15;
      shockAge = 0;
    }
    if (f.hits.hit || f.hits.shock) {
      speed += 0.16 * (f.peak.hit || f.peak.shock || 0.5);
      reaction += 0.035;
    }
    release *= Math.exp(-dt * 0.65);
    shockAge += dt;
    hipReaction += (reaction - hipReaction) * Math.min(1, dt * 3.5);
    const cruise = (0.09 + bass * 0.12 + intensity * 0.07) * (1 - breakdown * 0.6);
    speed += (cruise * (1 - charge * 0.7) - speed) * Math.min(1, dt * 0.7);
    phase += speed * dt;
    reaction *= Math.exp(-dt * 1.45);
    inner.rotation.z = phase - charge * 1.4;
    outer.rotation.z = -phase * 0.55;
    planet.rotation.y = phase * 0.24;
    clouds.rotation.y = f.t * 0.012;
    const torsoAngle = -reaction + Math.sin(f.t * 0.18) * 0.01;
    upperRig.rotation.z = torsoAngle;
    upperRig.position.set(-12 * Math.sin(torsoAngle), -12 + 12 * Math.cos(torsoAngle) - hipReaction * 2, 0);
    head.rotation.y = -0.06 + Math.sin(f.t * 0.13) * 0.07;
    head.rotation.x = charge * 0.12 - release * 0.035;
    grip += (-charge * 1.4 - grip) * Math.min(1, dt * (release > 0.3 ? 0.75 : 4));
    for (let i = 0; i < arms.length; i++) {
      const arm = arms[i], side = arm.side;
      const crank = (side < 0 ? Math.PI - 0.2 : 0.2) + grip;
      arm.gear.rotation.z = crank;
      const hx = Math.cos(crank) * 12.6;
      const hy = Math.sin(crank) * 12.6;
      const hz = 2.8 + release * 2.7;
      const ex = side * (17.2 - charge * 0.9);
      const ey = 8.5 + (hy - 3) * 0.45;
      const ez = 3.5 + charge * 1.2 + release * 1.5;
      arm.gear.position.set(hx, hy, 1.4);
      arm.gear.scale.setScalar(0.55);
      link(arm.upper, side * 11.1, 12.8, 0, ex, ey, ez);
      link(arm.upperRail, side * 10.6, 12.3, 0.8, ex - side * 0.6, ey, ez + 0.4);
      link(arm.fore, ex, ey, ez, hx, hy, hz);
      link(arm.piston, ex + side * 0.5, ey - 0.4, ez + 0.2, hx + side * 0.45, hy, hz + 0.7);
      arm.elbow.position.set(ex, ey, ez);
      arm.hand.position.set(hx, hy, hz);
      arm.hand.rotation.z = crank - Math.PI / 2;
      for (let j = 0; j < arm.fingers.length; j++) arm.fingers[j].rotation.x = -Math.min(1.5, release) * 0.9;
      legs[i].rotation.z = 0;
    }
    light.emissiveIntensity = 1.8 + charge * 2 + release * 2.2 + bass * 0.5;
    warm.emissiveIntensity = 1.5 + charge * 2.5;
    light.color.setHSL(0.43 + (f.c.hue || 0) * 0.12, 0.7, 0.65);
    ship.position.x = -15 + Math.sin(f.t * 0.13) * 19;
    ship.position.y = -6 + Math.cos(f.t * 0.12) * 4;
    ship.position.z = 20 + Math.sin(f.t * 0.09) * 5;
    ship.rotation.y = Math.PI * 0.5;
    ship.scale.setScalar(0.7);
    worldClouds.rotation.y = f.t * 0.003;
    for (let i = 0; i < waves.length; i++) {
      const travel = Math.max(0, shockAge - 0.55 - i * 0.34);
      const radius = Math.min(69, 21 + travel * 10);
      const wave = waves[i];
      wave.position.set(0, -91 + Math.sqrt(70.8 * 70.8 - radius * radius), -51);
      wave.scale.set(radius, radius, 2.4);
      wave.material.opacity = shockAge > 0.55 + i * 0.34 && travel < 4.8 ? (1 - travel / 4.8) * 0.65 : 0;
    }
    post.exposure = 0.94 + (f.c.level ?? 0.5) * 0.3 + (f.c.strobe || 0) * (f.c.beat || 0) * 0.15;
    const energy = f.c.energy ?? 0.3;
    if ((f.c.cam || 0) % 2 === 1) {
      camera.position.set(-25 + Math.sin(f.t * 0.09) * 5, -25.5 + Math.sin(f.t * 0.08), 29);
      camera.fov = 75;
      camera.lookAt(0, 0.5, -1);
    } else {
      camera.position.set(29 + Math.sin(f.t * 0.075) * 2, 15 + Math.cos(f.t * 0.08), 87 - energy * 3);
      camera.fov = 44 - energy;
      camera.lookAt(0, -3, -2);
    }
    camera.updateProjectionMatrix();
  },
  dispose() {
    for (const item of resources) item.dispose();
    resources.clear(); arms.length = 0; legs.length = 0; waves.length = 0;
    scene.clear();
  },
};
