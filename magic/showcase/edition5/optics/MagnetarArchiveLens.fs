/*{
 "ISFVSN": "2",
 "CATEGORIES": [
  "Generator",
  "Night Orchard Archive"
 ],
 "CREDIT": "@nimitz (Shadertoy), @ISF 2.0 version by @dot2dot | Night Orchard performance adaptation by Codex.",
 "DESCRIPTION": "Spiked Ball. The original cylindrical distance field, spherization, tip lighting and accumulation respond to field diameter, percussion and pan. The integrated console clock drives the trace in one pass.",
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

// From magic/ISF-bareimage/Release.4/IM-SpikedBall.fs
// Original description: Spherized raymarched tunnels, based on a Shadertoy by nimitz. Converted to ISF with smoothed speed and panning controls.


// Creative Commons Attribution-NonCommercial-ShareAlike 3.0 Unported License
//
// This work is licensed under the Creative Commons Attribution-NonCommercial-ShareAlike
// 3.0 Unported License. To view a copy of this license, visit
// http://creativecommons.org/licenses/by-nc-sa/3.0/ or send a letter to Creative Commons,
// PO Box 1866, Mountain View, CA 94042, USA.
//
// You are free to:
// - Share: copy and redistribute the material in any medium or format
// - Adapt: remix, transform, and build upon the material
//
// Under the following terms:
// - Attribution: You must give appropriate credit, provide a link to the license,
//   and indicate if changes were made. You may do so in any reasonable manner,
//   but not in any way that suggests the licensor endorses you or your use.
// - NonCommercial: You may not use the material for commercial purposes.
// - ShareAlike: If you remix, transform, or build upon the material, you must
//   distribute your contributions under the same license as the original.
//
// No additional restrictions: You may not apply legal terms or technological
// measures that legally restrict others from doing anything the license permits.
//
// DISCLAIMER: This work is provided "AS IS" without warranty of any kind, express
// or implied. The licensor makes no warranties regarding this work and disclaims
// liability for damages resulting from its use to the fullest extent possible

// GLSL ES 1.00 doesn't have a built-in archiveRound() function. This is a standard replacement.
float archiveRound(float x) {
  return floor(x + 0.5);
}

// Helper function for hue, from original shader
vec3 H(float a) {
    return (cos(radians(vec3(180, 90, 0)) + a * 6.2832) * 0.5 + 0.5);
}

// Signed Distance Function (SDF), adapted from original shader
float map(vec3 u, float v, float t, float A) {
    float l = 5.0;   // loop to reduce clipping
    float f = 1e10, i = 0.0, y, z;

    // polar transform
    u.xy = vec2(atan(u.x, u.y), length(u.xy));
    // counter rotation
    u.x += t * v * 3.1416 * 0.7;

    for (int ringIndex=1; ringIndex<=5; ++ringIndex) {
        i = float(ringIndex);
        vec3 p = u;
        y = archiveRound((p.y - i) / l) * l + i;
        p.x *= y;
        p.x -= y * y * t * 3.1416;
        p.x -= archiveRound(p.x / 6.2832) * 6.2832;
        p.y -= y;
        z = cos(y * t * 6.2832) * 0.5 + 0.5; // z wave
        // tubes SDF
        f = min(f, max(length(p.xy), -p.z - z * A) - 0.1 - z * 0.2 - p.z / 1e2);
    }
    return f;
}



// The two console hues travel around the neutral axis. A zero offset is the archive palette.
vec3 orchardHue(vec3 rgb, float turns) {
    vec3 axis = vec3(0.57735027);
    float angle = 6.2831853 * turns;
    return max(vec3(0.0), rgb*cos(angle) + cross(axis,rgb)*sin(angle)
                         + axis*dot(axis,rgb)*(1.0-cos(angle)));
}

void main() {
    float effectiveTime = motionClock;
    float panX = (width - 0.5)*0.28 + (opposite-0.5)*0.21;
    float panY = mix(0.12,0.51,opposite) + 0.06*snare;
    float patternScale = mix(35.0,47.0,shape) + 3.0*bass;
    float amplitude = mix(5.0,13.0,structure) + 3.3*kick;
    float raymarchSteps = 56.0 + 14.0*detail;
    vec2 R, fragCoord, m, j;
    vec3 camOrigin, rayDir, fragColor, p, k;
    float t, v, i, d, s, f, z, r;
    bool b;
    R = RENDERSIZE;
       fragCoord = orchardLensPixel().xy;

       // Panning controls (replaces iMouse)
       m = vec2(panX, panY);

       camOrigin = vec3(0.0, 0.0, -130.0); // camera position
       rayDir = normalize(vec3(fragCoord - R * 0.5, R.y)); // ray direction
       fragColor = vec3(0.0);

       t = effectiveTime / 300.0; // Scaled and smoothed time
       v = patternScale;
       i = 0.0;
       d = 0.0; // distance marched

       // Raymarching loop
       for (int stepIndex=0; stepIndex<70; ++stepIndex) {
        if (float(stepIndex)>=raymarchSteps) break;
           p = rayDir * d + camOrigin;
           p.xy /= v;                               // scale down
           r = length(p.xy);                        // radius
           z = abs(1.0 - r*r);                      // z warp
           b = r < 1.0;                             // are we inside the sphere?
           if (b) z = sqrt(z);
           p.xy /= z + 1.0;                         // spherize
           p.xy -= m;                               // pan with controls
           p.xy *= v;                               // scale back up
           p.xy -= cos(p.z / 8.0 + t * 3e2 + vec2(0, 1.5708) + z / 2.0) * 0.2; // wave along z

           s = map(p, v, t, amplitude); // Get distance from SDF

           r = length(p.xy); // new radius
           f = cos(archiveRound(r) * t * 6.2832) * 0.5 + 0.5; // multiples
           k = H(0.2 - f / 3.0 + t + p.z / 2e2);       // calculate color
           if (b) k = 1.0 - k;                        // flip color inside sphere

           // Accumulate color based on distance and other properties
           fragColor += min(exp(s / -0.05), s)            // shapes
                      * (f + 0.01)                        // shade pattern
                      * min(z, 1.0)                       // darken edges
                      * sqrt(cos(r * 6.2832) * 0.5 + 0.5)  // shade between rows
                      * k * k;                            // color

           // Break if we're close enough or too far
           if (s < 1e-3 || d > 1e3) break;

           // Advance the ray
           d += s * clamp(z, 0.3, 0.9); // smaller steps towards sphere edge
       }

       // Add light tips effect - Corrected from original code
       float lightTipFactor = min(exp(-p.z - f * amplitude) * z * 0.01 / max(s, 1e-6), 1.0);
       fragColor += k * lightTipFactor;

       // Adjust brightness
       j = p.xy / v + m; // 2d coords
       fragColor /= clamp(dot(j, j) * 4.0, 0.04, 4.0);


    vec3 displayColor = pow(max(fragColor,vec3(0.0)),vec3(1.0/2.2));
    float tip = smoothstep(0.3,1.0,max(max(displayColor.r,displayColor.g),displayColor.b));
    gl_FragColor = vec4(orchardHue(displayColor,mix(bodyHue,accentHue,tip)) * (0.84+0.14*energy+0.09*hats*tip),1.0);
}
