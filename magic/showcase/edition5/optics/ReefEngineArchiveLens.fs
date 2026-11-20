/*{
 "ISFVSN": "2",
 "CATEGORIES": [
  "Generator",
  "Night Orchard Archive"
 ],
 "CREDIT": "Original by @leon_denise, ISF 2.0 Version by @dot2dot (bareimage) | Night Orchard performance adaptation by Codex.",
 "DESCRIPTION": "Taste of Noise 7 (Flowers). The original repeated folded-sphere field, material IDs, normals and two-light shading form the archive render. The console moves the camera and sphere growth. The optional full-frame persistence is omitted for instantaneous cuts.",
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

// From magic/ISF-bareimage/Release.2/IM-Flowers.fs
// Original description: Organic 3D Pattern (taste of noise 7, ISF 2.0 conversion, with smooth parameter transitions and temporal feedback)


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
// and indicate if changes were made. You may do so in any reasonable manner,
// but not in any way that suggests the licensor endorses you or your use.
// - NonCommercial: You may not use the material for commercial purposes.
// - ShareAlike: If you remix, transform, or build upon the material, you must
// distribute your contributions under the same license as the original.
//
// No additional restrictions: You may not apply legal terms or technological
// measures that legally restrict others from doing anything the license permits.
//
// DISCLAIMER: This work is provided "AS IS" without warranty of any kind, express
// or implied. The licensor makes no warranties regarding this work and disclaims
// liability for damages resulting from its use to the fullest extent possible

// REMOVED for GLSL 1.20 (Magic): precision highp float;

const float pi = 3.14159265359;

// Global variables for the current pixel's state during map evaluation
// These are reset for each pixel before raymarching.
float _pixel_material_id; // Stores the material ID from the SDF
float _pixel_rng;         // Stores the random number for the current pixel

// Hash function (Dave Hoskins)
float hash13(vec3 p3)
{
    p3  = fract(p3 * .1031);
    p3 += dot(p3, p3.zyx + 31.32);
    return fract((p3.x + p3.y) * p3.z);
}

// Smooth minimum (Inigo Quilez)
float smin(float d1, float d2, float k) {
    float h = clamp(0.5 + 0.5*(d2-d1)/k, 0.0, 1.0);
    return mix(d2, d1, h) - k*h*(1.0-h);
}
float smoothing(float d1, float d2, float k) {
    return clamp(0.5 + 0.5*(d2-d1)/k, 0.0, 1.0);
}

// 2D rotation
mat2 rot(float a) {
    float c = cos(a), s = sin(a);
    return mat2(c, -s, s, c);
}

// Domain repetition
vec3 repeat(vec3 p, float r) {
    return mod(p, r) - r*0.5; // Corrected from r/2.0 to r*0.5 for clarity
}

// SDF map (core scene)
// Updates _pixel_material_id as a side effect. Uses _pixel_rng.
float map_sdf(vec3 p, float time, float sphereSizeParam)
{
    float t = time; // Current animation time
    float grid = 5.0; // Scale of the repeating grid
    vec3 cell = floor(p / grid); // ID of the current grid cell
    p = repeat(p, grid); // Repeat p within the grid cell

    float dp = length(p); // Distance from the center of the cell

    // Angle for rotations, varies with position and cell
    vec3 angle = vec3(0.1, -0.5, 0.1) + dp * 0.5 + p * 0.1 + cell;
    // Size of spheres, modulated by rng and input parameter
    float size = sin(_pixel_rng * pi) * sphereSizeParam;
    // Wave modulation for sphere stretching/kaleidoscope folding
    float wave = sin(-dp * 1.0 + t + hash13(cell) * 6.2831853) * 0.5;

    const int count = 4; // Number of kaleidoscope iterations (fixed from original)
    float a = 1.0; // Scaling factor for iterations
    float scene_dist = 1000.0; // Current minimum distance to scene
    float shape_dist;     // Distance to current shape

    // _pixel_material_id is reset before the raymarch for each pixel.
    // It's accumulated here through the iterations.
    float current_iter_material = _pixel_material_id;

    for (int index = 0; index < count; ++index)
    {
        // Kaleidoscopic folding and translation
        p.xz = abs(p.xz) - (0.5 + wave) * a;

        // Rotations
        p.xz *= rot(angle.y / a);
        p.yz *= rot(angle.x / a);
        p.yx *= rot(angle.z / a);

        // Sphere SDF
        shape_dist = length(p) - 0.2 * a * size;

        // Blend material ID based on proximity
        current_iter_material = mix(current_iter_material, float(index), smoothing(shape_dist, scene_dist, 0.3 * a));

        // Smooth minimum to combine with the scene
        scene_dist = smin(scene_dist, shape_dist, 1.0 * a);

        // Attenuate scale for next iteration
        a /= 1.9;
    }
    _pixel_material_id = current_iter_material; // Store final material for this map evaluation
    return scene_dist;
}

// Camera and ray setup
void setupCamera(
    in vec2 uv_aspect_corrected, // UV already corrected for aspect ratio
    in float zoom_param,
    out vec3 eye_pos,
    out vec3 ray_dir,
    out vec3 look_at_pos
) {
    eye_pos = vec3(1.0, 1.0, 1.0) * zoom_param; // Camera position, scaled by zoom
    look_at_pos = vec3(0.0, 0.0, 0.0); // Camera looks at origin

    // Camera basis vectors
    vec3 cam_forward = normalize(look_at_pos - eye_pos);
    vec3 cam_right = normalize(cross(cam_forward, vec3(0.0, 1.0, 0.0)));
    vec3 cam_up = cross(cam_right, cam_forward);

    // Calculate ray direction
    ray_dir = normalize(uv_aspect_corrected.x * cam_right + uv_aspect_corrected.y * cam_up + cam_forward);
}

// Normal calculation using central differences
vec3 calcNormal(vec3 pos, float time, float sphereSizeParam) {
    vec2 off = vec2(0.001, 0.0);
    // Store original _pixel_material_id and _pixel_rng as map_sdf modifies them
    float original_material = _pixel_material_id;
    float original_rng = _pixel_rng;

    float d_base = map_sdf(pos, time, sphereSizeParam);
    vec3 n = vec3(
        d_base - map_sdf(pos - off.xyy, time, sphereSizeParam),
        d_base - map_sdf(pos - off.yxy, time, sphereSizeParam),
        d_base - map_sdf(pos - off.yyx, time, sphereSizeParam)
    );

    // Restore original values if they are important for subsequent operations
    // For normal calculation, the material change isn't an issue here, but good practice.
    _pixel_material_id = original_material;
    _pixel_rng = original_rng;

    return normalize(n);
}



// The two console hues travel around the neutral axis. A zero offset is the archive palette.
vec3 orchardHue(vec3 rgb, float turns) {
    vec3 axis = vec3(0.57735027);
    float angle = 6.2831853 * turns;
    return max(vec3(0.0), rgb*cos(angle) + cross(axis,rgb)*sin(angle)
                         + axis*dot(axis,rgb)*(1.0-cos(angle)));
}

void main() {
    float time = motionClock*0.48;
    float currentZoom = 0.7+1.4*shape+0.3*opposite;
    float currentSphereSize = 0.56+0.58*structure+0.24*bass+0.12*kick;
    float currentAmbient = 0.58+0.15*energy+0.11*hats;
    vec2 uv_norm = orchardLensUV().xy; // 0-1 range
            vec2 uv_centered = uv_norm * 2.0 - 1.0; // -1 to 1 range
            uv_centered.x *= RENDERSIZE.x / RENDERSIZE.y; // Aspect correction

    vec2 m = vec2(0.5*(opposite-0.5)+0.10*snare,0.19*(width-0.5));
            vec3 eye, ray, at_target;
            setupCamera(uv_centered, currentZoom, eye, ray, at_target);

            // Rotate camera with mouse
            float mx = m.x;
            float my = m.y;
            ray.xz *= rot(mx); eye.xz *= rot(mx);
            ray.xy *= rot(my); eye.xy *= rot(my);

            // Initialize per-pixel state variables
            vec3 seed_rng = vec3(uv_norm * RENDERSIZE.xy, time); // Seed for RNG
            _pixel_rng = mix(0.45,hash13(seed_rng),0.28+0.28*detail); // Generate RNG for this pixel
            _pixel_material_id = 0.0;      // Reset material ID for this pixel's raymarch

            // Raymarch
            vec3 pos = eye;
            const float max_steps = 30.0;
            float steps_taken = max_steps; // Start with max, count down to 0 if hit early
            float dist_to_surface = 0.0;
            float hit_material_id = 0.0; // Store the material ID at the actual hit point

            for (float i = 0.0; i < max_steps; ++i) {
                // map_sdf uses and updates _pixel_material_id and uses _pixel_rng
                dist_to_surface = map_sdf(pos, time, currentSphereSize);
                if (dist_to_surface < 0.01) {
                    steps_taken = i; // Record how many steps it took
                    hit_material_id = _pixel_material_id; // Capture material at this hit point
                    break;
                }
                // Apply dithering to step distance
                dist_to_surface *= (0.9 + 0.1 * _pixel_rng);
                pos += ray * dist_to_surface;

                // Safety break if ray goes too far
                if (length(pos - eye) > 100.0) {
                    dist_to_surface = 100.0; // Indicate far away / no hit
                    break;
                }
            }

            vec3 final_calc_color = vec3(0.0); // Default to black / background

            if (dist_to_surface < 0.01) { // If we hit something
                // Ambient occlusion based on steps taken (more steps = further away = more occluded)
                // Original: float shade = index / steps; (index was loop counter from steps down to 0)
                // Here, steps_taken is 0 to max_steps. So, closer hit = less steps_taken.
                // We want shade to be 1 for close hits, 0 for far.
                float shade = 1.0 - (steps_taken / max_steps);
                shade = clamp(shade, 0.0, 1.0);


                // Normal calculation at hit point
                // calcNormal will call map_sdf, which uses _pixel_rng and modifies _pixel_material_id.
                // We've already stored hit_material_id. _pixel_rng is fine to be reused.
                vec3 normal = calcNormal(pos, time, currentSphereSize);

                // Color palette based on material at hit point
                vec3 tint = 0.5 + 0.5 * cos(vec3(3.0, 2.0, 1.0) + hit_material_id * 0.5 + length(pos) * 0.5);

                // Lighting
                float NdotL1 = dot(reflect(ray, normal), normalize(vec3(0.0, 1.0, 0.0))) * 0.5 + 0.5; // Light from above
                vec3 light_contrib = vec3(1.0, 0.502, 0.502) * sqrt(max(0.0, NdotL1));
                float NdotL2 = dot(reflect(ray, normal), normalize(vec3(0.0, 0.0, -1.0))) * 0.5 + 0.5; // Light from behind-ish
                light_contrib += vec3(0.4, 0.714, 0.145) * sqrt(max(0.0, NdotL2)) * 0.5;

                // Modified final color calculation
                // Original was: (tint + light) * (shade * currentAmbient + 0.3);
                // The "+ 0.3" made it too bright.
                // Let's try: (tint + light_contrib) * shade * currentAmbient;
                // This makes currentAmbient a master brightness control over the shaded result.
                final_calc_color = (tint + light_contrib) * shade * currentAmbient;

            } else {
                // If no hit, color is black (or could be a fog color)
                final_calc_color = vec3(0.0);
            }

         float sampleLight = smoothstep(0.18,0.85,dot(final_calc_color,vec3(0.23,0.65,0.12)));
         gl_FragColor=vec4(orchardHue(final_calc_color,mix(bodyHue,accentHue,sampleLight)),1.0);
}
