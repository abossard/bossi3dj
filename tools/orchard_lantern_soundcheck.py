"""Record a four-camera Edition VII rehearsal from Magic's actual Syphon publisher.

    .venv/bin/python tools/orchard_lantern_soundcheck.py --prepare-only
    .venv/bin/python tools/orchard_lantern_soundcheck.py
    .venv/bin/python tools/orchard_lantern_soundcheck.py --bank-tour
    .venv/bin/python tools/orchard_lantern_soundcheck.py --finish-tour PATH_TO_CAPTURE

The source is the shipping MIDImix Audio Bridge project. Its render graph, shader
paths, analysis and instrument expressions stay intact. Each take gets private
loopback endpoints, a distinct publisher and a new local-only output directory.
An existing Magic process prevents launch unless the caller identifies this
tool's own currently published take. The tool never quits Magic.
"""

import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

from orchard_echo_comparison import FF, launch
from orchard_instrument_rehearsal import open_publisher
from orchard_instrument_atlas import production_render_hash
from orchard_space_rehearsal import CINEMA_TRACKS, FPS, RATE, cue_visibility, score_pcm
from showcase_rehearsal import MUSIC, ROOT, audit_music, encode_message, sync_stereo, telemetry
from isf_studio import imported_images, source_metadata
import magicproj as mp
import night_orchard as show
import orchard_lantern

EDITION = orchard_lantern.EDITION
PRODUCTION = EDITION / "Night Orchard VII MIDImix Audio Bridge.magic"
LOCAL = EDITION.parent / "review/local/edition7"
VIEWS = ("Authored view", "Overhead", "Isometric", "Low perspective")
SCORE = ("Goliath", *CINEMA_TRACKS[0][1:])
HOLD = 6
DURATION = HOLD * len(VIEWS)
AUDIO = ("Vol", "BassDrive", "KickDrive", "HatDrive", "EnergyDrive")
METERS = (*AUDIO, "RouteTarget", "TravelClock", "HitBlast", "FireBlast", "LanternFireAge",
          "LanternBurst", "LanternProjection", "RouteIndex", "BankIndex", "EncounterMix", "Crossfade", "DeckA", "DeckB",
          "LanternUseOriginal")
GESTURES = {"LanternView": "LanternView", "HitBlast": "pad/HitBlast", "CCChapter": "Chapter",
            "BankLeft": "pad/BankLeft", "BankRight": "pad/BankRight", "EncounterFader": "EncounterFader",
            "LanternOriginal": "LanternOriginal"}


def put_json(path, values):
    path.write_text(json.dumps(values, indent=2) + "\n", encoding="utf-8")


def guard_processes(owned=False):
    # pgrep can return 1 in restricted sessions even when the OS refused access.
    # Reading pid 1 separately distinguishes that from a genuinely empty result.
    census = subprocess.run(["ps", "-p", "1", "-o", "comm="], capture_output=True, text=True)
    if census.returncode or not census.stdout.strip():
        raise RuntimeError("Cannot inspect the system process list. No publisher was opened.")
    status = json.loads(subprocess.check_output(["make", "-s", "status"], cwd=ROOT, text=True))
    if owned and len(status["magic_pids"]) > 1:
        raise RuntimeError("Multiple Magic processes prevent identifying the private rehearsal")
    apps = ("blender_pids", "godot_pids") if owned else ("magic_pids", "blender_pids", "godot_pids")
    busy = {k: status[k] for k in apps if status[k]}
    if busy:
        raise RuntimeError(f"Existing visual application: {busy}. No publisher was opened.")
    return status


def bound_udp(port=0):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1048576)
        sock.bind(("127.0.0.1", port))
        sock.setblocking(False)
        return sock
    except BaseException:
        sock.close()
        raise


def snapshot_shader(source, directory):
    # New module names make a running Magic process compile newly authored bytes
    # instead of resolving an already warm module of the same name.
    folder = directory / source.parent.name
    folder.mkdir(parents=True, exist_ok=True)
    _, _, header = source_metadata(source)
    images = imported_images(source, header)
    digest = hashlib.sha256(source.read_bytes())
    for name, image in sorted(images.items()):
        digest.update(name.encode())
        digest.update(image.read_bytes())
    token = digest.hexdigest()[:12]
    dest = folder / f"{source.stem}_{token}.fs"
    shutil.copyfile(source, dest)
    for image in images.values():
        local = folder/image.relative_to(source.parent)
        local.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(image, local)
    return dest


def make_probe(project, dest, server, ingress, egress, fresh=False):
    root = mp.read(project)
    if mp.scenes(root)[0].get("name") != "Night Orchard VII":
        raise ValueError("Expected Edition VII master scene")
    art, copies = set(), {}
    for node in root.findall(".//Node[@isfFilename]"):
        path = (project.parent / node.get("isfFilename")).resolve(strict=True)
        art.add(path.stem)
        if fresh and path.parent == EDITION/"shaders":
            if path not in copies:
                copies[path] = snapshot_shader(path, dest.parent/"modules")
            path = copies[path]
            node.set("pluginName", path.stem)
        node.set("isfFilename", str(path))
    required = set(orchard_lantern.RENDERERS) | {"LanternMiniature"}
    required.update(orchard_lantern.world_shader(title).stem for title in orchard_lantern.WORLD_INDEX)
    if not required <= art:
        raise ValueError(f"Missing Edition VII shaders: {sorted(required-art)}")
    if not any("/orchard/input/L0" == iv.get("featureString") for iv in mp.global_ivs(root)):
        raise ValueError("Expected the stereo-bridge edition")
    root = mp.set_syphon(mp.set_osc_in(root, ingress), name=server)
    for name, path in GESTURES.items():
        mp.set_source(root, mp.find_global(root, name), "osc:/orchard/" + path)

    # An OSCSender has no image. Connecting it as another master output keeps its
    # value running without inserting any pass between the image and the publisher.
    master = mp.scenes(root)[0]
    tab = root.find("./Tabs/Tab")
    builder = mp.Builder()
    builder._id = mp.next_id(root)
    view = builder.scene("Soundcheck meters")
    pending = []
    for idx, meter in enumerate(METERS):
        spec = view.node("OSCSender", {"IP Addr.": "127.0.0.1", "Port": str(egress),
                         "Message": "/orchard/probe/" + meter, "Value": ("global:" + meter,)})
        master.find("Nodes").append(spec.element(root, pending))
        ET.SubElement(master.find("./Root/Node/Children"), "Child", id=str(spec.id))
        ET.SubElement(tab, "Node", x="15", y=str(900+idx*120), id=str(spec.id), expanded="0")
    for iv, source, mods in pending:
        mp.set_source(root, iv, source)
        mp.set_modifiers(iv, mods)
    issues = mp.check(root, dest.parent)
    if issues:
        raise ValueError(str(issues))
    mp.write(dest, root)


class Meters:
    def __init__(self, udp, port):
        self.udp, self.target = udp, ("127.0.0.1", port)
        self.last, self.rows = {}, []

    def send(self, path, value):
        self.udp.sendto(encode_message("/orchard/" + path, [float(value)]), self.target)

    def poll(self):
        batch = defaultdict(list)
        telemetry(self.udp, batch)
        now = time.monotonic()
        for name in METERS:
            values = batch.get("/orchard/probe/" + name, ())
            if values:
                self.last[name] = values[-1]
                self.rows.extend((now, name, value) for value in values)

    def wait_for(self, want, timeout=20):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.poll()
            if all(abs(self.last.get(key, -100)-value) < .01 for key, value in want.items()):
                return
            time.sleep(.015)
        raise RuntimeError(f"Magic did not acknowledge {want}. Last meters: {self.last}")


def record(folder, temp, server, pcm, meters):
    binary = temp / "player"
    flags = subprocess.check_output(["pkg-config", "--cflags", "--libs", "portaudio-2.0"], text=True).split()
    subprocess.run(["cc", "-std=c11", str(ROOT/"tools/orchard_music_player.c"), *flags, "-o", str(binary)], check=True)
    env = dict(os.environ, PYTHONPATH=os.environ.get("SYPHON_PYTHONPATH", str(Path.home()/".local/lib/python3.13/site-packages")))
    video, ready, start_file = folder/"Syphon.mp4", temp/"ready", temp/"start"
    events = [(0.55, "pad/HitBlast", 1.), (1.03, "pad/HitBlast", 0.)]
    events += [(i*HOLD, "LanternView", (i+.20)/4.) for i in range(1, len(VIEWS))]
    sent = []
    with ExitStack() as stack:
        bridge = launch(stack, [sys.executable, str(ROOT/"tools/orchard_audio_input.py"), "--port", str(meters.target[1])])
        recorder = launch(stack, [sys.executable, str(ROOT/"tools/syphon_record.py"), "--app", "Magic", "--server", server,
                         "--ready", str(ready), "--flag", str(start_file), "--seconds", str(DURATION), "--fps", str(FPS),
                         "--size", "960x540", "--hardware-h264", "--hardware-bitrate", "5M", "--vflip",
                         "--wall-clock", "--out", str(video)], env=env, stdout=subprocess.PIPE, text=True)
        end = time.monotonic()+35
        while not ready.is_file():
            if bridge.poll() is not None or recorder.poll() is not None or time.monotonic()>end:
                raise RuntimeError("BlackHole bridge or Syphon recorder failed to arm")
            meters.poll()
            time.sleep(.02)
        # Force changes before settling at zero, because Magic reports changes.
        meters.send("Chapter", 1/3)
        meters.send("LanternView", .32)
        meters.wait_for({"RouteTarget": 1, "LanternProjection": 1})
        meters.send("Chapter", 0)
        meters.send("LanternView", .04)
        meters.wait_for({"RouteTarget": 0, "LanternProjection": 0})
        time.sleep(.5)
        meters.send("pad/HitBlast", 0)
        player = launch(stack, [str(binary), str(pcm)], stdout=subprocess.PIPE, text=True)
        if not select.select([player.stdout], [], [], 12)[0]:
            raise RuntimeError("BlackHole did not return a DAC timestamp")
        dac = float(player.stdout.readline().strip())
        meters.rows.clear()
        meters.rows.extend((dac, k, v) for k, v in meters.last.items())
        start_file.touch()
        while recorder.poll() is None:
            now = time.monotonic()
            while events and now-dac >= events[0][0]:
                _, path, value = events.pop(0)
                meters.send(path, value)
                sent.append((now, path, value))
            meters.poll()
            if bridge.poll() is not None or now-dac>DURATION+22:
                raise RuntimeError("Bridge or recorder stopped responding")
            time.sleep(.006)
        meters.poll()
        stdout, _ = recorder.communicate()
        if recorder.returncode or player.wait(timeout=8):
            raise RuntimeError("Syphon recording or BlackHole playback failed")
        capture = json.loads(stdout)
    start = capture["start_monotonic"]
    listen = folder / "Lantern soundcheck - Goliath.mp4"
    stereo = sync_stereo(pcm.read_bytes(), start, dac, DURATION)
    subprocess.run(FF + ["-i", str(video), "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "pipe:0",
                   "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                   "-movflags", "+faststart", str(listen)], input=stereo, check=True)
    rows = [(round(t-start, 4), key, round(value, 6)) for t, key, value in meters.rows]
    put_json(folder/"telemetry.json", rows)
    return capture, rows, [(round(t-start, 4), path, value) for t, path, value in sent], listen


def verify_capture(folder, movie, capture, rows, events, library):
    camera_pixels = cue_visibility(movie, HOLD, VIEWS)
    music = audit_music(movie, library, DURATION, (SCORE,))[SCORE[0]]
    # Compare held camera samples after settling, and preserve the pixels for human review.
    sheet = Image.new("RGB", (960, 584), "#111317")
    draw = ImageDraw.Draw(sheet)
    images, checks = [], {}
    for idx, name in enumerate(VIEWS):
        moment = idx*HOLD + 3
        buf = subprocess.check_output(FF + ["-ss", str(moment), "-i", str(movie), "-frames:v", "1",
                                      "-vf", "scale=480:270:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
        img = Image.frombytes("RGB", (480, 270), buf)
        x, y = (idx%2)*480, (idx//2)*292
        sheet.paste(img, (x,y))
        draw.text((x+7, y+273), f"{idx}  {name}  /  {moment}s", fill="#eee8db")
        images.append(np.asarray(img).astype(np.int16))
        metric = camera_pixels[name]
        checks[name + " visible and moving"] = metric["black_frames"]==0 and metric["longest_static_sec"]<2.0
        seen = [v for t,k,v in rows if k=="LanternProjection" and t<=moment]
        checks[name + " measured projection"] = bool(seen) and abs(seen[-1]-idx)<.01
    sheet.save(folder/"Four cameras.jpg", quality=93)
    differences = [round(float(np.abs(images[a]-images[b]).mean()), 3)
                   for a in range(4) for b in range(a+1,4)]
    checks["distinct camera pixels"] = min(differences)>3.
    checks["expected frame count"] = capture["frames"]==DURATION*FPS
    checks["source music sample correlation"] = min(r["correlation"] for r in music)>.85
    for key, test in (("HitBlast", lambda v:v>.9), ("FireBlast", lambda v:v>.9),
                      ("LanternFireAge", lambda v:v<.25), ("LanternBurst", lambda v:v>.3)):
        checks["initial "+key] = any(test(v) for t,k,v in rows if .1<t<2.5 and k==key)
    audio = {}
    for name in AUDIO:
        values = [v for t,k,v in rows if 0<t<DURATION and k==name]
        audio[name] = {"messages": len(values), "minimum": min(values, default=0), "maximum": max(values, default=0)}
        checks[name+" varied on music"] = len(set(values))>=8 and max(values,default=0)-min(values,default=0)>.025
    return dict(passed=all(checks.values()), checks=checks, cameras=camera_pixels, pair_rgb_mae=differences,
                music=music, audio_meters=audio, gestures=events, acquisition=capture)


def bank_tour(folder, server, desk):
    """Read new textures from one persistent Metal client after settled deck readbacks."""
    sys.path.append(os.environ.get("SYPHON_PYTHONPATH", str(Path.home()/".local/lib/python3.13/site-packages")))
    import objc
    import syphon
    from syphon.utils.raw import copy_mtl_texture_to_bytes
    from syphon_record import find, pump

    client = syphon.SyphonMetalClient(find("Magic", server))
    images = folder/"route frames"
    images.mkdir()
    shots, records = [], []

    def pause(seconds):
        end = time.monotonic()+seconds
        while time.monotonic()<end:
            desk.poll()
            pump(.015)

    def bank_button(direction, index):
        name = "pad/Bank"+direction
        desk.send(name, 0)
        pause(.1)
        desk.send(name, 1)
        try:
            desk.wait_for({"BankIndex": index})
        finally:
            desk.send(name, 0)
        pause(.16)

    def grab(bank, slot, name, encounter):
        desk.send("Chapter", slot/3)
        desk.send("EncounterFader", encounter)
        route = 4*bank+slot
        desk.wait_for({"BankIndex": bank, "RouteTarget": route, "RouteIndex": route,
                       "LanternProjection": 0, "EncounterMix": encounter})
        deadline = time.monotonic()+12
        while True:
            desk.poll()
            mix = desk.last.get("Crossfade",.5)
            live_deck = "DeckA" if mix<.001 else "DeckB" if mix>.999 else None
            if live_deck and desk.last.get(live_deck)==route:
                break
            if time.monotonic()>deadline:
                raise RuntimeError(f"No fully selected deck carrying {name}: {desk.last}")
            pump(.015)
        # Discard the previous texture and any notification it already produced.
        pause(.22)
        deadline = time.monotonic()+8
        count = 0
        while count<3:
            if time.monotonic()>deadline:
                raise RuntimeError(f"No fresh Magic textures after settling {name}")
            pump(.015)
            if not client.has_new_frame:
                continue
            with objc.autorelease_pool():
                texture = client.new_frame_image
                count += 1
                if count==3:
                    size = (texture.width(), texture.height())
                    raw = copy_mtl_texture_to_bytes(texture)
                    image = Image.frombytes("RGBA", size, raw, "raw", "BGRA", len(raw)//size[1], -1).convert("RGB")
        tile = image.resize((480,270), Image.Resampling.BOX)
        number = len(shots)+1
        tile.save(images/f"{number:02d} {name}.png")
        small = np.asarray(tile.resize((80,45), Image.Resampling.BOX), dtype=np.int16)
        differences = [float(np.abs(small-other).mean()) for other in shots]
        row = {"bank": bank+1, "slot": slot+1, "subject": name, "route": desk.last["RouteIndex"],
               "live_deck":live_deck, "crossfade":mix,
               "encounter": desk.last["EncounterMix"], "camera": desk.last["LanternProjection"],
               "original_switch":desk.last["LanternUseOriginal"],
               "selected_art":"Edition VI LanternRun" if name in show.retro.BANK[1] else orchard_lantern.ROUTES[name][0].stem,
               "mean": round(float(small.mean()),2), "std": round(float(small.std()),2),
               "nearest_other_rgb_mae": round(min(differences),3) if differences else None}
        row["passed"] = row["mean"]>2.5 and row["std"]>6 and (not differences or min(differences)>1.1)
        records.append(row)
        shots.append(small)
        put_json(folder/"bank audit.json", records)

    try:
        desk.send("LanternView", .32)
        desk.wait_for({"LanternProjection":1})
        desk.send("LanternView", .04)
        # Force changed readbacks even when default bank/encounter is zero.
        desk.send("LanternOriginal",1)
        pause(.20)
        desk.send("LanternOriginal",.10)
        pause(.20)
        desk.send("LanternOriginal",1)
        desk.wait_for({"LanternUseOriginal":1})
        # Bank-right wraps; its first changed readback identifies a resumed tour's
        # bank even if the previous process stopped in the middle of the deck.
        desk.send("pad/BankRight",0)
        pause(.14)
        desk.last.pop("BankIndex",None)
        desk.send("pad/BankRight",1)
        until=time.monotonic()+9
        while "BankIndex" not in desk.last and time.monotonic()<until:
            pause(.02)
        desk.send("pad/BankRight",0)
        pause(.16)
        if "BankIndex" not in desk.last:
            raise RuntimeError("No bank-index readback on a fresh BankRight edge")
        current=round(desk.last["BankIndex"])
        while current>0:
            current-=1
            bank_button("Left",current)
        # Both output decks must change at least once: an unchanged initial 0
        # is valid in Magic, but its OSCSender may never have transmitted it.
        for slot in (1,2,0):
            desk.send("Chapter",slot/3)
            desk.wait_for({"RouteIndex":slot, "RouteTarget":slot})
            pause(.12)
        desk.send("EncounterFader",1)
        desk.wait_for({"EncounterMix":1})
        for bank, (name, subjects) in enumerate(show.banks_for_edition(7)):
            if bank:
                bank_button("Right",bank)
            print(f"Sampling {name}",flush=True)
            for slot, title in enumerate(subjects):
                grab(bank,slot,title,0)
                if bank==0 and slot==0:
                    grab(0,0,"Bathyal Engine",1)
    finally:
        client.stop()
    for idx, group in enumerate((records[:17],records[17:])):
        board = Image.new("RGB",(1920,294*((len(group)+3)//4)),"#111317")
        draw = ImageDraw.Draw(board)
        for n, row in enumerate(group):
            x, y = n%4*480,n//4*294
            index = 1+records.index(row)
            with Image.open(images/f"{index:02d} {row['subject']}.png") as tile:
                board.paste(tile,(x,y))
            draw.text((x+6,y+274),f"{row['bank']}.{row['slot']}   {row['subject']}",fill="#eee8db")
        board.save(folder/f"Live subjects {idx+1}.jpg",quality=94)
    return {"captured": len(records), "passed": len(records)==33 and all(row["passed"] for row in records),
            "audit":"bank audit.json"}


def opened_take(path, project, *, current=True, connect=True):
    path = path.resolve()
    if path.parent != LOCAL.resolve() or not path.name.startswith("soundcheck-"):
        raise ValueError("Resume requires a local soundcheck take directory")
    original = json.loads((path/"validation.json").read_text())
    server = original["server"]
    if not original.get("publisher") or server != "Lantern rehearsal "+path.name.removeprefix("soundcheck-"):
        raise ValueError("This take has no verified Magic publisher")
    probe = path/"Lantern Soundcheck.magic"
    if hashlib.sha256(probe.read_bytes()).hexdigest() != original["probe_sha256"]:
        raise ValueError("The rehearsal project changed after publication")
    if current and production_render_hash(project) != original["render_sha256"]:
        raise ValueError("The on-disk artwork has changed since this publisher opened")
    # Check the unique published server before sending a single OSC gesture.
    if connect:
        subprocess.run(["python3", str(Path(mp.__file__)), "grab", "--app", "Magic", "--server", server,
                        "--timeout", "8"], stdout=subprocess.DEVNULL, check=True)
    return original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare-only", action="store_true", help="validate production, score and isolated probe without opening Magic")
    mode.add_argument("--resume", type=Path, metavar="TAKE", help="retry a verified, still-publishing take without opening a document")
    mode.add_argument("--bank-tour", nargs="?", const=Path("new"), type=Path, metavar="PREVIOUS_TAKE",
                      help="record the music and 33 settled subjects; supply our previous take if Magic is open")
    mode.add_argument("--finish-tour", type=Path, metavar="TAKE",help="finish the private bank tour using an existing verified music take")
    parser.add_argument("--project", type=Path, default=PRODUCTION)
    parser.add_argument("--music", type=Path, default=MUSIC)
    args = parser.parse_args()
    if not args.project.is_file():
        parser.exit(2, f"Shipping Edition VII bridge project is not on disk: {args.project}\n")
    LOCAL.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="soundcheck-", dir=LOCAL))
    report = {"status": "preparing", "source_project": str(args.project.resolve()), "score": list(SCORE),
              "duration": DURATION, "camera_order": VIEWS}
    print(folder, flush=True)
    try:
        if args.finish_tour:
            before = guard_processes(owned=True)
            previous = opened_take(args.finish_tour,args.project,connect=bool(before["magic_pids"]))
            if not previous.get("passed") or not (args.finish_tour/previous.get("clip","missing")).is_file():
                raise ValueError("Finishing the bank tour requires a verified music film")
            desk_port = previous["input_port"]
            with bound_udp(previous["telemetry_port"]) as meter_socket:
                if not before["magic_pids"]:
                    with bound_udp(desk_port):
                        pass
                    open_publisher(args.finish_tour/"Lantern Soundcheck.magic",previous["server"])
                report.update(music_take=str(args.finish_tour.resolve()),render_sha256=previous["render_sha256"],
                              project_sha256=previous["project_sha256"],server=previous["server"],status="touring")
                report["clip"] = os.path.relpath(args.finish_tour/previous["clip"], folder)
                report["music_checks"] = previous["checks"]
                put_json(folder/"validation.json",report)
                result=bank_tour(folder,previous["server"],Meters(meter_socket,desk_port))
                current=production_render_hash(args.project)==previous["render_sha256"]
                passed=result["passed"] and current
                report.update(bank_tour=result,production_remained_current=current,passed=passed,status="passed" if passed else "failed")
                return 0 if passed else 1
        previous = opened_take(args.resume, args.project) if args.resume else None
        with bound_udp(previous["telemetry_port"] if previous else 0) as meter_socket, tempfile.TemporaryDirectory(dir=folder) as working:
            temp = Path(working)
            pcm = score_pcm(temp, args.music, DURATION, (SCORE,), cues_per_track=1)
            report["decoded_score_sha256"] = hashlib.sha256(pcm.read_bytes()).hexdigest()
            if previous:
                server, ingress = previous["server"], previous["input_port"]
                for name in ("server", "input_port", "telemetry_port", "render_sha256", "project_sha256", "probe_sha256", "publisher"):
                    report[name] = previous[name]
                report["resumed_from"] = str(args.resume.resolve())
            else:
                server = "Lantern rehearsal " + folder.name.removeprefix("soundcheck-")
                dest = folder / "Lantern Soundcheck.magic"
                with bound_udp() as input_reservation:
                    ingress = input_reservation.getsockname()[1]
                    egress = meter_socket.getsockname()[1]
                    make_probe(args.project, dest, server, ingress, egress, fresh=bool(args.bank_tour))
                    report.update(server=server, input_port=ingress, telemetry_port=egress,
                                  render_sha256=production_render_hash(args.project),
                                  project_sha256=hashlib.sha256(args.project.read_bytes()).hexdigest(),
                                  probe_sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
                    if args.prepare_only:
                        report["status"] = "prepared"
                        return 0
                    report["machine_before_launch"] = guard_processes(owned=bool(args.bank_tour))
                    if args.bank_tour and report["machine_before_launch"]["magic_pids"]:
                        if args.bank_tour == Path("new"):
                            raise ValueError("An existing Magic process requires the verified previous private take")
                        old = opened_take(args.bank_tour,args.project,current=False)
                        report["replaced_own_publisher"] = old["server"]
                report["publisher"] = open_publisher(dest, server)
            report["status"] = "recording"
            put_json(folder/"validation.json", report)
            desk = Meters(meter_socket, ingress)
            capture, rows, events, movie = record(folder, temp, server, pcm, desk)
            result = verify_capture(folder, movie, capture, rows, events, args.music)
            if args.bank_tour:
                report.update(result, clip=movie.name, status="touring")
                put_json(folder/"validation.json",report)
                result["bank_tour"] = bank_tour(folder,server,desk)
                result["checks"]["all 33 settled authored subjects"] = result["bank_tour"]["passed"]
            result["checks"]["production remained current"] = production_render_hash(args.project)==report["render_sha256"]
            result["passed"] = all(result["checks"].values())
            report.update(result, clip=movie.name, status="passed" if result["passed"] else "failed")
            return 0 if result["passed"] else 1
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as error:
        report.update(status="blocked", reason=str(error))
        print(error, file=sys.stderr)
        return 2
    finally:
        put_json(folder/"validation.json", report)
        print(f"{report['status']}: {folder/'validation.json'}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
