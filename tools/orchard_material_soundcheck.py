"""Play the local load and recoil in Magic and measure the native global readback."""

import json
from pathlib import Path
import socket
import tempfile

from orchard_dune_long_take import Desk
from orchard_space_rehearsal import EDITION5, send
import magicproj as mp
import night_orchard as show


class MaterialDesk(Desk):
    meters = (
        "RouteTarget",
        "RouteIndex",
        "MaterialOwner",
        "MaterialPressure",
        "MaterialVelocity",
        "MaterialRelease",
        "MaterialTip",
        "MaterialTail",
        "HoldTotality",
        "PrevHoldTotality",
        "Clock",
        "ClockPrev",
        "MaterialDepth",
        "PressureBassDrive",
        "ReleaseKickDrive",
        "MacroFocus",
        "ImmersionFocus",
        "StudyFader",
        "EclipseEffectivePhase",
    )


def check(path):
    root = show.build(
        edition=5,
        probe=True,
        bridge=True,
        probe_outputs=tuple(
            dict.fromkeys(
                (
                    *show.PROBE_OUTPUTS,
                    *(
                        k
                        for k in MaterialDesk.meters
                        if k
                        not in {
                            "RouteTarget",
                            "RouteIndex",
                            "HoldTotality",
                            "MaterialPressure",
                            "MaterialRelease",
                            "MacroFocus",
                            "ImmersionFocus",
                            "EclipseEffectivePhase",
                        }
                    ),
                )
            )
        ),
    )
    with (
        tempfile.TemporaryDirectory(prefix="orchard-materials-") as folder,
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp,
    ):
        udp.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 524288)
        udp.bind(("127.0.0.1", 19347))
        udp.setblocking(False)
        scene = Path(folder) / "Material load soundcheck.magic"
        mp.write(scene, root)
        production = EDITION5 / "Night Orchard V MIDImix Audio Bridge.magic"
        if not mp.load(scene, timeout=60)[0]:
            raise RuntimeError("Material instrument did not open in Magic")
        try:
            desk = MaterialDesk(udp)
            send(
                udp,
                Chapter=1 / 3,
                StudyFader=-1,
                EclipsePhase=-1,
                React=0,
                MotionSpeed=0,
            )
            desk.wait(1.6)
            send(udp, Chapter=2 / 3)
            desk.wait(1.4)
            report = {}
            for label, value, wait in (
                ("quiet", 0, 0.30),
                ("load", 1, 1.6),
                ("release", 0, 0.36),
                ("recovery", 0, 2.4),
            ):
                desk.history.clear()
                send(udp, **{"pad/HoldTotality": value})
                desk.wait(wait)
                report[label] = {
                    k: dict(
                        last=round(desk.last.get(k, 0), 4),
                        lo=round(min(desk.history[k], default=desk.last.get(k, 0)), 4),
                        hi=round(max(desk.history[k], default=desk.last.get(k, 0)), 4),
                    )
                    for k in MaterialDesk.meters
                }
                print(
                    label,
                    {
                        k: report[label][k]
                        for k in (
                            "HoldTotality",
                            "MaterialOwner",
                            "MaterialPressure",
                            "MaterialRelease",
                            "MaterialDepth",
                            "StudyFader",
                            "RouteIndex",
                        )
                    },
                    flush=True,
                )
            passed = (
                report["load"]["MaterialPressure"]["hi"] > 0.9
                and report["release"]["MaterialRelease"]["hi"] > 0.65
                and report["recovery"]["MaterialPressure"]["last"] < 0.01
                and report["recovery"]["MaterialRelease"]["last"] < 0.01
                and report["load"]["RouteIndex"]["last"] == 2
            )
            path.write_text(
                json.dumps(dict(passed=passed, stages=report), indent=2) + "\n"
            )
            if not passed:
                raise RuntimeError(
                    "Local material probe did not observe the held load and discharge"
                )
        finally:
            if not mp.load(production, timeout=60)[0]:
                raise RuntimeError("Production could not be restored")


def check_hardware_preset(preset):
    """Compare the AKAI editor's Load From Hardware response with the production XML."""
    raw = json.loads(preset.read_text())
    data = bytes.fromhex(raw["responseHex"])
    if (
        raw["endpoint"] != "MIDI Mix"
        or len(data) != 146
        or data[:7].hex() != "f047003167010a"
    ):
        raise ValueError("Expected a complete MIDImix hardware preset")
    project = mp.read(EDITION5 / "Night Orchard V MIDImix Audio Bridge.magic")
    # The AKAI editor serializes the three knobs of each strip, the eight
    # faders, the master fader, then three separate banks of eight buttons.
    knobs = [item[0] for strip in show.STRIPS for item in strip[1:]]
    faders = [strip[0][0] for strip in show.STRIPS] + ["MasterLight"]
    rows = []

    def add(name, global_name, kind, channel, number):
        wire = mp.describe_source(mp.find_global(project, global_name), project)
        rows.append(
            dict(
                control=name,
                global_name=global_name,
                channel=channel,
                number=number,
                project_binding=wire,
                matched=channel == 1 and wire == f"midi:MIDImix:{kind}:{number}",
            )
        )

    for idx, name in enumerate(knobs + faders):
        channel, cc = data[7 + 2 * idx : 9 + 2 * idx]
        add(name, "CC" + name, "Control Change", channel + 1, cc)
    note_names = list(show.instrument.NOTES)
    for idx, button in enumerate(raw["buttons"]):
        kind = "Note Velocity" if button["type"] == "note" else "Control Change"
        add(
            f"{button['row']} {button['column']}",
            note_names[idx],
            kind,
            button["channel"],
            button["number"],
        )
    if len(rows) != 49 or not all(row["matched"] for row in rows):
        raise ValueError([row for row in rows if not row["matched"]])
    result = dict(
        endpoint=raw["endpoint"],
        matched=len(rows),
        continuous=len(knobs + faders),
        programmable_buttons=len(raw["buttons"]),
        controls=rows,
        request=raw["requestHex"],
    )
    (EDITION5 / "review/instrument/MIDImix preset.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print(f"{len(rows)} controls matched the physical {raw['endpoint']} preset")


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--out", type=Path, default=EDITION5 / "review/instrument/Material gesture.json"
    )
    p.add_argument(
        "--preset",
        type=Path,
        help="compare JSON from showcase_midi.swift --read-preset with the production project",
    )
    args = p.parse_args()
    if args.preset:
        check_hardware_preset(args.preset)
    else:
        check(args.out)
