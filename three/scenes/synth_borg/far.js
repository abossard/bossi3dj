// The far lights of the city (item far-lights, project/TODO.md): the lights of the whole city from far away.
// Source: the far image of the package, `far/orbital.bin` (PACKAGE.md 7): RGB is the mean radiance of the ground
// (linear, m² x radiance / m²), A is the exposure of the supply network (no unit, no flux). Maps `guide` and
// `night_blocks` (PACKAGE.md 8).
//
// The rules of approach/proof/STAGE1C.md (cause 5), which this file keeps:
// 1. The far image replaces the geometry light with one weight `w` for each place and height: geometry x (1 - w),
//    far image x w. `w` comes from the ground size of one screen pixel at the place (`weightNode`).
// 2. A pixel of value L emits L: no scale factor on the far image.
// 3. No exposure and no tone mapping here: the kit post does both once, on the summed linear light.
// 4. Channel A changes the light by one luminance factor (`gain`) that acts on the far light and the geometry light of
//    the same place alike.
// 5. Windows emit the mean radiance of the emission rule (`WINDOW`, beacons.py:9) in luminance; the tint of a place
//    (`tintNode`) has luminance 1.
//
// Query: ?far=0 builds the materials without this part (a price measure); ?far_w=0|1 holds w at 0 or 1 (a flux
// measure, not a look); the far light is shaped inside each far pixel by `night_blocks` (default since the lead word of
// 01:52, ?night=0 takes it out; the experiment of the
// item); ?trunk=0 sets the gain of A to 1 (the trunk test); ?far_view=0 sets the view weight g to 1 (the switch step
// before g); ?district=0 and ?glow=0 take the district light and the street glow out (frame pairs of the proof);
// ?far_probe=1 gives window.__far for a readout.
import * as THREE from "three/webgpu";
import {
  abs, acos, asin, atan, clamp, cos, dot, exp, float, length, log2, max, min, mix, normalize, positionWorld,
  floor, fract, sin, smoothstep, texture, uniform, vec2, vec3,
} from "three/tsl";
import { CENTRE, RADIUS } from "./frame.js";
import { VIEW_DEGREES, VIEW_WEIGHT } from "./far_view.js";

// Window radiance of the emission rule (beacons.py:9, PACKAGE.md 6.5): R = G = B = weight.
export const WINDOW = { tower: 0.6, industrial: 0.24, mass: 0.41 };
// Height of one far pixel on the ground: π R / 1024 rows (PACKAGE.md 7), 49.1 m.
export const FAR_PIXEL = Math.PI * RADIUS / 1024;
// The weight w goes from 0 to 1 while one screen pixel grows from LOW to HIGH far pixels on the ground (5 m to 15 m:
// near the vertical, heights of about 5 km to 14 km with the orbit lens).
export const W_RANGE = { low: 0.1, high: 0.3 };
// District light by the Lambert rule (lead, TODO.md far-lights 04:05 (c)): reflected radiance = albedo x mean radiance
// of the lower half space x the share of it that a face sees, factor 1.
export const DISTRICT = 1;
// Gain of channel A: 1 + GAIN x (A - A_FLOOR), in the amber of materials.LAMP, scaled to luminance 1.
export const GAIN = 2;
const A_FLOOR = 0.015;                         // the smallest A (beacons.network, PACKAGE.md 7)
// The tile of night_blocks on the ground: 34 x 46 blocks (substrate.py:75-76) on 4096 m.
export const NIGHT_TILE = 4096;

const query = typeof location !== "undefined" ? new URLSearchParams(location.search) : new URLSearchParams();
export const FAR_ON = query.get("far") !== "0";

export const far = {
  eye: uniform(new THREE.Vector3()),           // eye minus the Planet centre, metres
  pixel: uniform(0.001),                       // radians of one screen pixel at the centre of the frame
  hold: uniform(query.has("far_w") ? Number(query.get("far_w")) : -1),
  night: uniform(query.get("night") === "0" ? 0 : 1),
  trunk: uniform(query.get("trunk") === "0" ? 0 : 1),
  view: uniform(query.get("far_view") === "0" ? 0 : 1),
  district: uniform(query.get("district") === "0" ? 0 : DISTRICT),
  glow: uniform(Number(query.get("glow") ?? 1)),          // ?glow=0 off; another number scales it (a test)
  // Control factors of the street glow (materials.py:608), set by updateFar from the controls: `glow` = band 3 G =
  // 0.17 + city_glow x 1.7 (runtime.py:196), `brightness` = band 0 B = 0.45 + intensity x 1.13 (runtime.py:193).
  cityGlow: uniform(0.17 + 0.46 * 1.7),
  brightness: uniform(0.45 + 0.5 * 1.13),
  nightTexel: uniform(NIGHT_TILE),             // metres of one texel of night_blocks (loadFar)
  loaded: false,
};

function placeholder() {
  const t = new THREE.DataTexture(new Uint16Array(4), 1, 1, THREE.RGBAFormat, THREE.HalfFloatType);
  t.needsUpdate = true;
  return t;
}
const image = texture(placeholder());
const guide = texture(placeholder());
const blocks = texture(placeholder());
const cloud = texture(placeholder());

// View weight g of the far light (far_view.js, written by tools/far_lights_view.py from the package geometry): the
// share of the far image that the faces of the city show at the angle θ from the vertical. Most window light is on
// walls, which are seen edge-on from above and send half their flux down.
const viewTable = (() => {
  const data = new Float32Array(VIEW_WEIGHT.length * 4);
  VIEW_WEIGHT.forEach((g, i) => data.fill(g, i * 4, i * 4 + 4));
  const t = new THREE.DataTexture(data, VIEW_WEIGHT.length, 1, THREE.RGBAFormat, THREE.FloatType);
  t.minFilter = t.magFilter = THREE.NearestFilter;
  t.needsUpdate = true;
  return t;
})();
const VIEW_LAST = VIEW_DEGREES[VIEW_DEGREES.length - 1] * Math.PI / 180;

// The pixel angle follows the camera and the render size of each frame; with ?far_probe=1 the readout gets the
// renderer, the scene and the camera.
far.pixel.onRenderUpdate(({ renderer, scene, camera }) => {
  if (far.probe) Object.assign(far.probe, { renderer, scene, camera });
  const target = renderer.getRenderTarget();
  const h = target ? target.height : renderer.domElement.height;
  return (camera.fov * Math.PI / 180) / Math.max(1, h);
});
if (query.get("far_probe") === "1" && typeof window !== "undefined") window.__far = far.probe = {};

function halfTexture(data, width, height, wrap) {
  const half = new Uint16Array(data.length);
  for (let i = 0; i < data.length; i++) half[i] = THREE.DataUtils.toHalfFloat(data[i]);
  const t = new THREE.DataTexture(half, width, height, THREE.RGBAFormat, THREE.HalfFloatType);
  t.wrapS = wrap;
  t.wrapT = wrap === THREE.RepeatWrapping ? wrap : THREE.ClampToEdgeWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}

// Read the far image and the two maps under the package base. f32 in the file, half floats on the GPU (the far image
// spans 0 to 3382, PACKAGE.md 7; half floats keep 3 digits up to 65504).
export async function loadFar(base) {
  if (!FAR_ON) return 0;
  const manifest = await (await fetch(new URL("manifest.json", base))).json();
  const read = async (entry) => {
    const r = await fetch(new URL(entry.file, base));
    if (!r.ok) throw new Error(`package ${entry.file}: HTTP ${r.status}`);
    const a = entry.arrays[0];
    return { data: new Float32Array(await r.arrayBuffer(), a.offset, a.bytes / 4), rows: a.shape[0], cols: a.shape[1] };
  };
  const [orbital, guideMap, night, cloudMap] = await Promise.all([
    read(manifest.far.orbital), read(manifest.maps.guide), read(manifest.maps.night_blocks), read(manifest.maps.cloud),
  ]);
  image.value = halfTexture(orbital.data, orbital.cols, orbital.rows, THREE.RepeatWrapping);
  guide.value = halfTexture(guideMap.data, guideMap.cols, guideMap.rows, THREE.ClampToEdgeWrapping);
  // `guide` is a distance field (atlas.py:301): a mean of distances is no distance, so no mipmaps (review-1 finding 2).
  guide.value.generateMipmaps = false;
  guide.value.minFilter = THREE.LinearFilter;
  // The "noise" image of the Blender graph is Borg.Cloud (materials.py:58), the package map `cloud` (REPEAT).
  cloud.value = halfTexture(cloudMap.data, cloudMap.cols, cloudMap.rows, THREE.RepeatWrapping);
  // night_blocks: road lights (R) and roof lights (G) as one pattern with mean 1, so it moves light inside a far
  // pixel and keeps its flux.
  const n = night.data, pattern = new Float32Array(n.length);
  let sum = 0;
  for (let i = 0; i < n.length; i += 4) sum += n[i] + n[i + 1];
  const mean = sum / (n.length / 4);
  for (let i = 0; i < n.length; i += 4) { const p = (n[i] + n[i + 1]) / mean; pattern[i] = pattern[i + 1] = pattern[i + 2] = p; pattern[i + 3] = 1; }
  blocks.value = halfTexture(pattern, night.cols, night.rows, THREE.RepeatWrapping);
  far.nightTexel.value = NIGHT_TILE / night.cols;
  far.loaded = true;
  return (orbital.data.length + guideMap.data.length + pattern.length + cloudMap.data.length) * 2 * 4 / 3;
}

// The eye of this frame, in world metres (frame.js poseFrame), and the controls of the kit frame (c).
export function updateFar(eye, c) {
  far.eye.value.set(eye[0] - CENTRE[0], eye[1] - CENTRE[1], eye[2] - CENTRE[2]);
  if (!c) return;
  far.cityGlow.value = 0.17 + (c.city_glow ?? 0.46) * 1.7;
  far.brightness.value = 0.45 + (c.intensity ?? 0.5) * 1.13;
}

// Planet direction of the fragment (the camera sits at the origin, scene.js) and its place in the far image: rows
// from the south pole, longitude atan2(x, z) (beacons._add).
export const direction = normalize(positionWorld.add(far.eye));
const TAU = Math.PI * 2;
const farUv = vec2(atan(direction.x, direction.z).div(TAU).add(0.5), asin(clamp(direction.y, -1, 1)).div(Math.PI).add(0.5));

// Size of one screen pixel on the ground, in far pixels: distance x pixel angle, longer where the view is flat.
const distance = length(positionWorld);
const cosView = abs(dot(direction, positionWorld.div(distance)));
const flat = max(0.2, cosView);
// Linear between the table angles (equal steps from 0 to VIEW_LAST).
const at = clamp(acos(min(cosView, 1)).div(VIEW_LAST), 0, 1).mul(VIEW_WEIGHT.length - 1);
const cell = (i) => texture(viewTable, vec2(i.add(0.5).div(VIEW_WEIGHT.length), 0.5)).r;
export const viewNode = mix(float(1), mix(cell(floor(at)), cell(min(floor(at).add(1), VIEW_WEIGHT.length - 1)), fract(at)), far.view);
export const footprint = distance.mul(far.pixel).div(flat).div(FAR_PIXEL);
// Mip level of the far image from this ground footprint, not from screen derivatives: the derivatives jump at each
// edge of a block, and the blocks then showed as a lattice of rings (night-blocks-round1.md, h30000).
const farLevel = log2(max(footprint, 1));
export const weightNode = far.hold.greaterThanEqual(0).select(far.hold, smoothstep(W_RANGE.low, W_RANGE.high, footprint));

// Tint of the windows of a place: the warm and cold field `temper` of beacons._splat (beacons.py:38-43), with two
// short waves (periods of about 70 m and 160 m) so that warm and cold mix inside a district; each colour scaled to
// luminance 1, so the tint keeps the window flux.
const COLD = [0.081, 0.49, 1.0], WARM = [1.0, 0.39, 0.092];
const unit = (c) => { const l = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; return vec3(...c.map((x) => x / l)); };
const [x, y, z] = [direction.x, direction.y, direction.z];
const temper = float(0.5)
  .add(sin(x.mul(17).sub(y.mul(23)).add(z.mul(9)).add(cos(z.mul(49).add(y.mul(31))).mul(0.6))).mul(0.25))
  .add(sin(y.mul(23).add(z.mul(31)).add(x.mul(19))).mul(0.27))
  .add(sin(x.mul(146).add(z.mul(55)).sub(y.mul(73))).mul(0.19))
  .add(sin(x.mul(613).sub(z.mul(277)).add(y.mul(431))).mul(0.22))
  .add(sin(y.mul(1291).add(x.mul(707)).sub(z.mul(389))).mul(0.18));
export const tintNode = mix(unit(COLD), unit(WARM), clamp(temper.mul(2.9).sub(0.92), 0, 1));

// Gain of channel A: the trunks and hubs of the supply network light in amber (materials.LAMP amber at luminance 1).
// The gain adds amber light of GAIN x (A - A_FLOOR) x the luminance of the light, so every tint gets the same
// luminance factor 1 + GAIN x (A - A_FLOOR) (review-1 finding 6: a factor by channel gave warm 4.1 x, cold 2.0 x).
const AMBER = unit([4.3, 0.71, 0.084]);
function gainAt(light, a) {
  const luminance = dot(light, vec3(0.2126, 0.7152, 0.0722));
  return light.add(AMBER.mul(luminance).mul(clamp(a.sub(A_FLOOR), 0, 1).mul(far.trunk).mul(GAIN)));
}

// The far light of a place at a mip level over the footprint: the grey part (windows) takes the window tint, the
// coloured part (lamps) keeps its colour; channel A gives the gain.
function farAt(extra) {
  const s = image.sample(farUv).level(farLevel.add(extra));
  const grey = vec3(min(s.r, min(s.g, s.b)));
  return { light: grey.mul(tintNode).add(s.rgb.sub(grey)), a: s.a };
}

// night_blocks on the ground in metres: longitude by the parallel, latitude by the meridian (pattern mean 1).
const ground = vec2(
  atan(direction.x, direction.z).mul(RADIUS).mul(cos(asin(clamp(direction.y, -1, 1)))),
  asin(clamp(direction.y, -1, 1)).mul(RADIUS),
).div(NIGHT_TILE);
// The pattern at the footprint, divided by its mean over one far pixel: it moves light inside each far pixel and keeps
// the flux of each far pixel (rule 2), not only of the 4 km tile.
const nightAt = (metres) => blocks.sample(ground).level(log2(max(metres.div(far.nightTexel), 1))).r;
const pattern = mix(float(1), nightAt(footprint.mul(FAR_PIXEL)).div(max(nightAt(float(FAR_PIXEL)), 0.05)), far.night);

const near = farAt(0);
// The gain of channel A at this place on a light (the windows and lamps of the geometry).
export const gain = (light) => gainAt(light, near.a);
// Far light of this place as the geometry shows it from this view, weight w not applied: linear radiance.
export const farLight = gain(near.light.mul(pattern)).mul(viewNode);
// District light: the far light that the city round a place sends onto its walls and roofs, by the Lambert rule. A
// face sees the lower half space by (1 - n·up) / 2 of its view; the reflected radiance is albedo x L x that share x
// DISTRICT (1), with L the mean radiance of the lower half space: the far image (the package light, the mean radiance
// of the ground) averaged over 8 x 8 footprints of a screen pixel, at least 393 m (3 mip levels over the footprint),
// with its tint and gain, x the emission scale of the city light (`emission`, look.emission), as the source emits it.
export function districtLight(albedo, normal, emission) {
  const round8 = farAt(3);
  const share = float(1).sub(dot(normal, direction)).mul(0.5);
  return albedo.mul(gainAt(round8.light, round8.a)).mul(emission).mul(share).mul(far.district);
}

// Street glow from a distance (materials.py:591-608): the lamp runs of `guide` (survey metres, UV set Metres) as pools
// on the street that widen with the distance. Colours and weights of the Blender graph: spine amber 1.94, amber .56,
// blue .79. Factors of materials.py:608: glow x brightness (controls, runtime.py:193, 196), dust = G of the map
// `cloud` at metres x 0.017 (materials.py:603), street = 0: the light field of the simulation (materials.py:546,
// fabric.py:57) is fed by traffic events and decays to 0 (fabric.py:250-251); the frozen scene has no events.
const STREET_FIELD = 0;
export function streetGlow(metres) {
  const g = guide.sample(metres.div(4096).add(0.5));
  const width = float(0.79).add(distance.mul(0.00098));
  const pool = (d) => { const r = d.mul(48).div(width); return exp(r.mul(r).mul(-0.5)); };
  const phase = metres.x.add(metres.y).mul(TAU / 17);
  const fixtures = float(0.19).add(cos(phase).mul(0.5).add(0.5).pow(5).mul(1.8));
  const middle = vec3(1, 0.29, 0.07).mul(pool(g.r)).mul(1.94)
    .add(vec3(1, 0.37, 0.12).mul(pool(g.g)).mul(0.56))
    .add(vec3(0.04, 0.57, 1).mul(pool(g.b)).mul(0.79));
  const fade = clamp(distance.sub(83).mul(0.0031), 0, 1);
  const dust = cloud.sample(metres.mul(0.017)).g;
  return middle.mul(far.cityGlow).mul(far.brightness).mul(fade).mul(fixtures).mul(dust.add(0.17))
    .mul(STREET_FIELD + 0.52).mul(far.glow);
}

