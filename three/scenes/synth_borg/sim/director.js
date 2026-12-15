// The camera of the show: the views, the cuts and the Ride tracking, ported from
// blender/scenes/synth_borg/camera.py. Positions in world metres (float64), lens in mm on the 36 mm sensor, roll in rad.
// The camera looks from `eye` at `aim`, Y up towards world z, then turns by `roll` about the view axis
// (runtime.py:177-179). The Director reads the simulation state after the last fixed step, as Display.frame does
// (runtime.py:169-177): it gets the same `dt` as Fabric.advance, just after it.
import { PyRandom, hypot, mod, round } from "./python.js";
import { RADIUS, project, unproject } from "./survey.js";

export const SHOTS = ["Director", "Orbit", "Approach", "Night Exchange", "Ride", "Street", "Platform", "Swarm",
  "Skyline", "Power grid"]; // camera.py:12
const STATION = "stop:night_exchange"; // camera.py:5, fabric.EXCHANGE
const TERMINAL = [120, -120]; // camera.py:9, exchange.CENTRE
const GROUND = 75.75; // camera.py:10, transfer.GROUND
const WAKE = 100; // fabric.py wake length
const CHOICES = [1, 3, 4, 4, 5, 7, 8, 9]; // camera.py:140, in this order

const copysign = (x, y) => (y < 0 || Object.is(y, -0) ? -Math.abs(x) : Math.abs(x));
const RAD = Math.PI / 180; // math.radians: x * (pi / 180)

export function ease(x) { // camera.py:15-17
  x = Math.max(0, Math.min(1, x));
  return x * x * (3 - 2 * x);
}

// The two marks of the city that the views use, from the section of the city package (section.json, survey metres):
// the highest tower core (camera.py:62, `towers()` are the `core:` volumes; max keeps the first of equal tops) and the
// roof of the Exchange ward (camera.py:40, `wards()[EXCHANGE].lid`, the volume `roof:0,0:0`).
export function cityMarks(section) {
  const { id, box } = section.volumes;
  const volume = (k) => { const [x, y, bottom, width, depth, top] = box[k]; return { id: id[k], x, y, bottom, width, depth, top }; };
  let peak = null, market = null;
  for (let k = 0; k < id.length; k++) {
    if (id[k].startsWith("core:") && (!peak || box[k][5] > peak.top)) peak = volume(k);
    if (id[k] === "roof:0,0:0") market = volume(k);
  }
  if (!peak || !market) throw new Error("section has no core or no roof:0,0:0");
  return { peak, market };
}

// The Approach, from orbit (q = 1) to Night Exchange (q = 0). camera.py:20-28.
export function descent(q, t = 0) {
  const h = 63 * Math.exp(q * 6.16);
  const turn = ease((h - 660) / 5700);
  const low = project(-282 - h * 0.36, 2, h + 8);
  const far = [-282 - h * 0.36, 2 - h * 0.361 * turn, h + 8];
  const eye = low.map((a, k) => a + (far[k] - a) * turn);
  const home = project(120, -83, 143);
  const aim = [home[0], home[1], home[2] - RADIUS * ease((h - 2900) / 22800)];
  return pose(eye, aim, 27.2, 0.043 * Math.sin(t * 0.12) * (1 - q));
}

const pose = (eye, aim, lens, roll) => ({ eye, aim, lens, roll });

// The held views 1 and 3 to 9. camera.py:31-70.
function shot(which, t, fabric, marks) {
  const u = t * 0.084;
  if (which === 1) {
    const a = t * 0.033 - 0.64;
    return pose([20400 * Math.sin(a), -20400 * Math.cos(a), 30800 + 1210 * Math.sin(u * 0.67)],
      [910, -275, -RADIUS + 140], 25.5, 0.132 * Math.sin(u * 0.41));
  }
  if (which === 3) {
    const market = marks.market;
    const [x, y] = TERMINAL;
    const angle = (-67 + 9 * Math.sin(u)) * RAD;
    const radius = 0.68 * hypot(market.x - x, market.y - y);
    const eye = project(x + radius * Math.sin(angle), y + radius * Math.cos(angle), GROUND + 0.35 * (market.top - GROUND));
    const platform = fabric.traffic.stops.get(STATION);
    const face = market.width * 0.22;
    const aim = project(x + face * Math.sin(angle), y + 0.19 * (platform.y - y) + face * Math.cos(angle), 0.515 * market.top);
    return pose(eye, aim, 16, 0.014 * Math.cos(0.68 * u));
  }
  if (which === 5)
    return pose(project(-147 + 39 * Math.sin(u * 0.79), -21.9 - 2.6 * Math.sin(u), 2.25 + 0.72 * Math.cos(u)),
      project(-55, -13, 4.62 + 1.3 * Math.sin(u * 0.64)), 28, -0.008);
  if (which === 6)
    return pose(project(144 + 3.2 * Math.cos(u), -39.6 + 1.8 * Math.sin(u), 78.14 + 0.25 * Math.cos(u * 0.83)),
      project(123, -30.8, 77.84), 29, 0.013 * Math.cos(u));
  if (which === 7) return swarm(u, fabric);
  const peak = marks.peak;
  if (which === 8) {
    const height = peak.top;
    const a = 1.03 + 0.29 * Math.sin(0.46 * u);
    const reach = height * (0.51 + 0.06 * Math.sin(0.18 * u));
    const rise = height - peak.bottom;
    return pose(project(peak.x + reach * Math.cos(a), peak.y + reach * Math.sin(a), peak.bottom + rise * (0.59 + 0.053 * Math.cos(u * 0.31))),
      project(peak.x, peak.y, peak.bottom + rise * 0.69), 41, 0.012 * Math.cos(u * 0.2));
  }
  return pose(project(120 + 526 * Math.cos(u * 0.41), -61, peak.top + 607 + 292 * Math.cos(u * 0.38)),
    project(116, -24, 0), 34, 0.12 * Math.sin(u * 0.2));
}

// The Swarm view follows the wake of flock 0. camera.py:53-61.
function swarm(u, fabric) {
  const wake = (k) => { const i = mod(k, WAKE) * 3; return project(fabric.wake[i], fabric.wake[i + 1], fabric.wake[i + 2]); };
  const centre = wake(fabric.head - 19);
  const front = wake(fabric.head), back = wake(fabric.head - 44);
  const path = [front[0] - back[0], front[1] - back[1], 0];
  const length = Math.max(0.01, Math.sqrt(path[0] * path[0] + path[1] * path[1]));
  path[0] /= length; path[1] /= length;
  const side = [-path[1], path[0], 0];
  const back_ = 54 + 12 * Math.cos(1.9 * u), across = 12 * Math.sin(2.1 * u), lift = [0, 0, 32 + 5 * Math.sin(u)];
  const eye = centre.map((c, k) => c - path[k] * back_ + side[k] * across + lift[k]);
  return pose(eye, centre.map((c, k) => c + path[k] * 4), 29, 0.052 * Math.sin(2 * u));
}

export class Director {
  // `marks` from cityMarks(section). The random numbers are those of Random(seed ^ 11209) (camera.py:75).
  constructor(seed, marks) {
    this.marks = marks;
    this.rng = new PyRandom((seed ^ 11209) >>> 0);
    this.time = this.age = 0;
    this.which = 3;
    this.mode = 0;
    this.length = 8;
    this.height = 0.3;
    this.following = null;
    this.rig = new Float64Array(8);
    this.velocity = new Float64Array(8);
    this.name = SHOTS[3];
  }

  // The Ride: a spring rig behind one vehicle that keeps out of the blocks. camera.py:84-119.
  follow(dt, car) {
    const t = this.time;
    const a = car.heading;
    const load = car.load / Math.max(1, car.capacity);
    const accel = car.acceleration ?? 0;
    const mass = (car.mass_kg ?? 8000) / 8000;
    const distance = car.length * 1.28 + 9.3 + car.speed * 0.21 + accel * 0.38;
    const side = 5.5 * Math.sin(0.21 * t) + 3.5 + car.bank * 9.6;
    const anchor = project(car.x, car.y, car.h);
    const lead = project(car.x + Math.cos(a) * 6, car.y + Math.sin(a) * 6, car.h);
    const yaw = Math.atan2(lead[1] - anchor[1], lead[0] - anchor[0]);
    const along = [Math.cos(yaw), Math.sin(yaw), 0];
    const cross = [-Math.sin(yaw), Math.cos(yaw), 0];
    const height = 4.7 + 0.11 * car.speed + 1.6 * Math.cos(t * 0.217) + 0.55 * load;
    const ahead = 2 + car.speed * 0.16, rise = [0, 0, height], up = [0, 0, 1.2 + 0.19 * car.pitch];
    const desired = new Float64Array(8);
    for (let k = 0; k < 3; k++) {
      desired[k] = anchor[k] - distance * along[k] + side * cross[k] + rise[k];
      desired[k + 3] = anchor[k] + along[k] * ahead + cross[k] * car.bank * 8 + up[k];
    }
    desired[6] = 34.6;
    desired[7] = 0.28 * car.bank + 0.013 * Math.sin(t * 0.4);
    if (this.following !== car.id) {
      this.following = car.id;
      this.rig.set(desired);
      this.velocity.fill(0);
    }
    const rate = 5.35 / (1 + 0.085 * Math.min(5, mass));
    const omega = [rate, rate, 4.7, 8.4, 8.4, 7.6, 2.18, 3.26];
    const steps = Math.max(1, Math.ceil(dt * 90));
    for (let n = 0; n < steps; n++) {
      for (let k = 0; k < 8; k++) {
        const force = omega[k] * omega[k] * (desired[k] - this.rig[k]) - 1.92 * omega[k] * this.velocity[k];
        this.velocity[k] += force * dt / steps;
      }
      for (let k = 0; k < 8; k++) this.rig[k] += this.velocity[k] * dt / steps;
    }
    let [x, y, h] = unproject(this.rig.subarray(0, 3));
    const dx = x - round(x / 240) * 240;
    const dy = y - round(y / 240) * 240;
    const p = Math.abs(dx) - 18, q = Math.abs(dy) - 18;
    if (Math.min(p, q) > 0) {
      x -= copysign(p * p / (p + 5) * ease(q / 10) * ease(1 + (q - p) / 28), dx);
      y -= copysign(q * q / (q + 5) * ease(p / 10) * ease(1 + (p - q) / 28), dy);
    }
    return pose(project(x, y, Math.max(4.8, h)), [this.rig[3], this.rig[4], this.rig[5]], this.rig[6], this.rig[7]);
  }

  // One picture update, after fabric.advance(dt, c). `c` holds the control values by name without `/vj/`.
  // Returns { eye, aim, lens, roll }; `this.name` is the entry of SHOTS on screen. camera.py:121-152.
  frame(dt, fabric, c = {}) {
    const get = (key, fallback) => (key in c ? c[key] : fallback);
    const elapsed = dt;
    const mode = Math.trunc(get("city_view", 0));
    dt *= 0.45 + 2.2 * get("cam_speed", 0.25);
    this.time += dt;
    this.age += dt;
    if (mode !== this.mode) {
      this.which = mode || 3;
      this.age = 0;
      this.mode = mode;
      if (mode === 2) this.height = get("height", 0.3);
      this.length = this.rng.uniform(7, 12);
    }
    if (!mode && this.age >= this.length) {
      const old = this.which;
      const rider = fabric.traffic.vehicles[0];
      if (old === 1) this.which = 2;
      else if (rider.destination === STATION && (rider.state === "approach" || rider.state === "dwell") && old !== 6) this.which = 6;
      else if (old === 3 && rider.destination === STATION) this.which = 4;
      else if (fabric.tear > 0.38 && old !== 7) this.which = 7;
      else this.which = this.rng.choice(CHOICES.filter((i) => i !== old));
      this.length = this.which === 2 ? 23 : this.rng.uniform(6, 12);
      this.age = 0;
    }
    this.name = SHOTS[this.which];
    if (this.which === 4) return this.follow(elapsed, fabric.traffic.vehicles[Math.trunc(get("rider", 0))]);
    this.following = null;
    if (this.which === 2) {
      if (!mode) return descent(1 - ease(this.age / this.length), this.time);
      this.height += (get("height", 0.3) - this.height) * (1 - Math.exp(-dt * 1.8));
      return descent(this.height, this.time);
    }
    return shot(this.which, this.time, fabric, this.marks);
  }
}
