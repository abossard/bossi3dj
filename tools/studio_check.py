"""Run with python3 tools/gpu_lock.py run --owner studio -- python3 tools/studio_check.py SHOW_FOLDER."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import socket
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.build import LAUNCHER, run, validate_magic, check_blend
from studio.projects import LOCAL, PROJECTS, mp, read, save


def magic_output(folder, show, port):
    import three_host
    from studio.preview import check_motion

    if show["id"] != "synthetic" or not 1 < show["mix"] < 99:
        raise ValueError("Use a synthetic build with both scenes in the opening mix.")
    root = mp.read(folder/show["project"])
    root = mp.set_osc_in(mp.set_osc_target(root, "127.0.0.1", 19377), 19380)
    output = "STUDIO_TEST_MIX"
    root = mp.set_syphon(root, name=output)
    nodes = [node for node in mp.node_table(root) if node["plugin"] == "SyphonClient"]
    assert len(nodes) == 2
    for i, node in enumerate(nodes):
        root = mp.edit_param(root, node["scene"], node["id"], "Server", value=f"STUDIO_TEST_{i} - three-host")
    assert not mp.check(root)
    path = LOCAL/"check/Studio soundcheck.magic"
    mp.write(path, root)
    if subprocess.run(["pgrep", "-x", "Magic"], stdout=subprocess.DEVNULL).returncode != 1:
        raise ValueError("Magic is already open. No project was replaced.")
    before = [three_host.probe_slot_state(port+i)[1]["osc"]["messages"] for i in range(2)]
    print("Opening the test project in Magic", flush=True)
    opened, _ = mp.load(str(path))
    print("Magic editor title confirmed:", opened)
    movie = LOCAL/"check/magic-program.mp4"
    run("python3.13", "tools/syphon_record.py", "--app", "Magic", "--server", output,
        "--wall-clock", "--seconds", "12", "--size", "1280x720", "--fps", "30",
        "--hardware-h264", "--hardware-bitrate", "14M", "--vflip", "--out", movie)
    run(sys.executable, "magic/magicproj.py", "grab", "--server", output, "--out", movie.with_suffix(".png"))
    after = [three_host.probe_slot_state(port+i)[1]["osc"]["messages"] for i in range(2)]
    deltas = [x-y for x, y in zip(after, before)]
    report = dict(version=show["version"], mix=show["mix"], messages=deltas, **check_motion(movie))
    print(report)
    assert min(deltas) > 0
    save(movie.with_suffix(".json"), report)


def check_slots(folder, sandbox, show):
    import three_host
    port = 19378
    args = [folder/"Runtime/MacOS/three-host", "--osc-port", "19377", "--duration-s", "120"]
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
