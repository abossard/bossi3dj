"""One shared headless Chrome (WebGPU on) for page checks and captures: start it once, every session attaches.

    python3 tools/chrome_shared.py start    # start-or-attach; prints {"port", "ws", "pid", "started"}
    python3 tools/chrome_shared.py status   # exit 1 when not running
    python3 tools/chrome_shared.py stop

Headless: it never opens a window. Attach with Playwright `chromium.connectOverCDP("http://127.0.0.1:19222")` and open
your own tab (close it when done), or with `node tools/chrome_page.mjs URL` for a one-shot page check.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 19222
PROFILE = os.path.expanduser("~/Library/Caches/bossi3dj/chrome-shared")
FLAGS = ["--headless=new", "--enable-unsafe-webgpu", "--enable-gpu", "--use-angle=metal", "--window-size=1920,1080",
         "--no-first-run", "--no-default-browser-check", "--disable-background-timer-throttling",
         "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows"]


def version():
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/json/version" % PORT, timeout=1) as r:
            return json.load(r)
    except OSError:
        return None


def pid():
    out = subprocess.run(["pgrep", "-f", "--", "--user-data-dir=" + PROFILE], capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else None


def start():
    v = version()
    started = False
    if v is None:
        os.makedirs(PROFILE, exist_ok=True)
        subprocess.Popen([CHROME, *FLAGS, "--remote-debugging-port=%d" % PORT, "--user-data-dir=" + PROFILE, "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(100):
            time.sleep(0.1)
            v = version()
            if v:
                break
        if v is None:
            sys.exit("chrome_shared: Chrome did not open port %d" % PORT)
        started = True
    print(json.dumps({"port": PORT, "ws": v["webSocketDebuggerUrl"], "pid": pid(), "started": started}))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "start"
    if cmd == "start":
        start()
    elif cmd == "status":
        v = version()
        print(json.dumps({"running": v is not None, "port": PORT, "pid": pid()}))
        sys.exit(0 if v else 1)
    elif cmd == "stop":
        p = pid()
        if p:
            os.kill(p, 15)
        print(json.dumps({"stopped": p}))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
