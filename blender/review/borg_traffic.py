"""Run the city fleet without Blender. Report clearances, service and replay checks as JSON."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from math import cos, degrees, floor, hypot, remainder, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scenes"))
from synth_borg.traffic import BLOCK, CORNER, DISRUPTION, HZ, LANES, NODES, OPEN_LINKS, Traffic, make_stops


def clearance(a, b, relative):
    from synth_borg.catalog import _frame

    axes = []
    sizes = []
    for v in (a, b):
        frame = _frame((v.x, v.y, v.h), v.heading, v.pitch, v.bank)
        axes.extend((frame["right"], frame["forward"], frame["up"]))
        sizes.extend((v.width / 2, v.length / 2, v.height / 2))
    best = -float("inf")
    for x, y, z in axes:
        length = abs(x * relative[0] + y * relative[1] + z * relative[2])
        span = sum(r * abs(x * i + y * j + z * k) for (i, j, k), r in zip(axes, sizes))
        best = max(best, length - span)
    return best


def road_distance(v):
    x, y = abs(remainder(v.x, BLOCK)), abs(remainder(v.y, BLOCK))
    c, s = abs(cos(v.heading)), abs(sin(v.heading))
    length = (v.length + abs(sin(v.pitch)) * (v.height + abs(sin(v.bank)) * v.width)) / 2
    width = (v.width + abs(sin(v.bank)) * v.height) / 2
    bound = min(x + length * c + width * s, y + length * s + width * c)
    if x > 80 or y > 80:
        return bound
    dx, dy = remainder(v.x, BLOCK), remainder(v.y, BLOCK)
    c, s = cos(v.heading), sin(v.heading)
    diagonal = max(abs(dx + dy) + abs(c + s) * length + abs(c - s) * width,
                   abs(dx - dy) + abs(c - s) * length + abs(c + s) * width)
    return min(bound, diagonal / 2)


def exercise(tr, frame, hz):
    if frame == 7 * hz:
        tr.close(DISRUPTION[0], False)
    if frame == 14 * hz:
        tr.disturb(0.6)
    if frame == 16 * hz:
        tr.close(DISRUPTION[1])
    if frame in (19 * hz, 57 * hz):
        tr.surge()
    if frame == 32 * hz:
        assert tr.closed == {DISRUPTION[1]}
    if frame == 35 * hz:
        tr.close(DISRUPTION[1], False)
    if frame == 53 * hz:
        tr.disturb()


def run(seed, count, seconds, hz, measure):
    from synth_borg.fabric import project

    tr = Traffic(seed, count)
    digest = sha256()
    events = Counter()
    states = set()
    service = []
    arrivals = set()
    still = [0] * count
    last = [(v.x, v.y, v.h) for v in tr.vehicles]
    bounds = {kind: hypot(s.length, s.width, s.height) / 2 for kind, s in LANES.items()}
    nearest, longest, max_road, max_step = float("inf"), 0, 0, 0
    for frame in range(seconds * hz):
        exercise(tr, frame, hz)
        before = tr.time
        if frame == hz // 6:
            part = 1 / 6 - frame / hz
            tr.advance(part)
            tr.close(DISRUPTION[0])
            assert DISRUPTION[0] not in tr.vehicles[0].route
            tr.advance(1 / hz - part)
        else:
            tr.advance(1 / hz)
        for event in tr.drain_events():
            digest.update(repr(event).encode())
            kind = event["kind"]
            events[kind] += 1
            if kind in ("arrival", "departure"):
                stop = tr.stops[event["payload"]["stop"]]
                assert event["location"] == (stop.x, stop.y, stop.h), event
                if kind == "arrival":
                    arrivals.add(event["source"])
                if event["source"] == "vehicle:0000":
                    service.append((kind, stop.name, round(event["time"], 3)))
        if (frame + 1) % hz == 0:
            digest.update(repr([(v.id, v.edge, v.x, v.y, v.h, v.heading, v.speed, v.state, v.load,
                                 v.acceleration, v.mass_kg, v.bank, v.pitch,
                                 v.destination, v.route, v.departure_at) for v in tr.vehicles]).encode())
            digest.update(repr([(s.id, s.arrivals, s.departures, s.waiting) for s in tr.stops.values()]).encode())
        if not measure:
            continue
        buckets = {}
        for i, v in enumerate(tr.vehicles):
            assert 0 <= v.load <= v.capacity and v.speed >= 0
            assert v.mass_kg == v.empty_kg + v.payload_kg == v.empty_kg + v.load * v.lane.unit_kg
            assert v.edge in OPEN_LINKS
            assert v.route[0] == v.edge and (v.blocked or v.route[-1] == tr.stops[v.destination].edge)
            assert v.h >= v.height / 2
            states.add(v.state)
            still[i] = still[i] + 1 if v.speed < 0.05 and v.state != "dwell" else 0
            longest = max(longest, still[i])
            road = road_distance(v)
            assert road <= 38, (v.id, tr.time, road, vars(v))
            max_road = max(max_road, road)
            x, y, h = last[i]
            step = hypot(x - v.x, y - v.y, h - v.h)
            assert step <= v.cruise * (tr.time - before) + 0.01, (v.id, tr.time, step, vars(v))
            max_step = max(max_step, step)
            last[i] = v.x, v.y, v.h
            x, y, z = project(v.x, v.y, v.h)
            bx, by = floor(x / 48), floor(y / 48)
            for a in (bx - 1, bx, bx + 1):
                for b in (by - 1, by, by + 1):
                    for other, u, w, h in buckets.get((a, b), ()):
                        gap = hypot(x - u, y - w, z - h) - bounds[v.kind] - bounds[other.kind]
                        if gap < 2:
                            gap = max(gap, clearance(v, other, (x - u, y - w, z - h)))
                        assert gap > 0, (tr.time, gap, vars(v), vars(other))
                        nearest = min(nearest, gap)
            buckets.setdefault((bx, by), []).append((v, x, y, z))
    if measure:
        assert events["arrival"] and events["departure"] and events["reroute"]
        assert not tr.closed
        assert longest / hz < 60, (longest / hz, max(still) / hz)
        assert service and service[0][:2] == ("arrival", "Night Exchange"), service
        print(json.dumps(dict(seed=seed, vehicles=count, seconds=seconds, geometry_hz=hz, events=events,
                              vehicles_served=len(arrivals), states=sorted(states), passenger_line=service,
                              max_stationary_outside_dwell_s=round(longest / hz, 3),
                              min_projected_hull_clearance_m=round(nearest, 3), road_offset_bound_m=round(max_road, 3),
                              max_step_m=round(max_step, 4)), indent=2))
    return digest.hexdigest()


def check_wait(seed):
    tr = Traffic(seed, 1)
    other = Traffic(seed + 1, 1)
    assert [(s.id, s.x, s.y, s.h) for s in tr.stops.values()] == [
        (s.id, s.x, s.y, s.h) for s in other.stops.values()]
    v = tr.vehicles[0]
    assert v.cruise != other.vehicles[0].cruise
    edge = tr.stops[v.destination].edge
    tr.close(edge)
    tr.advance(12)
    assert v.state == "blocked" and not v.speed
    tr.close(edge, False)
    tr.advance(40)
    assert tr.stops["stop:night_exchange"].arrivals
    assert not tr.closed


def check_links():
    stops = make_stops()
    assert all(stop.edge in OPEN_LINKS for stop in stops.values())
    assert all((b, a) in OPEN_LINKS for a, b in OPEN_LINKS)
    assert all(((i, 0), (i + 1, 0)) in OPEN_LINKS for i in range(-3, 1))
    for closed in ((), DISRUPTION):
        available = OPEN_LINKS.difference(closed)
        for reverse in (False, True):
            pending = [stops["stop:west_works"].edge]
            seen = set(pending)
            while pending:
                a, b = pending.pop()
                for c in NODES[a if reverse else b]:
                    edge = (c, a) if reverse else (b, c)
                    if c not in (a, b) and edge in available and edge not in seen:
                        pending.append(edge)
                        seen.add(edge)
            assert seen == available, available - seen
    print(json.dumps(dict(directed_links=len(OPEN_LINKS), degrees=Counter(map(len, NODES.values())),
                          connected_during_disruption=True)))


def check_load(seed):
    runs = []
    reference = None
    for full in (False, True):
        traffic = Traffic(seed, 1)
        traffic.close(DISRUPTION[0])
        vehicle = traffic.vehicles[0]
        vehicle.load = vehicle.capacity if full else 0
        vehicle.progress, vehicle.speed = CORNER, 0
        vehicle.pose()
        route = vehicle.route
        if full:
            assert route == reference
        else:
            reference = route
        result = dict(mass_kg=vehicle.mass_kg, payload_kg=vehicle.payload_kg)
        accel = braking = lean = jerk = 0
        for _ in range(120 * HZ):
            previous = vehicle.acceleration
            traffic.advance(1 / HZ)
            accel = max(accel, vehicle.acceleration)
            braking = max(braking, -vehicle.acceleration)
            lean = max(lean, abs(vehicle.bank))
            jerk = max(jerk, abs(vehicle.acceleration - previous) * HZ)
            if vehicle.state == "dwell":
                break
            assert jerk <= vehicle.jerk + 1e-6
        stop = traffic.stops[vehicle.destination]
        assert (vehicle.x, vehicle.y, vehicle.h) == (stop.x, stop.y, stop.h)
        assert vehicle.state == "dwell" and vehicle.bank == vehicle.speed == vehicle.acceleration == 0
        result.update(accel_m_s2=round(accel, 3), braking_m_s2=round(braking, 3), bank_deg=round(degrees(lean), 3),
                      jerk_m_s3=round(jerk, 3), dock_s=round(traffic.time, 3))
        runs.append(result)
    empty, loaded = runs
    assert all(empty[k] > loaded[k] > 0 for k in ("accel_m_s2", "braking_m_s2", "bank_deg"))
    assert loaded["dock_s"] > empty["dock_s"]
    print(json.dumps(dict(route=route, empty=empty, loaded=loaded)))


def check_service(seed, count):
    tr = Traffic(seed, count)
    v = tr.vehicles[0]
    target = tr.stops[v.destination]
    platform = float("inf")
    crossed = False
    for _ in range(150 * HZ):
        tr.advance(1 / HZ)
        if -1 < v.x < 1 and abs(v.y) < 38:
            crossed = True
        if abs(v.x - target.x) < 52 and v.y < 0:
            half = (v.length + abs(sin(v.pitch)) * v.height) / 2
            side = half * abs(sin(v.heading)) + v.width / 2 * abs(cos(v.heading))
            platform = min(platform, v.y + 32 - side)
        for event in tr.drain_events():
            if event["source"] != v.id:
                continue
            if event["kind"] == "arrival":
                assert event["payload"]["stop"] == target.id and crossed
                arrival = event["time"]
                exchange = event["payload"]
            if event["kind"] == "departure":
                assert platform > 0 and event["time"] >= exchange["departure_at"]
                print(json.dumps(dict(direct_service=target.name, arrival=arrival, departure=tr.time,
                                      platform_side_clearance_m=round(platform, 3), exchange=exchange)))
                return
    raise AssertionError("The passenger service did not depart")


def check_ride(seed, count, seconds):
    from math import dist

    import numpy as np
    from synth_borg.camera import Director
    from synth_borg.fabric import project, unproject

    fleet = Traffic(seed, count)
    cameras = [Director(seed) for _ in fleet.vehicles[:16]]
    previous = [None] * len(cameras)
    stats = {name: dict(max_step_m=0., offset_half_frame=0., turning_frames=0) for name in LANES}
    for frame in range(30 * seconds):
        fleet.advance(1 / 30)
        for i, (car, camera) in enumerate(zip(fleet.vehicles, cameras)):
            camera.time += 1 / 30
            pos, aim, lens, roll = camera.follow(1 / 30, car, .3)
            x, y, h = unproject(pos)
            assert min(abs(remainder(x, BLOCK)), abs(remainder(y, BLOCK))) <= 24 and h >= 4.79
            forward = np.subtract(aim, pos)
            to_car = np.subtract(project(car.x, car.y, car.h), pos)
            assert forward @ to_car > 0 and abs(roll) < 0.5
            offset = hypot(*np.cross(forward, to_car)) * lens / ((forward @ to_car) * 10.125)
            row = stats[car.kind]
            row["offset_half_frame"] = max(row["offset_half_frame"], float(offset))
            row["turning_frames"] += int(car.state == "turn")
            if frame:
                row["max_step_m"] = max(row["max_step_m"], dist(previous[i], pos))
            previous[i] = pos
    print(json.dumps(dict(seed=seed, seconds=seconds, cameras=len(cameras), ride=stats)))
    assert all(row["max_step_m"] < 3 and row["offset_half_frame"] < 1 for row in stats.values()), stats


def check_pulses(seed, count):
    import numpy as np
    from synth_borg.fabric import CIRCUITS, Fabric

    def levels(f):
        return np.array([*f.current.max((0,1)), f.drive.max(), f.flash])

    for key, name in enumerate(CIRCUITS):
        f, baseline = Fabric(seed,count), Fabric(seed,count)
        target = min(5, count - 1)
        events = []
        f.subscribe("signal", events.append)
        f.signal(circuit=key, rider=target)
        for _ in range(6):
            f.advance(1 / 30, {})
            baseline.advance(1 / 30, {})
        response = levels(f) - levels(baseline)
        assert response[key] > .3 and np.max(np.abs(np.delete(response, key))) < .0001, response
        assert events[0]["payload"]["circuit"] == name
        if name == "vehicle":
            assert np.flatnonzero(f.drive).tolist() == [target]
            assert events[0]["payload"]["recipient"] == f.traffic.vehicles[target].id
        assert f.traffic.activity == baseline.traffic.activity
        f.advance(1.45, {})
        tail = levels(f)[key] if key >= 3 else f.current[8, 8, key]
        assert tail < response[key]
        if name=="vehicle":
            heat=float(f.heat[target])
            assert heat>tail and np.flatnonzero(f.heat).tolist()==[target]
            print("Receiver",target,"afterglow",round(heat,3))
        print(name, response.round(3).tolist(), round(float(tail), 3))
    f = Fabric(seed,count)
    events = []
    f.subscribe("signal", lambda event: events.append(event["payload"]["circuit"]))
    for _ in range(50):
        f.cue("signal")
    assert set(events) == set(CIRCUITS) and all(a != b for a,b in zip(events, events[1:]))


def check_catalog(seed, count):
    from math import dist
    from time import perf_counter

    from synth_borg.catalog import Catalog, LANDMARK, ROOT
    from synth_borg.fabric import EXCHANGE, Fabric, sector, unproject

    first = Fabric(seed, count)
    second = Fabric(seed + 1, count)
    begin = perf_counter()
    catalog = Catalog(first)
    init_ms = 1000 * (perf_counter() - begin)
    other = Catalog(second)
    summary = catalog.summary()
    assert summary == other.summary()
    keys = {ROOT, LANDMARK, *catalog.lots, *catalog.areas, *catalog.roads, *catalog.stops, *catalog.vehicles, *catalog.high, *catalog.travellers}
    keys.update(sector(p) for p in first.neighbours)
    keys.update("lane:" + kind + ":" + road[5:] for kind in LANES for road in catalog.roads)
    assert len(keys) == 1 + sum(summary["counts"].values())
    surface_ids, exits = set(), set()
    for key in sorted(keys):
        item = catalog.get(key)
        alternate = other.get(key)
        assert item["id"] == alternate["id"] == key
        if item["kind"] != "vehicle":
            assert item["local"] == alternate["local"]
        assert item["parent"] in keys or key == ROOT
        assert set(item["links"]) <= keys
        json.dumps(item, allow_nan=False)
        for record in (item, *item["surfaces"]):
            assert dist(record["local"], unproject(record["world"])) < 1e-7
            frame = record["transform"]
            for axis in ("right", "forward", "up"):
                assert abs(hypot(*frame[axis]) - 1) < 1e-7
            if record["kind"] == "surface":
                surface_ids.add(record["id"])
                exits.update(record["links"])
                assert abs(hypot(*record["normal"]) - 1) < 1e-7
    assert exits <= keys | surface_ids
    assert len(catalog.stacks)>0
    for key,point in catalog.stacks.items():
        assert catalog.get(key+"#exhaust")["local"]==point
    assert catalog.get("missing") is None and catalog.get("block:missing#roof") is None
    assert catalog.get(EXCHANGE)["parent"] == LANDMARK
    assert catalog.near(120, -26, 78, radius=1, limit=1)[0]["id"] == EXCHANGE
    assert catalog.near(84, -34.66, 78.3, radius=0.1, limit=1)[0]["id"] == LANDMARK + "#post2"
    events = Counter()
    boarding = []
    reached = {}

    def observe(event):
        kind = event["kind"]
        events[kind] += 1
        if kind == "pulse" and event["payload"]["wave"] == 1:
            reached.setdefault(event["payload"]["hops"], event["time"])
        assert set(summary["events"][kind]) <= event["payload"].keys()
        if kind == "boarding" and event["payload"]["vehicle"] == "vehicle:0000":
            boarding.append(event)

    remove = first.subscribe("*", observe)
    first.signal()
    for frame in range(150 * 30):
        first.advance(1 / 30, {})
        if frame == 59:
            pulse, memory = map(float, first.field[8, 8, :2])
            residual = memory - float(first.floor[8, 8])
            assert residual > 0.1 and pulse < 0.01
        if boarding:
            break
    assert reached[0] < reached[1] < reached[4] < reached[8]
    assert boarding and boarding[0]["source"] == EXCHANGE
    assert catalog.get("vehicle:0000#door")["links"] == (EXCHANGE + "#boarding",)
    assert catalog.get(EXCHANGE + "#boarding")["local"] == boarding[0]["location"]
    first.cue("disrupt", 0.25)
    lane = "lane:transit:-1,0:0,0"
    assert catalog.get(lane)["state"]["closed"]
    first.advance(1, {})
    spread = first.scatter
    first.advance(9, {})
    assert spread > first.scatter > 0
    assert not catalog.get(lane)["state"]["closed"]
    target = LANDMARK + "#platform"
    for effect in summary["effects"]:
        event = catalog.effect(effect, target, 0.7)
        assert event["location"] == (120, -40, 75.75) and event["source"] == target
    for args in (("missing", target, 1), ("particles", "missing", 1), ("impact", target, -1)):
        try:
            catalog.effect(*args)
        except (ValueError, KeyError):
            continue
        raise AssertionError(args)
    assert all(events[kind] for kind in ("pulse", "arrival", "boarding", "departure", "closure"))
    remove()
    catalog.close()
    other.close()
    assert not first.subscribers["arrival"] and not first.subscribers["*"]
    print(json.dumps(dict(catalog=summary["counts"], init_ms=round(init_ms, 2), surfaces=len(surface_ids),
                          seeds=(seed, seed + 1), events=events, boarding=boarding[0], wave_seconds=reached,
                          residual=residual, pulse=pulse, spread=(spread, first.scatter)), indent=2))


def check_server(seed, count):
    from concurrent.futures import ThreadPoolExecutor, wait
    from http.client import HTTPConnection
    from select import select
    from socket import socket, AF_INET, SOCK_DGRAM
    from struct import pack
    from types import SimpleNamespace
    from unittest.mock import patch

    blender = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(blender), str(blender / "scenes")]
    import blender_osc_bridge as bridge
    from synth_borg.catalog import Catalog
    from synth_borg.fabric import Fabric
    from synth_borg.server import Server

    fabric = Fabric(seed, count)
    catalog = Catalog(fabric)
    server = Server(fabric, catalog, osc_port=0, page_port=0)
    source = socket(AF_INET, SOCK_DGRAM)
    source.bind(("127.0.0.1", 0))
    now = server.clock()
    server.clock = lambda: now

    def query(path, body=None, headers=None):
        client = HTTPConnection("127.0.0.1", server.page_port, timeout=3)
        try:
            client.request("GET" if body is None else "POST", path, None if body is None else json.dumps(body),
                           {"Content-Type": "application/json", **(headers or {})})
            response = client.getresponse()
            data = response.read()
            if response.headers.get_content_type() == "application/json":
                data = json.loads(data)
            return response.status, data
        finally:
            client.close()

    def request(path, body=None):
        with ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(query, path, body)
            while not task.done():
                server.tick()
                wait((task,), timeout=0.003)
            return task.result()

    def packet(data):
        source.sendto(data, ("127.0.0.1", server.osc_port))
        assert select((server._udp,), (), (), 1)[0]
        return server.tick()

    def bundle(*rows):
        data = b"#bundle\0" + pack(">Q", 1)
        for name, value in rows:
            message = bridge.encode_message("/vj/" + name, [value])
            data += pack(">I", len(message)) + message
        return packet(data)

    try:
        assert server._http.server_address[0] == server._udp.getsockname()[0] == "127.0.0.1"
        assert min(server.page_port, server.osc_port) > 10000
        assert b'id="vehicle-picker"' in query("/")[1]
        assert query("/api/state", headers={"Host": "elsewhere"})[0] == 403
        assert query("/api/set", {"vj_rain": 1}, {"Origin": "http://elsewhere"})[0] == 403
        for body in ({"vj_unknown": 1}, {"vj_rain": "wet"}, {"vj_rain": float("nan")}):
            assert query("/api/set", body)[0] == 400
        assert query("/preview.bmp")[0] == 204
        namespace = {"syphon_out": SimpleNamespace(frames=75, previews=1, failed=False), "syphon_preview": b"BM-stub"}
        context = SimpleNamespace(screen=SimpleNamespace(is_animation_playing=True))
        server.camera = 'Ride "North"\nCafé'
        with patch.object(bridge, "bpy", SimpleNamespace(app=SimpleNamespace(driver_namespace=namespace), context=context)):
            server.tick()
            assert namespace["syphon_preview_wanted"] > 0
            assert query("/preview.bmp")[1] == namespace["syphon_preview"]
            state = query("/api/state")[1]
            assert state["playing"] and state["camera"] == server.camera
            assert state["syphon"] == {"frames": 75, "failed": False}
            namespace["syphon_out"].frames += 1
            server.camera = "Orbit"
            server.tick()
            assert server._image[1:] == (state["camera"], 75)
            namespace["syphon_preview"] = b"BM-new"
            server.tick()
            assert server._image[1:] == ("Orbit", 76)
            assert query("/api/state")[1]["syphon"]["frames"] > state["syphon"]["frames"]
        server.camera = None
        assert len(state["controls"]) == 25 and len(state["grid"]) == 289 and len(state["agents"]) == count
        assert query("/api/set", {"vj_rain": 1e308, "vj_height": -1e308})[0] == 200
        assert server.tick()["rain"] == 1 and server.c["height"] == 0
        assert query("/api/set", {"vj_city_view": 4, "vj_rider": 3, "vj_level": 0.89, "vj_takeover": 0.05})[0] == 200
        server.tick()
        assert server.snapshot["city"]["rider"]["id"] == "vehicle:0003" and server.snapshot["camera"] == "Ride"
        assert server.snapshot["holds"]["/vj/level"] == 3
        c = bundle(("level", 0.07), ("intensity", 0.63), ("swarm", -1), ("signal", 1), ("signal", 1),
                   ("signal", 0), ("signal", 1), ("signal", 0), ("unknown", 1))
        assert c["level"] == 0.89 and abs(c["intensity"] - 0.63) < 1e-6 and c["swarm"] == 0
        assert c["signal"] == 1 and fabric.totals["signal"] == 2
        assert server.tick()["signal"] == 0
        packet(b"invalid")
        packet(bridge.encode_message("/vj/fog", [float("inf")]))
        assert server.osc["received"] == 3 and server.osc["ignored"] == 1 and server.osc["errors"] == 2
        now += 3.01
        assert abs(server.tick()["level"] - 0.07) < 1e-6 and not server.snapshot["holds"]
        assert bundle(("shock", 1.5))["shock"] == 1.5
        bundle(("shock", 1.5))
        assert fabric.totals["signal"] == 3
        assert bundle(("shock", 0))["shock"] == 0
        for _ in range(2):
            assert query("/api/set", {"vj_signal": 1})[0] == 200
        server.tick()
        assert fabric.totals["signal"] == 5
        assert query("/api/defaults", {})[0] == 200 and server.tick()["rider"] == 0
        assert query("/api/entities")[1]["counts"]["vehicle"] == count
        assert request("/api/entity?id=stop:night_exchange")[1]["parent"] == "landmark:exchange"
        assert request("/api/entity?id=bad")[0] == 404
        assert request("/api/near?x=120&y=-26&h=78&radius=3&limit=1")[1][0]["id"] == "stop:night_exchange"
        assert request("/api/near?x=NaN&y=0&h=0")[0] == 400
        body = {"kind": "impact", "id": "landmark:exchange#platform", "strength": 0.55}
        assert request("/api/effect", body)[1]["location"] == [120, -40, 75.75]
        assert request("/api/effect", dict(body, kind="invalid"))[0] == 400
        assert request("/api/effect", dict(body, strength=2))[0] == 400
        assert request("/api/effect", dict(body, id="missing"))[0] == 404
        fabric.advance(1 / 30, {})
        server.tick()
        print(json.dumps(dict(page=server.page_port, osc=server.osc, controls=len(state["controls"]),
                              events=len(query("/api/state")[1]["events"]), syphon="stub", signals=5)))
    finally:
        server.close()
        catalog.close()
        source.close()


def check_transfer(seed,count):
    from math import dist
    from synth_borg.fabric import Fabric, EXCHANGE
    from synth_borg.transfer import GROUND, MARKET, LIFTS, LOBBY, RIDES, TIMES, journey
    from synth_borg.exchange import QUEUE
    import numpy as np

    for control in (0.,.47,1.):
        f=Fabric(seed,count)
        events=[]
        f.subscribe("transfer",events.append)
        arrivals=[]
        f.subscribe("arrival",lambda event:arrivals.append(event) if event["payload"]["stop"]==EXCHANGE else None)
        while not f.passenger and f.time<125:f.advance(.1,{"traffic":control})
        train=f.train
        assert train and arrivals[-1]["source"]==train.id and arrivals[-1]["payload"]["unloaded"]
        while f.time-f.trip_at<10.5:
            assert train.state=="dwell" and train.destination==EXCHANGE
            f.advance(.1,{"traffic":control})
        assert events[0]["payload"]["phase"]=="inbound"
        print(json.dumps(dict(traffic=control,first_arrival=f.trip_at,vehicle=train.id,unloaded=arrivals[-1]["payload"]["unloaded"])))
    positions=[]
    phases={}
    clear=float("inf")
    for t in np.arange(0,TIMES[-1]+.2,1/60):
        phase,point,angle,travel,gait,heights=journey(t)
        phases.setdefault(phase,t)
        if phase in ("ascent","descent"):
            car=0 if phase=="ascent" else 1
            assert dist(point,(*LIFTS[car],heights[car]))<1e-6 and not gait>.001
        if phase=="inside":assert dist(point,(*LOBBY,MARKET))<1e-6
        if t<=3.7:clear=min(clear,min(dist(point[:2],q) for q in QUEUE))
        positions.append((*point,*heights))
    assert list(phases)==list(RIDES) and clear>.65
    velocity=np.diff(np.array(positions),axis=0)*60
    speed=np.hypot(*velocity[:,:2].T).max()
    peak=np.max(np.abs(velocity[:,3:]))
    acceleration=np.max(np.abs(np.diff(velocity[:,3:],axis=0)*60))
    assert speed<1.76 and peak<12 and acceleration<1.3 and abs(positions[-1][2]-GROUND)<1e-6
    print(json.dumps(dict(phase_times=phases,queue_clearance=clear,peak_mps=speed,lift_mps=peak,
                         lift_acceleration=acceleration,samples=len(positions),rise=MARKET-GROUND)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--count", type=int, default=160)
    parser.add_argument("--seconds", type=int, default=120)
    parser.add_argument("--rates", type=int, nargs="+", default=[HZ, 24, 90])
    parser.add_argument("--transfer", action="store_true", help="Follow a passenger up to the market and back")
    parser.add_argument("--pulses", action="store_true", help="Compare five power recipients with a quiet run")
    parser.add_argument("--ride", action="store_true", help="Check the framing and motion of 16 Ride cameras")
    parser.add_argument("--catalog", action="store_true", help="Check the spatial index and Fabric with the project venv")
    parser.add_argument("--server", action="store_true", help="Check the controller on private ports with the project venv")
    args = parser.parse_args()
    if args.transfer:
        check_transfer(args.seed,args.count)
        sys.exit(0)
    if args.server:
        check_server(args.seed, args.count)
        sys.exit(0)
    if args.pulses:
        check_pulses(args.seed, args.count)
        sys.exit(0)
    if args.ride:
        check_ride(args.seed, args.count, args.seconds)
        sys.exit(0)
    if args.catalog:
        check_catalog(args.seed, args.count)
        sys.exit(0)
    check_links()
    check_load(args.seed)
    check_wait(args.seed)
    check_service(args.seed, args.count)
    primary = run(args.seed, args.count, args.seconds, args.rates[0], True)
    for rate in args.rates[1:]:
        assert run(args.seed, args.count, args.seconds, rate, False) == primary, rate
    print(json.dumps(dict(rates=args.rates, replay_sha256=primary, blocked_stop_recovered=True)))
