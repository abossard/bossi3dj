/*{
 "ISFVSN": "2",
 "CATEGORIES": [
  "Generator",
  "Night Orchard Archive"
 ],
 "CREDIT": "Original ShaderToy by chronos (https://www.shadertoy.com/view/W3SSRm), ISF 2.0 by @dot2dot | Night Orchard performance adaptation by Codex.",
 "DESCRIPTION": "The Weave. The original 99-step volume trace, nine decaying cosine displacements and cubic color integration are retained. Structure changes density, bass pulls the camera through the folds, and the percussion raises their local exposure.",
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

// From magic/ISF-bareimage/Release.4/IM-TheWeaveChronosXor-Final1.fs
// Original description: Converted ShaderToy 'The Weave' by chronos. Explores volume tracing turbulently distorted SDFs. Animation speed is smoothed.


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

// Global constants
const float PI = 3.14159265;

// Helper function for color mapping, using INPUTS for customization
vec3 cmap(float val, vec3 phase, float powerVal) {
    return pow(0.5 + 0.5 * cos(PI * val + phase), vec3(powerVal));
}


// The two console hues travel around the neutral axis. A zero offset is the archive palette.
vec3 orchardHue(vec3 rgb, float turns) {
    vec3 axis = vec3(0.57735027);
    float angle = 6.2831853 * turns;
    return max(vec3(0.0), rgb*cos(angle) + cross(axis,rgb)*sin(angle)
                         + axis*dot(axis,rgb)*(1.0-cos(angle)));
}

void main() {
    float effectiveTime=0.48*motionClock;
    float focalLength=1.7+0.72*shape+0.49*opposite;
    float colorPhaseX=1.0, colorPhaseY=2.0, colorPhaseZ=3.0;
    float colorPower=1.90+0.85*detail+0.14*hats;
    float brightnessFactor=0.0018+0.00040*energy+0.00024*snare;
    float stepSizeFactor=0.82+0.30*structure+0.13*kick;
    vec2 fragCoord = orchardLensPixel().xy; // Pixel coordinates

       // Calculate UV coordinates as in the original ShaderToy
       // uv.y ranges from -1 (bottom) to 1 (top)
       // uv.x ranges from -aspect_ratio to +aspect_ratio
       vec2 uv_st = (2.0 * fragCoord - RENDERSIZE.xy) / RENDERSIZE.y;

       // Setup ray origin (ro) and ray direction (rd)
       vec3 ro = vec3(0.24*(width-0.5),0.18*bass,effectiveTime); // Ray origin moves along Z over time
       vec3 rd = normalize(vec3(uv_st, -focalLength)); // 'focalLength' is an INPUT

       vec3 accumulatedColor = vec3(0.0);
       float currentRayDistance = 0.0; // Distance marched along the ray (t in original)

       // INPUTS for cmap customization
       vec3 CMapPhase = vec3(colorPhaseX, colorPhaseY, colorPhaseZ);
       // 'colorPower', 'brightnessFactor', 'stepSizeFactor' are also INPUTS

       // Ray marching loop (99 steps as in original)
       for (int i_loop = 0; i_loop < 99; i_loop++) {
           // Current point in 3D space
           vec3 p = ro + currentRayDistance * rd;

           // Apply time-dependent rotation to p.xy (twisting effect)
           float rotationPhase = (currentRayDistance + effectiveTime) / 5.0 + (opposite-0.5)*1.3;
           float cos_rot = cos(rotationPhase);
           float sin_rot = sin(rotationPhase);
           p.xy = mat2(cos_rot, -sin_rot, sin_rot, cos_rot) * p.xy;

           // Apply turbulent distortion (fractal noise like)
           for (float f_loop = 0.0; f_loop < 9.0; f_loop += 1.0) {
               float amplitude_attenuator = exp(f_loop) * pow(2.0, -f_loop); // exp(f)/exp2(f)
               p += cos(p.yzx * amplitude_attenuator + effectiveTime) / amplitude_attenuator;
           }

           // Calculate distance 'd_dist' for volume rendering step.
           // This defines the "density" or "surface" region.
           // Original: float d = 1./50. + abs((ro -p-vec3(0,1,0)).y-1.)/10.;
           // Simplified: float d = 0.02 + abs(ro.y - p.y - 2.0) / 10.0;
           float dist_measure = (0.02 + abs(ro.y - p.y - 2.0) / 10.0) / stepSizeFactor;

           // Ensure dist_measure is not too small to prevent artifacts or excessive contribution
           dist_measure = max(0.001, dist_measure);

           // Accumulate color based on cmap and distance
           accumulatedColor += cmap(currentRayDistance, CMapPhase, colorPower) * brightnessFactor / dist_measure;

           // Advance ray
           currentRayDistance += dist_measure;

           // Safety break if ray travels too far (prevents infinite loops with small dist_measure)
           if (currentRayDistance > 20.0) break;
       }

       // Post-processing color transformations
       accumulatedColor *= accumulatedColor * accumulatedColor; // Enhances contrast
       // The original accumulates neighboring strand crossings to very high radiance.
       // A rational shoulder retains their relative densities instead of saturating the pool.
       accumulatedColor = accumulatedColor / (1.0 + accumulatedColor);
       accumulatedColor = pow(accumulatedColor, vec3(1.0 / 2.2)); // Gamma correction


    float thread=smoothstep(0.22,0.89,max(accumulatedColor.r,max(accumulatedColor.g,accumulatedColor.b)));
    gl_FragColor=vec4(orchardHue(accumulatedColor,mix(bodyHue,accentHue,thread)),1.0);
}
