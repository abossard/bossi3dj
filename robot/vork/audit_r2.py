"""Primary-source audits for Robot A look round 2:
  1. android.glb & giant.glb geometry, UVs, texel density, head contour, foot soles
  2. cameras.json frustum cones & floor intersections
  3. greeble_01 backdrop pixel stats & qtrle colr atom probe
  4. Hit 87 foot sole height (vork ask + mesh verts) vs uppercut_jab.bvh & dump.json + foot-to-shadow px gap
"""
import json
import math
import os
import struct
import subprocess
import sys

import numpy as np
from vork import Session

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "robot", "build"))
import mocap  # noqa: E402

ANDROID_GLB = os.path.join(REPO, "robot", "build", "gltf", "android.glb")
GIANT_GLB = os.path.join(REPO, "robot", "build", "gltf", "giant.glb")
CAMERAS_JSON = os.path.join(REPO, "robot", "build", "gltf", "cameras.json")
BVH_PATH = os.path.join(REPO, "robot", "build", "probe", "motion2", "bvh", "uppercut_jab.bvh")
DUMP_JSON = os.path.join(REPO, "robot", "build", "probe", "motion2", "dump.json")
PKG_DIR = os.path.join(REPO, "robot", "package", "v1")
OUT_DIR = os.path.join(REPO, "robot", "build", "probe", "vork", "r2")


def load_glb(path: str):
    data = open(path, "rb").read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + jlen])
    bin_start = 28 + jlen

    def read_acc(idx: int) -> np.ndarray:
        acc = gltf["accessors"][idx]
        bv = gltf["bufferViews"][acc["bufferView"]]
        off = bin_start + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        comp = {5120: "i1", 5121: "u1", 5122: "i2", 5123: "u2", 5125: "u4", 5126: "f4"}[acc["componentType"]]
        cnt = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[acc["type"]]
        stride = bv.get("byteStride", np.dtype(comp).itemsize * cnt)
        if stride == np.dtype(comp).itemsize * cnt:
            arr = np.frombuffer(data, dtype=comp, count=acc["count"] * cnt, offset=off)
            return arr.reshape(acc["count"], cnt).copy() if cnt > 1 else arr.copy()
        out = np.empty((acc["count"], cnt), dtype=comp)
        for i in range(acc["count"]):
            out[i] = np.frombuffer(data, dtype=comp, count=cnt, offset=off + i * stride)
        return out if cnt > 1 else out[:, 0]

    return gltf, read_acc


def node_local_mat(nd: dict) -> np.ndarray:
    if "matrix" in nd:
        return np.array(nd["matrix"], dtype=np.float64).reshape(4, 4).T
    m = np.eye(4, dtype=np.float64)
    if "translation" in nd:
        m[:3, 3] = nd["translation"]
    if "rotation" in nd:
        x, y, z, w = nd["rotation"]
        m[:3, :3] = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ], dtype=np.float64)
    if "scale" in nd:
        m[:3, :3] = m[:3, :3] * np.array(nd["scale"], dtype=np.float64)[None, :]
    return m


def audit_android_glb() -> dict:
    gltf, read_acc = load_glb(ANDROID_GLB)
    materials = [m.get("name") for m in gltf.get("materials", [])]
    mesh_to_nodes = {}
    for ni, nd in enumerate(gltf["nodes"]):
        if "mesh" in nd:
            mesh_to_nodes.setdefault(nd["mesh"], []).append({
                "idx": ni,
                "name": nd.get("name"),
                "translation": nd.get("translation"),
                "rotation": nd.get("rotation"),
                "scale": nd.get("scale"),
            })

    meshes_report = []
    mat_area = {m: 0.0 for m in materials}
    mat_tris = {m: 0 for m in materials}
    head_contour = []
    foot_verts_local = {}

    for mi, mesh in enumerate(gltf["meshes"]):
        mname = mesh.get("name", f"mesh_{mi}")
        nodes = mesh_to_nodes.get(mi, [])
        for pi, prim in enumerate(mesh["primitives"]):
            mat_idx = prim.get("material")
            mat_name = materials[mat_idx] if mat_idx is not None else "NONE"
            attrs = prim["attributes"]
            pos = read_acc(attrs["POSITION"]).astype(np.float64)
            nrm = read_acc(attrs["NORMAL"]).astype(np.float64) if "NORMAL" in attrs else None
            uv = read_acc(attrs["TEXCOORD_0"]).astype(np.float64) if "TEXCOORD_0" in attrs else None
            idx = read_acc(prim["indices"]) if "indices" in prim else np.arange(len(pos))
            tris = idx.reshape(-1, 3)

            p0, p1, p2 = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
            a3 = 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
            tot_a3 = float(a3.sum())
            mat_area[mat_name] = mat_area.get(mat_name, 0.0) + tot_a3
            mat_tris[mat_name] = mat_tris.get(mat_name, 0) + len(tris)

            uv_info = None
            if uv is not None:
                u0, u1, u2 = uv[tris[:, 0]], uv[tris[:, 1]], uv[tris[:, 2]]
                e1, e2 = u1 - u0, u2 - u0
                a2 = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
                valid = a3 > 1e-10
                # Texel density in UV units per metre: sqrt(a2 / a3)
                td = np.sqrt(np.maximum(a2[valid], 1e-18) / np.maximum(a3[valid], 1e-18))
                # Edge stretch distortion ratio per triangle: max(len2d/len3d) / min(len2d/len3d)
                d3_01 = np.linalg.norm(p1 - p0, axis=1)
                d3_12 = np.linalg.norm(p2 - p1, axis=1)
                d3_20 = np.linalg.norm(p0 - p2, axis=1)
                d2_01 = np.linalg.norm(u1 - u0, axis=1)
                d2_12 = np.linalg.norm(u2 - u1, axis=1)
                d2_20 = np.linalg.norm(u0 - u2, axis=1)
                s01 = d2_01 / np.maximum(d3_01, 1e-9)
                s12 = d2_12 / np.maximum(d3_12, 1e-9)
                s20 = d2_20 / np.maximum(d3_20, 1e-9)
                smax = np.maximum(np.maximum(s01, s12), s20)
                smin = np.minimum(np.minimum(s01, s12), s20)
                aniso = smax[valid] / np.maximum(smin[valid], 1e-9)
                uv_info = {
                    "u_range": [round(float(uv[:, 0].min()), 4), round(float(uv[:, 0].max()), 4)],
                    "v_range": [round(float(uv[:, 1].min()), 4), round(float(uv[:, 1].max()), 4)],
                    "area_uv": round(float(a2.sum()), 5),
                    "td_uv_per_m_p10_p50_p90": [round(float(x), 3) for x in np.percentile(td, [10, 50, 90])],
                    "stretch_p50_p95": [round(float(x), 3) for x in np.percentile(aniso, [50, 95])],
                    "zero_uv_tris": int((a2 < 1e-12).sum()),
                }

            meshes_report.append({
                "mesh": mname,
                "prim": pi,
                "mat": mat_name,
                "nodes": [n["name"] for n in nodes],
                "verts": len(pos),
                "tris": len(tris),
                "area_m2": round(tot_a3, 5),
                "bbox_min": [round(float(x), 4) for x in pos.min(axis=0)],
                "bbox_max": [round(float(x), 4) for x in pos.max(axis=0)],
                "has_normal": nrm is not None,
                "uv": uv_info,
            })

            node_names = [n["name"] for n in nodes]
            if any("HEAD" in nn for nn in node_names) and mat_name == "body":
                # Detailed angular contour around eye band y in [1.795, 1.835] and vertical profile at x=0
                band = pos[(pos[:, 1] >= 1.800) & (pos[:, 1] <= 1.828)]
                ang = np.degrees(np.arctan2(band[:, 0], band[:, 2]))
                for a0 in range(-120, 125, 10):
                    sel = band[(ang >= a0 - 5.0) & (ang < a0 + 5.0)]
                    if len(sel):
                        r = np.hypot(sel[:, 0], sel[:, 2])
                        p = sel[np.argmax(r)]
                        head_contour.append({
                            "az_deg": a0,
                            "r_max": round(float(r.max()), 5),
                            "xyz": [round(float(c), 5) for c in p],
                        })

            if any("FOOT" in nn for nn in node_names):
                for n in nodes:
                    foot_verts_local.setdefault(n["name"], []).append(pos)

    # Concatenate all prim verts per foot node
    foot_summary = {}
    for fname, arrs in foot_verts_local.items():
        all_v = np.vstack(arrs)
        foot_summary[fname] = {
            "verts": int(len(all_v)),
            "local_min": [round(float(x), 5) for x in all_v.min(axis=0)],
            "local_max": [round(float(x), 5) for x in all_v.max(axis=0)],
        }

    return {
        "materials": materials,
        "material_area_m2": {k: round(v, 4) for k, v in mat_area.items()},
        "material_tris": mat_tris,
        "meshes": meshes_report,
        "head_eye_contour": head_contour,
        "foot_summary": foot_summary,
        "foot_verts_raw": {k: np.vstack(v) for k, v in foot_verts_local.items()},
    }


def audit_giant_glb() -> dict:
    gltf, _ = load_glb(GIANT_GLB)
    parents = {}
    for i, nd in enumerate(gltf["nodes"]):
        for c in nd.get("children", []):
            parents[c] = i

    def world_mat(i):
        m = node_local_mat(gltf["nodes"][i])
        while i in parents:
            i = parents[i]
            m = node_local_mat(gltf["nodes"][i]) @ m
        return m

    gmin = np.array([1e9, 1e9, 1e9])
    gmax = np.array([-1e9, -1e9, -1e9])
    for i, nd in enumerate(gltf["nodes"]):
        if "mesh" in nd:
            w = world_mat(i)
            for prim in gltf["meshes"][nd["mesh"]]["primitives"]:
                acc = gltf["accessors"][prim["attributes"]["POSITION"]]
                if "min" in acc and "max" in acc:
                    mn, mx = acc["min"], acc["max"]
                    for x in (mn[0], mx[0]):
                        for y in (mn[1], mx[1]):
                            for z in (mn[2], mx[2]):
                                p = (w @ np.array([x, y, z, 1.0]))[:3]
                                gmin = np.minimum(gmin, p)
                                gmax = np.maximum(gmax, p)
    return {
        "materials": [m.get("name") for m in gltf.get("materials", [])],
        "animations": [a.get("name") for a in gltf.get("animations", [])],
        "mesh_count": len(gltf.get("meshes", [])),
        "rest_bbox_min": [round(float(x), 3) for x in gmin],
        "rest_bbox_max": [round(float(x), 3) for x in gmax],
        "rest_size": [round(float(x), 3) for x in (gmax - gmin)],
    }


def audit_cameras_and_backdrops() -> dict:
    cams = json.load(open(CAMERAS_JSON))["cameras"]
    out = {"cameras": {}, "greeble_01": {}}
    fwds = {}
    for name in ("front", "side"):
        c = cams[name]
        m = np.array(c["matrix"], dtype=np.float64).reshape(4, 4).T
        pos = m[:3, 3]
        right = m[:3, 0]
        up = m[:3, 1]
        fwd = -m[:3, 2]
        fwds[name] = fwd
        hfov = 2.0 * math.degrees(math.atan((c["sensor_width"] * 0.5) / c["lens"]))
        vfov = 2.0 * math.degrees(math.atan((c["sensor_width"] * (1080.0 / 1920.0) * 0.5) / c["lens"]))
        t_y0 = -pos[1] / fwd[1] if abs(fwd[1]) > 1e-6 else None
        # Compute left/right horizontal frustum ray directions on XZ plane
        tan_h = (c["sensor_width"] * 0.5) / c["lens"]
        ray_l = fwd - tan_h * right
        ray_r = fwd + tan_h * right
        ray_l /= np.linalg.norm(ray_l)
        ray_r /= np.linalg.norm(ray_r)
        # Frustum ray intersections at z_dist = 15, 25 m
        out["cameras"][name] = {
            "pos": [round(float(x), 4) for x in pos],
            "fwd": [round(float(x), 4) for x in fwd],
            "right": [round(float(x), 4) for x in right],
            "up": [round(float(x), 4) for x in up],
            "lens_mm": c["lens"],
            "hfov_deg": round(hfov, 2),
            "vfov_deg": round(vfov, 2),
            "center_y0_hit": [round(float(x), 3) for x in (pos + t_y0 * fwd)] if (t_y0 and t_y0 > 0) else "above_horizon",
            "at_20m_center": [round(float(x), 3) for x in (pos + 20.0 * fwd)],
            "ray_left_xz": [round(float(ray_l[0]), 4), round(float(ray_l[2]), 4)],
            "ray_right_xz": [round(float(ray_r[0]), 4), round(float(ray_r[2]), 4)],
            "az_center_deg": round(math.degrees(math.atan2(fwd[0], fwd[2])), 2),
        }

        # Backdrop pixel check
        p = os.path.join(PKG_DIR, "backdrop", "greeble_01", f"{name}.mov")
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", p, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            check=True, capture_output=True,
        ).stdout
        im = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3).astype(np.float32) / 255.0
        luma = 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
        fl = luma[int(1080 * 0.65):, :]
        out["greeble_01"][name] = {
            "rgb_mean": [round(float(x), 4) for x in im.mean(axis=(0, 1))],
            "luma_p5_p50_p90_p95": [round(float(x), 4) for x in np.percentile(luma, [5, 50, 90, 95])],
            "floor_luma_p5_p50_p95": [round(float(x), 4) for x in np.percentile(fl, [5, 50, 95])],
        }

    out["front_side_angle_deg"] = round(
        math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(fwds["front"], fwds["side"])))))), 2
    )
    return out


def parse_bvh_foot_heights(path: str) -> dict:
    """Parse BVH hierarchy and evaluate world Y of LeftFoot, LeftToeBase, RightFoot, RightToeBase per frame."""
    lines = [l.strip() for l in open(path, encoding="utf-8")]
    joints = []
    stack = []
    i = 0
    while i < len(lines):
        tok = lines[i].split()
        if not tok:
            i += 1
            continue
        if tok[0] in ("ROOT", "JOINT"):
            j = {
                "name": tok[1],
                "parent": stack[-1] if stack else -1,
                "offset": np.zeros(3),
                "channels": [],
                "end_offset": None,
            }
            joints.append(j)
            stack.append(len(joints) - 1)
        elif tok[0] == "End":
            # Read End Site offset
            i += 1
            while i < len(lines) and not lines[i].startswith("OFFSET"):
                i += 1
            off = [float(x) for x in lines[i].split()[1:4]]
            joints[stack[-1]]["end_offset"] = np.array(off, dtype=np.float64)
            while i < len(lines) and lines[i] != "}":
                i += 1
        elif tok[0] == "OFFSET":
            joints[stack[-1]]["offset"] = np.array([float(x) for x in tok[1:4]], dtype=np.float64)
        elif tok[0] == "CHANNELS":
            joints[stack[-1]]["channels"] = tok[2:]
        elif tok[0] == "}":
            stack.pop()
        elif tok[0] == "MOTION":
            i += 1
            break
        i += 1

    n_frames = int(lines[i].split(":")[1].strip())
    frame_time = float(lines[i + 1].split(":")[1].strip())
    motion_lines = [l for l in lines[i + 2:] if l]

    def rot_mat(axis: str, deg: float) -> np.ndarray:
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)
        if axis == "X":
            return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        if axis == "Y":
            return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

    name_to_idx = {j["name"]: idx for idx, j in enumerate(joints)}
    targets = [k for k in ("mixamorig:LeftFoot", "mixamorig:LeftToeBase", "mixamorig:RightFoot", "mixamorig:RightToeBase") if k in name_to_idx]

    per_frame = []
    for f, ml in enumerate(motion_lines):
        vals = [float(x) for x in ml.split()]
        pos_w = [None] * len(joints)
        rot_w = [None] * len(joints)
        k = 0
        for ji, j in enumerate(joints):
            t_local = j["offset"].copy()
            r_local = np.eye(3)
            for ch in j["channels"]:
                v = vals[k]
                k += 1
                if ch == "Xposition":
                    t_local[0] += v
                elif ch == "Yposition":
                    t_local[1] += v
                elif ch == "Zposition":
                    t_local[2] += v
                elif ch == "Xrotation":
                    r_local = r_local @ rot_mat("X", v)
                elif ch == "Yrotation":
                    r_local = r_local @ rot_mat("Y", v)
                elif ch == "Zrotation":
                    r_local = r_local @ rot_mat("Z", v)
            p = j["parent"]
            if p < 0:
                pos_w[ji] = t_local
                rot_w[ji] = r_local
            else:
                pos_w[ji] = pos_w[p] + rot_w[p] @ t_local
                rot_w[ji] = rot_w[p] @ r_local
        row = {"bvh_frame_0based": f, "bvh_frame_1based": f + 1}
        for t in targets:
            ji = name_to_idx[t]
            short = t.split(":")[-1]
            row[short + "_xyz"] = [round(float(x), 4) for x in pos_w[ji]]
            if joints[ji]["end_offset"] is not None:
                tip = pos_w[ji] + rot_w[ji] @ joints[ji]["end_offset"]
                row[short + "_end_y"] = round(float(tip[1]), 4)
        per_frame.append(row)

    return {"n_frames": n_frames, "frame_time": frame_time, "targets": targets, "frames": per_frame}


def audit_hit87_foot(foot_verts_raw: dict) -> dict:
    # 1. Query vork ask transforms for m2000.FOOT and m2000.FOOT.001 on frames 80..95
    frames_q = list(range(80, 96))
    times = [f"{f}/30" for f in frames_q]
    probe_scene = {
        "version": 2,
        "render": {"resolution": [64, 64], "fps": 30, "duration": "116/30", "camera": "cam"},
        "nodes": [
            {"type": "camera", "name": "cam", "translation": [0.0, 1.0, 4.0]},
            {"type": "asset", "name": "android", "file": os.path.abspath(ANDROID_GLB)},
        ],
        "animation": [{"clip": {"target": "android", "name": "mocap_uppercut_jab"}}],
    }
    foot_names = sorted(foot_verts_raw.keys())
    with Session() as sess:
        sess.open(probe_scene, base=REPO)
        qs = [{"node": f"android/{fn}", "read": "transform", "at": times} for fn in foot_names]
        # Also query point.foot_l and point.foot_r to verify which mesh is L vs R!
        qs.append({"node": "android/point.foot_l", "read": "transform", "at": ["0/30", "87/30"]})
        qs.append({"node": "android/point.foot_r", "read": "transform", "at": ["0/30", "87/30"]})
        ans = sess.ask(qs)

    # Identify which mesh corresponds to foot_l vs foot_r at frame 0
    pt_l_f0 = np.array(ans[-2][0]).reshape(4, 4).T[:3, 3]
    pt_r_f0 = np.array(ans[-1][0]).reshape(4, 4).T[:3, 3]
    # Also compute rest f=0 transforms for foot_names
    with Session() as sess:
        sess.open(probe_scene, base=REPO)
        ans_f0 = sess.ask([{"node": f"android/{fn}", "read": "transform", "at": ["0/30"]} for fn in foot_names])

    side_map = {}
    for fi, fn in enumerate(foot_names):
        m0 = np.array(ans_f0[fi][0]).reshape(4, 4).T
        verts = foot_verts_raw[fn]
        vh = np.hstack([verts, np.ones((len(verts), 1))])
        vw = (m0 @ vh.T).T[:, :3]
        ctr = vw.mean(axis=0)
        dl = float(np.linalg.norm(ctr - pt_l_f0))
        dr = float(np.linalg.norm(ctr - pt_r_f0))
        side_map[fn] = "foot_l" if dl < dr else "foot_r"

    # Compute true min sole height above y=0 across frames 80..95
    clip = mocap.CLIPS["mocap_uppercut_jab"]
    tl = mocap.timeline(clip)
    seg = clip.segments[0]
    bvh = parse_bvh_foot_heights(BVH_PATH)
    dump = json.load(open(DUMP_JSON))["moves"]["mocap_uppercut_jab"]

    # Find BVH floor baseline (5th percentile of min foot/toe Y across whole BVH clip)
    bvh_l_ys = [min(r["LeftFoot_xyz"][1], r["LeftToeBase_xyz"][1], r.get("LeftToeBase_end_y", 99.0)) for r in bvh["frames"]]
    bvh_r_ys = [min(r["RightFoot_xyz"][1], r["RightToeBase_xyz"][1], r.get("RightToeBase_end_y", 99.0)) for r in bvh["frames"]]
    bvh_l_floor = float(np.percentile(bvh_l_ys, 5))
    bvh_r_floor = float(np.percentile(bvh_r_ys, 5))

    rows = []
    for idx, f in enumerate(frames_q):
        stream, seg_i = tl[f]
        src_1based = mocap.source_frame(seg, seg_i, first=1) if stream == 0 else None
        bvh_row = bvh["frames"][src_1based - 1] if (src_1based and 1 <= src_1based <= len(bvh["frames"])) else None

        entry = {
            "clip_frame": f,
            "stream": stream,
            "src_frame_1based": src_1based,
        }
        for fi, fn in enumerate(foot_names):
            m = np.array(ans[fi][idx]).reshape(4, 4).T
            verts = foot_verts_raw[fn]
            vh = np.hstack([verts, np.ones((len(verts), 1))])
            vw = (m @ vh.T).T[:, :3]
            side = side_map[fn]
            entry[f"{side}_mesh"] = fn
            entry[f"{side}_min_y_m"] = round(float(vw[:, 1].min()), 5)
            entry[f"{side}_p01_y_m"] = round(float(np.percentile(vw[:, 1], 1)), 5)
            # Horizontal ankle/center position for tracking travel
            ctr = vw.mean(axis=0)
            entry[f"{side}_ctr_xz"] = [round(float(ctr[0]), 4), round(float(ctr[2]), 4)]

        # Cross-check dump.json (Blender sole height in Z-up!)
        df = dump["frames"][f]
        entry["dump_foot_l_z_min"] = round(float(min(df["heel_l"][2], df["toe_l"][2])), 5) if "heel_l" in df else None
        entry["dump_foot_r_z_min"] = round(float(min(df["heel_r"][2], df["toe_r"][2])), 5) if "heel_r" in df else None
        entry["dump_heel_l_z"] = round(float(df["heel_l"][2]), 5) if "heel_l" in df else None
        entry["dump_toe_l_z"] = round(float(df["toe_l"][2]), 5) if "toe_l" in df else None
        entry["dump_heel_r_z"] = round(float(df["heel_r"][2]), 5) if "heel_r" in df else None
        entry["dump_toe_r_z"] = round(float(df["toe_r"][2]), 5) if "toe_r" in df else None
        if bvh_row:
            entry["bvh_l_min_y_above_floor_m"] = round(
                min(bvh_row["LeftFoot_xyz"][1], bvh_row["LeftToeBase_xyz"][1], bvh_row.get("LeftToeBase_end_y", 99.0)) - bvh_l_floor, 5
            )
            entry["bvh_r_min_y_above_floor_m"] = round(
                min(bvh_row["RightFoot_xyz"][1], bvh_row["RightToeBase_xyz"][1], bvh_row.get("RightToeBase_end_y", 99.0)) - bvh_r_floor, 5
            )
            entry["bvh_l_xz"] = [round(bvh_row["LeftFoot_xyz"][0], 4), round(bvh_row["LeftFoot_xyz"][2], 4)]
            entry["bvh_r_xz"] = [round(bvh_row["RightFoot_xyz"][0], 4), round(bvh_row["RightFoot_xyz"][2], 4)]
        rows.append(entry)

    # Measure projected foot-to-shadow vertical gap in pixels at frame 87 on both Angles
    # using existing Round 1 beauty and shadow passes
    gap_report = {}
    for angle in ("front", "side"):
        cid = f"mocap_uppercut_jab__{angle}"
        cd = json.load(open(os.path.join(PKG_DIR, "clip_data", f"{cid}.json")))["frames"][87]
        b_path = os.path.join(PKG_DIR, "beauty", f"{cid}.mov")
        s_path = os.path.join(PKG_DIR, "shadow", f"{cid}.mov")
        # Extract frame 87
        b_raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", b_path, "-vf", "select=eq(n\\,87)", "-vframes", "1", "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
            check=True, capture_output=True,
        ).stdout
        s_raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", s_path, "-vf", "select=eq(n\\,87)", "-vframes", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
            check=True, capture_output=True,
        ).stdout
        alpha = np.frombuffer(b_raw, np.uint8).reshape(1080, 1920, 4)[..., 3]
        sh = np.frombuffer(s_raw, np.uint8).reshape(1080, 1920).astype(np.float32) / 255.0

        # Project exact 3D lowest vertex of each foot AND its y=0 floor shadow point
        cams = json.load(open(CAMERAS_JSON))["cameras"][angle]
        m_cam = np.array(cams["matrix"], dtype=np.float64).reshape(4, 4).T
        m_inv = np.linalg.inv(m_cam)
        lens = float(cams["lens"])
        sw = float(cams["sensor_width"])

        def proj(p_world):
            pc = (m_inv @ np.array([p_world[0], p_world[1], p_world[2], 1.0]))[:3]
            z = -pc[2]
            u = 0.5 + (pc[0] / z) * (lens / sw)
            v = 0.5 - (pc[1] / z) * (lens / (sw * 1080.0 / 1920.0))
            return u * 1920.0, v * 1080.0

        # Also check key light ray projection of lowest vertex onto y=0
        key_pos = np.array([2.4, 5.2, 3.2])
        ang_info = {}
        idx87 = frames_q.index(87)
        for fi, fn in enumerate(foot_names):
            side = side_map[fn]
            m = np.array(ans[fi][idx87]).reshape(4, 4).T
            verts = foot_verts_raw[fn]
            vh = np.hstack([verts, np.ones((len(verts), 1))])
            vw = (m @ vh.T).T[:, :3]
            imin = int(np.argmin(vw[:, 1]))
            p_sole = vw[imin]
            p_drop = np.array([p_sole[0], 0.0, p_sole[2]])
            # Shadow ray from key_pos through p_sole to y=0
            t_sh = -key_pos[1] / (p_sole[1] - key_pos[1])
            p_sh = key_pos + t_sh * (p_sole - key_pos)
            u_sole, v_sole = proj(p_sole)
            u_drop, v_drop = proj(p_drop)
            u_sh, v_sh = proj(p_sh)

            # Also check actual rendered pixels vertically below u_sole
            ix = int(round(u_sole))
            col_a = alpha[:, max(0, ix - 4):min(1920, ix + 5)].max(axis=1)
            col_s = sh[:, max(0, ix - 4):min(1920, ix + 5)].min(axis=1)
            # Lowest alpha > 127 near v_sole
            foot_ys = np.where((col_a > 127) & (np.arange(1080) >= int(v_sole) - 40) & (np.arange(1080) <= int(v_sole) + 40))[0]
            sole_px_y = int(foot_ys.max()) if len(foot_ys) else int(round(v_sole))
            # Shadow below sole_px_y (where sh < 0.85)
            sh_ys = np.where((col_s < 0.85) & (np.arange(1080) > sole_px_y) & (np.arange(1080) < sole_px_y + 120))[0]
            sh_top_y = int(sh_ys.min()) if len(sh_ys) else None
            ang_info[side] = {
                "sole_world_xyz": [round(float(x), 4) for x in p_sole],
                "sole_proj_px": [round(u_sole, 1), round(v_sole, 1)],
                "floor_below_proj_px": [round(u_drop, 1), round(v_drop, 1)],
                "key_shadow_proj_px": [round(u_sh, 1), round(v_sh, 1)],
                "vertical_gap_to_floor_px": round(v_drop - v_sole, 1),
                "vertical_gap_to_key_shadow_px": round(v_sh - v_sole, 1),
                "rendered_sole_bottom_y": sole_px_y,
                "rendered_shadow_top_y": sh_top_y,
                "rendered_pixel_gap_y": (sh_top_y - sole_px_y) if sh_top_y is not None else None,
            }
        gap_report[angle] = ang_info

    return {
        "side_map": side_map,
        "mocap_layout_start": mocap.layout(clip),
        "bvh_floor_baseline_y": {"left": round(bvh_l_floor, 5), "right": round(bvh_r_floor, 5)},
        "dump_keys_sample": list(dump["frames"][87].keys()),
        "frames_80_95": rows,
        "frame87_shadow_gap": gap_report,
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    and_rep = audit_android_glb()
    foot_verts = and_rep.pop("foot_verts_raw")
    giant_rep = audit_giant_glb()
    cam_rep = audit_cameras_and_backdrops()
    hit87_rep = audit_hit87_foot(foot_verts)

    full = {
        "android": and_rep,
        "giant": giant_rep,
        "cameras_and_backdrops": cam_rep,
        "hit87_foot_audit": hit87_rep,
    }
    out_path = os.path.join(OUT_DIR, "primary_audit.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(full, f, indent=2)
    print(f"Wrote {out_path}")
    print("\n--- ANDROID MATERIALS ---")
    print(json.dumps({"area_m2": and_rep["material_area_m2"], "tris": and_rep["material_tris"]}, indent=2))
    print("\n--- GIANT ---")
    print(json.dumps(giant_rep, indent=2))
    print("\n--- CAMERAS & BACKDROPS ---")
    print(json.dumps(cam_rep, indent=2))
    print("\n--- HIT 87 FOOT TABLE (frames 80..95) ---")
    print(f"side_map={hit87_rep['side_map']} bvh_floor={hit87_rep['bvh_floor_baseline_y']} dump_keys={hit87_rep['dump_keys_sample']}")
    for r in hit87_rep["frames_80_95"]:
        print(
            f"f={r['clip_frame']:2d} src={str(r['src_frame_1based']):>3s} | "
            f"L_min_y={r['foot_l_min_y_m']:+.4f} R_min_y={r['foot_r_min_y_m']:+.4f} | "
            f"bvh_L={r.get('bvh_l_min_y_above_floor_m')} bvh_R={r.get('bvh_r_min_y_above_floor_m')} | "
            f"L_xz={r['foot_l_ctr_xz']} R_xz={r['foot_r_ctr_xz']}"
        )
    print("\n--- HIT 87 PROJECTED PIXEL GAP ---")
    print(json.dumps(hit87_rep["frame87_shadow_gap"], indent=2))


if __name__ == "__main__":
    main()
