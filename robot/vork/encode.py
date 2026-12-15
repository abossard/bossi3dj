"""Pure EXR-to-Pass transforms and deterministic FFmpeg encoders for Robot Scene Clips.

Handles:
  - Planar camera-Z conversion helper (verified in Phase 0 that vork Z is already planar Z)
  - Linear-space distance-based atmospheric extinction and warm orange-dust in-scatter (covered pixels only)
  - Noise-safe linear unpremultiplication with exact alpha == 0 zeroing
  - Exact Blender 5.2 / vork std/agx view transform -> sRGB
  - Black-floor-safe TPDF dithering before 8-bit qtrle encoding
  - Multiplicative Shadow Pass scaling matching unchanged robot.magic's Blend(Mode=3 Multiply) with zero bg noise floor
  - 10-bit ProRes 422 HQ Depth Pass encoding (metres / 20 clamped to 0..1, 1.0 where alpha == 0)
  - Manifest quality updates and contact-sheet frame selection
"""
import copy
import os
import subprocess

import numpy as np
from PIL import Image

from . import exr_io

W, H, FPS = 1920, 1080, 30
DEPTH_RANGE_M = 20.0

# Exact Blender 4.0-5.2 / vork std/agx matrices (verified against vork std/agx PNG to 0.49/255 mean)
_AGX_INSET = np.array([
    [0.856627153315983, 0.0951212405381588, 0.0482516061458583],
    [0.137318972929847, 0.761241990602591, 0.101439036467562],
    [0.11189821299995, 0.0767994186031903, 0.811302368396859],
], dtype=np.float64)

_AGX_OUTSET = np.array([
    [1.1271005818144368, -0.11060664309660323, -0.016493938717834573],
    [-0.1413297634984383, 1.157823702216272, -0.016493938717834257],
    [-0.14132976349843826, -0.11060664309660294, 1.2519364065950405],
], dtype=np.float64)

# Default Robot A subtle orange-dust atmosphere (applied strictly onto covered Android pixels)
DEFAULT_ATMOSPHERE = {
    "sigma": 0.010,                       # extinction coefficient (m^-1)
    "z_ref": 2.5,                         # near clear-air distance (m)
    "fog_color": (0.22, 0.095, 0.035),    # linear Rec.709 warm Las Vegas amber-dust in-scatter
}


def ray_distance_to_planar_z(
    ray_dist: np.ndarray,
    lens_mm: float,
    sensor_width_mm: float,
    width: int,
    height: int,
) -> np.ndarray:
    """Convert Euclidean ray distance to planar camera-Z using pinhole horizontal-fit intrinsics."""
    scale = float(sensor_width_mm) / float(lens_mm)
    xs = (np.arange(width, dtype=np.float64) + 0.5 - width * 0.5) / width * scale
    ys = (np.arange(height, dtype=np.float64) + 0.5 - height * 0.5) / width * scale
    dx2 = xs[None, :] ** 2
    dy2 = ys[:, None] ** 2
    cos_theta = 1.0 / np.sqrt(1.0 + dx2 + dy2)
    return (ray_dist.astype(np.float64) * cos_theta).astype(np.float32)


def unpremultiply_linear(
    rgb_premult: np.ndarray,
    alpha: np.ndarray,
    *,
    alpha_eps: float = 1.0 / 512.0,
    alpha_floor: float = 0.015,
    max_linear: float = 32.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Noise-safe linear unpremultiplication from scene-linear premultiplied EXR.

    - Pixels with alpha < alpha_eps become exact (0, 0, 0, 0) (zero background leakage).
    - Tiny-alpha edge pixels divide by max(alpha, alpha_floor) and softly clamp against local
      covered neighborhood maxima so denoiser noise in low-alpha tails never creates bright fringes.
    """
    a = np.clip(alpha.astype(np.float32), 0.0, 1.0)
    covered = a >= alpha_eps
    a_clean = np.where(covered, a, np.float32(0.0))

    rgb_p = np.maximum(rgb_premult.astype(np.float32), 0.0)
    denom = np.maximum(a_clean, np.float32(alpha_floor))[..., None]
    rgb_s = np.where(covered[..., None], rgb_p / denom, np.float32(0.0))

    # Clamp very low-alpha edge pixels (alpha < 0.25) against 3x3 local neighborhood of solid/medium pixels
    # so unpremultiplied edge RGB cannot overshoot interior surface brightness and cause halos.
    low_edge = covered & (a_clean < 0.25)
    if np.any(low_edge):
        # Compute 3x3 max of well-supported pixels (a >= 0.25)
        trusted = np.where((a_clean >= 0.25)[..., None], rgb_s, np.float32(0.0))
        padded = np.pad(trusted, ((1, 1), (1, 1), (0, 0)), mode="edge")
        nb_max = np.zeros_like(rgb_s)
        for dy in range(3):
            for dx in range(3):
                nb_max = np.maximum(nb_max, padded[dy:dy + rgb_s.shape[0], dx:dx + rgb_s.shape[1]])
        # Only cap where a trusted neighbor exists (otherwise preserve thin motion-blur trail up to max_linear)
        has_nb = nb_max.max(axis=-1, keepdims=True) > 1e-5
        cap = np.where(has_nb, nb_max * 1.15 + 0.02, np.float32(max_linear))
        rgb_s = np.where(low_edge[..., None], np.minimum(rgb_s, cap), rgb_s)

    rgb_s = np.clip(rgb_s, 0.0, float(max_linear))
    rgb_s = np.where(covered[..., None], rgb_s, np.float32(0.0))
    return rgb_s, a_clean


def apply_atmosphere_linear(
    rgb_straight: np.ndarray,
    alpha: np.ndarray,
    depth_m: np.ndarray,
    *,
    sigma: float = DEFAULT_ATMOSPHERE["sigma"],
    z_ref: float = DEFAULT_ATMOSPHERE["z_ref"],
    fog_color: tuple[float, float, float] = DEFAULT_ATMOSPHERE["fog_color"],
) -> np.ndarray:
    """Apply Beer-Lambert atmospheric extinction and orange-dust in-scatter strictly on covered pixels."""
    if sigma <= 0.0:
        return rgb_straight.astype(np.float32)
    covered = alpha > 0.0
    # Guard background depth (1e10) on any anti-aliased edge pixel using nearest valid depth clamp [0, 30 m]
    z = np.where(depth_m < 1e6, np.clip(depth_m.astype(np.float32), 0.0, 30.0), np.float32(z_ref))
    dist = np.maximum(z - np.float32(z_ref), np.float32(0.0))
    trans = np.exp(-np.float32(sigma) * dist)[..., None]
    fog = np.array(fog_color, dtype=np.float32)[None, None, :]
    out = rgb_straight * trans + fog * (1.0 - trans)
    return np.where(covered[..., None], out, np.float32(0.0)).astype(np.float32)


def linear_to_agx_srgb(rgb_linear: np.ndarray, exposure: float = 0.0) -> np.ndarray:
    """Apply Blender 5.2 / vork std/agx (look=none) view transform from Linear Rec.709 to sRGB [0, 1]."""
    val = np.maximum(rgb_linear.astype(np.float64) * (2.0 ** float(exposure)), 0.0)
    val = val @ _AGX_INSET.T
    ev = np.log2(np.maximum(val, 1e-10) / 0.18)
    x = np.clip((ev + 10.0) / 16.5, 0.0, 1.0)

    x_p = 10.0 / 16.5
    y_p = 0.18 ** (1.0 / 2.4)
    slope, p_toe, p_sh = 2.4, 1.5, 1.5
    st = (slope * x_p) / (((slope * x_p / y_p) ** p_toe - 1.0) ** (1.0 / p_toe))
    ss = (slope * (1.0 - x_p)) / (((slope * (1.0 - x_p) / (1.0 - y_p)) ** p_sh - 1.0) ** (1.0 / p_sh))

    t_lo = np.maximum(slope * (x_p - x) / st, 0.0)
    t_hi = np.maximum(slope * (x - x_p) / ss, 0.0)
    y = np.where(
        x < x_p,
        y_p - st * (t_lo / np.power(1.0 + np.power(t_lo, p_toe), 1.0 / p_toe)),
        y_p + ss * (t_hi / np.power(1.0 + np.power(t_hi, p_sh), 1.0 / p_sh)),
    )
    lin_display = np.clip(np.power(np.clip(y, 0.0, 1.0), 2.4) @ _AGX_OUTSET.T, 0.0, 1.0)
    srgb = np.where(
        lin_display <= 0.0031308,
        12.92 * lin_display,
        1.055 * np.power(np.maximum(lin_display, 1e-12), 1.0 / 2.4) - 0.055,
    )
    return np.clip(srgb, 0.0, 1.0).astype(np.float32)


# Exact squared-space decision midpoints t_k = (k^2 + (k+1)^2) / (2 * 255^2) for optimal Mask.fs pre-compensation
_SQ_CODES = np.arange(256, dtype=np.float64)
_SQ_VALUES = (_SQ_CODES / 255.0) ** 2
_SQ_MIDPOINTS = 0.5 * (_SQ_VALUES[:-1] + _SQ_VALUES[1:])  # length 255
ALPHA_INTENDED_THRESH = 0.5 / 255.0


def quantize_squared_u8(target01: np.ndarray) -> np.ndarray:
    """Optimal 8-bit quantizer for y -> (k/255)^2 using exact squared-space midpoints t_k."""
    y = np.clip(np.asarray(target01, dtype=np.float64), 0.0, 1.0)
    return np.searchsorted(_SQ_MIDPOINTS, y, side="right").astype(np.uint8)


def compensate_mask_rgba8(
    rgb_srgb: np.ndarray,
    alpha: np.ndarray,
    frame_index: int = 0,
    *,
    dither_amp: float = 0.0,
    alpha_threshold: float = ALPHA_INTENDED_THRESH,
) -> np.ndarray:
    """Encode intended straight (rgb_srgb, alpha) so unchanged robot.magic Mask.fs reproduces straight-alpha Over.

    1. Target-space thresholding BEFORE sqrt: pixels with a_intended < 0.5/255 become exact (0, 0, 0, 0),
       preventing sqrt(1/512) -> 11/255 alpha noise and guaranteeing zero background RGB leakage.
    2. Optimal squared-space alpha quantization: A_u8 = argmin_k |(k/255)^2 - a_intended| via exact midpoints t_k.
       Max error on solid/any channel is <= 509 / (2 * 65025) = 0.998/255 (< 1/255).
    3. Joint (rgb, a) edge quantization: for covered pixels, target premultiplied foreground
       m_star = clip(c_t * a_t + 0.5 * (a_eff - a_t), 0, a_eff) minimizes worst-case error over all
       backgrounds B in [0, 1] (black, white, and plate). For semi-transparent edges (0 < A_u8 < 255),
       C_u8 is chosen closest to the continuous optimum 255^2 * sqrt(m_star) / A_u8 subject to hitting
       the optimal 8-bit UNORM FBO premultiplied integer P_star = min(quantize_squared_u8(m_star), A_u8).
    """
    rgb_t = np.clip(np.asarray(rgb_srgb, dtype=np.float64), 0.0, 1.0)
    a_t = np.clip(np.asarray(alpha, dtype=np.float64), 0.0, 1.0)

    # 1. Target-space threshold BEFORE sqrt
    covered = a_t >= float(alpha_threshold)
    a_u8 = np.where(covered, quantize_squared_u8(a_t), np.uint8(0)).astype(np.uint8)
    covered = a_u8 > 0
    a_eff = (a_u8.astype(np.float64) / 255.0) ** 2

    # Optional bounded target-space dither on interior solid pixels (never lifts 0 or exceeds 1/255 error)
    if dither_amp > 0.0:
        h, w = a_t.shape
        yy = np.arange(h, dtype=np.uint32)[:, None]
        xx = np.arange(w, dtype=np.uint32)[None, :]
        f_seed = np.uint32((int(frame_index) * 1442695041) & 0xFFFFFFFF)
        with np.errstate(over="ignore"):
            s1 = xx * np.uint32(374761393) + yy * np.uint32(668265263) + f_seed
            s1 = (s1 ^ (s1 >> np.uint32(13))) * np.uint32(1274126177)
            u1 = ((s1 ^ (s1 >> np.uint32(16))) & np.uint32(0xFFFF)).astype(np.float64) / 65535.0
            s2 = s1 * np.uint32(2246822519) + np.uint32(3266489917)
            s2 = (s2 ^ (s2 >> np.uint32(13))) * np.uint32(668265263)
            u2 = ((s2 ^ (s2 >> np.uint32(16))) & np.uint32(0xFFFF)).astype(np.float64) / 65535.0
        tpdf = (u1 - u2) * float(dither_amp) / 255.0
        solid_interior = (a_u8 == 255)[..., None] & (rgb_t > (1.0 / 255.0)) & (rgb_t < (254.0 / 255.0))
        rgb_t = np.where(solid_interior, np.clip(rgb_t + tpdf[..., None], 0.0, 1.0), rgb_t)

    # 2. Solid pixels (a_u8 == 255 and a_t == 1.0): exact squared-space quantization
    rgb_u8 = quantize_squared_u8(rgb_t)

    # 3. Semi-transparent edge pixels (covered & a_t < 1.0): minimax joint (rgb, a) quantization
    #    simultaneously minimizing worst-case composite error over black/white under both ideal float
    #    Mask.fs and 8-bit UNORM FBO (Transparency(0)->Null->Mask->Transparency(0)).
    edge = covered & (a_t < 1.0)
    if np.any(edge):
        a_e = a_t[edge][:, None]
        a_eff_e = a_eff[edge][:, None]
        a_fbo_e = np.round(a_eff_e * 255.0) / 255.0
        A_e = a_u8[edge].astype(np.int64)[:, None]
        c_e = rgb_t[edge]
        ca_e = c_e * a_e

        m_star = np.clip(ca_e + 0.5 * (a_eff_e - a_e), 0.0, a_eff_e)
        P_star = np.minimum(quantize_squared_u8(m_star).astype(np.int64), A_e)
        c_cont = (65025.0 / np.maximum(A_e, 1)) * np.sqrt(m_star)
        base_c = np.clip(np.round(c_cont), 0, 255).astype(np.int64)

        cands = [np.clip(base_c + d, 0, 255) for d in (-2, -1, 0, 1, 2)]
        for dp in (-1, 0, 1):
            pp = np.clip(P_star + dp, 0, A_e)
            lo = np.clip(np.ceil((pp - 0.5) * 255.0 / np.maximum(A_e, 1)).astype(np.int64), 0, 255)
            hi = np.clip(np.floor((pp + 0.5) * 255.0 / np.maximum(A_e, 1)).astype(np.int64), 0, 255)
            cands.append(lo)
            cands.append(hi)
            cands.append(np.clip(base_c, lo, hi))

        best_c = base_c
        best_cost = np.full(c_e.shape, 1e9, dtype=np.float64)
        for cand in cands:
            mc_fl = ((cand * A_e) / 65025.0) ** 2
            p_fbo = np.round((cand * A_e) / 255.0) / 255.0
            mc_fb = np.round((p_fbo * p_fbo) * 255.0) / 255.0
            ef_blk = np.abs(mc_fl - ca_e)
            ef_wht = np.abs((mc_fl + (1.0 - a_eff_e)) - (ca_e + (1.0 - a_e)))
            eb_blk = np.abs(mc_fb - ca_e)
            eb_wht = np.abs((mc_fb + (1.0 - a_fbo_e)) - (ca_e + (1.0 - a_e)))
            cost = np.maximum(np.maximum(ef_blk, ef_wht), np.maximum(eb_blk, eb_wht))
            better = cost < best_cost
            best_cost = np.where(better, cost, best_cost)
            best_c = np.where(better, cand, best_c)

        rgb_u8[edge] = best_c.astype(np.uint8)

    rgb_u8 = np.where(covered[..., None], rgb_u8, np.uint8(0))
    return np.concatenate([rgb_u8, a_u8[..., None]], axis=-1)


def dither_quantize_rgba8(
    rgb_srgb: np.ndarray,
    alpha: np.ndarray,
    frame_index: int = 0,
    *,
    dither_amp: float = 0.0,
    mask_compensate: bool = True,
) -> np.ndarray:
    """Quantize straight (rgb_srgb, alpha) to 8-bit RGBA for beauty qtrle.

    With mask_compensate=True (default for Round 2 unchanged robot.magic), encodes via
    compensate_mask_rgba8 so Mask.fs(Use Alpha=1, beauty, beauty) reproduces straight-alpha Over
    within <= 1/255 on solid pixels and minimal worst-case edge error.
    """
    if mask_compensate:
        return compensate_mask_rgba8(rgb_srgb, alpha, frame_index=frame_index, dither_amp=dither_amp)

    h, w = alpha.shape
    a_u8 = np.round(np.clip(alpha, 0.0, 1.0) * 255.0).astype(np.uint8)
    covered = a_u8 > 0

    rgb_f = np.clip(rgb_srgb, 0.0, 1.0).astype(np.float32) * 255.0
    if dither_amp > 0.0:
        yy = np.arange(h, dtype=np.uint32)[:, None]
        xx = np.arange(w, dtype=np.uint32)[None, :]
        f_seed = np.uint32((int(frame_index) * 1442695041) & 0xFFFFFFFF)
        with np.errstate(over="ignore"):
            s1 = xx * np.uint32(374761393) + yy * np.uint32(668265263) + f_seed
            s1 = (s1 ^ (s1 >> np.uint32(13))) * np.uint32(1274126177)
            u1 = ((s1 ^ (s1 >> np.uint32(16))) & np.uint32(0xFFFF)).astype(np.float32) / 65535.0
            s2 = s1 * np.uint32(2246822519) + np.uint32(3266489917)
            s2 = (s2 ^ (s2 >> np.uint32(13))) * np.uint32(668265263)
            u2 = ((s2 ^ (s2 >> np.uint32(16))) & np.uint32(0xFFFF)).astype(np.float32) / 65535.0
        tpdf = (u1 - u2) * np.float32(dither_amp)
        apply_mask = covered[..., None] & (rgb_f > 0.5) & (rgb_f < 254.5)
        rgb_f = np.where(apply_mask, rgb_f + tpdf[..., None], rgb_f)

    rgb_u8 = np.round(np.clip(rgb_f, 0.0, 255.0)).astype(np.uint8)
    rgb_u8 = np.where(covered[..., None], rgb_u8, np.uint8(0))
    return np.concatenate([rgb_u8, a_u8[..., None]], axis=-1)


def process_shadow_catcher(
    sc_r: np.ndarray,
    sc_g: np.ndarray,
    sc_b: np.ndarray,
    *,
    noise_floor: float = 0.005,
    min_transmittance: float = 0.0,
) -> np.ndarray:
    """Convert vork shadow_catcher RGB ratio to clean multiplicative grey transmittance in [0, 1].

    Matches unchanged robot.magic's Blend.fs Mode 3 (Multiply):
      1.0 = unshadowed (zero backdrop drift), < 1.0 = darkened shadow under feet.
    Values >= (1.0 - noise_floor) snap smoothly to exact 1.0 so empty background and unshadowed
    floor have exact 0.000 noise floor outside the shadow.
    """
    luma = (0.2126 * sc_r + 0.7152 * sc_g + 0.0722 * sc_b).astype(np.float32)
    luma = np.nan_to_num(luma, nan=1.0, posinf=1.0, neginf=0.0)
    hi = float(1.0 - max(0.0, noise_floor))
    if hi <= 0.0:
        return np.ones_like(luma, dtype=np.float32)
    # Remap [0, hi] -> [0, 1] and clamp [min_transmittance, 1.0] so unshadowed MC variance becomes exact 1.0
    out = np.clip(luma / np.float32(hi), np.float32(min_transmittance), np.float32(1.0))
    return out.astype(np.float32)


def encode_depth_normalized(depth_m: np.ndarray, alpha_u8: np.ndarray, depth_range_m: float = DEPTH_RANGE_M) -> np.ndarray:
    """Normalize planar camera-Z metres to [0, 1] (metres / 20 clamped), exact 1.0 where beauty alpha == 0."""
    z = np.nan_to_num(depth_m.astype(np.float32), nan=depth_range_m, posinf=depth_range_m, neginf=0.0)
    norm = np.clip(z / np.float32(depth_range_m), np.float32(0.0), np.float32(1.0))
    return np.where(alpha_u8 == 0, np.float32(1.0), norm).astype(np.float32)


def beauty_reference_rgba16(
    exr_data: dict[str, np.ndarray],
    *,
    exposure: float = 0.0,
    atmosphere: dict | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Process one EXR frame to (straight sRGB float32 RGB, straight float32 alpha) reference."""
    atm = dict(DEFAULT_ATMOSPHERE, **(atmosphere or {}))
    rgb_p = np.stack([exr_data["R"], exr_data["G"], exr_data["B"]], axis=-1)
    a = exr_data["A"]
    z = exr_data["Z"]
    rgb_lin, a_clean = unpremultiply_linear(rgb_p, a)
    rgb_atm = apply_atmosphere_linear(rgb_lin, a_clean, z, **atm)
    rgb_srgb = linear_to_agx_srgb(rgb_atm, exposure=exposure)
    rgb_srgb = np.where((a_clean > 0.0)[..., None], rgb_srgb, np.float32(0.0))
    return rgb_srgb, a_clean


def encode_clip_passes(
    exr_paths: list[str],
    package_dir: str,
    clip_id: str,
    *,
    exposure: float = 0.0,
    atmosphere: dict | None = None,
    shadow_noise_floor: float = 0.005,
    ref_frames: set[int] | None = None,
    ref_dir: str | None = None,
) -> dict:
    """Encode a Clip's linear float EXR sequence into beauty/shadow/depth .mov and raw frame folders."""
    n = len(exr_paths)
    if n == 0:
        raise ValueError(f"no EXR frames for {clip_id}")

    beauty_mov = os.path.join(package_dir, "beauty", clip_id + ".mov")
    shadow_mov = os.path.join(package_dir, "shadow", clip_id + ".mov")
    depth_mov = os.path.join(package_dir, "depth", clip_id + ".mov")
    shadow_dir = os.path.join(package_dir, "shadow", clip_id)
    depth_dir = os.path.join(package_dir, "depth", clip_id)
    for d in (os.path.dirname(beauty_mov), os.path.dirname(shadow_mov), os.path.dirname(depth_mov), shadow_dir, depth_dir):
        os.makedirs(d, exist_ok=True)
    if ref_dir and ref_frames:
        os.makedirs(ref_dir, exist_ok=True)

    # Probe resolution from first EXR
    first_data, first_meta = exr_io.read_exr(exr_paths[0])
    w, h = first_meta["width"], first_meta["height"]

    # 1. Beauty: QuickTime Animation (qtrle), 8-bit RGBA (argb) with explicit BT.709 primaries / sRGB TRC (colr nclc 1/13/0)
    beauty_cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-framerate", str(FPS),
        "-colorspace", "rgb", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1",
        "-i", "-",
        "-c:v", "qtrle", "-pix_fmt", "argb",
        "-colorspace", "rgb", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-movflags", "+write_colr",
        "-r", str(FPS), beauty_mov,
    ]
    # 2. Shadow: ProRes 422 Standard (profile 2), 10-bit yuv422p10le, studio TV range BT.709 (1.0 -> Y=943 -> rgb255)
    shadow_cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}", "-framerate", str(FPS), "-i", "-",
        "-c:v", "prores_ks", "-profile:v", "2", "-pix_fmt", "yuv422p10le",
        "-color_range", "tv", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1",
        "-r", str(FPS), shadow_mov,
    ]
    # 3. Depth: ProRes 422 HQ (profile 3), 10-bit yuv422p10le (symmetric gray16le <-> yuv422p10le <= 1.8 cm error)
    depth_cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "gray16le", "-s", f"{w}x{h}", "-framerate", str(FPS), "-i", "-",
        "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le",
        "-color_range", "tv",
        "-r", str(FPS), depth_mov,
    ]

    p_beauty = subprocess.Popen(beauty_cmd, stdin=subprocess.PIPE)
    p_shadow = subprocess.Popen(shadow_cmd, stdin=subprocess.PIPE)
    p_depth = subprocess.Popen(depth_cmd, stdin=subprocess.PIPE)

    try:
        for idx, exr_path in enumerate(exr_paths):
            data = first_data if idx == 0 else exr_io.read_exr(exr_path)[0]
            rgb_srgb, a_clean = beauty_reference_rgba16(data, exposure=exposure, atmosphere=atmosphere)
            rgba8 = dither_quantize_rgba8(rgb_srgb, a_clean, frame_index=idx)
            p_beauty.stdin.write(rgba8.tobytes())

            # Optional 16-bit straight RGBA reference PNG for beauty_alpha_check
            if ref_dir and ref_frames and idx in ref_frames:
                rgba16 = np.empty((h, w, 4), dtype="<u2")
                rgba16[..., :3] = np.round(np.clip(rgb_srgb, 0.0, 1.0) * 65535.0).astype("<u2")
                rgba16[..., 3] = np.round(np.clip(a_clean, 0.0, 1.0) * 65535.0).astype("<u2")
                # Write 16-bit RGBA PNG via ffmpeg so bit depth is exact 16-bit
                ref_png = os.path.join(ref_dir, f"{idx:04d}.png")
                subprocess.run(
                    ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba64le",
                     "-s", f"{w}x{h}", "-i", "-", "-frames:v", "1", "-pix_fmt", "rgba64be", ref_png],
                    input=rgba16.tobytes(), check=True,
                )

            # Shadow Pass: multiplicative ratio (1.0 = no shadow) -> 16-bit PNG + ProRes 422
            sh = process_shadow_catcher(
                data["shadow_catcher.R"], data["shadow_catcher.G"], data["shadow_catcher.B"],
                noise_floor=shadow_noise_floor,
            )
            sh_u16 = np.round(sh * 65535.0).astype("<u2")
            Image.fromarray(sh_u16.astype(np.uint16)).save(os.path.join(shadow_dir, f"{idx:04d}.png"))
            sh_rgb48 = np.repeat(sh_u16[..., None], 3, axis=-1)
            p_shadow.stdin.write(sh_rgb48.tobytes())

            # Depth Pass: planar Z float32 EXR + ProRes 422 HQ 10-bit
            z_raw = data["Z"]
            exr_io.write_exr_depth(os.path.join(depth_dir, f"{idx:04d}.exr"), z_raw)
            d_norm = encode_depth_normalized(z_raw, rgba8[..., 3])
            d_u16 = np.round(d_norm * 65535.0).astype("<u2")
            p_depth.stdin.write(d_u16.tobytes())
    finally:
        for proc in (p_beauty, p_shadow, p_depth):
            if proc.stdin:
                proc.stdin.close()
        rc_b = p_beauty.wait()
        rc_s = p_shadow.wait()
        rc_d = p_depth.wait()
        if rc_b or rc_s or rc_d:
            raise RuntimeError(f"ffmpeg encode failed for {clip_id}: beauty={rc_b} shadow={rc_s} depth={rc_d}")

    return {
        "frames": n,
        "beauty_bytes": os.path.getsize(beauty_mov),
        "shadow_bytes": os.path.getsize(shadow_mov),
        "depth_bytes": os.path.getsize(depth_mov),
    }


def update_manifest_quality(manifest_data: dict, high_clip_ids: set[str] | list[str]) -> dict:
    """Return a copy of manifest_data with only high_clip_ids set to quality='high' and top-level quality updated."""
    ids = set(high_clip_ids)
    out = copy.deepcopy(manifest_data)
    found = set()
    for clip in out.get("clips", []):
        if clip.get("id") in ids:
            clip["quality"] = "high"
            found.add(clip["id"])
    missing = ids - found
    if missing:
        raise ValueError(f"clip ids not in manifest: {sorted(missing)}")
    qualities = {clip.get("quality", "high") for clip in out.get("clips", [])}
    if len(qualities) == 1:
        out["quality"] = next(iter(qualities))
    else:
        out["quality"] = "mixed"
    return out


def select_sheet_frames(n_frames: int, hit_frames: list[int], *, even_steps: int = 4) -> list[int]:
    """Select ordered unique frames for contact sheets: start, end, every Hit, Hit + 2, and `even_steps` even steps."""
    if n_frames <= 0:
        return []
    last = n_frames - 1
    chosen = {0, last}
    for h in hit_frames:
        if 0 <= h <= last:
            chosen.add(int(h))
        if 0 <= h + 2 <= last:
            chosen.add(int(h + 2))
    if even_steps > 0 and n_frames > 2:
        for k in range(1, even_steps + 1):
            f = int(round(k * last / (even_steps + 1)))
            chosen.add(max(0, min(last, f)))
    return sorted(chosen)
