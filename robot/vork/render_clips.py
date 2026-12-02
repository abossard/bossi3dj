"""Resumable CLI to render Robot Scene Clips in vork 0.6.3 and write passes into robot/package/v1.

Example:
    nice -n 5 .venv/bin/python -m robot.vork.render_clips mocap_uppercut_jab__front mocap_uppercut_jab__side --idle-seam
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

from vork import Session

from . import encode, scene_builder

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
DEFAULT_PKG = os.path.join(REPO, "robot", "package", "v1")
DEFAULT_CLIP_DATA_SRC = os.path.join(REPO, "robot", "build", "probe", "gltf", "pkg", "clip_data")
DEFAULT_PROBE = os.path.join(REPO, "robot", "build", "probe", "vork")
CLIP_COMPLETE = os.path.join(REPO, "robot", "build", "review", "clip_complete.py")

# Chosen production defaults (calibrated in lookdev/quality/shutter/DoF wedges)
DEFAULT_PROFILE = "std/path"
DEFAULT_SAMPLES = 64
DEFAULT_SHUTTER = 0.20
DEFAULT_SHUTTER_POS = "center"
DEFAULT_USE_DOF = False
DEFAULT_FSTOP = 5.6
DEFAULT_SHADOW_NOISE_FLOOR = 0.005


def is_clip_complete_high(package_dir: str, clip_id: str, n_frames: int) -> bool:
    """True when clip_complete.py passes AND quality/<clip_id> says 'high'."""
    qfile = os.path.join(package_dir, "quality", clip_id)
    if not os.path.isfile(qfile):
        return False
    if open(qfile, encoding="utf-8").read().strip() != "high":
        return False
    rc = subprocess.call([sys.executable, CLIP_COMPLETE, package_dir, clip_id, str(n_frames)])
    return rc == 0


def gpu_adapter_name() -> str:
    """Read GPU adapter name on macOS without opening any windows."""
    try:
        out = subprocess.run(
            ["system_profiler", "SPDisplaysDataType", "-json"],
            capture_output=True, text=True, timeout=10,
        ).stdout
        d = json.loads(out)
        displays = d.get("SPDisplaysDataType", [])
        if displays:
            return displays[0].get("sppci_model") or displays[0].get("_name") or "Apple Silicon GPU"
    except Exception:
        pass
    return "Apple Silicon GPU"


def render_clip(
    session: Session,
    clip_meta: dict,
    *,
    package_dir: str,
    probe_dir: str,
    clip_data_src: str,
    profile: str,
    samples: int,
    shutter: float,
    shutter_pos: str,
    use_dof: bool,
    fstop: float,
    shadow_noise_floor: float,
    look: dict | None = None,
    atmosphere: dict | None = None,
    force: bool = False,
) -> dict:
    """Render one Clip (or skip if already complete at high quality)."""
    clip_id = clip_meta["id"]
    move = clip_meta["move"]
    angle = clip_meta["angle"]
    n_frames = int(clip_meta["frames"])

    t0_total = time.perf_counter()
    if not force and is_clip_complete_high(package_dir, clip_id, n_frames):
        return {
            "clip": clip_id,
            "skipped": True,
            "wall_s": round(time.perf_counter() - t0_total, 4),
            "frames": n_frames,
        }

    # Copy refreshed clip_data from step 2a export (do not re-export)
    src_cd = os.path.join(clip_data_src, clip_id + ".json")
    dst_cd = os.path.join(package_dir, clip_meta["clip_data"])
    if os.path.isfile(src_cd):
        os.makedirs(os.path.dirname(dst_cd), exist_ok=True)
        shutil.copyfile(src_cd, dst_cd)

    hit_frames = []
    if os.path.isfile(dst_cd):
        with open(dst_cd, encoding="utf-8") as f:
            hit_frames = sorted({int(h["f"]) for h in json.load(f).get("hits", [])})

    # Clear quality marker until render+encode succeeds
    qfile = os.path.join(package_dir, "quality", clip_id)
    if os.path.isfile(qfile):
        os.remove(qfile)

    exr_dir = os.path.join(probe_dir, "exr", clip_id)
    ref_dir = os.path.join(probe_dir, "ref", clip_id)
    os.makedirs(exr_dir, exist_ok=True)

    # 1. Query exact head track for sculpted visor sync
    t_ask0 = time.perf_counter()
    head_track = scene_builder.query_head_track(session, scene_builder.DEFAULT_GLB, move, n_frames)
    ask_s = time.perf_counter() - t_ask0

    # 2. Build scene and open in session
    sc = scene_builder.build_robot_scene(
        anim_name=move,
        angle=angle,
        n_frames=n_frames,
        head_track=head_track,
        shutter=shutter,
        shutter_position=shutter_pos,
        use_dof=use_dof,
        aperture_fstop=fstop,
        look=look,
    )
    t_open0 = time.perf_counter()
    open_res = session.open(sc, base=REPO)
    open_s = time.perf_counter() - t_open0

    # 3. Render linear float EXR sequence (beauty + depth + shadow_catcher)
    exr_pattern = os.path.join(exr_dir, "%06d.exr")
    t_ren0 = time.perf_counter()
    ren_res = session.render(
        exr_pattern,
        frame_start=0,
        frame_end=n_frames - 1,
        profile=profile,
        set={"samples": samples, "denoise": True, "seed": 42},
        channels=["color", "depth", "shadow_catcher"],
    )
    render_s = time.perf_counter() - t_ren0

    exr_paths = [os.path.join(exr_dir, f"{f:06d}.exr") for f in range(n_frames)]
    missing = [p for p in exr_paths if not os.path.isfile(p)]
    if missing:
        raise RuntimeError(f"missing {len(missing)} rendered EXR frames for {clip_id}, first: {missing[0]}")

    # Save 16-bit straight RGBA reference frames at anchor + Hit frames for beauty_alpha_check
    ref_frames = set(encode.select_sheet_frames(n_frames, hit_frames, even_steps=4))

    # 4. Encode beauty (qtrle), shadow (ProRes 422 + PNGs), depth (ProRes 422 HQ + EXRs)
    t_enc0 = time.perf_counter()
    enc_info = encode.encode_clip_passes(
        exr_paths,
        package_dir,
        clip_id,
        exposure=float((look or {}).get("exposure", scene_builder.DEFAULT_LOOK["exposure"])),
        atmosphere=atmosphere,
        shadow_noise_floor=shadow_noise_floor,
        ref_frames=ref_frames,
        ref_dir=ref_dir,
    )
    encode_s = time.perf_counter() - t_enc0

    # Verify clip_complete.py before writing quality marker
    if subprocess.call([sys.executable, CLIP_COMPLETE, package_dir, clip_id, str(n_frames)]) != 0:
        raise RuntimeError(f"clip_complete.py failed after encoding {clip_id}")

    os.makedirs(os.path.dirname(qfile), exist_ok=True)
    with open(qfile, "w", encoding="utf-8") as f:
        f.write("high\n")

    total_s = time.perf_counter() - t0_total
    return {
        "clip": clip_id,
        "move": move,
        "angle": angle,
        "skipped": False,
        "frames": n_frames,
        "resolution": [1920, 1080],
        "profile": profile,
        "samples": samples,
        "shutter": shutter,
        "shutter_position": shutter_pos,
        "use_dof": use_dof,
        "aperture_fstop": fstop if use_dof else None,
        "open_reuse": open_res.get("reuse"),
        "warnings": ren_res.get("warnings", []),
        "ask_s": round(ask_s, 3),
        "open_s": round(open_s, 3),
        "render_s": round(render_s, 3),
        "render_s_per_frame": round(render_s / n_frames, 3),
        "encode_s": round(encode_s, 3),
        "encode_s_per_frame": round(encode_s / n_frames, 3),
        "wall_s": round(total_s, 3),
        "wall_s_per_frame": round(total_s / n_frames, 3),
        "bytes": {
            "beauty": enc_info["beauty_bytes"],
            "shadow": enc_info["shadow_bytes"],
            "depth": enc_info["depth_bytes"],
        },
        "ref_frames": sorted(ref_frames),
    }


def render_idle_seam_f0(
    session: Session,
    angles: list[str],
    *,
    probe_dir: str,
    profile: str,
    samples: int,
    shutter: float,
    shutter_pos: str,
    use_dof: bool,
    fstop: float,
    look: dict | None = None,
    atmosphere: dict | None = None,
) -> dict:
    """Render frame 0 of idle_guard on each Angle into probe_dir/seam/ for seam verification."""
    out = {}
    seam_dir = os.path.join(probe_dir, "seam")
    os.makedirs(seam_dir, exist_ok=True)
    n_idle = 58
    head_track = scene_builder.query_head_track(session, scene_builder.DEFAULT_GLB, "idle_guard", n_idle)
    for angle in angles:
        cid = f"idle_guard__{angle}"
        sc = scene_builder.build_robot_scene(
            anim_name="idle_guard",
            angle=angle,
            n_frames=n_idle,
            head_track=head_track,
            shutter=shutter,
            shutter_position=shutter_pos,
            use_dof=use_dof,
            aperture_fstop=fstop,
            look=look,
        )
        session.open(sc, base=REPO)
        exr_pat = os.path.join(seam_dir, f"{cid}_%06d.exr")
        t0 = time.perf_counter()
        session.render(
            exr_pat,
            frame_start=0,
            frame_end=0,
            profile=profile,
            set={"samples": samples, "denoise": True, "seed": 42},
            channels=["color", "depth", "shadow_catcher"],
        )
        dt = time.perf_counter() - t0
        exr_path = os.path.join(seam_dir, f"{cid}_000000.exr")
        data, _ = encode.exr_io.read_exr(exr_path)
        rgb_srgb, a_clean = encode.beauty_reference_rgba16(
            data,
            exposure=float((look or {}).get("exposure", scene_builder.DEFAULT_LOOK["exposure"])),
            atmosphere=atmosphere,
        )
        rgba8 = encode.dither_quantize_rgba8(rgb_srgb, a_clean, frame_index=0)
        png_path = os.path.join(seam_dir, f"{cid}_f0.png")
        from PIL import Image
        Image.fromarray(rgba8).save(png_path)
        out[cid] = {"exr": exr_path, "png": png_path, "wall_s": round(dt, 3)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Resumable vork Clip renderer for Robot Scene.")
    ap.add_argument("clips", nargs="*", default=["mocap_uppercut_jab__front", "mocap_uppercut_jab__side"])
    ap.add_argument("--package", default=DEFAULT_PKG)
    ap.add_argument("--probe", default=DEFAULT_PROBE)
    ap.add_argument("--clip-data-src", default=DEFAULT_CLIP_DATA_SRC)
    ap.add_argument("--profile", default=DEFAULT_PROFILE)
    ap.add_argument("--samples", type=int, default=DEFAULT_SAMPLES)
    ap.add_argument("--shutter", type=float, default=DEFAULT_SHUTTER)
    ap.add_argument("--shutter-pos", default=DEFAULT_SHUTTER_POS, choices=("center", "start", "end"))
    ap.add_argument("--dof", action="store_true", default=DEFAULT_USE_DOF)
    ap.add_argument("--fstop", type=float, default=DEFAULT_FSTOP)
    ap.add_argument("--shadow-noise-floor", type=float, default=DEFAULT_SHADOW_NOISE_FLOOR)
    ap.add_argument("--look-json", help="Optional JSON file overriding look and atmosphere parameters")
    ap.add_argument("--idle-seam", action="store_true", help="Also render idle_guard frame 0 for each Angle")
    ap.add_argument("--force", action="store_true", help="Re-render even if already complete at high quality")
    ap.add_argument("--no-manifest-update", action="store_true")
    a = ap.parse_args(argv)

    look, atmosphere = None, None
    if a.look_json:
        cfg = json.load(open(a.look_json, encoding="utf-8"))
        look = cfg.get("look")
        atmosphere = cfg.get("atmosphere")

    manifest_path = os.path.join(a.package, "manifest.json")
    manifest = json.load(open(manifest_path, encoding="utf-8"))
    by_id = {c["id"]: c for c in manifest["clips"]}
    for cid in a.clips:
        if cid not in by_id:
            raise SystemExit(f"unknown clip id: {cid}")

    os.makedirs(a.probe, exist_ok=True)
    results = []
    angles_seen = []
    with Session() as sess:
        for cid in a.clips:
            c = by_id[cid]
            if c["angle"] not in angles_seen:
                angles_seen.append(c["angle"])
            res = render_clip(
                sess,
                c,
                package_dir=a.package,
                probe_dir=a.probe,
                clip_data_src=a.clip_data_src,
                profile=a.profile,
                samples=a.samples,
                shutter=a.shutter,
                shutter_pos=a.shutter_pos,
                use_dof=a.dof,
                fstop=a.fstop,
                shadow_noise_floor=a.shadow_noise_floor,
                look=look,
                atmosphere=atmosphere,
                force=a.force,
            )
            results.append(res)
            print(json.dumps(res), flush=True)

        seam_res = {}
        if a.idle_seam:
            seam_res = render_idle_seam_f0(
                sess,
                angles_seen,
                probe_dir=a.probe,
                profile=a.profile,
                samples=a.samples,
                shutter=a.shutter,
                shutter_pos=a.shutter_pos,
                use_dof=a.dof,
                fstop=a.fstop,
                look=look,
                atmosphere=atmosphere,
            )
            print("SEAM_IDLE_F0:", json.dumps(seam_res), flush=True)

    if not a.no_manifest_update:
        updated = encode.update_manifest_quality(manifest, a.clips)
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(updated, f, indent=1)
            f.write("\n")

    timings_path = os.path.join(a.probe, "timings.json")
    existing = {}
    if os.path.isfile(timings_path):
        try:
            existing = json.load(open(timings_path, encoding="utf-8"))
        except Exception:
            existing = {}
    existing["gpu"] = gpu_adapter_name()
    existing["resolution"] = [1920, 1080]
    existing["fps"] = 30
    existing["profile"] = a.profile
    existing["samples"] = a.samples
    existing["shutter"] = a.shutter
    existing["shutter_position"] = a.shutter_pos
    existing["use_dof"] = a.dof
    existing["aperture_fstop"] = a.fstop if a.dof else None
    existing.setdefault("clips", {})
    for r in results:
        if not r["skipped"]:
            existing["clips"][r["clip"]] = r
        else:
            existing.setdefault("resume_skips", {})[r["clip"]] = r
    if seam_res:
        existing["idle_seam_f0"] = seam_res
    with open(timings_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
