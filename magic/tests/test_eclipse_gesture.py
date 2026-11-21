"""Play the actual Magic expressions with their previous-frame Global reads."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import edm_analysis_magic as edm
import magicproj as mp
import night_orchard as show
import orchard_instrument as instrument
import orchard_materials as materials


class Desk:
    def __init__(self, fps=60, comparison=None, local_material=False):
        builder = mp.Builder()
        instrument.eclipse_controls(builder, comparison=comparison)
        if local_material:
            materials.add_material_controls(builder)
        rows = mp.global_ivs(builder.build())
        self.values = {iv.get("name"): float(iv.get("value")) for iv in rows}
        self.programs = {
            iv.get("name"): edm.py_code(mp.modifiers(iv)[0][2])
            for iv in rows
            if mp.modifiers(iv)
        }
        self.controls = dict(
            RouteTarget=0,
            EncounterMix=0,
            EclipsePhase=-1,
            HoldTotality=0,
            WorldMix=0,
            WorldClockA=0,
            WorldClockB=2048,
            TravelClock=0,
            Clock=1 / fps,
            ClockPrev=0,
        )
        self.controls.update(dict.fromkeys(materials.AUDIO.values(), 0))
        self.step = 1 / fps

    def frame(self, **inputs):
        self.controls.update(inputs)
        previous = {**edm.FUNCS, **self.values, **self.controls}
        for name, program in self.programs.items():
            env = dict(previous, y=previous[name])
            exec(program, env)
            self.values[name] = env["__r"]
        self.controls["ClockPrev"] = self.controls["Clock"]
        self.controls["Clock"] += self.step
        return self.values["EclipseEffectivePhase"]


class EclipseGestureTests(unittest.TestCase):
    def test_button_wiring_and_probe(self):
        for device, expected in (
            (None, "osc:/orchard/pad/HoldTotality"),
            ("MIDI Mix", "midi:MIDImix:Note Velocity:27"),
        ):
            root = show.build(edition=5, probe=True, midimix=device)
            self.assertEqual(mp.check(root), [])
            self.assertEqual(
                mp.describe_source(mp.find_global(root, "HoldTotality"), root), expected
            )
            self.assertTrue(
                27 not in set(instrument.NOTES.values()) | set(show.BANK_NOTES.values())
            )
            senders = {s["message"]: s["value_source"] for s in mp.osc_senders(root)}
            for name in ("HoldTotality", "EclipsePhase", "EclipseEffectivePhase"):
                self.assertEqual(senders["/orchard/probe/" + name], "global:" + name)
            self.assertNotIn("HoldTotality", instrument.TRAVEL)

    def test_early_release_and_both_native_lanes(self):
        for fps in (8, 24, 60, 120):
            d = Desk(fps)
            self.assertEqual(d.frame(), -1)
            for i in range(fps * 2):
                self.assertEqual(d.frame(HoldTotality=1, WorldClockA=i / fps), 0.5)
            for i in range(1, fps + 1):
                # Release also works with transport stopped. The original
                # WorldClockA transit is still ahead of the released moon.
                self.assertAlmostEqual(d.frame(HoldTotality=0), min(1.0, 0.5 + i / fps))
            for clock in (8, 40, 44, 47, 75):
                self.assertEqual(d.frame(WorldClockA=clock), 1)
            for _ in range(3):
                self.assertEqual(
                    d.frame(WorldClockA=112, WorldClockB=44, WorldMix=0.1), 1
                )
            for _ in range(3):
                restored = d.frame(WorldMix=0)
            self.assertEqual(restored, -1)

    def test_retrigger_manual_takeover_and_scene_changes(self):
        d = Desk()
        self.assertEqual(d.frame(EclipsePhase=0.22), 0.22)
        self.assertEqual(d.frame(HoldTotality=1), 0.5)
        self.assertGreater(d.frame(HoldTotality=0), 0.5)
        self.assertEqual(d.frame(HoldTotality=1), 0.5)
        for _ in range(65):
            d.frame(HoldTotality=0)
        self.assertEqual(d.frame(), 1)
        self.assertAlmostEqual(d.frame(EclipsePhase=0.23), 0.23)
        self.assertEqual(d.frame(HoldTotality=1), 0.5)
        self.assertEqual(d.frame(RouteTarget=2), 0.23)
        self.assertEqual(d.frame(RouteTarget=0), 0.23)
        self.assertEqual(d.frame(HoldTotality=0), 0.23)
        self.assertEqual(d.frame(HoldTotality=1, EncounterMix=1), 0.23)
        self.assertEqual(d.frame(EncounterMix=0), 0.23)
        self.assertEqual(d.frame(HoldTotality=0), 0.23)
        self.assertEqual(d.frame(HoldTotality=1), 0.5)

    def test_direct_comparison_uses_its_own_render_clock(self):
        d = Desk(comparison="destroyer")
        self.assertEqual(d.frame(RouteTarget=2, HoldTotality=1), 0.5)
        for _ in range(65):
            d.frame(HoldTotality=0, TravelClock=20, WorldClockA=300)
        self.assertEqual(d.frame(), 1)
        for _ in range(3):
            restored = d.frame(TravelClock=111)
        self.assertEqual(restored, -1)
        self.assertEqual(Desk(comparison="echo").frame(HoldTotality=1), -1)


class MaterialGestureTests(unittest.TestCase):
    def test_physical_load_and_release_at_different_update_rates(self):
        for fps in (8, 24, 60, 120):
            desk = Desk(fps, local_material=True)
            desk.frame(RouteTarget=9)
            pressure = []
            for _ in range(fps * 2):
                desk.frame(HoldTotality=1)
                pressure.append(desk.values["MaterialPressure"])
            self.assertTrue(all(a <= b for a, b in zip(pressure, pressure[1:])))
            self.assertAlmostEqual(
                pressure[fps - 1], 1 - 6.2 * edm.math.exp(-5.2), places=5
            )
            self.assertGreater(pressure[-1], 0.995)
            release = []
            for _ in range(fps * 3):
                desk.frame(HoldTotality=0)
                release.append(desk.values["MaterialRelease"])
            self.assertGreater(max(release), 0.7)
            self.assertLess(release[-1], 0.002)
            self.assertLess(desk.values["MaterialPressure"], 0.002)
            desk.frame(BassDrive=0.64)
            self.assertAlmostEqual(desk.values["PressureBassDrive"], 0.64, places=4)

    def test_switches_retriggers_and_eclipse_isolation(self):
        desk = Desk(60, local_material=True)
        for _ in range(50):
            desk.frame(RouteTarget=2, HoldTotality=1)
        desk.frame(HoldTotality=0)
        desk.frame(HoldTotality=0)
        before = desk.values["MaterialPressure"]
        desk.frame(HoldTotality=1)
        self.assertLess(abs(desk.values["MaterialPressure"] - before), 0.04)
        for route, encounter in ((1, 0), (0, 0), (0, 1)):
            desk.frame(RouteTarget=route, EncounterMix=encounter)
            self.assertEqual(desk.values["MaterialPressure"], 0)
        desk.frame(HoldTotality=0)
        for _ in range(60):
            desk.frame(HoldTotality=1)
        self.assertGreater(desk.values["MaterialPressure"], 0.95)
        desk.frame(EncounterMix=0)
        self.assertEqual(desk.values["MaterialPressure"], 0)
        self.assertEqual(desk.values["EclipseEffectivePhase"], -1)

    def test_each_public_subject_has_a_deliberate_material_action(self):
        routes = {n for _, names in show.banks_for_edition(5) for n in names}
        self.assertEqual(
            set(materials.VOICES), routes - {"Destroyer Passage"} | {"Bathyal Engine"}
        )
        root = show.build(edition=5, probe=True)
        for route, (pressure, release) in materials.VOICES.items():
            scene = next(s for s in mp.scenes(root) if s.get("name") == route)
            nodes = [
                n
                for n in scene.iter("Node")
                if n.get("isfFilename", "").endswith("Lens.fs")
            ]
            self.assertTrue(nodes, route)
            for n in nodes:
                for gesture, pin in (("Pressure", pressure), ("Release", release)):
                    self.assertEqual(
                        mp.describe_source(mp.param(n, pin.capitalize()), root),
                        "global:" + gesture + materials.AUDIO[pin],
                        route,
                    )
