"""Record the eclipse drop with the production SOLO note through the local IAC CoreMIDI bus.

    .venv/bin/python tools/orchard_eclipse_midi.py

The camera and audio controls use the existing local rehearsal inputs. Only the button
uses the IAC Driver MagicBus. The production project is reopened at the end.
"""

import argparse
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import tempfile

from orchard_space_rehearsal import EDITION5, ROOT
import magicproj as mp
import night_orchard as show


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    production = EDITION5 / "Night Orchard V MIDImix Audio Bridge.magic"
    desk = mp.read(production)
    raw = mp.find_global(desk, "HoldTotality")
    mapping = mp.describe_source(raw, desk)
    if mapping != "midi:MIDImix:Note Velocity:27":
        raise ValueError(f"Unexpected SOLO mapping in production project: {mapping}")

    with tempfile.TemporaryDirectory(prefix="orchard-solo-") as tmp:
        folder = Path(tmp)
        binary = folder / "midisource"
        subprocess.run(
            [
                "swiftc",
                "-module-cache-path",
                str(Path(tempfile.gettempdir()) / "night-orchard-midi-modules"),
                str(ROOT / "tools/showcase_midi.swift"),
                "-o",
                str(binary),
            ],
            check=True,
        )
        pipe = folder / "button"
        os.mkfifo(pipe, mode=0o600)
        # Holding the read/write endpoint open allows several score gestures and
        # preflight checks to share a source before and after Magic opens.
        with os.fdopen(os.open(pipe, os.O_RDWR), "rb", buffering=0) as endpoint:
            sender = subprocess.Popen(
                [str(binary), "--iac"],
                stdin=endpoint,
                stdout=subprocess.PIPE,
                text=True,
            )
            try:
                if not select.select([sender.stdout], [], [], 12)[0]:
                    raise RuntimeError(
                        "Timed out creating the CoreMIDI rehearsal source"
                    )
                name = sender.stdout.readline().strip()
                if not name:
                    raise RuntimeError(
                        "CoreMIDI rehearsal source did not pass loopback"
                    )
                project = folder / "Eclipse SOLO MIDI rehearsal.magic"
                probe = mp.add_midi_in(
                    show.build(edition=5, probe=True, bridge=True),
                    name,
                    channel=1,
                    name="MIDImix",
                )
                mp.set_source(probe, mp.find_global(probe, "HoldTotality"), mapping)
                if issues := mp.check(probe, project.parent):
                    raise ValueError(issues)
                mp.write(project, probe)
                print(f"{name} — {mapping}", flush=True)
                loaded, windows = mp.load(project, timeout=50)
                if not loaded:
                    raise RuntimeError(
                        f"Magic did not load the rehearsal project: {windows}"
                    )
                try:
                    take = folder / "accepted"
                    take.mkdir()
                    local = folder / "music"
                    subprocess.run(
                        [
                            sys.executable,
                            str(ROOT / "tools/orchard_eclipse_drop.py"),
                            "--film",
                            str(project),
                            "--midi-pipe",
                            str(pipe),
                            "--out",
                            str(take),
                            "--local-audio",
                            str(local),
                        ],
                        check=True,
                    )
                    for source in take.iterdir():
                        shutil.move(source, out / source.name)
                    for source in local.iterdir():
                        shutil.move(
                            source,
                            EDITION5.parent / "review/local/edition5" / source.name,
                        )
                finally:
                    restored, windows = mp.load(production, timeout=50)
                    if not restored:
                        raise RuntimeError(
                            f"Magic did not reopen the production project: {windows}"
                        )
            finally:
                sender.terminate()
                sender.wait(timeout=5)
                sender.stdout.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=EDITION5 / "review")
    run(parser.parse_args().out)
