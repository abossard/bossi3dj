"""The base numbers of the kit scene for each pose, from the files of borg_page.mjs --measure.

    .venv/bin/python three/scenes/synth_borg/tools/kit_scene_numbers.py DIR [--json OUT]

For each DIR/<pose>-measure.json: draw calls and triangles of a frame (renderer.info.render, which three resets each
frame; they hold the scene pass and the kit's post passes), the scene pass span of
ctx.post.gpu (median and 95th percentile), the total GPU span, the JS heap, the GPU buffer and texture bytes of the
scene, the time from navigation start to the first full frame, and load_1m and fps_trustworthy before and after.
"""
import json
import pathlib
import sys

import numpy as np

POSES = ["orbit", "high", "roof", "street"]


def pct(values, q):
    values = [v for v in values if v is not None]
    return round(float(np.percentile(values, q)), 3) if values else None


def numbers(path):
    m = json.loads(path.read_text())
    rows = m["samples"]
    borg = m["after"]["borg"]
    calls, tris = [r["calls"] for r in rows], [r["triangles"] for r in rows]
    scene = [r["scene"] for r in rows]
    total = [r["total"] for r in rows]
    return {
        "pose": m["pose"], "frames": len(rows),
        "draw_calls": pct(calls, 50), "triangles": pct(tris, 50),
        "scene_gpu_ms_median": pct(scene, 50), "scene_gpu_ms_p95": pct(scene, 95),
        "total_gpu_ms_median": pct(total, 50), "total_gpu_ms_p95": pct(total, 95),
        "js_heap_mb_first": round(rows[0]["heap"] / 1e6, 1) if rows[0]["heap"] else None,
        "js_heap_mb_last": round(rows[-1]["heap"] / 1e6, 1) if rows[-1]["heap"] else None,
        "gpu_mb": round(borg["stats"]["gpuBytes"] / 1e6, 1),
        "first_full_frame_ms": round(m["live"]["borg"]["firstFullMs"], 1) if m["live"]["borg"]["firstFullMs"] else None,
        "init_ms": round(m["live"]["borg"]["initMs"], 1),
        "shown": borg["shown"], "stream": borg["stream"], "complete": borg["complete"],
        "load_1m": [m["statusBefore"]["load_1m"], m["statusAfter"]["load_1m"]],
        "fps_trustworthy": [m["statusBefore"]["fps_trustworthy"], m["statusAfter"]["fps_trustworthy"]],
        "errors": len(m["errors"]),
    }


def main(argv):
    folder = pathlib.Path(argv[0])
    table = [numbers(folder / f"{p}-measure.json") for p in POSES if (folder / f"{p}-measure.json").exists()]
    if "--json" in argv:
        pathlib.Path(argv[argv.index("--json") + 1]).write_text(json.dumps(table, indent=1))
    cols = ["pose", "draw_calls", "triangles", "scene_gpu_ms_median", "scene_gpu_ms_p95", "total_gpu_ms_median",
            "total_gpu_ms_p95", "js_heap_mb_last", "gpu_mb", "first_full_frame_ms", "load_1m", "fps_trustworthy"]
    print("| " + " | ".join(cols) + " |")
    print("|" + "---|" * len(cols))
    for row in table:
        print("| " + " | ".join(str(row[c]) for c in cols) + " |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
