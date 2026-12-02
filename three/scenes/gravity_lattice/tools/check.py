"""Forensic quantitative checks and 480 px contact sheets for Gravity Lattice production build 2.

Enforces all Part 1 gates (361060a0) plus non-gameable Build 2 pixel-space gates:
  1. Freshness & anti-black/stale check (PNG timestamps newer than final source edit)
  2. Luminance-normalized structural delta (normL2, Sobel edge cosine, 1-SSIM) across all 10 state pairs/cam
  3. 12-frame 4 s post-drop strip motion (flux, vertical centroid trajectory, rolling energy, no plateau f4..11)
  4. Debris shading & hue coherence (OKLCH 264 bounce + stone/steel, no periwinkle outlier cluster)
  5. Cam 3 abyss geometry & shot range (L/R edge tower occupancy, black chasm floor, depth falloff, 1-SSIM vs Cam 0)
  6. Active living datum seam check (cobalt signature present & splits/dims between idle and breakdown)
  7. Composite mix survival over aurora, swarm, and horizon (additive + 50/50 crossfade Weber contrast,
     Sobel edge correlation against isolated tower mask, and additive chasm black-floor lift)

Usage:
    .venv/bin/python three/scenes/gravity_lattice/tools/check.py
    python3 three/scenes/gravity_lattice/tools/check.py
"""
import glob
import json
import math
import os
import subprocess
import sys
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError:
    _venv_py = Path(__file__).resolve().parents[4] / ".venv/bin/python"
    if _venv_py.exists() and Path(sys.executable).resolve() != _venv_py.resolve():
        os.execv(str(_venv_py), [str(_venv_py), *sys.argv])
    raise

SCENE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SCENE_DIR.parents[2]
OUT_DIR = SCENE_DIR / "out"
BEAUTY_DIR = OUT_DIR / "beauty"
VALUE_DIR = OUT_DIR / "value"
STRIP_DIR = OUT_DIR / "strip"
CAM3_TEMPORAL_DIR = OUT_DIR / "cam3_temporal"
POLISH_BASELINE_DIR = SCENE_DIR / "runs/polish-cam3/baseline/beauty"

STATES = ["idle", "build", "drop", "drop4", "breakdown"]
CAMS = [0, 1, 2, 3]
LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

# Recorded Part 1 (commit 361060a0) baseline metrics for side-by-side comparison.
PART1_BASELINE = {
    "commit": "361060a0",
    "sceneMedianMs": 2.619,
    "sceneP95Ms": 6.278,
    "firstDropSceneMs": 3.518,
    "firstCutSceneMs": 3.318,
    "cam0_idle_p99": 0.3087,
    "cam0_drop_p99": 0.3717,
    "cam3_idle_p99": 0.2154,
    "cam3_idle_dark": 0.9410,
    "cam3_drop_p99": 0.4247,
    "strip_maxShimmer": 0.000082,
    "maxAddClip": 0.01321,
}


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rgb_to_oklch(rgb):
    lin = srgb_to_linear(rgb)
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
    l_ = np.cbrt(np.maximum(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 0.0))
    m_ = np.cbrt(np.maximum(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 0.0))
    s_ = np.cbrt(np.maximum(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b, 0.0))
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b_ = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    C = np.sqrt(a * a + b_ * b_)
    h = (np.degrees(np.arctan2(b_, a)) + 360.0) % 360.0
    return L, C, h


def load_rgb(path):
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    return im, arr


def luma(rgb):
    return rgb @ LUMA_W


def downsample_y(y_img, size=(480, 270)):
    return (
        np.asarray(
            Image.fromarray((y_img * 255.0).clip(0, 255).astype(np.uint8)).resize(size, Image.LANCZOS),
            dtype=np.float32,
        )
        / 255.0
    )


def box_mean(arr, k=7):
    """Fast integral-image box filter for windowed SSIM (zero scipy dependency)."""
    pad = k // 2
    p = np.pad(arr.astype(np.float64), ((pad, pad), (pad, pad)), mode="reflect")
    cs = np.pad(p, ((1, 0), (1, 0)), mode="constant").cumsum(axis=0).cumsum(axis=1)
    h, w = arr.shape
    return ((cs[k : k + h, k : k + w] - cs[:h, k : k + w] - cs[k : k + h, :w] + cs[:h, :w]) / (k * k)).astype(
        np.float32
    )


def ssim_score(a, b, data_range=1.0, k=7):
    """Windowed structural similarity index (SSIM) on 2D float images."""
    c1 = (0.01 * data_range) ** 2
    c2 = (0.03 * data_range) ** 2
    mu_a = box_mean(a, k)
    mu_b = box_mean(b, k)
    mu_a2 = mu_a * mu_a
    mu_b2 = mu_b * mu_b
    mu_ab = mu_a * mu_b
    sig_a2 = np.maximum(0.0, box_mean(a * a, k) - mu_a2)
    sig_b2 = np.maximum(0.0, box_mean(b * b, k) - mu_b2)
    sig_ab = box_mean(a * b, k) - mu_ab
    num = (2.0 * mu_ab + c1) * (2.0 * sig_ab + c2)
    den = (mu_a2 + mu_b2 + c1) * (sig_a2 + sig_b2 + c2)
    return float(np.mean(num / np.maximum(den, 1e-8)))


def sobel_mag(img2d):
    gx = (
        -img2d[:-2, :-2] + img2d[:-2, 2:]
        - 2.0 * img2d[1:-1, :-2] + 2.0 * img2d[1:-1, 2:]
        - img2d[2:, :-2] + img2d[2:, 2:]
    )
    gy = (
        -img2d[:-2, :-2] - 2.0 * img2d[:-2, 1:-1] - img2d[:-2, 2:]
        + img2d[2:, :-2] + 2.0 * img2d[2:, 1:-1] + img2d[2:, 2:]
    )
    return np.sqrt(gx * gx + gy * gy)


def sobel_edges_norm(y_img):
    """Downsampled 480x270 exposure-normalized luminance & Sobel edges."""
    small = downsample_y(y_img, (480, 270))
    scale = max(float(np.percentile(small, 95)), 0.05)
    norm = np.clip(small / scale, 0.0, 2.0)
    return norm, sobel_mag(norm)


def spatial_structural_delta(val_a, val_b):
    """Exposure-normalized L2, Sobel edge cosine distance, and 1-SSIM between two value-pass frames."""
    na, ea = sobel_edges_norm(val_a)
    nb, eb = sobel_edges_norm(val_b)
    norm_l2 = float(np.sqrt(np.mean((na - nb) ** 2)))
    edge_l1 = float(np.mean(np.abs(ea - eb)))
    denom = float(np.linalg.norm(ea) * np.linalg.norm(eb)) + 1e-8
    edge_cos_dist = 1.0 - float((ea * eb).sum() / denom)
    ssim_dist = 1.0 - ssim_score(np.clip(na * 0.5, 0.0, 1.0), np.clip(nb * 0.5, 0.0, 1.0), data_range=1.0)
    return {
        "normL2": round(norm_l2, 4),
        "edgeL1": round(edge_l1, 4),
        "edgeCosDist": round(edge_cos_dist, 4),
        "ssimDist": round(ssim_dist, 4),
    }


def oklch_audit(rgb, y_img):
    """Audit post-AgX OKLCH hue/chroma on chromatic (cobalt) and neutral (basalt/steel) pixels."""
    sub_rgb = rgb[::2, ::2]
    sub_y = y_img[::2, ::2]
    lit = sub_y >= 0.05
    if int(lit.sum()) < 50:
        return {
            "chromFrac": 0.0,
            "meanHueDeg": 0.0,
            "hueSpreadDeg": 0.0,
            "cyanFrac": 0.0,
            "greenFrac": 0.0,
            "magentaFrac": 0.0,
            "periwinkleFrac": 0.0,
            "neutralP50C": 0.0,
            "neutralP90C": 0.0,
            "p95C": 0.0,
        }
    _, C, h = rgb_to_oklch(sub_rgb[lit])
    p95_c = float(np.percentile(C, 95))

    chrom = C > 0.035
    neutral = ~chrom
    neutral_p50_c = float(np.percentile(C[neutral], 50)) if neutral.any() else 0.0
    neutral_p90_c = float(np.percentile(C[neutral], 90)) if neutral.any() else 0.0
    chrom_frac = float(chrom.mean())

    if int(chrom.sum()) < 20:
        return {
            "chromFrac": round(chrom_frac, 4),
            "meanHueDeg": 264.0,
            "hueSpreadDeg": 0.0,
            "cyanFrac": 0.0,
            "greenFrac": 0.0,
            "magentaFrac": 0.0,
            "periwinkleFrac": 0.0,
            "neutralP50C": round(neutral_p50_c, 4),
            "neutralP90C": round(neutral_p90_c, 4),
            "p95C": round(p95_c, 4),
        }

    hc = h[chrom]
    wc = C[chrom]
    rad = np.radians(hc)
    sin_m = float((wc * np.sin(rad)).sum() / wc.sum())
    cos_m = float((wc * np.cos(rad)).sum() / wc.sum())
    mean_h = (math.degrees(math.atan2(sin_m, cos_m)) + 360.0) % 360.0
    R = min(1.0, max(1e-6, math.hypot(sin_m, cos_m)))
    spread = math.degrees(math.sqrt(max(0.0, -2.0 * math.log(R))))

    cyan_frac = float(((hc >= 200.0) & (hc <= 230.0)).mean())
    green_frac = float(((hc >= 115.0) & (hc < 200.0)).mean())
    magenta_frac = float(((hc >= 300.0) & (hc <= 355.0)).mean())
    periwinkle_frac = float(((hc > 287.0) & (hc <= 335.0) & (wc > 0.08)).mean())

    return {
        "chromFrac": round(chrom_frac, 4),
        "meanHueDeg": round(mean_h, 1),
        "hueSpreadDeg": round(spread, 1),
        "cyanFrac": round(cyan_frac, 4),
        "greenFrac": round(green_frac, 4),
        "magentaFrac": round(magenta_frac, 4),
        "periwinkleFrac": round(periwinkle_frac, 4),
        "neutralP50C": round(neutral_p50_c, 4),
        "neutralP90C": round(neutral_p90_c, 4),
        "p95C": round(p95_c, 4),
    }


def load_planet_plates():
    """Load real Planet target plates across aurora, horizon, and swarm."""
    roots = [
        REPO_ROOT / "three/scenes/planet/concepts",
        REPO_ROOT / "three/scenes/swarm/concepts",
    ]
    base = next((r for r in roots if r.exists()), roots[0])
    wanted = [
        ("aurora_build", base / "aurora/shots/build.png"),
        ("aurora_drop",  base / "aurora/shots/drop.png"),
        ("horizon_drop", base / "horizon/shots/drop.png"),
        ("swarm_drop",   base / "swarm/shots/drop.png"),
    ]
    plates = []
    for tag, p in wanted:
        if p.exists():
            im, arr = load_rgb(p)
            if im.size != (1920, 1080):
                im = im.resize((1920, 1080), Image.LANCZOS)
                arr = np.asarray(im, dtype=np.float32) / 255.0
            clip = float((luma(arr) >= 0.99).mean())
            plates.append((tag, str(p.relative_to(REPO_ROOT)), arr, clip))
    return plates


def isolated_pixel_shimmer(y_prev, y_curr, y_next):
    """Detect 1-px temporal bevel flicker spikes in frame `y_curr`."""
    t_jump_prev = y_curr - y_prev
    t_jump_next = y_curr - y_next
    temp_spike = np.minimum(np.maximum(t_jump_prev, 0.0), np.maximum(t_jump_next, 0.0))

    p = np.pad(y_curr, 1, mode="edge")
    neighbors = np.stack([
        p[:-2, :-2], p[:-2, 1:-1], p[:-2, 2:],
        p[1:-1, :-2],               p[1:-1, 2:],
        p[2:, :-2],  p[2:, 1:-1],  p[2:, 2:],
    ], axis=0)
    nbr_max = np.percentile(neighbors, 75, axis=0)
    spatial_iso = y_curr - nbr_max

    shimmer_mask = (temp_spike > 0.16) & (spatial_iso > 0.16)
    return float(shimmer_mask.mean()), int(shimmer_mask.sum())


def audit_debris_coherence(drop_rgb, build_rgb, strip_rgbs):
    """Verify moving drop debris reads as lit stone/steel + OKLCH 264 bounce with zero periwinkle confetti."""
    samples = []
    y_drop = luma(drop_rgb)
    y_build = luma(build_rgb)
    diff_mask = (y_drop - y_build) > 0.055
    if int(diff_mask.sum()) > 50:
        samples.append(drop_rgb[diff_mask][::2])

    for i in range(1, len(strip_rgbs)):
        yi = luma(strip_rgbs[i])
        yp = luma(strip_rgbs[i - 1])
        appear = (yi - yp) > 0.055
        if int(appear.sum()) > 50:
            samples.append(strip_rgbs[i][appear][::4])

    if not samples:
        return {"samplePx": 0, "neutralFrac": 0.0, "periwinkleFrac": 1.0, "cobaltMeanHue": 0.0, "pass": False}

    px = np.concatenate(samples, axis=0)
    _, C, h = rgb_to_oklch(px)
    neutral_frac = float((C <= 0.055).mean())
    chrom = C > 0.055
    periwinkle_frac = float(((h > 287.0) & (h <= 335.0) & (C > 0.08)).mean())
    if int(chrom.sum()) > 20:
        hc = h[chrom]
        wc = C[chrom]
        rad = np.radians(hc)
        mh = (math.degrees(math.atan2(float((wc * np.sin(rad)).sum()), float((wc * np.cos(rad)).sum()))) + 360.0) % 360.0
    else:
        mh = 264.0
    ok = (len(px) >= 400) and (neutral_frac >= 0.45) and (periwinkle_frac <= 0.10) and (245.0 <= mh <= 285.0)
    return {
        "samplePx": int(len(px)),
        "neutralFrac": round(neutral_frac, 4),
        "periwinkleFrac": round(periwinkle_frac, 4),
        "cobaltMeanHue": round(mh, 1),
        "pass": ok,
    }


def audit_cam3_abyss(beauty_cache, value_cache):
    """Gate C4 & P4: Cam 3 L/R edge tower occupancy, black central chasm, depth falloff, 1-SSIM vs Cam 0."""
    res = {}
    all_ok = True
    for st in STATES:
        k3 = f"{st}_cam3"
        k0 = f"{st}_cam0"
        if k3 not in beauty_cache or k0 not in beauty_cache:
            all_ok = False
            continue
        y3 = luma(beauty_cache[k3])
        H, W = y3.shape
        left_occ = float((y3[:, : int(W * 0.20)] > 0.03).mean())
        right_occ = float((y3[:, int(W * 0.80) :] > 0.03).mean())
        chasm = y3[:, int(W * 0.43) : int(W * 0.57)]
        chasm_p50 = float(np.percentile(chasm, 50))
        chasm_blk = float((chasm < 0.02).mean())

        # Depth luminance falloff in top-down abyss perspective:
        # Upper/near-camera flanking towers (0..36% & 64..100%) vs deep converging lower chasm walls (40..47% & 53..60%),
        # excluding the central horizontal cobalt datum band (y in 42..58%) so we measure genuine rock depth falloff!
        non_datum_rows = np.r_[0 : int(H * 0.40), int(H * 0.60) : H]
        y3_rock = y3[non_datum_rows, :]
        outer_mean = float(0.5 * (y3_rock[:, : int(W * 0.36)].mean() + y3_rock[:, int(W * 0.64) :].mean()))
        deep_mean = float(0.5 * (y3_rock[:, int(W * 0.40) : int(W * 0.47)].mean() + y3_rock[:, int(W * 0.53) : int(W * 0.60)].mean()))
        depth_ratio = outer_mean / max(deep_mean, 1e-4)

        # Structural dissimilarity against Cam 0 (value pass normalized)
        n3, _ = sobel_edges_norm(value_cache[k3])
        n0, _ = sobel_edges_norm(value_cache[k0])
        cam0_ssim_dist = 1.0 - ssim_score(np.clip(n3 * 0.5, 0.0, 1.0), np.clip(n0 * 0.5, 0.0, 1.0), data_range=1.0)

        fails = []
        if left_occ < 0.12 or right_occ < 0.12:
            fails.append(f"LR_occ({left_occ:.2f}/{right_occ:.2f}<0.12)")
        if chasm_p50 > 0.008 or chasm_blk < 0.45:
            fails.append(f"chasm(p50={chasm_p50:.4f},blk={chasm_blk:.2f})")
        if outer_mean < 0.025 or depth_ratio < 1.25:
            fails.append(f"depthFalloff(out={outer_mean:.3f},deep={deep_mean:.3f},ratio={depth_ratio:.2f})")
        if cam0_ssim_dist < 0.22:
            fails.append(f"cam0Dup(1-SSIM={cam0_ssim_dist:.3f}<0.22)")
        ok = len(fails) == 0
        if not ok:
            all_ok = False
        res[k3] = {
            "leftOcc": round(left_occ, 4),
            "rightOcc": round(right_occ, 4),
            "chasmP50": round(chasm_p50, 5),
            "chasmBlackFrac": round(chasm_blk, 4),
            "outerMeanY": round(outer_mean, 4),
            "depthRatio": round(depth_ratio, 3),
            "dissimVsCam0": round(cam0_ssim_dist, 4),
            "pass": ok,
            "fails": fails,
        }
    return {"pass": all_ok, "frames": res}


def audit_cam3_glow_edges_frame(rgb):
    """Gate C6 (single frame): detect hard or jagged cobalt beam-glow boundaries in Cam 3.

    Uses cobalt excess CE = max(0, B - max(R, G)) alongside Rec. 709 luma Y (because blue carries
    only 7.22% of Rec. 709 luma), excludes genuine lit opaque slab silhouettes, and measures:
      1. 1-px and 3-px vertical/horizontal glow-tail boundary steps in CE and Y.
         Justified from sRGB 8-bit quantization (1/255 LSB, +-0.5/255 IGN dither, 12.92x dark slope):
         - Tail boundary: min side CE <= 8/255 (~0.0024 linear, just above sRGB dark-toe knee),
           max side CE >= 10/255 (>= 10x LSB, clearly visible cobalt).
         - Smooth optical falloff over >= 12 px yields |d1 CE| <= 4/255 and |d3 CE| <= 12/255;
           thresholds maxD1CE <= 12/255, maxD3CE <= 26/255, maxD1Y <= 14/255, hardPx <= 4
           allow tight optical waists while rejecting clipped quads and dark-slab cutouts (45..76/255).
      2. Upper and lower CE >= 8/255 iso-contour continuity & curvature kinks across unoccluded
         columns: max adjacent jump <= 6 px, curvature kinks (|d2y| >= 5 or 5-px chord |d2y| >= 10) <= 2.
    """
    H, W = rgb.shape[:2]
    x0, x1 = int(W * 0.38), int(W * 0.62)
    y0, y1 = int(H * 0.32), int(H * 0.72)
    sub = rgb[y0:y1, x0:x1]
    y_255 = (sub @ LUMA_W) * 255.0
    ce_255 = np.maximum(0.0, sub[..., 2] - np.maximum(sub[..., 0], sub[..., 1])) * 255.0

    # Genuine visible opaque slab/debris mask: lit neutral rock/steel (min(R,G) >= 7/255 = 0.028, CE < 12/255),
    # dilated by 4 px. Pitch-black slabs (RGB <= 4) are intentionally NOT excluded because invisible
    # black geometry hard-cutting the glow against black chasm is the C6 defect.
    lit_rock = (np.minimum(sub[..., 0], sub[..., 1]) >= 0.028) & (ce_255 < 12.0)
    occ = lit_rock.copy()
    for _ in range(4):
        o = occ.copy()
        o[1:, :] |= occ[:-1, :]
        o[:-1, :] |= occ[1:, :]
        o[:, 1:] |= occ[:, :-1]
        o[:, :-1] |= occ[:, 1:]
        occ = o

    def step_stats(dist):
        vv = (~occ[:-dist, :]) & (~occ[dist:, :])
        ca, cb = ce_255[:-dist, :], ce_255[dist:, :]
        ya, yb = y_255[:-dist, :], y_255[dist:, :]
        tv = vv & (np.minimum(ca, cb) <= 8.0) & (np.maximum(ca, cb) >= 10.0)
        dv_ce = np.abs(ca - cb) * tv
        dv_y = np.abs(ya - yb) * tv

        vh = (~occ[:, :-dist]) & (~occ[:, dist:])
        cl, cr = ce_255[:, :-dist], ce_255[:, dist:]
        yl, yr = y_255[:, :-dist], y_255[:, dist:]
        th = vh & (np.minimum(cl, cr) <= 8.0) & (np.maximum(cl, cr) >= 10.0)
        dh_ce = np.abs(cl - cr) * th
        dh_y = np.abs(yl - yr) * th

        vy, vx = np.unravel_index(np.argmax(dv_ce), dv_ce.shape)
        hy, hx = np.unravel_index(np.argmax(dh_ce), dh_ce.shape)
        return {
            "maxDvCE": float(dv_ce[vy, vx]),
            "maxDvY": float(dv_y.max()),
            "dvLoc": [int(vx + x0), int(vy + y0)],
            "maxDhCE": float(dh_ce[hy, hx]),
            "maxDhY": float(dh_y.max()),
            "dhLoc": [int(hx + x0), int(hy + y0)],
            "hardV": int(((dv_ce >= 12.0) | (dv_y >= 14.0)).sum()) if dist == 1 else int((dv_ce >= 26.0).sum()),
            "hardH": int(((dh_ce >= 12.0) | (dh_y >= 14.0)).sum()) if dist == 1 else int((dh_ce >= 26.0).sum()),
        }

    s1 = step_stats(1)
    s3 = step_stats(3)

    # Upper and lower CE >= 8/255 iso-contour continuity & curvature kinks on unoccluded columns.
    glow_mask = (ce_255 >= 8.0) & (~occ)

    def contour_metrics(pick_bottom):
        xs_c = []
        ys_c = []
        for c in range(sub.shape[1]):
            idx = np.where(glow_mask[:, c])[0]
            if len(idx) < 3:
                continue
            yp = int(idx[-1] if pick_bottom else idx[0])
            chk = yp + 2 if pick_bottom else yp - 2
            if 0 <= chk < sub.shape[0] and occ[chk, c]:
                continue
            xs_c.append(c)
            ys_c.append(yp)
        if len(xs_c) < 14:
            return 0, 0, 0
        # Exclude 4 extreme left/right tangent columns where even an ideal smooth ellipse has dy/dx -> inf.
        xa = np.array(xs_c[4:-4])
        ya = np.array(ys_c[4:-4])
        adj1 = np.diff(xa) == 1
        max_jump = int(np.abs(np.diff(ya))[adj1].max()) if adj1.any() else 0
        adj2 = (xa[2:] - xa[:-2]) == 2
        curv1 = np.abs(ya[2:] - 2 * ya[1:-1] + ya[:-2])[adj2] if adj2.any() else np.array([0])
        kinks = int((curv1 >= 5).sum())
        max_curv = int(curv1.max()) if len(curv1) else 0
        if len(xa) >= 11:
            adj5 = (xa[10:] - xa[:-10]) == 10
            if adj5.any():
                curv5 = np.abs(ya[10:] - 2 * ya[5:-5] + ya[:-10])[adj5]
                max_curv = max(max_curv, int(curv5.max()))
                kinks += int((curv5 >= 10).sum())
        return max_jump, max_curv, kinks

    bot_jump, bot_curv, bot_kinks = contour_metrics(True)
    top_jump, top_curv, top_kinks = contour_metrics(False)

    max_d1_ce = max(s1["maxDvCE"], s1["maxDhCE"])
    max_d3_ce = max(s3["maxDvCE"], s3["maxDhCE"])
    max_d1_y = max(s1["maxDvY"], s1["maxDhY"])
    hard_px = s1["hardV"] + s1["hardH"]
    max_jump = max(bot_jump, top_jump)
    total_kinks = bot_kinks + top_kinks

    fails = []
    if max_d1_ce > 12.0:
        loc = s1["dvLoc"] if s1["maxDvCE"] >= s1["maxDhCE"] else s1["dhLoc"]
        fails.append(f"d1CE={max_d1_ce:.1f}@{loc[0]},{loc[1]}>12")
    if max_d3_ce > 26.0:
        loc = s3["dvLoc"] if s3["maxDvCE"] >= s3["maxDhCE"] else s3["dhLoc"]
        fails.append(f"d3CE={max_d3_ce:.1f}@{loc[0]},{loc[1]}>26")
    if max_d1_y > 14.0:
        fails.append(f"d1Y={max_d1_y:.1f}>14")
    if hard_px > 4:
        fails.append(f"hardPx={hard_px}>4")
    if max_jump > 6:
        fails.append(f"contourJump={max_jump}>6")
    if total_kinks > 2:
        fails.append(f"curvKinks={total_kinks}>2")

    return {
        "maxD1CE": round(max_d1_ce, 2),
        "maxD1VCE": round(s1["maxDvCE"], 2),
        "maxD1HCE": round(s1["maxDhCE"], 2),
        "d1VLoc": s1["dvLoc"],
        "d1HLoc": s1["dhLoc"],
        "maxD3CE": round(max_d3_ce, 2),
        "maxD3VCE": round(s3["maxDvCE"], 2),
        "maxD3HCE": round(s3["maxDhCE"], 2),
        "maxD1Y": round(max_d1_y, 2),
        "hardStepPx": hard_px,
        "botContourJump": bot_jump,
        "topContourJump": top_jump,
        "botMaxCurv": bot_curv,
        "topMaxCurv": top_curv,
        "curvKinks": total_kinks,
        "pass": len(fails) == 0,
        "fails": fails,
    }


def audit_cam3_glow_edges(beauty_cache):
    """Gate C6: smooth beam glow boundary across all 5 Cam 3 states (no clipped block or jagged edge)."""
    res = {}
    all_ok = True
    for st in STATES:
        k3 = f"{st}_cam3"
        if k3 not in beauty_cache:
            all_ok = False
            continue
        r = audit_cam3_glow_edges_frame(beauty_cache[k3])
        if not r["pass"]:
            all_ok = False
        res[k3] = r
    return {"pass": all_ok, "frames": res}


def audit_planet_mix_survival(beauty_cache, plates):
    """Gate C7: additive & 50/50 crossfade composites over aurora, swarm, and horizon."""
    plate_map = {tag: (rel, arr, clip) for tag, rel, arr, clip in plates}
    checks = [
        ("aurora_drop",  "drop_cam0"),
        ("aurora_drop",  "build_cam0"),
        ("swarm_drop",   "drop_cam3"),
        ("swarm_drop",   "idle_cam1"),
        ("horizon_drop", "drop_cam2"),
        ("horizon_drop", "build_cam0"),
    ]
    results = {}
    all_ok = True
    for p_tag, gl_key in checks:
        if p_tag not in plate_map or gl_key not in beauty_cache:
            continue
        _, p_arr, p_clip = plate_map[p_tag]
        g_arr = beauty_cache[gl_key]
        g_y = luma(g_arr)
        p_y = luma(p_arr)

        add_rgb = np.clip(p_arr + g_arr, 0.0, 1.0)
        mix50_rgb = np.clip(0.5 * p_arr + 0.5 * g_arr, 0.0, 1.0)
        add_y = luma(add_rgb)
        mix50_y = luma(mix50_rgb)

        # Isolated Gravity Lattice tower mask (lit architectural pixels) & central chasm mask (empty black void)
        g_small = downsample_y(g_y, (480, 270))
        add_small = downsample_y(add_y, (480, 270))
        mix_small = downsample_y(mix50_y, (480, 270))
        p_small = downsample_y(p_y, (480, 270))

        tower_mask = g_small > 0.05
        bg_near_mask = (g_small <= 0.015)

        # Tower-region local Weber contrast on additive and 50/50 crossfade
        def local_weber(comp_y, mask):
            if int(mask.sum()) < 50:
                return 0.0
            bg_ref = max(float(np.percentile(comp_y[bg_near_mask], 50)) if bg_near_mask.any() else 0.02, 0.02)
            # Measure p90 vs p25 contrast inside the tower architectural silhouette
            hi = float(np.percentile(comp_y[mask], 90))
            lo = float(np.percentile(comp_y[mask], 20))
            return abs(hi - lo) / max(bg_ref, 0.05)

        weber_add = local_weber(add_small, tower_mask)
        weber_mix50 = local_weber(mix_small, tower_mask)

        # Sobel edge correlation inside the isolated Gravity Lattice tower mask
        e_g = sobel_mag(g_small)
        e_add = sobel_mag(add_small)
        e_mix = sobel_mag(mix_small)
        t_inner = tower_mask[1:-1, 1:-1]

        def edge_corr(ea, eb, mask):
            if int(mask.sum()) < 50:
                return 0.0
            va = ea[mask] - ea[mask].mean()
            vb = eb[mask] - eb[mask].mean()
            den = float(np.linalg.norm(va) * np.linalg.norm(vb)) + 1e-8
            return float((va * vb).sum() / den)

        ecorr_add = edge_corr(e_g, e_add, t_inner)
        ecorr_mix50 = edge_corr(e_g, e_mix, t_inner)

        # Additive chasm black-floor lift: central chasm where Gravity Lattice is empty (g_y < 0.004)
        H, W = g_y.shape
        ch_g = g_y[:, int(W * 0.44) : int(W * 0.56)]
        ch_add = add_y[:, int(W * 0.44) : int(W * 0.56)]
        ch_p = p_y[:, int(W * 0.44) : int(W * 0.56)]
        ch_empty = ch_g < 0.004
        chasm_lift = float(np.mean(np.maximum(0.0, ch_add[ch_empty] - ch_p[ch_empty]))) if ch_empty.any() else 0.0
        added_clip = max(0.0, float((add_y >= 0.99).mean()) - p_clip)

        fails = []
        if added_clip >= 0.05:
            fails.append(f"addClip={added_clip*100:.2f}%")
        if chasm_lift > 0.005:
            fails.append(f"chasmLift={chasm_lift:.4f}")
        if weber_add < 0.45 or weber_mix50 < 0.35:
            fails.append(f"weber(add={weber_add:.2f},mix={weber_mix50:.2f})")
        if ecorr_add < 0.28 or ecorr_mix50 < 0.28:
            fails.append(f"edgeCorr(add={ecorr_add:.2f},mix={ecorr_mix50:.2f})")
        ok = len(fails) == 0
        if not ok:
            all_ok = False
        results[f"{gl_key}_over_{p_tag}"] = {
            "addedClipFrac": round(added_clip, 5),
            "chasmLift": round(chasm_lift, 5),
            "weberAdd": round(weber_add, 3),
            "weberMix50": round(weber_mix50, 3),
            "edgeCorrAdd": round(ecorr_add, 3),
            "edgeCorrMix50": round(ecorr_mix50, 3),
            "pass": ok,
            "fails": fails,
        }
    return {"pass": all_ok, "pairs": results}


def warp_quad_bilinear(img2d, corners, out_size=64):
    """Sample a 2D image over a perspective quad [tl, tr, br, bl] onto an aligned grid."""
    tl, tr, br, bl = [np.array(c, dtype=np.float32) for c in corners]
    u = np.linspace(0.0, 1.0, out_size, dtype=np.float32)[None, :]
    v = np.linspace(0.0, 1.0, out_size, dtype=np.float32)[:, None]
    pts = (
        (1.0 - u)[..., None] * (1.0 - v)[..., None] * tl
        + u[..., None] * (1.0 - v)[..., None] * tr
        + u[..., None] * v[..., None] * br
        + (1.0 - u)[..., None] * v[..., None] * bl
    )
    xs = np.clip(pts[..., 0], 0, img2d.shape[1] - 2)
    ys = np.clip(pts[..., 1], 0, img2d.shape[0] - 2)
    x0 = np.floor(xs).astype(np.int32)
    y0 = np.floor(ys).astype(np.int32)
    fx = xs - x0
    fy = ys - y0
    return (
        (img2d[y0, x0] * (1.0 - fx) + img2d[y0, x0 + 1] * fx) * (1.0 - fy)
        + (img2d[y0 + 1, x0] * (1.0 - fx) + img2d[y0 + 1, x0 + 1] * fx) * fy
    ), pts


def _detrend_plane(vals, coords):
    A = np.column_stack([coords[:, 0], coords[:, 1], np.ones(len(vals), dtype=np.float64)])
    coef, _, _, _ = np.linalg.lstsq(A, vals.astype(np.float64), rcond=None)
    return (vals - (A @ coef)).astype(np.float32)


def audit_cam3_slab_ncc(beauty_cache, baseline_dir):
    """Gate P1/C6: masked neighbor-slab NCC drops below R4 baseline while local contrast stays above floor."""
    proj_script = SCENE_DIR / "tools/project_slabs_cam3.mjs"
    if not baseline_dir.exists() or not proj_script.exists():
        return {"pass": False, "error": "baseline or project_slabs_cam3.mjs missing"}
    proj = json.loads(
        subprocess.check_output(["node", str(proj_script)], cwd=str(REPO_ROOT), text=True)
    )
    uu, vv = np.meshgrid(np.linspace(-1.0, 1.0, 64), np.linspace(-1.0, 1.0, 64))
    grid_uv = np.stack([uu, vv], axis=-1)

    frames_out = {}
    all_ok = True
    base_raw_means, new_raw_means = [], []
    base_raw_p90s, new_raw_p90s = [], []
    base_det_p90s, new_det_p90s = [], []

    for st in ("drop", "drop4", "build"):
        key = f"{st}_cam3"
        b_path = baseline_dir / f"{key}.png"
        if key not in beauty_cache or not b_path.exists():
            all_ok = False
            continue
        _, b_rgb = load_rgb(b_path)
        yb = luma(b_rgb)
        yn = luma(beauty_cache[key])
        slabs = [s for s in proj[st]["slabs"] if s["pxW"] >= 36 and s["pxH"] >= 36 and s["rayPx"] >= 16]

        common = []
        for s in slabs:
            x0, y0, x1, y1 = s["bbox"]
            dx, dy = int((x1 - x0) * 0.10), int((y1 - y0) * 0.10)
            x0, x1 = max(0, x0 + dx), min(1920, x1 - dx)
            y0, y1 = max(0, y0 + dy), min(1080, y1 - dy)
            if x1 - x0 < 28 or y1 - y0 < 28:
                continue
            pb, pts = warp_quad_bilinear(yb, s["corners"], 64)
            pn, _ = warp_quad_bilinear(yn, s["corners"], 64)
            vmask = (
                (pts[..., 0] >= x0) & (pts[..., 0] <= x1)
                & (pts[..., 1] >= y0) & (pts[..., 1] <= y1)
                & (pb > 0.015) & (pn > 0.015)
            )
            if int(vmask.sum()) < 350:
                continue
            if float(pb[vmask].mean()) < 0.035 or float(pn[vmask].mean()) < 0.035:
                continue
            common.append((s, pb, pn, vmask))

        def _measure(patches, masks, infos):
            raw_nccs, det_nccs = [], []
            stds, rel_stds, p90_10s = [], [], []
            for p, m in zip(patches, masks):
                vals = p[m]
                stds.append(float(vals.std()))
                rel_stds.append(float(vals.std() / max(vals.mean(), 1e-4)))
                p90_10s.append(float(np.percentile(vals, 90) - np.percentile(vals, 10)))
            for i in range(len(patches)):
                for j in range(i + 1, len(patches)):
                    if math.dist(infos[i]["world"], infos[j]["world"]) > 115.0 and infos[i]["bucket"] != infos[j]["bucket"]:
                        continue
                    pi, mi = patches[i], masks[i]
                    pj, mj = patches[j], masks[j]
                    best_raw, best_det = -1.0, -1.0
                    for pj_m, mj_m in ((pj, mj), (pj[:, ::-1], mj[:, ::-1])):
                        m = mi & mj_m
                        if int(m.sum()) < 256:
                            continue
                        va = pi[m] - pi[m].mean()
                        vb = pj_m[m] - pj_m[m].mean()
                        den = float(np.linalg.norm(va) * np.linalg.norm(vb))
                        if den > 1e-8:
                            best_raw = max(best_raw, float((va * vb).sum() / den))
                        da = _detrend_plane(pi[m], grid_uv[m])
                        db = _detrend_plane(pj_m[m], grid_uv[m])
                        den2 = float(np.linalg.norm(da) * np.linalg.norm(db))
                        if den2 > 1e-8:
                            best_det = max(best_det, float((da * db).sum() / den2))
                    if best_raw > -0.99:
                        raw_nccs.append(best_raw)
                        det_nccs.append(best_det)
            return {
                "slabs": len(patches),
                "pairs": len(raw_nccs),
                "rawMean": round(float(np.mean(raw_nccs)), 4) if raw_nccs else 0.0,
                "rawP90": round(float(np.percentile(raw_nccs, 90)), 4) if raw_nccs else 0.0,
                "detMean": round(float(np.mean(det_nccs)), 4) if det_nccs else 0.0,
                "detP90": round(float(np.percentile(det_nccs, 90)), 4) if det_nccs else 0.0,
                "meanStd": round(float(np.mean(stds)), 4) if stds else 0.0,
                "meanRelStd": round(float(np.mean(rel_stds)), 4) if rel_stds else 0.0,
                "meanP90_10": round(float(np.mean(p90_10s)), 4) if p90_10s else 0.0,
            }

        sb = _measure([c[1] for c in common], [c[3] for c in common], [c[0] for c in common])
        sn = _measure([c[2] for c in common], [c[3] for c in common], [c[0] for c in common])
        base_raw_means.append(sb["rawMean"])
        new_raw_means.append(sn["rawMean"])
        base_raw_p90s.append(sb["rawP90"])
        new_raw_p90s.append(sn["rawP90"])
        base_det_p90s.append(sb["detP90"])
        new_det_p90s.append(sn["detP90"])

        fails = []
        if sn["pairs"] < 10:
            fails.append(f"fewPairs({sn['pairs']})")
        if sn["rawP90"] >= sb["rawP90"] or sn["rawMean"] >= sb["rawMean"]:
            fails.append(f"nccNotLower(rawMean={sn['rawMean']}>={sb['rawMean']},p90={sn['rawP90']}>={sb['rawP90']})")
        if sn["detP90"] >= sb["detP90"]:
            fails.append(f"detP90NotLower({sn['detP90']}>={sb['detP90']})")
        if sn["meanStd"] < 0.045 or sn["meanRelStd"] < 0.35 or sn["meanP90_10"] < 0.11:
            fails.append(f"flatContrast(std={sn['meanStd']},rel={sn['meanRelStd']},p90_10={sn['meanP90_10']})")
        ok = len(fails) == 0
        if not ok:
            all_ok = False
        frames_out[key] = {"baseline": sb, "new": sn, "pass": ok, "fails": fails}

    agg_base_p90 = float(np.mean(base_raw_p90s)) if base_raw_p90s else 0.0
    agg_new_p90 = float(np.mean(new_raw_p90s)) if new_raw_p90s else 0.0
    agg_base_det = float(np.mean(base_det_p90s)) if base_det_p90s else 0.0
    agg_new_det = float(np.mean(new_det_p90s)) if new_det_p90s else 0.0
    if agg_new_p90 > agg_base_p90 - 0.05:
        all_ok = False
    return {
        "pass": all_ok,
        "aggRawP90Base": round(agg_base_p90, 4),
        "aggRawP90New": round(agg_new_p90, 4),
        "aggDetP90Base": round(agg_base_det, 4),
        "aggDetP90New": round(agg_new_det, 4),
        "frames": frames_out,
    }


def _orb_core_metrics(rgb):
    y = luma(rgb)
    x0, x1, y0, y1 = 800, 1120, 380, 700
    sub_y = y[y0:y1, x0:x1]
    sub_b = rgb[y0:y1, x0:x1, 2]
    sub_ce = np.maximum(0.0, sub_b - np.maximum(rgb[y0:y1, x0:x1, 0], rgb[y0:y1, x0:x1, 1]))
    m = sub_ce >= max(0.02, float(sub_ce.max()) * 0.35)
    ys, xs = np.where(m)
    w = sub_ce[m]
    cy = float((ys * w).sum() / w.sum()) if len(ys) else 160.0
    cx = float((xs * w).sum() / w.sum()) if len(xs) else 160.0
    yy, xx = np.mgrid[0 : sub_y.shape[0], 0 : sub_y.shape[1]]
    rr = np.hypot(xx - cx, yy - cy)
    core_mean34 = float(sub_y[rr <= 34].mean())
    lap = (
        -4.0 * sub_y[1:-1, 1:-1]
        + sub_y[:-2, 1:-1] + sub_y[2:, 1:-1]
        + sub_y[1:-1, :-2] + sub_y[1:-1, 2:]
    )
    rr_in = rr[1:-1, 1:-1]
    lap_rms34 = float(np.sqrt(np.mean(lap[rr_in <= 34] ** 2)))
    lap_max34 = float(np.max(np.abs(lap[rr_in <= 34])))
    thetas = np.linspace(0.0, 2.0 * np.pi, 180, endpoint=False)
    ct, st_ = np.cos(thetas), np.sin(thetas)
    hf_vals = []
    for r in (6, 10, 14, 18):
        pxs = np.clip(cx + r * ct, 0, sub_y.shape[1] - 2)
        pys = np.clip(cy + r * st_, 0, sub_y.shape[0] - 2)
        x0i, y0i = np.floor(pxs).astype(np.int32), np.floor(pys).astype(np.int32)
        fx, fy = pxs - x0i, pys - y0i
        vals = (
            (sub_y[y0i, x0i] * (1.0 - fx) + sub_y[y0i, x0i + 1] * fx) * (1.0 - fy)
            + (sub_y[y0i + 1, x0i] * (1.0 - fx) + sub_y[y0i + 1, x0i + 1] * fx) * fy
        )
        fft = np.abs(np.fft.rfft(vals)) / len(vals)
        hf_vals.append(float(np.sqrt(np.sum((fft[3:24] * 2.0) ** 2)) / max(float(fft[0]), 1e-4)))
    icx, icy = int(round(cx)), int(round(cy))
    v_inner = sub_y[icy - 10 : icy + 11, icx]
    center_dip = float(max(v_inner[:8].max(), v_inner[13:].max()) - v_inner[8:13].min())
    return {
        "meanY34": round(core_mean34, 4),
        "maxY": round(float(sub_y.max()), 4),
        "lapRMS34": round(lap_rms34, 4),
        "lapMax34": round(lap_max34, 4),
        "normLapRMS": round(lap_rms34 / max(core_mean34, 1e-4), 4),
        "normLapMax": round(lap_max34 / max(core_mean34, 1e-4), 4),
        "angHF": round(float(np.mean(hf_vals)), 4),
        "centerDip": round(max(0.0, center_dip), 4),
    }


def audit_cam3_orb_polish(beauty_cache, baseline_dir):
    """Gate P3/C6: idle_cam3 & breakdown_cam3 lift core visibility, cut internal glyph energy, pass glow-edge."""
    if not baseline_dir.exists():
        return {"pass": False, "error": "baseline missing"}
    frames_out = {}
    all_ok = True
    for st in ("idle", "breakdown"):
        key = f"{st}_cam3"
        b_path = baseline_dir / f"{key}.png"
        if key not in beauty_cache or not b_path.exists():
            all_ok = False
            continue
        _, b_rgb = load_rgb(b_path)
        n_rgb = beauty_cache[key]
        mb = _orb_core_metrics(b_rgb)
        mn = _orb_core_metrics(n_rgb)
        ge = audit_cam3_glow_edges_frame(n_rgb)
        fails = []
        min_gain = 1.12 if st == "idle" else 1.35
        if mn["meanY34"] < mb["meanY34"] * min_gain or mn["maxY"] <= mb["maxY"]:
            fails.append(f"coreDim(meanY34={mn['meanY34']}<{mb['meanY34']*min_gain:.3f},maxY={mn['maxY']}<={mb['maxY']})")
        if mn["normLapMax"] > mb["normLapMax"] * 0.55 or mn["normLapRMS"] > mb["normLapRMS"] * 0.65:
            fails.append(f"glyphLap(rms={mn['normLapRMS']}/{mb['normLapRMS']},max={mn['normLapMax']}/{mb['normLapMax']})")
        if st == "idle" and (mn["angHF"] > mb["angHF"] * 0.80 or mn["centerDip"] > 0.02):
            fails.append(f"idleGlyph(angHF={mn['angHF']}/{mb['angHF']},dip={mn['centerDip']})")
        if not ge["pass"]:
            fails.append(f"glowEdge({','.join(ge['fails'])})")
        ok = len(fails) == 0
        if not ok:
            all_ok = False
        frames_out[key] = {"baseline": mb, "new": mn, "glowEdgePass": ge["pass"], "pass": ok, "fails": fails}
    return {"pass": all_ok, "frames": frames_out}


def audit_drop_cam1_floor(beauty_cache, baseline_dir):
    """Gate C2/C3: drop_cam1 near-black > 35% (and improved vs R4) while preserving p99 & highlight contrast."""
    b_path = baseline_dir / "drop_cam1.png"
    if "drop_cam1" not in beauty_cache or not b_path.exists():
        return {"pass": False, "error": "drop_cam1 or baseline missing"}
    _, b_rgb = load_rgb(b_path)
    yb = luma(b_rgb)
    yn = luma(beauty_cache["drop_cam1"])
    b_dark = float((yb < 0.05).mean())
    n_dark = float((yn < 0.05).mean())
    b_p50, b_p99 = float(np.percentile(yb, 50)), float(np.percentile(yb, 99))
    n_p50, n_p99 = float(np.percentile(yn, 50)), float(np.percentile(yn, 99))
    b_ratio = b_p99 / max(b_p50, 1e-4)
    n_ratio = n_p99 / max(n_p50, 1e-4)
    fails = []
    if n_dark <= 0.35 or n_dark <= b_dark + 0.015:
        fails.append(f"darkFloor({n_dark*100:.2f}% vs base {b_dark*100:.2f}%)")
    if abs(n_p99 - b_p99) > 0.03:
        fails.append(f"p99Drift({n_p99:.4f} vs base {b_p99:.4f})")
    if n_ratio <= b_ratio:
        fails.append(f"contrastDrop({n_ratio:.2f}<={b_ratio:.2f})")
    return {
        "baseDarkLt005": round(b_dark, 4),
        "newDarkLt005": round(n_dark, 4),
        "baseP99": round(b_p99, 4),
        "newP99": round(n_p99, 4),
        "baseP99OverP50": round(b_ratio, 2),
        "newP99OverP50": round(n_ratio, 2),
        "pass": len(fails) == 0,
        "fails": fails,
    }


def audit_non_regression(beauty_cache, baseline_dir):
    """Non-regression SSIM & luminance diff on the 15 other frames (cams 0..2 excluding drop_cam1)."""
    if not baseline_dir.exists():
        return {"pass": False, "error": "baseline missing"}
    frames_out = {}
    ssims = []
    max_dp99 = 0.0
    fails = []
    for cam in (0, 1, 2):
        for st in STATES:
            key = f"{st}_cam{cam}"
            if key == "drop_cam1":
                continue
            b_path = baseline_dir / f"{key}.png"
            if key not in beauty_cache or not b_path.exists():
                fails.append(f"missing({key})")
                continue
            _, b_rgb = load_rgb(b_path)
            yb = luma(b_rgb)
            yn = luma(beauty_cache[key])
            s = ssim_score(downsample_y(yb, (480, 270)), downsample_y(yn, (480, 270)), data_range=1.0)
            d_mean = float(yn.mean() - yb.mean())
            d_p99 = float(np.percentile(yn, 99) - np.percentile(yb, 99))
            d_dark = float((yn < 0.05).mean() - (yb < 0.05).mean())
            ssims.append(s)
            max_dp99 = max(max_dp99, abs(d_p99))
            if s < 0.80:
                fails.append(f"lowSSIM({key}={s:.3f})")
            if abs(d_p99) > 0.03:
                fails.append(f"p99Shift({key}={d_p99:+.4f})")
            frames_out[key] = {
                "ssim": round(s, 4),
                "dMeanY": round(d_mean, 4),
                "dP99": round(d_p99, 4),
                "dDark05": round(d_dark, 4),
            }
    min_s = min(ssims) if ssims else 0.0
    med_s = float(np.median(ssims)) if ssims else 0.0
    max_s = max(ssims) if ssims else 0.0
    if med_s < 0.94:
        fails.append(f"medSSIM({med_s:.3f}<0.94)")
    return {
        "count": len(ssims),
        "minSSIM": round(min_s, 4),
        "medianSSIM": round(med_s, 4),
        "maxSSIM": round(max_s, 4),
        "maxAbsDP99": round(max_dp99, 4),
        "pass": len(fails) == 0,
        "fails": fails,
        "frames": frames_out,
    }


def audit_cam3_temporal(temporal_dir):
    """Gate P3/C6: 4..6 Cam 3 temporal frames confirm smooth orb pulse motion and zero slab-edge shimmer."""
    files = sorted(temporal_dir.glob("cam3_pulse_*.png")) if temporal_dir.exists() else []
    if len(files) < 4:
        return {"frameCount": len(files), "pass": False, "fails": [f"fewFrames({len(files)}<4)"]}
    ys = []
    orb_ys = []
    ge_fails = []
    for idx, p in enumerate(files):
        _, rgb = load_rgb(p)
        y = luma(rgb)
        ys.append(y)
        orb_ys.append(y[420:680, 800:1120])
        ge = audit_cam3_glow_edges_frame(rgb)
        if not ge["pass"]:
            ge_fails.append(f"f{idx:02d}({','.join(ge['fails'])})")
    step_deltas = [round(float(np.mean(np.abs(orb_ys[i] - orb_ys[i - 1]))), 5) for i in range(1, len(orb_ys))]
    span_delta = float(np.mean(np.abs(orb_ys[-1] - orb_ys[0])))
    min_step = min(step_deltas) if step_deltas else 0.0
    max_step = max(step_deltas) if step_deltas else 0.0
    max_shim_frac = 0.0
    max_shim_px = 0
    for i in range(1, len(ys) - 1):
        fl, cl = isolated_pixel_shimmer(ys[i - 1][:, :760], ys[i][:, :760], ys[i + 1][:, :760])
        fr, cr = isolated_pixel_shimmer(ys[i - 1][:, 1160:], ys[i][:, 1160:], ys[i + 1][:, 1160:])
        f_tot = 0.5 * (fl + fr)
        if f_tot > max_shim_frac:
            max_shim_frac = f_tot
            max_shim_px = cl + cr
    fails = list(ge_fails)
    if min_step < 0.002 or span_delta < 0.015:
        fails.append(f"staticOrbPulse(min={min_step:.4f},span={span_delta:.4f})")
    if max_step > 0.045:
        fails.append(f"orbPulsePop(max={max_step:.4f})")
    if max_shim_frac > 0.0005:
        fails.append(f"slabShimmer({max_shim_frac*100:.4f}%/{max_shim_px}px)")
    return {
        "frameCount": len(files),
        "orbStepDeltas": step_deltas,
        "orbSpanDelta": round(span_delta, 5),
        "maxSlabShimmerFrac": round(max_shim_frac, 6),
        "maxSlabShimmerPx": max_shim_px,
        "pass": len(fails) == 0,
        "fails": fails,
    }


def draw_label(draw, x, y, text):
    pad = 4
    w = len(text) * 6 + pad * 2
    draw.rectangle([x + 6, y + 6, x + 6 + w, y + 22], fill=(0, 0, 0))
    draw.text((x + 6 + pad, y + 8), text, fill=(235, 240, 255))


def to_tile(arr, tw=480, th=270):
    im = Image.fromarray((arr * 255.0).clip(0, 255).astype(np.uint8), mode="RGB")
    return im.resize((tw, th), Image.LANCZOS)


def main():
    allow_stale = "--allow-stale" in sys.argv
    meta_path = OUT_DIR / "capture_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    plates = load_planet_plates()
    if not plates:
        print("ERROR: no real Planet stills found under three/scenes/planet/concepts/*/shots/*.png")
        sys.exit(1)

    all_pass = True
    report = {
        "frames": {},
        "valueDeltas10": {},
        "strip": {},
        "debrisCoherence": {},
        "cam3Abyss": {},
        "cam3GlowEdges": {},
        "cam3SlabNcc": {},
        "cam3OrbPolish": {},
        "dropCam1Floor": {},
        "nonRegression15": {},
        "cam3Temporal": {},
        "datumActivity": {},
        "planetMix": {},
        "freshness": {},
        "gpu": meta.get("gpu", {}),
        "part1Baseline": PART1_BASELINE,
        "pass": True,
    }

    # --- 0. Freshness check: PNGs must be newer than scene source files ---
    src_files = [SCENE_DIR / name for name in ("control.js", "geometry.js", "textures.js", "shaders.js", "scene.js")]
    latest_src_mtime = max(p.stat().st_mtime for p in src_files if p.exists())
    png_paths = [BEAUTY_DIR / f"{st}_cam{c}.png" for c in CAMS for st in STATES]
    png_paths += [VALUE_DIR / f"{st}_cam{c}.png" for c in CAMS for st in STATES]
    png_paths += [STRIP_DIR / f"drop_strip_{i:02d}.png" for i in range(12)]
    missing_pngs = [str(p.relative_to(SCENE_DIR)) for p in png_paths if not p.exists()]
    oldest_png_mtime = min((p.stat().st_mtime for p in png_paths if p.exists()), default=0.0)
    stale = (oldest_png_mtime + 1.0) < latest_src_mtime
    fresh_ok = (len(missing_pngs) == 0) and (not stale or allow_stale)
    report["freshness"] = {
        "missingCount": len(missing_pngs),
        "latestSrcMtime": round(latest_src_mtime, 2),
        "oldestPngMtime": round(oldest_png_mtime, 2),
        "pngNewerThanSrc": not stale,
        "pass": fresh_ok,
    }
    if not fresh_ok:
        all_pass = False
        print(f"FRESHNESS FAIL: missing={len(missing_pngs)}, oldestPng<latestSrc={stale}")

    print(f"Loaded {len(plates)} real Planet plates:")
    for tag, rel, _, clip in plates:
        print(f"  - {tag:<14} {rel} (base clip={clip*100:.2f}%)")
    print()

    beauty_cache = {}
    value_cache = {}

    header = (
        f"{'Frame':<16} {'p1':>6} {'p5':>6} {'p99':>6} {'Y<.05':>6} {'Clip%':>6} "
        f"{'AddMax%':>7} {'Hue°':>6} {'Sprd°':>5} {'Cy/Gr/Mg%':>11} {'NeuC50':>6} {'Status'}"
    )
    print(header)
    print("-" * len(header))

    for cam in CAMS:
        for state in STATES:
            key = f"{state}_cam{cam}"
            b_path = BEAUTY_DIR / f"{key}.png"
            v_path = VALUE_DIR / f"{key}.png"
            if not b_path.exists() or not v_path.exists():
                print(f"MISSING: {b_path} or {v_path}")
                all_pass = False
                continue

            b_im, b_arr = load_rgb(b_path)
            v_im, v_arr = load_rgb(v_path)
            b_y = luma(b_arr)
            v_y = luma(v_arr)
            beauty_cache[key] = b_arr
            value_cache[key] = v_y

            p1 = float(np.percentile(b_y, 1))
            p5 = float(np.percentile(b_y, 5))
            p99 = float(np.percentile(b_y, 99))
            mean_y = float(b_y.mean())
            dark05 = float((b_y < 0.05).mean())
            clip = float((b_y >= 0.99).mean())
            val_chroma_err = float(np.max(np.abs(v_arr[..., 0] - v_arr[..., 1]) + np.abs(v_arr[..., 1] - v_arr[..., 2])))
            oklch = oklch_audit(b_arr, b_y)

            max_add_clip = 0.0
            for _, _, p_arr, p_clip in plates:
                add_y = luma(np.clip(p_arr + b_arr, 0.0, 1.0))
                added = max(0.0, float((add_y >= 0.99).mean()) - p_clip)
                if added > max_add_clip:
                    max_add_clip = added

            fails = []
            if b_im.size != (1920, 1080) or v_im.size != (1920, 1080):
                fails.append("size")
            if p99 < 0.08 or mean_y < 0.005:
                fails.append("blackFrame")
            if p1 > 0.0005:
                fails.append("p1>0")
            if p5 > 0.02:
                fails.append("p5>0.02")
            if dark05 < 0.25:
                fails.append("dark<25%")
            if clip > 0.01 or p99 > 0.92 or float((b_y >= 0.92).mean()) >= 0.02:
                fails.append("whiteFlash")
            if max_add_clip >= 0.05:
                fails.append("addClip>=5%")
            if val_chroma_err > 0.02:
                fails.append("valNotGrey")
            if oklch["chromFrac"] > 0.001:
                if not (245.0 <= oklch["meanHueDeg"] <= 285.0):
                    fails.append(f"hue({oklch['meanHueDeg']})")
                if oklch["cyanFrac"] > 0.05 or oklch["greenFrac"] > 0.02 or oklch["magentaFrac"] > 0.02:
                    fails.append("offHueLeak")
            if oklch["neutralP50C"] > 0.025 or oklch["neutralP90C"] > 0.032:
                fails.append("stoneChroma")

            ok = len(fails) == 0
            if not ok:
                all_pass = False

            cgm = f"{oklch['cyanFrac']*100:3.0f}/{oklch['greenFrac']*100:2.0f}/{oklch['magentaFrac']*100:2.0f}%"
            print(
                f"{key:<16} {p1:6.4f} {p5:6.4f} {p99:6.3f} {dark05*100:5.1f}% {clip*100:5.2f}% "
                f"{max_add_clip*100:6.2f}% {oklch['meanHueDeg']:6.1f} {oklch['hueSpreadDeg']:5.1f} "
                f"{cgm:>11} {oklch['neutralP50C']:6.4f} {'PASS' if ok else 'FAIL(' + ','.join(fails) + ')'}"
            )
            report["frames"][key] = {
                "p1": round(p1, 5),
                "p5": round(p5, 5),
                "p99": round(p99, 4),
                "meanY": round(mean_y, 5),
                "darkFracLt005": round(dark05, 4),
                "clipFrac": round(clip, 5),
                "maxAddClipOverPlanet": round(max_add_clip, 5),
                "oklch": oklch,
                "valueGreyErr": round(val_chroma_err, 5),
                "pass": ok,
                "fails": fails,
            }

    # --- 1. Luminance-normalized structural delta across ALL 10 state pairs per camera (C5) ---
    print("\n=== ALL 10 STATE PAIRS STRUCTURAL DELTA (exposure-normalized value pass) ===")
    all_10_pairs = [(STATES[i], STATES[j]) for i in range(len(STATES)) for j in range(i + 1, len(STATES))]
    for cam in CAMS:
        cam_deltas = {}
        min_cos = 1.0
        min_ssim = 1.0
        cam_fails = []
        for a, b in all_10_pairs:
            ka, kb = f"{a}_cam{cam}", f"{b}_cam{cam}"
            if ka not in value_cache or kb not in value_cache:
                continue
            d = spatial_structural_delta(value_cache[ka], value_cache[kb])
            # Exposure-normalized Sobel edge cosine distance AND structural 1-SSIM must prove genuine geometry shift!
            ok = (d["edgeCosDist"] >= 0.05) and (d["ssimDist"] >= 0.04) and (d["normL2"] >= 0.05)
            d["pass"] = ok
            if not ok:
                all_pass = False
                cam_fails.append(f"{a}-{b}(cos={d['edgeCosDist']:.3f},ssim={d['ssimDist']:.3f})")
            min_cos = min(min_cos, d["edgeCosDist"])
            min_ssim = min(min_ssim, d["ssimDist"])
            cam_deltas[f"{a}_vs_{b}"] = d
        report["valueDeltas10"][f"cam{cam}"] = cam_deltas
        status = "PASS" if not cam_fails else "FAIL " + ",".join(cam_fails)
        print(f"  cam{cam}: 10/10 pairs minEdgeCos={min_cos:.3f} min1-SSIM={min_ssim:.3f} -> {status}")

    # --- 2. Living Datum Seam activity check (P3) ---
    print("\n=== LIVING DATUM SEAM CHECK ===")
    datum_fails = []
    cobalt_active_shots = 0
    for cam in CAMS:
        idle_key = f"idle_cam{cam}"
        bd_key = f"breakdown_cam{cam}"
        if idle_key in report["frames"] and report["frames"][idle_key]["oklch"]["chromFrac"] >= 0.002:
            cobalt_active_shots += 1
        if idle_key in beauty_cache and bd_key in beauty_cache:
            # Measure chromatic cobalt mask difference in the central chasm between idle and breakdown (split/dim check)
            H, W = beauty_cache[idle_key].shape[:2]
            ci = beauty_cache[idle_key][:, int(W * 0.35) : int(W * 0.65)]
            cb = beauty_cache[bd_key][:, int(W * 0.35) : int(W * 0.65)]
            # Blue excess over R/G isolates the cobalt datum sheet cleanly
            bi = np.maximum(0.0, ci[..., 2] - 0.5 * (ci[..., 0] + ci[..., 1]))
            bb = np.maximum(0.0, cb[..., 2] - 0.5 * (cb[..., 0] + cb[..., 1]))
            seam_diff = float(np.mean(np.abs(bi - bb)))
            if seam_diff < 0.002:
                datum_fails.append(f"cam{cam}_staticSeam({seam_diff:.5f})")
    if cobalt_active_shots < 4:
        datum_fails.append(f"activeCams={cobalt_active_shots}/4")
    datum_ok = len(datum_fails) == 0
    if not datum_ok:
        all_pass = False
    report["datumActivity"] = {"activeCams": cobalt_active_shots, "pass": datum_ok, "fails": datum_fails}
    print(f"  activeCams={cobalt_active_shots}/4 -> {'PASS' if datum_ok else 'FAIL ' + str(datum_fails)}")

    # --- 3. 12-Frame 4 s Drop Motion Strip checks (P5) ---
    print("\n=== 12-FRAME 4 s DROP STRIP MOTION & SHIMMER CHECKS ===")
    strip_files = sorted(STRIP_DIR.glob("drop_strip_*.png"))
    drop_edge_idx = meta.get("strip", {}).get("dropEdgeIndex", 1)
    strip_ys = []
    strip_rgbs = []
    strip_means = []
    strip_flux = []
    strip_cent_y = []
    strip_fails = []

    for idx, sf in enumerate(strip_files):
        im, arr = load_rgb(sf)
        y = luma(arr)
        strip_rgbs.append(arr)
        strip_ys.append(y)
        mean_y = float(y.mean())
        p1 = float(np.percentile(y, 1))
        p5 = float(np.percentile(y, 5))
        p99 = float(np.percentile(y, 99))
        clip = float((y >= 0.99).mean())
        strip_means.append(mean_y)
        if p99 < 0.08 or mean_y < 0.005:
            strip_fails.append(f"f{idx:02d}(black)")
        if p1 > 0.0005 or p5 > 0.02 or clip > 0.01:
            strip_fails.append(f"f{idx:02d}(p1={p1:.4f},p5={p5:.4f},clip={clip*100:.2f}%)")
        if idx > 0:
            diff = np.abs(y - strip_ys[idx - 1])
            flux = float(diff.mean())
            strip_flux.append(round(flux, 5))
            mov = diff > 0.035
            ys_idx = np.where(mov)[0]
            cy = float(ys_idx.mean() / y.shape[0]) if len(ys_idx) > 40 else -1.0
            strip_cent_y.append(round(cy, 4))

    max_non_edge_jump = 0.0
    edge_jump = 0.0
    for i in range(1, len(strip_means)):
        jump = abs(strip_means[i] - strip_means[i - 1])
        if i == drop_edge_idx:
            edge_jump = jump
        else:
            if jump > max_non_edge_jump:
                max_non_edge_jump = jump
            if jump > 0.25:
                strip_fails.append(f"lumaJump({i-1}->{i}={jump:.3f}>0.25)")

    # Reject any static plateau across frames 4..11 (indices 3..10 in strip_flux)!
    late_flux = strip_flux[3:] if len(strip_flux) >= 11 else []
    min_late_flux = min(late_flux) if late_flux else 0.0
    mean_late_flux = float(np.mean(late_flux)) if late_flux else 0.0
    rolling_energy = [
        round(float(np.mean(strip_flux[max(0, i - 1) : min(len(strip_flux), i + 2)])), 5)
        for i in range(len(strip_flux))
    ]
    valid_cent = [c for c in strip_cent_y if c >= 0.0]
    cent_span = (max(valid_cent) - min(valid_cent)) if len(valid_cent) >= 4 else 0.0

    if min_late_flux < 0.0025 or mean_late_flux < 0.005:
        strip_fails.append(f"latePlateau(min={min_late_flux:.5f},mean={mean_late_flux:.5f})")
    if len(valid_cent) < 8 or cent_span < 0.025:
        strip_fails.append(f"centroidStatic(n={len(valid_cent)},span={cent_span:.4f})")

    max_shimmer_frac = 0.0
    max_shimmer_px = 0
    for i in range(1, len(strip_ys) - 1):
        frac, cnt = isolated_pixel_shimmer(strip_ys[i - 1], strip_ys[i], strip_ys[i + 1])
        if frac > max_shimmer_frac:
            max_shimmer_frac = frac
            max_shimmer_px = cnt
        if frac > 0.0005:
            strip_fails.append(f"shimmer(f{i:02d}={frac*100:.4f}%/{cnt}px)")

    strip_ok = len(strip_files) == 12 and len(strip_fails) == 0
    if not strip_ok:
        all_pass = False
    report["strip"] = {
        "frameCount": len(strip_files),
        "dropEdgeIndex": drop_edge_idx,
        "dropEdgeLumaJump": round(edge_jump, 4),
        "maxNonEdgeLumaJump": round(max_non_edge_jump, 4),
        "fluxPerStep": strip_flux,
        "rollingMotionEnergy": rolling_energy,
        "centroidYPerStep": strip_cent_y,
        "centroidSpan": round(cent_span, 4),
        "minLateFlux_f4_f11": round(min_late_flux, 5),
        "meanLateFlux_f4_f11": round(mean_late_flux, 5),
        "maxIsolatedShimmerFrac": round(max_shimmer_frac, 6),
        "maxIsolatedShimmerPx": max_shimmer_px,
        "pass": strip_ok,
        "fails": strip_fails,
    }
    print(
        f"  frames={len(strip_files)} edgeJump={edge_jump:.4f} maxNonEdgeJump={max_non_edge_jump:.4f} "
        f"lateFlux(min/mean)={min_late_flux:.5f}/{mean_late_flux:.5f} centSpan={cent_span:.3f} "
        f"maxShimmer={max_shimmer_frac*100:.5f}% ({max_shimmer_px} px) -> {'PASS' if strip_ok else 'FAIL ' + str(strip_fails)}"
    )

    # --- 4. Debris shading & hue coherence (P2) ---
    print("\n=== DEBRIS SHADING & HUE COHERENCE (P2) ===")
    if "drop_cam0" in beauty_cache and "build_cam0" in beauty_cache:
        debris_res = audit_debris_coherence(beauty_cache["drop_cam0"], beauty_cache["build_cam0"], strip_rgbs)
        report["debrisCoherence"] = debris_res
        if not debris_res["pass"]:
            all_pass = False
        print(
            f"  movingPx={debris_res['samplePx']} neutralStoneSteel={debris_res['neutralFrac']*100:.1f}% "
            f"periwinkleOutlier={debris_res['periwinkleFrac']*100:.2f}% cobaltHue={debris_res['cobaltMeanHue']:.1f}deg "
            f"-> {'PASS' if debris_res['pass'] else 'FAIL'}"
        )

    # --- 5. Cam 3 abyss geometry & shot range (C4, P4) ---
    print("\n=== CAM 3 ABYSS GEOMETRY & SHOT RANGE (C4, P4) ===")
    cam3_res = audit_cam3_abyss(beauty_cache, value_cache)
    report["cam3Abyss"] = cam3_res
    if not cam3_res["pass"]:
        all_pass = False
    for k, v in cam3_res["frames"].items():
        print(
            f"  {k:<16} L/R_occ={v['leftOcc']*100:4.1f}/{v['rightOcc']*100:4.1f}% "
            f"chasmP50={v['chasmP50']:.4f} blk={v['chasmBlackFrac']*100:4.1f}% "
            f"depthRatio={v['depthRatio']:.2f} vsCam0(1-SSIM)={v['dissimVsCam0']:.3f} "
            f"-> {'PASS' if v['pass'] else 'FAIL(' + ','.join(v['fails']) + ')'}"
        )

    # --- 5b. Cam 3 beam glow edge smoothness & curvature gate (C6) ---
    print("\n=== CAM 3 BEAM GLOW EDGE SMOOTHNESS (C6) ===")
    glow_edge_res = audit_cam3_glow_edges(beauty_cache)
    report["cam3GlowEdges"] = glow_edge_res
    if not glow_edge_res["pass"]:
        all_pass = False
    for k, v in glow_edge_res["frames"].items():
        print(
            f"  {k:<16} d1CE={v['maxD1CE']:4.1f} (V={v['maxD1VCE']:4.1f}@{v['d1VLoc'][0]},{v['d1VLoc'][1]} "
            f"H={v['maxD1HCE']:4.1f}@{v['d1HLoc'][0]},{v['d1HLoc'][1]}) "
            f"d3CE={v['maxD3CE']:4.1f} d1Y={v['maxD1Y']:5.1f} hardPx={v['hardStepPx']:4d} "
            f"jump(B/T)={v['botContourJump']:3d}/{v['topContourJump']:3d} kinks={v['curvKinks']:3d} "
            f"-> {'PASS' if v['pass'] else 'FAIL(' + ','.join(v['fails']) + ')'}"
        )

    # --- 5c. Cam 3 polish acceptance gates against R4 baseline (slab NCC, orb polish, drop_cam1, non-regression, temporal) ---
    print("\n=== CAM 3 POLISH: MASKED NEIGHBOR-SLAB NCC & CONTRAST (vs R4 BASELINE) ===")
    slab_ncc_res = audit_cam3_slab_ncc(beauty_cache, POLISH_BASELINE_DIR)
    report["cam3SlabNcc"] = slab_ncc_res
    if not slab_ncc_res["pass"]:
        all_pass = False
    for k, v in slab_ncc_res.get("frames", {}).items():
        b, n = v["baseline"], v["new"]
        print(
            f"  {k:<12} rawMean={b['rawMean']:.3f}->{n['rawMean']:.3f} rawP90={b['rawP90']:.3f}->{n['rawP90']:.3f} "
            f"detP90={b['detP90']:.3f}->{n['detP90']:.3f} std={n['meanStd']:.4f} relStd={n['meanRelStd']:.3f} "
            f"-> {'PASS' if v['pass'] else 'FAIL(' + ','.join(v['fails']) + ')'}"
        )

    print("\n=== CAM 3 POLISH: ORB CORE VISIBILITY & GLYPH REDUCTION (vs R4 BASELINE) ===")
    orb_pol_res = audit_cam3_orb_polish(beauty_cache, POLISH_BASELINE_DIR)
    report["cam3OrbPolish"] = orb_pol_res
    if not orb_pol_res["pass"]:
        all_pass = False
    for k, v in orb_pol_res.get("frames", {}).items():
        b, n = v["baseline"], v["new"]
        print(
            f"  {k:<16} meanY34={b['meanY34']:.3f}->{n['meanY34']:.3f} maxY={b['maxY']:.3f}->{n['maxY']:.3f} "
            f"normLapMax={b['normLapMax']:.3f}->{n['normLapMax']:.3f} angHF={b['angHF']:.4f}->{n['angHF']:.4f} dip={n['centerDip']:.4f} "
            f"-> {'PASS' if v['pass'] else 'FAIL(' + ','.join(v['fails']) + ')'}"
        )

    print("\n=== DROP_CAM1 BLACK FLOOR & CONTRAST PRESERVATION (vs R4 BASELINE) ===")
    drop1_res = audit_drop_cam1_floor(beauty_cache, POLISH_BASELINE_DIR)
    report["dropCam1Floor"] = drop1_res
    if not drop1_res["pass"]:
        all_pass = False
    print(
        f"  drop_cam1: dark(Y<.05)={drop1_res.get('baseDarkLt005',0)*100:.2f}%->{drop1_res.get('newDarkLt005',0)*100:.2f}% (>35%) "
        f"p99={drop1_res.get('baseP99',0):.4f}->{drop1_res.get('newP99',0):.4f} "
        f"p99/p50={drop1_res.get('baseP99OverP50',0):.2f}->{drop1_res.get('newP99OverP50',0):.2f} "
        f"-> {'PASS' if drop1_res['pass'] else 'FAIL(' + ','.join(drop1_res.get('fails', [])) + ')'}"
    )

    print("\n=== NON-REGRESSION STATS: OTHER 15 FRAMES (cams 0..2 excl drop_cam1 vs R4) ===")
    nonreg_res = audit_non_regression(beauty_cache, POLISH_BASELINE_DIR)
    report["nonRegression15"] = nonreg_res
    if not nonreg_res["pass"]:
        all_pass = False
    print(
        f"  15 frames: SSIM min={nonreg_res.get('minSSIM',0):.4f} med={nonreg_res.get('medianSSIM',0):.4f} "
        f"max={nonreg_res.get('maxSSIM',0):.4f} max|dP99|={nonreg_res.get('maxAbsDP99',0):.4f} "
        f"-> {'PASS' if nonreg_res['pass'] else 'FAIL(' + ','.join(nonreg_res.get('fails', [])) + ')'}"
    )

    print("\n=== CAM 3 TEMPORAL PULSE & SLAB-EDGE SHIMMER CHECK ===")
    temp_res = audit_cam3_temporal(CAM3_TEMPORAL_DIR)
    report["cam3Temporal"] = temp_res
    if not temp_res["pass"]:
        all_pass = False
    print(
        f"  frames={temp_res.get('frameCount',0)} orbSteps={temp_res.get('orbStepDeltas',[])} "
        f"span={temp_res.get('orbSpanDelta',0):.4f} maxSlabShimmer={temp_res.get('maxSlabShimmerFrac',0)*100:.5f}% ({temp_res.get('maxSlabShimmerPx',0)} px) "
        f"-> {'PASS' if temp_res['pass'] else 'FAIL(' + ','.join(temp_res.get('fails', [])) + ')'}"
    )

    # --- 6. Composite mix survival over aurora, swarm, horizon (C7) ---
    print("\n=== PLANET MIX SURVIVAL (ADDITIVE + 50/50 CROSSFADE, C7) ===")
    mix_res = audit_planet_mix_survival(beauty_cache, plates)
    report["planetMix"] = mix_res
    if not mix_res["pass"]:
        all_pass = False
    for k, v in mix_res["pairs"].items():
        print(
            f"  {k:<28} addClip={v['addedClipFrac']*100:4.2f}% chLift={v['chasmLift']:.4f} "
            f"weber(add/50)={v['weberAdd']:.2f}/{v['weberMix50']:.2f} "
            f"edgeCorr(add/50)={v['edgeCorrAdd']:.2f}/{v['edgeCorrMix50']:.2f} "
            f"-> {'PASS' if v['pass'] else 'FAIL(' + ','.join(v['fails']) + ')'}"
        )

    # --- 7. Build 480 px Contact Sheets (beauty, value, 4 s strip, additive + 50/50 planet mix) ---
    TW, TH = 480, 270
    if len(beauty_cache) == len(STATES) * len(CAMS):
        sheet_b = Image.new("RGB", (TW * len(STATES), TH * len(CAMS)), (0, 0, 0))
        draw_b = ImageDraw.Draw(sheet_b)
        sheet_v = Image.new("RGB", (TW * len(STATES), TH * len(CAMS)), (0, 0, 0))
        draw_v = ImageDraw.Draw(sheet_v)
        for r, cam in enumerate(CAMS):
            for c, st in enumerate(STATES):
                key = f"{st}_cam{cam}"
                sheet_b.paste(to_tile(beauty_cache[key], TW, TH), (c * TW, r * TH))
                draw_label(draw_b, c * TW, r * TH, f"cam{cam} | {st}")
                v_rgb = np.repeat(value_cache[key][..., None], 3, axis=-1)
                sheet_v.paste(to_tile(v_rgb, TW, TH), (c * TW, r * TH))
                draw_label(draw_v, c * TW, r * TH, f"cam{cam} | {st} (value)")
        sheet_b.save(OUT_DIR / "sheet_beauty.png")
        sheet_v.save(OUT_DIR / "sheet_value.png")

    if len(strip_rgbs) == 12:
        step_s = meta.get("strip", {}).get("step", 4.0 / 11.0)
        sheet_s = Image.new("RGB", (TW * 4, TH * 3), (0, 0, 0))
        draw_s = ImageDraw.Draw(sheet_s)
        for i, arr in enumerate(strip_rgbs):
            c, r = i % 4, i // 4
            sheet_s.paste(to_tile(arr, TW, TH), (c * TW, r * TH))
            tag = " [DROP]" if i == drop_edge_idx else ""
            draw_label(draw_s, c * TW, r * TH, f"strip {i:02d} (t=+{i*step_s:.2f}s){tag}")
        sheet_s.save(OUT_DIR / "sheet_strip.png")

    plate_map = {tag: arr for tag, _, arr, _ in plates}
    if all(k in beauty_cache for k in ("build_cam0", "drop_cam0", "drop_cam2", "drop_cam3")) and len(plate_map) >= 3:
        sheet_p = Image.new("RGB", (TW * 4, TH * 2), (0, 0, 0))
        draw_p = ImageDraw.Draw(sheet_p)
        p_aur_b = plate_map.get("aurora_build", plate_map["aurora_drop"])
        p_aur_d = plate_map["aurora_drop"]
        p_hor = plate_map["horizon_drop"]
        p_swm = plate_map["swarm_drop"]
        mix_items = [
            (np.clip(p_aur_b + beauty_cache["build_cam0"], 0.0, 1.0), "build_cam0 + aurora (add)"),
            (np.clip(p_aur_d + beauty_cache["drop_cam0"], 0.0, 1.0),  "drop_cam0 + aurora_drop (add)"),
            (np.clip(p_hor + beauty_cache["drop_cam2"], 0.0, 1.0),    "drop_cam2 + horizon (add)"),
            (np.clip(p_swm + beauty_cache["drop_cam3"], 0.0, 1.0),    "drop_cam3 + swarm (add)"),
            (np.clip(0.5 * p_aur_b + 0.5 * beauty_cache["build_cam0"], 0.0, 1.0), "build_cam0 / aurora (50/50)"),
            (np.clip(0.5 * p_aur_d + 0.5 * beauty_cache["drop_cam0"], 0.0, 1.0),  "drop_cam0 / aurora_drop (50/50)"),
            (np.clip(0.5 * p_hor + 0.5 * beauty_cache["drop_cam2"], 0.0, 1.0),    "drop_cam2 / horizon (50/50)"),
            (np.clip(0.5 * p_swm + 0.5 * beauty_cache["drop_cam3"], 0.0, 1.0),    "drop_cam3 / swarm (50/50)"),
        ]
        for idx, (img_arr, lbl) in enumerate(mix_items):
            c, r = idx % 4, idx // 4
            sheet_p.paste(to_tile(img_arr, TW, TH), (c * TW, r * TH))
            draw_label(draw_p, c * TW, r * TH, lbl)
        sheet_p.save(OUT_DIR / "sheet_planet_mix.png")

    # --- 8. GPU telemetry & Part 1 (361060a0) baseline delta ---
    if meta:
        g = meta.get("gpu", {})
        print("\n=== GPU TELEMETRY & PART 1 (361060a0) DELTA ===")
        print(
            f"  backend={meta.get('backend')} scale={g.get('scale')} "
            f"errors={len(meta.get('errors', []))} shaderWarns={meta.get('shaderWarningCount', 0)} "
            f"webgpuValErr={meta.get('webgpuValidationErrorCount', 0)} deviceLost={meta.get('deviceLostCount', 0)}"
        )
        med = g.get("sceneMedianMs", 0.0)
        p95 = g.get("sceneP95Ms", 0.0)
        fd = g.get("firstDropSceneMs", 0.0)
        fc = g.get("firstCutSceneMs", 0.0)
        print(
            f"  scene_ms: median={med:.3f} (vs P1 {PART1_BASELINE['sceneMedianMs']:.3f}, delta={med-PART1_BASELINE['sceneMedianMs']:+.3f}) "
            f"p95={p95:.3f} (vs {PART1_BASELINE['sceneP95Ms']:.3f}, delta={p95-PART1_BASELINE['sceneP95Ms']:+.3f}) "
            f"firstDrop={fd:.3f} (vs {PART1_BASELINE['firstDropSceneMs']:.3f}) "
            f"firstCut={fc:.3f} (vs {PART1_BASELINE['firstCutSceneMs']:.3f})"
        )
        if "idle_cam3" in report["frames"] and "idle_cam0" in report["frames"]:
            c3p = report["frames"]["idle_cam3"]["p99"]
            c0p = report["frames"]["idle_cam0"]["p99"]
            print(
                f"  luma p99 delta: idle_cam0={c0p:.3f} (P1 {PART1_BASELINE['cam0_idle_p99']:.3f}, {c0p-PART1_BASELINE['cam0_idle_p99']:+.3f}) "
                f"idle_cam3={c3p:.3f} (P1 {PART1_BASELINE['cam3_idle_p99']:.3f}, {c3p-PART1_BASELINE['cam3_idle_p99']:+.3f})"
            )
        if (
            meta.get("backend") != "webgpu"
            or len(meta.get("errors", [])) > 0
            or meta.get("webgpuValidationErrorCount", 0) > 0
            or meta.get("deviceLostCount", 0) > 0
            or p95 > 4.0
        ):
            all_pass = False

    report["pass"] = all_pass
    (OUT_DIR / "check_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\nOVERALL:", "PASS" if all_pass else "FAIL")
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
