"""Automated acceptance and lookdev verification for Planet Concept: Swarm.

Run from repo root:
    .venv/bin/python three/scenes/planet/concepts/swarm/check.py
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
SHOTS = HERE / "shots"
COMPANION = REPO / "docs/port/look/colossus-baseline.jpg"
CAPTURE_SCRIPT = REPO / "three/scenes/planet/tools/capture.mjs"
PAGE_REL = "scenes/planet/concepts/swarm/index.html"

PRIMARY = ["calm", "build", "drop", "stress"]
MOTION = [f"motion{i}" for i in range(6)]
SHOCK = [f"shock{i}" for i in range(3)]
ALL_STATES = PRIMARY + MOTION + SHOCK + ["idle"]

LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def load_rgb(path: Path) -> np.ndarray:
    img = Image.open(path).convert("RGB")
    return np.asarray(img, dtype=np.float32) / 255.0


def to_luma(rgb: np.ndarray) -> np.ndarray:
    return rgb @ LUMA_W


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def laplacian(img2d: np.ndarray) -> np.ndarray:
    return (
        -4.0 * img2d[1:-1, 1:-1]
        + img2d[:-2, 1:-1]
        + img2d[2:, 1:-1]
        + img2d[1:-1, :-2]
        + img2d[1:-1, 2:]
    )


def box_blur_2d(a: np.ndarray, k: int = 11) -> np.ndarray:
    pad = k // 2
    p = np.pad(a, ((pad, pad), (pad, pad)), mode="reflect")
    cs = np.cumsum(p, axis=0)
    cs = np.vstack([np.zeros((1, cs.shape[1]), dtype=a.dtype), cs])
    v = (cs[k:] - cs[:-k]) / k
    cs2 = np.cumsum(v, axis=1)
    cs2 = np.hstack([np.zeros((cs2.shape[0], 1), dtype=a.dtype), cs2])
    return (cs2[:, k:] - cs2[:, :-k]) / k


def ssim_2d(a: np.ndarray, b: np.ndarray) -> float:
    c1 = 0.01 ** 2
    c2 = 0.03 ** 2
    mu_a = box_blur_2d(a, 11)
    mu_b = box_blur_2d(b, 11)
    sig_a = np.maximum(0.0, box_blur_2d(a * a, 11) - mu_a * mu_a)
    sig_b = np.maximum(0.0, box_blur_2d(b * b, 11) - mu_b * mu_b)
    sig_ab = box_blur_2d(a * b, 11) - mu_a * mu_b
    num = (2.0 * mu_a * mu_b + c1) * (2.0 * sig_ab + c2)
    den = (mu_a * mu_a + mu_b * mu_b + c1) * (sig_a + sig_b + c2)
    return float(np.mean(num / den))


def resize_luma(rgb: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    img = Image.fromarray((rgb * 255.0).clip(0, 255).astype(np.uint8)).resize(size, Image.LANCZOS)
    return to_luma(np.asarray(img, dtype=np.float32) / 255.0)


def main() -> int:
    failures = []
    report = {}

    def check(name: str, cond: bool, detail):
        report[name] = {"pass": bool(cond), "detail": detail}
        if not cond:
            failures.append(f"{name}: {detail}")

    # 1. Runtime & metadata checks across all states
    runtime_issues = []
    timings = {}
    for s in ALL_STATES:
        jp = SHOTS / f"{s}.json"
        pp = SHOTS / f"{s}.png"
        if not jp.exists() or not pp.exists():
            runtime_issues.append(f"missing {s}")
            continue
        meta = json.loads(jp.read_text())
        info = meta.get("info") or {}
        if not meta.get("ready"):
            runtime_issues.append(f"{s} ready=false")
        if meta.get("errors"):
            runtime_issues.append(f"{s} errors={meta['errors']}")
        if info.get("backend") != "webgpu":
            runtime_issues.append(f"{s} backend={info.get('backend')}")
        if s in PRIMARY:
            timings[s] = {
                "p50Ms": info.get("p50Ms"),
                "p95Ms": info.get("p95Ms"),
                "maxMs": info.get("maxMs"),
                "gpuRenderMs": info.get("gpuRenderMs"),
                "gpuComputeMs": info.get("gpuComputeMs"),
                "timestampSupported": info.get("timestampSupported"),
                "drawCalls": info.get("drawCalls"),
                "switchCompileMs": info.get("switchCompileMs"),
                "internalScale": info.get("internalScale"),
            }

    check("runtime_all_states", len(runtime_issues) == 0, runtime_issues or timings)

    switch_vals = [timings[s]["switchCompileMs"] for s in PRIMARY if s in timings and timings[s]["switchCompileMs"] is not None]
    max_switch = max(switch_vals) if switch_vals else 999.0
    check("switch_compile_warm", max_switch < 120.0, {"max_switchCompileMs": max_switch, "per_state": switch_vals})

    # Bit-exact determinism check: re-capture drop into a temp dir and compare PNG SHA-256.
    with tempfile.TemporaryDirectory(prefix="swarm-det-") as td:
        proc = subprocess.run(
            ["node", str(CAPTURE_SCRIPT), PAGE_REL, td, "drop"],
            cwd=str(REPO),
            capture_output=True,
            text=True,
            check=False,
        )
        det_ok = proc.returncode == 0
        h1 = sha256_file(SHOTS / "drop.png") if (SHOTS / "drop.png").exists() else ""
        h2 = sha256_file(Path(td) / "drop.png") if (Path(td) / "drop.png").exists() else ""
        check("determinism_drop_bit_exact", det_ok and h1 == h2 and len(h1) == 64, {"sha1": h1[:16], "sha2": h2[:16], "rc": proc.returncode})

    # 2. Luminance, black floor, headroom, and corruption scan
    rgb_cache = {}
    luma_cache = {}
    luma_stats = {}
    corrupt_issues = []

    for s in ALL_STATES:
        rgb = load_rgb(SHOTS / f"{s}.png")
        luma = to_luma(rgb)
        rgb_cache[s] = rgb
        luma_cache[s] = luma

        mean = float(luma.mean())
        black = float((luma < 0.02).mean())
        clip = float((luma > 0.98).mean())
        add_clip = float((luma + 0.35 > 0.98).mean())
        luma_stats[s] = {
            "mean": round(mean, 4),
            "p50": round(float(np.percentile(luma, 50)), 4),
            "p95": round(float(np.percentile(luma, 95)), 4),
            "black": round(black, 4),
            "clip": round(clip, 5),
            "add_clip": round(add_clip, 4),
        }

        if not np.all(np.isfinite(rgb)) or mean < 0.005 or mean > 0.95:
            corrupt_issues.append(f"{s} abnormal mean={mean:.4f}")
        if clip > 0.03:
            corrupt_issues.append(f"{s} clip={clip:.5f} > 0.03")

    m_calm, m_build, m_drop = luma_stats["calm"]["mean"], luma_stats["build"]["mean"], luma_stats["drop"]["mean"]
    check("luma_strictly_rising", m_calm < m_build < m_drop, {"calm": m_calm, "build": m_build, "drop": m_drop})
    check(
        "black_floor_calm_build",
        luma_stats["calm"]["black"] >= 0.25 and luma_stats["build"]["black"] >= 0.25,
        {"calm": luma_stats["calm"]["black"], "build": luma_stats["build"]["black"], "drop": luma_stats["drop"]["black"], "stress": luma_stats["stress"]["black"]},
    )
    check(
        "add_clip_calm_build",
        luma_stats["calm"]["add_clip"] < 0.25 and luma_stats["build"]["add_clip"] < 0.25,
        {"calm": luma_stats["calm"]["add_clip"], "build": luma_stats["build"]["add_clip"], "drop": luma_stats["drop"]["add_clip"], "stress": luma_stats["stress"]["add_clip"]},
    )
    check("no_clip_or_corruption", len(corrupt_issues) == 0, corrupt_issues or {k: luma_stats[k]["clip"] for k in PRIMARY + ["idle"]})

    # 3. Structural separation after mean-luma equalization (calm, build, drop not brightness-scaled copies)
    eq_thumb = {}
    for s in ["calm", "build", "drop"]:
        th = resize_luma(rgb_cache[s], (480, 270))
        eq_thumb[s] = np.clip(th * (0.15 / max(1e-5, float(th.mean()))), 0.0, 1.0)

    struct_pairs = {}
    struct_ok = True
    for a, b in [("calm", "build"), ("build", "drop"), ("calm", "drop")]:
        one_minus_ssim = 1.0 - ssim_2d(eq_thumb[a], eq_thumb[b])
        norm_l1 = float(np.mean(np.abs(eq_thumb[a] - eq_thumb[b])) / max(1e-5, 0.5 * float(eq_thumb[a].mean() + eq_thumb[b].mean())))
        struct_pairs[f"{a}_vs_{b}"] = {"one_minus_ssim": round(one_minus_ssim, 4), "norm_l1": round(norm_l1, 4)}
        if one_minus_ssim < 0.14 or norm_l1 < 0.28:
            struct_ok = False
    check("structural_separation", struct_ok, struct_pairs)

    # 4. Temporal stability in motion0..motion5 and shock impulse response shock0..shock2
    motion_deltas = []
    lap_deltas = []
    lap_p99s = []
    for i in range(5):
        a = luma_cache[f"motion{i}"]
        b = luma_cache[f"motion{i + 1}"]
        motion_deltas.append(float(np.mean(np.abs(b - a))))
        dl = np.abs(laplacian(b) - laplacian(a))
        lap_deltas.append(float(np.mean(dl)))
        lap_p99s.append(float(np.percentile(dl, 99)))

    lap_mean = float(np.mean(lap_deltas))
    lap_max = float(np.max(lap_deltas))
    lap_ratio = lap_max / max(1e-6, float(np.min(lap_deltas)))
    # Smooth camera drift should move cleanly (non-zero delta) with low, steady high-frequency Laplacian delta.
    motion_ok = (0.0001 < float(np.mean(motion_deltas)) < 0.03) and (lap_mean < 0.012) and (lap_ratio < 1.65)
    check(
        "temporal_motion_stability",
        motion_ok,
        {
            "pixel_deltas": [round(x, 5) for x in motion_deltas],
            "lap_deltas": [round(x, 5) for x in lap_deltas],
            "lap_p99s": [round(x, 4) for x in lap_p99s],
            "lap_ratio": round(lap_ratio, 3),
        },
    )

    # Shock impulse progression: shock0 (0.02s) -> shock1 (0.15s) -> shock2 (0.60s)
    s0, s1, s2 = luma_cache["shock0"], luma_cache["shock1"], luma_cache["shock2"]
    d01 = float(np.mean(np.abs(s1 - s0)))
    d12 = float(np.mean(np.abs(s2 - s1)))
    d02 = float(np.mean(np.abs(s2 - s0)))
    shock_clips = [luma_stats[f"shock{i}"]["clip"] for i in range(3)]
    shock_means = [luma_stats[f"shock{i}"]["mean"] for i in range(3)]
    # Clear visible shock evolution across the 3 timestamps without blowing out highlights.
    shock_ok = (d01 > 0.008) and (d12 > 0.008) and (d02 > 0.012) and max(shock_clips) <= 0.03
    check(
        "shock_impulse_response",
        shock_ok,
        {
            "means": shock_means,
            "clips": shock_clips,
            "delta_0_1": round(d01, 5),
            "delta_1_2": round(d12, 5),
            "delta_0_2": round(d02, 5),
        },
    )

    # 5. Real two-slot composite with docs/port/look/colossus-baseline.jpg and 240x135 grayscale thumbnail read
    comp_img = Image.open(COMPANION).convert("RGB")
    cw, ch = comp_img.size
    # colossus-baseline.jpg is 1920x540 (two 960x540 16:9 frames side-by-side); crop left 16:9 frame cleanly.
    if cw >= ch * 3:
        comp_img = comp_img.crop((0, 0, cw // 2, ch))
    comp_rgb = np.asarray(comp_img.resize((1920, 1080), Image.LANCZOS), dtype=np.float32) / 255.0

    comp_metrics = {}
    comp_ok = True
    for s in ["calm", "build", "drop"]:
        pr = rgb_cache[s]
        xfade = to_luma(0.5 * pr + 0.5 * comp_rgb)
        add_mix = to_luma(np.clip(pr + comp_rgb, 0.0, 1.0))
        xf_clip = float((xfade > 0.98).mean())
        ad_clip = float((add_mix > 0.98).mean())

        thumb_p = resize_luma(pr, (240, 135))
        thumb_xf = resize_luma(0.5 * pr + 0.5 * comp_rgb, (240, 135))
        sil_contrast = float(np.percentile(thumb_p, 95) - np.percentile(thumb_p, 10))
        xf_contrast = float(np.percentile(thumb_xf, 95) - np.percentile(thumb_xf, 10))

        comp_metrics[s] = {
            "xfade_clip": round(xf_clip, 5),
            "add_clip": round(ad_clip, 4),
            "thumb_240_contrast": round(sil_contrast, 4),
            "xfade_240_contrast": round(xf_contrast, 4),
        }
        if xf_clip >= 0.05:
            comp_ok = False
        if s in ("calm", "build") and ad_clip >= 0.25:
            comp_ok = False
        if sil_contrast < 0.22:
            comp_ok = False

    check("two_slot_composite_and_thumbnail", comp_ok, comp_metrics)

    print(json.dumps(report, indent=2))
    if failures:
        print("\nFAILED CHECKS:", file=sys.stderr)
        for f in failures:
            print(" -", f, file=sys.stderr)
        return 1
    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
