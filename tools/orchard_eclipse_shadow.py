"""Check the moving lunar shadow on fixed terrain and the ship's overlap with the corona.

.venv/bin/python tools/orchard_eclipse_shadow.py
"""

import argparse
import json
from pathlib import Path

import numpy as np

from orchard_art_review import OffscreenRenderer
from orchard_cinema_review import strict
from orchard_eclipse_review import BASE, EDITION, LENS
from orchard_revision_review import sheet


def luminance(pic):
    return pic @ np.array([0.2126, 0.7152, 0.0722])


def run(out, source=LENS):
    strict([source])
    out.mkdir(parents=True, exist_ok=True)
    phases = np.linspace(0, 1, 41)
    # At this fixed camera position the same pixel always represents the same
    # point on the planet. Only the position of the moon changes.
    settings = [{**BASE, "motionClock": 44.0, "eclipsePhase": float(p)} for p in phases]
    with OffscreenRenderer(accelerated=True) as gpu:
        matte = gpu.render(source, [{**s, "depthView": 3} for s in settings])
        beauty = gpu.render(source, settings)
        corona = gpu.render(source, [{**s, "depthView": 4} for s in settings])
        records = []
        for phase, frame in zip(phases, matte):
            loss, planet, umbra = frame.transpose(2, 0, 1)
            ground = planet > 127
            y, x = np.where((umbra > 127) & ground)
            records.append(
                dict(
                    phase=round(float(phase), 3),
                    planet_pixels=int(ground.sum()),
                    core_pixels=len(x),
                    center=[round(float(x.mean()), 2), round(float(y.mean()), 2)]
                    if len(x)
                    else None,
                    partial_pixels=int(((loss > 30) & (loss < 220) & ground).sum()),
                )
            )
        eligible = [i for i, r in enumerate(records) if r["core_pixels"] >= 70]
        pairs = [(a, b) for a in eligible for b in eligible if b > a]
        if not pairs:
            raise ValueError(f"Insufficient visible umbra on the planet: {records}")

        def separation(pair):
            a, b = (np.array(records[i]["center"]) for i in pair)
            return float(np.linalg.norm(a - b))

        # Follow real patches of terrain that change both ways. The left-hand
        # patch must recover as the right-hand patch falls into shadow.
        a, b = max(pairs, key=separation)
        land = (matte[a, :, :, 1] > 127) & (matte[b, :, :, 1] > 127)
        # The two deep shadows share a broad penumbra. Track those cores at
        # three instants: ingress, passage to the right, and fully lit egress.
        # Require a quarter of the stellar disc to change at both landmarks
        # concurrently, and independent FULL sunlight before and after the pass.
        before = matte[0, :, :, 0] < 64
        after = matte[-1, :, :, 0] < 64
        loss_delta = matte[b, :, :, 0].astype(float) - matte[a, :, :, 0].astype(float)
        dusk = land & before & after & (matte[b, :, :, 2] > 127) & (loss_delta > 64)
        dawn = land & before & after & (matte[a, :, :, 2] > 127) & (loss_delta < -64)
        change = luminance(beauty[b]) - luminance(beauty[a])
        dimmed = round(float(np.median(-change[dusk])), 2) if dusk.any() else 0.0
        brightened = round(float(np.median(change[dawn])), 2) if dawn.any() else 0.0

        def full_cycle(core, i):
            dark = luminance(beauty[i])[core]
            entry = luminance(beauty[0])[core]
            exit_light = luminance(beauty[-1])[core]
            if not len(dark):
                return [0.0, 0.0]
            return [
                round(float(np.median(entry - dark)), 2),
                round(float(np.median(exit_light - dark)), 2),
            ]

        left_cycle = full_cycle(dawn, a)
        right_cycle = full_cycle(dusk, b)
        total = int(np.argmin(abs(phases - 0.5)))
        incident, visible, hull = corona[total].transpose(2, 0, 1)
        behind = (incident > 20) & (hull > 127)
        sky = (visible > 20) & (hull < 128)
        stops = sorted(
            [
                (0, "Approach"),
                (total, "Totality"),
                (a, "Near shore darkens"),
                (b, "Shadow crosses the bay"),
                (len(phases) - 1, "Full daylight"),
            ]
        )
        rows = [
            [(beauty[i], f"{label}   /   {phases[i]:.3f}") for i, label in stops],
            [
                (corona[i], "Purple under hull · yellow in sky")
                if i == total
                else (matte[i], "Same terrain · green surface, white core")
                for i, _ in stops
            ],
        ]
        proof = dict(
            shader_sha256=gpu.shader_sha256,
            renderer=gpu.renderer_name,
            clock=44.0,
            size=[480, 270],
            settings=BASE,
            selected_phases=[float(phases[a]), float(phases[b])],
            umbra_centroid_travel_px=round(separation((a, b)), 2),
            dawn=dict(
                pixels=int(dawn.sum()),
                median_luma_rise=brightened,
                full_sun_entry_and_exit=left_cycle,
            ),
            dusk=dict(
                pixels=int(dusk.sum()),
                median_luma_fall=dimmed,
                full_sun_entry_and_exit=right_cycle,
            ),
            corona=dict(
                visible_pixels=int(sky.sum()),
                blocked_by_ship_pixels=int(behind.sum()),
                brightest_leak_on_hull=int(visible[behind].max())
                if behind.any()
                else None,
            ),
            measurements=records,
        )
        proof["checks"] = dict(
            local_sweep=separation((a, b)) > 35 and min(dawn.sum(), dusk.sum()) > 50,
            surface_darkens_and_recovers=min(
                dimmed, brightened, *left_cycle, *right_cycle
            )
            > 6,
            feathered_partial_shadow=min(records[i]["partial_pixels"] for i in (a, b))
            > 500,
            corona_passes_behind_ship=int(behind.sum()) > 15
            and int(sky.sum()) > 200
            and not np.any(visible[behind] > 4),
        )
    sheet(out / "Eclipse shadow crossing.jpg", rows)
    (out / "Eclipse shadow crossing.json").write_text(
        json.dumps(proof, indent=2, default=lambda v: v.item()) + "\n"
    )
    print(
        json.dumps(
            {
                k: v
                for k, v in proof.items()
                if k not in ("measurements", "renderer", "settings")
            },
            default=lambda v: v.item(),
        ),
        flush=True,
    )
    if not all(proof["checks"].values()):
        raise SystemExit("The shadow and corona study did not pass")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=EDITION / "review")
    parser.add_argument("--shader", type=Path, default=LENS)
    args = parser.parse_args()
    run(args.out, args.shader)
