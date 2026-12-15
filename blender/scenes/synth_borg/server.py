"""Loopback city controls. Only tick reads Blender or changes the simulation."""

from collections import deque
from concurrent.futures import Future
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from math import isfinite
from pathlib import Path
from queue import Empty, Full, Queue
import socket
import struct
from threading import Event, Thread
import time
from urllib.parse import parse_qsl, urlsplit

import blender_osc_bridge as bridge
import numpy as np

from .layout import heading, plane
from .traffic import BLOCK, OPEN_LINKS


LOCAL = "127.0.0.1"
HERE = Path(__file__).resolve().parent


def _wire(row, value):
    if type(value) is not int and (type(value) is not float or not isfinite(value)):
        raise ValueError("Supply a finite number")
    value = min(row["max"], max(row["min"], value))
    return round(value) if row["kind"] == "int" else float(value)


def _project_map(points):
    points = np.asarray(points).reshape(-1, 2)
    x, y = plane(points[:, 0], points[:, 1])
    return np.rint(np.column_stack((x, y))).astype(int).tolist()


def _street_map(stops):
    streets = sorted({tuple(sorted(edge)) for edge in OPEN_LINKS})
    nodes = {node for street in streets for node in street}
    west = min(x for x, _ in nodes)
    south = min(y for _, y in nodes)
    span = max(x for x, _ in nodes) - west + 1
    links = []
    indices = {}
    for i, (a, b) in enumerate(streets):
        indices[a, b] = indices[b, a] = i
        points = _project_map([(BLOCK * (a[0] + (b[0] - a[0]) * t / 8),
                                BLOCK * (a[1] + (b[1] - a[1]) * t / 8)) for t in range(9)])
        ai, bi = ((y - south) * span + x - west for x, y in (a, b))
        links.append((ai, bi, points))
    positions = _project_map([stop[2:4] for stop in stops])
    stations = [(stop[0], *xy) for stop, xy in zip(stops, positions)]
    x, y = zip(*(point for _, _, path in links for point in path), *positions)
    return dict(bounds=(min(x), min(y), max(x), max(y)), links=links, stops=stations), indices


class Server:
    def __init__(self, fabric, catalog, osc_port=9201, page_port=9210, contract=None):
        self.fabric, self.catalog = fabric, catalog
        source = Path(contract) if contract else HERE.parents[2] / "osc" / "contract.json"
        rows = json.loads(source.read_text())["controls"]
        self.rows = {r["address"]: r for r in rows if "borg" in (r.get("blender") or {}).get("scenes", ())}
        self.controls = [{k: r[k] for k in ("address", "kind", "label", "group", "min", "max", "default", "plain", "stops")
                          if k in r} for r in self.rows.values()]
        self._keys = {bridge.prop_name(a): a for a in self.rows}
        self._defaults = {a: r["default"] for a, r in self.rows.items()}
        self._triggers = {a for a, r in self.rows.items() if r["kind"] == "trigger"}
        self._cameras = {s["wire"]: s["name"] for s in self.rows["/vj/city_view"]["stops"]}
        self.c = {a[4:]: value for a, value in self._defaults.items()}
        manifest=HERE.parents[2]/"show.json"
        self.version=json.loads(manifest.read_text())["version"] if manifest.is_file() else None
        self.camera = self.playing = None
        self.takeover = bridge.Takeover()
        self.clock = time.monotonic
        self._high = {}
        self._events = deque(maxlen=64)
        self._frames = deque()
        self._jobs = Queue(maxsize=64)
        self._preview = Event()
        self._image = None
        self._page = (HERE / "control.html").read_bytes()
        self._entities = catalog.summary()
        self._stops = [(s.id, s.name, s.x, s.y, s.h, s.kind) for s in fabric.traffic.stops.values()]
        self._map, self._street_indices = _street_map(self._stops)
        self._udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self._udp.setblocking(False)
            self._udp.bind((LOCAL, osc_port))
            self.osc_port = self._udp.getsockname()[1]
            self.osc = dict(port=self.osc_port, received=0, messages=0, applied=0, ignored=0, errors=0)
            self._http = ThreadingHTTPServer((LOCAL, page_port), self._handler())
        except Exception:
            self._udp.close()
            raise
        self.page_port = self._http.server_port
        self._unsubscribe = fabric.subscribe("*", self._event)
        self.snapshot = self._snapshot(self.clock())
        self._thread = Thread(target=self._http.serve_forever, args=(0.05,), daemon=True)
        self._thread.start()

    def _event(self, event):
        if event["kind"] != "pulse":
            self._events.append(event)

    def _handler(self):
        owner = self

        class Handler(BaseHTTPRequestHandler):
            timeout = 2

            def log_message(self, *args):
                pass

            def send(self, data, status=200, mime="application/json", preview=None):
                if mime == "application/json":
                    data = json.dumps(data, allow_nan=False, separators=(",", ":")).encode()
                self.send_response(status)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                if preview:
                    self.send_header("X-Borg-Camera", json.dumps(preview[1]))
                    self.send_header("X-Borg-Frame", str(preview[2]))
                self.end_headers()
                self.wfile.write(data)

            def request_api(self):
                host = self.headers.get("Host", "").lower()
                origin = self.headers.get("Origin")
                if host not in (f"localhost:{owner.page_port}", f"{LOCAL}:{owner.page_port}") or (
                        origin and origin != "http://" + host):
                    return self.send({"error": "Use the local address"}, 403)
                try:
                    url = urlsplit(self.path)
                    path = url.path
                    if self.command == "GET":
                        if path in ("/", "/index.html"):
                            return self.send(owner._page, mime="text/html; charset=utf-8")
                        if path == "/preview.bmp":
                            owner._preview.set()
                            preview = owner._image
                            return self.send(preview[0] if preview else b"", 200 if preview else 204, "image/bmp", preview)
                        if path == "/api/state":
                            return self.send(owner.snapshot)
                        if path == "/api/map":
                            return self.send(owner._map)
                        if path == "/api/entities":
                            return self.send(owner._entities)
                        if path not in ("/api/near", "/api/entity"):
                            return self.send({"error": "Unknown endpoint"}, 404)
                        body = dict(parse_qsl(url.query, max_num_fields=5))
                    else:
                        if path not in ("/api/set", "/api/defaults", "/api/effect"):
                            return self.send({"error": "Unknown endpoint"}, 404)
                        if self.headers.get_content_type() != "application/json":
                            return self.send({"error": "Use application/json"}, 415)
                        size = int(self.headers.get("Content-Length", 0))
                        if not 0 <= size <= 16384:
                            return self.send({"error": "Invalid request length"}, 413)
                        body = json.loads(self.rfile.read(size) or b"{}")
                        if not isinstance(body, dict):
                            raise ValueError
                        if path in ("/api/set", "/api/defaults"):
                            values = owner._defaults if path == "/api/defaults" else owner._values(body)
                            owner._jobs.put_nowait((path, values, None))
                            return self.send({"ok": True})
                    result = Future()
                    owner._jobs.put_nowait((path, body, result))
                    try:
                        return self.send(result.result(timeout=1.5))
                    except TimeoutError:
                        result.cancel()
                        return self.send({"error": "Scene busy"}, 503)
                except (TypeError, ValueError, OverflowError, RecursionError):
                    self.send({"error": "Invalid request"}, 400)
                except KeyError:
                    self.send({"error": "Unknown entity"}, 404)
                except Full:
                    self.send({"error": "Scene busy"}, 503)

            do_GET = do_POST = request_api

        return Handler

    def _values(self, body):
        if not body or not body.keys() <= self._keys.keys():
            raise ValueError("Unknown control")
        return {self._keys[k]: _wire(self.rows[self._keys[k]], value) for k, value in body.items()}

    def _query(self, path, body):
        if path == "/api/near":
            return self.catalog.near(float(body["x"]), float(body["y"]), float(body["h"]),
                                     float(body.get("radius", 120)), int(body.get("limit", 12)))
        if path == "/api/entity":
            record = self.catalog.get(body["id"])
            if not record:
                raise KeyError
            return record
        strength = body.get("strength", 1.0)
        if type(strength) not in (float, int):
            raise ValueError
        return self.catalog.effect(body["kind"], body["id"], strength)

    def _receive(self, pulses):
        latest = {}
        for _ in range(bridge.MAX_PER_TICK):
            try:
                packet, _ = self._udp.recvfrom(65535)
            except BlockingIOError:
                break
            except OSError:
                self.osc["errors"] += 1
                break
            self.osc["received"] += 1
            try:
                messages = bridge.parse_packet(packet)
            except (ValueError, struct.error, RecursionError):
                self.osc["errors"] += 1
                continue
            for address, _, args in messages:
                self.osc["messages"] += 1
                row = self.rows.get(address)
                value = next((x for x in args if type(x) in (int, float)), None)
                if row is None or value is None:
                    self.osc["ignored"] += 1
                    continue
                if not isfinite(value):
                    self.osc["errors"] += 1
                    continue
                value = _wire(row, value)
                if address in self._triggers:
                    if value >= 0.5:
                        if address not in self._high:
                            pulses.append((address, value))
                            self.osc["applied"] += 1
                        self._high[address] = value
                    else:
                        self._high.pop(address, None)
                else:
                    latest[address] = value
        return latest

    def _touch(self, values, now, pulses):
        accepted = self.takeover.admit(values, "web", now, self._pause(), self._triggers.__contains__)
        for address, value in accepted.items():
            if address in self._triggers:
                if value >= 0.5:
                    pulses.append((address, value))
            else:
                self.c[address[4:]] = value

    def _pause(self):
        return self.c["takeover"] * self.rows["/vj/takeover"]["blender"]["max"]

    def tick(self):
        now = self.clock()
        pulses = []
        latest = self._receive(pulses)
        values = self.takeover.release(now, self._pause())
        values.update(self.takeover.admit(latest, "osc", now, self._pause()))
        self.osc["applied"] += len(values)
        for address, value in values.items():
            self.c[address[4:]] = value
        for _ in range(16):
            try:
                path, body, result = self._jobs.get_nowait()
            except Empty:
                break
            if result is None:
                self._touch(body, now, pulses)
            elif result.set_running_or_notify_cancel():
                try:
                    result.set_result(self._query(path, body))
                except (ValueError, KeyError, TypeError, OverflowError) as error:
                    result.set_exception(error)
        for address in self._triggers:
            self.c[address[4:]] = self._high.get(address, 0)
        for address, level in pulses:
            key = address[4:]
            self.c[key] = level
            fleet = self.fabric.traffic.vehicles
            rider=self.c["rider"] % len(fleet)
            self.fabric.cue(key,level,fleet[rider].destination,rider)
        self.snapshot = self._snapshot(now)
        return self.c

    def _snapshot(self, now):
        bpy = bridge.bpy
        namespace = bpy.app.driver_namespace if bpy else {}
        if self._preview.is_set():
            self._preview.clear()
            namespace["syphon_preview_wanted"] = time.time()
        sender = namespace.get("syphon_out")
        frames = sender.frames if sender else 0
        image = namespace.get("syphon_preview")
        if not image or not sender or not sender.previews:
            self._image = None
        elif self._image is None or image is not self._image[0]:
            self._image = (image, self.camera, frames)
        self._frames.append((now, frames))
        while self._frames and self._frames[0][0] < now - 1:
            self._frames.popleft()
        t, n = self._frames[0]
        fps = round((frames - n) / (now - t), 1) if frames >= n and now > t else 0
        screen = bpy.context.screen if bpy else None
        playing = bool(screen and screen.is_animation_playing) if self.playing is None else self.playing
        holds = self.takeover.state(now, self._pause())
        field = self.fabric.field
        fleet = self.fabric.traffic.vehicles
        return dict(scene="SYNTH-BORG", version=self.version, camera=self.camera or self._cameras.get(self.c["city_view"]),
                    fps=fps, playing=playing, syphon=dict(frames=frames, failed=bool(sender and sender.failed)),
                    controls=self.controls, values={"vj_" + k: v for k, v in self.c.items()},
                    holds=holds, osc=dict(self.osc, hold=sorted(holds)), city=self.fabric.summary(self.c["rider"]),
                    grid=(field[:, :, 0] + 0.6 * field[:, :, 1]).ravel().tolist(),
                    stops=self._stops, agents=[(v.id, v.x, v.y, v.h, v.heading, v.kind) for v in fleet],
                    events=list(self._events), map=self._map_state(fleet))

    def _map_state(self, fleet):
        rider = fleet[self.c["rider"] % len(fleet)]
        streets = self._street_indices
        density = self.c["swarm"]
        sample = self.fabric.swarm[:, ::12, :2]
        motes = sample[self.fabric.noise[:, ::12, 3] > 1 - density]
        signals = [event for event in self._events if event["kind"] == "signal" and
                   0 <= self.fabric.time - event["time"] < 2]
        origins = _project_map([event["location"][:2] for event in signals])
        return dict(agents=_project_map([(v.x, v.y) for v in fleet]), motes=_project_map(motes),
                    heading=round(heading(rider.x, rider.y, rider.heading), 4),
                    route=[streets[edge] for edge in rider.route if edge in streets],
                    closed=sorted({streets[edge] for edge in self.fabric.traffic.closed if edge in streets}),
                    signals=[(*xy, round(self.fabric.time - event["time"], 2)) for event, xy in zip(signals, origins)])

    def close(self):
        if self._unsubscribe is None:
            return
        self._unsubscribe()
        self._unsubscribe = None
        self._udp.close()
        self._http.shutdown()
        self._http.server_close()
        self._thread.join()
