"""Deterministic, band-limited procedural micro-detail textures and GLB logo extraction for Robot A."""
import io
import json
import os
import struct

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
TEX_DIR = os.path.join(HERE, "textures")
GLB_PATH = os.path.join(REPO, "robot", "build", "gltf", "android.glb")


def _tileable_fbm(size: int, seed: int, freqs: tuple[tuple[int, float], ...], aniso_y: float = 1.0) -> np.ndarray:
    """Deterministic band-limited tileable noise in [0, 1] via frequency-domain synthesis (zero seams, zero moire)."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(size)[:, None] * size
    fx = np.fft.rfftfreq(size)[None, :] * size
    # Elliptical frequency radius (aniso_y > 1 stretches features horizontally like brushed metal)
    r = np.sqrt(fx * fx + (fy / aniso_y) ** 2)
    spec = np.zeros((size, size // 2 + 1), dtype=np.complex128)
    for f_center, amp in freqs:
        sigma = max(1.5, f_center * 0.45)
        weight = np.exp(-0.5 * ((r - f_center) / sigma) ** 2)
        weight[0, 0] = 0.0
        phase = rng.uniform(0.0, 2.0 * np.pi, size=spec.shape)
        mag = rng.normal(0.0, 1.0, size=spec.shape)
        spec += amp * weight * mag * np.exp(1j * phase)
    img = np.fft.irfft2(spec, s=(size, size))
    lo, hi = np.percentile(img, [2.0, 98.0])
    img = np.clip((img - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    return img.astype(np.float32)


def _save_gray(path: str, arr01: np.ndarray) -> None:
    u8 = np.round(np.clip(arr01, 0.0, 1.0) * 255.0).astype(np.uint8)
    Image.fromarray(u8).save(path)


def _save_rgb(path: str, arr01: np.ndarray) -> None:
    u8 = np.round(np.clip(arr01, 0.0, 1.0) * 255.0).astype(np.uint8)
    Image.fromarray(u8).save(path)


def _extract_glb_logo(glb_path: str, out_path: str) -> None:
    """Extract the embedded chest logo texture from android.glb and grade it for Robot A coated armor."""
    data = open(glb_path, "rb").read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + jlen])
    bin_start = 28 + jlen
    img_meta = gltf["images"][0]
    bv = gltf["bufferViews"][img_meta["bufferView"]]
    off = bin_start + bv.get("byteOffset", 0)
    raw = data[off:off + bv["byteLength"]]
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    # Harmonize white background of logo card with warm-titanium armor shell (prevent blown-out chest patch)
    arr = 0.14 + 0.66 * arr
    arr[..., 0] *= 1.00
    arr[..., 1] *= 0.99
    arr[..., 2] *= 0.97
    _save_rgb(out_path, arr)


def ensure_textures(tex_dir: str = TEX_DIR, glb_path: str = GLB_PATH, force: bool = False) -> dict[str, str]:
    """Ensure all Robot A micro-detail textures exist on disk; return dict of name -> absolute path."""
    os.makedirs(tex_dir, exist_ok=True)
    paths = {
        "shell_albedo": os.path.join(tex_dir, "shell_albedo.png"),
        "shell_roughness": os.path.join(tex_dir, "shell_roughness.png"),
        "metal_roughness": os.path.join(tex_dir, "metal_roughness.png"),
        "gunmetal_roughness": os.path.join(tex_dir, "gunmetal_roughness.png"),
        "logo_albedo": os.path.join(tex_dir, "logo_albedo.png"),
    }
    if not force and all(os.path.isfile(p) for p in paths.values()):
        return paths

    size = 512
    # 1. Coated ceramic-titanium armor shell: subtle panel mottling + fine combat wear (band-limited <= 32 cycles)
    mottle = _tileable_fbm(size, seed=101, freqs=((4, 1.0), (10, 0.55), (22, 0.25)))
    scuff = _tileable_fbm(size, seed=102, freqs=((8, 0.6), (18, 0.8), (34, 0.4)), aniso_y=2.5)
    # sRGB ~ 0.68..0.79 (linear ~ 0.42..0.58) neutral-cool titanium ceramic that keeps highlight headroom under drop FX
    base_val = 0.68 + 0.11 * mottle - 0.035 * scuff
    shell_rgb = np.stack([base_val * 1.00, base_val * 0.99, base_val * 0.97], axis=-1)
    _save_rgb(paths["shell_albedo"], shell_rgb)
    # Roughness floor >= 0.22, range 0.22..0.34 (band-limited, zero specular shimmer)
    shell_rough = 0.22 + 0.08 * mottle + 0.04 * scuff
    _save_gray(paths["shell_roughness"], shell_rough)

    # 2. Brushed steel: directional fine grain, roughness floor >= 0.24, range 0.24..0.38
    brushed = _tileable_fbm(size, seed=201, freqs=((6, 0.5), (16, 0.8), (36, 0.6)), aniso_y=5.0)
    metal_rough = 0.24 + 0.14 * brushed
    _save_gray(paths["metal_roughness"], metal_rough)

    # 3. Machined dark gunmetal joints: roughness floor >= 0.34, range 0.34..0.48 (no black holes or bevel sparkle)
    grain = _tileable_fbm(size, seed=301, freqs=((5, 0.7), (14, 0.7), (28, 0.4)), aniso_y=1.8)
    gun_rough = 0.34 + 0.14 * grain
    _save_gray(paths["gunmetal_roughness"], gun_rough)

    # 4. Chest emblem extracted from android.glb
    _extract_glb_logo(glb_path, paths["logo_albedo"])
    return paths


if __name__ == "__main__":
    out = ensure_textures(force=True)
    for k, v in out.items():
        print(f"{k}: {v}")
