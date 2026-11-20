"""Capture each source, hybrid and archive face from Magic at one held musical clock.

Load the IV rehearsal project first. Judge route identity against an independent
native GL render of each declared generator with the same held controls.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import time

import numpy as np
from PIL import Image

from orchard_space_rehearsal import BANKS, EDITION4, Rehearsal, send
from orchard_space_review import SPACE_SCENES, EDITION2, distance
from orchard_art_review import OffscreenRenderer, measure
from orchard_revision_review import sheet


def small(picture):
    return np.asarray(Image.fromarray(picture).resize((48, 27), Image.Resampling.BOX), dtype=np.uint8)


def archive_sources():
    manifest = {}
    for path in sorted((EDITION4/"archive").glob("*-sources.json")):
        for stem, record in json.loads(path.read_text()).items():
            if stem in manifest:
                raise ValueError(f"Duplicate archive source assignment for {stem}")
            manifest[stem] = record
    return manifest


def audit_sources(directory):
    sources = archive_sources()
    expected = {path.stem for path in SPACE_SCENES.values()}
    if set(sources) != expected or len({s["path"] for s in sources.values()}) != len(expected):
        raise ValueError("Each performance scene needs one distinct original source file")
    for stem, entry in sources.items():
        path = directory / entry["path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"{stem}: original source has changed since the archive port was made")
        if not all(entry.get(k) for k in ("credit", "title", "adaptation", "notice")):
            raise ValueError(f"{stem}: incomplete source credit")
    print(f"{len(expected)} distinct archive files match the credited SHA-256 fingerprints.")


def grab(client, desk):
    from syphon_record import pump
    from syphon.utils.raw import copy_mtl_texture_to_bytes
    end = time.monotonic() + 4
    while time.monotonic() < end:
        pump(.012)
        desk.poll()
        if client.has_new_frame:
            texture = client.new_frame_image
            return np.frombuffer(copy_mtl_texture_to_bytes(texture), np.uint8).reshape(
                texture.height(), -1, 4)[::-1, :texture.width(), 2::-1].copy()
    raise RuntimeError("The live Syphon server stopped producing frames")


def capture(out, only=None):
    sys.path.append(os.environ.get("SYPHON_PYTHONPATH", str(Path.home()/".local/lib/python3.13/site-packages")))
    import syphon
    from syphon_record import find

    sources = archive_sources()
    if set(sources) != {p.stem for p in SPACE_SCENES.values()}:
        raise ValueError("An archive source credit is missing")
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    problems = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp, OffscreenRenderer(accelerated=True) as gpu:
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)
        udp.bind(("127.0.0.1", 19347))
        udp.setblocking(False)
        desk = Rehearsal(udp)
        client = syphon.SyphonMetalClient(find("Magic", "Night Orchard Rehearsal"))
        try:
            # Learning the state also makes rerunning after a partial tour deterministic.
            send(udp, Chapter=1/3, React=0, Structure=.5, MotionSpeed=.4, Opposite=.22, ArchiveMix=0)
            for attempt in range(25):
                send(udp, Chapter=(1+attempt%2)/3)
                desk.hold(.8)
                if "RouteTarget" in desk.last and "TravelClock" in desk.last:
                    break
            if "RouteTarget" not in desk.last:
                raise RuntimeError("The Edition IV probe did not supply route telemetry.")
            for _ in range(int(desk.last["RouteTarget"])//4):
                desk.press("BankLeft")
            send(udp, MotionSpeed=0)
            desk.hold(.6)
            clock = desk.last["TravelClock"]
            pins = dict(motionClock=clock, TIME=clock, opposite=.22, detail=.55, structure=.5, shape=.5,
                        bass=0, kick=0, snare=0, hats=0, energy=0, width=0)
            for bank_id, (bank, names) in enumerate(BANKS[:-1]):
                rows = []
                if bank_id:
                    desk.press("BankRight")
                if only and bank != only:
                    continue
                for slot, name in enumerate(names):
                    path = SPACE_SCENES[name]
                    library = EDITION4/"archive"/(path.stem+"Archive.fs")
                    send(udp, Chapter=slot/3)
                    desk.wait_route(bank_id*4+slot)
                    row, frames = [], []
                    for value, label in ((0, name), (.51, "51% archive"), (1, sources[path.stem]["title"])):
                        send(udp, ArchiveMix=value)
                        desk.hold(.76)
                        grab(client, desk)
                        picture = grab(client, desk)
                        display = np.asarray(Image.fromarray(picture).resize((480,270), Image.Resampling.LANCZOS))
                        row.append((display, label))
                        frames.append(small(picture))
                    rows.append(row)
                    native = []
                    for file in (path, library):
                        img = gpu.render(file, [pins], size=(960,540), finish=EDITION2/"shaders/OrchardStage.fs")[0]
                        native.append(small(img))
                    a, blend, b = frames
                    def identity(shot):
                        return [distance(shot, reference) for reference in native]
                    result = {"route": int(desk.last["RouteIndex"]), "clock": clock, "archive": sources[path.stem]["title"],
                              "original_distance_to_native_A_B": identity(a), "archive_distance_to_native_A_B": identity(b),
                              "A_to_hybrid":distance(a,blend), "hybrid_to_archive":distance(blend,b),
                              "original_to_archive":distance(a,b), "archive_pixels": measure(b)}
                    results[name] = result
                    a0,a1 = identity(a)
                    b0,b1 = identity(b)
                    if (a0 >= a1 or b1 >= b0 or max(a0,b1)>6 or
                            min(distance(a,blend),distance(blend,b)) < 1.0):
                        problems.append(name)
                sheet(out/("Archive "+bank+".jpg"), rows)
                print(bank, {n: [results[n]["original_distance_to_native_A_B"],
                                 results[n]["archive_distance_to_native_A_B"]] for n in names}, flush=True)
        finally:
            send(udp, ArchiveMix=0, React=1, MotionSpeed=.5, Chapter=0, Opposite=0, Structure=.5)
            client.stop()
    report_path = out/"Archive proof.json"
    if only and report_path.exists():
        previous = json.loads(report_path.read_text())
        problems.extend(name for name in previous["flags"] if name not in results)
        results = {**previous["scenes"], **results}
    report_path.write_text(json.dumps({"scenes":results,"flags":problems},indent=2)+"\n")
    # Two complete audience-scale comparisons small enough to view in chat.
    selected = (("Space Opera", 1), ("Alien Biology", 2))
    if all((out / ("Archive "+bank+".jpg")).exists() for bank, _ in selected):
        highlights = Image.new("RGB", (1440, 606))
        for row, (bank, slot) in enumerate(selected):
            with Image.open(out / ("Archive "+bank+".jpg")) as page:
                highlights.paste(page.crop((0, slot*303, 1440, (slot+1)*303)), (0, row*303))
        highlights.save(out / "Archive highlights.jpg", quality=94)
    if problems:
        raise RuntimeError("Endpoint identity or hybrid contrast needs inspection: "+", ".join(problems))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=EDITION4/"review")
    p.add_argument("--bank", choices=[bank for bank, _ in BANKS[:-1]], help="recapture one bank after an edit")
    p.add_argument("--check-sources", type=Path, help="verify the original files in a synesthesia-visuals checkout")
    args=p.parse_args()
    if args.check_sources:
        audit_sources(args.check_sources)
    else:
        capture(args.out, args.bank)
