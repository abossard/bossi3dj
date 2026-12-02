"""Lookdev, quality/temporal, shutter, and DoF wedges for Robot A in vork 0.6.3.

Run:
    nice -n 5 .venv/bin/python -m robot.vork.wedges --stage lookdev
    nice -n 5 .venv/bin/python -m robot.vork.wedges --stage quality
    nice -n 5 .venv/bin/python -m robot.vork.wedges --stage shutter
    nice -n 5 .venv/bin/python -m robot.vork.wedges --stage dof
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw
from vork import Session

from . import encode, exr_io, magic_composite as mc, scene_builder

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WEDGE_DIR = os.path.join(REPO, "robot", "build", "probe", "vork", "wedges")
PKG_DIR = os.path.join(REPO, "robot", "package", "v1")
CD_SRC = os.path.join(REPO, "robot", "build", "probe", "gltf", "pkg", "clip_data")


def _grab_backdrop(name: str, angle: str) -> np.ndarray:
    path = os.path.join(PKG_DIR, "backdrop", name, angle + ".mov")
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(1080, 1920, 3).astype(np.float32) / 255.0


def _make_tile(rgb01: np.ndarray, label: str, width: int = 480) -> Image.Image:
    h, w = rgb01.shape[:2]
    out_h = int(round(h * width / w))
    im = Image.fromarray(np.round(np.clip(rgb01, 0.0, 1.0) * 255.0).astype(np.uint8))
    im = im.resize((width, out_h), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(im)
    draw.rectangle([0, 0, width, 20], fill=(12, 12, 14))
    draw.text((6, 4), label, fill=(240, 235, 225))
    return im


def _save_grid(tiles: list[Image.Image], cols: int, out_path: str) -> None:
    if not tiles:
        return
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    canvas = Image.new("RGB", (tw * cols, th * rows), (8, 8, 10))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        canvas.paste(t, (c * tw, r * th))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.save(out_path)


def _measure_frame_look(exr_data: dict, angle: str, cd_entry: dict, *, exposure: float = 0.0,
                        atmosphere: dict | None = None, shadow_noise_floor: float = 0.005) -> tuple[dict, np.ndarray, np.ndarray]:
    rgb_srgb, a_clean = encode.beauty_reference_rgba16(exr_data, exposure=exposure, atmosphere=atmosphere)
    rgba8 = encode.dither_quantize_rgba8(rgb_srgb, a_clean, frame_index=0)
    bt = rgba8.astype(np.float32) / 255.0
    sh = encode.process_shadow_catcher(
        exr_data["shadow_catcher.R"], exr_data["shadow_catcher.G"], exr_data["shadow_catcher.B"],
        noise_floor=shadow_noise_floor,
    )

    solid = rgba8[..., 3] == 255
    bg = rgba8[..., 3] == 0
    rgb_sol = bt[solid, :3]
    luma_sol = 0.2126 * rgb_sol[:, 0] + 0.7152 * rgb_sol[:, 1] + 0.0722 * rgb_sol[:, 2]

    # Sample visor region around eye_l / eye_r from Clip Data
    h, w = rgba8.shape[:2]
    el = cd_entry["eye_l"]
    er = cd_entry["eye_r"]
    vx0 = max(0, int(min(el[0], er[0]) * w) - 18)
    vx1 = min(w, int(max(el[0], er[0]) * w) + 18)
    vy0 = max(0, int(min(el[1], er[1]) * h) - 12)
    vy1 = min(h, int(max(el[1], er[1]) * h) + 12)
    visor_patch = bt[vy0:vy1, vx0:vx1, :3]
    # Visor emission has strong warm R-B chroma
    v_warm = (visor_patch[..., 0] - visor_patch[..., 2]) > 0.25
    visor_stats = None
    if v_warm.any():
        vp = visor_patch[v_warm]
        vp_top = vp[np.argsort(vp[:, 0])[-max(1, len(vp) // 4):]]
        visor_stats = {
            "px": int(v_warm.sum()),
            "raw_top25_rgb": [round(float(x), 4) for x in vp_top.mean(axis=0)],
            "after_mask_sq_rgb": [round(float(x), 4) for x in (vp_top ** 2).mean(axis=0)],
        }

    # Raw shadow catcher stats (before noise floor snap)
    sc_raw = (0.2126 * exr_data["shadow_catcher.R"] + 0.7152 * exr_data["shadow_catcher.G"] + 0.0722 * exr_data["shadow_catcher.B"])
    # Unshadowed catcher strip (far bottom-right corner on floor, clear of Android's shadow cast toward -X/-Z)
    unsh_corner = np.zeros((h, w), dtype=bool)
    unsh_corner[int(h * 0.85):int(h * 0.96), w - 280:w - 40] = True
    unsh_corner &= bg

    # Magic composite replica checks over greeble_01 (clean & drop_grade)
    bd_g = _grab_backdrop("greeble_01", angle)
    comp_clean = mc.composite_robot_magic(bd_g, sh, bt, mask_mode="actual")
    comp_drop = mc.apply_effect_chain(comp_clean, preset="drop_grade")

    # Covered solid pixels after Magic actual Mask.fs + drop_grade
    drop_sol = comp_drop[solid, :3]
    drop_luma = 0.2126 * drop_sol[:, 0] + 0.7152 * drop_sol[:, 1] + 0.0722 * drop_sol[:, 2]
    # Clipped channels > 252/255 excluding top 2% speculars/visor
    clipped_pct = float((drop_sol.max(axis=-1) > 252.0 / 255.0).mean() * 100.0)
    # Dark/lit-metal lower percentile (p5 on covered Android solid pixels after drop_grade)
    # Also measure lit-metal specifically (lower half of covered luma, representing dark gunmetal/joints!)
    lit_metal_mask = luma_sol < np.percentile(luma_sol, 40.0)
    lm_drop_luma = drop_luma[lit_metal_mask]
    lm_clean_luma = (0.2126 * comp_clean[solid, 0] + 0.7152 * comp_clean[solid, 1] + 0.0722 * comp_clean[solid, 2])[lit_metal_mask]

    unsh_bg = bg & (sh == 1.0)
    drift_255 = float(np.abs(comp_clean[unsh_bg, :3] - bd_g[unsh_bg]).max() * 255.0) if unsh_bg.any() else 0.0

    # Chromaticity mean (r, g, b normalized by R+G+B) on solid Android
    mean_rgb = rgb_sol.mean(axis=0)
    chroma = mean_rgb / max(float(mean_rgb.sum()), 1e-6)

    stats = {
        "solid_px": int(solid.sum()),
        "bg_rgb_max": int(rgba8[bg, :3].max()) if bg.any() else 0,
        "raw_luma_pcts": [round(float(x), 4) for x in np.percentile(luma_sol, [1, 5, 50, 95, 99])],
        "raw_mean_rgb": [round(float(x), 4) for x in mean_rgb],
        "raw_chroma": [round(float(x), 4) for x in chroma],
        "clean_magic_luma_pcts": [round(float(x), 4) for x in np.percentile(
            0.2126 * comp_clean[solid, 0] + 0.7152 * comp_clean[solid, 1] + 0.0722 * comp_clean[solid, 2],
            [1, 5, 50, 95, 99],
        )],
        "drop_magic_luma_pcts_255": [round(float(x * 255.0), 2) for x in np.percentile(drop_luma, [1, 5, 50, 95, 99])],
        "drop_clipped_gt252_pct": round(clipped_pct, 3),
        "lit_metal_p5_clean_255": round(float(np.percentile(lm_clean_luma, 5) * 255.0), 2),
        "lit_metal_p5_drop_255": round(float(np.percentile(lm_drop_luma, 5) * 255.0), 2),
        "unsh_backdrop_drift_255": round(drift_255, 4),
        "visor": visor_stats,
        "shadow_raw_corner_min_max_std": [
            round(float(sc_raw[unsh_corner].min()), 5),
            round(float(sc_raw[unsh_corner].max()), 5),
            round(float(sc_raw[unsh_corner].std()), 5),
        ] if unsh_corner.any() else None,
        "shadow_proc_min": round(float(sh.min()), 4),
        "shadow_proc_pct_lt_1": round(float((sh < 0.999).mean() * 100.0), 3),
    }
    return stats, comp_clean[..., :3], comp_drop[..., :3]


def run_lookdev(look_override: dict | None = None, atm_override: dict | None = None, tag: str = "lookdev"):
    os.makedirs(WEDGE_DIR, exist_ok=True)
    out = {"tag": tag, "look": dict(scene_builder.DEFAULT_LOOK, **(look_override or {})),
           "atmosphere": dict(encode.DEFAULT_ATMOSPHERE, **(atm_override or {})), "angles": {}}
    tiles = []

    with Session() as sess:
        head_track = scene_builder.query_head_track(sess, scene_builder.DEFAULT_GLB, "mocap_uppercut_jab", 116)
        for angle in ("front", "side"):
            cd = json.load(open(os.path.join(CD_SRC, f"mocap_uppercut_jab__{angle}.json")))
            # Render WITH lookdev chrome & 18% grey spheres
            sc_sp = scene_builder.build_robot_scene(
                anim_name="mocap_uppercut_jab", angle=angle, n_frames=116,
                head_track=head_track, shutter=0.0, include_lookdev_spheres=True, look=look_override,
            )
            sess.open(sc_sp, base=REPO)
            pat_sp = os.path.join(WEDGE_DIR, f"{tag}_spheres_{angle}_%06d.exr")
            t0 = time.perf_counter()
            sess.render(pat_sp, frame_start=0, frame_end=0, profile="std/path",
                        set={"samples": 64, "denoise": True, "seed": 42},
                        channels=["color", "depth", "shadow_catcher"])
            dt_sp = time.perf_counter() - t0
            exr_sp, _ = exr_io.read_exr(os.path.join(WEDGE_DIR, f"{tag}_spheres_{angle}_000000.exr"))
            rgb_sp, a_sp = encode.beauty_reference_rgba16(
                exr_sp, exposure=out["look"]["exposure"], atmosphere=atm_override
            )
            rgba8_sp = encode.dither_quantize_rgba8(rgb_sp, a_sp, frame_index=0).astype(np.float32) / 255.0
            sh_sp = encode.process_shadow_catcher(exr_sp["shadow_catcher.R"], exr_sp["shadow_catcher.G"], exr_sp["shadow_catcher.B"])
            bd_g = _grab_backdrop("greeble_01", angle)
            comp_sp_clean = mc.composite_robot_magic(bd_g, sh_sp, rgba8_sp, mask_mode="actual")[..., :3]
            comp_sp_drop = mc.apply_effect_chain(mc.composite_robot_magic(bd_g, sh_sp, rgba8_sp, mask_mode="actual"), preset="drop_grade")[..., :3]

            # Render WITHOUT spheres on frame 0 (clean Android metrics for cross-Angle consistency!)
            sc = scene_builder.build_robot_scene(
                anim_name="mocap_uppercut_jab", angle=angle, n_frames=116,
                head_track=head_track, shutter=0.0, include_lookdev_spheres=False, look=look_override,
            )
            sess.open(sc, base=REPO)
            pat = os.path.join(WEDGE_DIR, f"{tag}_clean_{angle}_%06d.exr")
            t1 = time.perf_counter()
            sess.render(pat, frame_start=0, frame_end=0, profile="std/path",
                        set={"samples": 64, "denoise": True, "seed": 42},
                        channels=["color", "depth", "shadow_catcher"])
            dt = time.perf_counter() - t1
            exr_d, _ = exr_io.read_exr(os.path.join(WEDGE_DIR, f"{tag}_clean_{angle}_000000.exr"))
            stats, comp_clean, comp_drop = _measure_frame_look(
                exr_d, angle, cd["frames"][0], exposure=out["look"]["exposure"], atmosphere=atm_override
            )
            stats["wall_s_spheres"] = round(dt_sp, 3)
            stats["wall_s_clean"] = round(dt, 3)
            # Measure lookdev spheres (pixels solid in spheres render, empty in clean Android render)
            sp_only = (a_sp > 0.95) & (exr_d["A"] < 0.05)
            if sp_only.any():
                ys_s, xs_s = np.nonzero(sp_only)
                x_mid = float(np.median(xs_s))
                # Left sphere is grey18 on front, right sphere is grey18 on side; measure both halves
                left_m = sp_only & (np.arange(1920)[None, :] < x_mid)
                right_m = sp_only & (np.arange(1920)[None, :] >= x_mid)
                g_m, c_m = (left_m, right_m) if angle == "front" else (right_m, left_m)
                g_rgb = rgba8_sp[g_m, :3]
                c_rgb = rgba8_sp[c_m, :3]
                g_luma = 0.2126 * g_rgb[:, 0] + 0.7152 * g_rgb[:, 1] + 0.0722 * g_rgb[:, 2]
                c_luma = 0.2126 * c_rgb[:, 0] + 0.7152 * c_rgb[:, 1] + 0.0722 * c_rgb[:, 2]
                stats["grey18_sphere_luma_p50_p95"] = [round(float(np.percentile(g_luma, 50)), 4), round(float(np.percentile(g_luma, 95)), 4)]
                stats["grey18_sphere_after_mask_p50"] = round(float(np.percentile(g_luma ** 2, 50)), 4)
                stats["chrome_sphere_luma_p5_p50_p95"] = [round(float(x), 4) for x in np.percentile(c_luma, [5, 50, 95])]
            out["angles"][angle] = stats

            # Also build clean beauty on dark grey (straight_over) vs Magic actual clean vs Magic drop_grade
            dark_bg = np.full((1080, 1920, 3), 0.125, dtype=np.float32)
            bt_clean = encode.dither_quantize_rgba8(*encode.beauty_reference_rgba16(
                exr_d, exposure=out["look"]["exposure"], atmosphere=atm_override), frame_index=0).astype(np.float32) / 255.0
            raw_over = mc.composite_robot_magic(dark_bg, np.ones((1080, 1920), dtype=np.float32), bt_clean, mask_mode="straight_over")[..., :3]
            tiles.extend([
                _make_tile(comp_sp_clean, f"{angle} spheres + greeble_01 (Magic clean)"),
                _make_tile(comp_sp_drop, f"{angle} spheres + greeble_01 (Magic drop)"),
                _make_tile(raw_over, f"{angle} raw beauty over #202020"),
                _make_tile(comp_drop, f"{angle} clean Android + greeble_01 (drop)"),
            ])

    # Cross-Angle delta
    f_st, s_st = out["angles"]["front"], out["angles"]["side"]
    out["cross_angle_delta"] = {
        "raw_luma_p50_diff": round(abs(f_st["raw_luma_pcts"][2] - s_st["raw_luma_pcts"][2]), 4),
        "magic_clean_luma_p50_diff": round(abs(f_st["clean_magic_luma_pcts"][2] - s_st["clean_magic_luma_pcts"][2]), 4),
        "raw_chroma_l1_diff": round(sum(abs(a - b) for a, b in zip(f_st["raw_chroma"], s_st["raw_chroma"])), 4),
    }
    sheet_path = os.path.join(WEDGE_DIR, f"{tag}_sheet.png")
    _save_grid(tiles, 4, sheet_path)
    out["sheet"] = sheet_path
    rep_path = os.path.join(WEDGE_DIR, f"{tag}_report.json")
    with open(rep_path, "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    return out


def run_quality_wedge(look_override: dict | None = None, atm_override: dict | None = None):
    """Wedge std/final vs std/path and sample counts on 3 anchors (f=0, 34, 87) + 6-frame temporal window (f=0..5)."""
    os.makedirs(WEDGE_DIR, exist_ok=True)
    anchors = [0, 34, 87]
    temp_frames = list(range(6))
    exposure = float((look_override or {}).get("exposure", scene_builder.DEFAULT_LOOK["exposure"]))

    cd_front = json.load(open(os.path.join(CD_SRC, "mocap_uppercut_jab__front.json")))
    # Stationary planted foot ROI on front frames 0..5 (around foot_l and foot_r)
    f0 = cd_front["frames"][0]
    fl_x, fl_y = int(f0["foot_l"][0] * 1920), int(f0["foot_l"][1] * 1080)
    fr_x, fr_y = int(f0["foot_r"][0] * 1920), int(f0["foot_r"][1] * 1080)
    rois = [
        (max(0, fl_y - 70), min(1080, fl_y + 30), max(0, fl_x - 70), min(1920, fl_x + 70)),
        (max(0, fr_y - 70), min(1080, fr_y + 30), max(0, fr_x - 70), min(1920, fr_x + 70)),
    ]

    candidates = [
        ("std/final", 16),
        ("std/final", 32),
        ("std/final", 64),
        ("std/path", 32),
        ("std/path", 64),
        ("std/path", 128),
    ]
    report = {"anchors": anchors, "temporal_window": temp_frames, "reference": "std/path@256", "rows": []}

    with Session() as sess:
        head_track = scene_builder.query_head_track(sess, scene_builder.DEFAULT_GLB, "mocap_uppercut_jab", 116)
        sc = scene_builder.build_robot_scene(
            anim_name="mocap_uppercut_jab", angle="front", n_frames=116,
            head_track=head_track, shutter=0.20, look=look_override,
        )
        sess.open(sc, base=REPO)

        # Render high-sample reference on the 3 anchor frames
        ref_imgs = {}
        ref_t = 0.0
        for f in anchors:
            pat = os.path.join(WEDGE_DIR, f"qref_f{f:03d}_%06d.exr")
            t0 = time.perf_counter()
            sess.render(pat, frame_start=f, frame_end=f, profile="std/path",
                        set={"samples": 256, "denoise": True, "seed": 99},
                        channels=["color", "depth", "shadow_catcher"])
            ref_t += time.perf_counter() - t0
            exr_d, _ = exr_io.read_exr(os.path.join(WEDGE_DIR, f"qref_f{f:03d}_{f:06d}.exr"))
            rgb, a = encode.beauty_reference_rgba16(exr_d, exposure=exposure, atmosphere=atm_override)
            ref_imgs[f] = (rgb, a)
        report["ref_s_per_frame"] = round(ref_t / len(anchors), 3)

        for profile, samples in candidates:
            tag = f"{profile.replace('/', '_')}_{samples}"
            # 1. Anchor frames
            anchor_t = 0.0
            anchor_mads, anchor_p95s, sc_stds = [], [], []
            for f in anchors:
                pat = os.path.join(WEDGE_DIR, f"q_{tag}_a{f:03d}_%06d.exr")
                t0 = time.perf_counter()
                sess.render(pat, frame_start=f, frame_end=f, profile=profile,
                            set={"samples": samples, "denoise": True, "seed": 42},
                            channels=["color", "depth", "shadow_catcher"])
                anchor_t += time.perf_counter() - t0
                exr_d, _ = exr_io.read_exr(os.path.join(WEDGE_DIR, f"q_{tag}_a{f:03d}_{f:06d}.exr"))
                rgb, a = encode.beauty_reference_rgba16(exr_d, exposure=exposure, atmosphere=atm_override)
                ref_rgb, ref_a = ref_imgs[f]
                cov = (a > 0.5) & (ref_a > 0.5)
                diff = np.abs(rgb[cov] - ref_rgb[cov]) * 255.0
                anchor_mads.append(float(diff.mean()))
                anchor_p95s.append(float(np.percentile(diff, 95)))
                sc_l = 0.2126 * exr_d["shadow_catcher.R"] + 0.7152 * exr_d["shadow_catcher.G"] + 0.0722 * exr_d["shadow_catcher.B"]
                unsh = (a == 0) & (np.arange(1080)[:, None] > 920) & (np.arange(1920)[None, :] < 260)
                sc_stds.append(float(sc_l[unsh].std()))

            # 2. 6-frame temporal window (f=0..5)
            pat_t = os.path.join(WEDGE_DIR, f"q_{tag}_win_%06d.exr")
            t0 = time.perf_counter()
            sess.render(pat_t, frame_start=0, frame_end=5, profile=profile,
                        set={"samples": samples, "denoise": True, "seed": 42},
                        channels=["color", "depth", "shadow_catcher"])
            win_t = time.perf_counter() - t0

            win_imgs = []
            win_masks = []
            for f in temp_frames:
                exr_d, _ = exr_io.read_exr(os.path.join(WEDGE_DIR, f"q_{tag}_win_{f:06d}.exr"))
                rgb, a = encode.beauty_reference_rgba16(exr_d, exposure=exposure, atmosphere=atm_override)
                rgba8 = encode.dither_quantize_rgba8(rgb, a, frame_index=f)
                win_imgs.append(rgba8[..., :3].astype(np.float32))
                win_masks.append(rgba8[..., 3] == 255)

            # Stationary-limb local MAD inside planted foot ROIs across consecutive frames 0..5
            local_mads = []
            local_p99s = []
            firefly_max = 0.0
            for i in range(len(temp_frames) - 1):
                for y0, y1, x0, x1 in rois:
                    m = win_masks[i][y0:y1, x0:x1] & win_masks[i + 1][y0:y1, x0:x1]
                    if m.sum() > 20:
                        d = np.abs(win_imgs[i + 1][y0:y1, x0:x1][m] - win_imgs[i][y0:y1, x0:x1][m])
                        local_mads.append(float(d.mean()))
                        local_p99s.append(float(np.percentile(d, 99)))
                m_all = win_masks[i] & win_masks[i + 1]
                if m_all.any():
                    d_all = np.abs(win_imgs[i + 1][m_all] - win_imgs[i][m_all]).mean(axis=-1)
                    firefly_max = max(firefly_max, float(d_all.max()))

            row = {
                "profile": profile,
                "samples": samples,
                "anchor_s_per_frame": round(anchor_t / len(anchors), 3),
                "window_s_per_frame": round(win_t / len(temp_frames), 3),
                "conv_mad_255": round(float(np.mean(anchor_mads)), 3),
                "conv_p95_255": round(float(np.mean(anchor_p95s)), 3),
                "shadow_unsh_std": round(float(np.mean(sc_stds)), 5),
                "stationary_limb_mad_255": round(float(np.mean(local_mads)) if local_mads else 0.0, 3),
                "stationary_limb_p99_255": round(float(np.mean(local_p99s)) if local_p99s else 0.0, 3),
                "max_pixel_step_255": round(firefly_max, 2),
            }
            report["rows"].append(row)
            print("QUALITY:", json.dumps(row), flush=True)

    rep_path = os.path.join(WEDGE_DIR, "quality_wedge.json")
    with open(rep_path, "w") as f:
        json.dump(report, f, indent=2)
    return report


def run_shutter_wedge(profile: str = "std/path", samples: int = 64, look_override: dict | None = None,
                      atm_override: dict | None = None):
    """Wedge shutter 0.0, 0.15, 0.25, 0.35 on front peak Hit f=34 (130.8 px/f), Hit f=87, and seams f=0, 115."""
    os.makedirs(WEDGE_DIR, exist_ok=True)
    exposure = float((look_override or {}).get("exposure", scene_builder.DEFAULT_LOOK["exposure"]))
    cd = json.load(open(os.path.join(CD_SRC, "mocap_uppercut_jab__front.json")))
    shutters = [0.0, 0.15, 0.25, 0.35]
    report = {"profile": profile, "samples": samples, "rows": []}
    tiles = []

    def nearest_alpha_gt05_px(alpha_img: np.ndarray, px: float, py: float) -> tuple[float, float]:
        ix, iy = int(round(px)), int(round(py))
        h, w = alpha_img.shape
        a_at = float(alpha_img[np.clip(iy, 0, h - 1), np.clip(ix, 0, w - 1)])
        if a_at > 0.5:
            return a_at, 0.0
        rad = 24
        y0, y1 = max(0, iy - rad), min(h, iy + rad + 1)
        x0, x1 = max(0, ix - rad), min(w, ix + rad + 1)
        ys, xs = np.nonzero(alpha_img[y0:y1, x0:x1] > 0.5)
        if len(ys) == 0:
            return a_at, 999.0
        d = np.sqrt((ys + y0 - py) ** 2 + (xs + x0 - px) ** 2)
        return a_at, float(d.min())

    with Session() as sess:
        head_track = scene_builder.query_head_track(sess, scene_builder.DEFAULT_GLB, "mocap_uppercut_jab", 116)
        idle_track = scene_builder.query_head_track(sess, scene_builder.DEFAULT_GLB, "idle_guard", 58)
        for sh in shutters:
            tag = f"sh_{int(round(sh * 100)):02d}"
            sc = scene_builder.build_robot_scene(
                anim_name="mocap_uppercut_jab", angle="front", n_frames=116,
                head_track=head_track, shutter=sh, look=look_override,
            )
            sess.open(sc, base=REPO)
            imgs = {}
            for f in (0, 34, 87, 115):
                pat = os.path.join(WEDGE_DIR, f"{tag}_f{f:03d}_%06d.exr")
                sess.render(pat, frame_start=f, frame_end=f, profile=profile,
                            set={"samples": samples, "denoise": True, "seed": 42},
                            channels=["color", "depth", "shadow_catcher"])
                exr_d, _ = exr_io.read_exr(os.path.join(WEDGE_DIR, f"{tag}_f{f:03d}_{f:06d}.exr"))
                rgb, a = encode.beauty_reference_rgba16(exr_d, exposure=exposure, atmosphere=atm_override)
                imgs[f] = (rgb, a, encode.dither_quantize_rgba8(rgb, a, frame_index=f))

            # Idle guard frame 0 with same shutter
            sc_i = scene_builder.build_robot_scene(
                anim_name="idle_guard", angle="front", n_frames=58,
                head_track=idle_track, shutter=sh, look=look_override,
            )
            sess.open(sc_i, base=REPO)
            pat_i = os.path.join(WEDGE_DIR, f"{tag}_idle0_%06d.exr")
            sess.render(pat_i, frame_start=0, frame_end=0, profile=profile,
                        set={"samples": samples, "denoise": True, "seed": 42},
                        channels=["color", "depth", "shadow_catcher"])
            exr_i, _ = exr_io.read_exr(os.path.join(WEDGE_DIR, f"{tag}_idle0_000000.exr"))
            rgb_i, a_i = encode.beauty_reference_rgba16(exr_i, exposure=exposure, atmosphere=atm_override)
            idle0_u8 = encode.dither_quantize_rgba8(rgb_i, a_i, frame_index=0)

            # Check Hit alignment on f=34 (hand_l, 130.8 px/f) and f=87 (hand_r)
            p34 = cd["frames"][34]["hand_l"]
            p87 = cd["frames"][87]["hand_r"]
            a34, d34 = nearest_alpha_gt05_px(imgs[34][1], p34[0] * 1920.0, p34[1] * 1080.0)
            a87, d87 = nearest_alpha_gt05_px(imgs[87][1], p87[0] * 1920.0, p87[1] * 1080.0)

            # Seam MADs (full frame and covered union)
            mad_f0 = float(np.abs(imgs[0][2].astype(np.float32) - idle0_u8.astype(np.float32)).mean())
            mad_f115 = float(np.abs(imgs[115][2].astype(np.float32) - idle0_u8.astype(np.float32)).mean())
            cov0 = (imgs[0][2][..., 3] > 0) | (idle0_u8[..., 3] > 0)
            cov115 = (imgs[115][2][..., 3] > 0) | (idle0_u8[..., 3] > 0)
            cov_mad_f0 = float(np.abs(imgs[0][2][cov0].astype(np.float32) - idle0_u8[cov0].astype(np.float32)).mean())
            cov_mad_f115 = float(np.abs(imgs[115][2][cov115].astype(np.float32) - idle0_u8[cov115].astype(np.float32)).mean())

            row = {
                "shutter": sh,
                "hit34_alpha": round(a34, 4),
                "hit34_dist_to_a05_px": round(d34, 2),
                "hit87_alpha": round(a87, 4),
                "hit87_dist_to_a05_px": round(d87, 2),
                "seam_f0_mad_all_255": round(mad_f0, 4),
                "seam_f115_mad_all_255": round(mad_f115, 4),
                "seam_f0_mad_cov_255": round(cov_mad_f0, 3),
                "seam_f115_mad_cov_255": round(cov_mad_f115, 3),
                "f34_semi_alpha_px": int(((imgs[34][1] > 0.02) & (imgs[34][1] < 0.98)).sum()),
            }
            report["rows"].append(row)
            print("SHUTTER:", json.dumps(row), flush=True)

            # 480x480 1:1 crop around peak Hit fist (f=34 hand_l) over dark bg
            cx, cy = int(round(p34[0] * 1920)), int(round(p34[1] * 1080))
            x0, y0 = max(0, min(1920 - 480, cx - 240)), max(0, min(1080 - 480, cy - 240))
            bt34 = imgs[34][2].astype(np.float32) / 255.0
            bg = np.full((1080, 1920, 3), 0.12, dtype=np.float32)
            comp = mc.composite_robot_magic(bg, np.ones((1080, 1920), dtype=np.float32), bt34, mask_mode="actual")[..., :3]
            crop = comp[y0:y0 + 480, x0:x0 + 480]
            im = Image.fromarray(np.round(crop * 255.0).astype(np.uint8))
            draw = ImageDraw.Draw(im)
            draw.rectangle([0, 0, 480, 22], fill=(12, 12, 14))
            draw.text((6, 4), f"shutter={sh:.2f} f=34 (130.8 px/f) a={a34:.2f} d={d34:.1f}px", fill=(240, 235, 225))
            tiles.append(im)

    _save_grid(tiles, 4, os.path.join(WEDGE_DIR, "shutter_wedge_crops.png"))
    with open(os.path.join(WEDGE_DIR, "shutter_wedge.json"), "w") as f:
        json.dump(report, f, indent=2)
    return report


def run_dof_wedge(profile: str = "std/path", samples: int = 64, look_override: dict | None = None,
                  atm_override: dict | None = None):
    """Wedge pinhole (use_dof=False) vs f/5.6, f/4.0, f/2.8 on front Hit f=87 (nearest hand z=3.685 m)."""
    os.makedirs(WEDGE_DIR, exist_ok=True)
    exposure = float((look_override or {}).get("exposure", scene_builder.DEFAULT_LOOK["exposure"]))
    cases = [(False, 0.0), (True, 5.6), (True, 4.0), (True, 2.8)]
    report = {"profile": profile, "samples": samples, "frame": 87, "angle": "front", "rows": []}

    with Session() as sess:
        head_track = scene_builder.query_head_track(sess, scene_builder.DEFAULT_GLB, "mocap_uppercut_jab", 116)
        for use_dof, fstop in cases:
            tag = "pinhole" if not use_dof else f"f{str(fstop).replace('.', '_')}"
            sc = scene_builder.build_robot_scene(
                anim_name="mocap_uppercut_jab", angle="front", n_frames=116,
                head_track=head_track, shutter=0.0, use_dof=use_dof, aperture_fstop=fstop or 5.6,
                look=look_override,
            )
            sess.open(sc, base=REPO)
            pat = os.path.join(WEDGE_DIR, f"dof_{tag}_%06d.exr")
            t0 = time.perf_counter()
            sess.render(pat, frame_start=87, frame_end=87, profile=profile,
                        set={"samples": samples, "denoise": True, "seed": 42},
                        channels=["color", "depth", "shadow_catcher"])
            dt = time.perf_counter() - t0
            exr_d, _ = exr_io.read_exr(os.path.join(WEDGE_DIR, f"dof_{tag}_000087.exr"))
            rgb, a = encode.beauty_reference_rgba16(exr_d, exposure=exposure, atmosphere=atm_override)
            rgba8 = encode.dither_quantize_rgba8(rgb, a, frame_index=87)
            bt = rgba8.astype(np.float32) / 255.0
            edge = (rgba8[..., 3] > 0) & (rgba8[..., 3] < 255)
            # Check edge overshoot over pure white & pure black
            white = np.ones((1080, 1920, 3), dtype=np.float32)
            black = np.zeros((1080, 1920, 3), dtype=np.float32)
            ones_sh = np.ones((1080, 1920), dtype=np.float32)
            cw = mc.composite_robot_magic(white, ones_sh, bt, mask_mode="actual")[..., :3]
            cb = mc.composite_robot_magic(black, ones_sh, bt, mask_mode="actual")[..., :3]
            # Analytical CoC at z = 3.685 m (nearest fist), focus = 4.10 m, f = 32 mm, sensor = 36 mm
            if use_dof:
                f_m = 0.032
                coc_px = (f_m * f_m / (fstop * (4.10 - f_m))) * abs(3.685 - 4.10) / 3.685 * 1000.0 * (1920.0 / 36.0)
            else:
                coc_px = 0.0
            row = {
                "use_dof": use_dof,
                "fstop": fstop if use_dof else None,
                "coc_at_3_685m_px": round(coc_px, 3),
                "wall_s": round(dt, 3),
                "edge_px_count": int(edge.sum()),
                "edge_white_min_255": round(float(cw[edge].min() * 255.0), 1) if edge.any() else 255.0,
                "edge_black_max_255": round(float(cb[edge].max() * 255.0), 1) if edge.any() else 0.0,
            }
            report["rows"].append(row)
            print("DOF:", json.dumps(row), flush=True)

    with open(os.path.join(WEDGE_DIR, "dof_wedge.json"), "w") as f:
        json.dump(report, f, indent=2)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=("lookdev", "quality", "shutter", "dof", "all"))
    ap.add_argument("--look-json")
    ap.add_argument("--tag", default="lookdev_v1")
    ap.add_argument("--profile", default="std/path")
    ap.add_argument("--samples", type=int, default=64)
    a = ap.parse_args()
    look, atm = None, None
    if a.look_json:
        cfg = json.load(open(a.look_json))
        look, atm = cfg.get("look"), cfg.get("atmosphere")
    if a.stage in ("lookdev", "all"):
        run_lookdev(look, atm, tag=a.tag)
    if a.stage in ("quality", "all"):
        run_quality_wedge(look, atm)
    if a.stage in ("shutter", "all"):
        run_shutter_wedge(a.profile, a.samples, look, atm)
    if a.stage in ("dof", "all"):
        run_dof_wedge(a.profile, a.samples, look, atm)


if __name__ == "__main__":
    main()
