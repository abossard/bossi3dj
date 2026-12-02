"""Robot A vork v2 scene builder: loads android.glb, cameras.json, OpenPBR materials, sculpted visor, and shared arena rig."""
import json
import math
import os

import numpy as np

from . import textures

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
DEFAULT_GLB = os.path.join(REPO, "robot", "build", "gltf", "android.glb")
DEFAULT_CAMERAS = os.path.join(REPO, "robot", "build", "gltf", "cameras.json")

# Verified material slots present in robot/build/gltf/android.glb (raw GLB audit)
ANDROID_GLB_MATERIALS = ("body", "plastic", "metal", "neck", "wire", "logo")

# Lookdev defaults (calibrated via lookdev spheres + Magic drop_grade headroom checks)
DEFAULT_LOOK = {
    "key_energy": 1200.0,
    "rim_amber_energy": 1500.0,
    "rim_cyan_energy": 580.0,
    "floor_bounce_energy": 180.0,
    "arena_overhead_energy": 440.0,
    "env_rgb": [0.028, 0.022, 0.018],
    "visor_luminance": 1.15,
    "visor_color": [1.0, 0.25, 0.0],
    "exposure": 0.0,
}


def load_cameras(cameras_path: str = DEFAULT_CAMERAS) -> dict:
    with open(cameras_path, encoding="utf-8") as f:
        return json.load(f)


def _mat4_to_trs(col_major_16) -> tuple[list[float], list[float]]:
    """Extract (translation, unit quaternion [x, y, z, w]) from a column-major 4x4 matrix."""
    m = np.array(col_major_16, dtype=np.float64).reshape(4, 4).T  # row-major
    t = [float(m[0, 3]), float(m[1, 3]), float(m[2, 3])]
    r = m[:3, :3].copy()
    for c in range(3):
        n = float(np.linalg.norm(r[:, c]))
        if n > 1e-12:
            r[:, c] /= n
    tr = float(r[0, 0] + r[1, 1] + r[2, 2])
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        w = 0.25 * s
        x = (r[2, 1] - r[1, 2]) / s
        y = (r[0, 2] - r[2, 0]) / s
        z = (r[1, 0] - r[0, 1]) / s
    elif r[0, 0] > r[1, 1] and r[0, 0] > r[2, 2]:
        s = math.sqrt(1.0 + r[0, 0] - r[1, 1] - r[2, 2]) * 2.0
        w = (r[2, 1] - r[1, 2]) / s
        x = 0.25 * s
        y = (r[0, 1] + r[1, 0]) / s
        z = (r[0, 2] + r[2, 0]) / s
    elif r[1, 1] > r[2, 2]:
        s = math.sqrt(1.0 + r[1, 1] - r[0, 0] - r[2, 2]) * 2.0
        w = (r[0, 2] - r[2, 0]) / s
        x = (r[0, 1] + r[1, 0]) / s
        y = 0.25 * s
        z = (r[1, 2] + r[2, 1]) / s
    else:
        s = math.sqrt(1.0 + r[2, 2] - r[0, 0] - r[1, 1]) * 2.0
        w = (r[1, 0] - r[0, 1]) / s
        x = (r[0, 2] + r[2, 0]) / s
        y = (r[1, 2] + r[2, 1]) / s
        z = 0.25 * s
    q = np.array([x, y, z, w], dtype=np.float64)
    q /= max(float(np.linalg.norm(q)), 1e-12)
    return t, [float(q[0]), float(q[1]), float(q[2]), float(q[3])]


def query_head_track(session, glb_path: str, anim_name: str, n_frames: int, fps: int = 30) -> tuple[list, list]:
    """Query exact per-frame (translation, quaternion) of android/m2000.HEAD via vork ask for visor sync."""
    probe_scene = {
        "version": 2,
        "render": {"resolution": [64, 64], "fps": fps, "duration": f"{n_frames}/{fps}", "camera": "cam"},
        "nodes": [
            {"type": "camera", "name": "cam", "translation": [0.0, 1.0, 4.0]},
            {"type": "asset", "name": "android", "file": os.path.abspath(glb_path)},
        ],
        "animation": [{"clip": {"target": "android", "name": anim_name}}],
    }
    session.open(probe_scene, base=REPO)
    times = [f"{f}/{fps}" for f in range(n_frames)]
    ans = session.ask([{"node": "android/m2000.HEAD", "read": "transform", "at": times}])
    mats = ans[0]
    t_keys, q_keys = [], []
    prev_q = None
    for f, m in enumerate(mats):
        t, q = _mat4_to_trs(m)
        if prev_q is not None and sum(a * b for a, b in zip(prev_q, q)) < 0.0:
            q = [-c for c in q]
        prev_q = q
        tk = f"{f}/{fps}"
        t_keys.append([tk, t])
        q_keys.append([tk, q])
    return t_keys, q_keys


def _build_visor_ribbon(
    y_center: float,
    half_h: float,
    x_span: float,
    z_offset: float,
    thickness: float = 0.004,
    segments: int = 24,
) -> dict:
    """Build a closed curved optical ribbon in m2000.HEAD mesh local space (y ~ 1.813 m, facing +Z).

    Measured m2000.HEAD front faceplate contour at eye band (head-local y = 0.086 -> mesh y = 1.813):
      z(x) = 0.1287 - 6.05 * x^2  for |x| <= 0.062 (within 0.8 mm of measured mesh surface).
    """
    xs = np.linspace(-x_span, x_span, segments + 1)
    # Head mesh vertices are in world rest coordinates (HEAD node translation is [0, -1.727, 0])
    # Measured z_max(x) table in head-local coords:
    sample_x = np.array([0.0, 0.015, 0.025, 0.035, 0.045, 0.055, 0.065])
    sample_z = np.array([0.1287, 0.1282, 0.1269, 0.1250, 0.1200, 0.1120, 0.1009])

    def z_surf(x_abs):
        return float(np.interp(x_abs, sample_x, sample_z))

    # Taper height slightly at temples for an aggressive fighter-helmet visor slit
    verts = []
    norms = []
    # Front and back rows (4 rings: front-bot, front-top, back-top, back-bot)
    for i, x in enumerate(xs):
        taper = 1.0 - 0.35 * (abs(x) / max(x_span, 1e-6)) ** 2
        hh = half_h * taper
        zf = z_surf(abs(x)) + z_offset
        zb = zf - thickness
        # Approximate outward normal along curve
        dx = 0.002
        dz_dx = (z_surf(abs(x) + dx) - z_surf(max(0.0, abs(x) - dx))) / (2.0 * dx) * (1.0 if x >= 0 else -1.0)
        nx, nz = -dz_dx, 1.0
        nlen = math.hypot(nx, nz)
        nx, nz = nx / nlen, nz / nlen
        # 4 vertices per cross-section: 0=front-bot, 1=front-top, 2=back-top, 3=back-bot
        verts.extend([
            [float(x), float(y_center - hh), float(zf)],
            [float(x), float(y_center + hh), float(zf)],
            [float(x), float(y_center + hh), float(zb)],
            [float(x), float(y_center - hh), float(zb)],
        ])
        norms.extend([
            [nx, -0.15, nz],
            [nx, 0.15, nz],
            [-nx, 0.15, -nz],
            [-nx, -0.15, -nz],
        ])

    # Normalize normals
    for n in norms:
        l = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
        n[0], n[1], n[2] = n[0] / l, n[1] / l, n[2] / l

    indices = []
    for i in range(segments):
        a = 4 * i
        b = 4 * (i + 1)
        # Front face (0,1 -> b0,b1)
        indices.extend([a + 0, b + 0, b + 1, a + 0, b + 1, a + 1])
        # Top face (1,2 -> b1,b2)
        indices.extend([a + 1, b + 1, b + 2, a + 1, b + 2, a + 2])
        # Back face (2,3 -> b2,b3)
        indices.extend([a + 2, b + 2, b + 3, a + 2, b + 3, a + 3])
        # Bottom face (3,0 -> b3,b0)
        indices.extend([a + 3, b + 3, b + 0, a + 3, b + 0, a + 0])
    # End caps
    indices.extend([0, 1, 2, 0, 2, 3])
    e = 4 * segments
    indices.extend([e + 0, e + 2, e + 1, e + 0, e + 3, e + 2])

    return {
        "attributes": {
            "POSITION": {"type": "vec3", "data": verts},
            "NORMAL": {"type": "vec3", "data": norms},
        },
        "indices": {"type": "u32", "data": indices},
    }


def _lookdev_spheres(cam_cfg: dict, angle: str) -> list[dict]:
    """Place a chrome sphere and an 18% grey diffuse sphere in the bottom-left foreground for lookdev calibration."""
    if angle == "front":
        # Positioned near the left side of the Android at z ~ 0.4, clearly visible and non-occluding
        p_chrome = [-0.72, 0.24, 0.55]
        p_grey = [-1.02, 0.24, 0.35]
    else:
        # Side camera at +X = 6.5 looking toward origin
        p_chrome = [0.25, 0.24, 1.05]
        p_grey = [0.25, 0.24, 1.42]
    return [
        {
            "type": "mesh",
            "name": "lookdev_chrome",
            "translation": p_chrome,
            "geometry": {"std": "sphere", "radius": 0.14, "segments": 48, "rings": 24},
            "materials": ["lookdev_chrome_mat"],
            "light_link_tags": ["android"],
        },
        {
            "type": "mesh",
            "name": "lookdev_grey18",
            "translation": p_grey,
            "geometry": {"std": "sphere", "radius": 0.14, "segments": 48, "rings": 24},
            "materials": ["lookdev_grey18_mat"],
            "light_link_tags": ["android"],
        },
    ]


def build_robot_scene(
    *,
    anim_name: str,
    angle: str,
    n_frames: int,
    head_track: tuple[list, list] | None = None,
    glb_path: str = DEFAULT_GLB,
    cameras_path: str = DEFAULT_CAMERAS,
    resolution: tuple[int, int] = (1920, 1080),
    fps: int = 30,
    shutter: float = 0.20,
    shutter_position: str = "center",
    use_dof: bool = False,
    aperture_fstop: float = 5.6,
    include_lookdev_spheres: bool = False,
    include_catcher: bool = True,
    look: dict | None = None,
) -> dict:
    """Build a complete vork v2 scene dict for Robot A rendering."""
    cfg = dict(DEFAULT_LOOK, **(look or {}))
    tex = textures.ensure_textures(glb_path=glb_path)
    cams = load_cameras(cameras_path)["cameras"]
    if angle not in cams:
        raise ValueError(f"unknown angle {angle!r}; expected one of {sorted(cams)}")
    cam = cams[angle]

    # Focus distance calibrated to Android center-of-mass per Angle
    focus_m = 4.10 if angle == "front" else 6.45
    cam_inputs = {
        "lens": float(cam["lens"]),
        "sensor_width": float(cam["sensor_width"]),
        "sensor_height": float(cam["sensor_height"]),
        "fit": cam["fit"],
        "shift": list(cam["shift"]),
        "clip_start": float(cam["clip_start"]),
        "clip_end": float(cam["clip_end"]),
        "use_dof": bool(use_dof),
        "focus_distance": focus_m,
        "aperture_fstop": float(aperture_fstop),
    }

    motion_blur = None if shutter <= 0.0 else {"shutter": float(shutter), "position": shutter_position}

    # Images table (procedural micro-detail + GLB chest logo)
    images = {
        "shell_albedo_tex": {"file": tex["shell_albedo"], "color_space": "sRGB"},
        "shell_rough_tex": {"file": tex["shell_roughness"], "color_space": "Non-Color"},
        "metal_rough_tex": {"file": tex["metal_roughness"], "color_space": "Non-Color"},
        "gunmetal_rough_tex": {"file": tex["gunmetal_roughness"], "color_space": "Non-Color"},
        "logo_albedo_tex": {"file": tex["logo_albedo"], "color_space": "sRGB"},
    }

    # Verified OpenPBR shaders for every material slot in android.glb + visor + arena cards
    materials = {
        # Coated titanium-ceramic outer armor shell (coat_roughness >= 0.20 avoids glossy firefly/denoiser boiling)
        "mat_body": {
            "inputs": {
                "base_color": {"image": "shell_albedo_tex"},
                "base_metalness": 0.30,
                "specular_weight": 0.85,
                "specular_ior": 1.54,
                "specular_roughness": {"image": "shell_rough_tex"},
                "coat_weight": 0.65,
                "coat_roughness": 0.20,
                "coat_ior": 1.56,
                "coat_darkening": 0.30,
            }
        },
        # Dark anodized gunmetal joints, inner chassis, temples (roughness floor >= 0.34)
        "mat_plastic": {
            "inputs": {
                "base_color": [0.16, 0.17, 0.19],
                "base_metalness": 0.75,
                "specular_weight": 0.90,
                "specular_roughness": {"image": "gunmetal_rough_tex"},
                "coat_weight": 0.18,
                "coat_roughness": 0.26,
                "coat_darkening": 0.2,
            }
        },
        # Brushed steel (rear head sensor module in android.glb)
        "mat_metal": {
            "inputs": {
                "base_color": [0.58, 0.60, 0.64],
                "base_metalness": 0.94,
                "specular_roughness": {"image": "metal_rough_tex"},
                "specular_roughness_anisotropy": 0.35,
            }
        },
        # Armored titanium neck collar
        "mat_neck": {
            "inputs": {
                "base_color": [0.22, 0.23, 0.25],
                "base_metalness": 0.80,
                "specular_roughness": 0.36,
            }
        },
        # Braided dark hydraulic cables
        "mat_wire": {
            "inputs": {
                "base_color": [0.16, 0.17, 0.19],
                "base_metalness": 0.45,
                "specular_roughness": 0.42,
                "coat_weight": 0.20,
                "coat_roughness": 0.30,
            }
        },
        # Chest emblem (from GLB texture)
        "mat_logo": {
            "inputs": {
                "base_color": {"image": "logo_albedo_tex"},
                "base_metalness": 0.22,
                "specular_roughness": 0.28,
                "coat_weight": 0.60,
                "coat_roughness": 0.15,
            }
        },
        # Sculpted head optical visor (calibrated against AgX so it stays rich amber, not cream-white)
        "mat_visor_bezel": {
            "inputs": {
                "base_color": [0.07, 0.07, 0.08],
                "base_metalness": 0.85,
                "specular_roughness": 0.28,
            }
        },
        "mat_visor_emit": {
            "inputs": {
                "base_color": [0.0, 0.0, 0.0],
                "specular_weight": 0.0,
                "emission_color": list(cfg["visor_color"]),
                "emission_luminance": float(cfg["visor_luminance"]),
            }
        },
        # Matte shadow catcher (specular_weight=0 eliminates glossy >1.0 noise on catcher)
        "mat_catcher": {
            "inputs": {
                "base_color": [0.5, 0.5, 0.5],
                "base_metalness": 0.0,
                "specular_weight": 0.0,
                "specular_roughness": 1.0,
            }
        },
        # Camera-invisible reflection environment: dark satin arena floor + broad smooth reflection cards
        "mat_refl_floor": {
            "inputs": {
                "base_color": [0.09, 0.075, 0.065],
                "base_metalness": 0.55,
                "specular_roughness": 0.42,
            }
        },
        "mat_card_warm": {
            "inputs": {
                "base_color": [0.0, 0.0, 0.0],
                "specular_weight": 0.0,
                "emission_color": [1.0, 0.44, 0.10],
                "emission_luminance": 0.85,
            }
        },
        "mat_card_cool": {
            "inputs": {
                "base_color": [0.0, 0.0, 0.0],
                "specular_weight": 0.0,
                "emission_color": [0.35, 0.68, 1.0],
                "emission_luminance": 0.75,
            }
        },
        "mat_card_truss": {
            "inputs": {
                "base_color": [0.0, 0.0, 0.0],
                "specular_weight": 0.0,
                "emission_color": [1.0, 0.88, 0.74],
                "emission_luminance": 1.15,
            }
        },
        # Lookdev calibration spheres
        "lookdev_chrome_mat": {
            "inputs": {
                "base_color": [0.95, 0.95, 0.95],
                "base_metalness": 1.0,
                "specular_roughness": 0.03,
            }
        },
        "lookdev_grey18_mat": {
            "inputs": {
                "base_color": [0.18, 0.18, 0.18],
                "base_metalness": 0.0,
                "specular_weight": 0.2,
                "specular_roughness": 0.85,
            }
        },
    }

    geometry = {}
    nodes = [
        # Shot camera from cameras.json
        {
            "type": "camera",
            "name": "shot_cam",
            "translation": list(cam["translation"]),
            "rotation": list(cam["rotation"]),
            "material": {"program": "std/camera", "inputs": cam_inputs},
        },
        # Android asset with every real material slot replaced by verified OpenPBR materials
        {
            "type": "asset",
            "name": "android",
            "file": os.path.abspath(glb_path),
            "light_link_tags": ["android"],
            "materials": {
                "body": "mat_body",
                "plastic": "mat_plastic",
                "metal": "mat_metal",
                "neck": "mat_neck",
                "wire": "mat_wire",
                "logo": "mat_logo",
            },
        },
    ]

    animations = [{"name": "android_clip", "clip": {"target": "android", "name": anim_name}}]

    # Attach sculpted curved amber optical visor synced frame-for-frame to android/m2000.HEAD
    if head_track is not None:
        t_keys, q_keys = head_track
        # m2000.HEAD mesh vertices are centered around y=1.727..1.918 in rest space; eye band is y=1.813
        geometry["visor_bezel_geo"] = _build_visor_ribbon(
            y_center=1.813, half_h=0.0095, x_span=0.064, z_offset=0.0020, thickness=0.0045, segments=28
        )
        geometry["visor_emit_geo"] = _build_visor_ribbon(
            y_center=1.813, half_h=0.0052, x_span=0.061, z_offset=0.0033, thickness=0.0028, segments=28
        )
        nodes.append(
            {
                "type": "node",
                "name": "visor_rig",
                "translation": list(t_keys[0][1]),
                "rotation": list(q_keys[0][1]),
                "light_link_tags": ["android"],
                "children": [
                    {
                        "type": "mesh",
                        "name": "visor_bezel",
                        "geometry": "visor_bezel_geo",
                        "materials": ["mat_visor_bezel"],
                        "visible_shadow": False,
                    },
                    {
                        "type": "mesh",
                        "name": "visor_emit",
                        "geometry": "visor_emit_geo",
                        "materials": ["mat_visor_emit"],
                        "visible_shadow": False,
                    },
                ],
            }
        )
        animations.append(
            {
                "name": "visor_track",
                "tracks": [
                    {"path": ["nodes", "visor_rig", "translation"], "interpolation": "LINEAR", "keys": t_keys},
                    {"path": ["nodes", "visor_rig", "rotation"], "interpolation": "LINEAR", "keys": q_keys},
                ],
            }
        )

    # Wide shadow catcher floor (28x28 m avoids any edge clipping on both front & side Angles)
    if include_catcher:
        nodes.append(
            {
                "type": "mesh",
                "name": "floor_catcher",
                "translation": [0.0, 0.0, 0.0],
                "geometry": {"std": "grid", "size": [28.0, 28.0]},
                "materials": ["mat_catcher"],
                "is_shadow_catcher": True,
                "light_link_tags": ["catcher"],
                "visible_diffuse": False,
                "visible_glossy": False,
                "visible_shadow": False,
            }
        )

    # Camera-invisible reflection environment (shared across Angles: dark reflective floor + industrial light cards)
    nodes.extend([
        {
            "type": "mesh",
            "name": "refl_floor",
            "translation": [0.0, -0.02, 0.0],
            "geometry": {"std": "grid", "size": [32.0, 32.0]},
            "materials": ["mat_refl_floor"],
            "visible_camera": False,
            "visible_shadow": False,
            "light_link_tags": ["env_card"],
        },
        # Warm Las Vegas orange-haze reflection bank behind/left of arena
        {
            "type": "mesh",
            "name": "card_warm_back",
            "translation": [-4.5, 2.2, -5.5],
            "target": [0.0, 1.1, 0.0],
            "geometry": {"std": "box", "size": [7.0, 2.6, 0.05]},
            "materials": ["mat_card_warm"],
            "visible_camera": False,
            "visible_shadow": False,
            "visible_diffuse": False,
            "light_link_tags": ["env_card"],
        },
        # Cool steel-cyan side reflection strip for specular metallic roll-off
        {
            "type": "mesh",
            "name": "card_cool_side",
            "translation": [-5.2, 2.5, 3.2],
            "target": [0.0, 1.1, 0.0],
            "geometry": {"std": "box", "size": [5.0, 1.8, 0.05]},
            "materials": ["mat_card_cool"],
            "visible_camera": False,
            "visible_shadow": False,
            "visible_diffuse": False,
            "light_link_tags": ["env_card"],
        },
        # Overhead arena truss light strip reflection
        {
            "type": "mesh",
            "name": "card_overhead_truss",
            "translation": [2.0, 6.2, 2.0],
            "target": [0.0, 1.0, 0.0],
            "geometry": {"std": "box", "size": [6.5, 0.9, 0.05]},
            "materials": ["mat_card_truss"],
            "visible_camera": False,
            "visible_shadow": False,
            "visible_diffuse": False,
            "light_link_tags": ["env_card"],
        },
    ])

    # Shared world-space Robot A arena light rig (identical on front and side Angles)
    nodes.extend([
        # 1. One hard overhead-front-left arena key (illuminates Android AND casts grounded shadow on catcher)
        {
            "type": "light",
            "name": "key_arena",
            "shape": "rectangle",
            "translation": [2.4, 5.2, 3.2],
            "target": [0.0, 1.05, 0.15],
            "size": 0.65,
            "size_y": 0.65,
            "color": [1.0, 0.87, 0.72],
            "energy": float(cfg["key_energy"]),
            "illuminates": ["android", "catcher", "env_card"],
            "shadowed_by": ["android"],
        },
        # 2. Blade Runner 2049 orange-amber rim light (carves silhouette & warm metallic edge)
        {
            "type": "light",
            "name": "rim_amber",
            "shape": "rectangle",
            "translation": [-3.0, 3.0, -3.5],
            "target": [0.0, 1.15, 0.0],
            "size": 3.4,
            "size_y": 2.2,
            "color": [1.0, 0.34, 0.05],
            "energy": float(cfg["rim_amber_energy"]),
            "illuminates": ["android", "env_card"],
            "shadowed_by": ["android"],
        },
        # 3. Cool steel-cyan counter-rim light (Real Steel arena color contrast, lifts -X shadow side on front)
        {
            "type": "light",
            "name": "rim_cyan",
            "shape": "rectangle",
            "translation": [-3.8, 2.8, 2.8],
            "target": [0.0, 1.10, 0.10],
            "size": 2.4,
            "size_y": 1.8,
            "color": [0.25, 0.64, 1.0],
            "energy": float(cfg["rim_cyan_energy"]),
            "illuminates": ["android", "env_card"],
            "shadowed_by": ["android"],
        },
        # 4. Warm arena floor bounce positioned well below y=0 (never intersects feet/ankles; smooth low-variance fill)
        {
            "type": "light",
            "name": "floor_bounce",
            "shape": "rectangle",
            "translation": [0.8, -1.6, 1.6],
            "target": [0.0, 1.15, 0.0],
            "size": 6.0,
            "size_y": 6.0,
            "color": [1.0, 0.54, 0.22],
            "energy": float(cfg["floor_bounce_energy"]) * 2.4,
            "illuminates": ["android"],
            "shadowed_by": [],
        },
        # 5. Overhead-right industrial fill (balances side Angle exposure & cool/warm parity against front Angle)
        {
            "type": "light",
            "name": "arena_overhead",
            "shape": "rectangle",
            "translation": [3.8, 4.2, -1.0],
            "target": [0.0, 1.10, 0.0],
            "size": 3.8,
            "size_y": 2.8,
            "color": [0.80, 0.88, 1.0],
            "energy": float(cfg["arena_overhead_energy"]),
            "illuminates": ["android", "env_card"],
            "shadowed_by": ["android"],
        },
        # 6. Warm-dust ambient environment (gives grounded ambient floor + natural shadow density ~0.28..0.42)
        {
            "type": "light",
            "name": "arena_env",
            "shape": "environment",
            "color": list(cfg["env_rgb"]),
            "energy": 1.0,
        },
    ])

    if include_lookdev_spheres:
        nodes.extend(_lookdev_spheres(cam, angle))

    return {
        "version": 2,
        "render": {
            "resolution": [int(resolution[0]), int(resolution[1])],
            "fps": int(fps),
            "duration": f"{n_frames}/{fps}",
            "background": "transparent",
            "camera": "shot_cam",
            "motion_blur": motion_blur,
        },
        "composition": {
            "space": "3d",
            "view": {"program": "std/agx", "inputs": {"exposure": float(cfg["exposure"]), "look": "none"}},
        },
        "images": images,
        "geometry": geometry,
        "materials": materials,
        "nodes": nodes,
        "animation": animations,
    }
