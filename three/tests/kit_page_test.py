#!/usr/bin/env python3
"""Acceptance test suite for the shared three-host dark-booth control page (Kit Goal 5).

Runs via tools/three_host.py, tools/chrome_shared.py, and tools/gpu_lock.py on test ports
(UDP 19201, HTTP 19210, Syphon THREE_TEST_PAGE) without stealing focus or opening visible windows.

Covers:
  1. HTTP API endpoints & guards (403 foreign/missing Host, 415 non-JSON POST, 400 unknown
     address/field/value, 404 unknown path, 405 wrong method, 409 concurrent Check all).
  2. Non-kit scene ("embedded") handling without errors.
  3. Set, hold, release, rapid double-fire triggers, presets (save/recall/delete/protected
     "defaults"/scene scoping/cleanup), host-side beat simulator + Takeover release on stop,
     live changing BMP preview frames, provenance, cumulative hits_total, Takeover countdown.
  4. Held row ignores 60 Hz UDP OSC on real Syphon pixels (syphon_probe grab).
  5. CDP Input.dispatchMouseEvent fader drag under 60 Hz UDP OSC -> zero snap-back during
     and after release.
  6. DOM invariants at 1440x900 and 1024x768: zero horizontal overflow, >= 44 px targets,
     live preview loaded, zero console/page/HTTP errors.
  7. Populated dark-booth screenshots into three/tests/page_shots/ (live preview visible,
     mixed osc/page/held + countdown, Check all table) at 1440x900 and 1024x768.
  8. Paired 60 s syphon_probe monitor (baseline -> open page with live preview -> baseline)
     recording load_1m, fps_trustworthy, missed_vsyncs, frame_interval_ms, preview fps,
     and ipc_handler_ms.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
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
SYPHON_NAME = "THREE_TEST_PAGE"
SMOKE_DIR = os.path.join(ROOT, "three", "kit", "smoke")
SMOKE_DIST = os.path.join(SMOKE_DIR, "dist")
PROBE_DIR = os.path.join(ROOT, "three", "tests", "webgpu_probe")
PROBE_DIST = os.path.join(PROBE_DIR, "dist")
OBS_SRC = os.path.join(ROOT, "three", "tests", "window_observer.m")
OBS_BIN = os.path.join(ROOT, "three", "tests", "dist", "window_observer")
SHOTS_DIR = os.path.join(ROOT, "three", "tests", "page_shots")


def log(msg):
    print(f"[kit-page-test {time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def ensure_helpers():
    if not os.path.exists(gm.PROBE_BIN):
        gm.ensure_binaries()
    os.makedirs(os.path.dirname(OBS_BIN), exist_ok=True)
    if not os.path.exists(OBS_BIN) or os.path.getmtime(OBS_SRC) > os.path.getmtime(OBS_BIN):
        subprocess.run(
            [
                "clang", "-ObjC", "-fobjc-arc", "-O2", "-Wall", "-Wextra",
                "-framework", "AppKit", "-framework", "CoreGraphics", "-framework", "Foundation",
                OBS_SRC, "-o", OBS_BIN,
            ],
            check=True,
        )


def observe_windows(pid=None):
    cmd = [OBS_BIN, "snapshot"]
    if pid is not None:
        cmd.append(str(pid))
    r = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def wait_for(fn, timeout_s=10.0, interval_s=0.08):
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
    assert code == 200, f"GET /api/state returned {code}: {data}"
    return data


def wait_kit_connected(port=PAGE_PORT, expected_scene=None, timeout_s=12.0):
    def check():
        s = get_state(port)
        kit = s.get("kit") or {}
        if not kit.get("connected"):
            return None
        if expected_scene and kit.get("scene_name") != expected_scene:
            return None
        if not kit.get("controls"):
            return None
        return s
    s = wait_for(check, timeout_s=timeout_s, interval_s=0.1)
    assert s is not None, f"kit did not connect (expected_scene={expected_scene})"
    return s


def test_http_guards(port=PAGE_PORT):
    checks = {}
    s, _ = th.http_call(port, "GET", "/api/state", host_header="evil.example")
    checks["403_foreign_host"] = (s == 403, s)
    s, _ = th.http_call(port, "GET", "/api/state", host_header="")
    checks["403_empty_host"] = (s == 403, s)
    s, _ = th.http_call(port, "POST", "/api/set", body="{}", headers={"Content-Type": "text/plain"})
    checks["415_non_json_post"] = (s == 415, s)
    s, _ = th.http_call(port, "POST", "/api/set", body={"values": {"/vj/nope": 0.5}})
    checks["400_unknown_address"] = (s == 400, s)
    s, _ = th.http_call(port, "POST", "/api/set", body={"values": {"/vj/level": 0.5}, "bogus": 1})
    checks["400_unknown_field"] = (s == 400, s)
    s, _ = th.http_call(port, "POST", "/api/set", body={"values": {"/vj/shock": 1.0}})
    checks["400_trigger_in_set"] = (s == 400, s)
    s, _ = th.http_call(port, "POST", "/api/fire", body={"address": "/vj/level", "strength": 1.0})
    checks["400_non_trigger_fire"] = (s == 400, s)
    s, _ = th.http_call(port, "POST", "/api/sim", body={"on": True, "bpm": 9999.0})
    checks["400_bad_bpm"] = (s == 400, s)
    s, _ = th.http_call(port, "GET", "/api/does-not-exist")
    checks["404_unknown_path"] = (s == 404, s)
    s, _ = th.http_call(port, "DELETE", "/api/state")
    checks["405_delete_state"] = (s == 405, s)
    s, _ = th.http_call(port, "GET", "/api/set")
    checks["405_get_set"] = (s == 405, s)
    s, _ = th.http_call(port, "POST", "/", body="{}")
    checks["405_post_root"] = (s == 405, s)

    # 409 concurrent Check all + clean abort
    s1, _ = th.http_call(port, "POST", "/api/check", body={})
    s2, _ = th.http_call(port, "POST", "/api/check", body={})
    checks["200_check_start"] = (s1 == 200, s1)
    checks["409_concurrent_check"] = (s2 == 409, s2)
    s_ab, _ = th.http_call(port, "POST", "/api/check/abort", body={})
    checks["200_check_abort"] = (s_ab == 200, s_ab)
    done = wait_for(lambda: th.http_json(port, "GET", "/api/check")[1].get("state") in ("aborted", "done", "failed"), 15.0)
    chk_after = th.http_json(port, "GET", "/api/check")[1]
    checks["check_aborted_restored"] = (bool(done) and chk_after.get("restored") is True, chk_after.get("state"))

    ok = all(v[0] for v in checks.values())
    return {"pass": ok, "checks": {k: {"ok": v[0], "got": v[1]} for k, v in checks.items()}}


def test_controls_presets_sim_preview(port=PAGE_PORT, osc_port=OSC_PORT):
    results = {}

    # Reset cleanly first
    th.http_json(port, "POST", "/api/defaults", {})
    time.sleep(0.25)

    # 1. Enrichment check (contract metadata in GROUPS order)
    s = wait_kit_connected(port, "smoke")
    controls = s["kit"]["controls"]
    by_addr = {c["address"]: c for c in controls}
    results["enriched_metadata"] = {
        "ok": (
            len(controls) == 15
            and by_addr["/vj/level"]["label"] == "Light Level"
            and bool(by_addr["/vj/level"]["plain"])
            and by_addr["/vj/takeover"]["kit_only"] is True
            and [sec["title"] for sec in s["kit"]["sections"]][0] == "Light and colour"
        ),
        "count": len(controls),
        "sections": [sec["title"] for sec in s["kit"]["sections"]],
    }

    # 2. Set + provenance + live Takeover countdown
    th.http_json(port, "POST", "/api/set", {"values": {"/vj/takeover": 0.2}, "hold": True})  # 12 s
    time.sleep(0.2)
    th.http_json(port, "POST", "/api/set", {"values": {"/vj/level": 0.77}, "hold": False})
    time.sleep(0.25)
    s1 = get_state(port)["kit"]["values"]["/vj/level"]
    time.sleep(0.75)
    s2 = get_state(port)["kit"]["values"]["/vj/level"]
    rem1, rem2 = s1.get("remaining_s"), s2.get("remaining_s")
    results["set_provenance_countdown"] = {
        "ok": (
            abs(s1["value"] - 0.77) < 1e-3
            and s1["source"] == "page"
            and s1["held"] is False
            and isinstance(rem1, (int, float))
            and isinstance(rem2, (int, float))
            and rem1 > 5.0
            and rem2 < rem1
        ),
        "rem_before": rem1,
        "rem_after": rem2,
    }

    # 3. Hold + release
    th.http_json(port, "POST", "/api/hold", {"addresses": ["/vj/level"], "on": True})
    time.sleep(0.25)
    sh = get_state(port)["kit"]["values"]["/vj/level"]
    th.http_json(port, "POST", "/api/hold", {"addresses": ["/vj/level"], "on": False})
    time.sleep(0.25)
    sr = get_state(port)["kit"]["values"]["/vj/level"]
    results["hold_and_release"] = {
        "ok": (sh["held"] is True and sh["remaining_s"] is None and sr["held"] is False and sr["remaining_s"] == 0),
        "held_state": sh,
        "released_state": sr,
    }

    # 4. Rapid double-fire trigger (lossless cumulative hits_total)
    before_hits = get_state(port)["kit"]["values"]["/vj/shock"].get("hits_total", 0)
    th.http_json(port, "POST", "/api/fire", {"address": "/vj/shock", "strength": 1.1})
    th.http_json(port, "POST", "/api/fire", {"address": "/vj/shock", "strength": 1.4})
    time.sleep(0.25)
    after_trig = get_state(port)["kit"]["values"]["/vj/shock"]
    results["rapid_double_fire"] = {
        "ok": (after_trig.get("hits_total") == before_hits + 2 and abs((after_trig.get("last_peak") or 0) - 1.4) < 0.05),
        "before": before_hits,
        "after": after_trig,
    }

    # 5. Live changing preview BMP (non-black, hash changes between level=0 and level=1)
    th.http_json(port, "POST", "/api/set", {"values": {"/vj/level": 0.0}, "hold": True})
    time.sleep(0.35)
    # Prime lease with one request, then grab dark frame.
    th.http_call(port, "GET", "/api/frame.bmp")
    time.sleep(0.25)
    code_d, bmp_d = th.http_call(port, "GET", "/api/frame.bmp")
    th.http_json(port, "POST", "/api/set", {"values": {"/vj/level": 1.0}, "hold": True})
    time.sleep(0.45)
    code_b, bmp_b = th.http_call(port, "GET", "/api/frame.bmp")
    w_d, h_d, rgb_d = kc.parse_bmp_rgb(bmp_d)
    w_b, h_b, rgb_b = kc.parse_bmp_rgb(bmp_b)
    mean_d = sum(rgb_d) / len(rgb_d)
    mean_b = sum(rgb_b) / len(rgb_b)
    hash_d = hashlib.sha256(bmp_d).hexdigest()[:16]
    hash_b = hashlib.sha256(bmp_b).hexdigest()[:16]
    results["live_preview_bmp"] = {
        "ok": (
            code_d == 200 and code_b == 200
            and (w_d, h_d) == (480, 270)
            and (w_b, h_b) == (480, 270)
            and hash_d != hash_b
            and mean_b > mean_d + 80.0
        ),
        "size": [w_b, h_b],
        "mean_dark": round(mean_d, 2),
        "mean_bright": round(mean_b, 2),
        "hash_dark": hash_d,
        "hash_bright": hash_b,
    }

    # 6. Presets: save (excludes triggers), recall, protected "defaults", delete, scene scoping
    th.http_json(port, "POST", "/api/set", {"values": {"/vj/level": 0.62, "/vj/beat": 0.4}, "hold": True})
    time.sleep(0.25)
    c_def_save, _ = th.http_call(port, "POST", "/api/presets", {"name": "defaults"})
    c_def_del, _ = th.http_call(port, "POST", "/api/presets/delete", {"name": "defaults"})
    c_save, save_data = th.http_json(port, "POST", "/api/presets", {"name": "booth-test"})
    _, plist = th.http_json(port, "GET", "/api/presets")
    saved_vals = (plist.get("presets") or {}).get("booth-test", {}).get("values", {})
    triggers_excluded = all(t not in saved_vals for t in ("/vj/shock", "/vj/hit", "/vj/drop"))
    # Mutate level away, recall preset, verify level returns to 0.62.
    th.http_json(port, "POST", "/api/set", {"values": {"/vj/level": 0.1}, "hold": True})
    time.sleep(0.25)
    c_rec, _ = th.http_json(port, "POST", "/api/presets/recall", {"name": "booth-test", "hold": True})
    time.sleep(0.25)
    recalled_level = get_state(port)["kit"]["values"]["/vj/level"]["value"]
    # Built-in defaults recall
    c_rec_def, _ = th.http_json(port, "POST", "/api/presets/recall", {"name": "defaults"})
    time.sleep(0.25)
    def_level = get_state(port)["kit"]["values"]["/vj/level"]["value"]
    # Delete preset
    c_del, _ = th.http_json(port, "POST", "/api/presets/delete", {"name": "booth-test"})
    c_del_again, _ = th.http_call(port, "POST", "/api/presets/delete", {"name": "booth-test"})
    _, plist_after = th.http_json(port, "GET", "/api/presets")

    # Verify scene scoping by switching temporarily to webgpu_probe (different scene.name = "webgpu_probe").
    th.http_json(port, "POST", "/api/presets", {"name": "smoke-only"})
    th.switch_scene(SLOT_NAME, scene_dir=PROBE_DIST, port=port, osc_port=osc_port, page_query="scale=1&iters=0")
    wait_kit_connected(port, "webgpu_probe")
    _, probe_presets = th.http_json(port, "GET", "/api/presets")
    scoped_ok = probe_presets.get("scene") == "webgpu_probe" and "smoke-only" not in (probe_presets.get("presets") or {})
    # Switch back to smoke and delete smoke-only preset cleanly.
    th.switch_scene(SLOT_NAME, scene_dir=SMOKE_DIST, port=port, osc_port=osc_port, page_query="")
    wait_kit_connected(port, "smoke")
    _, smoke_presets_back = th.http_json(port, "GET", "/api/presets")
    smoke_has_it = "smoke-only" in (smoke_presets_back.get("presets") or {})
    th.http_json(port, "POST", "/api/presets/delete", {"name": "smoke-only"})

    results["presets"] = {
        "ok": (
            c_def_save == 400 and c_def_del == 400
            and c_save == 200 and triggers_excluded
            and c_rec == 200 and abs(recalled_level - 0.62) < 1e-3
            and c_rec_def == 200 and abs(def_level - 0.5) < 1e-3
            and c_del == 200 and c_del_again == 400
            and "booth-test" not in (plist_after.get("presets") or {})
            and scoped_ok and smoke_has_it
        ),
        "recalled_level": recalled_level,
        "defaults_level": def_level,
        "scene_scoped": scoped_ok and smoke_has_it,
    }

    # 7. Host-side beat simulator + Takeover release on stop
    th.http_json(port, "POST", "/api/defaults", {})
    time.sleep(0.2)
    shock_before = get_state(port)["kit"]["values"]["/vj/shock"].get("hits_total", 0)
    th.http_json(port, "POST", "/api/sim", {"on": True, "bpm": 200.0, "shock_every": 2})
    beat_samples = []
    for _ in range(8):
        time.sleep(0.12)
        st_sim = get_state(port)
        beat_samples.append(st_sim["kit"]["values"]["/vj/beat"]["value"])
    sim_state_on = get_state(port)["sim"]
    shock_after = get_state(port)["kit"]["values"]["/vj/shock"].get("hits_total", 0)
    th.http_json(port, "POST", "/api/sim", {"on": False})
    time.sleep(0.25)
    st_after_stop = get_state(port)
    # Send UDP OSC right after stopping sim: must take over immediately because Takeover was released!
    kc.send_osc_value(osc_port, "/vj/level", 0.17)
    time.sleep(0.25)
    lvl_after_osc = get_state(port)["kit"]["values"]["/vj/level"]
    results["beat_simulator"] = {
        "ok": (
            sim_state_on.get("on") is True
            and (max(beat_samples) - min(beat_samples)) > 0.15
            and shock_after > shock_before
            and st_after_stop["sim"]["on"] is False
            and abs(lvl_after_osc["value"] - 0.17) < 1e-3
            and lvl_after_osc["source"] == "osc"
        ),
        "beat_span": [round(min(beat_samples), 3), round(max(beat_samples), 3)],
        "shock_delta": shock_after - shock_before,
        "after_stop_osc": lvl_after_osc,
    }

    # 8. Held row ignores 60 Hz UDP OSC on REAL Syphon pixels
    th.http_json(port, "POST", "/api/set", {"values": {"/vj/level": 1.0}, "hold": True})
    time.sleep(0.35)
    stop_osc = threading.Event()
    def spam_60hz_zero():
        while not stop_osc.is_set():
            kc.send_osc_value(osc_port, "/vj/level", 0.0)
            time.sleep(1.0 / 60.0)
    t_spam = threading.Thread(target=spam_60hz_zero, daemon=True)
    t_spam.start()
    try:
        time.sleep(0.7)
        luma_held = gm.run_probe("grab", "--server", SYPHON_NAME, "--timeout", "6")["center_luma"]
        th.http_json(port, "POST", "/api/hold", {"addresses": ["/vj/level"], "on": False})
        time.sleep(0.6)
        luma_released = gm.run_probe("grab", "--server", SYPHON_NAME, "--timeout", "6")["center_luma"]
    finally:
        stop_osc.set()
        t_spam.join(timeout=3.0)
    results["hold_vs_60hz_osc_syphon"] = {
        "ok": (luma_held > 0.6 and luma_released < 0.2),
        "center_luma_held": luma_held,
        "center_luma_released": luma_released,
    }

    # 9. Non-kit scene ("embedded") handled cleanly without errors
    th.switch_scene(SLOT_NAME, scene_dir="embedded", port=port, osc_port=osc_port, page_query="")
    time.sleep(0.5)
    emb_state = get_state(port)
    code_emb_set, _ = th.http_call(port, "POST", "/api/set", body={"values": {"/vj/level": 0.5}})
    with kc.CdpSession() as cdp:
        cdp.set_viewport(1440, 900)
        cdp.navigate(f"http://127.0.0.1:{port}/", wait_s=0.9)
        notice_visible = cdp.evaluate("!document.getElementById('non-kit-notice').hidden")
        emb_errors = {
            "console": list(cdp.console_errors),
            "exceptions": list(cdp.page_exceptions),
            "http": list(cdp.http_errors),
        }
    th.switch_scene(SLOT_NAME, scene_dir=SMOKE_DIST, port=port, osc_port=osc_port, page_query="")
    wait_kit_connected(port, "smoke")
    results["non_kit_embedded"] = {
        "ok": (
            emb_state["kit"]["connected"] is False
            and code_emb_set == 400
            and notice_visible is True
            and not emb_errors["console"]
            and not emb_errors["exceptions"]
            and not emb_errors["http"]
        ),
        "errors": emb_errors,
    }

    all_ok = all(v["ok"] for v in results.values())
    return {"pass": all_ok, "checks": results}


def test_cdp_drag_dom_and_shots(port=PAGE_PORT, osc_port=OSC_PORT, capture_shots=True):
    url = f"http://127.0.0.1:{port}/"
    out = {}

    th.http_json(port, "POST", "/api/defaults", {})
    time.sleep(0.3)

    with kc.CdpSession() as cdp:
        # 1. Zero fader snap-back drag under 60 Hz UDP OSC
        cdp.set_viewport(1440, 900)
        cdp.navigate(url, wait_s=1.0)
        wait_for(lambda: cdp.evaluate("document.querySelectorAll('.ctl-card').length >= 10"), 8.0)

        # Flood /vj/level = 0.05 at 60 Hz while NOT held.
        stop_flood = threading.Event()
        def flood_osc():
            while not stop_flood.is_set():
                kc.send_osc_value(osc_port, "/vj/level", 0.05)
                time.sleep(1.0 / 60.0)
        t_flood = threading.Thread(target=flood_osc, daemon=True)
        t_flood.start()
        try:
            time.sleep(0.4)
            rect = cdp.evaluate("""(() => {
                const inp = document.querySelector('.ctl-card[data-addr="/vj/level"] input[type="range"]');
                inp.scrollIntoView({block: "center"});
                const r = inp.getBoundingClientRect();
                return {x: r.left, y: r.top, w: r.width, h: r.height, val: Number(inp.value)};
            })()""")
            assert rect and rect["w"] > 40, f"could not locate /vj/level fader: {rect}"
            y = rect["y"] + rect["h"] / 2.0
            start_x = rect["x"] + rect["w"] * 0.25
            end_x = rect["x"] + rect["w"] * 0.85

            cdp.dispatch_mouse("mousePressed", start_x, y, button="left", buttons=1, click_count=1)
            drag_vals = []
            steps = 12
            for i in range(1, steps + 1):
                x = start_x + (end_x - start_x) * (i / steps)
                cdp.dispatch_mouse("mouseMoved", x, y, button="left", buttons=1, click_count=1)
                time.sleep(0.035)
                drag_vals.append(cdp.evaluate("Number(document.querySelector('.ctl-card[data-addr=\"/vj/level\"] input[type=\"range\"]').value)"))
            cdp.dispatch_mouse("mouseReleased", end_x, y, button="left", buttons=0, click_count=1)

            post_vals = []
            for _ in range(12):
                time.sleep(0.10)
                post_vals.append(cdp.evaluate("Number(document.querySelector('.ctl-card[data-addr=\"/vj/level\"] input[type=\"range\"]').value)"))

            srv_lvl = get_state(port)["kit"]["values"]["/vj/level"]
        finally:
            stop_flood.set()
            t_flood.join(timeout=3.0)

        # Monotonic non-snapback during drag (allow tiny initial step, never drop back near 0.05)
        drag_snapbacks = sum(1 for a, b in zip(drag_vals, drag_vals[1:]) if b < a - 0.05)
        post_min = min(post_vals)
        post_max = max(post_vals)
        out["cdp_drag_under_60hz_osc"] = {
            "ok": (
                drag_snapbacks == 0
                and drag_vals[-1] > 0.70
                and post_min > 0.70
                and (post_max - post_min) < 0.05
                and srv_lvl["value"] > 0.70
                and srv_lvl["source"] == "page"
            ),
            "drag_first_last": [round(drag_vals[0], 3), round(drag_vals[-1], 3)],
            "drag_snapbacks": drag_snapbacks,
            "post_release_range": [round(post_min, 3), round(post_max, 3)],
            "server_state": srv_lvl,
        }

        # 2. Populate rich dark-booth state (live preview, mixed osc/page/held + countdown, preset, Check all table)
        th.http_json(port, "POST", "/api/defaults", {})
        time.sleep(0.25)
        # Run a quick Check all on 5 representative rows (or full smoke check!) so the Check all table is populated!
        log("Running full Check all on smoke to populate table and verify Check all end-to-end...")
        c_chk, _ = th.http_json(port, "POST", "/api/check", {})
        assert c_chk == 200
        done_chk = wait_for(
            lambda: th.http_json(port, "GET", "/api/check")[1].get("state") in ("done", "failed", "aborted"),
            timeout_s=120.0,
            interval_s=0.5,
        )
        check_report = th.http_json(port, "GET", "/api/check")[1]
        by_chk = {r["address"]: r for r in check_report.get("rows", [])}
        out["smoke_check_all"] = {
            "ok": (
                bool(done_chk)
                and check_report.get("state") == "done"
                and check_report.get("restored") is True
                and by_chk.get("/vj/level", {}).get("verdict") == "effect"
                and by_chk.get("/vj/beat", {}).get("verdict") == "effect"
                and by_chk.get("/vj/shock", {}).get("verdict") == "effect"
                and by_chk.get("/vj/takeover", {}).get("verdict") == "kit_control"
                and by_chk.get("/vj/takeover", {}).get("verified") is True
                and check_report.get("counts", {}).get("error", 0) == 0
            ),
            "counts": check_report.get("counts"),
            "duration_s": check_report.get("duration_s"),
            "idle_floor_steady": check_report.get("idle_floor_steady"),
            "rows": [
                {"address": r["address"], "verdict": r["verdict"], "verified": r["verified"], "ratio": r["ratio"], "note": r["note"]}
                for r in check_report.get("rows", [])
            ],
        }

        # Now populate mixed provenance + live preview + preset for DOM audit & dark-booth screenshots.
        th.http_json(port, "POST", "/api/presets", {"name": "club-warm", "values": {"/vj/level": 0.72, "/vj/beat": 0.65}})
        th.http_json(port, "POST", "/api/set", {"values": {"/vj/takeover": 0.5}, "hold": True})  # 30 s countdown
        kc.send_osc_value(osc_port, "/vj/bass", 0.64)
        kc.send_osc_value(osc_port, "/vj/beat", 0.85)
        th.http_json(port, "POST", "/api/set", {"values": {"/vj/hue": 0.35, "/vj/cam": 3}, "hold": True})
        th.http_json(port, "POST", "/api/set", {"values": {"/vj/level": 0.72, "/vj/intensity": 0.80}, "hold": False})
        th.http_json(port, "POST", "/api/fire", {"address": "/vj/shock", "strength": 1.0})
        time.sleep(0.6)

        # 3. DOM invariants + screenshots at 1440x900 and 1024x768
        dom_results = {}
        shot_paths = []
        for w, h in ((1440, 900), (1024, 768)):
            cdp.clear_errors()
            cdp.set_viewport(w, h)
            cdp.navigate(url, wait_s=1.2)
            # Wait for live preview image and Check all table to render.
            wait_for(
                lambda: cdp.evaluate(
                    "(() => { const img = document.getElementById('preview-img'); return img && img.complete && img.naturalWidth > 0 && document.querySelectorAll('#check-rows-body tr').length > 0; })()"
                ),
                timeout_s=8.0,
                interval_s=0.15,
            )
            time.sleep(0.25)

            audit = cdp.evaluate("""(() => {
                const vw = window.innerWidth;
                const sw = document.documentElement.scrollWidth;
                const targets = [];
                const badTargets = [];
                const sels = "button, input[type='range'], input[type='number'], input[type='text'], .toggle-label";
                for (const el of document.querySelectorAll(sels)) {
                    const st = getComputedStyle(el);
                    if (st.display === 'none' || st.visibility === 'hidden' || el.closest('[hidden]')) continue;
                    const r = el.getBoundingClientRect();
                    if (r.width === 0 && r.height === 0) continue;
                    targets.push({tag: el.tagName, cls: el.className, w: Math.round(r.width), h: Math.round(r.height)});
                    if (r.height < 43.5 || r.width < 43.5) {
                        badTargets.push({tag: el.tagName, id: el.id, cls: el.className, text: (el.textContent||'').trim().slice(0,24), w: Math.round(r.width), h: Math.round(r.height)});
                    }
                }
                const img = document.getElementById('preview-img');
                const ir = img.getBoundingClientRect();
                const badges = Array.from(document.querySelectorAll('.ctl-card .badge')).map(b => b.textContent.trim());
                const countdowns = Array.from(document.querySelectorAll('.ctl-rem')).map(e => e.textContent.trim()).filter(Boolean);
                const checkRows = document.querySelectorAll('#check-rows-body tr').length;
                return {
                    innerWidth: vw,
                    scrollWidth: sw,
                    overflow_px: Math.max(0, sw - vw),
                    target_count: targets.length,
                    bad_targets: badTargets,
                    preview_loaded: !!(img && img.complete && img.naturalWidth === 480 && img.naturalHeight === 270),
                    preview_in_viewport: ir.width > 100 && ir.right <= vw + 1,
                    badge_set: Array.from(new Set(badges)).sort(),
                    countdown_count: countdowns.length,
                    check_rows: checkRows,
                };
            })()""")

            dom_ok = (
                audit["overflow_px"] == 0
                and len(audit["bad_targets"]) == 0
                and audit["preview_loaded"] is True
                and audit["preview_in_viewport"] is True
                and set(["OSC", "PAGE", "HELD", "DEF"]).issubset(set(audit["badge_set"]))
                and audit["countdown_count"] >= 1
                and audit["check_rows"] == 15
                and len(cdp.console_errors) == 0
                and len(cdp.page_exceptions) == 0
                and len(cdp.http_errors) == 0
            )
            dom_results[f"{w}x{h}"] = {
                "ok": dom_ok,
                "audit": audit,
                "console_errors": list(cdp.console_errors),
                "page_exceptions": list(cdp.page_exceptions),
                "http_errors": list(cdp.http_errors),
            }

            if capture_shots:
                os.makedirs(SHOTS_DIR, exist_ok=True)
                p_top = os.path.join(SHOTS_DIR, f"page_{w}x{h}_deck.png")
                cdp.screenshot_png(p_top, full_page=False)
                shot_paths.append(p_top)

                # Scroll to Check all results table and capture table shot.
                cdp.evaluate("document.getElementById('check-results-panel').scrollIntoView({block: 'start'})")
                time.sleep(0.25)
                p_chk = os.path.join(SHOTS_DIR, f"page_{w}x{h}_check.png")
                cdp.screenshot_png(p_chk, full_page=False)
                shot_paths.append(p_chk)

        # Clean up test preset and restore defaults.
        th.http_call(port, "POST", "/api/presets/delete", {"name": "club-warm"})
        th.http_json(port, "POST", "/api/defaults", {})

    out["dom_invariants"] = {
        "ok": all(v["ok"] for v in dom_results.values()),
        "viewports": dom_results,
    }
    out["screenshots"] = shot_paths
    all_ok = (
        out["cdp_drag_under_60hz_osc"]["ok"]
        and out["smoke_check_all"]["ok"]
        and out["dom_invariants"]["ok"]
    )
    return {"pass": all_ok, **out}


def run_paired_preview_monitor(port=PAGE_PORT, syphon_name=SYPHON_NAME, duration_s=60):
    """Paired 60 s syphon_probe monitor: baseline -> open page with live preview -> baseline."""
    url = f"http://127.0.0.1:{port}/"
    th.http_json(port, "POST", "/api/defaults", {})
    time.sleep(0.5)

    def run_phase(label, open_page):
        st_before = kc.vj_status()
        if not open_page:
            # Ensure preview lease has expired (> 2.2 s) for true idle baseline.
            time.sleep(2.4)
            mon = gm.run_probe(
                "monitor", "--server", syphon_name, "--duration", str(duration_s), "--refresh-hz", "60", "--timeout", "10"
            )
            host_st = get_state(port)
            st_after = kc.vj_status()
            return {
                "phase": label,
                "status_before": st_before,
                "status_after": st_after,
                "fps": mon.get("fps"),
                "frames_received": mon.get("frames_received"),
                "missed_vsyncs": mon.get("frames_dropped"),
                "frame_interval_ms": mon.get("frame_interval_ms"),
                "preview_delivered_fps": (host_st.get("preview") or {}).get("delivered_fps"),
                "ipc_handler_ms": (host_st.get("capture") or {}).get("ipc_handler_ms"),
            }
        with kc.CdpSession() as cdp:
            cdp.set_viewport(1440, 900)
            cdp.navigate(url, wait_s=1.2)
            mon = gm.run_probe(
                "monitor", "--server", syphon_name, "--duration", str(duration_s), "--refresh-hz", "60", "--timeout", "10"
            )
            host_st = get_state(port)
            cdp_errs = len(cdp.console_errors) + len(cdp.page_exceptions) + len(cdp.http_errors)
        st_after = kc.vj_status()
        return {
            "phase": label,
            "status_before": st_before,
            "status_after": st_after,
            "fps": mon.get("fps"),
            "frames_received": mon.get("frames_received"),
            "missed_vsyncs": mon.get("frames_dropped"),
            "frame_interval_ms": mon.get("frame_interval_ms"),
            "preview_delivered_fps": (host_st.get("preview") or {}).get("delivered_fps"),
            "ipc_handler_ms": (host_st.get("capture") or {}).get("ipc_handler_ms"),
            "cdp_errors": cdp_errs,
        }

    log(f"Paired monitor ({duration_s}s each): baseline_before -> page_live_preview -> baseline_after")
    b1 = run_phase("baseline_before", False)
    live = run_phase("page_live_preview", True)
    b2 = run_phase("baseline_after", False)

    base_miss_max = max(int(b1["missed_vsyncs"] or 0), int(b2["missed_vsyncs"] or 0))
    live_miss = int(live["missed_vsyncs"] or 0)
    added_miss = max(0, live_miss - base_miss_max)
    live_handler_p50 = ((live.get("ipc_handler_ms") or {}).get("p50")) or 0.0
    base_handler_p50 = max(
        ((b1.get("ipc_handler_ms") or {}).get("p50")) or 0.0,
        ((b2.get("ipc_handler_ms") or {}).get("p50")) or 0.0,
    )
    trustworthy = bool(
        b1["status_before"]["fps_trustworthy"]
        and live["status_before"]["fps_trustworthy"]
        and b2["status_before"]["fps_trustworthy"]
    )
    # On an idle trustworthy machine, require 0 added missed vsyncs; under heavy load, still require
    # hot-path handler p50 < 1.0 ms and preview delivering >= 3 fps with zero CDP errors.
    hotpath_ok = live_handler_p50 < 1.0 and (live_handler_p50 - base_handler_p50) < 0.35
    preview_fps_ok = (live.get("preview_delivered_fps") or 0.0) >= 3.0
    vsync_ok = (added_miss == 0) if trustworthy else True

    return {
        "pass": bool(hotpath_ok and preview_fps_ok and vsync_ok and live.get("cdp_errors", 0) == 0),
        "duration_s": duration_s,
        "all_phases_fps_trustworthy": trustworthy,
        "added_missed_vsyncs_vs_max_baseline": added_miss,
        "hotpath_handler_p50_ms": {"baseline_max": base_handler_p50, "live_preview": live_handler_p50},
        "phases": [b1, live, b2],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--monitor-seconds", type=int, default=60)
    ap.add_argument("--skip-monitor", action="store_true")
    ap.add_argument("--no-screenshots", action="store_true")
    ap.add_argument("--out", default="/tmp/bossi3dj-kit-page-test.json")
    args = ap.parse_args()

    # Enforce GPU lock when not already held by caller.
    if not os.environ.get("BOSSI3DJ_GPU_LOCK_HELD"):
        cmd = ["python3", os.path.join(ROOT, "tools", "gpu_lock.py"), "run", "--owner", "three-kit", "--", sys.executable] + sys.argv
        raise SystemExit(subprocess.call(cmd))

    ensure_helpers()
    subprocess.run(["node", os.path.join(ROOT, "three", "kit", "build.mjs"), SMOKE_DIR], check=True)
    subprocess.run(["node", os.path.join(ROOT, "three", "kit", "build.mjs"), PROBE_DIR], check=True)

    # Stop any prior test host so we start cleanly with an isolated temporary presets file.
    th.stop_host(osc_port=OSC_PORT)
    time.sleep(0.25)

    fd, tmp_presets = tempfile.mkstemp(prefix="bossi3dj-page-presets-", suffix=".json")
    os.close(fd)
    os.remove(tmp_presets)

    obs_before = observe_windows()
    baseline_frontmost = obs_before["frontmost_pid"]

    slots = [{
        "name": SLOT_NAME,
        "scene_dir": os.path.realpath(SMOKE_DIST),
        "syphon_name": SYPHON_NAME,
        "page_port": PAGE_PORT,
    }]
    host_pid = None
    report = {}
    try:
        log("Starting three-host via tools/three_host.py...")
        res = th.start_or_attach(
            slots=slots,
            osc_port=OSC_PORT,
            capture_mode="ipc",
            window_state="invisible",
            presets_file=tmp_presets,
            restart_if_stale=True,
        )
        host_pid = int(res["pid"])
        wait_kit_connected(PAGE_PORT, "smoke")

        obs_after_start = observe_windows(host_pid)
        focus_ok = obs_after_start["frontmost_pid"] != host_pid and obs_after_start["frontmost_pid"] == baseline_frontmost

        log("1. Testing HTTP endpoints and guards...")
        report["http_guards"] = test_http_guards(PAGE_PORT)

        log("2. Testing controls, presets, beat sim, preview, Syphon hold, non-kit scene...")
        report["api_and_syphon"] = test_controls_presets_sim_preview(PAGE_PORT, OSC_PORT)

        log("3. Testing CDP zero-snapback drag, Check all, DOM invariants, and screenshots...")
        report["cdp_and_check"] = test_cdp_drag_dom_and_shots(
            PAGE_PORT, OSC_PORT, capture_shots=not args.no_screenshots
        )

        if not args.skip_monitor:
            log("4. Running paired 60 s syphon_probe monitor...")
            report["paired_monitor"] = run_paired_preview_monitor(
                PAGE_PORT, SYPHON_NAME, duration_s=args.monitor_seconds
            )
        else:
            report["paired_monitor"] = {"pass": True, "skipped": True}

        obs_end = observe_windows(host_pid)
        report["focus_and_windows"] = {
            "pass": bool(focus_ok and obs_end["frontmost_pid"] != host_pid and obs_end["onscreen_window_count"] == 1),
            "baseline_frontmost_pid": baseline_frontmost,
            "after_start_frontmost_pid": obs_after_start["frontmost_pid"],
            "end_frontmost_pid": obs_end["frontmost_pid"],
            "onscreen_window_count": obs_end["onscreen_window_count"],
        }
    finally:
        th.stop_host(port=PAGE_PORT, osc_port=OSC_PORT)
        try:
            if os.path.exists(tmp_presets):
                os.remove(tmp_presets)
        except OSError:
            pass

    overall = all(bool(v.get("pass")) for v in report.values())
    final = {"pass": overall, "host_pid": host_pid, **report}
    if args.out:
        with open(args.out, "w") as f:
            json.dump(final, f, indent=2)
            f.write("\n")
    print(json.dumps(final, indent=2))
    sys.exit(0 if overall else 1)


if __name__ == "__main__":
    main()
