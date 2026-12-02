"""Tests for magic/three_show_magic.py: structural XML invariants, data-only extensibility,
offline double-buffered XML-level Magic simulation, and real Node controls.js receiver oracle.

Run: python3 -m unittest discover magic/tests
"""
import collections
import json
import math
import os
import random
import re
import struct
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MAGIC_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(MAGIC_DIR)
OSC_DIR = os.path.join(ROOT, "osc")
for _p in (MAGIC_DIR, OSC_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import contract  # noqa: E402
import magicproj as mp  # noqa: E402
import show_magic  # noqa: E402
import synthwave_magic as sm  # noqa: E402
import three_show_magic as tsm  # noqa: E402

PROJECTS = os.path.join(MAGIC_DIR, "projects")
SHOW_PATH = os.path.join(PROJECTS, "three_show.magic")
SYN_PATH = os.path.join(PROJECTS, "three_show_synthetic.magic")
BUILD_MJS = os.path.join(ROOT, "three", "kit", "build.mjs")
CONTROLS_JS = os.path.join(ROOT, "three", "kit", "runtime", "controls.js")

CONTRACT_ROWS = contract.load()
ACTIVE_ROWS = tsm.active_rows(CONTRACT_ROWS)
BY_ADDR = {r["address"]: r for r in CONTRACT_ROWS}


# --- Static XML helpers -------------------------------------------------------

def reachable_nodes(root, start_scene="Master"):
    """Walk Child edges and sceneID links from start_scene's Magic root; return set of (scene_name, node_id)."""
    scenes_by_name = {s.get("name"): s for s in mp.scenes(root)}
    scenes_by_id = {s.get("id"): s for s in mp.scenes(root)}
    visited_nodes = set()
    visited_scenes = set()

    def walk_scene(scene):
        sname = scene.get("name")
        if sname in visited_scenes:
            return
        visited_scenes.add(sname)
        nodes = {n.get("id"): n for n in mp.scene_nodes(scene)}
        root_node = scene.find("Root/Node")
        stack = [root_node] if root_node is not None else []
        while stack:
            n = stack.pop()
            key = (sname, n.get("id"))
            if key in visited_nodes:
                continue
            visited_nodes.add(key)
            for c in n.iter("Child"):
                cid = c.get("id")
                if cid in nodes:
                    stack.append(nodes[cid])
            sid = n.get("sceneID")
            if sid is not None and sid in scenes_by_id:
                walk_scene(scenes_by_id[sid])

    walk_scene(scenes_by_name[start_scene])
    return visited_nodes


def check_exprtk_syntax(expr):
    """Audit ExprTk syntax beyond magicproj.py check: balanced parens and 3-arg if(c, a, b) arity."""
    depth = 0
    for ch in expr:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return "unbalanced ')' in %r" % expr
    if depth != 0:
        return "unbalanced '(' in %r" % expr
    # Check every if(...) call has exactly 3 top-level comma-separated arguments.
    for m in re.finditer(r"\bif\s*\(", expr, flags=re.I):
        i = m.end()
        d, commas = 1, 0
        while i < len(expr) and d > 0:
            if expr[i] == "(":
                d += 1
            elif expr[i] == ")":
                d -= 1
            elif expr[i] == "," and d == 1:
                commas += 1
            i += 1
        if d != 0 or commas != 2:
            return "if() arity %d (want 3) in %r" % (commas + 1, expr)
    return None


# --- Offline double-buffered Magic 3 XML simulator ----------------------------

def _round_half_away(v):
    return math.floor(v + 0.5) if v >= 0 else -math.floor(-v + 0.5)


def _if(c, a, b):
    return a if c else b


_SIM_FUNCS = {
    "_if": _if,
    "min": min,
    "max": max,
    "abs": abs,
    "floor": math.floor,
    "ceil": math.ceil,
    "round": _round_half_away,
    "exp": math.exp,
    "log": lambda v: math.log(v) if v > 0 else -1e30,
    "log2": lambda v: math.log2(v) if v > 0 else -1e30,
    "pow": lambda a, b: a ** b,
    "sqrt": lambda v: math.sqrt(max(0.0, v)),
    "frac": lambda v: v - math.floor(v),
    "cos": math.cos,
    "sin": math.sin,
    "atan2": math.atan2,
    "pi": math.pi,
}


def _compile_exprtk(expr, global_lower_map):
    """Translate the ExprTk subset in Magic XML to Python code (case-insensitive Global lookup)."""
    def repl_word(m):
        w = m.group(0)
        wl = w.lower()
        if wl == "if":
            return "_if"
        if wl in ("and", "or", "not", "var", "x", "y"):
            return wl
        if wl in _SIM_FUNCS:
            return wl
        if wl in global_lower_map:
            return global_lower_map[wl]
        return w

    stmts = [s.strip() for s in expr.split(";") if s.strip()]
    lines = []
    for idx, s in enumerate(stmts):
        s_py = re.sub(r"\b[A-Za-z_]\w*\b", repl_word, s).replace("^", "**")
        if idx < len(stmts) - 1:
            m = re.fullmatch(r"var\s+(\w+)\s*:=\s*(.*)", s_py, re.S)
            if not m:
                raise SyntaxError("unsupported statement: %r" % s)
            lines.append("%s = %s" % (m.group(1), m.group(2)))
        else:
            lines.append("__r = " + s_py)
    return compile("\n".join(lines), expr[:48], "exec")


def _f32(v):
    return struct.unpack(">f", struct.pack(">f", float(v)))[0]


def simulate_xml(root, seconds, fps=60.0, overrides=None, seed=7):
    """Double-buffered Magic 3 simulator executing parsed XML <Globals> and <Node pluginName='OSCSender'>.

    Magic 3 verified semantics:
    - Every Global and OSCSender reads previous-frame Global values regardless of list order.
    - Every `calc` (and linked) Global starts at 0.0 at load regardless of XML `value`.
    - Manual Globals start at their XML `value`.
    - OSCSender emits an OSC float32 message only when its output value changes.

    overrides: optional callable(frame_idx, t, prev_globals) -> dict of {global_name: float} to apply
               before evaluating the frame (for manual control touches, React=0, or pad presses).
    Returns {"frames": [{"t": float, "messages": [{"addr": str, "args": [float]}]}],
             "non_finite": [(frame, where, val)], "globals_end": dict, "trace": dict}.
    """
    dt = 1.0 / float(fps)
    n_frames = int(round(seconds * fps))
    rng = random.Random(seed)
    cache = (mp.global_names(root), mp._sources(root))

    raw_globals = []
    for iv in mp.global_ivs(root):
        name = iv.get("name")
        src = mp.describe_source(iv, root, cache)
        val = float(iv.get("value", "0"))
        mods = mp.modifiers(iv)
        raw_globals.append((name, src, val, mods))

    gmap = {name.lower(): name for name, *_ in raw_globals}

    def compile_mods(mods):
        out = []
        for kind, p, expr, bypassed in mods:
            if bypassed:
                continue
            if kind == "Expression":
                out.append(("Expression", _compile_exprtk(expr, gmap)))
            else:
                out.append((kind, float(p)))
        return out

    g_specs = [(name, src, val, compile_mods(mods)) for name, src, val, mods in raw_globals]

    # Parse OSCSender nodes directly from XML.
    senders = []
    for s in mp.osc_senders(root):
        src = s["value_source"]
        src_global = src.split(":", 1)[1] if src and src.startswith("global:") else None
        senders.append({
            "addr": s["message"],
            "src_global": src_global,
            "mods": compile_mods(s["modifiers"]),
            "last_sent": 0.0,
        })

    # Initial previous-frame state: manual holds XML value; calc/linked start at 0.0.
    prev = {}
    mod_state = {}
    for name, src, val, mods in g_specs:
        prev[name] = val if src == "manual" else 0.0
        for mi, (kind, p) in enumerate(mods):
            key = (name, mi)
            if kind == "Smooth":
                mod_state[key] = 0.0
            elif kind == "Average":
                win = max(1, int(round(p * fps)))
                mod_state[key] = collections.deque([0.0] * win, maxlen=win)
            elif kind == "Increase":
                mod_state[key] = 0.0
            elif kind == "Trigger":
                mod_state[key] = [0.0, 0.0]  # [count, prev_in]

    non_finite = []
    frames = []
    trace = {a: [] for a in ("DropEvt", "DropEnv", "OutDrop", "OutDropEnv", "Build", "Breakdown")}

    def run_mods(owner, x, y, mods, env_prev):
        for mi, (kind, p) in enumerate(mods):
            key = (owner, mi)
            if kind == "Expression":
                ns = dict(_SIM_FUNCS)
                ns.update(env_prev)
                ns["x"] = x
                ns["y"] = y
                try:
                    exec(p, ns)
                    x = float(ns["__r"])
                except (ZeroDivisionError, OverflowError, ValueError):
                    x = 0.0
            elif kind == "Increase":
                mod_state[key] += (p + x) * dt
                x = mod_state[key]
            elif kind == "Smooth":
                s_val = p * mod_state[key] + (1.0 - p) * x
                mod_state[key] = s_val
                x = s_val
            elif kind == "Average":
                buf = mod_state[key]
                buf.append(x)
                x = sum(buf) / len(buf)
            elif kind == "Trigger":
                cnt, pin = mod_state[key]
                if x > p and pin <= p:
                    cnt += 1.0
                mod_state[key] = [cnt, x]
                x = cnt
            elif kind == "Random":
                x = x + rng.uniform(0.0, p)
            elif kind == "Clamp":
                x = min(p, x)
            else:
                raise NotImplementedError("modifier %r not handled by simulator" % kind)
        return x

    for f in range(n_frames):
        t = f * dt
        if overrides is not None:
            upd = overrides(f, t, prev)
            if upd:
                for k, v in upd.items():
                    prev[k] = float(v)

        # 1. Evaluate all OSCSenders against previous-frame Globals (Magic double-buffering).
        msgs = []
        for snd in senders:
            x0 = prev[snd["src_global"]] if snd["src_global"] is not None else 0.0
            v = run_mods("sender:" + snd["addr"], x0, snd["last_sent"], snd["mods"], prev)
            if not math.isfinite(v):
                non_finite.append((f, snd["addr"], v))
                continue
            v32 = _f32(v)
            if v32 != snd["last_sent"]:
                snd["last_sent"] = v32
                msgs.append({"addr": snd["addr"], "args": [v32]})
        frames.append({"t": t, "messages": msgs})

        # 2. Evaluate all Globals against previous-frame Globals.
        cur = {}
        for name, src, _val, mods in g_specs:
            if src == "manual":
                cur[name] = prev[name]
                continue
            if src == "calc":
                x0 = 0.0
            elif src.startswith("global:"):
                x0 = prev[src.split(":", 1)[1]]
            elif src.startswith("audio:") or src.startswith("osc:"):
                x0 = 0.0
            else:
                raise NotImplementedError("source %r not handled by simulator" % src)
            v = run_mods(name, x0, prev[name], mods, prev)
            if not math.isfinite(v):
                non_finite.append((f, name, v))
            cur[name] = v
        prev = cur
        for k in trace:
            if k in prev:
                trace[k].append(prev[k])

    return {"frames": frames, "non_finite": non_finite, "globals_end": prev, "trace": trace}


PLANET_SCENE = tsm.SLOTS[0]["scene"]   # the scene folder the Planet slot runs


def received(res):
    """The contract rows a receiver run read (its scene's rows), in contract order."""
    return [r for r in ACTIVE_ROWS if r["address"] in res["stats"]]


def run_js_receiver(frames, scene=None, controls_rows=None):
    scene = scene or PLANET_SCENE
    """Pipe simulated OSC frames into Node running three/kit/build.mjs:sceneRows() + controls.js:createControls()."""
    payload = {
        "controls": CONTRACT_ROWS if controls_rows is None else controls_rows,
        "scene": scene,
        "frames": frames,
    }
    script = (
        "import { readFileSync } from 'node:fs';\n"
        "import { sceneRows } from %s;\n"
        "import { createControls } from %s;\n"
        "const input = JSON.parse(readFileSync(0, 'utf8'));\n"
        "const rows = sceneRows(input.controls, input.scene);\n"
        "const ctrl = createControls(rows);\n"
        "const stats = {};\n"
        "for (const r of rows) {\n"
        "  stats[r.address] = {\n"
        "    name: r.name, kind: r.kind, min: r.min, max: r.max, default: r.default,\n"
        "    seen_min: Infinity, seen_max: -Infinity, final: r.default,\n"
        "    packets: 0, packets_after_2s: 0, total_hits: 0, hit_times: [], hit_frames: [],\n"
        "    peak_max: 0, out_of_range: 0, non_finite: 0,\n"
        "    win_b4_8: [], win_b8_12: [], win_b12_16: [], win_b16_24: [],\n"
        "    samples: [],\n"
        "  };\n"
        "}\n"
        "const byAddr = new Map(rows.map((r) => [r.address, r]));\n"
        "for (let fi = 0; fi < input.frames.length; fi++) {\n"
        "  const fr = input.frames[fi];\n"
        "  for (const m of fr.messages) {\n"
        "    const st = stats[m.addr];\n"
        "    if (!st) continue;\n"
        "    st.packets += 1;\n"
        "    if (fr.t >= 2.1) st.packets_after_2s += 1;\n"
        "    const raw = m.args[0];\n"
        "    if (typeof raw !== 'number' || !Number.isFinite(raw)) st.non_finite += 1;\n"
        "    else if (raw < st.min - 1e-6 || raw > st.max + 1e-6) st.out_of_range += 1;\n"
        "  }\n"
        "  ctrl.apply(fr.messages, fr.t);\n"
        "  for (const r of rows) {\n"
        "    const st = stats[r.address];\n"
        "    const v = ctrl.c[r.name];\n"
        "    if (v < st.seen_min) st.seen_min = v;\n"
        "    if (v > st.seen_max) st.seen_max = v;\n"
        "    st.final = v;\n"
        "    if (r.kind === 'trigger' && ctrl.hits[r.name] > 0) {\n"
        "      st.total_hits += ctrl.hits[r.name];\n"
        "      st.hit_times.push(fr.t);\n"
        "      st.hit_frames.push(fi);\n"
        "      if (ctrl.peak[r.name] > st.peak_max) st.peak_max = ctrl.peak[r.name];\n"
        "    }\n"
        "    if (fr.t >= 7.5 && fr.t < 15.0) st.win_b4_8.push(v);\n"
        "    if (fr.t >= 15.0 && fr.t < 22.5) st.win_b8_12.push(v);\n"
        "    if (fr.t >= 22.5 && fr.t < 30.0) st.win_b12_16.push(v);\n"
        "    if (fr.t >= 30.0 && fr.t < 45.0) st.win_b16_24.push(v);\n"
        "    if (r.address === '/vj/drop_env' || r.address === '/vj/level') st.samples.push([fr.t, v]);\n"
        "  }\n"
        "}\n"
        "for (const st of Object.values(stats)) {\n"
        "  for (const wk of ['win_b4_8', 'win_b8_12', 'win_b12_16', 'win_b16_24']) {\n"
        "    const a = st[wk];\n"
        "    st[wk] = a.length ? { max: Math.max(...a), mean: a.reduce((p, q) => p + q, 0) / a.length } : null;\n"
        "  }\n"
        "}\n"
        "process.stdout.write(JSON.stringify({ rows: rows.map((r) => r.address), stats }));\n"
    ) % (json.dumps("file://" + BUILD_MJS), json.dumps("file://" + CONTROLS_JS))
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=json.dumps(payload),
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(proc.stdout)


# --- Structural and static audit tests ----------------------------------------

class StructureTests(unittest.TestCase):
    def setUp(self):
        self.root = tsm.build_project(synthetic=False)
        self.syn_root = tsm.build_project(synthetic=True)

    def test_committed_projects_match_generator_and_pass_check_with_zero_warnings(self):
        for path, built in ((SHOW_PATH, self.root), (SYN_PATH, self.syn_root)):
            with self.subTest(project=os.path.basename(path)):
                self.assertTrue(os.path.isfile(path), "missing generated file: %s" % path)
                disk = mp.read(path)
                self.assertEqual(mp.diff(disk, built), [])
                self.assertEqual(mp.check(disk), [], "expected 0 errors and 0 warnings")
                rt = mp.parse(mp.encode(mp.serialize(disk)))
                self.assertEqual(mp.canonical(rt), mp.canonical(disk))

    def test_legacy_projects_unchanged_by_generator(self):
        for name, fn in (
            ("synthwave_pyramids.magic", lambda: sm.build(9201, "127.0.0.1", "CAM_OUT - Blender")),
            ("show.magic", show_magic.build),
        ):
            with self.subTest(project=name):
                committed = mp.read(os.path.join(PROJECTS, name))
                self.assertEqual(mp.diff(committed, sm.ET.fromstring(fn())), [])

    def test_one_sender_per_active_three_row_on_single_port_reachable_from_master(self):
        for label, root in (("live", self.root), ("synthetic", self.syn_root)):
            with self.subTest(build=label):
                senders = mp.osc_senders(root)
                addrs = [s["message"] for s in senders]
                self.assertEqual(len(addrs), len(set(addrs)))
                self.assertEqual(sorted(addrs), sorted(r["address"] for r in ACTIVE_ROWS))
                self.assertEqual({(s["ip"], s["port"]) for s in senders}, {(tsm.SCENE_IP, str(tsm.SCENE_PORT))})
                reached = reachable_nodes(root, "Master")
                for s in senders:
                    self.assertIn((s["scene"], s["id"]), reached)

    def test_slots_syphon_names_and_symmetric_missing_source_mix(self):
        info = mp.summary(self.root)["syphon"]
        self.assertEqual((info["on"], info["name"], info["size"]), (True, tsm.SYPHON_OUT, "1920x1080"))
        reached = reachable_nodes(self.root, "Master")
        prog = mp.find_scene(self.root, "Program")
        nodes = {n.get("id"): n for n in mp.scene_nodes(prog)}
        sy_nodes = [n for n in nodes.values() if n.get("pluginName") == "SyphonClient"]
        self.assertEqual([mp.param(n, "Server").get("value") for n in sy_nodes], [s["syphon_server"] for s in tsm.SLOTS])
        for n in sy_nodes:
            self.assertIn(("Program", n.get("id")), reached)
            self.assertTrue(mp.param(n, "Server").get("value").endswith(" - " + tsm.SYPHON_APP))
        sel = next(n for n in nodes.values() if n.get("pluginName") == "InputSelector")
        mix = next(n for n in nodes.values() if n.get("pluginName") == "Mix")
        # InputSelector pins: [slot1, Mix(slot1, slot2), slot2]
        sel_inputs = [nodes[c.get("id")].get("pluginName") for c in sel.find("Children")]
        self.assertEqual(sel_inputs, ["SyphonClient", "Mix", "SyphonClient"])
        mix_inputs = [nodes[c.get("id")].get("pluginName") for c in mix.find("Children")]
        self.assertEqual(mix_inputs, ["SyphonClient", "SyphonClient"])
        inp_iv = mp.param(sel, "Input #")
        self.assertEqual(mp.global_names(self.root)[inp_iv.get("feature")], tsm.MIX_GLOBAL)
        expr = [e for _k, _p, e, _b in mp.modifiers(inp_iv) if e][0]
        code = _compile_exprtk(expr, {})
        for mix_val, want_pin in ((0.0, 0), (0.01, 0), (0.5, 1), (0.99, 2), (1.0, 2)):
            with self.subTest(SceneMix=mix_val):
                ns = dict(_SIM_FUNCS, x=mix_val, y=0.0)
                exec(code, ns)
                self.assertEqual(ns["__r"], want_pin)

    def test_case_insensitive_global_uniqueness_no_exprtk_collisions_and_syntax(self):
        exprtk_low = {w.lower() for w in mp.EXPRTK_WORDS}
        for label, root in (("live", self.root), ("synthetic", self.syn_root)):
            with self.subTest(build=label):
                gnames = [iv.get("name") for iv in mp.global_ivs(root)]
                lows = [n.lower() for n in gnames]
                self.assertEqual(len(lows), len(set(lows)), "case-insensitive Global duplicate")
                self.assertEqual(set(lows) & exprtk_low, set(), "EXPRTK_WORDS collision")
                for iv in root.iter("InputValue"):
                    for kind, _p, expr, _b in mp.modifiers(iv):
                        if kind == "Expression" and expr is not None:
                            err = check_exprtk_syntax(expr)
                            self.assertIsNone(err)

    def test_every_control_global_starts_at_contract_default_and_senders_clamp(self):
        globs = {iv.get("name"): iv for iv in mp.global_ivs(self.root)}
        senders = {s["message"]: s for s in mp.osc_senders(self.root)}
        _, row_names = tsm.build_globals_spec(ACTIVE_ROWS, tsm.MUSIC_TABLE)
        for r in ACTIVE_ROWS:
            addr = r["address"]
            ctl_name = row_names[addr]["ctl"]
            with self.subTest(address=addr):
                self.assertIn(ctl_name, globs)
                self.assertEqual(globs[ctl_name].get("linked"), "0")
                self.assertAlmostEqual(float(globs[ctl_name].get("value")), r["default"], places=6)
                expr = senders[addr]["modifiers"][0][2]
                self.assertIn("min(%g, max(%g," % (r["max"], r["min"]), expr)
                if r["kind"] == "trigger":
                    self.assertNotIn("Clock", expr, "trigger sender must have zero startup jitter")

    def test_song_rows_read_analysis_globals(self):
        globs = {iv.get("name"): iv for iv in mp.global_ivs(self.root)}
        senders = {s["message"]: s for s in mp.osc_senders(self.root)}

        def referenced_globals(start):
            seen, stack = set(), [start]
            while stack:
                cur = stack.pop()
                if cur in seen or cur not in globs:
                    continue
                seen.add(cur)
                iv = globs[cur]
                if iv.get("layerID") == str(mp.GLOBAL_LAYER):
                    stack.append(mp.global_names(self.root)[iv.get("feature")])
                for _k, _p, expr, _b in mp.modifiers(iv):
                    if expr:
                        stack.extend(mp.expression_identifiers(expr))
            return seen

        cases = [
            ("/vj/build", "Build"),
            ("/vj/breakdown", "Breakdown"),
            ("/vj/drop", "DropEvt"),
            ("/vj/drop_env", "DropEnv"),
        ]
        for addr, want_global in cases:
            with self.subTest(address=addr, want=want_global):
                out_g = senders[addr]["value_source"].split(":", 1)[1]
                self.assertIn(want_global, referenced_globals(out_g))


class ExtensibilityTests(unittest.TestCase):
    """Data-only extensibility: missing music entry fails, unslotted rows get no sender, colliding names build cleanly."""

    def test_missing_music_table_entry_fails_loudly(self):
        extra = {
            "address": "/vj/unmapped_row", "kind": "float", "min": 0, "max": 1, "default": 0.2,
            "group": "Song", "plain": "Unmapped.", "label": "Unmapped",
            "blender": None, "godot": None, "three": {"scenes": ["core"]},
        }
        with self.assertRaises(KeyError):
            tsm.build_project(rows=list(CONTRACT_ROWS) + [extra])

    def test_unslotted_and_single_slot_row_filtering(self):
        planet_only = {
            "address": "/vj/planet_accent", "kind": "float", "min": 0, "max": 1, "default": 0.25,
            "group": "Song", "plain": "Planet only.", "label": "Planet Accent",
            "blender": None, "godot": None, "three": {"scenes": [PLANET_SCENE]},
        }
        orphan = {
            "address": "/vj/orphan_slot_row", "kind": "float", "min": 0, "max": 1, "default": 0.0,
            "group": "Song", "plain": "No slot reads this.", "label": "Orphan Row",
            "blender": None, "godot": None, "three": {"scenes": ["other_unslotted"]},
        }
        rows = list(CONTRACT_ROWS) + [planet_only, orphan]
        table = dict(tsm.MUSIC_TABLE)
        table["/vj/planet_accent"] = {"steered": True, "expr": "{ctl} + {follow}*(EnergyNow - {ctl})", "pulse": None, "plain": "Test."}
        table["/vj/orphan_slot_row"] = {"steered": False, "expr": "{ctl}", "pulse": None, "plain": "Test."}

        # Full two-slot build: includes planet_accent, excludes orphan_slot_row.
        root_both = tsm.build_project(rows=rows, music_table=table, slots=tsm.SLOTS)
        sent_both = {s["message"] for s in mp.osc_senders(root_both)}
        self.assertIn("/vj/planet_accent", sent_both)
        self.assertNotIn("/vj/orphan_slot_row", sent_both)
        self.assertEqual(mp.check(root_both), [])

        # Colossus-only build: excludes planet_accent as well.
        root_col = tsm.build_project(rows=rows, music_table=table, slots=(tsm.SLOTS[1],))
        sent_col = {s["message"] for s in mp.osc_senders(root_col)}
        self.assertNotIn("/vj/planet_accent", sent_col)
        self.assertEqual(mp.check(root_col), [])

        # Verify Node controls.js isolation on planet_only row.
        sim = simulate_xml(root_both, seconds=3.0, fps=60.0)
        res_planet = run_js_receiver(sim["frames"], scene=PLANET_SCENE, controls_rows=rows)
        res_col = run_js_receiver(sim["frames"], scene=tsm.SLOTS[1]["scene"], controls_rows=rows)
        self.assertIn("/vj/planet_accent", res_planet["rows"])
        self.assertNotIn("/vj/planet_accent", res_col["rows"])
        self.assertAlmostEqual(res_planet["stats"]["/vj/planet_accent"]["final"], 0.25, places=4)

    def test_colliding_future_rows_build_cleanly_without_breaking_analysis(self):
        future_cases = [
            ("/vj/low", "min(1, max(0, {ctl} + {follow}*(Low - {ctl})))", True),
            ("/vj/mid", "min(1, max(0, {ctl} + {follow}*(Mid - {ctl})))", True),
            ("/vj/bars", "floor({ctl}*15.999)", False),
            ("/vj/sin", "min(1, max(0, {ctl} + {follow}*(Air - {ctl})))", True),
            ("/vj/min", "{ctl}", False),
        ]
        rows = list(CONTRACT_ROWS)
        table = dict(tsm.MUSIC_TABLE)
        for addr, expr, steered in future_cases:
            rows.append({
                "address": addr, "kind": "int" if addr == "/vj/bars" else "float",
                "min": 0, "max": 15 if addr == "/vj/bars" else 1, "default": 0,
                "group": "Song", "plain": "Future colliding row.", "label": "Future " + addr[4:],
                "blender": None, "godot": None, "three": {"scenes": ["core"]},
            })
            table[addr] = {"steered": steered, "expr": expr, "pulse": None, "plain": "Future."}
        root = tsm.build_project(rows=rows, music_table=table)
        self.assertEqual(mp.check(root), [])
        gnames = [iv.get("name") for iv in mp.global_ivs(root)]
        self.assertEqual(len(gnames), len({n.lower() for n in gnames}))
        for kept in ("Low", "Mid", "Bars", "Build", "Breakdown", "DropEvt", "DropEnv"):
            self.assertIn(kept, gnames)
        sent = {s["message"] for s in mp.osc_senders(root)}
        for addr, *_ in future_cases:
            with self.subTest(address=addr):
                self.assertIn(addr, sent)


# --- Offline double-buffered XML simulation + Node controls.js oracle ---------

class SimulationTests(unittest.TestCase):
    def test_silence_boot_10s_zero_misfires_zero_drift_exact_defaults(self):
        root = mp.read(SHOW_PATH)
        sim = simulate_xml(root, seconds=10.0, fps=60.0)
        self.assertEqual(sim["non_finite"], [])
        for scene in tuple(s["scene"] for s in tsm.SLOTS):
            with self.subTest(scene=scene):
                res = run_js_receiver(sim["frames"], scene=scene)
                for r in received(res):
                    st = res["stats"][r["address"]]
                    self.assertEqual(st["non_finite"], 0, r["address"])
                    self.assertEqual(st["out_of_range"], 0, r["address"])
                    if r["kind"] == "trigger":
                        self.assertEqual(st["total_hits"], 0, "%s misfired on boot/silence" % r["address"])
                        self.assertEqual(st["packets"], 0, "%s sent packets in silence" % r["address"])
                    else:
                        self.assertEqual(st["packets_after_2s"], 0, "%s drifted after boot jitter" % r["address"])
                        self.assertAlmostEqual(st["final"], r["default"], places=5, msg=r["address"])
                        if r["kind"] == "int":
                            self.assertEqual(st["seen_min"], r["default"], "%s rounded wrong during jitter" % r["address"])
                            self.assertEqual(st["seen_max"], r["default"], "%s rounded wrong during jitter" % r["address"])

    def test_int_boot_jitter_never_rounds_to_wrong_integer(self):
        root = mp.read(SHOW_PATH)
        for ctl_val, want_int in ((0.0, 0), (0.5, 5), (1.0, 11)):
            with self.subTest(CtlCam=ctl_val, want=want_int):
                sim = simulate_xml(root, seconds=3.0, fps=60.0, overrides=lambda f, t, p, v=ctl_val: {"CtlCam": v})
                sent_vals = [m["args"][0] for fr in sim["frames"] for m in fr["messages"] if m["addr"] == "/vj/cam"]
                self.assertTrue(sent_vals, "expected boot jitter to publish /vj/cam")
                for v in sent_vals:
                    self.assertTrue(0.0 <= v <= 11.0, "out of range %r" % v)
                    self.assertEqual(round(v), want_int, "jittered %r rounded to %d != %d" % (v, round(v), want_int))
                res = run_js_receiver(sim["frames"], scene=PLANET_SCENE)
                st = res["stats"]["/vj/cam"]
                self.assertEqual(st["final"], want_int)
                self.assertEqual(st["seen_max"], want_int)
                self.assertEqual(st["packets_after_2s"], 0)

    def test_manual_trigger_pads_fire_clean_single_edges_in_silence(self):
        root = mp.read(SHOW_PATH)

        def press_pads(f, t, _prev):
            return {
                "CtlHit": 1.0 if 3.0 <= t < 3.1 else 0.0,
                "CtlShock": 1.0 if 4.0 <= t < 4.1 else 0.0,
                "CtlDrop": 1.0 if 5.0 <= t < 5.1 else 0.0,
            }

        sim = simulate_xml(root, seconds=7.0, fps=60.0, overrides=press_pads)
        self.assertEqual(sim["non_finite"], [])
        res = run_js_receiver(sim["frames"], scene=PLANET_SCENE)
        for addr, want_peak in (("/vj/hit", 1.0), ("/vj/shock", 1.5), ("/vj/drop", 1.0)):
            with self.subTest(address=addr):
                st = res["stats"][addr]
                self.assertEqual(st["total_hits"], 1)
                self.assertAlmostEqual(st["peak_max"], want_peak, places=4)
                self.assertEqual(st["final"], 0.0)

    def test_synthetic_24_bar_song_at_60_and_120_fps(self):
        root = mp.read(SYN_PATH)
        for fps in (60.0, 120.0):
            with self.subTest(fps=fps):
                sim = simulate_xml(root, seconds=46.0, fps=fps, seed=11)
                self.assertEqual(sim["non_finite"], [])
                res = run_js_receiver(sim["frames"], scene=PLANET_SCENE)
                stats = res["stats"]

                # Every row stays in [min, max] with zero non-finite values.
                for r in received(res):
                    st = stats[r["address"]]
                    self.assertEqual(st["non_finite"], 0, r["address"])
                    self.assertEqual(st["out_of_range"], 0, r["address"])
                    self.assertGreaterEqual(st["seen_min"], r["min"] - 1e-6, r["address"])
                    self.assertLessEqual(st["seen_max"], r["max"] + 1e-6, r["address"])

                # Bars 8..12 (15..22.5 s): /vj/breakdown rises strongly vs bars 4..8.
                bd = stats["/vj/breakdown"]
                self.assertGreater(bd["win_b8_12"]["max"], 0.65)
                self.assertGreater(bd["win_b8_12"]["mean"], bd["win_b4_8"]["mean"] + 0.35)

                # Bars 12..16 (22.5..30 s): /vj/build rises strongly vs bars 4..8.
                bu = stats["/vj/build"]
                self.assertGreater(bu["win_b12_16"]["max"], 0.55)
                self.assertGreater(bu["win_b12_16"]["mean"], bu["win_b4_8"]["mean"] + 0.30)

                # Bar 16 (~30 s): /vj/drop fires a rising edge hop-aligned with /vj/drop_env peaking at 1 and decaying ~6 s.
                # Note: synthwave_magic.SYNTHETIC["Low"] steps from 0.03 to 0.08 at bar 12 (22.5 s), which also trips
                # synthwave_magic's unmodified DropEvt once before bar 16; assert the bar-16 drop explicitly.
                dr = stats["/vj/drop"]
                de = stats["/vj/drop_env"]
                self.assertGreaterEqual(dr["total_hits"], 1)
                bar16 = [(f, t) for f, t in zip(dr["hit_frames"], dr["hit_times"]) if 29.5 <= t <= 31.5]
                self.assertEqual(len(bar16), 1, "expected 1 drop hit at bar 16, got hit_times=%s" % dr["hit_times"])
                drop_frame, drop_t = bar16[0]
                self.assertLess(de["samples"][drop_frame - 1][1], 0.05, "drop_env rose before /vj/drop")
                self.assertGreaterEqual(de["samples"][drop_frame][1], 0.99, "hop alignment: drop_env must peak on the exact drop frame")
                mid_idx = min(len(de["samples"]) - 1, drop_frame + int(round(3.0 * fps)))
                end_idx = min(len(de["samples"]) - 1, drop_frame + int(round(6.2 * fps)))
                self.assertTrue(0.45 <= de["samples"][mid_idx][1] <= 0.55, "drop_env mid-decay %.3f" % de["samples"][mid_idx][1])
                self.assertLessEqual(de["samples"][end_idx][1], 0.05, "drop_env end-decay %.3f" % de["samples"][end_idx][1])

                # /vj/shock fires rising edges including 1.5 at the drop.
                sh = stats["/vj/shock"]
                self.assertGreaterEqual(sh["total_hits"], 4)
                self.assertAlmostEqual(sh["peak_max"], 1.5, places=3)

                # Steered audio rows move meaningfully.
                for addr in ("/vj/level", "/vj/bass", "/vj/beat", "/vj/hue", "/vj/intensity", "/vj/strobe"):
                    st = stats[addr]
                    self.assertGreater(st["seen_max"] - st["seen_min"], 0.05, "%s did not move meaningfully" % addr)

    def test_takeover_suspends_and_restores_music_steering(self):
        root = mp.read(SYN_PATH)

        # Set CtlTakeover = 0.1 (6.0 s pause). Touch CtlLevel to 0.88 at t = 4.0 s.
        def touch_level(f, t, _prev):
            upd = {"CtlTakeover": 0.1}
            if t >= 4.0:
                upd["CtlLevel"] = 0.88
            return upd

        sim = simulate_xml(root, seconds=15.0, fps=60.0, overrides=touch_level, seed=11)
        self.assertEqual(sim["non_finite"], [])
        res = run_js_receiver(sim["frames"], scene=PLANET_SCENE)
        samples = res["stats"]["/vj/level"]["samples"]

        during = [v for t, v in samples if 4.3 <= t <= 9.8]
        after = [v for t, v in samples if 11.0 <= t <= 14.5]
        self.assertTrue(all(abs(v - 0.88) < 1e-4 for v in during), "music bled through during Takeover: min=%.4f max=%.4f" % (min(during), max(during)))
        self.assertGreater(max(after) - min(after), 0.10, "music steering did not return after Takeover expired")

    def test_react_zero_holds_defaults_during_synthetic_song(self):
        root = mp.read(SYN_PATH)
        sim = simulate_xml(root, seconds=46.0, fps=60.0, overrides=lambda f, t, p: {"React": 0.0}, seed=11)
        self.assertEqual(sim["non_finite"], [])
        res = run_js_receiver(sim["frames"], scene=PLANET_SCENE)
        for r in received(res):
            st = res["stats"][r["address"]]
            with self.subTest(address=r["address"]):
                if r["kind"] == "trigger":
                    self.assertEqual(st["total_hits"], 0, "%s fired with React=0" % r["address"])
                else:
                    self.assertAlmostEqual(st["final"], r["default"], places=5)
                    self.assertEqual(st["packets_after_2s"], 0, "%s moved after boot jitter with React=0" % r["address"])


if __name__ == "__main__":
    unittest.main()
