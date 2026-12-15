"""Read-only file server of the city package for the kit scene inside three-host (the item package-serving replaces it).

three-host serves only the slot's dist/ and refuses a symlink out of it (three/host/src/scene.rs:273-276), so the
2.6 GB package cannot be in dist/ without a copy on each build. The scene reads the package from this server when its
page is not under an http server of the repo root (scene.js packageBase).

    python3 three/scenes/synth_borg/tools/package_server.py start    start or attach; prints {"port", "root", "pid"}
    python3 three/scenes/synth_borg/tools/package_server.py status
    python3 three/scenes/synth_borg/tools/package_server.py stop
    python3 three/scenes/synth_borg/tools/package_server.py serve    run in the foreground

127.0.0.1:19280 (a test port), GET and HEAD only, files under the package folder only, CORS for any origin.
Standard library only.
"""
import http.server
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.dirname(HERE)
ROOT = os.path.join(SCENE, "project", "city-package", "artifacts", "package")
PORT = 19280
PID_FILE = os.path.join(SCENE, ".work", "package_server.pid")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def list_directory(self, path):
        self.send_error(403)

    def do_POST(self):
        self.send_error(405)

    def log_message(self, *args):
        pass


def alive():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/manifest.json", timeout=1) as r:
            r.read(16)
            return r.status == 200
    except OSError:
        return False


def pid():
    try:
        return int(open(PID_FILE).read())
    except (OSError, ValueError):
        return None


def main(cmd):
    if cmd == "serve":
        http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    elif cmd == "start":
        if not alive():
            os.makedirs(os.path.dirname(PID_FILE), exist_ok=True)
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "serve"], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            open(PID_FILE, "w").write(str(p.pid))
            for _ in range(50):
                if alive():
                    break
                time.sleep(0.1)
        print(json.dumps({"port": PORT, "root": ROOT, "pid": pid(), "alive": alive()}))
    elif cmd == "status":
        print(json.dumps({"port": PORT, "root": ROOT, "pid": pid(), "alive": alive()}))
    elif cmd == "stop":
        p = pid()
        if p:
            try:
                os.kill(p, signal.SIGTERM)
            except ProcessLookupError:
                pass
            os.remove(PID_FILE)
        print(json.dumps({"stopped": p}))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
