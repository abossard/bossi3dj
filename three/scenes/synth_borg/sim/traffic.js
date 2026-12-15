// SYNTH-BORG traffic, ported from blender/scenes/synth_borg/traffic.py.
// Metres east, north and above the street. Headings turn left from east.
// A junction (i, j) is the number (i + 8) * 17 + (j + 8), a directed link (a, b) is a * 289 + b:
// both keep the order of the Python tuples, so the queues pop in the same order.
import { Heap, PyRandom, hypot, remainder } from "./python.js";

export const BLOCK = 240;
export const HALF = BLOCK / 2;
const CORNER = 46;
const EXIT = BLOCK - CORNER;
const GATE = EXIT - 11;
const HZ = 60;
const SIDE = 17;
const LINKS = SIDE * SIDE;

export const junction = (i, j) => (i + 8) * SIDE + (j + 8);
export const column = (n) => Math.floor(n / SIDE) - 8;
export const row = (n) => (n % SIDE) - 8;
export const link = (a, b) => a * LINKS + b;
const from = (e) => Math.floor(e / LINKS);
const to = (e) => e % LINKS;
export const pair = (e) => [[column(from(e)), row(from(e))], [column(to(e)), row(to(e))]];

const lane = (offset, altitude, berth, length, width, height, capacity, cruise, dwell, empty_kg, unit_kg, thrust_n,
  brake_n, lateral_n, drag) => ({ offset, altitude, berth, length, width, height, capacity, cruise, dwell, empty_kg,
  unit_kg, thrust_n, brake_n, lateral_n, drag });

// Dict order of traffic.py:37-42.
export const KINDS = ["ground", "car", "transit", "freight"];
export const LANES = {
  ground: lane(8, 1.2, 1.2, 8.8, 4.6, 2.4, 5, 18, 2.3, 2650, 85, 9900, 15800, 11400, 1.4),
  car: lane(11, 46, 36, 8.8, 4.6, 2.4, 5, 37, 2.8, 3750, 85, 23600, 35700, 17900, 3.7),
  transit: lane(15, 92, 78, 22, 8.5, 4.5, 86, 31, 4.7, 15700, 85, 80500, 148000, 74500, 10.5),
  freight: lane(19, 160, 143, 30, 13, 6, 28, 24, 6.4, 33000, 1250, 174000, 343000, 179000, 23),
};
const E = [1, 0], N = [0, 1], W = [-1, 0], S = [0, -1];

const STATIONS = {
  transit: [
    ["West Works", -3, 0, E], ["Night Exchange", 0, 0, E], ["East Locks", 3, 0, E],
    ["Reservoir", 5, 2, N], ["Dry Dock", 4, 4, W], ["Glass Market", 2, 1, S],
    ["Clock House", 1, 0, W], ["West Transfer", -2, 0, W], ["Garnet", -4, 0, S],
    ["Turbine Hall", -3, -2, N], ["Relay", 0, -1, N], ["Pale River", 0, 3, N],
    ["North Hospital", -2, 6, W], ["Crown", -6, 4, S], ["Old Terminal", -7, -5, E],
    ["Arc South", 0, -6, S], ["Stone Yard", 4, -5, E], ["Inlet", 7, -2, N],
  ],
  car: [
    ["Library", -1, 0, E], ["Salt Court", 1, 0, N], ["Canal", 0, 1, S],
    ["Foundry Gate", -2, 1, W], ["Archive", 0, -2, N], ["Market Steps", 2, 0, W],
    ["North Baths", 1, 4, W], ["High Street", -4, 3, S], ["Observatory", -6, 7, E],
    ["Crossing", -7, 0, E], ["Museum", -4, -3, W], ["Kiln", -5, -6, E],
    ["Pump House", 2, -5, S], ["Hearth", 4, -1, E], ["Copper Square", 5, -5, N],
    ["Sea Gate", 7, 0, W], ["Forum", 4, 3, N], ["East Terrace", 6, 6, S],
  ],
  freight: [
    ["Cold Store", 0, 0, S], ["Ore Shed", -1, 1, E], ["Depot", -3, 0, W],
    ["Yard Nine", 2, -1, N], ["Rope Works", 2, 0, E], ["Ash Silo", -1, -1, W],
    ["Salt Refinery", -7, -2, N], ["South Quarry", -4, -6, S], ["Air Terminal", 0, -5, E],
    ["Breakwater", 6, -6, W], ["Shipyard", 7, -3, S], ["Foundry", 5, 2, E],
    ["Condenser", 4, 6, W], ["Port Authority", 0, 7, S], ["North Yard", -7, 5, W],
  ],
  ground: [
    ["Toll", 0, 0, N], ["Court", 0, 0, W], ["Diner", -1, -1, N],
    ["Post Office", 1, -1, W], ["Trade Hall", 0, 2, E], ["Spiral", -3, 2, S],
    ["Terrace", -5, 0, E], ["Far Steps", -5, -4, N], ["Mill", 0, -3, W],
    ["Jetty", 3, -4, E], ["East Baths", 5, 0, S], ["Customs", 4, 2, E],
    ["Embassy", 2, 5, E], ["Park", 0, 4, S], ["Old Quarter", -4, 5, S],
  ],
};

const DISRUPTION = [[[-1, 0], [0, 0]], [[0, 0], [-1, 0]], [[0, -1], [0, 0]]]
  .map(([a, b]) => link(junction(...a), junction(...b)));

// traffic.py:96-106. Map order is the dict order of STATIONS.
export function makeStops() {
  const stations = new Map();
  for (const [kind, stops] of Object.entries(STATIONS)) {
    for (const [name, i, j, [dx, dy]] of stops) {
      const id = "stop:" + name.toLowerCase().replaceAll(" ", "_");
      const x = BLOCK * i + HALF * dx + 26 * dy;
      const y = BLOCK * j + HALF * dy - 26 * dx;
      stations.set(id, { id, name, kind, edge: link(junction(i, j), junction(i + dx, j + dy)), x, y,
        h: LANES[kind].berth, heading: Math.atan2(dy, dx), demand: 0.4 + 1.5 * Math.exp(-hypot(x, y) / 900),
        waiting: 0, arrivals: 0, departures: 0 });
    }
  }
  return stations;
}

// traffic.py:109-127: exits east, north, west, south; candidates in junction order; shuffled by Random(1980).
function streetPlan() {
  const nodes = [];
  for (let i = -8; i <= 8; i++)
    for (let j = -8; j <= 8; j++)
      nodes.push([E, N, W, S].filter(([a, b]) => Math.abs(i + a) <= 8 && Math.abs(j + b) <= 8)
        .map(([a, b]) => junction(i + a, j + b)));
  const kept = new Set([...makeStops().values()].map((s) => s.edge));
  for (let i = -4; i < 5; i++) kept.add(link(junction(i, 0), junction(i + 1, 0)));
  for (const j of [-1, 1]) for (const i of [-1, 0]) kept.add(link(junction(i, j), junction(i + 1, j)));
  for (const i of [-1, 0, 1]) for (const j of [-1, 0]) kept.add(link(junction(i, j), junction(i, j + 1)));
  const choices = [];
  nodes.forEach((exits, a) => {
    for (const b of exits) if (a < b && !kept.has(link(a, b)) && !kept.has(link(b, a))) choices.push([a, b]);
  });
  new PyRandom(1980).shuffle(choices);
  let remaining = Math.floor(nodes.reduce((sum, exits) => sum + exits.length, 0) / 8);
  for (const [a, b] of choices) {
    if (Math.min(nodes[a].length, nodes[b].length) > 2) {
      nodes[a].splice(nodes[a].indexOf(b), 1);
      nodes[b].splice(nodes[b].indexOf(a), 1);
      remaining -= 1;
      if (remaining === 0) break;
    }
  }
  return nodes;
}

export const NODES = streetPlan();
const laneKey = (kind, edge) => KINDS.indexOf(kind) * LINKS * LINKS + edge;
const pathLess = (x, y) => x[0] !== y[0] ? x[0] < y[0] : x[1] !== y[1] ? x[1] < y[1] : x[2] < y[2];

// traffic.py:134-161, A* over directed links.
function path(start, target, closed, loads, kind) {
  if (closed.has(target) && target !== start) return [];
  const queue = new Heap(pathLess);
  queue.push([0, 0, start]);
  const costs = new Map([[start, 0]]), previous = new Map();
  const ti = column(to(target)), tj = row(to(target));
  while (queue.size) {
    let [, cost, edge] = queue.pop();
    if (edge === target) {
      const out = [edge];
      while (edge !== start) {
        edge = previous.get(edge);
        out.push(edge);
      }
      return out.reverse();
    }
    if (cost > costs.get(edge)) continue;
    const a = from(edge), b = to(edge);
    const ai = column(a), aj = row(a), bi = column(b), bj = row(b);
    for (const c of NODES[b]) {
      const next = link(b, c);
      if (c === a || closed.has(next)) continue;
      const ci = column(c), cj = row(c);
      const turn = ai !== ci && aj !== cj;
      const main = (bi === ci && ci === 0) || (bj === cj && cj === 0);
      const step = cost + 10 + 6 * turn + (main ? 0 : 1) + 4 * (loads.get(laneKey(kind, next)) ?? 0);
      if (step < (costs.get(next) ?? 100000)) {
        costs.set(next, step);
        previous.set(next, edge);
        queue.push([step + 10 * (Math.abs(ti - ci) + Math.abs(tj - cj)), step, next]);
      }
    }
  }
  return [];
}

class Vehicle {
  constructor(number, origin, goal, route, progress, rng) {
    this.id = `vehicle:${String(number).padStart(4, "0")}`;
    this.kind = origin.kind;
    this.origin = origin.id;
    this.destination = goal.id;
    const lane = (this.lane = LANES[this.kind]);
    this.length = lane.length;
    this.width = lane.width;
    this.height = lane.height;
    this.empty_kg = lane.empty_kg;
    this.capacity = lane.capacity;
    this.radius = 0;
    this.load = rng.randint(1, lane.capacity);
    this.cruise = lane.cruise * rng.uniform(0.84, 1);
    this.gap = this.length * 1.7 + 5;
    this.gate = GATE - Math.max(0, this.length - 19) * 2;
    this.progress = progress;
    this.speed = Math.min(this.cruise * 0.63, Math.sqrt(1.45 * this.brake * (this.gate - progress)));
    this.heading = this.bank = this.acceleration = 0;
    this.state = "cruise";
    this.wait = this.departure_at = 0;
    this.reserved = this.departing = this.blocked = false;
    this.plan(route);
    this.pose();
  }

  get load() { return this._load; }

  set load(units) {
    this._load = units;
    this.payload_kg = units * this.lane.unit_kg;
    this.mass_kg = this.empty_kg + this.payload_kg;
    this.brake = this.lane.brake_n / this.mass_kg;
    this.jerk = 1.86 * this.brake;
    this.response = 1 - Math.exp(-5.2 * this.empty_kg / this.mass_kg / HZ);
    this.lateral = this.lane.lateral_n / this.mass_kg;
    this.turn_limit = Math.sqrt(this.lateral * this.radius);
  }

  plan(route) {
    this.route = route;
    this.edge = route[0];
    const a = from(this.edge), b = to(this.edge);
    this.dx = column(b) - column(a);
    this.dy = row(b) - row(a);
    this.key = laneKey(this.kind, this.edge);
    this.junction = KINDS.indexOf(this.kind) * LINKS + b;
    this.turn = 0;
    if (route.length > 1) {
      const c = to(route[1]);
      this.turn = this.dx * (row(c) - row(b)) - this.dy * (column(c) - column(b));
    }
    this.radius = CORNER + this.turn * this.lane.offset;
    this.crossing = this.turn ? Math.PI * this.radius / 2 : 2 * CORNER;
    this.turn_limit = this.turn ? Math.sqrt(this.lateral * this.radius) : this.cruise;
  }

  drive(gap) {
    const speed = this.speed;
    const drag = this.lane.drag * speed * speed;
    const service = this.brake * 0.81;
    const stopSpeed = Math.sqrt(2 * service * gap + (0.18 * service) * (0.18 * service));
    let demand = Math.min(3 * (this.cruise - speed), 3 * (stopSpeed - 0.18 * service - speed)
      - service * speed / stopSpeed);
    if (this.turn && this.reserved) {
      const runway = Math.max(0, EXIT - this.progress - speed * 0.35);
      const limit = Math.sqrt(this.turn_limit * this.turn_limit + 2 * service * runway);
      demand = Math.min(demand, 3 * (limit - speed));
    }
    const thrust = Math.min(this.lane.thrust_n, Math.max(-this.lane.brake_n, demand * this.mass_kg + drag));
    const change = (thrust - drag) / this.mass_kg - this.acceleration;
    this.acceleration += Math.min(this.jerk / HZ, Math.max(-this.jerk / HZ, change));
    this.speed = Math.max(0, Math.min(this.cruise, speed + this.acceleration / HZ));
    if (gap < 0.003 && this.speed < 0.015) {
      this.progress += gap;
      this.speed = this.acceleration = 0;
    } else {
      this.progress += Math.min(gap, (speed + this.speed) / (2 * HZ * Math.sqrt(1 + this.slope)));
    }
  }

  pose() {
    const p = this.progress, dx = this.dx, dy = this.dy;
    const lane = this.lane;
    let offset = lane.offset;
    this.h = lane.altitude;
    this.pitch = this.slope = 0;
    let along = p, angle = 0, lateral = 0;
    if (p > EXIT && this.turn) {
      angle = this.turn * (p - EXIT) / this.radius;
      along = EXIT + this.radius * Math.abs(Math.sin(angle));
      offset -= this.turn * this.radius * (1 - Math.cos(angle));
    } else if (this.departing || (this.route.length === 1 && !this.blocked)) {
      const u = (p - CORNER) * Math.PI / (HALF - CORNER);
      const blend = (1 - Math.cos(u)) / 2;
      const rate = Math.sin(u) * Math.PI / (2 * (HALF - CORNER));
      offset += (26 - offset) * blend;
      this.h += (lane.berth - this.h) * blend;
      const side = (26 - lane.offset) * rate;
      const up = (lane.berth - lane.altitude) * rate;
      angle = -Math.atan2(side, 1);
      this.slope = side * side + up * up;
      this.pitch = Math.atan2(up, Math.sqrt(1 + side * side));
      const k = Math.PI / (HALF - CORNER);
      lateral = -(26 - lane.offset) * Math.cos(u) * (k * k) * 0.5 * (this.speed * this.speed);
    }
    if (this.turn && this.reserved) {
      const rollIn = Math.min(1, Math.max(0, 0.65 + (p - EXIT) / 10));
      const rollOut = Math.min(1, Math.max(0, (EXIT + this.crossing - p) / 10));
      lateral = this.turn * (this.speed * this.speed) / this.radius * rollIn * rollOut;
    }
    if (this.kind !== "ground") {
      const target = -Math.atan2(Math.max(-this.lateral, Math.min(this.lateral, lateral)), 9.81);
      this.bank += (target - this.bank) * this.response;
      this.pitch -= 0.32 * Math.atan2(this.acceleration, 9.81);
    }
    this.heading += remainder(Math.atan2(dy, dx) + angle - this.heading, 2 * Math.PI);
    this.x = BLOCK * column(from(this.edge)) + dx * along + dy * offset;
    this.y = BLOCK * row(from(this.edge)) + dy * along - dx * offset;
  }
}

const remove = (list, item) => list.splice(list.indexOf(item), 1);

export class Traffic {
  constructor(seed = 1, count = 160) {
    this.rng = new PyRandom(seed);
    this.stops = makeStops();
    this.vehicles = [];
    this.lanes = new Map();
    this.junctions = new Map();
    this.requests = new Map();
    this.orders = new Map([...this.stops.keys()].map((key) => [key, 0]));
    this.loads = new Map();
    this.events = [];
    this.disturbed = new Map();
    this.closed = new Set();
    this.ticks = 0;
    this.remainder = this.time = this.activity = 0;
    this.sites = Object.fromEntries(KINDS.map((kind) => [kind, [...this.stops.values()].filter((s) => s.kind === kind)]));
    for (const s of this.stops.values()) s.waiting = this.rng.randint(1, LANES[s.kind].capacity);
    for (let number = 0; number < count; number++) {
      const vehicle = this.spawn(number);
      this.vehicles.push(vehicle);
      this.lanes.set(vehicle.key, [vehicle]);
      this.orders.set(vehicle.destination, this.orders.get(vehicle.destination) + 1);
      this.assign(vehicle, vehicle.route, 1);
    }
  }

  assign(v, route, amount) {
    for (const edge of route) {
      const key = laneKey(v.kind, edge);
      this.loads.set(key, (this.loads.get(key) ?? 0) + amount);
    }
  }

  choose(origin) {
    const sites = this.sites[origin.kind];
    const capacity = LANES[origin.kind].capacity;
    const weights = sites.map((s) => s === origin || this.closed.has(s.edge) ? 0 :
      s.demand * (0.6 + Math.min(1, s.waiting / capacity)) /
      ((1 + this.orders.get(s.id)) ** 2 * (1 + hypot(s.x - origin.x, s.y - origin.y) / 1400)));
    return weights.some((w) => w) ? this.rng.choices(sites, weights)
      : this.rng.choice(sites.filter((s) => s !== origin));
  }

  spawn(number) {
    if (!number) {
      const [home, goal] = this.sites.transit;
      const route = path(home.edge, goal.edge, this.closed, this.loads, home.kind);
      return new Vehicle(number, home, goal, route.slice(1), 110, this.rng);
    }
    const kind = this.rng.choices(KINDS, [17, 53, 16, 14]);
    for (let attempt = 0; attempt < 200; attempt++) {
      const home = this.rng.choice(this.sites[kind]);
      const goal = this.choose(home);
      let route = path(home.edge, goal.edge, this.closed, this.loads, kind);
      const candidates = [];
      for (let i = 1; i < route.length - 1; i++) if (!this.lanes.has(laneKey(kind, route[i]))) candidates.push(i);
      if (candidates.length) {
        route = route.slice(this.rng.choice(candidates));
        return new Vehicle(number, home, goal, route, this.rng.uniform(54, 153), this.rng);
      }
    }
    throw new Error("No free initial lane for " + kind);
  }

  drainEvents() {
    const events = this.events;
    this.events = [];
    return events;
  }

  emit(kind, v, payload) {
    this.events.push({ kind, source: v.id, location: [v.x, v.y, v.h], payload });
  }

  reroute(v, avoid = []) {
    const target = this.stops.get(v.destination).edge;
    const start = Number(v.reserved);
    const closed = avoid.length ? new Set([...this.closed, ...avoid]) : this.closed;
    const route = path(v.route[start], target, closed, this.loads, v.kind);
    if (!route.length && avoid.length) return;
    const old = v.route;
    v.blocked = !route.length;
    const waiting = this.requests.get(v.junction);
    if (v.blocked && waiting && waiting.length && waiting.includes(v)) remove(waiting, v);
    this.assign(v, old, -1);
    v.plan([...old.slice(0, start), ...(route.length ? route : [old[start]])]);
    this.assign(v, v.route, 1);
    if (old.length !== v.route.length || old.some((e, k) => e !== v.route[k]))
      this.emit("reroute", v, { destination: v.destination, old: old.map(pair), route: v.route.map(pair), blocked: v.blocked });
  }

  change(edge, reason) {
    const closed = this.disturbed.has(edge);
    if (closed === this.closed.has(edge)) return;
    if (closed) this.closed.add(edge);
    else this.closed.delete(edge);
    const [[ai, aj], [bi, bj]] = pair(edge);
    this.events.push({ kind: "closure", source: `road:${ai},${aj}:${bi},${bj}`,
      location: [(ai + bi) * HALF, (aj + bj) * HALF, 0], payload: { edge: pair(edge), closed, reason } });
    for (const v of this.vehicles)
      if ((closed && v.route.slice(1 + Number(v.reserved)).includes(edge)) || (!closed && v.blocked)) this.reroute(v);
  }

  disturb(strength = 1) {
    strength = Math.min(1, Math.max(0, strength));
    for (const edge of DISRUPTION.slice(0, Math.ceil(strength * DISRUPTION.length))) {
      this.disturbed.set(edge, Math.max(this.disturbed.get(edge) ?? 0, this.time + 6 + 12 * strength));
      this.change(edge, "disturbance");
    }
  }

  arrive(v) {
    const stop = this.stops.get(v.destination);
    v.origin = stop.id;
    this.orders.set(stop.id, this.orders.get(stop.id) - 1);
    stop.arrivals += 1;
    const off = v.kind === "car" || v.kind === "ground" ? v.load : this.rng.randint(Math.min(v.load, 1), v.load);
    const on = Math.min(stop.waiting, v.capacity - v.load + off);
    stop.waiting -= on;
    v.load += on - off;
    v.state = "dwell";
    v.departure_at = this.time + v.lane.dwell + (on + off) / v.capacity * 1.7 + this.rng.uniform(0, 1.6);
    if (this.activity > 0.25) v.departure_at = 3 * Math.ceil(v.departure_at / 3);
    this.emit("arrival", v, { stop: stop.id, boarded: on, unloaded: off, load: v.load, departure_at: v.departure_at,
      payload_kg: v.payload_kg, mass_kg: v.mass_kg });
  }

  depart(v) {
    const home = this.stops.get(v.origin);
    let goal;
    if (v === this.vehicles[0]) {
      const line = this.sites.transit.slice(0, 10);
      goal = line[(line.indexOf(home) + 1) % line.length];
    } else {
      goal = this.choose(home);
    }
    v.destination = goal.id;
    const route = path(v.edge, goal.edge, this.closed, this.loads, v.kind);
    v.plan(route.length ? route : [v.edge]);
    v.departing = true;
    v.blocked = !route.length;
    this.orders.set(goal.id, this.orders.get(goal.id) + 1);
    this.assign(v, v.route.slice(1), 1);
    v.state = "depart";
    home.departures += 1;
    this.emit("departure", v, { stop: home.id, destination: goal.id, route: v.route.map(pair), load: v.load,
      payload_kg: v.payload_kg, mass_kg: v.mass_kg });
  }

  room(v) {
    const other = this.lanes.get(laneKey(v.kind, v.route[1]));
    return !other || !other.length || other[other.length - 1].progress >= CORNER + v.gap + 8;
  }

  conflict(a, b) {
    if (a.route[1] === b.route[1]) return true;
    if (a.turn < 0 || b.turn < 0) return false;
    return a.turn !== 0 || b.turn !== 0 || a.dx !== -b.dx || a.dy !== -b.dy;
  }

  reserve(v) {
    if (!this.requests.has(v.junction)) this.requests.set(v.junction, []);
    const queue = this.requests.get(v.junction);
    if (!queue.includes(v)) queue.push(v);
    if (!this.room(v)) return;
    if (!this.junctions.has(v.junction)) this.junctions.set(v.junction, []);
    const active = this.junctions.get(v.junction);
    for (const passing of active) if (this.conflict(v, passing)) return;
    for (const prior of queue) {
      if (prior === v) break;
      if (prior.wait > 2 && this.conflict(v, prior) && this.room(prior)) return;
    }
    remove(queue, v);
    active.push(v);
    v.reserved = true;
  }

  step(v) {
    if (v.state === "dwell") {
      if (this.time >= v.departure_at) this.depart(v);
      return;
    }
    const lane = this.lanes.get(v.key);
    const lead = lane[0] !== v ? lane[lane.indexOf(v) - 1] : null;
    const p = v.progress, speed = v.speed;
    let stopAt = v.route.length === 1 && !v.blocked ? HALF : v.gate;
    if (lead) stopAt = Math.min(stopAt, lead.progress - v.gap);
    else if (v.route.length > 1 && !v.reserved && stopAt - p <= speed * speed / (1.62 * v.brake) + speed * 0.42 + 9)
      this.reserve(v);
    if (v.reserved) {
      stopAt = EXIT + v.crossing + (v.route.length === 2 ? HALF : v.gate) - CORNER;
      const other = this.lanes.get(laneKey(v.kind, v.route[1]));
      if (other && other.length)
        stopAt = Math.min(stopAt, EXIT + v.crossing + other[other.length - 1].progress - CORNER - v.gap);
    }
    v.drive(Math.max(0, stopAt - p));
    if (v.progress >= EXIT) v.departing = false;
    if (v.progress >= EXIT + v.crossing) {
      v.progress -= EXIT + v.crossing - CORNER;
      lane.shift();
      this.loads.set(v.key, this.loads.get(v.key) - 1);
      remove(this.junctions.get(v.junction), v);
      v.reserved = false;
      v.plan(v.route.slice(1));
      if (!this.lanes.has(v.key)) this.lanes.set(v.key, []);
      this.lanes.get(v.key).push(v);
    }
    if (v.route.length === 1 && !v.blocked && v.progress === HALF && !v.speed) {
      v.bank = 0;
      v.pose();
      this.arrive(v);
      return;
    }
    if (v.speed < 0.05 && !v.reserved) {
      v.wait += 1 / HZ;
      v.state = v.blocked ? "blocked" : "waiting";
      if (v.wait > 12 && !lead && v.route.length > 1) {
        this.reroute(v, [v.route[1]]);
        v.wait = 0;
      }
    } else {
      v.wait = 0;
      v.state = v.progress >= EXIT && v.turn ? "turn" : v.route.length === 1 && !v.blocked ? "approach"
        : v.departing ? "depart" : v.speed < speed ? "braking" : "cruise";
    }
    v.pose();
  }

  advance(dt) {
    if (!Number.isFinite(dt) || dt < 0) throw new Error("Use a finite, non-negative time step");
    const ticks = this.remainder + dt * HZ;
    const count = Math.trunc(ticks + 1e-9);
    this.remainder = ticks - count;
    for (let n = 0; n < count; n++) {
      this.ticks += 1;
      this.time = this.ticks / HZ;
      this.activity *= Math.exp(-1 / (12 * HZ));
      for (const [edge, until] of [...this.disturbed]) {
        if (this.time >= until) {
          this.disturbed.delete(edge);
          this.change(edge, "disturbance");
        }
      }
      if (this.ticks % HZ === 0) {
        for (const s of this.stops.values()) {
          const capacity = LANES[s.kind].capacity;
          const arrivals = s.demand * (1 + 3 * this.activity) * (0.09 + capacity / 95);
          s.waiting = Math.min(4 * capacity, s.waiting + Math.trunc(arrivals + this.rng.random()));
        }
      }
      for (const v of this.vehicles) this.step(v);
    }
  }
}
