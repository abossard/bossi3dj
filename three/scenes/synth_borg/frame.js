// Camera frame in 64-bit floats: stored poses, the camera-relative origin offset and the depth range.
// Pure: no three.js, so Node tests run it.

export const RADIUS = 16000;                  // manifest.frames.world.radius, fabric.py:15-16
export const CENTRE = [0, 0, -16000];         // manifest.frames.world.planet_centre
export const SENSOR = 36;                     // mm, Blender's default sensor width (sensor_fit AUTO, landscape)
export const NEAR_MIN = 0.18;                 // m, the near end of the brief's depth range
export const FAR_MAX = 180000;                // m, the far end of the brief's depth range

// The four poses of /vj/cam, from studio/local/synth-borg/flight (the Blender review poses, lon/lat/height/yaw/pitch/lens).
// Street is /vj/cam 0, the contract default: its lamps are in view, so the emission rows show (orbit lamps are under
// one pixel, kit-scene/artifacts/run-1/conformance.json).
export const POSES = [
  { name: "street", from: "route.json bridge-street", lon: 2.006835, lat: 4.811376, height: 4, yaw: 334, pitch: 9, lens: 24 },
  // roof: the best lit x edges score of seven stored poses (tools/kit_scene_roof_pick.py,
  // project/kit-scene/artifacts/roof-pick/roof_pick.json), after the placement fix of review round 1.
  { name: "roof", from: "rise.json tower-roof", lon: 1.943231, lat: 4.972383, height: 535, yaw: 2, pitch: -54, lens: 25 },
  { name: "high", from: "rise.json tower-district", lon: 1.943231, lat: 4.972383, height: 3750, yaw: 2, pitch: -86, lens: 25 },
  { name: "orbit", from: "rise.json orbit-01", lon: -67.427201, lat: -6.152174, height: 18992, yaw: 311.52, pitch: -88.6, lens: 16.73 },
];

const RAD = Math.PI / 180;

// Eye (world metres) and the camera basis: the rule of blender/review/borg_scene.py:434-446.
// Writes into `out` = { eye: Float64Array(3), right, up, back: Float64Array(3), lens }.
export function poseFrame(pose, out, yawOffset = 0, pitchOffset = 0) {
  const lon = pose.lon * RAD, lat = pose.lat * RAD;
  const yaw = (pose.yaw + yawOffset) * RAD, pitch = (pose.pitch + pitchOffset) * RAD;
  const ex = Math.cos(lon), ey = 0, ez = -Math.sin(lon);
  const ux = Math.sin(lon) * Math.cos(lat), uy = Math.sin(lat), uz = Math.cos(lon) * Math.cos(lat);
  // north = up x east
  const nx = uy * ez - uz * ey, ny = uz * ex - ux * ez, nz = ux * ey - uy * ex;
  const r = RADIUS + pose.height;
  out.eye[0] = CENTRE[0] + ux * r; out.eye[1] = CENTRE[1] + uy * r; out.eye[2] = CENTRE[2] + uz * r;
  const hx = nx * Math.cos(yaw) + ex * Math.sin(yaw), hy = ny * Math.cos(yaw) + ey * Math.sin(yaw), hz = nz * Math.cos(yaw) + ez * Math.sin(yaw);
  const dx = hx * Math.cos(pitch) + ux * Math.sin(pitch), dy = hy * Math.cos(pitch) + uy * Math.sin(pitch), dz = hz * Math.cos(pitch) + uz * Math.sin(pitch);
  // right = heading x up, normalized; camera up = right x d; back = -d
  let rx = hy * uz - hz * uy, ry = hz * ux - hx * uz, rz = hx * uy - hy * ux;
  const rl = Math.hypot(rx, ry, rz); rx /= rl; ry /= rl; rz /= rl;
  out.right[0] = rx; out.right[1] = ry; out.right[2] = rz;
  out.up[0] = ry * dz - rz * dy; out.up[1] = rz * dx - rx * dz; out.up[2] = rx * dy - ry * dx;
  out.back[0] = -dx; out.back[1] = -dy; out.back[2] = -dz;
  out.lens = pose.lens;
  return out;
}

export function newFrame() {
  return { eye: new Float64Array(3), right: new Float64Array(3), up: new Float64Array(3), back: new Float64Array(3), lens: 50 };
}

// Vertical field of view in degrees for a Blender lens on the 36 mm sensor at this aspect.
export function verticalFov(lens, aspect) {
  return 2 * Math.atan(SENSOR / 2 / lens / aspect) / RAD;
}

// Height of a point over the Planet surface.
export function heightOf(p) {
  return Math.hypot(p[0] - CENTRE[0], p[1] - CENTRE[1], p[2] - CENTRE[2]) - RADIUS;
}

// Depth range of the camera: the one range of the brief at every height, from the Blender camera (runtime.py:190 clip
// start floor, build.py:300 clip end). The kit runs this scene on a reversed float depth buffer (scene.js `reversedDepth`),
// where depth is 1 at the near plane and 0 at the far plane and float32 keeps its relative precision to the far plane,
// so the range needs no change with the height of the camera.
export function depthRange(out) {
  out.near = NEAR_MIN;
  out.far = FAR_MAX;
  return out;
}

// Offset of a batch origin from the eye: subtract in 64-bit floats, the GPU gets the small 32-bit result.
export function offsetOf(origin, eye, out) {
  out[0] = origin[0] - eye[0]; out[1] = origin[1] - eye[1]; out[2] = origin[2] - eye[2];
  return out;
}
