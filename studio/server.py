"""Local show preparation. Run with make studio."""
from datetime import datetime, timezone
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import argparse
import base64
import hashlib
import json
import mimetypes
import os
import re
import signal
import subprocess
import sys
import threading
import time

from .build import LAUNCHER, borg_authoring
from .live import analysis_js, input_project, stream_osc
from .native import build as native
from .preview import PREVIEWS, SAMPLE, robot_signature, scene_signature
from .projects import (ROOT, LOCAL, ARCHIVE, MAGIC, ROBOT, PROJECTS, MAP, ORCHARD, MACHINES, THREE, decks,
                       digest, inside, mp, read, render_inputs, save, snapshot, stamp)

MEDIA = {}
LOCK = threading.Lock()
TASK = {}
RUNNING = None
WEB = ROOT/"studio"
LOG = LOCAL/"job.log"
FILMS = {item["id"]: item for item in read(WEB/"films/entries.json", [])}
BORG_PAGE = "http://127.0.0.1:9210"


def media(name):
    if not name:
        return ""
    path = inside(ROOT, name)
    if not path.is_file() or path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".mp4"):
        return ""
    key = digest([str(path), path.stat().st_mtime_ns])[:24] + path.suffix
    MEDIA[key] = path
    return "/media/" + key


def history(name):
    folder = inside(PREVIEWS, name)
    entries = []
    for item in read(folder/"history.json", []):
        movie = folder/(item["file"] + ".mp4")
        if movie.is_file() and stamp(movie).startswith(item["file"]):
            entries.append(dict(item, video=media(movie), poster=media(movie.with_suffix(".jpg"))))
    return entries


def master(film):
    path = LOCAL/"films"/film["id"]/"master"/(film["title"] + " 4K.mp4")
    if path.is_file() and path.with_suffix(".check.json").is_file():
        return path


def live_scene(scene):
    if scene not in {m["id"] for m in MACHINES} | {"dawn_carrier", "swarm_variations", "swarm"}:
        return None
    source = THREE/"scenes"/scene
    builds = [source/"dist", *(LOCAL/"build").glob(f"*/Scenes/{scene}")]
    for base in builds:
        if ((base/"index.html").is_file() and (source/"scene.js").is_file() and
                all((base/"scene"/p.name).is_file() and stamp(base/"scene"/p.name) == stamp(p)
                    for p in source.glob("*.js"))):
            return base
    if scene != "swarm" and (source/"scene.js").is_file():
        return source


def library():
    groups = {}
    for p in PROJECTS.values():
        group = groups.setdefault(p["group"], dict(id=p["group"], title=p["title"],
                                  art=media(p["art"]), variants=[]))
        group["variants"].append(dict(id=p["id"], name=p["variant"], present=(ROOT/p["file"]).is_file()))
    for group, source in (("three", "swarm"), ("robot", SAMPLE)):
        previews = history(source)
        if previews:
            groups[group]["art"] = previews[0]["poster"]
    return dict(groups=list(groups.values()), tools=[[*row, (ROOT/row[2]).exists()] for row in MAP],
                native=native.status(),
                live=[m["id"] for m in MACHINES if live_scene(m["id"])], swarm=bool(live_scene("swarm")))


def borg_review(show, current):
    folder = LOCAL/"borg"

    def checked(asset, suffixes):
        name = asset["file"]
        if Path(name).name != name or Path(name).suffix.lower() not in suffixes:
            return ""
        path = inside(folder, name)
        return media(path) if path.is_file() and stamp(path) == asset["sha256"] else ""

    try:
        review = read(folder/"review.json", {})
        if review.get("schema") != 1 or review.get("passed") is not True:
            return None
        version = review["version"]
        if not re.fullmatch(r"[0-9a-f]{12}", version):
            return None
        video = checked(review["video"], {".mp4"})
        posters = [dict(view=shot["view"], url=checked(shot, {".jpg", ".jpeg", ".png", ".webp"}))
                   for shot in review["posters"]]
        stats = review.get("stats", {})
        frames = stats.get("frames", 0)
        if not video or not posters or any(not shot["url"] for shot in posters) or type(frames) is not int or frames < 2:
            return None
        return dict(version=version, video=video, posters=posters, stats=stats,
                    captured=review.get("captured", ""), matched=bool(current and version == show.get("version")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def borg_page():
    if os.environ.get("BOSSI3DJ_STUDIO_TEST") == "1":
        return ""
    connection = HTTPConnection("127.0.0.1", 9210, timeout=0.25)
    try:
        connection.request("GET", "/api/state")
        response = connection.getresponse()
        if response.status != 200:
            return ""
        state = json.loads(response.read(1024 * 1024))
        if state.get("scene") == "SYNTH-BORG" and state.get("playing") is True:
            return BORG_PAGE + "/"
    except (OSError, ValueError, AttributeError, HTTPException):
        pass
    finally:
        connection.close()
    return ""


def previews(p, show, current):
    group = p["group"]
    if group == "three":
        shots = []
        for slot in decks(p):
            scene = slot["scene"]
            art = slot["art"]
            if "films" in p:
                art = f"studio/films/media/{p['films'][scene]}.jpg"
            versions = history(scene)
            matched = bool(current and versions and scene_signature(show, scene) == versions[0]["inputs"])
            source = "Syphon · OSC replay" if versions else "Reference frame"
            if not versions and "machines" in p:
                source = "Film" if "films" in p else "Motion study"
                versions = [dict(video=media(Path(art).with_suffix(".mp4")), poster=media(art))]
            shots.append(dict(id=scene, name=slot["label"], art=media(art), versions=versions,
                              matched=matched, detail=slot["syphon_name"], source=source))
        return shots
    if group == "robot":
        data = read(ROBOT/"manifest.json", {"clips": []})
        shots = []
        for clip in sorted(data["clips"], key=lambda c: c["id"] != SAMPLE):
            key = clip["id"]
            versions = history(key)
            render = read(LOCAL/"renders"/key/"render.json")
            stale = False
            matched = False
            try:
                if render:
                    stale = render_inputs(clip) != render["inputs"]
                if versions:
                    plate = int(versions[0]["name"].split()[-1]) - 1
                    matched = versions[0]["inputs"] == robot_signature(clip, plate) and not stale
            except (OSError, KeyError, IndexError):
                stale = True
            shots.append(dict(id=key, name=clip["move"].replace("_", " ").capitalize(),
                              detail=clip["angle"].replace("_", " ").title(), frames=clip["frames"],
                              quality="high" if render else clip["quality"], stale=stale, versions=versions,
                              source="Clip composite" if versions else "Render a Clip preview",
                              art="", matched=matched, solo=clip["angle"] in ("front", "side")))
        return shots
    if p["id"].startswith("orchard7"):
        shots = []
        for row in read(ROOT/ORCHARD/"manifest.json", []):
            key = row["id"]
            view = row["views"][row["featured"]]
            versions = history(key)
            clip = ROOT/ORCHARD/view["film"]
            art = media(ROOT/ORCHARD/view["opening"])
            valid = all((ROOT/n).is_file() and stamp(ROOT/n) == h for n, h in view["assets"].items())
            if clip.is_file() and stamp(clip) == view["hashes"]["film"]:
                versions.append(dict(video=media(clip), poster=art, name="Reference", inputs=digest(view["assets"])))
            shots.append(dict(id=key, name=row["title"], art=art, source="Shader preview", detail=row["bank"],
                              versions=versions[:2], matched=bool(versions and valid and
                              versions[0]["inputs"] == digest(view["assets"]))))
        return shots
    if group == "swift":
        rows = read(MAGIC/"swift_library/catalog.json", {"shaders": []})["shaders"]
        return [dict(id=r["name"], name=r["name"], detail=r["family"], source="Reference frame",
                     art=media(MAGIC/"swift_library/handbook/previews"/(r["name"]+".jpg")), versions=[], matched=False)
                for r in sorted(rows, key=lambda r: r["name"] != "groovyflower")]
    if group == "edm":
        return []
    movie = media(p["reference"])
    return [dict(id=group, name=p["title"], art=media(p["art"]), detail=p["variant"], matched=False,
                 source="Rehearsal recording" if movie else "Reference frame",
                 versions=[dict(video=movie, poster=media(p["art"]), name="Reference")] if movie else [])]


def archives():
    result = []
    for path in sorted(ARCHIVE.glob("*/show.json"), key=lambda f: f.parent.name, reverse=True):
        try:
            data = read(path)
            report = read(LOCAL/"reports"/(path.parent.name + ".json"), {})
            result.append(dict(name=path.parent.name, id=data["id"], title=data["title"], variant=data["variant"],
                               version=data["version"], created=datetime.fromtimestamp(path.parent.stat().st_mtime,
                               timezone.utc).isoformat(), files=len(data["files"]), report=report,
                               download=(f"/shows/{path.parent.name}.zip" if data["id"] == "borg" and
                                         path.parent.with_suffix(".zip").is_file() else "")))
        except (OSError, KeyError, ValueError):
            continue
    return sorted(result, key=lambda x: x["created"], reverse=True)


def details(key):
    p = PROJECTS[key]
    base = LOCAL/"build"/key
    show = read(base/"show.json", {})
    problems = []
    summary = {}
    rows = {}
    try:
        rows, missing = snapshot(p)
        problems.extend("Missing " + name for name in missing)
        path = ROOT/p["file"]
        if show and (base/show["project"]).is_file():
            summary = mp.summary(mp.read(base/show["project"]))
        elif path.exists():
            summary = mp.summary(mp.read(path))
        for name, expected in show.get("files", {}).items():
            source = inside(base, name)
            if not source.is_file() or stamp(source) != expected:
                problems.append("Check " + name)
        if show.get("portable") and (not (base/LAUNCHER).is_file() or
                read_seal(base) != stamp(base/"show.json")):
            problems.append("Rebuild the launcher.")
    except Exception as exc:
        problems.append(str(exc))
    changed = [name for name, row in rows.items() if show and show["sources"].get(name) != row]
    graph = []
    if show and not problems and (ROOT/p["file"]).is_file():
        graph = [field for field, _, _ in mp.diff(mp.read(ROOT/p["file"]), mp.read(base/show["project"]))]
    current = bool(show and not problems and not changed)
    review = borg_review(show, current) if key == "borg" else None
    if key == "borg":
        portraits = review["posters"] if review else []
        art = portraits[0]["url"] if portraits else ""
        matched = bool(review and review["matched"])
        shots = [dict(id="borg-rehearsal", name="Live rehearsal", detail="Blender · CAM_OUT",
                      art=art, matched=matched, source="Syphon recording" if review else "Live Blender scene",
                      versions=[dict(video=review["video"], poster=art)] if review else [])]
        shots += [dict(id=f"borg-frame-{i}", name=shot["view"], detail="Syphon frame", art=shot["url"],
                       matched=matched, source="Syphon frame", versions=[dict(poster=shot["url"])])
                  for i, shot in enumerate(portraits)]
    else:
        art = media(p["art"])
        shots = previews(p, show, current)
    problems.extend("Render " + shot["id"] + " again" for shot in shots if shot.get("stale"))
    rehearsal = read(LOCAL/"rehearsed"/(key + ".json"))
    program = None
    if p["group"] == "three":
        movie = LOCAL/"check"/(f"{key}-program.mp4" if "machines" in p else "magic-program.mp4")
        report = read(movie.with_suffix(".json"))
        if report and movie.exists() and report.get("sha256") == stamp(movie):
            program = dict(report, video=media(movie), poster=media(movie.with_suffix(".png")))
    delta = []
    if rehearsal:
        delta = [name for name, row in rows.items() if rehearsal["sources"].get(name) != row]
        if show and rehearsal["mix"] != show["mix"]:
            delta.append("Opening mix")
        if show and rehearsal["version"] != show["version"] and not delta:
            delta.append("Build files")
    return dict(id=key, title=p["title"], group=p["group"], variant=p["variant"], file=p["file"],
                recipe=bool(p["recipe"] and (ROOT/p["recipe"][0]).is_file()), needs=p["needs"], limit=p["limit"], summary=summary,
                components=rows, changed=changed, graph=graph, problems=problems[:6], issueCount=len(problems), shots=shots,
                current=current and not problems, rehearsal=rehearsal, delta=delta,
                build={k: show[k] for k in ("version", "created", "mix", "project") if k in show},
                fileCount=len(show.get("files", {})), art=art, program=program, pair="machines" in p,
                review=review, cityPage=borg_page() if key == "borg" else "")


def read_seal(folder):
    path = folder/"Start Show.app/Contents/Resources/sha256"
    return path.read_text() if path.is_file() else ""


def archive_path(name):
    if not re.fullmatch("[a-z0-9-]+", name) or not (ARCHIVE/name/"show.json").is_file():
        raise ValueError("Unknown show folder")
    return inside(ARCHIVE, name)


def job(p, action, command, archive):
    global RUNNING
    try:
        with LOG.open("w") as output:
            proc = subprocess.Popen(command, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
            with LOCK:
                RUNNING = proc
            result = proc.wait()
        message = LOG.read_text(errors="replace").strip().splitlines()
        if result:
            error = message[-1] if message else "Build stopped"
            if result == 75:
                error = "The GPU is busy. Retry when the current render ends."
            raise ValueError(error.removeprefix("ValueError: "))
        if action in ("verify", "rehearse"):
            show = read(archive/"show.json")
            timestamp = datetime.now(timezone.utc).isoformat()
            if action == "rehearse":
                save(LOCAL/"rehearsed"/(p["id"]+".json"),
                     dict(when=timestamp, version=show["version"], sources=show["sources"],
                          mix=show["mix"], folder=archive.name))
            save(LOCAL/"reports"/(archive.name+".json"), dict(passed=True, when=timestamp))
        outcome = {"state": "done", "result": message[-1] if message else "Complete"}
    except Exception as exc:
        if archive:
            save(LOCAL/"reports"/(archive.name+".json"),
                 dict(passed=False, when=datetime.now(timezone.utc).isoformat(), reason=str(exc)))
        outcome = {"state": "failed", "result": str(exc)}
    with LOCK:
        RUNNING = None
        TASK.update(outcome)
        TASK["finished"] = time.time()


def launch(body):
    p = PROJECTS[body["id"]]
    action = body["action"]
    key = p["id"]
    selected = body.get("selected", "")
    plate = int(body.get("plate", 0))
    archive = None
    if action == "openNative":
        if not (native.status() or {}).get("ready"):
            raise ValueError("Prepare Three Live again. The app or the scenes changed.")
        subprocess.run(["codesign", "--verify", "--deep", "--strict", native.APP], check=True)
        subprocess.run(["open", native.APP], check=True)
        return {"opened": True}
    if action in ("verify", "rehearse", "folder", "start"):
        archive = archive_path(body["name"])
        if read(archive/"show.json")["id"] != key:
            raise ValueError("The show selection changed.")
    if action in ("folder", "project", "tool", "buildFolder"):
        if action == "tool":
            target = inside(ROOT, MAP[int(body["index"])][2])
        elif archive:
            target = archive
        elif action == "buildFolder":
            target = LOCAL/"build"/key
        else:
            target = ROOT/(p["recipe"][0] if "machines" in p or (key == "borg" and not (ROOT/p["file"]).is_file())
                           else p["file"])
        if not target.exists():
            raise ValueError("The selected file is missing.")
        subprocess.run(["open", "-R", target], check=True)
        return {"opened": True}
    if action == "start":
        subprocess.run(["codesign", "--verify", "--strict", archive/"Start Show.app"], check=True)
        subprocess.run(["open", archive/"Start Show.app"], check=True)
        return {"opened": True}
    if action == "cancel":
        with LOCK:
            if RUNNING and RUNNING.poll() is None and TASK["id"] == key and TASK["action"] in ("preview", "render"):
                os.killpg(RUNNING.pid, signal.SIGTERM)
                return {"stopping": True}
        raise ValueError("No render to stop.")
    cmd = [sys.executable, "-u", "-m", "studio.build"]
    if action == "prepareNative" and native.status():
        cmd = [sys.executable, "-u", "-m", "studio.native.build"]
    elif action == "build" and p["recipe"]:
        mix = int(body.get("mix", 0)) if p["group"] == "three" else 0
        if mix not in range(101):
            raise ValueError("Opening mix must be between 0 and 100.")
        cmd += ["build", key, "--mix", str(mix)]
        if key == "borg" and borg_authoring(snapshot(p)[0]):
            cmd.append("--authoring-only")
        elif p["group"] == "synth" and (ROOT/"tools/gpu_lock.py").is_file():
            cmd = [sys.executable, "tools/gpu_lock.py", "run", "--owner", "studio", "--no-wait", "--", *cmd]
    elif action == "prepare" and not p["limit"]:
        if read(LOCAL/"build"/key/"show.json", {}).get("version") != body.get("version"):
            raise ValueError("The build changed. Refresh and check the new version.")
        cmd += ["prepare", key]
    elif action in ("verify", "rehearse"):
        cmd += ["verify", str(archive)]
    elif action == "capture" and (key == "synthetic" or "machines" in p):
        folder = LOCAL/"build"/key
        if not read(folder/"show.json", {}).get("version") == body.get("version") or not details(key)["current"]:
            raise ValueError("Rebuild the selected project before checking the mix.")
        cmd = [sys.executable, "tools/gpu_lock.py", "run", "--owner", "studio", "--no-wait", "--",
               sys.executable, "-u", "tools/studio_check.py", str(folder), "--magic"]
    elif action == "preview" and key == "borg":
        folder = LOCAL/"build"/key
        show = details(key)
        if not show["current"] or show["build"].get("version") != body.get("version"):
            raise ValueError("Rebuild SYNTH-BORG before recording a preview.")
        cmd = [str(ROOT/".venv/bin/python"), "tools/borg_check.py", "--capture", str(folder)]
        if (ROOT/"tools/gpu_lock.py").is_file():
            cmd = [sys.executable, "tools/gpu_lock.py", "run", "--owner", "borg", "--no-wait", "--", *cmd]
    elif action == "preview" or (action == "render" and key == "robot"):
        if p["group"] != "three" and key != "robot" and not key.startswith("orchard7"):
            raise ValueError("No renderer for this project.")
        if not re.fullmatch("[a-zA-Z0-9_-]{0,96}", selected) or plate not in range(3):
            raise ValueError("Unknown preview.")
        cmd = [str(ROOT/".venv/bin/python") if key == "robot" else sys.executable,
               "-u", "-m", "studio.preview", action, key, selected, str(plate)]
        if action == "render" or key != "robot":
            cmd = [sys.executable, "tools/gpu_lock.py", "run", "--owner", "studio", "--no-wait", "--", *cmd]
    else:
        raise ValueError("Action unavailable for this project.")
    with LOCK:
        if TASK.get("state") == "running":
            raise ValueError("Another job is running.")
        TASK.clear()
        TASK.update(state="running", id=key, action=action, selected=selected, started=time.time())
        threading.Thread(target=job, args=(p, action, cmd, archive), daemon=True).start()
        return TASK.copy()


def progress():
    with LOCK:
        data = TASK.copy()
    if LOG.is_file():
        data["log"] = LOG.read_text(errors="replace")[-7200:].replace(str(ROOT) + "/", "")
    if data.get("action") == "render" and data["state"] == "running":
        frames = (LOCAL/"renders").glob("*/probe/exr/" + data["selected"] + "/*.exr")
        data["frame"] = sum(1 for _ in frames)
    return data


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def headers_for(self, status, kind, length, import_map=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        rules = "frame-ancestors 'none'"
        if urlsplit(self.path).path in ("/films", "/films/"):
            rules += "; media-src 'self' blob:"
        if import_map:
            key = base64.b64encode(hashlib.sha256(import_map).digest()).decode()
            rules = f"frame-ancestors 'self'; script-src 'self' 'sha256-{key}'"
        self.send_header("Content-Security-Policy", f"default-src 'self'; {rules}; object-src 'none'; style-src 'self' 'unsafe-inline'")
        if kind.startswith("video/"):
            self.send_header("Accept-Ranges", "bytes")

    def reply(self, data, status=200):
        encoded = json.dumps(data).encode()
        self.headers_for(status, "application/json", len(encoded))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(encoded)

    def stream(self, path, import_map=None, attachment=None):
        size = path.stat().st_size
        first, last = 0, size-1
        requested = self.headers.get("Range")
        if requested:
            parts = re.fullmatch(r"bytes=(\d+)-(\d*)", requested)
            if not parts:
                return self.reply({"error": "Invalid range"}, 416)
            first, last = int(parts[1]), min(last, int(parts[2] or last))
            if first > last:
                return self.reply({"error": "Invalid range"}, 416)
        self.headers_for(206 if requested else 200, mimetypes.guess_type(path)[0] or "text/plain", last-first+1, import_map)
        if path.suffix == ".gz":
            self.send_header("Content-Encoding", "gzip")
        if path == native.ZIP:
            attachment = "Three Live.zip"
        if attachment:
            self.send_header("Content-Disposition", f'attachment; filename="{attachment}"')
        if requested:
            self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
        self.end_headers()
        if self.command == "HEAD":
            return
        with path.open("rb") as stream:
            stream.seek(first)
            while first <= last:
                buf = stream.read(min(last-first+1, 256*1024))
                if not buf:
                    break
                self.wfile.write(buf)
                first += len(buf)

    def local(self):
        return self.headers.get("Host") in self.server.hosts

    def do_GET(self):
        try:
            if not self.local():
                return self.reply({"error": "Local requests only"}, 403)
            url = urlsplit(self.path)
            path = url.path
            if path == "/api/library":
                return self.reply(library())
            if path == "/native/Three-Live.zip":
                if not (native.status() or {}).get("ready"):
                    return self.reply({"error": "Prepare Three Live again."}, 409)
                return self.stream(native.ZIP)
            if path == "/native/rehearsal.mp4" and (native.status() or {}).get("preview"):
                return self.stream(native.PREVIEW)
            if path == "/native/drive" and (native.status() or {}).get("ready"):
                guide = native.APP/"Contents/Resources/Drive.html"
                code = guide.read_bytes().split(b'<script type="module">',1)[1].split(b"</script>",1)[0]
                return self.stream(guide, code)
            if path == "/native/OSC.txt" and (native.status() or {}).get("ready"):
                return self.stream(native.APP.parent/"OSC.txt")
            if path == "/api/show":
                return self.reply(details(parse_qs(url.query)["id"][0]))
            if path == "/api/shows":
                return self.reply(archives())
            if bundle := re.fullmatch(r"/shows/(borg-[a-z0-9-]+)\.zip", path):
                folder = archive_path(bundle[1])
                archive = inside(ARCHIVE, bundle[1] + ".zip")
                if read(folder/"show.json")["id"] == "borg" and archive.is_file():
                    return self.stream(archive, attachment=archive.name)
            if path == "/api/job":
                return self.reply(progress())
            if path == "/api/borg/status":
                return self.reply(dict(cityPage=borg_page()))
            if path in ("/films", "/films/"):
                return self.stream(WEB/"films/index.html")
            if path == "/films/osc":
                origin = self.headers.get("Origin")
                if (origin != "http://" + self.headers["Host"] if origin
                        else self.headers.get("Sec-Fetch-Site") != "same-origin"):
                    return self.reply({"error": "Use the local player."}, 403)
                return stream_osc(self)
            if path in ("/films/analysis.js", "/films/Studio-input.magic"):
                project = path.endswith(".magic")
                data = input_project() if project else analysis_js()
                self.headers_for(200, "application/octet-stream" if project else "text/javascript", len(data))
                if project:
                    self.send_header("Content-Disposition", 'attachment; filename="Studio input.magic"')
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data)
                return
            if path == "/films/entries.json":
                return self.reply([dict(item, master=bool(master(item))) for key, item in FILMS.items()
                                   if (WEB/"films/media"/(key+".mp4")).is_file()])
            if path in ("/films/films.css", "/films/films.js", "/films/input.js", "/films/media/swarm-grid.mp4",
                        "/films/media/swarm-grid.jpg"):
                return self.stream(WEB/path[1:])
            film = re.fullmatch(r"/films/(media|master)/([a-z_]+)\.(mp4|jpg)", path)
            if film and film[2] in FILMS:
                if film[1] == "media":
                    return self.stream(WEB/path[1:])
                if film[3] == "mp4" and (movie := master(FILMS[film[2]])):
                    return self.stream(movie)
            if path in ("/machines", "/machines/"):
                return self.stream(WEB/"machines/index.html")
            if path == "/machines/three.js":
                return self.stream(WEB/"machines/three.js.gz")
            if path in ("/machines/player.js", "/machines/three.LICENSE"):
                return self.stream(WEB/path[1:])
            live = re.fullmatch(r"/machines/live/([a-z_]+)/(index\.html|(?:kit|scene|vendor)/[\w./-]+\.js)", path)
            if live and (base := live_scene(live[1])):
                if (live[1] == "swarm_variations" and live[2] == "index.html"
                        and parse_qs(url.query).get("formation") == ["all"]):
                    asset = WEB/"machines/player.html"
                elif base == THREE/"scenes"/live[1]:
                    asset = WEB/"machines/player.html" if live[2] == "index.html" else None
                    if re.fullmatch(r"scene/\w+\.js", live[2]):
                        asset = base/live[2][6:]
                else:
                    asset = inside(base, live[2])
                if asset and asset.is_file():
                    import_map = None
                    if live[2] == "index.html":
                        import_map = re.search(rb'<script type="importmap">(.*?)</script>', asset.read_bytes(), re.S)[1]
                    return self.stream(asset, import_map)
            if path in ("/machines/review.css", "/machines/review.js", "/machines/entries.json",
                        "/machines/media/tide-inertia.jpg", "/machines/media/tide-inertia.mp4") or re.fullmatch(
                    r"/machines/media/[a-z_]+-[12]-(wide|close)\.(jpg|mp4)", path):
                return self.stream(inside(WEB, path[1:]))
            if path == "/":
                path = "/index.html"
            if path in ("/index.html", "/studio.css", "/studio.js", "/logo.svg"):
                return self.stream(WEB/path[1:])
            if path.startswith("/media/") and path[7:] in MEDIA:
                return self.stream(MEDIA[path[7:]])
            self.reply({"error": "Unknown path"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as exc:
            self.reply({"error": str(exc)}, 400)

    do_HEAD = do_GET

    def do_POST(self):
        if (not self.local() or self.headers.get("Origin") != "http://" + self.headers["Host"] or
                self.path != "/api/action" or self.headers.get_content_type() != "application/json"):
            return self.reply({"error": "Use Show Studio on this Mac."}, 403)
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 4096:
                raise ValueError("Invalid action size")
            self.reply(launch(json.loads(self.rfile.read(length))))
        except Exception as exc:
            self.reply({"error": str(exc)}, 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=8770, type=int)
    port = parser.parse_args().port
    if port in (6454, 8765, 8766, 9200, 9201, 9202, 9210, 9211):
        parser.error("Select a free port outside the show path.")
    LOCAL.mkdir(exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.hosts = {f"{host}:{server.server_port}" for host in ("127.0.0.1", "localhost")}
    print(f"Show Studio  http://127.0.0.1:{server.server_port}/", flush=True)
    server.serve_forever()
