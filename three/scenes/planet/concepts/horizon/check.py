"""Self-verification suite for the Horizon concept vertical slice.

Usage:
    .venv/bin/python three/scenes/planet/concepts/horizon/check.py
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
COLOSSUS_REF = REPO / "docs" / "port" / "look" / "colossus-baseline.jpg"
CAPTURE_SCRIPT = REPO / "three" / "scenes" / "planet" / "tools" / "capture.mjs"
PAGE_REL = "scenes/planet/concepts/horizon/index.html"

PRIMARY = ["calm", "build", "drop", "stress"]
MOTION = [f"motion{i}" for i in range(6)]
SHOCK = [f"shock{i}" for i in range(3)]
ALL_STATES = PRIMARY + ["idle"] + MOTION + SHOCK

LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def load_rgb(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0


def to_luma(rgb: np.ndarray) -> np.ndarray:
    return rgb @ LUMA_W


def luma_stats(luma: np.ndarray) -> dict:
    return {
        "mean": round(float(luma.mean()), 4),
        "p5": round(float(np.percentile(luma, 5)), 4),
        "p50": round(float(np.percentile(luma, 50)), 4),
        "p95": round(float(np.percentile(luma, 95)), 4),
        "black": round(float((luma < 0.02).mean()), 4),
        "clip": round(float((luma > 0.98).mean()), 5),
        "add_clip": round(float((luma + 0.35 > 0.98).mean()), 4),
    }


def compute_ssim(a: np.ndarray, b: np.ndarray) -> float:
    """Global + 8x8 windowed SSIM on [0, 1] luma arrays (downsampled 4x for speed)."""
    a_s = a[::4, ::4]
    b_s = b[::4, ::4]
    h, w = a_s.shape
    bh, bw = h // 8, w // 8
    a_b = a_s[: bh * 8, : bw * 8].reshape(bh, 8, bw, 8).transpose(0, 2, 1, 3).reshape(-1, 64)
    b_b = b_s[: bh * 8, : bw * 8].reshape(bh, 8, bw, 8).transpose(0, 2, 1, 3).reshape(-1, 64)
    mu_a = a_b.mean(axis=1)
    mu_b = b_b.mean(axis=1)
    va = ((a_b - mu_a[:, None]) ** 2).mean(axis=1)
    vb = ((b_b - mu_b[:, None]) ** 2).mean(axis=1)
    cov = ((a_b - mu_a[:, None]) * (b_b - mu_b[:, None])).mean(axis=1)
    c1 = 0.01 ** 2
    c2 = 0.03 ** 2
    ssim_map = ((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / (
        (mu_a ** 2 + mu_b ** 2 + c1) * (va + vb + c2)
    )
    return float(ssim_map.mean())


def laplacian(img: np.ndarray) -> np.ndarray:
    c = img[1:-1, 1:-1]
    return (
        img[:-2, 1:-1] + img[2:, 1:-1] + img[1:-1, :-2] + img[1:-1, 2:] - 4.0 * c
    )


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_black_blocks(luma: np.ndarray) -> dict:
    """Detect corrupted NaN/black-block tiles (zero tiles immediately surrounded by bright tiles)."""
    h, w = luma.shape
    th, tw = h // 32, w // 32
    tiles = luma[: th * 32, : tw * 32].reshape(th, 32, tw, 32).mean(axis=(1, 3))
    glitches = 0
    for y in range(1, th - 1):
        for x in range(1, tw - 1):
            if tiles[y, x] < 0.0005:
                nbrs = [tiles[y - 1, x], tiles[y + 1, x], tiles[y, x - 1], tiles[y, x + 1]]
                if min(nbrs) > 0.18:
                    glitches += 1
    return {"glitch_tiles": glitches, "finite": bool(np.isfinite(luma).all())}


def main():
    failures = []
    report = {}

    # 1. Runtime metadata & determinism check
    meta_ok = True
    gpu_summary = {}
    max_switch_ms = 0.0
    for s in ALL_STATES:
        jpath = SHOTS / f"{s}.json"
        ppath = SHOTS / f"{s}.png"
        if not jpath.exists() or not ppath.exists():
            failures.append(f"missing artifact for state '{s}'")
            meta_ok = False
            continue
        meta = json.loads(jpath.read_text(encoding="utf-8"))
        if not meta.get("ready"):
            failures.append(f"{s}: ready is not true")
            meta_ok = False
        if meta.get("errors"):
            failures.append(f"{s}: console errors/warnings: {meta['errors']}")
            meta_ok = False
        info = meta.get("info") or {}
        if info.get("backend") != "webgpu":
            failures.append(f"{s}: backend={info.get('backend')} != webgpu")
            meta_ok = False
        if s in PRIMARY:
            sw = float(info.get("switchCompileMs") or 0.0)
            max_switch_ms = max(max_switch_ms, sw)
            gpu_summary[s] = {
                "scale": info.get("internalScale"),
                "p50Ms": info.get("p50Ms"),
                "p95Ms": info.get("p95Ms"),
                "maxMs": info.get("maxMs"),
                "gpuRenderMs": info.get("gpuRenderMs"),
                "timestampSupported": info.get("timestampSupported"),
                "drawCalls": info.get("drawCalls"),
                "switchCompileMs": sw,
                "inclinationDeg": info.get("inclinationDeg"),
                "camRadius": info.get("camRadius"),
                "activeShocks": info.get("activeShocks"),
            }

    if max_switch_ms > 40.0:
        failures.append(f"switchCompileMs too high ({max_switch_ms:.2f} ms > 40 ms)")

    # Re-capture drop into a temp directory to prove bit-exact determinism.
    det_match = False
    with tempfile.TemporaryDirectory(prefix="horizon-det-") as tmp:
        res = subprocess.run(
            ["node", str(CAPTURE_SCRIPT), PAGE_REL, tmp, "drop"],
            cwd=str(REPO),
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            failures.append(f"determinism re-capture failed: {res.stderr.strip()}")
        else:
            h1 = sha256_file(SHOTS / "drop.png")
            h2 = sha256_file(Path(tmp) / "drop.png")
            det_match = h1 == h2
            if not det_match:
                failures.append(f"drop.png is NOT bit-exact deterministic ({h1[:12]} != {h2[:12]})")

    report["runtime"] = {
        "meta_ok": meta_ok,
        "deterministic_drop_bit_exact": det_match,
        "max_switch_compile_ms": round(max_switch_ms, 3),
        "primary_gpu": gpu_summary,
    }

    # 2. Luminance, headroom, and corruption checks
    rgbs = {s: load_rgb(SHOTS / f"{s}.png") for s in ALL_STATES if (SHOTS / f"{s}.png").exists()}
    lumas = {s: to_luma(rgb) for s, rgb in rgbs.items()}
    stats = {s: luma_stats(l) for s, l in lumas.items()}
    report["luminance"] = {s: stats[s] for s in PRIMARY + ["idle"] + SHOCK if s in stats}

    if all(s in stats for s in ["calm", "build", "drop"]):
        mc, mb, md = stats["calm"]["mean"], stats["build"]["mean"], stats["drop"]["mean"]
        if not (mc < mb < md):
            failures.append(f"luma means do not strictly rise: calm={mc}, build={mb}, drop={md}")

    for s in ["calm", "build"]:
        if s in stats:
            if stats[s]["black"] < 0.25:
                failures.append(f"{s}: black floor {stats[s]['black']} < 0.25")
            if stats[s]["add_clip"] >= 0.25:
                failures.append(f"{s}: add_clip {stats[s]['add_clip']} >= 0.25")

    for s, st in stats.items():
        if st["clip"] > 0.03:
            failures.append(f"{s}: highlight clip {st['clip']} > 0.03")
        chk = check_black_blocks(lumas[s])
        if not chk["finite"] or chk["glitch_tiles"] > 0:
            failures.append(f"{s}: corruption detected {chk}")
        if st["mean"] < 0.01:
            failures.append(f"{s}: frame appears blank/black (mean={st['mean']})")

    # Verify stress hue shift vs drop (chroma angle differs clearly).
    if "drop" in rgbs and "stress" in rgbs:
        def mean_chroma(rgb, luma):
            mask = (luma > 0.08) & (luma < 0.85)
            sel = rgb[mask]
            if len(sel) == 0:
                return np.zeros(3)
            m = sel.mean(axis=0)
            return m / max(float(m.sum()), 1e-5)
        cd = mean_chroma(rgbs["drop"], lumas["drop"])
        cs = mean_chroma(rgbs["stress"], lumas["stress"])
        chroma_dist = float(np.linalg.norm(cd - cs))
        report["stress_hue_shift_l2"] = round(chroma_dist, 4)
        if chroma_dist < 0.06:
            failures.append(f"stress hue shift barely visible vs drop (chroma_l2={chroma_dist:.4f})")

    # 3. Structural separation (brightness-normalized L1 and 1 - SSIM)
    sep = {}
    if all(s in lumas for s in ["calm", "build", "drop"]):
        norm = {}
        for s in ["calm", "build", "drop"]:
            l = lumas[s]
            norm[s] = np.clip(l * (0.15 / max(float(l.mean()), 1e-5)), 0.0, 1.0)
        for a, b in [("calm", "build"), ("build", "drop"), ("calm", "drop")]:
            nl1 = float(np.abs(norm[a] - norm[b]).mean() / 0.15)
            d_ssim = 1.0 - compute_ssim(norm[a], norm[b])
            sep[f"{a}_vs_{b}"] = {"norm_l1": round(nl1, 4), "one_minus_ssim": round(d_ssim, 4)}
            if nl1 < 0.18 or d_ssim < 0.06:
                failures.append(f"insufficient structural separation {a} vs {b}: norm_l1={nl1:.3f}, 1-SSIM={d_ssim:.3f}")
    report["structural_separation"] = sep

    # 4. Temporal stability across motion0..motion5 and shock0..shock2
    motion_deltas = []
    lap_deltas = []
    pop_shares = []
    for i in range(len(MOTION) - 1):
        a, b = lumas[MOTION[i]], lumas[MOTION[i + 1]]
        pix_d = float(np.abs(b - a).mean())
        ld = np.abs(laplacian(b) - laplacian(a))
        lap_d = float(ld.mean())
        pop = float((ld > 0.12).mean())
        motion_deltas.append(round(pix_d, 6))
        lap_deltas.append(round(lap_d, 6))
        pop_shares.append(round(pop, 6))

    lap_cv = float(np.std(lap_deltas) / max(np.mean(lap_deltas), 1e-8)) if lap_deltas else 0.0
    report["motion_stability"] = {
        "pixel_l1": motion_deltas,
        "laplacian_l1": lap_deltas,
        "pop_share_gt_0_12": pop_shares,
        "max_lap_l1": round(max(lap_deltas), 6) if lap_deltas else 0.0,
        "lap_cv": round(lap_cv, 4),
    }
    if not motion_deltas or max(motion_deltas) < 1e-5:
        failures.append("motion0..motion5 show zero camera/plasma motion")
    if lap_deltas and max(lap_deltas) > 0.008:
        failures.append(f"motion high-frequency shimmer too high (max_lap_l1={max(lap_deltas):.5f} > 0.008)")
    if pop_shares and max(pop_shares) > 0.0015:
        failures.append(f"sub-pixel popping detected in motion burst (pop_share={max(pop_shares):.5f} > 0.0015)")

    # Shock impulse progression: shock0 (+0.02s), shock1 (+0.15s), shock2 (+0.60s).
    if all(s in lumas for s in SHOCK):
        s0, s1, s2 = lumas["shock0"], lumas["shock1"], lumas["shock2"]
        d01 = float(np.abs(s1 - s0).mean())
        d12 = float(np.abs(s2 - s1).mean())
        # Compare shock progression in luma mean and peak change without highlight blowout.
        m0, m1, m2 = float(s0.mean()), float(s1.mean()), float(s2.mean())
        report["shock_response"] = {
            "luma_means": [round(m0, 4), round(m1, 4), round(m2, 4)],
            "delta_0_to_1": round(d01, 5),
            "delta_1_to_2": round(d12, 5),
            "clips": [stats[s]["clip"] for s in SHOCK],
        }
        if d01 < 0.003 or d12 < 0.003:
            failures.append(f"shock0..shock2 progression too weak (d01={d01:.5f}, d12={d12:.5f})")
        if m2 >= max(m0, m1):
            failures.append(f"shock2 did not decay relative to impact peak ({m0:.4f}, {m1:.4f}, {m2:.4f})")

    # 5. Real two-slot composite & 240x135 grayscale thumbnail read
    comp_report = {}
    if COLOSSUS_REF.exists():
        ref_img = Image.open(COLOSSUS_REF).convert("RGB")
        sample_rgb = rgbs["calm"]
        H, W, _ = sample_rgb.shape
        ref_resized = np.asarray(ref_img.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255.0

        for s in ["calm", "build", "drop"]:
            a = rgbs[s]
            xfade = 0.5 * a + 0.5 * ref_resized
            add_mix = np.clip(a + ref_resized, 0.0, 1.0)
            xf_luma = to_luma(xfade)
            ad_luma = to_luma(add_mix)

            xf_clip = float((xf_luma > 0.98).mean())
            ad_clip = float((ad_luma > 0.98).mean())

            # 240x135 grayscale thumbnail silhouette contrast (both solo and crossfade).
            solo_thumb = np.asarray(
                Image.fromarray((lumas[s] * 255).clip(0, 255).astype(np.uint8)).resize((240, 135), Image.LANCZOS),
                dtype=np.float32,
            ) / 255.0
            xf_thumb = np.asarray(
                Image.fromarray((xf_luma * 255).clip(0, 255).astype(np.uint8)).resize((240, 135), Image.LANCZOS),
                dtype=np.float32,
            ) / 255.0

            solo_span = float(np.percentile(solo_thumb, 95) - np.percentile(solo_thumb, 10))
            xf_span = float(np.percentile(xf_thumb, 95) - np.percentile(xf_thumb, 10))
            solo_std = float(solo_thumb.std())

            comp_report[s] = {
                "crossfade_clip": round(xf_clip, 5),
                "additive_clip": round(ad_clip, 4),
                "solo_240_p95_p10": round(solo_span, 4),
                "solo_240_std": round(solo_std, 4),
                "xfade_240_p95_p10": round(xf_span, 4),
            }

            if xf_clip >= 0.05:
                failures.append(f"{s}: crossfade clip {xf_clip:.4f} >= 0.05")
            if s in ("calm", "build") and ad_clip >= 0.25:
                failures.append(f"{s}: additive composite clip {ad_clip:.4f} >= 0.25")
            if solo_span < 0.20:
                failures.append(f"{s}: weak 240x135 grayscale silhouette contrast ({solo_span:.3f} < 0.20)")
    else:
        failures.append(f"missing companion stand-in image {COLOSSUS_REF}")
    report["composite_and_thumbnail"] = comp_report

    report["pass"] = len(failures) == 0
    report["failures"] = failures
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
