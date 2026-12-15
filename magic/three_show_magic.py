#!/usr/bin/env python3
"""Builds projects/three_show.magic (and --synthetic projects/three_show_synthetic.magic):
the Magic Music Visuals 3 project for the three.js slots (Planet + Colossus).

    python3 magic/three_show_magic.py [--port 9201] [--out FILE]
    python3 magic/three_show_magic.py --synthetic --out magic/projects/three_show_synthetic.magic

Reuses synthwave_magic.py's audio analysis and 24-bar synthetic EDM song by import.
All OSCSenders target one IP and port (udp 9201), because Magic's User's Guide states one IP
and port per project and three-host receives once on 9201 and fans out to every slot's page.
Two SyphonClient inputs (PLANET_OUT - three-host and COLOSSUS_OUT - three-host) mix through
a symmetric 3-way InputSelector + Mix on SceneMix so either slot can be absent without drawing black.

Global naming is collision-free and case-insensitive:
- Control Globals:  Ctl<Pascal> (initialized to each contract row's wire default)
- Output Globals:   Out<Pascal> (computed in wire units, clamped by OSCSender)
- Takeover helpers: Tk<Pascal>Prev, Tk<Pascal>Touch, Tk<Pascal>Free, Tk<Pascal>Follow

Standard library only.
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
OSC_DIR = os.path.join(ROOT, "osc")
if OSC_DIR not in sys.path:
    sys.path.insert(0, OSC_DIR)

import contract  # noqa: E402
import magicproj as mp  # noqa: E402
import synthwave_magic as sm  # noqa: E402

SCENE_IP = "127.0.0.1"
SCENE_PORT = 9201
SYPHON_APP = "three-host"
SYPHON_OUT = "MAGIC_OUT"
VIDEO_SIZE = (1920, 1080)
VIDEO_FPS = 60
AUDIO_DEVICE = "BlackHole 2ch"
MIX_GLOBAL = "SceneMix"
DEFAULT_OUT = os.path.join(HERE, "projects", "three_show.magic")

# One data table for three.js show slots: the scene folder each slot runs and its SyphonClient server string ("<NAME> - three-host").
SLOTS = (
    {"name": "planet", "scene": "swarm", "syphon_name": "PLANET_OUT", "syphon_server": "PLANET_OUT - " + SYPHON_APP},
    {"name": "colossus", "scene": "gravity_lattice", "syphon_name": "COLOSSUS_OUT", "syphon_server": "COLOSSUS_OUT - " + SYPHON_APP},
)

# One data table for what the music does per three.js contract row (in wire units).
# Placeholders: {ctl} = the row's Ctl* Global, {follow} = its Tk*Follow Global (only when steered=True).
MUSIC_TABLE = {
    "/vj/level": {
        "steered": True,
        "expr": "{ctl} + {follow}*(min(1, 0.4*EnergyNow/max(EnergyAvg, 0.02) + 0.3*BeatNow) - {ctl})",
        "pulse": None,
        "plain": "Loudness against the track average plus the beat.",
    },
    "/vj/bass": {
        "steered": True,
        "expr": "{ctl} + {follow}*(min(1, 0.35*Sub/max(SubLong, 0.03) + 0.5*Kick) - {ctl})",
        "pulse": None,
        "plain": "Sub-bass against its recent average plus the kick.",
    },
    "/vj/beat": {
        "steered": True,
        "expr": "{ctl} + {follow}*(BeatNow - {ctl})",
        "pulse": None,
        "plain": "Beat clock combining kick, OSC onbeat, and locked pulse.",
    },
    "/vj/hue": {
        "steered": True,
        "expr": "frac({ctl} + {follow}*HueDrift*(Bars/8 + Drops*0.25))",
        "pulse": None,
        "plain": "Walks forward by HueDrift every 8 bars and on each drop.",
    },
    "/vj/intensity": {
        "steered": True,
        "expr": "min(1, max(0, Master*(1 - Blackout)*{ctl}*(1 + {follow}*(Auto*(0.35*DropEnv + 0.15*Build - 0.25*Breakdown) - 0.15))))",
        "pulse": None,
        "plain": "Lifts on drops and builds, dips in breakdowns, scaled by Master and Blackout.",
    },
    "/vj/strobe": {
        "steered": True,
        "expr": "Master*(1 - Blackout)*min(1, max({ctl}, {follow}*Auto*DropEnv*0.5)*BeatNow^4 + {follow}*Auto*Build*Build*Snare^4*0.6)",
        "pulse": None,
        "plain": "Flashes on the beat during drops and on snare rolls in builds.",
    },
    "/vj/cam": {
        "steered": False,
        "expr": "floor({ctl}*11.999)",
        "pulse": None,
        "plain": "Manual shot selector fader 0..1 mapped to integer 0..11.",
    },
    "/vj/shock": {
        "steered": False,
        "expr": "if({ctl} > 0.5, 1.5, if(Follow > 0.05 and ShockT > 0 and Clock - ShockT < 0.05, ShockAmp, 0))",
        "pulse": {"width_s": 0.05, "manual_strength": 1.5, "auto_source": "ShockT"},
        "plain": "50 ms pulse (0.6..1.5) on heavy kicks and drops when Follow is active, or 1.5 on manual pad.",
    },
    "/vj/takeover": {
        "steered": False,
        "expr": "{ctl}",
        "pulse": None,
        "plain": "Takeover pause duration in wire units (0..1 = 0..60 s); also drives Magic-side Takeover.",
    },
    "/vj/energy": {
        "steered": False,
        "expr": "{ctl}",
        "pulse": None,
        "plain": "Manual camera energy fader passed straight through.",
    },
    "/vj/hit": {
        "steered": False,
        "expr": "if({ctl} > 0.5, 1, 0)",
        "pulse": {"width_s": 0.0, "manual_strength": 1.0, "auto_source": None},
        "plain": "Manual momentary hit pad (0 -> 1 -> 0).",
    },
    "/vj/build": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*(Build - {ctl})))",
        "pulse": None,
        "plain": "Tracks EDM Build detector while music plays and Takeover is free.",
    },
    "/vj/breakdown": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*(Breakdown - {ctl})))",
        "pulse": None,
        "plain": "Tracks EDM Breakdown detector while music plays and Takeover is free.",
    },
    "/vj/drop": {
        "steered": False,
        "expr": "if({ctl} > 0.5 or (DropPulseT > 0 and Clock - DropPulseT < 0.05), 1, 0)",
        "pulse": {"width_s": 0.05, "manual_strength": 1.0, "auto_source": "DropEvt"},
        "extra_globals": [
            ("DropPulseT", 0, "calc", [("Expression", "if(DropEvt > 0.5 and Follow > 0.05, max(Clock, 0.001), y)")]),
        ],
        "plain": "50 ms pulse (0 -> 1 -> 0) on DropEvt when Follow is active, hop-aligned with /vj/drop_env.",
    },
    "/vj/drop_env": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*(DropEnv - {ctl})))",
        "pulse": None,
        "plain": "Tracks DropEnv (jumps to 1 on drop, decays over 6 s) while music plays and Takeover is free.",
    },
    "/vj/cam_speed": {
        "steered": True,
        "expr": "min(1, max(0, {ctl}*(1 + {follow}*Auto*(0.5*Build + 0.8*DropEnv - 0.3*Breakdown))))",
        "pulse": None,
        "plain": "Faster on builds and drops, slower in breakdowns.",
    },
    "/vj/shear": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*(0.5*Build + 0.4*DropEnv)))",
        "pulse": None,
        "plain": "Pulls apart through a build and at a drop.",
    },
    "/vj/collapse": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*(max(0, 1.5*DropEnv - 0.5) + 0.3*Breakdown)))",
        "pulse": None,
        "plain": "Falls at a drop and stacks back over about 4 s; a little loose in breakdowns.",
    },
    "/vj/datum": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*0.3*sin(Bars*0.3927)))",
        "pulse": None,
        "plain": "Sweeps up and down the chasm, one cycle every 16 bars.",
    },
    "/vj/glow": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*(0.4*BeatNow + 0.25*min(1, EnergyNow/max(EnergyAvg, 0.02)) - 0.25)))",
        "pulse": None,
        "plain": "Brighter on the beat and when the music is louder than its average.",
    },
    "/vj/key": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*0.25*sin(Bars*0.19635)))",
        "pulse": None,
        "plain": "Swings slowly across the towers, one full swing every 32 bars.",
    },
    "/vj/orbit": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*OrbitDrift))",
        "pulse": None,
        "extra_globals": [
            ("OrbitDrift", 0, "calc", [("Expression", "y + (0.25*DropEnv - 0.15*Breakdown - y)*min(1, Dt/4)")]),
        ],
        "plain": "Wider at drops, closer in breakdowns, eased over about 4 s.",
    },
    "/vj/sun_angle": {
        "steered": True,
        "expr": "min(1, max(0, {ctl} + {follow}*0.2*cos(Bars*0.09817)))",
        "pulse": None,
        "plain": "Drifts slowly, one cycle every 64 bars; no music hits.",
    },
}

# System / Magic-side manual Globals (not contract rows).
SYSTEM_CONTROLS = (
    ("Gain", 0.5),
    ("Master", 1.0),
    ("React", 1.0),
    ("Auto", 1.0),
    ("Blackout", 0.0),
    ("ShockKick", 1.0),
    ("HueDrift", 0.05),
    (MIX_GLOBAL, 0.0),
    ("FxGlow", 0.0),
    ("FxBlur", 0.0),
    ("FxChroma", 0.0),
    ("FxShake", 0.0),
    ("FxKaleido", 0.0),
    ("Monitor", 0.0),
    ("Readout", 0.0),
)


# --- Calculations -------------------------------------------------------------

def active_rows(rows=None, slots=SLOTS):
    """Contract rows (in contract order) read by at least one slot in `slots`."""
    rows = contract.load() if rows is None else rows
    wanted = {r["address"] for slot in slots for r in contract.three_rows(slot["scene"], rows)}
    return [r for r in rows if r["address"] in wanted]


def _pascal_stem(address):
    slug = address[len("/vj/"):]
    return "".join(w.capitalize() for w in slug.split("_") if w)


def _alpha_suffix(n):
    """Pure-alphabetic disambiguator (A, B, ..., Z, Aa, ...) with zero digits."""
    chars = []
    while True:
        chars.append(chr(ord("A") + (n % 26)))
        n = n // 26 - 1
        if n < 0:
            break
    s = "".join(reversed(chars))
    return s[0] + s[1:].lower()


def resolve_row_names(rows, reserved_names):
    """Map each row address to collision-free, case-insensitive unique Global names:
    {address: {"ctl": Ctl*, "out": Out*, "prev": Tk*Prev, "touch": Tk*Touch, "free": Tk*Free, "follow": Tk*Follow}}.
    Avoids all reserved/analysis Globals, EXPRTK_WORDS (case-insensitive), and numeric suffixes."""
    used = {n.lower() for n in reserved_names} | {w.lower() for w in mp.EXPRTK_WORDS}
    resolved = {}
    for r in rows:
        base = _pascal_stem(r["address"])
        attempt = -1
        while True:
            stem = base if attempt < 0 else base + _alpha_suffix(attempt)
            cand = {
                "ctl": "Ctl" + stem,
                "out": "Out" + stem,
                "prev": "Tk" + stem + "Prev",
                "touch": "Tk" + stem + "Touch",
                "free": "Tk" + stem + "Free",
                "follow": "Tk" + stem + "Follow",
            }
            lows = {v.lower() for v in cand.values()}
            if len(lows) == len(cand) and not (lows & used):
                used |= lows
                resolved[r["address"]] = cand
                break
            attempt += 1
    return resolved


def _convert_sm_source(src):
    if src is None:
        return None
    if src == "calc":
        return "calc"
    if src[0] == "audio":
        return "audio:Source 0:%d:%d" % (src[1], src[2])
    if src[0] == "global":
        return "global:%s" % src[1]
    if src[0] == "osc":
        return "osc:%s" % src[1]
    raise ValueError("unsupported synthwave_magic source %r" % (src,))


def _convert_sm_ops(ops):
    return [(kind, expr if kind == "Expression" else param) for kind, param, expr in ops]


def takeover_globals(names, takeover_ctl):
    """Per-row Takeover Globals: touching `ctl` suspends music steering for `takeover_ctl * 60` s."""
    c = names["ctl"]
    return [
        (names["prev"], 0, "calc", [("Expression", c)]),
        (names["touch"], 0, "calc", [("Expression", "if(Clock > 1 and abs(%s - %s) > 0.0001, Clock, y)" % (c, names["prev"]))]),
        (names["free"], 1, "calc", [("Expression", "if(%s > 0 and Clock - %s < %s*60, 0, 1)" % (names["touch"], names["touch"], takeover_ctl))]),
        (names["follow"], 0, "calc", [("Expression", "Follow*%s" % names["free"])]),
    ]


def sender_expr(row):
    """OSCSender Value expression: always clamps to [row.min, row.max].
    Trigger rows have zero startup jitter so controls.js (v > 0 && prev <= 0) never misfires on boot.
    Non-trigger rows apply a 2 s inward 0.001 jitter so change-only OSCSender publishes initial defaults
    while keeping floats in [min, max] and keeping int rounding exact."""
    lo, hi = row["min"], row["max"]
    if row["kind"] == "trigger":
        return "min(%g, max(%g, x))" % (hi, lo)
    mid = (lo + hi) / 2.0
    jitter = "if(Clock < 2, if(x > %g, -1, 1)*0.001*frac(Clock*13), 0)" % mid
    return "min(%g, max(%g, x + %s))" % (hi, lo, jitter)


def build_globals_spec(rows, music_table, synthetic=False):
    """Return (globals_list, row_names) where globals_list entries are (name, value, source, mods)."""
    missing = [r["address"] for r in rows if r["address"] not in music_table]
    if missing:
        raise KeyError("three_show_magic MUSIC_TABLE missing contract rows: %s" % missing)
    for r in rows:
        spec = music_table[r["address"]]
        if r["kind"] == "trigger" and spec.get("steered"):
            raise ValueError("%s: trigger rows cannot be Takeover-steered" % r["address"])

    analysis_raw = sm.analysis_globals(synthetic=synthetic)
    analysis = [(name, val, _convert_sm_source(src), _convert_sm_ops(ops)) for name, src, val, ops in analysis_raw]
    extra_from_table = []
    for r in rows:
        for g in music_table[r["address"]].get("extra_globals", ()):
            extra_from_table.append(g)

    # Reserve system controls, synthwave analysis bridge names (Buildup, Drop, Shock), analysis Globals,
    # FX amount Globals, and music-table extra Globals before resolving row names.
    fx_names = ("GlowAmt", "BlurAmt", "ChromaAmt")
    bridge_names = ("Buildup", "Drop", "Shock")
    reserved = (
        [n for n, _ in SYSTEM_CONTROLS]
        + list(bridge_names)
        + [g[0] for g in analysis]
        + [g[0] for g in extra_from_table]
        + list(fx_names)
    )
    row_names = resolve_row_names(rows, reserved)

    # Determine which Global provides Takeover pause duration (CtlTakeover if /vj/takeover is active).
    takeover_ctl = row_names["/vj/takeover"]["ctl"] if "/vj/takeover" in row_names else "0.33"
    drop_bridge_expr = "if(%s > 0.5, 1, 0)" % row_names["/vj/drop"]["ctl"] if "/vj/drop" in row_names else "0"

    globs = []
    # 1. System controls (manual)
    for name, val in SYSTEM_CONTROLS:
        globs.append((name, val, None, []))
    # 2. One manual control Global per active three.js contract row, initialized to contract wire default.
    for r in rows:
        globs.append((row_names[r["address"]]["ctl"], r["default"], None, []))
    # 3. Internal bridges expected by synthwave_magic.analysis_globals()
    globs.extend([
        ("Buildup", 0, "calc", [("Expression", "0")]),
        ("Drop", 0, "calc", [("Expression", drop_bridge_expr)]),
        ("Shock", 0, "calc", [("Expression", "0")]),
    ])
    # 4. Audio analysis Globals imported from synthwave_magic.py
    globs.extend(analysis)
    # 5. Extra helper Globals declared in MUSIC_TABLE (e.g. DropPulseT)
    globs.extend(extra_from_table)
    # 6. Per-row Takeover Globals (for steered rows)
    for r in rows:
        if music_table[r["address"]].get("steered"):
            globs.extend(takeover_globals(row_names[r["address"]], takeover_ctl))
    # 7. Per-row Output Globals (in wire units, no Smooth on calc Globals -> zero silent drift)
    for r in rows:
        addr = r["address"]
        spec = music_table[addr]
        names = row_names[addr]
        expr = spec["expr"].format(ctl=names["ctl"], follow=names["follow"])
        globs.append((names["out"], r["default"], "calc", [("Expression", expr)]))
    # 8. Magic-side FX amounts (manual faders only, zero by default)
    globs.extend([
        ("GlowAmt", 0, "calc", [("Expression", "FxGlow")]),
        ("BlurAmt", 0, "calc", [("Expression", "FxBlur")]),
        ("ChromaAmt", 0, "calc", [("Expression", "FxChroma")]),
    ])

    _assert_global_names_clean(globs)
    return globs, row_names


def _assert_global_names_clean(globs):
    seen = {}
    exprtk_lower = {w.lower() for w in mp.EXPRTK_WORDS}
    for name, *_ in globs:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name):
            raise ValueError("invalid Global identifier %r" % (name,))
        low = name.lower()
        if low in exprtk_lower:
            raise ValueError("Global %r collides with EXPRTK_WORDS" % (name,))
        if low in seen:
            raise ValueError("case-insensitive Global collision: %r vs %r" % (seen[low], name))
        seen[low] = name


def _add_caption_text(scene, text, size, x, y, line, highlight=None):
    """Text at (x, y) over a drop shadow using magicproj.Builder."""
    roots = []
    for dx, bright in ((0.005, 0), (0, 1)):
        sat = highlight if (highlight and bright) else 0
        txt = scene.node("Text", {
            "Text": text, "Font": "Menlo", "Align": 0, "Size": size,
            "Bold": 1, "Italic": 0, "Underline": 0, "Line #": line,
        })
        col = scene.node("ColorHSB", {
            "Hue": 0.14, "Saturation": sat, "Brightness": bright,
            "Alpha": 0.9, "Override": 1, "Additive": 0,
        }, inputs=[txt])
        tr = scene.node("Translate", {"X": round(x + dx, 4), "Y": round(y - dx, 4), "Z": 0}, inputs=[col])
        roots.append(tr)
    return roots


def build_project(
    port=SCENE_PORT,
    ip=SCENE_IP,
    slots=SLOTS,
    syphon_out=SYPHON_OUT,
    synthetic=False,
    rows=None,
    music_table=None,
):
    """Build and return the ElementTree root of the three.js Magic 3 project."""
    table = MUSIC_TABLE if music_table is None else music_table
    selected = active_rows(rows, slots)
    globs, row_names = build_globals_spec(selected, table, synthetic=synthetic)

    b = mp.Builder(
        syphon=syphon_out,
        size=VIDEO_SIZE,
        fps=VIDEO_FPS,
        audio_device=AUDIO_DEVICE,
        osc_in=sm.OSC_IN_PORT,
    )
    for name, value, source, mods in globs:
        b.glob(name, value, source, mods)

    # Magic opens on scene 0 ("Master"). Build scenes in order so scene_module refs resolve cleanly.
    master = b.scene("Master")
    program = b.scene("Program")
    oscout = b.scene("OSC Out")
    monitor = b.scene("Monitor")
    readout = b.scene("Readout")

    off = ("Expression", "if(x < 0.01, 1, 0)")

    # Program: symmetric missing-source safe mixing for 2 slots (or single slot direct).
    if len(slots) == 1:
        mixed = program.node("SyphonClient", {"Server": slots[0]["syphon_server"]})
    elif len(slots) == 2:
        sy1 = program.node("SyphonClient", {"Server": slots[0]["syphon_server"]})
        sy2 = program.node("SyphonClient", {"Server": slots[1]["syphon_server"]})
        crossfade = program.node("Mix", {"Amount": ("global:" + MIX_GLOBAL,)}, inputs=[sy1, sy2])
        # Symmetric missing-source safety:
        #   SceneMix <= 0.01 -> Input # 0 (slot 1 alone; slot 2 is never drawn)
        #   SceneMix >= 0.99 -> Input # 2 (slot 2 alone; slot 1 is never drawn)
        #   otherwise        -> Input # 1 (Mix crossfade of both slots)
        mixed = program.node(
            "InputSelector",
            {"Input #": ("global:" + MIX_GLOBAL, [("Expression", "if(x <= 0.01, 0, if(x >= 0.99, 2, 1))")])},
            inputs=[sy1, crossfade, sy2],
        )
    else:
        raise ValueError("expected 1 or 2 slots, got %d" % len(slots))

    bloom = program.node(
        "Bloom",
        {"BlurAmount": 12.0, "Intensity": ("global:GlowAmt", [("Expression", "x*(0.6 + 0.8*Kick)")], 1.0)},
        inputs=[mixed],
        bypass=("global:GlowAmt", [off]),
    )
    chroma = program.node(
        "Chroma Zoom",
        {
            "Master_zoom": 1,
            "Red_zoom": ("global:ChromaAmt", [("Expression", "1 - x*(0.02 + 0.06*Kick)")], 1),
            "Green_zoom": 1,
            "Blue_zoom": ("global:ChromaAmt", [("Expression", "1 + x*(0.02 + 0.06*Kick)")], 1),
            "Center X": 0,
            "Center Y": 0,
        },
        inputs=[bloom],
        bypass=("global:ChromaAmt", [off]),
    )
    radial = program.node(
        "RadialBlur",
        {"Distance": ("global:BlurAmt", [("Expression", "x*(0.1 + 0.3*BeatNow)")], 0.25), "Density": 0.5},
        inputs=[chroma],
        bypass=("global:BlurAmt", [off]),
    )
    kaleido = program.node(
        "Kaleidoscope",
        {"Iterations": 6, "Zoom": 1.0, "Rotation": ("global:Clock", [("Expression", "frac(x*0.02)")], 0), "Fill Edges": 1},
        inputs=[radial],
        bypass=("global:FxKaleido", [("Expression", "if(x < 0.5, 1, 0)")]),
    )
    shake = program.node(
        "Shake",
        {"Magnitude": ("global:FxShake", [("Expression", "x*(0.2 + Kick)*0.05")], 0), "Intensity": 1, "Speed": 1},
        inputs=[kaleido],
        bypass=("global:FxShake", [off]),
    )
    program.output(shake)

    # OSC Out: one OSCSender per active three.js row, all to ip:port.
    senders = []
    for r in selected:
        out_name = row_names[r["address"]]["out"]
        senders.append(oscout.node(
            "OSCSender",
            {
                "IP Addr.": ip,
                "Port": port,
                "Message": r["address"],
                "Value": ("global:" + out_name, [("Expression", sender_expr(r))], 0),
            },
        ))
    oscout.output(*senders)

    # Monitor: bar meters for analysis Globals (powered off by default).
    mon_outs = []
    meters = list(sm.METERS)
    for i, g in enumerate(meters):
        xpos = round(-1.6 + i * 3.2 / max(1, len(meters) - 1), 3)
        poly = monitor.node("Polygon", {"Sides": 4, "Fit": 1})
        sc = monitor.node(
            "Scale",
            {"X": 0.035, "Y": ("global:" + g, [("Expression", "max(0.005, x*0.8)")], 0.01), "Z": 1, "X For All": 0},
            inputs=[poly],
        )
        tr = monitor.node(
            "Translate",
            {"X": xpos, "Y": ("global:" + g, [("Expression", "max(0.005, x*0.8) - 0.85")], 0), "Z": 0},
            inputs=[sc],
        )
        col = monitor.node(
            "ColorHSB",
            {"Hue": round(i / len(meters), 3), "Saturation": 0.8, "Brightness": 1, "Alpha": 0.85, "Override": 1, "Additive": 0},
            inputs=[tr],
        )
        lbl = monitor.node(
            "Text",
            {"Text": g, "Font": "Verdana", "Align": 0, "Size": 4, "Bold": 1, "Italic": 0, "Underline": 0, "Line #": -1},
        )
        lbl_tr = monitor.node("Translate", {"X": xpos, "Y": -0.93, "Z": 0}, inputs=[lbl])
        mon_outs.extend([col, lbl_tr])
    monitor.output(*mon_outs)

    # Readout: one line per active three.js row (powered off by default).
    rd_outs = []
    if selected:
        gap = min(0.062, 1.8 / max(1, len(selected) - 1))
        for i, r in enumerate(selected):
            addr = r["address"]
            out_name = row_names[addr]["out"]
            top = r["max"]
            step = 1 if r["kind"] == "int" else 0.01
            digits = len(("%g" % step).partition(".")[2])
            steps = int(round(top / step))
            lines = "\\\\".join("%-15s%7.*f" % (addr, digits, k * step) for k in range(steps + 1))
            rd_outs.extend(_add_caption_text(
                readout,
                lines,
                2.2,
                1.42,
                round(0.9 - i * gap, 3),
                ("global:" + out_name, [("Expression", "min(%d, max(0, round(x/%g)))" % (steps, step))], 0),
                ("global:" + out_name, [("Expression", "if(abs(x - %g) > %g, 1, 0)" % (r["default"], step * 1.5))], 0),
            ))
    readout.output(*rd_outs)

    # Master: overlays, program through blackout Transparency, and always-on OSC Out.
    mon_mod = master.scene_module(monitor, power=("global:Monitor", [("Expression", "if(x > 0.5, 1, 0)")]))
    rd_mod = master.scene_module(readout, power=("global:Readout", [("Expression", "if(x > 0.5, 1, 0)")]))
    prog_mod = master.scene_module(program)
    blackout = master.node("Transparency", {"Amount": ("global:Blackout", [], 0)}, inputs=[prog_mod])
    osc_mod = master.scene_module(oscout)
    master.output(mon_mod, rd_mod, blackout, osc_mod)

    return b.build()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--port", type=int, default=SCENE_PORT, help="OSC destination port (default %d)" % SCENE_PORT)
    ap.add_argument("--ip", default=SCENE_IP, help="OSC destination IP (default %s)" % SCENE_IP)
    ap.add_argument("--syphon-out", default=SYPHON_OUT, help="Magic Syphon output server name (default %s)" % SYPHON_OUT)
    ap.add_argument("--synthetic", action="store_true", help="replace the 5 audio bands with the 24-bar synthetic EDM song")
    ap.add_argument("--out", default=DEFAULT_OUT, help="output .magic file path")
    a = ap.parse_args(argv)

    root = build_project(port=a.port, ip=a.ip, syphon_out=a.syphon_out, synthetic=a.synthetic)
    errs = [m for lvl, m in mp.check(root) if lvl == "error"]
    if errs:
        raise SystemExit("generated project failed check:\n" + "\n".join(errs))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    mp.write(a.out, root)
    senders = mp.osc_senders(root)
    print("wrote %s (%d globals, %d OSC senders -> %s:%d, slots %s, out %s%s)" % (
        a.out,
        len(mp.global_ivs(root)),
        len(senders),
        a.ip,
        a.port,
        " + ".join(s["syphon_server"] for s in SLOTS),
        a.syphon_out,
        ", synthetic" if a.synthetic else "",
    ))


if __name__ == "__main__":
    main()
