/*{
 "ISFVSN": "2",
 "CATEGORIES": [
  "Generator",
  "Night Orchard Archive"
 ],
 "CREDIT": "Original by @iapafoto, converted to ISF by dot2dot | Night Orchard performance adaptation by Codex.",
 "DESCRIPTION": "Ethereal Waves \u2013 Star. The source\u2019s five frequency folds, volumetric wave, off-axis star and exposure curve remain. Structure sets granularity, bass and kick raise the wave, and the faders shift wave pitch and the star position.",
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

// From magic/ISF-bareimage/Release.1/IM-EthernalWaves-Star.fs
// Original description: Ethereal waves with smooth parameter transitions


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

// Custom implementation of tanh function with exposure control
vec4 tanh_custom(vec4 x, float exposure) {
    // Apply exposure control to prevent overexposure
    x = x * exposure;
    vec4 exp2x = exp(2.0 * clamp(x, -20.0, 20.0)); // Clamp to prevent exp overflow
    return (exp2x - 1.0) / (exp2x + 1.0);
}


// The two console hues travel around the neutral axis. A zero offset is the archive palette.
vec3 orchardHue(vec3 rgb, float turns) {
    vec3 axis = vec3(0.57735027);
    float angle = 6.2831853 * turns;
    return max(vec3(0.0), rgb*cos(angle) + cross(axis,rgb)*sin(angle)
                         + axis*dot(axis,rgb)*(1.0-cos(angle)));
}

void main() {
    float effectiveTime = motionClock*0.47;
    float effectiveWaveAmplitude = 0.09+0.19*bass+0.09*opposite;
    float effectiveWaveFrequency = 0.38+0.46*shape;
    float effectiveVerticalWave = 0.014+0.045*kick+0.024*snare;
    float effectiveFractalDetail = 8.0+23.0*structure+6.0*detail;
    float effectiveColorIntensity = 0.78+0.20*energy+0.06*hats;
    float exposureControl = 0.92+0.18*detail;
    effectiveWaveAmplitude = clamp(effectiveWaveAmplitude, 0.01, 0.5);
       effectiveWaveFrequency = clamp(effectiveWaveFrequency, 0.1, 2.0);
       effectiveVerticalWave = clamp(effectiveVerticalWave, 0.0, 0.1);
       effectiveFractalDetail = clamp(effectiveFractalDetail, 1.0, 50.0);
       effectiveColorIntensity = max(0.001, effectiveColorIntensity);
       float exposureFactor = clamp(1.0 / exposureControl, 0.01, 10.0);

       // Convert coordinates to match the original shader
       vec2 u = orchardLensUV().xy * RENDERSIZE;
       vec4 o = vec4(0.0);
       vec3 p = vec3(RENDERSIZE, 0.0);

       // Normalize coordinates as in the original shader
       u = (u - p.xy / 2.0) / p.y;

       float d = 0.0, s = 0.0;

       // Main raymarch loop - initialize o to zero vector
       o = vec4(0.0);

       for (int rayStep = 0; rayStep < 100; ++rayStep) {
           p = vec3(u * d, d + effectiveTime);

           // Fractal detail loop - restructured for better compatibility
           s = 0.15;
           for (int octave = 0; octave < 5; ++octave) {
               p += cos(effectiveTime + p.yzx * effectiveWaveFrequency) * sin(p.z * 0.1) * effectiveWaveAmplitude;
               p.y += sin(effectiveTime + p.x) * effectiveVerticalWave;
               p += abs(dot(sin(p * s * effectiveFractalDetail), p - p + 0.01)) / s;
               s *= 1.5;
           }

           d += s = max(0.03 + abs(2.0 + p.y) * 0.3, 0.01); // Prevent s from being too small
           o += vec4(1.0, 2.0, 4.0, 0.0) / s * effectiveColorIntensity;
       }

       // Apply final color transformation with improved exposure control
       u -= vec2(0.28+0.20*width,0.35-0.30*opposite);
       float dotUU = max(dot(u, u), 0.001); // Prevent division by zero

       // Calculate intensity scale with safeguards
       float intensityScale = max(7e3 * dotUU * (1.0/effectiveColorIntensity), 0.001);

       // Apply a smoother adjustment to prevent overexposure in the center
       float centerBoost = 1.0 + (1.0-smoothstep(0.0,0.1,dotUU)) * exposureControl;
       intensityScale *= centerBoost;

       // Apply modified tanh with exposure control
       o = tanh_custom(o / intensityScale, exposureFactor);

       // Apply gamma correction to further control brightness
       o = pow(max(o, 0.0), vec4(1.0/2.2)); // Prevent negative values before pow


    float star = smoothstep(0.40,0.94,o.b);
    gl_FragColor=vec4(orchardHue(o.rgb,mix(bodyHue,accentHue,star)),1.0);
}
