/*{
  "ISFVSN":"2.0",
  "DESCRIPTION":"Sluice Hall and Fault Choir. A cold procession of vaulted floodgates opens onto tilted bands of basalt and an incandescent fault.",
  "CREDIT":"Original artwork for bossi3dj by Codex, November 2026",
  "CATEGORIES":["Generator"],
  "INPUTS":[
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

// Spatial reference: hextunnel (@paulofalcao) uses repeated geometry along a
// curved path. Here every bay is a projected architectural drawing. The cutaway
// is a separate original drawing made of occluding tilted, folded strata.
vec3 pigment(float hue, float saturation, float value) {
    vec3 ramp = abs(fract(hue + vec3(0.0, 0.666667, 0.333333)) * 6.0 - 3.0);
    return value * mix(vec3(1.0), clamp(ramp - 1.0, 0.0, 1.0), saturation);
}

float fill(float d) {
    float aa = max(1.1 / RENDERSIZE.y, 0.72 * fwidth(d));
    return 1.0 - smoothstep(-aa, aa, d);
}

float archEdge(vec2 p) {
    vec2 crown = vec2(p.x / (0.84 + 0.29 * width), max(0.0, p.y - 0.09));
    crown.y /= 0.81 + 0.34 * shape;
    return max(length(crown) - 0.75, -0.49 - p.y);
}

vec3 sluiceHall(vec2 p) {
    float t = motionClock;
    vec3 granite = pigment(bodyHue + 0.61, 0.37, 0.54);
    vec3 lichen = pigment(bodyHue + 0.46, 0.63, 0.49);
    vec3 ember = pigment(accentHue + 0.073, 0.84, 0.98);
    vec3 steel = pigment(accentHue + 0.112, 0.31, 0.91);
    vec2 vanishing = vec2(0.17 * sin(t * 0.13), 0.12 + 0.03 * sin(t * 0.19));
    vec2 ray = p - vanishing;
    float door = fill(max(abs(ray.x) - 0.038 - 0.015 * bass, abs(ray.y) - 0.058));
    vec3 stone = mix(granite * 0.36, ember * (0.88 + 0.10 * kick), door);
    float breathing = 1.0 + 0.045 * sin(t * 0.23);
    for (int i = 0; i < 13; i++) {
        float bay = float(i);
        float scale = 0.095 * exp(0.277 * bay) * breathing;
        vec2 local = ray / scale;
        local.x += 0.044 * sin(bay * 0.34 - t * 0.13);
        float edge = archEdge(local);
        float near = bay / 12.0;
        float pillar = smoothstep(0.28, 0.85, abs(local.x));
        float bevel = exp(-max(0.0, edge) * 17.0);
        float flank = 0.49 + 0.33 * clamp(local.x, -0.6, 0.6) - 0.14 * local.y;
        float courses = 0.5 + 0.5 * sin(local.y * 15.0 + 2.7 * near);
        vec3 face = mix(granite, lichen, 0.22 + 0.32 * pillar);
        face *= 0.16 + 0.39 * clamp(flank, 0.0, 1.0) + 0.15 * bevel + 0.035 * courses * detail;
        face *= 0.79 + 0.21 * cos(0.76 * bay);
        // Narrow return lights follow the inside of each arch. The dark edge between
        // lamp and masonry gives the portal a visible thickness at every zoom.
        float handrail = fill((abs(edge - 0.023) - 0.0045) * scale);
        float lamp = 0.4 + 0.6 * pow(0.5 + 0.5 * cos(bay * 0.79 - t * 0.68), 3.0);
        float split = smoothstep(-0.31, -0.02, local.y) * (0.58 + 0.42 * pillar);
        face = mix(face, ember, handrail * (0.35 + 0.46 * lamp + 0.12 * snare) * split);
        face += steel * bevel * 0.14 * split;
        float key = fill(max(abs(local.x) - 0.035, abs(edge - 0.041) - 0.024) * scale);
        face = mix(face, steel, key * (0.31 + 0.34 * hats) * step(0.0, local.y));
        // Wet thresholds carry a long, narrow reflection into the camera.
        float deck = 1.0 - smoothstep(-0.53, -0.49, local.y);
        float pool = exp(-abs(local.x + 0.018 * sin(38.0 * ray.y + 0.8 * t))
                              * (7.0 + 11.0 * near));
        face = mix(face, granite * 0.16 + ember * pool * (0.33 + 0.16 * kick)
                   + lichen * 0.12 * courses, deck);
        stone = mix(stone, face, fill(-edge * scale));
    }
    return stone * (0.94 + 0.075 * energy);
}

float faultPosition(float y) {
    // The two straight breaks in the rock read as one continuous fault.
    return -0.23 + 0.23 * y + 0.24 * abs(y + 0.18) - 0.33 * abs(y - 0.33);
}

float foldedRock(float x, float layer) {
    float t = motionClock * 0.032;
    float angle = x * (1.21 + 0.08 * layer) + layer * 0.81 + t;
    float large = abs(sin(angle));
    float small = abs(sin(angle * 2.71 + layer));
    return (0.095 + 0.095 * shape) * (2.0 * large - 1.0)
           + (0.032 + 0.020 * detail) * small + 0.022 * sin(7.0 * x + layer);
}

vec3 faultChoir(vec2 p) {
    float t = motionClock;
    vec3 ash = pigment(bodyHue + 0.67, 0.38, 0.58);
    vec3 slate = pigment(bodyHue + 0.58, 0.48, 0.58);
    vec3 red = pigment(accentHue + 0.022, 0.87, 0.93);
    vec3 sulfur = pigment(accentHue + 0.119, 0.62, 0.99);
    float skyShade = clamp(0.71 - 0.40 * p.y - 0.13 * p.x, 0.0, 1.0);
    vec3 rock = mix(ash * 0.13, slate * 0.79, skyShade);
    // A sliver of an eclipsed moon behind the upper escarpment.
    vec2 moon = p - vec2(0.63 + 0.06 * sin(t * 0.06), 0.53);
    float moonRadius = 0.23 + 0.11 * shape;
    float moonFace = fill(length(moon) - moonRadius);
    float occult = fill(length(moon - vec2(-0.04 - 0.019 * bass, 0.017)) - moonRadius);
    rock = mix(rock, ash * 0.20, moonFace);
    rock = mix(rock, sulfur * 0.85, moonFace * (1.0 - occult));
    float fault = p.x - faultPosition(p.y);
    float gap = 0.008 + 0.025 * bass + 0.007 * kick;
    float rockX = p.x * (1.15 - 0.28 * width);
    for (int i = 0; i < 7; i++) {
        float bed = float(i);
        float base = 0.43 - bed * 0.213;
        float shelf = base + foldedRock(rockX, bed) - 0.075 * rockX;
        shelf += sign(fault) * (0.043 + bass * 0.027);
        float depth = shelf - p.y;
        float cliff = fill(-depth) * (1.0 - fill(abs(fault) - gap));
        float edge = exp(-max(0.0, depth) * 20.0);
        float strataPhase = depth * (33.0 + 22.0 * detail) + 0.9 * sin(4.2 * rockX + bed);
        float strata = 0.5 + 0.5 * cos(strataPhase);
        float facets = abs(fract(1.8 * rockX + 0.31 * bed + 1.6 * depth) - 0.5);
        vec3 bedrock = mix(ash, slate, 0.5 + 0.43 * cos(1.8 * bed));
        float light = 0.22 + 0.43 * edge + 0.30 * facets + 0.09 * strata - 0.019 * bed;
        vec3 face = bedrock * light;
        float rim = fill(abs(depth - 0.0025) - 0.0037);
        float hotBed = 0.5 + 0.5 * cos(bed * 1.64 + 0.6);
        face = mix(face, mix(slate, sulfur, hotBed), rim * (0.39 + 0.22 * hats));
        float bedding = pow(strata, 10.0) * (0.10 + 0.26 * detail);
        face += mix(ash, red, hotBed) * bedding * (0.59 + 0.23 * snare);
        rock = mix(rock, face, cliff);
        // Exposed edges of the split receive reflected light on progressively closer layers.
        float heat = exp(-max(0.0, abs(fault) - gap) * (16.0 + 3.0 * bed));
        rock += red * heat * cliff * (0.15 + 0.17 * energy);
        vec3 core = mix(red * 0.71, sulfur, 0.5 + 0.37 * sin(10.0 * p.y - 1.1 * t));
        rock = mix(rock, core * (0.68 + 0.27 * kick), fill(abs(fault) - gap) * fill(-depth));
    }
    return rock;
}

void main() {
    vec2 p = (isf_FragNormCoord * 2.0 - 1.0) * vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0);
    vec3 color;
    if (opposite <= 0.001) color = sluiceHall(p);
    else if (opposite >= 0.999) color = faultChoir(p);
    else {
        // The gate parts at the fault. Its widening aperture reveals the geology behind it.
        float aspect = RENDERSIZE.x / RENDERSIZE.y;
        float slit = opposite * (aspect + 0.92) - 0.13 - abs(p.x - faultPosition(p.y));
        color = mix(sluiceHall(p), faultChoir(p), smoothstep(-0.11, 0.11, slit));
    }
    gl_FragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
