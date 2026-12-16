// Streaming by cell address: which patches show their coarse and their fine form, and a fixed budget of work
// for each frame. The rule follows the Blender streamer (blender/scenes/synth_borg/neighbourhood.py:104-170):
// plan again after the camera moved 80 m; a fine form within 2210 m of the patch box (kept to 2370 m), the 16
// nearest; a coarse form while the patch is over the horizon by its own reach (a result holds `reach`, form.js
// reachOf; until a patch is loaded, WIDE). The coarse form shows until the fine one is ready.
// Pure: typed arrays and hooks, no three.js and no Worker, so Node tests run it. No allocation in `tick`.

export const FINE_SLOTS = 16;                 // neighbourhood.py SLOTS
export const FINE_REACH = 2210, FINE_KEEP = 2370, MOVE = 80;   // m, neighbourhood.py:121, 137-138
// The reach of a patch that is not loaded yet: the largest reach of the 596 coarse patches of the package (0.7555,
// project/geometry-coverage/traces/reach.txt) with a margin. The tests keep it at or over each reach.
export const WIDE = 0.76;

export const NONE = 0, ASKED = 1, READY = 2;

// patches: manifest.patches ({ centre, radius, coarse, fine }); hooks: { request(level, patch), upload(level, slot,
// patch, result), show(level, slot, visible) }. level 0 = coarse, 1 = fine. A result holds `origin` and `bounds`.
export function createStream(patches, { radius, centre, coarseSlots, fineSlots = FINE_SLOTS, requestsPerFrame = 2,
  uploadsPerFrame = 1, inFlightMax = 4 }, hooks) {
  const N = patches.length;
  const dir = new Float64Array(N * 3), reach = new Float64Array(N).fill(WIDE);
  const lo = new Float64Array(N * 3).fill(NaN), hi = new Float64Array(N * 3).fill(NaN);
  const has = [new Uint8Array(N), new Uint8Array(N)];
  patches.forEach((p, i) => {
    const d = [0, 1, 2].map((a) => p.centre[a] - centre[a]);
    const l = Math.hypot(...d);
    for (let a = 0; a < 3; a++) dir[i * 3 + a] = d[a] / l;
    has[0][i] = p.coarse ? 1 : 0;
    has[1][i] = p.fine ? 1 : 0;
  });
  const pools = [coarseSlots, fineSlots];
  const state = [new Uint8Array(N), new Uint8Array(N)];
  const slotOf = [new Int16Array(N).fill(-1), new Int16Array(N).fill(-1)];
  const owner = [new Int16Array(coarseSlots).fill(-1), new Int16Array(fineSlots).fill(-1)];
  const want = [new Uint8Array(N), new Uint8Array(N)];
  const dist = [new Float64Array(N), new Float64Array(N)];
  const shown = [new Uint8Array(coarseSlots), new Uint8Array(fineSlots)];
  const ready = { level: new Int8Array(inFlightMax), patch: new Int16Array(inFlightMax), result: new Array(inFlightMax).fill(null), count: 0 };
  const last = new Float64Array([NaN, NaN, NaN]);
  const stats = { inFlight: 0, requested: 0, uploaded: 0, dropped: 0, plans: 0 };

  // Keep the k nearest of the wanted set; unset the farthest until k remain.
  function keepNearest(w, d, k) {
    let count = 0;
    for (let i = 0; i < N; i++) count += w[i];
    while (count > k) {
      let far = -1;
      for (let i = 0; i < N; i++) if (w[i] && (far < 0 || d[i] > d[far])) far = i;
      w[far] = 0; count--;
    }
  }

  function plan(eye) {
    stats.plans++;
    last[0] = eye[0]; last[1] = eye[1]; last[2] = eye[2];
    const ex = eye[0] - centre[0], ey = eye[1] - centre[1], ez = eye[2] - centre[2];
    const r = Math.hypot(ex, ey, ez);
    const angle = Math.acos(Math.min(1, radius / Math.max(1, r)));
    for (let i = 0; i < N; i++) {
      const cosine = (dir[i * 3] * ex + dir[i * 3 + 1] * ey + dir[i * 3 + 2] * ez) / r;
      const a = Math.acos(Math.max(-1, Math.min(1, cosine)));
      dist[0][i] = a;
      want[0][i] = has[0][i] && a <= angle + reach[i] ? 1 : 0;
      // Distance from the eye to the box of the coarse form; unknown boxes are far.
      let g2 = Number.isNaN(lo[i * 3]) ? Infinity : 0;
      for (let k = 0; k < 3 && g2 !== Infinity; k++) {
        const p = eye[k], gap = Math.max(0, lo[i * 3 + k] - p, p - hi[i * 3 + k]);
        g2 += gap * gap;
      }
      const d = Math.sqrt(g2);
      dist[1][i] = d;
      const visible = state[1][i] === READY && shown[1][slotOf[1][i]] === 1;
      want[1][i] = has[1][i] && d < (visible ? FINE_KEEP : FINE_REACH) ? 1 : 0;
    }
    keepNearest(want[0], dist[0], pools[0]);
    keepNearest(want[1], dist[1], pools[1]);
  }

  // The best wanted patch of a level that is not asked for yet, or -1.
  function next(level) {
    let best = -1;
    const w = want[level], s = state[level], d = dist[level];
    for (let i = 0; i < N; i++) if (w[i] && s[i] === NONE && (best < 0 || d[i] < d[best])) best = i;
    return best;
  }

  // A free slot, or one whose patch is no longer wanted, or -1.
  function slotFor(level) {
    const o = owner[level];
    for (let k = 0; k < o.length; k++) if (o[k] < 0) return k;
    for (let k = 0; k < o.length; k++) {
      const p = o[k];
      if (!want[level][p]) { state[level][p] = NONE; slotOf[level][p] = -1; o[k] = -1; return k; }
    }
    return -1;
  }

  function apply(level, patch, result) {
    stats.inFlight--;
    if (!want[level][patch]) { state[level][patch] = NONE; stats.dropped++; return; }
    const k = slotFor(level);
    if (k < 0) { state[level][patch] = NONE; stats.dropped++; return; }
    owner[level][k] = patch; slotOf[level][patch] = k; state[level][patch] = READY;
    if (level === 0) {
      for (let a = 0; a < 3; a++) {
        lo[patch * 3 + a] = result.origin[a] + result.bounds.lo[a];
        hi[patch * 3 + a] = result.origin[a] + result.bounds.hi[a];
      }
      if (result.reach > 0) reach[patch] = result.reach;
    }
    hooks.upload(level, k, patch, result);
    stats.uploaded++;
  }

  function visibility() {
    for (let level = 0; level < 2; level++) {
      const o = owner[level];
      for (let k = 0; k < o.length; k++) {
        const p = o[k];
        let v = p >= 0 && want[level][p] ? 1 : 0;
        if (v && level === 0 && want[1][p] && state[1][p] === READY) v = 0;
        if (v !== shown[level][k]) { shown[level][k] = v; hooks.show(level, k, v === 1); }
      }
    }
  }

  function issue(limit) {
    for (let n = 0; n < limit && stats.inFlight < inFlightMax; n++) {
      // Fine first: it is what the camera is near. Then coarse.
      let level = 1, patch = next(1);
      if (patch < 0) { level = 0; patch = next(0); }
      if (patch < 0) break;
      state[level][patch] = ASKED; stats.inFlight++; stats.requested++;
      hooks.request(level, patch);
    }
  }

  return {
    stats, state, want, slotOf,
    // A finished request (from the Worker). Applied in `tick`, or at once with `now`: then the next requests go
    // out at once too, for a page that runs no more updates (a still) or waits for a complete set (init, tests).
    receive(level, patch, result, now = false) {
      if (now) {
        apply(level, patch, result);
        if (level === 0) plan(last);
        issue(inFlightMax);
        visibility();
        return;
      }
      const q = ready;
      q.level[q.count] = level; q.patch[q.count] = patch; q.result[q.count] = result; q.count++;
    },
    tick(eye, force = false) {
      const moved = (eye[0] - last[0]) ** 2 + (eye[1] - last[1]) ** 2 + (eye[2] - last[2]) ** 2;
      if (force || !(moved <= MOVE * MOVE)) plan(eye);
      const q = ready;
      for (let n = 0; n < uploadsPerFrame && q.count > 0; n++) {
        const level = q.level[0], patch = q.patch[0], result = q.result[0];
        for (let i = 1; i < q.count; i++) { q.level[i - 1] = q.level[i]; q.patch[i - 1] = q.patch[i]; q.result[i - 1] = q.result[i]; }
        q.count--; q.result[q.count] = null;
        apply(level, patch, result);
        // A new coarse box can bring a fine form into reach.
        if (level === 0) plan(eye);
      }
      issue(requestsPerFrame);
      visibility();
    },
    // True when every wanted form is in a slot and nothing waits.
    complete() {
      if (stats.inFlight > 0 || ready.count > 0) return false;
      for (let level = 0; level < 2; level++) for (let i = 0; i < N; i++) if (want[level][i] && state[level][i] !== READY) return false;
      return true;
    },
  };
}
