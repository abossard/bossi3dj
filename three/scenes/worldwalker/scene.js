import * as T from "three/webgpu";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const { sin, cos, PI, sqrt, exp, pow, min, max } = Math;
const TAU = PI * 2;
const radius = 29;
const speed = TAU * radius / 144;
const sides = [-1, 1];
const iron = 0x182835, blued = 0x455365, brass = 0xe89342, enamel = 0xede3ca;
const copper = 0xac4b28, black = 0x080e19, gold = 0xffc263;
const azure = 0x5ffbff, fire = 0xff9432;
const clamp = x => min(1, max(0, x));
const smooth = x => (x = clamp(x), x * x * (3 - 2 * x));

function attach(parent, item, x = 0, y = 0, z = 0) {
  parent.add(item);
  item.position.set(x, y, z);
  return item;
}

function texture(width, height, pixel) {
  const data = new Uint8Array(width * height * 4);
  const rgba = [0, 0, 0, 255];
  for (let y = 0, i = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      pixel((x + 0.5) / width, (y + 0.5) / height, rgba);
      for (let c = 0; c < 4; c++) data[i++] = min(255, max(0, rgba[c]));
    }
  }
  const map = new T.DataTexture(data, width, height);
  map.colorSpace = T.SRGBColorSpace;
  map.magFilter = T.LinearFilter;
  map.minFilter = T.LinearMipmapLinearFilter;
  map.generateMipmaps = true;
  map.needsUpdate = true;
  return map;
}

function atmosphere(random) {
  const table = Float32Array.from({ length: 65536 }, random);
  function noise(u, v, frequency) {
    const x = u * frequency, y = v * frequency;
    const a = Math.floor(x), b = Math.floor(y);
    const s = smooth(x - a), t = smooth(y - b);
    const i = a & (frequency - 1), j = (a + 1) & (frequency - 1);
    const k = (b & 255) * 256, l = ((b + 1) & 255) * 256;
    return (table[k+i] * (1-s) + table[k+j] * s) * (1-t) +
           (table[l+i] * (1-s) + table[l+j] * s) * t;
  }
  function fbm(u, v, frequency) {
    let sum = 0, weight = 0.49;
    for (let i = frequency; i <= 256; i *= 2) {
      sum += weight * noise(u, v, i);
      weight *= 0.53;
    }
    return sum;
  }
  const sky = texture(1536, 864, (u, v, c) => {
    const drift = noise(u, v, 4);
    const ridge = v - 0.14 - 0.47 * u - 0.24 * (drift - 0.5);
    const veil = exp(-13 * ridge * ridge) * fbm(u, v * 1.4 + drift * 0.4, 8);
    const dust = 0.5 + 0.95 * veil + random() * 0.03;
    const blue = exp(-3.9 * max(0, v - 0.065)) * dust;
    const dawn = exp(-7 * (v - 0.12) ** 2 - 18 * (u - 0.84) ** 2);
    const star = random() < 0.0016 ? 170 * random() : 0;
    c[0] = 4 + blue * 38 + 210 * dawn + 36 * veil + star;
    c[1] = 10 + blue * 182 + 58 * dawn + 42 * veil + star;
    c[2] = 22 + blue * 255 + 24 * dawn + 65 * veil + star;
  });
  const ground = texture(1024, 1024, (u, v, c) => {
    const w = fbm(u + 0.12, v, 4);
    const a = fbm(u - 0.15 * w, v + w * 0.34, 8);
    const b = fbm(u + a * 0.32, v * 1.55 + w * 0.55, 8);
    const coast = smooth((w + 0.34 * a - 0.7) * 65);
    const shore = exp(-1300 * (w + 0.34 * a - 0.697) ** 2);
    const light = coast * (a > 0.52 && random() < 0.14 ? 700 * (a - 0.52) : 0);
    const cloud = smooth((b + 0.2 * a - 0.585) * 6) * (0.55 + 0.65 * a);
    const polar = 0.7 + 0.55 * v;
    c[0] = 6 + w * 15 + 48 * coast * a + 170 * cloud * polar + light;
    c[1] = 35 + 68 * (1 - coast) * a + 62 * shore + 165 * cloud * polar + 0.54 * light;
    c[2] = 64 + 98 * (1 - coast) * a + 47 * shore + 133 * cloud * polar + 0.21 * light;
  });
  ground.wrapS = T.RepeatWrapping;
  ground.repeat.set(12, PI / 0.82);
  ground.offset.y = (0.11 - PI * 0.5) / 0.82;
  const mist = texture(256, 256, (u, v, c) => {
    const a = fbm(u, v + noise(u, v, 4) * 0.15, 4);
    const d = 1 - 4 * ((u - 0.5) ** 2 + (v - 0.5) ** 2);
    c[0] = 170 + a * 113;
    c[1] = 204 + a * 75;
    c[2] = 255;
    c[3] = 254 * smooth(d) * smooth(4 * (a - 0.32) + d - 0.68);
  });
  const glow = texture(128, 128, (u, v, c) => {
    const d = (u - 0.5) ** 2 + (v - 0.5) ** 2;
    c[0] = c[1] = c[2] = 255;
    c[3] = 255 * (0.32 * exp(-16 * d) + 0.68 * exp(-100 * d));
  });
  return { sky, ground, mist, glow };
}

function rigid(parent, metal, light) {
  const body = attach(parent, new T.Group());
  const batches = [[], []];
  function part(geo, tint, x, y, z, angle = 0, lit = false) {
    const g = geo.index ? geo.toNonIndexed() : geo;
    g.rotateZ(angle).translate(x, y, z);
    const color = new T.Color(tint);
    const colors = new Float32Array(g.attributes.position.count * 3);
    for (let n = 0; n < colors.length; n += 3) color.toArray(colors, n);
    g.setAttribute("color", new T.BufferAttribute(colors, 3));
    batches[Number(lit)].push(g);
  }
  function plate(tint, z, thickness, bevel, points) {
    const shape = new T.Shape();
    shape.moveTo(points[0], points[1]);
    for (let i = 2; i < points.length; i += 2) shape.lineTo(points[i], points[i + 1]);
    const g = new T.ExtrudeGeometry(shape, { depth: thickness, bevelEnabled: bevel > 0,
      bevelThickness: bevel, bevelSize: bevel, bevelSegments: 2 });
    part(g, tint, 0, 0, z - thickness * 0.5);
  }
  function rail(tint, x, y, z, w, h, d, angle = 0, lit = false) {
    part(new T.BoxGeometry(w, h, d), tint, x, y, z, angle, lit);
  }
  function disc(tint, x, y, z, r, depth) {
    part(new T.CylinderGeometry(r, r, depth, 36).rotateX(PI * 0.5), tint, x, y, z);
  }
  function rim(tint, x, y, z, r, thickness, lit = false, start = 0, sweep = TAU) {
    part(new T.TorusGeometry(r, thickness, 7, Math.ceil(16 * sweep), sweep),
      tint, x, y, z, start, lit);
  }
  function joint(x, y, z, r, s) {
    disc(black, x, y, z, r, 0.33);
    disc(blued, x, y, z + s * 0.16, r * 0.84, 0.12);
    rim(brass, x, y, z + s * 0.23, r * 0.69, 0.04);
    disc(iron, x, y, z + s * 0.23, r * 0.51, 0.11);
    rim(fire, x, y, z + s * 0.285, r * 0.34, 0.022, true);
    for (let i = 0; i < 8; i++) {
      const a = i * PI / 4;
      rail(gold, x + r * 0.58 * cos(a), y + r * 0.58 * sin(a), z + s * 0.229,
        r * 0.125, 0.05, 0.04, a);
    }
  }
  function cable(tint, z, r, path) {
    const arc = new T.CatmullRomCurve3(path.map(([x, y]) => new T.Vector3(x, y, z)));
    part(new T.TubeGeometry(arc, 20, r, 6), tint, 0, 0, 0);
  }
  function finish() {
    for (let i = 0; i < 2; i++) {
      if (!batches[i].length) continue;
      attach(body, new T.Mesh(mergeGeometries(batches[i]), i ? light : metal));
    }
    return body;
  }
  return { plate, rail, disc, rim, joint, cable, finish };
}

function carriage(parent, metal, light) {
  const b = rigid(parent, metal, light);
  b.plate(iron, 0, 1.8, 0.14, [-2.5,0.94, -1.7,1.37, 0.95,1.19, 1.45,0.54, 0.54,-0.36, -1.04,-0.42]);
  b.plate(blued, 0, 1.14, 0.1, [0.48,0.5, 1.53,1.83, 2.1,3.3, 2.68,3.2, 2.5,1.6, 1.29,0.2]);
  for (const s of sides) {
    b.plate(enamel, s * 1.02, 0.24, 0.085, [-3.17,1.36, -1.57,1.61, 0.61,1.44, 1.33,0.85, -0.7,0.68, -1.97,0.36]);
    b.plate(copper, s * 1.19, 0.09, 0.035, [-2.75,1.3, -2.32,1.36, -1.36,0.61, -1.71,0.5]);
    b.plate(brass, s * 0.64, 0.17, 0.055, [0.86,0.54, 1.62,1.82, 2.04,2.8, 2.24,2.08, 1.84,1.02]);
    b.cable(black, s * 0.53, 0.125, [[-1.7,0.1],[-1.75,-0.48],[0.33,-0.65],[2.1,0.32],[2.59,2.94]]);
    b.cable(brass, s * 0.58, 0.042, [[0.33,-0.46],[1.87,0.31],[2.43,1.3],[2.58,2.98]]);
    for (let i = 0; i < 6; i++) {
      b.rail(iron, -1.5 + i * 0.155, 1.11, s * 1.24, 0.085, 0.45, 0.048, 0.48);
      b.rail(iron, 2.57 + 0.049 * i, 1.67 + i * 0.24, s * 0.18, 0.45, 0.15, 0.44, 0.22);
    }
    b.rail(azure, 0.19, 1.06, s * 1.235, 1.18, 0.06, 0.04, 0.06, true);
    b.joint(2.35, 2.95, s * 0.55, 0.46, s);
  }
  return b.finish();
}

function head(parent, metal, light) {
  const b = rigid(parent, metal, light);
  b.plate(black, 0, 1.25, 0.12, [-0.59,0.48, 0.86,0.68, 1.88,0.17, 2.25,-0.22, 1.14,-0.36, 0.05,-0.49]);
  b.plate(enamel, 0, 1.37, 0.09, [-0.9,0.83, 0.59,1.02, 1.1,0.94, 2.54,-0.13, 1.3,0.2, 0.09,0.27]);
  b.plate(brass, 0, 0.87, 0.064, [0.78,-0.41, 1.99,-0.13, 2.38,-0.27, 2.15,-0.68, 1.89,-0.48, 1.18,-0.64]);
  for (const s of sides) {
    b.plate(copper, s * 0.67, 0.15, 0.051, [-0.92,1.56, 0.78,0.94, 0.14,0.66, -0.52,0.94]);
    b.plate(enamel, s * 0.67, 0.18, 0.04, [-0.75,0.3, 0.08,0.2, 0.58,-0.42, 0.04,-0.68]);
    b.joint(-0.1, -0.02, s * 0.83, 0.39, s);
    b.rail(azure, 1.07, -0.002, s * 0.776, 1.05, 0.118, 0.05, -0.11, true);
    b.rail(black, 0.95, 0.56, s * 0.787, 0.75, 0.064, 0.04, -0.12);
    for (let i = 0; i < 4; i++) b.rail(gold, 0.55 + 0.12*i, -0.27, s * 0.765,
      0.05, 0.125, 0.04, 0.56);
  }
  return b.finish();
}

function tail(parent, metal, light, i) {
  const b = rigid(parent, metal, light);
  const length = 5.28 - i * 0.68;
  b.plate(iron, 0, 0.31, 0.045, [0,0.08, -0.78,0.33, -length,0, -length+1.7,-0.36, -0.35,-0.34]);
  b.plate(i === 0 ? enamel : brass, 0.19, 0.12, 0.034, [-0.43,0.17, -1.27,0.24,
    -length+0.33,0, -length+2.4,-0.15, -0.89,-0.19]);
  b.rail(fire, -length * 0.5, -0.292, 0.2, length * 0.49, 0.047, 0.04, 0, true);
  return b.finish();
}

function wheel(parent, metal, light) {
  const b = rigid(parent, metal, light);
  for (const s of sides) {
    const z = 0.49 * s;
    b.rim(iron, 0, 0, z, 2.88, 0.15, false, 0.29, TAU - 0.61);
    b.rim(gold, 0, 0, z, 3.1, 0.058, false, 0.29, TAU - 0.61);
    b.rim(fire, 0, 0, z, 2.62, 0.039, true);
    b.rim(copper, 0, 0, z, 2.48, 0.041);
    b.rim(gold, 0, 0, z, 1.56, 0.046);
    for (let i = 0; i < 13; i++) {
      const a = 0.42 + i * (TAU - 0.84) / 12;
      b.rim(i % 3 === 1 ? brass : enamel, 0, 0, z + s * 0.09, 2.92, 0.185, false, a - 0.16, 0.32);
      b.rail(iron, 2.89 * cos(a), 2.89 * sin(a), z + s * 0.28, 0.37, 0.09, 0.043, a);
      b.rail(fire, 2.89 * cos(a), 2.89 * sin(a), z + s * 0.31, 0.28, 0.04, 0.04, a, true);
    }
  }
  for (let i = 0; i < 80; i++) {
    const a = i * TAU / 80;
    b.rail(i % 4 ? brass : iron, 2.41 * cos(a), 2.41 * sin(a), 0, i % 4 ? 0.17 : 0.41, 0.055, 0.91, a);
    if (!(i % 10)) b.rail(brass, 1.95 * cos(a), 1.95 * sin(a), 0, 0.88, 0.077, 0.23, a);
  }
  return b.finish();
}

function shutter(halo, metal, light) {
  const iris = attach(halo, new T.Group());
  const blade = rigid(iris, metal, light);
  blade.plate(iron, 0, 0.05, 0.012, [-2.3,0, -0.55,-0.54, 0,-0.48, 0.06,0.29, -0.48,0.52]);
  blade.plate(copper, 0.044, 0.024, 0.012, [-1.96,0.025, -0.5,-0.4, -0.14,-0.32, -0.58,-0.18]);
  blade.rail(fire, -1.26, 0.207, 0.05, 1.78, 0.038, 0.02, 0.27, true);
  blade.disc(brass, 0, 0, 0.055, 0.173, 0.08);
  const original = blade.finish();
  for (let i = 0; i < 12; i++) {
    const a = i * TAU / 12;
    attach(iris, i ? original.clone() : original, 2.38 * cos(a), 2.38 * sin(a), 1 + 0.009 * i);
  }
  return iris;
}

function leg(scene, metal, light, s, maps) {
  const top = rigid(scene, metal, light);
  top.plate(iron, 0, 0.63, 0.12, [-0.53,0, 0.59,0, 0.48,-1.38, 0.18,-2.71, -0.36,-2.69, -0.67,-1.22]);
  top.plate(enamel, 0.36*s, 0.2, 0.07, [-0.67,-0.15, 0.48,-0.45, 0.32,-1.38, -0.34,-2.1, -0.74,-1.24]);
  top.rail(brass, 0.46, -1.42, 0.34*s, 0.14, 1.81, 0.16, -0.21);
  top.rail(copper, 0.51, -1.14, 0.34*s, 0.26, 0.82, 0.29, -0.21);
  top.rail(azure, -0.41, -1.19, 0.54*s, 0.055, 0.86, 0.05, 0.16, true);
  top.joint(0, 0, 0.55 * s, 0.79, s);
  const lower = rigid(scene, metal, light);
  lower.plate(iron, 0, 0.55, 0.075, [-0.36,0, 0.31,0.15, 0.27,-1.4, 0.15,-2.91, -0.19,-2.96, -0.49,-0.58]);
  lower.plate(enamel, s*0.26, 0.18, 0.061, [-0.49,-0.22, 0.09,-0.26, 0.21,-0.95, -0.29,-2.61, -0.51,-1.09]);
  lower.rail(brass, 0.37, -1.41, 0.18*s, 0.13, 2.29, 0.15, -0.1);
  lower.rail(copper, 0.42, -1.08, 0.18*s, 0.255, 0.83, 0.26, -0.1);
  lower.rail(iron, -0.14, -1.35, 0.42*s, 0.117, 1.04, 0.061, -0.1);
  lower.rail(fire, -0.14, -1.35, 0.46*s, 0.054, 0.93, 0.02, -0.1, true);
  lower.joint(0, 0, s*0.41, 0.51, s);
  const shoe = rigid(scene, metal, light);
  shoe.plate(black, 0, 0.78, 0.063, [-0.76,0.19, -0.12,0.66, 0.34,0.42, 1.21,0.21, 1.35,0.05, -0.79,0.05]);
  for (const j of sides) {
    shoe.plate(brass, 0.42*j, 0.21, 0.035, [0.06,0.28, 0.33,0.44, 1.16,0.28, 1.48,0.05, 0.29,0.1]);
    shoe.joint(0, 0.54, j*0.45, 0.33, j);
  }
  const stamp = attach(scene, new T.Group());
  const wave = attach(stamp, new T.Mesh(new T.RingGeometry(0.92, 1, 96),
    new T.MeshBasicMaterial({ color: 0xffaa4a, transparent: true, blending: T.AdditiveBlending,
      side: T.DoubleSide, depthWrite: false })));
  wave.rotation.x = -PI / 2;
  const cloud = new T.SpriteMaterial({map: maps.mist, depthWrite: false, transparent: true, color: 0xffccc2});
  const dust = [];
  for (let i = 0; i < 17; i++) dust.push(attach(stamp, new T.Sprite(cloud)));
  const shade = attach(scene, new T.Mesh(new T.PlaneGeometry(6, 3.2),
    new T.MeshBasicMaterial({ color: 0x050716, transparent: true, depthWrite: false, map: maps.glow })));
  shade.rotation.order = "ZXY";
  shade.rotation.x = -PI / 2;
  return { s, top: top.finish(), lower: lower.finish(), shoe: shoe.finish(), stamp, wave, cloud, dust, shade };
}

function stride(l, t, height, shift, roll, brace, lift, pressure) {
  const phase = ((t + (l.s > 0 ? 3 : 0)) % 6) / 6;
  const swing = clamp((phase - 0.565) / 0.435);
  const reach = speed * (1.695 - 6 * phase + 6 * smooth(swing));
  const target = l.s < 0 ? 3.03 + 0.46 * lift : -1.72;
  const angle = (reach + (target - reach) * brace) / radius;
  const rise = sin(PI * swing) ** 2 * 1.14 * (1 - brace) + (l.s < 0 ? lift * 2.49 : 0);
  const base = sqrt(radius ** 2 - 1.08 ** 2);
  const x = base * sin(angle), y = base * cos(angle) - radius + rise;
  const tilt = -angle - 0.41 * sin(TAU * swing) * (1 - brace) + (l.s < 0 ? 0.29 * lift : 0);
  l.shade.position.set(x, y - rise + 0.048, l.s * 1.08);
  l.shade.rotation.z = -angle;
  l.shade.material.opacity = 0.98 / (1 + rise * 2);
  l.shoe.position.set(x, y, l.s * 1.08);
  l.shoe.rotation.z = tilt;
  const ax = x - 0.54 * sin(tilt), ay = y + 0.54 * cos(tilt);
  const dx = ax - shift, dy = ay - height;
  const d = Math.hypot(dx, dy), a = (2.71 ** 2 - 2.96 ** 2 + d ** 2) / (2 * d);
  const h = sqrt(max(0, 2.71 ** 2 - a * a));
  const kx = shift + (a * dx + h * dy) / d, ky = height + (a * dy - h * dx) / d;
  l.top.position.set(shift, height, l.s * 1.08 + roll);
  l.lower.position.set(kx, ky, l.s * 1.08 + roll * 0.6);
  l.top.rotation.z = Math.atan2(kx - shift, height - ky);
  l.lower.rotation.z = Math.atan2(ax - kx, ky - ay);
  const p = min(1, 6 * phase / 2.6);
  l.stamp.visible = p < 1 && brace < 1;
  if (!l.stamp.visible) return;
  l.stamp.position.set(x, y + 0.08, l.s * 1.08);
  l.stamp.rotation.z = -angle;
  const r = 0.72 + 5.8 * p;
  l.wave.scale.setScalar(r);
  l.wave.material.opacity = 0.42 * (1 - p) ** 2 * (1 - brace);
  l.wave.material.color.setRGB(3, 0.94, 0.22);
  l.cloud.opacity = (0.54 + pressure * 0.16) * (1 - p) * (1 - brace);
  for (let i = 0; i < l.dust.length; i++) {
    const a = i * TAU / l.dust.length;
    const spread = r * (0.66 + 0.14 * sin(i * 22));
    const m = 1.06 + 2.5 * p + pressure * 0.6;
    const lift = (0.58 + 0.43 * cos(i * 31)) * sin(PI * pow(p, 0.65));
    l.dust[i].position.set(spread * cos(a), 0.07 + lift, spread * sin(a));
    l.dust[i].scale.set(m, 0.59 * m, 1);
  }
}

function surge(scene, maps, random) {
  const front = attach(scene, new T.Group(), 0, -radius);
  front.rotation.set(-1.08 / radius, 0, -3.03 / radius);
  const colors = [], indices = [];
  const profile = [
    [-1.9, 0.02, 0, 0, 0], [-0.81, 0.16, 0.17, 0.29, 0.46],
    [-0.54, 0.34, 1.8, 0.48, 0.08], [-0.29, 0.45, 0.65, 0.19, 0.06],
    [0, 0.82, 6.9, 2.9, 0.45], [0.16, 0.54, 3.1, 0.66, 0.06],
    [0.36, 0.14, 0.21, 0.07, 0.01], [0.94, 0.04, 0, 0, 0],
  ];
  const rays = [];
  for (let i = 0; i < 240; i++) {
    const a = TAU * i / 240;
    rays.push({ x: cos(a), z: sin(a), ripple: 0.13 * sin(17 * a) + random() * 0.19 });
    for (let j = 0; j < profile.length; j++) {
      const row = profile[j];
      colors.push(row[2], row[3], row[4]);
      const p = i * profile.length + j, q = ((i + 1) % 240) * profile.length + j;
      if (j) indices.push(p - 1, p, q, p - 1, q, q - 1);
    }
  }
  const surface = new T.BufferGeometry();
  const points = new T.BufferAttribute(new Float32Array(colors.length), 3).setUsage(T.DynamicDrawUsage);
  surface.setAttribute("color", new T.Float32BufferAttribute(colors, 3));
  surface.setAttribute("position", points);
  surface.setIndex(indices);
  const arc = attach(front, new T.Mesh(surface, new T.MeshBasicMaterial({ vertexColors: true,
    side: T.DoubleSide, transparent: true, blending: T.AdditiveBlending, depthWrite: false })));
  arc.frustumCulled = false;
  arc.renderOrder = 2;
  const steam = new T.SpriteMaterial({ map: maps.mist, color: 0xffdab0, transparent: true, depthWrite: false });
  const plumes = [];
  for (let i = 0; i < 56; i++) {
    const a = TAU * i / 56;
    plumes.push({ sprite: attach(front, new T.Sprite(steam)), x: cos(a), z: sin(a),
      height: 0.53 + random(), lag: random() * 0.31 });
  }
  return age => {
    front.visible = age > 0 && age < 3.65;
    if (!front.visible) return;
    const r = 0.51 + 6.3 * age + 1.58 * (1 - exp(-5 * age));
    const fade = min(1, age * 11) * smooth((3.65 - age) / 1.38);
    arc.material.opacity = fade;
    steam.opacity = 0.71 * fade;
    let k = 0;
    for (const ray of rays) {
      const wave = ray.ripple * (0.72 + 0.23 * age);
      for (const row of profile) {
        const a = max(0, r + row[0] + wave) / radius;
        const distance = radius + row[1] * (1 + wave);
        const d = distance * sin(a);
        points.setXYZ(k++, ray.x * d, distance * cos(a), ray.z * d);
      }
    }
    points.needsUpdate = true;
    for (const p of plumes) {
      const a = r * (0.86 - p.lag) / radius;
      const lift = (0.29 + p.height * 1.65 * sin(min(PI, 1.91 * age + p.lag)) + 0.35 * age) * p.height;
      const d = (radius + lift) * sin(a);
      p.sprite.position.set(p.x * d, (radius + lift) * cos(a), p.z * d);
      p.sprite.scale.set(1.31 + 2.13 * age, 0.74 + p.height * 1.6, 1);
    }
  };
}

function horizon(scene, camera, maps, random) {
  scene.add(camera);
  const sky = attach(camera, new T.Mesh(new T.PlaneGeometry(1, 1), new T.MeshBasicMaterial({
    map: maps.sky, depthWrite: false })), 0, 0, -220);
  sky.renderOrder = -5;
  const ground = attach(scene, new T.Mesh(new T.SphereGeometry(radius, 256, 160),
    new T.MeshBasicMaterial({ map: maps.ground })), 0, -radius);
  ground.rotation.x = PI / 2;
  const geo = new T.RingGeometry(0.956, 1.051, 256, 28);
  const pos = geo.attributes.position;
  const colors = [];
  for (let i = 0; i < pos.count; i++) {
    const r = Math.hypot(pos.getX(i), pos.getY(i)) - 1;
    const core = exp(-Math.abs(r) * 370);
    const halo = exp(-Math.abs(r) * 88);
    colors.push(0.58 * core + 0.02 * halo, 1.6 * core + 0.41 * halo, 2.12 * core + 1.16 * halo);
  }
  geo.setAttribute("color", new T.Float32BufferAttribute(colors, 3));
  const air = attach(scene, new T.Mesh(geo, new T.MeshBasicMaterial({ vertexColors: true, transparent: true,
    blending: T.AdditiveBlending, depthWrite: false })), 0, -radius);
  const clouds = [];
  for (let i = 0; i < 65; i++) {
    const sprite = attach(scene, new T.Sprite(new T.SpriteMaterial({ map: maps.mist, transparent: true,
      opacity: i % 3 ? 0.43 : 0.22, color: i % 3 ? 0xe6f8ff : 0x86c8f4, depthWrite: false })));
    sprite.scale.set(2.3 + 6 * random(), 0.31 + 1.38 * random(), 1);
    clouds.push({ sprite, longitude: random(), z: -6 + 12 * random(), h: random() ** 3 * 2.1 });
  }
  const traffic = [];
  const track = new T.MeshBasicMaterial({ color: 0x6cdfff, transparent: true, opacity: 0.26,
    blending: T.AdditiveBlending, depthWrite: false });
  const signal = new T.MeshBasicMaterial({ color: new T.Color(3.7, 2.7, 1.55) });
  for (let i = 0; i < 3; i++) {
    const lane = attach(scene, new T.Group(), 0, -44 + 2.7 * i, -10 - i * 3);
    lane.rotation.z = i === 2 ? 0.4 : -0.33 + 0.023 * i;
    attach(lane, new T.Mesh(new T.TorusGeometry(49, 0.015, 4, 152, 2), track)).rotation.z = 0.57;
    for (let j = 0; j < 9; j++) {
      const ship = attach(lane, new T.Group());
      attach(ship, new T.Mesh(new T.OctahedronGeometry(0.054), signal)).scale.x = 3;
      attach(ship, new T.Mesh(new T.BoxGeometry(1.04, 0.035, 0.038), track), 0.58);
      traffic.push({ ship, offset: j / 9 + random() * 0.05, dir: i === 2 ? -1 : 1 });
    }
  }
  return { sky, ground, air, clouds, traffic };
}

function orbit(world, camera, t, halted, wave, eclipse) {
  const h = 442 * Math.tan(camera.fov * PI / 360);
  world.sky.scale.set(h * camera.aspect, h, 1);
  world.ground.material.map.offset.x = (halted - t) / 12;
  world.sky.material.color.setScalar(0.72 - eclipse * 0.47);
  world.ground.material.color.setScalar(0.97 - eclipse * 0.46);
  const d = camera.position.distanceTo(world.air.position);
  world.air.lookAt(camera.position);
  world.air.scale.setScalar(radius / sqrt(1 - (radius / d) ** 2));
  for (const c of world.clouds) {
    const x = ((c.longitude - (t - halted) / 24) % 1 + 1) % 1 * 40 - 20;
    const wake = wave - Math.hypot(x - 3.03, c.z + 1.08) / 6.7;
    const rise = wake > 0 ? 4.1 * wake * exp(-2.1 * wake) * smooth((4 - wave) / 1.66) : 0;
    c.sprite.position.set(x + rise * Math.sign(x - 3.03), sqrt(radius ** 2 - x * x - c.z * c.z) - radius + c.h + 0.27 + rise * 2.36, c.z);
    c.sprite.material.color.setRGB(0.67 + rise * 3.9, 0.86 + rise * 0.38, 1 - rise * 0.89);
    c.sprite.material.rotation = -Math.asin(x / radius);
  }
  for (const p of world.traffic) {
    const a = ((p.offset + p.dir * t / 12) % 1 + 1) % 1 * 2 - 1;
    p.ship.position.set(49 * sin(a), 49 * cos(a), 0);
    p.ship.rotation.z = -a;
  }
}

export default {
  name: "worldwalker",

  async init(ctx) {
    const scene = new T.Scene();
    const camera = new T.PerspectiveCamera(27, ctx.width / ctx.height, 0.12, 260);
    const maps = atmosphere(ctx.random);
    const world = horizon(scene, camera, maps, ctx.random);
    const metal = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.37, metalness: 0.34 });
    const shadow = metal.clone();
    shadow.color.set(0x7e98ad);
    const light = new T.MeshBasicMaterial({ vertexColors: true });
    const frame = attach(scene, new T.Group());
    const hull = carriage(frame, metal, light);
    const beak = head(hull, metal, light);
    beak.position.set(2.53, 3.41, 0);
    const feathers = [];
    for (let i = 0; i < 3; i++) {
      const panel = tail(hull, metal, light, i);
      panel.position.set(-1.75 + 0.18 * i, 1.03 - 0.25 * i, 0.25 - 0.25 * i);
      feathers.push(panel);
    }
    const halo = wheel(hull, metal, light);
    halo.position.set(-1.52, 4.03, 0);
    const iris = shutter(halo, metal, light);
    const cradle = attach(halo, new T.Group(), 0, 2.5);
    const sun = attach(cradle, new T.Mesh(new T.SphereGeometry(1.06, 64, 32),
      new T.MeshBasicMaterial({ color: new T.Color(13, 4.5, 0.36) })), 0, -2.5);
    const corona = attach(sun, new T.Sprite(new T.SpriteMaterial({ map: maps.glow,
      color: new T.Color(6.3, 1.15, 0.04), transparent: true, blending: T.AdditiveBlending, depthWrite: false })));
    corona.scale.set(7, 7, 1);
    const fork = rigid(cradle, metal, light);
    fork.rail(black, 0, -0.66, 0, 0.24, 1.42, 0.22);
    fork.rail(fire, 0, -0.66, 0.12, 0.041, 1.42, 0.055, 0, true);
    fork.rim(brass, 0, -2.5, 0, 1.22, 0.08);
    fork.finish();
    const spindle = rigid(cradle, metal, light);
    spindle.rim(gold, 0, 0, 0, 1.93, 0.045);
    spindle.rim(fire, 0, 0, 0, 2.016, 0.028, true);
    const orbitRing = spindle.finish();
    orbitRing.position.y = -2.5;
    const back = leg(scene, shadow, light, -1, maps);
    const front = leg(scene, metal, light, 1, maps);
    const surgeAt = surge(scene, maps, ctx.random);
    const lamp = attach(sun, new T.PointLight(0xff812b, 74, 8, 2), 0, 0, 0.55);
    const key = attach(scene, new T.DirectionalLight(0xffe1bd, 3.7), 6, 9, 5);
    attach(scene, new T.DirectionalLight(0x70cdff, 5.6), -7, 3, -4);
    attach(scene, new T.DirectionalLight(0x5bbcff, 1.5), 1, -4, 1);
    attach(scene, new T.HemisphereLight(0xbbdfff, 0x5276a3, 1.6));
    const post = ctx.post;
    post.study = {beak, sun};
    post.bloom.strength = 0.34;
    post.bloom.radius = 0.37;
    post.bloom.threshold = 1.1;
    this.scene = scene;
    let age = 20, kick = 0, tension = 0, halted = 0, held = 0;
    this.animate = ({t, dt, c, hits}) => {
      if (hits.drop || hits.shock) {
        age = 0;
        held = smooth((tension - 0.32) / 0.4);
      } else age += dt;
      kick = hits.hit ? 1 : kick * exp(-7 * dt);
      tension += ((c.build ?? 0) - tension) * (1 - exp(-5 * dt));
      const wave = age - 0.175;
      const hit = wave > 0 ? exp(-2.9 * wave) : 0;
      const release = max(0, wave);
      const pulse = exp(-1.2 * release);
      const opening = smooth((age - 0.07) / 0.39);
      const pre = smooth((tension - 0.32) / 0.4) * smooth((age - 1.6) / 1.6);
      const brace = max(pre, (held + (1 - held) * smooth(age / 0.24)) * (1 - smooth((age - 1.33) / 1.49)));
      const lift = max(pre, held * (1 - min(1, (age / 0.175) ** 2)));
      const eclipse = max(smooth((tension - 0.21) / 0.66) * smooth((age - 1.6) / 1.6), held * (1 - opening));
      halted = (halted + dt * brace) * exp(-1.85 * dt * (1 - brace));
      surgeAt(wave);
      const energy = c.energy ?? 0.3, pressure = (c.bass ?? 0) + 0.5 * (c.beat ?? 0);
      const phase = t * TAU / 6, arc = t * TAU / 12;
      const beat = t % 3;
      const load = sin(beat * 5.3) * exp(-beat * 2.15) * (1 - brace);
      const recoil = smooth(release / 0.42) * (1 - smooth((release - 0.49) / 1.39));
      const pitch = smooth(max(0, release - 0.083) / 0.4) * (1 - smooth((release - 0.61) / 1.12));
      const shift = -0.15 * sin(2 * phase) * (1 - brace) - 0.55 * brace + 1.21 * recoil;
      const roll = -0.18 * sin(phase) * (1 - brace) + 0.24 * lift;
      const height = 5.25 - 0.19 * cos(phase * 2) * (1 - brace) - 0.51 * load - 0.74 * brace - 1.32 * recoil;
      stride(back, t, height, shift, roll, brace, lift, pressure);
      stride(front, t, height, shift, roll, brace, lift, pressure);
      frame.position.set(shift, height, roll);
      hull.rotation.set(0.056 * sin(phase), 0.118 * cos(phase),
        -0.055 * sin(phase * 2 + 0.28) * (1 - brace) + 0.167 * eclipse - 0.32 * pitch);
      beak.rotation.z = 0.09 * sin(phase * 2 - 0.83) - 0.14 * load - 0.37 * eclipse - 0.21 * pitch;
      beak.rotation.y = -0.27 + 0.19 * sin(arc + 0.7);
      halo.rotation.z = -0.09 * sin(phase * 2 - 0.5) + 0.05 * tension;
      cradle.rotation.z = 0.129 * sin(phase * 2 - 1.22) * (1 - eclipse) + 0.41 * sin(5.34 * release) * pulse;
      iris.rotation.z = 0.72 * eclipse - 0.31 * pitch;
      for (let i = 0; i < iris.children.length; i++) {
        iris.children[i].rotation.z = i * TAU / iris.children.length - (1 - eclipse) * 1.18;
      }
      orbitRing.rotation.set(0.91 + 0.32 * cos(phase), 0.36, phase + 1.2 * tension);
      for (let i = 0; i < 3; i++) {
        feathers[i].rotation.z = 0.046 + i * (0.217 + 0.145 * eclipse) - 0.24 * eclipse +
          0.064 * sin(2 * phase - 0.65 * i - 0.7) + 0.28 * sin(max(0, 6 * release - i * 0.58)) * pulse;
      }
      const hot = (c.level ?? 0.5) + 0.54 * pressure + 0.86 * tension + 2.9 * hit + 0.6 * (c.drop_env ?? 0);
      const hue = c.hue ?? 0;
      light.color.setScalar(2.3 + hot * 2.2);
      sun.material.color.setHSL(0.041 + hue, 1, 0.51).multiplyScalar(8.8 + 5.2 * hot);
      corona.material.color.setHSL(0.025 + hue, 1, 0.5).multiplyScalar(4.1 + hot * 3);
      lamp.color.setHSL(0.038 + hue, 1, 0.5);
      lamp.intensity = (54 + hot * 49) * (1 - 0.89 * eclipse);
      key.intensity = 3.4 + (c.level ?? 0.5) * 1.7;
      sun.scale.setScalar(0.98 + 0.06 * pressure + 0.38 * hit - 0.56 * eclipse);
      post.exposure = 0.74 + (c.intensity ?? 0.5) * 1.05 + (c.strobe ?? 0) * 3.5 + 0.35 * hit;
      post.bloom.strength = 0.27 + 0.11 * tension + 0.22 * hit;
      const close = (c.cam ?? 0) % 2;
      const pull = max(smooth((tension - 0.18) / 0.64),
        (held + (1 - held) * smooth(age / 0.49)) * (1 - smooth((age - 1.82) / 1.83)));
      const azimuth = (close ? 0.73 - 0.14 * pull : 0.32) + (0.114 + 0.11 * energy) * sin(arc);
      const distance = (close ? 17.7 + 11.9 * pull : 31.8) + (c.breakdown ?? 0) * 2.3;
      const shake = sin(release * 39) * hit;
      camera.position.set(distance * sin(azimuth), (close ? 6 + 5.8 * pull : 8.54) + 0.73 * cos(arc) + 0.19 * shake,
        distance * cos(azimuth));
      camera.fov = (close ? 30 : 27.5) + 1.42 * hit + kick * 2.4;
      camera.updateProjectionMatrix();
      const targetY = 5.77 - 0.36 * brace - 0.72 * recoil;
      camera.lookAt(close ? 0.35 : -0.17, targetY + close * (1 - pull) * (height + 3.26 - targetY) + 0.085 * shake, 0);
      orbit(world, camera, t, halted, wave, eclipse);
    };
    return { scene, camera };
  },

  update(f) {
    this.animate(f);
  },

  dispose() {
    const owned = new Set();
    this.scene.traverse(o => {
      if (o.geometry) owned.add(o.geometry);
      if (o.material) {
        owned.add(o.material);
        if (o.material.map) owned.add(o.material.map);
      }
    });
    for (const resource of owned) resource.dispose();
    this.scene = this.animate = null;
  },
};
