/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "Fractal Mountain archive adaptation. The original nested sinusoidal distance field is traversed on Magic\u2019s transport, with solar hues, a playable ridgeline aperture and drum-driven relief.",
 "CREDIT": "Original GLSL by @YoheiNishitsuji (https://x.com/YoheiNishitsuji/status/1918213871375892638). ISF 2.0 Version by @dot2dot.",
 "CATEGORIES": [
  "Generator"
 ],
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



// MIT License
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included in all
// copies or substantial portions of the Software.
//
// ADDITIONAL ATTRIBUTION REQUIREMENT:
// When using, modifying, or distributing this software, proper acknowledgment
// and credit must be maintained for both the original authors and any
// substantial contributors to derivative works.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
// SOFTWARE.

// Helper function to convert HSV color space to RGB
vec3 hsv(float h, float s, float v){
    vec4 t = vec4(1.0, 2.0 / 3.0, 1.0 / 3.0, 3.0);
    vec3 p = abs(fract(vec3(h) + t.xyz) * 6.0 - vec3(t.w));
    return v * mix(vec3(t.x), clamp(p - vec3(t.x), 0.0, 1.0), s);
}


// Night Orchard port. Magic supplies a continuous, speed-integrated transport.
vec3 orchardTint(vec3 color, float hue) {
    vec3 axis=vec3(.57735027);float a=hue*6.2831853;
    return max(vec3(0.),color*cos(a)+cross(axis,color)*sin(a)+axis*dot(axis,color)*(1.-cos(a)));
}
void main() {
    float timeFwd=motionClock*.29+.12*kick, timeRot=motionClock*.13+.28*(width-.5);
    float hue=fract(.077+bodyHue+.078*opposite), saturation=.62-.25*opposite;
    float brightness=1.14+.22*energy+.08*snare+.05*hats;
    // --- OPTIMIZATION ---
    // Reduced the maximum number of iterations for the main and inner loops.
    // This is the most significant change to improve performance. The original values (99, 9)
    // are computationally expensive. You can tweak these values further to balance
    // visual quality and performance. Lower numbers = faster but less detail.
    const int MAIN_LOOP_ITERATIONS = 64;
    const int INNER_LOOP_ITERATIONS = 7;

    // --- Start of ported twigl.app shader logic ---

    vec3 color = vec3(0.0);
    // Initialize variables used in the loop. These carry state between iterations.
    float e=0.0, R=0.0, s=1.0;

    // Set initial ray position and direction
    vec3 q = vec3(0.0, -1.0, -1.0);
    vec3 d = vec3((orchardLensUV().xy - vec2(.5+ .22*(opposite-.5), -.30+.45*opposite))*(.72+.65*structure), .62+.36*shape);

    // Main raymarching loop - using a standard integer-based for-loop for clarity.
    for(int i=0; i < MAIN_LOOP_ITERATIONS; i++){
        // 1. Add color based on the result of the previous iteration's calculations (e, s)
        // --- OPTIMIZATION --- Replaced division with multiplication by a pre-calculated reciprocal (1.0/35.0).
        color += hsv(hue, saturation, clamp(min(e * s, 0.7 - e) * 0.0285714, 0.0, 1.0));

        // 2. March the ray using the previous iteration's distance (e) and length (R)
        q += d * e * R * 0.2;
        vec3 p = q;

        // 3. Transform the current point in space to create the fractal tunnel effect
        R = length(p);
        if (R < 0.0001) R = 0.0001; // Avoid log(0)
        p = vec3(log(R) - timeFwd, exp(0.8 - p.z / R), atan(p.y, p.x) + timeRot);

        // 4. Calculate a new distance estimate 'e' and scale 's' for the current point.
        // These values will be used in the *next* iteration for coloring and raymarching.
        e = --p.y; // Initialize distance estimator by pre-decrementing p.y
        s = 1.0;   // Reset scale for the inner loop
        for(int k=0; k < INNER_LOOP_ITERATIONS; k++) { // Inner loop iterates to refine the distance estimate
            e += dot(sin(p.yzz * s) - 0.5, 0.8 - sin(p.zxx * s + .16*bass)) / s * 0.3;
            if(k>=4 && float(k)>4.+2.*detail) break;
            s *= 2.0; // Double the scale
        }

        // 5. Break if the ray escapes. This is an important existing optimization.
        if (R > 100.0) break;
    }

    // Apply brightness and set the final fragment color
    gl_FragColor = vec4(orchardTint(color * brightness, accentHue*.42), 1.0);
}
