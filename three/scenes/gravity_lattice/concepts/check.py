"""Quantitative verification, Planet contrast, Magic mix simulation, and contact sheets.

Usage:
    .venv/bin/python three/scenes/gravity_lattice/concepts/check.py
"""
import glob
import json
import math
import os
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

CONCEPTS_DIR = Path(__file__).resolve().parent
THREE_DIR = CONCEPTS_DIR.parents[2]
OUT_DIR = CONCEPTS_DIR / "out"
VALUE_DIR = OUT_DIR / "value"

CONCEPTS = ["monolith_weather", "tectonic_wake", "gravity_lattice"]
STATES = ["idle", "build", "drop", "hero"]
LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rgb_to_oklch(rgb):
    lin = srgb_to_linear(rgb)
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_ = np.cbrt(np.maximum(l, 0.0))
    m_ = np.cbrt(np.maximum(m, 0.0))
    s_ = np.cbrt(np.maximum(s, 0.0))
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b_ = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    C = np.sqrt(a * a + b_ * b_)
    h = np.arctan2(b_, a)  # radians
    return L, C, h


def load_rgb(path):
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    return im, arr


def luma(rgb):
    return rgb @ LUMA_W


def build_synthetic_planet_plate(w=1920, h=1080):
    """Clearly labelled synthetic Planet plate: bright wide horizon, colourful sky, black space above."""
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    img = np.zeros((h, w, 3), dtype=np.float32)

    # Space stars (fine high-frequency detail in upper half)
    rng = np.random.default_rng(42)
    star_mask = (rng.random((h, w)) > 0.9965) & (y < 0.56)
    img[star_mask] = 0.75

    # Colourful wide aurora/nebula curtains across upper-mid sky (green + magenta + cyan)
    wave1 = np.exp(-((y - (0.36 + 0.05 * np.sin(x * 3.2))) / 0.09) ** 2)
    wave2 = np.exp(-((y - (0.44 + 0.04 * np.cos(x * 4.5 + 1.0))) / 0.07) ** 2)
    ribs = 0.65 + 0.35 * np.sin(x * 55.0 + y * 12.0)
    img[..., 0] += 0.32 * wave2 * ribs
    img[..., 1] += 0.46 * wave1 * ribs
    img[..., 2] += 0.38 * (wave1 * 0.6 + wave2 * 0.9) * ribs

    # Bright wide horizon atmospheric glow & white-hot accretion/sun arc
    horizon = np.exp(-((y - 0.58) / 0.045) ** 2)
    sun_arc = np.exp(-((y - 0.57) / 0.018) ** 2) * np.exp(-((x) / 0.42) ** 2)
    img[..., 0] += 0.55 * horizon + 0.65 * sun_arc
    img[..., 1] += 0.38 * horizon + 0.58 * sun_arc
    img[..., 2] += 0.30 * horizon + 0.45 * sun_arc

    # Reflective lower ice/ocean band with horizontal ripple texture
    lower = np.clip((y - 0.58) / 0.42, 0.0, 1.0)
    in_lower = (y > 0.58).astype(np.float32)
    ripple = 0.75 + 0.25 * np.sin(y * 280.0 + np.sin(x * 18.0) * 1.5)
    refl = np.exp(-lower * 3.8) * ripple * in_lower
    img[..., 0] += 0.28 * refl
    img[..., 1] += 0.30 * refl
    img[..., 2] += 0.36 * refl

    return np.clip(img, 0.0, 1.0)


def load_planet_plate():
    shots = sorted(glob.glob(str(THREE_DIR / "scenes/planet/concepts/*/shots/*.png")))
    if shots:
        im, arr = load_rgb(shots[0])
        if im.size != (1920, 1080):
            im = im.resize((1920, 1080), Image.LANCZOS)
            arr = np.asarray(im, dtype=np.float32) / 255.0
        return arr, f"REAL ({Path(shots[0]).relative_to(THREE_DIR)})", False
    return (
        build_synthetic_planet_plate(),
        "SYNTHETIC (no three/scenes/planet/concepts/*/shots/*.png present)",
        True,
    )


def spatial_metrics(y_img):
    """Compute 2D FFT macro-to-fine energy ratio and Sobel vertical-to-horizontal edge ratio."""
    # Downsample to 480x270 for fast, consistent spatial frequency & gradient analysis
    small = np.asarray(
        Image.fromarray((y_img * 255).clip(0, 255).astype(np.uint8)).resize((480, 270), Image.LANCZOS),
        dtype=np.float32,
    ) / 255.0

    # 2D FFT macro vs fine frequency energy ratio (excluding DC)
    f = np.fft.fftshift(np.fft.fft2(small - small.mean()))
    mag2 = (f.real ** 2 + f.imag ** 2)
    H, W = small.shape
    yy, xx = np.ogrid[:H, :W]
    cy, cx = H // 2, W // 2
    r = np.sqrt(((yy - cy) / float(H)) ** 2 + ((xx - cx) / float(W)) ** 2)
    macro_e = float(mag2[(r > 0.004) & (r < 0.06)].sum())
    fine_e = float(mag2[r >= 0.06].sum())
    fft_macro_ratio = macro_e / max(fine_e, 1e-8)

    # Sobel vertical-edge (|Gx|) vs horizontal-edge (|Gy|) ratio
    gx = (
        -small[:-2, :-2] + small[:-2, 2:]
        - 2.0 * small[1:-1, :-2] + 2.0 * small[1:-1, 2:]
        - small[2:, :-2] + small[2:, 2:]
    )
    gy = (
        -small[:-2, :-2] - 2.0 * small[:-2, 1:-1] - small[:-2, 2:]
        + small[2:, :-2] + 2.0 * small[2:, 1:-1] + small[2:, 2:]
    )
    sobel_vh = float(np.abs(gx).mean() / max(np.abs(gy).mean(), 1e-8))
    return fft_macro_ratio, sobel_vh


def oklch_stats(rgb, y_img):
    # Downsample 4x for fast OKLCH statistics
    sub_rgb = rgb[::2, ::2]
    sub_y = y_img[::2, ::2]
    lit = sub_y >= 0.05
    if lit.sum() < 50:
        return 0.0, 0.0
    _, C, h = rgb_to_oklch(sub_rgb[lit])
    p95_c = float(np.percentile(C, 95))
    # Weighted circular dispersion (degrees) over chromatic pixels (C > 0.015)
    chrom = C > 0.015
    if chrom.sum() < 20:
        return 0.0, p95_c
    w = C[chrom]
    w_sum = float(w.sum())
    sin_m = float((w * np.sin(h[chrom])).sum() / w_sum)
    cos_m = float((w * np.cos(h[chrom])).sum() / w_sum)
    R = min(1.0, max(1e-6, math.hypot(sin_m, cos_m)))
    hue_spread_deg = math.degrees(math.sqrt(max(0.0, -2.0 * math.log(R))))
    return hue_spread_deg, p95_c


def luma_key_composite(col_rgb, planet_rgb, thresh=0.04):
    y = luma(col_rgb)
    # Soft narrow feather matching Magic Luma Key module at threshold 0.04
    alpha = np.clip((y - thresh) / 0.015, 0.0, 1.0)[..., None]
    return np.clip(col_rgb * alpha + planet_rgb * (1.0 - alpha), 0.0, 1.0)


def luma_key_bg_leak(y_img, thresh=0.04):
    """Measure background haze leakage above the 0.04 luma key threshold.

    Two complementary checks:
    1) Flat hazy pedestal leak: pixels sitting just above threshold (0.04 <= Y < 0.08)
       with near-zero spatial gradient (flat milky fog wash rather than a crisp lit edge).
    2) Outer void ceiling check: darkest 20% of pixels exceeding threshold (lifted global floor).
    """
    small = y_img[::2, ::2]
    gx = np.abs(small[:, 1:] - small[:, :-1])[:-1, :]
    gy = np.abs(small[1:, :] - small[:-1, :])[:, :-1]
    grad = np.maximum(gx, gy)
    s_crop = small[:-1, :-1]
    flat_haze_leak = float(((s_crop >= thresh) & (s_crop < 0.08) & (grad < 0.006)).mean())
    p20 = float(np.percentile(small, 20))
    floor_leak = 0.0 if p20 < thresh else float((small >= thresh).mean())
    return max(flat_haze_leak, floor_leak)


def draw_label(draw, x, y, text):
    pad = 4
    w = len(text) * 6 + pad * 2
    draw.rectangle([x + 6, y + 6, x + 6 + w, y + 22], fill=(0, 0, 0))
    draw.text((x + 6 + pad, y + 8), text, fill=(240, 240, 210))


def to_tile(arr, tw=480, th=270, resample=Image.LANCZOS):
    im = Image.fromarray((arr * 255.0).clip(0, 255).astype(np.uint8), mode="RGB")
    return im.resize((tw, th), resample)


def main():
    concepts = sys.argv[1:] if len(sys.argv) > 1 else CONCEPTS
    planet_rgb, planet_label, is_synth = load_planet_plate()
    planet_y = luma(planet_rgb)
    p_hue_spread, p_c95 = oklch_stats(planet_rgb, planet_y)
    p_fft, p_sobel = spatial_metrics(planet_y)
    planet_clip = float((planet_y >= 0.99).mean())

    print(f"PLANET PLATE: {planet_label}")
    print(
        f"  Planet baseline: p1={np.percentile(planet_y,1):.4f} p5={np.percentile(planet_y,5):.4f} "
        f"p50={np.percentile(planet_y,50):.4f} p99={np.percentile(planet_y,99):.4f} clip={planet_clip*100:.2f}% "
        f"hueSpread={p_hue_spread:.1f}deg C95={p_c95:.3f} fftMacro={p_fft:.2f} sobelV/H={p_sobel:.2f}"
    )
    print()

    all_pass = True
    summary = {"planet": {"label": planet_label, "synthetic": is_synth, "hueSpreadDeg": round(p_hue_spread, 1), "c95": round(p_c95, 3), "fftMacroRatio": round(p_fft, 2), "sobelVH": round(p_sobel, 2)}, "concepts": {}}

    header = (
        f"{'Concept':<18} {'State':<6} {'Size':<10} {'p1':>6} {'p5':>6} {'p99':>6} {'std':>6} "
        f"{'Y<.05':>6} {'Clip%':>6} {'vStd':>6} {'vSpan':>6} {'Add+%':>6} {'LkBg%':>6} "
        f"{'Hue°':>5} {'C95':>5} {'FFT':>6} {'V/H':>5} {'Pass'}"
    )
    print(header)
    print("-" * len(header))

    for concept in concepts:
        beauty_rgb = {}
        beauty_y = {}
        value_240 = {}
        concept_metrics = {"frames": {}, "deltas": {}, "pass": True}

        for state in STATES:
            b_path = OUT_DIR / f"{concept}_{state}.png"
            v_path = VALUE_DIR / f"{concept}_{state}.png"
            if not b_path.exists() or not v_path.exists():
                print(f"MISSING FILE: {b_path} or {v_path}")
                all_pass = False
                concept_metrics["pass"] = False
                continue

            b_im, b_arr = load_rgb(b_path)
            v_im, _ = load_rgb(v_path)
            b_y = luma(b_arr)
            beauty_rgb[state] = b_arr
            beauty_y[state] = b_y

            # 240x135 pre-bloom value readability
            v_small_im = v_im.resize((240, 135), Image.LANCZOS)
            v_small_arr = np.asarray(v_small_im, dtype=np.float32) / 255.0
            v_y = luma(v_small_arr)
            value_240[state] = v_small_arr

            p1 = float(np.percentile(b_y, 1))
            p5 = float(np.percentile(b_y, 5))
            p50 = float(np.percentile(b_y, 50))
            p95 = float(np.percentile(b_y, 95))
            p99 = float(np.percentile(b_y, 99))
            std = float(b_y.std())
            dark_05 = float((b_y < 0.05).mean())
            clip_99 = float((b_y >= 0.99).mean())

            v_std = float(v_y.std())
            v_span = float(np.percentile(v_y, 95) - np.percentile(v_y, 5))

            hue_spread, c95 = oklch_stats(b_arr, b_y)
            fft_macro, sobel_vh = spatial_metrics(b_y)

            # Simulated Magic compositor checks
            add_comp = np.clip(planet_rgb + b_arr, 0.0, 1.0)
            add_clip_delta = max(0.0, float((luma(add_comp) >= 0.99).mean()) - planet_clip)
            lk_leak = luma_key_bg_leak(b_y, 0.04)

            fails = []
            if b_im.size != (1920, 1080):
                fails.append("size")
            if p1 > 0.01:
                fails.append("p1")
            if p5 > 0.03:
                fails.append("p5")
            if std <= 0.05:
                fails.append("std")
            if state == "idle" and dark_05 < 0.60:
                fails.append("idle_dark")
            if state == "drop" and p99 < 0.70:
                fails.append("drop_p99")
            if state == "drop" and clip_99 >= 0.03:
                fails.append("drop_clip")
            if v_std < 0.06:
                fails.append("vStd")
            if v_span < 0.25:
                fails.append("vSpan")
            if add_clip_delta >= 0.05:
                fails.append("addClip")
            if lk_leak >= 0.01:
                fails.append("lkLeak")

            ok = len(fails) == 0
            if not ok:
                all_pass = False
                concept_metrics["pass"] = False

            status = "PASS" if ok else f"FAIL({','.join(fails)})"
            print(
                f"{concept:<18} {state:<6} {b_im.size[0]}x{b_im.size[1]:<5} "
                f"{p1:6.4f} {p5:6.4f} {p99:6.3f} {std:6.3f} "
                f"{dark_05*100:5.1f}% {clip_99*100:5.2f}% {v_std:6.3f} {v_span:6.3f} "
                f"{add_clip_delta*100:5.2f}% {lk_leak*100:5.2f}% "
                f"{hue_spread:5.1f} {c95:5.3f} {fft_macro:6.2f} {sobel_vh:5.2f} {status}"
            )

            concept_metrics["frames"][state] = {
                "size": list(b_im.size),
                "p1": round(p1, 5),
                "p5": round(p5, 5),
                "p50": round(p50, 5),
                "p95": round(p95, 5),
                "p99": round(p99, 5),
                "std": round(std, 4),
                "darkFracLt005": round(dark_05, 4),
                "clipFracGe099": round(clip_99, 5),
                "value240Std": round(v_std, 4),
                "value240Span": round(v_span, 4),
                "addClipDelta": round(add_clip_delta, 5),
                "lumaKeyBgLeak": round(lk_leak, 5),
                "oklchHueSpreadDeg": round(hue_spread, 1),
                "oklchP95Chroma": round(c95, 4),
                "fftMacroRatio": round(fft_macro, 3),
                "sobelVertHorizRatio": round(sobel_vh, 3),
                "pass": ok,
                "fails": fails,
            }

        # Inter-state L2 RMSE and 32-bin luminance histogram L1 deltas
        pairs = [("idle", "build"), ("build", "drop"), ("drop", "hero"), ("idle", "hero"), ("idle", "drop"), ("build", "hero")]
        delta_strs = []
        for a, b in pairs:
            if a not in beauty_y or b not in beauty_y:
                continue
            ya, yb = beauty_y[a][::2, ::2], beauty_y[b][::2, ::2]
            l2 = float(np.sqrt(np.mean((ya - yb) ** 2)))
            ha, _ = np.histogram(ya, bins=32, range=(0.0, 1.0), density=False)
            hb, _ = np.histogram(yb, bins=32, range=(0.0, 1.0), density=False)
            h_l1 = float(np.abs(ha / ha.sum() - hb / hb.sum()).sum() * 0.5)
            non_triv = l2 >= 0.03 or h_l1 >= 0.08
            if not non_triv:
                all_pass = False
                concept_metrics["pass"] = False
            concept_metrics["deltas"][f"{a}_vs_{b}"] = {"l2": round(l2, 4), "histL1": round(h_l1, 4), "pass": non_triv}
            delta_strs.append(f"{a}-{b}:L2={l2:.3f}/H={h_l1:.3f}{'' if non_triv else '[FAIL]'}")
        print(f"  State deltas ({concept}): " + "  ".join(delta_strs))

        # Assemble 480 px-tile contact sheet (4 cols x 3 rows = 1920x810)
        # Row 1: 4 beauty states
        # Row 2: 4 pre-bloom 240px-upscaled value states
        # Row 3: Planet additive & luma key composites of hero and drop
        if len(beauty_rgb) == 4 and len(value_240) == 4:
            TW, TH = 480, 270
            sheet = Image.new("RGB", (TW * 4, TH * 3), (0, 0, 0))
            draw = ImageDraw.Draw(sheet)
            for idx, st in enumerate(STATES):
                sheet.paste(to_tile(beauty_rgb[st], TW, TH, Image.LANCZOS), (idx * TW, 0))
                draw_label(draw, idx * TW, 0, f"{concept} | {st} (beauty)")

                # Upscale 240x135 value pass to 480x270 with BILINEAR so 240px resolution is authentic
                sheet.paste(to_tile(value_240[st], TW, TH, Image.BILINEAR), (idx * TW, TH))
                draw_label(draw, idx * TW, TH, f"{st} (240px pre-bloom value)")

            row3_items = [
                (np.clip(planet_rgb + beauty_rgb["hero"], 0.0, 1.0), f"hero + Planet ({'synth ' if is_synth else ''}additive)"),
                (np.clip(planet_rgb + beauty_rgb["drop"], 0.0, 1.0), f"drop + Planet ({'synth ' if is_synth else ''}additive)"),
                (luma_key_composite(beauty_rgb["hero"], planet_rgb, 0.04), f"hero / Planet ({'synth ' if is_synth else ''}luma key 0.04)"),
                (luma_key_composite(beauty_rgb["drop"], planet_rgb, 0.04), f"drop / Planet ({'synth ' if is_synth else ''}luma key 0.04)"),
            ]
            for idx, (comp, lbl) in enumerate(row3_items):
                sheet.paste(to_tile(comp, TW, TH, Image.LANCZOS), (idx * TW, TH * 2))
                draw_label(draw, idx * TW, TH * 2, lbl)

            sheet_path = OUT_DIR / f"sheet_{concept}.png"
            sheet.save(sheet_path)
            concept_metrics["sheet"] = str(sheet_path.relative_to(THREE_DIR.parent))

        summary["concepts"][concept] = concept_metrics
        print()

    (OUT_DIR / "check_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("OVERALL:", "PASS" if all_pass else "FAIL")
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
