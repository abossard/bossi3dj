// The light, traffic and passenger state of the inhabited night, ported from
// blender/scenes/synth_borg/fabric.py. Fixed step of 1/30 s; vehicle positions interpolated for a picture time.
// float32 arrays and NumPy 2 scalar rules as in project/simulation-core/proof/TRACE.md.
import { Heap, PyRandom, TAU, f32, hypot, mod, numpyUniform, round } from "./python.js";
import { BLOCK, NODES, Traffic, column, junction, link, row } from "./traffic.js";
import { DURATION, journey } from "./transfer.js";

export const WORLD = 1979;
export const EXCHANGE = "stop:night_exchange";
export const STEP = 1 / 30;
const SIDE = 17;
const FLOCKS = 12, WAKE = 100, MOTES = 128;
const CIRCUITS = ["amber_windows", "cool_windows", "street", "vehicle", "swarm"];
const PULSES = [[0, 0], [1, 0], [-1, 0], [0, 2], [-2, -1], [2, 1]];
const FEED_DECAY = [0.72, 1.36, 2.24].map((rate) => f32(Math.exp(f32(f32(-STEP) * f32(rate)))));

const get = (c, key, fallback) => (key in c ? c[key] : fallback);
const clampNode = (v) => Math.max(-8, Math.min(8, round(v / BLOCK)));
export const node = (x, y) => [clampNode(x), clampNode(y)];
const sector = ([i, j]) => `junction:${i},${j}`;
const cell = ([i, j]) => (j + 8) * SIDE + (i + 8); // field[y + 8, x + 8]
const waveLess = (a, b) => a[0] !== b[0] ? a[0] < b[0] : a[1] !== b[1] ? a[1] < b[1]
  : a[2] !== b[2] ? a[2] < b[2] : a[3] !== b[3] ? a[3] < b[3] : a[4] < b[4];

export class Fabric {
  constructor(seed = Math.floor(Math.random() * 2 ** 32), count = 144) {
    this.seed = seed;
    this.rng = new PyRandom(seed);
    this.traffic = new Traffic(seed, count);
    this.ticks = 0;
    this.time = this.rest = this.charge = this.flash = this.shock = this.tear = 0;
    this.serial = 0;
    this.next_pulse = 2 + this.rng.random() * 3;
    this.sources = new Map();
    this.circuits = new Map();
    this.power_rng = new PyRandom((seed ^ 74359) >>> 0); // Python seed ^ 74359 for a seed below 2^32
    this.last_circuit = null;
    this.current = new Float32Array(SIDE * SIDE * 3);
    this.feed = new Float32Array(SIDE * SIDE * 3);
    this.traction = new Float32Array(count);
    this.drive = new Float32Array(count);
    this.heat = new Float32Array(count);
    this.flock_boost = 0;
    this.queue = new Heap(waveLess);
    this.events = [];
    this.subscribers = new Map();
    this.totals = {};
    this.wavefront = [];
    this.transfers = [];
    this.last_arrival = {};
    this.passenger = null;
    this.train = null;
    this.trip_at = -DURATION;
    this.trip_phase = null;
    this.neighbours = NODES.map((exits) => [...exits]);
    this.impedance = new Map();
    this.neighbours.forEach((exits, p) => {
      for (const q of exits) this.impedance.set(link(p, q), this.rng.uniform(0.75, 1.24));
    });
    this.field = new Float32Array(SIDE * SIDE * 4);
    this.floor = new Float32Array(SIDE * SIDE);
    for (let k = 0; k < SIDE * SIDE; k++) {
      this.floor[k] = this.rng.uniform(0.025, 0.13);
      this.field[k * 4 + 1] = this.floor[k];
      this.field[k * 4 + 3] = 1;
    }
    this.effects = [];
    this.flocks = [];
    for (let i = 0; i < FLOCKS; i++) {
      const p = i ? junction(this.rng.randint(-3, 3), this.rng.randint(-2, 2)) : junction(-2, 0);
      const q = i ? this.rng.choice(this.neighbours[p]) : junction(-1, 0);
      this.flocks.push([p, q, this.rng.random(), this.rng.random() * TAU]);
    }
    this.wake = new Float32Array(FLOCKS * WAKE * 3);
    this.head = 0;
    this.noise = Float32Array.from(numpyUniform(seed, FLOCKS * MOTES * 4));
    this.air_velocity = new Float64Array(FLOCKS * 3);
    this.order = new Int32Array(FLOCKS * MOTES);
    for (let k = 0; k < this.order.length; k++)
      this.order[k] = Math.trunc(f32(f32(Math.pow(this.noise[k * 4], f32(1.38))) * 93));
    this.swarm = new Float32Array(FLOCKS * MOTES * 3);
    this.phase = this.scatter = 0;
    for (let n = 0; n < 100; n++) this.flock(STEP, 0.35);
    this.cloud(0.35);
    const fleet = this.traffic.vehicles;
    this.before = new Float64Array(fleet.length * 3);
    this.after = new Float64Array(fleet.length * 3);
    this.sample(this.after);
    this.before.set(this.after);
  }

  subscribe(kind, callback) {
    if (!this.subscribers.has(kind)) this.subscribers.set(kind, []);
    this.subscribers.get(kind).push(callback);
    return () => {
      const list = this.subscribers.get(kind);
      list.splice(list.indexOf(callback), 1);
    };
  }

  emit(kind, source, location, payload) {
    const event = { version: 1, kind, time: this.time, source, location: [...location], payload };
    this.events.push(event);
    if (this.events.length > 192) this.events.shift();
    this.totals[kind] = (this.totals[kind] ?? 0) + 1;
    for (const topic of [kind, "*"]) for (const callback of [...(this.subscribers.get(topic) ?? [])]) callback(event);
    return event;
  }

  signal(p = [0, 0], strength = 1, cause = "signal", circuit = null, rider = null) {
    if (circuit === null) {
      const choices = cause !== "arrival" ? [0, 1, 2, 3, 4] : [0, 2, 3];
      const options = choices.filter((k) => k !== this.last_circuit);
      circuit = this.power_rng.choices(options,
        options.map((k) => 1 + (k === 0 ? this.charge : 0) + (k === 2 ? this.tear : 0)));
    }
    this.last_circuit = circuit;
    let target = sector(p);
    let location = [p[0] * BLOCK, p[1] * BLOCK, 0];
    if (circuit === 3) {
      const fleet = this.traffic.vehicles;
      let index = rider;
      if (index === null) {
        let best = Infinity;
        fleet.forEach((v, i) => {
          const d = hypot(v.x - location[0], v.y - location[1]);
          if (d < best) { best = d; index = i; }
        });
      }
      const car = fleet[index];
      this.traction[index] = Math.max(this.traction[index], strength);
      target = car.id;
      location = [car.x, car.y, car.h];
    } else if (circuit === 4) {
      this.flock_boost = Math.max(this.flock_boost, strength);
      target = "flock:0";
      location = [...this.wake.subarray(this.head * 3, this.head * 3 + 3)];
    }
    this.serial += 1;
    const ident = this.serial;
    const at = junction(...p);
    this.sources.set(ident, new Set([at]));
    this.circuits.set(ident, circuit);
    this.wavefront = [...this.wavefront, [this.time, p, strength]].slice(-8);
    this.emit("signal", sector(p), location, { wave: ident, strength, cause, circuit: CIRCUITS[circuit], recipient: target });
    this.queue.push([this.time, ident, at, strength, 0]);
    return [target, location];
  }

  cue(key, level = 1, focus = EXCHANGE, rider = null) {
    const station = this.traffic.stops.get(focus) ?? this.traffic.stops.get(EXCHANGE);
    const p = node(station.x, station.y);
    if (key === "disrupt") {
      this.traffic.disturb(level);
      this.tear = Math.max(this.tear, level);
      this.signal(p, 0.93 * level, "diversion", 2);
    } else if (key === "shock" || key === "hit" || key === "signal") {
      const [recipient, location] = this.signal(p, level, key, null, rider);
      if (key !== "hit") {
        this.shock = Math.max(this.shock, level);
        if (recipient.startsWith("vehicle:") || recipient === "flock:0") this.effect("particles", recipient, location, level);
      }
    }
  }

  effect(kind, source, location, amount) {
    if (!["particles", "impact", "explosion", "shot"].includes(kind)) throw new Error(kind);
    const level = Math.min(1, Math.max(0, amount));
    this.effects = [...this.effects.slice(-7), [this.time, kind, [...location], level]];
    return this.emit(kind, source, location, { strength: level });
  }

  wave(resonance) {
    const field = this.field;
    while (this.queue.size && this.queue.peek()[0] <= this.time) {
      const [when, ident, p, strength, hops] = this.queue.pop();
      const x = column(p), y = row(p);
      const k = cell([x, y]) * 4;
      field[k] = Math.min(1, f32(field[k] + f32(f32(strength) * f32(1 - f32(f32(0.54) * field[k + 2])))));
      field[k + 1] = Math.min(1, f32(field[k + 1] + f32(0.37 * strength)));
      field[k + 2] = Math.min(1, f32(field[k + 2] + f32(0.76 * strength)));
      const circuit = this.circuits.get(ident);
      if (circuit < 3) {
        const c = cell([x, y]) * 3 + circuit;
        this.feed[c] = Math.min(1, f32(this.feed[c] + f32(strength)));
      }
      this.emit("pulse", sector([x, y]), [x * BLOCK, y * BLOCK, 0], { wave: ident, hops, strength, circuit: CIRCUITS[circuit] });
      if (hops >= 12 || strength < 0.056) continue;
      const reached = this.sources.get(ident);
      for (const q of this.neighbours[p]) {
        if (reached.has(q) || this.traffic.closed.has(link(p, q))) continue;
        reached.add(q);
        const r = this.impedance.get(link(p, q));
        const delay = (0.49 - 0.27 * resonance) * r * (y === row(q) && row(q) === 0 ? 0.69 : 1);
        const energy = strength * (0.618 + 0.319 * resonance) * Math.min(1.08, 1.13 - 0.15 * r);
        if (circuit === 2) {
          this.transfers.push([p, q, when, delay, energy]);
          if (this.transfers.length > 160) this.transfers.shift();
        }
        this.queue.push([when + delay, ident, q, energy, hops + 1]);
      }
    }
    if (this.sources.size > 32) {
      const active = new Set(this.queue.items.map((item) => item[1]));
      for (const key of [...this.sources.keys()]) if (!active.has(key)) this.sources.delete(key);
      const circuits = new Map();
      for (const key of active) circuits.set(key, this.circuits.get(key));
      this.circuits = circuits;
    }
  }

  flock(dt, energy) {
    this.head = dt ? (this.head + 1) % WAKE : 0;
    const closed = this.traffic.closed;
    const field = this.field;
    const preference = (r) => {
      const ri = column(r), rj = row(r);
      const mass = field[cell([ri, rj]) * 4];
      let w = f32(f32(0.3) + f32(3.5 * mass));
      w = f32(w + f32(1.7 / (1 + ri * ri + rj * rj)));
      return rj === 0 ? f32(w + f32(0.58)) : w;
    };
    this.flocks.forEach((group, i) => {
      let [p, q, t, offset] = group;
      t += dt * (0.225 + 0.055 * (i % 4) + 0.52 * energy + 0.28 * this.tear);
      if (t >= 1) {
        let options = this.neighbours[q].filter((r) => r !== p && !closed.has(link(q, r)));
        if (!options.length) options = this.neighbours[q].filter((r) => !closed.has(link(q, r)));
        if (options.length) {
          [p, q] = [q, this.rng.choices(options, options.map(preference), true)];
          t -= 1;
        } else {
          t = 1;
        }
      }
      group[0] = p; group[1] = q; group[2] = t;
      const target = [(column(p) + (column(q) - column(p)) * t) * BLOCK, (row(p) + (row(q) - row(p)) * t) * BLOCK,
        (i < 3 ? 384 : 112) + 17 * Math.sin(offset + this.time * 0.69) + 5 * (i % 3)];
      const last = (i * WAKE + mod(this.head - 1, WAKE)) * 3;
      const now = (i * WAKE + this.head) * 3;
      if (this.wake[last + 2] === 0) {
        for (let k = 0; k < 3; k++) this.wake[now + k] = target[k];
      } else {
        const omega = i < 3 ? 8.5 : 13;
        for (let k = 0; k < 3; k++) {
          const v = i * 3 + k;
          const l = this.wake[last + k];
          this.air_velocity[v] += (omega * omega * (target[k] - l) - 2 * omega * this.air_velocity[v]) * dt;
          this.wake[now + k] = l + this.air_velocity[v] * dt;
        }
      }
    });
  }

  cloud(energy) {
    const { noise, swarm, wake } = this;
    const spread = f32(4.7 + energy * 7 + 9.5 * this.scatter);
    const phase0 = f32(this.phase), time2 = f32(this.time * 2);
    const split = Math.min(1, 1.55 * (this.scatter * this.scatter));
    for (let i = 0; i < FLOCKS; i++) {
      for (let j = 0; j < MOTES; j++) {
        const m = i * MOTES + j, n = m * 4, s = m * 3;
        const phase = f32(phase0 + f32(noise[n + 1] * f32(TAU)));
        const wobble = f32(1 + f32(f32(0.21) * f32(Math.sin(f32(time2 + f32(noise[n] * 11))))));
        const radial = f32(f32(f32(Math.pow(noise[n + 2], f32(0.62))) * spread) * wobble);
        const w = (i * WAKE + mod(this.head - this.order[m], WAKE)) * 3;
        swarm[s] = f32(wake[w] + f32(radial * f32(Math.cos(f32(phase * f32(1.17))))));
        swarm[s + 1] = f32(wake[w + 1] + f32(radial * f32(Math.sin(f32(phase * f32(0.86))))));
        swarm[s + 2] = f32(wake[w + 2] + f32(f32(radial * f32(Math.sin(f32(phase + f32(noise[n] * 8))))) * f32(0.61)));
        if (i < 3) {
          const half = (j % 2 ? 1 : -1) * split;
          swarm[s + 2] = f32(swarm[s + 2] + half * 15);
          swarm[s] = f32(swarm[s] + half * 8);
        }
      }
    }
  }

  sample(out) {
    this.traffic.vehicles.forEach((v, k) => {
      out[k * 3] = v.x;
      out[k * 3 + 1] = v.y;
      out[k * 3 + 2] = v.h;
    });
  }

  // Collects dt and makes the fixed steps that fit, as Fabric.advance. A picture time between
  // two steps shows the vehicles between them (vehiclePositions).
  advance(dt, c = {}) {
    this.rest += dt;
    const resonance = get(c, "resonance", 0.61);
    const energy = get(c, "energy", 0.3);
    while (this.rest + 1e-10 >= STEP) {
      this.before.set(this.after);
      this.step(c, resonance, energy);
      this.sample(this.after);
    }
    this.effects = this.effects.filter((e) => this.time - e[0] < 3.8);
    while (this.transfers.length && this.time - this.transfers[0][2] > 0.68) this.transfers.shift();
    this.cloud(this.charge);
  }

  step(c, resonance, energy) {
    const traffic = this.traffic, field = this.field;
    this.rest -= STEP;
    this.ticks += 1;
    this.time = this.ticks * STEP;
    const speed = 0.34 + 1.41 * get(c, "traffic", 0.47);
    const age = this.time - this.trip_at;
    if (this.train && age < 11) {
      const remaining = traffic.time + (11 - age) * speed;
      this.train.departure_at = Math.max(this.train.departure_at, remaining);
    }
    traffic.advance(STEP * speed);
    this.flock_boost *= Math.exp(-STEP * 1.41);
    this.flash += (this.flock_boost - this.flash) * 0.32;
    const traction = f32(Math.exp(-STEP * 1.7));
    const settle = f32(1 - Math.exp(-STEP / 1.15));
    for (let k = 0; k < this.traction.length; k++) {
      this.traction[k] = f32(this.traction[k] * traction);
      this.drive[k] = f32(this.drive[k] + f32(f32(this.traction[k] - this.drive[k]) * f32(0.39)));
      this.heat[k] = f32(this.heat[k] + f32(f32(this.drive[k] - this.heat[k]) * settle));
    }
    for (let k = 0; k < this.feed.length; k++) {
      this.feed[k] = f32(this.feed[k] * FEED_DECAY[k % 3]);
      this.current[k] = f32(this.current[k] + f32(f32(this.feed[k] - this.current[k]) * f32(0.33)));
    }
    this.shock *= Math.exp(-STEP * 2.2);
    this.tear *= Math.exp(-STEP * 0.23);
    const fade = f32(Math.exp(-STEP * 2.83));
    const recall = f32(1 - Math.exp(-STEP / (1.6 + 12 * get(c, "memory", 0.64))));
    const cool = f32(Math.exp(-STEP * 0.87));
    for (let k = 0; k < SIDE * SIDE; k++) {
      field[k * 4] = f32(field[k * 4] * fade);
      field[k * 4 + 1] = f32(field[k * 4 + 1] + f32(f32(this.floor[k] - field[k * 4 + 1]) * recall));
      field[k * 4 + 2] = f32(field[k * 4 + 2] * cool);
    }
    for (const event of traffic.drainEvents()) {
      const kind = event.kind;
      if (kind === "arrival" && event.payload.stop === EXCHANGE && event.payload.unloaded
          && this.time - this.trip_at >= DURATION) {
        this.train = traffic.vehicles.find((car) => car.id === event.source);
        this.trip_at = this.time;
        this.train.departure_at = Math.max(this.train.departure_at, traffic.time + 11 * speed);
        event.payload.departure_at = this.train.departure_at;
      }
      this.emit(kind, event.source, event.location, event.payload);
      if (kind === "arrival") {
        const stop = traffic.stops.get(event.payload.stop);
        this.last_arrival[stop.id] = this.time;
        const p = node(stop.x, stop.y);
        const k = cell(p) * 4 + 1;
        field[k] = Math.min(1, f32(field[k] + f32(0.27)));
        if (stop.kind === "transit") this.signal(p, 0.47, "arrival");
      }
    }
    if (this.train) {
      this.passenger = journey(this.time - this.trip_at);
      const [phase, position] = this.passenger;
      if (phase !== this.trip_phase) {
        this.trip_phase = phase;
        this.emit("transfer", "passenger:exchange", position, { vehicle: this.train.id, phase });
      }
    }
    const drive = Math.min(1, 0.13 + 0.49 * get(c, "bass", 0) + 0.37 * energy + 0.22 * get(c, "level", 0.5));
    this.charge += (drive - this.charge) * (1 - Math.exp(-STEP * 1.84));
    if (this.time >= this.next_pulse) {
      const p = this.rng.choice(PULSES);
      this.signal(p, 0.18 + 0.49 * this.charge, "circulation");
      this.next_pulse = this.time + this.rng.uniform(3.2, 6.4) / (1 + this.charge);
    }
    this.wave(resonance);
    this.scatter += (this.tear - this.scatter) * 0.094;
    this.phase += STEP * (1.04 + this.charge + this.flash * 0.61);
    this.flock(STEP, energy + this.flash * 0.57);
  }

  // Vehicle positions x, y, h for the picture time: between the last two steps, by the time
  // that waits in rest. The picture shows the city one step (1/30 s) after the simulation.
  vehiclePositions(out = new Float64Array(this.after.length)) {
    const a = Math.min(1, Math.max(0, this.rest / STEP));
    for (let k = 0; k < out.length; k++) out[k] = this.before[k] + (this.after[k] - this.before[k]) * a;
    return out;
  }
}
