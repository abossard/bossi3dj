"""Exercise Night Orchard's factory map through an ephemeral macOS MIDI source.

    .venv/bin/python tools/showcase_midi_check.py list
    .venv/bin/python tools/showcase_midi_check.py live --out /tmp/orchard-midi

For a cold test, close Magic first. Some builds scan MIDI endpoints at startup.
Live opens a separate Magic project, checks one unique CC value per control and
the return to zero, then captures master dimmer levels from its own Syphon server.
The source exists only while this check runs. Nothing is sent to hardware.
"""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "magic"))
sys.path.insert(0, str(ROOT / "osc"))
import magicproj
import night_orchard
from lab import parse_packet


def set_controls(sender, values):
    for name, _, cc in night_orchard.SURFACE:
        if name in values:
            sender.stdin.write(f"{cc} {values[name]}\n")
    sender.stdin.flush()


def readings(udp, requested, seconds=3):
    last = {}
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            packet, _ = udp.recvfrom(65535)
        except socket.timeout:
            continue
        for address, _, values, _ in parse_packet(packet):
            name = address.removeprefix("/orchard/probe/")
            if name in requested and values:
                last[name] = values[0]
        if all(abs(last.get(k, -2) - v / 127) < 0.004 for k, v in requested.items()):
            break
    return {name: {"cc_value": value, "received": last.get(name),
                   "passed": abs(last.get(name, -2) - value / 127) < 0.004}
            for name, value in requested.items()}


def live(sender, inputs, out):
    device = sender.stdout.readline().strip()
    if not device:
        raise RuntimeError("CoreMIDI source did not start")
    server = f"Night Orchard MIDI Check {os.getpid()}"
    out.mkdir(parents=True, exist_ok=True)
    names = [name for name, _, _ in night_orchard.SURFACE]
    report = {"virtual_input": device, "coremidi_loopback_passed": True,
              "available_before_check": inputs, "server": server}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
        udp.bind(("127.0.0.1", 0))
        udp.settimeout(0.2)
        root = night_orchard.build(probe=True, midimix=device, probe_outputs=names)
        root = magicproj.set_syphon(root, name=server)
        root = magicproj.set_osc_target(root, "127.0.0.1", udp.getsockname()[1])
        project = out / "Night Orchard MIDI Check.magic"
        problems = magicproj.check(root, project.parent)
        if problems:
            raise RuntimeError(problems)
        magicproj.write(project, root)
        subprocess.run(["open", "-a", magicproj.MAGIC_APP, str(project)], check=True)
        # Only this process's test project can publish the newly named server.
        sys.path.append(os.environ.get("SYPHON_PYTHONPATH", str(Path.home() / ".local/lib/python3.13/site-packages")))
        report["initial_frame"] = magicproj.grab("Magic", server, timeout=25)
        for phase, values in (
            ("distinct", {name: 19 + 3 * i for i, name in enumerate(names)}),
            ("zero", dict.fromkeys(names, 0)),
        ):
            set_controls(sender, values)
            report[phase] = readings(udp, values)
        # New Syphon clients receive the last complete frame. Leave two frame periods
        # plus processing headroom after each control batch before opening a client.
        time.sleep(0.35)
        report["dark_frame"] = magicproj.grab("Magic", server, str(out / "master-zero.png"))
        defaults = {name: round(value * 127) for name, value, _ in night_orchard.SURFACE}
        set_controls(sender, defaults)
        time.sleep(0.60)
        report["restored_frame"] = magicproj.grab("Magic", server, str(out / "master-full.png"))
    report["failed_controls"] = {phase: [name for name, r in report[phase].items() if not r["passed"]]
                                 for phase in ("distinct", "zero")}
    report["master_pixels_passed"] = (report["dark_frame"]["lit"] == 0
                                      and report["restored_frame"]["lit"] > 0.03)
    (out / "midi.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("failed_controls", "master_pixels_passed",
                                                  "dark_frame", "restored_frame")}, indent=2))
    return int(any(report["failed_controls"].values()) or not report["master_pixels_passed"])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["list", "live"])
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    if args.command == "live" and not args.out:
        p.error("live requires --out")
    with tempfile.TemporaryDirectory(prefix="orchard-midi-") as tmp:
        binary = Path(tmp) / "source"
        subprocess.run(["swiftc", "-module-cache-path", str(Path(tempfile.gettempdir()) / "night-orchard-midi-modules"),
                        str(Path(__file__).with_name("showcase_midi.swift")), "-o", str(binary)], check=True)
        inputs = subprocess.check_output([str(binary), "--list"], text=True).splitlines()
        if args.command == "list":
            print(json.dumps(inputs))
            return 0
        with subprocess.Popen([str(binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as sender:
            try:
                return live(sender, inputs, args.out.resolve())
            finally:
                sender.stdin.close()


if __name__ == "__main__":
    sys.exit(main())
