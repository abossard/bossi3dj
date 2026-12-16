// Controls to look values, in a plain way: exposure, lamp emission, hue and a small camera sway.
// Pure: one state object, changed in place each frame, no allocation (kit API "Rules for update").

export const STROBE_HZ = 3;                    // at most 3 flashes a second (photosensitive limit)
const TRIGGERS = ["shock", "hit", "drop"];
const DECAY = [0.8, 0.25, 2.0];               // s, time constant of each trigger pulse

export function newShape() {
  return {
    exposure: 1, emission: 1, hueTurn: 0,
    shock: 0, hit: 0, drop: 0,
    sway: 0, swayPhase: 0, swayGain: 0,
    pose: 0, poseChanged: true,
  };
}

// f: the kit frame { t, dt, c, hits, peak }; poseCount: count of stored poses.
export function shape(s, f, poseCount) {
  const c = f.c, dt = f.dt;
  for (let i = 0; i < TRIGGERS.length; i++) {
    const name = TRIGGERS[i];
    s[name] *= Math.exp(-dt / DECAY[i]);
    if (f.hits[name] > 0) s[name] = Math.max(s[name], f.peak[name] || 1);
  }
  s.exposure = 0.02 * 2 ** ((c.intensity - 0.5) * 3);
  const glow = c.city_glow ?? 0.46;
  const flash = c.strobe > 0 && Math.floor(f.t * STROBE_HZ * 2) % 2 === 0 ? c.strobe * 2 : 0;
  s.emission = (0.25 + 1.5 * c.level) * (0.2 + 1.6 * glow)
    * (1 + 0.6 * c.beat + 0.4 * c.bass + 0.6 * c.build + 0.8 * c.drop_env + flash)
    * (1 - 0.4 * c.breakdown)
    + 1.5 * s.shock + 0.8 * s.hit + 1.2 * s.drop;
  s.hueTurn = c.hue;
  // Sway: energy sets speed and range, breakdown eases it; no sway at energy 0. The range follows in 0.25 s, the
  // phase accumulates.
  const target = 4 * c.energy * (1 - 0.8 * c.breakdown);
  s.swayGain += (target - s.swayGain) * (1 - Math.exp(-dt / 0.25));
  s.swayPhase += dt * (0.05 + 0.35 * c.energy);
  s.sway = s.swayGain * Math.sin(s.swayPhase);
  const pose = ((c.cam % poseCount) + poseCount) % poseCount;
  s.poseChanged = pose !== s.pose;
  s.pose = pose;
  return s;
}
