"""Generate the 3D strand atlas used by Fold.fs. Requires NumPy and Pillow.

    python tools/orchard_fold_geometry.py --output FoldData.png
    python tools/orchard_fold_geometry.py --output FoldData.png --metadata layout.json

Texel rows count upwards from the lower left. RGB stores 8-bit integer data,
with no alpha, colour-profile conversion, or mipmaps required to decode it.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


GRID_MIN = np.array([-4.8, -3.6, -1.55])
GRID_SHAPE = np.array([24, 18, 43])
CELL_SIZE = np.array([0.4, 0.4, 0.37])
GRID_EXTENT = GRID_SHAPE * CELL_SIZE
MAX_BEND = 0.107
MAX_RADIUS = 0.075
ATLAS_WIDTH = 1024


def smoothstep(start, stop, values):
    weight = np.clip((values - start) / (stop - start), 0, 1)
    return weight * weight * (3 - 2 * weight)


def normalize_vectors(vectors):
    return vectors / np.maximum(1e-9, np.linalg.norm(vectors, axis=1)[:, None])


def inner_folds(points, travel, phase, fibre_index, layer):
    """Tight, local overfolds grow behind the slower, uninterrupted front bights."""
    depth = smoothstep(1.4, 6.1, points[:, 2])
    activation = 0.54 * np.sin(0.83 * travel + phase[3]) + 0.46 * np.cos(1.57 * travel + phase[2])
    curling = smoothstep(-0.43, 0.39, activation)
    # Alternate still passages with hinges and reversing pitches. Transport a
    # pair of normal vectors along the path to keep these bends truly spatial.
    tangent = normalize_vectors(np.gradient(points, axis=0))
    outward = np.column_stack((points[:, 0] / 1.27, points[:, 1] / 0.85, np.zeros(len(points))))
    radial = normalize_vectors(outward - tangent * np.sum(outward * tangent, axis=1)[:, None])
    cross = np.cross(tangent, radial)
    pulse = 0.065 + 0.129 * curling
    winding = (8.8 + 0.52 * (fibre_index % 6)) * travel + phase[0] + 0.42 * layer
    winding += 2.28 * np.sin(1.91 * travel + phase[1]) + 0.63 * np.sin(3.66 * travel + phase[4])
    creases = np.abs(np.sin(1.29 * winding + phase[5])) - 0.58
    offset = radial * (pulse * (np.cos(winding) + 0.36 * creases))[:, None]
    offset += (
        cross
        * ((0.049 + 0.088 * curling) * np.sin(winding + 0.36 * np.sin(2.4 * travel + phase[2])))[:, None]
    )
    return points + offset * depth[:, None]


def winding_paths(rng):
    """Write long, correlated walks in the unwrapped coordinates of an asymmetric cavity."""
    paths = []
    for fibre in range(88):
        z = rng.uniform(-0.7, 13.6)
        azimuth = rng.uniform(0, 2 * np.pi)
        near_camera = z < 1.2
        length = rng.uniform(7, 17)
        step = rng.uniform(0.072, 0.112)
        direction = rng.uniform(-np.pi, np.pi)
        drift_z = rng.uniform(-0.2, 0.35)
        height = rng.uniform(-0.18, 0.25)
        drift = rng.uniform(-0.06, 0.06)
        phase = rng.uniform(0, 6.3, 6)
        turn = impulse = 0.0
        kicks = 0
        samples = []
        for _ in range(int(length / step)):
            if kicks <= 0 and rng.random() < 0.075:
                kicks = int(rng.integers(3, 11))
                impulse = rng.choice([-1, 1]) * rng.uniform(0.23, 0.65)
            turn = 0.72 * turn + rng.normal(0, 0.067)
            direction += turn + drift + (impulse if kicks > 0 else 0)
            kicks -= 1
            azimuth += step * np.cos(direction) / 1.62
            z += step * (np.sin(direction) + drift_z)
            if z < -1 or z > 13.85:
                direction = -direction + 0.18
                z = np.clip(z, -1, 13.85)
            height = np.clip(0.965 * height + rng.normal(0, 0.016), -0.24, 0.32)
            samples.append((azimuth, z, height))

        angle, depth, height = np.array(samples).T
        travel = np.arange(len(samples)) * step
        count = int(rng.choice([1, 2, 3], p=[0.62, 0.30, 0.08]))
        if near_camera:
            count = 1
        radius = rng.uniform(0.013, 0.025) * (1.25 if near_camera else 1.0)
        if fibre % 11 == 3:
            radius *= 1.60
        dye = rng.uniform(0.17, 0.86)
        for layer in range(count):
            a = (
                angle
                + 0.018 * layer * np.sin(0.72 * travel + phase[2])
                + 0.007 * np.sin(6.8 * travel + phase[0] + layer)
            )
            z = (
                depth
                + 0.052 * layer * (0.30 + np.sin(0.72 * travel + phase[0]))
                + 0.013 * np.sin(7.4 * travel + phase[4])
            )
            radius_wall = (
                1.52
                + 0.23 * np.sin(2 * a + 0.58 * z + 0.4)
                + 0.16 * np.sin(3 * a - 0.73 * z - 1.21)
                + 0.11 * np.sin(0.87 * z + a)
            )
            radius_wall += (
                height
                + 0.075 * np.sin(2.4 * travel + phase[3])
                + layer * 0.038 * np.cos(0.72 * travel + phase[2])
            )
            if fibre % 13 == 4:
                radius_wall -= 0.33 * (0.5 + 0.5 * np.sin(0.64 * travel + phase[1]))
            cx = 0.21 * np.sin(0.59 * z + 0.5) + 0.17 * np.cos(0.32 * z + 1.1)
            cy = 0.14 * np.sin(0.57 * z - 0.94)
            x = cx + radius_wall * (1.27 * np.cos(a) + 0.11 * np.sin(a))
            y = cy + 0.85 * radius_wall * np.sin(a)
            points = inner_folds(np.column_stack((x, y, z)), travel, phase, fibre, layer)
            radii = (
                radius
                * (1 - 0.12 * layer)
                * (0.91 + 0.12 * np.sin(0.82 * travel + phase[5]) + 0.06 * np.sin(4.7 * travel + phase[4]))
            )
            paths.append((points, radii, dye))
    return paths


def sculpture():
    paths = winding_paths(np.random.default_rng(13579))
    # Five separately composed foreground strands pass through the picture edges.
    for i, angle in enumerate((0.8, 2.45, 3.7, 5.1, 0.24)):
        s = np.linspace(0, 1, 116)
        a = angle + (-1) ** i * (1.5 * s + 0.34 * np.sin(8 * s + 0.5 * i) + 0.115 * np.sin(20 * s + i))
        z = -0.31 + i * 0.33 + 2.1 * s + 0.45 * np.sin(8 * s + i) + 0.09 * np.sin(38 * s + i)
        r = 1.72 + 0.24 * np.sin(5 * s + i) + 0.12 * np.sin(11 * s - i)
        points = np.column_stack((0.16 + 1.27 * r * np.cos(a), -0.12 + 0.85 * r * np.sin(a), z))
        paths.append((points, (0.028 + i * 0.0024) * (0.84 + 0.22 * np.sin(5 * s + i)), 0.91))

    # Two winding pairs would otherwise read as repeated outlines. Pull one
    # member of each pair apart and taper the exposed ends towards the break.
    completed = []
    gaps = {72: (0.31, 0.50), 94: (0.48, 0.72)}
    for i, (points, radii, dye) in enumerate(paths):
        if i not in gaps:
            completed.append((points, radii, dye))
            continue
        left, right = gaps[i]
        for start, stop, tapers_at_end in (
            (0, int(len(points) * left), True),
            (int(len(points) * right), len(points), False),
        ):
            count = stop - start
            distance = np.arange(count)[::-1] if tapers_at_end else np.arange(count)
            tapered = radii[start:stop] * (0.24 + 0.55 * smoothstep(0, 7, distance))
            completed.append((points[start:stop], tapered, dye))
    return completed


def cell_index(paths):
    references = [[] for _ in range(int(np.prod(GRID_SHAPE)))]
    vertices, radii, dyes = [], [], []
    nx, ny, _ = GRID_SHAPE
    for points, thickness, dye in paths:
        first = len(vertices)
        vertices.extend(points)
        radii.extend(thickness)
        dyes.extend([dye] * len(points))
        padding = (np.maximum(thickness[:-1], thickness[1:]) + MAX_BEND)[:, None]
        lo = np.floor((np.minimum(points[:-1], points[1:]) - padding - GRID_MIN) / CELL_SIZE).astype(int)
        hi = np.floor((np.maximum(points[:-1], points[1:]) + padding - GRID_MIN) / CELL_SIZE).astype(int)
        lo = np.clip(lo, 0, GRID_SHAPE - 1)
        hi = np.clip(hi, 0, GRID_SHAPE - 1)
        for segment, (lower, upper) in enumerate(zip(lo, hi)):
            for z in range(lower[2], upper[2] + 1):
                for y in range(lower[1], upper[1] + 1):
                    base = (z * ny + y) * nx
                    for x in range(lower[0], upper[0] + 1):
                        references[base + x].append(first + segment)
    return np.asarray(vertices), np.asarray(radii), np.asarray(dyes), references


def atlas():
    paths = sculpture()
    vertices, radii, dyes, references = cell_index(paths)
    counts = np.array([len(cell) for cell in references], dtype=int)
    ref_ids = np.fromiter((index for cell in references for index in cell), dtype=int)
    offsets = np.cumsum(counts) - counts
    ref_base = len(references) * 2
    vertex_base = ref_base + len(ref_ids)
    height = int(np.ceil((vertex_base + 3 * len(vertices)) / ATLAS_WIDTH))
    if len(vertices) >= 65536 or counts.max() >= 256 or counts.max() > 240:
        raise ValueError("Geometry exceeds the index format or the shader's per-cell traversal limit")
    if np.any(vertices < GRID_MIN) or np.any(vertices > GRID_MIN + GRID_EXTENT) or np.any(radii > MAX_RADIUS):
        raise ValueError("A fibre exceeds the atlas quantization bounds")

    data = np.zeros((ATLAS_WIDTH * height, 3), np.uint8)
    data[:ref_base:2, 0] = offsets % 256
    data[:ref_base:2, 1] = offsets // 256 % 256
    data[:ref_base:2, 2] = offsets // 65536
    data[1:ref_base:2, 0] = counts
    data[ref_base:vertex_base, 0] = ref_ids % 256
    data[ref_base:vertex_base, 1] = ref_ids // 256
    quantized = np.rint((vertices - GRID_MIN) / GRID_EXTENT * 65535).astype(int)
    records = data[vertex_base : vertex_base + 3 * len(vertices)].reshape(-1, 3, 3)
    records[:, 0] = quantized // 256
    records[:, 1] = quantized % 256
    records[:, 2, 0] = np.rint(255 * radii / MAX_RADIUS)
    records[:, 2, 1] = np.rint(255 * dyes)

    layout = dict(
        dimensions=[ATLAS_WIDTH, height],
        segments=len(vertices) - len(paths),
        paths=len(paths),
        vertices=len(vertices),
        max_refs=int(counts.max()),
        refs=len(ref_ids),
        ref_base=ref_base,
        vertex_base=vertex_base,
        low=GRID_MIN.tolist(),
        extent=GRID_EXTENT.tolist(),
    )
    return data.reshape(height, ATLAS_WIDTH, 3), layout


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--output", type=Path, default=Path("FoldData.png"), help="PNG file or output directory"
    )
    parser.add_argument("--metadata", type=Path, help="also save the JSON layout printed to stdout")
    args = parser.parse_args()
    output = args.output if args.output.suffix.lower() == ".png" else args.output / "FoldData.png"
    data, layout = atlas()
    output.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(data[::-1]).save(output)
    metadata = json.dumps(layout, indent=2) + "\n"
    if args.metadata:
        args.metadata.parent.mkdir(parents=True, exist_ok=True)
        args.metadata.write_text(metadata)
    print(metadata, end="")


if __name__ == "__main__":
    main()
