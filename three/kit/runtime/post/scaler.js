// Pure internal resolution scaler with hysteresis, asymmetric drop/recovery, lag blackout and scale lock.
// No DOM, GPU, or timer side effects so it runs directly under `node --test` and allocates zero objects per frame.

// Floor at 0.75 preserves 4x-RGSS sub-pixel thin-line continuity across all angles (0.625/0.5 drop 45 deg lines).
export const DEFAULT_SCALES = Object.freeze([0.75, 0.875, 1.0]);
export const MIN_SCALE = 0.75;
export const MAX_SCALE = 1.0;

// Default GPU budget leaves >= 8.67 ms of the 16.67 ms 60 Hz frame for Syphon readback and Magic.
export const DEFAULT_GPU_BUDGET_MS = 8.0;
export const DEFAULT_FRAME_BUDGET_MS = 17.5;

export function clampScale(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return MAX_SCALE;
  return Math.min(MAX_SCALE, Math.max(MIN_SCALE, value));
}

export function scaleDimensions(outputWidth, outputHeight, scale) {
  const s = clampScale(scale);
  if (s >= 1.0) return { width: outputWidth, height: outputHeight };
  const w = Math.max(2, Math.min(outputWidth, Math.round((outputWidth * s) / 2) * 2));
  const h = Math.max(2, Math.min(outputHeight, Math.round((outputHeight * s) / 2) * 2));
  return { width: w, height: h };
}

export function nearestScaleIndex(scales, target) {
  const clamped = clampScale(target);
  let bestIdx = 0;
  let bestDist = Infinity;
  for (let i = 0; i < scales.length; i++) {
    const d = Math.abs(scales[i] - clamped);
    if (d < bestDist) {
      bestDist = d;
      bestIdx = i;
    }
  }
  return bestIdx;
}

// Pure parser for URL query parameters (?still=1, ?fixed=1, ?scale=0.75, ?budget=8).
export function parseScaleConfig(search = "") {
  const query = new URLSearchParams(search);
  const rawStill = query.get("still");
  const still = rawStill !== null && rawStill !== "" && rawStill !== "0" && rawStill !== "false";
  const fixed = query.get("fixed") === "1" || query.get("fixed") === "true";

  const rawScale = query.get("scale");
  let requestedScale = null;
  if (rawScale !== null && rawScale !== "") {
    const parsed = Number(rawScale);
    if (Number.isFinite(parsed)) requestedScale = clampScale(parsed);
  }

  const rawBudget = query.get("budget");
  let budgetMs = null;
  if (rawBudget !== null && rawBudget !== "") {
    const parsed = Number(rawBudget);
    if (Number.isFinite(parsed) && parsed > 0) budgetMs = parsed;
  }

  const locked = still || fixed || requestedScale !== null;
  const initialScale = requestedScale !== null ? requestedScale : MAX_SCALE;
  return { locked, still, fixed, initialScale, requestedScale, budgetMs };
}

function resolveThresholds(metric, budgetMs, dropThresholdMs, recoverThresholdMs) {
  if (metric === "frame") {
    const base = Number.isFinite(budgetMs) && budgetMs > 0 ? budgetMs : DEFAULT_FRAME_BUDGET_MS;
    const drop = Number.isFinite(dropThresholdMs) ? dropThresholdMs : base + 1.5;
    const recover = Number.isFinite(recoverThresholdMs) ? recoverThresholdMs : base - 0.3;
    return { budgetMs: base, dropThresholdMs: drop, recoverThresholdMs: Math.min(recover, drop - 0.5) };
  }
  const base = Number.isFinite(budgetMs) && budgetMs > 0 ? budgetMs : DEFAULT_GPU_BUDGET_MS;
  const drop = Number.isFinite(dropThresholdMs) ? dropThresholdMs : base;
  // Hysteresis width >= 2.6 ms (or 35% of budget) so +-2 ms threshold noise cannot bounce between levels.
  const deadband = Math.max(base * 0.35, 2.6);
  const defaultRecover = Math.max(0.5, Math.min(base * 0.65, drop - deadband));
  const recover = Number.isFinite(recoverThresholdMs) ? recoverThresholdMs : defaultRecover;
  return { budgetMs: base, dropThresholdMs: drop, recoverThresholdMs: Math.min(recover, drop - 0.5) };
}

export function createScaler(options = {}) {
  let locked = options.locked === true;
  const metric = options.metric === "frame" ? "frame" : "gpu";
  const rawScales = Array.isArray(options.scales) && options.scales.length > 0 ? options.scales : DEFAULT_SCALES;
  const scales = rawScales.map(clampScale).sort((a, b) => a - b);

  const initialScale = clampScale(options.initialScale ?? MAX_SCALE);
  let index = nearestScaleIndex(scales, initialScale);
  let lockedScale = locked ? initialScale : scales[index];

  let thresholds = resolveThresholds(metric, options.budgetMs, options.dropThresholdMs, options.recoverThresholdMs);
  const emaAlpha = options.emaAlpha ?? 0.22;
  const lagFrames = Math.max(0, options.lagFrames ?? 3);
  const dropFrames = Math.max(1, options.dropFrames ?? 4);
  const recoverFrames = Math.max(1, options.recoverFrames ?? 24);
  const dropCooldownFrames = Math.max(lagFrames + 1, options.dropCooldownFrames ?? 6);
  const recoverCooldownFrames = Math.max(lagFrames + 1, options.recoverCooldownFrames ?? 30);

  let emaMs = null;
  let ignoreRemaining = 0;
  let cooldownRemaining = 0;
  let overStreak = 0;
  let underStreak = 0;
  let transitions = 0;
  let lastDirection = 0;

  function applyMetric(nextMetric, nextBudgetMs) {
    thresholds = resolveThresholds(nextMetric, nextBudgetMs, undefined, undefined);
    overStreak = 0;
    underStreak = 0;
  }

  function resetAfterTransition(direction) {
    ignoreRemaining = lagFrames;
    cooldownRemaining = direction < 0 ? dropCooldownFrames : recoverCooldownFrames;
    emaMs = null;
    overStreak = 0;
    underStreak = 0;
    transitions += 1;
    lastDirection = direction;
  }

  // Advance one measurement step. Allocates zero JS objects.
  function update(sampleMs) {
    if (locked) return lockedScale;
    if (typeof sampleMs !== "number" || !Number.isFinite(sampleMs) || sampleMs < 0) {
      return scales[index];
    }

    if (cooldownRemaining > 0) cooldownRemaining -= 1;

    // Discard stale readings produced while the previous scale was still in flight on the GPU.
    if (ignoreRemaining > 0) {
      ignoreRemaining -= 1;
      return scales[index];
    }

    emaMs = emaMs === null ? sampleMs : emaMs + emaAlpha * (sampleMs - emaMs);

    if (emaMs > thresholds.dropThresholdMs) {
      overStreak += 1;
      underStreak = 0;
    } else if (emaMs < thresholds.recoverThresholdMs) {
      underStreak += 1;
      overStreak = 0;
    } else {
      overStreak = 0;
      underStreak = 0;
    }

    if (cooldownRemaining > 0) return scales[index];

    if (overStreak >= dropFrames && index > 0) {
      index -= 1;
      resetAfterTransition(-1);
    } else if (underStreak >= recoverFrames && index < scales.length - 1) {
      index += 1;
      resetAfterTransition(1);
    }

    return scales[index];
  }

  function forceScale(nextScale) {
    const clamped = clampScale(nextScale);
    const nextIdx = nearestScaleIndex(scales, clamped);
    if (locked) {
      index = nextIdx;
      lockedScale = clamped;
      return lockedScale;
    }
    if (nextIdx !== index) {
      const dir = nextIdx < index ? -1 : 1;
      index = nextIdx;
      resetAfterTransition(dir);
    }
    return scales[index];
  }

  function setLocked(nextLocked) {
    locked = Boolean(nextLocked);
    if (locked) lockedScale = scales[index];
  }

  function setBudgetMs(nextBudgetMs, nextMetric = metric) {
    if (typeof nextBudgetMs === "number" && Number.isFinite(nextBudgetMs) && nextBudgetMs > 0) {
      applyMetric(nextMetric, nextBudgetMs);
    }
  }

  return {
    scales,
    get locked() { return locked; },
    get scale() { return locked ? lockedScale : scales[index]; },
    get index() { return index; },
    get emaMs() { return emaMs ?? 0; },
    get budgetMs() { return thresholds.budgetMs; },
    get dropThresholdMs() { return thresholds.dropThresholdMs; },
    get recoverThresholdMs() { return thresholds.recoverThresholdMs; },
    get transitions() { return transitions; },
    get lastDirection() { return lastDirection; },
    get cooldownRemaining() { return cooldownRemaining; },
    update,
    forceScale,
    setLocked,
    setBudgetMs,
  };
}
