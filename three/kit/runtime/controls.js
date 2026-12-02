// OSC intake for a scene: cleans values, counts trigger edges and decides per row whose value applies (Takeover).
// Pure: time is passed in, nothing touches the DOM or the host, so it runs under `node --test`.

const TAKEOVER_ADDRESS = "/vj/takeover";
const TAKEOVER_SECONDS = 60;
const TRIGGER_HIGH = 0.5;     // a trigger fires when it rises to 0.5 or more (osc/CONTROLS.md, Rules)

function clean(row, v) {
  if (typeof v === "boolean") v = v ? 1 : 0;
  if (typeof v !== "number" || !Number.isFinite(v)) return null;
  v = Math.min(row.max, Math.max(row.min, v));
  return row.kind === "int" ? Math.round(v) : v;
}

// rows: [{name, address, kind: "float" | "int" | "trigger", min, max, default}]
export function createControls(rows) {
  const byAddress = new Map(rows.map((r) => [r.address, r]));
  const byName = new Map(rows.map((r) => [r.name, r]));
  const c = {}, hits = {}, peak = {}, hitsTotal = {}, lastPeak = {}, source = {};
  const music = {};       // Magic's latest value per row while the page holds it
  const touched = {};     // name -> time of the last page touch (seconds)
  const held = {};        // name -> true while a page hold lasts
  const prev = {};        // last wire value per trigger, to find rising edges
  for (const r of rows) {
    c[r.name] = r.default;
    source[r.name] = "default";
    music[r.name] = null;
    if (r.kind === "trigger") {
      hits[r.name] = 0;
      peak[r.name] = 0;
      hitsTotal[r.name] = 0;
      lastPeak[r.name] = 0;
      prev[r.name] = r.default;
    }
  }
  const takeoverRow = byAddress.get(TAKEOVER_ADDRESS);

  function findRow(nameOrAddr) {
    if (typeof nameOrAddr !== "string") return null;
    return byName.get(nameOrAddr) || byAddress.get(nameOrAddr) || null;
  }

  function pauseSeconds() {
    return takeoverRow ? c[takeoverRow.name] * TAKEOVER_SECONDS : TAKEOVER_SECONDS / 3;
  }

  function trigger(r, v, src) {
    if (v >= TRIGGER_HIGH && prev[r.name] < TRIGGER_HIGH) {
      hits[r.name] += 1;
      hitsTotal[r.name] += 1;
      if (v > peak[r.name]) peak[r.name] = v;
      lastPeak[r.name] = peak[r.name];
      if (src) source[r.name] = src;
    }
    prev[r.name] = v;
    c[r.name] = v;
  }

  // Atomic [strength, 0] edge for a page trigger fire so rapid repeats never leave prev high.
  function fire(nameOrAddr, strength = 1, _now = 0) {
    const r = findRow(nameOrAddr);
    if (!r || r.kind !== "trigger") return false;
    const v = clean(r, strength);
    if (v === null) return false;
    if (v >= TRIGGER_HIGH) {
      prev[r.name] = 0;
      trigger(r, v, "page");
      trigger(r, 0, null);
    } else {
      trigger(r, v, null);
    }
    return true;
  }

  function releaseRow(name) {
    delete held[name];
    delete touched[name];
    if (music[name] !== null) {
      c[name] = music[name];
      source[name] = "osc";
      music[name] = null;
    }
  }

  // A touch from the control page: the row is the user's until the Takeover pause passes with no touch.
  function touch(nameOrAddr, value, now) {
    const r = findRow(nameOrAddr);
    const v = r && clean(r, value);
    if (v === null || v === undefined) return false;
    if (r.kind === "trigger") return fire(r.name, v, now);
    touched[r.name] = now;
    c[r.name] = v;
    source[r.name] = "page";
    return true;
  }

  function hold(nameOrAddr, on, now) {
    if (nameOrAddr === null || nameOrAddr === undefined) {
      for (const r of rows) {
        if (r.kind === "trigger") continue;
        if (on) {
          held[r.name] = true;
          touched[r.name] = now;
          source[r.name] = "page";
        } else {
          releaseRow(r.name);
        }
      }
      return true;
    }
    const r = findRow(nameOrAddr);
    if (!r || r.kind === "trigger") return false;
    if (on) {
      held[r.name] = true;
      touched[r.name] = now;
      source[r.name] = "page";
    } else {
      releaseRow(r.name);
    }
    return true;
  }

  function resetDefaults() {
    for (const r of rows) {
      delete held[r.name];
      delete touched[r.name];
      music[r.name] = null;
      c[r.name] = r.default;
      source[r.name] = "default";
      if (r.kind === "trigger") {
        prev[r.name] = r.default;
      }
    }
  }

  function resetTriggerCounters() {
    for (const r of rows) {
      if (r.kind === "trigger") {
        hits[r.name] = 0;
        peak[r.name] = 0;
        hitsTotal[r.name] = 0;
        lastPeak[r.name] = 0;
      }
    }
  }

  // Apply this frame's arrival-ordered OSC messages and page actions; call once per frame before scene.update.
  function apply(messages, now) {
    for (const r of rows) if (r.kind === "trigger") { hits[r.name] = 0; peak[r.name] = 0; }
    for (let i = 0; i < messages.length; i++) {
      const m = messages[i];
      if (!m) continue;
      if (m.op) {
        if (m.op === "set") {
          const r = findRow(m.addr);
          if (!r) continue;
          if (r.kind === "trigger") {
            fire(r.name, m.value, now);
          } else {
            if (m.hold === true) held[r.name] = true;
            else if (m.hold === false) delete held[r.name];
            touch(r.name, m.value, now);
          }
        } else if (m.op === "hold") {
          hold(m.addr ?? null, !!m.on, now);
        } else if (m.op === "fire") {
          fire(m.addr, m.strength ?? 1, now);
        } else if (m.op === "defaults") {
          resetDefaults();
        }
        continue;
      }
      const r = byAddress.get(m.addr);
      if (!r || !m.args || m.args.length === 0) continue;
      const v = clean(r, m.args[0]);
      if (v === null) continue;
      if (r.kind === "trigger") { trigger(r, v, "osc"); continue; }
      if (held[r.name] || (r.name in touched && now - touched[r.name] < pauseSeconds())) {
        music[r.name] = v;
      } else {
        delete touched[r.name];
        music[r.name] = null;
        c[r.name] = v;
        source[r.name] = "osc";
      }
    }
    const pause = pauseSeconds();
    for (const name in touched) {
      if (held[name] || now - touched[name] < pause) continue;
      delete touched[name];
      if (music[name] !== null) { c[name] = music[name]; source[name] = "osc"; music[name] = null; }
    }
  }

  // Seconds until the music steers a row again; Infinity while held.
  function remaining(nameOrAddr, now) {
    const r = findRow(nameOrAddr);
    if (!r || r.kind === "trigger") return 0;
    if (held[r.name]) return Infinity;
    if (!(r.name in touched)) return 0;
    return Math.max(0, pauseSeconds() - (now - touched[r.name]));
  }

  // Plain JSON-safe snapshot keyed by OSC address for ~10 Hz host reporting (not called on hot path).
  function snapshot(now) {
    const out = {};
    for (const r of rows) {
      const isHeld = !!held[r.name];
      const rem = r.kind === "trigger" ? 0 : isHeld ? null : Math.round(remaining(r.name, now) * 100) / 100;
      const entry = {
        value: c[r.name],
        source: source[r.name],
        held: isHeld,
        remaining_s: rem,
      };
      if (r.kind === "trigger") {
        entry.hits_total = hitsTotal[r.name];
        entry.last_peak = lastPeak[r.name];
      }
      out[r.address] = entry;
    }
    return out;
  }

  return {
    c,
    hits,
    peak,
    hitsTotal,
    lastPeak,
    source,
    held,
    apply,
    touch,
    fire,
    hold,
    resetDefaults,
    resetTriggerCounters,
    remaining,
    snapshot,
  };
}
