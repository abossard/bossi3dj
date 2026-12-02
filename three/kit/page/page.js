(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  // Per-row drag & zero-fight arbitration state:
  // - active: pointer is currently dragging this fader
  // - seq: monotonic client write sequence for this address
  // - inFlight: number of unresolved POST /api/set requests for this address
  // - settleUntil: monotonic ms until which stale /api/state updates must not overwrite local value
  // - lastLocalValue: latest user-chosen value during drag/settle
  const rowGuard = new Map();
  const rowWidgets = new Map();
  const pendingSetValues = new Map();
  const pendingSetHold = new Map();
  let coalesceTimer = null;

  let currentLayoutKey = "";
  let currentSceneName = "";
  let lastState = null;
  let lastPollMs = 0;
  let statePollTimer = null;
  let previewRunning = false;
  let previewObjectUrl = null;
  let checkPollTimer = null;
  let countdownTimer = null;

  const COALESCE_MS = 25;
  const SETTLE_WINDOW_MS = 500;
  const STATE_POLL_MS = 200;
  const PREVIEW_TARGET_MS = 100;
  const ARM_TIMEOUT_MS = 3500;

  function guardFor(addr) {
    let g = rowGuard.get(addr);
    if (!g) {
      g = { active: false, seq: 0, inFlight: 0, settleUntil: 0, lastLocalValue: null };
      rowGuard.set(addr, g);
    }
    return g;
  }

  function snapshotSeqs() {
    const snap = new Map();
    for (const [addr, g] of rowGuard.entries()) snap.set(addr, g.seq);
    return snap;
  }

  async function apiPost(path, body) {
    const res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {}),
    });
    const text = await res.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch {}
    if (!res.ok) {
      throw new Error((data && data.error) || `HTTP ${res.status}`);
    }
    return data;
  }

  function formatVal(v, kind) {
    if (v === null || v === undefined || !Number.isFinite(Number(v))) return "--";
    const n = Number(v);
    if (kind === "int") return String(Math.round(n));
    return n.toFixed(2);
  }

  function flushCoalescedSets() {
    coalesceTimer = null;
    if (pendingSetValues.size === 0) return;

    // Partition by hold flag (undefined, true, false) so we send minimal atomic requests.
    const groups = new Map();
    for (const [addr, val] of pendingSetValues.entries()) {
      const h = pendingSetHold.get(addr);
      const key = h === true ? "true" : h === false ? "false" : "none";
      if (!groups.has(key)) groups.set(key, { hold: h, values: {} });
      groups.get(key).values[addr] = val;
    }
    pendingSetValues.clear();
    pendingSetHold.clear();

    for (const grp of groups.values()) {
      const addrs = Object.keys(grp.values);
      for (const a of addrs) {
        const g = guardFor(a);
        g.inFlight += 1;
      }
      const payload = { values: grp.values };
      if (grp.hold !== undefined) payload.hold = grp.hold;
      apiPost("/api/set", payload)
        .catch(() => {})
        .finally(() => {
          const until = performance.now() + SETTLE_WINDOW_MS;
          for (const a of addrs) {
            const g = guardFor(a);
            g.inFlight = Math.max(0, g.inFlight - 1);
            if (!g.active) g.settleUntil = Math.max(g.settleUntil, until);
          }
        });
    }
  }

  function queueSet(addr, value, holdOpt, immediate) {
    const g = guardFor(addr);
    g.seq += 1;
    g.lastLocalValue = value;
    pendingSetValues.set(addr, value);
    if (holdOpt !== undefined) pendingSetHold.set(addr, holdOpt);
    else if (!pendingSetHold.has(addr)) pendingSetHold.set(addr, undefined);

    if (immediate) {
      if (coalesceTimer) {
        clearTimeout(coalesceTimer);
        coalesceTimer = null;
      }
      flushCoalescedSets();
      return;
    }
    if (!coalesceTimer) {
      coalesceTimer = setTimeout(flushCoalescedSets, COALESCE_MS);
    }
  }

  function setArmable(button, onConfirm, baseLabel, confirmLabel) {
    let disarmTimer = null;
    function disarm() {
      if (disarmTimer) { clearTimeout(disarmTimer); disarmTimer = null; }
      button.dataset.armed = "false";
      const span = button.querySelector("span");
      if (span) span.textContent = baseLabel;
      else button.textContent = baseLabel;
    }
    button.addEventListener("click", async () => {
      if (button.dataset.armed !== "true") {
        button.dataset.armed = "true";
        const span = button.querySelector("span");
        if (span) span.textContent = confirmLabel;
        else button.textContent = confirmLabel;
        disarmTimer = setTimeout(disarm, ARM_TIMEOUT_MS);
        return;
      }
      disarm();
      await onConfirm();
    });
    document.addEventListener("pointerdown", (e) => {
      if (button.dataset.armed === "true" && !button.contains(e.target)) disarm();
    });
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function buildControlCard(row) {
    const card = el("div", "ctl-card");
    card.dataset.addr = row.address;

    const top = el("div", "ctl-top");
    const title = el("div", "ctl-title");
    title.append(
      el("span", "ctl-label", row.label || row.name),
      el("span", "ctl-addr", row.address)
    );

    const readout = el("div", "ctl-readout");
    const valEl = el("output", "ctl-val", formatVal(row.default, row.kind));
    const stateRow = el("div", "ctl-state-row");
    const badgeEl = el("span", "badge src-default", "DEF");
    const remEl = el("span", "ctl-rem", "");
    stateRow.append(remEl, badgeEl);
    readout.append(valEl, stateRow);

    top.append(title, readout);

    let holdBtn = null;
    if (row.kind !== "trigger") {
      holdBtn = el("button", "btn-hold", "H");
      holdBtn.type = "button";
      holdBtn.title = `Hold ${row.address} (block incoming OSC)`;
      holdBtn.setAttribute("aria-pressed", "false");
      holdBtn.addEventListener("click", () => {
        const nextOn = !holdBtn.classList.contains("on");
        const g = guardFor(row.address);
        g.seq += 1;
        g.settleUntil = performance.now() + SETTLE_WINDOW_MS;
        holdBtn.classList.toggle("on", nextOn);
        holdBtn.setAttribute("aria-pressed", String(nextOn));
        card.classList.toggle("is-held", nextOn);
        apiPost("/api/hold", { addresses: [row.address], on: nextOn }).catch(() => {});
      });
      top.append(holdBtn);
    }

    card.append(top);
    const descText = row.effect || row.plain || "";
    if (descText) {
      card.append(el("p", "ctl-desc", descText));
    }

    const widget = {
      row,
      card,
      valEl,
      badgeEl,
      remEl,
      holdBtn,
      range: null,
      stopButtons: [],
      fireBtn: null,
      fireStats: null,
      lastServerRem: 0,
      lastServerRemAt: 0,
      lastServerHeld: false,
    };

    if (row.kind === "trigger") {
      const fireBtn = el("button", "btn-fire");
      fireBtn.type = "button";
      const left = el("span", null, `Fire ${row.label || row.name}`);
      const stats = el("span", "fire-stats", "hits 0");
      fireBtn.append(left, stats);
      const triggerFire = () => {
        fireBtn.classList.add("flashing");
        setTimeout(() => fireBtn.classList.remove("flashing"), 140);
        const strength = row.max >= 1.0 ? 1.0 : row.max;
        apiPost("/api/fire", { address: row.address, strength }).catch(() => {});
      };
      fireBtn.addEventListener("pointerdown", (e) => {
        if (e.button !== 0 && e.pointerType === "mouse") return;
        e.preventDefault();
        triggerFire();
      });
      fireBtn.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          triggerFire();
        }
      });
      card.append(fireBtn);
      widget.fireBtn = fireBtn;
      widget.fireStats = stats;
    } else if (row.kind === "int") {
      const hasStops = Array.isArray(row.stops) && row.stops.length > 0;
      const grid = el("div", hasStops ? "stop-grid named-stops" : "stop-grid");
      const items = hasStops
        ? row.stops.map((s) => ({ wire: Math.round(s.wire), label: s.name }))
        : Array.from(
            { length: Math.min(24, Math.max(1, Math.round(row.max - row.min) + 1)) },
            (_, idx) => ({ wire: Math.round(row.min) + idx, label: String(Math.round(row.min) + idx) })
          );
      for (const item of items) {
        const b = el("button", "btn-stop", item.label);
        b.type = "button";
        b.dataset.wire = String(item.wire);
        b.addEventListener("click", () => {
          valEl.textContent = formatVal(item.wire, "int");
          for (const [w, btn] of widget.stopButtons) btn.classList.toggle("on", w === item.wire);
          queueSet(row.address, item.wire, undefined, true);
        });
        widget.stopButtons.push([item.wire, b]);
        grid.append(b);
      }
      card.append(grid);
    } else {
      const range = document.createElement("input");
      range.type = "range";
      range.className = "fader";
      range.min = String(row.min);
      range.max = String(row.max);
      range.step = String((row.max - row.min) / 200 || 0.005);
      range.value = String(row.default);
      range.setAttribute("aria-label", `${row.label || row.name} (${row.address})`);

      // Ignore accidental scroll-wheel nudges over range inputs.
      range.addEventListener("wheel", () => {
        if (document.activeElement === range) range.blur();
      }, { passive: true });

      const beginDrag = (e) => {
        const g = guardFor(row.address);
        g.active = true;
        g.seq += 1;
        g.settleUntil = Infinity;
        card.classList.add("is-dragging");
        if (e && e.pointerId !== undefined && typeof range.setPointerCapture === "function") {
          try { range.setPointerCapture(e.pointerId); } catch {}
        }
      };

      const endDrag = () => {
        const g = guardFor(row.address);
        if (!g.active) return;
        g.active = false;
        const finalVal = Number(range.value);
        valEl.textContent = formatVal(finalVal, "float");
        g.settleUntil = performance.now() + SETTLE_WINDOW_MS;
        card.classList.remove("is-dragging");
        queueSet(row.address, finalVal, undefined, true);
      };

      range.addEventListener("pointerdown", beginDrag);
      range.addEventListener("mousedown", () => {
        const g = guardFor(row.address);
        if (!g.active) beginDrag(null);
      });
      range.addEventListener("input", () => {
        const v = Number(range.value);
        valEl.textContent = formatVal(v, "float");
        queueSet(row.address, v, undefined, false);
      });
      range.addEventListener("pointerup", endDrag);
      range.addEventListener("pointercancel", endDrag);
      range.addEventListener("lostpointercapture", endDrag);
      window.addEventListener("pointerup", endDrag);
      range.addEventListener("change", () => {
        const v = Number(range.value);
        valEl.textContent = formatVal(v, "float");
        const g = guardFor(row.address);
        g.active = false;
        g.settleUntil = performance.now() + SETTLE_WINDOW_MS;
        card.classList.remove("is-dragging");
        queueSet(row.address, v, undefined, true);
      });

      card.append(range);
      widget.range = range;

      if (Array.isArray(row.stops) && row.stops.length > 0) {
        const grid = el("div", "stop-grid named-stops");
        for (const st of row.stops) {
          const b = el("button", "btn-stop", st.name);
          b.type = "button";
          b.addEventListener("click", () => {
            range.value = String(st.wire);
            valEl.textContent = formatVal(st.wire, "float");
            const g = guardFor(row.address);
            g.settleUntil = performance.now() + SETTLE_WINDOW_MS;
            queueSet(row.address, st.wire, undefined, true);
          });
          grid.append(b);
        }
        card.append(grid);
      }
    }

    rowWidgets.set(row.address, widget);
    return card;
  }

  function rebuildGroups(kit) {
    const host = $("control-groups");
    host.innerHTML = "";
    rowWidgets.clear();
    const byAddr = new Map((kit.controls || []).map((c) => [c.address, c]));
    for (const sec of kit.sections || []) {
      if (!sec.addresses || sec.addresses.length === 0) continue;
      const details = el("details", "group-card");
      details.open = true;
      const summary = el("summary", null, `${sec.title} (${sec.addresses.length})`);
      const grid = el("div", "group-grid");
      for (const addr of sec.addresses) {
        const row = byAddr.get(addr);
        if (row) grid.append(buildControlCard(row));
      }
      details.append(summary, grid);
      host.append(details);
    }
  }

  function applySourceBadge(widget, src, held) {
    const b = widget.badgeEl;
    if (held) {
      b.textContent = "HELD";
      b.className = "badge src-held";
    } else if (src === "osc") {
      b.textContent = "OSC";
      b.className = "badge src-osc";
    } else if (src === "page") {
      b.textContent = "PAGE";
      b.className = "badge src-page";
    } else {
      b.textContent = "DEF";
      b.className = "badge src-default";
    }
  }

  function renderState(s, pollStartSeqs) {
    lastState = s;
    const now = performance.now();
    lastPollMs = now;

    $("offline-banner").hidden = true;
    $("conn-dot").className = "status-dot ok";

    const kit = s.kit || { connected: false, controls: [], sections: [], values: {} };
    const sceneLabel = kit.scene_name || s.slot || "three";
    $("page-title").textContent = `Three Control · ${s.slot || "slot"}`;
    $("scene-badge").textContent = kit.connected ? sceneLabel : "non-kit";
    $("stat-fps").textContent = s.fps != null ? Number(s.fps).toFixed(1) : "--";
    $("stat-syphon").textContent = s.syphon_name || "--";
    $("stat-frames").textContent = String(s.frames || 0);
    $("stat-osc").textContent = String((s.osc && s.osc.messages) || 0);
    $("stat-gen").textContent = String(s.generation || "--");

    const rep = kit.replay;
    if (rep && rep.active) {
      $("replay-pill").hidden = false;
      const tStr = Number(rep.song_t || 0).toFixed(1);
      const endStr = Number(rep.end_t || 0).toFixed(1);
      $("stat-replay").textContent = rep.done ? `DONE ${endStr}s` : `${tStr}/${endStr}s`;
    } else {
      $("replay-pill").hidden = true;
    }

    $("non-kit-notice").hidden = !!kit.connected;
    const layoutKey = kit.connected
      ? `${kit.scene_name}|` + (kit.controls || []).map((c) => `${c.address}:${c.kind}`).join(",")
      : "non-kit";
    if (layoutKey !== currentLayoutKey) {
      currentLayoutKey = layoutKey;
      if (kit.connected) {
        rebuildGroups(kit);
      } else {
        $("control-groups").innerHTML = "";
        rowWidgets.clear();
      }
      if (kit.scene_name && kit.scene_name !== currentSceneName) {
        currentSceneName = kit.scene_name;
        refreshPresets();
      }
    }

    const values = kit.values || {};
    for (const [addr, w] of rowWidgets.entries()) {
      const rv = values[addr];
      if (!rv) continue;
      const g = guardFor(addr);
      const startedSeq = pollStartSeqs.get(addr) || 0;
      const stale = g.active || g.inFlight > 0 || g.seq !== startedSeq || now < g.settleUntil;

      if (!stale) {
        if (w.range) {
          w.range.value = String(rv.value);
          w.valEl.textContent = formatVal(rv.value, w.row.kind);
        } else if (w.stopButtons.length > 0) {
          const rounded = Math.round(rv.value);
          w.valEl.textContent = formatVal(rounded, "int");
          for (const [wire, btn] of w.stopButtons) {
            btn.classList.toggle("on", wire === rounded);
          }
        } else if (w.fireStats) {
          const hits = rv.hits_total ?? 0;
          const pk = rv.last_peak ?? 0;
          w.valEl.textContent = `×${hits}`;
          w.fireStats.textContent = pk > 0 ? `hits ${hits} · pk ${Number(pk).toFixed(2)}` : `hits ${hits}`;
        }

        if (w.holdBtn) {
          const isHeld = !!rv.held;
          w.holdBtn.classList.toggle("on", isHeld);
          w.holdBtn.setAttribute("aria-pressed", String(isHeld));
          w.card.classList.toggle("is-held", isHeld);
        }
        applySourceBadge(w, rv.source, !!rv.held);
      }

      w.lastServerHeld = !!rv.held;
      w.lastServerRem = typeof rv.remaining_s === "number" ? rv.remaining_s : 0;
      w.lastServerRemAt = now;
      updateCountdownLabel(w, now);
    }

    // Beat simulator state
    const sim = s.sim || { on: false, bpm: 124, shock_every: 8 };
    const simBtn = $("btn-sim-toggle");
    simBtn.textContent = sim.on ? "Stop sim" : "Start sim";
    simBtn.classList.toggle("on", !!sim.on);
    const simBadge = $("sim-badge");
    simBadge.textContent = sim.on ? `${Math.round(sim.bpm)} BPM` : "OFF";
    simBadge.className = sim.on ? "badge src-osc" : "badge src-default";
    if (document.activeElement !== $("sim-bpm")) $("sim-bpm").value = String(Math.round(sim.bpm));
    if (document.activeElement !== $("sim-shock-every")) $("sim-shock-every").value = String(sim.shock_every);

    // Preview availability
    const pv = s.preview || { available: false, reason: "unavailable", delivered_fps: 0 };
    if (!pv.available) {
      $("preview-placeholder").hidden = false;
      $("preview-placeholder").textContent = pv.reason === "sck_mode"
        ? "Preview unavailable in SCK capture mode"
        : `Preview unavailable (${pv.reason || "inactive"})`;
      $("preview-status").textContent = pv.reason || "unavailable";
      $("preview-fps").textContent = "-- fps";
    } else {
      $("preview-status").textContent = `${pv.width}x${pv.height} · #${pv.frame_seq || 0}`;
      $("preview-fps").textContent = `${Number(pv.delivered_fps || 0).toFixed(1)} fps`;
    }

    // Check summary badge
    const chk = s.check || { state: "idle" };
    updateCheckBadge(chk);
  }

  function updateCountdownLabel(w, now) {
    if (w.row.kind === "trigger") {
      w.remEl.textContent = "";
      return;
    }
    if (w.lastServerHeld) {
      w.remEl.textContent = "";
      return;
    }
    if (w.lastServerRem > 0.05) {
      const elapsed = Math.max(0, (now - w.lastServerRemAt) / 1000);
      const rem = Math.max(0, w.lastServerRem - elapsed);
      w.remEl.textContent = rem > 0.05 ? `${rem.toFixed(1)}s` : "";
    } else {
      w.remEl.textContent = "";
    }
  }

  function updateCheckBadge(chk) {
    const badge = $("check-state-badge");
    const st = chk.state || "idle";
    badge.textContent = st.toUpperCase();
    badge.className = st === "done"
      ? "badge src-ok"
      : st === "running"
      ? "badge src-page"
      : st === "failed" || st === "aborted"
      ? "badge src-bad"
      : "badge src-default";

    $("btn-check-start").disabled = st === "running";
    $("btn-check-abort").hidden = st !== "running";

    if (st === "running") {
      startCheckPolling();
    }
  }

  async function pollStateOnce() {
    const seqs = snapshotSeqs();
    try {
      const res = await fetch("/api/state", { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      renderState(data, seqs);
    } catch {
      $("offline-banner").hidden = false;
      $("conn-dot").className = "status-dot bad";
    }
  }

  function startStatePolling() {
    async function loop() {
      await pollStateOnce();
      statePollTimer = setTimeout(loop, STATE_POLL_MS);
    }
    loop();
  }

  // Serial preview fetcher: never piles up concurrent requests.
  async function previewLoop() {
    if (previewRunning) return;
    previewRunning = true;
    while ($("preview-toggle").checked) {
      const t0 = performance.now();
      if (lastState && lastState.preview && lastState.preview.available === false) {
        await new Promise((r) => setTimeout(r, 500));
        continue;
      }
      try {
        const res = await fetch("/api/frame.bmp", { cache: "no-store" });
        if (res.status === 200) {
          const blob = await res.blob();
          const nextUrl = URL.createObjectURL(blob);
          const img = $("preview-img");
          img.src = nextUrl;
          if (previewObjectUrl) URL.revokeObjectURL(previewObjectUrl);
          previewObjectUrl = nextUrl;
          $("preview-placeholder").hidden = true;
        } else if (res.status === 503) {
          $("preview-placeholder").hidden = false;
          $("preview-placeholder").textContent = "Preview unavailable in SCK capture mode";
          await new Promise((r) => setTimeout(r, 600));
          continue;
        }
      } catch {
        await new Promise((r) => setTimeout(r, 400));
      }
      const elapsed = performance.now() - t0;
      await new Promise((r) => setTimeout(r, Math.max(10, PREVIEW_TARGET_MS - elapsed)));
    }
    previewRunning = false;
  }

  async function refreshPresets() {
    try {
      const res = await fetch("/api/presets", { cache: "no-store" });
      if (!res.ok) return;
      const data = await res.json();
      $("preset-scene-tag").textContent = data.scene || "--";
      const list = $("preset-list");
      const defaultsBtn = $("btn-preset-defaults");
      list.innerHTML = "";
      list.append(defaultsBtn);

      const presets = data.presets || {};
      for (const name of Object.keys(presets).sort()) {
        const pair = el("div", "preset-pair");
        const recall = el("button", "btn btn-recall", name);
        recall.type = "button";
        recall.addEventListener("click", async () => {
          try {
            await apiPost("/api/presets/recall", { name });
            $("preset-msg").textContent = `Recalled "${name}".`;
          } catch (err) {
            $("preset-msg").textContent = `Recall failed: ${err.message}`;
          }
        });
        const del = el("button", "btn btn-del", "×");
        del.type = "button";
        del.title = `Delete preset "${name}"`;
        del.setAttribute("aria-label", `Delete preset ${name}`);
        del.addEventListener("click", async () => {
          try {
            await apiPost("/api/presets/delete", { name });
            $("preset-msg").textContent = `Deleted "${name}".`;
            await refreshPresets();
          } catch (err) {
            $("preset-msg").textContent = `Delete failed: ${err.message}`;
          }
        });
        pair.append(recall, del);
        list.append(pair);
      }
    } catch {}
  }

  function renderCheckReport(rep) {
    if (!rep) return;
    updateCheckBadge(rep);
    const st = rep.state || "idle";
    const prog = rep.progress || { done: 0, total: 0, current: null };
    const counts = rep.counts || { effect: 0, no_effect: 0, kit_control: 0, error: 0 };

    const showProg = st === "running" || (prog.total > 0 && st !== "idle");
    $("check-progress-wrap").hidden = !showProg;
    if (showProg) {
      const pct = prog.total > 0 ? Math.min(100, Math.round((prog.done / prog.total) * 100)) : 0;
      $("check-progress-bar").style.width = `${pct}%`;
      $("check-progress-text").textContent = prog.current
        ? `${prog.done}/${prog.total} · ${prog.current}`
        : `${prog.done}/${prog.total} · ${st}${rep.duration_s != null ? ` (${rep.duration_s}s)` : ""}`;
    }

    const rows = rep.rows || [];
    const countsWrap = $("check-counts");
    if (rows.length > 0 || st !== "idle") {
      countsWrap.hidden = false;
      countsWrap.innerHTML = "";
      countsWrap.append(
        el("span", "badge src-ok", `EFF ${counts.effect}`),
        el("span", "badge src-default", `NONE ${counts.no_effect}`),
        el("span", "badge src-osc", `KIT ${counts.kit_control}`),
        el("span", counts.error > 0 ? "badge src-bad" : "badge src-default", `ERR ${counts.error}`)
      );
    } else {
      countsWrap.hidden = true;
    }

    const panel = $("check-results-panel");
    if (rows.length === 0) {
      panel.hidden = true;
      return;
    }
    panel.hidden = false;
    $("check-summary-line").textContent =
      `${counts.effect} effect · ${counts.no_effect} no effect · ${counts.kit_control} kit · ${counts.error} error`;
    if (rep.idle_floor_steady) {
      const f = rep.idle_floor_steady;
      $("check-floor-line").textContent =
        `Idle floor (${rep.idle_replicates || 3}x): MAD ${f.mad} · Tile ${f.max_tile_delta} · Frac ${(f.changed_frac * 100).toFixed(2)}% · Bias ${f.max_signed_bias}`;
    }
    const tbody = $("check-rows-body");
    tbody.innerHTML = "";
    for (const r of rows) {
      const tr = document.createElement("tr");
      const tdAddr = el("td", "mono", r.address);
      const tdVerdict = document.createElement("td");
      const vCls = r.verdict === "effect"
        ? "badge src-ok"
        : r.verdict === "kit_control"
        ? "badge src-osc"
        : r.verdict === "error"
        ? "badge src-bad"
        : "badge src-default";
      tdVerdict.append(el("span", vCls, r.verdict.replace("_", " ")));
      const tdRatio = el("td", "num", r.verdict === "kit_control" ? "--" : `${Number(r.ratio || 0).toFixed(1)}x`);
      const tdNote = el("td", "dim", r.note || "");
      tr.append(tdAddr, tdVerdict, tdRatio, tdNote);
      tbody.append(tr);
    }
  }

  async function pollCheckOnce() {
    try {
      const res = await fetch("/api/check", { cache: "no-store" });
      if (!res.ok) return null;
      const rep = await res.json();
      renderCheckReport(rep);
      return rep;
    } catch {
      return null;
    }
  }

  function startCheckPolling() {
    if (checkPollTimer) return;
    async function tick() {
      const rep = await pollCheckOnce();
      if (rep && rep.state === "running") {
        checkPollTimer = setTimeout(tick, 350);
      } else {
        checkPollTimer = null;
      }
    }
    tick();
  }

  function wireControls() {
    $("btn-hold-all").addEventListener("click", () => {
      apiPost("/api/hold", { on: true }).catch(() => {});
    });
    $("btn-release-all").addEventListener("click", () => {
      apiPost("/api/hold", { on: false }).catch(() => {});
    });

    setArmable(
      $("btn-reset-defaults"),
      async () => {
        await apiPost("/api/defaults", {}).catch(() => {});
      },
      "Reset defaults",
      "Confirm reset?"
    );

    setArmable(
      $("btn-preset-defaults"),
      async () => {
        try {
          await apiPost("/api/presets/recall", { name: "defaults" });
          $("preset-msg").textContent = "Recalled built-in defaults.";
        } catch (err) {
          $("preset-msg").textContent = `Reset failed: ${err.message}`;
        }
      },
      "defaults",
      "Confirm?"
    );

    $("btn-sim-toggle").addEventListener("click", () => {
      const on = !(lastState && lastState.sim && lastState.sim.on);
      const bpm = Number($("sim-bpm").value) || 124;
      const shock_every = Math.max(0, Math.round(Number($("sim-shock-every").value) || 0));
      apiPost("/api/sim", { on, bpm, shock_every }).catch(() => {});
    });

    const syncSimParams = () => {
      if (!(lastState && lastState.sim && lastState.sim.on)) return;
      const bpm = Number($("sim-bpm").value) || 124;
      const shock_every = Math.max(0, Math.round(Number($("sim-shock-every").value) || 0));
      apiPost("/api/sim", { on: true, bpm, shock_every }).catch(() => {});
    };
    $("sim-bpm").addEventListener("change", syncSimParams);
    $("sim-shock-every").addEventListener("change", syncSimParams);

    $("btn-preset-save").addEventListener("click", async () => {
      const name = $("preset-name").value.trim();
      if (!name) {
        $("preset-msg").textContent = "Enter a preset name first.";
        return;
      }
      try {
        await apiPost("/api/presets", { name });
        $("preset-name").value = "";
        $("preset-msg").textContent = `Saved "${name}".`;
        await refreshPresets();
      } catch (err) {
        $("preset-msg").textContent = `Save failed: ${err.message}`;
      }
    });

    $("btn-check-start").addEventListener("click", async () => {
      try {
        await apiPost("/api/check", {});
        startCheckPolling();
      } catch (err) {
        $("preset-msg").textContent = `Check all: ${err.message}`;
      }
    });

    $("btn-check-abort").addEventListener("click", () => {
      apiPost("/api/check/abort", {}).catch(() => {});
    });

    $("preview-toggle").addEventListener("change", () => {
      if ($("preview-toggle").checked) {
        previewLoop();
      } else {
        $("preview-placeholder").hidden = false;
        $("preview-placeholder").textContent = "Preview paused";
      }
    });

    countdownTimer = setInterval(() => {
      const now = performance.now();
      for (const w of rowWidgets.values()) updateCountdownLabel(w, now);
    }, 100);
  }

  wireControls();
  startStatePolling();
  pollCheckOnce();
  refreshPresets();
  if ($("preview-toggle").checked) previewLoop();
})();
