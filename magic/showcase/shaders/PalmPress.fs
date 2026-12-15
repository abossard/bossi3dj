/*{
  "ISFVSN": "2.0",
  "DESCRIPTION": "Palm House and Lacquer Club. Bass unfurls cut-paper leaves or bends the record's foil; hats pick out veins and grooves.",
  "CREDIT": "Original artwork for bossi3dj by Codex, November 2026",
  "CATEGORIES": ["Generator"],
  "INPUTS": [
    {"NAME":"motionClock","TYPE":"float","MIN":0.0,"MAX":1000000.0,"DEFAULT":0.0},
    {"NAME":"opposite","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"bodyHue","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"accentHue","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"detail","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
    {"NAME":"shape","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5},
    {"NAME":"bass","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"kick","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"snare","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"hats","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"energy","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.0},
    {"NAME":"width","TYPE":"float","MIN":0.0,"MAX":1.0,"DEFAULT":0.5}
  ]
}*/

// Studied layered silhouette depth in junglenightcutout (@eddbiddulph) and
// concentric interference in redvinylspin2, from synesthesia-visuals.
// The leaf drawings, etched record, lighting and tonearm are original.
const float PI = 3.14159265;

vec3 ink(float hue, float saturation, float value) {
    vec3 ramp = abs(fract(hue + vec3(0.0, 0.666667, 0.333333)) * 6.0 - 3.0);
    return value * mix(vec3(1.0), clamp(ramp - 1.0, 0.0, 1.0), saturation);
}

float coverage(float distanceToEdge) {
    float aa = max(1.15 / RENDERSIZE.y, fwidth(distanceToEdge) * 0.70);
    return 1.0 - smoothstep(-aa, aa, distanceToEdge);
}

float segment(vec2 p, vec2 start, vec2 end) {
    vec2 v = end - start;
    return length(p - start - v * clamp(dot(p - start, v) / dot(v, v), 0.0, 1.0));
}

// The split outer blades and the fine interior veins follow the same curved midrib.
vec3 leaf(vec3 page, vec2 p, vec2 base, vec2 tip, float breadth, float seed,
          vec3 darkInk, vec3 lightInk, vec3 foil) {
    vec2 limb = tip - base;
    float len = length(limb);
    vec2 u = limb / len;
    vec2 v = vec2(-u.y, u.x);
    float along = dot(p - base, u) / len;
    float blade = clamp(along, 0.0, 1.0);
    float arch = max(sin(PI * blade), 0.0);
    float wind = 0.16 * sin(motionClock * 0.35 + seed) + 0.09 * bass;
    float spine = dot(p - base, v) - breadth * (0.26 + wind) * arch;
    float side = abs(spine) / breadth;
    float ribs = (along - 0.16 * side - 0.046 * side * side) * (9.0 + 2.0 * seed);
    float tooth = 1.0 - smoothstep(0.07, 0.25, abs(fract(ribs) - 0.5));
    float profile = pow(arch, 0.83) * (0.78 + 0.32 * blade) * (0.76 + 0.45 * shape + 0.12 * bass);
    profile *= 1.0 - tooth * (0.13 + 0.20 * detail);
    float edge = max((side - profile) * breadth, max(-along, along - 1.0) * len);
    float sideLight = smoothstep(-0.018, 0.018, spine / breadth);
    float veins = 0.5 + 0.5 * cos(ribs * 2.0 * PI);
    vec3 pigment = mix(darkInk, lightInk, 0.21 + 0.51 * sideLight + 0.17 * veins * detail);
    pigment *= 0.79 + 0.21 * arch;
    float veinInk = pow(veins, 9.0) * smoothstep(0.04, 0.22, side) * (0.08 + 0.14 * detail + 0.14 * hats);
    float midrib = coverage(abs(spine) - 0.0055 * (1.0 - 0.75 * blade));
    pigment = mix(pigment, foil, veinInk + 0.62 * midrib);
    return mix(page, pigment, coverage(edge));
}

// The sun and the record spindle share a moving registration point throughout the wipe.
vec2 printCenter() {
    float drift = 0.07 * sin(motionClock * 0.13);
    vec2 sun = vec2(0.34 + drift + 0.12 * (width - 0.5), 0.17);
    return mix(sun, vec2(-0.25, -0.01), smoothstep(0.08, 0.92, opposite));
}

vec3 palmHouse(vec2 p) {
    vec2 sunP = p - printCenter();
    float radial = length(sunP);
    vec3 deep = ink(bodyHue + 0.523, 0.80, 0.16);
    vec3 jade = ink(bodyHue + 0.449, 0.79, 0.67);
    vec3 moss = ink(bodyHue + 0.245, 0.73, 0.65);
    vec3 coral = ink(accentHue + 0.991, 0.68, 0.92);
    vec3 brass = ink(accentHue + 0.113, 0.67, 0.99);
    vec3 sky = mix(deep, jade * 0.77, clamp(0.76 - 0.60 * p.y - 0.14 * p.x, 0.0, 1.0));
    sky = mix(sky, moss, 0.40 * exp(-2.0 * radial));
    float sunRadius = 0.44 + 0.025 * kick;
    sky += brass * 0.13 * exp(-3.2 * abs(radial - sunRadius));
    float printBand = 0.5 + 0.5 * cos(38.0 * sunP.y + 1.5 * sin(3.0 * sunP.x));
    vec3 solarInk = mix(coral, brass, clamp(0.48 + 1.08 * sunP.y + 0.13 * printBand, 0.0, 1.0));
    sky = mix(sky, solarInk, coverage(radial - sunRadius));
    float keyline = coverage(abs(radial - sunRadius - 0.045) - 0.0028);
    sky = mix(sky, brass, keyline * (0.35 + 0.23 * snare));

    // Alternate wide and narrow leaves. The sun sits in the gap between them.
    float spread = (width - 0.5) * 0.21;
    sky = leaf(sky,p,vec2(-1.93,-0.83),vec2(-0.51+spread,0.93),0.33,0.4,jade*0.42,moss*0.86,brass);
    sky = leaf(sky,p,vec2(1.92,-0.55),vec2(0.40,0.88),0.28,1.4,jade*0.43,moss,brass);
    sky = leaf(sky,p,vec2(-0.96,1.27),vec2(-0.02,0.14),0.23,0.9,deep,jade,brass);
    sky = leaf(sky,p,vec2(1.37,1.32),vec2(0.66+spread,0.16),0.21,1.9,deep*0.8,jade,brass);
    sky = leaf(sky,p,vec2(-1.94,-0.87),vec2(0.04+spread,-0.16),0.35,0.2,deep*0.73,jade,brass);
    sky = leaf(sky,p,vec2(1.96,-1.19),vec2(0.36-spread,-0.05),0.34,1.1,deep*0.8,jade*0.90,brass);
    sky = leaf(sky,p,vec2(-0.47,-1.28),vec2(0.16,-0.35),0.21,1.7,deep*0.73,coral*0.77,brass);
    return sky * (0.93 + 0.065 * energy);
}

vec3 lacquerClub(vec2 p) {
    vec3 lacquer = ink(bodyHue + 0.648, 0.58, 0.15);
    vec3 enamel = ink(bodyHue + 0.931, 0.76, 0.55);
    vec3 foil = ink(accentHue + 0.110, 0.72, 0.98);
    vec3 glint = ink(accentHue + 0.464, 0.59, 0.91);
    vec2 d = p - printCenter();
    float tilt = 0.12 + 0.22 * shape;
    vec2 platter = vec2(d.x * cos(tilt) - d.y * sin(tilt), d.x * sin(tilt) + d.y * cos(tilt));
    platter /= vec2(1.39 + 0.12 * (width - 0.5), 0.84);
    float r = length(platter);
    vec3 page = mix(enamel * 0.36, enamel * 1.15, clamp(0.49 + 0.29 * p.y - 0.18 * p.x, 0.0, 1.0));
    float pressShadow = exp(-10.0 * max(length(platter + vec2(0.0,0.08)) - 0.97, 0.0));
    page *= 1.0 - 0.5 * pressShadow;
    vec2 direction = platter / max(r, 0.0001);
    float arm = motionClock * 0.24 + 0.05 * sin(motionClock * 0.46);
    vec2 shineDir = vec2(cos(arm + 0.55), sin(arm + 0.55));
    float lobe = abs(dot(direction, shineDir));
    float foilFan = pow(lobe, 11.0 + 20.0 * shape);
    float pinkFan = pow(abs(dot(direction, vec2(-shineDir.y,shineDir.x))), 4.0);
    // Etch into the broad specular lobes. Widen the grooves automatically in small outputs.
    float etchPhase = r * mix(130.0, 380.0, detail);
    float groove = 0.5 + 0.5 * sin(etchPhase) * (1.0 - smoothstep(0.55, 2.8, fwidth(etchPhase)));
    float track = 0.70 + 0.30 * smoothstep(-0.9, -0.65, sin(63.0 * r + 0.8));
    vec3 disc = lacquer * (0.50 + 1.25 * groove) + enamel * pinkFan * (0.13 + groove * 0.28);
    disc += mix(glint, foil, clamp(0.26 + 0.60 * direction.x + 0.21 * groove, 0.0, 1.0))
            * foilFan * track * (0.30 + 0.37 * groove + 0.18 * bass + 0.12 * hats);
    vec3 rim = mix(lacquer, foil, clamp(0.34 + 0.42 * direction.y + 0.16 * groove, 0.0, 1.0));
    page = mix(page, rim, coverage(r - 1.016));
    page = mix(page, disc, coverage(r - 0.995));
    float band = coverage(abs(r - 0.40) - 0.0035);
    page = mix(page, glint, band * (0.42 + 0.31 * snare));

    // Opposed ink blocks and three short rules mark the spinning paper label.
    vec2 label = vec2(dot(platter,shineDir), dot(platter,vec2(-shineDir.y,shineDir.x)));
    vec3 stock = mix(foil, enamel, smoothstep(-0.008,0.008,label.x + 0.10 * sin(label.y * 8.0)));
    float rule = coverage(max(abs(label.x + 0.124) - 0.079, abs(abs(label.y - 0.056)-0.017) - 0.005));
    stock = mix(stock,lacquer,rule);
    page = mix(page, stock, coverage(r - 0.319 - 0.012 * kick));
    page = mix(page, lacquer, coverage(r - 0.042));
    page = mix(page, mix(glint,foil,0.35), coverage(length(platter - vec2(-0.005,0.013))-0.021));

    // Headshell, balanced tonearm and circular pivot sit above the spinning lacquer.
    vec2 pivot = vec2(1.10, 0.57);
    vec2 elbow = vec2(1.15, 0.20);
    vec2 stylus = vec2(0.72 + 0.035 * bass, -0.20 + 0.055 * sin(motionClock * 0.15));
    float shaft = min(segment(p,pivot,elbow), segment(p,elbow,stylus));
    page = mix(page, lacquer * 0.56, coverage(shaft - 0.035));
    page = mix(page, mix(foil,vec3(0.92),0.48), coverage(shaft - 0.017));
    float cap = length((p - pivot) / vec2(1.0, 0.80));
    page = mix(page, lacquer, coverage(cap - 0.124));
    page = mix(page, foil, coverage(abs(cap - 0.092)-0.009));
    page = mix(page, glint * 0.68, coverage(segment(p,stylus,stylus - vec2(0.085,0.11)) - 0.043));
    return page * (0.93 + 0.06 * energy);
}

void main() {
    vec2 p = (isf_FragNormCoord * 2.0 - 1.0) * vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0);
    vec3 color;
    if (opposite <= 0.001) color = palmHouse(p);
    else if (opposite >= 0.999) color = lacquerClub(p);
    else {
        float reveal = smoothstep(-0.12, 0.12, opposite * 1.36 - 0.18 - isf_FragNormCoord.x + 0.04 * sin(p.y * 3.0));
        color = mix(palmHouse(p), lacquerClub(p), reveal);
    }
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
