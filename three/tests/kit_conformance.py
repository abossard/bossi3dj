#!/usr/bin/env python3
"""Kit replay and control conformance runner (Kit Goal 3 & Goal 5 integration).

Usage:
    python3 three/tests/kit_conformance.py --scene three/kit/smoke
    python3 three/tests/kit_conformance.py --scene three/scenes/gravity_lattice

Read-only on three/scenes/**: never modifies any file under three/scenes/. For external scenes,
stages a temporary copy of <scene>/dist in /tmp with the latest three/kit/runtime/{kit,controls,capture}.js
overlaid so built scene code and dist/kit/rows.js run cleanly against the current kit control plane.

Writes docs/port/kit-conformance-<scene>.json with:
  (a) Syphon sweep: matched-interval idle floor + 4-metric RGB deltas on real syphon_probe frames
      plus host 60 Hz Check all burst verdicts, separating kit-only rows from scene rows.
  (b) Recording replay: loads .jsonl.gz inside three-host via POST /api/scene?replay=..., parses
      the same recording independently as an oracle, verifies per-row coverage, hits_total, and
      Syphon frame activity over time.
  (c) Same-frame 1 -> 0 trigger pulse conformance across UDP single packets, UDP #bundle (single
      and double [1, 0, 1, 0] -> hits == 2), page POST /api/fire rapid bursts, and ?replay= pulses.
"""
import argparse
import gzip
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import gate0b_measure as gm  # noqa: E402
import kit_cdp as kc  # noqa: E402
import three_host as th  # noqa: E402

OSC_PORT = 19201
PAGE_PORT = 19210
SLOT_NAME = "a"
SYPHON_NAME = "THREE_TEST_CONF"
DEFAULT_RECORDING = os.path.join(ROOT, "docs", "port", "osc", "three_show__synthetic_sim.jsonl.gz")
SMOKE_ACTIVE_ROWS = ("/vj/level", "/vj/beat", "/vj/shock")
RUNTIME_OVERLAY_FILES = ("kit.js", "controls.js", "capture.js")
SWEEP_W, SWEEP_H = 320, 180


def log(msg):
    print(f"[kit-conformance {time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def wait_for(fn, timeout_s=15.0, interval_s=0.1):
    deadline = time.monotonic() + timeout_s
    last = None
    while time.monotonic() < deadline:
        last = fn()
        if last:
            return last
        time.sleep(interval_s)
    return last


def get_state(port=PAGE_PORT):
    code, data = th.http_json(port, "GET", "/api/state")
    assert code == 200, f"GET /api/state failed ({code}): {data}"
    return data


def wait_kit_connected(port=PAGE_PORT, expected_scene=None, timeout_s=20.0):
    def check():
        s = get_state(port)
        kit = s.get("kit") or {}
        if not kit.get("connected") or not kit.get("controls"):
            return None
        if expected_scene and kit.get("scene_name") != expected_scene:
            return None
        return s
    s = wait_for(check, timeout_s=timeout_s, interval_s=0.12)
    assert s is not None, f"kit did not connect (expected_scene={expected_scene})"
    return s


def prepare_scene_dir(scene_arg):
    """Returns (scene_name, dist_dir_to_load, temp_dir_to_cleanup_or_none)."""
    scene_abs = os.path.realpath(scene_arg)
    scene_name = os.path.basename(scene_abs)
    kit_smoke_abs = os.path.realpath(os.path.join(ROOT, "three", "kit", "smoke"))
    if scene_abs == kit_smoke_abs:
        subprocess.run(["node", os.path.join(ROOT, "three", "kit", "build.mjs"), scene_abs], check=True)
        return scene_name, os.path.join(scene_abs, "dist"), None

    # Read-only staging for external scenes (e.g. three/scenes/gravity_lattice): never write into three/scenes/**.
    src_dist = os.path.join(scene_abs, "dist")
    if not os.path.isdir(src_dist) or not os.path.isfile(os.path.join(src_dist, "index.html")):
        raise RuntimeError(f"built dist/ missing at {src_dist}; cannot stage read-only scene")
    tmp_dir = tempfile.mkdtemp(prefix=f"bossi3dj-conf-{scene_name}-")
    staged = os.path.join(tmp_dir, "dist")
    shutil.copytree(src_dist, staged)
    runtime_src = os.path.join(ROOT, "three", "kit", "runtime")
    for fname in RUNTIME_OVERLAY_FILES:
        src_f = os.path.join(runtime_src, fname)
        if os.path.isfile(src_f):
            shutil.copy2(src_f, os.path.join(staged, "kit", fname))
    return scene_name, staged, tmp_dir


def grab_syphon_rgb(syphon_name):
    fd, tmp_png = tempfile.mkstemp(prefix="bossi3dj-grab-", suffix=".png")
    os.close(fd)
    try:
        info = gm.run_probe("grab", "--server", syphon_name, "--timeout", "8", "--out", tmp_png)
        w, h, rgb = kc.png_to_small_rgb(tmp_png, width=SWEEP_W, height=SWEEP_H)
        return rgb, info
    finally:
        try:
            os.remove(tmp_png)
        except OSError:
            pass


def float_quadrature_points(lo, hi):
    span = hi - lo
    return [round(lo + u * span, 4) for u in (0.0, 1.0, 0.25, 0.75, 0.5)]


def int_test_points(lo, hi):
    ilo, ihi = int(round(lo)), int(round(hi))
    pts = list(range(ilo, min(ihi, ilo + 4) + 1))
    mid = (ilo + ihi) // 2
    if mid not in pts:
        pts.append(mid)
    if ihi not in pts:
        pts.append(ihi)
    return [float(x) for x in pts]


def quiesce_syphon(syphon_name, floor, min_s=0.35, max_s=6.0):
    t0 = time.monotonic()
    time.sleep(min_s)
    prev_rgb, _ = grab_syphon_rgb(syphon_name)
    while time.monotonic() - t0 < max_s:
        time.sleep(0.35)
        nxt_rgb, _ = grab_syphon_rgb(syphon_name)
        d = kc.compute_rgb_metrics(prev_rgb, nxt_rgb, SWEEP_W, SWEEP_H)
        calm = (
            d["mad"] <= max(0.10, floor["mad"] * 1.6)
            and d["max_tile_delta"] <= max(0.75, floor["max_tile_delta"] * 1.6)
            and d["changed_frac"] <= max(0.001, floor["changed_frac"] * 1.8)
        )
        if calm:
            break
        prev_rgb = nxt_rgb
    return int((time.monotonic() - t0) * 1000)


def run_syphon_sweep(port, syphon_name, scene_name):
    """Part (a): Host Check all + real syphon_probe multi-metric sweep against matched-interval idle floor."""
    log(f"(a) Running host Check all on '{scene_name}' (60 Hz burst + steady)...")
    code, _ = th.http_json(port, "POST", "/api/check", {})
    assert code == 200, f"POST /api/check failed: {code}"
    done = wait_for(
        lambda: th.http_json(port, "GET", "/api/check")[1].get("state") in ("done", "failed", "aborted"),
        timeout_s=240.0,
        interval_s=0.5,
    )
    host_check = th.http_json(port, "GET", "/api/check")[1]
    assert done and host_check.get("state") == "done", f"host Check all failed: {host_check}"
    host_by_addr = {r["address"]: r for r in host_check.get("rows", [])}

    # Now run direct external syphon_probe sweep through the page API.
    log(f"(a) Running external syphon_probe sweep on '{scene_name}'...")
    st = wait_kit_connected(port, scene_name)
    controls = st["kit"]["controls"]

    th.http_json(port, "POST", "/api/defaults", {})
    th.http_json(port, "POST", "/api/hold", {"on": True})
    time.sleep(0.5)

    step_wait_s = 0.30
    idle_replicates = 4
    # Matched-interval idle floor across 4 paired idle gaps.
    idle_floor = {"mad": 0.0, "max_tile_delta": 0.0, "changed_frac": 0.0, "max_signed_bias": 0.0}
    for _ in range(idle_replicates):
        a_rgb, _ = grab_syphon_rgb(syphon_name)
        time.sleep(step_wait_s)
        b_rgb, _ = grab_syphon_rgb(syphon_name)
        d = kc.compute_rgb_metrics(a_rgb, b_rgb, SWEEP_W, SWEEP_H)
        idle_floor = kc.metrics_max(idle_floor, d)

    kit_rows_out = []
    scene_rows_out = []
    all_rows_out = []

    probe_addr = next((c["address"] for c in controls if not c.get("kit_only") and c["kind"] != "trigger"), None)

    try:
        for row in controls:
            addr = row["address"]
            kind = row["kind"]
            hc = host_by_addr.get(addr, {})

            if row.get("kit_only"):
                # Behavioral verification for kit-only meta-control (/vj/takeover).
                th.http_json(port, "POST", "/api/set", {"values": {addr: 0.5}, "hold": True})
                time.sleep(0.2)
                rem_ok = True
                if probe_addr:
                    p_def = next(c["default"] for c in controls if c["address"] == probe_addr)
                    th.http_json(port, "POST", "/api/hold", {"addresses": [probe_addr], "on": False})
                    th.http_json(port, "POST", "/api/set", {"values": {probe_addr: p_def}, "hold": False})
                    time.sleep(0.2)
                    rem1 = get_state(port)["kit"]["values"][probe_addr].get("remaining_s") or 0
                    th.http_json(port, "POST", "/api/set", {"values": {addr: 0.1}, "hold": True})
                    time.sleep(0.2)
                    rem2 = get_state(port)["kit"]["values"][probe_addr].get("remaining_s") or 0
                    rem_ok = rem1 > 20.0 and rem2 <= 6.5
                    th.http_json(port, "POST", "/api/set", {"values": {probe_addr: p_def}, "hold": True})
                th.http_json(port, "POST", "/api/set", {"values": {addr: row["default"]}, "hold": True})
                time.sleep(0.15)
                entry = {
                    "address": addr,
                    "name": row["name"],
                    "label": row["label"],
                    "kind": kind,
                    "category": "kit_control",
                    "verdict": "kit_control",
                    "verified": bool(rem_ok and hc.get("verified")),
                    "host_check_verdict": hc.get("verdict"),
                    "note": "kit-only meta-control verified behaviorally (not expected to move pixels)",
                }
                kit_rows_out.append(entry)
                all_rows_out.append(entry)
                continue

            if kind == "trigger":
                hits_before = get_state(port)["kit"]["values"][addr].get("hits_total", 0)
                a_rgb, _ = grab_syphon_rgb(syphon_name)
                strength = 1.0 if row["max"] >= 1.0 else max(0.6, row["max"])
                th.http_json(port, "POST", "/api/fire", {"address": addr, "strength": strength})
                time.sleep(0.12)
                b1_rgb, _ = grab_syphon_rgb(syphon_name)
                time.sleep(0.22)
                b2_rgb, _ = grab_syphon_rgb(syphon_name)
                d1 = kc.compute_rgb_metrics(a_rgb, b1_rgb, SWEEP_W, SWEEP_H)
                d2 = kc.compute_rgb_metrics(a_rgb, b2_rgb, SWEEP_W, SWEEP_H)
                peak_d = kc.metrics_max(d1, d2)
                hits_after = get_state(port)["kit"]["values"][addr].get("hits_total", 0)
                hits_delta = hits_after - hits_before
                quiesce_ms = quiesce_syphon(syphon_name, idle_floor)
                clears_syphon, ratio_syphon, metric_syphon = kc.evaluate_against_floor(peak_d, idle_floor)
                clears_combined = clears_syphon or (hc.get("verdict") == "effect")
                entry = {
                    "address": addr,
                    "name": row["name"],
                    "label": row["label"],
                    "kind": kind,
                    "category": "scene_control",
                    "verdict": "effect" if clears_combined else "no_effect",
                    "syphon_verdict": "effect" if clears_syphon else "no_effect",
                    "syphon_ratio": ratio_syphon,
                    "syphon_metric": metric_syphon,
                    "syphon_peak": peak_d,
                    "host_check_verdict": hc.get("verdict"),
                    "host_check_ratio": hc.get("ratio"),
                    "host_check_metric": hc.get("winning_metric"),
                    "hits_delta": hits_delta,
                    "quiesce_ms": quiesce_ms,
                }
                scene_rows_out.append(entry)
                all_rows_out.append(entry)
                continue

            # Float or Int row
            pts = int_test_points(row["min"], row["max"]) if kind == "int" else float_quadrature_points(row["min"], row["max"])
            prev_rgb, _ = grab_syphon_rgb(syphon_name)
            best_d = {"mad": 0.0, "max_tile_delta": 0.0, "changed_frac": 0.0, "max_signed_bias": 0.0}
            best_ratio = 0.0
            best_metric = "mad"
            best_point = None
            any_clears = False
            for pt in pts:
                th.http_json(port, "POST", "/api/set", {"values": {addr: pt}, "hold": True})
                time.sleep(step_wait_s)
                nxt_rgb, _ = grab_syphon_rgb(syphon_name)
                d = kc.compute_rgb_metrics(prev_rgb, nxt_rgb, SWEEP_W, SWEEP_H)
                best_d = kc.metrics_max(best_d, d)
                cl, r, m = kc.evaluate_against_floor(d, idle_floor)
                if cl:
                    any_clears = True
                if r >= best_ratio:
                    best_ratio, best_metric, best_point = r, m, pt
                prev_rgb = nxt_rgb

            th.http_json(port, "POST", "/api/set", {"values": {addr: row["default"]}, "hold": True})
            quiesce_ms = quiesce_syphon(syphon_name, idle_floor)
            clears_combined = any_clears or (hc.get("verdict") == "effect")
            entry = {
                "address": addr,
                "name": row["name"],
                "label": row["label"],
                "kind": kind,
                "category": "scene_control",
                "verdict": "effect" if clears_combined else "no_effect",
                "syphon_verdict": "effect" if any_clears else "no_effect",
                "syphon_ratio": best_ratio,
                "syphon_metric": best_metric,
                "syphon_point": best_point,
                "syphon_peak": best_d,
                "host_check_verdict": hc.get("verdict"),
                "host_check_ratio": hc.get("ratio"),
                "host_check_metric": hc.get("winning_metric"),
                "quiesce_ms": quiesce_ms,
            }
            scene_rows_out.append(entry)
            all_rows_out.append(entry)
    finally:
        th.http_json(port, "POST", "/api/defaults", {})
        time.sleep(0.3)

    counts = {
        "total": len(all_rows_out),
        "kit_control": len(kit_rows_out),
        "scene_effect": sum(1 for r in scene_rows_out if r["verdict"] == "effect"),
        "scene_no_effect": sum(1 for r in scene_rows_out if r["verdict"] == "no_effect"),
        "syphon_direct_effect": sum(1 for r in scene_rows_out if r["syphon_verdict"] == "effect"),
        "host_check_effect": sum(1 for r in scene_rows_out if r["host_check_verdict"] == "effect"),
    }

    by_addr = {r["address"]: r for r in all_rows_out}
    if scene_name == "smoke":
        sweep_pass = (
            all(by_addr.get(a, {}).get("verdict") == "effect" for a in SMOKE_ACTIVE_ROWS)
            and all(by_addr.get(a, {}).get("syphon_verdict") == "effect" for a in SMOKE_ACTIVE_ROWS)
            and by_addr.get("/vj/takeover", {}).get("verdict") == "kit_control"
            and by_addr.get("/vj/takeover", {}).get("verified") is True
            and host_check.get("counts", {}).get("error", 0) == 0
        )
    else:
        sweep_pass = (
            len(all_rows_out) == len(controls)
            and by_addr.get("/vj/takeover", {}).get("verdict") == "kit_control"
            and by_addr.get("/vj/takeover", {}).get("verified") is True
            and host_check.get("counts", {}).get("error", 0) == 0
        )

    return {
        "pass": sweep_pass,
        "idle_replicates": idle_replicates,
        "syphon_idle_floor": idle_floor,
        "host_check_idle_floor_steady": host_check.get("idle_floor_steady"),
        "host_check_idle_floor_burst": host_check.get("idle_floor_burst"),
        "counts": counts,
        "kit_rows": kit_rows_out,
        "scene_rows": scene_rows_out,
        "rows": all_rows_out,
    }


def parse_recording_oracle(recording_path, controls, from_s=0.0, to_s=None):
    """Independently parses a .jsonl / .jsonl.gz recording and computes expected per-row stats & hits_total."""
    by_addr = {c["address"]: c for c in controls}
    per_row = {}
    prev_trig = {}
    for c in controls:
        a = c["address"]
        per_row[a] = {
            "kind": c["kind"],
            "messages": 0,
            "min": None,
            "max": None,
            "expected_hits": 0 if c["kind"] == "trigger" else None,
        }
        if c["kind"] == "trigger":
            prev_trig[a] = float(c["default"])

    opener = gzip.open if recording_path.endswith(".gz") else open
    header = None
    total_msgs = 0
    end_t = from_s
    with opener(recording_path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if "t" not in obj or "a" not in obj or not isinstance(obj.get("v"), list):
                if header is None:
                    header = obj
                continue
            t = float(obj["t"])
            if to_s is not None and t > to_s:
                continue
            end_t = max(end_t, t)
            addr = obj["a"]
            row = by_addr.get(addr)
            if not row or not obj["v"]:
                continue
            raw_v = obj["v"][0]
            if isinstance(raw_v, bool):
                v = 1.0 if raw_v else 0.0
            elif isinstance(raw_v, (int, float)) and math.isfinite(raw_v):
                v = float(raw_v)
            else:
                continue
            v = min(float(row["max"]), max(float(row["min"]), v))
            if row["kind"] == "int":
                v = float(round(v))

            if t <= from_s:
                # Pre-from catch-up sets trigger prev without counting replay hits.
                if row["kind"] == "trigger":
                    prev_trig[addr] = v
                continue

            total_msgs += 1
            st = per_row[addr]
            st["messages"] += 1
            st["min"] = v if st["min"] is None else min(st["min"], v)
            st["max"] = v if st["max"] is None else max(st["max"], v)
            if row["kind"] == "trigger":
                if v >= 0.5 and prev_trig[addr] < 0.5:
                    st["expected_hits"] += 1
                prev_trig[addr] = v

    return {
        "header": header,
        "from_s": from_s,
        "to_s": to_s,
        "end_t": round(end_t, 4),
        "matched_messages": total_msgs,
        "rows": per_row,
    }


def run_recording_replay(port, osc_port, syphon_name, scene_name, staged_dist, recording_path, replay_rate):
    """Part (b): Replays a .jsonl.gz recording inside three-host and validates oracle hits_total + Syphon motion."""
    rel_name = os.path.basename(recording_path)
    replay_url = f"/docs/port/osc/{rel_name}"
    log(f"(b) Replaying {replay_url} at rate={replay_rate}x on '{scene_name}'...")

    st_before = wait_kit_connected(port, scene_name)
    controls = st_before["kit"]["controls"]
    oracle = parse_recording_oracle(recording_path, controls, from_s=0.0, to_s=None)

    query = f"replay={replay_url}&from=0&rate={replay_rate}"
    th.switch_scene(SLOT_NAME, scene_dir=staged_dist, port=port, osc_port=osc_port, page_query=query)
    wait_kit_connected(port, scene_name)

    # Sample Syphon frames across the replay until kit.replay.done == true.
    syphon_samples = []
    prev_rgb = None
    max_delta = {"mad": 0.0, "max_tile_delta": 0.0, "changed_frac": 0.0, "max_signed_bias": 0.0}
    deadline = time.monotonic() + max(45.0, (oracle["end_t"] / max(replay_rate, 0.5)) + 25.0)
    final_state = None
    last_grab_t = 0.0

    while time.monotonic() < deadline:
        st = get_state(port)
        rep = (st.get("kit") or {}).get("replay") or {}
        now = time.monotonic()
        if now - last_grab_t >= 1.8 and len(syphon_samples) < 10:
            last_grab_t = now
            rgb, info = grab_syphon_rgb(syphon_name)
            delta = kc.compute_rgb_metrics(prev_rgb, rgb, SWEEP_W, SWEEP_H) if prev_rgb is not None else None
            if delta is not None:
                max_delta = kc.metrics_max(max_delta, delta)
            prev_rgb = rgb
            syphon_samples.append({
                "song_t": rep.get("song_t"),
                "full_mean_luma": info.get("full_mean_luma"),
                "delta_vs_prev": delta,
            })
        if rep.get("active") and rep.get("done"):
            final_state = st
            break
        time.sleep(0.25)

    assert final_state is not None, "recording replay did not reach done=true before timeout"
    values = final_state["kit"]["values"]
    trigger_comparison = {}
    triggers_match = True
    for c in controls:
        a = c["address"]
        row_oracle = oracle["rows"][a]
        if c["kind"] == "trigger":
            obs = int(values.get(a, {}).get("hits_total", 0))
            exp = int(row_oracle["expected_hits"])
            ok = obs == exp
            if not ok:
                triggers_match = False
            trigger_comparison[a] = {"expected_hits": exp, "observed_hits": obs, "match": ok}

    syphon_active = len(syphon_samples) >= 3 and (max_delta["mad"] > 0.2 or max_delta["max_tile_delta"] > 1.5)
    return {
        "pass": bool(triggers_match and syphon_active),
        "recording": os.path.relpath(recording_path, ROOT),
        "replay_url": replay_url,
        "replay_rate": replay_rate,
        "replay_status": final_state["kit"]["replay"],
        "oracle_matched_messages": oracle["matched_messages"],
        "row_coverage": oracle["rows"],
        "trigger_comparison": trigger_comparison,
        "syphon_activity": {
            "active": syphon_active,
            "sample_count": len(syphon_samples),
            "max_inter_sample_delta": max_delta,
            "samples": syphon_samples,
        },
    }


def run_pulse_conformance(port, osc_port, scene_name, staged_dist, recording_path):
    """Part (c): Same-frame 1 -> 0 trigger pulse conformance across UDP single, UDP #bundle, page fire, and ?replay=."""
    log(f"(c) Running same-frame 1 -> 0 pulse conformance on '{scene_name}'...")
    # Return to live mode (no replay).
    th.switch_scene(SLOT_NAME, scene_dir=staged_dist, port=port, osc_port=osc_port, page_query="")
    st = wait_kit_connected(port, scene_name)
    controls = st["kit"]["controls"]
    triggers = [c["address"] for c in controls if c["kind"] == "trigger"]
    assert "/vj/shock" in triggers, f"expected /vj/shock in trigger rows: {triggers}"

    def hits_of(addr):
        return int(get_state(port)["kit"]["values"][addr].get("hits_total", 0))

    per_trigger = {}
    for addr in triggers:
        # 1. UDP single packets (1 then 0 within 1 frame), 3 rounds spaced 80 ms apart.
        h0 = hits_of(addr)
        for _ in range(3):
            kc.send_udp(osc_port, kc.encode_osc_message(addr, [1.0]))
            kc.send_udp(osc_port, kc.encode_osc_message(addr, [0.0]))
            time.sleep(0.08)
        time.sleep(0.25)
        h1 = hits_of(addr)
        udp_single_delta = h1 - h0

        # 2a. UDP #bundle single pulse [1, 0] -> +1
        kc.send_udp(osc_port, kc.encode_osc_bundle([(addr, [1.0]), (addr, [0.0])]))
        time.sleep(0.25)
        h2 = hits_of(addr)
        bundle_single_delta = h2 - h1

        # 2b. UDP #bundle double pulse [1, 0, 1, 0] -> +2 (hits == 2 in one frame!)
        kc.send_udp(
            osc_port,
            kc.encode_osc_bundle([(addr, [1.0]), (addr, [0.0]), (addr, [1.0]), (addr, [0.0])]),
        )
        time.sleep(0.25)
        h3 = hits_of(addr)
        bundle_double_delta = h3 - h2

        # 3. Page POST /api/fire rapid burst (5 back-to-back calls -> +5)
        for _ in range(5):
            code, _ = th.http_json(port, "POST", "/api/fire", {"address": addr, "strength": 1.0})
            assert code == 200
        time.sleep(0.25)
        h4 = hits_of(addr)
        page_burst_delta = h4 - h3

        per_trigger[addr] = {
            "udp_single_3x": {"expected": 3, "observed": udp_single_delta, "ok": udp_single_delta == 3},
            "udp_bundle_single": {"expected": 1, "observed": bundle_single_delta, "ok": bundle_single_delta == 1},
            "udp_bundle_double": {"expected": 2, "observed": bundle_double_delta, "ok": bundle_double_delta == 2},
            "page_fire_burst_5x": {"expected": 5, "observed": page_burst_delta, "ok": page_burst_delta == 5},
            "pass": (
                udp_single_delta == 3
                and bundle_single_delta == 1
                and bundle_double_delta == 2
                and page_burst_delta == 5
            ),
        }

    # 4. ?replay= same-frame 1 -> 0 pulses: slice 22.0..31.0 at rate=10x (1 frame ~167 ms > 50 ms pulse width)
    rel_name = os.path.basename(recording_path)
    replay_url = f"/docs/port/osc/{rel_name}"
    oracle_slice = parse_recording_oracle(recording_path, controls, from_s=22.0, to_s=31.0)
    th.switch_scene(
        SLOT_NAME,
        scene_dir=staged_dist,
        port=port,
        osc_port=osc_port,
        page_query=f"replay={replay_url}&from=22.0&to=31.0&rate=10",
    )
    wait_kit_connected(port, scene_name)
    done_st = wait_for(
        lambda: (lambda s: s if ((s.get("kit") or {}).get("replay") or {}).get("done") else None)(get_state(port)),
        timeout_s=25.0,
        interval_s=0.15,
    )
    assert done_st is not None, "replay pulse slice did not finish"
    replay_pulses = {}
    replay_pulses_ok = True
    for addr in triggers:
        exp = int(oracle_slice["rows"][addr]["expected_hits"])
        obs = int(done_st["kit"]["values"][addr].get("hits_total", 0))
        ok = obs == exp
        if not ok:
            replay_pulses_ok = False
        replay_pulses[addr] = {"expected": exp, "observed": obs, "ok": ok}

    # Ensure at least one trigger actually fired in the replay pulse slice.
    total_replay_edges = sum(v["expected"] for v in replay_pulses.values())
    replay_pulses_ok = replay_pulses_ok and total_replay_edges >= 2

    all_ok = all(v["pass"] for v in per_trigger.values()) and replay_pulses_ok
    return {
        "pass": all_ok,
        "ingress_per_trigger": per_trigger,
        "replay_same_frame_slice": {
            "pass": replay_pulses_ok,
            "window_s": [22.0, 31.0],
            "rate": 10,
            "triggers": replay_pulses,
        },
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scene", required=True, help="Scene directory (e.g. three/kit/smoke or three/scenes/gravity_lattice)")
    ap.add_argument("--recording", default=DEFAULT_RECORDING, help="Recording .jsonl.gz under docs/port/osc/")
    ap.add_argument("--replay-rate", type=float, default=10.0)
    ap.add_argument("--out", default=None, help="Output JSON path (default: docs/port/kit-conformance-<scene>.json)")
    args = ap.parse_args()

    # Enforce GPU lock automatically when not already held.
    if not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):
        cmd = ["python3", os.path.join(ROOT, "tools", "gpu_lock.py"), "run", "--owner", "three-kit", "--", sys.executable] + sys.argv
        raise SystemExit(subprocess.call(cmd))

    if not os.path.exists(gm.PROBE_BIN):
        gm.ensure_binaries()

    scene_name, staged_dist, tmp_dir = prepare_scene_dir(args.scene)
    out_path = args.out or os.path.join(ROOT, "docs", "port", f"kit-conformance-{scene_name}.json")
    status_before = kc.vj_status()

    th.stop_host(osc_port=OSC_PORT)
    time.sleep(0.25)

    slots = [{
        "name": SLOT_NAME,
        "scene_dir": os.path.realpath(staged_dist),
        "syphon_name": SYPHON_NAME,
        "page_port": PAGE_PORT,
    }]

    try:
        res = th.start_or_attach(
            slots=slots,
            osc_port=OSC_PORT,
            capture_mode="ipc",
            window_state="invisible",
            restart_if_stale=True,
        )
        host_pid = int(res["pid"])
        wait_kit_connected(PAGE_PORT, scene_name)

        part_a = run_syphon_sweep(PAGE_PORT, SYPHON_NAME, scene_name)
        part_b = run_recording_replay(
            PAGE_PORT, OSC_PORT, SYPHON_NAME, scene_name, staged_dist, args.recording, args.replay_rate
        )
        part_c = run_pulse_conformance(PAGE_PORT, OSC_PORT, scene_name, staged_dist, args.recording)
    finally:
        th.stop_host(port=PAGE_PORT, osc_port=OSC_PORT)
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    status_after = kc.vj_status()
    overall = bool(part_a["pass"] and part_b["pass"] and part_c["pass"])
    report = {
        "scene": scene_name,
        "scene_path": os.path.relpath(os.path.realpath(args.scene), ROOT),
        "read_only_staged": tmp_dir is not None,
        "pass": overall,
        "host_pid": host_pid,
        "status_before": status_before,
        "status_after": status_after,
        "syphon_sweep": part_a,
        "recording_replay": part_b,
        "pulse_conformance": part_c,
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
        f.write("\n")

    summary = {
        "scene": scene_name,
        "out": os.path.relpath(out_path, ROOT),
        "pass": overall,
        "sweep_counts": part_a["counts"],
        "sweep_pass": part_a["pass"],
        "replay_pass": part_b["pass"],
        "replay_triggers": part_b["trigger_comparison"],
        "pulse_pass": part_c["pass"],
    }
    print(json.dumps(summary, indent=2))
    sys.exit(0 if overall else 1)


if __name__ == "__main__":
    main()
