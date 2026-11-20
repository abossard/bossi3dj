"""Exercise the already-open Night Orchard II rehearsal project and read its actual program pixels.

Load a fresh --edition 2 --probe --bridge project, then run:
    .venv/bin/python tools/orchard_pad_check.py --out /tmp/orchard-pad-review

Each invocation creates a new audit directory below --out. Exit 1 means a check failed.
"""

import argparse
from collections import defaultdict
from datetime import datetime
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "osc"))
from lab import encode_message, parse_packet

HITS = {
    "HitBlast": "Blast",
    "HitShards": "Shards",
    "HitEcho": "Echo",
    "HitIris": "IrisHit",
    "HitOrbit": "OrbitHit",
    "HitFlare": "Flare",
}
PADS = (
    *HITS,
    "HitSupernova",
    "ClearHits",
    "HalfRate",
    "NormalRate",
    "DoubleRate",
    "ToggleBeatSync",
    "ToggleQuantize",
    "HoldRoll",
    "TapTempo",
    "HoldFreeze",
)
SIGNALS = {
    *HITS.values(),
    "BeatSeconds",
    "InstrumentPhase",
    "RateFactor",
    "QuantizeHits",
    "FreeSpeedMode",
    "TravelClock",
    "HitSupernova",
}
TARGET = ("127.0.0.1", 19346)
SERVER = "Night Orchard Rehearsal"


class Meters:
    """Timestamp incoming OSC independently of Syphon readback and image processing."""

    def __init__(self, udp):
        self.udp = udp
        self.events = defaultdict(list)
        self.lock = threading.Lock()
        self.closed = threading.Event()
        self.thread = threading.Thread(target=self.listen, daemon=True)

    def listen(self):
        while not self.closed.is_set():
            try:
                data = self.udp.recv(65535)
            except socket.timeout:
                continue
            now = time.monotonic()
            for address, _, values, _ in parse_packet(data):
                prefix = "/orchard/probe/"
                if address.startswith(prefix) and address[len(prefix) :] in SIGNALS and values:
                    with self.lock:
                        self.events[address[len(prefix) :]].append((now, float(values[0])))

    def latest(self, key, default=None):
        with self.lock:
            rows = self.events[key]
            return rows[-1][1] if rows else default

    def since(self, key, start):
        with self.lock:
            return [(t, v) for t, v in self.events[key] if t >= start]

    def send(self, name, value, pad=True):
        addr = ("/orchard/pad/" if pad else "/orchard/") + name
        self.udp.sendto(encode_message(addr, [float(value)]), TARGET)

    def press(self, name, hold=0.065):
        start = time.monotonic()
        self.send(name, 1)
        time.sleep(hold)
        self.send(name, 0)
        # Let Magic sample note-off before the next press on the same control.
        time.sleep(0.075)
        return start

    def wait(self, key, pred, timeout=1.3):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            v = self.latest(key)
            if v is not None and pred(v):
                return v
            time.sleep(0.003)
        raise RuntimeError(f"{key} did not reach the expected value (last {self.latest(key)})")

    def toggle(self, key, button, desired):
        # OSCSender emits changes only. A button round trip establishes its initial
        # state even when a previously constant Global has published no sample.
        value = self.latest(key)
        if value is None:
            self.press(button)
            self.wait(key, lambda v: True)
            value = self.latest(key)
        if (value > 0.5) != desired:
            self.press(button)
        self.wait(key, lambda v: (v > 0.5) == desired)


class Frames:
    def __init__(self):
        sys.path.append(os.getenv("SYPHON_PYTHONPATH", str(Path.home() / ".local/lib/python3.13/site-packages")))
        import syphon
        from syphon.utils.raw import copy_mtl_texture_to_bytes
        from syphon_record import find, pump

        self.copy = copy_mtl_texture_to_bytes
        self.pump = pump
        self.client = syphon.SyphonMetalClient(find("Magic", SERVER))
        self.tiles = []

    def next(self):
        end = time.monotonic() + 1.5
        while not self.client.has_new_frame:
            if time.monotonic() >= end:
                raise RuntimeError("Rehearsal Syphon server stopped publishing")
            self.pump(0.003)
        tex = self.client.new_frame_image
        width, height = tex.width(), tex.height()
        raw = bytes(self.copy(tex))
        frame = Image.frombytes("RGBA", (width, height), raw, "raw", "BGRA", len(raw) // height, -1)
        return frame.convert("RGB").resize((480, 270), Image.Resampling.LANCZOS)

    def series(self, start, seconds, idle):
        """Pick the most changed newly received frame. Keep an owned CPU copy per sample."""
        best, delta, offset = None, -1, None
        while time.monotonic() < start + seconds or best is None:
            self.pump(0.012)
            frame = self.next()
            image = np.asarray(frame.resize((96, 54), Image.Resampling.BOX), dtype=float)
            distance = float(np.abs(image - idle).mean())
            if distance > delta:
                best, delta, offset = frame, distance, time.monotonic() - start
        return best, round(delta, 3), round(offset, 3)

    def sheet(self, out):
        canvas = Image.new("RGB", (1440, 300 * ((len(self.tiles) + 2) // 3)), "#151719")
        draw = ImageDraw.Draw(canvas)
        for i, (label, frame) in enumerate(self.tiles):
            x, y = (i % 3) * 480, (i // 3) * 300
            canvas.paste(frame, (x, y))
            draw.text((x + 9, y + 278), label, fill="white")
        canvas.save(out / "pad-sheet.jpg", quality=94)


def peak(rows):
    return max((v for _, v in rows), default=0.0)


def onsets(rows, threshold=0.11, initial=0.0):
    """One rising edge per trigger, including a retrigger while the envelope is decaying."""
    last = initial
    edges = []
    for t, v in rows:
        if v - last > threshold and (not edges or t - edges[-1] > 0.045):
            edges.append(t)
        last = v
    return edges


def run(m, frames, report):
    checks = report["checks"]

    def check(name, ok, **observed):
        checks[name] = {"passed": bool(ok), **observed}
        print(("PASS" if ok else "FAIL") + "  " + name, flush=True)

    def clear():
        m.press("ClearHits")
        time.sleep(0.09)

    # Establish that the project has the instrument graph before changing rehearsal controls.
    m.wait("InstrumentPhase", lambda v: True, timeout=4)
    for pad in PADS:
        m.send(pad, 0)
    m.toggle("QuantizeHits", "ToggleQuantize", False)
    m.toggle("FreeSpeedMode", "ToggleBeatSync", True)
    m.press("NormalRate")
    for control, value in (("MotionSpeed", 0), ("React", 0), ("Chapter", 2 / 3), ("Opposite", 0)):
        m.send(control, value, pad=False)
    clear()
    time.sleep(1.1)
    baseline = frames.next()
    idle = np.asarray(baseline.resize((96, 54), Image.Resampling.BOX), dtype=float)
    _, idle_step, _ = frames.series(time.monotonic(), 0.24, idle)
    frames.tiles.append(("Rest", baseline))
    check("stationary baseline", idle.std() > 5 and idle_step < 1.2, baseline_rgb_delta=idle_step)

    for button, voice in HITS.items():
        clear()
        down = time.monotonic()
        m.send(button, 1)
        frame, delta, offset = frames.series(down, 0.30, idle)
        m.send(button, 0)
        time.sleep(0.48)
        voice_peak = peak(m.since(voice, down))
        tails = m.latest(voice, 0)
        cross = max(peak(m.since(other, down)) for other in HITS.values() if other != voice)
        check(
            voice,
            voice_peak >= 0.35 and tails < 0.92 * voice_peak and cross < 0.05 and delta > max(0.15, idle_step + 0.10),
            peak=voice_peak,
            tail=tails,
            other_voice_max=cross,
            rgb_delta=delta,
            frame_after_press_sec=offset,
        )
        frames.tiles.append((voice, frame))

    clear()
    down = time.monotonic()
    for pad in ("HitBlast", "HitOrbit"):
        m.send(pad, 1)
    time.sleep(0.09)
    for pad in ("HitBlast", "HitOrbit"):
        m.send(pad, 0)
    pair = {v: onsets(m.since(v, down)) for v in ("Blast", "OrbitHit")}
    spread = abs(pair["Blast"][0] - pair["OrbitHit"][0]) if all(pair.values()) else None
    check("simultaneous buttons", spread is not None and spread < 0.12, arrival_skew_sec=spread)
    clear()
    residues = {v: m.latest(v) for v in HITS.values()}
    check("clear", all(v is not None and v < 0.03 for v in residues.values()), envelopes=residues)

    # Leave the cold 120 BPM preset, then tap back to it. Both targets must have
    # emitted a measured change even though Magic only publishes changes.
    for bpm in (150, 120):
        period = 60 / bpm
        origin = time.monotonic()
        for beat in range(5):
            time.sleep(max(0, origin + beat * period - time.monotonic()))
            m.press("TapTempo", hold=0.045)
        time.sleep(0.07)
        measured = m.latest("BeatSeconds")
        check(f"tap {bpm}", measured is not None and abs(measured - period) < 0.037, beat_seconds=measured)

    m.toggle("FreeSpeedMode", "ToggleBeatSync", False)
    m.send("MotionSpeed", 0.50, pad=False)
    slopes = {}
    for pad, factor in (("HalfRate", 0.5), ("NormalRate", 1), ("DoubleRate", 2)):
        m.press(pad)
        time.sleep(0.12)
        start = time.monotonic()
        time.sleep(0.46)
        clock = m.since("TravelClock", start)
        slope = (clock[-1][1] - clock[0][1]) / (clock[-1][0] - clock[0][0]) if len(clock) > 1 else 0
        slopes[pad] = slope
        observed = m.latest("RateFactor")
        check(
            pad,
            slope > 0 and observed is not None and abs(observed - factor) < 0.03,
            rate=observed,
            travel_per_sec=round(slope, 4),
        )
    check(
        "travel scales with rate",
        1.52 < slopes["NormalRate"] / max(0.001, slopes["HalfRate"]) < 2.55
        and 1.52 < slopes["DoubleRate"] / max(0.001, slopes["NormalRate"]) < 2.55,
    )
    m.press("NormalRate")
    m.send("HoldFreeze", 1)
    time.sleep(0.12)
    held = m.latest("TravelClock")
    time.sleep(0.36)
    drift = abs(m.latest("TravelClock") - held) if held is not None else None
    m.send("HoldFreeze", 0)
    time.sleep(0.36)
    resume = m.latest("TravelClock") - held if held is not None else None
    check(
        "hold and release freeze",
        drift is not None and drift < 0.02 and resume > 0.06,
        held_drift=drift,
        travel_after_release=resume,
    )

    clear()
    m.toggle("QuantizeHits", "ToggleQuantize", True)
    period = m.latest("BeatSeconds", 0.5)
    m.wait("InstrumentPhase", lambda phase: 0.18 < phase < 0.28)
    phase = m.latest("InstrumentPhase")
    down = m.press("HitIris")
    # A finger tap ends long before the next whole beat; the queue must retain it.
    time.sleep(1.25 * period)
    jumps = onsets(m.since("IrisHit", down))
    lag = jumps[0] - down if jumps else None
    phase_trace = m.since("InstrumentPhase", down)
    fired_at = min(phase_trace, key=lambda row: abs(row[0] - jumps[0]))[1] if jumps and phase_trace else None
    check(
        "quantized tap survives release",
        lag is not None
        and 0.44 * period < lag < 1.10 * period
        and fired_at is not None
        and min(fired_at, 1 - fired_at) < 0.18,
        phase_at_press=phase,
        phase_at_hit=fired_at,
        seconds_to_hit=lag,
        beat_seconds=period,
    )
    clear()
    m.wait("InstrumentPhase", lambda v: 0.13 < v < 0.23)
    down = m.press("HitEcho", 0.035)
    m.press("ClearHits", 0.035)
    time.sleep(1.15 * period)
    leak = peak(m.since("Echo", down))
    check("clear cancels queued hit", leak < 0.06, echo_peak=leak)
    m.toggle("QuantizeHits", "ToggleQuantize", False)

    clear()
    m.press("HitShards")
    time.sleep(0.18)
    initial = m.latest("Shards", 0.0)
    down = time.monotonic()
    m.send("HoldRoll", 1)
    time.sleep(2.7 * period)
    m.send("HoldRoll", 0)
    release = time.monotonic()
    residual = m.latest("Shards", 0.0)
    time.sleep(0.62 * period)
    edges = [t for t in onsets(m.since("Shards", down), initial=initial) if t <= release + 0.035]
    spacings = np.diff(edges)
    actual = float(np.median(spacings)) if len(spacings) else None
    later = onsets(m.since("Shards", release + 0.07), initial=residual)
    check(
        "last-voice half-beat roll",
        len(edges) >= 4 and actual is not None and abs(actual - 0.5 * period) < 0.055 and not later,
        edges=len(edges),
        repeat_interval=actual,
        beat_seconds=period,
        post_release_events=len(later),
    )

    clear()
    m.toggle("FreeSpeedMode", "ToggleBeatSync", True)
    m.send("MotionSpeed", 0, pad=False)
    time.sleep(0.16)
    before = frames.next()
    compound_idle = np.asarray(before.resize((96, 54), Image.Resampling.BOX), dtype=float)
    down = time.monotonic()
    m.send("HitSupernova", 1)
    frame, delta, _ = frames.series(down, 1.25 * period, compound_idle)
    m.send("HitSupernova", 0)
    events = {v: onsets(m.since(v, down), 0.06) for v in ("Blast", "Shards", "Flare", "Echo")}
    beats = {v: round((xs[0] - down) / period, 3) if xs else None for v, xs in events.items()}
    expected = {"Blast": 0.0, "Shards": 0.30, "Flare": 0.65, "Echo": 1.0}
    ordered = all(v is not None for v in beats.values()) and list(beats.values()) == sorted(beats.values())
    check(
        "Supernova stagger",
        ordered and all(abs(beats[v] - x) < 0.24 for v, x in expected.items()) and delta > 0.18,
        onset_beats=beats,
        rgb_delta=delta,
    )
    frames.tiles.append(("Supernova", frame))


def physical_supernova(m, frames, report, wait_seconds):
    """Read the hardware-bound note and its resulting envelopes without sending any OSC."""
    m.wait("InstrumentPhase", lambda value: True, timeout=4)
    frames.tiles.append(("Before physical press", frames.next()))
    print("Listening for physical Mute 7", flush=True)
    m.wait("HitSupernova", lambda value: value > 0, timeout=wait_seconds)
    press = next(t for t, v in m.since("HitSupernova", 0) if v > 0)
    for label, seconds in (("Shock front", 0.14), ("Fracture", 0.32), ("Echo", 0.68)):
        remaining = press + seconds - time.monotonic()
        if remaining > 0:
            frames.pump(remaining)
        frames.tiles.append((label, frames.next()))
    voices = ("Blast", "Shards", "Flare", "Echo")
    offsets = {}
    for voice in voices:
        edge = next((t for t, v in m.since(voice, press - 0.03) if v > 0.12), None)
        offsets[voice] = round(edge - press, 3) if edge is not None else None
    ordered = all(t is not None for t in offsets.values()) and list(offsets.values()) == sorted(offsets.values())
    report["checks"]["Physical Mute 7"] = {"passed": ordered, "onset_seconds_from_note": offsets}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--physical-supernova", type=float, metavar="WAIT_SECONDS",
                        help="passively wait for Mute 7 on an open --probe --midimix rehearsal")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("pad-%Y%m%d-%H%M%S-"), dir=args.out))
    print(f"Writing to {out}", flush=True)
    report = {"syphon_server": SERVER, "checks": {}}
    frames = None
    try:
        frames = Frames()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.bind(("127.0.0.1", 19347))
            udp.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)
            udp.settimeout(0.10)
            meters = Meters(udp)
            meters.thread.start()
            try:
                if args.physical_supernova is None:
                    run(meters, frames, report)
                else:
                    physical_supernova(meters, frames, report, args.physical_supernova)
            except Exception as exc:
                report["error"] = str(exc)
                print(f"Probe stopped: {exc}", file=sys.stderr)
            finally:
                try:
                    if args.physical_supernova is None and meters.latest("InstrumentPhase") is not None:
                        for pad in PADS:
                            meters.send(pad, 0)
                        meters.press("ClearHits")
                        meters.press("NormalRate")
                        meters.toggle("QuantizeHits", "ToggleQuantize", False)
                        meters.toggle("FreeSpeedMode", "ToggleBeatSync", False)
                        for control, value in (
                            ("MotionSpeed", 0.50),
                            ("React", 0.85),
                            ("Chapter", 0),
                            ("Opposite", 0),
                        ):
                            meters.send(control, value, pad=False)
                finally:
                    meters.closed.set()
                    meters.thread.join(timeout=1)
    except (Exception, SystemExit) as exc:
        report["error"] = str(exc)
        print(f"Probe stopped: {exc}", file=sys.stderr)
    finally:
        if frames is not None:
            frames.client.stop()
            if frames.tiles:
                frames.sheet(out)
        report["passed"] = (
            bool(report["checks"]) and "error" not in report and all(v["passed"] for v in report["checks"].values())
        )
        (out / "pad-check.json").write_text(json.dumps(report, indent=2) + "\n")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
