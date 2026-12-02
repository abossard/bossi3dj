#!/usr/bin/env python3
"""Single-command measurement harness for Kit Goals 1 & 2 (WebGPU in WKWebView + Syphon readback).

Drives ONE long-lived three-host process through tools/three_host.py (never launching extra windows),
switching scenes, queries, reports, and capture modes over the per-slot HTTP control API.

Writes docs/port/kit-capture.json with:
  1. WebGPU capability, rgba16float HDR, timestamp-query + Metal hardware cross-check,
     performance.now() quantization (COI off vs on), compile times, and 4x MSAA DVFS calibration
  2. Lossless PNG pixel + edge + raw Syphon MTLTexture alpha/IOSurface color-space verification
     (1080p WebGPU ipc, scaled 1280x720 and 960x540 -> Metal upscale, legacy embedded WebGL2 proof)
  3. Calibrated 0, 4, 8, and 12 ms load rows (60 s syphon_probe monitor + 50-step syphon_probe latency
     + clock-domain-labeled page/host stage breakdown + dropped counters)
  4. Ring depth (2 vs 3), in-flight cap (1 vs 2), staging mode (direct vs copy), scaled transfer
     (1280x720, 960x540 -> Metal upscale), SCK comparison at 4 ms headline load, and live `sample`
     profiler summary for three-host, WebKit.GPU, and WebKit.WebContent
  5. SCK diagnosis (proof WebGL2, kit/smoke, webgpu_probe visible vs occluded, codesign, tccd/replayd)
  6. 10-minute soak at 1080p under calibrated 8 ms load tier (PIDs, RSS, ri_phys_footprint slopes,
     lsof fd counts at start & minute 10, DiagnosticReports check, device.lost/uncapturederror,
     and minute-10 live Syphon check)

Usage:
    python3 three/tests/kit_capture_measure.py
"""
import argparse
import ctypes
import datetime
import glob
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import time
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "three", "tests"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gate0b_measure as gm  # noqa: E402
import three_host as th  # noqa: E402

HOST_BIN = os.path.join(ROOT, "three", "host", "target", "release", "three-host")
PROBE_SCENE = os.path.join(ROOT, "three", "tests", "webgpu_probe")
PROBE_DIST = os.path.realpath(os.path.join(PROBE_SCENE, "dist"))
SMOKE_SCENE = os.path.join(ROOT, "three", "kit", "smoke")
SMOKE_DIST = os.path.realpath(os.path.join(SMOKE_SCENE, "dist"))
KIT_BUILD = os.path.join(ROOT, "three", "kit", "build.mjs")
OUT_DEFAULT = os.path.join(ROOT, "docs", "port", "kit-capture.json")

ALPHA_SRC = os.path.join(ROOT, "three", "tests", "syphon_alpha_check.m")
ALPHA_BIN = os.path.join(ROOT, "three", "tests", "dist", "syphon_alpha_check")
METAL_TS_SRC = os.path.join(ROOT, "three", "tests", "metal_timestamp_crosscheck.m")
METAL_TS_BIN = os.path.join(ROOT, "three", "tests", "dist", "metal_timestamp_crosscheck")
OBS_SRC = os.path.join(ROOT, "three", "tests", "window_observer.m")
OBS_BIN = os.path.join(ROOT, "three", "tests", "dist", "window_observer")

TEST_PORT = 19201
PAGE_PORT = 19210
SLOT_NAME = "a"
SYPHON_NAME = "THREE_TEST_CAP"
LOAD_LIMIT = 10.0


def log(msg):
    ts = time.strftime("%H:%M:%S")
    print(f"[kit-measure {ts}] {msg}", file=sys.stderr, flush=True)


# ---------- macOS kernel physical footprint (non-suspending proc_pid_rusage) ----------

class _RUsageInfoV4(ctypes.Structure):
    _fields_ = [
        ("ri_uuid", ctypes.c_uint8 * 16),
        ("ri_user_time", ctypes.c_uint64),
        ("ri_system_time", ctypes.c_uint64),
        ("ri_pkg_idle_wkups", ctypes.c_uint64),
        ("ri_interrupt_wkups", ctypes.c_uint64),
        ("ri_pageins", ctypes.c_uint64),
        ("ri_wired_size", ctypes.c_uint64),
        ("ri_resident_size", ctypes.c_uint64),
        ("ri_phys_footprint", ctypes.c_uint64),
        ("ri_proc_start_abstime", ctypes.c_uint64),
        ("ri_proc_exit_abstime", ctypes.c_uint64),
        ("ri_child_user_time", ctypes.c_uint64),
        ("ri_child_system_time", ctypes.c_uint64),
        ("ri_child_pkg_idle_wkups", ctypes.c_uint64),
        ("ri_child_interrupt_wkups", ctypes.c_uint64),
        ("ri_child_pageins", ctypes.c_uint64),
        ("ri_child_elapsed_abstime", ctypes.c_uint64),
        ("ri_diskio_bytesread", ctypes.c_uint64),
        ("ri_diskio_byteswritten", ctypes.c_uint64),
        ("ri_cpu_time_qos_default", ctypes.c_uint64),
        ("ri_cpu_time_qos_maintenance", ctypes.c_uint64),
        ("ri_cpu_time_qos_background", ctypes.c_uint64),
        ("ri_cpu_time_qos_utility", ctypes.c_uint64),
        ("ri_cpu_time_qos_legacy", ctypes.c_uint64),
        ("ri_cpu_time_qos_user_initiated", ctypes.c_uint64),
        ("ri_cpu_time_qos_user_interactive", ctypes.c_uint64),
        ("ri_billed_system_time", ctypes.c_uint64),
        ("ri_serviced_system_time", ctypes.c_uint64),
        ("ri_logical_writes", ctypes.c_uint64),
        ("ri_lifetime_max_phys_footprint", ctypes.c_uint64),
    ]


_LIBPROC = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
_LIBPROC.proc_pid_rusage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
_LIBPROC.proc_pid_rusage.restype = ctypes.c_int


def sample_proc_memory(pid):
    if pid is None:
        return None
    buf = (ctypes.c_uint8 * 512)()
    rc = _LIBPROC.proc_pid_rusage(int(pid), 4, buf)
    if rc != 0:
        return {"pid": pid, "alive": False}
    info = _RUsageInfoV4.from_buffer(buf)
    mib = 1024.0 * 1024.0
    return {
        "pid": int(pid),
        "alive": True,
        "rss_mb": round(info.ri_resident_size / mib, 3),
        "phys_footprint_mb": round(info.ri_phys_footprint / mib, 3),
        "max_phys_footprint_mb": round(info.ri_lifetime_max_phys_footprint / mib, 3),
    }


def count_open_fds(pid):
    if pid is None:
        return None
    try:
        r = subprocess.run(["lsof", "-nP", "-p", str(int(pid))], capture_output=True, text=True, timeout=10)
        lines = [ln for ln in r.stdout.splitlines()[1:] if ln.strip()]
        return len(lines)
    except Exception:
        return None


def list_crash_reports():
    diag_dir = os.path.expanduser("~/Library/Logs/DiagnosticReports")
    if not os.path.isdir(diag_dir):
        return []
    out = []
    for p in sorted(glob.glob(os.path.join(diag_dir, "*"))):
        b = os.path.basename(p)
        if any(k in b for k in ("three-host", "syphon_probe", "WebKit.GPU", "WebKit.WebContent")):
            out.append(b)
    return out


def list_webkit_pids():
    out = subprocess.check_output(["ps", "-eo", "pid,comm"]).decode("utf-8", "replace").splitlines()
    gpu, web = set(), set()
    for line in out[1:]:
        parts = line.strip().split(None, 1)
        if len(parts) != 2:
            continue
        try:
            pid = int(parts[0])
        except ValueError:
            continue
        comm = parts[1]
        if "WebKit.GPU" in comm:
            gpu.add(pid)
        elif "WebKit.WebContent" in comm:
            web.add(pid)
    return gpu, web


def machine_status():
    load_1m = round(os.getloadavg()[0], 2)
    out = subprocess.check_output(["ps", "-eo", "pid,pcpu,comm,args"]).decode("utf-8", "replace").splitlines()
    blender_gui, blender_headless, godot_gui, magic_apps, chrome_gpu = [], [], [], [], []
    for line in out[1:]:
        parts = line.strip().split(None, 3)
        if len(parts) < 4:
            continue
        pid, _pcpu, comm, args = parts
        if comm.endswith("/Blender") or "/Blender.app/Contents/MacOS/Blender" in comm:
            if " -b " in f" {args} " or "--background" in args:
                blender_headless.append(int(pid))
            else:
                blender_gui.append(int(pid))
        elif "/Godot_mono.app/Contents/MacOS/Godot" in comm:
            if "--headless" not in args:
                godot_gui.append(int(pid))
        elif "Magic" in comm and ".app/Contents/MacOS/" in comm:
            magic_apps.append(int(pid))
        elif "Google Chrome.app/Contents/MacOS/Google Chrome" in comm:
            chrome_gpu.append(int(pid))

    concurrent_gpu = []
    if blender_gui:
        concurrent_gpu.append(f"Blender GUI ({blender_gui})")
    if godot_gui:
        concurrent_gpu.append(f"Godot GUI ({godot_gui})")
    if magic_apps:
        concurrent_gpu.append(f"Magic ({magic_apps})")
    if chrome_gpu:
        concurrent_gpu.append(f"Google Chrome ({chrome_gpu})")
    if blender_headless:
        concurrent_gpu.append(f"Blender headless CPU ({blender_headless})")

    return {
        "load_1m": load_1m,
        "fps_trustworthy": bool(load_1m < LOAD_LIMIT and not blender_gui and not godot_gui and not chrome_gpu),
        "blender_gui_pids": blender_gui,
        "blender_headless_pids": blender_headless,
        "godot_gui_pids": godot_gui,
        "magic_pids": magic_apps,
        "chrome_pids": chrome_gpu,
        "concurrent_gpu_processes": concurrent_gpu,
    }


def linear_slope(xs, ys):
    if len(xs) < 2 or len(xs) != len(ys):
        return 0.0
    n = float(len(xs))
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    return round(num / den, 4) if den > 1e-12 else 0.0


# ---------- Helper native binaries ----------

def ensure_helpers():
    os.makedirs(os.path.dirname(ALPHA_BIN), exist_ok=True)
    if not os.path.exists(ALPHA_BIN) or os.path.getmtime(ALPHA_SRC) > os.path.getmtime(ALPHA_BIN):
        subprocess.run(
            [
                "clang", "-ObjC", "-fobjc-arc", "-O2", "-Wall", "-Wextra", "-Wno-unused-parameter",
                "-F", gm.FRAMEWORKS,
                "-framework", "Syphon", "-framework", "Metal", "-framework", "Foundation",
                "-framework", "QuartzCore", "-framework", "IOSurface", "-framework", "CoreGraphics",
                f"-Wl,-rpath,{gm.FRAMEWORKS}",
                ALPHA_SRC, "-o", ALPHA_BIN,
            ],
            check=True,
        )
    if not os.path.exists(METAL_TS_BIN) or os.path.getmtime(METAL_TS_SRC) > os.path.getmtime(METAL_TS_BIN):
        subprocess.run(
            [
                "clang", "-ObjC", "-fobjc-arc", "-O2", "-Wall", "-Wextra",
                "-framework", "Metal", "-framework", "Foundation",
                METAL_TS_SRC, "-o", METAL_TS_BIN,
            ],
            check=True,
        )
    if not os.path.exists(OBS_BIN) or os.path.getmtime(OBS_SRC) > os.path.getmtime(OBS_BIN):
        subprocess.run(
            [
                "clang", "-ObjC", "-fobjc-arc", "-O2", "-Wall", "-Wextra",
                "-framework", "AppKit", "-framework", "CoreGraphics", "-framework", "Foundation",
                OBS_SRC, "-o", OBS_BIN,
            ],
            check=True,
        )


def run_alpha_check(syphon_name):
    r = subprocess.run([ALPHA_BIN, "--server", syphon_name, "--timeout", "8"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"syphon_alpha_check failed ({r.returncode}): {r.stderr.strip()}")
    return json.loads(r.stdout)


def run_metal_timestamp_crosscheck():
    r = subprocess.run([METAL_TS_BIN], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


# ---------- Pure-Python lossless PNG decoder + calibration chart + edge error math ----------

def decode_png(path):
    raw = open(path, "rb").read()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG file")
    pos = 8
    idat = bytearray()
    w = h = bit_depth = color_type = 0
    while pos < len(raw):
        ln, ctype = struct.unpack(">I4s", raw[pos:pos + 8])
        cdata = raw[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if ctype == b"IHDR":
            w, h, bit_depth, color_type = struct.unpack(">IIBB", cdata[:10])
        elif ctype == b"IDAT":
            idat.extend(cdata)
    if bit_depth != 8 or color_type not in (2, 6):
        raise ValueError(f"unsupported PNG bit_depth={bit_depth} color_type={color_type}")
    dec = zlib.decompress(bytes(idat))
    bpp = 4 if color_type == 6 else 3
    stride = w * bpp
    img = bytearray(w * h * bpp)

    def paeth(a, b, c):
        pv = a + b - c
        pa, pb, pc = abs(pv - a), abs(pv - b), abs(pv - c)
        if pa <= pb and pa <= pc:
            return a
        return b if pb <= pc else c

    for y in range(h):
        ft = dec[y * (stride + 1)]
        row_in = dec[y * (stride + 1) + 1:(y + 1) * (stride + 1)]
        row_off = y * stride
        prev_off = (y - 1) * stride
        for i in range(stride):
            xval = row_in[i]
            a = img[row_off + i - bpp] if i >= bpp else 0
            b = img[prev_off + i] if y > 0 else 0
            c = img[prev_off + i - bpp] if (y > 0 and i >= bpp) else 0
            if ft == 0:
                v = xval
            elif ft == 1:
                v = (xval + a) & 0xFF
            elif ft == 2:
                v = (xval + b) & 0xFF
            elif ft == 3:
                v = (xval + ((a + b) >> 1)) & 0xFF
            elif ft == 4:
                v = (xval + paeth(a, b, c)) & 0xFF
            else:
                raise ValueError(f"unknown PNG filter type {ft}")
            img[row_off + i] = v
    return w, h, bpp, stride, img


def patch_mean_rgba(img, stride, bpp, x0, y0, x1, y1, step=2):
    sr = sg = sb = sa = cnt = 0
    for yy in range(y0, y1, step):
        base = yy * stride
        for xx in range(x0, x1, step):
            o = base + xx * bpp
            sr += img[o]
            sg += img[o + 1]
            sb += img[o + 2]
            sa += img[o + 3] if bpp == 4 else 255
            cnt += 1
    if cnt == 0:
        return [0.0, 0.0, 0.0, 0.0]
    return [round(sr / cnt, 2), round(sg / cnt, 2), round(sb / cnt, 2), round(sa / cnt, 2)]


def measure_notch_edge_profile(img, stride, bpp):
    """Samples horizontal luma across the crisp white->black notch boundary at x=110 (y=130)
    to quantify scaled-transfer edge blur and gamma-space vs linear-space filtering bias."""
    y = 130
    base = y * stride
    profile = []
    transition_px = 0
    midpoint_vals = []
    for x in range(104, 117):
        o = base + x * bpp
        val = round((img[o] + img[o + 1] + img[o + 2]) / 3.0, 2)
        profile.append({"x": x, "srgb": val})
        if 10.0 < val < 245.0:
            transition_px += 1
            midpoint_vals.append(val)
    return {
        "y": y,
        "x_range": [104, 116],
        "transition_width_px": transition_px,
        "transition_values_srgb": midpoint_vals,
        "profile": profile,
    }


def _agx_srgb_rgb255(rgb):
    srgb_to_2020 = [[0.6274, 0.0691, 0.0164], [0.3293, 0.9195, 0.0880], [0.0433, 0.0113, 0.8956]]
    r2020_to_srgb = [[1.6605, -0.1246, -0.0182], [-0.5876, 1.1329, -0.1006], [-0.0728, -0.0083, 1.1187]]
    inset = [
        [0.856627153315983, 0.137318972929847, 0.11189821299995],
        [0.0951212405381588, 0.761241990602591, 0.0767994186031903],
        [0.0482516061458583, 0.101439036467562, 0.811302368396859],
    ]
    outset = [
        [1.1271005818144368, -0.1413297634984383, -0.14132976349843826],
        [-0.11060664309660323, 1.157823702216272, -0.11060664309660294],
        [-0.016493938717834573, -0.016493938717834257, 1.2519364065950405],
    ]

    def m3(cols, v):
        return [
            cols[0][0] * v[0] + cols[1][0] * v[1] + cols[2][0] * v[2],
            cols[0][1] * v[0] + cols[1][1] * v[1] + cols[2][1] * v[2],
            cols[0][2] * v[0] + cols[1][2] * v[1] + cols[2][2] * v[2],
        ]

    def poly(x):
        x2 = x * x
        x4 = x2 * x2
        return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232

    def oetf(c):
        return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055

    c = m3(inset, m3(srgb_to_2020, rgb))
    c = [poly(max(0.0, min(1.0, (math.log2(max(v, 1e-10)) + 12.47393) / (4.026069 + 12.47393)))) for v in c]
    c = [max(0.0, v) ** 2.2 for v in m3(outset, c)]
    c = [max(0.0, min(1.0, v)) for v in m3(r2020_to_srgb, c)]
    return [oetf(v) * 255.0 for v in c]


def expected_chart_luma_grid_16x9(level=1.0):
    red_rgb = _agx_srgb_rgb255([1.0, 0.0, 0.0])
    grn_rgb = _agx_srgb_rgb255([0.0, 1.0, 0.0])
    blu_rgb = _agx_srgb_rgb255([0.0, 0.0, 1.0])
    bg_rgb = _agx_srgb_rgb255([0.008, 0.008, 0.012])

    def luma_of(rgb):
        return (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) / 255.0

    l_red, l_grn, l_blu, l_bg = luma_of(red_rgb), luma_of(grn_rgb), luma_of(blu_rgb), luma_of(bg_rgb)
    l_center = max(0.0, min(1.0, float(level)))

    def pixel_luma(x, y):
        if 40 <= x < 160 and 40 <= y < 160:
            return 0.0 if (110 <= x < 150 and 110 <= y < 150) else 1.0
        if 1760 <= x < 1880 and 40 <= y < 160:
            return l_red
        if 40 <= x < 160 and 920 <= y < 1040:
            return l_grn
        if 1760 <= x < 1880 and 920 <= y < 1040:
            return l_blu
        if 360 <= x < 540 and 80 <= y < 200:
            return l_red
        if 870 <= x < 1050 and 80 <= y < 200:
            return l_grn
        if 1380 <= x < 1560 and 80 <= y < 200:
            return l_blu
        if 840 <= x < 1080 and 420 <= y < 660:
            return l_center
        if 160 <= x < 1760 and 780 <= y < 900:
            bar = min(15, max(0, (x - 160) // 100))
            return (bar * 17) / 255.0
        return l_bg

    w, h = 1920, 1080
    grid = []
    for j in range(9):
        y0, y1 = (j * h) // 9, ((j + 1) * h) // 9
        row = []
        for i in range(16):
            x0, x1 = (i * w) // 16, ((i + 1) * w) // 16
            acc = 0.0
            cnt = 0
            for y in range(y0, y1, 4):
                for x in range(x0, x1, 4):
                    acc += pixel_luma(x, y)
                    cnt += 1
            row.append(round(acc / cnt, 5) if cnt else 0.0)
        grid.append(row)
    return grid


def verify_chart_png(png_path, grab_level1, grab_level0, expected_primaries, raw_alpha):
    w, h, bpp, stride, img = decode_png(png_path)
    red_m = patch_mean_rgba(img, stride, bpp, 390, 100, 510, 180)
    grn_m = patch_mean_rgba(img, stride, bpp, 900, 100, 1020, 180)
    blu_m = patch_mean_rgba(img, stride, bpp, 1410, 100, 1530, 180)

    def chan_errs(got, exp):
        return [round(abs(got[i] - exp[i]), 2) for i in range(3)]

    red_err = chan_errs(red_m, expected_primaries["red"])
    grn_err = chan_errs(grn_m, expected_primaries["green"])
    blu_err = chan_errs(blu_m, expected_primaries["blue"])
    max_primary_err = max(red_err + grn_err + blu_err)

    red_r_minus_b = round(red_m[0] - red_m[2], 2)
    blu_b_minus_r = round(blu_m[2] - blu_m[0], 2)
    no_swap_ok = bool(red_r_minus_b > 120.0 and blu_b_minus_r > 120.0 and max_primary_err <= 2.5)

    ramp_steps = []
    for k in range(16):
        m = patch_mean_rgba(img, stride, bpp, 160 + k * 100 + 20, 800, 160 + k * 100 + 80, 880)
        exp = k * 17
        avg = round((m[0] + m[1] + m[2]) / 3.0, 2)
        err = round(abs(avg - exp), 2)
        ramp_steps.append({"step": k, "expected": exp, "measured": avg, "error": err})
    ramp_max_err = max(s["error"] for s in ramp_steps)

    tl = patch_mean_rgba(img, stride, bpp, 50, 50, 100, 100)
    tl_notch = patch_mean_rgba(img, stride, bpp, 118, 118, 142, 142)
    tr = patch_mean_rgba(img, stride, bpp, 1780, 60, 1860, 140)
    bl = patch_mean_rgba(img, stride, bpp, 60, 940, 140, 1020)
    br = patch_mean_rgba(img, stride, bpp, 1780, 940, 1860, 1020)
    center = patch_mean_rgba(img, stride, bpp, 900, 480, 1020, 600)
    notch_edge = measure_notch_edge_profile(img, stride, bpp)

    asymmetric_ok = bool(
        tl[0] > 245 and tl_notch[0] < 5
        and tr[0] - tr[2] > 120
        and bl[1] - bl[0] > 50 and bl[1] - bl[2] > 80
        and br[2] - br[0] > 120
    )

    exp_grid = expected_chart_luma_grid_16x9(level=1.0)
    upright = gm.luma_grid_match(exp_grid, grab_level1["luma_grid_16x9"])
    level_step_ok = bool(grab_level0["center_luma"] < 0.05 and grab_level1["center_luma"] > 0.95)
    true_opaque_ok = bool(raw_alpha and raw_alpha.get("all_pixels_opaque"))
    exact_dims = bool(w == 1920 and h == 1080 and grab_level1["width"] == 1920 and grab_level1["height"] == 1080)

    passed = bool(
        exact_dims
        and no_swap_ok
        and ramp_max_err <= 2.0
        and asymmetric_ok
        and upright["matches_host_upright"]
        and level_step_ok
        and true_opaque_ok
    )

    return {
        "pass": passed,
        "exact_1920x1080": exact_dims,
        "png_width": w,
        "png_height": h,
        "png_bpp": bpp,
        "raw_syphon_alpha": raw_alpha,
        "primaries": {
            "red": {"measured_rgba": red_m, "expected_agx_srgb": expected_primaries["red"], "abs_err": red_err},
            "green": {"measured_rgba": grn_m, "expected_agx_srgb": expected_primaries["green"], "abs_err": grn_err},
            "blue": {"measured_rgba": blu_m, "expected_agx_srgb": expected_primaries["blue"], "abs_err": blu_err},
            "max_channel_error": max_primary_err,
            "red_r_minus_b": red_r_minus_b,
            "blue_b_minus_r": blu_b_minus_r,
            "no_bgra_swap_ok": no_swap_ok,
        },
        "grey_ramp": {"max_error": ramp_max_err, "steps": ramp_steps},
        "notch_edge": notch_edge,
        "corners": {
            "top_left_white": tl,
            "top_left_notch_black": tl_notch,
            "top_right_red": tr,
            "bottom_left_green": bl,
            "bottom_right_blue": br,
            "asymmetric_ok": asymmetric_ok,
        },
        "center_patch": {
            "level_0_luma": grab_level0["center_luma"],
            "level_1_luma": grab_level1["center_luma"],
            "level_1_rgba": center,
            "true_opaque_ok": true_opaque_ok,
            "level_step_ok": level_step_ok,
        },
        "upright_16x9": upright,
    }


def wait_page_report_gen(rep_path, expected_gen, cond_fn=None, timeout_s=35.0):
    deadline = time.monotonic() + timeout_s
    last = None
    while time.monotonic() < deadline:
        if os.path.exists(rep_path):
            try:
                d = json.load(open(rep_path))
                last = d
                if int(d.get("generation") or 0) == int(expected_gen):
                    if cond_fn is None or cond_fn(d):
                        return d
            except (OSError, ValueError):
                pass
        time.sleep(0.25)
    raise RuntimeError(f"timed out waiting for page report gen={expected_gen} (last_gen={(last or {}).get('generation')})")


# ---------- Measurement phases (all through the ONE long-lived three-host) ----------

def run_phase1_backend_and_calibration(host_pid, td):
    log("Phase 1: WebGPU capability report + Metal timestamp cross-check + COI perf.now check + DVFS calibration + 1080p PNG & raw alpha check...")
    st_before = machine_status()
    metal_ts = run_metal_timestamp_crosscheck()

    rep = os.path.join(td, "cal_report.json")
    png1 = os.path.join(td, "chart_1080.png")

    sw = th.switch_scene(
        SLOT_NAME, scene_dir=PROBE_DIST, port=PAGE_PORT, osc_port=TEST_PORT,
        capture_mode="ipc", window_state="invisible",
        page_query="scale=1&calibrate=1", page_report=rep,
    )
    gen = int(sw["generation"])
    assert int(sw["host"]["pid"]) == host_pid
    page_rep = wait_page_report_gen(rep, gen, cond_fn=lambda d: bool((d.get("calibration") or {}).get("done")), timeout_s=45.0)

    gm.send_osc_float(TEST_PORT, "/vj/level", 0.0)
    time.sleep(0.5)
    grab0 = gm.run_probe("grab", "--server", SYPHON_NAME, "--timeout", "8")
    gm.send_osc_float(TEST_PORT, "/vj/level", 1.0)
    time.sleep(0.5)
    grab1 = gm.run_probe("grab", "--server", SYPHON_NAME, "--out", png1, "--timeout", "8")
    raw_alpha = run_alpha_check(SYPHON_NAME)

    expected_primaries = page_rep["chart_expected"]["primaries_agx_srgb"]
    pixel_1080 = verify_chart_png(png1, grab1, grab0, expected_primaries, raw_alpha)

    # Check performance.now() quantization with Cross-Origin Isolation headers enabled (coi=1).
    rep_coi = os.path.join(td, "coi_report.json")
    sw_coi = th.switch_scene(
        SLOT_NAME, scene_dir=PROBE_DIST, port=PAGE_PORT, osc_port=TEST_PORT,
        capture_mode="ipc", window_state="invisible",
        page_query="scale=1&iters=0&coi=1", page_report=rep_coi,
    )
    assert int(sw_coi["host"]["pid"]) == host_pid
    coi_rep = wait_page_report_gen(rep_coi, int(sw_coi["generation"]), timeout_s=15.0)

    st_after = machine_status()
    backend_report = {
        "status_before": st_before,
        "status_after": st_after,
        "backend": page_rep.get("backend"),
        "canvas_observed": page_rep.get("canvas_observed"),
        "post_msaa": (page_rep.get("load") or {}).get("post_telemetry", {}).get("msaa"),
        "hdr_rgba16float_probe": page_rep.get("hdr_rgba16float_probe"),
        "timestamp_query_probe": page_rep.get("timestamp_query_probe"),
        "metal_timestamp_crosscheck": metal_ts,
        "performance_now_granularity": {
            "coi_off": page_rep.get("performance_now_probe"),
            "coi_on": coi_rep.get("performance_now_probe"),
        },
        "compile_times": page_rep.get("compile_times"),
        "calibration": page_rep.get("calibration"),
        "errors": page_rep.get("errors"),
    }
    solved = page_rep["calibration"]["solved_tiers"]
    log(
        f"Calibration done: solved 0/4/8/12 ms -> iters={solved}, "
        f"pixel_1080 pass={pixel_1080['pass']} (ramp_err={pixel_1080['grey_ramp']['max_error']}, "
        f"true_alpha_opaque={raw_alpha['all_pixels_opaque']}, corr={pixel_1080['upright_16x9']['corr_upright']})"
    )
    return backend_report, pixel_1080, solved, expected_primaries


def run_phase2_scaled_and_legacy_pixels(host_pid, td, expected_primaries):
    log("Phase 2: Scaled 1280x720 & 960x540 pixel/edge/alpha checks + legacy embedded WebGL2 proof grab...")
    scaled_results = {}
    for res_tag in ("1280x720", "960x540"):
        rep = os.path.join(td, f"px_{res_tag}.json")
        png = os.path.join(td, f"scaled_{res_tag}.png")
        sw = th.switch_scene(
            SLOT_NAME, scene_dir=PROBE_DIST, port=PAGE_PORT, osc_port=TEST_PORT,
            capture_mode="ipc", window_state="invisible",
            page_query=f"scale=1&iters=0&capture_transfer={res_tag}", page_report=rep,
        )
        assert int(sw["host"]["pid"]) == host_pid
        d = wait_page_report_gen(rep, int(sw["generation"]), cond_fn=lambda x: x.get("frames", 0) >= 30, timeout_s=15.0)
        gm.send_osc_float(TEST_PORT, "/vj/level", 0.0)
        time.sleep(0.5)
        g0 = gm.run_probe("grab", "--server", SYPHON_NAME, "--timeout", "8")
        gm.send_osc_float(TEST_PORT, "/vj/level", 1.0)
        time.sleep(0.5)
        g1 = gm.run_probe("grab", "--server", SYPHON_NAME, "--out", png, "--timeout", "8")
        raw_alpha = run_alpha_check(SYPHON_NAME)
        px = verify_chart_png(png, g1, g0, expected_primaries, raw_alpha)
        px["uncaptured_errors"] = (d.get("errors") or {}).get("uncaptured_count", 0)
        px["pass"] = bool(px["pass"] and px["uncaptured_errors"] == 0)
        scaled_results[res_tag] = px

    # Legacy embedded WebGL2 proof scene on the SAME host PID via dir="embedded".
    png_b = os.path.join(td, "proof_black.png")
    png_w = os.path.join(td, "proof_white.png")
    sw_leg = th.switch_scene(
        SLOT_NAME, scene_dir="embedded", port=PAGE_PORT, osc_port=TEST_PORT,
        capture_mode="ipc", window_state="invisible", page_query="", page_report="",
    )
    assert int(sw_leg["host"]["pid"]) == host_pid
    time.sleep(1.5)
    gm.send_osc_float(TEST_PORT, "/vj/level", 1.0)
    time.sleep(0.5)
    gw = gm.run_probe("grab", "--server", SYPHON_NAME, "--out", png_w, "--timeout", "8")
    gm.send_osc_float(TEST_PORT, "/vj/level", 0.0)
    time.sleep(0.5)
    gb = gm.run_probe("grab", "--server", SYPHON_NAME, "--out", png_b, "--timeout", "8")
    leg_alpha = run_alpha_check(SYPHON_NAME)
    wb, hb, bpp, st, img_b = decode_png(png_b)
    ur_cube = patch_mean_rgba(img_b, st, bpp, 1180, 200, 1480, 480)
    lr_bg = patch_mean_rgba(img_b, st, bpp, 1180, 620, 1480, 900)
    legacy_pass = bool(
        wb == 1920 and hb == 1080
        and gw["center_luma"] > 0.95 and gb["center_luma"] < 0.05
        and gw["upright"] and gb["upright"]
        and gw["cube_visible"] and gb["cube_visible"]
        and gb["upper_right_cube_pixels"] > gb["lower_right_cube_pixels"] * 2
        and leg_alpha.get("all_pixels_opaque")
    )
    legacy_webgl2 = {
        "pass": legacy_pass,
        "width": wb,
        "height": hb,
        "raw_syphon_alpha": leg_alpha,
        "level_1": {k: gw[k] for k in ["center_luma", "upright", "cube_visible", "cube_centroid_y", "upper_right_cube_pixels", "lower_right_cube_pixels"]},
        "level_0": {k: gb[k] for k in ["center_luma", "upright", "cube_visible", "cube_centroid_y", "upper_right_cube_pixels", "lower_right_cube_pixels"]},
        "level_0_upper_right_cube_rgba": ur_cube,
        "level_0_lower_right_bg_rgba": lr_bg,
    }
    log(
        f"Pixel checks: 720p pass={scaled_results['1280x720']['pass']} (ramp={scaled_results['1280x720']['grey_ramp']['max_error']}, "
        f"edge_w={scaled_results['1280x720']['notch_edge']['transition_width_px']}px), "
        f"540p pass={scaled_results['960x540']['pass']} (ramp={scaled_results['960x540']['grey_ramp']['max_error']}, "
        f"edge_w={scaled_results['960x540']['notch_edge']['transition_width_px']}px), "
        f"legacy WebGL2 pass={legacy_pass}"
    )
    return scaled_results["1280x720"], scaled_results["960x540"], legacy_webgl2


def run_benchmark_row(host_pid, td, label, mode, page_query, target_tier_ms, iters, monitor_s, latency_steps):
    log(f"Running {label} (mode={mode}, target={target_tier_ms}ms, iters={iters}, monitor={monitor_s}s, steps={latency_steps})...")
    st_before = machine_status()
    rep = os.path.join(td, f"rep_{label}.json")
    ws = "background" if mode == "sck" else "invisible"

    sw = th.switch_scene(
        SLOT_NAME, scene_dir=PROBE_DIST, port=PAGE_PORT, osc_port=TEST_PORT,
        capture_mode=mode, window_state=ws,
        page_query=page_query, page_report=rep,
    )
    gen = int(sw["generation"])
    assert int(sw["host"]["pid"]) == host_pid
    time.sleep(3.0)

    mon = gm.run_probe(
        "monitor", "--server", SYPHON_NAME, "--duration", str(monitor_s), "--refresh-hz", "60", "--timeout", "10"
    )

    lat = None
    lat_error = None
    sigtrap_seen = 0
    for attempt in range(2):
        try:
            lat = gm.run_probe(
                "latency", "--osc-port", str(TEST_PORT), "--steps", str(latency_steps),
                "--server-a", SYPHON_NAME, "--timeout", "10"
            )
            lat_error = None
            break
        except RuntimeError as e:
            lat_error = str(e)
            if "(-5)" in lat_error:
                sigtrap_seen += 1
            time.sleep(0.5)

    time.sleep(1.0)
    _, host_state, _ = th.probe_slot_state(PAGE_PORT)
    page_rep = {}
    if os.path.exists(rep):
        try:
            d = json.load(open(rep))
            if int(d.get("generation") or 0) == gen:
                page_rep = d
        except (OSError, ValueError):
            pass

    st_after = machine_status()
    cap_page = page_rep.get("capture") or {}
    cap_stages = cap_page.get("stages_ms") or {}
    load_info = page_rep.get("load") or {}
    pacing = page_rep.get("frame_pacing") or {}
    errs = page_rep.get("errors") or {}
    cap_host = (host_state or {}).get("capture") or {}

    row = {
        "label": label,
        "host_pid": (host_state or {}).get("host", {}).get("pid"),
        "generation": gen,
        "capture_mode": mode,
        "window_state": ws,
        "page_query": page_query,
        "target_tier_ms": target_tier_ms,
        "iters": iters,
        "capture_config": cap_page.get("config"),
        "status_before": st_before,
        "status_after": st_after,
        "gpu_timing_method": load_info.get("gpu_timing_method"),
        "measured_gpu_ms": load_info.get("measured_gpu_ms"),
        "post_scene_gpu_ms": load_info.get("post_scene_gpu_ms"),
        "post_total_gpu_ms": load_info.get("post_total_gpu_ms"),
        "queue_done_ms": load_info.get("queue_done_ms"),
        "post_scale": load_info.get("post_scale"),
        "monitor_probe": {
            "duration_s": mon.get("duration_s"),
            "fps": mon.get("fps"),
            "frames_received": mon.get("frames_received"),
            "expected_frames": mon.get("expected_frames"),
            "missed_vsyncs_60hz": mon.get("frames_dropped"),
            "frame_interval_ms": mon.get("frame_interval_ms"),
        },
        "latency_probe": (lat.get("host") if lat else {"error": lat_error}),
        "latency_sigtrap_retries": sigtrap_seen,
        "dropped_readback": cap_host.get("frames_dropped_readback", cap_page.get("dropped_readback")),
        "dropped_ipc": cap_host.get("frames_dropped_ipc", cap_page.get("dropped_ipc")),
        "frames_published": (host_state or {}).get("frames"),
        "raf_frames_rendered": (host_state or {}).get("raf_frames_rendered"),
        "frames_over_33ms_after_warmup": pacing.get("frames_over_33ms_after_warmup"),
        "raf_dt_ms": pacing.get("raf_dt_ms"),
        "uncaptured_errors": errs.get("uncaptured_count", 0),
        "device_lost": errs.get("device_lost_count", 0),
        "stages_ms": {
            "page_clock_ms": {
                "note": "WKWebView performance.now() is quantized to 1.0 ms (even with crossOriginIsolated=true)",
                "encode_submit": cap_stages.get("encode_submit"),
                "map_wait": cap_stages.get("map_wait"),
                "staging_copy": cap_stages.get("staging_copy"),
                "ipc_roundtrip": cap_stages.get("ipc_roundtrip"),
                "ipc_overhead": cap_stages.get("ipc_overhead"),
                "total_frame_readback_to_ipc": cap_stages.get("total_frame_readback_to_ipc"),
            },
            "host_clock_ms": {
                "note": "CACurrentMediaTime() + Metal GPUEndTime-GPUStartTime (sub-ms precision)",
                "queue_wait": cap_host.get("ipc_queue_wait_ms"),
                "metal_submit": cap_host.get("ipc_metal_ms"),
                "host_handler": cap_host.get("ipc_handler_ms"),
                "metal_gpu_blit": cap_host.get("gpu_cost_ms"),
                "host_frame_interval": cap_host.get("frame_interval_ms"),
                "host_publish_cost": cap_host.get("publish_cost_ms"),
            },
        },
    }
    fi = row["monitor_probe"]["frame_interval_ms"] or {}
    lp = row["latency_probe"] or {}
    mg = (row["measured_gpu_ms"] or {}).get("p50")
    log(
        f"  -> {label}: gpu={mg}ms fps={row['monitor_probe']['fps']} miss={row['monitor_probe']['missed_vsyncs_60hz']} "
        f"fi_p50/p99={fi.get('p50')}/{fi.get('p99')} lat_p50/p99={lp.get('p50_ms')}/{lp.get('p99_ms')} "
        f"drop_rb={row['dropped_readback']} drop_ipc={row['dropped_ipc']}"
    )
    return row


def run_live_profiler(host_pid, td, iters_4ms, base_gpu, base_web):
    log("Phase 4b: Running `sample` profiler on three-host, WebKit.GPU, and WebKit.WebContent at 4 ms 1080p ipc...")
    th.switch_scene(
        SLOT_NAME, scene_dir=PROBE_DIST, port=PAGE_PORT, osc_port=TEST_PORT,
        capture_mode="ipc", window_state="invisible",
        page_query=f"scale=1&iters={iters_4ms}&tier_ms=4", page_report="",
    )
    time.sleep(2.5)
    cur_gpu, cur_web = list_webkit_pids()
    gpids = sorted(cur_gpu - base_gpu)
    wpids = sorted(cur_web - base_web)
    targets = [("three_host", host_pid)]
    if gpids:
        targets.append(("webkit_gpu", gpids[0]))
    if wpids:
        targets.append(("webkit_webcontent", wpids[0]))

    procs = []
    out_files = {}
    for name, pid in targets:
        p_out = os.path.join(td, f"prof_{name}.txt")
        out_files[name] = p_out
        procs.append((name, pid, subprocess.Popen(
            ["sample", str(pid), "5", "1", "-f", p_out],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True
        )))

    summary = {}
    for name, pid, proc in procs:
        _, err = proc.communicate(timeout=25)
        if proc.returncode != 0:
            summary[name] = {"pid": pid, "error": err.strip()[:300]}
            continue
        txt = open(out_files[name]).read()
        idx = txt.find("Sort by top of stack")
        top_lines = [ln.strip() for ln in txt[idx:].splitlines()[1:18] if ln.strip()] if idx >= 0 else []
        key_counts = {}
        for sym in ("url_scheme_handler::start_task", "setHTTPBody", "to_vec", "publish_frame",
                    "vj_syphon_publish_frame", "processCompressedRegion2D", "replaceRegion",
                    "_platform_memmove", "copyTextureToBuffer", "mapAsync"):
            hits = [ln.strip() for ln in txt.splitlines() if sym in ln]
            if hits:
                key_counts[sym] = {"occurrences": len(hits), "first_line": hits[0][:140]}
        summary[name] = {
            "pid": pid,
            "top_of_stack": top_lines,
            "key_symbol_hits": key_counts,
        }
    return summary


def run_sck_diagnosis(host_pid):
    log("Phase 5: SCK diagnosis on same host (proof WebGL2, smoke WebGPU, webgpu_probe visible vs occluded, codesign, tccd/replayd)...")
    cs = subprocess.run(["codesign", "-dvvv", "--entitlements", "-", HOST_BIN], capture_output=True, text=True)
    codesign_lines = [l.strip() for l in (cs.stdout + "\n" + cs.stderr).splitlines() if l.strip()]

    runs = {}
    cases = [
        ("proof_webgl2_visible", "embedded", None, "background", False),
        ("smoke_webgpu_visible", SMOKE_DIST, None, "background", False),
        ("webgpu_probe_visible", PROBE_DIST, "scale=1&iters=0", "background", False),
        ("webgpu_probe_occluded", PROBE_DIST, "scale=1&iters=0", "occluded", True),
    ]
    for label, sdir, q, ws, add_cover in cases:
        st_b = machine_status()
        sw = th.switch_scene(
            SLOT_NAME, scene_dir=sdir, port=PAGE_PORT, osc_port=TEST_PORT,
            capture_mode="sck", window_state=ws, page_query=(q or ""), page_report="",
        )
        assert int(sw["host"]["pid"]) == host_pid
        cover_proc = None
        grab_summary = None
        try:
            time.sleep(0.8)
            _, st0, _ = th.probe_slot_state(PAGE_PORT)
            if add_cover and st0:
                wm = st0["window_state"]
                cover_proc = subprocess.Popen(
                    [OBS_BIN, "cover", str(wm["window_id"]), str(wm["frame_x"]), str(wm["frame_y"]),
                     str(wm["frame_w"]), str(wm["frame_h"]), "8"],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                )
                cover_proc.stdout.readline()
                time.sleep(1.8)
            _, st_mid, _ = th.probe_slot_state(PAGE_PORT)
            frames_before = int((st_mid or {}).get("frames") or 0)
            diag_before = ((st_mid or {}).get("capture") or {}).get("sck_diag") or {}
            time.sleep(3.5)
            _, st_end, _ = th.probe_slot_state(PAGE_PORT)
            frames_after = int((st_end or {}).get("frames") or 0)
            diag_after = ((st_end or {}).get("capture") or {}).get("sck_diag") or {}
            if label == "webgpu_probe_visible" and frames_after > 0:
                gm.send_osc_float(TEST_PORT, "/vj/level", 1.0)
                time.sleep(0.5)
                g1 = gm.run_probe("grab", "--server", SYPHON_NAME, "--timeout", "6")
                gm.send_osc_float(TEST_PORT, "/vj/level", 0.0)
                time.sleep(0.5)
                g0 = gm.run_probe("grab", "--server", SYPHON_NAME, "--timeout", "6")
                grab_summary = {
                    "width": g1["width"],
                    "height": g1["height"],
                    "level_1_luma": g1["center_luma"],
                    "level_0_luma": g0["center_luma"],
                }
        finally:
            if cover_proc is not None:
                cover_proc.terminate()
                try:
                    cover_proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    cover_proc.kill()
                    cover_proc.wait(timeout=2)

        runs[label] = {
            "status_before": st_b,
            "status_after": machine_status(),
            "window_state": (st_end or {}).get("window_state"),
            "frames_published_total": frames_after,
            "frames_delta_window": frames_after - frames_before,
            "raf_frames_rendered": (st_end or {}).get("raf_frames_rendered", 0),
            "sck_complete_delta": (diag_after.get("complete", 0) - diag_before.get("complete", 0)),
            "sck_idle_delta": (diag_after.get("idle", 0) - diag_before.get("idle", 0)),
            "sck_diag": diag_after,
            "grab": grab_summary,
            "errors": (st_end or {}).get("errors", []),
        }

    # Restore ipc invisible mode right after SCK diagnosis.
    th.switch_scene(
        SLOT_NAME, scene_dir=PROBE_DIST, port=PAGE_PORT, osc_port=TEST_PORT,
        capture_mode="ipc", window_state="invisible", page_query="scale=1&iters=0", page_report="",
    )

    log_lines = []
    try:
        r = subprocess.run(
            [
                "log", "show", "--last", "35s", "--info", "--style", "compact",
                "--predicate",
                '(process == "tccd" OR process == "replayd" OR subsystem == "com.apple.ScreenCaptureKit") AND '
                '(eventMessage CONTAINS "ScreenCapture" OR eventMessage CONTAINS "three-host" OR eventMessage CONTAINS "three_host" OR eventMessage CONTAINS "SCScreenCaptureSession")',
            ],
            capture_output=True, text=True, errors="replace", timeout=20,
        )
        log_lines = [ln for ln in r.stdout.splitlines() if any(k in ln for k in ("AttributionChain", "ScreenCapture", "three-host", "three_host", "SCScreenCaptureSession"))][-16:]
    except Exception as e:
        log_lines = [f"log show error: {e}"]

    log_path = th._log_file(TEST_PORT)
    host_sck_log = []
    if os.path.exists(log_path):
        host_sck_log = [ln for ln in open(log_path).read().splitlines() if "syphon_bridge:" in ln or "sck" in ln.lower()][-20:]

    visible_ok = all((runs[k]["frames_delta_window"] or 0) > 0 for k in ("proof_webgl2_visible", "smoke_webgpu_visible", "webgpu_probe_visible"))
    occluded_stalled = (runs["webgpu_probe_occluded"]["sck_complete_delta"] <= 2 and runs["webgpu_probe_occluded"]["sck_idle_delta"] > 100)
    return {
        "sck_publishes_when_visible": visible_ok,
        "sck_stalls_to_idle_when_occluded": occluded_stalled,
        "codesign": codesign_lines,
        "tccd_replayd_excerpt": log_lines,
        "host_stderr_sck_excerpt": host_sck_log,
        "runs": runs,
    }


def run_soak(host_pid, td, iters_8ms, base_gpu, base_web, duration_s=600, sample_interval_s=60):
    log(f"Phase 6: Starting {duration_s}s soak at 1080p under calibrated 8 ms load (iters={iters_8ms}) on host pid={host_pid}...")
    st_before = machine_status()
    crashes_before = list_crash_reports()
    rep = os.path.join(td, "soak_report.json")

    sw = th.switch_scene(
        SLOT_NAME, scene_dir=PROBE_DIST, port=PAGE_PORT, osc_port=TEST_PORT,
        capture_mode="ipc", window_state="invisible",
        page_query=f"scale=1&iters={iters_8ms}&tier_ms=8", page_report=rep,
    )
    gen = int(sw["generation"])
    assert int(sw["host"]["pid"]) == host_pid
    time.sleep(5.0)

    cur_gpu, cur_web = list_webkit_pids()
    gpu_pids = sorted(cur_gpu - base_gpu)
    web_pids = sorted(cur_web - base_web)
    gpu_pid = gpu_pids[0] if gpu_pids else None
    web_pid = web_pids[0] if web_pids else None
    initial_pids = {
        "three_host": host_pid,
        "webkit_gpu": gpu_pid,
        "webkit_webcontent": web_pid,
    }
    fd_counts_start = {
        "three_host": count_open_fds(host_pid),
        "webkit_gpu": count_open_fds(gpu_pid),
        "webkit_webcontent": count_open_fds(web_pid),
    }
    log(f"Soak PIDs={initial_pids} fds_start={fd_counts_start}")

    samples = []
    gpu_pid_changed = False
    web_pid_changed = False
    t_start = time.monotonic()

    def take_sample(elapsed_s):
        nonlocal gpu_pid, web_pid, gpu_pid_changed, web_pid_changed
        cg, cw = list_webkit_pids()
        lg = sorted(cg - base_gpu)
        lw = sorted(cw - base_web)
        if gpu_pid is not None and gpu_pid not in cg:
            gpu_pid_changed = True
            gpu_pid = lg[0] if lg else None
        elif gpu_pid is None and lg:
            gpu_pid = lg[0]
        if web_pid is not None and web_pid not in cw:
            web_pid_changed = True
            web_pid = lw[0] if lw else None
        elif web_pid is None and lw:
            web_pid = lw[0]

        _, st_now, _ = th.probe_slot_state(PAGE_PORT)
        rp_now = None
        if os.path.exists(rep):
            try:
                d = json.load(open(rep))
                if int(d.get("generation") or 0) == gen:
                    rp_now = d
            except (OSError, ValueError):
                pass
        s = {
            "t_s": round(elapsed_s, 1),
            "load_1m": round(os.getloadavg()[0], 2),
            "three_host": sample_proc_memory(host_pid),
            "webkit_gpu": sample_proc_memory(gpu_pid),
            "webkit_webcontent": sample_proc_memory(web_pid),
            "frames_published": (st_now or {}).get("frames"),
            "fps": (st_now or {}).get("fps"),
            "raf_frames_rendered": (st_now or {}).get("raf_frames_rendered"),
            "page_frames": rp_now.get("frames") if rp_now else None,
            "uncaptured_errors": ((rp_now or {}).get("errors") or {}).get("uncaptured_count"),
            "device_lost": ((rp_now or {}).get("errors") or {}).get("device_lost_count"),
        }
        samples.append(s)
        log(
            f"Soak t={s['t_s']}s: pub={s['frames_published']} fps={s['fps']} "
            f"host_phys={(s['three_host'] or {}).get('phys_footprint_mb')}MB "
            f"gpu_phys={(s['webkit_gpu'] or {}).get('phys_footprint_mb')}MB "
            f"web_phys={(s['webkit_webcontent'] or {}).get('phys_footprint_mb')}MB load={s['load_1m']}"
        )

    take_sample(0.0)
    next_sample_t = t_start + sample_interval_s
    end_t = t_start + duration_s
    while time.monotonic() < end_t:
        if not th._pid_alive(host_pid):
            raise RuntimeError(f"soak host pid={host_pid} died unexpectedly")
        now_t = time.monotonic()
        if now_t >= next_sample_t and end_t - now_t > 10.0:
            take_sample(now_t - t_start)
            next_sample_t += sample_interval_s
        time.sleep(min(2.0, max(0.2, end_t - time.monotonic())))

    # Minute-10 live Syphon verification while soak is still running.
    mon_end = gm.run_probe("monitor", "--server", SYPHON_NAME, "--duration", "5", "--refresh-hz", "60", "--timeout", "8")
    gm.send_osc_float(TEST_PORT, "/vj/level", 1.0)
    time.sleep(0.5)
    g1 = gm.run_probe("grab", "--server", SYPHON_NAME, "--timeout", "8")
    gm.send_osc_float(TEST_PORT, "/vj/level", 0.0)
    time.sleep(0.5)
    g0 = gm.run_probe("grab", "--server", SYPHON_NAME, "--timeout", "8")
    minute_10_check = {
        "monitor_5s": {
            "fps": mon_end.get("fps"),
            "frames_received": mon_end.get("frames_received"),
            "missed_vsyncs_60hz": mon_end.get("frames_dropped"),
            "frame_interval_ms": mon_end.get("frame_interval_ms"),
        },
        "level_1_center_luma": g1.get("center_luma"),
        "level_0_center_luma": g0.get("center_luma"),
        "frames_advancing_ok": bool(
            (mon_end.get("frames_received") or 0) > 100
            and g1.get("center_luma", 0) > 0.9
            and g0.get("center_luma", 1) < 0.1
        ),
    }

    take_sample(time.monotonic() - t_start)
    final_pids = {
        "three_host": host_pid,
        "webkit_gpu": gpu_pid,
        "webkit_webcontent": web_pid,
    }
    fd_counts_end = {
        "three_host": count_open_fds(host_pid),
        "webkit_gpu": count_open_fds(gpu_pid),
        "webkit_webcontent": count_open_fds(web_pid),
    }
    crashes_after = list_crash_reports()
    new_crashes = sorted(set(crashes_after) - set(crashes_before))

    _, final_host_st, _ = th.probe_slot_state(PAGE_PORT)
    page_rep = json.load(open(rep)) if os.path.exists(rep) else {}
    st_after = machine_status()

    def summarize_mem(key):
        pts = [
            (s["t_s"] / 60.0, s[key]["rss_mb"], s[key]["phys_footprint_mb"], s[key]["max_phys_footprint_mb"])
            for s in samples if s.get(key) and s[key].get("alive")
        ]
        if not pts:
            return None
        mins = [p[0] for p in pts]
        rss = [p[1] for p in pts]
        phys = [p[2] for p in pts]
        return {
            "sample_count": len(pts),
            "rss_start_mb": rss[0],
            "rss_end_mb": rss[-1],
            "rss_slope_mb_per_min": linear_slope(mins, rss),
            "phys_start_mb": phys[0],
            "phys_end_mb": phys[-1],
            "phys_slope_mb_per_min": linear_slope(mins, phys),
            "max_phys_mb": max(p[3] for p in pts),
        }

    errs = page_rep.get("errors") or {}
    pacing = page_rep.get("frame_pacing") or {}
    load_info = page_rep.get("load") or {}
    cap_host = (final_host_st or {}).get("capture") or {}
    soak_pass = bool(
        not gpu_pid_changed
        and not web_pid_changed
        and not new_crashes
        and errs.get("device_lost_count", 0) == 0
        and errs.get("uncaptured_count", 0) == 0
        and minute_10_check.get("frames_advancing_ok")
    )
    return {
        "pass": soak_pass,
        "host_pid": host_pid,
        "target_tier_ms": 8,
        "iters": iters_8ms,
        "duration_s": duration_s,
        "status_before": st_before,
        "status_after": st_after,
        "initial_pids": initial_pids,
        "final_pids": final_pids,
        "fd_counts_start": fd_counts_start,
        "fd_counts_end": fd_counts_end,
        "gpu_pid_changed": gpu_pid_changed,
        "webcontent_pid_changed": web_pid_changed,
        "new_crash_logs": new_crashes,
        "measured_gpu_ms": load_info.get("measured_gpu_ms"),
        "frames_published": (final_host_st or {}).get("frames"),
        "raf_frames_rendered": (final_host_st or {}).get("raf_frames_rendered"),
        "frames_dropped_readback": cap_host.get("frames_dropped_readback"),
        "frames_dropped_ipc": cap_host.get("frames_dropped_ipc"),
        "frames_over_33ms_after_warmup": pacing.get("frames_over_33ms_after_warmup"),
        "uncaptured_errors": errs.get("uncaptured_count", 0),
        "device_lost": errs.get("device_lost_count", 0),
        "memory_summary": {
            "three_host": summarize_mem("three_host"),
            "webkit_gpu": summarize_mem("webkit_gpu"),
            "webkit_webcontent": summarize_mem("webkit_webcontent"),
        },
        "samples": samples,
        "minute_10_live_check": minute_10_check,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--monitor-seconds", type=int, default=60)
    ap.add_argument("--latency-steps", type=int, default=50)
    ap.add_argument("--compare-monitor-seconds", type=int, default=15)
    ap.add_argument("--compare-latency-steps", type=int, default=20)
    ap.add_argument("--soak-seconds", type=int, default=600)
    ap.add_argument("--soak-sample-seconds", type=int, default=60)
    ap.add_argument("--skip-soak", action="store_true")
    ap.add_argument("--keep-alive", action="store_true")
    ap.add_argument("--done-file", default=None, help="Optional completion marker file touched when finished")
    args = ap.parse_args()

    env_before = machine_status()
    if env_before["blender_gui_pids"] or env_before["godot_gui_pids"]:
        raise RuntimeError(f"Refusing to run while GUI Blender/Godot is active: {env_before}")

    subprocess.run(["node", KIT_BUILD, PROBE_SCENE], check=True)
    subprocess.run(["node", KIT_BUILD, SMOKE_SCENE], check=True)
    if not os.path.exists(gm.PROBE_BIN) or os.path.getmtime(gm.PROBE_SRC) > os.path.getmtime(gm.PROBE_BIN):
        gm.ensure_binaries()
    ensure_helpers()
    if not os.path.exists(HOST_BIN):
        raise RuntimeError(f"three-host release binary missing at {HOST_BIN}")

    sw_vers = subprocess.check_output(["sw_vers"]).decode("utf-8", "replace").strip()

    # Start (or attach to) ONE long-lived three-host for the ENTIRE measurement run!
    th.stop_host(osc_port=TEST_PORT)
    time.sleep(0.3)
    base_gpu, base_web = list_webkit_pids()

    start_res = th.start_or_attach(
        slots=[{
            "name": SLOT_NAME,
            "scene_dir": PROBE_DIST,
            "syphon_name": SYPHON_NAME,
            "page_port": PAGE_PORT,
        }],
        osc_port=TEST_PORT,
        capture_mode="ipc",
        window_state="invisible",
        page_query="scale=1&iters=0",
        wait_timeout=25.0,
    )
    host_pid = int(start_res["pid"])
    log(f"Using ONE long-lived three-host PID={host_pid} for all measurement phases.")

    try:
        with tempfile.TemporaryDirectory(prefix="kit_capture_measure_") as td:
            backend_report, pixel_1080, solved, expected_primaries = run_phase1_backend_and_calibration(host_pid, td)
            pixel_720, pixel_540, legacy_webgl2 = run_phase2_scaled_and_legacy_pixels(host_pid, td, expected_primaries)

            log("Phase 3: Calibrated 0, 4, 8, and 12 ms load matrix (60 s monitor + 50-step latency each)...")
            load_tiers = []
            for tier_ms in (0, 4, 8, 12):
                iters = int(solved[str(tier_ms)])
                row = run_benchmark_row(
                    host_pid, td,
                    label=f"tier_{tier_ms}ms",
                    mode="ipc",
                    page_query=f"scale=1&iters={iters}&tier_ms={tier_ms}",
                    target_tier_ms=tier_ms,
                    iters=iters,
                    monitor_s=args.monitor_seconds,
                    latency_steps=args.latency_steps,
                )
                load_tiers.append(row)

            log("Phase 4: Ring depth, in-flight cap, staging copy, scaled-transfer, and SCK comparison at 4 ms load...")
            i4 = int(solved["4"])
            comparisons = []
            for label, mode, q in [
                ("ring2_inflight1_direct_1080", "ipc", f"scale=1&iters={i4}&tier_ms=4&capture_ring=2&capture_inflight=1&capture_staging=direct"),
                ("ring2_inflight2_direct_1080", "ipc", f"scale=1&iters={i4}&tier_ms=4&capture_ring=2&capture_inflight=2&capture_staging=direct"),
                ("ring3_inflight1_direct_1080", "ipc", f"scale=1&iters={i4}&tier_ms=4&capture_ring=3&capture_inflight=1&capture_staging=direct"),
                ("ring3_inflight2_direct_1080", "ipc", f"scale=1&iters={i4}&tier_ms=4&capture_ring=3&capture_inflight=2&capture_staging=direct"),
                ("ring3_inflight1_copy_1080",   "ipc", f"scale=1&iters={i4}&tier_ms=4&capture_ring=3&capture_inflight=1&capture_staging=copy"),
                ("ring3_inflight1_direct_1280x720", "ipc", f"scale=1&iters={i4}&tier_ms=4&capture_ring=3&capture_inflight=1&capture_transfer=1280x720"),
                ("ring3_inflight1_direct_960x540",  "ipc", f"scale=1&iters={i4}&tier_ms=4&capture_ring=3&capture_inflight=1&capture_transfer=960x540"),
                ("sck_1080", "sck", f"scale=1&iters={i4}&tier_ms=4"),
            ]:
                comparisons.append(
                    run_benchmark_row(
                        host_pid, td, label, mode, q, 4, i4,
                        args.compare_monitor_seconds, args.compare_latency_steps
                    )
                )

            profiler_summary = run_live_profiler(host_pid, td, i4, base_gpu, base_web)
            sck_diag = run_sck_diagnosis(host_pid)

            soak = None
            if not args.skip_soak:
                soak = run_soak(
                    host_pid, td, int(solved["8"]), base_gpu, base_web,
                    duration_s=args.soak_seconds, sample_interval_s=args.soak_sample_seconds
                )

            _, end_state, _ = th.probe_slot_state(PAGE_PORT)
            end_pid = int((end_state or {}).get("host", {}).get("pid") or -1)
    finally:
        if not args.keep_alive:
            th.stop_host(port=PAGE_PORT, osc_port=TEST_PORT)

    env_after = machine_status()
    headline_4ms = next((r for r in load_tiers if r["target_tier_ms"] == 4), None)
    all_pids = {host_pid, end_pid} | {r.get("host_pid") for r in load_tiers} | {r.get("host_pid") for r in comparisons}
    if soak:
        all_pids.add(soak.get("host_pid"))
    single_pid_ok = (all_pids == {host_pid})

    result = {
        "schema_version": 2,
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "macos_version": sw_vers,
        "host_pid": host_pid,
        "single_host_pid_verified": single_pid_ok,
        "environment_before": env_before,
        "environment_after": env_after,
        "backend_report": backend_report,
        "pixel_verification": {
            "webgpu_ipc_1080p": pixel_1080,
            "webgpu_ipc_scaled_1280x720": pixel_720,
            "webgpu_ipc_scaled_960x540": pixel_540,
            "legacy_webgl2_proof_ipc": legacy_webgl2,
        },
        "headline_4ms": headline_4ms,
        "load_tiers": load_tiers,
        "capture_comparisons_4ms": comparisons,
        "profiler_summary": profiler_summary,
        "sck_diagnosis": sck_diag,
        "soak_10m": soak,
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp_out = f"{args.out}.{os.getpid()}.tmp"
    with open(tmp_out, "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    os.replace(tmp_out, args.out)
    log(f"Wrote {args.out} (single_host_pid_verified={single_pid_ok}, pid={host_pid})")

    if args.done_file:
        with open(args.done_file, "w") as df:
            df.write(f"DONE pid={host_pid} single_pid={single_pid_ok}\n")


if __name__ == "__main__":
    main()
