"""Unattended night runner for frame-budget measurements: one GPU job at a time, only on a quiet machine.

    python3 tools/night_runner.py arm      # install the launchd agent: runs every night at 01:00, survives app restarts
    python3 tools/night_runner.py disarm   # remove it
    python3 tools/night_runner.py status   # armed or not, last night's results
    python3 tools/night_runner.py run [--deadline HH:MM] [--only NAME] [--now]   # what launchd starts

Jobs are in docs/port/runs/night/jobs.json: {"name", "cmd" (list; "{out}" is the job's raw JSON path), "timeout_s",
"summary" (field -> dotted path into the job's JSON)}. Each job waits until tools/vj_status.py says fps_trustworthy,
rechecking every 5 min until the deadline (06:00); then it runs as `tools/gpu_lock.py run --owner night -- CMD`.
Results: docs/port/runs/night/<date>/<name>.json (job's raw JSON in <name>.raw.json, its log in <name>.log).
"""
import argparse
import datetime
import json
import os
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NIGHT = os.path.join(ROOT, "docs", "port", "runs", "night")
JOBS = os.path.join(NIGHT, "jobs.json")
LABEL = "com.bossi3dj.night-runner"
PLIST = os.path.expanduser("~/Library/LaunchAgents/%s.plist" % LABEL)
LOG = os.path.expanduser("~/Library/Logs/bossi3dj-night-runner.log")
RECHECK_S = 300


def log(msg):
    print("%s %s" % (datetime.datetime.now().strftime("%H:%M:%S"), msg), flush=True)


def machine():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "vj_status.py")], capture_output=True, text=True).stdout
    s = json.loads(out)
    return {"load_1m": s.get("load_1m"), "fps_trustworthy": bool(s.get("fps_trustworthy")),
            "at": datetime.datetime.now().isoformat(timespec="seconds")}


def dig(data, path):
    for key in path.split("."):
        if not isinstance(data, dict) or key not in data:
            return None
        data = data[key]
    return data


def deadline_at(hhmm, now):
    h, m = (int(x) for x in hhmm.split(":"))
    d = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return d if d > now else d + datetime.timedelta(days=1) if now.hour >= 12 else d


def run_job(job, outdir, deadline, wait):
    samples = []
    while True:
        st = machine()
        samples.append(st)
        if st["fps_trustworthy"] or not wait:
            break
        if datetime.datetime.now() >= deadline:
            log("%s: skipped, machine never quiet (load %s)" % (job["name"], st["load_1m"]))
            return {"job": job["name"], "skipped": True, "reason": "fps_trustworthy never true before %s" % deadline.strftime("%H:%M"),
                    "load_samples": samples[-12:]}
        log("%s: waiting, load %s" % (job["name"], st["load_1m"]))
        time.sleep(RECHECK_S)
    raw = os.path.join(outdir, job["name"] + ".raw.json")
    cmd = [c.replace("{out}", raw) for c in job["cmd"]]
    full = [sys.executable, os.path.join(ROOT, "tools", "gpu_lock.py"), "run", "--owner", "night", "--", *cmd]
    started = datetime.datetime.now()
    log("%s: start %s" % (job["name"], " ".join(cmd)))
    # The limit covers the job plus any wait for the GPU lock until the deadline; a timeout stops the whole group.
    limit = job.get("timeout_s", 3600) + max(0.0, (deadline - started).total_seconds())
    with open(os.path.join(outdir, job["name"] + ".log"), "w") as f:
        proc = subprocess.Popen(full, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            rc = "timeout"
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
    # Each job starts from a clean host: stop the shared three-host it may have left running (test ports only).
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gpu_lock.py"), "run", "--owner", "night", "--",
                    sys.executable, os.path.join(ROOT, "tools", "three_host.py"), "stop"], cwd=ROOT, capture_output=True)
    after = machine()
    data = None
    if os.path.exists(raw):
        try:
            data = json.load(open(raw))
        except ValueError:
            data = None
    else:
        # A job that prints its result as the last stdout line instead of writing {out}.
        lines = [ln for ln in open(os.path.join(outdir, job["name"] + ".log")).read().splitlines() if ln.startswith("{")]
        if lines:
            try:
                data = json.loads(lines[-1])
                with open(raw, "w") as f:
                    json.dump(data, f, indent=1)
            except ValueError:
                data = None
    log("%s: end rc %s" % (job["name"], rc))
    return {"job": job["name"], "cmd": cmd, "rc": rc, "started": started.isoformat(timespec="seconds"),
            "ended": datetime.datetime.now().isoformat(timespec="seconds"),
            "load_before": samples[-1], "load_after": after, "waited_checks": len(samples) - 1,
            "summary": {k: dig(data, p) for k, p in job.get("summary", {}).items()} if data else None,
            "raw": os.path.relpath(raw, ROOT) if data else None}


def cmd_run(a):
    now = datetime.datetime.now()
    deadline = deadline_at(a.deadline, now)
    jobs = json.load(open(a.jobs))
    if a.only:
        jobs = [j for j in jobs if j["name"] in a.only]
    outdir = a.outdir or os.path.join(NIGHT, now.strftime("%Y-%m-%d"))
    os.makedirs(outdir, exist_ok=True)
    log("night run: %d jobs into %s, deadline %s" % (len(jobs), outdir, deadline.isoformat(timespec="minutes")))
    for job in jobs:
        res = run_job(job, outdir, deadline, wait=not a.now)
        with open(os.path.join(outdir, job["name"] + ".json"), "w") as f:
            json.dump(res, f, indent=1)
    log("night run done")


def cmd_arm(_):
    os.makedirs(os.path.dirname(PLIST), exist_ok=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    path = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    plist = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>%s</string>
  <key>ProgramArguments</key>
  <array><string>/usr/bin/caffeinate</string><string>-i</string><string>%s</string><string>%s</string><string>run</string></array>
  <key>WorkingDirectory</key><string>%s</string>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>%s</string></dict>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>1</integer><key>Minute</key><integer>0</integer></dict>
  <key>ProcessType</key><string>Background</string>
  <key>StandardOutPath</key><string>%s</string>
  <key>StandardErrorPath</key><string>%s</string>
</dict>
</plist>
""" % (LABEL, sys.executable, os.path.abspath(__file__), ROOT, path, LOG, LOG)
    with open(PLIST, "w") as f:
        f.write(plist)
    domain = "gui/%d" % os.getuid()
    subprocess.run(["launchctl", "bootout", domain + "/" + LABEL], capture_output=True)
    r = subprocess.run(["launchctl", "bootstrap", domain, PLIST], capture_output=True, text=True)
    print(json.dumps({"armed": r.returncode == 0, "plist": PLIST, "log": LOG, "error": r.stderr.strip() or None}))


def cmd_disarm(_):
    r = subprocess.run(["launchctl", "bootout", "gui/%d/%s" % (os.getuid(), LABEL)], capture_output=True, text=True)
    if os.path.exists(PLIST):
        os.remove(PLIST)
    print(json.dumps({"disarmed": True, "launchctl": r.returncode}))


def cmd_status(_):
    r = subprocess.run(["launchctl", "print", "gui/%d/%s" % (os.getuid(), LABEL)], capture_output=True, text=True)
    nights = sorted(d for d in os.listdir(NIGHT) if os.path.isdir(os.path.join(NIGHT, d))) if os.path.isdir(NIGHT) else []
    last = {}
    if nights:
        for name in sorted(os.listdir(os.path.join(NIGHT, nights[-1]))):
            if name.endswith(".json") and not name.endswith(".raw.json"):
                d = json.load(open(os.path.join(NIGHT, nights[-1], name)))
                last[d["job"]] = "skipped" if d.get("skipped") else {"rc": d.get("rc"), "summary": d.get("summary")}
    print(json.dumps({"armed": r.returncode == 0, "plist": PLIST, "log": LOG, "last_night": nights[-1] if nights else None,
                      "results": last}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--deadline", default="06:00")
    r.add_argument("--only", nargs="*")
    r.add_argument("--now", action="store_true", help="do not wait for fps_trustworthy (for a dry run)")
    r.add_argument("--jobs", default=JOBS)
    r.add_argument("--outdir", default=None, help="default: docs/port/runs/night/<date>")
    sub.add_parser("arm")
    sub.add_parser("disarm")
    sub.add_parser("status")
    a = ap.parse_args()
    {"run": cmd_run, "arm": cmd_arm, "disarm": cmd_disarm, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
