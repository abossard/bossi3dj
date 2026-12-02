"""Phase 0 calibration probe for vork 0.6.3 AOVs, shadow_catcher, alpha/bloom, and shutter interval.

Runs under .venv/bin/python (with vork SDK, numpy, PIL). Writes EXR/PNG probes and cal_report.json into
robot/build/probe/vork/cal/.
"""
import json
import math
import os
import sys
import time

import numpy as np
from PIL import Image
from vork import Session

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_DIR = os.path.join(REPO, "robot", "build", "probe", "vork", "cal")

sys.path.insert(0, HERE)
import exr_io  # noqa: E402

W, H, FPS = 640, 360, 30
LENS, SENSOR_W = 32.0, 36.0
# At z = -5.0 m, horizontal frustum width = 5.0 * (36/32) = 5.625 m -> 1 px = 5.625 / 640 m
BAR_Z = -5.0
M_PER_PX = (abs(BAR_Z) * SENSOR_W / LENS) / W
BAR_SPEED_PX = 40.0  # px per frame
BAR_SPEED_MPS = BAR_SPEED_PX * M_PER_PX * FPS
BAR_W_PX = 32.0
BAR_W_M = BAR_W_PX * M_PER_PX
BAR_X0 = -80.0 * M_PER_PX  # frame 0 center at x = -80 px from center (pixel 240)


def project_px(cam_pos, p):
    """Project world point p for camera at cam_pos looking along -Z with +Y up."""
    dx = p[0] - cam_pos[0]
    dy = p[1] - cam_pos[1]
    dz = -(p[2] - cam_pos[2])  # planar camera-Z
    view_w = SENSOR_W
    view_h = SENSOR_W * (H / W)
    u = 0.5 + (dx / dz) * (LENS / view_w)
    v = 0.5 - (dy / dz) * (LENS / view_h)
    return u * W, v * H, dz


def build_cal_scene(with_bloom=False, motion_blur=None, catcher_roughness=0.5, catcher_metal=0.0, catcher_spec=1.0):
    cam_pos = [0.0, 1.0, 0.0]
    scene = {
        "version": 2,
        "render": {
            "resolution": [W, H],
            "fps": FPS,
            "duration": "5/30",
            "background": "transparent",
            "camera": "cam",
            "motion_blur": motion_blur,
        },
        "composition": {
            "space": "3d",
            "view": {"program": "std/agx", "inputs": {"exposure": 0.0, "look": "none"}},
        },
        "materials": {
            "matte": {"inputs": {"base_color": [0.5, 0.5, 0.5], "base_metalness": 0.0, "specular_roughness": 0.65}},
            "metal": {"inputs": {"base_color": [0.85, 0.85, 0.88], "base_metalness": 1.0, "specular_roughness": 0.15}},
            "emissive": {
                "inputs": {
                    "base_color": [0.02, 0.02, 0.02],
                    "specular_weight": 0.0,
                    "emission_color": [1.0, 0.35, 0.03],
                    "emission_luminance": 12.0,
                }
            },
            "bar_mat": {
                "inputs": {
                    "base_color": [0.0, 0.0, 0.0],
                    "specular_weight": 0.0,
                    "emission_color": [0.8, 0.8, 0.8],
                    "emission_luminance": 1.0,
                }
            },
            "catcher_mat": {
                "inputs": {
                    "base_color": [0.35, 0.35, 0.35],
                    "base_metalness": catcher_metal,
                    "specular_weight": catcher_spec,
                    "specular_roughness": catcher_roughness,
                }
            },
        },
        "nodes": [
            {
                "type": "camera",
                "name": "cam",
                "translation": cam_pos,
                "rotation": [0.0, 0.0, 0.0, 1.0],
                "material": {
                    "program": "std/camera",
                    "inputs": {"lens": LENS, "sensor_width": SENSOR_W, "sensor_height": 24.0, "fit": "horizontal"},
                },
            },
            # Spheres at planar Z = 3, 6, 12 m (off-axis, non-overlapping rays)
            {"type": "mesh", "name": "sph_z3", "translation": [-1.2, 1.35, -3.0],
             "geometry": {"std": "sphere", "radius": 0.25, "segments": 48, "rings": 24}, "materials": ["matte"]},
            {"type": "mesh", "name": "sph_z6", "translation": [2.4, 1.7, -6.0],
             "geometry": {"std": "sphere", "radius": 0.45, "segments": 48, "rings": 24}, "materials": ["metal"]},
            {"type": "mesh", "name": "sph_z12", "translation": [-2.6, 1.8, -12.0],
             "geometry": {"std": "sphere", "radius": 0.85, "segments": 48, "rings": 24}, "materials": ["matte"]},
            # Shadow-casting sphere sitting near the catcher floor
            {"type": "mesh", "name": "sph_shadow", "translation": [0.0, 0.45, -4.0],
             "geometry": {"std": "sphere", "radius": 0.42, "segments": 48, "rings": 24}, "materials": ["matte"]},
            # Emissive strip in middle-right (isolated from moving_bar row, surrounded by transparent sky)
            {"type": "mesh", "name": "emissive_strip", "translation": [1.3, 0.95, -4.0],
             "geometry": {"std": "box", "size": [0.45, 0.14, 0.06]}, "materials": ["emissive"]},
            # Linearly moving bar at y = 2.28, z = -5.0 (completely isolated top row)
            {"type": "mesh", "name": "moving_bar", "translation": [BAR_X0, 2.28, BAR_Z],
             "geometry": {"std": "box", "size": [BAR_W_M, 0.22, 0.01]}, "materials": ["bar_mat"]},
            # Shadow catcher floor at y = 0
            {"type": "mesh", "name": "floor_catcher", "translation": [0.0, 0.0, -5.0],
             "geometry": {"std": "grid", "size": [20.0, 20.0]}, "materials": ["catcher_mat"],
             "is_shadow_catcher": True},
            # Hard key light + dim warm environment
            {"type": "light", "name": "key", "shape": "rectangle", "translation": [2.2, 5.0, -1.8],
             "target": [0.0, 0.4, -4.0], "size": 0.6, "color": [1.0, 0.92, 0.85], "energy": 600.0},
            {"type": "light", "name": "env", "shape": "environment", "color": [0.08, 0.09, 0.12], "energy": 1.0},
        ],
        "animation": [
            {
                "name": "bar_move",
                "tracks": [
                    {
                        "path": ["nodes", "moving_bar", "translation"],
                        "interpolation": "LINEAR",
                        "keys": [
                            ["0/30", [BAR_X0, 2.28, BAR_Z]],
                            ["4/30", [BAR_X0 + 4.0 * BAR_SPEED_PX * M_PER_PX, 2.28, BAR_Z]],
                        ],
                    }
                ],
            }
        ],
    }

    if with_bloom:
        bloom_slang = os.path.expanduser("~/.local/lib/vork/examples/compositor-effects/bloom.slang")
        scene["programs"] = {"bloom_graph": {"file": bloom_slang}}
        scene["composition"]["compositor"] = [
            {
                "name": "bloom0.original",
                "material": {
                    "program": {
                        "source": (
                            "import vork; struct Inputs { Image source; }; "
                            "float4 composite(CompositeContext c, Inputs i) { "
                            "return compositor_load(i.source, int2(c.uv*c.size)); }"
                        )
                    },
                    "inputs": {"source": {"channel": "color"}},
                },
            },
            {"name": "bloom0.0", "resolution": [320, 180],
             "material": {"program": "bloom_graph", "inputs": {"stage": "prepare", "divisor": 2, "threshold": 0.8,
                                                                "original": {"step": "bloom0.original"},
                                                                "source": {"step": "bloom0.original"}}}},
            {"name": "bloom0.1", "resolution": [160, 90],
             "material": {"program": "bloom_graph", "inputs": {"stage": "downsample", "karis": True, "source": {"step": "bloom0.0"}}}},
            {"name": "bloom0.2", "resolution": [80, 45],
             "material": {"program": "bloom_graph", "inputs": {"stage": "downsample", "karis": False, "source": {"step": "bloom0.1"}}}},
            {"name": "compositor.3", "resolution": [160, 90],
             "material": {"program": "bloom_graph", "inputs": {"stage": "upsample", "fine": {"step": "bloom0.1"}, "source": {"step": "bloom0.2"}}}},
            {"name": "compositor.4", "resolution": [320, 180],
             "material": {"program": "bloom_graph", "inputs": {"stage": "upsample", "fine": {"step": "bloom0.0"}, "source": {"step": "compositor.3"}}}},
            {"name": "bloom_out", "resolution": 1,
             "material": {"program": "bloom_graph", "inputs": {"stage": "combine", "original": {"step": "bloom0.original"},
                                                                "levels": 3, "strength": 1.0, "source": {"step": "compositor.4"}}}},
        ]
    return scene


def measure_depth_spheres(exr_data, cam_pos):
    z_img = exr_data["Z"]
    a_img = exr_data["A"]
    specs = [
        ("sph_z3", (-1.2, 1.35, -3.0), 0.25),
        ("sph_z6", (2.4, 1.7, -6.0), 0.45),
        ("sph_z12", (-2.6, 1.8, -12.0), 0.85),
    ]
    results = {}
    for name, c, r in specs:
        u, v, z_center = project_px(cam_pos, c)
        px, py = int(round(u)), int(round(v))
        # Ray through sphere center hits at Euclidean dist = ||c - cam|| - r
        d_vec = np.array(c) - np.array(cam_pos)
        euclid_center = float(np.linalg.norm(d_vec))
        euclid_hit = euclid_center - r
        # Planar Z of ray-sphere hit along the ray to center:
        hit_pt = np.array(cam_pos) + d_vec * (euclid_hit / euclid_center)
        planar_hit = float(-(hit_pt[2] - cam_pos[2]))
        got_z = float(z_img[py, px])
        got_a = float(a_img[py, px])
        results[name] = {
            "px": [px, py],
            "alpha": round(got_a, 5),
            "got_z": round(got_z, 5),
            "expected_planar_z": round(planar_hit, 5),
            "expected_euclidean_dist": round(euclid_hit, 5),
            "err_vs_planar_mm": round(abs(got_z - planar_hit) * 1000.0, 3),
            "err_vs_euclid_mm": round(abs(got_z - euclid_hit) * 1000.0, 3),
        }
    return results


def measure_bar_bounds(alpha_img):
    """Measure horizontal extent of moving_bar in rows near its y projection."""
    # Bar is at y = 2.28, z = -5.0
    _, vy, _ = project_px([0.0, 1.0, 0.0], [0.0, 2.28, BAR_Z])
    row = int(round(vy))
    band = alpha_img[row - 3:row + 4, :].mean(axis=0)
    cols_any = np.where(band > 0.02)[0]
    cols_half = np.where(band > 0.5)[0]
    xs = np.arange(W, dtype=np.float64) + 0.5
    centroid = float(np.sum(xs * band) / max(np.sum(band), 1e-9))
    return {
        "row": row,
        "centroid_px": round(centroid, 3),
        "span_gt002": [int(cols_any[0]), int(cols_any[-1])] if len(cols_any) else None,
        "width_gt002_px": int(cols_any[-1] - cols_any[0] + 1) if len(cols_any) else 0,
        "span_gt05": [int(cols_half[0]), int(cols_half[-1])] if len(cols_half) else None,
        "max_alpha": round(float(band.max()), 4),
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    report = {}
    t_start = time.perf_counter()

    with Session() as sess:
        # 1. Static calibration (no bloom, no motion blur, diffuse catcher)
        sc_base = build_cal_scene(with_bloom=False, motion_blur=None, catcher_roughness=0.5, catcher_metal=0.0)
        sess.open(sc_base, base=REPO)
        exr_base = os.path.join(OUT_DIR, "base_%06d.exr")
        png_base = os.path.join(OUT_DIR, "base.png")
        r_base = sess.render([exr_base, png_base], at="2/30", profile="std/path",
                             set={"samples": 64, "denoise": True, "seed": 42},
                             channels=["color", "depth", "shadow_catcher"])
        exr_file = os.path.join(OUT_DIR, "base_000002.exr")
        # Check which filename vork wrote for --at
        exr_candidates = sorted(f for f in os.listdir(OUT_DIR) if f.startswith("base_") and f.endswith(".exr"))
        exr_file = os.path.join(OUT_DIR, exr_candidates[0])
        data, meta = exr_io.read_exr(exr_file)
        png_arr = np.array(Image.open(png_base), dtype=np.float32) / 255.0

        # Depth check
        depth_res = measure_depth_spheres(data, [0.0, 1.0, 0.0])

        # Shadow catcher check
        sc_r, sc_g, sc_b = data["shadow_catcher.R"], data["shadow_catcher.G"], data["shadow_catcher.B"]
        sc_luma = 0.2126 * sc_r + 0.7152 * sc_g + 0.0722 * sc_b
        # Sky region (top 50 rows, where no catcher floor exists)
        sky_mask = np.zeros((H, W), dtype=bool)
        sky_mask[:50, :] = True
        sky_empty = sky_mask & (data["A"] == 0)
        # Catcher unshadowed region (bottom corners, y in [300..350], x in [10..80] and [560..630])
        unsh = np.zeros((H, W), dtype=bool)
        unsh[300:350, 10:80] = True
        unsh[300:350, 560:630] = True
        # Catcher floor region overall (y >= 210, A == 0)
        floor_mask = (np.arange(H)[:, None] >= 210) & (data["A"] == 0)
        shadow_pixels = floor_mask & (sc_luma < 0.95)
        catcher_res = {
            "exr_channels": meta["channels"],
            "exr_compression": meta["compression"],
            "exr_color_space": meta.get("vork:color_space"),
            "exr_reference_domain": meta.get("vork:reference_domain"),
            "sky_empty_shadow_catcher_min_max": [round(float(sc_luma[sky_empty].min()), 6), round(float(sc_luma[sky_empty].max()), 6)],
            "sky_empty_shadow_catcher_max_dev_from_1": round(float(np.abs(sc_luma[sky_empty] - 1.0).max()), 6),
            "floor_unshadowed_min_max": [round(float(sc_luma[unsh].min()), 6), round(float(sc_luma[unsh].max()), 6)],
            "floor_unshadowed_mean_std": [round(float(sc_luma[unsh].mean()), 6), round(float(sc_luma[unsh].std()), 6)],
            "floor_min_in_shadow": round(float(sc_luma[floor_mask].min()), 6),
            "floor_max_overall": round(float(sc_luma[floor_mask].max()), 6),
            "shadow_pixel_count_lt_095": int(shadow_pixels.sum()),
            "floor_beauty_alpha_max": round(float(data["A"][floor_mask].max()), 6),
            "floor_beauty_rgb_max": round(float(max(data["R"][floor_mask].max(), data["G"][floor_mask].max(), data["B"][floor_mask].max())), 6),
            "depth_background_value": float(data["Z"][sky_empty][0]),
        }

        # Glossy shadow catcher reflection check
        sc_gloss = build_cal_scene(with_bloom=False, motion_blur=None, catcher_roughness=0.08, catcher_metal=0.8)
        sess.open(sc_gloss, base=REPO)
        exr_gloss_pat = os.path.join(OUT_DIR, "gloss_%06d.exr")
        sess.render(exr_gloss_pat, at="2/30", profile="std/path",
                    set={"samples": 64, "denoise": True, "seed": 42},
                    channels=["color", "shadow_catcher"])
        gloss_file = os.path.join(OUT_DIR, sorted(f for f in os.listdir(OUT_DIR) if f.startswith("gloss_") and f.endswith(".exr"))[0])
        gdata, _ = exr_io.read_exr(gloss_file)
        g_sc = 0.2126 * gdata["shadow_catcher.R"] + 0.7152 * gdata["shadow_catcher.G"] + 0.0722 * gdata["shadow_catcher.B"]
        catcher_res["glossy_catcher_floor_min_max"] = [round(float(g_sc[floor_mask].min()), 6), round(float(g_sc[floor_mask].max()), 6)]
        catcher_res["glossy_catcher_pct_gt_105"] = round(float((g_sc[floor_mask] > 1.05).mean() * 100.0), 3)

        # Pure matte catcher (specular_weight=0) check in std/final vs std/path
        sc_matte = build_cal_scene(with_bloom=False, motion_blur=None, catcher_roughness=1.0, catcher_metal=0.0, catcher_spec=0.0)
        sess.open(sc_matte, base=REPO)
        for prof in ("std/final", "std/path"):
            tag = prof.replace("/", "_")
            pat = os.path.join(OUT_DIR, f"matte_{tag}_%06d.exr")
            sess.render(pat, at="2/30", profile=prof, set={"samples": 64, "denoise": True, "seed": 42},
                        channels=["color", "shadow_catcher"])
            mf = os.path.join(OUT_DIR, sorted(f for f in os.listdir(OUT_DIR) if f.startswith(f"matte_{tag}_") and f.endswith(".exr"))[0])
            md, _ = exr_io.read_exr(mf)
            msc = 0.2126 * md["shadow_catcher.R"] + 0.7152 * md["shadow_catcher.G"] + 0.0722 * md["shadow_catcher.B"]
            catcher_res[f"matte_{tag}_unsh_min_max"] = [round(float(msc[unsh].min()), 6), round(float(msc[unsh].max()), 6)]
            catcher_res[f"matte_{tag}_unsh_std"] = round(float(msc[unsh].std()), 6)
            catcher_res[f"matte_{tag}_floor_min"] = round(float(msc[floor_mask].min()), 6)

        # Alpha association check on EXR vs PNG (check edge pixels of moving_bar which has uniform color ~0.9+)
        a = data["A"]
        edge = (a > 0.1) & (a < 0.9)
        bg = a == 0.0
        rgb_exr = np.stack([data["R"], data["G"], data["B"]], axis=-1)
        # On bar row: compare interior RGB vs edge RGB / edge A
        _, vy, _ = project_px([0.0, 1.0, 0.0], [0.0, 2.28, BAR_Z])
        ry = int(round(vy))
        bar_row_a = a[ry]
        bar_solid = np.where(bar_row_a > 0.99)[0]
        bar_edge = np.where((bar_row_a > 0.15) & (bar_row_a < 0.85))[0]
        alpha_check = {
            "exr_bg_rgb_max": float(rgb_exr[bg].max()) if bg.any() else 0.0,
            "png_bg_rgb_max": float(png_arr[..., :3][png_arr[..., 3] == 0].max()) if (png_arr[..., 3] == 0).any() else 0.0,
        }
        if len(bar_solid) and len(bar_edge):
            solid_exr = float(rgb_exr[ry, bar_solid].mean())
            edge_exr_raw = float(rgb_exr[ry, bar_edge[0]].mean())
            edge_a_exr = float(bar_row_a[bar_edge[0]])
            solid_png = float(png_arr[ry, bar_solid, :3].mean())
            edge_png_raw = float(png_arr[ry, bar_edge[0], :3].mean())
            edge_a_png = float(png_arr[ry, bar_edge[0], 3])
            alpha_check["exr_bar_solid_rgb"] = round(solid_exr, 4)
            alpha_check["exr_bar_edge_rgb"] = round(edge_exr_raw, 4)
            alpha_check["exr_bar_edge_a"] = round(edge_a_exr, 4)
            alpha_check["exr_bar_edge_rgb_over_a"] = round(edge_exr_raw / max(edge_a_exr, 1e-6), 4)
            alpha_check["exr_is_premultiplied"] = abs(edge_exr_raw / max(edge_a_exr, 1e-6) - solid_exr) < abs(edge_exr_raw - solid_exr)
            alpha_check["png_bar_solid_rgb"] = round(solid_png, 4)
            alpha_check["png_bar_edge_rgb"] = round(edge_png_raw, 4)
            alpha_check["png_bar_edge_a"] = round(edge_a_png, 4)
            alpha_check["png_is_straight"] = abs(edge_png_raw - solid_png) < abs(edge_png_raw - solid_png * edge_a_png)

        # Emissive strip RGB check (EXR linear vs AgX PNG)
        eu, ev, _ = project_px([0.0, 1.0, 0.0], [1.3, 0.95, -4.0])
        epx, epy = int(round(eu)), int(round(ev))
        alpha_check["emissive_exr_rgb"] = [round(float(rgb_exr[epy, epx, c]), 4) for c in range(3)]
        alpha_check["emissive_png_agx_rgb"] = [round(float(png_arr[epy, epx, c]), 4) for c in range(3)]

        # 2. Bloom compositor probe: check if compositor bloom writes RGB into alpha == 0
        sc_bloom = build_cal_scene(with_bloom=True, motion_blur=None)
        sess.open(sc_bloom, base=REPO)
        exr_bl_pat = os.path.join(OUT_DIR, "bloom_%06d.exr")
        png_bl = os.path.join(OUT_DIR, "bloom.png")
        r_bl = sess.render([exr_bl_pat, png_bl], at="2/30", profile="std/path",
                           set={"samples": 32, "denoise": True, "seed": 42},
                           channels=["color"])
        bl_file = os.path.join(OUT_DIR, sorted(f for f in os.listdir(OUT_DIR) if f.startswith("bloom_") and f.endswith(".exr"))[0])
        bdata, _ = exr_io.read_exr(bl_file)
        b_rgb = np.stack([bdata["R"], bdata["G"], bdata["B"]], axis=-1)
        b_bg = bdata["A"] == 0.0
        b_png = np.array(Image.open(png_bl), dtype=np.float32) / 255.0
        b_png_bg = b_png[..., 3] == 0.0
        bloom_check = {
            "warnings": r_bl["warnings"],
            "exr_alpha0_rgb_max": round(float(b_rgb[b_bg].max()), 6) if b_bg.any() else 0.0,
            "exr_alpha0_nonzero_px": int((b_rgb[b_bg].max(axis=-1) > 1e-4).sum()) if b_bg.any() else 0,
            "png_alpha0_rgb_max": round(float(b_png[..., :3][b_png_bg].max()), 6) if b_png_bg.any() else 0.0,
            "png_alpha0_nonzero_px": int((b_png[..., :3][b_png_bg].max(axis=-1) > 1e-4).sum()) if b_png_bg.any() else 0,
        }

        # 3. Shutter probe: center, start, end on boundary frames 0, 2, 4
        shutter_check = {}
        for pos_mode in ("center", "start", "end"):
            sc_sh = build_cal_scene(with_bloom=False, motion_blur={"shutter": 0.5, "position": pos_mode})
            sess.open(sc_sh, base=REPO)
            pat = os.path.join(OUT_DIR, f"shutter_{pos_mode}_%06d.exr")
            sess.render(pat, frame_start=0, frame_end=4, profile="std/final",
                        set={"samples": 16, "denoise": False, "seed": 42}, channels=["color"])
            per_f = {}
            for f in (0, 2, 4):
                fpath = os.path.join(OUT_DIR, f"shutter_{pos_mode}_{f:06d}.exr")
                sdata, _ = exr_io.read_exr(fpath)
                mb = measure_bar_bounds(sdata["A"])
                # Static center at frame f would be 320 - 80 + f*40 = 240 + f*40
                mb["static_center_px"] = 240.0 + f * BAR_SPEED_PX
                mb["centroid_offset_px"] = round(mb["centroid_px"] - mb["static_center_px"], 3)
                per_f[str(f)] = mb
            shutter_check[pos_mode] = per_f

    report = {
        "wall_s": round(time.perf_counter() - t_start, 2),
        "base_warnings": r_base["warnings"],
        "depth_spheres": depth_res,
        "shadow_catcher": catcher_res,
        "alpha_and_view": alpha_check,
        "compositor_bloom": bloom_check,
        "shutter": shutter_check,
    }
    out_json = os.path.join(OUT_DIR, "cal_report.json")
    with open(out_json, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
