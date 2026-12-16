"""Which part of the far graph lowers the correlation without the Night Exchange cluster (review-1 finding 4).

    .venv/bin/python three/scenes/synth_borg/tools/far_lights_parts.py OUT

Renders the descent pose of tools/far_lights.py at three heights (w = 1, w about 0.65, w about 0) with one part off at a
time: the gain of A (?trunk=0), the district light (?district=0), night_blocks (?night=0), the view weight g
(?far_view=0), and all four off. Prints the linear correlation (whole frame and without the cluster) of each.
One GPU job (tools/far_lights_page.mjs).
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import far_lights as f  # noqa: E402

HEIGHTS = (30000, 10740, 5088)
VARIANTS = {"default": "", "trunk0": "trunk=0", "district0": "district=0", "night0": "night=0", "view1": "far_view=0",
            "all_off": "trunk=0&district=0&night=0&far_view=0"}


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    lon, lat = f.trunk_pose()
    base = f.grade()
    pages = [{"name": tag, "live": True, "cam": 3, "query": "&".join(filter(None, ("far_probe=1&air=0", q))),
              "shots": [{"name": f"{tag}-h{h:05d}", "probe": True, "linear": True,
                         "pose": {"lon": lon, "lat": lat, "height": base + h, "yaw": 0, "pitch": -90, "lens": f.LENS}} for h in HEIGHTS]}
             for tag, q in VARIANTS.items()]
    (out / "plan.json").write_text(json.dumps({"out": str(out / "frames"), "pages": pages}, indent=1))
    with open(out / "frames.txt", "w") as log:
        code = subprocess.run(["node", str(f.SCENE / "tools/far_lights_page.mjs"), str(out / "plan.json")], cwd=f.ROOT,
                              stdout=log, stderr=subprocess.STDOUT).returncode
    img = f.far_image()
    result = {"frames_exit": code, "parts": {}}
    for tag in VARIANTS:
        for h in HEIGHTS:
            n = out / "frames" / f"{tag}-h{h:05d}"
            c = f.correlation(n.with_suffix(".png"), n.with_suffix(".lin.f32"), n.with_suffix(".dir.f32"), img)
            result["parts"][f"{tag}-h{h:05d}"] = {"w_nadir": round(f.nadir_weight(h), 4), "whole": c["linear"]["pearson_log"],
                                                 "outside_exchange": c["linear_outside_exchange"]["pearson_log"]}
    (out / "parts.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
