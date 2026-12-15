"""Query city entities in street metres and in the fixed Planet frame."""

from collections import defaultdict
from functools import lru_cache
from math import atan2, cos, dist, floor, hypot, isfinite, pi, sin

from .architecture import Batch, build_block, districts
from .fabric import EXCHANGE, RADIUS, WORLD, project, sector, unproject
from .layout import heading as street_heading, plane
from .traffic import BLOCK, LANES, NODES
from .section import FOUNDATION, spans, towers, vaults, vents
from .high_city import _ends, _guard_levels, _profile, stacks
from .wards import USES, crossings, neighbours, wards
from .relief import galleries,sites,stock
from .transfer import GROUND,MARKET,LIFTS,START


ROOT = "planet:synth_borg"
LANDMARK = "landmark:exchange"
EFFECTS = ("particles", "impact", "shot", "explosion")
EVENTS = {
    "transfer": ("vehicle","phase"),
    "arrival": ("stop", "boarded", "unloaded", "load", "departure_at", "payload_kg", "mass_kg"),
    "boarding": ("vehicle", "stop", "boarded", "unloaded", "load"),
    "departure": ("stop", "destination", "route", "load", "payload_kg", "mass_kg"),
    "closure": ("edge", "closed", "reason"),
    "reroute": ("destination", "old", "route", "blocked"),
    "signal": ("wave", "strength", "cause"),
    "pulse": ("wave", "hops", "strength"),
    **{kind: ("strength",) for kind in EFFECTS},
}


def _district(i, j):
    return f"district:{i},{j}"


def _road(edge):
    a, b = edge
    return f"road:{a[0]},{a[1]}:{b[0]},{b[1]}"


def _lane(kind, edge):
    return f"lane:{kind}:" + _road(edge)[5:]


def _bounds(position, size):
    x, y, h = position
    w, d, z = size
    return (x - w / 2, y - d / 2, h - z / 2), (x + w / 2, y + d / 2, h + z / 2)


def _frame(position, heading, pitch, bank):
    heading = street_heading(position[0], position[1], heading)
    x, y = plane(position[0], position[1])
    length = hypot(x, y, RADIUS)
    nx, ny, nz = normal = x / length, y / length, RADIUS / length
    c, s = cos(heading), sin(heading)
    level = hypot(nz, c * ny - s * nx)
    a, b, d = tangent = s * nz / level, -c * nz / level, (c * ny - s * nx) / level
    forward = ny * d - nz * b, nz * a - nx * d, nx * b - ny * a
    c, s = cos(bank), sin(bank)
    right = tuple(c * a - s * b for a, b in zip(tangent, normal))
    up = tuple(s * a + c * b for a, b in zip(tangent, normal))
    c, s = cos(pitch), sin(pitch)
    return dict(right=right, forward=tuple(c * a + s * b for a, b in zip(forward, up)),
                up=tuple(c * b - s * a for a, b in zip(forward, up)), heading=heading, pitch=pitch, bank=bank)


def _record(key, parent, position, bounds, tags, links, state, surfaces=(), heading=pi / 2, pitch=0, bank=0):
    return dict(id=key, kind=key.split(":", 1)[0], parent=parent, links=tuple(links), tags=tags, state=state,
                local=position, world=project(*position), bounds=bounds, transform=_frame(position, heading, pitch, bank),
                surfaces=surfaces)


def _surface(owner, name, position, tags, links=(), normal=(0, 0, 1)):
    frame = _frame(position, pi / 2, 0, 0)
    facing = tuple(sum(a * b for a, b in zip(normal, axis))
                   for axis in zip(frame["right"], frame["forward"], frame["up"]))
    return dict(id=owner + "#" + name, parent=owner, kind="surface", local=position, world=project(*position),
                bounds=(position, position), transform=frame, normal=facing, tags=tags, links=tuple(links),
                state={}, surfaces=())


@lru_cache(maxsize=1)
def _plan():
    lots = {r["id"]: r for r in districts(WORLD)}
    areas = defaultdict(list)
    for lot in lots.values():
        areas[lot["parent"]].append(lot["id"])
    areas[_district(0, -1)].append(LANDMARK)
    for i,j,k in wards():
        areas.setdefault(_district(i,j),[])
    for cell in sites():
        areas.setdefault(_district(*cell),[])
    roads = {_road((a, b)): (a, b) for a, adjacent in NODES.items() for b in adjacent}
    return lots, dict(areas), roads


@lru_cache(maxsize=192)
def _structure(key):
    batch = Batch()
    build_block(batch, _plan()[0][key])
    axes = tuple(zip(*batch.v))
    bounds = tuple(map(min, axes)), tuple(map(max, axes))
    roofs, walls = [], []
    for face, material in zip(batch.f, batch.m):
        points = [batch.v[i] for i in face]
        if material == "roof" and all(p[2] == points[0][2] for p in points):
            roofs.append(tuple(sum(axis) / len(face) for axis in zip(*points)))
        if len(face) == 4:
            a, b, c, d = points
            width = hypot(b[0] - a[0], b[1] - a[1])
            if width and c[2] > b[2] == a[2]:
                low = tuple((x + y) / 2 for x, y in zip(a, b))
                high = tuple((x + y) / 2 for x, y in zip(c, d))
                rise = c[2] - b[2]
                lean = ((a[1] - b[1]) * (c[0] - b[0]) + (b[0] - a[0]) * (c[1] - b[1])) / rise
                normal = tuple(n / hypot(width, lean) for n in (b[1] - a[1], a[0] - b[0], lean))
                walls.append(((c[2] - b[2]) * width, low, high, normal))
    _, low, high, normal = max(walls)
    fraction = max(0.02, min(0.45, (1.2 - low[2]) / (high[2] - low[2])))
    grip = tuple(a + (b - a) * fraction for a, b in zip(low, high))
    return bounds, max(roofs, key=lambda point: point[2]), grip, high, normal


def _platform():
    hooks = [_surface(LANDMARK, "platform", (120, -40, 75.75), ("walk", "boarding"),
                      (EXCHANGE + "#boarding", LANDMARK + "#post0"))]
    for i in range(9):
        previous = "platform" if i == 0 else f"post{i-1}"
        following = "canopy" if i == 8 else f"post{i+1}"
        hooks.append(_surface(LANDMARK, f"post{i}", (84, -34.66, 76.6 + 0.85 * i),
                              ("climb", "grip"), (LANDMARK + "#" + previous, LANDMARK + "#" + following), (0, 1, 0)))
    hooks.append(_surface(LANDMARK, "canopy", (84, -33.9, 86), ("maintenance", "attachment"), (LANDMARK + "#post8",)))
    return tuple(hooks)


def _boarding(stop):
    if stop.id == EXCHANGE:
        return 126.4, -32.15, 75.75
    shift = 15 if stop.kind == "freight" else 12.8
    return (stop.x + sin(stop.heading) * shift, stop.y - cos(stop.heading) * shift,
            max(0.93, stop.h - LANES[stop.kind].height / 2))


def _corridor(edge, kind):
    a, b = edge
    dx, dy = b[0] - a[0], b[1] - a[1]
    lane = LANES.get(kind)
    offset, height, width = (lane.offset, lane.altitude, lane.width) if lane else (0, 0, 76)
    position = (a[0] + b[0]) * BLOCK / 2 + dy * offset, (a[1] + b[1]) * BLOCK / 2 - dx * offset, height
    size = (BLOCK, width) if dx else (width, BLOCK)
    return position, _bounds(position, (*size, lane.height if lane else 0)), atan2(dy, dx)


def _door(vehicle, record):
    frame = record["transform"]
    right, forward, up = frame["right"], frame["forward"], frame["up"]
    point = tuple(c + r * vehicle.width * 0.443 + f * vehicle.length * 0.181 - u * vehicle.height * 0.229
                  for c, r, f, u in zip(record["world"], right, forward, up))
    links = (vehicle.destination + "#boarding",) if vehicle.state == "dwell" else ()
    hook = _surface(vehicle.id, "door", unproject(point), ("boarding", "attachment"), links)
    hook["normal"] = right
    hook["transform"] = frame
    return hook


class Catalog:
    def __init__(self, fabric):
        self.fabric = fabric
        self.lots, self.areas, self.roads = _plan()
        self.high = {v.id: v for v in (*towers().values(), *spans())}
        self.decks = {ward.lid.id: key for key,ward in wards().items()}
        self.links = {body.id: edge for edge,body in crossings().items()}
        for ward in wards().values():
            self.high[ward.lid.id]=ward.lid
        for body in crossings().values():
            self.high[body.id]=body
        self.upper=sites()
        self.grades={s.pad.id:cell for cell,s in self.upper.items()}
        self.landings={}
        for cell,site in sites().items():
            self.high[site.pad.id]=site.pad
            for landing,venue,facing,use in galleries().get(cell,()):
                self.landings[landing.id]=cell,venue,facing,use
                self.high[landing.id]=landing
        self.stacks = {key: pos for key, pos, _, _ in stacks()}
        self.crossings = defaultdict(list)
        self.guards = _guard_levels()
        for bridge in spans():
            for cell in _ends(bridge)[:2]:
                self.crossings[towers()[cell].id].append(bridge.id)
        self.vehicles = {v.id: v for v in fabric.traffic.vehicles}
        self.travellers=("lift:0","lift:1","passenger:exchange")
        self.stops = fabric.traffic.stops
        self._district_stops = defaultdict(list)
        self._berths = {}
        for stop in self.stops.values():
            self._district_stops[_district(floor(stop.x / BLOCK), floor(stop.y / BLOCK))].append(stop.id)
            self._berths[_lane(stop.kind, stop.edge)] = stop.id
        self._unsubscribe = fabric.subscribe("arrival", self._board)

    def close(self):
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None

    def _board(self, event):
        data = event["payload"]
        station = self.stops.get(data["stop"])
        if station and station.kind != "freight" and (data["boarded"] or data["unloaded"]):
            self.fabric.emit("boarding", station.id, _boarding(station), vehicle=event["source"], stop=station.id,
                             boarded=data["boarded"], unloaded=data["unloaded"], load=data["load"])

    def summary(self):
        return dict(version=1, landmark=LANDMARK, events=EVENTS, effects=EFFECTS,
                    counts=dict(district=len(self.areas), block=len(self.lots), landmark=1, junction=len(NODES),
                                core=len(towers()), link=len(spans()), roof=len(self.decks), walk=len(self.links),
                                grade=len(self.grades), landing=len(self.landings),lift=len(LIFTS),passenger=1,
                                road=len(self.roads), lane=len(self.roads) * len(LANES), stop=len(self.stops),
                                vehicle=len(self.vehicles)))

    def effect(self, kind, entity_id, strength=1.0):
        if kind not in EFFECTS or not isfinite(strength) or not 0 <= strength <= 1:
            raise ValueError("Unknown visual effect or strength outside 0..1")
        entity = self.get(entity_id)
        if not entity:
            raise KeyError(entity_id)
        return self.fabric.effect(kind, entity_id, entity["local"], strength)

    def get(self, entity_id):
        if not isinstance(entity_id, str):
            return None
        key, marker, _ = entity_id.partition("#")
        record = self._entity(key)
        if not marker or not record:
            return record
        return next((s for s in record["surfaces"] if s["id"] == entity_id), None)

    def _entity(self, key):
        if key == ROOT:
            return _record(key, None, (0, 0, 0), ((-4560, -4560, FOUNDATION), (4560, 4560, max(c.top for c in towers().values()))),
                           ("planet",), (LANDMARK, sector((0, 0))), dict(radius=RADIUS, seed=WORLD))
        if key == LANDMARK:
            return _record(key, _district(0, -1), (120, -120, 0), ((44, -196, 0), (196, -44, 320)),
                           ("landmark", "transit"), (EXCHANGE,*self.travellers), dict(name="Night Exchange", size=(152, 152, 320)),
                           _platform())
        if key in self.travellers:
            trip=self.fabric.passenger
            roof=wards()[0,0,0].lid.id
            if key=="passenger:exchange":
                position=trip[1] if trip else (*START,GROUND)
                phase=trip[0] if trip else "waiting"
                return _record(key,LANDMARK,position,_bounds(position,(.65,.65,1.8)),
                               ("passenger",),(EXCHANGE,roof,*self.travellers[:2]),
                               dict(phase=phase,vehicle=self.fabric.train.id if trip else None))
            i=self.travellers.index(key)
            z=trip[5][i] if trip else (GROUND,MARKET)[i]
            x,y=LIFTS[i]
            position=x,y,z
            links=EXCHANGE,roof
            return _record(key,LANDMARK,position,_bounds((x,y,z+1.41),(3.2,3.5,3.38)),
                           ("lift",),links,dict(height=z,landings=(GROUND,MARKET)),
                           (_surface(key,"cabin",position,("walk","boarding"),links),))
        if key in self.high:
            volume = self.high[key]
            if key in self.grades:
                i,j=self.grades[key]
                adjacent=[self.upper[c].pad.id for c in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)) if c in self.upper]
                adjacent.extend(l.id for l,_,_,_ in galleries().get((i,j),()))
                core=towers().get((i,j))
                if core:adjacent.append(core.id)
                top=core.top if core else stock((i,j)).top
                p=volume.x,volume.y-volume.depth*.492,volume.top
                return _record(key,_district(i,j),p,volume.bounds,("upper",USES[self.upper[i,j].use]),
                               adjacent,dict(grade=p[2],rise=top-p[2]),
                               (_surface(key,"street",p,("walk","arrival"),adjacent),))
            if key in self.landings:
                cell,venue,(dx,dy),use=self.landings[key]
                edge=(volume.width if dx else volume.depth)*.5-10.
                p=volume.x+dx*edge,volume.y+dy*edge,volume.top
                grade=self.upper[cell].pad.id
                return _record(key,_district(*cell),p,volume.bounds,("landing",USES[use]),
                               (grade,),dict(grade=p[2],frontage=venue.bounds),
                               (_surface(key,"street",p,("walk","arrival"),(grade,)),))
            if key in self.links:
                ends=tuple(wards()[k].lid.id for k in self.links[key])
                deck=volume.x,volume.y,volume.top+.074
                return _record(key,ends[0],deck,volume.bounds,("crossing","street"),ends,
                               dict(elevation=deck[2]),(_surface(key,"walkway",deck,("walk",),ends),))
            if key in self.decks:
                node=self.decks[key]
                i,j,k=node
                ward=wards()[node]
                access=[]
                for neighbour in neighbours()[node]:
                    edge=tuple(sorted((node,neighbour)))
                    access.append(crossings()[edge].id if edge in crossings() else wards()[neighbour].lid.id)
                deck=volume.x,volume.y-volume.depth/2+7,volume.top
                return _record(key,_district(i,j),deck,volume.bounds,(USES[ward.use],"street"),access,
                               dict(level=k+1,hall=ward.hall,elevation=volume.top),
                               (_surface(key,"terrace",deck,("walk","landing"),access),))
            if key.startswith("link:"):
                a,b,axis = _ends(volume)
                ends = (towers()[a].id,towers()[b].id)
                deck = volume.x,volume.y,volume.bottom+3.25
                return _record(key,ends[0],deck,volume.bounds,("crossing","walk"),ends,
                               dict(axis=axis),(_surface(key,"walkway",deck,("walk",),ends),))
            cell = tuple(map(int,key.split(":")[1].split(",")))
            levels = _profile(cell,volume,self.guards[cell])[0]
            crown = tuple(levels[-1][:3])
            surfaces = [_surface(key,"crown",crown,("maintenance","attachment"))]
            if key in self.stacks:
                surfaces.append(_surface(key,"exhaust",self.stacks[key],("vent","heat")))
            return _record(key,_district(*cell),crown,volume.bounds,("tower",),self.crossings[key],
                           dict(height=volume.top),surfaces)
        if key in self.lots:
            lot = self.lots[key]
            bounds, roof, bottom, top, normal = _structure(key)
            surfaces = (_surface(key, "base", bottom, ("climb", "grip"), (key + "#ledge",), normal),
                        _surface(key, "ledge", top, ("climb", "grip"), (key + "#base", key + "#roof"), normal),
                        _surface(key, "roof", roof, ("maintenance", "attachment"), (key + "#ledge",)))
            return _record(key, lot["parent"], lot["position"], bounds, (lot["use"], lot["style"]),
                           (lot["parent"],), dict(seed=lot["seed"], size=lot["size"], detail=lot["detail"]), surfaces)
        if key in self.areas:
            i, j = map(int, key[9:].split(","))
            sites = self.areas[key]
            x, y = BLOCK * i, BLOCK * j
            levels=[wards()[i,j,k] for k in range(3) if (i,j,k) in wards()]
            upper=self.upper.get((i,j))
            kind = USES[upper.use] if upper else USES[levels[-1].use] if levels else "station" if sites[0] == LANDMARK else self.lots[sites[0]]["use"]
            links = sites + self._district_stops.get(key, [])
            links.extend(sector(p) for p in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)) if p in NODES)
            core = towers().get((i, j))
            top=max([core.top if core else 0.]+[w.lid.top for w in levels]+
                    [self.lots[s]["position"][2]+self.lots[s]["size"][2] for s in sites if s in self.lots])
            links.extend(w.lid.id for w in levels)
            if upper:
                links.append(upper.pad.id)
                if not core:top=max(top,stock((i,j)).top)
            if core:links.append(core.id)
            return _record(key, ROOT, (x + BLOCK / 2, y + BLOCK / 2, 0), ((x, y, 0), (x + BLOCK, y + BLOCK, top)),
                           (kind,), links, dict(sites=len(sites), core=core.bounds if core else None))
        if key in self.stops:
            s = self.stops[key]
            position = s.x, s.y, s.h
            parent = LANDMARK if key == EXCHANGE else _district(floor(s.x / BLOCK), floor(s.y / BLOCK))
            lane = _lane(s.kind, s.edge)
            access = _boarding(s)
            links = (LANDMARK + "#platform",) if key == EXCHANGE else (parent,)
            surface = _surface(key, "boarding", access, ("boarding" if s.kind != "freight" else "loading", "walk"), links)
            bounds = tuple(map(min, zip(position, access))), tuple(map(max, zip(position, access)))
            return _record(key, parent, position, bounds, (s.kind,), (lane, parent),
                           dict(name=s.name, waiting=s.waiting, demand=s.demand, arrivals=s.arrivals,
                                departures=s.departures, last_arrival=self.fabric.last_arrival.get(key)), (surface,), s.heading)
        if key in self.vehicles:
            v = self.vehicles[key]
            position = v.x, v.y, v.h
            radius = hypot(v.length, v.width, v.height) / 2
            lane = _lane(v.kind, v.edge)
            links = (v.origin, v.destination) + tuple(_lane(v.kind, edge) for edge in v.route)
            record = _record(key, lane, position, _bounds(position, (2 * radius,) * 3), (v.kind, "mobile"), links,
                             dict(mode=v.state, speed=v.speed, load=v.load, capacity=v.capacity, origin=v.origin,
                                  empty_kg=v.empty_kg, payload_kg=v.payload_kg, mass_kg=v.mass_kg,
                                  acceleration=v.acceleration, jerk_limit=v.jerk, unit_kg=v.lane.unit_kg,
                                  destination=v.destination, departure_at=v.departure_at, size=(v.width, v.length, v.height)),
                             heading=v.heading, pitch=v.pitch, bank=v.bank)
            if v.kind == "transit":
                record["surfaces"] = (_door(v, record),)
            return record
        if key.startswith("junction:"):
            try:
                p = tuple(map(int, key[9:].split(",")))
            except ValueError:
                return None
            if p not in NODES or key != sector(p):
                return None
            i, j = p
            position = i * BLOCK, j * BLOCK, 0
            charge, memory, heat, _ = self.fabric.field[j + 8, i + 8]
            return _record(key, ROOT, position, _bounds(position, (92, 92, 0)), ("junction",),
                           (_road((p, q)) for q in NODES[p]), dict(charge=float(charge), memory=float(memory), heat=float(heat)))
        if key in self.roads:
            return self._link(key, self.roads[key], None)
        if key.startswith("lane:"):
            kind, _, endpoints = key[5:].partition(":")
            road = self.roads.get("road:" + endpoints)
            if road and kind in LANES:
                return self._link(key, road, kind)
        return None

    def _link(self, key, edge, kind):
        a, b = edge
        position, bounds, heading = _corridor(edge, kind)
        if kind:
            parent = _road(edge)
            tags = (kind, "surface" if kind == "ground" else "air")
            links = [_lane(kind, (b, c)) for c in NODES[b] if c != a]
            if key in self._berths:
                links.append(self._berths[key])
        else:
            parent = sector(a)
            tags = ("road",)
            links = [sector(b)] + [_lane(k, edge) for k in LANES]
        street = tuple(sorted(edge))
        cover = vaults()[street]
        surfaces = () if kind or a>b else tuple(
            _surface(key,f"vent{i}",pos,("vent","heat","drain")) for i,pos in enumerate(vents().get(street,())))
        return _record(key, parent, position, bounds, tags, links,
                       dict(edge=edge, closed=edge in self.fabric.traffic.closed, vault=cover.bounds),
                       surfaces, heading=heading)

    def near(self, x, y, h, radius=120, limit=12):
        if not all(map(isfinite, (x, y, h, radius))) or radius < 0 or limit < 0:
            raise ValueError("Use finite coordinates and a non-negative radius and limit")
        if not limit:
            return []
        point = x, y, h
        candidates = []

        def offer(key, position, bounds):
            low, high = bounds
            gap = hypot(max(low[0] - x, x - high[0], 0), max(low[1] - y, y - high[1], 0),
                        max(low[2] - h, h - high[2], 0))
            if gap <= radius:
                candidates.append((gap, dist(point, position), key))

        for v in self.vehicles.values():
            if abs(x - v.x) <= radius + 18 and abs(y - v.y) <= radius + 18:
                pos = v.x, v.y, v.h
                offer(v.id, pos, _bounds(pos, (hypot(v.length, v.width, v.height),) * 3))
        for stop in self.stops.values():
            if abs(x - stop.x) <= radius + 15 and abs(y - stop.y) <= radius + 15:
                record = self.get(stop.id)
                offer(stop.id, record["local"], record["bounds"])
                for hook in record["surfaces"]:
                    offer(hook["id"], hook["local"], hook["bounds"])
        for key in self.travellers:
            if key=="passenger:exchange" and self.fabric.passenger is None:continue
            item=self.get(key)
            offer(key,item["local"],item["bounds"])
        for key,body in self.high.items():
            if body.bottom-radius<=h<=body.top+radius and body.covers(x,y,radius):
                offer(key,(body.x,body.y,body.top),body.bounds)
                if key in self.stacks:
                    outlet=self.stacks[key]
                    offer(key+"#exhaust",outlet,(outlet,outlet))
        landmark = self.get(LANDMARK)
        for hook in (landmark, *landmark["surfaces"]):
            offer(hook["id"], hook["local"], hook["bounds"])
        for i in range(max(-19, floor((x - radius) / BLOCK) - 1), min(19, floor((x + radius) / BLOCK) + 2)):
            for j in range(max(-19, floor((y - radius) / BLOCK) - 1), min(19, floor((y + radius) / BLOCK) + 2)):
                area = _district(i, j)
                if area in self.areas:
                    if abs(h) <= radius:
                        record = self.get(area)
                        offer(area, record["local"], record["bounds"])
                    for key in self.areas[area]:
                        if key == LANDMARK:
                            continue
                        lot = self.lots[key]
                        px, py, _ = lot["position"]
                        w, d, _ = lot["size"]
                        if abs(x - px) <= radius + 0.55 * w + 4 and abs(y - py) <= radius + 0.55 * d + 4:
                            offer(key, lot["position"], _structure(key)[0])
                p = (i, j)
                if p in NODES:
                    pos = i * BLOCK, j * BLOCK, 0
                    offer(sector(p), pos, _bounds(pos, (92, 92, 0)))
                    for q in NODES[p]:
                        edge = p, q
                        if abs(h) <= radius:
                            position, bounds, _ = _corridor(edge, None)
                            offer(_road(edge), position, bounds)
                        for kind, lane in LANES.items():
                            if abs(h - lane.altitude) <= radius + lane.height / 2:
                                position, bounds, _ = _corridor(edge, kind)
                                offer(_lane(kind, edge), position, bounds)
        result = []
        candidates.sort()
        for gap, _, key in candidates[:limit]:
            record = self.get(key)
            record["distance"] = gap
            result.append(record)
        return result
