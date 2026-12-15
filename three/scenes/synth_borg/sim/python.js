// The number rules of CPython 3.13 and NumPy 2 that the SYNTH-BORG simulation depends on.
// The port draws the same random numbers as the Python Fabric from the seed alone
// (project/simulation-core/proof/TRACE.md, section "Random numbers").

export const f32 = Math.fround;
export const TAU = 2 * Math.PI;

// Python round(x) for a float: half to even.
export function round(x) {
  const r = Math.round(x);
  return r - x === 0.5 && r % 2 !== 0 ? r - 1 : r;
}

// Python a % n for an int n > 0: the result has the sign of n.
export const mod = (a, n) => ((a % n) + n) % n;

// math.remainder (CPython m_remainder). JavaScript % is the exact fmod.
export function remainder(x, y) {
  const ax = Math.abs(x), ay = Math.abs(y);
  const m = ax % ay, c = ay - m;
  const r = m < c ? m : m > c ? -c : m - 2 * ((0.5 * (ax - m)) % ay);
  return (x < 0 || Object.is(x, -0) ? -1 : 1) * r;
}

// math.hypot and math.dist (CPython vector_norm, exact products by Dekker split).
function product(x, y) {
  const z = x * y;
  const split = (a) => { const t = 134217729 * a; const hi = t - (t - a); return [hi, a - hi]; };
  const [xh, xl] = split(x), [yh, yl] = split(y);
  return [z, ((xh * yh - z) + xh * yl + xl * yh) + xl * yl];
}

function norm(values) {
  let max = 0;
  for (const v of values) max = Math.max(max, Math.abs(v));
  if (!Number.isFinite(max) || max === 0 || values.length <= 1) return max;
  let e = Math.floor(Math.log2(max)) + 1;
  if (max * 2 ** -e >= 1) e += 1;
  if (max * 2 ** -e < 0.5) e -= 1;
  const scale = 2 ** -e;
  let csum = 1, frac1 = 0, frac2 = 0;
  for (const v of values) {
    const x = Math.abs(v) * scale;
    const [hi, lo] = product(x, x);
    const sum = csum + hi;
    frac2 += (csum - sum) + hi;
    csum = sum;
    frac1 += lo;
  }
  let h = Math.sqrt(csum - 1 + (frac1 + frac2));
  const [hi, lo] = product(-h, h);
  const sum = csum + hi;
  frac2 += (csum - sum) + hi;
  csum = sum;
  frac1 += lo;
  h += (csum - 1 + (frac1 + frac2)) / (2 * h);
  return h / scale;
}

export const hypot = (x, y) => norm([x, y]);
export const dist = (a, b) => norm(a.map((v, k) => v - b[k]));

// bisect.bisect_right
export function bisectRight(a, x, lo = 0, hi = a.length) {
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (x < a[mid]) hi = mid;
    else lo = mid + 1;
  }
  return lo;
}

// itertools.accumulate(values, initial=start) with float addition from left to right.
export function accumulate(values, start) {
  const out = start === undefined ? [] : [start];
  let total = start;
  for (const v of values) {
    total = total === undefined ? v : total + v;
    out.push(total);
  }
  return out;
}

// heapq with a compare function: pops the smallest item.
export class Heap {
  constructor(less) {
    this.less = less;
    this.items = [];
  }
  get size() { return this.items.length; }
  peek() { return this.items[0]; }
  push(item) {
    const a = this.items;
    a.push(item);
    let i = a.length - 1;
    while (i > 0) {
      const parent = (i - 1) >> 1;
      if (!this.less(a[i], a[parent])) break;
      [a[i], a[parent]] = [a[parent], a[i]];
      i = parent;
    }
  }
  pop() {
    const a = this.items;
    const top = a[0], last = a.pop();
    if (a.length) {
      a[0] = last;
      let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1;
        let m = i;
        if (l < a.length && this.less(a[l], a[m])) m = l;
        if (r < a.length && this.less(a[r], a[m])) m = r;
        if (m === i) break;
        [a[i], a[m]] = [a[m], a[i]];
        i = m;
      }
    }
    return top;
  }
}

// random.Random: MT19937 with the CPython seeding (init_by_array on the 32-bit words of |seed|).
const N = 624;

export class PyRandom {
  constructor(seed) {
    const key = [];
    for (let n = Math.abs(seed); n > 0; n = Math.floor(n / 2 ** 32)) key.push(n % 2 ** 32);
    if (!key.length) key.push(0);
    const mt = (this.mt = new Uint32Array(N));
    mt[0] = 19650218;
    for (let i = 1; i < N; i++) mt[i] = Math.imul(1812433253, mt[i - 1] ^ (mt[i - 1] >>> 30)) + i;
    let i = 1, j = 0;
    for (let k = Math.max(N, key.length); k; k--) {
      mt[i] = (mt[i] ^ Math.imul(mt[i - 1] ^ (mt[i - 1] >>> 30), 1664525)) + key[j] + j;
      i++; j++;
      if (i >= N) { mt[0] = mt[N - 1]; i = 1; }
      if (j >= key.length) j = 0;
    }
    for (let k = N - 1; k; k--) {
      mt[i] = (mt[i] ^ Math.imul(mt[i - 1] ^ (mt[i - 1] >>> 30), 1566083941)) - i;
      i++;
      if (i >= N) { mt[0] = mt[N - 1]; i = 1; }
    }
    mt[0] = 0x80000000;
    this.index = N;
  }

  uint32() {
    const mt = this.mt;
    if (this.index >= N) {
      for (let k = 0; k < N; k++) {
        const y = (mt[k] & 0x80000000) | (mt[(k + 1) % N] & 0x7fffffff);
        mt[k] = mt[(k + 397) % N] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0);
      }
      this.index = 0;
    }
    let y = mt[this.index++];
    y ^= y >>> 11;
    y ^= (y << 7) & 0x9d2c5680;
    y ^= (y << 15) & 0xefc60000;
    y ^= y >>> 18;
    return y >>> 0;
  }

  random() {
    const a = this.uint32() >>> 5, b = this.uint32() >>> 6;
    return (a * 67108864 + b) * (1 / 9007199254740992);
  }

  getrandbits(k) {
    return k ? this.uint32() >>> (32 - k) : 0;
  }

  randbelow(n) {
    const k = 32 - Math.clz32(n);
    let r = this.getrandbits(k);
    while (r >= n) r = this.getrandbits(k);
    return r;
  }

  randint(a, b) { return a + this.randbelow(b + 1 - a); }
  choice(seq) { return seq[this.randbelow(seq.length)]; }
  uniform(a, b) { return a + (b - a) * this.random(); }

  shuffle(x) {
    for (let i = x.length - 1; i > 0; i--) {
      const j = this.randbelow(i + 1);
      [x[i], x[j]] = [x[j], x[i]];
    }
  }

  // choices(population, weights)[0]. With float32 weights, NumPy adds them in float32 and
  // multiplies random() by the float32 total in float32 (NEP 50).
  choices(population, weights, float32 = false) {
    const cum = [];
    let total = 0;
    weights.forEach((w, k) => {
      total = k ? (float32 ? f32(total + w) : total + w) : w;
      cum.push(total);
    });
    const x = float32 ? f32(f32(this.random()) * total) : this.random() * total;
    return population[bisectRight(cum, x, 0, population.length - 1)];
  }
}

// np.random.default_rng(seed).uniform(0, 1, count): SeedSequence, PCG64 (XSL-RR 128/64), 53-bit doubles.
const MASK64 = (1n << 64n) - 1n, MASK128 = (1n << 128n) - 1n;
const MULTIPLIER = (2549297995355413924n << 64n) + 4865540595714422341n;

function seedSequence(seed, words) {
  const entropy = [];
  for (let n = seed; n > 0; n = Math.floor(n / 2 ** 32)) entropy.push(n % 2 ** 32);
  if (!entropy.length) entropy.push(0);
  let hash = 0x43b0d7e5;
  const hashmix = (value) => {
    value = (value ^ hash) >>> 0;
    hash = Math.imul(hash, 0x931e8875) >>> 0;
    value = Math.imul(value, hash) >>> 0;
    return (value ^ (value >>> 16)) >>> 0;
  };
  const mix = (x, y) => {
    const r = (Math.imul(0xca01f9dd, x) - Math.imul(0x4973f715, y)) >>> 0;
    return (r ^ (r >>> 16)) >>> 0;
  };
  const pool = [0, 1, 2, 3].map((i) => hashmix(i < entropy.length ? entropy[i] : 0));
  for (let src = 0; src < 4; src++)
    for (let dst = 0; dst < 4; dst++) if (src !== dst) pool[dst] = mix(pool[dst], hashmix(pool[src]));
  for (let src = 4; src < entropy.length; src++)
    for (let dst = 0; dst < 4; dst++) pool[dst] = mix(pool[dst], hashmix(entropy[src]));
  let constant = 0x8b51f9dd;
  const state = [];
  for (let i = 0; i < words; i++) {
    let value = (pool[i % 4] ^ constant) >>> 0;
    constant = Math.imul(constant, 0x58f38ded) >>> 0;
    value = Math.imul(value, constant) >>> 0;
    state.push((value ^ (value >>> 16)) >>> 0);
  }
  return state;
}

export function numpyUniform(seed, count) {
  const w = seedSequence(seed, 8).map(BigInt);
  const word = (k) => w[2 * k] | (w[2 * k + 1] << 32n);
  const initial = (word(0) << 64n) | word(1);
  const increment = (((word(2) << 64n) | word(3)) << 1n | 1n) & MASK128;
  let state = 0n;
  const step = () => { state = (state * MULTIPLIER + increment) & MASK128; };
  step();
  state = (state + initial) & MASK128;
  step();
  const out = new Float64Array(count);
  for (let i = 0; i < count; i++) {
    step();
    const x = ((state >> 64n) ^ state) & MASK64;
    const rot = state >> 122n;
    const value = ((x >> rot) | (x << ((64n - rot) & 63n))) & MASK64;
    out[i] = Number(value >> 11n) * 2 ** -53;
  }
  return out;
}
