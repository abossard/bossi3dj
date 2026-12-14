"""Run with python3 tools/gpu_lock.py run --owner studio -- python3 tools/studio_check.py SHOW_FOLDER."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import socket
import struct
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.build import LAUNCHER, run, validate_magic, check_blend, check_movie
from studio.projects import LOCAL, PROJECTS, ROOT, mp, read, save, sha


def magic_output(folder, show, port):
    import three_host
    from studio.preview import check_motion

    pair = "machines" in PROJECTS[show["id"]]
    flight = show["id"] == "carrier-swarm"
    driver = read(LOCAL/"build/synthetic/show.json") if pair and not flight else show
    if not flight and (not driver or driver["id"] != "synthetic" or not 1 < driver["mix"] < 99):
        raise ValueError("Use a synthetic build with both scenes in the opening mix.")
    project = (LOCAL/"build/synthetic" if pair and not flight else folder)/driver["project"]
    if sha(project) != driver["files"][driver["project"]]:
        raise ValueError("The test project changed. Rebuild the synthetic edition.")
    root = mp.read(project)
    if flight:
        import synthwave_magic
        for band, expression in synthwave_magic.SYNTHETIC.items():
            root = mp.edit_global(root, band, source="calc", mods=[
                ("Expression", expression), ("Random", .02), ("Expression", "x*Gain*4")])
    input_port = 19381 if flight else 19380
    root = mp.set_osc_in(mp.set_osc_target(root, "127.0.0.1", 19377), input_port)
    output = "STUDIO_TEST_CROSSING" if flight else "STUDIO_TEST_MIX"
    root = mp.set_syphon(root, name=output)
    nodes = [node for node in mp.node_table(root) if node["plugin"] == "SyphonClient"]
    assert len(nodes) == 2
    for i, node in enumerate(nodes):
        root = mp.edit_param(root, node["scene"], node["id"], "Server", value=f"STUDIO_TEST_{i} - three-host")
    assert not mp.check(root)
    path = LOCAL/"check"/("Crossing soundcheck.magic" if flight else "Studio soundcheck.magic")
    running = subprocess.run(["pgrep", "-x", "Magic"], stdout=subprocess.DEVNULL).returncode != 1
    if pair and not flight and not running:
        raise ValueError("Open the isolated Studio soundcheck project first.")
    if running:
        listening = subprocess.run(["lsof", "-a", "-nP", "-c", "Magic", f"-iUDP:{input_port}"], stdout=subprocess.DEVNULL)
        if listening.returncode or not path.exists() or path.read_bytes() != mp.encode(mp.serialize(root)):
            raise ValueError("Close Magic before this test. No project was replaced.")
    else:
        mp.write(path, root)
    started = time.monotonic()
    if not running:
        print("Opening the test project in Magic", flush=True)
        mp.load(str(path), timeout=0)
    print("Waiting for a moving picture from Magic", flush=True)
    previous = None
    while time.monotonic() - started < 24:
        probe = subprocess.run([three_host.PROBE_BIN, "grab", "--app", "Magic", "--server", output,
                                "--timeout", "2"], capture_output=True, text=True)
        if probe.returncode:
            continue
        data = json.loads(probe.stdout)
        if data["full_mean_luma"] <= 0.001:
            previous = None
            continue
        if previous is not None and data["luma_grid_16x9"] != previous:
            break
        previous = data["luma_grid_16x9"]
    else:
        raise ValueError("Magic has no changing picture. Check the test inputs.")
    warmup = round(time.monotonic()-started, 2)
    before = [three_host.probe_slot_state(port+i)[1]["osc"]["messages"] for i in range(2)]
    print("Recording the final mix through Syphon", flush=True)
    movie = folder/"recording.mp4"
    seconds = 60 if flight else 12
    run("env", f"PYTHONPATH={mp.SYPHON_PATH}", mp.SYPHON_PYTHON, "tools/syphon_record.py",
        "--app", "Magic", "--server", output,
        "--wall-clock", "--seconds", str(seconds), "--size", "1280x720", "--fps", "30",
        "--hardware-h264", "--hardware-bitrate", "14M", "--vflip", "--out", movie)
    after = [three_host.probe_slot_state(port+i)[1]["osc"]["messages"] for i in range(2)]
    deltas = [x-y for x, y in zip(after, before)]
    report = dict(version=show["version"], driver=driver["version"], mix=driver["mix"], messages=deltas,
                  sha256=sha(movie), warmup=warmup, **check_motion(movie))
    assert min(deltas) > 0
    check_movie(movie, seconds * 30, [1280, 720], 30)
    run("ffmpeg", "-loglevel", "error", "-ss", 1, "-i", movie, "-frames:v", 1, movie.with_suffix(".png"))
    final = LOCAL/"check"/(f"{show['id']}-program.mp4" if pair else "magic-program.mp4")
    movie.replace(final)
    movie.with_suffix(".png").replace(final.with_suffix(".png"))
    save(final.with_suffix(".json"), report)
    print(report)


def check_slots(folder, sandbox, show):
    import three_host
    port = 19378
    args = [folder/"Runtime/MacOS/three-host", "--osc-port", "19377", "--duration-s", "180"]
    for i, slot in enumerate(show["slots"]):
        args += ["--slot", f"{slot.split(',')[0]},STUDIO_TEST_{i},{port+i}"]
    with subprocess.Popen(sandbox + args, cwd=folder) as host:
        try:
            for i in range(len(show["slots"])):
                state = three_host._wait_slot_live(port+i, 1, "ipc", timeout_s=30, pid=host.pid)
                assert state["host"]["pid"] == host.pid and state["syphon_name"] == f"STUDIO_TEST_{i}"
            samples = []
            for step, value in enumerate([0.1, 0.9]):
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                    for key in ("intensity", "level", "build", "bass"):
                        packet = (f"/vj/{key}".encode() + b"\0")
                        packet += bytes(-len(packet) % 4) + b",f\0\0" + struct.pack(">f", value)
                        sock.sendto(packet, ("127.0.0.1", 19377))
                row = []
                for i in range(len(show["slots"])):
                    png = LOCAL/f"check/{show['id']}-{step}-{i}.png"
                    data = json.loads(subprocess.check_output([three_host.PROBE_BIN, "grab", "--server",
                                      f"STUDIO_TEST_{i}", "--timeout", "4", "--out", png]))
                    assert (data["width"], data["height"]) == (1920, 1080)
                    assert data["app_name"] == "three-host" and data["full_mean_luma"] > 0.001
                    row.append([value for line in data["luma_grid_16x9"] for value in line])
                samples.append(row)
            for slot, a, b in zip(show["slots"], *samples):
                delta = sum(abs(x-y) for x, y in zip(a, b)) / len(a)
                print(f"{slot.split(',')[0]}: mean luma change {delta:.5f}")
                assert delta > 0.0005
            if "--magic" in sys.argv:
                magic_output(folder, show, port)
        finally:
            if host.poll() is None:
                host.terminate()


def check(source):
    check_root = LOCAL/"check"
    check_root.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=check_root) as tmp:
        folder = Path(tmp)/"Show copy & move"
        run("/bin/cp", "-cR", source, folder)
        excluded = [p for p in ROOT.iterdir() if p.name != "studio"] + [LOCAL/"build", LOCAL/"shows"]
        profile = "(version 1)(allow default)" + "".join(f'(deny file-read* (subpath "{p}"))' for p in excluded)
        sandbox = ["sandbox-exec", "-p", profile]
        launcher = [*sandbox, folder/LAUNCHER, "--verify"]
        show = read(folder/"show.json")
        run(*launcher, cwd=folder)
        validate_magic(folder/show["project"], PROJECTS[show["id"]]["group"])
        if show.get("blend"):
            check_blend(folder/show["blend"])
        if show["slots"]:
            if not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):
                raise ValueError("Run under tools/gpu_lock.py")
            check_slots(folder, sandbox, show)
        if show["xmlSize"]:
            output = subprocess.check_output([*launcher, "--resolve"], cwd=folder, text=True)
            resolved = Path(output.splitlines()[-1])
            root = mp.read(resolved)
            assert not mp.check(root, resolved.parent)
            assert all(Path(n.get("isfFilename")).is_relative_to(folder) for n in root.iter("Node") if n.get("isfFilename"))
            assert not mp.diff(mp.read(ROOT/PROJECTS[show["id"]]["file"]), root)
            resolved.unlink()
            resolved.parent.rmdir()
            print("Shader links resolve in the moved copy. The Magic graph matches.")
        target = next((name for name in show["files"] if name.endswith((".fs", ".mov", "/scene.js", ".exr", ".png"))), show["project"])
        path = folder/target
        moved = path.with_suffix(".away")
        path.rename(moved)
        for condition in ("Missing", "Changed"):
            result = subprocess.run(launcher, cwd=folder, capture_output=True, text=True)
            assert result.returncode and condition in result.stderr and target in result.stderr, result
            print(result.stderr.strip())
            path.write_bytes(b"incomplete")
        moved.replace(path)
        run(*launcher, cwd=folder)
        print("Restored copy passed. Original show was not changed.")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
