"""Automated acceptance and lookdev verification for Planet Concept: Swarm (Round 2).

Run from repo root:
    .venv/bin/python three/scenes/swarm/concepts/swarm/check.py
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
SHOTS = HERE / "shots"
CAPTURE_SCRIPT = REPO / "three/scenes/swarm/tools/capture.mjs"
MIX_SCRIPT = REPO / "three/scenes/swarm/tools/mix.py"
PAGE_REL = "scenes/swarm/concepts/swarm/index.html"

LATTICE_PAIRS = [
    ("calm_vs_concept_idle", "calm", REPO / "three/scenes/gravity_lattice/concepts/out/gravity_lattice_idle.png"),
    ("drop_vs_concept_drop", "drop", REPO / "three/scenes/gravity_lattice/concepts/out/gravity_lattice_drop.png"),
    ("calm_vs_prod_idle_cam1", "calm", REPO / "three/scenes/gravity_lattice/out/beauty/idle_cam1.png"),
    ("drop_vs_prod_drop_cam1", "drop", REPO / "three/scenes/gravity_lattice/out/beauty/drop_cam1.png"),
]

PRIMARY = ["calm", "build", "drop", "stress"]
LOCKED = ["calm_lock", "build_lock", "drop_lock"]
HUE_SWEEP = [f"hue{i}" for i in range(8)]
MOTION = [f"motion{i}" for i in range(6)]
SHOCK = [f"shock{i}" for i in range(3)]
ALL_STATES = PRIMARY + LOCKED + HUE_SWEEP + MOTION + SHOCK + ["idle"]

LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def load_rgb(path: Path) -> np.ndarray:
    img = Image.open(path).convert("RGB")
    return np.asarray(img, dtype=np.float32) / 255.0


def to_luma(rgb: np.ndarray) -> np.ndarray:
    return rgb @ LUMA_W


def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, np.power(np.clip((c + 0.055) / 1.055, 0.0, 1.0), 2.4))


def rgb_to_oklch(rgb_srgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Exact sRGB -> linear-sRGB -> OKLab -> OKLCH conversion (Bjorn Ottosson matrices)."""
    lin = srgb_to_linear(rgb_srgb)
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
    l_ = np.cbrt(np.maximum(0.0, 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b))
    m_ = np.cbrt(np.maximum(0.0, 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b))
    s_ = np.cbrt(np.maximum(0.0, 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b_ = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    C = np.hypot(a, b_)
    H = (np.degrees(np.arctan2(b_, a)) + 360.0) % 360.0
    return L, C, H


def oklch_stats(rgb_srgb: np.ndarray) -> dict:
    _, C, H = rgb_to_oklch(rgb_srgb)
    chrom = C > 0.04
    in_cobalt = chrom & (H >= 230.0) & (H <= 290.0)
    in_cool_over_190 = chrom & (H > 190.0) & (H < 330.0)
    chrom_count = int(chrom.sum())
    cobalt_frac_all = float(in_cobalt.mean())
    cobalt_frac_chrom = float(in_cobalt.sum() / chrom_count) if chrom_count > 0 else 0.0
    if chrom_count > 0:
        rad = np.radians(H[chrom])
        mean_h = float((np.degrees(np.arctan2(np.sin(rad).mean(), np.cos(rad).mean())) + 360.0) % 360.0)
    else:
        mean_h = None
    return {
        "chrom_frac": round(float(chrom.mean()), 4),
        "cobalt_230_290_all": round(cobalt_frac_all, 6),
        "cobalt_230_290_chrom": round(cobalt_frac_chrom, 6),
        "cool_over_190_all": round(float(in_cool_over_190.mean()), 6),
        "mean_hue_deg": None if mean_h is None else round(mean_h, 1),
    }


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


def count_resolved_particles(luma: np.ndarray, roi_mask: np.ndarray) -> dict:
    """Count discrete resolved particles at 1920x1080 inside the Planet-and-ring ROI:
    - 3x3 local maximum strictly >= 0.08 above the 5x5 local mean
    - connected bright blob around peak spans >= 2 px diameter (rejecting 1 px speckle).
    """
    h, w = luma.shape
    mean5 = box_blur_2d(luma, 5)

    # 3x3 neighborhood max with deterministic tie-breaking (strictly > earlier neighbors, >= later neighbors)
    c = luma[1:-1, 1:-1]
    is_peak = np.ones_like(c, dtype=bool)
    shifts = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    for idx_s, (dy, dx) in enumerate(shifts):
        nb = luma[1 + dy : h - 1 + dy, 1 + dx : w - 1 + dx]
        if idx_s < 4:
            is_peak &= c > nb
        else:
            is_peak &= c >= nb

    prom = c - mean5[1:-1, 1:-1]
    cand = is_peak & (prom >= 0.08) & roi_mask[1:-1, 1:-1]
    ys, xs = np.nonzero(cand)
    ys = ys + 1
    xs = xs + 1

    raw_peaks = int(len(ys))
    resolved = 0
    speckle_rejected = 0
    # Inspect connected bright pixels around each peak inside a 15x15 window
    for py, px in zip(ys.tolist(), xs.tolist()):
        base = float(mean5[py, px])
        pk = float(luma[py, px])
        thr = max(base + 0.035, 0.5 * (pk + base))
        y0, y1 = max(0, py - 7), min(h, py + 8)
        x0, x1 = max(0, px - 7), min(w, px + 8)
        patch = luma[y0:y1, x0:x1] >= thr
        sy, sx = py - y0, px - x0
        ph, pw = patch.shape
        visited = np.zeros((ph, pw), dtype=bool)
        q = deque([(sy, sx)])
        visited[sy, sx] = True
        min_y = max_y = sy
        min_x = max_x = sx
        area = 0
        while q:
            cy, cx = q.popleft()
            area += 1
            if cy < min_y:
                min_y = cy
            if cy > max_y:
                max_y = cy
            if cx < min_x:
                min_x = cx
            if cx > max_x:
                max_x = cx
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0:
                        continue
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < ph and 0 <= nx < pw and patch[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        q.append((ny, nx))
        span_y = max_y - min_y + 1
        span_x = max_x - min_x + 1
        # Blob must span >= 2 px diameter (rejects isolated 1x1 pixel speckle)
        if max(span_x, span_y) >= 2 and area >= 3:
            resolved += 1
        else:
            speckle_rejected += 1

    return {
        "resolved_particles": resolved,
        "raw_peaks": raw_peaks,
        "speckle_rejected": speckle_rejected,
    }


def isolated_shimmer_fraction(a: np.ndarray, b: np.ndarray) -> float:
    """Fraction of pixels flipping sharply relative to their 8 spatial neighbors between adjacent frames."""
    diff = np.abs(b - a)
    h, w = diff.shape
    c = diff[1:-1, 1:-1]
    nb_sum = (
        diff[:-2, :-2]
        + diff[:-2, 1:-1]
        + diff[:-2, 2:]
        + diff[1:-1, :-2]
        + diff[1:-1, 2:]
        + diff[2:, :-2]
        + diff[2:, 1:-1]
        + diff[2:, 2:]
    )
    nb_mean = nb_sum * 0.125
    # Isolated 1-px temporal spike: pixel jumps sharply (> 0.06) while 8-neighbors stay calm (< c / 2.5)
    shimmer = (c > 0.06) & (c > nb_mean * 2.5 + 0.025)
    return float(shimmer.mean())


def pixel_dispersion_metrics(luma: np.ndarray, cx: float, cy: float) -> dict:
    """Measure 2D spatial dispersion of bright structure (luma > 0.06) around Planet center."""
    ys, xs = np.nonzero(luma > 0.06)
    if len(xs) == 0:
        return {"bright_px": 0, "radial_std_px": 0.0, "radial_p95_px": 0.0, "vertical_std_px": 0.0}
    dx = xs.astype(np.float32) - cx
    dy = ys.astype(np.float32) - cy
    r = np.hypot(dx, dy)
    return {
        "bright_px": int(len(xs)),
        "radial_std_px": round(float(np.std(r)), 2),
        "radial_p95_px": round(float(np.percentile(r, 95)), 2),
        "vertical_std_px": round(float(np.std(dy)), 2),
    }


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
    dispersions = {}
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
                "particleCount": info.get("particleCount"),
                "switchCompileMs": info.get("switchCompileMs"),
                "internalScale": info.get("internalScale"),
            }
        if info.get("dispersion") is not None:
            dispersions[s] = info["dispersion"]

    check("runtime_all_states", len(runtime_issues) == 0, runtime_issues or timings)

    switch_vals = [
        timings[s]["switchCompileMs"]
        for s in PRIMARY
        if s in timings and timings[s]["switchCompileMs"] is not None
    ]
    max_switch = max(switch_vals) if switch_vals else 999.0
    check("switch_compile_warm", max_switch < 120.0, {"max_switchCompileMs": max_switch, "per_state": switch_vals})

    # GPU budget check: p50Ms <= 5.0 at capture states
    p50_vals = {s: timings[s]["p50Ms"] for s in PRIMARY if s in timings and timings[s]["p50Ms"] is not None}
    gpu_budget_ok = len(p50_vals) == len(PRIMARY) and all(v <= 5.0 for v in p50_vals.values())
    check("gpu_budget_p50_le_5ms", gpu_budget_ok, timings)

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
        check(
            "determinism_drop_bit_exact",
            det_ok and h1 == h2 and len(h1) == 64,
            {"sha1": h1[:16], "sha2": h2[:16], "rc": proc.returncode},
        )

    # 2. Luminance, black floor, clip, fill, lower-half headroom, margins, and focal peak
    rgb_cache = {}
    luma_cache = {}
    luma_stats = {}
    corrupt_issues = []

    for s in ALL_STATES:
        pp = SHOTS / f"{s}.png"
        if not pp.exists():
            continue
        rgb = load_rgb(pp)
        luma = to_luma(rgb)
        rgb_cache[s] = rgb
        luma_cache[s] = luma

        mean = float(luma.mean())
        black = float((luma < 0.02).mean())
        clip = float((luma > 0.98).mean())
        fill_gt005 = float((luma > 0.05).mean())
        h_img, w_img = luma.shape
        lower_gt005 = float((luma[h_img // 2 :, :] > 0.05).mean())
        p90 = float(np.percentile(luma, 90))
        p999 = float(np.percentile(luma, 99.9))
        focal_ratio = p999 / max(p90, 0.05)

        luma_stats[s] = {
            "mean": round(mean, 4),
            "p50": round(float(np.percentile(luma, 50)), 4),
            "p90": round(p90, 4),
            "p95": round(float(np.percentile(luma, 95)), 4),
            "p99_9": round(p999, 4),
            "focal_ratio": round(focal_ratio, 2),
            "black_lt002": round(black, 4),
            "fill_gt005": round(fill_gt005, 4),
            "lower_gt005": round(lower_gt005, 4),
            "clip": round(clip, 5),
        }

        if not np.all(np.isfinite(rgb)) or mean < 0.004 or mean > 0.95:
            corrupt_issues.append(f"{s} abnormal mean={mean:.4f}")
        if clip > 0.03:
            corrupt_issues.append(f"{s} clip={clip:.5f} > 0.03")

    m_calm, m_build, m_drop = luma_stats["calm"]["mean"], luma_stats["build"]["mean"], luma_stats["drop"]["mean"]
    check("luma_strictly_rising", m_calm < m_build < m_drop, {"calm": m_calm, "build": m_build, "drop": m_drop, "stress": luma_stats["stress"]["mean"]})
    check(
        "black_floor_ge_025",
        all(luma_stats[s]["black_lt002"] >= 0.25 for s in PRIMARY),
        {s: luma_stats[s]["black_lt002"] for s in PRIMARY},
    )
    check("no_clip_or_corruption", len(corrupt_issues) == 0, corrupt_issues or {k: luma_stats[k]["clip"] for k in PRIMARY + ["idle"]})

    # Frame fill <= 0.35 globally, lower-half <= 0.35 in drop & stress, dark borders on all 4 edges
    fill_ok = all(luma_stats[s]["fill_gt005"] <= 0.35 for s in PRIMARY)
    lower_ok = luma_stats["drop"]["lower_gt005"] <= 0.35 and luma_stats["stress"]["lower_gt005"] <= 0.35
    border_stats = {}
    border_ok = True
    for s in PRIMARY:
        lm = luma_cache[s]
        h_i, w_i = lm.shape
        bh, bw = int(h_i * 0.05), int(w_i * 0.05)
        edges = {
            "top": round(float((lm[:bh, :] > 0.05).mean()), 4),
            "bottom": round(float((lm[-bh:, :] > 0.05).mean()), 4),
            "left": round(float((lm[:, :bw] > 0.05).mean()), 4),
            "right": round(float((lm[:, -bw:] > 0.05).mean()), 4),
        }
        border_stats[s] = edges
        if max(edges.values()) > 0.06:
            border_ok = False
    check(
        "frame_fill_lower_headroom_margins",
        fill_ok and lower_ok and border_ok,
        {
            "fill_gt005": {s: luma_stats[s]["fill_gt005"] for s in PRIMARY},
            "lower_gt005": {s: luma_stats[s]["lower_gt005"] for s in PRIMARY},
            "borders_gt005": border_stats,
        },
    )

    # Focal concentration: p99.9 / max(p90, 0.05) >= 3.0 AND Planet face center stays dark
    # Projected Planet center with dist=5.00, elev=0.30, target=(0.04, -0.21, 0), fov=36 is near (947, 470)
    planet_cx, planet_cy = 947, 470
    center_lumas = {}
    for s in PRIMARY:
        lm = luma_cache[s]
        patch = lm[planet_cy - 30 : planet_cy + 30, planet_cx - 30 : planet_cx + 30]
        center_lumas[s] = round(float(patch.mean()), 4)
    focal_ratios = {s: luma_stats[s]["focal_ratio"] for s in PRIMARY}
    focal_ok = all(r >= 3.0 for r in focal_ratios.values()) and all(v < 0.08 for v in center_lumas.values())
    check("focal_peak_and_dark_planet_center", focal_ok, {"focal_ratios": focal_ratios, "planet_center_luma": center_lumas})

    # 3. True structural change (both normal and camera-locked) + rising physical dispersion
    def eval_ssim_set(names: tuple[str, str, str]) -> tuple[bool, dict]:
        eq = {}
        for s in names:
            th = resize_luma(rgb_cache[s], (480, 270))
            eq[s] = np.clip(th * (0.15 / max(1e-5, float(th.mean()))), 0.0, 1.0)
        cb = 1.0 - ssim_2d(eq[names[0]], eq[names[1]])
        cd = 1.0 - ssim_2d(eq[names[0]], eq[names[2]])
        bd = 1.0 - ssim_2d(eq[names[1]], eq[names[2]])
        res = {
            "calm_vs_build": round(cb, 4),
            "calm_vs_drop": round(cd, 4),
            "build_vs_drop": round(bd, 4),
        }
        return (cb >= 0.30 and cd >= 0.45), res

    norm_ssim_ok, norm_ssim = eval_ssim_set(("calm", "build", "drop"))
    lock_ssim_ok, lock_ssim = eval_ssim_set(("calm_lock", "build_lock", "drop_lock"))

    # Physical dispersion check (both 3D GPU readback and 2D pixel dispersion on camera-locked frames)
    px_disp = {s: pixel_dispersion_metrics(luma_cache[s], float(planet_cx), float(planet_cy)) for s in LOCKED}
    px_rising = (
        px_disp["calm_lock"]["vertical_std_px"] < px_disp["build_lock"]["vertical_std_px"] < px_disp["drop_lock"]["vertical_std_px"]
    )
    sim_rising = True
    sim_disp_summary = {}
    if all(s in dispersions for s in LOCKED):
        c_d, b_d, d_d = dispersions["calm_lock"], dispersions["build_lock"], dispersions["drop_lock"]
        sim_disp_summary = {"calm_lock": c_d, "build_lock": b_d, "drop_lock": d_d}
        sim_rising = (
            c_d["crustP95Alt"] < b_d["crustP95Alt"] < d_d["crustP95Alt"]
            and c_d["ringVerticalP95"] < b_d["ringVerticalP95"] < d_d["ringVerticalP95"]
        )

    check(
        "structural_change_and_dispersion",
        norm_ssim_ok and lock_ssim_ok and px_rising and sim_rising,
        {
            "normal_1_minus_ssim": norm_ssim,
            "locked_1_minus_ssim": lock_ssim,
            "pixel_dispersion_locked": px_disp,
            "sim_3d_dispersion_locked": sim_disp_summary,
        },
    )

    # 4. Resolved discrete particles inside Planet-and-ring ROI (excluding far background stars)
    # Tight elliptical ROI enclosing Planet + rings + drop ejecta (rx=860, ry=430 around planet center)
    h_img, w_img = luma_cache["calm"].shape
    yy, xx = np.ogrid[:h_img, :w_img]
    roi_mask = (((xx - planet_cx) / 860.0) ** 2 + ((yy - planet_cy) / 430.0) ** 2) <= 1.0

    part_counts = {}
    for s in ["calm", "build", "drop", "stress"]:
        part_counts[s] = count_resolved_particles(luma_cache[s], roi_mask)
    c_p = part_counts["calm"]["resolved_particles"]
    b_p = part_counts["build"]["resolved_particles"]
    d_p = part_counts["drop"]["resolved_particles"]
    part_ok = (b_p >= 1500) and (d_p >= 1500) and (b_p > c_p) and (d_p > c_p)
    check("resolved_discrete_particles", part_ok, part_counts)

    # 5. Temporal stability without twinkle across motion0..motion5 + shock0..shock2 progression
    motion_deltas = []
    lap_deltas = []
    lap_p99s = []
    shimmer_fracs = []
    for i in range(5):
        a = luma_cache[f"motion{i}"]
        b = luma_cache[f"motion{i + 1}"]
        motion_deltas.append(float(np.mean(np.abs(b - a))))
        dl = np.abs(laplacian(b) - laplacian(a))
        lap_deltas.append(float(np.mean(dl)))
        lap_p99s.append(float(np.percentile(dl, 99)))
        shimmer_fracs.append(isolated_shimmer_fraction(a, b))

    lap_mean = float(np.mean(lap_deltas))
    lap_max = float(np.max(lap_deltas))
    lap_ratio = lap_max / max(1e-6, float(np.min(lap_deltas)))
    max_shimmer = float(np.max(shimmer_fracs))
    motion_ok = (
        (0.0001 < float(np.mean(motion_deltas)) < 0.03)
        and (lap_mean < 0.015)
        and (lap_ratio < 1.65)
        and (max_shimmer < 0.001)
    )
    check(
        "temporal_motion_and_anti_twinkle",
        motion_ok,
        {
            "pixel_deltas": [round(x, 5) for x in motion_deltas],
            "lap_deltas": [round(x, 5) for x in lap_deltas],
            "lap_p99s": [round(x, 4) for x in lap_p99s],
            "lap_ratio": round(lap_ratio, 3),
            "isolated_shimmer_fracs": [round(x, 6) for x in shimmer_fracs],
            "max_isolated_shimmer": round(max_shimmer, 6),
        },
    )

    s0, s1, s2 = luma_cache["shock0"], luma_cache["shock1"], luma_cache["shock2"]
    d01 = float(np.mean(np.abs(s1 - s0)))
    d12 = float(np.mean(np.abs(s2 - s1)))
    d02 = float(np.mean(np.abs(s2 - s0)))
    shock_clips = [luma_stats[f"shock{i}"]["clip"] for i in range(3)]
    shock_means = [luma_stats[f"shock{i}"]["mean"] for i in range(3)]
    shock_ok = (d01 > 0.006) and (d12 > 0.006) and (d02 > 0.010) and max(shock_clips) <= 0.03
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

    # 6. Exact linear-sRGB -> OKLCH compliance across primary states and 8-step /vj/hue sweep
    oklch_report = {}
    oklch_ok = True
    for s in PRIMARY + HUE_SWEEP:
        st = oklch_stats(rgb_cache[s])
        oklch_report[s] = st
        if st["cobalt_230_290_all"] > 0.01 or st["cobalt_230_290_chrom"] > 0.01:
            oklch_ok = False
    check("oklch_forbidden_cobalt_le_001", oklch_ok, oklch_report)

    # 7. Real two-slot mix via tools/mix.py against Gravity Lattice concept & production frames
    mix_report = {}
    mix_ok = True
    for label, state_name, lattice_path in LATTICE_PAIRS:
        out_mix = SHOTS / f"mix_{label}.png"
        proc = subprocess.run(
            [sys.executable, str(MIX_SCRIPT), str(SHOTS / f"{state_name}.png"), str(lattice_path), str(out_mix)],
            cwd=str(REPO),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            mix_report[label] = {"error": proc.stderr.strip()}
            mix_ok = False
            continue
        m = json.loads(proc.stdout.strip().splitlines()[-1])

        # Also check 240x135 grayscale silhouette contrast of 50/50 crossfade
        pr = rgb_cache[state_name]
        lat_rgb = np.asarray(
            Image.open(lattice_path).convert("RGB").resize((pr.shape[1], pr.shape[0]), Image.LANCZOS),
            dtype=np.float32,
        ) / 255.0
        thumb_xf = resize_luma(0.5 * pr + 0.5 * lat_rgb, (240, 135))
        xf_contrast = round(float(np.percentile(thumb_xf, 95) - np.percentile(thumb_xf, 10)), 4)
        m["xfade_240_contrast"] = xf_contrast

        mix_report[label] = m
        ho = m.get("hue_overlap")
        if ho is not None and ho > 0.10:
            mix_ok = False
        if m.get("add_clip", 1.0) > 0.05:
            mix_ok = False
        if m.get("fade_clip", 1.0) > 0.03:
            mix_ok = False
        if xf_contrast < 0.20:
            mix_ok = False

    check("two_slot_gravity_lattice_mix", mix_ok, mix_report)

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
