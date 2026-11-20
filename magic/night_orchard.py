"""Build the self-contained Magic router for Night Orchard. No module-folder setup."""
import argparse
import json
from pathlib import Path

import edm_analysis_magic as edm
import magicproj as mp

HERE = Path(__file__).resolve().parent
SHOW = HERE / "showcase"
SHADERS = SHOW / "shaders"
OUTPUT = SHOW / "Night Orchard.magic"
FAMILIES = (
    ("Disco Jungle", "PalmPress"),
    ("Dark Buildup", "PressureWorks"),
    ("Peak", "PeakPress"),
    ("Release", "ReleaseTides"),
)
# One column per physical strip: fader and the three knobs from top to bottom.
STRIPS = (
    (("Chapter", 0), ("AutoDirector", 0), ("FadeTime", 0.18), ("Structure", 0.5)),
    (("Opposite", 0), ("Shape", 0.5), ("Detail", 0.55), ("MotionSwing", 0.25)),
    (("React", 0.85), ("BassGain", 0.55), ("KickGain", 0.55), ("SnareGain", 0.55)),
    (("MotionSpeed", 0.50), ("HatGain", 0.55), ("EnergyGain", 0.50), ("WidthGain", 0.55)),
    (("Zoom", 0.5), ("CenterX", 0.5), ("CenterY", 0.5), ("Rotation", 0.5)),
    (("ZoneMix", 0), ("ZonePosition", 0.5), ("ZoneWidth", 0.36), ("ZoneAngle", 0.5)),
    (("Saturation", 0.5), ("BodyHue", 0), ("AccentHue", 0), ("ZoneHue", 0.09)),
    (("Contrast", 0.5), ("ZoneSoftness", 0.2), ("ZoneShape", 0), ("InkLift", 0)),
)
STRIP_FIRST_CC = (16, 20, 24, 28, 46, 50, 54, 58)
SURFACE = [(name, default, base + offset)
           for strip, base in zip(STRIPS, STRIP_FIRST_CC)
           for (name, default), offset in zip(strip, (3, 0, 1, 2))]
SURFACE.append(("MasterLight", 1, 62))
PROBE_INPUTS = ("Chapter", "Opposite", "MotionSpeed", "React")
PROBE_OUTPUTS = ("Vol", "BassDrive", "KickDrive", "SnareDrive", "HatDrive", "EnergyDrive",
                 "WidthDrive", "RouteIndex", "FaceMix", "TravelClock", "aBPM", "aConf", "bBuild", "bDrop", "bBreak")
FAMILY_PINS = {
    "motionClock": "TravelClock", "opposite": "FaceMix", "bodyHue": "BodyHue", "accentHue": "AccentHue",
    "detail": "Detail", "shape": "PrintShape", "bass": "BassDrive", "kick": "KickDrive", "snare": "SnareDrive",
    "hats": "HatDrive", "energy": "EnergyDrive", "width": "WidthDrive",
}
BUS_PINS = {name[0].lower() + name[1:]: name for name in (
    "Zoom", "CenterX", "CenterY", "Rotation", "ZoneMix", "ZonePosition", "ZoneWidth", "ZoneAngle", "ZoneSoftness",
    "ZoneShape", "ZoneHue", "Saturation", "Contrast", "InkLift", "MasterLight")}


def analysis_bank():
    """Reuse the measured EDM detector, retaining only the dependencies used in this show."""
    # A rolling upper-bass figure can outvote the kick in these sets. Weight
    # the sub more strongly for tempo acquisition; the art still gets both bands.
    tempo_input = edm.G("TC", "log(1 + 10*(L0 + R0 + 0.30*(L1 + R1)))")
    bank = [tempo_input if row[0] == "TC" else row for row in edm.base()] + edm.variant_a() + edm.variant_b()
    by_name = {row[0]: row for row in bank}
    needed = set()
    pending = ["Dt", "Clock", "Run", "Live", "Vol", "aBass", "aSub", "aKick", "aSnare", "aHat", "aHatLvl",
               "bEnergy", "aWidth", "aBeat", "aConf", "aBPM", "aBarPos", "aTick", "bBuild", "bDrop", "bBreak"]
    while pending:
        name = pending.pop()
        if name in needed:
            continue
        needed.add(name)
        for kind, arg in by_name[name][2]:
            if kind == "Expression":
                pending.extend(word for word in mp.expression_identifiers(arg) if word in by_name)
    return [row for row in bank if row[0] in needed]


def performance_signals(b, bridge):
    def signal(name, expr):
        b.glob(name, 0, "calc", [("Expression", expr)])

    for name, source, mods in analysis_bank():
        if bridge and source and source.startswith("audio:"):
            source = "osc:/orchard/input/" + name
        b.glob(name, edm.MANUAL.get(name, 0), source, mods)
    for target, gain, source in (
        ("BassDrive", "BassGain", "(0.6*aBass + 0.4*aSub)"),
        ("KickDrive", "KickGain", "max(aKick, 0.32*aBeat*aConf)"),
        ("SnareDrive", "SnareGain", "aSnare"), ("HatDrive", "HatGain", "(0.78*aHat + 0.22*aHatLvl)"),
        ("EnergyDrive", "EnergyGain", "bEnergy"), ("WidthDrive", "WidthGain", "aWidth"),
    ):
        signal(target, f"min(1, max(0, 2*{gain}*React*Live*{source}))")
    signal("PrintShape", "min(1, max(0, Shape + React*Structure*(0.22*bBuild + 0.17*bDrop - 0.16*bBreak)))")
    signal("TravelClock", "y + Dt*4*MotionSpeed*MotionSpeed*(1 + MotionSwing*KickDrive*0.8)")
    signal("FaceMix", "y + min(max(Opposite - y, -Dt*3), Dt*3)")
    # An opt-in phrase director. Latch the chapter between musical events and through silence.
    # The manual route always takes over as soon as AutoDirector is turned off.
    signal("AutoChapter", "if(AutoDirector < 0.5, round(3*Chapter), if(Live < 0.5 or Run < 8, y, "
           "if(bDrop > 0.85, 2, if(aTick > 0.5 and aBarPos == 0, "
           "if(bBuild > 0.28, 1, if(bBreak > 0.62, 3, y)), y))))")
    signal("RouteTarget", "if(AutoDirector < 0.5, round(3*min(1, max(0, Chapter))), AutoChapter)")
    # Load a new chapter only into the hidden deck. A request made during a fade
    # is picked up at the next endpoint. The two drawn scenes stay stable in between.
    signal("DeckA", "if(Crossfade >= 1 and ToDeckB > 0.5, RouteTarget, y)")
    signal("DeckB", "if(Crossfade <= 0 and ToDeckB < 0.5, RouteTarget, y)")
    signal("ToDeckB", "if(y < 0.5 and Crossfade <= 0 and DeckA != RouteTarget and DeckB == RouteTarget, 1, "
           "if(y > 0.5 and Crossfade >= 1 and DeckB != RouteTarget and DeckA == RouteTarget, 0, y))")
    signal("Crossfade", "var travel := Dt/(0.12 + 2*FadeTime); "
           "if(ToDeckB > 0.5, min(1, y + travel), max(0, y - travel))")
    signal("RouteIndex", "(1 - Crossfade)*DeckA + Crossfade*DeckB")


def shader(scene, stem, pins, inputs=()):
    path = SHADERS / (stem + ".fs")
    meta = json.loads(path.read_text().split("/*", 1)[1].split("*/", 1)[0])
    exposed = {item["NAME"]: item for item in meta["INPUTS"] if item["TYPE"] != "image"}
    if set(pins) != set(exposed):
        raise ValueError(f"{path.name}: shader and Magic inputs differ: {set(pins) ^ set(exposed)}")
    values = {}
    for name, source in pins.items():
        label = exposed[name].get("LABEL", name)
        values[label[:1].upper() + label[1:]] = ("global:" + source,)
    return scene.node(stem, values, inputs=inputs, isf=path)


def monitor(b):
    scene = b.scene("Soundcheck")
    draw = edm.Draw(scene)
    draw.text(-1.50, 0.82, "NIGHT ORCHARD   /   SOUNDCHECK", 3.0)
    for row, (label, name, hue) in enumerate((
        ("INPUT", "Vol", 0.5), ("BASS", "BassDrive", 0.12), ("KICK", "KickDrive", 0.05),
        ("SNARE", "SnareDrive", 0.08), ("HATS", "HatDrive", 0.16), ("ENERGY", "EnergyDrive", 0.30),
        ("STEREO", "WidthDrive", 0.53), ("BUILD", "bBuild", 0.67), ("DROP", "bDrop", 0.94),
        ("RELEASE", "bBreak", 0.80),
    )):
        y = 0.62 - row * 0.145
        draw.text(-1.50, y + 0.045, label, 1.9)
        draw.rect(-0.94, y, 2.38, 0.085, hue, 0.82, fill=name, horiz=True)
    scene.output(*draw.outs)


def build(*, probe=False, midimix=None, audio=None, device="BlackHole 2ch", probe_outputs=PROBE_OUTPUTS, bridge=False):
    b = mp.Builder(syphon="Night Orchard Rehearsal" if probe else "Night Orchard",
                   size=(1920, 1080), audio_device=device, osc_in=19346 if probe else 19345 if bridge else None)
    for name, default, _ in SURFACE:
        source = "osc:/orchard/" + name if probe and name in PROBE_INPUTS else None
        if midimix:
            # An untouched MIDI CC reads zero. Keep the authored preset until its first nonzero
            # move, then follow the entire physical range, including subsequent zeros.
            raw, touched = "CC" + name, "Touched" + name
            b.glob(name, default, "calc", [("Expression", f"if({touched} > 0.5, {raw}, {default})")])
        else:
            b.glob(name, default, source)
    if midimix:
        for name, _, _ in SURFACE:
            b.glob("CC" + name)
            b.glob("Touched" + name, 0, "calc", [("Expression", f"max(y, if(CC{name} > 0, 1, 0))")])
    performance_signals(b, bridge)
    master = b.scene("Night Orchard")
    router = b.scene("Chapter Router")
    chapters = []
    for title, stem in FAMILIES:
        scene = b.scene(title)
        scene.output(shader(scene, stem, FAMILY_PINS))
        chapters.append(scene)
    # The Mix shader shipped with Magic multiplies its FIRST input by Amount.
    # Keep each selector's nodes separate, so Magic can power off its hidden branch.
    decks = []
    for source, enabled in (("DeckB", "Crossfade > 0 or ToDeckB > 0.5 or RouteTarget != DeckA"),
                            ("DeckA", "Crossfade < 1 or ToDeckB < 0.5 or RouteTarget != DeckB")):
        decks.append(router.node("InputSelector", {"Input #": ("global:" + source,)},
                                 inputs=[router.scene_module(s) for s in chapters],
                                 power=("calc", [("Expression", f"if({enabled}, 1, 0)")])))
    mixed = router.node("Mix", {"Amount": ("global:Crossfade",)}, inputs=decks)
    router.output(mixed)
    master.output(shader(master, "OrchardPrint", BUS_PINS, [master.scene_module(router)]))
    monitor(b)
    if probe:
        tap = b.scene("Rehearsal meters")
        for name in probe_outputs:
            tap.output(tap.node("OSCSender", {"IP Addr.": "127.0.0.1", "Port": "19347",
                                              "Message": "/orchard/probe/" + name, "Value": ("global:" + name,)}))
        master.output(master.scene_module(tap))
    root = b.build()
    for s in mp.scenes(root):
        if s.get("name") in dict(FAMILIES):
            s.set("keepInGfxMem", "1")
    if midimix:
        root = mp.add_midi_in(root, midimix, channel=1, name="MIDImix")
        for name, _, cc in SURFACE:
            mp.set_source(root, mp.find_global(root, "CC" + name), f"midi:MIDImix:Control Change:{cc}")
    if audio:
        root = mp.add_audio(root, str(Path(audio).resolve()), source="Source 0", loop=True)
    return root


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("-o", "--out", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--midimix", nargs="?", const="MIDI Mix", metavar="DEVICE")
    mode.add_argument("--probe", action="store_true", help="dedicated rehearsal OSC input/output and Syphon name")
    audio_source = p.add_mutually_exclusive_group()
    audio_source.add_argument("--audio", type=Path, help="use a local stereo file in place of the live DJ feed")
    audio_source.add_argument("--bridge", action="store_true", help="receive raw bands from tools/orchard_audio_input.py")
    p.add_argument("--device", default="BlackHole 2ch", help="live stereo input in Magic")
    args = p.parse_args()
    root = build(probe=args.probe, midimix=args.midimix, audio=args.audio, device=args.device, bridge=args.bridge)
    suffix = (" MIDImix" if args.midimix else "") + (" Audio Bridge" if args.bridge else "")
    path = args.out or (Path("/tmp/night-orchard-rehearsal.magic") if args.probe else
                        SHOW / ("Night Orchard" + suffix + ".magic"))
    problems = mp.check(root, path.parent)
    if problems:
        p.exit(1, "\n".join(f"{level}: {message}" for level, message in problems) + "\n")
    mp.write(path, root)
    print(path)


if __name__ == "__main__":
    main()
