// Street-to-market journey, ported from blender/scenes/synth_borg/transfer.py. Survey metres.
import { accumulate, bisectRight, dist } from "./python.js";

const GROUND = 75.75;
const MARKET = 270; // strata.HEIGHTS[0]
const LIFTS = [[103.8, -61.5], [125.4, -61.5]];
const TRAVEL = 31.5;
const DWELL = 2.1;
const LOBBY = [114, 94.2];
const START = [126.1, -30.5];
const RIDES = ["inbound", "ascent", "market", "inside", "return", "descent", "concourse", "complete"];

function walkPoint(side, t) {
  const weight = t * t * (3 - 2 * t);
  const x = LIFTS[side][0];
  const offset = side * 2 - 1;
  const end = LOBBY[0] + offset * 3.57;
  const s = Math.sin(Math.PI * t);
  return [x + (end - x) * weight + offset * 14.5 * (s * s), -44 + 87 * t];
}

class Walk {
  constructor(points, speed) {
    this.speed = speed;
    this.path = [];
    for (let i = 0; i < points.length - 1; i++) {
      const a = points[i], b = points[i + 1];
      const before = points[Math.max(i - 1, 0)];
      const after = points[Math.min(points.length - 1, i + 2)];
      const length = dist(a, b);
      const v = Math.min(1, length / dist(before, b));
      const w = Math.min(1, length / dist(a, after));
      for (let j = 0; j < 10; j++) {
        const t = j / 10;
        const smooth = t * t * (3 - 2 * t);
        this.path.push([0, 1].map((k) => a[k] + smooth * (b[k] - a[k]) +
          t * (1 - t) * ((1 - t) * v * (b[k] - before[k]) - t * w * (after[k] - a[k]))));
      }
    }
    this.path.push(points[points.length - 1]);
    this.samples = accumulate(this.path.slice(1).map((b, i) => dist(this.path[i], b)), 0);
    this.duration = this.samples[this.samples.length - 1] / speed + 0.64;
  }

  position(t) {
    const elapsed = Math.min(this.duration, Math.max(0, t));
    const edge = Math.min(elapsed, this.duration - elapsed);
    const ramp = Math.min(1, edge / 0.64);
    let covered = this.speed * (edge - Math.min(0.64, edge) * 0.5) * ramp;
    const samples = this.samples, path = this.path;
    if (elapsed > this.duration * 0.5) covered = samples[samples.length - 1] - covered;
    const i = Math.min(samples.length - 2, bisectRight(samples, covered) - 1);
    const a = path[i], b = path[i + 1];
    const f = (covered - samples[i]) / (samples[i + 1] - samples[i]);
    const left = path[Math.max(0, i - 1)];
    const right = path[Math.min(path.length - 1, i + 2)];
    const dx = (b[0] - left[0]) * (1 - f) + (right[0] - a[0]) * f;
    const dy = (b[1] - left[1]) * (1 - f) + (right[1] - a[1]) * f;
    return [[a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], Math.atan2(dy, dx), covered, ramp];
  }
}

const range = (n, f) => Array.from({ length: n }, (_, i) => f(i));
const OUT = new Walk([START, [126.04, -32.46], [125.13, -33.02], [116, -38.22], [105.21, -40.04],
  [103.8, -45.03], [103.8, -53.4], LIFTS[0]], 1.56);
const UP = new Walk([LIFTS[0], [103.8, -53], ...range(25, (i) => walkPoint(0, i / 24)), [110.43, 63], [110.43, 77],
  [114, 84], [114, 89], LOBBY], 1.49);
const BACK = new Walk([LOBBY, [114, 89], [114, 84], [117.57, 77], [117.57, 63],
  ...range(25, (i) => walkPoint(1, (24 - i) / 24)), [125.4, -53], LIFTS[1]], 1.53);
const HOME = new Walk([LIFTS[1], [125.4, -53], [128.4, -47.5], [133.7, -48.64], [134.16, -52.38], [136.14, -54.05]], 1.43);
const TIMES = accumulate([OUT.duration, DWELL * 2 + TRAVEL, UP.duration, 7.4, BACK.duration, DWELL * 2 + TRAVEL,
  HOME.duration], 0.76);
export const DURATION = TIMES[TIMES.length - 1] + DWELL + TRAVEL;

function elevation(t) {
  const u = Math.min(1, Math.max(0, t / TRAVEL));
  return (MARKET - GROUND) * u ** 3 * (10 + u * (6 * u - 15));
}

// Returns [ride, position, yaw, covered, ramp, lifts], as transfer.journey.
export function journey(age) {
  const phase = Math.max(0, bisectRight(TIMES, age) - 1);
  const local = age - TIMES[phase];
  const first = age - TIMES[1] - DWELL;
  const second = age - TIMES[5] - DWELL;
  const lifts = [GROUND + elevation(first) - elevation(first - TRAVEL - 13),
    MARKET - elevation(second) + elevation(second - TRAVEL - 13)];
  const walk = phase < 2 ? OUT : phase < 4 ? UP : phase < 6 ? BACK : HOME;
  let [xy, yaw, covered, ramp] = walk.position(age - TIMES[phase - (phase % 2)]);
  let z;
  if (phase === 1 || phase === 5) {
    z = lifts[Math.floor(phase / 4)];
    const turn = Math.min(1, Math.max(0, local / 2));
    yaw += Math.PI * turn * turn * (3 - 2 * turn);
  } else if (phase >= 2 && phase <= 4) {
    z = MARKET;
    if (phase === 3) {
      const delta = BACK.position(0)[1] - yaw;
      const u = Math.min(1, Math.max(0, (local - 4.6) / 2.5));
      yaw += Math.atan2(Math.sin(delta), Math.cos(delta)) * u * u * (3 - 2 * u);
    }
  } else {
    z = GROUND + 0.08 * Math.min(1, Math.max(0, (xy[1] + 32) / 0.52));
  }
  return [RIDES[phase], [...xy, z], yaw, covered, ramp, lifts];
}
