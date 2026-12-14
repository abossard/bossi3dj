import * as T from "three/webgpu";
import {
  Fn, abs, attribute, cameraPosition, clamp, dot, exp, float, max, min, mix, normalWorld,
  normalize, positionGeometry, positionWorld, pow, reflect, smoothstep, texture, uniform,
  uv, vec2, vec3, vec4
} from "three/tsl";

const { floor, min: minimum, max: maximum } = Math;

function atlas(random) {
  const field = Float32Array.from({ length: 512 * 512 }, random);
  function sample(x, y, n) {
    x *= n; y *= n;
    const a = floor(x), b = floor(y);
    const u = x - a, v = y - b;
    const i = a & (n - 1), j = (a + 1) & (n - 1);
    const k = (b & (n - 1)) << 9, l = ((b + 1) & (n - 1)) << 9;
    const s = u * u * (3 - 2 * u), t = v * v * (3 - 2 * v);
    return ((1 - s) * field[i + k] + s * field[j + k]) * (1 - t) +
      ((1 - s) * field[i + l] + s * field[j + l]) * t;
  }
  function fractal(x, y) {
    let sum = 0;
    for (let n = 4, w = 0.465; n <= 512; n *= 2, w *= 0.54) sum += w * sample(x, y, n);
    return sum;
  }
  const size = 1024;
  const data = new Uint8Array(size * size * 4);
  for (let j = 0, k = 0; j < size; j++) {
    for (let i = 0; i < size; i++, k += 4) {
      const x = i / size, y = j / size;
      const a = fractal(x + 0.51, y);
      const b = fractal(x + 0.21 * a, y + 0.16 * a + 0.19);
      const c = fractal(x - b * 0.48, y + a * 0.21);
      data[k] = minimum(255, maximum(0, 390 * a - 65));
      data[k + 1] = minimum(255, maximum(0, 495 * b - 119));
      data[k + 2] = minimum(255, maximum(0, 410 * c - 80));
      data[k + 3] = random() * 256;
    }
  }
  const map = new T.DataTexture(data, size, size, T.RGBAFormat);
  map.wrapT = map.wrapS = T.RepeatWrapping;
  map.magFilter = T.LinearFilter;
  map.minFilter = T.LinearMipmapLinearFilter;
  map.generateMipmaps = true;
  map.anisotropy = 4;
  map.needsUpdate = true;
  return map;
}

export function surfaces(random) {
  const noise = atlas(random);
  const u = {
    sun: uniform(new T.Vector3()), lamp: uniform(new T.Vector3()),
    eclipse: uniform(0), pulse: uniform(0), gust: uniform(0),
    distance: uniform(-10), impact: uniform(new T.Vector3(0, 1, 0)),
    light: uniform(1), day: uniform(0), heat: uniform(1),
    key: uniform(new T.Vector3()), time: uniform(0), drift: uniform(new T.Vector2()),
    footA: uniform(new T.Vector3()), footB: uniform(new T.Vector3()),
    liftA: uniform(0), liftB: uniform(0), arc: uniform(0),
    ageA: uniform(0), ageB: uniform(0),
  };

  const shell = new T.MeshBasicNodeMaterial();
  shell.colorNode = Fn(() => {
    const finish = attribute("finish","vec3");
    const tint = attribute("pigment","vec3");
    const metal = finish.x;
    const gloss = finish.y;
    const n = normalize(normalWorld).toVar();
    const v = normalize(cameraPosition.sub(positionWorld)).toVar();
    const r = reflect(v.negate(), n).toVar();
    const p = positionGeometry;
    const plate = p.xy.add(p.zx.mul(vec2(0.71,0.22))).mul(0.37);
    const grain = texture(noise,plate.mul(vec2(0.36,2.0))).toVar();
    const fiber = texture(noise,plate.mul(vec2(0.19,1.35)).add(grain.r.mul(0.015))).a.sub(0.5);
    const patina = grain.g.sub(0.5).mul(0.18).add(fiber.mul(0.17));
    const fresnel = pow(float(1).sub(clamp(dot(n,v))),3.4);
    const toSun = u.sun.sub(positionWorld);
    const d2 = max(1.0,dot(toSun,toSun));
    const s = normalize(toSun).toVar();
    const diffuse = tint.mul(float(1).add(patina)).mul(float(1).sub(metal.mul(0.65)));
    const ambient = mix(vec3(0.12,0.23,0.41),vec3(0.27,0.32,0.42),n.y.mul(0.5).add(0.5));
    const key = u.key;
    const cobalt = normalize(vec3(-0.8,0.25,-0.55));
    const sky = mix(vec3(0.03,0.11,0.21),vec3(0.008,0.016,0.04),smoothstep(-0.75,0.83,r.y));
    const horizon = exp(abs(r.y.add(0.33).add(patina.mul(0.06))).mul(-10.5));
    const side = clamp(r.x.mul(0.58).add(0.55));
    const env = sky.add(mix(vec3(0.24,0.78,1.4),vec3(1.2,0.58,0.3),side).mul(horizon));
    const rim = pow(max(0.0,dot(n,cobalt)),1.7);
    const direct = max(dot(n,key),0.0);
    const lampDiffuse = clamp(dot(n,s).add(.233)).div(d2.add(1.4));
    const near=smoothstep(-1.57,1.068,positionWorld.z);
    const floor=clamp(positionWorld.y.mul(2.24).add(.287));
    const cool=mix(vec3(.234,.42,.672),vec3(1),near);
    const bounce=vec3(.037,.127,.241).mul(clamp(n.y.negate().add(.26)));
    const base = ambient.mul(u.light).add(bounce)
      .add(vec3(1.24,.853,.551).mul(direct).mul(u.day.mul(.973).add(.316)).mul(u.light))
      .add(vec3(.114,.521,1.052).mul(rim))
      .add(u.lamp.mul(lampDiffuse).mul(10.24));
    const specular = mix(vec3(0.062),tint,metal).add(fresnel.mul(0.45));
    const focus = max(6.0,float(10).add(gloss.mul(76)).add(patina.mul(24)));
    const stripe = pow(max(0.0,dot(r,key)),focus);
    const wave=exp(abs(toSun.length().sub(float(1).sub(u.pulse).mul(9.5))).mul(-1.1));
    const spec = env.mul(u.light)
      .add(vec3(1.6,1.15,0.8).mul(stripe).mul(4.8).mul(u.light))
      .add(vec3(0.38,1.35,2.05).mul(pow(max(0.0,dot(r,cobalt)),focus.mul(0.48))).mul(4))
      .add(u.lamp.mul(pow(max(0.0,dot(r,s)),min(focus,d2.mul(1.7).add(1)))).div(d2.add(2)).mul(34))
      .add(u.lamp.mul(u.pulse).mul(wave).mul(fresnel.add(.25)).mul(1.79));
    const edge = mix(vec3(0.075,0.17,0.23),vec3(0.41,0.20,0.064),clamp(n.x.mul(1.5)));
    const low=float(1).sub(smoothstep(.54,4.63,positionWorld.y)).mul(float(1).sub(u.day.mul(.872)));
    const back=pow(clamp(n.y.mul(.42).sub(n.x.mul(.85))),2).add(fresnel);
    const ankle=vec3(.021,.153,.374).mul(back).mul(low).mul(floor);
    return diffuse.mul(base).add(specular.mul(spec)).mul(cool).mul(floor).add(edge.mul(fresnel)).add(ankle)
      .add(tint.mul(finish.z).mul(u.heat).mul(float(1).sub(u.eclipse.mul(.243))));
  })();

  const sun = new T.MeshBasicNodeMaterial();
  sun.colorNode = Fn(() => {
    const n = normalize(normalWorld);
    const v = normalize(cameraPosition.sub(positionWorld));
    const edge = pow(float(1).sub(max(0.0,dot(n,v))),0.72);
    const p = positionGeometry;
    const coord = p.xy.mul(0.63).add(p.zx.mul(vec2(0.5,0.12)));
    const stain = texture(noise,coord.add(u.drift.mul(0.24)));
    const cell = texture(noise,coord.mul(1.47).sub(stain.gb.mul(0.19)).add(u.drift.mul(0.33))).g;
    const filaments = texture(noise,coord.mul(3.5).add(cell.mul(0.29))).b;
    const heat = smoothstep(0.16,0.87,cell.mul(0.53).add(filaments.mul(0.37)).add(stain.g.mul(0.28)));
    const bright = mix(vec3(1.88,0.24,0.018),vec3(5.5,2.1,0.32),heat);
    return bright.add(vec3(3.5,1.64,0.36).mul(edge)).mul(u.lamp.mul(0.38).add(vec3(0.38,0.73,0.87)))
      .mul(u.pulse.mul(1.12).add(1.0));
  })();

  const flare = new T.MeshBasicNodeMaterial({
    blending:T.AdditiveBlending,transparent:true,depthWrite:false,side:T.DoubleSide
  });
  const glare = Fn(()=>{
    const p = uv().sub(0.5).mul(2);
    const radius = p.length();
    const polar = normalize(p.add(0.0001));
    const rays = texture(noise,polar.mul(0.27).add(u.drift.mul(0.16))).g;
    const smear = exp(abs(p.y).mul(-117)).mul(exp(abs(p.x).mul(-3.8))).mul(0.07);
    const corona = exp(radius.mul(-4.6)).mul(rays.mul(0.7).add(0.54));
    const shine = float(1).sub(smoothstep(.3,1,radius)).mul(corona.add(smear));
    return vec4(u.lamp.mul(1.2),shine.mul(u.pulse.mul(1.07).add(0.82)));
  })();
  flare.colorNode = glare.rgb;
  flare.opacityNode = glare.w;

  return { noise, u, shell, sun, flare };
}
