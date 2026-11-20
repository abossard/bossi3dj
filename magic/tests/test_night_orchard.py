from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import edm_analysis_magic as edm
import magicproj as mp
import night_orchard as show


class NightOrchardTests(unittest.TestCase):
    def test_all_24_tempo_resonators_reach_the_bank(self):
        self.assertEqual(mp.expression_identifiers("Rc23 + RM10*2.4e-3"), {"Rc23", "RM10"})
        names = {row[0] for row in show.analysis_bank()}
        self.assertTrue({f"{prefix}{i}" for prefix in ("Rc", "Rs", "RM") for i in range(edm.BANK)} <= names)

    def test_shipped_projects_and_factory_patch(self):
        for device, path in ((None, show.OUTPUT), ("MIDI Mix", show.SHOW / "Night Orchard MIDImix.magic")):
            root = show.build(midimix=device)
            self.assertEqual(mp.check(root), [])
            saved = mp.read(path)
            # The live application loads external ISF nodes by absolute filename.
            # Regenerating after moving the checkout changes just the directory.
            for tree in (root, saved):
                for node in tree.findall(".//Node[@isfFilename]"):
                    node.set("isfFilename", Path(node.get("isfFilename")).name)
            self.assertEqual(mp.serialize(root), mp.serialize(saved))
            self.assertFalse(mp.osc_senders(root))
            self.assertEqual(len(root.findall(".//Node[@isfFilename]")), 5)
            for name, _, cc in show.SURFACE:
                iv = mp.find_global(root, "CC" + name if device else name)
                if device:
                    self.assertEqual(mp.describe_source(iv, root), f"midi:MIDImix:Control Change:{cc}")
                else:
                    self.assertEqual(iv.get("linked"), "0")
        self.assertEqual(len({cc for _, _, cc in show.SURFACE}), 33)

    def test_router_cues_do_not_visit_intermediate_chapters(self):
        root = show.build()
        names = ("DeckA", "DeckB", "Crossfade", "ToDeckB")
        # Use the exact project expressions and Magic's previous-frame reads.
        programs = {name: edm.py_code(mp.modifiers(mp.find_global(root, name))[0][2]) for name in names}
        values = {name: 0 for name in names}
        for frame in range(150):
            target = 3 if frame < 19 else 1 if frame < 23 else 2
            env = dict(edm.FUNCS, **values, RouteTarget=target, FadeTime=0.18, Dt=1 / 60)
            result = {}
            for name, program in programs.items():
                env["y"] = values[name]
                exec(program, env)
                result[name] = env["__r"]
            if 0 < values["Crossfade"] < 1:
                self.assertEqual((result["DeckA"], result["DeckB"]), (values["DeckA"], values["DeckB"]))
            values = result
        self.assertEqual(values["DeckA"], 2)
        self.assertEqual(values["Crossfade"], 0)

    def test_probe_uses_separate_endpoints(self):
        root = show.build(probe=True)
        self.assertEqual(mp.check(root), [])
        self.assertEqual(root.get("videoSharingName"), "Night Orchard Rehearsal")
        self.assertEqual(root.find(".//Track[@isOSC='1']").get("channel"), "19346")
        for name in show.PROBE_INPUTS:
            self.assertEqual(mp.describe_source(mp.find_global(root, name), root), "osc:/orchard/" + name)
        self.assertEqual(len(mp.osc_senders(root)), len(show.PROBE_OUTPUTS))

    def test_live_bridge_replaces_measurements_and_preserves_factory_controls(self):
        root = show.build(bridge=True, midimix="MIDI Mix")
        saved = mp.read(show.SHOW / "Night Orchard MIDImix Audio Bridge.magic")
        self.assertEqual(mp.diff(root, saved), [])
        self.assertEqual(root.find(".//Track[@isOSC='1']").get("channel"), "19345")
        native = show.build()
        for name, source, _ in show.analysis_bank():
            a, b = mp.find_global(native, name), mp.find_global(root, name)
            if source and source.startswith("audio:"):
                self.assertEqual(mp.describe_source(b, root), "osc:/orchard/input/" + name)
            else:
                self.assertEqual(mp.modifiers(a), mp.modifiers(b))
