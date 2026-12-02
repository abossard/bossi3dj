#!/usr/bin/env python3
"""One GPU-heavy job at a time on the machine (user rule, 2026-12-02, after a GPU lockup).

GPU-heavy: vork renders, WebGPU captures in the shared Chrome, three-host benchmarks, Magic tests.
The lock is an flock on ~/.bossi3dj/gpu.lock, so the OS drops it when the holder dies; no stale locks.
A nested call (BOSSI3DJ_GPU_LOCK_HELD set by the outer one) runs at once, so a tool may take the lock itself.

    gpu_lock.py run --owner NAME [--no-wait] -- CMD...   wait for the lock, run CMD, release; exit code of CMD
    gpu_lock.py status                                   holder (owner, pid, command, since) as JSON
"""
import fcntl
import json
import os
import subprocess
import sys
import time

LOCK = os.path.expanduser(os.environ.get("BOSSI3DJ_GPU_LOCK", "~/.bossi3dj/gpu.lock"))
BUSY = 75  # EX_TEMPFAIL


def holder():
    try:
        with open(LOCK) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def held():
    """True while another process holds the flock."""
    try:
        fd = os.open(LOCK, os.O_RDONLY)
    except FileNotFoundError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        return False
    except BlockingIOError:
        return True
    finally:
        os.close(fd)


def run(owner, wait, cmd):
    if os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):  # nested inside a locked job: it already holds the lock
        return subprocess.call(cmd)
    os.environ["BOSSI3DJ_GPU_LOCK_HELD"] = owner
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    fd = os.open(LOCK, os.O_RDWR | os.O_CREAT, 0o644)
    waited = None
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except BlockingIOError:
            if not wait:
                print("gpu_lock: busy, held by %s" % json.dumps(holder()), file=sys.stderr)
                return BUSY
            if waited is None or time.time() - waited >= 60:
                print("gpu_lock: waiting, held by %s" % json.dumps(holder()), file=sys.stderr)
                waited = time.time()
            time.sleep(2)
    os.ftruncate(fd, 0)
    os.write(fd, json.dumps({"owner": owner, "pid": os.getpid(), "cmd": " ".join(cmd),
                             "since": time.strftime("%Y-%m-%d %H:%M:%S")}).encode())
    try:
        return subprocess.call(cmd, pass_fds=(fd,))  # the job keeps the lock if this wrapper dies
    finally:
        os.ftruncate(fd, 0)
        os.close(fd)


def status():
    busy = held()
    print(json.dumps({"held": busy, "holder": holder() if busy else None}, indent=1))
    return 0


def main(argv):
    if argv[:1] == ["run"] and "--" in argv:
        opts, cmd = argv[1:argv.index("--")], argv[argv.index("--") + 1:]
        if "--owner" in opts and cmd:
            return run(opts[opts.index("--owner") + 1], "--no-wait" not in opts, cmd)
    if argv[:1] in ([], ["status"]):
        return status()
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
