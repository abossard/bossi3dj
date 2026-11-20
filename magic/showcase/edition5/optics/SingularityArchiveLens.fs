/*{
 "ISFVSN": "2.0",
 "DESCRIPTION": "LOPYFrac 3D \u00b7 Orthographic Evolution archive adaptation. Retains the nested spherical inversion, cyclic depth walk and manual fractal evolution; our controls traverse orthographic slices of the source geometry.",
 "CREDIT": "Original algorith @YoheiNishitsuji (https://twigl.app/?ol=true&ss=-ORucwaeIgR3O6O9Rg5e). Re-architected with manual evolution control by @dot2dot. ISF 2.0 Version @dot2dot",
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

// Define mathematical constants
// _tanh polyfill for GLSL 1.20 (no built-in tanh)
float _tanh(float x) {
    float e2x = exp(2.0 * clamp(x, -20.0, 20.0));
    return (e2x - 1.0) / (e2x + 1.0);
}
vec3 _tanh(vec3 v) {
    return vec3(_tanh(v.x), _tanh(v.y), _tanh(v.z));
}

#define PI 3.14159265359
#define TWO_PI 6.28318530718

// Helper function to convert HSV color to RGB
vec3 hsv(float h, float s, float v) {
    vec4 t = vec4(1.0, 2.0 / 3.0, 1.0 / 3.0, 3.0);
    vec3 p = abs(fract(vec3(h) + t.xyz) * 6.0 - vec3(t.w));
    return v * mix(vec3(t.x), clamp(p - vec3(t.x), 0.0, 1.0), s);
}

// Helper functions for 3D rotation
mat3 rotationX(float angle) {
    float s = sin(angle);
    float c = cos(angle);
    return mat3(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c);
}

mat3 rotationY(float angle) {
    float s = sin(angle);
    float c = cos(angle);
    return mat3(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c);
}

mat3 rotationZ(float angle) {
    float s = sin(angle);
    float c = cos(angle);
    return mat3(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0);
}


// Night Orchard port. Magic supplies a continuous, speed-integrated transport.
vec3 orchardTint(vec3 color, float hue) {
    vec3 axis=vec3(.57735027);float a=hue*6.2831853;
    return max(vec3(0.),color*cos(a)+cross(axis,color)*sin(a)+axis*dot(axis,color)*(1.-cos(a)));
}
void main(){
        vec3 effectiveAngles=vec3(.074,.112,.048)*motionClock+vec3(.14*snare,.37*opposite,.055*kick);
        mat3 rotMat; vec3 p,cameraPos;vec2 screenPos;float distanceSquared,i,g,e,s;
        float cameraX=.39*(width-.5),cameraY=.18*(shape-.5),cameraZ=.19*opposite;
        float scale=1.60+2.30*structure,hue_shift=bodyHue+.17*opposite+.26*accentHue;
        float brightness=.62+.57*detail+.30*energy+.08*hats;
        g = 0.0;
        gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0);

        rotMat = rotationZ(effectiveAngles.z) * rotationY(effectiveAngles.y) * rotationX(effectiveAngles.x);
        cameraPos = vec3(cameraX, cameraY, cameraZ);

        // --- MANUAL EVOLUTION CONTROL ---
        // The animation is now driven directly by the 'evolutionLocation' slider.
        float manualTime = .26*motionClock+4.7*opposite+.35*bass;

        // Main rendering loop
        for (int step = 0; step < 12; step++) {
            i = float(step + 1);

            screenPos = (orchardLensPixel().xy - 0.5 * RENDERSIZE) / RENDERSIZE.x;

            p = vec3(screenPos * scale, g - 1.5);

            p += cameraPos;
            p = rotMat * p;

            s = 1.0;

            // Inner fractal loop
            for (int fractal_step = 0; fractal_step < 5; fractal_step++) {
                distanceSquared = dot(p, p);
                distanceSquared = max(distanceSquared, 0.0001);
                e = max(1.0, 11.0 / distanceSquared);
                s *= e;

                // Animation is now driven by the manual time value
                vec3 offset = vec3(3.0, 2.1, 3.0 + sin(manualTime * 0.5));
                p = vec3(0.0, 3.6, 3.0) - abs(abs(p) * e - offset);
            }

            // Cyclical geometry logic
            g = fract(g + mod(length(p.yy), max(p.y, 0.001)) / max(s, 0.001) * 0.48);

            float hue = g + hue_shift;
            float value = clamp(s / 2500.0 * brightness, 0.0, 1.0);

            gl_FragColor.rgb += hsv(hue, 0.8, value);
        }

        gl_FragColor.rgb = _tanh(gl_FragColor.rgb);
}
