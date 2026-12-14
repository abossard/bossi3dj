"""SYNTH-BORG traffic. Metres east, north and above the street. Headings turn left from east."""

from dataclasses import dataclass
from heapq import heappop, heappush
from math import atan2, ceil, cos, exp, hypot, isfinite, pi, remainder, sin, sqrt, tau
from random import Random


BLOCK = 240
HALF = BLOCK / 2
CORNER = 46
EXIT = BLOCK - CORNER
GATE = EXIT - 11
HZ = 60
E, N, W, S = (1, 0), (0, 1), (-1, 0), (0, -1)


@dataclass(frozen=True, slots=True)
class Lane:
    offset: float
    altitude: float
    berth: float
    length: float
    width: float
    height: float
    capacity: int
    cruise: float
    dwell: float
    empty_kg: int
    unit_kg: int
    thrust_n: int
    brake_n: int
    lateral_n: int
    drag: float


LANES = {
    "ground": Lane(8, 1.2, 1.2, 8.8, 4.6, 2.4, 5, 18, 2.3, 2650, 85, 9900, 15800, 11400, 1.4),
    "car": Lane(11, 46, 36, 8.8, 4.6, 2.4, 5, 37, 2.8, 3750, 85, 23600, 35700, 17900, 3.7),
    "transit": Lane(15, 92, 78, 22, 8.5, 4.5, 86, 31, 4.7, 15700, 85, 80500, 148000, 74500, 10.5),
    "freight": Lane(19, 160, 143, 30, 13, 6, 28, 24, 6.4, 33000, 1250, 174000, 343000, 179000, 23),
}

STATIONS = {
    "transit": (
        ("West Works", -3, 0, E), ("Night Exchange", 0, 0, E), ("East Locks", 3, 0, E),
        ("Reservoir", 5, 2, N), ("Dry Dock", 4, 4, W), ("Glass Market", 2, 1, S),
        ("Clock House", 1, 0, W), ("West Transfer", -2, 0, W), ("Garnet", -4, 0, S),
        ("Turbine Hall", -3, -2, N), ("Relay", 0, -1, N), ("Pale River", 0, 3, N),
        ("North Hospital", -2, 6, W), ("Crown", -6, 4, S), ("Old Terminal", -7, -5, E),
        ("Arc South", 0, -6, S), ("Stone Yard", 4, -5, E), ("Inlet", 7, -2, N),
    ),
    "car": (
        ("Library", -1, 0, E), ("Salt Court", 1, 0, N), ("Canal", 0, 1, S),
        ("Foundry Gate", -2, 1, W), ("Archive", 0, -2, N), ("Market Steps", 2, 0, W),
        ("North Baths", 1, 4, W), ("High Street", -4, 3, S), ("Observatory", -6, 7, E),
        ("Crossing", -7, 0, E), ("Museum", -4, -3, W), ("Kiln", -5, -6, E),
        ("Pump House", 2, -5, S), ("Hearth", 4, -1, E), ("Copper Square", 5, -5, N),
        ("Sea Gate", 7, 0, W), ("Forum", 4, 3, N), ("East Terrace", 6, 6, S),
    ),
    "freight": (
        ("Cold Store", 0, 0, S), ("Ore Shed", -1, 1, E), ("Depot", -3, 0, W),
        ("Yard Nine", 2, -1, N), ("Rope Works", 2, 0, E), ("Ash Silo", -1, -1, W),
        ("Salt Refinery", -7, -2, N), ("South Quarry", -4, -6, S), ("Air Terminal", 0, -5, E),
        ("Breakwater", 6, -6, W), ("Shipyard", 7, -3, S), ("Foundry", 5, 2, E),
        ("Condenser", 4, 6, W), ("Port Authority", 0, 7, S), ("North Yard", -7, 5, W),
    ),
    "ground": (
        ("Toll", 0, 0, N), ("Court", 0, 0, W), ("Diner", -1, -1, N),
        ("Post Office", 1, -1, W), ("Trade Hall", 0, 2, E), ("Spiral", -3, 2, S),
        ("Terrace", -5, 0, E), ("Far Steps", -5, -4, N), ("Mill", 0, -3, W),
        ("Jetty", 3, -4, E), ("East Baths", 5, 0, S), ("Customs", 4, 2, E),
        ("Embassy", 2, 5, E), ("Park", 0, 4, S), ("Old Quarter", -4, 5, S),
    ),
}

DISRUPTION = (((-1, 0), (0, 0)), ((0, 0), (-1, 0)), ((0, -1), (0, 0)))


@dataclass(slots=True)
class Stop:
    id: str
    name: str
    kind: str
    edge: tuple
    x: float
    y: float
    h: float
    heading: float
    demand: float
    waiting: int = 0
    arrivals: int = 0
    departures: int = 0


def make_stops():
    stations = {}
    for kind, stops in STATIONS.items():
        for name, i, j, (dx, dy) in stops:
            key = "stop:" + name.lower().replace(" ", "_")
            edge = ((i, j), (i + dx, j + dy))
            x = BLOCK * i + HALF * dx + 26 * dy
            y = BLOCK * j + HALF * dy - 26 * dx
            demand = 0.4 + 1.5 * exp(-hypot(x, y) / 900)
            stations[key] = Stop(key, name, kind, edge, x, y, LANES[kind].berth, atan2(dy, dx), demand)
    return stations


def _street_plan():
    nodes = {(i, j): [(i + a, j + b) for a, b in (E, N, W, S) if abs(i + a) <= 8 and abs(j + b) <= 8]
             for i in range(-8, 9) for j in range(-8, 9)}
    protected = {s.edge for s in make_stops().values()}
    protected.update(((i, 0), (i + 1, 0)) for i in range(-4, 5))
    protected.update(((i, j), (i + 1, j)) for j in (-1, 1) for i in (-1, 0))
    protected.update(((i, j), (i, j + 1)) for i in (-1, 0, 1) for j in (-1, 0))
    choices = [(a, b) for a in nodes for b in nodes[a]
               if a < b and (a, b) not in protected and (b, a) not in protected]
    Random(1980).shuffle(choices)
    remaining = sum(map(len, nodes.values())) // 8
    for a, b in choices:
        if min(len(nodes[a]), len(nodes[b])) > 2:
            nodes[a].remove(b)
            nodes[b].remove(a)
            remaining -= 1
            if remaining == 0:
                break
    return {a: tuple(exits) for a, exits in nodes.items()}


NODES = _street_plan()
OPEN_LINKS = frozenset((a, b) for a, exits in NODES.items() for b in exits)


def _path(start, target, closed, loads, kind):
    if target in closed and target != start:
        return ()
    queue = [(0, 0, start)]
    costs, previous = {start: 0}, {}
    while queue:
        _, cost, edge = heappop(queue)
        if edge == target:
            path = [edge]
            while edge != start:
                edge = previous[edge]
                path.append(edge)
            return tuple(reversed(path))
        if cost > costs[edge]:
            continue
        a, b = edge
        for c in NODES[b]:
            link = (b, c)
            if c == a or link in closed:
                continue
            turn = a[0] != c[0] and a[1] != c[1]
            main = b[0] == c[0] == 0 or b[1] == c[1] == 0
            step = cost + 10 + 6 * turn + (0 if main else 1) + 4 * loads.get((kind, link), 0)
            if step < costs.get(link, 100000):
                costs[link], previous[link] = step, edge
                distance = abs(target[1][0] - c[0]) + abs(target[1][1] - c[1])
                heappush(queue, (step + 10 * distance, step, link))
    return ()


class Vehicle:
    def __init__(self, number, origin, goal, route, progress, rng):
        self.id = f"vehicle:{number:04d}"
        self.kind = origin.kind
        self.origin, self.destination = origin.id, goal.id
        lane = self.lane = LANES[self.kind]
        self.length, self.width, self.height = lane.length, lane.width, lane.height
        self.empty_kg, self.capacity = lane.empty_kg, lane.capacity
        self.radius = 0
        self.load = rng.randint(1, lane.capacity)
        self.cruise = lane.cruise * rng.uniform(0.84, 1)
        self.gap = self.length * 1.7 + 5
        self.gate = GATE - max(0, self.length - 19) * 2
        self.progress = progress
        self.speed = min(self.cruise * 0.63, sqrt(1.45 * self.brake * (self.gate - progress)))
        self.heading = self.bank = self.acceleration = 0.0
        self.state = "cruise"
        self.wait = self.departure_at = 0.0
        self.reserved = self.departing = self.blocked = False
        self.plan(route)
        self.pose()

    @property
    def load(self):
        return self._load

    @load.setter
    def load(self, units):
        self._load = units
        self.payload_kg = units * self.lane.unit_kg
        self.mass_kg = self.empty_kg + self.payload_kg
        self.brake = self.lane.brake_n / self.mass_kg
        self.jerk = 1.86 * self.brake
        self.response = 1 - exp(-5.2 * self.empty_kg / self.mass_kg / HZ)
        self.lateral = self.lane.lateral_n / self.mass_kg
        self.turn_limit = sqrt(self.lateral * self.radius)

    def plan(self, route):
        self.route = route
        self.edge = route[0]
        a, b = self.edge
        self.dx, self.dy = b[0] - a[0], b[1] - a[1]
        self.key = (self.kind, self.edge)
        self.junction = (self.kind, b)
        self.turn = 0
        if len(route) > 1:
            c = route[1][1]
            self.turn = self.dx * (c[1] - b[1]) - self.dy * (c[0] - b[0])
        self.radius = CORNER + self.turn * self.lane.offset
        self.crossing = pi * self.radius / 2 if self.turn else 2 * CORNER
        self.turn_limit = sqrt(self.lateral * self.radius) if self.turn else self.cruise

    def drive(self, gap):
        speed = self.speed
        drag = self.lane.drag * speed * speed
        service = self.brake * 0.81
        stop_speed = sqrt(2 * service * gap + (0.18 * service) ** 2)
        demand = min(3 * (self.cruise - speed), 3 * (stop_speed - 0.18 * service - speed)
                     - service * speed / stop_speed)
        if self.turn and self.reserved:
            runway = max(0, EXIT - self.progress - speed * 0.35)
            limit = sqrt(self.turn_limit ** 2 + 2 * service * runway)
            demand = min(demand, 3 * (limit - speed))
        thrust = min(self.lane.thrust_n, max(-self.lane.brake_n, demand * self.mass_kg + drag))
        change = (thrust - drag) / self.mass_kg - self.acceleration
        self.acceleration += min(self.jerk / HZ, max(-self.jerk / HZ, change))
        self.speed = max(0, min(self.cruise, speed + self.acceleration / HZ))
        if gap < 0.003 and self.speed < 0.015:
            self.progress += gap
            self.speed = self.acceleration = 0.0
        else:
            self.progress += min(gap, (speed + self.speed) / (2 * HZ * sqrt(1 + self.slope)))

    def pose(self):
        p, dx, dy = self.progress, self.dx, self.dy
        lane = self.lane
        offset, self.h = lane.offset, lane.altitude
        self.pitch = self.slope = 0.0
        along, angle, lateral = p, 0.0, 0.0
        if p > EXIT and self.turn:
            angle = self.turn * (p - EXIT) / self.radius
            along = EXIT + self.radius * abs(sin(angle))
            offset -= self.turn * self.radius * (1 - cos(angle))
        elif self.departing or (len(self.route) == 1 and not self.blocked):
            u = (p - CORNER) * pi / (HALF - CORNER)
            blend = (1 - cos(u)) / 2
            rate = sin(u) * pi / (2 * (HALF - CORNER))
            offset += (26 - offset) * blend
            self.h += (lane.berth - self.h) * blend
            side = (26 - lane.offset) * rate
            up = (lane.berth - lane.altitude) * rate
            angle = -atan2(side, 1)
            self.slope = side * side + up * up
            self.pitch = atan2(up, sqrt(1 + side * side))
            lateral = -(26 - lane.offset) * cos(u) * (pi / (HALF - CORNER)) ** 2 * 0.5 * self.speed ** 2
        if self.turn and self.reserved:
            roll_in = min(1, max(0, 0.65 + (p - EXIT) / 10))
            roll_out = min(1, max(0, (EXIT + self.crossing - p) / 10))
            lateral = self.turn * self.speed ** 2 / self.radius * roll_in * roll_out
        if self.kind != "ground":
            target = -atan2(max(-self.lateral, min(self.lateral, lateral)), 9.81)
            self.bank += (target - self.bank) * self.response
            self.pitch -= 0.32 * atan2(self.acceleration, 9.81)
        self.heading += remainder(atan2(dy, dx) + angle - self.heading, tau)
        self.x = BLOCK * self.edge[0][0] + dx * along + dy * offset
        self.y = BLOCK * self.edge[0][1] + dy * along - dx * offset


class Traffic:
    def __init__(self, seed=1, count=160):
        self.rng = Random(seed)
        self.stops = make_stops()
        self.vehicles = []
        self._lanes = {}
        self._junctions = {}
        self._requests = {}
        self._orders = {key: 0 for key in self.stops}
        self._loads = {}
        self._events = []
        self._manual = set()
        self._disturbed = {}
        self.closed = set()
        self._ticks = 0
        self._remainder = self.time = self.activity = 0.0
        self._sites = {kind: [s for s in self.stops.values() if s.kind == kind] for kind in LANES}
        for s in self.stops.values():
            s.waiting = self.rng.randint(1, LANES[s.kind].capacity)
        for number in range(count):
            vehicle = self._spawn(number)
            self.vehicles.append(vehicle)
            self._lanes[vehicle.key] = [vehicle]
            self._orders[vehicle.destination] += 1
            self._assign(vehicle, vehicle.route, 1)

    def _assign(self, v, route, amount):
        for edge in route:
            key = v.kind, edge
            self._loads[key] = self._loads.get(key, 0) + amount

    def _choose(self, origin):
        sites = self._sites[origin.kind]
        capacity = LANES[origin.kind].capacity
        weights = [0 if s == origin or s.edge in self.closed else
                   s.demand * (0.6 + min(1, s.waiting / capacity)) /
                   ((1 + self._orders[s.id]) ** 2 * (1 + hypot(s.x - origin.x, s.y - origin.y) / 1400))
                   for s in sites]
        return self.rng.choices(sites, weights)[0] if any(weights) else self.rng.choice([s for s in sites if s != origin])

    def _spawn(self, number):
        if not number:
            home, goal = self._sites["transit"][:2]
            route = _path(home.edge, goal.edge, self.closed, self._loads, home.kind)
            return Vehicle(number, home, goal, route[1:], 110, self.rng)
        kind = self.rng.choices(tuple(LANES), (17, 53, 16, 14))[0]
        for _ in range(200):
            home = self.rng.choice(self._sites[kind])
            goal = self._choose(home)
            route = _path(home.edge, goal.edge, self.closed, self._loads, kind)
            candidates = [i for i in range(1, len(route) - 1) if (kind, route[i]) not in self._lanes]
            if candidates:
                route = route[self.rng.choice(candidates):]
                return Vehicle(number, home, goal, route, self.rng.uniform(54, 153), self.rng)
        raise ValueError("No free initial lane for " + kind)

    def drain_events(self):
        events, self._events = self._events, []
        return events

    def _emit(self, kind, v, **payload):
        self._events.append(dict(version=1, time=self.time, source=v.id, kind=kind,
                                 location=(v.x, v.y, v.h), payload=payload))

    def _reroute(self, v, avoid=()):
        target = self.stops[v.destination].edge
        start = int(v.reserved)
        route = _path(v.route[start], target, self.closed.union(avoid), self._loads, v.kind)
        if not route and avoid:
            return
        old = v.route
        v.blocked = not route
        waiting = self._requests.get(v.junction)
        if v.blocked and waiting and v in waiting:
            waiting.remove(v)
        self._assign(v, old, -1)
        v.plan(old[:start] + (route or (old[start],)))
        self._assign(v, v.route, 1)
        if old != v.route:
            self._emit("reroute", v, destination=v.destination, old=old, route=v.route, blocked=v.blocked)

    def close(self, edge, closed=True):
        a, b = edge
        if b not in NODES.get(a, ()):
            raise ValueError("Not a directed city link")
        if closed:
            self._manual.add(edge)
        else:
            self._manual.discard(edge)
        self._change(edge, "manual")

    def _change(self, edge, reason):
        closed = edge in self._manual or edge in self._disturbed
        if closed == (edge in self.closed):
            return
        if closed:
            self.closed.add(edge)
        else:
            self.closed.remove(edge)
        a, b = edge
        self._events.append(dict(version=1, time=self.time, source=f"road:{a[0]},{a[1]}:{b[0]},{b[1]}",
                                 kind="closure", location=((a[0]+b[0])*HALF, (a[1]+b[1])*HALF, 0),
                                 payload=dict(edge=edge, closed=closed, reason=reason)))
        for v in self.vehicles:
            if (closed and edge in v.route[1 + int(v.reserved):]) or (not closed and v.blocked):
                self._reroute(v)

    def disturb(self, strength=1.0):
        strength = min(1, max(0, strength))
        for edge in DISRUPTION[:ceil(strength * len(DISRUPTION))]:
            self._disturbed[edge] = max(self._disturbed.get(edge, 0), self.time + 6 + 12 * strength)
            self._change(edge, "disturbance")

    def surge(self, strength=1.0):
        increase = max(0, min(1, strength) - self.activity)
        self.activity += increase
        if increase:
            for s in self.stops.values():
                capacity = LANES[s.kind].capacity
                s.waiting = min(4 * capacity, s.waiting + round(increase * s.demand * capacity / 3))
            for v in self.vehicles:
                if v.state == "dwell" and self.activity > 0.25:
                    v.departure_at = 3 * ceil(v.departure_at / 3)

    def _arrive(self, v):
        stop = self.stops[v.destination]
        v.origin = stop.id
        self._orders[stop.id] -= 1
        stop.arrivals += 1
        off = v.load if v.kind in ("car", "ground") else self.rng.randint(min(v.load, 1), v.load)
        on = min(stop.waiting, v.capacity - v.load + off)
        stop.waiting -= on
        v.load += on - off
        v.state = "dwell"
        v.departure_at = self.time + v.lane.dwell + (on + off) / v.capacity * 1.7 + self.rng.uniform(0, 1.6)
        if self.activity > 0.25:
            v.departure_at = 3 * ceil(v.departure_at / 3)
        self._emit("arrival", v, stop=stop.id, boarded=on, unloaded=off, load=v.load, departure_at=v.departure_at,
                   payload_kg=v.payload_kg, mass_kg=v.mass_kg)

    def _depart(self, v):
        home = self.stops[v.origin]
        if v is self.vehicles[0]:
            line = self._sites["transit"][:10]
            goal = line[(line.index(home) + 1) % len(line)]
        else:
            goal = self._choose(home)
        v.destination = goal.id
        route = _path(v.edge, goal.edge, self.closed, self._loads, v.kind)
        v.plan(route or (v.edge,))
        v.departing, v.blocked = True, not route
        self._orders[goal.id] += 1
        self._assign(v, v.route[1:], 1)
        v.state = "depart"
        home.departures += 1
        self._emit("departure", v, stop=home.id, destination=goal.id, route=v.route, load=v.load,
                   payload_kg=v.payload_kg, mass_kg=v.mass_kg)

    def _room(self, v):
        other = self._lanes.get((v.kind, v.route[1]))
        return not other or other[-1].progress >= CORNER + v.gap + 8

    def _conflict(self, a, b):
        if a.route[1] == b.route[1]:
            return True
        if a.turn < 0 or b.turn < 0:
            return False
        return a.turn != 0 or b.turn != 0 or a.dx != -b.dx or a.dy != -b.dy

    def _reserve(self, v):
        queue = self._requests.setdefault(v.junction, [])
        if v not in queue:
            queue.append(v)
        if not self._room(v):
            return
        active = self._junctions.setdefault(v.junction, [])
        for passing in active:
            if self._conflict(v, passing):
                return
        for prior in queue:
            if prior is v:
                break
            if prior.wait > 2 and self._conflict(v, prior) and self._room(prior):
                return
        queue.remove(v)
        active.append(v)
        v.reserved = True

    def _step(self, v):
        if v.state == "dwell":
            if self.time >= v.departure_at:
                self._depart(v)
            return
        lane = self._lanes[v.key]
        lead = lane[lane.index(v) - 1] if lane[0] is not v else None
        p, speed = v.progress, v.speed
        stop_at = HALF if len(v.route) == 1 and not v.blocked else v.gate
        if lead:
            stop_at = min(stop_at, lead.progress - v.gap)
        elif len(v.route) > 1 and not v.reserved and stop_at - p <= speed * speed / (1.62 * v.brake) + speed * 0.42 + 9:
            self._reserve(v)
        if v.reserved:
            stop_at = EXIT + v.crossing + (HALF if len(v.route) == 2 else v.gate) - CORNER
            other = self._lanes.get((v.kind, v.route[1]))
            if other:
                stop_at = min(stop_at, EXIT + v.crossing + other[-1].progress - CORNER - v.gap)
        v.drive(max(0, stop_at - p))
        if v.progress >= EXIT:
            v.departing = False
        if v.progress >= EXIT + v.crossing:
            v.progress -= EXIT + v.crossing - CORNER
            lane.pop(0)
            self._loads[v.key] -= 1
            self._junctions[v.junction].remove(v)
            v.reserved = False
            v.plan(v.route[1:])
            self._lanes.setdefault(v.key, []).append(v)
        if len(v.route) == 1 and not v.blocked and v.progress == HALF and not v.speed:
            v.bank = 0.0
            v.pose()
            self._arrive(v)
            return
        if v.speed < 0.05 and not v.reserved:
            v.wait += 1 / HZ
            v.state = "blocked" if v.blocked else "waiting"
            if v.wait > 12 and not lead and len(v.route) > 1:
                self._reroute(v, (v.route[1],))
                v.wait = 0
        else:
            v.wait = 0
            v.state = ("turn" if v.progress >= EXIT and v.turn else "approach" if len(v.route) == 1
                       and not v.blocked else "depart" if v.departing else "braking" if v.speed < speed else "cruise")
        v.pose()

    def advance(self, dt):
        if not isfinite(dt) or dt < 0:
            raise ValueError("Use a finite, non-negative time step")
        ticks = self._remainder + dt * HZ
        count = int(ticks + 1e-9)
        self._remainder = ticks - count
        for _ in range(count):
            self._ticks += 1
            self.time = self._ticks / HZ
            self.activity *= exp(-1 / (12 * HZ))
            if self._disturbed:
                for edge, until in tuple(self._disturbed.items()):
                    if self.time >= until:
                        del self._disturbed[edge]
                        self._change(edge, "disturbance")
            if self._ticks % HZ == 0:
                for s in self.stops.values():
                    capacity = LANES[s.kind].capacity
                    arrivals = s.demand * (1 + 3 * self.activity) * (0.09 + capacity / 95)
                    s.waiting = min(4 * capacity, s.waiting + int(arrivals + self.rng.random()))
            for v in self.vehicles:
                self._step(v)
