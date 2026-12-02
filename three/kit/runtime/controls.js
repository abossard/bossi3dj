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
  const c = {}, hits = {}, peak = {}, source = {};
  const music = {};       // Magic's latest value per row while the page holds it
  const touched = {};     // name -> time of the last page touch (seconds)
  const held = {};        // name -> true while a page hold lasts
  const prev = {};        // last wire value per trigger, to find rising edges
  for (const r of rows) {
    c[r.name] = r.default;
    source[r.name] = "default";
    music[r.name] = null;
    if (r.kind === "trigger") { hits[r.name] = 0; peak[r.name] = 0; prev[r.name] = r.default; }
  }
  const takeoverRow = byAddress.get(TAKEOVER_ADDRESS);

  function pauseSeconds() {
    return takeoverRow ? c[takeoverRow.name] * TAKEOVER_SECONDS : TAKEOVER_SECONDS / 3;
  }

  function trigger(r, v) {
    if (v >= TRIGGER_HIGH && prev[r.name] < TRIGGER_HIGH) {
      hits[r.name] += 1;
      if (v > peak[r.name]) peak[r.name] = v;
    }
    prev[r.name] = v;
    c[r.name] = v;
  }

  // Apply this frame's ordered OSC messages; call once per frame before the scene's update.
  function apply(messages, now) {
    for (const r of rows) if (r.kind === "trigger") { hits[r.name] = 0; peak[r.name] = 0; }
    for (let i = 0; i < messages.length; i++) {
      const m = messages[i];
      const r = m && byAddress.get(m.addr);
      if (!r || !m.args || m.args.length === 0) continue;
      const v = clean(r, m.args[0]);
      if (v === null) continue;
      if (r.kind === "trigger") { trigger(r, v); continue; }
      if (held[r.name] || (r.name in touched && now - touched[r.name] < pauseSeconds())) {
        music[r.name] = v;
      } else {
        delete touched[r.name];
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

  // A touch from the control page: the row is the user's until the Takeover pause passes with no touch.
  function touch(name, value, now) {
    const r = rows.find((x) => x.name === name);
    const v = r && clean(r, value);
    if (v === null || v === undefined) return false;
    if (r.kind === "trigger") { trigger(r, v); return true; }
    touched[name] = now;
    c[name] = v;
    source[name] = "page";
    return true;
  }

  function hold(name, on, now) {
    if (!(name in c)) return false;
    if (on) { held[name] = true; touched[name] = now; source[name] = "page"; }
    else { delete held[name]; touched[name] = now - pauseSeconds(); }
    return true;
  }

  // Seconds until the music steers a row again; Infinity while held.
  function remaining(name, now) {
    if (held[name]) return Infinity;
    if (!(name in touched)) return 0;
    return Math.max(0, pauseSeconds() - (now - touched[name]));
  }

  return { c, hits, peak, source, apply, touch, hold, remaining };
}
