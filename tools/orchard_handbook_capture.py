"""Capture the mapped Night Orchard controls on the real Magic program output."""

import argparse
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import shutil
import tempfile
import time

import numpy as np

from orchard_dune_long_take import Desk, capture
from orchard_instrument_atlas import digest, production_render_hash
from orchard_instrument_rehearsal import open_publisher
from orchard_space_rehearsal import FPS, RATE
from showcase_rehearsal import send
import magicproj as mp
import night_orchard as show
import orchard_instrument as instrument

PRODUCTION = show.EDITION6 / "Night Orchard VI MIDImix Audio Bridge.magic"
REVIEW = show.EDITION6 / "review"
TAKE = REVIEW / "Control performance.mp4"
RECEIPT = REVIEW / "Control performance.json"
RETAKE = REVIEW / "Control retake.mp4"
RETAKE_RECEIPT = REVIEW / "Control retake.json"
SIZE = (640, 360)
WINDOW = 5
CHANGE = 2.16
BANKS = show.banks_for_edition(6)
ROUTES = {scene: (bank, slot) for bank, (_, names) in enumerate(BANKS) for slot, scene in enumerate(names)}
NAMED = {
    "PracticalGlow": .72, "ChromaticAberration": .26, "MaterialDepth": 1,
    "StudyFader": -1, "EncounterFader": -1, "EclipsePhase": -1, "WorldSeed": .37, "SpaceInkLift": 0,
}
RAW = dict((name, (default, cc)) for name, default, cc in show.SURFACE)
PADS = {*instrument.NOTES, *show.BANK_NOTES, "HoldTotality"}
DEFAULTS = {name: default for name, (default, _) in RAW.items()}
DEFAULTS.update(NAMED, HandbookDrop=0, MotionSpeed=.48, React=.82, Structure=.47, Opposite=.33)


@dataclass
class Demo:
    name: str
    scene: str
    labels: tuple[str, str]
    before: dict = field(default_factory=dict)
    after: dict = field(default_factory=dict)
    pulses: tuple = ()
    meter: str | None = None


def sweep(name, scene, low, high, *labels, scene_controls=None, meter=None, binding=None, pulses=()):
    binding = binding or name
    return Demo(name, scene, labels or (str(low), str(high)),
                {**(scene_controls or {}), binding: low}, {binding: high}, pulses, meter)


def gestures(name, scene, *labels, before=None, after=None, meter=None, pulses=()):
    return Demo(name, scene, labels or ("Before", "Pressed"), before or {}, after or {},
                pulses or ((CHANGE, name, .18),), meter or name)


def demos():
    peak, echo, dune, destroyer = "Peak", "Echo Sounding", "Dune Freight", "Destroyer Passage"
    disco, release, fair, twin = "Disco Jungle", "Release", "Lantern Fair", "Twin Suns"
    zone = dict(ZoneMix=.92, ZoneHue=.57, ZoneWidth=.24, ZonePosition=.46)
    return (
        sweep("Zoom", dune, .16, .78, "Wide terrain", "Close view", scene_controls={"Opposite": .10}),
        sweep("CenterX", dune, .30, .71, "Pan left", "Pan right"),
        sweep("CenterY", echo, .28, .73, "Pan down", "Pan up"),
        sweep("Rotation", echo, .43, .56, "Tilt left", "Tilt right"),
        sweep("React", echo, .001, 1, "Reactive input closed", "Live reaction"),
        sweep("BassGain", echo, .02, 1, "Soft bass", "Full bass", meter="BassDrive"),
        sweep("KickGain", peak, .02, 1, "Soft kick", "Full kick", meter="KickDrive"),
        sweep("SnareGain", peak, .02, 1, "Soft snare", "Full snare", meter="SnareDrive"),
        sweep("HatGain", release, .02, 1, "Soft hats", "Full hats", meter="HatDrive",
              scene_controls={"Opposite": .86, "Structure": .87}),
        sweep("EnergyGain", "Asteroid Foundry", .02, 1, "Low energy", "Full energy", meter="EnergyDrive"),
        sweep("WidthGain", destroyer, .02, 1, "Narrow response", "Full stereo-width response", meter="WidthDrive"),
        sweep("Opposite", fair, .03, .99, "Storybook fair", "Fair before dawn"),
        sweep("Structure", disco, .44, .94, "Heliconia", "Drosera study",
              scene_controls={"Opposite": .02}, meter="MacroFocus"),
        sweep("Shape", "Porcelain Storm", .11, .92, "Tighter form", "Open form"),
        sweep("Detail", disco, .08, .98, "Broad features", "Fine features",
              scene_controls={"Opposite": .08}),
        sweep("MotionSwing", fair, .02, .98, "Steady tempo", "Accented steps"),
        sweep("MotionSpeed", fair, .20, .79, "Slow scroll", "Fast scroll"),
        sweep("ZoneMix", peak, .02, .94, "Original colour", "Colour in the zone", scene_controls=zone),
        sweep("ZonePosition", peak, .23, .73, "Zone to the left", "Zone to the right", scene_controls=zone),
        sweep("ZoneWidth", peak, .13, .68, "Narrow zone", "Wide zone", scene_controls=zone),
        sweep("ZoneAngle", peak, .22, .62, "Sloping zone", "Across the frame", scene_controls=zone),
        sweep("ZoneSoftness", peak, .012, .99, "Hard edge", "Feathered edge", scene_controls=zone),
        sweep("ZoneShape", peak, .02, .99, "Strip", "Spot", scene_controls={**zone, "ZoneWidth": .34}),
        sweep("ZoneHue", peak, .14, .60, "Warm light", "Blue light", scene_controls=zone),
        sweep("Saturation", "Ring Shepherd", .02, .91, "Monochrome", "Rich colour"),
        sweep("BodyHue", disco, .02, .61, "Cool canopy", "Warm canopy",
              scene_controls={"Opposite": .04}),
        sweep("AccentHue", "Magnetar", .06, .60, "Amber accent", "Blue accent"),
        sweep("Contrast", "Briar Causeway", .09, .86, "Soft tones", "Deeper contrast"),
        sweep("InkLift", "Cloud City", .001, .96, "City deck", "Brown Smoke archive", meter="ArchivePrintMix"),
        sweep("MasterLight", peak, 1, .18, "Full output", "Dimmed output"),
        sweep("Chapter", disco, .001, .66, "Disco Jungle", "Peak", meter="RouteIndex"),
        gestures("FadeTime", disco, "Fast chapter cut", "Slow chapter cut",
                 before={"FadeTime": .02, "Chapter": .001}, after={"FadeTime": .94, "Chapter": .001},
                 pulses=((1.08, "@Chapter", 1/3), (1.85, "@Chapter", 0), (2.36, "@Chapter", 1/3)),
                 meter="Crossfade"),
        gestures("AutoDirector", "Trench Run", "Manual chapter", "Follow a drop cue",
                 before={"AutoDirector": .001, "Chapter": 1/3},
                 after={"AutoDirector": .98}, pulses=((2.53, "@HandbookDrop", 1),),
                 meter="RouteIndex"),
        gestures("HitBlast", peak, "Before", "Shock front", meter="Blast"),
        gestures("HitShards", peak, "Before", "Prism fragments", meter="Shards"),
        gestures("HitEcho", peak, "Before", "Three staggered exposures", meter="Echo"),
        gestures("HitIris", peak, "Before", "Folding aperture", meter="IrisHit"),
        gestures("HitOrbit", peak, "Before", "Twist", meter="OrbitHit"),
        gestures("HitFlare", peak, "Before", "Travelling light slit", meter="Flare"),
        gestures("HitSupernova", peak, "Before", "Compound burst", meter="EnvSupernova"),
        gestures("ClearHits", peak, "Active Supernova", "After Clear",
                 pulses=((.98, "HitSupernova", .16), (CHANGE, "ClearHits", .16)), meter="EnvSupernova"),
        gestures("HalfRate", fair, "Normal rate", "Half rate", meter="RateFactor"),
        gestures("NormalRate", fair, "Half rate", "Normal rate",
                 pulses=((.28, "HalfRate", .16), (CHANGE, "NormalRate", .16)), meter="RateFactor"),
        gestures("DoubleRate", fair, "Normal rate", "Double rate", meter="RateFactor"),
        gestures("ToggleBeatSync", fair, "Beat clock", "Free clock", meter="FreeSpeedMode",
                 pulses=((CHANGE, "ToggleBeatSync", .16), (4.68, "ToggleBeatSync", .14))),
        gestures("ToggleQuantize", peak, "Immediate hit", "Hit on the beat",
                 pulses=((1.16, "HitBlast", .14), (CHANGE, "ToggleQuantize", .16),
                         (2.65, "HitBlast", .15), (4.70, "ToggleQuantize", .12)), meter="QuantizeHits"),
        gestures("HoldRoll", peak, "One hit", "Repeating half-beat hits",
                 pulses=((1.20, "HitShards", .14), (CHANGE, "HoldRoll", 2.17)), meter="HoldRoll"),
        gestures("TapTempo", fair, "Detected timing", "Three taps set the tempo",
                 pulses=((2.24, "TapTempo", .11), (2.56, "TapTempo", .11), (2.88, "TapTempo", .11)),
                 meter="BeatSeconds"),
        gestures("HoldFreeze", fair, "Scrolling", "Freeze held",
                 pulses=((CHANGE, "HoldFreeze", 2.12),), meter="HoldFreeze"),
        gestures("BankLeft", destroyer, "Outer Rim", "Lantern Run",
                 pulses=((CHANGE, "BankLeft", .20),), meter="BankIndex"),
        gestures("BankRight", destroyer, "Outer Rim", "Space Opera",
                 pulses=((CHANGE, "BankRight", .20),), meter="BankIndex"),
        gestures("HoldTotality", destroyer, "Open solar disc", "Hold totality, then release",
                 before={"EclipsePhase": .82, "Opposite": .08},
                 pulses=((CHANGE, "HoldTotality", 1.04),), meter="EclipseEffectivePhase"),
        sweep("PracticalGlow", echo, .015, .99, "Small hot edges", "Optical bloom"),
        sweep("ChromaticAberration", dune, .015, .99, "Registered edges", "Chromatic split"),
        sweep("FocusPlane", echo, .16, .86, "Near focus", "Far focus",
              scene_controls={"ZoneMix": 0, "ZoneWidth": .85}, binding="ZonePosition"),
        sweep("Aperture", dune, .04, .96, "Deep focus", "Shallower focus",
              scene_controls={"ZoneMix": 0, "ZonePosition": .33}, binding="ZoneWidth"),
        sweep("LaserLevel", echo, .02, 1, "Faint sweep", "Bright search beam",
              scene_controls={"ZoneMix": 0}, binding="ZoneAngle", meter="LaserLevel"),
        sweep("MaterialDepth", "Gravity Loom", .06, .97, "Lower SOLO pressure", "Higher SOLO pressure",
              scene_controls={"Opposite": .95}, pulses=((1.27, "HoldTotality", 2.86),), meter="MaterialPressure"),
        sweep("StudyFader", disco, .01, 1, "Wide flower", "Macro locked",
              scene_controls={"Opposite": .08}, meter="MacroFocus"),
        sweep("EncounterFader", destroyer, .01, 1, "Fleet", "Bathyal Engine",
              scene_controls={"Opposite": .08}, meter="EncounterMix"),
        sweep("EclipsePhase", destroyer, .13, .50, "Sun visible", "Manual totality"),
        sweep("WorldSeed", dune, .21, .76, "Terrain seed 0.21", "Terrain seed 0.76",
              scene_controls={"Zoom": .18, "Opposite": .07}, meter="WorldSeed"),
        sweep("ArchiveMix", "Reef Engine", .001, .99, "Original reef", "Synesthesia archive",
              binding="InkLift", meter="ArchivePrintMix"),
        sweep("SpaceInkLift", "Singularity", .01, .98, "Black floor", "Lifted shadows"),
    )


def control_address(name):
    if name in RAW:
        return "handbook/CC" + name
    if name in PADS:
        return "pad/" + name
    return "handbook/" + name


def write_controls(udp, values):
    send(udp, **{control_address(name): value for name, value in values.items()})


def meter_names(cases):
    return tuple(dict.fromkeys((
        "RouteIndex", "BankIndex", "Crossfade", "TravelClock", "Vol", "Live",
        "KickDrive", "BeatSeconds", "HoldFreeze", "RetroMix",
        *(case.meter or case.name for case in cases),
    )))


def make_probe(cases):
    root = show.build(edition=6, probe=True, bridge=True, midimix="MIDI Mix",
                      probe_outputs=meter_names(cases))
    root = mp.add_global(root, "HandbookDrop", source="osc:/orchard/handbook/HandbookDrop")
    drop = mp.find_global(root, "bDrop")
    drop.find("ValueOperators").append(mp.op_element("Expression", "if(HandbookDrop>0.5,1,x)"))
    for name in (*RAW, *PADS, *NAMED):
        target = "CC" + name if name in RAW else name
        mp.set_source(root, mp.find_global(root, target), "osc:/orchard/" + control_address(name))
    return root


def bank_change(current, wanted):
    right = (wanted-current) % len(BANKS)
    if right <= len(BANKS)//2:
        return "BankRight", right
    return "BankLeft", len(BANKS)-right


def reference_values(case):
    _, slot = ROUTES[case.scene]
    base = {**DEFAULTS, "Chapter": slot/3, **case.before}
    return base


class ControlDesk(Desk):
    def step_bank(self, wanted):
        current = round(self.last.get("BankIndex", 0))
        name, steps = bank_change(current, wanted)
        for _ in range(steps):
            write_controls(self.udp, {name: 1})
            self.wait(.10)
            write_controls(self.udp, {name: 0})
            self.wait(.10)

    def choose(self, title):
        bank, slot = ROUTES[title]
        self.step_bank(bank)
        write_controls(self.udp, {"Chapter": slot/3})
        deadline = time.monotonic()+8
        while time.monotonic()<deadline:
            self.wait(.12)
            if abs(self.last.get("RouteIndex", -1)-4*bank-slot)<.001:
                return
        raise RuntimeError(f"Control demonstration could not select {title}: {self.last.get('RouteIndex')}")

    def prepare(self):
        write_controls(self.udp, {name: .005 for name in RAW})
        self.wait(.22)
        write_controls(self.udp, {**DEFAULTS, "MotionSpeed": 0})
        # OSC feedback sends changes only. Visit a different route first so
        # even the default route can produce a measured return to zero.
        self.choose("Echo Sounding")
        self.choose("Destroyer Passage")
        names = dict.fromkeys(case.scene for case in self.cases)
        for title in sorted(names, key=ROUTES.get):
            self.choose(title)
        self.choose(self.cases[0].scene)
        self.wait(.40)


def schedule(cases):
    events = []
    current = ROUTES[cases[0].scene][0]
    for index, case in enumerate(cases):
        begin = index*WINDOW
        wanted, _ = ROUTES[case.scene]
        bank_pad, steps = bank_change(current, wanted)
        # Logical input writes only. The real router still owns both decks.
        events.append((begin, reference_values(case)))
        events.append((begin+.04, {"ClearHits": 1}))
        events.append((begin+.16, {"ClearHits": 0}))
        for i in range(steps):
            events.extend(((begin+.04+.15*i, {bank_pad: 1}),
                           (begin+.115+.15*i, {bank_pad: 0})))
        events.append((begin+CHANGE, case.after))
        for seconds, name, length in case.pulses:
            if name.startswith("@"):
                events.append((begin+seconds, {name[1:]: length}))
            else:
                events.extend(((begin+seconds, {name: 1}),
                               (begin+seconds+length, {name: 0})))
        if case.name in ("HalfRate", "DoubleRate"):
            events.extend(((begin+4.65, {"NormalRate": 1}), (begin+4.82, {"NormalRate": 0})))
        current = wanted
        if case.name in ("BankLeft", "BankRight"):
            current = (wanted + (-1 if case.name == "BankLeft" else 1)) % len(BANKS)
    return iter(sorted(events, key=lambda e: e[0]))


def sample_score(path, repeats):
    """One repeatable 120 BPM stereo test phrase for every physical control."""
    phase = np.arange(WINDOW*RATE)/RATE
    beat = phase % .5
    kick = np.sin(2*np.pi*(48*beat + 6*(1-np.exp(-beat*20))))*np.exp(-beat*13)
    rng = np.random.default_rng(2006)
    snare = .15*rng.standard_normal(len(phase))*np.exp(-((phase+.5) % 1)*18)
    hat = .076*rng.standard_normal(len(phase))*np.exp(-(phase % .25)*58)
    bass = .105*np.sin(2*np.pi*78*phase)*(.45+.55*np.exp(-beat*3.0))
    pads = .055*np.sin(2*np.pi*392*phase) + .030*np.sin(2*np.pi*523.25*phase)
    shared = .52*kick + bass + snare
    stereo = np.stack([shared+hat+pads, shared+hat*.62-pads*.37], axis=1)
    phrase = np.clip(stereo, -.96, .96).astype("<f4").tobytes()
    with path.open("wb") as out:
        for _ in range(repeats):
            out.write(phrase)


def readback(entries, key, fallback=None):
    values = [p[key] for p in entries if key in p]
    return dict(samples=len(values), minimum=min(values, default=fallback), maximum=max(values, default=fallback),
                median=round(float(np.median(values)), 5) if values else fallback)


def describe_take(cases, trace, stats, offset, render_sha, movie):
    receipts = {}
    for i, case in enumerate(cases):
        begin = i*WINDOW+offset
        points = [point for point in trace if begin+.77 <= point["sec"] < begin+4.65]
        before = [p for p in points if p["sec"] < begin+1.97]
        after = [p for p in points if p["sec"] > begin+2.22]
        bank, slot = ROUTES[case.scene]
        expected = 4*bank+slot
        meter = case.meter or case.name
        settled = [p["sec"]-begin for p in before if abs(p.get("RouteIndex", -1)-expected)<.03]
        first = max(1.04, min(settled, default=1.04)+.055)
        clips = ((first, 2.08-first), (CHANGE-.10, 2.36))
        if case.name in {"FadeTime", "ClearHits", "HoldRoll", "ToggleQuantize"}:
            clips = ((max(.93, min(settled, default=.93)+.025), 1.02), clips[1])
        receipts[case.name] = dict(
            scene=case.scene,
            begin=round(begin, 5),
            route_min=readback(points, "RouteIndex"),
            baseline_route_reached=bool(settled),
            meter=meter,
            reference=readback(before, meter),
            effect=readback(after, meter),
            states=[dict(label=label, start=round(begin+j, 5), seconds=seconds)
                    for label, (j, seconds) in zip(case.labels, clips)],
        )
    if abs(stats["acquisition_seconds"]-WINDOW*len(cases))>.35 or stats["buffer_overruns"]:
        raise RuntimeError(f"The program capture dropped time or frames: {stats}")
    if stats["new_frames"] < .95*stats["frames"]:
        raise RuntimeError(f"The capture repeated too many Magic frames: {stats}")
    if any(not row["baseline_route_reached"] for row in receipts.values()):
        raise RuntimeError(f"Missing opening route: {[k for k,r in receipts.items() if not r['baseline_route_reached']]}")
    return dict(render_sha256=render_sha, video_sha256=digest(movie), settings="Equivalent MIDImix inputs in Magic via OSC",
                synthetic_score="120 BPM fixed stereo percussion, bass and chord fixture", syphon=stats,
                audio_offset_sec=round(offset, 5), controls=receipts)


def record(movie=TAKE, receipt=RECEIPT, only=()):
    cases = tuple(d for d in demos() if not only or d.name in only)
    if only and set(only) != {d.name for d in cases}:
        raise ValueError("Unknown control names")
    render_sha = production_render_hash(PRODUCTION)
    with tempfile.TemporaryDirectory(prefix="orchard-handbook-capture-") as tmp:
        folder = Path(tmp)
        server = f"Night Orchard Controls {os.getpid()}"
        project = folder / "Night Orchard controls rehearsal.magic"
        graph = mp.set_syphon(make_probe(cases), True, name=server, size=SIZE)
        if issues := mp.check(graph, folder):
            raise RuntimeError(issues)
        mp.write(project, graph)
        open_publisher(project, server)
        try:
            sequence = schedule(cases)
            current = next(sequence, None)
            pcm = folder / "score.f32"
            sample_score(pcm, len(cases))

            def desk_type(udp):
                desk = ControlDesk(udp)
                desk.meters = meter_names(cases)
                desk.cases = cases
                return desk

            def perform(udp, origin):
                nonlocal current
                elapsed = time.monotonic()-origin
                while current and current[0] <= elapsed:
                    write_controls(udp, current[1])
                    current = next(sequence, None)

            filmed = folder / "controls.mp4"
            start, dac, stats, trace, _ = capture(
                pcm, folder, filmed, server, desk_type=desk_type, seconds=WINDOW*len(cases),
                trace_interval=.045, on_audio=perform, size=SIZE, hardware_bitrate="1.35M",
            )
            if production_render_hash(PRODUCTION) != render_sha:
                raise RuntimeError("The production show changed during capture")
            report = describe_take(cases, trace, stats, dac-start, render_sha, filmed)
            movie.parent.mkdir(parents=True, exist_ok=True)
            receipt.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(filmed, movie)
            receipt.write_text(json.dumps(report, indent=2)+"\n")
            print(f"{len(cases)} control captures · {stats['new_frames']} fresh Syphon frames · {movie}")
        finally:
            open_publisher(PRODUCTION, mp.read(PRODUCTION).get("videoSharingName"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", help="Capture selected controls to explicit output paths.")
    parser.add_argument("--movie", type=Path, default=TAKE)
    parser.add_argument("--receipt", type=Path, default=RECEIPT)
    args = parser.parse_args()
    if args.only and (args.movie == TAKE or args.receipt == RECEIPT):
        parser.error("--only requires explicit --movie and --receipt paths")
    record(args.movie, args.receipt, args.only or ())
