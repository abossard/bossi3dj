/*{
 "ISFVSN": "2",
 "CATEGORIES": [
  "Generator",
  "Night Orchard Archive"
 ],
 "CREDIT": "Based on code @diatribes (https://www.shadertoy.com/view/tfc3DX), ISF 2.0 Version by @dot2dot (bareimage) | Night Orchard performance adaptation by Codex.",
 "DESCRIPTION": "Glass Fractal Flight Twist. The original hundred-step march, six sine folds, cosine rotation and optical accumulation are preserved. Structure sets the oscillation, kick bends the flight and the faders pitch the camera and reverse the rotation.",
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

// From magic/ISF-bareimage/Release.2/IM-GlassFractalFlightTwist.fs
// Original description: Converted Shadertoy shader featuring abstract fractal patterns with smoothed speed, rotation, and parameter transitions. Original Shadertoy by unknown author, optimized by FabriceNeyret2. Includes brightness protection and twist perturbation.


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

// _tanh polyfill for GLSL 1.20 (no built-in tanh)
float _tanh(float x) {
    float e2x = exp(2.0 * clamp(x, -20.0, 20.0));
    return (e2x - 1.0) / (e2x + 1.0);
}
vec4 _tanh(vec4 v) {
    return vec4(_tanh(v.x), _tanh(v.y), _tanh(v.z), _tanh(v.w));
}


// The two console hues travel around the neutral axis. A zero offset is the archive palette.
vec3 orchardHue(vec3 rgb, float turns) {
    vec3 axis = vec3(0.57735027);
    float angle = 6.2831853 * turns;
    return max(vec3(0.0), rgb*cos(angle) + cross(axis,rgb)*sin(angle)
                         + axis*dot(axis,rgb)*(1.0-cos(angle)));
}

void main() {
    float effectiveTime = motionClock*0.66;
    float effectivePerturbation = 0.14+0.24*shape+0.19*kick;
    float effectiveFractalOsc = 0.06+0.18*structure+0.04*bass;
    float effectiveRotDir = mix(1.0,-0.85,opposite);
    float brightness = 0.79+0.35*detail+0.13*energy+0.04*snare;
    vec2 R_res, u_st;
    vec4 o_st;
    vec3 p_st;
    float t_st, d_st, s_st, w_st, l_st;
    R_res = RENDERSIZE.xy;
    u_st = (orchardLensUV().xy * R_res - R_res/2.0) / R_res.y;

    // New Twist Perturbation:
    u_st.x += (width-0.5)*0.18;
    if (abs(effectivePerturbation) > 0.001) { // Apply only if perturbation is significant
        float twist_strength = effectivePerturbation * 0.5; // Max twist of 1.0 rad if perturbation input is 2.0
        float dist_from_center = length(u_st);
        // Angle depends on time, distance from center, and perturbation strength
        float angle = twist_strength * (sin(effectiveTime * 0.2 + dist_from_center * 1.5) + effectiveTime * 0.1);
        mat2 twist_matrix = mat2(cos(angle), -sin(angle), sin(angle), cos(angle));
        u_st = twist_matrix * u_st;
    }
    // Old perturbation (removed):
    // u_st -= sin(effectiveTime * 0.3) * effectivePerturbation;

    t_st = effectiveTime * 0.2;

    o_st = vec4(0.0);
    d_st = 0.0;

    for (int rayStep = 1; rayStep <= 100; ++rayStep) {
      float i_st = float(rayStep);
      p_st = 0.5 * vec3( u_st * d_st, d_st + t_st );
      s_st = 1.0 - length(p_st.xy + d_st * 2.0);
      p_st += cos(t_st + p_st.yzx) * 0.05;

      float common_angle_base = cos(t_st * 0.3) * 3.0;
      float final_common_angle = common_angle_base * effectiveRotDir;

      vec4 rot_angle_offsets = vec4(0.0, 33.0, 11.0, 0.0);
      mat2 rot_mat = mat2(
        cos(final_common_angle + rot_angle_offsets.x), cos(final_common_angle + rot_angle_offsets.y),
        cos(final_common_angle + rot_angle_offsets.z), cos(final_common_angle + rot_angle_offsets.w)
      );
      p_st.xy = p_st.xy * rot_mat;

      w_st = 0.4;
      for (int j_loop = 0; j_loop < 6; j_loop++) {
        p_st = abs(sin(p_st)) - 1.05;
        l_st = (1.5 + cos(t_st) * effectiveFractalOsc) / max(dot(p_st,p_st),0.000001);
        p_st *= l_st;
        w_st *= l_st;
      }
      s_st = max(length(p_st) / w_st, s_st);
      d_st += s_st;

      // Brightness protection: ensure s_st is not too small to prevent division by zero/very small number
      o_st += (1.0 + cos(d_st + vec4(1.0, 3.0, 4.0, 1.0))) / max(s_st, 0.0001);
    }

    float scale_factor = brightness * (1.0 / 200000.0);
    o_st = _tanh(o_st * scale_factor * exp(-d_st / 8.0));
    // ---- Shadertoy mainImage logic END ----

     float reflection = smoothstep(0.10,0.8,max(o_st.r,max(o_st.g,o_st.b)));
     gl_FragColor=vec4(orchardHue(o_st.rgb,mix(bodyHue,accentHue,reflection))*(1.0+0.09*hats*reflection),1.0);
}
