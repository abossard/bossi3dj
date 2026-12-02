"""On-demand frame-budget runs: the jobs once, one at a time under the GPU lock, only on a quiet machine.

    python3 tools/budget_runner.py [--only NAME ...] [--wait-minutes N]

Jobs are in docs/port/runs/budget/jobs.json: {"name", "cmd" (list; "{out}" is the job's raw JSON path), "timeout_s",
"summary" (field -> dotted path into the job's JSON)}. A job runs as `tools/gpu_lock.py run --owner budget -- CMD`
when tools/vj_status.py says fps_trustworthy and the host window renders: before and after each job the runner starts
the shared host with the kit smoke scene for a few seconds and reads its window state, because WebKit renders 0 fps
when the window is occluded, the display sleeps or the screen is locked. Otherwise the job is skipped with the reason
(--wait-minutes rechecks every 5 min for that long first). A result with fps under 1 is marked invalid. The display
and system stay awake while the runner runs (caffeinate -d -i); nothing is scheduled or left running.
Results: docs/port/runs/budget/<date-time>/<name>.json (raw JSON in <name>.raw.json, log in <name>.log).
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
RUNS = os.path.join(ROOT, "docs", "port", "runs", "budget")
JOBS = os.path.join(RUNS, "jobs.json")
RECHECK_S = 300


def log(msg):
    print("%s %s" % (datetime.datetime.now().strftime("%H:%M:%S"), msg), flush=True)


def machine():
    out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "vj_status.py")], capture_output=True, text=True).stdout
    s = json.loads(out)
    return {"load_1m": s.get("load_1m"), "fps_trustworthy": bool(s.get("fps_trustworthy")),
            "at": datetime.datetime.now().isoformat(timespec="seconds")}


def find_key(data, key):
    if isinstance(data, dict):
        if key in data:
            return data[key]
        for v in data.values():
            found = find_key(v, key)
            if found is not None:
                return found
    return None


def cmd_window_check(_):
    """Starts the shared host with the kit smoke scene for a few seconds and prints its window state as JSON.
    WebKit renders 0 fps when the window is occluded, the display sleeps or the screen is locked."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import three_host as th
    subprocess.run(["node", os.path.join(ROOT, "three", "kit", "build.mjs"), os.path.join(ROOT, "three", "kit", "smoke")],
                   capture_output=True)
    dist = os.path.join(ROOT, "three", "kit", "smoke", "dist")
    out = {"ok": False}
    try:
        th.start_or_attach(slots=[{"name": "budgetprobe", "scene_dir": dist, "syphon_name": "THREE_TEST_BUDGET_PROBE", "page_port": 19210}],
                           osc_port=19201, capture_mode="ipc")
        time.sleep(3)
        _, state, err = th.probe_slot_state(19210)
        ws = find_key(state, "window_state") or {}
        out = {"display_asleep": ws.get("display_asleep"), "screen_locked": ws.get("screen_locked"),
               "occluded": ws.get("occluded"), "error": err}
        out["ok"] = err is None and ws != {} and not (ws.get("display_asleep") or ws.get("screen_locked") or ws.get("occluded"))
    except Exception as e:
        out["error"] = str(e)[-300:]
    finally:
        try:
            th.stop_host(port=19210, osc_port=19201)
        except Exception:
            pass
    print(json.dumps(out))


def window_ready():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gpu_lock.py"), "run", "--owner", "budget", "--",
                        sys.executable, os.path.abspath(__file__), "window-check"], cwd=ROOT, capture_output=True, text=True)
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith("{")]
    return json.loads(lines[-1]) if lines else {"ok": False, "error": (r.stderr or "no output")[-300:]}


def dig(data, path):
    for key in path.split("."):
        if not isinstance(data, dict) or key not in data:
            return None
        data = data[key]
    return data



def run_job(job, outdir, deadline):
    samples = []
    window = None
    while True:
        st = machine()
        samples.append(st)
        if st["fps_trustworthy"]:
            window = window_ready()
            if window["ok"]:
                break
        if datetime.datetime.now() >= deadline:
            reason = ("machine not quiet (fps_trustworthy false)" if not st["fps_trustworthy"]
                      else "host window not rendering: %s" % json.dumps(window))
            log("%s: skipped, %s (load %s)" % (job["name"], reason, st["load_1m"]))
            return {"job": job["name"], "skipped": True, "reason": reason, "load_samples": samples[-12:], "window_before": window}
        log("%s: waiting, load %s, window %s" % (job["name"], st["load_1m"], json.dumps(window)))
        time.sleep(RECHECK_S)
    raw = os.path.join(outdir, job["name"] + ".raw.json")
    cmd = [c.replace("{out}", raw) for c in job["cmd"]]
    full = [sys.executable, os.path.join(ROOT, "tools", "gpu_lock.py"), "run", "--owner", "budget", "--", *cmd]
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
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gpu_lock.py"), "run", "--owner", "budget", "--",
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
    window_after = window_ready()
    summary = {k: dig(data, p) for k, p in job.get("summary", {}).items()} if data else None
    fps = next((summary[k] for k in ("fps_p50", "fps") if summary and isinstance(summary.get(k), (int, float))), None)
    invalid = None
    if not window_after["ok"]:
        invalid = "host window not rendering after the job: %s" % json.dumps(window_after)
    elif fps is not None and fps < 1:
        invalid = "fps %s: the window was occluded, the display slept or the screen locked during the job" % fps
    log("%s: end rc %s%s" % (job["name"], rc, ", INVALID: " + invalid if invalid else ""))
    return {"job": job["name"], "cmd": cmd, "rc": rc, "started": started.isoformat(timespec="seconds"),
            "ended": datetime.datetime.now().isoformat(timespec="seconds"),
            "load_before": samples[-1], "load_after": after, "waited_checks": len(samples) - 1,
            "window_before": window, "window_after": window_after, "invalid": invalid,
            "summary": summary, "raw": os.path.relpath(raw, ROOT) if data else None}


def cmd_run(a):
    now = datetime.datetime.now()
    deadline = now + datetime.timedelta(minutes=a.wait_minutes)
    jobs = json.load(open(a.jobs))
    if a.only:
        jobs = [j for j in jobs if j["name"] in a.only]
    outdir = a.outdir or os.path.join(RUNS, now.strftime("%Y-%m-%d_%H%M"))
    os.makedirs(outdir, exist_ok=True)
    awake = subprocess.Popen(["/usr/bin/caffeinate", "-d", "-i", "-w", str(os.getpid())])
    log("budget run: %d jobs into %s" % (len(jobs), outdir))
    try:
        for job in jobs:
            res = run_job(job, outdir, deadline)
            with open(os.path.join(outdir, job["name"] + ".json"), "w") as f:
                json.dump(res, f, indent=1)
    finally:
        awake.terminate()
    log("budget run done")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="run", choices=("run", "window-check"))
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--wait-minutes", type=float, default=0, help="recheck every 5 min this long before skipping a job")
    ap.add_argument("--jobs", default=JOBS)
    ap.add_argument("--outdir", default=None, help="default: docs/port/runs/budget/<date_time>")
    a = ap.parse_args()
    (cmd_window_check if a.cmd == "window-check" else cmd_run)(a)

if __name__ == "__main__":
    main()
