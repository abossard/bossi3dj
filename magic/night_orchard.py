"""Build the self-contained Magic router for Night Orchard. No module-folder setup."""
import argparse
import json
from pathlib import Path

import edm_analysis_magic as edm
import magicproj as mp
import orchard_instrument as instrument
import orchard_lantern as lantern
import orchard_lens as lens
import orchard_materials as materials
import orchard_retro as retro
import orchard_worlds as worlds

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
EDITION2 = SHOW / "edition2"
EDITION2_SHADERS = {
    "Disco Jungle": EDITION2 / "shaders" / "HeliconiaCut.fs",
    "Dark Buildup": EDITION2 / "shaders" / "QuarryHall.fs",
    "Peak": EDITION2 / "shaders" / "TorsionPress.fs",
    "Release": EDITION2 / "shaders" / "PelagicTides.fs",
}
EDITION3 = SHOW / "edition3"
EDITION3_SHADERS = {chapter: EDITION3 / "shaders" / path.name for chapter, path in EDITION2_SHADERS.items()}
EDITION4 = SHOW / "edition4"
BANKS = (
    ("Space Opera", ("Twin Suns", "Trench Run", "Hyperdrive", "Cloud City")),
    ("Orbital Astronomy", ("Ring Shepherd", "Solar Sail", "Singularity", "Magnetar")),
    ("Alien Biology", ("Mycelium Relay", "Reef Engine", "Glass Hive", "Spore Fleet")),
    ("Orbital Machines", ("Asteroid Foundry", "Gravity Loom", "Ion Choir", "Clockwork Eclipse")),
    ("Material Collisions", ("Lava Ballet", "Paper Comet", "Velvet Radar", "Porcelain Storm")),
    ("Night Orchard", tuple(title for title, _ in FAMILIES)),
)
SPACE_SCENES = {title: EDITION4 / "shaders" / (title.replace(" ", "") + ".fs")
                for _, titles in BANKS[:-1] for title in titles}
EDITION5 = SHOW / "edition5"
EDITION6 = SHOW / "edition6"
EDITION7 = lantern.EDITION
CINEMA_BANK = ("Outer Rim", ("Destroyer Passage", "Echo Sounding", "Dune Freight", "Occultation Station"))
CINEMA_SCENES = {title: EDITION5 / "shaders" / (title.replace(" ", "") + ".fs") for title in CINEMA_BANK[1]}
CINEMA_SCENES["Echo Sounding"] = EDITION5 / "shaders/EchoCrossing.fs"
COMPARISONS = {
    "echo": ("Echo Sounding", EDITION5 / "shaders/EchoSounding.fs"),
    "destroyer": ("Destroyer Passage", EDITION5 / "shaders/DestroyerPassageOriginal.fs"),
    "dune": ("Dune Freight", EDITION5 / "optics/DuneFreightValleyLens.fs"),
}
LASER_SCENES = {"Destroyer Passage", "Echo Sounding", "Dune Freight"}


def banks_for_edition(edition):
    if edition >= 6:
        return (CINEMA_BANK, *BANKS, retro.BANK)
    return (CINEMA_BANK, *BANKS) if edition >= 5 else BANKS


BANK_NOTES = {"BankLeft": 25, "BankRight": 26}
# Calibrated against the live 51% Syphon view. A dense source leaves more
# silhouette exposed, while the godray lattice needs help through the dark pipes.
ARCHIVE_BIAS = {"Cloud City": -0.55, "Porcelain Storm": -0.65, "Ion Choir": 0.60, "Lava Ballet": -0.24}
ARCHIVE_MATERIALS = {name: i for i, name in enumerate(
    ("Cloud City", "Paper Comet", "Ion Choir", "Solar Sail", "Mycelium Relay", "Ring Shepherd"), 1)}
SPACE_REVISIONS = {
    "Asteroid Foundry", "Mycelium Relay", "Trench Run", "Hyperdrive", "Twin Suns", "Cloud City",
    "Reef Engine", "Spore Fleet", "Gravity Loom", "Clockwork Eclipse",
}
ARCHIVE_REVISIONS = {"Gravity Loom", "Porcelain Storm", "Cloud City"}
MACRO_STUDIES = {
    "Disco Jungle": EDITION3 / "shaders/Drosera.fs",
    "Dark Buildup": EDITION3 / "shaders/Relief.fs",
    "Peak": EDITION3 / "shaders/FoldStage.fs",
    "Release": EDITION3 / "shaders/Aurelia.fs",
}
EDITIONS = {1: ("Night Orchard", SHOW), 2: ("Night Orchard II", EDITION2), 3: ("Night Orchard III", EDITION3),
            4: ("Night Orchard IV", EDITION4), 5: ("Night Orchard V", EDITION5),
            6: ("Night Orchard VI", EDITION6), 7: ("Night Orchard VII", EDITION7)}
BOTANICAL_PINS = {"stemBend": "StemBend", "tipBend": "TipBend",
                  "stemVelocity": "StemVelocity", "tipVelocity": "TipVelocity"}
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


def performance_signals(b, bridge, edition, probe=False):
    def signal(name, expr):
        b.glob(name, 0, "calc", [("Expression", expr)])

    for name, source, mods in analysis_bank():
        if bridge and source and source.startswith("audio:"):
            source = "osc:/orchard/input/" + name
            if edition >= 5:
                # Reject an invalid receiver sample before it can poison the long
                # energy average. Keep valid silence and every in-range reading.
                mods = [("Expression", "if(x >= 0 and x <= 1, x, y)"), *mods]
        b.glob(name, edm.MANUAL.get(name, 0), source, mods)
    for target, gain, source in (
        ("BassDrive", "BassGain", "(0.6*aBass + 0.4*aSub)"),
        ("KickDrive", "KickGain", "max(aKick, 0.32*aBeat*aConf)"),
        ("SnareDrive", "SnareGain", "aSnare"), ("HatDrive", "HatGain", "(0.78*aHat + 0.22*aHatLvl)"),
        ("EnergyDrive", "EnergyGain", "bEnergy"), ("WidthDrive", "WidthGain", "aWidth"),
    ):
        signal(target, f"min(1, max(0, 2*{gain}*React*Live*{source}))")
    signal("PrintShape", "min(1, max(0, Shape + React*Structure*(0.22*bBuild + 0.17*bDrop - 0.16*bBreak)))")
    signal("TravelClock", instrument.TRAVEL if edition >= 2 else
           "y + Dt*4*MotionSpeed*MotionSpeed*(1 + MotionSwing*KickDrive*0.8)")
    signal("FaceMix", "y + min(max(Opposite - y, -Dt*3), Dt*3)")
    if edition >= 3:
        # Use the last two-fifths of Strip 1's Structure knob to travel into the macro.
        # Opposite still reaches the lacquer and press, even with Structure at maximum.
        signal("StudyDepth", "var u := min(1,max(0,(Structure-0.58)/0.34)); u*u*(3-2*u)")
        if edition >= 5:
            b.glob("StudyFader", -1, "osc:/orchard/StudyFader" if probe else None)
        def study_mix(expression):
            return f"if(StudyFader>=0,min(1,StudyFader),{expression})" if edition >= 5 else expression
        signal("MacroFocus", "var v := min(1,max(0,(FaceMix-0.04)/0.48)); " + study_mix("StudyDepth*(1-v*v*(3-2*v))"))
        signal("ImmersionFocus", "var v := min(1,max(0,(FaceMix-0.52)/0.44)); " + study_mix("StudyDepth*v*v*(3-2*v)"))
    # An opt-in phrase director. Latch the chapter between musical events and through silence.
    # The manual route always takes over as soon as AutoDirector is turned off.
    signal("AutoChapter", "if(AutoDirector < 0.5, round(3*Chapter), if(Live < 0.5 or Run < 8, y, "
           "if(bDrop > 0.85, 2, if(aTick > 0.5 and aBarPos == 0, "
           "if(bBuild > 0.28, 1, if(bBreak > 0.62, 3, y)), y))))")
    slot = "if(AutoDirector < 0.5, round(3*min(1, max(0, Chapter))), AutoChapter)"
    signal("RouteTarget", ("4*BankIndex+" if edition >= 4 else "") + slot)
    # Load a new chapter only into the hidden deck. A request made during a fade
    # is picked up at the next endpoint. The two drawn scenes stay stable in between.
    signal("DeckA", "if(Crossfade >= 1 and ToDeckB > 0.5, RouteTarget, y)")
    signal("DeckB", "if(Crossfade <= 0 and ToDeckB < 0.5, RouteTarget, y)")
    signal("ToDeckB", "if(y < 0.5 and Crossfade <= 0 and DeckA != RouteTarget and DeckB == RouteTarget, 1, "
           "if(y > 0.5 and Crossfade >= 1 and DeckB != RouteTarget and DeckA == RouteTarget, 0, y))")
    signal("Crossfade", "var travel := Dt/(0.12 + 2*FadeTime); "
           "if(ToDeckB > 0.5, min(1, y + travel), max(0, y - travel))")
    signal("RouteIndex", "(1 - Crossfade)*DeckA + Crossfade*DeckB")


def botanical_springs():
    """Two coupled damped masses. Normalized velocity is physical velocity / natural frequency."""
    rows = [edm.G("StemDrive", "max(KickDrive,Blast)"), edm.G("PrevStemDrive", "StemDrive")]
    # A rising kick imparts momentum. The second mass is driven only by the first.
    # Solve velocity and position at the same implicit step, as all Magic Globals
    # observe the previous frame. This keeps the stiffness stable when frames run long.
    for part, omega, damping, target, impulse in (
            ("Stem", 11.0, 0.36, "0.20*BassDrive", "1.65*max(0,StemDrive-PrevStemDrive)"),
            ("Tip", 14.0, 0.32, "1.24*StemBend", "0")):
        x, v = part + "Bend", part + "Velocity"
        step = (f"var h := Dt*{omega}; var nv := ({v} + h*({target}-{x}) + {impulse})/"
                f"(1+{2*damping}*h+h*h); ")
        rows.append(edm.G(v, step + "if(HoldFreeze,y,min(1,max(-1,nv)))"))
        rows.append(edm.G(x, step + f"if(HoldFreeze,y,min(1,max(-1,{x}+h*min(1,max(-1,nv)))))"))
    return rows


def shader(scene, path, pins, inputs=(), power=None):
    meta = json.loads(path.read_text().split("/*", 1)[1].split("*/", 1)[0])
    exposed = {item["NAME"]: item for item in meta["INPUTS"] if item["TYPE"] != "image"}
    if set(pins) != set(exposed):
        raise ValueError(f"{path.name}: shader and Magic inputs differ: {set(pins) ^ set(exposed)}")
    values = {}
    for name, source in pins.items():
        label = exposed[name].get("LABEL", name)
        values[label[:1].upper() + label[1:]] = ("global:" + source,) if isinstance(source, str) else source
    return scene.node(path.stem, values, inputs=inputs, isf=path, power=power)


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


def instrument_monitor(b, edition=2):
    scene = b.scene("Performance Monitor")
    d = edm.Draw(scene)
    d.text(-1.55, 0.82, EDITIONS[edition][0].upper() + "   /   PERFORMANCE" if edition >= 4 else
           "NIGHT ORCHARD II   /   PERFORMANCE", 3)
    d.text(0.85, 0.63, "BPM", 2.4)
    bpm_lines = "\\\\".join(str(i) for i in range(60, 216))
    d.text(0.85, 0.44, bpm_lines, 5, 1, ("global:BeatSeconds", [("Expression", "round(60/max(0.28,x))-60")]))
    meters = (("BLAST","Blast"), ("SHARDS","Shards"), ("ECHO","Echo"), ("IRIS","IrisHit"),
              ("ORBIT","OrbitHit"), ("FLARE","Flare"), ("BEAT PHASE","InstrumentPhase"))
    for i, (label, name) in enumerate(meters):
        y = 0.57-i*0.18
        d.text(-1.55, y, label, 2.2)
        d.rect(-0.98, y-0.024, 1.42, 0.065, 0.08+i*0.065, 0.9, fill=name, horiz=True)
    for i, (label, name, expr) in enumerate((
            ("SYNC", "FreeSpeedMode", "1-0.9*x"), ("QUANTIZE", "QuantizeHits", "0.12+0.88*x"),
            ("TAP", "TapActive", "0.12+0.88*x"), ("ROLL", "HoldRoll", "0.12+0.88*x"),
            ("FREEZE", "HoldFreeze", "0.12+0.88*x"))):
        y = 0.18-i*0.18
        d.lamp(0.85, y, 0.10, 0.072, 0.10, name, expr)
        d.text(1.04, y+0.035, label, 2.1)
    scene.output(*d.outs)


def add_space_controls(b, probe, midimix, edition):
    """Bank keys fire on their leading edge. A dedicated fader can own any one scene."""
    for name in BANK_NOTES:
        b.glob(name, 0, "osc:/orchard/pad/" + name if probe and not midimix else None)
        b.glob("Prev" + name, 0, "calc", [("Expression", name)])
    count = len(banks_for_edition(edition))
    step = ("var n := y + if(BankRight > 0 and PrevBankRight <= 0,1,0) "
            "- if(BankLeft > 0 and PrevBankLeft <= 0,1,0); ")
    b.glob("BankIndex", 0, "calc", [("Expression", step + f"n-{count}*floor(n/{count})")])
    b.glob("ArchiveMix", 0, "osc:/orchard/ArchiveMix" if probe and not midimix else "global:InkLift")
    b.glob("ArchivePrintMix", 0, "calc", [("Expression", "y+min(max(min(1,max(0,ArchiveMix))-y,-Dt*4),Dt*4)")])
    b.glob("SpaceInkLift", 0)
    orchard = 4 * (count-2 if edition >= 6 else count-1)
    a, c = (f"Deck{deck}>={orchard}" for deck in ("A", "B"))
    if edition >= 6:
        a += f" and DeckA<{orchard+4}"
        c += f" and DeckB<{orchard+4}"
    b.glob("StageInkLift", 0, "calc", [("Expression",
           f"var w := (1-Crossfade)*if({a},1,0)+Crossfade*if({c},1,0); SpaceInkLift*(1-w)+InkLift*w")])
    for title in (SPACE_SCENES | (CINEMA_SCENES if edition >= 5 else {})):
        stem = title.replace(" ", "")
        # A manual -1 follows strip 2; a learned 0..1 input owns the entire sweep.
        b.glob(stem + "Fader", -1)
        target = f"if({stem}Fader < 0, FaceMix, min(1,{stem}Fader))"
        b.glob(stem + "Face", 0, "calc", [("Expression",
               f"var target := {target}; y + min(max(target-y,-Dt*3),Dt*3)")])


def bank_monitor(b, edition):
    banks = banks_for_edition(edition)
    scene = b.scene("Bank Monitor")
    d = edm.Draw(scene)
    d.text(-1.50, 0.81, EDITIONS[edition][0].upper(), 3)
    for row, (name, titles) in enumerate(banks):
        y = 0.56 - row * 0.20
        d.lamp(-1.5, y, 0.075, 0.075, 0.10, "BankIndex", f"if(x=={row},1,0.08)")
        d.text(-1.34, y + 0.035, name.upper(), 2)
    names = "\\\\".join(t for _, titles in banks for t in titles)
    d.text(0, 0.42, "SELECTED SCENE", 1.8)
    d.text(0, 0.24, names, 2.8, 1, ("global:RouteTarget",))
    scene.output(*d.outs)


def build(*, probe=False, midimix=None, audio=None, device="BlackHole 2ch", probe_outputs=PROBE_OUTPUTS,
          bridge=False, edition=1, comparison=None, short_worlds=False, dune_take=False):
    if dune_take and (edition != 5 or not probe or comparison or short_worlds or midimix):
        raise ValueError("The Dune take requires the Edition V OSC rehearsal")
    if short_worlds and (edition != 5 or not probe or comparison):
        raise ValueError("Short worlds require the standalone Edition V rehearsal")
    if comparison is not None and (edition != 5 or not probe or comparison not in COMPARISONS):
        raise ValueError("Comparison requires a named Edition V rehearsal")
    if edition not in EDITIONS:
        raise ValueError("Unknown Night Orchard edition")
    dune_camera = dune_take or comparison == "dune"
    syphon = "Night Orchard Echo Comparison" if comparison else "Night Orchard Rehearsal" if probe else "Night Orchard"
    if dune_camera:
        syphon = "Night Orchard Dune Comparison" if comparison else "Night Orchard Dune Long Take"
    b = mp.Builder(syphon=syphon,
                   size=(1920, 1080), audio_device=device, osc_in=19346 if probe else 19345 if bridge else None)
    probe_inputs = (*PROBE_INPUTS, "Structure") if edition >= 3 else PROBE_INPUTS
    if edition >= 5:
        probe_inputs = (*probe_inputs, "Zoom")
    if dune_camera or edition >= 6:
        probe_inputs = (*probe_inputs, "CenterX", "CenterY", "Rotation")
    for name, default, _ in SURFACE:
        source = "osc:/orchard/" + name if probe and name in probe_inputs else None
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
    if edition >= 2:
        instrument.add_buttons(b, osc=probe and not midimix)
        for name, source, mods in botanical_springs():
            b.glob(name, 0, source, mods)
    if edition >= 4:
        add_space_controls(b, probe, midimix, edition)
    performance_signals(b, bridge, edition, probe)
    master = b.scene(EDITIONS[edition][0])
    router = b.scene("Chapter Router")
    chapters = []
    def artwork(scene, path, pins, **kwargs):
        if edition >= 5:
            if path.parent != EDITION5 / "optics":
                path = lens.compile_lens(path, EDITION5 / "optics")
            pins = {**pins, **lens.PINS}
        return shader(scene, path, pins, **kwargs)

    def dune_pins(pins):
        prefix = "World" if short_worlds else "Dune"
        return {**pins, "motionClock": "DuneClock", "worldSeed": prefix+"SeedA",
                "worldSeedB": prefix+"SeedB", "worldMix": prefix+"Mix", "laserGain":"LaserDrive"}

    def focus_pass(scene, path, pins, power):
        color = artwork(scene, path, {**pins, "depthView": 0}, power=power)
        depth = artwork(scene, path, {**pins, "depthView": 1}, power=power)
        depth = scene.node("Resolution", {"Width": 960, "Height": 540, "Scale": 1}, inputs=[depth])
        return shader(scene, EDITION5 / "shaders/CinemaFocus.fs", {"aperture": "Aperture",
                      "focusPlane": "FocusPlane"}, [color, depth], power=power)

    def focused_artwork(scene, path, pins, enabled=None):
        # The 28-second simultaneous comparison uses one shared take clock on both sides.
        power = ("calc", [("Expression", f"if({enabled},1,0)")]) if enabled else None
        if comparison:
            return focus_pass(scene, path, {**pins, "worldSeed": "WorldSeed"}, power)
        lanes = []
        for lane in ("B", "A"):
            lane_power = (("calc", [("Expression", f"if({enabled},WorldPower{lane},0)")]) if enabled
                          else ("global:WorldPower" + lane,))
            lane_pins = {**pins, "worldSeed": "WorldSeed" + lane, "motionClock": "WorldClock" + lane}
            lanes.append(focus_pass(scene, path, lane_pins, lane_power))
        return scene.node("Mix", {"Amount": ("global:WorldMix",)}, inputs=lanes, power=power)

    if edition >= 5:
        b.glob("PracticalGlow", 0.72)
        b.glob("EclipsePhase", -1, "osc:/orchard/EclipsePhase" if probe else None)
        b.glob("WorldSeed", .37, "osc:/orchard/WorldSeed" if probe else None)
        worlds.add_globals(b, short=short_worlds)
        b.glob("ChromaticAberration", .26, "osc:/orchard/ChromaticAberration" if probe else None)
        # When the zone fader is closed, its knobs form a small camera/laser desk.
        # Latch each value so opening the zone (or turning its knobs there) leaves
        # the performing lens alone. MIDI Learn can replace any named source.
        for name, knob, default in (("FocusPlane", "ZonePosition", .50),
                                   ("Aperture", "ZoneWidth", .42), ("LaserLevel", "ZoneAngle", .62)):
            if midimix:
                latch = name + "PickedUp"
                b.glob(latch, 0, "calc", [("Expression", f"max(y,if(ZoneMix<0.015 and Touched{knob},1,0))")])
                b.glob(name, default, "calc", [("Expression",
                       f"if({latch}<0.5,{default},if(ZoneMix<0.015,CC{knob},y))")])
            else:
                b.glob(name, default, "osc:/orchard/"+name if probe else None)
        b.glob("LaserDrive", .62, "calc", [("Expression",
               "min(1,max(0,LaserLevel)+0.58*Flare+0.34*Blast)")])
        b.glob("EncounterFader", -1)
        b.glob("EncounterMix", 0, "calc", [("Expression",
               "var target := if(EncounterFader<0,min(1,max(0,(Structure-0.70)/0.26)),EncounterFader); "
               "y+min(max(target-y,-Dt*2),Dt*2)")])
        instrument.eclipse_controls(b, osc=probe and not midimix, comparison=comparison)
        materials.add_material_controls(b)
    if 5 <= edition <= 6:
        animal = b.scene("Bathyal Engine")
        animal_path = EDITION5 / "shaders/BathyalEngine.fs"
        animal.output(focused_artwork(animal, animal_path, {**materials.voiced_pins("Bathyal Engine", FAMILY_PINS),
                                                   "structure": "Structure", "instrumentMix": "ArchivePrintMix"}))
        for title, path in CINEMA_SCENES.items():
            scene = b.scene(title)
            pins = {**FAMILY_PINS, "opposite": title.replace(" ", "") + "Face", "structure": "Structure",
                    "instrumentMix": "ArchivePrintMix"}
            if not comparison:
                pins = materials.voiced_pins(title, pins)
            if title in LASER_SCENES:
                pins["laserGain"] = "LaserDrive"
            if title == "Destroyer Passage":
                pins["eclipsePhase"] = "EclipseEffectivePhase"
                fleet = focused_artwork(scene, path, pins, enabled="EncounterMix<1")
                visitor = scene.scene_module(animal, power=("calc", [("Expression", "if(EncounterMix>0,1,0)")]))
                scene.output(scene.node("Mix", {"Amount": ("global:EncounterMix",)}, inputs=[visitor, fleet]))
            elif title == "Dune Freight":
                # The accelerated freeze rehearsal injects its short terrain
                # schedule into the same shader. The vehicle always keeps its clock.
                landscape = {**dune_pins(pins), "routeSeed":"WorldSeed", "routeLap":"DuneLap"}
                scene.output(focus_pass(scene, path, landscape, None))
            else:
                scene.output(focused_artwork(scene, path, pins))
            chapters.append(scene)
    if 4 <= edition <= 6:
        for title, path in SPACE_SCENES.items():
            if edition >= 5 and title in SPACE_REVISIONS:
                path = EDITION5 / "shaders" / path.name
            scene = b.scene(title)
            pins = {**FAMILY_PINS, "opposite": path.stem + "Face", "structure": "Structure"}
            if edition >= 5:
                pins = materials.voiced_pins(title, pins)
            original = artwork(scene, path, pins, power=("calc", [("Expression", "if(ArchivePrintMix<1,1,0)")]))
            archive_dir = EDITION5 if edition >= 5 and title in ARCHIVE_REVISIONS else EDITION4
            paired = archive_dir / "archive" / (path.stem + "Archive.fs")
            library = artwork(scene, paired, pins, power=("calc", [("Expression", "if(ArchivePrintMix>0,1,0)")]))
            print_shader = EDITION4 / "shaders/ArchivePrint.fs"
            print_pins = {"archiveMix": "ArchivePrintMix", "archiveBias": ARCHIVE_BIAS.get(title, 0)}
            if edition >= 5 and title in ARCHIVE_MATERIALS:
                print_shader = EDITION5 / "shaders/ArchiveMaterial.fs"
                registered = ("motionClock", "opposite", "structure", "shape", "bass", "kick", "snare", "width")
                print_pins.update({k: pins[k] for k in registered}, **lens.PINS,
                                  routeMaterial=ARCHIVE_MATERIALS[title])
            scene.output(shader(scene, print_shader, print_pins, [original, library]))
            chapters.append(scene)
    for title, stem in (FAMILIES if edition <= 6 else ()):
        scene = b.scene(title)
        path = SHADERS / (stem + ".fs")
        if edition >= 2:
            path = (EDITION3_SHADERS if edition >= 3 else EDITION2_SHADERS)[title]
        if edition >= 5 and title in ("Disco Jungle", "Dark Buildup"):
            path = EDITION5 / "shaders" / path.name
        pins = {**FAMILY_PINS, **BOTANICAL_PINS} if edition >= 2 and title == "Disco Jungle" else FAMILY_PINS
        if edition >= 5:
            pins = materials.voiced_pins(title, pins)
        if edition >= 3:
            mix = "ImmersionFocus" if title == "Release" else "MacroFocus"
            wide = artwork(scene, path, pins, power=("calc", [("Expression", f"if({mix} < 1,1,0)")]))
            study = EDITION3 / "shaders/Fold.fs" if edition >= 5 and title == "Peak" else MACRO_STUDIES[title]
            if edition >= 5 and title in ("Dark Buildup", "Release"):
                study = EDITION5 / "shaders" / study.name
            macro = artwork(scene, study, pins,
                           power=("calc", [("Expression", f"if({mix} > 0,1,0)")]))
            if title == "Release":
                macro = scene.node("Resolution", {"Width": 1280, "Height": 720, "Scale": 1}, inputs=[macro])
            scene.output(scene.node("Mix", {"Amount": ("global:" + mix,)}, inputs=[macro, wide]))
        else:
            scene.output(artwork(scene, path, pins))
        chapters.append(scene)
    if edition == 6:
        retro.add_controls(b, first_route=len(chapters))
        for episode, title in enumerate(retro.BANK[1]):
            scene = b.scene(title)
            pins = retro.shader_pins(episode, FAMILY_PINS)
            scene.output(shader(scene, EDITION6 / "shaders/LanternRun.fs", pins))
            chapters.append(scene)
    if edition == 7:
        titles = tuple(title for _, bank in banks_for_edition(edition) for title in bank)
        if set(titles) | {"Bathyal Engine"} != lantern.ROUTES.keys():
            raise ValueError("Edition VII needs a Lantern renderer for every route and the Bathyal encounter")
        retro.add_controls(b, first_route=titles.index(retro.BANK[1][0]))
        lantern.add_controls(b, titles, probe=probe, midimix=midimix)

        def selected_view(scene, title, face, enabled="1"):
            path, pins = lantern.route_pins(title, FAMILY_PINS, face)
            original = title in retro.BANK[1]
            signature_enabled = enabled + (" and LanternUseOriginal==0" if original else "")
            native, world = [
                ("calc", [("Expression", f"if(({guard}) and LanternWorldView=={view},1,0)")])
                for view, guard in ((0, signature_enabled), (1, enabled))
            ]
            signature = shader(scene, path, pins, power=native)
            if original:
                original_power = ("calc", [("Expression", "if(LanternWorldView==0 and LanternUseOriginal==1,1,0)")])
                original_pins = retro.shader_pins(retro.BANK[1].index(title), FAMILY_PINS)
                kept = shader(scene, EDITION6 / "shaders/LanternRun.fs", original_pins, power=original_power)
                signature = scene.node("InputSelector", {"Input #": ("global:LanternUseOriginal",)},
                                       inputs=[signature, kept])
            alternate = shader(scene, EDITION7 / "shaders/LanternWorldViews.fs",
                               lantern.world_pins(title, FAMILY_PINS, face), power=world)
            return scene.node("InputSelector", {"Input #": ("global:LanternWorldView",)},
                              inputs=[signature, alternate])

        animal = b.scene("Bathyal Engine")
        animal.output(selected_view(animal, "Bathyal Engine", "FaceMix"))
        for title in titles:
            scene = b.scene(title)
            face = title.replace(" ", "") + "Face" if title in SPACE_SCENES or title in CINEMA_SCENES else "FaceMix"
            if title == "Destroyer Passage":
                subject = selected_view(scene, title, face, "EncounterMix<1")
                visitor = scene.scene_module(animal, power=("calc", [("Expression", "if(EncounterMix>0,1,0)")]))
                scene.output(scene.node("Mix", {"Amount": ("global:EncounterMix",)}, inputs=[visitor, subject]))
            else:
                scene.output(selected_view(scene, title, face))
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
    finish = EDITION2 / "shaders" / "OrchardStage.fs" if edition >= 2 else SHADERS / "OrchardPrint.fs"
    finish_pins = {**BUS_PINS, **instrument.STAGE_PINS} if edition >= 2 else BUS_PINS
    if edition >= 4:
        finish_pins["inkLift"] = "StageInkLift"
    if edition >= 5:
        # The lens already ran on each generator, including both sides of a cut.
        finish_pins = {**finish_pins, "zoom": 0.5, "centerX": 0.5, "centerY": 0.5, "rotation": 0.5}

    if edition == 6:
        finish_pins = {
            pin: "Program" + source if source in retro.OPTICAL_CONTROLS else source
            for pin, source in finish_pins.items()
        }
    if edition == 7:
        # Light and impact live in the worlds. The final pass only grades and locks the raster.
        finish_pins = {pin: 0 if source in retro.OPTICAL_CONTROLS else source
                       for pin, source in finish_pins.items()}

    def finish_image(stage, revised=True):
        if 5 <= edition <= 6:
            stage = shader(master, EDITION5 / "shaders/PracticalBloom.fs",
                           {"gain": "ProgramPracticalGlow" if edition >= 6 else "PracticalGlow",
                            "pulse": "ProgramFlare" if edition >= 6 else "Flare"}, [stage])
            if revised:
                stage = shader(master, EDITION5 / "shaders/SpectralGlass.fs",
                               {"aberration": "ProgramChromaticAberration" if edition >= 6 else "ChromaticAberration",
                                "aperture": "ProgramAperture" if edition >= 6 else "Aperture"}, [stage])
        image = shader(master, finish, finish_pins, [stage])
        if edition == 7:
            image = shader(master, EDITION7 / "shaders/LanternMiniature.fs",
                           {"amount": "LanternProgramMiniature", "focus": "FocusPlane",
                            "worldView": "LanternWorldView", "bloom": "LanternFlare"}, [image])
        if edition >= 6:
            image = shader(master, EDITION6 / "shaders/RetroGridFinish.fs",
                           {"retroMix": "LanternSignatureGrid" if edition == 7 else "RetroMix"}, [image])
        return image

    if comparison:
        title, original_path = COMPARISONS[comparison]
        pins = {**FAMILY_PINS, "opposite": title.replace(" ", "")+"Face", "structure": "Structure",
                "instrumentMix": "ArchivePrintMix"}
        if comparison == "dune":
            previous = focus_pass(master, original_path, dune_pins(pins), None)
        else:
            previous = artwork(master, original_path, pins)
        current = master.scene_module(chapters[CINEMA_BANK[1].index(title)])
        images = [finish_image(previous, revised=comparison == "dune"), finish_image(current)]
        # Each branch sees a complete 16:9 camera, then occupies one 960x540 panel.
        images = [master.node("Resolution", {"Width": 960, "Height": 540, "Scale": 1}, inputs=[node])
                  for node in images]
        master.output(shader(master, EDITION5 / "shaders/ComparisonPair.fs", {}, images))
    else:
        master.output(finish_image(master.scene_module(router)))
    monitor(b)
    if edition >= 2:
        instrument_monitor(b, edition)
    if edition >= 4:
        bank_monitor(b, edition)
    if probe:
        tap = b.scene("Rehearsal meters")
        outputs = list(probe_outputs)
        if edition >= 2:
            outputs.extend(n for n in instrument.PROBE_OUTPUTS if n not in outputs)
            outputs.extend(BOTANICAL_PINS.values())
            if midimix:
                outputs.append("HitSupernova")
        if edition >= 3:
            outputs.extend(("Structure", "MacroFocus", "ImmersionFocus"))
        if edition >= 4:
            outputs.extend(("BankIndex", "RouteTarget", "ArchivePrintMix"))
        if edition >= 5:
            outputs.extend(("Zoom", "EncounterMix", "LaserLevel", "LaserDrive", "Aperture", "FocusPlane", "WorldSeed",
                            "EclipsePhase", "HoldTotality", "EclipseEffectivePhase", "MaterialPressure", "MaterialRelease"))
            if not comparison:
                outputs.extend(("WorldClockA", "WorldClockB", "WorldSeedA", "WorldSeedB",
                                "WorldMix", "WorldPowerA", "WorldPowerB", "HoldFreeze"))
            if dune_camera:
                outputs.extend(("DuneClock", "DuneLap", "DuneMix", "DuneSeedA", "DuneSeedB", "CenterX", "CenterY", "Rotation"))
        if edition >= 6:
            outputs.extend(name for name in retro.METERS if name not in outputs)
        if edition == 7:
            outputs.extend(lantern.PROBE_OUTPUTS)
        for name in outputs:
            tap.output(tap.node("OSCSender", {"IP Addr.": "127.0.0.1", "Port": "19347",
                                              "Message": "/orchard/probe/" + name, "Value": ("global:" + name,)}))
        master.output(master.scene_module(tap))
    root = b.build()
    warm_scenes = set(dict(FAMILIES))
    if edition >= 4:
        warm_scenes.update(SPACE_SCENES)
    if edition >= 5:
        warm_scenes.update((*CINEMA_SCENES, "Bathyal Engine"))
    if edition >= 6:
        warm_scenes.update(retro.BANK[1])
    for scene in mp.scenes(root):
        if scene.get("name") in warm_scenes:
            scene.set("keepInGfxMem", "1")
    if midimix:
        root = mp.add_midi_in(root, midimix, channel=1, name="MIDImix")
        for name, _, cc in SURFACE:
            mp.set_source(root, mp.find_global(root, "CC" + name), f"midi:MIDImix:Control Change:{cc}")
        if edition >= 2:
            for name, note in instrument.NOTES.items():
                mp.set_source(root, mp.find_global(root, name), f"midi:MIDImix:Note Velocity:{note}")
        if edition >= 4:
            for name, note in BANK_NOTES.items():
                mp.set_source(root, mp.find_global(root, name), f"midi:MIDImix:Note Velocity:{note}")
        if edition >= 5:
            mp.set_source(root, mp.find_global(root, "HoldTotality"),
                          f"midi:MIDImix:Note Velocity:{instrument.TOTALITY_NOTE}")
    if audio:
        root = mp.add_audio(root, str(Path(audio).resolve()), source="Source 0", loop=True)
    return root


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("-o", "--out", type=Path)
    p.add_argument("--midimix", nargs="?", const="MIDI Mix", metavar="DEVICE")
    p.add_argument("--probe", action="store_true", help="dedicated rehearsal OSC output and Syphon name; "
                   "combine with --midimix to measure the hardware, or omit it for scripted OSC gestures")
    audio_source = p.add_mutually_exclusive_group()
    audio_source.add_argument("--audio", type=Path, help="use a local stereo file in place of the live DJ feed")
    audio_source.add_argument("--bridge", action="store_true", help="receive raw bands from tools/orchard_audio_input.py")
    p.add_argument("--device", default="BlackHole 2ch", help="live stereo input in Magic")
    p.add_argument("--edition", type=int, choices=EDITIONS, default=1, help="artwork edition")
    p.add_argument("--compare", choices=COMPARISONS, help="two simultaneous images from a shared Edition V probe")
    p.add_argument("--short-worlds", action="store_true", help="accelerate location handoffs in the Edition V rehearsal")
    p.add_argument("--dune-take", action="store_true", help="use a dedicated Syphon output and monitor the Dune camera and landscape")
    args = p.parse_args()
    root = build(probe=args.probe, midimix=args.midimix, audio=args.audio, device=args.device, bridge=args.bridge,
                 edition=args.edition, comparison=args.compare, short_worlds=args.short_worlds, dune_take=args.dune_take)
    suffix = (" MIDImix" if args.midimix else "") + (" Audio Bridge" if args.bridge else "")
    title, directory = EDITIONS[args.edition]
    default_project = directory / (title + suffix + ".magic")
    path = args.out or (Path("/tmp/night-orchard-rehearsal.magic") if args.probe else
                        default_project)
    problems = mp.check(root, path.parent)
    if problems:
        p.exit(1, "\n".join(f"{level}: {message}" for level, message in problems) + "\n")
    mp.write(path, root)
    print(path)


if __name__ == "__main__":
    main()
