import hashlib
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import edm_analysis_magic as edm
import magicproj as mp
import night_orchard as show
import orchard_instrument as instrument
import orchard_retro as retro
import orchard_lantern as lantern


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

    def test_instrument_editions_ship_all_routes_and_use_their_own_artwork(self):
        for edition, shaders in ((2, show.EDITION2_SHADERS), (3, show.EDITION3_SHADERS)):
            for device, bridge, suffix in ((None, False, ""), ("MIDI Mix", False, " MIDImix"),
                                           ("MIDI Mix", True, " MIDImix Audio Bridge")):
                title, directory = show.EDITIONS[edition]
                path = directory / (title + suffix + ".magic")
                root = show.build(edition=edition, bridge=bridge, midimix=device)
                self.assertEqual(mp.check(root), [])
                saved = mp.read(path)
                for tree in (root, saved):
                    for node in tree.findall(".//Node[@isfFilename]"):
                        relative = node.get("isfFilename").rsplit("/showcase/", 1)[1]
                        node.set("isfFilename", relative)
                self.assertEqual(mp.serialize(root), mp.serialize(saved))
                assets = {n.get("isfFilename") for n in saved.findall(".//Node[@isfFilename]")}
                expected = list(shaders.values())
                if edition == 3:
                    expected.extend(show.MACRO_STUDIES.values())
                    self.assertIsNotNone(mp.find_global(saved, "MacroFocus"))
                self.assertEqual(assets, {p.relative_to(show.SHOW).as_posix() for p in expected}
                                 | {"edition2/shaders/OrchardStage.fs"})
                for name, note in instrument.NOTES.items():
                    raw = mp.find_global(saved, name)
                    self.assertEqual(mp.describe_source(raw, saved),
                                     f"midi:MIDImix:Note Velocity:{note}" if device else "manual")

    def test_macro_knob_selects_each_study_and_keeps_the_other_face_available(self):
        root = show.build(edition=3)
        names = ("StudyDepth", "MacroFocus", "ImmersionFocus")
        programs = {n: edm.py_code(mp.modifiers(mp.find_global(root, n))[0][2]) for n in names}
        for knob, face, wanted in ((.5, 0, (0, 0)), (1, 0, (1, 0)), (.75, 0, (.5, 0)),
                                   (1, .52, (0, 0)), (1, 1, (0, 1)), (.5, 1, (0, 0))):
            env = dict(edm.FUNCS, Structure=knob, FaceMix=face)
            for n in names:
                exec(programs[n], env)
                env[n] = env["__r"]
            for n, value in zip(names[1:], wanted):
                self.assertAlmostEqual(env[n], value)
        for path in show.MACRO_STUDIES.values():
            header = json.loads(path.read_text().split("/*", 1)[1].split("*/", 1)[0])
            for asset in header.get("IMPORTED", {}).values():
                self.assertTrue((path.parent / asset["PATH"]).is_file())

    def test_space_banks_wrap_once_per_press_and_keep_the_chapter_slot(self):
        root = show.build(edition=4, midimix="MIDI Mix")
        program = edm.py_code(mp.modifiers(mp.find_global(root, "BankIndex"))[0][2])
        route = edm.py_code(mp.modifiers(mp.find_global(root, "RouteTarget"))[0][2])
        bank = left = right = 0
        for pressed_left, pressed_right, expected in (
                (1, 0, 5), (1, 0, 5), (0, 0, 5), (0, 1, 0), (0, 1, 0),
                (0, 0, 0), (1, 1, 0), (0, 0, 0), (0, 1, 1)):
            env = dict(edm.FUNCS, BankLeft=pressed_left, BankRight=pressed_right,
                       PrevBankLeft=left, PrevBankRight=right, y=bank)
            exec(program, env)
            bank = env["__r"]
            self.assertEqual(bank, expected)
            for slot in range(4):
                env.update(AutoDirector=0, AutoChapter=0, BankIndex=bank, Chapter=slot/3)
                exec(route, env)
                self.assertEqual(env["__r"], 4*expected+slot)
            left, right = pressed_left, pressed_right
        for name, note in show.BANK_NOTES.items():
            self.assertEqual(mp.describe_source(mp.find_global(root, name), root), f"midi:MIDImix:Note Velocity:{note}")

    def test_twenty_scene_faders_and_all_three_shipped_space_projects(self):
        self.assertEqual(len(show.SPACE_SCENES), 20)
        for suffix, device, bridge in (("", None, False), (" MIDImix", "MIDI Mix", False),
                                       (" MIDImix Audio Bridge", "MIDI Mix", True)):
            root = show.build(edition=4, midimix=device, bridge=bridge)
            self.assertEqual(mp.check(root), [])
            saved = mp.read(show.EDITION4 / ("Night Orchard IV"+suffix+".magic"))
            for tree in root, saved:
                for node in tree.findall(".//Node[@isfFilename]"):
                    node.set("isfFilename", node.get("isfFilename").rsplit("/showcase/", 1)[1])
            self.assertEqual(mp.serialize(root), mp.serialize(saved))
        scenes = {s.get("name"): s for s in mp.scenes(root)}
        self.assertTrue(all(name in scenes for _, bank in show.BANKS for name in bank))
        for name, path in show.SPACE_SCENES.items():
            fader = path.stem+"Fader"
            default_fader = mp.find_global(root, fader)
            self.assertEqual(mp.describe_source(default_fader, root), "manual")
            self.assertEqual(float(default_fader.get("value")), -1)
            nodes = {Path(n.get("isfFilename")).stem: n for n in scenes[name].findall(".//Node[@isfFilename]")}
            self.assertEqual(set(nodes), {path.stem, path.stem+"Archive", "ArchivePrint"})
            print_inputs = [c.get("id") for c in nodes["ArchivePrint"].iter("Child")]
            self.assertEqual(print_inputs, [nodes[stem].get("id") for stem in (path.stem, path.stem+"Archive")])
            iv = mp.find_global(root, path.stem+"Face")
            program = edm.py_code(mp.modifiers(iv)[0][2])
            for dedicated, shared, expected in ((-1, .75, .75), (.25, .75, .25), (0, .75, 0), (1, 0, 1)):
                env = dict(edm.FUNCS, y=0.3, Dt=1, FaceMix=shared, **{fader: dedicated})
                exec(program, env)
                self.assertAlmostEqual(env["__r"], expected)

    def test_outer_rim_ships_a_scene_lens_on_both_decks_and_the_archive(self):
        root = show.build(edition=5, midimix="MIDI Mix", bridge=True)
        self.assertEqual(mp.check(root), [])
        self.assertEqual(len(show.banks_for_edition(5)), 7)
        self.assertEqual(show.banks_for_edition(5)[0], show.CINEMA_BANK)
        nodes = root.findall(".//Node[@isfFilename]")
        generators = [node for node in nodes if Path(node.get("isfFilename")).stem.endswith("Lens")]
        self.assertEqual(len({n.get("isfFilename") for n in generators}), 53)
        # Four shots have two lanes. Dune keeps one camera on its surveyed route.
        depth_nodes = [n for n in generators if mp.param(n, "DepthView") is not None]
        for lane in ("A", "B"):
            same_clock = [n for n in depth_nodes if mp.describe_source(mp.param(n,"MotionClock"),root)
                          == "global:WorldClock"+lane]
            self.assertEqual(sorted(float(mp.param(n,"DepthView").get("value")) for n in same_clock), [0]*4+[1]*4)
            for node in same_clock:
                self.assertEqual(mp.describe_source(mp.param(node,"WorldSeed"),root),"global:WorldSeed"+lane)
        self.assertEqual(len(depth_nodes),18)
        fleet = [n for n in depth_nodes if Path(n.get("isfFilename")).stem=="DestroyerPassageLens"]
        self.assertEqual(len(fleet),4)
        for n in fleet:
            self.assertEqual(mp.describe_source(mp.param(n,"EclipsePhase"),root),"global:EclipseEffectivePhase")
        dune = next(scene for scene in mp.scenes(root) if scene.get("name")=="Dune Freight")
        prop = [n for n in depth_nodes if Path(n.get("isfFilename")).stem=="DuneFreightLens"]
        self.assertEqual(len(prop),2)
        self.assertEqual(sorted(float(mp.param(n,"DepthView").get("value")) for n in prop),[0,1])
        self.assertFalse(any(n.get("pluginName")=="Mix" for n in dune.iter("Node")))
        for n in prop:
            for pin, live in (("MotionClock","DuneClock"),("WorldSeed","DuneSeedA"),
                              ("WorldSeedB","DuneSeedB"),("WorldMix","DuneMix"),
                              ("RouteSeed","WorldSeed"),("RouteLap","DuneLap")):
                self.assertEqual(mp.describe_source(mp.param(n,pin),root),"global:"+live)
        for n in nodes:
            if Path(n.get("isfFilename")).stem == "CinemaFocus":
                children = list(n.iter("Child"))
                self.assertEqual(len(children),2)
                self.assertEqual(mp.describe_source(mp.param(n,"FocusPlane"),root),"global:FocusPlane")
                self.assertEqual(mp.describe_source(mp.param(n,"Aperture"),root),"global:Aperture")
        for node in generators:
            for pin, global_name in show.lens.PINS.items():
                iv = mp.param(node, pin[:1].upper() + pin[1:])
                self.assertEqual(mp.describe_source(iv, root), "global:" + global_name)
        stage = next(n for n in nodes if Path(n.get("isfFilename")).stem == "OrchardStage")
        for pin in ("Zoom", "CenterX", "CenterY", "Rotation"):
            self.assertAlmostEqual(float(mp.param(stage, pin).get("value")), .5)
        self.assertEqual(mp.describe_source(mp.find_global(root, "CCZoom"), root), "midi:MIDImix:Control Change:49")
        for device, bridge, suffix in ((None, False, ""), ("MIDI Mix", False, " MIDImix"),
                                       ("MIDI Mix", True, " MIDImix Audio Bridge")):
            built = show.build(edition=5, midimix=device, bridge=bridge)
            saved = mp.read(show.EDITION5 / ("Night Orchard V"+suffix+".magic"))
            for project in (built,saved):
                for node in project.findall(".//Node[@isfFilename]"):
                    node.set("isfFilename", Path(node.get("isfFilename")).name)
            self.assertEqual(mp.serialize(built), mp.serialize(saved))

    def test_comparison_shares_the_performance_globals_and_preserves_old_shader(self):
        for key, (title, previous) in show.COMPARISONS.items():
            tree = show.build(edition=5, bridge=True, probe=True, comparison=key)
            self.assertEqual(mp.check(tree), [])
            server = "Night Orchard Dune Comparison" if key == "dune" else "Night Orchard Echo Comparison"
            self.assertEqual(tree.get("videoSharingName"), server)
            scenes = {s.get("name"): s for s in mp.scenes(tree)}
            def generators(scene, stem):
                return [n for n in scene.findall(".//Node[@isfFilename]")
                        if Path(n.get("isfFilename")).stem == stem + "Lens"]
            before_stem = previous.stem.removesuffix("Lens")
            before = generators(scenes["Night Orchard V"], before_stem)
            self.assertEqual(len(before), 2 if key == "dune" else 1)
            now = generators(scenes[title], show.CINEMA_SCENES[title].stem)
            self.assertEqual(len(now), 2)
            pins = ("MotionClock","Opposite","LensZoom","Bass","Kick","Snare","Hats","Energy","Width")
            if key == "dune":
                pins += ("WorldSeed","WorldSeedB","WorldMix","LensX","LensY","LensRoll","LaserGain")
                self.assertEqual(hashlib.sha256(previous.read_bytes()).hexdigest(),
                                 "98093be328f0c13e9a897de2cdec2a1d94c709e0dc7fe11dfede21c37a267560")
            for pin in pins:
                wire = mp.describe_source(mp.param(before[0],pin),tree)
                self.assertTrue(wire.startswith("global:"))
                for n in now+before[1:]:
                    self.assertEqual(mp.describe_source(mp.param(n,pin),tree),wire)
            pair, = [n for n in scenes["Night Orchard V"].findall(".//Node[@isfFilename]")
                     if Path(n.get("isfFilename")).stem == "ComparisonPair"]
            self.assertEqual(len(list(pair.iter("Child"))),2)

    def test_kick_bends_stem_then_tip_and_both_settle(self):
        # An isolated kick with travel stopped. Check ordering and recovery at
        # stage-frame and high GUI calculation rates, using the generated equations.
        for fps in (24, 60, 120, 240):
            raw = {"KickDrive": [(0, 0), (0.30, 0.8), (0.35, 0), (3, 0)],
                   "Dt": [(0, 1 / fps)], "HoldFreeze": [(0, 0)],
                   "Blast": [(0, 0)], "BassDrive": [(0, 0)]}
            rows = [(name, "manual", []) for name in raw] + show.botanical_springs()
            curves, times = edm.simulate(rows, raw, fps, ["StemBend", "TipBend"])
            stem, tip = curves["StemBend"], curves["TipBend"]
            lag = times[tip.index(max(tip))] - times[stem.index(max(stem))]
            self.assertTrue(0.08 < lag < 0.18, (fps, lag))
            for curve in (stem, tip):
                self.assertGreater(max(curve), 0.5)
                self.assertLess(min(curve), -0.06)
                self.assertLess(abs(curve[-1]), 0.002)

    def test_clear_cancels_pending_compound_tail_and_held_roll(self):
        root = show.build(edition=2, probe=True)
        names = [iv.get("name") for iv in mp.global_ivs(root)]
        rows = []
        for name in names:
            iv = mp.find_global(root, name)
            source = mp.describe_source(iv, root)
            mods = [(kind, expr if kind == "Expression" else value)
                    for kind, value, expr, bypassed in mp.modifiers(iv) if not bypassed]
            rows.append((name, source, mods))
        raw = {name: [(0, 0), (3.5, 0)] for name in instrument.NOTES}
        raw.update({"HitSupernova": [(0, 0), (0.25, 1), (0.35, 0), (1.63, 1), (1.72, 0)],
                    "HoldRoll": [(0, 0), (0.34, 1), (1.22, 0)],
                    "ClearHits": [(0, 0), (0.48, 1), (0.59, 0), (1.76, 1), (1.83, 0)],
                    "ToggleQuantize": [(0, 0), (1.42, 1), (1.50, 0)]})
        keep = ("Blast", "Shards", "Echo", "Flare", "EnvSupernova", "PendingSupernova", "QuantizeHits")
        out, times = edm.simulate(rows, raw, fps=120, keep=keep)
        def peak(name, start, end):
            return max(value for t, value in zip(times, out[name]) if start < t < end)
        self.assertGreater(peak("Blast", 0.25, 0.47), 0.90)
        self.assertGreater(peak("QuantizeHits", 1.5, 2.0), 0.90)
        self.assertGreater(peak("PendingSupernova", 1.64, 1.78), 0.90)
        for name in ("Blast", "Shards", "Echo", "Flare", "EnvSupernova"):
            self.assertEqual(peak(name, 0.62, 1.25), 0)
            self.assertEqual(peak(name, 1.85, 3.0), 0)

    def test_probe_uses_separate_endpoints(self):
        root = show.build(probe=True)
        self.assertEqual(mp.check(root), [])
        self.assertEqual(root.get("videoSharingName"), "Night Orchard Rehearsal")
        self.assertEqual(root.find(".//Track[@isOSC='1']").get("channel"), "19346")
        for name in show.PROBE_INPUTS:
            self.assertEqual(mp.describe_source(mp.find_global(root, name), root), "osc:/orchard/" + name)
        self.assertEqual(len(mp.osc_senders(root)), len(show.PROBE_OUTPUTS))

    def test_hardware_probe_reads_the_physical_note(self):
        root = show.build(probe=True, edition=2, midimix="MIDI Mix", bridge=True)
        note = mp.find_global(root, "HitSupernova")
        self.assertEqual(mp.describe_source(note, root), "midi:MIDImix:Note Velocity:19")
        self.assertEqual(root.get("videoSharingName"), "Night Orchard Rehearsal")
        self.assertEqual(mp.check(root), [])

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

    def test_edition_five_rejects_out_of_range_bridge_samples_before_energy(self):
        project = show.build(edition=5, bridge=True)
        for name in ("LV", "RV", "L0", "R4", "Tone"):
            control = mp.find_global(project, name)
            self.assertEqual(mp.describe_source(control, project), "osc:/orchard/input/" + name)
            program = edm.py_code(mp.modifiers(control)[0][2])
            for sample, expected in ((0.0, 0.0), (0.61, 0.61), (1.0, 1.0),
                                     (-3.4e33, 0.38), (float("inf"), 0.38),
                                     (float("nan"), 0.38)):
                env = dict(edm.FUNCS, x=sample, y=0.38)
                exec(program, env)
                self.assertEqual(env["__r"], expected)

    def test_retro_bank_appends_four_routed_scenes_and_preserves_controls(self):
        banks = show.banks_for_edition(6)
        self.assertEqual(banks[:-1], show.banks_for_edition(5))
        self.assertEqual(banks[-1], retro.BANK)
        root = show.build(edition=6, midimix="MIDI Mix", bridge=True)
        self.assertEqual(mp.check(root), [])
        saved = mp.read(show.EDITION6 / "Night Orchard VI MIDImix Audio Bridge.magic")
        scenes = {n.get("name"): n for n in mp.scenes(root)}
        for episode, title in enumerate(retro.BANK[1]):
            generator = next(n for n in scenes[title].iter("Node") if n.get("pluginName") == "LanternRun")
            self.assertEqual(float(mp.param(generator, "Episode").get("value")), episode)
            for pin, name in (("Leap", "RetroLeap"), ("Lantern", "RetroLantern"),
                              ("Picked", "RetroPicked"), ("CameraZoom", "Zoom"),
                              ("CameraX", "CenterX"), ("CameraY", "CenterY")):
                self.assertEqual(mp.describe_source(mp.param(generator, pin), root), "global:" + name)
        self.assertEqual(mp.describe_source(mp.find_global(root, "HitBlast"), root),
                         "midi:MIDImix:Note Velocity:1")
        self.assertEqual(mp.describe_source(mp.find_global(root, "HitSupernova"), root),
                         "midi:MIDImix:Note Velocity:19")
        stage = scenes["Night Orchard VI"]
        grid = next(n for n in stage.iter("Node") if n.get("pluginName") == "RetroGridFinish")
        self.assertEqual(mp.describe_source(mp.param(grid, "RetroMix"), root), "global:RetroMix")
        self.assertEqual(mp.diff(saved, root), [])

    def test_retro_jump_score_routes_and_pauses(self):
        builder = mp.Builder()
        retro.add_controls(builder, 28)
        project = builder.build()
        names = ("RetroPreviousRoute", "RetroJumpTime", "RetroLeap", "RetroTokenCycle", "RetroPreviousCycle",
                 "RetroTokenPhase", "RetroPicked", "RetroPreviousPicked", "RetroTokenFlash")
        nodes = {name: mp.find_global(project, name) for name in names}
        state = {name: float(node.get("value", 0)) for name, node in nodes.items()}
        programs = {name: edm.py_code(mp.modifiers(node)[0][2]) for name, node in nodes.items()}

        def step(dt=.01, *, clock=2.5, route=28, press=0, freeze=0):
            env = dict(edm.FUNCS, **state, Dt=dt, RouteTarget=route, TravelClock=clock,
                       PressHitBlast=press, HoldFreeze=freeze)
            next_state = {}
            for name, program in programs.items():
                env["y"] = state[name]
                exec(program, env)
                next_state[name] = env["__r"]
            state.update(next_state)

        for _ in range(6):
            step()
        self.assertEqual(state["RetroLeap"], 0)

        self.assertEqual(state["RetroPicked"], 0)
        step(press=1)
        for _ in range(34):
            step()
        self.assertGreater(state["RetroLeap"], .98)
        self.assertEqual(state["RetroPicked"], 1)
        pause = state["RetroJumpTime"]
        step(freeze=1, press=1)
        self.assertEqual(state["RetroJumpTime"], pause)
        for _ in range(40):
            step()
        self.assertEqual(state["RetroLeap"], 0)
        self.assertEqual(state["RetroPicked"], 1)
        for _ in range(4):
            step(clock=5.2)
        self.assertEqual(state["RetroPicked"], 0)
        step(press=1, clock=5.2)
        for _ in range(20):
            step(clock=5.2)
        self.assertGreater(state["RetroLeap"], .50)
        self.assertEqual(state["RetroPicked"], 0)  # Far from the pickup.
        for _ in range(3):
            step(route=4, press=1)
        self.assertEqual(state["RetroJumpTime"], -1)
        self.assertEqual(state["RetroLeap"], 0)

    def test_lantern_view_selects_each_route_and_its_camera(self):
        self.assertEqual(show.banks_for_edition(7), show.banks_for_edition(6))
        root = show.build(edition=7, midimix="MIDI Mix", bridge=True)
        self.assertEqual(mp.check(root), [])
        for title in lantern.WORLD_INDEX:
            with self.subTest(title=title):
                nodes = {n.get("pluginName"): n for n in mp.scene_nodes(mp.find_scene(root, title))}
                native = nodes[lantern.ROUTES[title][0].stem]
                self.assertEqual(float(mp.param(native, "Vignette").get("value")), lantern.ROUTES[title][1])
                source = lantern.world_shader(title)
                world = nodes[source.stem]
                self.assertEqual(Path(world.get("isfFilename")).resolve(), source)
                self.assertIsNone(mp.param(world, "SceneIndex"))
                for param, signal in (("Projection", "LanternProjection"), ("FireAge", "LanternFireAge"),
                                      ("CameraZoom", "Zoom"), ("Miniature", "LanternMiniature"),
                                      ("Weather", "LanternWeather"), ("Storm", "LanternStorm"),
                                      ("Smoke", "LanternSmoke"), ("SmokeAge", "LanternSmokeAge")):
                    self.assertEqual(mp.describe_source(mp.param(world, param), root), "global:" + signal)
                self.assertEqual(mp.describe_source(mp.param(nodes["InputSelector"], "Input #"), root),
                                 "global:LanternWorldView")
                if title in retro.BANK[1]:
                    original = nodes["LanternRun"]
                    self.assertEqual(float(mp.param(original, "Episode").get("value")), retro.BANK[1].index(title))
                    selectors = [n for n in mp.scene_nodes(mp.find_scene(root, title))
                                 if n.get("pluginName") == "InputSelector"]
                    self.assertEqual(mp.describe_source(mp.param(selectors[0], "Input #"), root),
                                     "global:LanternUseOriginal")
        self.assertEqual(float(mp.find_global(root, "LanternOriginal").get("value")), 1)
        stage = {
            n.get("pluginName"): n
            for n in mp.scene_nodes(mp.find_scene(root, "Night Orchard VII"))
        }
        self.assertEqual(mp.describe_source(mp.param(stage["LanternMiniature"], "WorldView"), root),
                         "global:LanternWorldView")
        self.assertEqual(mp.describe_source(mp.param(stage["RetroGridFinish"], "RetroMix"), root),
                         "global:LanternSignatureGrid")
        projection = mp.find_global(root, "LanternProjection")
        program = edm.py_code(mp.modifiers(projection)[0][2])
        for value, mode in ((-.1,0), (0,0), (.249,0), (.25,1), (.5,2), (.75,3), (1,3), (1.1,3)):
            env = dict(edm.FUNCS, LanternView=value)
            exec(program, env)
            self.assertEqual(env["__r"], mode)
