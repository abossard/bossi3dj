#!/usr/bin/env python3
"""Automated acceptance verification for the aurora Planet-slot concept slice.

Run from repo root:
  .venv/bin/python three/scenes/planet/concepts/aurora/check.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[5]
AURORA_DIR = Path(__file__).resolve().parent
SHOTS_DIR = AURORA_DIR / "shots"
COLOSSUS_REF = REPO_ROOT / "docs/port/look/colossus-baseline.jpg"
CAPTURE_SCRIPT = REPO_ROOT / "three/scenes/planet/tools/capture.mjs"
PAGE_REL = "scenes/planet/concepts/aurora/index.html"

PRIMARY_STATES = ["calm", "build", "drop", "stress"]
MOTION_STATES = [f"motion{i}" for i in range(6)]
SHOCK_STATES = [f"shock{i}" for i in range(3)]
ALL_STATES = PRIMARY_STATES + ["idle"] + MOTION_STATES + SHOCK_STATES


def load_rgb(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0


def rgb_to_luma(rgb: np.ndarray) -> np.ndarray:
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def luma_stats(luma: np.ndarray) -> dict[str, float]:
    return {
        "mean": round(float(luma.mean()), 4),
        "p5": round(float(np.percentile(luma, 5)), 4),
        "p50": round(float(np.percentile(luma, 50)), 4),
        "p95": round(float(np.percentile(luma, 95)), 4),
        "p98": round(float(np.percentile(luma, 98)), 4),
        "black": round(float((luma < 0.02).mean()), 4),
        "clip": round(float((luma > 0.98).mean()), 4),
        "add_clip": round(float((luma > 0.50).mean()), 4),
    }


def ssim_windowed(a: np.ndarray, b: np.ndarray, block: int = 8) -> float:
    h = (a.shape[0] // block) * block
    w = (a.shape[1] // block) * block
    aa = a[:h, :w].reshape(h // block, block, w // block, block).transpose(0, 2, 1, 3)
    bb = b[:h, :w].reshape(h // block, block, w // block, block).transpose(0, 2, 1, 3)
    mu_a = aa.mean(axis=(2, 3))
    mu_b = bb.mean(axis=(2, 3))
    var_a = aa.var(axis=(2, 3))
    var_b = bb.var(axis=(2, 3))
    cov = ((aa - mu_a[..., None, None]) * (bb - mu_b[..., None, None])).mean(axis=(2, 3))
    c1 = 0.01 ** 2
    c2 = 0.03 ** 2
    num = (2.0 * mu_a * mu_b + c1) * (2.0 * cov + c2)
    den = (mu_a ** 2 + mu_b ** 2 + c1) * (var_a + var_b + c2)
    return float((num / np.maximum(den, 1e-8)).mean())


def laplacian(img: np.ndarray) -> np.ndarray:
    return (
        4.0 * img[1:-1, 1:-1]
        - img[:-2, 1:-1]
        - img[2:, 1:-1]
        - img[1:-1, :-2]
        - img[1:-1, 2:]
    )


def has_corrupt_black_tile(rgb: np.ndarray) -> bool:
    """Detect non-finite pixel values or anomalous pure-zero rectangular corruption blocks
    spanning bright mid-sky/lake regions (natural pure-black top sky margin is normal)."""
    if not np.isfinite(rgb).all():
        return True
    if float(rgb.max()) < 0.05:
        return True
    # Check lower-middle horizontal strip (mountains + reflection) is not dead zero.
    mid_strip = rgb[rgb.shape[0] // 3 : (2 * rgb.shape[0]) // 3, :]
    if float(mid_strip.max()) < 0.05:
        return True
    return False


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    failures: list[str] = []
    report: dict[str, object] = {}

    # 1. Runtime and determinism
    runtime_summary: dict[str, object] = {}
    for st in ALL_STATES:
        jpath = SHOTS_DIR / f"{st}.json"
        ppath = SHOTS_DIR / f"{st}.png"
        if not jpath.exists() or not ppath.exists():
            failures.append(f"missing capture files for state '{st}'")
            continue
        meta = json.loads(jpath.read_text())
        info = meta.get("info") or {}
        errs = meta.get("errors") or []
        runtime_summary[st] = {
            "ready": meta.get("ready"),
            "errors": len(errs),
            "backend": info.get("backend"),
            "p50Ms": info.get("p50Ms"),
            "p95Ms": info.get("p95Ms"),
            "msPerFrame": info.get("msPerFrame"),
            "gpuRenderMs": info.get("gpuRenderMs"),
            "drawCalls": info.get("drawCalls"),
            "switchCompileMs": info.get("switchCompileMs"),
        }
        if meta.get("ready") is not True:
            failures.append(f"{st}: ready != true")
        if errs:
            failures.append(f"{st}: console errors/warnings present: {errs}")
        if info.get("backend") != "webgpu":
            failures.append(f"{st}: backend={info.get('backend')} (expected webgpu)")
        if (info.get("switchCompileMs") or 0) > 100.0:
            failures.append(f"{st}: switchCompileMs={info.get('switchCompileMs')}ms looks like a cold compile hitch")

    # Bit-exact determinism: re-capture drop into a temp dir and verify identical SHA-256 bytes.
    drop_orig = SHOTS_DIR / "drop.png"
    det_match = False
    drop_sha1 = sha256_file(drop_orig) if drop_orig.exists() else ""
    drop_sha2 = ""
    with tempfile.TemporaryDirectory(prefix="aurora_det_") as tmp:
        proc = subprocess.run(
            ["node", str(CAPTURE_SCRIPT), PAGE_REL, tmp, "drop"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        det_png = Path(tmp) / "drop.png"
        if proc.returncode != 0 or not det_png.exists():
            failures.append(f"determinism recapture failed (rc={proc.returncode}): {proc.stderr.strip()}")
        else:
            drop_sha2 = sha256_file(det_png)
            det_match = drop_sha1 == drop_sha2
            if not det_match:
                failures.append(f"determinism failed: drop.png sha {drop_sha1[:12]} != {drop_sha2[:12]}")

    report["runtime_determinism"] = {
        "bit_exact_drop": det_match,
        "drop_sha256": drop_sha1[:16],
        "states": runtime_summary,
    }

    # 2. Luminance, headroom, and corruption checks
    rgbs: dict[str, np.ndarray] = {}
    lumas: dict[str, np.ndarray] = {}
    stats: dict[str, dict[str, float]] = {}
    for st in ALL_STATES:
        ppath = SHOTS_DIR / f"{st}.png"
        if not ppath.exists():
            continue
        rgb = load_rgb(ppath)
        luma = rgb_to_luma(rgb)
        rgbs[st] = rgb
        lumas[st] = luma
        st_stats = luma_stats(luma)
        stats[st] = st_stats
        if has_corrupt_black_tile(rgb):
            failures.append(f"{st}: NaN or black-block corruption detected")
        if st_stats["clip"] > 0.03:
            failures.append(f"{st}: clip={st_stats['clip']} > 0.03")

    if all(s in stats for s in ("calm", "build", "drop")):
        if not (stats["calm"]["mean"] < stats["build"]["mean"] < stats["drop"]["mean"]):
            failures.append(
                f"luma means do not strictly rise: calm={stats['calm']['mean']}, "
                f"build={stats['build']['mean']}, drop={stats['drop']['mean']}"
            )
        for st in ("calm", "build"):
            if stats[st]["black"] < 0.25:
                failures.append(f"{st}: black={stats[st]['black']} < 0.25")
            if stats[st]["add_clip"] >= 0.25:
                failures.append(f"{st}: add_clip={stats[st]['add_clip']} >= 0.25")

    if "idle" in stats:
        if stats["idle"]["mean"] < 0.015 or stats["idle"]["p95"] < 0.06:
            failures.append(f"idle: too dim / stagnant autonomous presence ({stats['idle']})")

    report["luminance_headroom"] = {k: stats[k] for k in PRIMARY_STATES + ["idle"] if k in stats}

    # 3. Structural separation (equal-mean rescaled calm/build/drop)
    sep_results: dict[str, dict[str, float]] = {}
    if all(s in lumas for s in ("calm", "build", "drop")):
        normed = {}
        target_mean = 0.10
        for s in ("calm", "build", "drop"):
            m = max(float(lumas[s].mean()), 1e-6)
            normed[s] = np.clip(lumas[s] * (target_mean / m), 0.0, 1.0)
        for a, b in (("calm", "build"), ("build", "drop"), ("calm", "drop")):
            la, lb = normed[a], normed[b]
            norm_l1 = float(np.abs(la - lb).mean() / max(float((0.5 * (la + lb)).mean()), 1e-6))
            one_minus_ssim = 1.0 - ssim_windowed(la, lb, block=8)
            sep_results[f"{a}_vs_{b}"] = {
                "norm_l1": round(norm_l1, 4),
                "one_minus_ssim": round(one_minus_ssim, 4),
            }
            if norm_l1 < 0.22 or one_minus_ssim < 0.05:
                failures.append(
                    f"structural separation too weak for {a}_vs_{b}: "
                    f"norm_l1={norm_l1:.4f}, 1-SSIM={one_minus_ssim:.4f}"
                )
    report["structural_separation"] = sep_results

    # 4. Temporal stability (motion0..5 and shock0..2)
    motion_deltas: list[float] = []
    motion_lap_rms: list[float] = []
    if all(s in lumas for s in MOTION_STATES):
        laps = [laplacian(lumas[s]) for s in MOTION_STATES]
        for i in range(len(MOTION_STATES) - 1):
            l0, l1 = lumas[MOTION_STATES[i]], lumas[MOTION_STATES[i + 1]]
            motion_deltas.append(round(float(np.abs(l1 - l0).mean()), 6))
            motion_lap_rms.append(round(float(np.sqrt(np.mean((laps[i + 1] - laps[i]) ** 2))), 6))
        max_lap = max(motion_lap_rms)
        med_lap = float(np.median(motion_lap_rms))
        lap_ratio = max_lap / max(med_lap, 1e-6)
        if max_lap > 0.012:
            failures.append(f"motion shimmer too high: max_lap_rms={max_lap:.5f} > 0.012")
        if lap_ratio > 2.0:
            failures.append(f"motion step-to-step jitter spike: max/med={lap_ratio:.2f} > 2.0")
        if min(motion_deltas) < 0.00005:
            failures.append(f"motion frames appear frozen: min_delta={min(motion_deltas)}")
        report["motion_stability"] = {
            "frame_l1_deltas": motion_deltas,
            "laplacian_rms_deltas": motion_lap_rms,
            "max_lap_rms": max_lap,
            "lap_stability_ratio": round(lap_ratio, 3),
        }

    if all(s in lumas for s in SHOCK_STATES):
        s0, s1, s2 = lumas["shock0"], lumas["shock1"], lumas["shock2"]
        m0, m1, m2 = float(s0.mean()), float(s1.mean()), float(s2.mean())
        p95_0, p95_1, p95_2 = (
            float(np.percentile(s0, 95)),
            float(np.percentile(s1, 95)),
            float(np.percentile(s2, 95)),
        )
        d01 = float(np.abs(s1 - s0).mean())
        d12 = float(np.abs(s2 - s1).mean())
        d02 = float(np.abs(s2 - s0).mean())
        report["shock_response"] = {
            "means": [round(m0, 4), round(m1, 4), round(m2, 4)],
            "p95s": [round(p95_0, 4), round(p95_1, 4), round(p95_2, 4)],
            "clips": [stats[s]["clip"] for s in SHOCK_STATES],
            "delta_0_to_1": round(d01, 5),
            "delta_1_to_2": round(d12, 5),
            "delta_0_to_2": round(d02, 5),
        }
        # Expect visible response across impulse window and smooth settling toward shock2 without clipping.
        if max(d01, d12) < 0.0015:
            failures.append(f"shock impulse barely moved pixels: d01={d01:.5f}, d12={d12:.5f}")
        if not (m1 >= m2 and p95_1 >= p95_2 - 0.01):
            failures.append(
                f"shock did not settle cleanly from shock1 to shock2: "
                f"means=({m0:.4f}, {m1:.4f}, {m2:.4f}), p95s=({p95_0:.4f}, {p95_1:.4f}, {p95_2:.4f})"
            )

    # 5. Real two-slot composite with colossus-baseline.jpg and 240x135 grayscale thumbnail read
    comp_results: dict[str, object] = {}
    if COLOSSUS_REF.exists() and all(s in rgbs for s in ("calm", "build", "drop")):
        col_img = Image.open(COLOSSUS_REF).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
        col_rgb = np.asarray(col_img, dtype=np.float32) / 255.0
        for st in ("calm", "build", "drop"):
            a_rgb = rgbs[st]
            xfade = 0.5 * a_rgb + 0.5 * col_rgb
            add_mix = np.clip(a_rgb + col_rgb, 0.0, 1.0)
            xf_clip = float((rgb_to_luma(xfade) > 0.98).mean())
            ad_clip = float((rgb_to_luma(add_mix) > 0.98).mean())
            comp_results[st] = {
                "crossfade_clip": round(xf_clip, 4),
                "additive_clip": round(ad_clip, 4),
                "standalone_black": stats[st]["black"],
            }
            if xf_clip >= 0.05:
                failures.append(f"composite {st}: crossfade_clip={xf_clip:.4f} >= 0.05")
            if st in ("calm", "build") and ad_clip >= 0.25:
                failures.append(f"composite {st}: additive_clip={ad_clip:.4f} >= 0.25")
    else:
        failures.append(f"missing colossus companion image at {COLOSSUS_REF}")

    thumb_results: dict[str, dict[str, float]] = {}
    for st in PRIMARY_STATES:
        ppath = SHOTS_DIR / f"{st}.png"
        if not ppath.exists():
            continue
        im = Image.open(ppath).convert("RGB").resize((240, 135), Image.Resampling.LANCZOS)
        tl = rgb_to_luma(np.asarray(im, dtype=np.float32) / 255.0)
        contrast = float(np.percentile(tl, 98) - np.percentile(tl, 10))
        std = float(tl.std())
        thumb_results[st] = {"p98_minus_p10": round(contrast, 4), "std": round(std, 4)}
        if contrast < 0.16 or std < 0.035:
            failures.append(f"thumbnail {st}: weak 240x135 grayscale contrast ({thumb_results[st]})")

    report["two_slot_composite"] = comp_results
    report["thumbnail_240x135"] = thumb_results
    report["passed"] = len(failures) == 0
    report["failures"] = failures

    print(json.dumps(report, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
