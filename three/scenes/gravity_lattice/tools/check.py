"""Forensic quantitative checks and 480 px contact sheets for Gravity Lattice production build.

Usage:
    .venv/bin/python three/scenes/gravity_lattice/tools/check.py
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

SCENE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SCENE_DIR.parents[2]
OUT_DIR = SCENE_DIR / "out"
BEAUTY_DIR = OUT_DIR / "beauty"
VALUE_DIR = OUT_DIR / "value"
STRIP_DIR = OUT_DIR / "strip"

STATES = ["idle", "build", "drop", "drop4", "breakdown"]
CAMS = [0, 1, 2, 3]
LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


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
            "neutralP50C": 0.0,
            "neutralP90C": 0.0,
            "p95C": 0.0,
        }
    _, C, h = rgb_to_oklch(sub_rgb[lit])
    p95_c = float(np.percentile(C, 95))

    # Chromatic pixels (C > 0.035) represent cobalt datum & cobalt bounce; neutral <= 0.035 are stone/steel.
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

    return {
        "chromFrac": round(chrom_frac, 4),
        "meanHueDeg": round(mean_h, 1),
        "hueSpreadDeg": round(spread, 1),
        "cyanFrac": round(cyan_frac, 4),
        "greenFrac": round(green_frac, 4),
        "magentaFrac": round(magenta_frac, 4),
        "neutralP50C": round(neutral_p50_c, 4),
        "neutralP90C": round(neutral_p90_c, 4),
        "p95C": round(p95_c, 4),
    }


def load_planet_plates():
    """Load representative real Planet stills (read-only) across aurora, horizon, and swarm."""
    wanted = [
        REPO_ROOT / "three/scenes/planet/concepts/aurora/shots/build.png",
        REPO_ROOT / "three/scenes/planet/concepts/aurora/shots/drop.png",
        REPO_ROOT / "three/scenes/planet/concepts/horizon/shots/drop.png",
        REPO_ROOT / "three/scenes/planet/concepts/swarm/shots/drop.png",
    ]
    plates = []
    for p in wanted:
        if p.exists():
            im, arr = load_rgb(p)
            if im.size != (1920, 1080):
                im = im.resize((1920, 1080), Image.LANCZOS)
                arr = np.asarray(im, dtype=np.float32) / 255.0
            clip = float((luma(arr) >= 0.99).mean())
            plates.append((str(p.relative_to(REPO_ROOT)), arr, clip))
    if not plates:
        for p_str in sorted(glob.glob(str(REPO_ROOT / "three/scenes/planet/concepts/*/shots/*.png")))[:4]:
            p = Path(p_str)
            im, arr = load_rgb(p)
            if im.size != (1920, 1080):
                im = im.resize((1920, 1080), Image.LANCZOS)
                arr = np.asarray(im, dtype=np.float32) / 255.0
            plates.append((str(p.relative_to(REPO_ROOT)), arr, float((luma(arr) >= 0.99).mean())))
    return plates


def sobel_edges(y_img):
    """Downsampled 480x270 normalized Sobel gradient magnitude for exposure-invariant structural checks."""
    small = np.asarray(
        Image.fromarray((y_img * 255.0).clip(0, 255).astype(np.uint8)).resize((480, 270), Image.LANCZOS),
        dtype=np.float32,
    ) / 255.0
    # Normalize each frame by its p95 luma so pure brightness/exposure scaling cancels out!
    scale = max(float(np.percentile(small, 95)), 0.05)
    norm = np.clip(small / scale, 0.0, 2.0)
    gx = (
        -norm[:-2, :-2] + norm[:-2, 2:]
        - 2.0 * norm[1:-1, :-2] + 2.0 * norm[1:-1, 2:]
        - norm[2:, :-2] + norm[2:, 2:]
    )
    gy = (
        -norm[:-2, :-2] - 2.0 * norm[:-2, 1:-1] - norm[:-2, 2:]
        + norm[2:, :-2] + 2.0 * norm[2:, 1:-1] + norm[2:, 2:]
    )
    return norm, np.sqrt(gx * gx + gy * gy)


def spatial_structural_delta(val_a, val_b):
    """Exposure-normalized structural L2 and Sobel edge L1 delta between two value-pass frames."""
    na, ea = sobel_edges(val_a)
    nb, eb = sobel_edges(val_b)
    norm_l2 = float(np.sqrt(np.mean((na - nb) ** 2)))
    edge_l1 = float(np.mean(np.abs(ea - eb)))
    # Cosine distance of edge maps (0 = identical geometry even if scaled, >0 = real geometric movement!)
    denom = float(np.linalg.norm(ea) * np.linalg.norm(eb)) + 1e-8
    edge_cos_dist = 1.0 - float((ea * eb).sum() / denom)
    return {
        "normL2": round(norm_l2, 4),
        "edgeL1": round(edge_l1, 4),
        "edgeCosDist": round(edge_cos_dist, 4),
    }


def isolated_pixel_shimmer(y_prev, y_curr, y_next):
    """Detect 1-px temporal bevel flicker spikes in frame `y_curr` relative to spatial & temporal neighbors."""
    # Temporal ping-pong oscillation (bright spike in curr that is absent in BOTH prev and next).
    t_jump_prev = y_curr - y_prev
    t_jump_next = y_curr - y_next
    temp_spike = np.minimum(np.maximum(t_jump_prev, 0.0), np.maximum(t_jump_next, 0.0))

    # Spatial isolation: curr pixel stands far above its 8 immediate spatial neighbors (1-px firefly/shimmer).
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


def draw_label(draw, x, y, text):
    pad = 4
    w = len(text) * 6 + pad * 2
    draw.rectangle([x + 6, y + 6, x + 6 + w, y + 22], fill=(0, 0, 0))
    draw.text((x + 6 + pad, y + 8), text, fill=(235, 240, 255))


def to_tile(arr, tw=480, th=270):
    im = Image.fromarray((arr * 255.0).clip(0, 255).astype(np.uint8), mode="RGB")
    return im.resize((tw, th), Image.LANCZOS)


def luma_key_comp(col_rgb, planet_rgb, thresh=0.04):
    y = luma(col_rgb)
    alpha = np.clip((y - thresh) / 0.015, 0.0, 1.0)[..., None]
    return np.clip(col_rgb * alpha + planet_rgb * (1.0 - alpha), 0.0, 1.0)


def main():
    meta_path = OUT_DIR / "capture_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    plates = load_planet_plates()
    if not plates:
        print("ERROR: no real Planet stills found under three/scenes/planet/concepts/*/shots/*.png")
        sys.exit(1)

    print(f"Loaded {len(plates)} real Planet plates:")
    for name, _, clip in plates:
        print(f"  - {name} (base clip={clip*100:.2f}%)")
    print()

    all_pass = True
    report = {"frames": {}, "valueDeltas": {}, "strip": {}, "gpu": meta.get("gpu", {}), "pass": True}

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
            dark05 = float((b_y < 0.05).mean())
            clip = float((b_y >= 0.99).mean())

            # Value-pass neutrality check (R==G==B within 2/255).
            val_chroma_err = float(np.max(np.abs(v_arr[..., 0] - v_arr[..., 1]) + np.abs(v_arr[..., 1] - v_arr[..., 2])))

            oklch = oklch_audit(b_arr, b_y)

            # Worst-case additive clipping over real Planet plates.
            max_add_clip = 0.0
            for _, p_arr, p_clip in plates:
                add_y = luma(np.clip(p_arr + b_arr, 0.0, 1.0))
                added = max(0.0, float((add_y >= 0.99).mean()) - p_clip)
                if added > max_add_clip:
                    max_add_clip = added

            fails = []
            if b_im.size != (1920, 1080) or v_im.size != (1920, 1080):
                fails.append("size")
            if p1 > 0.0005:
                fails.append("p1>0")
            if p5 > 0.02:
                fails.append("p5>0.02")
            if clip > 0.01:
                fails.append("clip>1%")
            if max_add_clip >= 0.05:
                fails.append("addClip>=5%")
            if val_chroma_err > 0.02:
                fails.append("valNotGrey")
            if oklch["chromFrac"] > 0.001:
                # Hue distance around circle from 264 deg must stay <= 16 deg.
                dh = abs((oklch["meanHueDeg"] - 264.0 + 180.0) % 360.0 - 180.0)
                if dh > 16.0:
                    fails.append(f"hue({oklch['meanHueDeg']})")
                if oklch["cyanFrac"] > 0.05 or oklch["greenFrac"] > 0.02 or oklch["magentaFrac"] > 0.02:
                    fails.append("offHueLeak")
            if oklch["neutralP50C"] > 0.025:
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
                "darkFracLt005": round(dark05, 4),
                "clipFrac": round(clip, 5),
                "maxAddClipOverPlanet": round(max_add_clip, 5),
                "oklch": oklch,
                "valueGreyErr": round(val_chroma_err, 5),
                "pass": ok,
                "fails": fails,
            }

    # --- Structural/Edge Delta Across States in Value Pass ---
    print("\n=== VALUE-PASS STRUCTURAL / EDGE DELTAS (exposure-normalized) ===")
    state_pairs = [("idle", "build"), ("build", "drop"), ("idle", "drop"), ("drop", "drop4"), ("idle", "breakdown")]
    for cam in CAMS:
        cam_deltas = {}
        line_parts = []
        for a, b in state_pairs:
            ka, kb = f"{a}_cam{cam}", f"{b}_cam{cam}"
            if ka not in value_cache or kb not in value_cache:
                continue
            d = spatial_structural_delta(value_cache[ka], value_cache[kb])
            # Require real structural/edge change (not just exposure scaling).
            # Idle->build, build->drop, idle->drop must show substantial edge shift.
            min_cos = 0.04 if (a, b) in (("idle", "build"), ("build", "drop"), ("idle", "drop"), ("drop", "drop4")) else 0.02
            ok = d["edgeCosDist"] >= min_cos or d["edgeL1"] >= 0.03
            d["pass"] = ok
            if not ok:
                all_pass = False
            cam_deltas[f"{a}_vs_{b}"] = d
            line_parts.append(f"{a}-{b}:cos={d['edgeCosDist']:.3f}/eL1={d['edgeL1']:.3f}{'' if ok else '[FAIL]'}")
        report["valueDeltas"][f"cam{cam}"] = cam_deltas
        print(f"  cam{cam}: " + "  ".join(line_parts))

    # --- 12-Frame Drop Motion Strip Checks ---
    print("\n=== 12-FRAME DROP STRIP CHECKS ===")
    strip_files = sorted(STRIP_DIR.glob("drop_strip_*.png"))
    drop_edge_idx = meta.get("strip", {}).get("dropEdgeIndex", 2)
    strip_ys = []
    strip_rgbs = []
    strip_means = []
    strip_fails = []

    for idx, sf in enumerate(strip_files):
        im, arr = load_rgb(sf)
        y = luma(arr)
        strip_rgbs.append(arr)
        strip_ys.append(y)
        mean_y = float(y.mean())
        p1 = float(np.percentile(y, 1))
        p5 = float(np.percentile(y, 5))
        clip = float((y >= 0.99).mean())
        strip_means.append(mean_y)
        if p1 > 0.0005 or p5 > 0.02 or clip > 0.01:
            strip_fails.append(f"f{idx:02d}(p1={p1:.4f},p5={p5:.4f},clip={clip*100:.2f}%)")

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

    max_shimmer_frac = 0.0
    max_shimmer_px = 0
    for i in range(1, len(strip_ys) - 1):
        frac, cnt = isolated_pixel_shimmer(strip_ys[i - 1], strip_ys[i], strip_ys[i + 1])
        if frac > max_shimmer_frac:
            max_shimmer_frac = frac
            max_shimmer_px = cnt
        if frac > 0.0005:  # > 0.05% isolated 1-px bevel flicker spikes
            strip_fails.append(f"shimmer(f{i:02d}={frac*100:.4f}%/{cnt}px)")

    strip_ok = len(strip_files) == 12 and len(strip_fails) == 0
    if not strip_ok:
        all_pass = False
    report["strip"] = {
        "frameCount": len(strip_files),
        "dropEdgeIndex": drop_edge_idx,
        "dropEdgeLumaJump": round(edge_jump, 4),
        "maxNonEdgeLumaJump": round(max_non_edge_jump, 4),
        "maxIsolatedShimmerFrac": round(max_shimmer_frac, 6),
        "maxIsolatedShimmerPx": max_shimmer_px,
        "pass": strip_ok,
        "fails": strip_fails,
    }
    print(
        f"  frames={len(strip_files)} edgeJump={edge_jump:.4f} maxNonEdgeJump={max_non_edge_jump:.4f} "
        f"maxShimmer={max_shimmer_frac*100:.5f}% ({max_shimmer_px} px) -> {'PASS' if strip_ok else 'FAIL ' + str(strip_fails)}"
    )

    # --- Build 480 px Contact Sheets ---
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
        sheet_s = Image.new("RGB", (TW * 4, TH * 3), (0, 0, 0))
        draw_s = ImageDraw.Draw(sheet_s)
        for i, arr in enumerate(strip_rgbs):
            c, r = i % 4, i // 4
            sheet_s.paste(to_tile(arr, TW, TH), (c * TW, r * TH))
            tag = " [DROP]" if i == drop_edge_idx else ""
            draw_label(draw_s, c * TW, r * TH, f"strip {i:02d} (t={i*0.25-0.50:+.2f}s){tag}")
        sheet_s.save(OUT_DIR / "sheet_strip.png")

    # Planet mix contact sheet (additive & luma key over real Planet aurora/horizon/swarm).
    if "drop_cam0" in beauty_cache and "build_cam0" in beauty_cache and len(plates) >= 2:
        sheet_p = Image.new("RGB", (TW * 4, TH * 2), (0, 0, 0))
        draw_p = ImageDraw.Draw(sheet_p)
        mix_items = [
            (np.clip(plates[0][1] + beauty_cache["build_cam0"], 0.0, 1.0), "build_cam0 + aurora (add)"),
            (np.clip(plates[1][1] + beauty_cache["drop_cam0"], 0.0, 1.0), "drop_cam0 + aurora_drop (add)"),
            (np.clip(plates[min(2, len(plates)-1)][1] + beauty_cache["drop_cam2"], 0.0, 1.0), "drop_cam2 + horizon (add)"),
            (np.clip(plates[min(3, len(plates)-1)][1] + beauty_cache["drop_cam3"], 0.0, 1.0), "drop_cam3 + swarm (add)"),
            (luma_key_comp(beauty_cache["build_cam0"], plates[0][1]), "build_cam0 / aurora (luma 0.04)"),
            (luma_key_comp(beauty_cache["drop_cam0"], plates[1][1]), "drop_cam0 / aurora_drop (luma 0.04)"),
            (luma_key_comp(beauty_cache["drop_cam2"], plates[min(2, len(plates)-1)][1]), "drop_cam2 / horizon (luma 0.04)"),
            (luma_key_comp(beauty_cache["drop_cam3"], plates[min(3, len(plates)-1)][1]), "drop_cam3 / swarm (luma 0.04)"),
        ]
        for idx, (img_arr, lbl) in enumerate(mix_items):
            c, r = idx % 4, idx // 4
            sheet_p.paste(to_tile(img_arr, TW, TH), (c * TW, r * TH))
            draw_label(draw_p, c * TW, r * TH, lbl)
        sheet_p.save(OUT_DIR / "sheet_planet_mix.png")

    # GPU telemetry summary check (non-blocking warning if loaded machine, assert webgpu + zero errors).
    if meta:
        g = meta.get("gpu", {})
        print("\n=== GPU TELEMETRY ===")
        print(
            f"  backend={meta.get('backend')} scale={g.get('scale')} errors={len(meta.get('errors', []))} "
            f"scene_ms: median={g.get('sceneMedianMs')} p95={g.get('sceneP95Ms')} "
            f"firstDrop={g.get('firstDropSceneMs')} firstCut={g.get('firstCutSceneMs')} "
            f"(total median={g.get('totalMedianMs')} p95={g.get('totalP95Ms')})"
        )
        if meta.get("backend") != "webgpu" or len(meta.get("errors", [])) > 0:
            all_pass = False

    report["pass"] = all_pass
    (OUT_DIR / "check_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\nOVERALL:", "PASS" if all_pass else "FAIL")
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
