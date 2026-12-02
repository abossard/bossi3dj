"""Quantitative verification gate suite for the Swarm production scene (three/kit v0.5).

Run from repo root (auto-re-execs into .venv/bin/python if needed):
    python3 three/scenes/swarm/tests/check.py [--partial]
"""
import json
import os
import subprocess
import sys
from collections import deque
from pathlib import Path

try:
    import numpy as np
    from PIL import Image
except ImportError:
    _venv_py = Path(__file__).resolve().parents[4] / ".venv/bin/python"
    if _venv_py.exists() and Path(sys.executable).resolve() != _venv_py.resolve():
        os.execv(str(_venv_py), [str(_venv_py), *sys.argv])
    raise

HERE = Path(__file__).resolve().parent
SWARM = HERE.parent
REPO = SWARM.parents[2]
OUT = HERE / "out"
SHOTS = OUT / "shots"
LAYERS = OUT / "layers"
MIX_SCRIPT = SWARM / "tools/mix.py"
CAPTURE_REPORT = OUT / "capture_report.json"

LATTICE_PAIRS = [
    ("calm_vs_prod_idle_cam1", "calm", REPO / "three/scenes/gravity_lattice/out/beauty/idle_cam1.png"),
    ("drop_vs_prod_drop_cam1", "drop", REPO / "three/scenes/gravity_lattice/out/beauty/drop_cam1.png"),
]

PRIMARY = ["calm", "build", "drop", "stress"]
SYN_STATES = ["syn_breakdown", "syn_build", "syn_drop"]
CORNERS = ["corner_orbit0_drop", "corner_orbit1_calm", "corner_sun0_drop", "corner_sun1_drop"]
HUE_SWEEP = [f"hue{i}" for i in range(8)]
SUN_SWEEP = [f"sun{i}" for i in range(5)]
MOTION = [f"motion{i}" for i in range(6)]

LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def load_rgb(path: Path) -> np.ndarray:
    img = Image.open(path).convert("RGB")
    return np.asarray(img, dtype=np.float32) / 255.0


def load_u8(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)


def to_luma(rgb: np.ndarray) -> np.ndarray:
    return rgb @ LUMA_W


def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, np.power(np.clip((c + 0.055) / 1.055, 0.0, 1.0), 2.4))


def rgb_to_oklch(rgb_srgb: np.ndarray):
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
    chrom_count = int(chrom.sum())
    cobalt_all = float(in_cobalt.mean())
    cobalt_chrom = float(in_cobalt.sum() / chrom_count) if chrom_count > 0 else 0.0
    if chrom_count > 0:
        rad = np.radians(H[chrom])
        mean_h = float((np.degrees(np.arctan2(np.sin(rad).mean(), np.cos(rad).mean())) + 360.0) % 360.0)
    else:
        mean_h = None
    return {
        "chrom_frac": round(float(chrom.mean()), 4),
        "cobalt_230_290_all": round(cobalt_all, 6),
        "cobalt_230_290_chrom": round(cobalt_chrom, 6),
        "mean_hue_deg": None if mean_h is None else round(mean_h, 1),
    }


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
    h, w = luma.shape
    mean5 = box_blur_2d(luma, 5)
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

    resolved = 0
    speckle_rejected = 0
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
        if max(max_x - min_x + 1, max_y - min_y + 1) >= 2 and area >= 3:
            resolved += 1
        else:
            speckle_rejected += 1

    return {
        "resolved_particles": resolved,
        "raw_peaks": int(len(ys)),
        "speckle_rejected": speckle_rejected,
    }


def isolated_shimmer_fraction(a: np.ndarray, b: np.ndarray) -> float:
    diff = np.abs(b - a)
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
    shimmer = (c > 0.06) & (c > nb_mean * 2.5 + 0.025)
    return float(shimmer.mean())


def crop_orange_streak_stats(rgb: np.ndarray) -> dict:
    """Measure bright orange streak energy inside calm right-limb crop x=1180..1320, y=360..680.
    Separates the dark right-limb planet disc above the foreground ring crossing (r_planet < 318, y < 570)
    from the full crop so foreground ring particles passing below y=570 are reported independently.
    """
    crop = rgb[360:680, 1180:1320]
    lm = to_luma(crop)
    yy, xx = np.mgrid[360:680, 1180:1320]
    r_planet = np.hypot(xx - 947.0, yy - 470.0)
    upper_disc = (r_planet < 318.0) & (yy < 570)
    warm_disc = upper_disc & (crop[..., 0] > 0.12) & (crop[..., 0] > crop[..., 2] * 2.0) & (lm > 0.05)
    warm_full = (crop[..., 0] > 0.12) & (crop[..., 0] > crop[..., 2] * 2.0) & (lm > 0.05)
    return {
        "full_crop_mean_luma": round(float(lm.mean()), 5),
        "full_crop_max_luma": round(float(lm.max()), 4),
        "full_crop_warm_px": int(warm_full.sum()),
        "disc_limb_mean_luma": round(float(lm[upper_disc].mean()), 5),
        "disc_limb_max_luma": round(float(lm[upper_disc].max()), 4),
        "disc_limb_warm_px": int(warm_disc.sum()),
    }


def img_diff_metrics(a: np.ndarray, b: np.ndarray) -> dict:
    diff = np.abs(b - a)
    mad = float(diff.mean())
    changed = float((diff.max(axis=2) > (3.0 / 255.0)).mean())
    # 8x8 tile max delta to catch localized responses (like rim/beat/hit) cleanly
    h, w, _ = diff.shape
    th, tw = max(1, h // 8), max(1, w // 8)
    tile_max = 0.0
    for r in range(8):
        for c in range(8):
            m = float(diff[r * th : (r + 1) * th, c * tw : (c + 1) * tw].mean())
            if m > tile_max:
                tile_max = m
    return {"mad": round(mad, 6), "changed_frac": round(changed, 5), "max_tile_mad": round(tile_max, 6)}


def macro_image_signature(rgb: np.ndarray) -> dict:
    """Rotation-invariant macro visual signature for orbiting particle systems:
    captures mean luma, bright fill footprint, radial spread, and warm chromatic ratio (G/R).
    """
    lm = to_luma(rgb)
    mean_l = float(lm.mean())
    fill = float((lm > 0.05).mean())
    ys, xs = np.nonzero(lm > 0.05)
    h, w = lm.shape
    if len(xs) > 0:
        r = np.hypot(xs - w * 0.5, ys - h * 0.45)
        r_std = float(np.std(r))
    else:
        r_std = 0.0
    bright = lm > 0.08
    if bright.any():
        r_m = float(rgb[..., 0][bright].mean())
        g_m = float(rgb[..., 1][bright].mean())
        gr = g_m / max(1e-5, r_m)
    else:
        gr = 0.0
    return {
        "mean_luma": round(mean_l, 5),
        "fill_gt005": round(fill, 5),
        "radial_std": round(r_std, 2),
        "gr_ratio": round(gr, 4),
    }


def main() -> int:
    partial = "--partial" in sys.argv
    if not CAPTURE_REPORT.exists():
        print(f"Missing {CAPTURE_REPORT}; run capture.mjs first.", file=sys.stderr)
        return 2

    cap = json.loads(CAPTURE_REPORT.read_text())
    report = {}
    failures = []

    def check(name: str, cond: bool, detail):
        report[name] = {"pass": bool(cond), "detail": detail}
        if not cond:
            failures.append(f"{name}: {detail}")

    # 1. WebGPU driver spy & zero hot-path allocations
    if "driverSpy" in cap:
        ds = cap["driverSpy"]
        fx = ds["fixedTransition"]
        alloc = fx["allocAfterInit"]
        alloc_keys = [
            "createTexture",
            "createBuffer",
            "createComputePipeline",
            "createComputePipelineAsync",
            "createRenderPipeline",
            "createRenderPipelineAsync",
            "createShaderModule",
        ]
        zero_fixed = all(alloc.get(k, 1) == 0 for k in alloc_keys)
        dyn_alloc = ds["dynamicScaleDrop"]["allocAfterInit"]
        zero_dyn = all(dyn_alloc.get(k, 1) == 0 for k in alloc_keys)
        no_errs = (
            fx["backend"] == "webgpu"
            and len(fx["gpuErrors"]) == 0
            and fx["deviceLost"] == 0
            and len(ds["dynamicScaleDrop"]["gpuErrors"]) == 0
            and ds["dynamicScaleDrop"]["deviceLost"] == 0
            and len(ds["consoleErrors"]) == 0
        )
        # Verify uWorldPerPxAt1 scales inversely with post.scale across 1.0, 0.875, 0.75
        es = ds["explicitScales"]
        w1 = es["1"]["worldPerPxAt1"]
        w875 = es["0.875"]["worldPerPxAt1"]
        w75 = es["0.75"]["worldPerPxAt1"]
        scale_math_ok = (
            abs((w875 / w1) - (1080.0 / 946.0)) < 0.005
            and abs((w75 / w1) - (1080.0 / 810.0)) < 0.005
        )
        check(
            "webgpu_driver_spy_zero_alloc",
            zero_fixed and zero_dyn and no_errs and scale_math_ok,
            {
                "backend": fx["backend"],
                "fixedAlloc": {k: alloc.get(k) for k in alloc_keys},
                "dynScaleAlloc": {k: dyn_alloc.get(k) for k in alloc_keys},
                "scaleWorldPerPx": {"1.0": w1, "0.875": w875, "0.75": w75},
                "errors": fx["gpuErrors"] + ds["consoleErrors"],
            },
        )
    elif not partial:
        check("webgpu_driver_spy_zero_alloc", False, "missing driverSpy in capture_report.json")

    # 2. Layer isolation diagnostic proof of calm right-limb vertical orange streaks
    if "layers" in cap and LAYERS.exists():
        legacy_stats = {}
        prod_stats = {}
        for layer in ["core", "atm", "ring", "debris", "dust", "cities", "stars"]:
            lp = LAYERS / f"legacy_{layer}.png"
            pp = LAYERS / f"prod_{layer}.png"
            if lp.exists():
                legacy_stats[layer] = crop_orange_streak_stats(load_rgb(lp))
            if pp.exists():
                prod_stats[layer] = crop_orange_streak_stats(load_rgb(pp))
        legacy_cities_px = legacy_stats.get("cities", {}).get("disc_limb_warm_px", 0)
        prod_cities_px = prod_stats.get("cities", {}).get("disc_limb_warm_px", 0)
        prod_other_px = sum(
            prod_stats.get(k, {}).get("disc_limb_warm_px", 0)
            for k in ["core", "atm", "ring", "debris", "dust", "stars"]
        )
        check(
            "calm_right_limb_streak_root_cause_eliminated",
            legacy_cities_px > 40 and prod_cities_px == 0 and prod_other_px < 10,
            {"legacy_layers": legacy_stats, "production_layers": prod_stats},
        )

    # 3. Beauty captures, determinism, luma, black floor, borders, calm right-limb crop, structural SSIM, particles
    if "shots" in cap:
        shots_meta = cap["shots"]
        det = shots_meta.get("determinism") or {}
        check("determinism_drop_bit_exact", bool(det.get("exactMatch")), det)

        # Runtime cleanliness on all captured shots
        shot_errs = []
        for k, v in shots_meta.items():
            if k == "determinism" or not isinstance(v, dict):
                continue
            if v.get("backend") != "webgpu" or v.get("gpuErrors") or v.get("consoleErrors") or v.get("deviceLost"):
                shot_errs.append({k: {"backend": v.get("backend"), "gpuErrors": v.get("gpuErrors"), "consoleErrors": v.get("consoleErrors")}})
        check("shots_runtime_clean", len(shot_errs) == 0, shot_errs or {"checked_shots": len(shots_meta) - 1})

        rgb_cache = {}
        u8_cache = {}
        luma_cache = {}
        luma_stats = {}
        eval_names = [s for s in PRIMARY + SYN_STATES + CORNERS + ["idle", "calm_lock", "build_lock", "drop_lock"] if (SHOTS / f"{s}.png").exists()]
        for s in eval_names:
            p = SHOTS / f"{s}.png"
            u8 = load_u8(p)
            rgb = u8.astype(np.float32) / 255.0
            lm = to_luma(rgb)
            u8_cache[s] = u8
            rgb_cache[s] = rgb
            luma_cache[s] = lm
            h_i, w_i = lm.shape
            pure_black = float((u8.max(axis=2) == 0).mean())
            p90 = float(np.percentile(lm, 90))
            p999 = float(np.percentile(lm, 99.9))
            luma_stats[s] = {
                "mean": round(float(lm.mean()), 4),
                "p90": round(p90, 4),
                "p99_9": round(p999, 4),
                "focal_ratio": round(p999 / max(p90, 0.05), 2),
                "pure_black_eq0": round(pure_black, 4),
                "black_lt002": round(float((lm < 0.02).mean()), 4),
                "fill_gt005": round(float((lm > 0.05).mean()), 4),
                "lower_gt005": round(float((lm[h_i // 2 :, :] > 0.05).mean()), 4),
                "clip": round(float((lm > 0.98).mean()), 5),
            }

        m_calm = luma_stats["calm"]["mean"]
        m_build = luma_stats["build"]["mean"]
        m_drop = luma_stats["drop"]["mean"]
        check(
            "luma_rising_and_black_floor_and_clip",
            (m_calm < m_build < m_drop)
            and all(luma_stats[s]["clip"] <= 0.03 for s in eval_names)
            and luma_stats["calm"]["black_lt002"] >= 0.25
            and luma_stats["build"]["black_lt002"] >= 0.25
            and all(luma_stats[s]["pure_black_eq0"] >= 0.15 for s in PRIMARY + ["idle"]),
            luma_stats,
        )

        # Fill <= 0.35 and four 5% borders <= 0.06 on primary states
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
        fill_ok = all(luma_stats[s]["fill_gt005"] <= 0.35 for s in PRIMARY)
        check(
            "frame_fill_and_borders",
            fill_ok and border_ok,
            {"fill_gt005": {s: luma_stats[s]["fill_gt005"] for s in PRIMARY}, "borders": border_stats},
        )

        # Calm right-limb crop x=1180..1320, y=360..680 streak-free in full composite calm.png
        calm_crop = crop_orange_streak_stats(rgb_cache["calm"])
        check("calm_crop_streak_free", calm_crop["disc_limb_warm_px"] <= 5, calm_crop)

        # Structural change (mean-matched 1 - SSIM >= 0.30 calm vs build, >= 0.45 calm vs drop)
        def ssim_triplet(names):
            eq = {}
            for s in names:
                th = resize_luma(rgb_cache[s], (480, 270))
                eq[s] = np.clip(th * (0.15 / max(1e-5, float(th.mean()))), 0.0, 1.0)
            cb = 1.0 - ssim_2d(eq[names[0]], eq[names[1]])
            cd = 1.0 - ssim_2d(eq[names[0]], eq[names[2]])
            bd = 1.0 - ssim_2d(eq[names[1]], eq[names[2]])
            return {
                "calm_vs_build": round(cb, 4),
                "calm_vs_drop": round(cd, 4),
                "build_vs_drop": round(bd, 4),
            }

        norm_ssim = ssim_triplet(("calm", "build", "drop"))
        lock_ssim = ssim_triplet(("calm_lock", "build_lock", "drop_lock"))
        syn_ssim = ssim_triplet(("syn_breakdown", "syn_build", "syn_drop"))
        check(
            "structural_change_ssim",
            norm_ssim["calm_vs_build"] >= 0.30
            and norm_ssim["calm_vs_drop"] >= 0.45
            and lock_ssim["calm_vs_build"] >= 0.30
            and lock_ssim["calm_vs_drop"] >= 0.45
            and syn_ssim["calm_vs_build"] >= 0.20
            and syn_ssim["calm_vs_drop"] >= 0.30,
            {"normal": norm_ssim, "locked": lock_ssim, "synthetic_sim_bd_build_drop": syn_ssim},
        )

        # Resolved discrete particles (>= 1500 blobs >= 2 px in build and drop)
        h_img, w_img = luma_cache["calm"].shape
        planet_cx, planet_cy = 947, 470
        yy, xx = np.ogrid[:h_img, :w_img]
        roi_mask = (((xx - planet_cx) / 860.0) ** 2 + ((yy - planet_cy) / 430.0) ** 2) <= 1.0
        part_counts = {s: count_resolved_particles(luma_cache[s], roi_mask) for s in PRIMARY}
        check(
            "resolved_discrete_particles",
            part_counts["build"]["resolved_particles"] >= 1500 and part_counts["drop"]["resolved_particles"] >= 1500,
            part_counts,
        )

        # Warm palette invariant: OKLCH 230..290 deg <= 1% across all states, 8-step hue, 5-step sun_angle
        oklch_names = eval_names + [s for s in HUE_SWEEP + SUN_SWEEP if (SHOTS / f"{s}.png").exists()]
        oklch_report = {}
        oklch_ok = True
        for s in oklch_names:
            rgb = rgb_cache.get(s)
            if rgb is None:
                rgb = load_rgb(SHOTS / f"{s}.png")
            st = oklch_stats(rgb)
            oklch_report[s] = st
            if st["cobalt_230_290_all"] > 0.01 or st["cobalt_230_290_chrom"] > 0.01:
                oklch_ok = False
        check("oklch_warm_invariant_le_1pct", oklch_ok, oklch_report)

        # Two-slot mix via tools/mix.py against Gravity Lattice production frames
        mix_report = {}
        mix_ok = True
        for label, state_name, lattice_path in LATTICE_PAIRS:
            out_mix = OUT / f"mix_{label}.png"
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
            mix_report[label] = m
            if (m.get("hue_overlap") or 0) > 0.10 or m.get("add_clip", 1.0) > 0.05 or m.get("fade_clip", 1.0) > 0.03:
                mix_ok = False
        check("two_slot_mix_gravity_lattice", mix_ok, mix_report)

        # Temporal stability across 6 consecutive 1/60 s frames (motion0..motion5)
        if all((SHOTS / f"motion{k}.png").exists() for k in range(6)):
            m_lumas = [to_luma(load_rgb(SHOTS / f"motion{k}.png")) for k in range(6)]
            px_deltas, lap_deltas, shimmers = [], [], []
            for i in range(5):
                a, b = m_lumas[i], m_lumas[i + 1]
                px_deltas.append(float(np.mean(np.abs(b - a))))
                lap_deltas.append(float(np.mean(np.abs(laplacian(b) - laplacian(a)))))
                shimmers.append(isolated_shimmer_fraction(a, b))
            lap_ratio = float(np.max(lap_deltas)) / max(1e-6, float(np.min(lap_deltas)))
            max_shimmer = float(np.max(shimmers))
            check(
                "temporal_stability_anti_twinkle",
                lap_ratio < 1.65 and max_shimmer < 0.001 and float(np.mean(px_deltas)) > 0.0001,
                {
                    "pixel_deltas": [round(x, 5) for x in px_deltas],
                    "lap_deltas": [round(x, 5) for x in lap_deltas],
                    "lap_ratio": round(lap_ratio, 3),
                    "max_isolated_shimmer": round(max_shimmer, 6),
                },
            )
        elif not partial:
            check("temporal_stability_anti_twinkle", False, "missing motion0..motion5")

    # 4. 16-row OSC conformance sweep
    if "conformance" in cap:
        conf = cap["conformance"]
        idle_floor = {"mad": 0.0, "changed_frac": 0.0, "max_tile_mad": 0.0, "luma_drift": 0.0, "fill_drift": 0.0}
        for a_p, b_p in conf["idleFloorFiles"]:
            ia, ib = load_rgb(Path(a_p)), load_rgb(Path(b_p))
            d = img_diff_metrics(ia, ib)
            sa, sb = macro_image_signature(ia), macro_image_signature(ib)
            idle_floor["mad"] = max(idle_floor["mad"], d["mad"])
            idle_floor["changed_frac"] = max(idle_floor["changed_frac"], d["changed_frac"])
            idle_floor["max_tile_mad"] = max(idle_floor["max_tile_mad"], d["max_tile_mad"])
            idle_floor["luma_drift"] = max(idle_floor["luma_drift"], abs(sb["mean_luma"] - sa["mean_luma"]))
            idle_floor["fill_drift"] = max(idle_floor["fill_drift"], abs(sb["fill_gt005"] - sa["fill_gt005"]))

        row_results = {}
        conf_failures = []
        for row in conf["rows"]:
            name = row["name"]
            if row.get("kit_only"):
                row_results[name] = {"verdict": "kit_only"}
                continue

            if row["kind"] == "trigger":
                im_b = load_rgb(Path(row["before"]))
                im_p1 = load_rgb(Path(row.get("peak1") or row["peak"]))
                im_p2 = load_rgb(Path(row.get("peak2") or row.get("peak1") or row["peak"]))
                im_a = load_rgb(Path(row["after"]))
                dp1 = img_diff_metrics(im_b, im_p1)
                dp2 = img_diff_metrics(im_b, im_p2)
                dp = dp1 if dp1["mad"] >= dp2["mad"] else dp2
                sb = macro_image_signature(im_b)
                sp1 = macro_image_signature(im_p1)
                sp2 = macro_image_signature(im_p2)
                sa = macro_image_signature(im_a)
                peak_luma_jump = max(abs(sp1["mean_luma"] - sb["mean_luma"]), abs(sp2["mean_luma"] - sb["mean_luma"]))
                peak_fill_jump = max(abs(sp1["fill_gt005"] - sb["fill_gt005"]), abs(sp2["fill_gt005"] - sb["fill_gt005"]))
                after_luma_err = abs(sa["mean_luma"] - sb["mean_luma"])
                after_fill_err = abs(sa["fill_gt005"] - sb["fill_gt005"])
                clears = (
                    dp["mad"] > idle_floor["mad"] * 1.15
                    or dp["max_tile_mad"] > idle_floor["max_tile_mad"] * 1.25
                    or peak_luma_jump > max(idle_floor["luma_drift"] * 3.0, 0.0008)
                    or peak_fill_jump > max(idle_floor["fill_drift"] * 3.0, 0.002)
                )
                # Rotation-invariant physical decay back toward idle baseline
                decays = (
                    (peak_luma_jump > 1e-4 and after_luma_err < peak_luma_jump * 0.45)
                    or (peak_fill_jump > 5e-4 and after_fill_err < peak_fill_jump * 0.45)
                )
                ok = clears and decays
                row_results[name] = {
                    "kind": "trigger",
                    "peak_diff": dp,
                    "before_sig": sb,
                    "peak_luma_jump": round(peak_luma_jump, 5),
                    "after_luma_err": round(after_luma_err, 5),
                    "peak_fill_jump": round(peak_fill_jump, 5),
                    "after_fill_err": round(after_fill_err, 5),
                    "pass": ok,
                }
                if not ok:
                    conf_failures.append(f"{name}: clears={clears} decays={decays} detail={row_results[name]}")
                continue

            if row["kind"] == "int":
                imgs = [load_rgb(Path(st["file"])) for st in row["steps"]]
                step_diffs = [img_diff_metrics(imgs[0], imgs[i]) for i in range(1, len(imgs))]
                adj_diffs = [img_diff_metrics(imgs[i - 1], imgs[i]) for i in range(1, len(imgs))]
                min_adj = min(d["mad"] for d in adj_diffs)
                ok = min_adj > max(idle_floor["mad"] * 2.0, 0.005)
                row_results[name] = {"kind": "int", "min_adj_mad": round(min_adj, 5), "step_diffs": step_diffs, "pass": ok}
                if not ok:
                    conf_failures.append(f"{name}: min_adj_mad={min_adj}")
                continue

            # Continuous float row across 0, 0.25, 0.5, 0.75, 1.0
            imgs = [load_rgb(Path(st["file"])) for st in row["steps"]]
            sigs = [macro_image_signature(im) for im in imgs]
            from_zero = [img_diff_metrics(imgs[0], imgs[i]) for i in range(1, len(imgs))]
            adj = [img_diff_metrics(imgs[i - 1], imgs[i]) for i in range(1, len(imgs))]
            max_from_zero = max(d["mad"] for d in from_zero)
            max_tile_zero = max(d["max_tile_mad"] for d in from_zero)
            min_adj_mad = min(d["mad"] for d in adj)
            min_adj_tile = min(d["max_tile_mad"] for d in adj)
            lumas = [s["mean_luma"] for s in sigs]
            fills = [s["fill_gt005"] for s in sigs]
            grs = [s["gr_ratio"] for s in sigs]
            luma_span = max(lumas) - min(lumas)
            fill_span = max(fills) - min(fills)
            gr_span = max(grs) - min(grs)

            clears = (
                max_from_zero > max(idle_floor["mad"] * 1.25, 0.001)
                or max_tile_zero > max(idle_floor["max_tile_mad"] * 1.35, 0.003)
                or luma_span > max(idle_floor["luma_drift"] * 4.0, 0.0015)
                or gr_span > 0.05
            )
            no_dead_step = min_adj_mad > 0.001 or min_adj_tile > 0.005

            def is_monotone(vals):
                inc = all(vals[i] >= vals[i - 1] - 5e-4 for i in range(1, len(vals))) and (vals[-1] - vals[0] > 0.0008)
                dec = all(vals[i] <= vals[i - 1] + 5e-4 for i in range(1, len(vals))) and (vals[0] - vals[-1] > 0.0008)
                return inc or dec

            if name == "hue":
                # Hue wraps on circle (0 == 1): verify warm G/R chromaticity shifts strongly across anchors
                mono = gr_span > 0.08 and all(d["mad"] > 0.005 for d in adj)
            else:
                mads_z = [d["mad"] for d in from_zero]
                tiles_z = [d["max_tile_mad"] for d in from_zero]
                mono_mad = all(mads_z[i] >= mads_z[i - 1] * 0.92 for i in range(1, len(mads_z))) and mads_z[-1] > mads_z[0]
                mono_tile = all(tiles_z[i] >= tiles_z[i - 1] * 0.92 for i in range(1, len(tiles_z))) and tiles_z[-1] > tiles_z[0]
                mono = mono_mad or mono_tile or is_monotone(lumas) or is_monotone(fills)

            edge_ok = True
            edge_detail = None
            if "edgePulse" in row:
                ep = row["edgePulse"]
                ep_b, ep_p, ep_a = load_rgb(Path(ep["before"])), load_rgb(Path(ep["peak"])), load_rgb(Path(ep["after"]))
                dp = img_diff_metrics(ep_b, ep_p)
                sb, sp, sa = macro_image_signature(ep_b), macro_image_signature(ep_p), macro_image_signature(ep_a)
                lj = abs(sp["mean_luma"] - sb["mean_luma"])
                le = abs(sa["mean_luma"] - sb["mean_luma"])
                fj = abs(sp["fill_gt005"] - sb["fill_gt005"])
                fe = abs(sa["fill_gt005"] - sb["fill_gt005"])
                edge_clears = dp["mad"] > idle_floor["mad"] * 1.15 or lj > max(idle_floor["luma_drift"] * 3.0, 0.0008) or fj > 0.002
                edge_decays = (lj > 1e-4 and le < lj * 0.45) or (fj > 5e-4 and fe < fj * 0.45)
                edge_ok = edge_clears and edge_decays
                edge_detail = {"peak_diff": dp, "luma_jump": round(lj, 5), "after_luma_err": round(le, 5), "fill_jump": round(fj, 5), "after_fill_err": round(fe, 5), "pass": edge_ok}

            ok = clears and no_dead_step and mono and edge_ok
            row_results[name] = {
                "kind": "float",
                "lumas": lumas,
                "fills": fills,
                "gr_ratios": grs,
                "from_zero_mad": [d["mad"] for d in from_zero],
                "adj_mad": [d["mad"] for d in adj],
                "edge": edge_detail,
                "pass": ok,
            }
            if not ok:
                conf_failures.append(f"{name}: clears={clears} no_dead={no_dead_step} mono={mono} edge={edge_ok} res={row_results[name]}")

        check("osc_conformance_16_rows", len(conf_failures) == 0, {"idle_floor": idle_floor, "rows": row_results, "failures": conf_failures})
    elif not partial:
        check("osc_conformance_16_rows", False, "missing conformance in capture_report.json")

    out_path = OUT / "check_report.json"
    out_path.write_text(json.dumps(report, indent=2))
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
