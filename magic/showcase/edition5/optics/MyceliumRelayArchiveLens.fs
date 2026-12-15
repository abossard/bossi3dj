/*{
 "ISFVSN": "2",
 "CATEGORIES": [
  "Generator",
  "Night Orchard Archive"
 ],
 "CREDIT": "Converted to ISF 2.0 with enhancements by dot2dot, original by @liu7d7 - Shadertoy. Fixed for broader ISF GLSL compatibility. | Night Orchard performance adaptation by Codex.",
 "DESCRIPTION": "Fork Truchet. The original four moving Truchet fields retain their hash, analytic arc edges and source-over compositing. Structure spaces the tiles, bass widens their paths and drum transients shear the independently moving fields.",
 "INPUTS": [
  {
   "NAME": "motionClock",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1000000.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "opposite",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "bodyHue",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "accentHue",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "detail",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "shape",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "bass",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "kick",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "snare",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "hats",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "energy",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.0
  },
  {
   "NAME": "width",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "structure",
   "TYPE": "float",
   "MIN": 0.0,
   "MAX": 1.0,
   "DEFAULT": 0.5
  },
  {
   "NAME": "lensZoom",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  },
  {
   "NAME": "lensX",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  },
  {
   "NAME": "lensY",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  },
  {
   "NAME": "lensRoll",
   "TYPE": "float",
   "DEFAULT": 0.5,
   "MIN": 0,
   "MAX": 1
  }
 ]
}*/

// Performer lens, applied before scene geometry and material evaluation.
vec2 orchardLensUV() {
    vec2 aspect = vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0);
    vec2 film = (gl_FragCoord.xy / RENDERSIZE - 0.5) * aspect;
    float a = (lensRoll - 0.5) * 6.283185307;
    film = mat2(cos(a), sin(a), -sin(a), cos(a)) * film;
    return 0.5 + film * exp2((0.5-lensZoom)*2.4) / aspect + (vec2(lensX,lensY)-0.5)*0.84;
}
vec4 orchardLensPixel() {
    return vec4(orchardLensUV() * RENDERSIZE, gl_FragCoord.zw);
}

// From magic/ISF-bareimage/Release.1/IM-ForkTruchet-Final.fs
// Collection README (magic/ISF-bareimage/README.md):
// #### IM-ForkTruchet-Final.fs
// **Description**: Truchet Pattern Generator with smooth transitions
// **Credit**: Converted to ISF 2.0 by dot2dot, original by @liu7d7 (Shadertoy)
// **License**: CC-BY-NC-SA 3.0
// **Features**: Procedural tile patterns, kaleidoscope effects
//
// ### Creative Commons Attribution-NonCommercial-ShareAlike 3.0 (CC-BY-NC-SA 3.0)
// - **Most shaders** in this collection use this license
// - ✅ **Can be used for**: Personal projects, non-commercial VJ performances, educational purposes
// - ❌ **Cannot be used for**: Commercial productions or paid gigs
// - 📄 **License details**: http://creativecommons.org/licenses/by-nc-sa/3.0/
// - **Requirements**:
//   - Attribution: Credit original authors
//   - ShareAlike: Derivatives must use the same license
//   - NonCommercial: No commercial use without permission
// Original description: Truchet Pattern Generator with smooth transitions (fixed: valid JSON header, no uint, correct final pass)


#define PI 3.1415926

// Float-only hash (no uint/uvec2/bitwise ops)
float hash21(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

float triangle(float t, float p, float a) {
    float m = mod(t, p), hp = p * 0.5;
    float s = step(hp, m);
    return (m * (1.0 - s) + (p - m) * s) / hp * a;
}

vec3 colorFunc(float t, vec3 a, vec3 b, vec3 c, vec3 d) {
    return a + b * cos(2.0 * PI * (c * t + d));
}

#define rot(t) mat2(cos(t), sin(t), -sin(t), cos(t))

vec4 truchet(
    vec2 p, float r, float w, float time,
    vec3 a, vec3 b, vec3 c, vec3 d,
    float colorShiftSpeed
) {
    float hr = r / 2.0;
    float hw = w / 2.0;

    vec2 b_pos = floor(p / r) * r;
    vec2 c_pos = b_pos + vec2(hr);

    // 0..3 orientation
    float h = floor(hash21(abs(c_pos) * 0.01) * 4.0);
    float i = 3.0 - h;

    vec2 a0 = b_pos + vec2(mod(h, 2.0) * r, floor(h / 2.0) * r);
    vec2 a1 = b_pos + vec2(mod(i, 2.0) * r, floor(i / 2.0) * r);

    float d1 = distance(p, a0);
    float d2 = distance(p, a1);
    float dist = min(d1, d2);

    vec3 colorVal = colorFunc(triangle(time * colorShiftSpeed, 3.0, 1.0), a, b, c, d);

    float alpha = (1.0 - (abs(dist - hr) - hw) / max(w, 1e-6)) * 0.5;
    alpha = clamp(alpha, 0.0, 1.0);

    float edge = smoothstep(hw, hw + 1.414, abs(dist - hr));

    vec4 whitePart = vec4(1.0) * (1.0 - edge);
    vec4 colorPart = vec4(colorVal, alpha) * edge;

    return whitePart + colorPart;
}


// The two console hues travel around the neutral axis. A zero offset is the archive palette.
vec3 orchardHue(vec3 rgb, float turns) {
    vec3 axis = vec3(0.57735027);
    float angle = 6.2831853 * turns;
    return max(vec3(0.0), rgb*cos(angle) + cross(axis,rgb)*sin(angle)
                         + axis*dot(axis,rgb)*(1.0-cos(angle)));
}

void main() {
    float effectiveTime = 0.30*motionClock;
    float effectiveScale = mix(430.0,1010.0,structure) * (0.90+0.22*opposite+0.05*kick);
    float effectiveColorShift = 0.5;
    vec3 a_color = vec3(0.48,0.42,0.49);
    vec3 b_color = vec3(0.47,0.39,0.43);
    vec3 c_color = vec3(0.8,0.8,0.5);
    vec3 d_color = vec3(0.0,0.2,0.5) + bodyHue;
    vec2 uv = (2.0 * orchardLensPixel().xy - RENDERSIZE.xy) / RENDERSIZE.y;
       uv *= effectiveScale / 2.0;
       uv = rot(effectiveTime * 0.125 + 0.3*(opposite-0.5) + 0.06*snare) * uv;

       vec3 finalCol = vec3(0.0);

       for (float j = 3.0; j > -0.1; j--) {
           vec2 offset = vec2(
               sin(effectiveTime * 1.3) * (400.0 - 400.0/6.0 * j),
               cos(effectiveTime * 0.7) * (400.0 - 400.0/6.0 * j)
           );

           vec4 truc = truchet(
               uv + offset*(0.65 + 0.55*shape) + vec2(width*19.0*j, snare*12.0*j),
               80.0 - j * 20.0,
               (10.0 - j * 2.0) * (0.65 + 0.42*detail + 0.4*bass),
               effectiveTime,
               a_color, b_color, c_color, d_color,
               effectiveColorShift
           ) * (4.0 - j * 0.75) * 0.25;

           float a = clamp(truc.a, 0.0, 1.0);
           finalCol = finalCol * (1.0 - a) + clamp(truc.rgb, 0.0, 1.0) * a;
       }


    vec3 arcLight = orchardHue(vec3(1.0,0.89,0.65),accentHue);
    float highlight = smoothstep(0.21,0.96,min(min(finalCol.r,finalCol.g),finalCol.b));
    finalCol = mix(finalCol,finalCol*arcLight,highlight*(0.20+0.50*hats));
    gl_FragColor = vec4(finalCol*(0.90+0.12*energy),1.0);
}
