"""Pixel telemetry and 480 px control-strip contact sheets for Gravity Lattice.

Reads stills captured by tools/capture_controls.mjs from out/controls/ and verifies:
  1. Mid-fader pixel deltas (0.0 / 0.25 / 0.5 / 0.75 / 1.0) for glow, beat, bass, and hue.
  2. Post-tonemap cobalt OKLCH hue (245..285 deg) at both glow=0 and glow=1 across hue 0..1.
  3. Stone OKLCH chroma (neutralP50C <= 0.025, neutralP90C <= 0.032) across all hue and glow states.
  4. Peak, P99 luminance, and clip fraction on beat, strobe peak, and stacked high drive.
  5. Cam 3 glow-edge gate (C6) under stacked high drive (glow=1, beat=1, bass=1, hue=0/1, +/- strobe).
  6. Writes 480 px contact sheets: out/sheet_controls.png and out/sheet_stress.png.

Usage:
    python3 three/scenes/gravity_lattice/tools/check_controls.py
"""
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import (  # noqa: E402
    OUT_DIR,
    audit_cam3_glow_edges_frame,
    draw_label,
    load_rgb,
    luma,
    oklch_audit,
    to_tile,
)

CTRL_DIR = OUT_DIR / "controls"
SWEEP_ROWS = ["glow", "beat", "bass", "hue"]
SWEEP_VALS = [0.0, 0.25, 0.5, 0.75, 1.0]


def rgb_delta_stats(a, b):
    """320x180 RGB delta metrics matching kit_cdp.py (0..255 scale)."""
    im_a = Image.fromarray((a * 255.0).clip(0, 255).astype(np.uint8)).resize((320, 180), Image.LANCZOS)
    im_b = Image.fromarray((b * 255.0).clip(0, 255).astype(np.uint8)).resize((320, 180), Image.LANCZOS)
    aa = np.asarray(im_a, dtype=np.float32)
    bb = np.asarray(im_b, dtype=np.float32)
    diff = bb - aa
    adiff = np.abs(diff)
    mad = float(np.max(adiff.mean(axis=(0, 1))))
    signed_bias = float(np.max(np.abs(diff.mean(axis=(0, 1)))))
    max_ch = np.max(adiff, axis=-1)
    changed_frac = float((max_ch > 6.0).mean())
    # 16x9 tile max delta
    tiles = max_ch.reshape(9, 20, 16, 20).mean(axis=(1, 3))
    max_tile = float(tiles.max())
    return {
        "mad": round(mad, 4),
        "max_tile_delta": round(max_tile, 4),
        "changed_frac": round(changed_frac, 5),
        "max_signed_bias": round(signed_bias, 4),
    }


def frame_luma_stats(rgb):
    y = luma(rgb)
    return {
        "meanY": round(float(y.mean()), 5),
        "p99": round(float(np.percentile(y, 99)), 4),
        "peakY": round(float(y.max()), 4),
        "clipFrac": round(float((y >= 0.99).mean()), 5),
        "whiteFlashFrac": round(float((y >= 0.92).mean()), 5),
        "darkFracLt005": round(float((y < 0.05).mean()), 4),
    }


def main():
    if not CTRL_DIR.exists():
        print(f"ERROR: {CTRL_DIR} missing; run tools/capture_controls.mjs first")
        sys.exit(1)

    all_pass = True
    report = {"sweeps": {}, "oklchGlowExtremes": {}, "stress": {}, "cam3StressGlowEdges": {}, "pass": True}
    cache = {}

    def get_img(name):
        if name not in cache:
            _, arr = load_rgb(CTRL_DIR / f"{name}.png")
            cache[name] = arr
        return cache[name]

    # 1. Mid-fader progression sweeps (0.0 / 0.25 / 0.5 / 0.75 / 1.0)
    print("=== MID-FADER PIXEL DELTAS (0.0 / 0.25 / 0.5 / 0.75 / 1.0) ===")
    for row in SWEEP_ROWS:
        imgs = [get_img(f"sweep_{row}_{int(round(v * 100)):03d}") for v in SWEEP_VALS]
        d_0_05 = rgb_delta_stats(imgs[0], imgs[2])
        d_05_1 = rgb_delta_stats(imgs[2], imgs[4])
        d_0_1 = rgb_delta_stats(imgs[0], imgs[4])
        adj = [rgb_delta_stats(imgs[i], imgs[i + 1]) for i in range(4)]
        # Verify visible progression in BOTH halves (0->0.5 and 0.5->1.0) and every adjacent step.
        step_ok = all(
            (s["mad"] >= 0.35 or s["max_tile_delta"] >= 4.0 or s["max_signed_bias"] >= 0.35)
            for s in adj
        )
        half_ok = (
            (d_0_05["mad"] >= 0.6 or d_0_05["max_signed_bias"] >= 0.5 or d_0_05["max_tile_delta"] >= 6.0)
            and (d_05_1["mad"] >= 0.6 or d_05_1["max_signed_bias"] >= 0.5 or d_05_1["max_tile_delta"] >= 6.0)
        )
        ok = step_ok and half_ok
        if not ok:
            all_pass = False
        report["sweeps"][row] = {
            "d_0_to_05": d_0_05,
            "d_05_to_10": d_05_1,
            "d_0_to_10": d_0_1,
            "adjacent": adj,
            "lumaByVal": [frame_luma_stats(im) for im in imgs],
            "pass": ok,
        }
        print(
            f"  {row:<5} 0->0.5(mad={d_0_05['mad']:5.2f},bias={d_0_05['max_signed_bias']:5.2f},tile={d_0_05['max_tile_delta']:5.1f}) "
            f"0.5->1(mad={d_05_1['mad']:5.2f},bias={d_05_1['max_signed_bias']:5.2f},tile={d_05_1['max_tile_delta']:5.1f}) "
            f"0->1(mad={d_0_1['mad']:5.2f},bias={d_0_1['max_signed_bias']:5.2f},tile={d_0_1['max_tile_delta']:5.1f}) "
            f"-> {'PASS' if ok else 'FAIL'}"
        )

    # 2. Post-tonemap OKLCH cobalt hue (245..285) and low stone chroma at glow=0 and glow=1
    print("\n=== POST-TONEMAP COBALT OKLCH HUE & STONE CHROMA (glow=0 and glow=1) ===")
    for g in (0, 1):
        hues = []
        g_ok = True
        entries = {}
        for h_val in (0.0, 0.5, 1.0):
            tag = f"oklch_g{g}_h{int(round(h_val * 100)):03d}"
            arr = get_img(tag)
            okl = oklch_audit(arr, luma(arr))
            hues.append(okl["meanHueDeg"])
            fails = []
            if okl["chromFrac"] > 0.0005:
                if not (245.0 <= okl["meanHueDeg"] <= 285.0):
                    fails.append(f"hue={okl['meanHueDeg']}")
                if okl["cyanFrac"] > 0.05 or okl["greenFrac"] > 0.02 or okl["magentaFrac"] > 0.02:
                    fails.append("offHueLeak")
            if okl["neutralP50C"] > 0.025 or okl["neutralP90C"] > 0.032:
                fails.append(f"stoneC={okl['neutralP50C']}/{okl['neutralP90C']}")
            ok = len(fails) == 0
            if not ok:
                g_ok = False
                all_pass = False
            entries[str(h_val)] = {**okl, "pass": ok, "fails": fails}
            print(
                f"  {tag:<14} hue={okl['meanHueDeg']:5.1f}deg spread={okl['hueSpreadDeg']:4.1f} "
                f"chrom={okl['chromFrac']*100:5.2f}% neuC(p50/p90)={okl['neutralP50C']:.4f}/{okl['neutralP90C']:.4f} "
                f"cy/gr/mg={okl['cyanFrac']*100:.1f}/{okl['greenFrac']*100:.1f}/{okl['magentaFrac']*100:.1f}% "
                f"-> {'PASS' if ok else 'FAIL(' + ','.join(fails) + ')'}"
            )
        mono_ok = (hues[1] > hues[0] + 4.0) and (hues[2] > hues[1] + 4.0)
        if not mono_ok:
            g_ok = False
            all_pass = False
            print(f"  glow={g} hue monotonic FAIL: {hues}")
        report["oklchGlowExtremes"][f"glow_{g}"] = {"hues": hues, "monotonic": mono_ok, "entries": entries, "pass": g_ok}

    # 3. Peak & P99 luminance on beat, strobe, and stacked high drive (no full-frame white flash)
    print("\n=== PEAK & P99 LUMINANCE HEADROOM (beat, strobe, stacked high drive) ===")
    stress_ids = [
        "stress_beat_peak",
        "stress_strobe_peak",
        "stress_stacked_h0",
        "stress_stacked_h1",
        "stress_stacked_strobe",
    ]
    for sid in stress_ids:
        arr = get_img(sid)
        ls = frame_luma_stats(arr)
        okl = oklch_audit(arr, luma(arr))
        fails = []
        if ls["p99"] > 0.92 or ls["clipFrac"] > 0.015 or ls["whiteFlashFrac"] >= 0.03:
            fails.append(f"whiteHeadroom(p99={ls['p99']},clip={ls['clipFrac']*100:.2f}%,wf={ls['whiteFlashFrac']*100:.2f}%)")
        if ls["darkFracLt005"] < 0.20:
            fails.append(f"chasmLift(dark={ls['darkFracLt005']*100:.1f}%)")
        if okl["chromFrac"] > 0.001 and not (245.0 <= okl["meanHueDeg"] <= 285.0):
            fails.append(f"hue={okl['meanHueDeg']}")
        if okl["neutralP50C"] > 0.025:
            fails.append(f"stoneC={okl['neutralP50C']}")
        ok = len(fails) == 0
        if not ok:
            all_pass = False
        report["stress"][sid] = {**ls, "oklch": okl, "pass": ok, "fails": fails}
        print(
            f"  {sid:<24} mean={ls['meanY']:.4f} p99={ls['p99']:.4f} peak={ls['peakY']:.4f} "
            f"clip={ls['clipFrac']*100:4.2f}% dark={ls['darkFracLt005']*100:4.1f}% "
            f"hue={okl['meanHueDeg']:5.1f}deg neuC50={okl['neutralP50C']:.4f} "
            f"-> {'PASS' if ok else 'FAIL(' + ','.join(fails) + ')'}"
        )

    # 4. Cam 3 glow-edge gate under stacked high drive
    print("\n=== CAM 3 GLOW-EDGE GATE UNDER STACKED HIGH DRIVE ===")
    cam3_ids = ["stress_cam3_stacked_h0", "stress_cam3_stacked_h1", "stress_cam3_stacked_strobe"]
    for cid in cam3_ids:
        arr = get_img(cid)
        edge = audit_cam3_glow_edges_frame(arr)
        ls = frame_luma_stats(arr)
        okl = oklch_audit(arr, luma(arr))
        ok = edge["pass"] and (ls["p99"] <= 0.92) and (ls["clipFrac"] <= 0.015) and (245.0 <= okl["meanHueDeg"] <= 285.0)
        if not ok:
            all_pass = False
        report["cam3StressGlowEdges"][cid] = {"glowEdges": edge, "luma": ls, "oklch": okl, "pass": ok}
        print(
            f"  {cid:<26} d1CE={edge['maxD1CE']:4.1f} d3CE={edge['maxD3CE']:4.1f} "
            f"hardPx={edge['hardStepPx']:2d} jump={max(edge['botContourJump'], edge['topContourJump']):2d} "
            f"kinks={edge['curvKinks']:2d} p99={ls['p99']:.3f} hue={okl['meanHueDeg']:5.1f}deg "
            f"-> {'PASS' if ok else 'FAIL(' + ','.join(edge['fails']) + ')'}"
        )

    # 5. Build 480 px contact sheets for visual inspection
    TW, TH = 480, 270
    sheet_c = Image.new("RGB", (TW * 5, TH * 4), (0, 0, 0))
    draw_c = ImageDraw.Draw(sheet_c)
    for r, row in enumerate(SWEEP_ROWS):
        for c, v in enumerate(SWEEP_VALS):
            tag = f"sweep_{row}_{int(round(v * 100)):03d}"
            sheet_c.paste(to_tile(get_img(tag), TW, TH), (c * TW, r * TH))
            draw_label(draw_c, c * TW, r * TH, f"{row} = {v:.2f}")
    sheet_c.save(OUT_DIR / "sheet_controls.png")

    stress_tiles = [
        ("oklch_g0_h000", "glow=0 hue=0.0"),
        ("oklch_g0_h050", "glow=0 hue=0.5"),
        ("oklch_g0_h100", "glow=0 hue=1.0"),
        ("oklch_g1_h000", "glow=1 hue=0.0"),
        ("oklch_g1_h050", "glow=1 hue=0.5"),
        ("oklch_g1_h100", "glow=1 hue=1.0"),
        ("stress_beat_peak", "beat=1 peak"),
        ("stress_strobe_peak", "strobe=1 peak"),
        ("stress_stacked_h0", "stacked hue=0"),
        ("stress_stacked_h1", "stacked hue=1"),
        ("stress_stacked_strobe", "stacked + strobe"),
        ("stress_cam3_stacked_h0", "cam3 stacked h=0"),
    ]
    sheet_st = Image.new("RGB", (TW * 4, TH * 3), (0, 0, 0))
    draw_st = ImageDraw.Draw(sheet_st)
    for idx, (tid, lbl) in enumerate(stress_tiles):
        c, r = idx % 4, idx // 4
        sheet_st.paste(to_tile(get_img(tid), TW, TH), (c * TW, r * TH))
        draw_label(draw_st, c * TW, r * TH, lbl)
    sheet_st.save(OUT_DIR / "sheet_stress.png")

    report["pass"] = all_pass
    (OUT_DIR / "controls_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\nCONTROLS TELEMETRY:", "PASS" if all_pass else "FAIL")
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
