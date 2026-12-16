"""A regular lattice in the far image of the package (the honeycomb of night-blocks-round1.md at h30000): the
autocorrelation of the luminance over a square of the far image round the proof place, and its highest local peaks at
2 to 8 texels (one texel is 49.1 m).

    .venv/bin/python three/scenes/synth_borg/tools/far_lights_lattice.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import far_lights as f  # noqa: E402


def main():
    L = f.far_image()[..., :3] @ f.LUMA
    lon, lat = f.trunk_pose()
    rows, cols = L.shape
    r0, c0 = int((0.5 + np.radians(lat) / np.pi) * rows), int((0.5 + np.radians(lon) / (2 * np.pi)) * cols)
    out = []
    for half in (48, 96):
        w = L[r0 - half:r0 + half, c0 - half:c0 + half]
        s = w - w.mean()
        A = np.fft.fftshift(np.real(np.fft.ifft2(np.abs(np.fft.fft2(s)) ** 2)))
        A /= A.max()
        h = A.shape[0] // 2
        peaks = sorted([(float(A[y, x]), y - h, x - h) for y in range(h - 8, h + 9) for x in range(h - 8, h + 9)
                        if np.hypot(y - h, x - h) >= 2 and A[y, x] == A[y - 1:y + 2, x - 1:x + 2].max()], reverse=True)[:6]
        out.append({"square_texels": 2 * half, "square_km": round(2 * half * f.np.pi * f.RADIUS / rows / 1000, 2),
                    "peaks": [{"value": round(v, 3), "rows": dy, "cols": dx, "metres": round(float(np.hypot(dy, dx)) * np.pi * f.RADIUS / rows, 1)}
                              for v, dy, dx in peaks]})
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
