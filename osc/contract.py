"""The /vj/* contract as data. contract.json is the one source; this module reads it and
writes its three copies that cannot import it:

    python3 osc/contract.py sync     rewrite the table in CONTROLS.md, the SCALES block in blender/blender_osc_bridge.py and
                                     the manual for viewers in README.md (between the osc-manual markers)
    python3 osc/contract.py check    exit 1 when a copy is out of step or a row is malformed (tests/test_contract.py does the same)
    python3 osc/contract.py table    print the table
    python3 osc/contract.py manual   print the README manual

The manual is made from each row's `group` and `plain` fields (one everyday sentence on what a viewer sees change) and
from the pictures that exist in docs/images/readme/osc/: <name>-blender.jpg and <name>-godot.jpg, name = the address
without /vj/. A cell without a file stays empty.

A row's `direction` says who sends it: "to_scene" (the default, Magic sends and the scenes read) or "to_magic" (a scene sends
and Magic reads, on udp MAGIC_PORT). Only "to_scene" rows are inputs: the bridge's SCALES, the QLC+ fixture and the scene
pages leave the others out.

A row a three.js scene reads says in `three.scenes` which: "core" (every three.js scene) or a folder name under three/scenes/.
An optional `three.effects` dict maps names from `three.scenes` to one Markdown-safe sentence on what that scene shows.
three/kit/build.mjs builds a scene's control list from `three.scenes`.

Validation separates hard errors (`problems()`) from warnings (`warnings()`):
- Hard errors fail `contract.py check` and `contract.py sync`: `three` on a `"to_magic"` row, unknown `three` keys, missing/empty/duplicate/non-string `three.scenes`, a scene name not in `{"core"} | THREE_PLANNED_SCENES | three_built_scenes()`, or invalid `three.effects` (non-dict, key not in `three.scenes`, empty/multiline/pipe value).
- Warnings print cleanly without failing `check`: a name in `THREE_PLANNED_SCENES` (`swarm`, `gravity_lattice`) whose `three/scenes/<name>/scene.js` does not exist yet.

Every Blender row says in `blender.scenes` which Blender scenes read it: "planet" (synthwave_planet), "island"
(synthwave_pyramids), "robot" (the live Robot scene, robot/). The manual's Scene column names the scenes unless they are the planet and the island.

Standard library only. Wire units: a continuous control is 0..1, an index is an integer, a trigger keeps its strength.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONTRACT_JSON = os.path.join(HERE, "contract.json")
CONTROLS_MD = os.path.join(HERE, "CONTROLS.md")
BRIDGE_PY = os.path.join(ROOT, "blender", "blender_osc_bridge.py")
README_MD = os.path.join(ROOT, "README.md")
MANUAL_IMAGES = os.path.join("docs", "images", "readme", "osc")      # relative to ROOT, as the README links it

TABLE_BEGIN, TABLE_END = "<!-- contract-table:begin -->", "<!-- contract-table:end -->"
MANUAL_BEGIN, MANUAL_END = "<!-- osc-manual:begin -->", "<!-- osc-manual:end -->"
BLENDER_SCENES = ("planet", "island", "robot", "borg")     # blender.scenes: the Blender scenes that read a row (synthwave_planet, synthwave_pyramids, the live Robot scene)
THREE_PLANNED_SCENES = ("swarm", "gravity_lattice")      # declared three.js show slots (allowed with a warning until three/scenes/<name>/scene.js exists)
THREE_KEYS = frozenset(("scenes", "effects"))
DIRECTIONS = ("to_scene", "to_magic")             # direction: who sends the row; absent means "to_scene"
MAGIC_PORT = 9202                                  # Magic's OSC input, where a "to_magic" row is sent
SYNTHWAVE_SCENES = ("planet", "island")            # the synthwave show's scenes (synthwave_runtime.py); the manual calls a row of both "Blender"
GROUPS = ["Light and colour", "Song", "Sky, sun and moon", "Ground, water and things on it", "Fog", "Camera", "Triggers",
          "Gravity Lattice", "Lens", "Light effects", "Colour grade", "Pulse effects", "Drive", "Skin", "SYNTH-BORG", "Robot", "Godot only"]
SCALES_BEGIN = "# --- contract:begin (generated from osc/contract.json by `python3 osc/contract.py sync`, do not edit) ---"
SCALES_END = "# --- contract:end ---"


def load(path=CONTRACT_JSON):
    with open(path) as f:
        return json.load(f)["controls"]


def direction(row):
    return row.get("direction", "to_scene")


def inputs(rows=None):
    """The rows a scene reads: direction "to_scene"."""
    rows = load() if rows is None else rows
    return [r for r in rows if direction(r) == "to_scene"]


def three_built_scenes(root=ROOT):
    """Sorted folder names under three/scenes/ that hold a scene.js entry point."""
    scenes_dir = os.path.join(root, "three", "scenes")
    if not os.path.isdir(scenes_dir):
        return ()
    return tuple(sorted(
        name for name in os.listdir(scenes_dir)
        if os.path.isfile(os.path.join(scenes_dir, name, "scene.js"))
    ))


def three_known_scenes(root=ROOT):
    """Valid scene names in `three.scenes`: 'core', built scene.js folders, and declared slots."""
    return {"core"} | set(THREE_PLANNED_SCENES) | set(three_built_scenes(root))


def three_rows(name, rows=None):
    """The rows three.js scene `name` reads, matching three/kit/build.mjs:sceneRows()."""
    return [
        r for r in inputs(rows)
        if r.get("three") and ("core" in r["three"]["scenes"] or name in r["three"]["scenes"])
    ]


def problems(rows=None, root=ROOT):
    """Hard contract errors: unknown direction, malformed three/blender fields, unknown scene names,
    incompatible direction, or bad three.effects."""
    rows = load() if rows is None else rows
    known_three = three_known_scenes(root)
    out = []
    for r in rows:
        addr = r["address"]
        if direction(r) not in DIRECTIONS:
            out.append("%s: direction %r, known %s" % (addr, r.get("direction"), list(DIRECTIONS)))
        t = r.get("three")
        if t is not None:
            if not isinstance(t, dict):
                out.append("%s: three must be an object" % addr)
            else:
                if direction(r) == "to_magic":
                    out.append("%s: three is incompatible with direction 'to_magic'" % addr)
                extra = sorted(set(t) - THREE_KEYS)
                if extra:
                    out.append("%s: three has unknown keys %s" % (addr, extra))
                ts = t.get("scenes")
                valid_scenes = False
                if not isinstance(ts, list) or not ts:
                    out.append("%s: three.scenes missing or empty" % addr)
                elif any(not isinstance(x, str) or not x or x != x.strip() for x in ts):
                    out.append("%s: three.scenes must contain non-empty strings" % addr)
                elif len(set(ts)) != len(ts):
                    out.append("%s: three.scenes has duplicates %s" % (addr, ts))
                else:
                    bad = [x for x in ts if x not in known_three]
                    if bad:
                        out.append("%s: three.scenes unknown %s, known %s" % (addr, bad, sorted(known_three)))
                    else:
                        valid_scenes = True
                if "effects" in t:
                    eff = t["effects"]
                    if not isinstance(eff, dict):
                        out.append("%s: three.effects must be an object" % addr)
                    else:
                        allowed = set(ts) if valid_scenes else (set(x for x in ts if isinstance(x, str)) if isinstance(ts, list) else set())
                        for k, v in eff.items():
                            if not isinstance(k, str) or k not in allowed:
                                out.append("%s: three.effects key %r not in three.scenes %s" % (addr, k, ts))
                            if not isinstance(v, str) or not v.strip() or "|" in v or "\n" in v or "\r" in v:
                                out.append("%s: three.effects[%r] must be a non-empty Markdown-safe string" % (addr, k))
        b = r.get("blender")
        if b is None:
            continue
        s = b.get("scenes")
        if not isinstance(s, list) or not s:
            out.append("%s: blender.scenes missing or empty" % addr)
            continue
        bad = [x for x in s if x not in BLENDER_SCENES]
        if bad or len(set(s)) != len(s):
            out.append("%s: blender.scenes %s, known %s" % (addr, s, list(BLENDER_SCENES)))
    return out


def warnings(rows=None, root=ROOT):
    """Non-fatal contract warnings: planned three.js slot names whose scene.js does not exist yet."""
    rows = load() if rows is None else rows
    built = set(three_built_scenes(root))
    out = []
    for r in rows:
        t = r.get("three")
        if not isinstance(t, dict) or not isinstance(t.get("scenes"), list):
            continue
        for x in t["scenes"]:
            if isinstance(x, str) and x in THREE_PLANNED_SCENES and x not in built:
                out.append("%s: three.scenes names planned scene %r without three/scenes/%s/scene.js" % (r["address"], x, x))
    return out


def by_address(rows=None):
    return {r["address"]: r for r in (rows or load())}


def scene_value(row, who, wire):
    """The value `who` ("blender" or "godot") works with for a wire value. Floats scale linearly
    onto the scene range, an index rounds to an integer inside the wire range, a trigger passes through.
    None when the scene does not use the address or sends it (direction "to_magic")."""
    scene = row.get(who)
    if scene is None or direction(row) != "to_scene":
        return None
    if row["kind"] == "trigger":
        return float(wire)
    wire = min(max(float(wire), row["min"]), row["max"])
    if row["kind"] == "int":
        return int(round(wire))
    u = (wire - row["min"]) / (row["max"] - row["min"])
    return scene["min"] + u * (scene["max"] - scene["min"])


# ---------------------------------------------------------------- renderings

def _g(v):
    return "%g" % v


def _wire(row):
    if row["kind"] == "float":
        return "0..1, default %s" % _g(row["default"])
    if row["kind"] == "int":
        return "integer %s..%s, default %s" % (_g(row["min"]), _g(row["max"]), _g(row["default"]))
    return "trigger 0..%s, default %s" % (_g(row["max"]), _g(row["default"]))


def _cell(row, who):
    scene = row.get(who)
    if scene is None:
        return "not used"
    if "min" in scene and row["kind"] == "float":
        unit = (" " + scene["unit"]) if scene.get("unit") else ""
        at = scene_value(row, who, row["default"])
        head = "%s..%s%s, default %s. " % (_g(scene["min"]), _g(scene["max"]), unit, "%.4g" % at)
        if scene["min"] == 0 and scene["max"] == 1 and not unit:
            head = ""
        return head + scene["effect"]
    return scene["effect"]


def _three_cell(row):
    t = row.get("three")
    if t is None:
        return "not used"
    scenes = t["scenes"]
    effects = t.get("effects") or {}
    if not effects:
        return ", ".join(scenes)
    return "; ".join("%s: %s" % (s, effects[s]) if s in effects else s for s in scenes)


def render_table(rows=None):
    rows = load() if rows is None else rows
    lines = ["| Address | Wire | Blender (`blender/scenes`) | Godot (`godot/colossus`) | three.js (`three/scenes`) |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append("| `%s` | %s | %s | %s | %s |" % (r["address"], _wire(r), _cell(r, "blender"), _cell(r, "godot"), _three_cell(r)))
    return "\n".join(lines)


def render_scales(rows=None):
    """The SCALES dict the bridge embeds: address -> (kind, wire min, wire max, scene min, scene max), Blender input rows only."""
    out = [SCALES_BEGIN, "SCALES = {"]
    for r in inputs(rows):
        b = r.get("blender")
        if b is None:
            continue
        smin, smax = (b.get("min"), b.get("max")) if r["kind"] == "float" else (None, None)
        out.append("    %r: (%r, %r, %r, %r, %r)," % (r["address"], r["kind"], r["min"], r["max"], smin, smax))
    out += ["}", SCALES_END]
    return "\n".join(out)


def _scenes(row):
    b = row["blender"]
    blender = None if b is None else "Blender" if set(b["scenes"]) == set(SYNTHWAVE_SCENES) else "Blender " + " and ".join(b["scenes"])
    if blender is None:
        if row["godot"]:
            return "Godot"
        t = row.get("three")
        if t and t.get("scenes") != ["core"]:
            return "three.js " + " and ".join(t["scenes"])
        return "three.js"
    if direction(row) == "to_magic":
        return "sent by %s to Magic" % blender
    if row["godot"] is None:
        return blender
    return "both" if blender == "Blender" else "Godot, " + blender


def _pictures(row, root=ROOT):
    """The picture cell: one image per scene that has a file, a pair low | high (before | during for a trigger, the shots for /vj/cam)."""
    name = row["address"][len("/vj/"):]
    what = "before | during" if row["kind"] == "trigger" else "the shots" if row["address"] == "/vj/cam" else "low | high"
    out = []
    for who, label in (("blender", "Blender"), ("godot", "Godot")):
        rel = os.path.join(MANUAL_IMAGES, "%s-%s.jpg" % (name, who)).replace(os.sep, "/")
        if row[who] and os.path.exists(os.path.join(root, rel)):
            out.append('<img src="%s" width="360" alt="%s, %s: %s"><br><sub>%s, %s</sub>' % (rel, row["address"], label, what, label, what))
    return "<br>".join(out)


SHOT_SCENES = [("godot", "Godot, Colossus")]


def shot_picture(scene, index, root=ROOT):
    rel = os.path.join(MANUAL_IMAGES, "cam-%s-%d.jpg" % (scene, index)).replace(os.sep, "/")
    if os.path.exists(os.path.join(root, rel)):
        return '<img src="%s" width="200" alt="%s, shot %d">' % (rel, scene, index)
    return ""


def render_shots(row, root=ROOT):
    """The cameras part under /vj/cam: per scene one table of number, name, what it shows and a small picture."""
    out = ["", "**Cameras for `/vj/cam`**: the number picks the shot.", ""]
    for key, label in SHOT_SCENES:
        shots = row.get("shots", {}).get(key) or []
        if not shots:
            out += ["*%s*: the shots are not listed yet." % label, ""]
            continue
        out += ["*%s*" % label, "", "| Number | Name | What it shows | Picture |", "|---|---|---|---|"]
        out += ["| %d | %s | %s | %s |" % (s["index"], s["name"], s["shows"], shot_picture(key, s["index"], root)) for s in shots]
        out.append("")
    return out


def render_manual(rows=None, root=ROOT):
    """The README manual: one small table per group, the first group open, the others folded."""
    rows = rows or load()
    out = []
    for i, group in enumerate(GROUPS):
        members = [r for r in rows if r["group"] == group]
        out += ["<details%s>" % (" open" if i == 0 else ""), "<summary><b>%s</b> (%d)</summary>" % (group, len(members)), "",
                "| Address | What you see | Wire | Scene | Picture |", "|---|---|---|---|---|"]
        for r in members:
            out.append("| `%s` | %s | %s | %s | %s |" % (r["address"], r["plain"], _wire(r), _scenes(r), _pictures(r, root)))
        for r in members:
            if r.get("shots") is not None:
                out += render_shots(r, root)
        out += ["", "</details>", ""]
    return "\n".join(out).rstrip("\n")


def _between(text, begin, end):
    i, j = text.index(begin), text.index(end)
    return i + len(begin), j


def spliced(text, begin, end, body, keep_markers):
    i, j = _between(text, begin, end)
    if keep_markers:
        return text[:i] + "\n" + body + "\n" + text[j:]
    return text[:text.index(begin)] + body + text[j + len(end):]


def current_table(text):
    i, j = _between(text, TABLE_BEGIN, TABLE_END)
    return text[i:j].strip("\n")


def current_manual(text):
    i, j = _between(text, MANUAL_BEGIN, MANUAL_END)
    return text[i:j].strip("\n")


def current_scales(text):
    return text[text.index(SCALES_BEGIN):text.index(SCALES_END) + len(SCALES_END)]


def sync():
    rows = load()
    bad = problems(rows)
    if bad:
        raise SystemExit("contract.json: " + "; ".join(bad))
    for w in warnings(rows):
        print("warning: " + w, file=sys.stderr)
    for path, begin, end, body, keep in ((CONTROLS_MD, TABLE_BEGIN, TABLE_END, render_table(rows), True),
                                         (BRIDGE_PY, SCALES_BEGIN, SCALES_END, render_scales(rows), False),
                                         (README_MD, MANUAL_BEGIN, MANUAL_END, render_manual(rows), True)):
        with open(path) as f:
            text = f.read()
        new = spliced(text, begin, end, body, keep)
        if new != text:
            with open(path, "w") as f:
                f.write(new)
            print("wrote", os.path.relpath(path, ROOT))


def stale():
    rows = load()
    out = []
    with open(CONTROLS_MD) as f:
        if current_table(f.read()) != render_table(rows):
            out.append("osc/CONTROLS.md table")
    with open(BRIDGE_PY) as f:
        if current_scales(f.read()) != render_scales(rows):
            out.append("blender/blender_osc_bridge.py SCALES")
    with open(README_MD) as f:
        if current_manual(f.read()) != render_manual(rows):
            out.append("README.md manual")
    return out


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    if cmd == "sync":
        sync()
    elif cmd == "table":
        print(render_table())
    elif cmd == "manual":
        print(render_manual())
    elif cmd == "check":
        rows = load()
        for w in warnings(rows):
            print("warning: " + w)
        s = problems(rows) + stale()
        for name in s:
            print(name if ":" in name else "out of step with contract.json: " + name)
        return 1 if s else 0
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
