"""Shader-faithful Python/NumPy replica of Magic Music Visuals' Robot Scene composite and effect_chain.

Verified directly against Magic 3's bundled ISF shaders in /Applications/Magic.app:
  - Modules/Layers/Blend.fs (// magic_no_unpremult, Mode 3 Multiply: col1.rgb * col2.rgb)
  - Modules/Layers/Mask.fs (no magic_no_unpremult, Use Alpha=1 on [beauty, beauty]: beauty * beauty -> r^2, g^2, b^2, a^2)
  - Modules/Effects2D/Transparency.fs (no magic_no_unpremult, Amount=0 over inputs [matte, shaded]: Porter-Duff Over)
  - Modules2/Stylize/Chroma Zoom.fs
  - Modules2/Color Adjustment/Color Controls.fs
  - Modules2/Stylize/Bloom.fs + Bloom.vs (// magic_no_unpremult, 7-pass blur + 1.2x boost max-mix)
  - Modules2/Color Adjustment/Bright.fs
"""
import numpy as np


def _bilinear_sample(img: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """GL_LINEAR texture lookup with CLAMP_TO_EDGE on normalized coordinates u, v in [0, 1]."""
    h, w = img.shape[:2]
    x = np.clip(u * w - 0.5, 0.0, w - 1.0)
    y = np.clip(v * h - 0.5, 0.0, h - 1.0)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    fx = (x - x0).astype(np.float32)
    fy = (y - y0).astype(np.float32)
    if img.ndim == 3:
        fx = fx[..., None]
        fy = fy[..., None]
    c00 = img[y0, x0]
    c10 = img[y0, x1]
    c01 = img[y1, x0]
    c11 = img[y1, x1]
    return (c00 * (1.0 - fx) + c10 * fx) * (1.0 - fy) + (c01 * (1.0 - fx) + c11 * fx) * fy


def _resize_bilinear(img: np.ndarray, out_h: int, out_w: int) -> np.ndarray:
    u = (np.arange(out_w, dtype=np.float32) + 0.5) / out_w
    v = (np.arange(out_h, dtype=np.float32) + 0.5) / out_h
    uu, vv = np.meshgrid(u, v)
    return _bilinear_sample(img, uu, vv)


def _quantize_unorm8(x: np.ndarray) -> np.ndarray:
    """Round float32 [0, 1] values to an 8-bit UNORM OpenGL FBO (GL_RGBA8)."""
    return (np.round(np.clip(x, 0.0, 1.0) * np.float32(255.0)) / np.float32(255.0)).astype(np.float32)


def blend_multiply(backdrop_rgba: np.ndarray, shadow_rgba: np.ndarray, *, fbo_8bit: bool = False) -> np.ndarray:
    """Magic Blend.fs Mode 3 (Multiply), with // magic_no_unpremult."""
    bd = _quantize_unorm8(backdrop_rgba) if fbo_8bit else backdrop_rgba
    sh = _quantize_unorm8(shadow_rgba) if fbo_8bit else shadow_rgba
    rgb = bd[..., :3] * sh[..., :3]
    a1, a2 = bd[..., 3:4], sh[..., 3:4]
    a = a1 + a2 - a1 * a2
    out = np.concatenate([rgb, a], axis=-1)
    return _quantize_unorm8(out) if fbo_8bit else out


def mask_self_use_alpha(beauty_straight_rgba: np.ndarray, *, fbo_8bit: bool = False) -> np.ndarray:
    """Magic Mask.fs with Use Alpha=1 and both pins wired to beauty (robot.magic node 189).

    In robot.magic, beauty flows through VideoFile -> InputSelector -> Transparency(0) -> Null -> Mask(Use Alpha=1).
    Because Transparency.fs and Mask.fs have no // magic_no_unpremult:
      1. Transparency(0) -> Null writes premultiplied RGBA (rgb * a, a) into an intermediate FBO.
         When fbo_8bit=True, this FBO quantizes to GL_RGBA8 UNORM: P_rgb = Q8(rgb * a), P_a = Q8(a).
      2. Mask.fs unpremultiplies both pins (rgb_s = P_rgb / P_a for P_a > 0), evaluates
         inputImage * maskCol = (rgb_s^2, P_a^2), and re-premultiplies into Mask's output FBO:
         (rgb_s^2 * P_a^2, P_a^2) = (P_rgb^2, P_a^2).
         When fbo_8bit=True, Mask's output FBO also quantizes to GL_RGBA8 UNORM.
    """
    b = beauty_straight_rgba.astype(np.float32)
    if not fbo_8bit:
        sq = b * b
        out = np.empty_like(sq)
        out[..., :3] = sq[..., :3] * sq[..., 3:4]
        out[..., 3:4] = sq[..., 3:4]
        return out

    # Step 1: Transparency(0) -> Null writes premultiplied RGBA into 8-bit UNORM FBO
    a_in = _quantize_unorm8(b[..., 3:4])
    rgb_in = _quantize_unorm8(b[..., :3])
    p_rgb = _quantize_unorm8(rgb_in * a_in)
    p_a = a_in

    # Step 2: Mask.fs unpremultiplies both inputs from the 8-bit FBO
    nz = p_a > np.float32(0.0)
    rgb_s = np.where(nz, np.clip(p_rgb / np.where(nz, p_a, np.float32(1.0)), 0.0, 1.0), np.float32(0.0))

    # Step 3: Mask.fs (Use Alpha=1) multiplies input1 * input2 -> (rgb_s^2, p_a^2) and re-premultiplies
    out_a = p_a * p_a
    out_rgb_p = (rgb_s * rgb_s) * out_a
    return _quantize_unorm8(np.concatenate([out_rgb_p, out_a], axis=-1))


def transparency_over(
    top_premult_rgba: np.ndarray,
    bottom_premult_rgba: np.ndarray,
    amount: float = 0.0,
    *,
    fbo_8bit: bool = False,
) -> np.ndarray:
    """Magic Transparency.fs (Amount=amount) compositing top pin over bottom pin."""
    inv_a = 1.0 - top_premult_rgba[..., 3:4]
    rgb_p = top_premult_rgba[..., :3] + bottom_premult_rgba[..., :3] * inv_a
    a = top_premult_rgba[..., 3:4] + bottom_premult_rgba[..., 3:4] * inv_a
    # Transparency.fs (no magic_no_unpremult): unpremult -> scale alpha by (1-amount) -> re-premult
    scale = float(1.0 - amount)
    out = np.empty_like(top_premult_rgba)
    out[..., :3] = rgb_p * scale
    out[..., 3:4] = a * scale
    return _quantize_unorm8(out) if fbo_8bit else out


def composite_robot_magic(
    backdrop_rgb: np.ndarray,
    shadow_gray: np.ndarray,
    beauty_straight_rgba: np.ndarray,
    *,
    mask_mode: str = "actual",
    fbo_8bit: bool = False,
) -> np.ndarray:
    """Composite Backdrop, Shadow, and Beauty exactly as unchanged robot.magic does.

    Inputs are float32 in [0, 1]:
      - backdrop_rgb: (H, W, 3)
      - shadow_gray: (H, W) or (H, W, 1) or (H, W, 3)
      - beauty_straight_rgba: (H, W, 4), straight RGBA from qtrle VideoFile

    mask_mode:
      - "actual": exact unchanged robot.magic Mask.fs(Use Alpha=1, beauty, beauty) -> (rgb^2, a^2)
      - "actual_fbo8": shorthand for mask_mode="actual" with fbo_8bit=True
      - "straight_over": standard Porter-Duff Over without Mask.fs self-squaring (for diagnostics)
    fbo_8bit:
      - False: ideal float32 pipeline
      - True: models 8-bit UNORM GL_RGBA8 FBO quantization between Transparency(0)->Null->Mask->Transparency(0)
    Returns float32 RGBA (H, W, 4), opaque alpha = 1.0 (premultiplied = straight when a=1).
    """
    use_fbo8 = bool(fbo_8bit or mask_mode == "actual_fbo8")
    h, w = backdrop_rgb.shape[:2]
    bd = np.concatenate([backdrop_rgb.astype(np.float32), np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    sh = shadow_gray.astype(np.float32)
    if sh.ndim == 2:
        sh3 = np.repeat(sh[..., None], 3, axis=-1)
    elif sh.shape[-1] == 1:
        sh3 = np.repeat(sh, 3, axis=-1)
    else:
        sh3 = sh[..., :3]
    sh_rgba = np.concatenate([sh3, np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    shaded = blend_multiply(bd, sh_rgba, fbo_8bit=use_fbo8)

    b = beauty_straight_rgba.astype(np.float32)
    if mask_mode in ("actual", "actual_fbo8"):
        matte_premult = mask_self_use_alpha(b, fbo_8bit=use_fbo8)
    elif mask_mode == "straight_over":
        matte_premult = np.concatenate([b[..., :3] * b[..., 3:4], b[..., 3:4]], axis=-1)
        if use_fbo8:
            matte_premult = _quantize_unorm8(matte_premult)
    else:
        raise ValueError(f"unknown mask_mode: {mask_mode}")

    return np.clip(transparency_over(matte_premult, shaded, amount=0.0, fbo_8bit=use_fbo8), 0.0, 1.0)


def fx_chroma_zoom(rgba: np.ndarray, red_zoom: float = 1.0, blue_zoom: float = 1.0,
                   green_zoom: float = 1.0, master_zoom: float = 1.0) -> np.ndarray:
    """Magic Chroma Zoom.fs around center (0.5, 0.5)."""
    if red_zoom == 1.0 and blue_zoom == 1.0 and green_zoom == 1.0 and master_zoom == 1.0:
        return rgba
    h, w = rgba.shape[:2]
    u = (np.arange(w, dtype=np.float32) + 0.5) / w
    v = (np.arange(h, dtype=np.float32) + 0.5) / h
    uu, vv = np.meshgrid(u, v)
    out = np.empty_like(rgba)
    for ch, z in ((0, red_zoom), (1, green_zoom), (2, blue_zoom)):
        scale = 1.0 / (z * master_zoom)
        out[..., ch] = _bilinear_sample(rgba[..., ch], (uu - 0.5) * scale + 0.5, (vv - 0.5) * scale + 0.5)
    scale_a = 1.0 / master_zoom
    out[..., 3] = _bilinear_sample(rgba[..., 3], (uu - 0.5) * scale_a + 0.5, (vv - 0.5) * scale_a + 0.5)
    return out


def _rgb2hsv(rgb: np.ndarray) -> np.ndarray:
    """Exact port of Color Controls.fs rgb2hsv."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    c_gb = g < b
    px = np.where(c_gb, b, g)
    py = np.where(c_gb, g, b)
    pz = np.where(c_gb, -1.0, 0.0)
    pw = np.where(c_gb, 2.0 / 3.0, -1.0 / 3.0)

    c_rp = r < px
    qx = np.where(c_rp, px, r)
    qy = py
    qz = np.where(c_rp, pw, pz)
    qw = np.where(c_rp, r, px)

    d = qx - np.minimum(qw, qy)
    e = np.float32(1.0e-10)
    h = np.abs(qz + (qw - qy) / (6.0 * d + e))
    s = d / (qx + e)
    v = qx
    return np.stack([h, s, v], axis=-1)


def _hsv2rgb(hsv: np.ndarray) -> np.ndarray:
    """Exact port of Color Controls.fs hsv2rgb."""
    h, s, v = hsv[..., 0:1], hsv[..., 1:2], hsv[..., 2:3]
    k = np.array([1.0, 2.0 / 3.0, 1.0 / 3.0], dtype=np.float32)
    frac = (h + k) - np.floor(h + k)
    p = np.abs(frac * 6.0 - 3.0)
    rgb = v * (1.0 + s * (np.clip(p - 1.0, 0.0, 1.0) - 1.0))
    return rgb


def fx_color_controls(rgba: np.ndarray, bright: float = 0.0, contrast: float = 1.0,
                      hue: float = 0.0, saturation: float = 1.0) -> np.ndarray:
    """Exact port of Magic Color Controls.fs."""
    if bright == 0.0 and contrast == 1.0 and hue == 0.0 and saturation == 1.0:
        return rgba
    b_rgb = rgba[..., :3] + np.float32(bright)
    c_rgb = (b_rgb - 0.5) * np.float32(contrast) + 0.5
    c_a = (rgba[..., 3:4] - 0.5) * np.float32(abs(contrast)) + 0.5
    hsv = _rgb2hsv(np.clip(c_rgb, 0.0, 1.0))
    hsv[..., 0] = np.mod(hsv[..., 0] + np.float32(hue), 1.0)
    hsv[..., 1] = hsv[..., 1] * np.float32(saturation)
    rgb = _hsv2rgb(np.clip(hsv, 0.0, 1.0))
    return np.clip(np.concatenate([rgb, c_a], axis=-1), 0.0, 1.0)


def fx_bloom(rgba: np.ndarray, intensity: float = 0.0, blur_amount: float = 12.0) -> np.ndarray:
    """Exact port of Magic Bloom.fs + Bloom.vs (7-pass blur, default blurAmount=12.0)."""
    if intensity <= 0.0:
        return rgba
    h, w = rgba.shape[:2]
    blur_level = int(np.floor(blur_amount / 6.0))
    blur_mod = float(blur_amount % 6.0)

    # Passes 0, 1, 2: half, quarter, eighth
    half = _resize_bilinear(rgba, max(1, h // 2), max(1, w // 2))
    quarter = _resize_bilinear(half, max(1, h // 4), max(1, w // 4))
    eighth = _resize_bilinear(quarter, max(1, h // 8), max(1, w // 8))

    qh, qw = quarter.shape[:2]
    # Pass 3: horizontal 5-tap reading eighth, writing quarter
    r3 = (blur_mod / 1.5) if blur_level == 1 else (4.0 if blur_level > 1 else 0.0)
    u_q = (np.arange(qw, dtype=np.float32) + 0.5) / qw
    v_q = (np.arange(qh, dtype=np.float32) + 0.5) / qh
    uu_q, vv_q = np.meshgrid(u_q, v_q)
    dx3 = r3 / float(qw)
    p3 = sum(
        _bilinear_sample(eighth, np.clip(uu_q + k * dx3, 0.0, 1.0), vv_q)
        for k in (0.0, -1.0, 1.0, -2.0, 2.0)
    ) / 5.0

    # Pass 4: vertical 5-tap reading p3, writing quarter
    dy4 = r3 / float(qh)
    p4 = sum(
        _bilinear_sample(p3, uu_q, np.clip(vv_q + k * dy4, 0.0, 1.0))
        for k in (0.0, -1.0, 1.0, -2.0, 2.0)
    ) / 5.0

    # Pass 5: horizontal 3-tap reading p4, writing full
    r5 = blur_mod if blur_level == 0 else 6.0
    u_f = (np.arange(w, dtype=np.float32) + 0.5) / w
    v_f = (np.arange(h, dtype=np.float32) + 0.5) / h
    uu_f, vv_f = np.meshgrid(u_f, v_f)
    dx5 = r5 / float(w)
    p5 = sum(
        _bilinear_sample(p4, np.clip(uu_f + k * dx5, 0.0, 1.0), vv_f)
        for k in (0.0, -1.0, 1.0)
    ) / 3.0

    # Pass 6: vertical 3-tap divided by 4.0 (literal Bloom.fs line 111!)
    dy6 = r5 / float(h)
    blurred = sum(
        _bilinear_sample(p5, uu_f, np.clip(vv_f + k * dy6, 0.0, 1.0))
        for k in (0.0, -1.0, 1.0)
    ) / 4.0
    if blur_level == 0:
        t = blur_mod / 6.0
        blurred = rgba * (1.0 - t) + blurred * t

    boosted = np.concatenate([blurred[..., :3] * 1.2, blurred[..., 3:4]], axis=-1)
    mixed = rgba * (1.0 - intensity) + boosted * intensity
    return np.clip(np.maximum(mixed, rgba), 0.0, 1.0)


def fx_bright(rgba: np.ndarray, bright: float = 0.0) -> np.ndarray:
    """Exact port of Magic Bright.fs."""
    if bright == 0.0:
        return rgba
    out = rgba.copy()
    out[..., :3] = np.clip(out[..., :3] + np.float32(bright), 0.0, 1.0)
    return out


EFFECT_PRESETS = {
    "clean": {"red_zoom": 1.0, "blue_zoom": 1.0, "contrast": 1.0, "saturation": 1.0, "bloom": 0.0, "bright": 0.0},
    "drop_grade": {"red_zoom": 1.0, "blue_zoom": 1.0, "contrast": 1.2, "saturation": 1.3, "bloom": 1.0, "bright": 0.0},
    "drop_hit": {"red_zoom": 1.025, "blue_zoom": 0.975, "contrast": 1.2, "saturation": 1.3, "bloom": 1.0, "bright": 0.35},
}


def apply_effect_chain(rgba: np.ndarray, preset: str = "drop_grade", **overrides) -> np.ndarray:
    """Run robot_magic.py's effect_chain: Chroma Zoom -> Color Controls -> Bloom -> Bright."""
    p = dict(EFFECT_PRESETS[preset], **overrides)
    x = fx_chroma_zoom(rgba, red_zoom=p["red_zoom"], blue_zoom=p["blue_zoom"])
    x = fx_color_controls(x, contrast=p["contrast"], saturation=p["saturation"])
    x = fx_bloom(x, intensity=p["bloom"])
    x = fx_bright(x, bright=p["bright"])
    return np.clip(x, 0.0, 1.0)
