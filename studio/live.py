"""Use Magic's band analysis in Studio and receive its isolated OSC output."""
import json
import math
import re
import socket
import struct
import time

from .projects import mp
from osc.lab import parse_message
import synthwave_magic as magic

PORT = 19377
CONTROLS = {
    "level": "OutLevel", "bass": "OutBass", "beat": "OutBeat", "intensity": "OutIntensity",
    "hue": "OutHue", "shock": "OutShock", "build": "OutBuild", "breakdown": "OutBreakdown",
    "drop": "OutDrop", "drop_env": "OutDropEnv"
}
TRIGGERS = {"hit", "shock", "drop"}
INPUTS = CONTROLS.keys() | {"energy", "hit"}


def globals_for_input():
    rows = {row[0]: row for row in magic.GLOBALS}
    for name, expr in (("OutBuild", "Build*Follow"), ("OutBreakdown", "Breakdown*Follow"),
                       ("OutDropEnv", "DropEnv*Follow"), ("DropPulseT", "if(DropEvt > 0.5 and Follow > 0.05, Clock, y)"),
                       ("OutDrop", "if(DropPulseT > 0 and Clock - DropPulseT < 0.05, 1, 0)")):
        rows[name] = (name, "calc", 0, [magic.ex(expr)])
    pending = list(CONTROLS.values())
    names = set()
    while pending:
        name = pending.pop()
        if name in names:
            continue
        names.add(name)
        _, src, _, ops = rows[name]
        if src and src[0] == "global":
            pending.append(src[1])
        for _, _, expr in ops:
            pending.extend(token for token in re.findall(r"\b\w+\b", expr) if token in rows)
    return [row for key, row in rows.items() if key in names]


def analysis_js():
    rows = globals_for_input()
    defaults = {key: value for key, _, value, _ in rows}
    lines = [
        "const {min,max,abs,exp,floor}=Math, frac=x=>x-floor(x), choose=(c,a,b)=>c?a:b;",
        "export function analysis(){",
        "let p=" + json.dumps(defaults) + ", next={...p};",
    ]
    update = ["return bands=>{", "const {" + ",".join(defaults) + "}=p;", "let x;"]
    for key, src, _, ops in rows:
        if src is None:
            continue
        value = "0"
        if src[0] == "global":
            value = src[1]
        elif src[0] == "audio":
            value = f"bands[{src[2]}]"
        update.append(f"x={value};")
        for kind, param, expr in ops:
            if kind == "Expression":
                code = expr.replace("if(", "choose(").replace(" and ", " && ").replace(" or ", " || ")
                code = re.sub(r"\by\b", key, code.replace("^", "**"))
                update.append(f"x={code};")
            elif kind == "Increase":
                update.append(f"x={key}+(x+{param})/60;")
            elif kind == "Average":
                count = max(1, round(60*param))
                lines.append(f"const samples{key}=new Float64Array({count}); let sum{key}=0,i{key}=0;")
                update.append(f"sum{key}+=x-samples{key}[i{key}]; samples{key}[i{key}]=x; "
                              f"i{key}=(i{key}+1)%{count}; x=sum{key}/{count};")
            elif kind == "Smooth":
                update.append(f"x={key}+(x-{key})*(1-{param});")
            elif kind == "Trigger":
                lines.append(f"let last{key}=0;")
                update.append(f"last{key}=x>{param} ? (last{key} ? 2 : 1) : 0; x={key}+(last{key}===1?1:0);")
            else:
                raise ValueError(f"Unsupported Magic modifier {kind} on {key}")
        update.append(f"next.{key}=Number.isFinite(x)?x:0;")
    lines.extend(update)
    lines.append("const previous=p; p=next; next=previous; return p; }; }")
    lines.append("export const outputs=" + json.dumps(CONTROLS) + ";")
    return "\n".join(lines).encode()


def input_project(native_rows=None, *, city=False):
    native = native_rows is not None
    b = mp.Builder(audio_device="BlackHole 2ch", osc_in=magic.OSC_IN_PORT if native else 19380,
                   syphon="MAGIC_OUT" if native else "STUDIO_INPUT")
    for name, src, value, ops in globals_for_input():
        if src and src[0] == "audio":
            src = f"audio:Source 0:{src[1]}:{src[2]}"
        elif src and src[0] in ("global", "osc"):
            src = f"{src[0]}:{src[1]}"
        modifiers = [(kind, expr if kind == "Expression" else param) for kind, param, expr in ops]
        if city and src and src.startswith("audio:"):
            b.glob("Meter" + name, 0, "osc:/borg/input/" + name)
            modifiers.insert(0, ("Expression", "max(x,Meter" + name + ")"))
        b.glob(name, value, src, modifiers)
    scene = b.scene("SYNTH-BORG" if city else "Three Live" if native else "Studio input")
    nodes = []
    rows = native_rows if native else [{"address": "/vj/" + key, "max": 1.5 if key == "shock" else 1}
                                       for key in CONTROLS]
    for row in rows:
        key = row["address"].removeprefix("/vj/")
        name = CONTROLS.get(key)
        if city:
            name = {"energy": "OutBuild", "signal": "OutDrop"}.get(key, name)
        limit = row["max"]
        expr = f"min({limit},max(0,x))"
        if not name:
            name = "Ctl" + "".join(token.capitalize() for token in key.split("_"))
            b.glob(name, row["default"] / limit)
            if row["kind"] == "int":
                expr = f"floor(x*{limit + .999})"
        nodes.append(scene.node("OSCSender", {
            "IP Addr.": "127.0.0.1", "Port": 9201 if native else PORT, "Message": row["address"],
            "Value": ("global:" + name, [("Expression", expr)], 0)
        }))
    if native:
        picture = scene.node("SyphonClient", {"Server": "CAM_OUT - Blender" if city else "THREE_LIVE - three-host"})
    else:
        meter = scene.node("Polygon", {"Sides": 64})
        meter = scene.node("Scale", {"X": ("global:OutBass", [("Expression", ".06+.75*x")]), "X For All": 1},
                           inputs=[meter])
        picture = scene.node("ColorHSB", {"Hue": ("global:OutHue",), "Saturation": .7,
                                         "Brightness": ("global:OutLevel",), "Override": 1}, inputs=[meter])
    scene.output(picture, *nodes)
    root = b.build()
    if problems := mp.check(root):
        raise ValueError(problems)
    return mp.encode(mp.serialize(root))


def stream_osc(handler):
    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Cross-Origin-Resource-Policy", "same-origin")
    handler.end_headers()
    if handler.command == "HEAD":
        return
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.bind(("127.0.0.1", PORT))
        except OSError:
            handler.wfile.write(b'event: busy\ndata: {}\n\n')
            return
        high = set()
        values, events = {}, []
        next_send = 0
        while True:
            sock.settimeout(max(.001, next_send-time.monotonic()))
            try:
                packet = sock.recv(1024)
                addr, _, args = parse_message(packet)
                key = addr.removeprefix("/vj/")
                if (addr.startswith("/vj/") and key in INPUTS and
                        len(args) == 1 and type(args[0]) in (float, int) and math.isfinite(args[0])):
                    value = max(0, min(1.5 if key == "shock" else 1, args[0]))
                    if key not in TRIGGERS:
                        values[key] = value
                    elif value < .5:
                        high.discard(key)
                    elif key not in high:
                        high.add(key)
                        events.append([key, value])
            except (TimeoutError, ValueError, IndexError, struct.error):
                pass
            if time.monotonic() >= next_send:
                message = json.dumps([values, events], separators=(",", ":"))
                handler.wfile.write(f"data: {message}\n\n".encode())
                next_send = time.monotonic() + (1/60 if values or events else .18)
                values.clear()
                events.clear()
