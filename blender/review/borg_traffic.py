"""Run the city fleet without Blender. Report clearances, service and replay checks as JSON."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from math import cos, floor, hypot, remainder, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scenes" / "synth_borg"))
from traffic import BLOCK, DISRUPTION, HZ, LANES, Traffic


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
                                 v.destination, v.route, v.departure_at) for v in tr.vehicles]).encode())
            digest.update(repr([(s.id, s.arrivals, s.departures, s.waiting) for s in tr.stops.values()]).encode())
        if not measure:
            continue
        buckets = {}
        for i, v in enumerate(tr.vehicles):
            assert 0 <= v.load <= v.capacity and v.speed >= 0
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
            bx, by = floor(v.x / 48), floor(v.y / 48)
            scale = (16000 + v.h) / hypot(v.x, v.y, 16000)
            x, y, z = v.x * scale, v.y * scale, 16000 * (scale - 1)
            for a in (bx - 1, bx, bx + 1):
                for b in (by - 1, by, by + 1):
                    for other, u, w, h in buckets.get((a, b), ()):
                        gap = hypot(x - u, y - w, z - h) - bounds[v.kind] - bounds[other.kind]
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
                              min_projected_sphere_clearance_m=round(nearest, 3), road_offset_bound_m=round(max_road, 3),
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


def check_catalog(seed, count):
    from math import dist
    from time import perf_counter

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scenes"))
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
    keys = {ROOT, LANDMARK, *catalog.lots, *catalog.areas, *catalog.roads, *catalog.stops, *catalog.vehicles}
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
    assert catalog.get("missing") is None and catalog.get("block:missing#roof") is None
    assert catalog.get(EXCHANGE)["parent"] == LANDMARK
    assert catalog.near(120, -26, 78, radius=1, limit=1)[0]["id"] == EXCHANGE
    assert catalog.near(84, -34.66, 78.3, radius=0.1, limit=1)[0]["id"] == LANDMARK + "#post2"
    events = Counter()
    boarding = []

    def observe(event):
        kind = event["kind"]
        events[kind] += 1
        assert set(summary["events"][kind]) <= event["payload"].keys()
        if kind == "boarding" and event["payload"]["vehicle"] == "vehicle:0000":
            boarding.append(event)

    remove = first.subscribe("*", observe)
    first.signal()
    for _ in range(150 * 30):
        first.advance(1 / 30, {})
        if boarding:
            break
    assert boarding and boarding[0]["source"] == EXCHANGE
    assert catalog.get("vehicle:0000#door")["links"] == (EXCHANGE + "#boarding",)
    assert catalog.get(EXCHANGE + "#boarding")["local"] == boarding[0]["location"]
    first.traffic.disturb(0.25)
    lane = "lane:transit:-1,0:0,0"
    assert catalog.get(lane)["state"]["closed"]
    first.advance(10, {})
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
                          seeds=(seed, seed + 1), events=events, boarding=boarding[0]), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--count", type=int, default=160)
    parser.add_argument("--seconds", type=int, default=120)
    parser.add_argument("--rates", type=int, nargs="+", default=[HZ, 24, 90])
    parser.add_argument("--catalog", action="store_true", help="Check the spatial index and Fabric with the project venv")
    args = parser.parse_args()
    if args.catalog:
        check_catalog(args.seed, args.count)
        sys.exit(0)
    check_wait(args.seed)
    check_service(args.seed, args.count)
    primary = run(args.seed, args.count, args.seconds, args.rates[0], True)
    for rate in args.rates[1:]:
        assert run(args.seed, args.count, args.seconds, rate, False) == primary, rate
    print(json.dumps(dict(rates=args.rates, replay_sha256=primary, blocked_stop_recovered=True)))
